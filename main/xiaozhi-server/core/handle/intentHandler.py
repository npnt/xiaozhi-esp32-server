import json
import uuid
import asyncio
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.dialogue import Message
from core.providers.tts.dto.dto import ContentType
from core.handle.helloHandle import checkWakeupWords
from plugins_func.register import Action, ActionResponse
from core.handle.sendAudioHandle import send_stt_message
from core.handle.reportHandle import enqueue_tool_report
from core.utils.util import remove_punctuation_and_length
from core.providers.tts.dto.dto import TTSMessageDTO, SentenceType

TAG = __name__


async def handle_user_intent(conn: "ConnectionHandler", text):
    # Tiền xử lý văn bản đầu vào, xử lý định dạng JSON có thể có
    try:
        if text.strip().startswith("{") and text.strip().endswith("}"):
            parsed_data = json.loads(text)
            if isinstance(parsed_data, dict) and "content" in parsed_data:
                text = parsed_data["content"]  # Trích xuất content để phân tích ý định
                conn.current_speaker = parsed_data.get("speaker")  # Giữ thông tin người nói
    except (json.JSONDecodeError, TypeError):
        pass

    # Kiểm tra xem có lệnh thoát rõ ràng không
    _, filtered_text = remove_punctuation_and_length(text)
    if await check_direct_exit(conn, filtered_text):
        return True

    # Kiểm tra xem có phải từ đánh thức không
    if await checkWakeupWords(conn, filtered_text):
        return True

    if conn.intent_type == "function_call":
        # Sử dụng phương thức trò chuyện hỗ trợ function calling, không phân tích ý định nữa
        return False
    # Dùng LLM để phân tích ý định
    intent_result = await analyze_intent_with_llm(conn, text)
    if not intent_result:
        return False
    # Tạo sentence_id khi bắt đầu phiên hội thoại
    conn.sentence_id = str(uuid.uuid4().hex)
    # Xử lý các loại ý định
    return await process_intent_result(conn, intent_result, text)


async def check_direct_exit(conn: "ConnectionHandler", text):
    """Kiểm tra xem có lệnh thoát rõ ràng không"""
    _, text = remove_punctuation_and_length(text)
    cmd_exit = getattr(conn, "cmd_exit", None) or []
    default_exit_cmds = [
        "kết thúc",
        "tạm biệt",
        "thoát",
        "dừng lại",
        "bye bye",
        "tắt máy",
        "nghỉ ngơi đi",
        "退出",
        "关闭",
    ]
    all_cmds = set(cmd_exit).union(default_exit_cmds)
    cleaned_input = text.strip().lower()
    for cmd in all_cmds:
        _, cleaned_cmd = remove_punctuation_and_length(cmd)
        if cleaned_input == cleaned_cmd.strip().lower():
            conn.logger.bind(tag=TAG).info(f"Nhận diện được lệnh thoát rõ ràng: {text}")
            await send_stt_message(conn, text)
            conn.sentence_id = str(uuid.uuid4().hex)
            conn.client_abort = False
            # Gọi handle_exit_intent để chào tạm biệt và thoát phiên đúng quy trình
            from plugins_func.functions.handle_exit_intent import handle_exit_intent
            res = handle_exit_intent(conn)
            farewell_text = res.response if (res and res.response) else "Tạm biệt, chúc bạn cuộc sống vui vẻ!"
            speak_txt(conn, farewell_text)
            return True
    return False


async def analyze_intent_with_llm(conn: "ConnectionHandler", text):
    """Dùng LLM để phân tích ý định người dùng"""
    if not hasattr(conn, "intent") or not conn.intent:
        conn.logger.bind(tag=TAG).warning("Dịch vụ nhận diện ý định chưa được khởi tạo")
        return None

    # Lịch sử hội thoại
    dialogue = conn.dialogue
    try:
        intent_result = await conn.intent.detect_intent(conn, dialogue.dialogue, text)
        return intent_result
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Nhận diện ý định thất bại: {str(e)}")

    return None


