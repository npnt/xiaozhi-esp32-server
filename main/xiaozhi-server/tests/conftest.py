"""Pytest configuration — must run BEFORE any test imports project modules.

Adds the xiaozhi-server directory to sys.path so the existing implicit
relative imports (`from core.utils.textUtils import ...`) resolve.

External-API mock toggle (default: mocked)
-------------------------------------------
The dep-upgrade orchestrator and CI run this test suite *without* any
real API credentials. By default the tests construct the actual provider
objects from ``data/.config.yaml`` but route every network call through
a recording shim, so no traffic leaves the host.

Set ``RUN_LIVE_API_TESTS=1`` to opt in to real network calls. In that
mode the 5-module readiness check runs in strict form (any missing key
→ ``sys.exit(3)``), the mock shims are uninstalled, and tests hit the
real providers.

Configuration loading
---------------------
Always uses the file-merge path (``config.yaml`` + ``data/.config.yaml``).
``manager-api`` is intentionally NOT contacted — pytest must work in a
single-module deployment.
"""
from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import yaml

# Bảng điều khiển Windows mặc định dùng mã hóa GBK; in emoji / ký tự Unicode có thể lỗi, ép buộc UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


# ---------------------------------------------------------------------------
# opuslib_next stub: giúp chuỗi import thông suốt; gọi âm thanh thật sẽ thất bại, test tự xử lý try/except
# ---------------------------------------------------------------------------
try:
    import opuslib_next  # noqa: F401
except Exception:
    _stub = types.ModuleType("opuslib_next")
    _stub.Encoder = type("Encoder", (), {"__init__": lambda *a, **kw: None})
    _stub.Decoder = type("Decoder", (), {"__init__": lambda *a, **kw: None})
    _stub.APPLICATION_AUDIO = 0
    _stub.OpusError = type("OpusError", (Exception,), {})
    _stub.constants = types.SimpleNamespace()
    sys.modules["opuslib_next"] = _stub
    for sub in ("api", "exceptions"):
        sys.modules[f"opuslib_next.{sub}"] = types.ModuleType(f"opuslib_next.{sub}")


# ---------------------------------------------------------------------------
# Tải cấu hình: luôn dùng chế độ hợp nhất tệp
# ---------------------------------------------------------------------------
# Thứ tự ưu tiên:
#   1. Tệp được trỏ tới bởi biến môi trường ``PYTEST_CONFIG_FILE`` (khuyên dùng — cấu hình kiểm thử tách biệt)
#   2. data/.config.yaml (cấu hình triển khai production / đơn mô-đun)
_DEFAULT_CUSTOM = _PROJECT_ROOT / "data" / ".config.yaml"
_CUSTOM_CONFIG = Path(os.environ["PYTEST_CONFIG_FILE"]) if os.environ.get(
    "PYTEST_CONFIG_FILE"
) else _DEFAULT_CUSTOM


def _load_via_file_merge() -> dict:
    """Hợp nhất tệp thuần túy: config.yaml + data/.config.yaml. Nhất quán với triển khai đơn mô-đun production."""
    from config.config_loader import merge_configs

    config: dict = {}
    default_path = _PROJECT_ROOT / "config.yaml"
    if default_path.exists():
        config = yaml.safe_load(default_path.read_text(encoding="utf-8")) or {}

    if _CUSTOM_CONFIG.exists():
        custom = yaml.safe_load(_CUSTOM_CONFIG.read_text(encoding="utf-8")) or {}
        config = merge_configs(config, custom)

    return config


# Phát hiện triển khai toàn mô-đun (fail-fast ở mọi chế độ để tránh kích hoạt API từ xa).
# Triển khai toàn mô-đun sẽ khiến ``load_config`` lấy cấu hình từ xa qua manager-api, pytest không nên kích hoạt.
if _CUSTOM_CONFIG.exists():
    _raw_custom = yaml.safe_load(_CUSTOM_CONFIG.read_text(encoding="utf-8")) or {}
    _api_cfg = _raw_custom.get("manager-api", {})
    _has_url = bool(_api_cfg.get("url"))
    _has_secret = bool(_api_cfg.get("secret")) and "你" not in str(
        _api_cfg.get("secret", "")
    )
    if _has_url and _has_secret:
        print(
            "\n[conftest] ============================================================\n"
            "[conftest] FAIL: Phát hiện triển khai toàn mô-đun (đã cấu hình manager-api.url + secret),\n"
            "[conftest]       pytest không hỗ trợ triển khai toàn mô-đun.\n"
            "[conftest] Nguyên nhân: server.secret của manager-api là token ẩn danh,\n"
            "[conftest]       không có quyền sys:role:superAdmin,\n"
            "[conftest]       không thể lấy configJson của LLM/TTS/Memory (bao gồm api_key).\n"
            "[conftest] Cách chuyển sang đơn mô-đun:\n"
            "[conftest]   1) manager-web → Quản lý tham số → Cấu hình mô hình,\n"
            "[conftest]      sao chép configJson của LLM/TTS/Memory ra\n"
            "[conftest]   2) Ghi vào data/.config.yaml (cấu trúc giống config.yaml)\n"
            "[conftest]   3) Xóa sạch toàn bộ khối manager-api trong data/.config.yaml\n"
            "[conftest]   4) Chạy lại pytest\n"
            "[conftest] ============================================================",
            flush=True,
        )
        sys.exit(2)


