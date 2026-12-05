# Biên dịch firmware ESP32

## Bước 1: Chuẩn bị địa chỉ OTA của bạn

Nếu bạn đang sử dụng phiên bản 0.3.12 của dự án này, dù là triển khai Server đơn giản hay triển khai toàn bộ module thì đều sẽ có địa chỉ OTA.

Do cách thiết lập địa chỉ OTA của triển khai Server đơn giản và triển khai toàn bộ module khác nhau, vui lòng chọn đúng phương thức tương ứng bên dưới:

### Nếu bạn dùng triển khai Server đơn giản
Lúc này, hãy dùng trình duyệt mở địa chỉ OTA của bạn, ví dụ địa chỉ OTA của tôi là:
```
http://192.168.1.25:8003/xiaozhi/ota/
```
Nếu hiển thị "Giao diện OTA hoạt động bình thường, địa chỉ websocket gửi tới thiết bị là: ws://xxx:8000/xiaozhi/v1/".

Bạn có thể khởi động module `digital-human` rồi mở `index.html` để kiểm tra thử xem có kết nối được với địa chỉ websocket mà trang OTA xuất ra hay không.

Nếu không thể truy cập được, bạn cần vào tệp cấu hình `.config.yaml` để sửa địa chỉ `server.websocket`, khởi động lại rồi kiểm tra lại cho đến khi `index.html` có thể truy cập bình thường.

Sau khi thành công, vui lòng chuyển sang Bước 2.

### Nếu bạn dùng triển khai toàn bộ module
Lúc này, hãy dùng trình duyệt mở địa chỉ OTA của bạn, ví dụ địa chỉ OTA của tôi là:
```
http://192.168.1.25:8002/xiaozhi/ota/
```

Nếu hiển thị "Giao diện OTA hoạt động bình thường, số lượng cụm websocket: X". Thì hãy chuyển sang Bước 2.

Nếu hiển thị "Giao diện OTA hoạt động không bình thường", có thể là bạn chưa cấu hình địa chỉ `Websocket` trong `Bảng điều khiển thông minh`. Khi đó hãy:

- 1. Đăng nhập vào Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao (Super Admin)

- 2. Trên menu phía trên, nhấn vào `Quản lý tham số`

- 3. Tìm mục `server.websocket` trong danh sách, nhập địa chỉ `Websocket` của bạn. Ví dụ của tôi là:

```
ws://192.168.1.25:8000/xiaozhi/v1/
```

Sau khi cấu hình xong, hãy tải lại địa chỉ giao diện OTA trên trình duyệt để xem đã hoạt động bình thường chưa. Nếu vẫn chưa bình thường, hãy kiểm tra lại xem Websocket đã khởi động bình thường chưa và đã cấu hình địa chỉ Websocket hay chưa.

