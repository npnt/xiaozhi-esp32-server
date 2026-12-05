from config.logger import setup_logging
from core.utils.util import check_model_key

TAG = __name__
logger = setup_logging()

def _hass_plugin_config(plugins_config):
    """Lấy cấu hình home_assistant hoặc hass_state một cách an toàn."""
    if not isinstance(plugins_config, dict):
        return {}
    config_source = (
        "home_assistant" if plugins_config.get("home_assistant") else "hass_state"
    )
    return plugins_config.get(config_source, {}) or {}


def _devices_text(devices):
    """Chuyển đổi danh sách hoặc chuỗi thiết bị thành văn bản mô tả an toàn."""
    if not devices:
        return ""
    if isinstance(devices, list):
        return "\n".join(str(d) for d in devices if d)
    if isinstance(devices, str):
        return devices.strip()
    return str(devices)

def append_devices_to_prompt(conn):
    if conn.intent_type == "function_call":
        funcs = conn.config["Intent"][conn.config["selected_module"]["Intent"]].get(
            "functions", []
        )

        # Lấy cấu hình plugin một cách an toàn
        plugins_config = conn.config.get("plugins", {})
        config_source = (
            "home_assistant"
            if plugins_config.get("home_assistant")
            else "hass_state"
        )

        if "hass_get_state" in funcs or "hass_set_state" in funcs:
            prompt = "\nDưới đây là danh sách thiết bị thông minh trong nhà tôi (vị trí, tên thiết bị, entity_id), có thể điều khiển qua homeassistant\n"
            deviceStr = plugins_config.get(config_source, {}).get("devices", "")
            conn.prompt += prompt + deviceStr + "\n"
            # Cập nhật system prompt
            conn.dialogue.update_system_message(conn.prompt)


def initialize_hass_handler(conn):
    ha_config = {}
    if not conn.load_function_plugin:
        return ha_config

    # Lấy cấu hình plugin một cách an toàn
    plugins_config = conn.config.get("plugins", {})
    # Xác định nguồn cấu hình
    config_source = (
        "home_assistant" if plugins_config.get("home_assistant") else "hass_state"
    )
    if not plugins_config.get(config_source):
        return ha_config

    # Lấy cấu hình thống nhất
    plugin_config = plugins_config[config_source]
    ha_config["base_url"] = plugin_config.get("base_url")
    ha_config["api_key"] = plugin_config.get("api_key")

    # Kiểm tra khóa API thống nhất
    model_key_msg = check_model_key("home_assistant", ha_config.get("api_key"))
    if model_key_msg:
        logger.bind(tag=TAG).error(model_key_msg)

    return ha_config
