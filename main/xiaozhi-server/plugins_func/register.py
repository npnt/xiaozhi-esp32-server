from config.logger import setup_logging
from enum import Enum

TAG = __name__

logger = setup_logging()


class ToolType(Enum):
    NONE = (1, "Sau khi gọi công cụ xong, không thực hiện thao tác khác")
    WAIT = (2, "Gọi công cụ, chờ hàm trả về")
    CHANGE_SYS_PROMPT = (3, "Sửa đổi system prompt, chuyển đổi tính cách hoặc vai trò nhân vật")
    SYSTEM_CTL = (
        4,
        "Điều khiển hệ thống, ảnh hưởng đến luồng hội thoại thông thường, như thoát, phát nhạc, v.v., cần truyền tham số conn",
    )
    IOT_CTL = (5, "Điều khiển thiết bị IoT, cần truyền tham số conn")
    MCP_CLIENT = (6, "MCP client")

    def __init__(self, code, message):
        self.code = code
        self.message = message


class Action(Enum):
    ERROR = (-1, "Lỗi")
    NOTFOUND = (0, "Không tìm thấy hàm")
    NONE = (1, "Không làm gì cả")
    RESPONSE = (2, "Phản hồi trực tiếp")
    REQLLM = (3, "Sau khi gọi hàm thì yêu cầu LLM tạo phản hồi")
    RECORD = (4, "Ghi nhận lời gọi công cụ vào lịch sử hội thoại, không gọi LLM")

    def __init__(self, code, message):
        self.code = code
        self.message = message


class ActionResponse:
    def __init__(self, action: Action, result=None, response=None):
        self.action = action  # Loại hành động
        self.result = result  # Kết quả do hành động tạo ra
        self.response = response  # Nội dung phản hồi trực tiếp


class FunctionItem:
    def __init__(self, name, description, func, type):
        self.name = name
        self.description = description
        self.func = func
        self.type = type


class DeviceTypeRegistry:
    """Bảng đăng ký loại thiết bị, dùng để quản lý các loại thiết bị IoT và các hàm của chúng"""

    def __init__(self):
        self.type_functions = {}  # type_signature -> {func_name: FunctionItem}

    def generate_device_type_id(self, descriptor):
        """Tạo ID loại thiết bị từ mô tả năng lực thiết bị"""
        properties = sorted(descriptor["properties"].keys())
        methods = sorted(descriptor["methods"].keys())
        # Sử dụng tổ hợp thuộc tính và phương thức làm định danh duy nhất cho loại thiết bị
        type_signature = (
            f"{descriptor['name']}:{','.join(properties)}:{','.join(methods)}"
        )
        return type_signature

    def get_device_functions(self, type_id):
        """Lấy tất cả các hàm tương ứng với loại thiết bị"""
        return self.type_functions.get(type_id, {})

    def register_device_type(self, type_id, functions):
        """Đăng ký loại thiết bị và các hàm của nó"""
        if type_id not in self.type_functions:
            self.type_functions[type_id] = functions


# Khởi tạo từ điển đăng ký hàm
all_function_registry = {}
# Ánh xạ tên mô-đun -> danh sách tên hàm, dùng để mở rộng tên plugin cấp mô-đun thành tên hàm cụ thể
module_func_map = {}


def register_function(name, desc, type=None):
    """Decorator đăng ký hàm vào từ điển đăng ký hàm"""

    def decorator(func):
        all_function_registry[name] = FunctionItem(name, desc, func, type)
        # Ghi nhận ánh xạ từ tên mô-đun sang tên hàm, dùng để mở rộng cấu hình plugin cấp mô-đun
        module_name = func.__module__.split(".")[-1]
        module_func_map.setdefault(module_name, []).append(name)
        logger.bind(tag=TAG).debug(f"Hàm '{name}' đã được tải, có thể đăng ký sử dụng")
        return func

    return decorator


def register_device_function(name, desc, type=None):
    """Decorator đăng ký hàm cấp thiết bị vào từ điển đăng ký hàm"""

    def decorator(func):
        logger.bind(tag=TAG).debug(f"Hàm thiết bị '{name}' đã được tải")
        return func

    return decorator


class FunctionRegistry:
    def __init__(self):
        self.function_registry = {}
        self.logger = setup_logging()

    def register_function(self, name, func_item=None):
        # Nếu đã cung cấp func_item, đăng ký trực tiếp
        if func_item:
            self.function_registry[name] = func_item
            self.logger.bind(tag=TAG).debug(f"Đăng ký trực tiếp hàm '{name}' thành công")
            return func_item

        # Ngược lại tìm kiếm trong all_function_registry
        func = all_function_registry.get(name)
        if not func:
            self.logger.bind(tag=TAG).error(f"Không tìm thấy hàm '{name}'")
            return None
        self.function_registry[name] = func
        self.logger.bind(tag=TAG).debug(f"Đăng ký hàm '{name}' thành công")
        return func

    def unregister_function(self, name):
        # Hủy đăng ký hàm, kiểm tra xem có tồn tại không
        if name not in self.function_registry:
            self.logger.bind(tag=TAG).error(f"Không tìm thấy hàm '{name}'")
            return False
        self.function_registry.pop(name, None)
        self.logger.bind(tag=TAG).info(f"Hủy đăng ký hàm '{name}' thành công")
        return True

    def get_function(self, name):
        return self.function_registry.get(name)

    def get_all_functions(self):
        return self.function_registry

    def get_all_function_desc(self):
        return [func.description for _, func in self.function_registry.items()]
