# Hướng dẫn triển khai và sử dụng điểm truy cập MCP

Hướng dẫn này gồm 3 phần
- 1. Cách triển khai dịch vụ điểm truy cập MCP
- 2. Cách cấu hình điểm truy cập MCP khi triển khai toàn bộ mô-đun
- 3. Cách cấu hình điểm truy cập MCP khi triển khai đơn mô-đun

# 1. Cách triển khai dịch vụ điểm truy cập MCP

## Bước 1: Tải mã nguồn dự án điểm truy cập MCP

Mở trình duyệt và truy cập [địa chỉ dự án điểm truy cập MCP](https://github.com/xinnan-tech/mcp-endpoint-server)

Sau khi mở trang, tìm nút màu xanh lá có chữ `Code`, nhấp vào đó, bạn sẽ thấy nút `Download ZIP`.

Nhấp vào nút đó để tải tệp nén mã nguồn dự án. Sau khi tải về máy tính và giải nén, thư mục lúc này có thể có tên là `mcp-endpoint-server-main`, bạn cần đổi tên thành `mcp-endpoint-server`.

## Bước 2: Khởi động chương trình
Đây là một dự án rất đơn giản, khuyến nghị chạy bằng docker. Tuy nhiên, nếu không muốn sử dụng docker, bạn có thể tham khảo [trang này](https://github.com/xinnan-tech/mcp-endpoint-server/blob/main/README_dev.md) để chạy bằng mã nguồn. Dưới đây là hướng dẫn chạy bằng docker

```
# Truy cập thư mục gốc mã nguồn của dự án
cd mcp-endpoint-server

# Xóa bộ nhớ đệm (cache)
docker compose -f docker-compose.yml down
docker stop mcp-endpoint-server
docker rm mcp-endpoint-server
docker rmi ghcr.nju.edu.cn/xinnan-tech/mcp-endpoint-server:latest

# Khởi động container docker
docker compose -f docker-compose.yml up -d
# Xem nhật ký (log)
docker logs -f mcp-endpoint-server
```

Lúc này, log sẽ xuất ra nội dung tương tự như sau
```
250705 INFO-=====Các địa chỉ dưới đây lần lượt là địa chỉ điểm truy cập MCP cho Bảng điều khiển thông minh/Đơn mô-đun====
250705 INFO-Cấu hình tham số MCP bảng điều khiển thông minh: http://172.22.0.2:8004/mcp_endpoint/health?key=abc
250705 INFO-Điểm truy cập MCP triển khai đơn mô-đun: ws://172.22.0.2:8004/mcp_endpoint/mcp/?token=def
250705 INFO-=====Vui lòng chọn sử dụng theo mô hình triển khai cụ thể, không tiết lộ cho bất kỳ ai======
```

Hãy sao chép hai địa chỉ API này ra:

Do bạn triển khai bằng docker, tuyệt đối không được sử dụng trực tiếp các địa chỉ trên!

Do bạn triển khai bằng docker, tuyệt đối không được sử dụng trực tiếp các địa chỉ trên!

Do bạn triển khai bằng docker, tuyệt đối không được sử dụng trực tiếp các địa chỉ trên!

Trước tiên hãy sao chép các địa chỉ đó ra bản nháp, bạn cần biết IP mạng nội bộ (LAN) của máy tính mình là gì, ví dụ IP LAN máy tính của tôi là `192.168.1.25`, khi đó
hai địa chỉ API ban đầu của tôi là
```
Cấu hình tham số MCP bảng điều khiển thông minh: http://172.22.0.2:8004/mcp_endpoint/health?key=abc
Điểm truy cập MCP triển khai đơn mô-đun: ws://172.22.0.2:8004/mcp_endpoint/mcp/?token=def
```
sẽ phải đổi thành
```
Cấu hình tham số MCP bảng điều khiển thông minh: http://192.168.1.25:8004/mcp_endpoint/health?key=abc
Điểm truy cập MCP triển khai đơn mô-đun: ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=def
```

Sau khi sửa xong, hãy dùng trình duyệt truy cập trực tiếp vào `Cấu hình tham số MCP bảng điều khiển thông minh`. Khi trình duyệt hiển thị đoạn mã tương tự như sau, nghĩa là đã thành công.
```
{"result":{"status":"success","connections":{"tool_connections":0,"robot_connections":0,"total_connections":0}},"error":null,"id":null,"jsonrpc":"2.0"}
```

Hãy lưu lại hai `địa chỉ API` ở trên để sử dụng ở bước tiếp theo.

# 2. Cách cấu hình điểm truy cập MCP khi triển khai toàn bộ mô-đun
Trước tiên, bạn cần bật tính năng điểm truy cập MCP. Trong Bảng điều khiển thông minh, nhấp vào `Từ điển tham số` ở thanh trên cùng, trong menu thả xuống, nhấp vào trang `Cấu hình chức năng hệ thống`. Trên trang này, tích chọn `Điểm truy cập MCP`, sau đó nhấp `Lưu cấu hình`. Tại trang `Cấu hình vai trò`, nhấp nút `Chỉnh sửa chức năng` là sẽ thấy tính năng `điểm truy cập mcp`.

Nếu bạn triển khai toàn bộ mô-đun, hãy dùng tài khoản quản trị viên đăng nhập vào Bảng điều khiển thông minh, nhấp vào `Từ điển tham số` ở phía trên và chọn chức năng `Quản lý tham số`.

Sau đó tìm kiếm tham số `server.mcp_endpoint`, lúc này giá trị của nó phải là `null`.
Nhấp vào nút chỉnh sửa, dán `Cấu hình tham số MCP bảng điều khiển thông minh` lấy được ở bước trước vào mục `Giá trị tham số`. Sau đó lưu lại.

Nếu lưu thành công, nghĩa là mọi thứ đã suôn sẻ, bạn có thể vào mục Agent (智能体) để kiểm tra kết quả. Nếu không thành công, nghĩa là Bảng điều khiển thông minh không thể truy cập vào điểm truy cập MCP, khả năng cao là do tường lửa mạng hoặc chưa điền đúng IP mạng LAN.

# 3. Cách cấu hình điểm truy cập MCP khi triển khai đơn mô-đun

Nếu bạn triển khai đơn mô-đun, hãy tìm tệp cấu hình `data/.config.yaml` của bạn.
Tìm kiếm `mcp_endpoint` trong tệp cấu hình, nếu không thấy thì hãy thêm cấu hình `mcp_endpoint`. Tương tự như cấu hình của tôi dưới đây
```
server:
  websocket: ws://ip_hoặc_tên_miền_của_bạn:cổng/xiaozhi/v1/
  http_port: 8002
log:
  log_level: INFO

# Tại đây có thể còn nhiều cấu hình khác..

mcp_endpoint: địa_chỉ_websocket_điểm_truy_cập_của_bạn
```
Lúc này, hãy dán `Điểm truy cập MCP triển khai đơn mô-đun` thu được ở phần `Cách triển khai dịch vụ điểm truy cập MCP` vào `mcp_endpoint`. Tương tự như sau

```
server:
  websocket: ws://ip_hoặc_tên_miền_của_bạn:cổng/xiaozhi/v1/
  http_port: 8002
log:
  log_level: INFO

# Tại đây có thể còn nhiều cấu hình khác

mcp_endpoint: ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=def
```

Sau khi cấu hình xong, khi khởi động đơn mô-đun sẽ xuất ra log như sau.
```
250705[__main__]-INFO-Khởi tạo thành phần: vad thành công SileroVAD
250705[__main__]-INFO-Khởi tạo thành phần: asr thành công FunASRServer
250705[__main__]-INFO-API OTA là              http://192.168.1.25:8002/xiaozhi/ota/
250705[__main__]-INFO-API phân tích thị giác là http://192.168.1.25:8002/mcp/vision/explain
250705[__main__]-INFO-Điểm truy cập mcp là    ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
250705[__main__]-INFO-Địa chỉ Websocket là    ws://192.168.1.25:8000/xiaozhi/v1/
250705[__main__]-INFO-=======Địa chỉ trên là địa chỉ giao thức websocket, vui lòng không truy cập bằng trình duyệt=======
250705[__main__]-INFO-Nếu muốn kiểm tra websocket, vui lòng khởi động mô-đun digital-human và mở trình duyệt để tương tác kiểm tra
250705[__main__]-INFO-=============================================================
```

Như trên, nếu xuất ra dòng `Điểm truy cập mcp là` có chứa `ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc` nghĩa là đã cấu hình thành công.