# Luôn dùng hợp nhất tệp: đơn mô-đun dùng trực tiếp
CONFIG: dict = _load_via_file_merge()


# ---------------------------------------------------------------------------
# Quan trọng: thay thế các điểm vào cấu hình runtime như ``load_config`` / ``get_server_config``
# để trả về trực tiếp CONFIG đã dựng sẵn, tránh việc ``config.config_loader.load_config``
# đọc lại ``data/.config.yaml`` (mặc định là cấu hình triển khai toàn mô-đun) trong lúc chạy test
# và kích hoạt lời gọi từ xa manager-api.
# ---------------------------------------------------------------------------
async def _load_config_patched(*_args, **_kwargs):
    return CONFIG


async def _get_server_config_patched(*_args, **_kwargs):
    return None


def _init_service_noop(_config):
    """Ngăn ``init_service`` khởi tạo thực thể ``ManageApiClient``."""
    return None


import config.config_loader as _cl  # noqa: E402
import config.manage_api_client as _mac  # noqa: E402
_cl.load_config = _load_config_patched
_mac.init_service = _init_service_noop
_mac.get_server_config = _get_server_config_patched
# Xóa singleton ManageApiClient để tránh việc mã khác đã kích hoạt khởi tạo trước đó.
_mac.ManageApiClient._instance = None
_mac.ManageApiClient._closed = True


# ---------------------------------------------------------------------------
# Helper truy cập cấu hình (được test tham chiếu)
# ---------------------------------------------------------------------------
def get_provider_config(module: str, provider_name: str | None = None) -> dict:
    """Lấy dict cấu hình của một provider.

    - provider_name=None: lấy ``selected_module[module]``
    - Ngược lại chỉ định tường minh
    Trả về {} nghĩa là chưa cấu hình.
    """
    if provider_name is None:
        provider_name = CONFIG.get("selected_module", {}).get(module)
    if not provider_name:
        return {}
    return CONFIG.get(module, {}).get(provider_name, {}) or {}


def get_selected_provider_name(module: str) -> str | None:
    return CONFIG.get("selected_module", {}).get(module)


def get_provider_type(module: str, provider_name: str | None = None) -> str | None:
    """Trả về tên type thực sự mà ``create_instance`` cần (có thể khác với tên section).

    Quy ước (từ core/utils/modules_initialize.py): khi không có type thì quay về tên section.
    """
    cfg = get_provider_config(module, provider_name)
    if not cfg:
        return None
    return cfg.get("type") or (provider_name or get_selected_provider_name(module))


def has_real_key(config: dict, *keys: str) -> bool:
    """Nếu giá trị dưới bất kỳ tên key ứng viên nào không phải placeholder thì coi là có key thật.

    Xác định placeholder: rỗng / "你的..." / chứa "placeholder" / chuỗi "none".
    """
    if not config:
        return False
    for key in keys:
        val = config.get(key)
        if val is None:
            continue
        s = str(val).strip().lower()
        if not s or s == "none":
            continue
        if s.startswith("你的") or "placeholder" in s:
            continue
        return True
    return False


# ---------------------------------------------------------------------------
# Chế độ mock mặc định: chặn các lời gọi mạng HTTP/SDK bên thứ ba, test vẫn chạy được mà không cần key thật
# ---------------------------------------------------------------------------
LIVE_API_TESTS: bool = os.environ.get("RUN_LIVE_API_TESTS") == "1"

