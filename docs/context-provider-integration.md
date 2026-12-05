# Hướng dẫn sử dụng Nguồn ngữ cảnh (Context Provider)

## Tổng quan

`Nguồn ngữ cảnh` chính là việc thêm 【Nguồn dữ liệu】 vào ngữ cảnh cho System Prompt của Xiaozhi.

`Nguồn ngữ cảnh` sẽ thu thập dữ liệu từ các hệ thống bên ngoài ngay tại thời điểm Xiaozhi được đánh thức và tiêm động (inject) dữ liệu đó vào System Prompt của mô hình ngôn ngữ lớn (LLM).
Nhờ vậy, Xiaozhi có thể nhận biết trạng thái của một sự vật nào đó trong thế giới thực ngay khi vừa được đánh thức.

Tính năng này khác biệt về bản chất so với MCP và Bộ nhớ (Memory): `Nguồn ngữ cảnh` bắt buộc Xiaozhi tiếp nhận dữ liệu từ thế giới bên ngoài; `Bộ nhớ (Mem)` giúp Xiaozhi biết nội dung đã trò chuyện trước đó; còn `MCP (function_call)` được gọi khi cần sử dụng một năng lực hoặc truy xuất tri thức nào đó.

Thông qua tính năng này, ngay khoảnh khắc Xiaozhi được đánh thức, thiết bị có thể "cảm nhận" được:
- Trạng thái cảm biến sức khỏe con người (nhiệt độ cơ thể, huyết áp, nồng độ oxy trong máu SpO2, v.v.)
- Dữ liệu thời gian thực của hệ thống nghiệp vụ (tải máy chủ, danh sách việc cần làm, thông tin chứng khoán, v.v.)
- Bất kỳ thông tin văn bản nào có thể lấy thông qua HTTP API

**Lưu ý**: Tính năng này chỉ giúp Xiaozhi dễ dàng nhận biết trạng thái của sự vật tại thời điểm đánh thức. Nếu muốn Xiaozhi truy xuất trạng thái sự vật theo thời gian thực sau khi đã đánh thức, bạn nên kết hợp thêm việc gọi công cụ MCP trên nền tảng tính năng này.

## Nguyên lý hoạt động

1. **Cấu hình nguồn**: Người dùng cấu hình một hoặc nhiều địa chỉ HTTP API.
2. **Kích hoạt yêu cầu**: Khi hệ thống xây dựng Prompt, nếu phát hiện trong mẫu có chứa placeholder `{{ dynamic_context }}`, hệ thống sẽ gửi yêu cầu tới tất cả các API đã cấu hình.
3. **Tự động tiêm ngữ cảnh**: Hệ thống sẽ tự động định dạng dữ liệu do API trả về thành danh sách Markdown và thay thế cho placeholder `{{ dynamic_context }}`.

## Quy chuẩn giao diện (API)

Để Xiaozhi phân tích dữ liệu chính xác, API của bạn cần đáp ứng các quy chuẩn sau:

- **Phương thức yêu cầu**: `GET`
- **Request Header**: Hệ thống tự động thêm trường `device-id` vào Request Header.
- **Định dạng phản hồi**: Bắt buộc trả về định dạng JSON và phải bao gồm các trường `code` và `data`.

### Ví dụ phản hồi

**Trường hợp 1: Trả về cặp khóa-giá trị (Key-Value)**
```json
{
  "code": 0,
  "msg": "success",
  "data": {
    "Nhiệt độ phòng khách": "26℃",
    "Độ ẩm phòng khách": "45%",
    "Trạng thái cửa chính": "Đã đóng"
  }
}
```
*Hiệu ứng sau khi tiêm:*
```markdown
<context>
- **Nhiệt độ phòng khách:** 26℃
- **Độ ẩm phòng khách:** 45%
- **Trạng thái cửa chính:** Đã đóng
</context>
```

**Trường hợp 2: Trả về danh sách (List)**
```json
{
  "code": 0,
  "data": [
    "Bạn có 10 việc cần làm",
    "Tốc độ di chuyển hiện tại của ô tô là 100 km/h"
  ]
}
```
*Hiệu ứng sau khi tiêm:*
```markdown
<context>
- Bạn có 10 việc cần làm
- Tốc độ di chuyển hiện tại của ô tô là 100 km/h
</context>
```

## Hướng dẫn cấu hình

### Cách 1: Cấu hình trên Bảng điều khiển thông minh (Triển khai toàn bộ module)

1. Đăng nhập vào Bảng điều khiển thông minh, vào trang **Cấu hình vai trò**.
2. Tìm mục cấu hình **Nguồn ngữ cảnh** (nhấn nút "Chỉnh sửa nguồn").
3. Nhấn **Thêm**, nhập địa chỉ API của bạn.
4. Nếu API yêu cầu xác thực, có thể thêm `Authorization` hoặc các Header khác trong phần **Request Header**.
5. Lưu cấu hình.

