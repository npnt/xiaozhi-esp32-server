import os
import asyncio
from config.config_loader import read_config, get_project_dir, load_config


default_config_file = "config.yaml"
config_file_valid = False


def check_config_file():
    global config_file_valid
    if config_file_valid:
        return
    """
    Kiểm tra cấu hình đơn giản hóa, chỉ thông báo cho người dùng tình trạng sử dụng tệp cấu hình
    """
    custom_config_file = get_project_dir() + "data/." + default_config_file
    if not os.path.exists(custom_config_file):
        if os.path.exists(get_project_dir() + "." + default_config_file):
            custom_config_file = get_project_dir() + "." + default_config_file
        else:
            raise FileNotFoundError(
                "Không tìm thấy tệp data/.config.yaml hoặc .config.yaml, vui lòng kiểm tra lại tệp cấu hình này theo hướng dẫn"
            )

    # Kiểm tra xem có đọc cấu hình từ API hay không
    config = asyncio.run(load_config())
    if config.get("read_config_from_api", False):
        print("Đọc cấu hình từ API")
        old_config_origin = read_config(custom_config_file)
        if old_config_origin.get("selected_module") is not None:
            error_msg = "Tệp cấu hình của bạn dường như chứa cả cấu hình bảng điều khiển thông minh lẫn cấu hình cục bộ:\n"
            error_msg += "\nGợi ý cho bạn:\n"
            error_msg += "1. Sao chép tệp config_from_api.yaml ở thư mục gốc vào thư mục data và đổi tên thành .config.yaml\n"
            error_msg += "2. Cấu hình đúng địa chỉ API và khóa bí mật theo hướng dẫn\n"
            raise ValueError(error_msg)
    config_file_valid = True
