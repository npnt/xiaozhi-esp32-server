"""Công cụ gọi thiết bị"""
import httpx
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

call_device_function_desc = {
    "type": "function",
    "function": {
        "name": "call_device",
        "description": (
            "Dùng để thiết lập kết nối cuộc gọi thoại giữa các thiết bị."
            "Gọi công cụ này khi người dùng nói các ý định sau:\n"
            "1. Gọi chủ động: Gọi khi người dùng nói \"gọi XX / gọi điện cho XX / kết nối XX / gọi giúp tôi cho XX\", nickname lấy XX."
            "Ví dụ: \"gọi Trương Tam\" -> nickname=\"Trương Tam\", \"kết nối giúp tôi với Tiểu Trần\" -> nickname=\"Tiểu Trần\";\n"
            "2. Nghe cuộc gọi đến: Ngay sau khi hệ thống thông báo \"Bạn nhận được cuộc gọi từ XX, có nghe máy không?\", người dùng nói \"nghe máy / kết nối / đồng ý nghe / đồng ý kết nối / đồng ý nói chuyện\","
            "nickname lấy XX trong thông báo.\n"
            "Nếu đầu vào của người dùng không phải là nghe máy rõ ràng, cũng không phải từ chối rõ ràng, không được gọi call_device, phải hỏi lại một lần trước"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "nickname": {"type": "string", "description": "Tên ghi chú của thiết bị đích, ví dụ: Tiểu Trần, Tiểu Ông"},
            },
            "required": ["nickname"],
        },
    },
}


async def _request_api(url: str, params: dict, headers: dict):
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as client:
        return await client.get(url, params=params, headers=headers)


def _failed_reply(msg: str) -> ActionResponse:
    return ActionResponse(action=Action.RESPONSE, response=msg)


def _is_answering(conn: "ConnectionHandler") -> bool:
    """Kiểm tra xem có phải chế độ nghe máy không (conn.incoming_call không rỗng)"""
    return hasattr(conn, 'incoming_call') and conn.incoming_call is not None


@register_function("call_device", call_device_function_desc, ToolType.SYSTEM_CTL)
async def call_device(conn: "ConnectionHandler", nickname: str):
    caller_mac = conn.headers.get("device-id")
    if not caller_mac:
        return _failed_reply("Không thể lấy địa chỉ MAC của thiết bị này")

    api_config = conn.config.get("manager-api", {})
    api_url = api_config.get("url")
    api_secret = api_config.get("secret")
    if not api_url or not api_secret:
        logger.bind(tag=TAG).error("Thiếu cấu hình manager-api")   
        return _failed_reply("Lỗi cấu hình, vui lòng thử lại sau")

    headers = {"Authorization": f"Bearer {api_secret}"}

    # Phân biệt gọi chủ động hay nghe cuộc gọi đến
    is_answer = _is_answering(conn)
    params = {"callerMac": caller_mac, "nickname": nickname}   
    if is_answer:
        params["answer"] = "true"

    # Tra cứu danh bạ và thực hiện cuộc gọi
    try:
        resp = await _request_api(
            f"{api_url}/device/address-book/call",
            params=params,
            headers=headers,
        )
        result = resp.json()
    except httpx.HTTPError as e:
        logger.bind(tag=TAG).error(f"Yêu cầu gọi thất bại: {e}")
        return _failed_reply("Gọi thất bại, vui lòng thử lại sau")

    if result.get("code") != 0:
        return _failed_reply(result.get("msg", "Gọi thất bại"))

    data = result.get("data", {})
    if data.get("status") == "error":
        return _failed_reply(data.get("message"))

    if is_answer:
        return ActionResponse(action=Action.NONE, response="Đã nghe máy thành công")
    else:
        conn.calling = True
        return ActionResponse(action=Action.NONE, response=f"Đang gọi {nickname}, vui lòng chờ đối phương nghe máy")
