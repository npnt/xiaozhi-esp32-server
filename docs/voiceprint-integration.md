# Hướng dẫn kích hoạt nhận diện vân giọng (Voiceprint)

Hướng dẫn này gồm 3 phần:
- 1. Cách triển khai dịch vụ nhận diện vân giọng
- 2. Cách cấu hình API nhận diện vân giọng khi triển khai đầy đủ các mô-đun
- 3. Cách cấu hình nhận diện vân giọng khi triển khai tối giản

# 1. Cách triển khai dịch vụ nhận diện vân giọng

## Bước 1: Tải mã nguồn dự án nhận diện vân giọng

Mở trình duyệt và truy cập [địa chỉ dự án nhận diện vân giọng](https://github.com/xinnan-tech/voiceprint-api).

Sau khi mở trang, tìm nút màu xanh lá có chữ `Code`, nhấn vào đó, bạn sẽ thấy nút `Download ZIP`.

Nhấn vào nút đó để tải tệp nén mã nguồn của dự án. Sau khi tải về máy tính, hãy giải nén; lúc này thư mục có thể mang tên `voiceprint-api-main`.
Bạn cần đổi tên thư mục này thành `voiceprint-api`.

## Bước 2: Kiểm tra kết nối cơ sở dữ liệu và mở cổng

Tính năng nhận diện vân giọng phụ thuộc vào cơ sở dữ liệu `mysql`. Nếu trước đó bạn đã triển khai `Bảng điều khiển thông minh`, nghĩa là bạn đã cài đặt `mysql` và có thể dùng chung cơ sở dữ liệu này.

Bạn có thể thử dùng lệnh `telnet` trên máy chủ (host) để kiểm tra xem có thể truy cập bình thường vào cổng `3306` của `mysql` hay không:
```
telnet 127.0.0.1 3306
```
Nếu truy cập được vào cổng 3306, vui lòng bỏ qua nội dung bên dưới và chuyển thẳng sang Bước 3.

Nếu không thể truy cập, bạn cần kiểm tra lại cách bạn đã cài đặt `mysql`.

Nếu `mysql` được bạn tự cài đặt bằng gói cài đặt riêng, điều đó có nghĩa là `mysql` đang bị cô lập mạng. Bạn cần xử lý vấn đề truy cập cổng `3306` của `mysql` trước.

Nếu `mysql` của bạn được cài đặt thông qua tệp `docker-compose_all.yml` của dự án này, bạn cần tìm lại tệp `docker-compose_all.yml` đã dùng để khởi tạo cơ sở dữ liệu và chỉnh sửa nội dung sau:

Trước khi sửa:
```
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    expose:
      - "3306:3306"
```

Sau khi sửa:
```
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    ports:
      - "3306:3306"
```

Lưu ý là đổi `expose` bên dưới `xiaozhi-esp32-server-db` thành `ports`. Sau khi sửa xong, cần khởi động lại. Dưới đây là lệnh khởi động lại mysql:

```
# Truy cập vào thư mục chứa tệp docker-compose_all.yml của bạn, ví dụ của tôi là xiaozhi-server
cd xiaozhi-server
docker compose -f docker-compose_all.yml down
docker compose -f docker-compose.yml up -d
```

Sau khi khởi động xong, sử dụng lại lệnh `telnet` trên máy chủ để kiểm tra xem đã truy cập được cổng `3306` của `mysql` hay chưa:
```
telnet 127.0.0.1 3306
```
Thông thường như vậy là đã có thể truy cập bình thường.

## Bước 3: Tạo cơ sở dữ liệu và bảng
Nếu máy chủ của bạn có thể truy cập bình thường vào cơ sở dữ liệu mysql, hãy tạo trên mysql một cơ sở dữ liệu tên là `voiceprint_db` và bảng `voiceprints`:

```
CREATE DATABASE voiceprint_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE voiceprint_db;

CREATE TABLE voiceprints (
    id INT AUTO_INCREMENT PRIMARY KEY,
    speaker_id VARCHAR(255) NOT NULL UNIQUE,
    feature_vector LONGBLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_speaker_id (speaker_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

## Bước 4: Cấu hình kết nối cơ sở dữ liệu

Truy cập vào thư mục `voiceprint-api`, tạo một thư mục tên là `data`.

Sao chép tệp `voiceprint.yaml` từ thư mục gốc của `voiceprint-api` vào thư mục `data`, sau đó đổi tên thành `.voiceprint.yaml`.

Tiếp theo, bạn cần tập trung cấu hình phần kết nối cơ sở dữ liệu trong tệp `.voiceprint.yaml`:

```
mysql:
  host: "127.0.0.1"
  port: 3306
  user: "root"
  password: "your_password"
  database: "voiceprint_db"
```

Lưu ý! Vì dịch vụ nhận diện vân giọng của bạn được triển khai bằng docker, `host` cần được điền là `IP mạng LAN của máy đang chạy mysql`.

Lưu ý! Vì dịch vụ nhận diện vân giọng của bạn được triển khai bằng docker, `host` cần được điền là `IP mạng LAN của máy đang chạy mysql`.

Lưu ý! Vì dịch vụ nhận diện vân giọng của bạn được triển khai bằng docker, `host` cần được điền là `IP mạng LAN của máy đang chạy mysql`.

## Bước 5: Khởi chạy chương trình
Đây là một dự án rất đơn giản, khuyến nghị chạy bằng docker. Tuy nhiên, nếu bạn không muốn dùng docker, có thể tham khảo [trang này](https://github.com/xinnan-tech/voiceprint-api/blob/main/README.md) để chạy trực tiếp từ mã nguồn. Dưới đây là cách chạy bằng docker:

```
# Truy cập vào thư mục gốc chứa mã nguồn của dự án
cd voiceprint-api

# Xóa bộ nhớ đệm
docker compose -f docker-compose.yml down
docker stop voiceprint-api
docker rm voiceprint-api
docker rmi ghcr.nju.edu.cn/xinnan-tech/voiceprint-api:latest

# Khởi chạy container docker
docker compose -f docker-compose.yml up -d
# Xem nhật ký (log)
docker logs -f voiceprint-api
```

Lúc này, trong log sẽ hiển thị nội dung tương tự như sau:
```
250711 INFO-🚀 开始: 生产环境服务启动（Uvicorn），监听地址: 0.0.0.0:8005
250711 INFO-============================================================
250711 INFO-声纹接口地址: http://127.0.0.1:8005/voiceprint/health?key=abcd
250711 INFO-============================================================
```

Vui lòng sao chép địa chỉ API vân giọng ra ngoài:

Vì bạn triển khai bằng docker, tuyệt đối không được sử dụng trực tiếp địa chỉ ở trên!

Vì bạn triển khai bằng docker, tuyệt đối không được sử dụng trực tiếp địa chỉ ở trên!

Vì bạn triển khai bằng docker, tuyệt đối không được sử dụng trực tiếp địa chỉ ở trên!

Trước tiên hãy sao chép địa chỉ đó vào một bản nháp, sau đó xác định IP mạng LAN của máy tính bạn là gì. Ví dụ IP mạng LAN máy tính của tôi là `192.168.1.25`, thì địa chỉ API ban đầu của tôi:
```
http://127.0.0.1:8005/voiceprint/health?key=abcd

```
sẽ phải sửa thành:
```
http://192.168.1.25:8005/voiceprint/health?key=abcd
```

Sau khi sửa xong, hãy dùng trình duyệt truy cập trực tiếp `địa chỉ API vân giọng` này. Khi trình duyệt hiển thị đoạn mã tương tự như sau là đã thành công:
```
{"total_voiceprints":0,"status":"healthy"}
```

Vui lòng lưu lại `địa chỉ API vân giọng` đã chỉnh sửa để dùng cho bước tiếp theo.

# 2. Cách cấu hình nhận diện vân giọng khi triển khai đầy đủ mô-đun

## Bước 1: Cấu hình API
Trước tiên, bạn cần bật tính năng nhận diện vân giọng. Trong Bảng điều khiển thông minh, nhấn vào `Từ điển tham số` ở thanh trên cùng, trong menu thả xuống chọn trang `Cấu hình chức năng hệ thống`. Trên trang này, tích chọn `Nhận diện vân giọng`, rồi nhấn `Lưu cấu hình`. Khi đó bạn sẽ thấy nút `Nhận diện vân giọng` trên thẻ tạo mới tác tử (agent).

Nếu bạn triển khai đầy đủ mô-đun, hãy đăng nhập Bảng điều khiển thông minh bằng tài khoản quản trị viên, nhấn `Từ điển tham số` ở phía trên, chọn chức năng `Quản lý tham số`.

Sau đó tìm kiếm tham số `server.voice_print`, lúc này giá trị của nó sẽ là `null`.
Nhấn nút chỉnh sửa, dán `địa chỉ API vân giọng` thu được ở bước trước vào ô `Giá trị tham số`, rồi lưu lại.

Nếu lưu thành công, nghĩa là mọi thứ đều ổn và bạn có thể vào phần tác tử để kiểm tra hiệu quả. Nếu không thành công, nghĩa là Bảng điều khiển thông minh không thể truy cập dịch vụ nhận diện vân giọng, rất có thể do tường lửa mạng hoặc bạn chưa điền đúng IP mạng LAN.

## Bước 2: Thiết lập chế độ ghi nhớ cho tác tử

Vào phần cấu hình vai trò của tác tử, đặt chế độ ghi nhớ thành `Trí nhớ ngắn hạn cục bộ`, và bắt buộc phải bật `Báo cáo văn bản + giọng nói`.

## Bước 3: Trò chuyện với tác tử của bạn

Cấp nguồn cho thiết bị của bạn, sau đó trò chuyện với thiết bị bằng tốc độ nói và tông giọng bình thường.

## Bước 4: Thiết lập vân giọng

Trong Bảng điều khiển thông minh, mở trang `Quản lý tác tử`, trên bảng điều khiển của tác tử có một nút `Nhận diện vân giọng`, hãy nhấn vào đó. Ở phía dưới có nút `Thêm mới`. Tại đây bạn có thể đăng ký vân giọng cho đoạn thoại của một người nào đó.
Trong hộp thoại bật lên, bạn nên điền thuộc tính `Mô tả`, có thể là nghề nghiệp, tính cách, sở thích của người này, giúp tác tử phân tích và hiểu rõ hơn về người nói.

## Bước 3: Trò chuyện với tác tử của bạn

Cấp nguồn cho thiết bị của bạn và hỏi nó: "Bạn có biết tôi là ai không?". Nếu thiết bị trả lời được, nghĩa là tính năng nhận diện vân giọng hoạt động bình thường.

# 3. Cách cấu hình nhận diện vân giọng khi triển khai tối giản

## Bước 1: Cấu hình API
Mở tệp `xiaozhi-server/data/.config.yaml` (nếu chưa có thì cần tạo mới), sau đó thêm/sửa nội dung sau:

```
# Cấu hình nhận diện vân giọng
voiceprint:
  # Địa chỉ API vân giọng
  url: Địa chỉ API vân giọng của bạn
  # Cấu hình người nói: speaker_id,tên,mô tả
  speakers:
    - "test1,Trương Tam,Trương Tam là một lập trình viên"
    - "test2,Lý Tứ,Lý Tứ là một quản lý sản phẩm"
    - "test3,Vương Ngũ,Vương Ngũ là một nhà thiết kế"
```

Dán `địa chỉ API vân giọng` thu được từ bước trước vào mục `url`, sau đó lưu lại.

Tham số `speakers` có thể thêm tùy theo nhu cầu. Cần lưu ý tham số `speaker_id` này vì sẽ dùng đến khi đăng ký vân giọng ở bước sau.

## Bước 2: Đăng ký vân giọng
Nếu bạn đã khởi chạy dịch vụ vân giọng, có thể truy cập `http://localhost:8005/voiceprint/docs` trên trình duyệt cục bộ để xem tài liệu API; ở đây chỉ hướng dẫn cách sử dụng API đăng ký vân giọng.

Địa chỉ API đăng ký vân giọng là `http://localhost:8005/voiceprint/register`, phương thức yêu cầu là POST.

Header của yêu cầu cần bao gồm xác thực Bearer Token, trong đó token là phần đứng sau `?key=` trong `địa chỉ API vân giọng`. Ví dụ, nếu địa chỉ API vân giọng của tôi là `http://127.0.0.1:8005/voiceprint/health?key=abcd`, thì token của tôi chính là `abcd`.

Phần thân yêu cầu (request body) bao gồm ID người nói (`speaker_id`) và tệp âm thanh WAV (`file`). Ví dụ về yêu cầu như sau:

```
curl -X POST \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "speaker_id=your_speaker_id_here" \
  -F "file=@/path/to/your/file" \
  http://localhost:8005/voiceprint/register
```

Trong đó, `file` là tệp âm thanh ghi lại giọng nói của người cần đăng ký, còn `speaker_id` phải khớp với `speaker_id` đã cấu hình ở Bước 1. Ví dụ, nếu tôi muốn đăng ký vân giọng cho Trương Tam và trong `.config.yaml` tôi đã điền `speaker_id` của Trương Tam là `test1`, thì khi đăng ký vân giọng cho Trương Tam, `speaker_id` trong phần thân yêu cầu sẽ là `test1`, và `file` sẽ là tệp âm thanh Trương Tam nói một đoạn thoại.

## Bước 3: Khởi động dịch vụ

Khởi động máy chủ xiaozhi và dịch vụ vân giọng là có thể sử dụng bình thường.