# Danh sách SDK bên thứ ba. Ở chế độ live không cần làm gì (giữ nguyên import thật).
# Ở chế độ mock, chèn các tên này vào sys.modules và cung cấp lớp ngoại lệ / client giả lập.
_MOCKED_MODULES: tuple[str, ...] = (
    # Lưu ý: các gói bên thứ ba thật như openai / httpx / requests thường đã cài trong môi trường conda,
    # shim toàn bộ module sẽ làm hỏng phân giải module con như ``openai.types`` / ``httpx.AsyncClient``.
    # Chỉ shim khi gói tương ứng chưa được cài (__getattr__ vẫn đi theo đường dẫn import thật).
    "anthropic",
    "dashscope",
    "tencentcloud",
    "xunfei",
    "vosk",
    "edge_tts",
    "elevenlabs",
    "mem0",
    "mem0ai",
    "freezegun",
)

# Các gói này ép buộc shim ngay cả khi đã cài — vì chuỗi import mô hình cục bộ bị lỗi
# (funasr kéo theo torch, đường dẫn DLL của torch dài), hoặc là phụ thuộc GPU nặng không chạy được với mock.
_FORCE_SHIM_MODULES: tuple[str, ...] = (
    "funasr",
    "torch",
    "torchaudio",
    "modelscope",
)


def _try_import_real(name: str) -> bool:
    """Kiểm tra gói bên thứ ba thật có thể tải được không (không import thật, chỉ kiểm tra importer.find_spec).

    Chủ động ``__import__`` sẽ kích hoạt tác dụng phụ cấp gói (funasr kéo torch, v.v.), bỏ qua nó để kiểm tra trực tiếp
    xem gói có trong sys.path / site-packages không.
    """
    import importlib.util

    spec = importlib.util.find_spec(name)
    return spec is not None


class _RecordingShim:
    """A no-op stand-in for any object reachable through a shimmed module.

    Acts as both a callable and an attribute container: every attribute
    access returns a callable that records the call and yields another
    shim. Used as a base class for fake exception classes so
    ``except httpx.ConnectError`` blocks evaluate correctly.
    """

    _calls: list = []

    def __init__(self, *_args, **_kwargs):
        pass

    def __getattr__(self, attr):
        def _record(*args, **kwargs):
            type(self)._calls.append((attr, args, kwargs))
            return _RecordingShim()

        return _record

    def __call__(self, *args, **kwargs):
        type(self)._calls.append(("__call__", args, kwargs))
        return _RecordingShim()


class _ShimModule(types.ModuleType):
    """PEP 562 module — any attribute access returns a recording shim."""

    def __getattr__(self, attr):
        if attr in ("__path__", "__loader__", "__spec__"):
            raise AttributeError(attr)
        # Cache so identity stays stable across accesses.
        value = _RecordingShim()
        setattr(self, attr, value)
        return value


def _install_mock_layer() -> None:
    """Insert PEP 562 shims for every third-party SDK in :data:`_MOCKED_MODULES`.

    Exception classes (e.g. ``httpx.ConnectError``) become ``_RecordingShim``
    subclasses — so ``except`` blocks match and ``isinstance`` checks pass.
    Common callable symbols (``Client`` / ``OpenAI`` / ``AutoModel``) are
    pre-bound to the shim type so ``Client(...)`` constructions succeed.

    If a real package is already importable (e.g. openai installed in conda),
    we leave it alone — shimming would break submodule resolution like
    ``openai.types``.
    """
    for name in list(_MOCKED_MODULES) + list(_FORCE_SHIM_MODULES):
        if name in sys.modules and isinstance(sys.modules[name], _ShimModule):
            continue
        if name not in _FORCE_SHIM_MODULES and _try_import_real(name):
            # Real package is available — use it. We'll patch network I/O
            # at the request layer in mock mode (see below).
            continue
        shim = _ShimModule(name)
        shim.OpenAI = _RecordingShim
        shim.AsyncOpenAI = _RecordingShim
        shim.Client = _RecordingShim
        shim.AsyncClient = _RecordingShim
        shim.AutoModel = _RecordingShim
        shim.completions = _RecordingShim()
        shim.chat = _RecordingShim()
        shim.exceptions = _ShimModule(f"{name}.exceptions")
        sys.modules[name] = shim
        sys.modules[f"{name}.exceptions"] = shim.exceptions

    # Rút ngắn asyncio.sleep để tránh vòng lặp thử lại kéo dài thời gian.
    import asyncio

    async def _fast_sleep(_seconds):
        return None

    asyncio.sleep = _fast_sleep  # type: ignore[assignment]

    # Mock tầng mạng: nếu httpx thật đã được tải, thay AsyncClient.send của nó thành
    # stub ném ConnectError ngay lập tức, kích hoạt ``_should_retry`` đi tới ``raise``,
    # nhưng tránh gửi request thật. Chế độ Live hoàn toàn không cài đặt tầng này.
    if not LIVE_API_TESTS:
        try:
            import httpx as _httpx  # noqa: F401

            class _FakeAsyncClient:
                def __init__(self, *args, **kwargs):
                    pass

                async def send(self, *args, **kwargs):
                    raise _httpx.ConnectError("MOCK: connect refused")

                async def aclose(self):
                    return None

            class _FakeClient:
                def __init__(self, *args, **kwargs):
                    pass

                def send(self, *args, **kwargs):
                    raise _httpx.ConnectError("MOCK: connect refused")

                def close(self):
                    return None

            _httpx.AsyncClient = _FakeAsyncClient  # type: ignore[misc]
            _httpx.Client = _FakeClient  # type: ignore[misc]
        except ImportError:
            pass


