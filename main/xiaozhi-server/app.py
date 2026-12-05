import sys
import uuid
import signal
import asyncio
from aioconsole import ainput
from config.settings import load_config
from config.logger import setup_logging
from core.utils.util import get_local_ip, validate_mcp_endpoint
from core.http_server import SimpleHttpServer
from core.websocket_server import WebSocketServer
from core.utils.util import check_ffmpeg_installed
from core.utils.gc_manager import get_gc_manager

TAG = __name__
logger = setup_logging()


async def wait_for_exit() -> None:
    """
    Chặn cho đến khi nhận được Ctrl‑C / SIGTERM.
    - Unix: sử dụng add_signal_handler
    - Windows: phụ thuộc vào KeyboardInterrupt
    """
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    if sys.platform != "win32":  # Unix / macOS
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop_event.set)
        await stop_event.wait()
    else:
        # Windows: await một Future luôn ở trạng thái pending,
        # để KeyboardInterrupt nổi lên tới asyncio.run, qua đó khắc phục vấn đề các luồng thường còn sót lại gây chặn thoát tiến trình
        try:
            await asyncio.Future()
        except KeyboardInterrupt:  # Ctrl‑C
            pass


async def monitor_stdin():
    """Theo dõi đầu vào chuẩn, xử lý phím Enter"""
    while True:
        await ainput()  # Chờ nhập liệu bất đồng bộ, xử lý phím Enter


async def main():
    check_ffmpeg_installed()
    config = await load_config()

    # Thứ tự ưu tiên auth_key: server.auth_key trong tệp cấu hình > manager-api.secret > tự động tạo
    # auth_key dùng cho xác thực JWT, ví dụ xác thực JWT của giao diện phân tích hình ảnh, tạo token giao diện OTA và xác thực WebSocket
    # Lấy auth_key từ tệp cấu hình
    auth_key = config["server"].get("auth_key", "")
    
    # Kiểm tra auth_key, nếu không hợp lệ thì thử sử dụng manager-api.secret
    if not auth_key or len(auth_key) == 0 or "你" in auth_key:
        auth_key = config.get("manager-api", {}).get("secret", "")
        # Kiểm tra secret, nếu không hợp lệ thì tạo khóa ngẫu nhiên
        if not auth_key or len(auth_key) == 0 or "你" in auth_key:
            auth_key = str(uuid.uuid4().hex)
    
    config["server"]["auth_key"] = auth_key

    # Thêm tác vụ theo dõi stdin
    stdin_task = asyncio.create_task(monitor_stdin())

    # Khởi động trình quản lý GC toàn cục (dọn dẹp mỗi 5 phút)
    gc_manager = get_gc_manager(interval_seconds=300)
    await gc_manager.start()

    # Khởi động máy chủ WebSocket
    ws_server = WebSocketServer(config)
    ws_task = asyncio.create_task(ws_server.start())
    # Khởi động máy chủ Simple HTTP
    ota_server = SimpleHttpServer(config)
    ota_task = asyncio.create_task(ota_server.start())

    read_config_from_api = config.get("read_config_from_api", False)
    port = int(config["server"].get("http_port", 8003))
    if not read_config_from_api:
        logger.bind(tag=TAG).info(
            "Giao diện OTA là\t\thttp://{}:{}/xiaozhi/ota/",
            get_local_ip(),
            port,
        )
    logger.bind(tag=TAG).info(
        "Giao diện phân tích hình ảnh là\thttp://{}:{}/mcp/vision/explain",
        get_local_ip(),
        port,
    )
    mcp_endpoint = config.get("mcp_endpoint", None)
    if mcp_endpoint is not None and "你" not in mcp_endpoint:
        # Kiểm tra định dạng điểm truy cập MCP
        if validate_mcp_endpoint(mcp_endpoint):
            logger.bind(tag=TAG).info("Điểm truy cập MCP là\t{}", mcp_endpoint)
            # Chuyển đổi địa chỉ điểm truy cập MCP thành điểm gọi
            mcp_endpoint = mcp_endpoint.replace("/mcp/", "/call/")
            config["mcp_endpoint"] = mcp_endpoint
        else:
            logger.bind(tag=TAG).error("Điểm truy cập MCP không đúng định dạng")
            config["mcp_endpoint"] = "你的接入点 websocket地址"

    # Lấy cấu hình WebSocket, sử dụng giá trị mặc định an toàn
    websocket_port = 8000
    server_config = config.get("server", {})
    if isinstance(server_config, dict):
        websocket_port = int(server_config.get("port", 8000))

    logger.bind(tag=TAG).info(
        "Địa chỉ WebSocket là\tws://{}:{}/xiaozhi/v1/",
        get_local_ip(),
        websocket_port,
    )

    logger.bind(tag=TAG).info(
        "=======Địa chỉ trên là địa chỉ giao thức WebSocket, vui lòng không truy cập bằng trình duyệt======="
    )
    logger.bind(tag=TAG).info(
        "Nếu muốn kiểm tra WebSocket, vui lòng khởi động mô-đun digital-human và mở trình duyệt để tương tác thử nghiệm"
    )
    logger.bind(tag=TAG).info(
        "=============================================================\n"
    )

    try:
        await wait_for_exit()  # Chặn cho đến khi nhận được tín hiệu thoát
    except asyncio.CancelledError:
        print("Tác vụ đã bị hủy, đang dọn dẹp tài nguyên...")
    finally:
        # Dừng trình quản lý GC toàn cục
        await gc_manager.stop()

        # Hủy tất cả các tác vụ (điểm sửa lỗi quan trọng)
        stdin_task.cancel()
        ws_task.cancel()
        if ota_task:
            ota_task.cancel()

        # Chờ các tác vụ kết thúc (bắt buộc phải đặt thời gian chờ)
        await asyncio.wait(
            [stdin_task, ws_task, ota_task] if ota_task else [stdin_task, ws_task],
            timeout=3.0,
            return_when=asyncio.ALL_COMPLETED,
        )
        print("Máy chủ đã đóng, chương trình thoát.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Ngắt thủ công, chương trình kết thúc.")
