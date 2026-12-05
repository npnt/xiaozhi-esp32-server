# Hướng dẫn sử dụng plugin thời tiết

## Tổng quan

Plugin thời tiết `get_weather` là một trong những tính năng cốt lõi của trợ lý giọng nói ESP32 XiaoZhi, hỗ trợ tra cứu thông tin thời tiết trên toàn quốc thông qua giọng nói. Plugin này dựa trên API của QWeather (和风天气), cung cấp thông tin thời tiết theo thời gian thực và dự báo thời tiết 7 ngày.

## Hướng dẫn đăng ký API Key

### 1. Đăng ký tài khoản QWeather

1. Truy cập [Bảng điều khiển QWeather](https://console.qweather.com/)
2. Đăng ký tài khoản và hoàn tất xác minh email
3. Đăng nhập vào bảng điều khiển

### 2. Tạo ứng dụng để lấy API Key

1. Sau khi vào bảng điều khiển, nhấn vào ["Quản lý dự án"](https://console.qweather.com/project?lang=zh) ở bên phải → "Tạo dự án"
2. Điền thông tin dự án:
   - **Tên dự án**: ví dụ "Trợ lý giọng nói XiaoZhi"
3. Nhấn lưu
4. Sau khi tạo dự án xong, nhấn "Tạo thông tin xác thực" trong dự án đó
5. Điền thông tin xác thực:
    - **Tên thông tin xác thực**: ví dụ "Trợ lý giọng nói XiaoZhi"
    - **Phương thức xác thực danh tính**: chọn "API Key"
6. Nhấn lưu
7. Sao chép `API Key` trong phần thông tin xác thực, đây là thông tin cấu hình quan trọng thứ nhất

### 3. Lấy API Host

1. Trong bảng điều khiển, nhấn ["Cài đặt"](https://console.qweather.com/setting?lang=zh) → "API Host"
2. Xem địa chỉ `API Host` riêng được cấp cho bạn, đây là thông tin cấu hình quan trọng thứ hai

Sau các thao tác trên, bạn sẽ thu được hai thông tin cấu hình quan trọng: `API Key` và `API Host`.

## Cách cấu hình (chọn một trong hai cách)

### Cách 1. Nếu bạn triển khai bằng Bảng điều khiển thông minh (khuyến nghị)

1. Đăng nhập Bảng điều khiển thông minh
2. Vào trang "Cấu hình vai trò"
3. Chọn tác tử cần cấu hình
4. Nhấn nút "Chỉnh sửa chức năng"
5. Tìm plugin "Tra cứu thời tiết" trong khu vực cấu hình tham số bên phải
6. Tích chọn "Tra cứu thời tiết"
7. Điền thông tin cấu hình quan trọng thứ nhất `API Key` đã sao chép vào mục `Khóa API plugin thời tiết`
8. Điền thông tin cấu hình quan trọng thứ hai `API Host` đã sao chép vào mục `Developer API Host`
9. Lưu cấu hình, sau đó lưu cấu hình tác tử

### Cách 2. Nếu bạn chỉ triển khai đơn mô-đun xiaozhi-server

Cấu hình trong tệp `data/.config.yaml`:

1. Điền thông tin cấu hình quan trọng thứ nhất `API Key` đã sao chép vào mục `api_key`
2. Điền thông tin cấu hình quan trọng thứ hai `API Host` đã sao chép vào mục `api_host`
3. Điền thành phố bạn đang sinh sống vào mục `default_location`, ví dụ `Quảng Châu`

```yaml
plugins:
  get_weather:
    api_key: "Khóa API QWeather của bạn"
    api_host: "Địa chỉ máy chủ API QWeather của bạn"
    default_location: "Thành phố tra cứu mặc định của bạn"
```
