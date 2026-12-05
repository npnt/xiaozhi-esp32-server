import requests
from requests.exceptions import RequestException
from config.logger import setup_logging
from core.providers.llm.base import LLMProviderBase

TAG = __name__
logger = setup_logging()


class LLMProvider(LLMProviderBase):
    def __init__(self, config):
        self.agent_id = config.get("agent_id")  # Tương ứng với agent_id
        self.api_key = config.get("api_key")
        self.base_url = config.get("base_url", config.get("url"))  # Mặc định sử dụng base_url
        self.api_url = f"{self.base_url}/api/conversation/process"  # Ghép URL API hoàn chỉnh

    def response(self, session_id, dialogue, **kwargs):
        # Trợ lý giọng nói Home Assistant đã tích hợp sẵn nhận diện ý định, không cần dùng bộ của xiaozhi ai, chỉ cần chuyển lời người dùng nói sang Home Assistant

        # Trích xuất content cuối cùng có role là 'user'
        input_text = None
        if isinstance(dialogue, list):  # Đảm bảo dialogue là một danh sách
            # Duyệt ngược để tìm tin nhắn cuối cùng có role là 'user'
            for message in reversed(dialogue):
                if message.get("role") == "user":  # Tìm thấy tin nhắn có role là 'user'
                    input_text = message.get("content", "")
                    break  # Thoát vòng lặp ngay sau khi tìm thấy

        # Tạo dữ liệu yêu cầu
        payload = {
            "text": input_text,
            "agent_id": self.agent_id,
            "conversation_id": session_id,  # Dùng session_id làm conversation_id
        }
        # Thiết lập header cho yêu cầu
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Gửi yêu cầu POST
        with requests.post(self.api_url, json=payload, headers=headers) as response:
            # Kiểm tra yêu cầu có thành công không
            response.raise_for_status()

            # Phân tích dữ liệu trả về
            data = response.json()
        speech = (
            data.get("response", {})
            .get("speech", {})
            .get("plain", {})
            .get("speech", "")
        )

        # Trả về nội dung đã tạo
        if speech:
            yield speech
        else:
            logger.bind(tag=TAG).warning("Dữ liệu API trả về không có nội dung speech")

    def response_with_functions(self, session_id, dialogue, functions=None):
        logger.bind(tag=TAG).error(
            f"Home Assistant không hỗ trợ gọi hàm (function call), khuyến nghị sử dụng phương thức nhận diện ý định khác"
        )