## Bước 2: Cấu hình môi trường
Trước tiên hãy cấu hình môi trường dự án theo hướng dẫn này: [《Thiết lập môi trường phát triển ESP IDF 5.3.2 trên Windows và biên dịch XiaoZhi》](https://icnynnzcwou8.feishu.cn/wiki/JEYDwTTALi5s2zkGlFGcDiRknXf)

## Bước 3: Mở tệp cấu hình
Sau khi cấu hình xong môi trường biên dịch, hãy tải mã nguồn dự án xiaozhi-esp32 của Xiage,

Tải tại đây: [Mã nguồn dự án xiaozhi-esp32](https://github.com/78/xiaozhi-esp32).

Sau khi tải xuống, mở tệp `xiaozhi-esp32/main/Kconfig.projbuild`.

## Bước 4: Sửa địa chỉ OTA

Tìm nội dung `default` của `OTA_URL`, đổi `https://api.tenclass.net/xiaozhi/ota/`
   thành địa chỉ của riêng bạn, ví dụ địa chỉ giao diện của tôi là `http://192.168.1.25:8002/xiaozhi/ota/`, thì hãy sửa nội dung thành địa chỉ này.

Trước khi sửa:
```
config OTA_URL
    string "Default OTA URL"
    default "https://api.tenclass.net/xiaozhi/ota/"
    help
        The application will access this URL to check for new firmwares and server address.
```
Sau khi sửa:
```
config OTA_URL
    string "Default OTA URL"
    default "http://192.168.1.25:8002/xiaozhi/ota/"
    help
        The application will access this URL to check for new firmwares and server address.
```

## Bước 4: Thiết lập tham số biên dịch

Thiết lập tham số biên dịch

```
# Mở terminal và di chuyển vào thư mục gốc của xiaozhi-esp32
cd xiaozhi-esp32
# Ví dụ bo mạch tôi dùng là esp32s3, nên đặt mục tiêu biên dịch là esp32s3; nếu bo mạch của bạn là model khác, hãy thay bằng model tương ứng
idf.py set-target esp32s3
# Vào menu cấu hình
idf.py menuconfig
```

Sau khi vào menu cấu hình, tiếp tục vào `Xiaozhi Assistant`, thiết lập `BOARD_TYPE` thành đúng model cụ thể của bo mạch bạn đang dùng.
Lưu lại và thoát ra, quay về cửa sổ dòng lệnh terminal.

## Bước 5: Biên dịch firmware

```
idf.py build
```

## Bước 6: Đóng gói firmware bin

```
cd scripts
python release.py
```

Sau khi lệnh đóng gói trên chạy xong, tệp firmware `merged-binary.bin` sẽ được tạo trong thư mục `build` dưới thư mục gốc của dự án.
`merged-binary.bin` chính là tệp firmware dùng để nạp vào phần cứng.

Lưu ý: Nếu sau khi chạy lệnh thứ hai mà gặp báo lỗi liên quan đến "zip", hãy bỏ qua lỗi này; miễn là tệp firmware `merged-binary.bin` đã được tạo trong thư mục `build` thì sẽ không ảnh hưởng lớn đến bạn, hãy tiếp tục các bước sau.

## Bước 7: Nạp firmware
   Kết nối thiết bị ESP32 với máy tính, sử dụng trình duyệt Chrome và mở đường dẫn sau:

```
https://espressif.github.io/esp-launchpad/
```

Mở hướng dẫn này: [Công cụ Flash / Nạp firmware trên nền Web (không cần môi trường phát triển IDF)](https://ccnphfhqs21z.feishu.cn/wiki/Zpz4wXBtdimBrLk25WdcXzxcnNS).
Cuộn đến mục: `Phương thức 2: Nạp qua trình duyệt WEB ESP-Launchpad`, bắt đầu thực hiện theo hướng dẫn từ mục `3. Nạp firmware / Tải xuống bo mạch phát triển`.

Sau khi nạp thành công và kết nối mạng thành công, hãy đánh thức XiaoZhi bằng từ đánh thức và theo dõi thông tin console do phía server xuất ra.

## Câu hỏi thường gặp
Dưới đây là một số câu hỏi thường gặp để bạn tham khảo:

[1. Tại sao những gì tôi nói lại bị XiaoZhi nhận diện thành nhiều tiếng Hàn, tiếng Nhật, tiếng Anh?](./FAQ.md)

[2. Tại sao xuất hiện lỗi "TTS task error file does not exist"?](./FAQ.md)

[3. TTS thường xuyên thất bại, thường xuyên bị timeout](./FAQ.md)

[4. Dùng WiFi có thể kết nối tới server tự dựng, nhưng chuyển sang chế độ 4G lại không kết nối được](./FAQ.md)

[5. Làm thế nào để cải thiện tốc độ phản hồi hội thoại của XiaoZhi?](./FAQ.md)

[6. Tôi nói rất chậm, mỗi khi ngừng lại là XiaoZhi lại ngắt lời](./FAQ.md)

[7. Tôi muốn điều khiển đèn, điều hòa, bật/tắt máy từ xa thông qua XiaoZhi](./FAQ.md)