async def process_intent_result(
    conn: "ConnectionHandler", intent_result, original_text
):
    """Xử lý kết quả nhận diện ý định"""
    try:
        # Thử phân tích kết quả thành JSON
        intent_data = json.loads(intent_result)

        # Kiểm tra xem có function_call không
        if "function_call" in intent_data:
            # Lấy trực tiếp function_call từ kết quả nhận diện ý định
            conn.logger.bind(tag=TAG).debug(
                f"Phát hiện kết quả ý định định dạng function_call: {intent_data['function_call']['name']}"
            )
            function_name = intent_data["function_call"]["name"]
            if function_name == "continue_chat":
                return False

            if function_name == "result_for_context":
                await send_stt_message(conn, original_text)
                conn.client_abort = False

                def process_context_result():
                    conn.dialogue.put(Message(role="user", content=original_text))

                    from core.utils.current_time import get_current_time_info

                    current_time, today_date, today_weekday, lunar_date = (
                        get_current_time_info()
                    )

                    # Xây dựng prompt cơ bản kèm ngữ cảnh
                    context_prompt = f"""Thời gian hiện tại: {current_time}
                                        Ngày hôm nay: {today_date} ({today_weekday})
                                        Âm lịch hôm nay: {lunar_date}

                                        Vui lòng trả lời câu hỏi của người dùng dựa trên thông tin trên: {original_text}"""

                    # Dùng lệnh gọi bất đồng bộ để tránh chặn vòng lặp sự kiện, ảnh hưởng phát âm thanh của thiết bị khác
                    try:
                        response = asyncio.run_coroutine_threadsafe(
                            conn.intent.replyResult(context_prompt, original_text),
                            conn.loop,
                        ).result()
                    except Exception as e:
                        conn.logger.bind(tag=TAG).error(f"LLM tạo phản hồi thất bại: {e}")
                        response = None
                    if response:
                        speak_txt(conn, response)

                conn.executor.submit(process_context_result)
                return True

            function_args = {}
            if "arguments" in intent_data["function_call"]:
                function_args = intent_data["function_call"]["arguments"]
                if function_args is None:
                    function_args = {}
            # Đảm bảo tham số là chuỗi định dạng JSON
            if isinstance(function_args, dict):
                function_args = json.dumps(function_args)

            function_call_data = {
                "name": function_name,
                "id": str(uuid.uuid4().hex),
                "arguments": function_args,
            }

            await send_stt_message(conn, original_text)
            conn.client_abort = False

            # Chuẩn bị tham số gọi công cụ
            tool_input = {}
            if function_args:
                if isinstance(function_args, str):
                    tool_input = json.loads(function_args) if function_args else {}
                elif isinstance(function_args, dict):
                    tool_input = function_args

            # Báo cáo gọi công cụ
            enqueue_tool_report(conn, function_name, tool_input)

            # Dùng executor để thực thi gọi hàm và xử lý kết quả
            def process_function_call():
                conn.dialogue.put(Message(role="user", content=original_text))
                
                # Thời gian chờ gọi công cụ
                tool_call_timeout = int(conn.config.get("tool_call_timeout", 30))
                # Dùng trình xử lý công cụ thống nhất để xử lý mọi lệnh gọi công cụ
                try:
                    result = asyncio.run_coroutine_threadsafe(
                        conn.func_handler.handle_llm_function_call(
                            conn, function_call_data
                        ),
                        conn.loop,
                    ).result(timeout=tool_call_timeout)
                except Exception as e:
                    conn.logger.bind(tag=TAG).error(f"Gọi công cụ thất bại: {e}")
                    result = ActionResponse(
                        action=Action.ERROR, result="Gọi công cụ quá thời gian chờ, vui lòng thử lại sau nhé", response="Gọi công cụ quá thời gian chờ, vui lòng thử lại sau nhé"
                    )

                # Báo cáo kết quả gọi công cụ
                if result:
                    enqueue_tool_report(conn, function_name, tool_input, str(result.result) if result.result else None, report_tool_call=False)

                    if result.action == Action.RESPONSE:  # Trả lời trực tiếp cho frontend
                        text = result.response
                        if text is not None:
                            speak_txt(conn, text)
                    elif result.action == Action.REQLLM:  # Gọi hàm xong rồi yêu cầu llm tạo phản hồi
                        text = result.result
                        conn.dialogue.put(Message(role="tool", content=text))
                        # Dùng lệnh gọi bất đồng bộ để tránh chặn vòng lặp sự kiện, ảnh hưởng phát âm thanh của thiết bị khác
                        try:
                            llm_result = asyncio.run_coroutine_threadsafe(
                                conn.intent.replyResult(text, original_text),
                                conn.loop,
                            ).result()
                        except Exception as e:
                            conn.logger.bind(tag=TAG).error(f"LLM tạo phản hồi thất bại: {e}")
                            llm_result = text
                        if llm_result is None:
                            llm_result = text
                        speak_txt(conn, llm_result)
                    elif (
                        result.action == Action.NOTFOUND
                        or result.action == Action.ERROR
                    ):
                        text = result.response if result.response else result.result
                        if text is not None:
                            speak_txt(conn, text)
                    elif function_name != "play_music":
                        # For backward compatibility with original code
                        # Lấy chỉ số văn bản mới nhất hiện tại
                        text = result.response
                        if text is None:
                            text = result.result
                        if text is not None:
                            speak_txt(conn, text)

            # Đưa việc thực thi hàm vào thread pool
            conn.executor.submit(process_function_call)
            return True
        return False
    except json.JSONDecodeError as e:
        conn.logger.bind(tag=TAG).error(f"Lỗi khi xử lý kết quả ý định: {e}")
        return False


def speak_txt(conn: "ConnectionHandler", text):
    # Ghi lại ánh xạ văn bản tới sentence_id
    conn.tts.store_tts_text(conn.sentence_id, text)

    conn.tts.tts_text_queue.put(
        TTSMessageDTO(
            sentence_id=conn.sentence_id,
            sentence_type=SentenceType.FIRST,
            content_type=ContentType.ACTION,
        )
    )
    conn.tts.tts_one_sentence(conn, ContentType.TEXT, content_detail=text)
    conn.tts.tts_text_queue.put(
        TTSMessageDTO(
            sentence_id=conn.sentence_id,
            sentence_type=SentenceType.LAST,
            content_type=ContentType.ACTION,
        )
    )
    conn.dialogue.put(Message(role="assistant", content=text))
