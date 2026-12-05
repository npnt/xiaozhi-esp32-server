import time
import json
import uuid
import random
import asyncio
from typing import TYPE_CHECKING
from config.logger import setup_logging

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.dialogue import Message
from core.utils.util import audio_to_data, audio_file_to_wav_bytes
from core.providers.tts.dto.dto import SentenceType
from core.utils.wakeup_word import WakeupWordsConfig
from core.handle.sendAudioHandle import sendAudioMessage, send_tts_message
from core.utils.util import remove_punctuation_and_length, opus_datas_to_wav_bytes
from core.providers.tools.device_mcp import (
    MCPClient,
    send_mcp_initialize_message,
    send_mcp_tools_list_request,
)

TAG = __name__
_wakeup_logger = setup_logging()

WAKEUP_CONFIG = {
    "refresh_time": 10,
    "responses": [
        "Tôi luôn ở đây, mời bạn nói.",
        "Có mặt đây ạ, bạn cứ căn dặn bất cứ lúc nào.",
        "Tới đây tới đây, hãy cho tôi biết nhé.",
        "Mời bạn nói, tôi đang lắng nghe.",
        "Mời bạn nói, tôi đã sẵn sàng.",
        "Mời bạn đưa ra yêu cầu nhé.",
        "Tôi đang chăm chú lắng nghe, mời bạn nói.",
        "Xin hỏi bạn cần giúp đỡ gì ạ?",
        "Tôi ở đây, đang chờ lệnh của bạn.",
    ],
}

# Tạo trình quản lý cấu hình từ đánh thức toàn cục
wakeup_words_config = WakeupWordsConfig()

# Khóa để ngăn gọi đồng thời wakeupWordsResponse
_wakeup_response_lock = asyncio.Lock()


async def handleHelloMessage(conn: "ConnectionHandler", msg_json):
    """Xử lý thông điệp hello"""
    audio_params = msg_json.get("audio_params")
    if audio_params:
        format = audio_params.get("format")
        conn.logger.bind(tag=TAG).debug(f"Định dạng âm thanh client: {format}")
        conn.audio_format = format
        conn.welcome_msg["audio_params"] = audio_params
    features = msg_json.get("features")
    if features:
        conn.logger.bind(tag=TAG).debug(f"Tính năng client: {features}")
        conn.features = features
        if features.get("mcp"):
            conn.logger.bind(tag=TAG).debug("Client hỗ trợ MCP")
            conn.mcp_client = MCPClient()
        if features.get("aec"):
            conn.logger.bind(tag=TAG).debug("Client đã bật AEC phía máy chủ")
            conn.client_aec = True

    await conn.websocket.send(json.dumps(conn.welcome_msg))

    # The device waits for the server hello before processing MCP messages.
    if features and features.get("mcp"):
        asyncio.create_task(send_mcp_initialize_message(conn))
        # Gửi trước tools/list đồng thời để các khung dữ liệu đến client trước luồng audio
        asyncio.create_task(send_mcp_tools_list_request(conn))


async def checkWakeupWords(conn: "ConnectionHandler", text):
    enable_wakeup_words_response_cache = conn.config[
        "enable_wakeup_words_response_cache"
    ]

    # Chờ khởi tạo tts, tối đa 3 giây
    start_time = time.time()
    while time.time() - start_time < 3:
        if conn.tts:
            break
        await asyncio.sleep(0.1)
    else:
        return False

    if not enable_wakeup_words_response_cache:
        return False

    _, filtered_text = remove_punctuation_and_length(text)
    if filtered_text not in conn.config.get("wakeup_words"):
        return False

    conn.just_woken_up = True
    await send_tts_message(conn, "start")

    # Lấy âm sắc hiện tại
    voice = getattr(conn.tts, "voice", "default")
    if not voice:
        voice = "default"

    # Lấy cấu hình phản hồi từ đánh thức
    response = wakeup_words_config.get_wakeup_response(voice)
    if not response or not response.get("file_path"):
        response = {
            "voice": "default",
            "file_path": "config/assets/wakeup_words_short.wav",
            "time": 0,
            "text": "Tôi ở đây nè!",
        }

    # Lấy dữ liệu âm thanh
    opus_packets = await audio_to_data(response.get("file_path"), use_cache=True)
    # Phát phản hồi từ đánh thức
    conn.client_abort = False

    # Coi phản hồi từ đánh thức là phiên mới, tạo sentence_id mới để đảm bảo đặt lại bộ điều khiển luồng
    conn.sentence_id = str(uuid.uuid4().hex)

    # Bổ sung hội thoại
    conn.dialogue.put(Message(role="assistant", content=response.get("text")))
    conn.logger.bind(tag=TAG).info(f"Phát phản hồi từ đánh thức: {response.get('text')}")

    await sendAudioMessage(conn, SentenceType.FIRST, opus_packets, response.get("text"))
    asyncio.create_task(_finish_wakeup_reply(conn))

    # Kiểm tra xem có cần cập nhật phản hồi từ đánh thức không
    if time.time() - response.get("time", 0) > WAKEUP_CONFIG["refresh_time"]:
        if not _wakeup_response_lock.locked():
            asyncio.create_task(wakeupWordsResponse(conn))
    return True


