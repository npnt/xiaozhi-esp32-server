# Cách lấy thông tin thiết bị bằng phương thức MCP

Hướng dẫn này sẽ chỉ dẫn bạn cách sử dụng phương thức MCP để lấy thông tin thiết bị.

Bước 1: Tùy chỉnh tệp `agent-base-prompt.txt` của bạn

Sao chép nội dung tệp `agent-base-prompt.txt` trong thư mục xiaozhi-server vào thư mục `data` của bạn và đổi tên thành `.agent-base-prompt.txt`.

Bước 2: Chỉnh sửa tệp `data/.agent-base-prompt.txt`, tìm thẻ `<context>` và thêm đoạn mã sau vào nội dung bên trong thẻ:
```
- **ID thiết bị:** {{device_id}}
```

Sau khi thêm xong, nội dung thẻ `<context>` trong tệp `data/.agent-base-prompt.txt` của bạn sẽ trông tương tự như sau:
```
<context>
【Quan trọng! Các thông tin dưới đây đã được cung cấp theo thời gian thực, không cần gọi công cụ để tra cứu, hãy sử dụng trực tiếp:】
- **ID thiết bị:** {{device_id}}
- **Thời gian hiện tại:** {{current_time}}
- **Ngày hôm nay:** {{today_date}} ({{today_weekday}})
- **Âm lịch hôm nay:** {{lunar_date}}
- **Thành phố của người dùng:** {{local_address}}
- **Thời tiết địa phương 7 ngày tới:** {{weather_info}}
</context>
```

Bước 3: Chỉnh sửa tệp `data/.config.yaml`, tìm cấu hình `agent-base-prompt`, nội dung trước khi sửa như sau:
```
prompt_template: agent-base-prompt.txt
```
Sửa thành
```
prompt_template: data/.agent-base-prompt.txt
```

Bước 4: Khởi động lại dịch vụ xiaozhi-server của bạn.

Bước 5: Trong phương thức MCP của bạn, thêm tham số có tên là `device_id`, kiểu là `string`, mô tả là `ID thiết bị`.

Bước 6: Đánh thức lại Xiaozhi, yêu cầu gọi phương thức MCP và kiểm tra xem phương thức MCP của bạn có lấy được `ID thiết bị` hay không.
