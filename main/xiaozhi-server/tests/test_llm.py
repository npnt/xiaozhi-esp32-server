"""Kiểm thử luồng LLM.

Chế độ Mock (mặc định): lấy cấu hình từ data/.config.yaml để khởi tạo provider thật,
các lời gọi mạng đi qua shim do conftest tiêm vào — không gửi bất kỳ yêu cầu nào.
Chế độ Live (``RUN_LIVE_API_TESTS=1``): gọi LLM provider thật, tham khảo
mô hình ThreadPoolExecutor + timeout 10s của ``performance_tester_llm.py``.

Quy ước giao diện (core/providers/llm/base.py):
    response(session_id, dialogue) -> Iterator[str], generator đồng bộ dạng stream
    response_no_stream(system_prompt, user_content) -> str

Xử lý đặc biệt:
- CozeLLM kiểm tra bot_id / user_id thay vì api_key
- Ollama yêu cầu model_name + dịch vụ cục bộ khả dụng
- Kiểm tra placeholder ("你的" / "placeholder" / "xxx" / "sk-xxx")
- Vì LLM là generator đồng bộ, không thể dùng trực tiếp asyncio.wait_for → dùng thread pool
"""
from __future__ import annotations

import concurrent.futures
import sys
from pathlib import Path

import pytest

from tests.conftest import (
    CONFIG,
    LIVE_API_TESTS,
    get_provider_config,
    get_provider_type,
    get_selected_provider_name,
    has_real_key,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _build_provider():
    name = get_selected_provider_name("LLM")
    if not name:
        pytest.skip("selected_module.LLM chưa được thiết lập")
    cfg = get_provider_config("LLM", name)
    if not cfg:
        pytest.skip(f"Thiếu cấu hình cho LLM provider '{name}'")

    # Ở bất kỳ chế độ nào: key là placeholder → skip. Yêu cầu thật cần key thật; ở chế độ mock
    # nếu chạy tiếp mà không có key thật cũng sẽ chạm vào tầng mạng của SDK thật (openai/edge_tts) và báo lỗi.
    if name == "CozeLLM":
        if any(x in cfg.get("bot_id", "") for x in ["你的"]) or any(
            x in cfg.get("user_id", "") for x in ["你的"]
        ):
            pytest.skip("Chưa cấu hình bot_id/user_id cho LLM 'CozeLLM'")
    elif name == "Ollama":
        if not cfg.get("model_name"):
            pytest.skip("Chưa cấu hình model_name cho LLM 'Ollama'")
    elif not has_real_key(cfg, "api_key"):
        if LIVE_API_TESTS:
            pytest.skip(f"Chưa cấu hình api_key cho LLM '{name}'")
        else:
            pytest.skip(
                f"api_key của LLM '{name}' là placeholder (chế độ mock sẽ không gửi yêu cầu thật)."
                "Chế độ yêu cầu thật: export RUN_LIVE_API_TESTS=1 và điền key thật rồi chạy lại."
            )

    ptype = get_provider_type("LLM", name)
    if not ptype:
        pytest.skip(f"Thiếu trường type của LLM '{name}'")
    from core.utils.llm import create_instance

    return create_instance(ptype, cfg)


def _collect_with_timeout(provider, session_id: str, dialogue, timeout: float = 10.0):
    """Gọi generator đồng bộ response(), dùng thread pool với timeout 10s."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(lambda: list(provider.response(session_id, dialogue)))
        return future.result(timeout=timeout)


def test_llm_response_streams_non_empty() -> None:
    """response(session_id, dialogue) phải tạo ra luồng token không rỗng."""
    provider = _build_provider()
    dialogue = [
        {"role": "system", "content": "Bạn là trợ lý"},
        {"role": "user", "content": "Hãy nói hi bằng một câu"},
    ]
    chunks = _collect_with_timeout(provider, "test-session", dialogue, timeout=10.0)

    full = "".join(chunks).strip()
    assert isinstance(full, str), f"Kết quả ghép các chunk LLM phải là str, nhận được {type(full).__name__}"
    assert full, f"LLM trả về phản hồi rỗng (provider={type(provider).__name__})"


def test_llm_response_no_stream_returns_string() -> None:
    """response_no_stream phải trả về chuỗi không rỗng."""
    provider = _build_provider()
    text = provider.response_no_stream("Bạn là trợ lý", "Hãy giới thiệu về Bắc Kinh").strip()

    assert isinstance(text, str), f"response_no_stream phải trả về str, nhận được {type(text).__name__}"
    assert text, "response_no_stream trả về chuỗi rỗng"


def test_llm_dialogue_min_length_one_user() -> None:
    """dialogue có ít nhất một tin nhắn user phải chạy thành công."""
    provider = _build_provider()
    dialogue = [{"role": "user", "content": "ping"}]
    chunks = _collect_with_timeout(provider, "s1", dialogue, timeout=10.0)

    assert "".join(chunks).strip(), "Tin nhắn user đơn lẻ phải trả về nội dung"
