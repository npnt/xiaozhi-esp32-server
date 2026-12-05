# Hướng dẫn sử dụng mô hình thị giác
Hướng dẫn này gồm hai phần:
- Phần 1: Bật mô hình thị giác khi chạy đơn module xiaozhi-server
- Phần 2: Cách bật mô hình thị giác khi chạy toàn bộ module

Trước khi bật mô hình thị giác, bạn cần chuẩn bị ba việc:
- Bạn cần chuẩn bị một thiết bị có camera, và thiết bị này đã được hỗ trợ tính năng gọi camera trong kho mã nguồn của Xiaozhi. Ví dụ: `立创·实战派ESP32-S3开发板`
- Phiên bản firmware của thiết bị đã được nâng cấp lên 1.6.6 trở lên
- Bạn đã chạy thông suốt thành công module hội thoại cơ bản

## Bật mô hình thị giác khi chạy đơn module xiaozhi-server

### Bước 1: Xác nhận mạng
Mô hình thị giác sẽ khởi chạy mặc định trên cổng 8003.

Nếu bạn chạy bằng Docker, hãy kiểm tra xem tệp `docker-compose.yml` của bạn đã mở cổng `8003` chưa; nếu chưa, hãy cập nhật tệp `docker-compose.yml` mới nhất.

Nếu bạn chạy từ mã nguồn, hãy xác nhận tường lửa đã cho phép lưu lượng qua cổng `8003` chưa.

### Bước 2: Chọn mô hình thị giác của bạn
Mở tệp `data/.config.yaml` của bạn và thiết lập `selected_module.VLLM` thành một mô hình thị giác cụ thể. Hiện tại hệ thống đã hỗ trợ các mô hình thị giác có giao diện dạng `openai`. `ChatGLMVLLM` là một trong những mô hình tương thích với `openai`.

```
selected_module:
  VAD: ..
  ASR: ..
  LLM: ..
  VLLM: ChatGLMVLLM
  TTS: ..
  Memory: ..
  Intent: ..
```

Giả sử chúng ta sử dụng `ChatGLMVLLM` làm mô hình thị giác, trước tiên chúng ta cần đăng nhập vào trang web [Zhipu AI (智谱AI)](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) để đăng ký khóa API. Nếu bạn đã đăng ký khóa trước đó, bạn có thể sử dụng lại khóa này.

Trong tệp cấu hình của bạn, hãy thêm cấu hình này; nếu đã có cấu hình này, hãy thiết lập `api_key` của bạn.

```
VLLM:
  ChatGLMVLLM:
    api_key: api_key_cua_ban
```

### Bước 3: Khởi động dịch vụ xiaozhi-server
Nếu bạn chạy từ mã nguồn, hãy nhập lệnh để khởi động
```
python app.py
```
Nếu bạn chạy bằng Docker, hãy khởi động lại container
```
docker restart xiaozhi-esp32-server
```

Sau khi khởi động, nhật ký (log) có nội dung như sau sẽ được xuất ra.

```
2025-06-01 **** - Giao diện OTA là                  http://192.168.4.7:8003/xiaozhi/ota/
2025-06-01 **** - Giao diện phân tích thị giác là http://192.168.4.7:8003/mcp/vision/explain
2025-06-01 **** - Địa chỉ Websocket là            ws://192.168.4.7:8000/xiaozhi/v1/
2025-06-01 **** - =======Địa chỉ trên là địa chỉ giao thức websocket, vui lòng không truy cập bằng trình duyệt=======
2025-06-01 **** - Nếu muốn kiểm thử websocket, vui lòng khởi động module digital-human và mở trình duyệt để kiểm thử tương tác
2025-06-01 **** - =============================================================
```

Sau khi khởi động, hãy dùng trình duyệt mở liên kết `giao diện phân tích thị giác` trong log để xem kết quả trả về là gì. Nếu bạn dùng Linux và không có trình duyệt, bạn có thể thực thi lệnh sau:
```
curl -i dia_chi_giao_dien_phan_tich_thi_giac_cua_ban
```

Thông thường kết quả sẽ hiển thị như sau
```
Giao diện MCP Vision hoạt động bình thường, địa chỉ giao diện giải thích thị giác là: http://xxxx:8003/mcp/vision/explain
```

Lưu ý: Nếu bạn triển khai trên mạng công cộng (public network) hoặc triển khai bằng Docker, nhất định phải sửa cấu hình sau trong tệp `data/.config.yaml` của bạn
```
server:
  vision_explain: http://ip_hoac_ten_mien_cua_ban:cong/mcp/vision/explain
```

Tại sao vậy? Vì giao diện giải thích thị giác cần được cấp phát xuống thiết bị; nếu địa chỉ của bạn là địa chỉ mạng cục bộ (LAN) hoặc địa chỉ nội bộ của Docker, thiết bị sẽ không thể truy cập được.

Giả sử địa chỉ công cộng của bạn là `111.111.111.111`, khi đó `vision_explain` nên được cấu hình như sau

```
server:
  vision_explain: http://111.111.111.111:8003/mcp/vision/explain
```

Nếu giao diện MCP Vision của bạn hoạt động bình thường và bạn cũng đã thử truy cập bằng trình duyệt để mở thành công `địa chỉ giao diện giải thích thị giác` được cấp phát, hãy chuyển sang bước tiếp theo.

