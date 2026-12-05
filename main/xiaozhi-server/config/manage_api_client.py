import os
import base64
import asyncio
import functools
import threading
import traceback
from typing import Optional, Dict

import httpx

TAG = __name__

# Độ chia nhỏ của _retry_wait: hoàn tất trong khoảng ~100ms sau safe_close, chi phí polling không đáng kể
_RETRY_WAIT_SLICE = 0.1


class DeviceNotFoundException(Exception):
    pass


class DeviceBindException(Exception):
    def __init__(self, bind_code):
        self.bind_code = bind_code
        super().__init__(f"Lỗi liên kết thiết bị, mã liên kết: {bind_code}")


class ManageApiShutdownError(Exception):
    """Ngoại lệ kết thúc sau khi safe_close ngắt chờ thử lại, __cause__ giữ nguyên nguyên nhân lỗi cuối cùng."""


class ManageApiClient:
    _instance = None
    _instance_lock = threading.Lock()  # Bảo vệ việc đọc/ghi _instance và _closed
    _secret = None
    _closed = False  # Đặt thành True sau safe_close(), không tạo kết nối mới sau khi đóng

    def __new__(cls, config):
        """Mẫu Singleton đảm bảo thể hiện duy nhất toàn cục và hỗ trợ truyền tham số cấu hình"""
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._init_client(config)
            return cls._instance

    @classmethod
    def _init_client(cls, config):
        """Khởi tạo cấu hình (trì hoãn tạo client)"""
        cls.config = config.get("manager-api")

        if not cls.config:
            raise Exception("Lỗi cấu hình manager-api")

        if not cls.config.get("url") or not cls.config.get("secret"):
            raise Exception("Lỗi cấu hình url hoặc secret của manager-api")

        if "你" in cls.config.get("secret"):
            raise Exception("Vui lòng cấu hình secret cho manager-api trước")

        cls._secret = cls.config.get("secret")
        cls.max_retries = cls.config.get("max_retries", 6)  # Số lần thử lại tối đa
        cls.retry_delay = cls.config.get("retry_delay", 10)  # Độ trễ thử lại ban đầu (giây)
        # Không tạo AsyncClient tại đây, trì hoãn đến khi thực sự sử dụng
        cls._closed = False

    @classmethod
    def _build_client(cls) -> httpx.AsyncClient:
        """Khởi tạo AsyncClient chuyên dụng cho một yêu cầu nghiệp vụ đơn lẻ (bao gồm thử lại).

        Ràng buộc: Do bên gọi đóng bằng ``async with`` trong cùng một event loop, cấm lưu cache xuyên suốt các yêu cầu; việc khởi tạo thực hiện ngoài khóa (lock) để tránh các yêu cầu đồng thời làm nghẽn vòng lặp sự kiện.
        """
        with cls._instance_lock:
            if cls._closed:
                raise Exception("ManageApiClient đã đóng, không tạo thêm HTTP client mới")
            base_url = cls.config.get("url")
            secret = cls._secret
            timeout = cls.config.get("timeout", 30)
        return httpx.AsyncClient(
            base_url=base_url,
            headers={
                "User-Agent": f"PythonClient/2.0 (PID:{os.getpid()})",
                "Accept": "application/json",
                "Authorization": "Bearer " + secret,
            },
            timeout=timeout,
            # Tái sử dụng kết nối chỉ giới hạn trong yêu cầu lần này; keepalive_expiry tự động bao phủ retry_delay,
            # tránh kết nối trong pool bị hết hạn trong thời gian chờ thử lại.
            limits=httpx.Limits(
                max_keepalive_connections=1,
                keepalive_expiry=max(30, cls.retry_delay + 5),
            ),
            trust_env=False,
            # verify=True tạo mới context ngay tại chỗ: httpcore khi thiết lập kết nối sẽ sửa đổi trực tiếp
            # context được truyền vào (không có khóa), việc dùng chung singleton khi bắt tay đồng thời sẽ gây tranh chấp (race condition).
            verify=True,
        )

    @classmethod
    async def _async_request(
        cls, client: httpx.AsyncClient, method: str, endpoint: str, **kwargs
    ) -> Dict:
        """Thực thi một yêu cầu đơn lẻ trên client đã cho; giải phóng ngay về pool kết nối sau khi đọc phản hồi."""
        endpoint = endpoint.lstrip("/")
        response = None
        try:
            response = await client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            result = response.json()
            if result.get("code") == 10041:
                raise DeviceNotFoundException(result.get("msg"))
            elif result.get("code") == 10042:
                raise DeviceBindException(result.get("msg"))
            elif result.get("code") != 0:
                raise Exception(f"API trả về lỗi: {result.get('msg', 'Lỗi không xác định')}")
            return result.get("data")
        finally:
            if response is not None:
                try:
                    await response.aclose()
                except Exception:
                    # Ràng buộc: Phải nuốt ngoại lệ khi giải phóng để tránh ghi đè ngoại lệ nghiệp vụ và làm sai lệch phán đoán thử lại
                    pass

    @classmethod
    def _should_retry(cls, exception: Exception) -> bool:
        """Kiểm tra xem ngoại lệ có nên thử lại hay không"""
        # Lỗi liên quan đến kết nối mạng
        if isinstance(
            exception, (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError)
        ):
            return True

        # RPE chỉ thử lại với biến thể "without sending a response" (chưa bắt đầu phản hồi, an toàn);
        # biến thể bị cắt cụt có thể đã xử lý yêu cầu nên sẽ gửi lặp lại, khi thông báo thay đổi thì hạ cấp thành không thử lại.
        if isinstance(exception, httpx.RemoteProtocolError):
            return "without sending a response" in str(exception)

        # Lỗi mã trạng thái HTTP
        if isinstance(exception, httpx.HTTPStatusError):
            status_code = exception.response.status_code
            return status_code in [408, 429, 500, 502, 503, 504]

        return False

    @classmethod
    async def _retry_wait(cls):
        """Chờ thử lại có thể bị ngắt bởi safe_close() (polling _closed theo lát cắt 100ms).

        Ràng buộc: Không được ngủ trọn vẹn retry_delay một lần, nếu không quá trình dọn dẹp sau khi đóng sẽ bị kéo dài hết cả chu kỳ thử lại.
        """
        remaining = cls.retry_delay
        while remaining > 0 and not cls._closed:
            step = min(_RETRY_WAIT_SLICE, remaining)
            await asyncio.sleep(step)
            remaining -= step

    @classmethod
    async def _execute_async_request(cls, method: str, endpoint: str, **kwargs) -> Dict:
        """Bộ thực thi yêu cầu nghiệp vụ có cơ chế thử lại.

        Ràng buộc: client chỉ được khởi tạo một lần trong suốt quá trình thử lại, kết thúc được đóng bởi ``async with``; safe_close không hủy các lần thử đã bắt đầu, chỉ ngắt việc chờ thử lại (ném ManageApiShutdownError).
        """
        client = cls._build_client()
        async with client:
            retry_count = 0

            while retry_count <= cls.max_retries:
                try:
                    # Thực thi yêu cầu bất đồng bộ
                    return await cls._async_request(client, method, endpoint, **kwargs)
                except Exception as e:
                    # Kiểm tra xem có nên thử lại hay không
                    if retry_count < cls.max_retries and cls._should_retry(e):
                        retry_count += 1
                        print(
                            f"Yêu cầu bất đồng bộ {method} {endpoint} thất bại, sẽ thử lại lần thứ {retry_count} sau {cls.retry_delay:.1f} giây"
                        )
                        await cls._retry_wait()
                        if cls._closed:
                            # Kết thúc phải phân biệt được: raise trần sẽ ngụy trang việc thoát sớm do shutdown
                            # thành chập chờn mạng, che khuất tín hiệu ngừng dịch vụ
                            raise ManageApiShutdownError(
                                f"safe_close đã ngắt chờ thử lại: {e}") from e
                        continue
                    else:
                        # Không thử lại, ném trực tiếp ngoại lệ
                        raise

    @classmethod
    def _get_instance(cls) -> Optional["ManageApiClient"]:
        """Lấy tham chiếu thể hiện singleton một cách an toàn luồng (thread-safe).

        Ràng buộc: Bên gọi phải giữ tham chiếu cục bộ được trả về, cấm kiểm tra rỗng rồi đọc lại _instance (cửa sổ TOCTOU).
        """
        with cls._instance_lock:
            return cls._instance

    @classmethod
    def safe_close(cls):
        """Đóng cổng tiếp nhận yêu cầu; các yêu cầu đang thực hiện tự giải phóng client trong event loop của riêng chúng.

        Các yêu cầu đã bắt đầu không bị hủy; việc chờ thử lại bị ngắt và bỏ qua các lần thử lại còn lại (xem _retry_wait).
        """
        with cls._instance_lock:
            cls._closed = True
            cls._instance = None


