import os
import sys
import unittest
import asyncio
import importlib.abc
import importlib.util
from unittest.mock import MagicMock, AsyncMock, patch

# Ensure server module is in sys.path[0] and remove tests/ from sys.path to avoid shadowing `core`
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
current_dir = os.path.abspath(os.path.dirname(__file__))
while current_dir in sys.path:
    sys.path.remove(current_dir)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

MOCK_PREFIXES = ["mcp", "opuslib_next", "pydub", "loguru", "httpx", "httpx2", "portalocker", "jwt", "aioconsole", "jinja2", "bs4", "markitdown", "cnlunar"]

class AutoMockLoader(importlib.abc.Loader):
    def create_module(self, spec):
        m = MagicMock()
        m.__path__ = []
        m.__file__ = f"<{spec.name}>"
        return m

    def exec_module(self, module):
        pass

class AutoMockFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if any(fullname == p or fullname.startswith(p + ".") for p in MOCK_PREFIXES):
            return importlib.util.spec_from_loader(fullname, AutoMockLoader())
        return None

sys.meta_path.insert(0, AutoMockFinder())

from core.utils.util import clean_tool_call_json, parse_tool_call_from_text
from plugins_func.functions.hass_init import _hass_plugin_config, _devices_text
from plugins_func.functions.handle_exit_intent import handle_exit_intent
from core.handle.intentHandler import check_direct_exit
from core.connection import ConnectionHandler
from core.providers.tts.dto.dto import ContentType, SentenceType