if not LIVE_API_TESTS:
    _install_mock_layer()


# ---------------------------------------------------------------------------
# Kiểm tra khởi động chế độ Live: phát hiện triển khai đơn mô-đun đã hoàn tất ở đầu quá trình tải tệp
# ---------------------------------------------------------------------------
if LIVE_API_TESTS:
    print("[conftest] OK: Triển khai đơn mô-đun (cấu hình hợp nhất tệp)")


_REQUIRED_MODULES = ("ASR", "LLM", "TTS", "Memory", "VAD")
_SECRET_FIELDS = (
    "api_key", "token", "access_token", "authorization",
    "secret_key", "access_key", "app_id", "app_secret",
    "bot_id", "user_id",
)


def _check_modules_ready() -> None:
    """Ở chế độ Live: 5 mô-đun cốt lõi phải được cấu hình đầy đủ. Ở chế độ Mock chỉ in cảnh báo nhẹ."""
    problems: list[str] = []
    selected = CONFIG.get("selected_module") or {}
    for module in _REQUIRED_MODULES:
        provider_name = selected.get(module)
        if not provider_name:
            problems.append(f"{module} chưa được cấu hình trong selected_module (dev chọn thiếu)")
            continue
        cfg = CONFIG.get(module, {}).get(provider_name)
        if not cfg:
            problems.append(
                f"Thiếu cấu hình {module}.{provider_name} (không có provider này trong từ điển CFG)"
            )
            continue
        secret_keys_present = [k for k in _SECRET_FIELDS if k in cfg]
        if secret_keys_present and not any(
            has_real_key(cfg, k) for k in secret_keys_present
        ):
            problems.append(
                f"Trường secret của {module}.{provider_name} "
                f"{secret_keys_present} toàn bộ là placeholder (dev chưa điền key thật)"
            )
    if not problems:
        return
    if LIVE_API_TESTS:
        msg = (
            "\n[conftest] ============================================================\n"
            "[conftest] FAIL: pytest yêu cầu cấu hình đầy đủ 5 mô-đun cốt lõi mới có thể chạy.\n"
            "[conftest] Các mục thiếu / chưa sẵn sàng:\n"
            + "\n".join(f"[conftest]   - {p}" for p in problems)
            + "\n[conftest] Phải cấu hình đầy đủ 5 mô-đun"
            " (ASR/LLM/TTS/Memory/VAD) trong data/.config.yaml mới có thể chạy pytest.\n"
            "[conftest] ============================================================"
        )
        print(msg, file=sys.stderr, flush=True)
        sys.exit(3)
    print(
        "[conftest] NOTE: Chế độ mock mặc định — các mô-đun sau chưa cấu hình đủ, nhưng pytest vẫn chạy được:\n  - "
        + "\n  - ".join(problems)
        + "\n[conftest] Chế độ gọi API thật: export RUN_LIVE_API_TESTS=1 và cấu hình đầy đủ rồi chạy lại.",
        flush=True,
    )


_check_modules_ready()


# ---------------------------------------------------------------------------
# Đánh dấu tường minh: nhắc người dùng chế độ hiện tại khi ở chế độ mock
# ---------------------------------------------------------------------------
if not LIVE_API_TESTS:
    print(
        "[conftest] Chế độ MOCK (mặc định): HTTP/SDK bên thứ ba đã được chèn shim, không gửi request thật.\n"
        "[conftest] Chế độ gọi API thật: export RUN_LIVE_API_TESTS=1 pytest tests/ -v",
        flush=True,
    )


import pytest  # noqa: E402  (after conftest hooks so pytest is initialised)


def pytest_collection_modifyitems(config, items):
    """Ở chế độ Live: các test được đánh dấu ``live_api`` phải cấu hình đủ key mới chạy được (nếu không thì skip)."""
    if LIVE_API_TESTS:
        return
    # Ở chế độ Mock không ép skip: tất cả test đều nên chạy được (dùng shim).
    return
