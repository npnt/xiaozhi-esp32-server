from abc import ABC, abstractmethod
from typing import List, Dict
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class IntentProviderBase(ABC):
    def __init__(self, config):
        self.config = config

    def set_llm(self, llm):
        self.llm = llm
        # Lấy tên mô hình và thông tin loại
        model_name = getattr(llm, "model_name", str(llm.__class__.__name__))
        # Ghi log chi tiết hơn
        logger.bind(tag=TAG).info(f"Thiết lập LLM nhận diện ý định: {model_name}")

    @abstractmethod
    async def detect_intent(self, conn, dialogue_history: List[Dict], text: str) -> str:
        """
        Phát hiện ý định trong câu nói cuối cùng của người dùng
        Args:
            dialogue_history: Danh sách lịch sử hội thoại, mỗi mục chứa role và content
        Returns:
            Trả về ý định được nhận diện, định dạng:
            - "Tiếp tục trò chuyện"
            - "Kết thúc trò chuyện"
            - "Phát nhạc <tên bài hát>" hoặc "Phát nhạc ngẫu nhiên"
            - "Tra cứu thời tiết <tên địa điểm>" hoặc "Tra cứu thời tiết [vị trí hiện tại]"
        """
        pass
