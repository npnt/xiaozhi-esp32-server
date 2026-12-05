import os
import importlib.util
import asyncio

print("Trước khi sử dụng, vui lòng chuẩn bị cấu hình theo hướng dẫn trong doc/performance_testerer.md.")


def list_performance_tester_modules():
    performance_tester_dir = os.path.join(
        os.path.dirname(__file__), "performance_tester"
    )
    modules = []
    for file in os.listdir(performance_tester_dir):
        if file.endswith(".py"):
            modules.append(file[:-3])
    return modules


async def load_and_execute_module(module_name):
    module_path = os.path.join(
        os.path.dirname(__file__), "performance_tester", f"{module_name}.py"
    )
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if hasattr(module, "main"):
        main_func = module.main
        if asyncio.iscoroutinefunction(main_func):
            await main_func()
        else:
            main_func()
    else:
        print(f"Không tìm thấy hàm main trong mô-đun {module_name}.")


def get_module_description(module_name):
    module_path = os.path.join(
        os.path.dirname(__file__), "performance_tester", f"{module_name}.py"
    )
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, "description", "Chưa có mô tả")


def main():
    modules = list_performance_tester_modules()
    if not modules:
        print("Không có công cụ kiểm thử hiệu năng khả dụng trong thư mục performance_tester.")
        return

    print("Các công cụ kiểm thử hiệu năng khả dụng:")
    for idx, module in enumerate(modules, 1):
        description = get_module_description(module)
        print(f"{idx}. {module} - {description}")

    try:
        choice = int(input("Vui lòng chọn số thứ tự công cụ kiểm thử hiệu năng muốn chạy: ")) - 1
        if 0 <= choice < len(modules):
            asyncio.run(load_and_execute_module(modules[choice]))
        else:
            print("Lựa chọn không hợp lệ.")
    except ValueError:
        print("Vui lòng nhập một số hợp lệ.")


if __name__ == "__main__":
    main()
