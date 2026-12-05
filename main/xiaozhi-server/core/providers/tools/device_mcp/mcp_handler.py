"""Mô-đun hỗ trợ MCP client phía thiết bị"""

import json
import asyncio
import re
from core.utils.util import get_vision_url
from core.utils.auth import AuthToken
from config.logger import setup_logging
from .mcp_client import MCPClient
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

async def send_mcp_message(conn: "ConnectionHandler", payload: dict):
    """Helper to send MCP messages, encapsulating common logic."""
    if not conn.features.get("mcp"):
        logger.bind(tag=TAG).warning("Client không hỗ trợ MCP, không thể gửi tin nhắn MCP")
        return

    message = json.dumps({"type": "mcp", "payload": payload})

    try:
        await conn.websocket.send(message)
        logger.bind(tag=TAG).debug(f"Gửi tin nhắn MCP thành công: {message}")
    except Exception as e:
        logger.bind(tag=TAG).error(f"Gửi tin nhắn MCP thất bại: {e}")


async def handle_mcp_message(
    conn: "ConnectionHandler", mcp_client: MCPClient, payload: dict
):
    """Xử lý tin nhắn MCP, bao gồm khởi tạo, danh sách công cụ và phản hồi gọi công cụ, v.v."""
    logger.bind(tag=TAG).debug(f"Xử lý tin nhắn MCP: {str(payload)[:100]}")

    if not isinstance(payload, dict):
        logger.bind(tag=TAG).error("Tin nhắn MCP thiếu trường payload hoặc sai định dạng")
        return

    # Handle result
    if "result" in payload:
        result = payload["result"]
        msg_id = int(payload.get("id", 0))

        # Check for tool call response first
        if msg_id in mcp_client.call_results:
            logger.bind(tag=TAG).debug(
                f"Nhận được phản hồi gọi công cụ, ID: {msg_id}, kết quả: {result}"
            )
            await mcp_client.resolve_call_result(msg_id, result)
            return

        if msg_id == 1:  # mcpInitializeID
            logger.bind(tag=TAG).debug("Nhận được phản hồi khởi tạo MCP")
            server_info = result.get("serverInfo")
            if isinstance(server_info, dict):
                name = server_info.get("name")
                version = server_info.get("version")
                logger.bind(tag=TAG).debug(
                    f"Thông tin MCP server của client: name={name}, version={version}"
                )
            return

        elif msg_id == 2:  # mcpToolsListID
            logger.bind(tag=TAG).debug("Nhận được phản hồi danh sách công cụ MCP")
            if isinstance(result, dict) and "tools" in result:
                tools_data = result["tools"]
                if not isinstance(tools_data, list):
                    logger.bind(tag=TAG).error("Định dạng danh sách công cụ không hợp lệ")
                    return

                logger.bind(tag=TAG).info(
                    f"Số lượng công cụ thiết bị client hỗ trợ: {len(tools_data)}"
                )

                for i, tool in enumerate(tools_data):
                    if not isinstance(tool, dict):
                        continue

                    name = tool.get("name", "")
                    description = tool.get("description", "")
                    input_schema = {"type": "object", "properties": {}, "required": []}

                    if "inputSchema" in tool and isinstance(tool["inputSchema"], dict):
                        schema = tool["inputSchema"]
                        input_schema["type"] = schema.get("type", "object")
                        input_schema["properties"] = schema.get("properties", {})
                        input_schema["required"] = [
                            s for s in schema.get("required", []) if isinstance(s, str)
                        ]

                    new_tool = {
                        "name": name,
                        "description": description,
                        "inputSchema": input_schema,
                    }
                    await mcp_client.add_tool(new_tool)
                    logger.bind(tag=TAG).debug(f"Công cụ của client #{i+1}: {name}")

                # Thay thế tên công cụ trong tất cả mô tả công cụ
                for tool_data in mcp_client.tools.values():
                    if "description" in tool_data:
                        description = tool_data["description"]
                        # Duyệt qua tất cả tên công cụ để thay thế
                        for (
                            sanitized_name,
                            original_name,
                        ) in mcp_client.name_mapping.items():
                            description = description.replace(
                                original_name, sanitized_name
                            )
                        tool_data["description"] = description

                next_cursor = result.get("nextCursor", "")
                if next_cursor:
                    logger.bind(tag=TAG).debug(f"Có thêm công cụ, nextCursor: {next_cursor}")
                    await send_mcp_tools_list_continue_request(conn, next_cursor)
                else:
                    await mcp_client.set_ready(True)
                    logger.bind(tag=TAG).debug("Đã lấy tất cả công cụ, MCP client đã sẵn sàng")

                    # Làm mới bộ nhớ đệm công cụ, đảm bảo công cụ MCP được bao gồm trong danh sách hàm
                    if hasattr(conn, "func_handler") and conn.func_handler:
                        conn.func_handler.tool_manager.refresh_tools()
                        conn.func_handler.current_support_functions()
            return

    # Handle method calls (requests from the client)
    elif "method" in payload:
        method = payload["method"]
        logger.bind(tag=TAG).info(f"Nhận được yêu cầu từ MCP client: {method}")

    elif "error" in payload:
        error_data = payload["error"]
        error_msg = error_data.get("message", "Lỗi không xác định")
        logger.bind(tag=TAG).error(f"Nhận được phản hồi lỗi MCP: {error_msg}")

        msg_id = int(payload.get("id", 0))
        if msg_id in mcp_client.call_results:
            await mcp_client.reject_call_result(
                msg_id, Exception(f"Lỗi MCP: {error_msg}")
            )