async def _finish_wakeup_reply(conn: "ConnectionHandler"):
    """Đợi hàng đợi âm thanh trống rồi mới gửi stop (thứ tự: toàn bộ khung âm thanh -> stop), không chặn vòng lặp nhận"""
    try:
        await sendAudioMessage(conn, SentenceType.LAST, [], None)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Hoàn tất phản hồi từ đánh thức thất bại: {e}")


async def wakeupWordsResponse(conn: "ConnectionHandler"):
    if not conn.tts:
        return

    try:
        # Thử lấy khóa, nếu không lấy được thì quay lại
        if not await _wakeup_response_lock.acquire():
            return

        # Chọn ngẫu nhiên một phản hồi từ danh sách phản hồi định sẵn
        result = random.choice(WAKEUP_CONFIG["responses"])
        if not result or len(result) == 0:
            return

        # Tạo âm thanh TTS
        tts_result = await asyncio.to_thread(conn.tts.to_tts, result)
        if not tts_result:
            return

        # Lấy âm sắc hiện tại
        voice = getattr(conn.tts, "voice", "default")

        # Âm thanh TTS giữ lại là đường dẫn tệp thay vì khung Opus: chuyển trực tiếp sang wav theo tần số lấy mẫu đích, bỏ qua chuyển đổi Opus gây suy hao
        if isinstance(tts_result, str):
            wav_bytes = await asyncio.to_thread(
                audio_file_to_wav_bytes, tts_result, conn.sample_rate
            )
        else:
            wav_bytes = opus_datas_to_wav_bytes(tts_result, sample_rate=conn.sample_rate)
        file_path = wakeup_words_config.generate_file_path(voice)
        with open(file_path, "wb") as f:
            f.write(wav_bytes)
        # Cập nhật cấu hình
        wakeup_words_config.update_wakeup_response(voice, file_path, result)
        # Sau khi ghi đè tệp, mtime thay đổi làm mất hiệu lực bộ nhớ đệm cũ; mã hóa trước tệp mới ngay tại đây,
        # lần đánh thức tiếp theo sẽ trúng bộ nhớ đệm trực tiếp, không tốn chi phí mã hóa trên luồng phản hồi đánh thức
        await audio_to_data(file_path, use_cache=True)
    finally:
        # Đảm bảo giải phóng khóa trong mọi trường hợp
        if _wakeup_response_lock.locked():
            _wakeup_response_lock.release()


async def preheat_wakeup_audio_cache():
    """Làm nóng trước bộ nhớ đệm mã hóa âm thanh từ đánh thức khi khởi động tiến trình

    Tính toán sẵn một lần kết quả mã hóa Opus cho wakeup_words/{voice}.wav và đưa vào cache toàn cục,
    mỗi kết nối tiếp theo sẽ dùng trực tiếp, tiết kiệm hàng trăm mili-giây chi phí wav -> PCM -> Opus.
    """
    # Khi khởi động tiến trình, tts chưa được khởi tạo nên chưa lấy được conn.tts.voice, làm nóng theo danh sách fallback phổ biến
    preheat_voices = ["default", "female-shaonv", "male-qn-jingying"]
    fallback_path = "config/assets/wakeup_words_short.wav"
    for voice in preheat_voices:
        file_path = fallback_path
        try:
            response = wakeup_words_config.get_wakeup_response(voice)
            if response and response.get("file_path"):
                file_path = response["file_path"]
            await audio_to_data(file_path, use_cache=True)
        except Exception as e:
            _wakeup_logger.bind(tag=TAG).warning(
                f"Làm nóng trước voice={voice} thất bại: {e}"
            )
