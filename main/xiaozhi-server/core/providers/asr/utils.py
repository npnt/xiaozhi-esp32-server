import re
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()

EMOTION_EMOJI_MAP = {
    "HAPPY": "🙂",
    "SAD": "😔",
    "ANGRY": "😡",
    "NEUTRAL": "😶",
    "FEARFUL": "😰",
    "DISGUSTED": "🤢",
    "SURPRISED": "😲",
    "EMO_UNKNOWN": "😶",  # Cảm xúc không xác định mặc định dùng biểu cảm trung tính
}
# EVENT_EMOJI_MAP = {
#     "<|BGM|>": "🎼",
#     "<|Speech|>": "",
#     "<|Applause|>": "👏",
#     "<|Laughter|>": "😀",
#     "<|Cry|>": "😭",
#     "<|Sneeze|>": "🤧",
#     "<|Breath|>": "",
#     "<|Cough|>": "🤧",
# }

def lang_tag_filter(text: str) -> dict:
    """
    Phân tích kết quả nhận diện FunASR, trích xuất các thẻ và nội dung văn bản thuần theo thứ tự

    Args:
        text: Văn bản thô do ASR nhận diện, có thể chứa nhiều loại thẻ

    Returns:
        dict: {"language": "zh", "emotion": "SAD", "emoji": "😔", "content": "你好"} nếu có thẻ,
              {"content": "văn bản thuần"} nếu không có thẻ

    Examples:
        Định dạng đầu ra FunASR: <|ngôn ngữ|><|cảm xúc|><|sự kiện|><|tùy chọn khác|>văn bản gốc
        >>> lang_tag_filter("<|zh|><|SAD|><|Speech|><|withitn|>你好啊，测试测试。")
        {"language": "zh", "emotion": "SAD", "emoji": "😔", "content": "你好啊，测试测试。"}
        >>> lang_tag_filter("<|en|><|HAPPY|><|Speech|><|withitn|>Hello hello.")
        {"language": "en", "emotion": "HAPPY", "emoji": "🙂", "content": "Hello hello."}
        >>> lang_tag_filter("plain text")
        {"content": "plain text"}
    """
    # Trích xuất tất cả các thẻ (theo thứ tự)
    tag_pattern = r"<\|([^|]+)\|>"
    all_tags = re.findall(tag_pattern, text)

    # Loại bỏ tất cả thẻ định dạng <|...|> để lấy văn bản thuần
    clean_text = re.sub(tag_pattern, "", text).strip()
    # SenseVoice đôi khi xuất khoảng trắng theo từ đối với tiếng Nhật v.v. (như "今日 の こと を"), xóa khoảng trắng giữa các ký tự tiếng Trung và tiếng Nhật;
    # Khoảng trắng giữa các từ tiếng Hàn và tiếng Anh không bị ảnh hưởng
    clean_text = re.sub(
        r"(?<=[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60])\s+"
        r"(?=[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60])",
        "",
        clean_text,
    )

    # Giữ cấu trúc trả về nhất quán, tránh việc bên gọi nhầm văn bản thuần thành dictionary khi truy cập.
    if not all_tags:
        return {"content": clean_text}

    # Trích xuất thẻ theo thứ tự cố định của FunASR và trả về dict
    language = all_tags[0] if len(all_tags) > 0 else "zh"
    emotion = all_tags[1] if len(all_tags) > 1 else "NEUTRAL"
    # event = all_tags[2] if len(all_tags) > 2 else "Speech"  # Tạm thời chưa sử dụng thẻ sự kiện

    result = {
        "content": clean_text,
        "language": language,
        "emotion": emotion,
        # "event": event,
    }

    # Thêm ánh xạ emoji
    if emotion in EMOTION_EMOJI_MAP:
        result["emotion"] = EMOTION_EMOJI_MAP[emotion]
    # Tạm thời chưa sử dụng thẻ sự kiện
    # if event in EVENT_EMOJI_MAP:
    #     result["event"] = EVENT_EMOJI_MAP[event]

    return result