def api_guard(error_msg: str = None, raise_when_closed: bool = False):
    """Decorator: Thống nhất việc lấy thể hiện singleton, kiểm tra rỗng và xử lý dự phòng ngoại lệ

    - Lấy tham chiếu cục bộ của thể hiện một lần qua _get_instance(), tiêm vào làm tham số
      đầu tiên của hàm được trang trí, loại bỏ cửa sổ tranh chấp TOCTOU với safe_close();
    - Khi thể hiện chưa được khởi tạo hoặc đã đóng: raise_when_closed=True ném ngoại lệ rõ ràng
      (dùng cho các hàm luồng khởi động), ngược lại trả về None âm thầm (dùng cho luồng daemon);
    - Khi error_msg khác None sẽ bắt ngoại lệ yêu cầu, in log và trả về None;
      khi là None sẽ ném nguyên vẹn ngoại lệ để bên gọi tự xử lý.
    """

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            instance = ManageApiClient._get_instance()
            if instance is None:
                if raise_when_closed:
                    raise Exception("ManageApiClient chưa được khởi tạo hoặc đã đóng")
                return None
            if error_msg is None:
                return await func(instance, *args, **kwargs)
            try:
                return await func(instance, *args, **kwargs)
            except Exception as e:
                # Ràng buộc: Ngoại lệ httpx / phân tích cú pháp in toàn bộ stack trace; ngoại lệ ngữ nghĩa nghiệp vụ chỉ in
                # message (thông báo đã có sẵn ngữ cảnh, stack trace là nhiễu tần suất cao)
                if isinstance(e, (httpx.HTTPError, ValueError)):
                    print(f"{error_msg}: {e}\n{traceback.format_exc()}")
                else:
                    print(f"{error_msg}: {e}")
                return None

        return wrapper

    return decorator