async def send_mcp_initialize_message(conn: "ConnectionHandler"):
    """Gửi tin nhắn khởi tạo MCP"""

    vision_url = get_vision_url(conn.config)

    # Tạo token từ khóa bí mật
    auth = AuthToken(conn.config["server"]["auth_key"])
    token = auth.generate_token(conn.headers.get("device-id"))

    vision = {
        "url": vision_url,
        "token": token,
    }

    payload = {
        "jsonrpc": "2.0",
        "id": 1,  # mcpInitializeID
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "roots": {"listChanged": True},
                "sampling": {},
                "vision": vision,
            },
            "clientInfo": {
                "name": "XiaozhiClient",
                "version": "1.0.0",
            },
        },
    }
    logger.bind(tag=TAG).debug("Gửi tin nhắn khởi tạo MCP")
    await send_mcp_message(conn, payload)


async def send_mcp_tools_list_request(conn: "ConnectionHandler"):
    """Gửi yêu cầu danh sách công cụ MCP"""
    payload = {
        "jsonrpc": "2.0",
        "id": 2,  # mcpToolsListID
        "method": "tools/list",
    }
    logger.bind(tag=TAG).debug("Gửi yêu cầu danh sách công cụ MCP")
    await send_mcp_message(conn, payload)


async def send_mcp_tools_list_continue_request(conn: "ConnectionHandler", cursor: str):
    """Gửi yêu cầu danh sách công cụ MCP kèm cursor"""
    payload = {
        "jsonrpc": "2.0",
        "id": 2,  # mcpToolsListID (same ID for continuation)
        "method": "tools/list",
        "params": {"cursor": cursor},
    }
    logger.bind(tag=TAG).info(f"Gửi yêu cầu danh sách công cụ MCP kèm cursor: {cursor}")
    await send_mcp_message(conn, payload)


