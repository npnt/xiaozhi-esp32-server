# Hướng dẫn sử dụng điểm truy cập MCP

Hướng dẫn này lấy tính năng máy tính MCP mã nguồn mở của Xia Ge làm ví dụ, giới thiệu cách tích hợp dịch vụ MCP tùy chỉnh của riêng bạn vào điểm truy cập của mình.

Điều kiện tiên quyết của hướng dẫn này là `xiaozhi-server` của bạn đã bật tính năng điểm truy cập MCP. Nếu bạn chưa bật, có thể bật trước theo [hướng dẫn này](./mcp-endpoint-enable.md).

# Cách tích hợp một tính năng MCP đơn giản cho Agent, chẳng hạn như tính năng máy tính

### Nếu bạn triển khai toàn bộ mô-đun
Nếu bạn triển khai toàn bộ mô-đun, bạn có thể vào Bảng điều khiển thông minh, mục Quản lý Agent, nhấp vào `Cấu hình vai trò`, ở bên phải mục `Nhận diện ý định` có nút `Chỉnh sửa chức năng`.

Nhấp vào nút này. Trong trang bật lên, ở phía dưới cùng sẽ có mục `Điểm truy cập MCP`. Thông thường, mục này sẽ hiển thị `Địa chỉ điểm truy cập MCP` của Agent đó. Tiếp theo, chúng ta sẽ mở rộng cho Agent này một tính năng máy tính dựa trên công nghệ MCP.

`Địa chỉ điểm truy cập MCP` này rất quan trọng, bạn sẽ cần dùng đến ở bước sau.

### Nếu bạn triển khai đơn mô-đun
Nếu bạn triển khai đơn mô-đun và đã cấu hình địa chỉ điểm truy cập MCP trong tệp cấu hình, thì thông thường khi khởi động triển khai đơn mô-đun, hệ thống sẽ xuất ra log như sau.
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

Như trên, dòng xuất ra `Điểm truy cập mcp là` với giá trị `ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc` chính là `Địa chỉ điểm truy cập MCP` của bạn.

`Địa chỉ điểm truy cập MCP` này rất quan trọng, bạn sẽ cần dùng đến ở bước sau.

## Bước 1: Tải mã nguồn dự án máy tính MCP của Xia Ge

Mở trình duyệt và truy cập [dự án máy tính](https://github.com/78/mcp-calculator) do Xia Ge viết,

Sau khi mở trang, tìm nút màu xanh lá có chữ `Code`, nhấp vào đó, bạn sẽ thấy nút `Download ZIP`.

Nhấp vào nút đó để tải tệp nén mã nguồn dự án. Sau khi tải về máy tính và giải nén, thư mục lúc này có thể có tên là `mcp-calculator-main`, bạn cần đổi tên thành `mcp-calculator`. Tiếp theo, chúng ta dùng dòng lệnh truy cập vào thư mục dự án và cài đặt các gói phụ thuộc


```bash
# Truy cập thư mục dự án
cd mcp-calculator

conda remove -n mcp-calculator --all -y
conda create -n mcp-calculator python=3.10 -y
conda activate mcp-calculator

pip install -r requirements.txt
```

## Bước 2: Khởi động

Trước khi khởi động, hãy sao chép địa chỉ điểm truy cập MCP từ mục Agent trong Bảng điều khiển thông minh của bạn.

Ví dụ địa chỉ MCP của Agent của tôi là
```
ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
```

Bắt đầu nhập lệnh

```bash
export MCP_ENDPOINT=ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
```

Sau khi nhập xong, khởi động chương trình

```bash
python mcp_pipe.py calculator.py
```

### Nếu bạn triển khai bằng Bảng điều khiển thông minh
Nếu bạn triển khai bằng Bảng điều khiển thông minh, sau khi khởi động xong, hãy vào lại Bảng điều khiển thông minh, nhấp làm mới trạng thái kết nối MCP, bạn sẽ thấy danh sách các tính năng mở rộng của mình.

### Nếu bạn triển khai đơn mô-đun
Nếu bạn triển khai đơn mô-đun, sau khi thiết bị kết nối, hệ thống sẽ xuất ra log tương tự như sau, nghĩa là đã thành công

```
250705 -INFO-Đang khởi tạo điểm truy cập MCP: wss://2662r3426b.vicp.fun/mcp_e 
250705 -INFO-Gửi thông điệp khởi tạo điểm truy cập MCP
250705 -INFO-Kết nối điểm truy cập MCP thành công
250705 -INFO-Khởi tạo điểm truy cập MCP thành công
250705 -INFO-Hoàn tất khởi tạo trình xử lý công cụ hợp nhất
250705 -INFO-Thông tin máy chủ điểm truy cập MCP: name=Calculator, version=1.9.4
250705 -INFO-Số lượng công cụ được điểm truy cập MCP hỗ trợ: 1
250705 -INFO-Đã lấy tất cả công cụ điểm truy cập MCP, client đã sẵn sàng
250705 -INFO-Đã làm mới bộ nhớ đệm công cụ
250705 -INFO-Danh sách hàm đang được hỗ trợ: [ 'get_time', 'get_lunar', 'play_music', 'get_weather', 'handle_exit_intent', 'calculator']
```
Nếu có chứa `'calculator'`, nghĩa là thiết bị đã có thể gọi công cụ máy tính dựa trên nhận diện ý định.
