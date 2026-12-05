# Hướng dẫn triển khai cổng kết nối MQTT

Dự án `xiaozhi-esp32-server` có thể kết hợp với dự án mã nguồn mở [xiaozhi-mqtt-gateway](https://github.com/78/xiaozhi-mqtt-gateway) của tác giả để tùy chỉnh đơn giản, qua đó thực hiện kết nối MQTT+UDP cho phần cứng Xiaozhi.
Hướng dẫn này chia thành ba phần; tùy theo việc bạn triển khai toàn bộ module hay triển khai đơn module, hãy chọn phần tương ứng để tích hợp cổng kết nối MQTT:
- Phần 1: Triển khai cổng kết nối MQTT
- Phần 2: Chạy toàn bộ module để thực hiện kết nối MQTT+UDP cho phần cứng Xiaozhi
- Phần 3: Chạy đơn module xiaozhi-server để thực hiện kết nối MQTT+UDP cho phần cứng Xiaozhi

## Giai đoạn chuẩn bị
Chuẩn bị địa chỉ kết nối `mqtt-websocket` của `xiaozhi-server`. Trên cơ sở `địa chỉ websocket` ban đầu của bạn, chỉ cần thêm chuỗi `?from=mqtt_gateway` là sẽ nhận được địa chỉ kết nối `mqtt-websocket`

1. Nếu bạn triển khai từ mã nguồn, địa chỉ `mqtt-websocket` của bạn là:
```
ws://127.0.0.1:8000/xiaozhi/v1/?from=mqtt_gateway
```

2. Nếu bạn triển khai bằng Docker, địa chỉ `mqtt-websocket` của bạn là
```
ws://IP_LAN_may_chu_host_cua_ban:8000/xiaozhi/v1/?from=mqtt_gateway
```

## Lưu ý quan trọng

Nếu bạn triển khai trên máy chủ, cần đảm bảo các cổng `1883`, `8884`, `8007` của máy chủ đều được mở ra bên ngoài. Cổng `8884` chọn loại giao thức là `UDP`, các cổng khác là `TCP`.

Nếu bạn triển khai trên máy chủ, cần đảm bảo các cổng `1883`, `8884`, `8007` của máy chủ đều được mở ra bên ngoài. Cổng `8884` chọn loại giao thức là `UDP`, các cổng khác là `TCP`.

Nếu bạn triển khai trên máy chủ, cần đảm bảo các cổng `1883`, `8884`, `8007` của máy chủ đều được mở ra bên ngoài. Cổng `8884` chọn loại giao thức là `UDP`, các cổng khác là `TCP`.


## Phần 1: Triển khai cổng kết nối MQTT

1. Nhân bản (clone) [dự án xiaozhi-mqtt-gateway đã được tùy chỉnh](https://github.com/xinnan-tech/xiaozhi-mqtt-gateway.git):
```bash
git clone https://ghfast.top/https://github.com/xinnan-tech/xiaozhi-mqtt-gateway.git
cd xiaozhi-mqtt-gateway
```

2. Cài đặt các gói phụ thuộc:
```bash
npm install
npm install -g pm2
```

3. Cấu hình `config.json`:
```bash
cp config/mqtt.json.example config/mqtt.json
```

4. Chỉnh sửa tệp cấu hình config/mqtt.json, thay thế địa chỉ `mqtt-websocket` ở phần `Giai đoạn chuẩn bị` của bài viết này vào mục `chat_servers`. Ví dụ, đối với `xiaozhi-server` triển khai từ mã nguồn thì cấu hình sẽ như sau:

``` 
{
    "production": {
        "chat_servers": [
            "ws://127.0.0.1:8000/xiaozhi/v1/?from=mqtt_gateway"
        ]
    },
    "debug": false,
    "max_mqtt_payload_size": 8192,
    "mcp_client": {
        "capabilities": {
        },
        "client_info": {
            "name": "xiaozhi-mqtt-client",
            "version": "1.0.0"
        },
        "max_tools_count": 128
    }
}
```
5. Tạo tệp `.env` ở thư mục gốc của dự án và thiết lập các biến môi trường sau:
```
PUBLIC_IP=your-ip         # IP công cộng của máy chủ
MQTT_PORT=1883            # Cổng máy chủ MQTT
UDP_PORT=8884             # Cổng máy chủ UDP
API_PORT=8007             # Cổng API quản trị
MQTT_SIGNATURE_KEY=test   # Khóa chữ ký MQTT
SERVER_SECRET=Te1st12134  # Khóa bí mật máy chủ, vui lòng giữ đồng nhất với Bảng điều khiển thông minh (server.secret) hoặc đồng nhất với xiaozhi-server (server.auth_key)
```
Vui lòng lưu ý cấu hình `PUBLIC_IP`, đảm bảo giá trị này khớp với IP công cộng thực tế; nếu có tên miền thì điền tên miền.

`MQTT_SIGNATURE_KEY` là khóa dùng để xác thực kết nối MQTT, tốt nhất nên đặt phức tạp một chút, nên có độ dài từ 8 ký tự trở lên và bao gồm cả chữ hoa lẫn chữ thường; khóa này sẽ được dùng lại ở các bước sau.

- Lưu ý không dùng mật khẩu đơn giản, ví dụ như `123456`, `test`, v.v.
- Lưu ý không dùng mật khẩu đơn giản, ví dụ như `123456`, `test`, v.v.
- Lưu ý không dùng mật khẩu đơn giản, ví dụ như `123456`, `test`, v.v.

`SERVER_SECRET` được dùng để tạo thông tin xác thực cho kết nối websocket.

1. Nếu bạn triển khai toàn bộ module và trong phần quản lý tham số của Bảng điều khiển thông minh (智控台) bạn đã đặt `server.auth.enabled` thành `true`, thì `SERVER_SECRET` cần phải khớp với (`server.secret`) trên Bảng điều khiển thông minh.

2. Nếu bạn triển khai đơn module và trong tệp cấu hình bạn đã đặt `server.auth.enabled` thành `true`, thì `SERVER_SECRET` cần phải khớp với (`server.auth_key`) trong tệp cấu hình.


6. Khởi động cổng kết nối MQTT
```
# Khởi động dịch vụ
pm2 start ecosystem.config.js

# Xem nhật ký (log)
pm2 logs xz-mqtt
```

Khi bạn thấy log như sau, điều đó có nghĩa là cổng kết nối MQTT đã khởi động thành công:
```
0|xz-mqtt  | 2025-09-11T12:14:48: Máy chủ MQTT đang lắng nghe trên cổng 1883
0|xz-mqtt  | 2025-09-11T12:14:48: Máy chủ UDP đang lắng nghe trên x.x.x.x:8884
```

Nếu cần khởi động lại cổng kết nối MQTT, hãy thực thi lệnh sau:
```
pm2 restart xz-mqtt
```

## Phần 2: Chạy toàn bộ module để thực hiện kết nối MQTT+UDP cho phần cứng Xiaozhi

Kiểm tra số phiên bản ở cuối trang chủ Bảng điều khiển thông minh (智控台) của bạn để xác nhận phiên bản có từ `0.7.7` trở lên hay không. Nếu chưa đạt, bạn cần nâng cấp Bảng điều khiển thông minh.

1. Ở phía trên Bảng điều khiển thông minh, nhấp vào `Quản lý tham số (参数管理)`, tìm kiếm `server.mqtt_gateway`, nhấp chỉnh sửa và điền `PUBLIC_IP`+`:`+`MQTT_PORT` đã thiết lập trong tệp `.env`. Tương tự như sau
```
192.168.0.7:1883
```
2. Ở phía trên Bảng điều khiển thông minh, nhấp vào `Quản lý tham số (参数管理)`, tìm kiếm `server.mqtt_signature_key`, nhấp chỉnh sửa và điền `MQTT_SIGNATURE_KEY` đã thiết lập trong tệp `.env`.

3. Ở phía trên Bảng điều khiển thông minh, nhấp vào `Quản lý tham số (参数管理)`, tìm kiếm `server.udp_gateway`, nhấp chỉnh sửa và điền `PUBLIC_IP`+`:`+`UDP_PORT` đã thiết lập trong tệp `.env`. Tương tự như sau
```
192.168.0.7:8884
```
4. Ở phía trên Bảng điều khiển thông minh, nhấp vào `Quản lý tham số (参数管理)`, tìm kiếm `server.mqtt_manager_api`, nhấp chỉnh sửa và điền `PUBLIC_IP`+`:`+`API_PORT` đã thiết lập trong tệp `.env`. Tương tự như sau
```
192.168.0.7:8007
```

Sau khi hoàn tất các cấu hình trên, bạn có thể sử dụng lệnh curl để kiểm chứng xem địa chỉ OTA của bạn có cấp phát cấu hình mqtt xuống hay không; hãy thay `http://localhost:8002/xiaozhi/ota/` bên dưới thành địa chỉ OTA của bạn
```
curl 'http://localhost:8002/xiaozhi/ota/' \
  -H 'Content-Type: application/json' \
  -H 'Client-Id: 7b94d69a-9808-4c59-9c9b-704333b38aff' \
  -H 'Device-Id: 11:22:33:44:55:66' \
  --data-raw $'{\n  "application": {\n    "version": "1.0.1",\n    "elf_sha256": "1"\n  },\n  "board": {\n    "mac": "11:22:33:44:55:66"\n  }\n}'
```

Nếu nội dung trả về có chứa cấu hình liên quan đến `mqtt`, điều đó có nghĩa là cấu hình đã thành công. Tương tự như sau

```
{"server_time":{"timestamp":1757567894012,"timeZone":"Asia/Shanghai","timezone_offset":480},"activation":{"code":"460609","message":"http://xiaozhi.server.com\n460609","challenge":"11:22:33:44:55:66"},"firmware":{"version":"1.0.1","url":"http://xiaozhi.server.com:8002/xiaozhi/otaMag/download/NOT_ACTIVATED_FIRMWARE_THIS_IS_A_INVALID_URL"},"websocket":{"url":"ws://192.168.4.23:8000/xiaozhi/v1/"},"mqtt":{"endpoint":"192.168.0.7:1883","client_id":"GID_default@@@11_22_33_44_55_66@@@7b94d69a-9808-4c59-9c9b-704333b38aff","username":"eyJpcCI6IjA6MDowOjA6MDowOjA6MSJ9","password":"Y8XP9xcUhVIN9OmbCHT9ETBiYNE3l3Z07Wk46wV9PE8=","publish_topic":"device-server","subscribe_topic":"devices/p2p/11_22_33_44_55_66"}}
```

Do thông tin MQTT cần được cấp phát thông qua địa chỉ OTA, vì vậy bạn chỉ cần đảm bảo có thể kết nối bình thường tới địa chỉ OTA của máy chủ, sau đó khởi động lại và đánh thức thiết bị là được.

Sau khi đánh thức, hãy theo dõi log của mqtt-gateway để xác nhận xem có log kết nối thành công hay không.
```
pm2 logs xz-mqtt
```

## Phần 3: Chạy đơn module xiaozhi-server để thực hiện kết nối MQTT+UDP cho phần cứng Xiaozhi

Mở tệp `data/.config.yaml` của bạn, dưới mục `server` tìm `mqtt_gateway` và điền `PUBLIC_IP`+`:`+`MQTT_PORT` đã thiết lập trong tệp `.env`. Tương tự như sau
```
192.168.0.7:1883
```
Dưới mục `server` tìm `mqtt_signature_key` và điền `MQTT_SIGNATURE_KEY` đã thiết lập trong tệp `.env`.

Dưới mục `server` tìm `udp_gateway` và điền `PUBLIC_IP`+`:`+`UDP_PORT` đã thiết lập trong tệp `.env`. Tương tự như sau
```
192.168.0.7:8884
```

Sau khi hoàn tất các cấu hình trên, bạn có thể sử dụng lệnh curl để kiểm chứng xem địa chỉ OTA của bạn có cấp phát cấu hình mqtt xuống hay không; hãy thay `http://localhost:8002/xiaozhi/ota/` bên dưới thành địa chỉ OTA của bạn
```
curl 'http://localhost:8002/xiaozhi/ota/' \
  -H 'Device-Id: 11:22:33:44:55:66' \
  --data-raw $'{\n  "application": {\n    "version": "1.0.1",\n    "elf_sha256": "1"\n  },\n  "board": {\n    "mac": "11:22:33:44:55:66"\n  }\n}'
```

Nếu nội dung trả về có chứa cấu hình liên quan đến `mqtt`, điều đó có nghĩa là cấu hình đã thành công. Tương tự như sau
```
{"server_time":{"timestamp":1758781561083,"timeZone":"GMT+08:00","timezone_offset":480},"activation":{"code":"527111","message":"http://xiaozhi.server.com\n527111","challenge":"11:22:33:44:55:66"},"firmware":{"version":"1.0.1","url":"http://xiaozhi.server.com:8002/xiaozhi/otaMag/download/NOT_ACTIVATED_FIRMWARE_THIS_IS_A_INVALID_URL"},"websocket":{"url":"ws://192.168.1.15:8000/xiaozhi/v1/"},"mqtt":{"endpoint":"192.168.1.15:1883","client_id":"GID_default@@@11_22_33_44_55_66@@@11_22_33_44_55_66","username":"eyJpcCI6IjE5Mi4xNjguMS4xNSJ9","password":"fjAYs49zTJecWqJ3jBt+kqxVn/x7vkXRAc85ak/va7Y=","publish_topic":"device-server","subscribe_topic":"devices/p2p/11_22_33_44_55_66"}}
```

Do thông tin MQTT cần được cấp phát thông qua địa chỉ OTA, vì vậy bạn chỉ cần đảm bảo có thể kết nối bình thường tới địa chỉ OTA của máy chủ, sau đó khởi động lại và đánh thức thiết bị là được.

Sau khi đánh thức, hãy theo dõi log của mqtt-gateway để xác nhận xem có log kết nối thành công hay không.
```
pm2 logs xz-mqtt
```
