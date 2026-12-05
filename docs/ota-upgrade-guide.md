# Hướng dẫn cấu hình nâng cấp OTA firmware tự động cho triển khai đơn module

Hướng dẫn này sẽ giúp bạn cấu hình tính năng nâng cấp OTA firmware tự động trong kịch bản **triển khai đơn module**, nhằm thực hiện cập nhật tự động firmware cho thiết bị.

Nếu bạn đã sử dụng **triển khai toàn bộ module**, vui lòng bỏ qua hướng dẫn này.

## Giới thiệu tính năng

Trong triển khai đơn module, xiaozhi-server tích hợp sẵn tính năng quản lý firmware OTA, có thể tự động phát hiện phiên bản thiết bị và cấp phát firmware nâng cấp. Hệ thống sẽ căn cứ vào mẫu thiết bị (device model) và phiên bản hiện tại để tự động đối khớp và đẩy xuống phiên bản firmware mới nhất.

## Điều kiện tiên quyết

- Bạn đã thực hiện thành công **triển khai đơn module** và đang chạy xiaozhi-server
- Thiết bị có thể kết nối bình thường tới máy chủ

## Bước 1: Chuẩn bị tệp firmware

### 1. Tạo thư mục lưu trữ firmware

Tệp firmware cần được đặt trong thư mục `data/bin/`. Nếu thư mục này chưa tồn tại, vui lòng tạo thủ công:

```bash
mkdir -p data/bin
```

### 2. Quy tắc đặt tên tệp firmware

Tệp firmware bắt buộc phải tuân theo định dạng đặt tên sau:

```
{mau_thiet_bi}_{so_phien_ban}.bin
```

**Giải thích quy tắc đặt tên:**
- `mau_thiet_bi`: Tên mẫu của thiết bị, ví dụ: `lichuang-dev`, `bread-compact-wifi`, v.v.
- `so_phien_ban`: Số phiên bản firmware, bắt buộc phải bắt đầu bằng chữ số, hỗ trợ chữ số, chữ cái, dấu chấm, dấu gạch dưới và dấu gạch ngang, ví dụ: `1.6.6`, `2.0.0`, v.v.
- Phần mở rộng của tệp bắt buộc phải là `.bin`

**Ví dụ đặt tên:**
```
bread-compact-wifi_1.6.6.bin
lichuang-dev_2.0.0.bin
```

### 3. Đặt tệp firmware vào thư mục

Sao chép tệp firmware đã chuẩn bị (tệp `.bin`) vào thư mục `data/bin/`:

Điều quan trọng nhắc lại ba lần: Tệp bin để nâng cấp là `xiaozhi.bin`, không phải tệp firmware đầy đủ `merged-binary.bin`!

Điều quan trọng nhắc lại ba lần: Tệp bin để nâng cấp là `xiaozhi.bin`, không phải tệp firmware đầy đủ `merged-binary.bin`!

Điều quan trọng nhắc lại ba lần: Tệp bin để nâng cấp là `xiaozhi.bin`, không phải tệp firmware đầy đủ `merged-binary.bin`!

```bash
cp xiaozhi.bin data/bin/mau_thiet_bi_so_phien_ban.bin
```

Ví dụ:
```bash
cp xiaozhi.bin data/bin/bread-compact-wifi_1.6.6.bin
```

## Bước 2: Cấu hình địa chỉ truy cập công cộng (chỉ cần thiết khi triển khai trên mạng công cộng)

**Lưu ý: Bước này chỉ áp dụng cho kịch bản triển khai đơn module trên mạng công cộng.**

Nếu xiaozhi-server của bạn được triển khai trên mạng công cộng (sử dụng IP công cộng hoặc tên miền), **bắt buộc** phải cấu hình tham số `server.vision_explain`, vì địa chỉ tải xuống firmware OTA sẽ sử dụng tên miền và cổng trong cấu hình này.

Nếu bạn triển khai trong mạng cục bộ (LAN), bạn có thể bỏ qua bước này.

