"""
Mô-đun trình quản lý prompt hệ thống
Chịu trách nhiệm quản lý và cập nhật prompt hệ thống, bao gồm khởi tạo nhanh và tăng cường bất đồng bộ
"""

import os
import asyncio
import hashlib
import threading
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from config.logger import setup_logging
from jinja2 import Template

TAG = __name__

WEEKDAY_MAP = {
    "Monday": "Thứ Hai",
    "Tuesday": "Thứ Ba",
    "Wednesday": "Thứ Tư",
    "Thursday": "Thứ Năm",
    "Friday": "Thứ Sáu",
    "Saturday": "Thứ Bảy",
    "Sunday": "Chủ Nhật",
}

EMOJI_List = [
    "😶",
    "🙂",
    "😆",
    "😂",
    "😔",
    "😠",
    "😭",
    "😍",
    "😳",
    "😲",
    "😱",
    "🤔",
    "😉",
    "😎",
    "😌",
    "🤤",
    "😘",
    "😏",
    "😴",
    "😜",
    "🙄",
]


class PromptManager:
    """Trình quản lý prompt hệ thống, chịu trách nhiệm quản lý và cập nhật prompt hệ thống"""

    def __init__(self, config: Dict[str, Any], logger=None):
        self.config = config
        self.logger = logger or setup_logging()
        self.base_prompt_template = None
        self.last_update_time = 0

        # Nhập trình quản lý bộ nhớ đệm toàn cục
        from core.utils.cache.manager import cache_manager, CacheType

        self.cache_manager = cache_manager
        self.CacheType = CacheType

        # Khởi tạo nguồn ngữ cảnh
        from core.utils.context_provider import ContextDataProvider

        self.context_provider = ContextDataProvider(config, self.logger)
        self.context_data = {}

        self._load_base_template()

    def _load_base_template(self):
        """Tải mẫu prompt cơ sở"""
        try:
            template_path = self.config.get("prompt_template", None)
            if not template_path:
                template_path = "agent-base-prompt.txt"
            cache_key = f"prompt_template:{template_path}"

            # Lấy từ bộ nhớ đệm trước
            cached_template = self.cache_manager.get(self.CacheType.CONFIG, cache_key)
            if cached_template is not None:
                self.base_prompt_template = cached_template
                self.logger.bind(tag=TAG).debug("Tải mẫu prompt cơ sở từ bộ nhớ đệm")
                return

            # Không trúng bộ nhớ đệm, đọc từ tệp
            if os.path.exists(template_path):
                with open(template_path, "r", encoding="utf-8") as f:
                    template_content = f.read()

                # Lưu vào bộ nhớ đệm (loại CONFIG mặc định không tự hết hạn, cần vô hiệu hóa thủ công)
                self.cache_manager.set(
                    self.CacheType.CONFIG, cache_key, template_content
                )
                self.base_prompt_template = template_content
                self.logger.bind(tag=TAG).debug("Tải và lưu vào bộ nhớ đệm mẫu prompt cơ sở thành công")
            else:
                self.logger.bind(tag=TAG).warning(f"Không tìm thấy tệp {template_path}")
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Tải mẫu prompt thất bại: {e}")

    def get_quick_prompt(self, user_prompt: str, device_id: str = None) -> str:
        """Lấy nhanh prompt hệ thống (sử dụng cấu hình người dùng)"""
        device_cache_key = f"device_prompt:{device_id}"
        cached_device_prompt = self.cache_manager.get(
            self.CacheType.DEVICE_PROMPT, device_cache_key
        )
        if cached_device_prompt is not None:
            self.logger.bind(tag=TAG).debug(f"Sử dụng prompt đã lưu đệm của thiết bị {device_id}")
            return cached_device_prompt
        else:
            self.logger.bind(tag=TAG).debug(
                f"Thiết bị {device_id} chưa có prompt trong bộ nhớ đệm, sử dụng prompt được truyền vào"
            )

        # Sử dụng prompt được truyền vào và lưu đệm (nếu có device_id)
        if device_id:
            self.cache_manager.set(
                self.CacheType.DEVICE_PROMPT, device_cache_key, user_prompt
            )
            self.logger.bind(tag=TAG).debug(f"Đã lưu đệm prompt của thiết bị {device_id}")

        self.logger.bind(tag=TAG).info(f"Sử dụng prompt nhanh: {user_prompt[:50]}...")
        return user_prompt

    def _get_current_time_info(self) -> tuple:
        """Lấy thông tin thời gian hiện tại"""
        from .current_time import (
            get_current_date,
            get_current_weekday,
            get_current_lunar_date,
        )

        today_date = get_current_date()
        today_weekday = get_current_weekday()
        lunar_date = get_current_lunar_date() + "\n"

        return today_date, today_weekday, lunar_date

    def _get_location_info(self, client_ip: str) -> str:
        """Lấy thông tin vị trí"""
        try:
            # Lấy từ bộ nhớ đệm trước
            cached_location = self.cache_manager.get(self.CacheType.LOCATION, client_ip)
            if cached_location is not None:
                return cached_location

            # Không trúng bộ nhớ đệm, gọi API để lấy
            from core.utils.util import get_ip_info

            ip_info = get_ip_info(client_ip, self.logger)
            city = ip_info.get("city", "Vị trí không xác định")
            location = f"{city}"

            # Lưu vào bộ nhớ đệm
            self.cache_manager.set(self.CacheType.LOCATION, client_ip, location)
            return location
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Lấy thông tin vị trí thất bại: {e}")
            return "Vị trí không xác định"

    def _get_weather_info(self, conn: "ConnectionHandler", location: str) -> str:
        """Lấy thông tin thời tiết"""
        try:
            # Lấy từ bộ nhớ đệm trước
            cached_weather = self.cache_manager.get(self.CacheType.WEATHER, location)
            if cached_weather is not None:
                return cached_weather

            # Không trúng bộ nhớ đệm, gọi hàm async get_weather
            # Windows ProactorEventLoop không hỗ trợ run_coroutine_threadsafe().result()
            # Do đó dùng call_soon_threadsafe để gửi tác vụ + threading.Event để chờ kết quả
            # Lưu ý: Event.wait() chỉ chặn luồng thread pool hiện tại, không chặn event loop chính
            from plugins_func.functions.get_weather import get_weather
            from plugins_func.register import ActionResponse

            result_holder = []
            exception_holder = []

            async def _call():
                try:
                    result_holder.append(
                        await get_weather(conn, location=location, lang="zh_CN")
                    )
                except Exception as e:
                    exception_holder.append(e)
                finally:
                    event.set()

            event = threading.Event()
            conn.loop.call_soon_threadsafe(lambda: asyncio.ensure_future(_call()))
            if not event.wait(timeout=10):
                raise TimeoutError("Hết thời gian chờ lấy thông tin thời tiết")
            if exception_holder:
                raise exception_holder[0]
            result = result_holder[0]
            if isinstance(result, ActionResponse):
                weather_report = result.result
                self.cache_manager.set(self.CacheType.WEATHER, location, weather_report)
                return weather_report
            return "Lấy thông tin thời tiết thất bại"

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Lấy thông tin thời tiết thất bại: {e}")
            return "Lấy thông tin thời tiết thất bại"

    def update_context_info(self, conn, client_ip: str):
        """Cập nhật đồng bộ thông tin ngữ cảnh"""
        try:
            local_address = ""
            if (
                client_ip
                and self.base_prompt_template
                and (
                    "local_address" in self.base_prompt_template
                    or "weather_info" in self.base_prompt_template
                )
            ):
                # Lấy thông tin vị trí (sử dụng bộ nhớ đệm toàn cục)
                local_address = self._get_location_info(client_ip)

            if (
                self.base_prompt_template
                and "weather_info" in self.base_prompt_template
                and local_address
            ):
                # Lấy thông tin thời tiết (sử dụng bộ nhớ đệm toàn cục)
                self._get_weather_info(conn, local_address)

            # Lấy dữ liệu ngữ cảnh đã cấu hình
            if hasattr(conn, "device_id") and conn.device_id:
                if (
                    self.base_prompt_template
                    and "dynamic_context" in self.base_prompt_template
                ):
                    self.context_data = self.context_provider.fetch_all(conn.device_id)
                else:
                    self.context_data = ""

            self.logger.bind(tag=TAG).debug(f"Cập nhật thông tin ngữ cảnh hoàn tất")

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Cập nhật thông tin ngữ cảnh thất bại: {e}")

    def build_enhanced_prompt(
        self, user_prompt: str, device_id: str, client_ip: str = None, *args, **kwargs
    ) -> str:
        """Xây dựng prompt hệ thống nâng cao"""
        if not self.base_prompt_template:
            return user_prompt

        # Khóa bộ nhớ đệm phải bao phủ mọi đầu vào kết xuất: công tắc emoji, thay đổi prompt thiết bị, nếu không sẽ trúng prompt đã cũ
        emoji_enabled = kwargs.get("emoji_enabled", True)
        prompt_hash = hashlib.md5(user_prompt.encode("utf-8")).hexdigest()[:8]
        enhanced_cache_key = (
            f"enhanced_prompt:{device_id}:{emoji_enabled}:{prompt_hash}"
        )
        cached_prompt = self.cache_manager.get(
            self.CacheType.DEVICE_PROMPT, enhanced_cache_key
        )
        if cached_prompt is not None:
            return cached_prompt

        try:
            # Lấy thông tin thời gian mới nhất (không lưu đệm)
            today_date, today_weekday, lunar_date = self._get_current_time_info()

            # Lấy thông tin ngữ cảnh từ bộ nhớ đệm
            local_address = ""
            weather_info = ""

            if client_ip:
                # Lấy thông tin vị trí (từ bộ nhớ đệm toàn cục)
                local_address = (
                    self.cache_manager.get(self.CacheType.LOCATION, client_ip) or ""
                )

                # Lấy thông tin thời tiết (từ bộ nhớ đệm toàn cục)
                if local_address:
                    weather_info = (
                        self.cache_manager.get(self.CacheType.WEATHER, local_address)
                        or ""
                    )

            # Lấy ngôn ngữ TTS đã chọn, giá trị mặc định là tiếng Trung
            language = (
                self.config.get("TTS", {})
                .get(self.config.get("selected_module", {}).get("TTS", ""), {})
                .get("language")
                or "Tiếng Trung"
            )
            self.logger.bind(tag=TAG).debug(f"Đã lấy ngôn ngữ được chọn: {language}")

            # Thay thế biến mẫu
            template = Template(self.base_prompt_template)
            enhanced_prompt = template.render(
                base_prompt=user_prompt,
                current_time="{{current_time}}",
                today_date=today_date,
                today_weekday=today_weekday,
                lunar_date=lunar_date,
                local_address=local_address,
                weather_info=weather_info,
                emojiList=EMOJI_List,
                device_id=device_id,
                client_ip=client_ip,
                dynamic_context=self.context_data,
                language=language,
                *args,
                **kwargs,
            )
            self.cache_manager.set(
                self.CacheType.DEVICE_PROMPT,
                enhanced_cache_key,
                enhanced_prompt,
                ttl=300,
            )
            self.logger.bind(tag=TAG).debug(
                f"Xây dựng prompt nâng cao thành công, độ dài: {len(enhanced_prompt)}"
            )
            return enhanced_prompt

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Xây dựng prompt nâng cao thất bại: {e}")
            return user_prompt
