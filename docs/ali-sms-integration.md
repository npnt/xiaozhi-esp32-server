# Hướng dẫn tích hợp dịch vụ SMS của Alibaba Cloud

Đăng nhập vào bảng điều khiển Alibaba Cloud, truy cập trang "Dịch vụ SMS" (短信服务): https://dysms.console.aliyun.com/overview

## Bước 1: Thêm chữ ký (Signature)
![Bước thực hiện](images/alisms/sms-01.png)
![Bước thực hiện](images/alisms/sms-02.png)

Sau các bước trên, bạn sẽ nhận được chữ ký, hãy điền nó vào tham số của Bảng điều khiển thông minh: `aliyun.sms.sign_name`

## Bước 2: Thêm mẫu tin nhắn (Template)
![Bước thực hiện](images/alisms/sms-11.png)

Sau các bước trên, bạn sẽ nhận được mã mẫu (template code), hãy điền nó vào tham số của Bảng điều khiển thông minh: `aliyun.sms.sms_code_template_code`

Lưu ý, chữ ký cần chờ 7 ngày làm việc; sau khi nhà mạng phê duyệt/đăng ký thành công thì mới gửi tin nhắn thành công được.

Lưu ý, chữ ký cần chờ 7 ngày làm việc; sau khi nhà mạng phê duyệt/đăng ký thành công thì mới gửi tin nhắn thành công được.

Lưu ý, chữ ký cần chờ 7 ngày làm việc; sau khi nhà mạng phê duyệt/đăng ký thành công thì mới gửi tin nhắn thành công được.

Bạn có thể đợi phê duyệt thành công rồi mới tiếp tục các thao tác bên dưới.

## Bước 3: Tạo tài khoản SMS và cấp quyền

Đăng nhập vào bảng điều khiển Alibaba Cloud, truy cập trang "Kiểm soát truy cập" (访问控制 / RAM): https://ram.console.aliyun.com/overview?activeTab=overview

![Bước thực hiện](images/alisms/sms-21.png)
![Bước thực hiện](images/alisms/sms-22.png)
![Bước thực hiện](images/alisms/sms-23.png)
![Bước thực hiện](images/alisms/sms-24.png)
![Bước thực hiện](images/alisms/sms-25.png)

Sau các bước trên, bạn sẽ nhận được `access_key_id` và `access_key_secret`, hãy điền chúng vào các tham số của Bảng điều khiển thông minh: `aliyun.sms.access_key_id`, `aliyun.sms.access_key_secret`
## Bước 4: Bật tính năng đăng ký bằng số điện thoại

1. Thông thường, sau khi điền đầy đủ các thông tin trên sẽ hiển thị kết quả như sau; nếu không thấy, có thể bạn đã thiếu một bước nào đó

![Bước thực hiện](images/alisms/sms-31.png)

2. Bật cho phép người dùng không phải quản trị viên tự đăng ký bằng cách đặt tham số `server.allow_user_register` thành `true`

3. Bật tính năng đăng ký bằng số điện thoại bằng cách đặt tham số `server.enable_mobile_register` thành `true`
![Bước thực hiện](images/alisms/sms-32.png)