### Tại sao phải cấu hình tham số này?

Trong triển khai đơn module, khi hệ thống tạo địa chỉ tải xuống firmware, nó sẽ sử dụng tên miền và cổng được cấu hình trong `vision_explain` làm địa chỉ cơ sở. Nếu không cấu hình hoặc cấu hình sai, thiết bị sẽ không thể truy cập vào địa chỉ tải xuống firmware.

### Phương thức cấu hình

Mở tệp `data/.config.yaml`, tìm phần cấu hình `server` và thiết lập tham số `vision_explain`:

```yaml
server:
  vision_explain: http://ten_mien_hoac_ip_cua_ban:cong/mcp/vision/explain
```

**Ví dụ cấu hình:**

Triển khai mạng cục bộ (mặc định):
```yaml
server:
  vision_explain: http://192.168.1.100:8003/mcp/vision/explain
```

Triển khai tên miền công cộng:
```yaml
server:
  vision_explain: http://yourdomain.com:8003/mcp/vision/explain
```

### Lưu ý

- Tên miền hoặc IP phải là địa chỉ mà thiết bị có thể truy cập được
- Nếu sử dụng Docker để triển khai, không được dùng địa chỉ nội bộ của Docker (như 127.0.0.1 hoặc localhost)
- Nếu bạn sử dụng reverse proxy nginx, vui lòng điền địa chỉ và cổng hướng ra bên ngoài, không phải cổng mà dự án này đang chạy


## Câu hỏi thường gặp

### 1. Thiết bị không nhận được bản cập nhật firmware

**Nguyên nhân có thể xảy ra và cách khắc phục:**

- Kiểm tra xem tên tệp firmware có tuân thủ đúng quy tắc `{mau_thiet_bi}_{so_phien_ban}.bin` hay không
- Kiểm tra xem tệp firmware đã được đặt đúng vào thư mục `data/bin/` hay chưa
- Kiểm tra xem mẫu thiết bị (device model) có khớp với tên mẫu trong tên tệp firmware hay không
- Kiểm tra xem số phiên bản firmware có cao hơn phiên bản hiện tại của thiết bị hay không
- Xem nhật ký (log) của máy chủ để xác nhận yêu cầu OTA có được xử lý bình thường hay không

### 2. Thiết bị báo không thể truy cập địa chỉ tải xuống

**Nguyên nhân có thể xảy ra và cách khắc phục:**

- Kiểm tra xem tên miền hoặc IP được cấu hình trong `server.vision_explain` có chính xác hay không
- Xác nhận số cổng được cấu hình chính xác (mặc định là 8003)
- Nếu triển khai trên mạng công cộng, đảm bảo thiết bị có thể truy cập địa chỉ công cộng đó
- Nếu triển khai bằng Docker, đảm bảo không sử dụng địa chỉ nội bộ (127.0.0.1)
- Kiểm tra xem tường lửa đã mở cổng tương ứng hay chưa
- Nếu bạn sử dụng reverse proxy nginx, vui lòng điền địa chỉ và cổng hướng ra bên ngoài, không phải cổng mà dự án này đang chạy

### 3. Làm thế nào để xác nhận phiên bản hiện tại của thiết bị

Xem log yêu cầu OTA, trong log sẽ hiển thị số phiên bản do thiết bị báo cáo lên:

```
[ota_handler] - Thiết bị AA:BB:CC:DD:EE:FF đã có firmware mới nhất: 1.6.6
```

### 4. Tệp firmware sau khi đặt vào thư mục vẫn chưa có hiệu lực

Hệ thống có thời gian lưu bộ nhớ đệm (cache) là 30 giây (mặc định), bạn có thể:
- Chờ 30 giây rồi mới cho thiết bị gửi lại yêu cầu OTA
- Khởi động lại dịch vụ xiaozhi-server
- Điều chỉnh cấu hình `firmware_cache_ttl` thành khoảng thời gian ngắn hơn
