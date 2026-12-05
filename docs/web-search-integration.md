# Hướng dẫn sử dụng plugin tìm kiếm trực tuyến

## Giới thiệu chức năng

Plugin tìm kiếm trực tuyến `web_search` hỗ trợ tìm kiếm thông tin trực tuyến theo thời gian thực trong quá trình hội thoại và trả về kết quả. Plugin hỗ trợ ba nguồn tìm kiếm: Metaso (秘塔), Tavily và Serply; người dùng có thể chọn một trong số đó tùy theo nhu cầu.

## Hướng dẫn đăng ký API Key

Hiện tại chúng tôi đã tích hợp `Metaso Search`, `Tavily Search` và `Serply Search`.
- Tavily Search: Miễn phí hạn mức 1000 lượt mỗi tháng.
- Metaso Search: Sở hữu nguồn dữ liệu nội địa Trung Quốc có chất lượng khá cao.
- Serply Search: Trả về kết quả tìm kiếm Google, tặng 2500 lượt miễn phí khi đăng ký, sau khi dùng hết hạn mức cần trả phí.

## Hướng dẫn đăng ký API Key

### Cách 1: Sử dụng Metaso Search

- Truy cập [Metaso Search API](https://metaso.cn/search-api/api-keys), đăng ký và đăng nhập tài khoản
- Tại trang quản lý khóa API, nhấn "Tạo Key mới"
- Sao chép API Key được tạo (có tiền tố `mk-`), đây là thông tin quan trọng cần thiết để cấu hình

### Cách 2: Sử dụng Tavily Search

- Truy cập [Bảng điều khiển Tavily](https://app.tavily.com/home), đăng ký và đăng nhập tài khoản
- Tạo API Key trong bảng điều khiển
- Sao chép API Key được tạo (có tiền tố `tvly-`), đây là thông tin quan trọng cần thiết để cấu hình

### Cách 3: Sử dụng Serply Search

- Truy cập [Serply](https://serply.io), đăng ký và đăng nhập tài khoản
- Tạo API Key trong bảng điều khiển
- Sao chép API Key được tạo, đây là thông tin quan trọng cần thiết để cấu hình
- Tài liệu API xem tại [Tài liệu Serply](https://serply.io/docs)

## Cách cấu hình

### Cách 1. Triển khai bằng Bảng điều khiển thông minh (khuyến nghị)

- Đăng nhập Bảng điều khiển thông minh
- Vào trang "Cấu hình vai trò", chọn tác tử cần cấu hình
- Nhấn nút "Chỉnh sửa chức năng", tìm plugin "Tìm kiếm trực tuyến" trong khu vực cấu hình tham số bên phải
- Tích chọn "Tìm kiếm trực tuyến"
- Điền nguồn tìm kiếm (`metaso`, `tavily` hoặc `serply`) và điền `API Key` tương ứng vào mục cấu hình
- Lưu cấu hình, sau đó lưu cấu hình tác tử

### Cách 2. Triển khai đơn mô-đun xiaozhi-server

Cấu hình trong tệp `data/.config.yaml`:

- Điền nguồn tìm kiếm vào mục `provider`, các giá trị hợp lệ là `metaso`, `tavily` hoặc `serply`
- Điền API Key đã đăng ký vào mục `api_key`

```yaml
plugins:
  web_search:
    provider: "metaso"
    api_key: "API Key của bạn"
```

Nếu muốn tùy chỉnh số lượng kết quả trả về và mô tả công cụ, có thể cấu hình thêm `max_results` và `description`:

```yaml
plugins:
  web_search:
    provider: "metaso"
    description: "Công cụ tìm kiếm trực tuyến. Sử dụng công cụ này khi người dùng cần tìm kiếm thông tin trên mạng một cách rõ ràng."
    max_results: 5
    api_key: "API Key của bạn"
```

Đồng thời bảo đảm `web_search` đã được bật trong danh sách `functions`:

```yaml
plugins:
  functions:
    - web_search
```

Sau khi cấu hình xong, khởi động lại dịch vụ để áp dụng.
