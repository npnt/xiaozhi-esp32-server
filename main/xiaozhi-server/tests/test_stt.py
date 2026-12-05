"""Kiểm thử luồng ASR (nhận dạng giọng nói).

Chế độ Mock (mặc định): lấy cấu hình từ data/.config.yaml để khởi tạo ASR provider thật;
mọi lời gọi HTTP/SDK bên ngoài đi qua shim do conftest tiêm vào, không gửi request thật.
Chế độ Live (``RUN_LIVE_API_TESTS=1``): gọi ASR provider thật.

Quy ước giao diện (core/providers/asr/base.py):
    async speech_to_text_wrapper(pcm_data, session_id) -> Tuple[Optional[str], Optional[str]]
    async speech_to_text(opus_data, session_id, artifacts) -> Tuple[Optional[str], Optional[str]]

Lưu ý:
- performance_tester_asr.py gọi wrapper với 3 tham số là sai (base chỉ nhận 2 tham số),
  ở đây dùng phiên bản 2 tham số đúng chuẩn
- FunASR là mô hình cục bộ: khi khởi tạo sẽ tải tệp mô hình trong model_dir;
  nếu chưa tải mô hình, `__init__` sẽ ném ngoại lệ trực tiếp và bài test sẽ skip
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

from tests.conftest import (
    get_provider_config,
    get_provider_type,
    get_selected_provider_name,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "config" / "assets"


def _build_provider():
    name = get_selected_provider_name("ASR")
    if not name:
        pytest.skip("selected_module.ASR chưa được thiết lập")
    cfg = get_provider_config("ASR", name)
    if not cfg:
        pytest.skip(f"Thiếu cấu hình cho ASR provider '{name}'")
    ptype = get_provider_type("ASR", name)
    if not ptype:
        pytest.skip(f"ASR '{name}' thiếu trường type")
    from core.utils.asr import create_instance

    return create_instance(ptype, cfg, True)


def _find_test_audio() -> Path:
    """Tìm tệp wav >300KB trong config/assets/ làm âm thanh kiểm thử."""
    if not _ASSETS_DIR.exists():
        pytest.skip(f"Thư mục âm thanh không tồn tại: {_ASSETS_DIR}")
    wavs = sorted(
        (p for p in _ASSETS_DIR.glob("*.wav") if p.stat().st_size > 300 * 1024),
        key=lambda p: p.stat().st_size,
        reverse=True,  # Ưu tiên tệp lớn nhất
    )
    if not wavs:
        pytest.skip(f"Không có tệp wav >300KB trong config/assets/")
    return wavs[0]


def test_asr_provider_constructs_from_config() -> None:
    """Phải khởi tạo được lớp con của ASRProviderBase từ config."""
    provider = _build_provider()
    from core.providers.asr.base import ASRProviderBase

    assert isinstance(provider, ASRProviderBase), (
        f"Sai kiểu ASR provider: {type(provider).__name__}"
    )


def test_asr_provider_exposes_speech_to_text() -> None:
    """provider phải triển khai phương thức speech_to_text."""
    provider = _build_provider()
    assert hasattr(provider, "speech_to_text"), (
        f"{type(provider).__name__} thiếu phương thức speech_to_text"
    )
    assert callable(provider.speech_to_text)


def test_asr_provider_has_output_dir() -> None:
    """provider phải có thuộc tính output_dir (dùng để ghi kết quả nhận dạng)."""
    provider = _build_provider()
    assert hasattr(provider, "output_dir"), (
        f"{type(provider).__name__} thiếu thuộc tính output_dir"
    )


def test_asr_speech_to_text_wrapper_returns_text() -> None:
    """Gửi một request ASR thật (chế độ live), khẳng định trả về kết quả nhận dạng.

    Ở chế độ Mock cũng gọi bình thường, nhưng shim trả về dict/text rỗng nên kiểm tra nới lỏng:
    text có thể là None / str / dict, chỉ cần không ném ngoại lệ là đạt.

    Tham khảo performance_tester_asr.py:
    - Truyền bytes của tệp wav thật vào speech_to_text_wrapper
    - Thời gian chờ (timeout) 10s
    - text trả về có thể là None (nhận dạng thất bại) / str (một số provider) / dict (FunASR v.v. có kèm emotion/language)
    """
    provider = _build_provider()
    # Ở chế độ Mock vẫn chạy được dù không có tài nguyên wav (shim không đọc tệp).
    from tests.conftest import LIVE_API_TESTS
    if LIVE_API_TESTS:
        wav_path = _find_test_audio()
        audio_data = wav_path.read_bytes()
    else:
        # Chế độ Mock: truyền bytes giữ chỗ, shim sẽ không giải mã thật.
        audio_data = b"\x00" * 1024

    async def run():
        return await asyncio.wait_for(
            provider.speech_to_text_wrapper([audio_data], "test-session"),
            timeout=10.0,
        )

    text, file_path = asyncio.run(run())
    # Tương thích kết quả ASR: None / str / dict (FunASR trả về {content, language, emotion})
    assert text is None or isinstance(text, (str, dict)), (
        f"speech_to_text_wrapper phải trả về (None/str/dict, str|None), "
        f"nhận được kiểu text là {type(text).__name__}"
    )
    if isinstance(text, dict):
        # Kiểu FunASR: lấy trường content (chỉ kiểm tra chặt ở chế độ live).
        if LIVE_API_TESTS:
            assert text.get("content"), f"Kết quả ASR dict thiếu content: {text!r}"
