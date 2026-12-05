# Cấu hình máy chủ tùy chỉnh dựa trên firmware đã biên dịch sẵn của XiaGe

## Bước 1: Xác nhận phiên bản
Nạp [firmware phiên bản từ 1.6.1 trở lên](https://github.com/78/xiaozhi-esp32/releases) đã được XiaGe biên dịch sẵn

## Bước 2: Chuẩn bị địa chỉ OTA của bạn
Nếu bạn triển khai đầy đủ mô-đun theo hướng dẫn thì sẽ có địa chỉ OTA.

Lúc này, hãy dùng trình duyệt mở địa chỉ OTA của bạn, ví dụ địa chỉ OTA của tôi là:
```
https://2662r3426b.vicp.fun/xiaozhi/ota/
```

Nếu hiển thị "OTA接口运行正常，websocket集群数量：X" (Giao diện OTA hoạt động bình thường, số lượng cụm WebSocket: X), hãy tiếp tục bước sau.

Nếu hiển thị "OTA接口运行不正常" (Giao diện OTA hoạt động không bình thường), nhiều khả năng là bạn chưa cấu hình địa chỉ `Websocket` trong `Bảng điều khiển thông minh` (智控台). Khi đó hãy thực hiện như sau:

- 1. Đăng nhập vào Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao

- 2. Trên menu phía trên, nhấp vào `参数管理` (Quản lý tham số)

- 3. Trong danh sách, tìm mục `server.websocket` và nhập địa chỉ `Websocket` của bạn. Ví dụ của tôi là:

```
wss://2662r3426b.vicp.fun/xiaozhi/v1/
```

Sau khi cấu hình xong, hãy dùng trình duyệt tải lại trang địa chỉ giao diện OTA của bạn để kiểm tra xem đã bình thường chưa. Nếu vẫn chưa bình thường, hãy kiểm tra lại một lần nữa xem WebSocket đã khởi động bình thường và đã cấu hình địa chỉ WebSocket hay chưa.

## Bước 3: Vào chế độ cấu hình mạng
Vào chế độ cấu hình mạng của thiết bị, ở phía trên trang, nhấp vào "Tùy chọn nâng cao" (高级选项), nhập địa chỉ `ota` máy chủ của bạn vào bên trong, nhấp Lưu, rồi khởi động lại thiết bị
![Vui lòng tham khảo - Cài đặt địa chỉ OTA](../docs/images/firmware-setting-ota.png)

## Bước 4: Đánh thức XiaoZhi và xem log đầu ra

Đánh thức XiaoZhi và kiểm tra xem log có xuất ra bình thường không.


## Câu hỏi thường gặp
Dưới đây là một số câu hỏi thường gặp để bạn tham khảo:

[1. Tại sao những gì tôi nói lại bị XiaoZhi nhận diện thành nhiều tiếng Hàn, tiếng Nhật, tiếng Anh?](./FAQ.md)

[2. Tại sao lại xuất hiện lỗi "TTS 任务出错 文件不存在" (Lỗi tác vụ TTS: Tệp không tồn tại)?](./FAQ.md)

[3. TTS thường xuyên thất bại và bị quá thời gian chờ (timeout)](./FAQ.md)

[4. Dùng Wi-Fi có thể kết nối tới máy chủ tự dựng, nhưng chế độ 4G lại không kết nối được](./FAQ.md)

[5. Làm thế nào để tăng tốc độ phản hồi hội thoại của XiaoZhi?](./FAQ.md)

[6. Tôi nói rất chậm, mỗi lần ngắt nghỉ là XiaoZhi lại ngắt lời](./FAQ.md)

[7. Tôi muốn điều khiển đèn, điều hòa, bật/tắt máy tính từ xa thông qua XiaoZhi](./FAQ.md)