@api_guard(raise_when_closed=True)
async def get_server_config(instance) -> Optional[Dict]:
    """Lấy cấu hình cơ bản của máy chủ"""
    return await instance._execute_async_request("POST", "/config/server-base")


@api_guard(raise_when_closed=True)
async def get_agent_models(
    instance, mac_address: str, client_id: str, selected_module: Dict
) -> Optional[Dict]:
    """Lấy cấu hình mô hình agent"""
    return await instance._execute_async_request(
        "POST",
        "/config/agent-models",
        json={
            "macAddress": mac_address,
            "clientId": client_id,
            "selectedModule": selected_module,
        },
    )


@api_guard("Lấy danh sách từ thay thế thất bại")
async def get_correct_words(instance, mac_address: str) -> Optional[Dict]:
    """Lấy từ thay thế của tác tử thông minh (agent)"""
    return await instance._execute_async_request(
        "POST", "/config/correct-words",
        json={"macAddress": mac_address}
    )


@api_guard("Tạo và lưu tóm tắt lịch sử trò chuyện thất bại")
async def generate_and_save_chat_summary(instance, session_id: str) -> Optional[Dict]:
    """Tạo và lưu tóm tắt lịch sử trò chuyện (gọi trong luồng daemon, trả về None âm thầm khi dịch vụ đã đóng)"""
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-summary/{session_id}/save",
    )


@api_guard("Tạo và lưu tiêu đề cuộc trò chuyện thất bại")
async def generate_and_save_chat_title(instance, session_id: str) -> Optional[Dict]:
    """Tạo và lưu tiêu đề cuộc trò chuyện (gọi trong luồng daemon, trả về None âm thầm khi dịch vụ đã đóng)"""
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-title/{session_id}/generate",
    )


@api_guard("Báo cáo TTS thất bại")
async def report(
    instance, mac_address: str, session_id: str, chat_type: int, content: str, audio, report_time
) -> Optional[Dict]:
    """Báo cáo lịch sử trò chuyện bất đồng bộ"""
    if not content:
        return None
    return await instance._execute_async_request(
        "POST",
        f"/agent/chat-history/report",
        json={
            "macAddress": mac_address,
            "sessionId": session_id,
            "chatType": chat_type,
            "content": content,
            "reportTime": report_time,
            "audioBase64": (
                base64.b64encode(audio).decode("utf-8") if audio else None
            ),
        },
    )


@api_guard("Tra cứu danh bạ thất bại")
async def lookup_address_book(instance, caller_mac: str, nickname: str) -> Optional[Dict]:
    """Tìm kiếm thiết bị đích theo biệt danh"""
    return await instance._execute_async_request(
        "GET",
        f"/device/address-book/lookup?callerMac={caller_mac}&nickname={nickname}",
    )


def init_service(config):
    ManageApiClient(config)


def manage_api_http_safe_close():
    ManageApiClient.safe_close()
