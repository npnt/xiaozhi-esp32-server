import os
import re
import math
import uuid
import queue
import asyncio
import threading
import traceback

from core.utils import p3
from datetime import datetime
from core.utils import textUtils
from typing import Callable, Any, Optional
from abc import ABC, abstractmethod
from config.logger import setup_logging
from core.utils import opus_encoder_utils
from core.utils.tts import MarkdownCleaner, convert_percentage_to_range
from core.utils.output_counter import add_device_output
from core.handle.reportHandle import enqueue_tts_report
from core.handle.sendAudioHandle import sendAudioMessage
from core.utils.util import (
    audio_bytes_to_data_stream,
    audio_to_data_stream,
    clean_tool_call_json,
)
from core.providers.tts.dto.dto import (
    TTSMessageDTO,
    SentenceType,
    ContentType,
    InterfaceType,
)

TAG = __name__
logger = setup_logging()


class TTSProviderBase(ABC):
    def __init__(self, config, delete_audio_file):
        self.interface_type = InterfaceType.NON_STREAM
        self.conn = None
        self.delete_audio_file = delete_audio_file
        self.audio_file_type = "wav"
        self.output_file = config.get("output_dir", "tmp/")
        self.tts_timeout = float(config.get("tts_timeout", 15))
        if not math.isfinite(self.tts_timeout) or self.tts_timeout <= 0:
            raise ValueError("tts_timeout must be a positive finite number")
        self.tts_text_queue = queue.Queue()
        self.tts_audio_queue = queue.Queue()
        self.tts_audio_first_sentence = True
        self.before_stop_play_files = []
        self.report_on_last = False
        # Ánh xạ từ sentence_id sang văn bản, dùng cho TTS dạng stream lấy đúng văn bản phụ đề
        self._sentence_text_map = {}
        # Nạp từ thay thế để thay thế một lần bằng biểu thức chính quy
        raw_words = config.get("correct_words", [])
        self.correct_words = {}
        for item in raw_words:
            parts = item.split("|", 1)
            if len(parts) == 2:
                self.correct_words[parts[0]] = parts[1]
        # Xây dựng biểu thức chính quy, ưu tiên khớp dài nhất (sắp xếp rồi escape và ghép lại)
        if self.correct_words:
            # Sắp xếp theo độ dài key giảm dần, từ dài khớp trước để tránh bị từ ngắn gây nhiễu cục bộ
            sorted_keys = sorted(self.correct_words.keys(), key=len, reverse=True)
            pattern_str = "|".join(re.escape(k) for k in sorted_keys)
            self._correct_words_pattern = re.compile(pattern_str)
            # Xây dựng regex thay thế ngược để khôi phục văn bản đã thay thế do dịch vụ TTS trả về thành văn bản gốc (hiển thị phụ đề)
            reverse_map = {v: k for k, v in self.correct_words.items()}
            sorted_reverse_keys = sorted(reverse_map.keys(), key=len, reverse=True)
            reverse_pattern_str = "|".join(re.escape(k) for k in sorted_reverse_keys)
            self._reverse_words_pattern = re.compile(reverse_pattern_str)
            self._reverse_words_map = reverse_map
            # Cửa sổ trượt dạng stream: từ điển từ thay thế nhóm theo ký tự đầu để tra cứu nhanh
            self._words_by_first_char = {}
            for key in sorted_keys:  # Dùng danh sách keys đã sắp xếp giảm dần theo độ dài để đảm bảo từ dài khớp trước
                first_char = key[0] if key else ""
                if first_char not in self._words_by_first_char:
                    self._words_by_first_char[first_char] = []
                self._words_by_first_char[first_char].append(key)
        else:
            self._correct_words_pattern = None
            self._reverse_words_pattern = None
            self._reverse_words_map = None

        # Cửa sổ trượt dạng stream: văn bản đệm đang chờ khớp
        self._pending_prefix = ""
        self.tts_text_buff = []
        self.punctuations = (
            "。",
            "？",
            "?",
            "！",
            "!",
            "；",
            ";",
            "：",
            ",",
            ".",
            "\n",
        )
        self.first_sentence_punctuations = (
            "，",
            "~",
            "、",
            ",",
            "。",
            "？",
            "?",
            "！",
            "!",
            "；",
            ";",
            "：",
            ".",
            "\n",
        )
        self.tts_stop_request = False
        self.processed_chars = 0
        self.is_first_sentence = True

    def generate_filename(self, extension=".wav"):
        return os.path.join(
            self.output_file,
            f"tts-{datetime.now().date()}@{uuid.uuid4().hex}{extension}",
        )

    def handle_opus(self, opus_data: bytes):
        logger.bind(tag=TAG).debug(f"Số khung hình đẩy vào hàng đợi~~ {len(opus_data)}")
        self.tts_audio_queue.put((SentenceType.MIDDLE, opus_data, None, getattr(self, 'current_sentence_id', None)))

    def handle_audio_file(self, file_audio: bytes, text):
        self.before_stop_play_files.append((file_audio, text))

    def to_tts_stream(self, text, opus_handler: Callable[[bytes], None] = None) -> None:
        # Làm sạch tool call JSON và Markdown
        text = clean_tool_call_json(text)
        original_text = text
        text = MarkdownCleaner.clean_markdown(text)
        if not text or not text.strip():
            return None
        # Dùng regex thay thế một lần để tránh duyệt lặp và lỗi khớp một phần
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
        max_repeat_time = 5
        if self.delete_audio_file:
            # Với trường hợp cần xóa tệp, chuyển trực tiếp thành dữ liệu âm thanh
            while max_repeat_time > 0:
                try:
                    audio_bytes = asyncio.run(self.text_to_speak(text, None))
                    if audio_bytes:
                        # Dùng văn bản gốc để hiển thị/báo cáo
                        self.tts_audio_queue.put((SentenceType.FIRST, None, original_text, getattr(self, 'current_sentence_id', None)))
                        audio_bytes_to_data_stream(
                            audio_bytes,
                            file_type=self.audio_file_type,
                            is_opus=True,
                            callback=opus_handler,
                            sample_rate=self.conn.sample_rate,
                            opus_encoder=self.opus_encoder,
                        )
                        break
                    else:
                        max_repeat_time -= 1
                except Exception as e:
                    logger.bind(tag=TAG).warning(
                        f"Tạo giọng nói thất bại lần {5 - max_repeat_time + 1}: {original_text}, lỗi: {e}"
                    )
                    max_repeat_time -= 1
            if max_repeat_time > 0:
                logger.bind(tag=TAG).info(
                    f"Tạo giọng nói thành công: {original_text}, đã thử lại {5 - max_repeat_time} lần"
                )
            else:
                logger.bind(tag=TAG).error(
                    f"Tạo giọng nói thất bại: {original_text}, vui lòng kiểm tra mạng hoặc dịch vụ có bình thường không"
                )
            return None
        else:
            tmp_file = self.generate_filename()
            try:
                while not os.path.exists(tmp_file) and max_repeat_time > 0:
                    try:
                        asyncio.run(self.text_to_speak(text, tmp_file))
                    except Exception as e:
                        logger.bind(tag=TAG).warning(
                            f"Tạo giọng nói thất bại lần {5 - max_repeat_time + 1}: {original_text}, lỗi: {e}"
                        )
                        # Thực thi chưa thành công, xóa tệp
                        if os.path.exists(tmp_file):
                            os.remove(tmp_file)
                        max_repeat_time -= 1

                if max_repeat_time > 0:
                    logger.bind(tag=TAG).info(
                        f"Tạo giọng nói thành công: {original_text}:{tmp_file}, đã thử lại {5 - max_repeat_time} lần"
                    )
                else:
                    logger.bind(tag=TAG).error(
                        f"Tạo giọng nói thất bại: {original_text}, vui lòng kiểm tra mạng hoặc dịch vụ có bình thường không"
                    )
                self.tts_audio_queue.put((SentenceType.FIRST, None, original_text, getattr(self, 'current_sentence_id', None)))
                self._process_audio_file_stream(tmp_file, callback=opus_handler)
            except Exception as e:
                logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
                return None
    
    def to_tts(self, text):
        # Giữ lại văn bản gốc để ghi log/hiển thị
        original_text = text
        text = MarkdownCleaner.clean_markdown(text)
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
        max_repeat_time = 5
        if self.delete_audio_file:
            # Với trường hợp cần xóa tệp, chuyển trực tiếp thành dữ liệu âm thanh
            while max_repeat_time > 0:
                try:
                    audio_bytes = asyncio.run(self.text_to_speak(text, None))
                    if audio_bytes:
                        audio_datas = []
                        audio_bytes_to_data_stream(
                            audio_bytes,
                            file_type=self.audio_file_type,
                            is_opus=True,
                            callback=lambda data: audio_datas.append(data),
                            sample_rate=self.conn.sample_rate,
                        )
                        return audio_datas
                    else:
                        max_repeat_time -= 1
                except Exception as e:
                    logger.bind(tag=TAG).warning(
                        f"Tạo giọng nói thất bại lần {5 - max_repeat_time + 1}: {original_text}, lỗi: {e}"
                    )
                    max_repeat_time -= 1
            if max_repeat_time > 0:
                logger.bind(tag=TAG).info(
                    f"Tạo giọng nói thành công: {original_text}, đã thử lại {5 - max_repeat_time} lần"
                )
            else:
                logger.bind(tag=TAG).error(
                    f"Tạo giọng nói thất bại: {original_text}, vui lòng kiểm tra mạng hoặc dịch vụ có bình thường không"
                )
            return None
        else:
            tmp_file = self.generate_filename()
            try:
                while not os.path.exists(tmp_file) and max_repeat_time > 0:
                    try:
                        asyncio.run(self.text_to_speak(text, tmp_file))
                    except Exception as e:
                        logger.bind(tag=TAG).warning(
                            f"Tạo giọng nói thất bại lần {5 - max_repeat_time + 1}: {original_text}, lỗi: {e}"
                        )
                        # Thực thi chưa thành công, xóa tệp
                        if os.path.exists(tmp_file):
                            os.remove(tmp_file)
                        max_repeat_time -= 1

                if max_repeat_time > 0:
                    logger.bind(tag=TAG).info(
                        f"Tạo giọng nói thành công: {original_text}:{tmp_file}, đã thử lại {5 - max_repeat_time} lần"
                    )
                else:
                    logger.bind(tag=TAG).error(
                        f"Tạo giọng nói thất bại: {original_text}, vui lòng kiểm tra mạng hoặc dịch vụ có bình thường không"
                    )

                return tmp_file
            except Exception as e:
                logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
                return None

    @abstractmethod
    async def text_to_speak(self, text, output_file):
        pass

    def audio_to_pcm_data_stream(
        self, audio_file_path, callback: Callable[[Any], Any] = None
    ):
        """Chuyển đổi tệp âm thanh sang mã hóa PCM"""
        return audio_to_data_stream(audio_file_path, is_opus=False, callback=callback, sample_rate=self.conn.sample_rate, opus_encoder=None)

    def audio_to_opus_data_stream(
        self, audio_file_path, callback: Callable[[Any], Any] = None
    ):
        """Chuyển đổi tệp âm thanh sang mã hóa Opus"""
        return audio_to_data_stream(audio_file_path, is_opus=True, callback=callback, sample_rate=self.conn.sample_rate, opus_encoder=self.opus_encoder)

    def tts_one_sentence(
        self,
        conn,
        content_type,
        content_detail=None,
        content_file=None,
        sentence_id=None,
    ):
        """Gửi một câu"""
        if not sentence_id:
            if conn.sentence_id:
                sentence_id = conn.sentence_id
            else:
                sentence_id = str(uuid.uuid4().hex)
                conn.sentence_id = sentence_id
        if content_detail:
            if "handle_exit_intent" in content_detail:
                if hasattr(conn, "close_after_chat") and not conn.close_after_chat:
                    conn.close_after_chat = True
            content_detail = clean_tool_call_json(content_detail)
            if not content_detail or not content_detail.strip():
                return
        else:
            return

        # Phân đoạn văn bản cho một câu đơn
        segments = re.split(r"([。！？!?；;\n])", content_detail)
        for seg in segments:
            self.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=sentence_id,
                    sentence_type=SentenceType.MIDDLE,
                    content_type=content_type,
                    content_detail=seg,
                    content_file=content_file,
                )
            )

    async def open_audio_channels(self, conn):
        self.conn = conn

        # Tạo bộ mã hóa theo sample_rate của conn; nếu lớp con đã tạo thì không ghi đè (API IndexTTS trả về 24kHz - chờ xử lý lấy mẫu lại)
        if not hasattr(self, 'opus_encoder') or self.opus_encoder is None:
            self.opus_encoder = opus_encoder_utils.OpusEncoderUtils(
                sample_rate=conn.sample_rate, channels=1, frame_size_ms=60
            )

        # Luồng tiêu thụ TTS
        self.tts_priority_thread = threading.Thread(
            target=self.tts_text_priority_thread, daemon=True
        )
        self.tts_priority_thread.start()

        # Luồng tiêu thụ phát âm thanh
        self.audio_play_priority_thread = threading.Thread(
            target=self._audio_play_priority_thread, daemon=True
        )
        self.audio_play_priority_thread.start()

    def store_tts_text(self, sentence_id, text):
        """Lưu văn bản tương ứng với sentence_id được chỉ định, dùng cho TTS dạng stream lấy đúng văn bản phụ đề

        Args:
            sentence_id: ID phiên
            text: Văn bản cần lưu
        """
        if sentence_id and text:
            self._sentence_text_map[sentence_id] = text
            # Chỉ giữ lại 5 mục gần nhất để tránh rò rỉ bộ nhớ
            if len(self._sentence_text_map) > 5:
                oldest = next(iter(self._sentence_text_map))
                del self._sentence_text_map[oldest]

    def get_tts_text(self, sentence_id):
        """Lấy văn bản tương ứng với sentence_id được chỉ định

        Args:
            sentence_id: ID phiên

        Returns:
            str: Văn bản tương ứng, trả về None nếu không tồn tại
        """
        return self._sentence_text_map.get(sentence_id)

    def clear_tts_text(self, sentence_id):
        """Xóa văn bản của sentence_id được chỉ định

        Args:
            sentence_id: ID phiên
        """
        if sentence_id in self._sentence_text_map:
            del self._sentence_text_map[sentence_id]

    def _restore_original_text(self, text):
        if not self._reverse_words_pattern or not text:
            return text
        return self._reverse_words_pattern.sub(
            lambda m: self._reverse_words_map[m.group(0)], text
        )

    # Mặc định ở đây là cách xử lý không theo luồng
    # Vui lòng ghi đè ở lớp con cho cách xử lý dạng stream
    def tts_text_priority_thread(self):
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)
                if self.conn.client_abort:
                    logger.bind(tag=TAG).info("Nhận được tín hiệu ngắt, dừng luồng xử lý văn bản TTS")
                    continue
                # Lọc thông điệp cũ: kiểm tra sentence_id có khớp không
                if message.sentence_id != self.conn.sentence_id:
                    continue
                if message.sentence_type == SentenceType.FIRST:
                    self.current_sentence_id = message.sentence_id
                    self.tts_stop_request = False
                    self.processed_chars = 0
                    self.tts_text_buff = []
                    self.is_first_sentence = True
                    self.tts_audio_first_sentence = True
                elif ContentType.TEXT == message.content_type:
                    detail = message.content_detail or ""
                    if "handle_exit_intent" in detail:
                        if hasattr(self.conn, "close_after_chat") and not self.conn.close_after_chat:
                            self.conn.close_after_chat = True
                    clean_detail = clean_tool_call_json(detail)
                    if clean_detail:
                        self.tts_text_buff.append(clean_detail)
                        segment_text = self._get_segment_text()
                        if segment_text:
                            self.to_tts_stream(segment_text, opus_handler=self.handle_opus)
                elif ContentType.FILE == message.content_type:
                    self._process_remaining_text_stream(opus_handler=self.handle_opus)
                    tts_file = message.content_file
                    if tts_file and os.path.exists(tts_file):
                        self._process_audio_file_stream(
                            tts_file, callback=self.handle_opus
                        )
                if message.sentence_type == SentenceType.LAST:
                    self._process_remaining_text_stream(opus_handler=self.handle_opus)
                    self.tts_audio_queue.put(
                        (message.sentence_type, [], message.content_detail, message.sentence_id)
                    )

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Xử lý văn bản TTS thất bại: {str(e)}, loại: {type(e).__name__}, stack: {traceback.format_exc()}"
                )
                continue

    def _audio_play_priority_thread(self):
        # Danh sách văn bản và âm thanh cần báo cáo
        enqueue_text = None
        enqueue_audio = []
        while not self.conn.stop_event.is_set():
            text = None
            try:
                try:
                    item = self.tts_audio_queue.get(timeout=0.1)
                    if len(item) == 4:
                        sentence_type, audio_datas, text, sentence_id = item
                    else:
                        sentence_type, audio_datas, text = item
                        sentence_id = None
                except queue.Empty:
                    if self.conn.stop_event.is_set():
                        break
                    continue

                if self.conn.client_abort:
                    logger.bind(tag=TAG).debug("Nhận được tín hiệu ngắt, bỏ qua dữ liệu âm thanh hiện tại")
                    enqueue_text, enqueue_audio = None, []
                    continue

                # Báo cáo khi nhận được phần bắt đầu văn bản tiếp theo hoặc khi kết thúc phiên
                if sentence_type is not SentenceType.MIDDLE:
                    if self.report_on_last:
                        # Chế độ tích lũy: áp dụng cho TTS chỉ có một luồng giọng nói trong suốt phiên (như seed-tts-2.0)
                        # Ở FIRST chỉ ghi nhận văn bản, âm thanh tiếp tục tích lũy, chỉ báo cáo gộp tại LAST
                        if text:
                            enqueue_text = text
                        if sentence_type == SentenceType.LAST:
                            enqueue_tts_report(self.conn, enqueue_text, enqueue_audio)
                            enqueue_audio = []
                            enqueue_text = None
                    else:
                        # Chế độ không tích lũy: báo cáo riêng từng câu
                        if enqueue_text is not None:
                            enqueue_tts_report(self.conn, enqueue_text, enqueue_audio)
                        enqueue_audio = []
                        enqueue_text = text

                # Thu thập dữ liệu âm thanh để báo cáo
                if isinstance(audio_datas, bytes):
                    enqueue_audio.append(audio_datas)

                # Gửi âm thanh
                future = asyncio.run_coroutine_threadsafe(
                    sendAudioMessage(self.conn, sentence_type, audio_datas, text, sentence_id),
                    self.conn.loop,
                )
                future.result()

                # Ghi nhận đầu ra và báo cáo
                if self.conn.max_output_size > 0 and text:
                    add_device_output(self.conn.headers.get("device-id"), len(text))

            except Exception as e:
                logger.bind(tag=TAG).error(f"audio_play_priority_thread: {text} {e}")

    async def start_session(self, session_id):
        pass

    async def finish_session(self, session_id):
        pass

    async def close(self):
        """Phương thức giải phóng tài nguyên"""
        self._sentence_text_map.clear()
        if hasattr(self, "ws") and self.ws:
            await self.ws.close()

    # Dấu ngoặc kép đóng/ngoặc đóng và các ký hiệu mở tương ứng
    _QUOTE_PAIRS = (
        ("「", "」"),
        ("『", "』"),
        ("“", "”"),
        ('"', '"'),
        ("（", "）"),
        ("《", "》"),
        ("«", "»"),
        ("„", "“"),
        ("【", "】"),
        ("〈", "〉"),
        ("［", "］"),
        ("[", "]"),
    )
    # Lưu ý: “ (U+201C) có hai nghĩa: trong tiếng Trung là dấu mở ngoặc kép (tương ứng ”),
    # còn trong tiếng Đức „…“ lại là dấu đóng ngoặc kép; khi xung đột thì phương pháp đếm không thể xử lý cả hai,
    # việc tách câu tiếng Đức chỉ có thể xử lý thận trọng theo nguyên tắc "chưa cân bằng thì hoãn lại" (cuối cùng do flush xử lý nốt).
    _CLOSERS = '」』”》）"»“】〉］]'
    _QUOTE_CHARS = "".join(ch for pair in _QUOTE_PAIRS for ch in pair)

    @classmethod
    def _quote_safe_cut(cls, text: str, pos: int, punctuations) -> int:
        """Tránh cắt bên trong dấu ngoặc kép (ví dụ 「わぁ！」って / “好！”他说).

        Đem theo luôn dấu ngoặc kép đóng và dấu câu cuối câu đứng ngay sau vị trí ứng viên; nếu vị trí ứng viên nằm trong ngoặc kép chưa đóng,
        hoặc câu vẫn tiếp tục sau dấu ngoặc kép đóng, thì hoãn sang dấu câu tiếp theo; nếu đều không an toàn thì trả về -1 để chờ thêm văn bản.
        """
        if not any(ch in cls._QUOTE_CHARS for ch in text):
            # Toàn văn bản không chứa ngoặc kép/ngoặc đơn: không có dấu ngoặc chưa đóng, không cần mang theo dấu đóng, vị trí ứng viên chắc chắn an toàn
            return pos
        candidates = [pos] + [
            i for i, ch in enumerate(text) if i > pos and ch in punctuations
        ]
        for candidate in candidates:
            end = candidate + 1
            carried_closer = False
            while end < len(text) and (
                text[end] in cls._CLOSERS or text[end] in punctuations
            ):
                if text[end] in cls._CLOSERS:
                    carried_closer = True
                end += 1
            segment = text[:end]
            # Dấu ngoặc kép có cặp mở/đóng khác nhau (「」...) kiểm tra bằng hiệu số đếm; dấu giống nhau hai đầu (") kiểm tra bằng tính chẵn lẻ
            balanced = True
            for opener, closer in cls._QUOTE_PAIRS:
                n_open = segment.count(opener)
                if opener == closer:
                    if n_open % 2:
                        balanced = False
                        break
                elif n_open > segment.count(closer):
                    balanced = False
                    break
            if not balanced:
                continue
            if carried_closer and (end == len(text) or not text[end].isspace()):
                # Câu vẫn tiếp tục sau dấu ngoặc kép đóng (ví dụ 「…」って, “…”他说), hoặc tạm thời chưa thấy phần sau
                continue
            return end - 1
        return -1

    def _get_segment_text_old(self) -> Optional[str]:
        # Gộp toàn bộ văn bản hiện có và xử lý phần chưa tách
        full_text = "".join(self.tts_text_buff)
        current_text = full_text[self.processed_chars :]  # Bắt đầu từ vị trí chưa xử lý
        last_punct_pos = -1

        # Chọn tập dấu câu khác nhau tùy theo có phải câu đầu tiên hay không
        punctuations_to_use = (
            self.first_sentence_punctuations
            if self.is_first_sentence
            else self.punctuations
        )

        # Lấy vị trí sớm nhất trong các vị trí xuất hiện cuối cùng của mỗi loại dấu câu làm điểm cắt (tương đương rfind từng loại rồi lấy min)
        last_seen = {}
        for i, ch in enumerate(current_text):
            if ch in punctuations_to_use:
                last_seen[ch] = i
        last_punct_pos = min(last_seen.values(), default=-1)

        cut_pos = -1
        if last_punct_pos != -1:
            cut_pos = self._quote_safe_cut(
                current_text, last_punct_pos, punctuations_to_use
            )
        if cut_pos != -1:
            segment_text_raw = current_text[: cut_pos + 1]
            segment_text = textUtils.get_string_no_punctuation_or_emoji(
                segment_text_raw
            )
            self.processed_chars += len(segment_text_raw)  # Cập nhật vị trí ký tự đã xử lý

            # Nếu là câu đầu tiên, sau khi tìm thấy dấu phẩy đầu tiên thì đặt cờ thành False
            if self.is_first_sentence:
                self.is_first_sentence = False

            return segment_text
        elif self.tts_stop_request and current_text:
            segment_text = current_text
            self.is_first_sentence = True  # Đặt lại cờ
            return segment_text
        else:
            return None

    def _get_segment_text(self) -> Optional[str]:
        # Gộp toàn bộ văn bản hiện có và xử lý phần chưa tách
        full_text = "".join(self.tts_text_buff)
        current_text = full_text[self.processed_chars :]
        if not current_text:
            return None

        min_soft_chars = 45
        max_chars = 85

        strong_puncts = (".", "!", "?", "…", "。", "！", "？", "\n")
        soft_puncts = (",", "，", "、", "~", ";", "；", "：")

        cut_pos = -1

        # 1. Tìm dấu kết thúc câu mạnh sớm nhất có thể
        strong_seen = {}
        for i, ch in enumerate(current_text):
            if ch in strong_puncts:
                strong_seen[ch] = i
        last_strong_pos = min(strong_seen.values(), default=-1)

        if last_strong_pos != -1:
            cut_pos = self._quote_safe_cut(
                current_text, last_strong_pos, strong_puncts
            )

        # 2. Nếu chưa có dấu kết thúc câu mạnh và độ dài >= min_soft_chars,
        # tìm dấu ngắt nghỉ mềm gần nhất trong khoảng [min_soft_chars .. min(len-1, max_chars)]
        if cut_pos == -1 and len(current_text) >= min_soft_chars:
            search_end = min(len(current_text) - 1, max_chars)
            for i in range(min_soft_chars, search_end + 1):
                if current_text[i] in soft_puncts:
                    safe_idx = self._quote_safe_cut(
                        current_text, i, soft_puncts + strong_puncts
                    )
                    if safe_idx != -1:
                        cut_pos = safe_idx
                        break

        # 3. Nếu đoạn đã vượt max_chars mà vẫn chưa cắt được, ngắt tại khoảng trắng hoặc cứng tại max_chars
        if cut_pos == -1 and len(current_text) >= max_chars:
            for i in range(max_chars, min_soft_chars - 1, -1):
                if i < len(current_text) and current_text[i].isspace():
                    cut_pos = i
                    break
            if cut_pos == -1:
                cut_pos = max_chars - 1

        if cut_pos != -1:
            segment_text_raw = current_text[: cut_pos + 1]
            segment_text = textUtils.get_string_no_punctuation_or_emoji(
                segment_text_raw
            )
            self.processed_chars += len(segment_text_raw)

            if self.is_first_sentence:
                self.is_first_sentence = False

            return segment_text
        elif self.tts_stop_request and current_text:
            segment_text = current_text
            self.is_first_sentence = True
            return segment_text
        else:
            return None

    def _process_audio_file_stream(
        self, tts_file, callback: Callable[[Any], Any]
    ) -> None:
        """Xử lý tệp âm thanh và chuyển đổi sang định dạng chỉ định

        Args:
            tts_file: Đường dẫn tệp âm thanh
            callback: Hàm xử lý tệp
        """
        if tts_file.endswith(".p3"):
            p3.decode_opus_from_file_stream(tts_file, callback=callback)
        elif self.conn.audio_format == "pcm":
            self.audio_to_pcm_data_stream(tts_file, callback=callback)
        else:
            self.audio_to_opus_data_stream(tts_file, callback=callback)

        if (
            self.delete_audio_file
            and tts_file is not None
            and os.path.exists(tts_file)
            and tts_file.startswith(self.output_file)
        ):
            os.remove(tts_file)

    def _process_before_stop_play_files(self):
        for audio_datas, text in self.before_stop_play_files:
            self.tts_audio_queue.put((SentenceType.MIDDLE, audio_datas, text, getattr(self, 'current_sentence_id', None)))
        self.before_stop_play_files.clear()
        self.tts_audio_queue.put((SentenceType.LAST, [], None, getattr(self, 'current_sentence_id', None)))

    def _process_remaining_text_stream(
        self, opus_handler: Callable[[bytes], None] = None
    ):
        """Xử lý phần văn bản còn lại và tạo giọng nói

        Returns:
            bool: Có xử lý văn bản thành công hay không
        """
        full_text = "".join(self.tts_text_buff)
        remaining_text = full_text[self.processed_chars :]
        if remaining_text:
            segment_text = textUtils.get_string_no_punctuation_or_emoji(remaining_text)
            if segment_text:
                self.to_tts_stream(segment_text, opus_handler=opus_handler)
                self.processed_chars += len(full_text)
                return True
        return False

    def _apply_percentage_params(self, config):
        """Áp dụng hàng loạt tham số phần trăm theo TTS_PARAM_CONFIG do lớp con định nghĩa"""
        for config_key, attr_name, min_val, max_val, base_val, transform in self.TTS_PARAM_CONFIG:
            if config_key in config:
                val = convert_percentage_to_range(config[config_key], min_val, max_val, base_val)
                setattr(self, attr_name, transform(val) if transform else val)

    def _match_stream_text(self, text):
        """Khớp cửa sổ trượt cho văn bản dạng stream, dùng để xử lý từ thay thế nằm vắt ngang các phân đoạn

        Args:
            text: Đoạn văn bản đầu vào

        Returns:
            tuple: (Danh sách văn bản đã xác nhận, tiền tố còn lại đang chờ khớp)
        """
        if not self.correct_words or not text:
            return [text] if text else [], ""

        result = []
        pending = self._pending_prefix
        i = 0

        while i < len(text):
            char = text[i]

            # Thử xem pending + ký tự hiện tại có khớp với từ thay thế không
            test_text = pending + char

            matched = False
            # Duyệt các từ thay thế có thể khớp
            candidates = self._words_by_first_char.get(pending[0], []) if pending else self._words_by_first_char.get(char, [])
            for key in candidates:
                if test_text == key:
                    # Khớp hoàn toàn, thay thế rồi gửi
                    result.append(self.correct_words[key])
                    pending = ""
                    matched = True
                    break
                elif key.startswith(test_text):
                    # Là tiền tố của từ thay thế, tiếp tục chờ
                    pending = test_text
                    matched = True
                    break

            if matched:
                i += 1
                continue

            # Không khớp với từ dài hơn, nội dung trong pending chắc chắn có thể gửi
            if pending:
                result.append(pending)
                pending = ""

            # Kiểm tra ký tự hiện tại có phải là ký tự đầu của một từ thay thế nào không
            if char in self._words_by_first_char:
                pending = char
            else:
                result.append(char)

            i += 1

        return result, pending

    def reset_stream_state(self):
        """Đặt lại trạng thái xử lý stream, dùng để dọn trạng thái còn sót khi bắt đầu phiên"""
        self._pending_prefix = ""