class TestExitIntentFlow(unittest.TestCase):
    def test_hass_init_functions(self):
        """Test _hass_plugin_config and _devices_text callable and robust."""
        # 1. Empty / invalid configs
        self.assertEqual(_hass_plugin_config({}), {})
        self.assertEqual(_hass_plugin_config(None), {})
        self.assertEqual(_devices_text(None), "")
        self.assertEqual(_devices_text(""), "")

        # 2. Valid configs
        cfg = {"home_assistant": {"devices": ["den_phong_khach", "dieu_hoa"]}}
        ha_cfg = _hass_plugin_config(cfg)
        self.assertEqual(ha_cfg.get("devices"), ["den_phong_khach", "dieu_hoa"])
        dev_str = _devices_text(ha_cfg["devices"])
        self.assertIn("den_phong_khach", dev_str)
        self.assertIn("dieu_hoa", dev_str)

    def test_parse_tool_call_from_text(self):
        """Test parsing tool calls from various LLM response formats."""
        # Bare JSON
        fn, args, clean = parse_tool_call_from_text('{"tool": "handle_exit_intent", "arguments": {}}')
        self.assertEqual(fn, "handle_exit_intent")
        self.assertEqual(args, {})
        self.assertEqual(clean, "")

        # Markdown fenced JSON
        fn, args, clean = parse_tool_call_from_text('```json\n{"tool": "handle_exit_intent", "arguments": {"say_goodbye": "Tạm biệt!"}}\n```')
        self.assertEqual(fn, "handle_exit_intent")
        self.assertEqual(args, {"say_goodbye": "Tạm biệt!"})
        self.assertEqual(clean, "")

        # Natural language + JSON
        fn, args, clean = parse_tool_call_from_text('Chào bạn, mình dừng đây nhé! {"tool": "handle_exit_intent", "arguments": {}}')
        self.assertEqual(fn, "handle_exit_intent")
        self.assertEqual(clean, "Chào bạn, mình dừng đây nhé!")

        # Tool name in 'name' or 'function' field
        fn, args, clean = parse_tool_call_from_text('{"name": "handle_exit_intent", "arguments": {}}')
        self.assertEqual(fn, "handle_exit_intent")

        # Non-tool text
        fn, args, clean = parse_tool_call_from_text("Hôm nay thời tiết rất đẹp!")
        self.assertIsNone(fn)
        self.assertEqual(clean, "Hôm nay thời tiết rất đẹp!")

    def test_clean_tool_call_json(self):
        """Test that raw tool call JSON is completely removed for TTS."""
        self.assertEqual(clean_tool_call_json('{"tool": "handle_exit_intent", "arguments": {}}'), "")
        self.assertEqual(clean_tool_call_json('```json\n{"tool": "handle_exit_intent"}\n```'), "")
        self.assertEqual(
            clean_tool_call_json('Tạm biệt bạn nhé! {"tool": "handle_exit_intent", "arguments": {}}'),
            "Tạm biệt bạn nhé!"
        )
        self.assertEqual(
            clean_tool_call_json("Hôm nay trời đẹp, nhiệt độ là 25 độ C."),
            "Hôm nay trời đẹp, nhiệt độ là 25 độ C."
        )

    def test_handle_exit_intent_function(self):
        """Test that handle_exit_intent sets conn.close_after_chat and returns farewell."""
        conn = MagicMock()
        conn.close_after_chat = False
        res = handle_exit_intent(conn, say_goodbye="Hẹn gặp lại bạn!")
        self.assertTrue(conn.close_after_chat)
        self.assertEqual(res.response, "Hẹn gặp lại bạn!")

    def test_check_direct_exit(self):
        """Test check_direct_exit with Vietnamese exit words."""
        conn = MagicMock()
        conn.cmd_exit = ["kết thúc", "tạm biệt", "thoát"]
        conn.close_after_chat = False
        conn.logger = MagicMock()
        conn.sentence_id = "test_sentence"
        conn.tts = MagicMock()

        async def run_checks():
            # Exit words
            for word in ["kết thúc", "kết thúc!", "Tạm biệt", "thoát", "Dừng lại", "bye bye"]:
                with patch("core.handle.intentHandler.send_stt_message", new_callable=AsyncMock):
                    with patch("core.handle.intentHandler.speak_txt") as mock_speak:
                        matched = await check_direct_exit(conn, word)
                        self.assertTrue(matched, f"Failed for word: {word}")
                        self.assertTrue(conn.close_after_chat)
                        mock_speak.assert_called_once()

            # Non-exit query
            with patch("core.handle.intentHandler.send_stt_message", new_callable=AsyncMock):
                with patch("core.handle.intentHandler.speak_txt") as mock_speak:
                    matched = await check_direct_exit(conn, "bật đèn phòng khách")
                    self.assertFalse(matched)
                    mock_speak.assert_not_called()

        asyncio.run(run_checks())

    def test_chat_stream_intercept_exit_tool_json(self):
        """Test that conn.chat intercepts {"tool": "handle_exit_intent"} in nointent mode and does not send JSON to TTS."""
        conn = MagicMock()
        conn.read_config_from_api = False
        conn.need_bind = False
        conn.config = {"tool_call_timeout": 5, "exit_commands": ["kết thúc"]}
        conn.logger = MagicMock()
        conn.sentence_id = "test_sentence"
        conn.session_id = "test_session"
        conn.intent_type = "nointent"
        conn.func_handler = None
        conn.client_abort = False
        conn.close_after_chat = False
        conn.current_speaker = None
        conn.system_introduced_speakers = set()
        conn.memory = None
        conn.dialogue = MagicMock()
        conn.tts = MagicMock()
        conn.features = {}
        conn.loop = asyncio.new_event_loop()
        conn._handle_function_result = lambda tool_results, depth=0, streamed_text="": ConnectionHandler._handle_function_result(conn, tool_results, depth, streamed_text)

        # Mock LLM response yielding JSON chunks
        conn.llm = MagicMock()
        conn.llm.response.return_value = iter([
            '{\n  "tool": ',
            '"handle_exit_intent",\n  ',
            '"arguments": {}\n}'
        ])

        # Track what gets put into tts_text_queue
        pushed_messages = []
        conn.tts.tts_text_queue.put = lambda msg: pushed_messages.append(msg)

        # Call ConnectionHandler.chat directly
        ConnectionHandler.chat(conn, "kết thúc")

        # 1. conn.close_after_chat MUST be True
        self.assertTrue(conn.close_after_chat)

        # 2. None of the pushed TTS messages should contain raw JSON
        for msg in pushed_messages:
            if hasattr(msg, "content_detail") and msg.content_detail:
                self.assertNotIn("handle_exit_intent", msg.content_detail)
                self.assertNotIn('"tool":', msg.content_detail)

        # 3. conn.tts.tts_one_sentence MUST have been called with farewell text (say_goodbye)
        conn.tts.tts_one_sentence.assert_called_once()
        farewell_arg = conn.tts.tts_one_sentence.call_args[1].get("content_detail")
        self.assertTrue(farewell_arg and len(farewell_arg) > 0)
        self.assertNotIn("tool", farewell_arg)

    def test_tts_to_tts_stream_filters_raw_json(self):
        """Test that to_tts_stream in core.providers.tts.base drops tool JSON and never calls speech generation."""
        from core.providers.tts.base import TTSProviderBase
        tts = MagicMock(spec=TTSProviderBase)
        tts.text_to_speak = AsyncMock()
        tts.delete_audio_file = True
        tts._correct_words_pattern = None

        # Call the actual to_tts_stream implementation
        result = TTSProviderBase.to_tts_stream(tts, '{"tool": "handle_exit_intent", "arguments": {}}')
        self.assertIsNone(result)
        tts.text_to_speak.assert_not_called()

        result2 = TTSProviderBase.to_tts_stream(tts, '```json\n{"name": "handle_exit_intent"}\n```')
        self.assertIsNone(result2)
        tts.text_to_speak.assert_not_called()


if __name__ == "__main__":
    unittest.main()