### Bước 4: Đánh thức thiết bị để kích hoạt

Nói với thiết bị: "Hãy mở camera và nói xem bạn nhìn thấy gì"

Chú ý theo dõi log đầu ra của xiaozhi-server để kiểm tra xem có lỗi nào không.


## Cách bật mô hình thị giác khi chạy toàn bộ module

### Bước 1: Xác nhận mạng
Mô hình thị giác sẽ khởi chạy mặc định trên cổng 8003.

Nếu bạn chạy bằng Docker, hãy kiểm tra xem tệp `docker-compose_all.yml` của bạn đã ánh xạ (map) cổng `8003` chưa; nếu chưa, hãy cập nhật tệp `docker-compose_all.yml` mới nhất.

Nếu bạn chạy từ mã nguồn, hãy xác nhận tường lửa đã cho phép lưu lượng qua cổng `8003` chưa.

### Bước 2: Xác nhận tệp cấu hình của bạn

Mở tệp `data/.config.yaml` của bạn, kiểm tra xem cấu trúc tệp cấu hình có giống với `data/config_from_api.yaml` hay không. Nếu không giống hoặc thiếu mục nào, vui lòng bổ sung đầy đủ.

### Bước 3: Cấu hình khóa mô hình thị giác

Trước tiên, chúng ta cần đăng nhập vào trang web [Zhipu AI (智谱AI)](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) để đăng ký khóa API. Nếu bạn đã đăng ký khóa trước đó, bạn có thể sử dụng lại khóa này.

Đăng nhập vào `Bảng điều khiển thông minh (智控台)`, nhấp vào `Cấu hình mô hình (模型配置)` trên thanh menu trên cùng, nhấp vào `Mô hình ngôn ngữ lớn thị giác (视觉大语言模型)` ở thanh bên trái, tìm `VLLM_ChatGLMVLLM`, nhấp vào nút chỉnh sửa, trong hộp thoại bật lên hãy nhập khóa của bạn vào trường `Khóa API (API密钥)` và nhấp lưu.

Sau khi lưu thành công, đi đến tác tử (agent) bạn cần kiểm thử, nhấp vào `Cấu hình vai trò (配置角色)`, trong nội dung mở ra hãy kiểm tra xem mục `Mô hình ngôn ngữ lớn thị giác (VLLM)` đã chọn mô hình thị giác vừa cấu hình hay chưa. Nhấp lưu.

### Bước 3: Khởi động module xiaozhi-server
Nếu bạn chạy từ mã nguồn, hãy nhập lệnh để khởi động
```
python app.py
```
Nếu bạn chạy bằng Docker, hãy khởi động lại container
```
docker restart xiaozhi-esp32-server
```

Sau khi khởi động, nhật ký (log) có nội dung như sau sẽ được xuất ra.

```
2025-06-01 **** - Giao diện phân tích thị giác là http://192.168.4.7:8003/mcp/vision/explain
2025-06-01 **** - Địa chỉ Websocket là            ws://192.168.4.7:8000/xiaozhi/v1/
2025-06-01 **** - =======Địa chỉ trên là địa chỉ giao thức websocket, vui lòng không truy cập bằng trình duyệt=======
2025-06-01 **** - Nếu muốn kiểm thử websocket, vui lòng khởi động module digital-human và mở trình duyệt để kiểm thử tương tác
2025-06-01 **** - =============================================================
```

Sau khi khởi động, hãy dùng trình duyệt mở liên kết `giao diện phân tích thị giác` trong log để xem kết quả trả về là gì. Nếu bạn dùng Linux và không có trình duyệt, bạn có thể thực thi lệnh sau:
```
curl -i dia_chi_giao_dien_phan_tich_thi_giac_cua_ban
```

Thông thường kết quả sẽ hiển thị như sau
```
Giao diện MCP Vision hoạt động bình thường, địa chỉ giao diện giải thích thị giác là: http://xxxx:8003/mcp/vision/explain
```

Lưu ý: Nếu bạn triển khai trên mạng công cộng (public network) hoặc triển khai bằng Docker, nhất định phải sửa cấu hình sau trong tệp `data/.config.yaml` của bạn
```
server:
  vision_explain: http://ip_hoac_ten_mien_cua_ban:cong/mcp/vision/explain
```

Tại sao vậy? Vì giao diện giải thích thị giác cần được cấp phát xuống thiết bị; nếu địa chỉ của bạn là địa chỉ mạng cục bộ (LAN) hoặc địa chỉ nội bộ của Docker, thiết bị sẽ không thể truy cập được.

Giả sử địa chỉ công cộng của bạn là `111.111.111.111`, khi đó `vision_explain` nên được cấu hình như sau

```
server:
  vision_explain: http://111.111.111.111:8003/mcp/vision/explain
```

Nếu giao diện MCP Vision của bạn hoạt động bình thường và bạn cũng đã thử truy cập bằng trình duyệt để mở thành công `địa chỉ giao diện giải thích thị giác` được cấp phát, hãy chuyển sang bước tiếp theo.

### Bước 4: Đánh thức thiết bị để kích hoạt

Nói với thiết bị: "Hãy mở camera và nói xem bạn nhìn thấy gì"

Chú ý theo dõi log đầu ra của xiaozhi-server để kiểm tra xem có lỗi nào không.