### Cách 2: Cấu hình qua tệp cấu hình (Triển khai đơn module)

Chỉnh sửa tệp `xiaozhi-server/data/.config.yaml`, thêm đoạn cấu hình `context_providers`:

```yaml
# Cấu hình nguồn ngữ cảnh
context_providers:
  - url: "http://api.example.com/data"
    headers:
      Authorization: "Bearer your-token"
  - url: "http://another-api.com/data"
```

## Kích hoạt tính năng

Mặc định, tệp mẫu Prompt của hệ thống (`data/.agent-base-prompt.txt`) đã đặt sẵn placeholder `{{ dynamic_context }}`, bạn không cần thêm thủ công.

**Ví dụ:**

```markdown
<context>
【Quan trọng! Các thông tin sau đã được cung cấp theo thời gian thực, không cần gọi công cụ để tra cứu, hãy sử dụng trực tiếp:】
- **ID thiết bị:** {{device_id}}
- **Thời gian hiện tại:** {{current_time}}
...
{{ dynamic_context }}
</context>
```

**Lưu ý**: Nếu bạn không cần sử dụng tính năng này, bạn có thể chọn **không cấu hình bất kỳ nguồn ngữ cảnh nào**, hoặc **xóa** placeholder `{{ dynamic_context }}` khỏi tệp mẫu Prompt.

## Phụ lục: Ví dụ dịch vụ kiểm thử Mock

Để thuận tiện cho việc kiểm thử và phát triển, chúng tôi cung cấp một script Python Mock Server đơn giản. Bạn có thể chạy script này để mô phỏng các API endpoint ở môi trường cục bộ.

**mock_api_server.py**

```python
import http.server
import socketserver
import json
from urllib.parse import urlparse, parse_qs

# Thiết lập số cổng
PORT = 8081

class MockRequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        # Phân tích đường dẫn và tham số
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query = parse_qs(parsed_path.query)

        response_data = {}
        status_code = 200

        print(f"Nhận được yêu cầu: {path}, tham số: {query}")

        # Case 1: Mô phỏng dữ liệu sức khỏe (trả về Dict)
        # Kiểu đường dẫn: /health
        # Lấy device_id từ Header
        if path == "/health":
            device_id = self.headers.get("device-id", "unknown_device")
            print(f"device_id: {device_id}")
            response_data = {
                "code": 0,
                "msg": "success",
                "data": {
                    "ID thiết bị kiểm thử": device_id,
                    "Nhịp tim": "80 bpm",
                    "Huyết áp": "120/80 mmHg",
                    "Trạng thái": "Tốt"
                }
            }

        # Case 2: Mô phỏng danh sách tin tức (trả về List)
        # Không tham số: /news/list
        elif path == "/news/list":
            response_data = {
                "code": 0,
                "msg": "success",
                "data": [
                    "Tin nổi bật hôm nay: Python 3.14 phát hành",
                    "Tin công nghệ: Trợ lý AI thay đổi cuộc sống",
                    "Tin địa phương: Ngày mai có mưa lớn, nhớ mang theo ô"
                ]
            }

        # Case 3: Mô phỏng bản tin thời tiết tóm tắt (trả về String)
        # Không tham số: /weather/simple
        elif path == "/weather/simple":
            response_data = {
                "code": 0,
                "msg": "success",
                "data": "Hôm nay trời nắng chuyển nhiều mây, nhiệt độ 20-25 độ, chất lượng không khí tốt, thích hợp ra ngoài."
            }

        # Case 4: Mô phỏng chi tiết thiết bị (kiểu tham số Query)
        # Kiểu đường dẫn: /device/info
        # Lấy device_id từ Header
        elif path == "/device/info":
            device_id = self.headers.get("device-id", "unknown_device")
            response_data = {
                "code": 0,
                "msg": "success",
                "data": {
                    "Phương thức truy vấn": "Tham số Header",
                    "ID thiết bị": device_id,
                    "Mức pin": "85%",
                    "Firmware": "v2.0.1"
                }
            }
        
        # Case 5: 404 Not Found
        else:
            status_code = 404
            response_data = {"error": "Endpoint không tồn tại"}

        # Gửi phản hồi
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))

# Khởi động dịch vụ
# Cho phép tái sử dụng địa chỉ, tránh lỗi khi khởi động lại nhanh
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("", PORT), MockRequestHandler) as httpd:
    print(f"==================================================")
    print(f"Mock API Server đã khởi động: http://localhost:{PORT}")
    print(f"Danh sách endpoint khả dụng:")
    print(f"1. [Dict] http://localhost:{PORT}/health")
    print(f"2. [List] http://localhost:{PORT}/news/list")
    print(f"3. [Text] http://localhost:{PORT}/weather/simple")
    print(f"4. [Params] http://localhost:{PORT}/device/info")
    print(f"==================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nDịch vụ đã dừng")
```
