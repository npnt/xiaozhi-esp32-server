# Hướng dẫn biên dịch Docker image cục bộ

Hiện tại dự án đã sử dụng tính năng `tự động biên dịch Docker image` của `github`. Nếu bạn pull image do dự án phát hành và không có nhu cầu tự biên dịch image, hãy bỏ qua tài liệu này.

Nếu bạn đã chỉnh sửa mã nguồn và muốn triển khai chạy bằng `docker`, bạn có thể làm theo các bước sau:

## 1. Chuẩn bị môi trường

Cài đặt Docker:
```bash
sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

## 2. Biên dịch image

Khi đã chỉnh sửa xong mã nguồn và cần biên dịch image mới, bạn cần thực hiện theo các bước sau:

Chuẩn bị sẵn `ten_nguoi_dung_cua_ban` và `phien_ban_moi`.
- `ten_nguoi_dung_cua_ban` là tên người dùng bạn đã đăng ký trên `docker hub`, ví dụ `xiaozhi`. Tất nhiên, nếu bạn không cần đẩy lên `docker hub`, bạn có thể tự đặt tùy ý.
- `phien_ban_moi` là phiên bản image bạn biên dịch, ví dụ `1.2.3`. Bạn có thể tùy chỉnh theo nhu cầu hoặc sử dụng định dạng ngày (ví dụ `20260609`), chủ yếu để dễ phân biệt với phiên bản đang chạy hiện tại, đồng thời giúp bạn dễ nhớ thời điểm đã build ở lần sau. Lưu ý không đặt trùng với phiên bản đang chạy trên máy cục bộ của bạn.

Đi vào thư mục gốc của dự án `xiaozhi-esp32-server`, biên dịch hai image là server và web:

```bash
cd thu_muc_goc_du_an

# Biên dịch server image
docker build -f Dockerfile-server -t ten_nguoi_dung_cua_ban/xiaozhi-esp32-server:phien_ban_moi .

# Biên dịch web image
docker build -f Dockerfile-web -t ten_nguoi_dung_cua_ban/xiaozhi-esp32-server-web:phien_ban_moi .

```

## 3. Chỉnh sửa cấu hình docker-compose

```bash
cd main/xiaozhi-server
```

Chỉnh sửa tệp `docker-compose_all.yml`, thay thế phiên bản image bằng phiên bản bạn vừa biên dịch:

```yaml
services:
  xiaozhi-esp32-server:
    image: ten_nguoi_dung_cua_ban/xiaozhi-esp32-server:phien_ban_moi   # Sửa thành địa chỉ image của bạn
    ...

  xiaozhi-esp32-server-web:
    image: ten_nguoi_dung_cua_ban/xiaozhi-esp32-server-web:phien_ban_moi   # Sửa thành địa chỉ image của bạn
    ...
```

## 4. Khởi động lại dịch vụ

```bash
# Dừng container cũ
docker compose -f docker-compose_all.yml down

# Khởi chạy container mới
docker compose -f docker-compose_all.yml up -d
```

## 5. Xác minh

Xem log để xác nhận dịch vụ khởi động bình thường:

```bash
# Xem log của server
docker logs -f -n 50 xiaozhi-esp32-server

# Xem log của web
docker logs -f -n 50 xiaozhi-esp32-server-web
```