async def call_mcp_tool(
    conn: "ConnectionHandler",
    mcp_client: MCPClient,
    tool_name: str,
    args: str = "{}",
    timeout: int = 30,
):
    """
    Gọi công cụ được chỉ định và chờ phản hồi
    """
    if not await mcp_client.is_ready():
        raise RuntimeError("MCP client chưa sẵn sàng")

    if not mcp_client.has_tool(tool_name):
        raise ValueError(f"Công cụ {tool_name} không tồn tại")

    tool_call_id = await mcp_client.get_next_id()
    result_future = asyncio.Future()
    await mcp_client.register_call_result_future(tool_call_id, result_future)

    # Xử lý tham số
    try:
        if isinstance(args, str):
            # Đảm bảo chuỗi là JSON hợp lệ
            if not args.strip():
                arguments = {}
            else:
                try:
                    # Thử phân tích cú pháp trực tiếp
                    arguments = json.loads(args)
                except json.JSONDecodeError:
                    # Nếu phân tích thất bại, thử gộp nhiều đối tượng JSON
                    try:
                        # Sử dụng biểu thức chính quy khớp tất cả đối tượng JSON
                        json_objects = re.findall(r"\{[^{}]*\}", args)
                        if len(json_objects) > 1:
                            # Gộp tất cả đối tượng JSON
                            merged_dict = {}
                            for json_str in json_objects:
                                try:
                                    obj = json.loads(json_str)
                                    if isinstance(obj, dict):
                                        merged_dict.update(obj)
                                except json.JSONDecodeError:
                                    continue
                            if merged_dict:
                                arguments = merged_dict
                            else:
                                raise ValueError(f"Không thể phân tích bất kỳ đối tượng JSON hợp lệ nào: {args}")
                        else:
                            raise ValueError(f"Phân tích JSON tham số thất bại: {args}")
                    except Exception as e:
                        logger.bind(tag=TAG).error(
                            f"Phân tích JSON tham số thất bại: {str(e)}, tham số gốc: {args}"
                        )
                        raise ValueError(f"Phân tích JSON tham số thất bại: {str(e)}")
        elif isinstance(args, dict):
            arguments = args
        else:
            raise ValueError(f"Sai kiểu tham số, mong đợi chuỗi hoặc từ điển, kiểu thực tế: {type(args)}")

        # Đảm bảo tham số là kiểu từ điển (dict)
        if not isinstance(arguments, dict):
            raise ValueError(f"Tham số phải là kiểu từ điển (dict), kiểu thực tế: {type(arguments)}")

    except Exception as e:
        if not isinstance(e, ValueError):
            raise ValueError(f"Xử lý tham số thất bại: {str(e)}")
        raise e

    actual_name = mcp_client.name_mapping.get(tool_name, tool_name)
    payload = {
        "jsonrpc": "2.0",
        "id": tool_call_id,
        "method": "tools/call",
        "params": {"name": actual_name, "arguments": arguments},
    }

    logger.bind(tag=TAG).info(f"Gửi yêu cầu gọi công cụ MCP phía client: {actual_name}, tham số: {args}")
    await send_mcp_message(conn, payload)

    try:
        # Wait for response or timeout
        raw_result = await asyncio.wait_for(result_future, timeout=timeout)
        logger.bind(tag=TAG).info(
            f"Gọi công cụ MCP phía client {actual_name} thành công, kết quả gốc: {raw_result}"
        )

        if isinstance(raw_result, dict):
            if raw_result.get("isError") is True:
                error_msg = raw_result.get(
                    "error", "Lời gọi công cụ trả về lỗi, nhưng không cung cấp thông tin lỗi cụ thể"
                )
                raise RuntimeError(f"Lỗi gọi công cụ: {error_msg}")

            content = raw_result.get("content")
            if isinstance(content, list) and len(content) > 0:
                if isinstance(content[0], dict) and "text" in content[0]:
                    # Trả về trực tiếp nội dung văn bản, không phân tích JSON
                    return content[0]["text"]
        # Nếu kết quả không đúng định dạng mong đợi, chuyển đổi thành chuỗi
        return str(raw_result)
    except asyncio.TimeoutError:
        await mcp_client.cleanup_call_result(tool_call_id)
        raise TimeoutError("Yêu cầu gọi công cụ đã quá thời gian chờ")
    except Exception as e:
        await mcp_client.cleanup_call_result(tool_call_id)
        raise e