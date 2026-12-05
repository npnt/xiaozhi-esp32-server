"""Client MCP phía máy chủ"""

from __future__ import annotations

from datetime import timedelta
import asyncio
import os
import shutil
import concurrent.futures
from contextlib import AsyncExitStack
from typing import Optional, List, Dict, Any

import httpx2
from mcp import ClientSession, StdioServerParameters, Implementation
from mcp.client.session import SamplingFnT, ElicitationFnT, ListRootsFnT, LoggingFnT, MessageHandlerFnT
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.dispatcher import ProgressFnT  # mcp 2.x: được chuyển từ mcp.shared.session

from config.logger import setup_logging
from core.utils.util import sanitize_tool_name

TAG = __name__


class ServerMCPClient:
    """Client MCP phía máy chủ, dùng để kết nối và quản lý dịch vụ MCP"""

    def __init__(self, config: Dict[str, Any]):
        """Khởi tạo client MCP phía máy chủ

        Args:
            config: Từ điển cấu hình dịch vụ MCP
        """
        self.logger = setup_logging()
        self.config = config

        self._worker_task: Optional[asyncio.Task] = None
        self._ready_evt = asyncio.Event()
        self._shutdown_evt = asyncio.Event()

        self.session: Optional[ClientSession] = None
        self.tools: List = []  # Đối tượng công cụ gốc
        self.tools_dict: Dict[str, Any] = {}
        self.name_mapping: Dict[str, str] = {}

    async def initialize(self, read_timeout_seconds: timedelta | None = None,
             sampling_callback: SamplingFnT | None = None,
             elicitation_callback: ElicitationFnT | None = None,
             list_roots_callback: ListRootsFnT | None = None,
             logging_callback: LoggingFnT | None = None,
             message_handler: MessageHandlerFnT | None = None,
             client_info: Implementation | None = None):
        """Khởi tạo kết nối client MCP"""
        if self._worker_task:
            return

        self._worker_task = asyncio.create_task(
            self._worker(read_timeout_seconds=read_timeout_seconds,
                        sampling_callback=sampling_callback,
                        elicitation_callback=elicitation_callback,
                        list_roots_callback=list_roots_callback,
                        logging_callback=logging_callback,
                        message_handler=message_handler,
                        client_info=client_info), name="ServerMCPClientWorker"
        )
        await self._ready_evt.wait()

        self.logger.bind(tag=TAG).info(
            f"Client MCP phía máy chủ đã kết nối, công cụ khả dụng: {[name for name in self.name_mapping.values()]}"
        )

    async def cleanup(self):
        """Dọn dẹp tài nguyên client MCP"""
        if not self._worker_task:
            return

        self._shutdown_evt.set()
        try:
            await asyncio.wait_for(self._worker_task, timeout=20)
        except (asyncio.TimeoutError, Exception) as e:
            self.logger.bind(tag=TAG).error(f"Lỗi khi đóng client MCP phía máy chủ: {e}")
        finally:
            self._worker_task = None

    def has_tool(self, name: str) -> bool:
        """Kiểm tra xem có chứa công cụ được chỉ định hay không

        Args:
            name: Tên công cụ

        Returns:
            bool: Có chứa công cụ đó hay không
        """
        return name in self.tools_dict

    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Lấy định nghĩa của tất cả công cụ khả dụng

        Returns:
            List[Dict[str, Any]]: Danh sách định nghĩa công cụ
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for name, tool in self.tools_dict.items()
        ]

    async def call_tool(self, name: str, arguments: dict, read_timeout_seconds: timedelta | None = None, progress_callback: ProgressFnT | None = None, *, meta: dict[str, Any] | None = None) -> Any:
        """Gọi công cụ được chỉ định

        Args:
            name: Tên công cụ
            arguments: Tham số công cụ
            read_timeout_seconds:
            progress_callback: Hàm callback tiến độ
            meta:

        Returns:
            Any: Kết quả thực thi công cụ

        Raises:
            RuntimeError: Ném ra khi client chưa được khởi tạo
        """
        if not self.session:
            raise RuntimeError("Client MCP phía máy chủ chưa được khởi tạo")

        real_name = self.name_mapping.get(name, name)
        loop = self._worker_task.get_loop()
        coro = self.session.call_tool(real_name, arguments=arguments, read_timeout_seconds=read_timeout_seconds, progress_callback=progress_callback, meta=meta)

        if loop is asyncio.get_running_loop():
            return await coro

        fut: concurrent.futures.Future = asyncio.run_coroutine_threadsafe(coro, loop)
        return await asyncio.wrap_future(fut)

    def is_connected(self) -> bool:
        """Kiểm tra xem client MCP có kết nối bình thường hay không

        Returns:
            bool: Trả về True nếu client đã kết nối và hoạt động bình thường, ngược lại trả về False
        """
        # Kiểm tra xem tác vụ làm việc có tồn tại hay không
        if self._worker_task is None:
            return False

        # Kiểm tra xem tác vụ làm việc đã hoàn thành hoặc bị hủy hay chưa
        if self._worker_task.done():
            return False

        # Kiểm tra xem phiên làm việc có tồn tại hay không
        if self.session is None:
            return False

        # Tất cả kiểm tra đều đạt, kết nối bình thường
        return True

    async def _worker(self, read_timeout_seconds: timedelta | None = None,
             sampling_callback: SamplingFnT | None = None,
             elicitation_callback: ElicitationFnT | None = None,
             list_roots_callback: ListRootsFnT | None = None,
             logging_callback: LoggingFnT | None = None,
             message_handler: MessageHandlerFnT | None = None,
             client_info: Implementation | None = None):
        """Coroutine làm việc của client MCP"""
        async with AsyncExitStack() as stack:
            try:
                # Thiết lập StdioClient
                if "command" in self.config:
                    cmd = (
                        shutil.which("npx")
                        if self.config["command"] == "npx"
                        else self.config["command"]
                    )
                    env = {**os.environ, **self.config.get("env", {})}
                    params = StdioServerParameters(
                        command=cmd,
                        args=self.config.get("args", []),
                        env=env,
                    )
                    stdio_r, stdio_w = await stack.enter_async_context(
                        stdio_client(params)
                    )
                    read_stream, write_stream = stdio_r, stdio_w

                # Thiết lập SSEClient
                elif "url" in self.config:
                    headers = dict(self.config.get("headers", {}))
                    # TODO Tương thích phiên bản cũ
                    if "API_ACCESS_TOKEN" in self.config:
                        headers["Authorization"] = f"Bearer {self.config['API_ACCESS_TOKEN']}"
                        self.logger.bind(tag=TAG).warning(f"Bạn đang sử dụng cấu hình cũ đã lỗi thời API_ACCESS_TOKEN, vui lòng thiết lập trực tiếp API_ACCESS_TOKEN trong headers của .mcp_server_settings.json, ví dụ 'Authorization': 'Bearer API_ACCESS_TOKEN'")
                   
                    # Chọn client khác nhau theo loại transport, mặc định là SSE
                    transport_type = self.config.get("transport", "sse")

                    if transport_type == "streamable-http" or transport_type == "http":
                        # Sử dụng truyền tải Streamable HTTP
                        # mcp 2.x: headers/timeout được chuyển sang http_client đảm nhiệm, giá trị trả về đổi từ tuple 3 phần tử thành 2 phần tử
                        http_client = httpx2.AsyncClient(
                            headers=headers,
                            timeout=httpx2.Timeout(
                                self.config.get("timeout", 30),
                                read=self.config.get("sse_read_timeout", 60 * 5),
                            ),
                        )
                        stack.push_async_callback(http_client.aclose)

                        http_r, http_w = await stack.enter_async_context(
                            streamable_http_client(
                                url=self.config["url"],
                                http_client=http_client,
                                terminate_on_close=self.config.get("terminate_on_close", True),
                            )
                        )
                        read_stream, write_stream = http_r, http_w
                    else:
                        # Sử dụng truyền tải SSE truyền thống
                        sse_r, sse_w = await stack.enter_async_context(
                            sse_client(
                                url=self.config["url"],
                                headers=headers,
                                timeout=self.config.get("timeout", 5),
                                sse_read_timeout=self.config.get("sse_read_timeout", 60 * 5)
                            )
                        )
                        read_stream, write_stream = sse_r, sse_w

                else:
                    raise ValueError("Cấu hình client MCP phải chứa 'command' hoặc 'url'")

                self.session = await stack.enter_async_context(
                    ClientSession(
                        read_stream=read_stream,
                        write_stream=write_stream,
                        read_timeout_seconds=read_timeout_seconds,
                        sampling_callback=sampling_callback,
                        elicitation_callback=elicitation_callback,
                        list_roots_callback=list_roots_callback,
                        logging_callback=logging_callback,
                        message_handler=message_handler,
                        client_info=client_info
                    )
                )
                await self.session.initialize()

                # Lấy công cụ
                self.tools = (await self.session.list_tools()).tools
                for t in self.tools:
                    sanitized = sanitize_tool_name(t.name)
                    self.tools_dict[sanitized] = t
                    self.name_mapping[sanitized] = t.name

                self._ready_evt.set()

                # Tạm dừng chờ đóng
                await self._shutdown_evt.wait()

            except Exception as e:
                self.logger.bind(tag=TAG).error(f"Lỗi coroutine làm việc của client MCP phía máy chủ: {e}")
                self._ready_evt.set()
                raise
