# Hướng dẫn tích hợp ragflow

Hướng dẫn này chủ yếu gồm hai phần

- I. Cách triển khai ragflow
- II. Cách cấu hình giao diện ragflow trên Bảng điều khiển thông minh

Nếu bạn đã quen thuộc với ragflow và đã triển khai ragflow rồi, có thể bỏ qua phần đầu tiên để đi thẳng vào phần thứ hai. Tuy nhiên, nếu bạn muốn có hướng dẫn triển khai ragflow sao cho có thể dùng chung các dịch vụ nền tảng `mysql`, `redis` với `xiaozhi-esp32-server` nhằm giảm chi phí tài nguyên, bạn cần bắt đầu từ phần đầu tiên.

# Phần 1: Cách triển khai ragflow
## Bước 1: Kiểm tra xem mysql và redis có khả dụng hay không

ragflow cần phụ thuộc vào cơ sở dữ liệu `mysql`. Nếu trước đó bạn đã triển khai `Bảng điều khiển thông minh`, nghĩa là bạn đã cài đặt `mysql` và có thể dùng chung nó.

Bạn có thể thử dùng lệnh `telnet` trên máy chủ lưu trữ (host) để kiểm tra xem có truy cập được bình thường vào cổng `3306` của `mysql` hay không.
``` shell
telnet 127.0.0.1 3306

telnet 127.0.0.1 6379
```
Nếu truy cập được cổng `3306` và cổng `6379`, vui lòng bỏ qua nội dung dưới đây và chuyển thẳng sang Bước 2.

Nếu không thể truy cập, bạn cần nhớ lại xem `mysql` của mình đã được cài đặt như thế nào.

Nếu `mysql` của bạn được tự cài đặt bằng gói cài đặt, nghĩa là `mysql` đã bị cô lập mạng. Có thể bạn cần giải quyết vấn đề truy cập cổng `3306` của `mysql` trước.

Nếu `mysql` của bạn được cài đặt thông qua tệp `docker-compose_all.yml` của dự án này, bạn cần tìm lại tệp `docker-compose_all.yml` đã dùng để tạo cơ sở dữ liệu trước đó và sửa đổi nội dung sau:

Trước khi sửa
``` yaml
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    expose:
      - "3306:3306"
  xiaozhi-esp32-server-redis:
    ...
    expose:
      - 6379
```

Sau khi sửa
``` yaml
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    ports:
      - "3306:3306"
  xiaozhi-esp32-server-redis:
    ...
    ports:
      - "6379:6379"
```

Lưu ý là đổi `expose` bên dưới `xiaozhi-esp32-server-db` và `xiaozhi-esp32-server-redis` thành `ports`. Sau khi sửa xong, cần khởi động lại. Dưới đây là các lệnh khởi động lại mysql:

``` shell
# Truy cập vào thư mục chứa docker-compose_all.yml của bạn, ví dụ của tôi là xiaozhi-server
cd xiaozhi-server
docker compose -f docker-compose_all.yml down
docker compose -f docker-compose.yml up -d
```

Sau khi khởi động xong, dùng lại lệnh `telnet` trên máy chủ lưu trữ để kiểm tra xem có truy cập bình thường vào cổng `3306` của `mysql` hay không.
``` shell
telnet 127.0.0.1 3306

telnet 127.0.0.1 6379
```
Thông thường làm như vậy là có thể truy cập được.

## Bước 2: Tạo cơ sở dữ liệu và bảng
Nếu máy chủ lưu trữ của bạn có thể truy cập bình thường vào cơ sở dữ liệu mysql, hãy tạo trên mysql một cơ sở dữ liệu tên là `rag_flow` và người dùng `rag_flow` với mật khẩu là `infini_rag_flow`.

``` sql
-- Tạo cơ sở dữ liệu
CREATE DATABASE IF NOT EXISTS rag_flow CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Tạo người dùng và cấp quyền
CREATE USER IF NOT EXISTS 'rag_flow'@'%' IDENTIFIED BY 'infini_rag_flow';
GRANT ALL PRIVILEGES ON rag_flow.* TO 'rag_flow'@'%';

-- Làm mới quyền
FLUSH PRIVILEGES;
```

## Bước 3: Tải dự án ragflow

Bạn cần tìm một thư mục trên máy tính để lưu trữ dự án ragflow. Ví dụ tôi dùng thư mục `/home/system/xiaozhi`.

Bạn có thể dùng lệnh `git` để tải dự án ragflow về thư mục này; hướng dẫn này sử dụng phiên bản `v0.22.0` để cài đặt và triển khai.
```
git clone https://ghfast.top/https://github.com/infiniflow/ragflow.git
cd ragflow
git checkout v0.22.0
```
Sau khi tải xong, truy cập vào thư mục `docker`.
``` shell
cd docker
```
Sửa tệp `docker-compose.yml` trong thư mục `ragflow/docker`, xóa bỏ cấu hình `depends_on` của dịch vụ `ragflow-cpu` và `ragflow-gpu` để gỡ bỏ sự phụ thuộc của dịch vụ `ragflow-cpu` vào `mysql`.

Đây là trước khi sửa:
``` yaml
  ragflow-cpu:
    depends_on:
      mysql:
        condition: service_healthy
    profiles:
      - cpu
  ...
  ragflow-gpu:
    depends_on:
      mysql:
        condition: service_healthy
    profiles:
      - gpu
```
Đây là sau khi sửa:
``` yaml
  ragflow-cpu:
    profiles:
      - cpu
  ...
  ragflow-gpu:
    profiles:
      - gpu
```

Tiếp theo, sửa tệp `docker-compose-base.yml` trong thư mục `ragflow/docker`, xóa bỏ cấu hình của `mysql` và `redis`.

Ví dụ, trước khi xóa:
``` yaml
services:
  minio:
    image: quay.io/minio/minio:RELEASE.2025-06-13T11-33-47Z
    ...
  mysql:
    image: mysql:8.0
    ...
  redis:
    image: redis:6.2-alpine
    ...
```

Sau khi xóa:
``` yaml
services:
  minio:
    image: quay.io/minio/minio:RELEASE.2025-06-13T11-33-47Z
    ...
```
## Bước 4: Chỉnh sửa cấu hình biến môi trường

Chỉnh sửa tệp `.env` trong thư mục `ragflow/docker`, tìm các cấu hình sau, tìm kiếm từng mục và sửa đổi từng mục! Tìm kiếm từng mục và sửa đổi từng mục!

Với phần chỉnh sửa tệp `.env` dưới đây, 60% người dùng sẽ bỏ sót cấu hình `MYSQL_USER` dẫn đến ragflow khởi động không thành công, vì vậy cần nhấn mạnh ba lần:

Nhấn mạnh lần thứ nhất: Nếu tệp `.env` của bạn chưa có cấu hình `MYSQL_USER`, vui lòng thêm mục này vào tệp cấu hình!

Nhấn mạnh lần thứ hai: Nếu tệp `.env` của bạn chưa có cấu hình `MYSQL_USER`, vui lòng thêm mục này vào tệp cấu hình!

Nhấn mạnh lần thứ ba: Nếu tệp `.env` của bạn chưa có cấu hình `MYSQL_USER`, vui lòng thêm mục này vào tệp cấu hình!

``` env
# Thiết lập cổng
SVR_WEB_HTTP_PORT=8008           # Cổng HTTP
SVR_WEB_HTTPS_PORT=8009          # Cổng HTTPS
# Cấu hình MySQL - Sửa thành thông tin MySQL cục bộ của bạn
MYSQL_HOST=host.docker.internal  # Dùng host.docker.internal để container truy cập dịch vụ trên máy chủ
MYSQL_PORT=3306                  # Cổng MySQL cục bộ
MYSQL_USER=rag_flow              # Tên người dùng vừa tạo ở trên, nếu chưa có mục này thì thêm vào
MYSQL_PASSWORD=infini_rag_flow   # Mật khẩu đã thiết lập ở trên
MYSQL_DBNAME=rag_flow            # Tên cơ sở dữ liệu

# Cấu hình Redis - Sửa thành thông tin Redis cục bộ của bạn
REDIS_HOST=host.docker.internal  # Dùng host.docker.internal để container truy cập dịch vụ trên máy chủ
REDIS_PORT=6379                  # Cổng Redis cục bộ
REDIS_PASSWORD=                  # Nếu Redis của bạn không đặt mật khẩu thì điền như thế này, ngược lại hãy điền mật khẩu
```

Lưu ý: Nếu Redis của bạn không đặt mật khẩu, cần sửa thêm tệp `service_conf.yaml.template` trong thư mục `ragflow/docker`, thay thế `infini_rag_flow` thành chuỗi rỗng.

Trước khi sửa
``` shell
redis:
  db: 1
  password: '${REDIS_PASSWORD:-infini_rag_flow}'
  host: '${REDIS_HOST:-redis}:6379'
```
Sau khi sửa
``` shell
redis:
  db: 1
  password: '${REDIS_PASSWORD:-}'
  host: '${REDIS_HOST:-redis}:6379'
```

## Bước 5: Khởi chạy dịch vụ ragflow
Thực thi lệnh:
``` shell
docker-compose -f docker-compose.yml up -d
```
Sau khi thực thi thành công, bạn có thể dùng lệnh `docker logs -n 20 -f docker-ragflow-cpu-1` để xem log của dịch vụ `docker-ragflow-cpu-1`.

Nếu trong log không có báo lỗi, nghĩa là dịch vụ ragflow đã khởi chạy thành công.

# Bước 5: Đăng ký tài khoản
Bạn có thể truy cập `http://127.0.0.1:8008` trên trình duyệt, nhấn `Sign Up` để đăng ký một tài khoản.

Sau khi đăng ký thành công, bạn có thể nhấn `Sign In` để đăng nhập vào dịch vụ ragflow. Nếu bạn muốn tắt tính năng đăng ký của dịch vụ ragflow để không cho người khác đăng ký tài khoản, bạn có thể đặt mục cấu hình `REGISTER_ENABLED` thành `0` trong tệp `.env` thuộc thư mục `ragflow/docker`.

``` dotenv
REGISTER_ENABLED=0
```
Sau khi sửa, khởi động lại dịch vụ ragflow.
``` shell
docker-compose -f docker-compose.yml down
docker-compose -f docker-compose.yml up -d
```

# Bước 6: Cấu hình mô hình cho dịch vụ ragflow
Bạn có thể truy cập `http://127.0.0.1:8008` trên trình duyệt, nhấn `Sign In` để đăng nhập vào dịch vụ ragflow. Nhấn vào `Ảnh đại diện` ở góc trên bên phải để vào trang cài đặt.
Đầu tiên, ở thanh điều hướng bên trái, nhấn vào `Nhà cung cấp mô hình` để vào trang cấu hình mô hình. Bên dưới ô tìm kiếm `Mô hình khả dụng` ở bên phải, chọn `LLM`, chọn nhà cung cấp mô hình bạn sử dụng trong danh sách, nhấn `Thêm` và nhập khóa API của bạn;
Tiếp theo, chọn `TEXT EMBEDDING`, chọn nhà cung cấp mô hình bạn sử dụng trong danh sách, nhấn `Thêm` và nhập khóa API của bạn.
Cuối cùng, tải lại trang, nhấn lần lượt vào LLM và Embedding trong danh sách `Đặt mô hình mặc định`, rồi chọn mô hình bạn sử dụng. Vui lòng xác nhận khóa của bạn đã kích hoạt dịch vụ tương ứng, ví dụ mô hình Embedding tôi sử dụng thuộc nhà cung cấp xxx thì cần lên trang chủ của nhà cung cấp đó kiểm tra xem mô hình này có cần mua gói tài nguyên mới sử dụng được hay không.


# Phần 2: Cấu hình dịch vụ ragflow

# Bước 1: Đăng nhập vào dịch vụ ragflow
Bạn có thể truy cập `http://127.0.0.1:8008` trên trình duyệt, nhấn `Sign In` để đăng nhập vào dịch vụ ragflow.

Sau đó nhấn vào `Ảnh đại diện` ở góc trên bên phải để vào trang cài đặt. Ở thanh điều hướng bên trái, nhấn vào chức năng `API`, rồi nhấn nút "API Key". Một hộp thoại sẽ xuất hiện,

Trong hộp thoại, nhấn nút "Create new Key" để tạo một API Key. Sao chép `API Key` này, bạn sẽ dùng đến nó ngay sau đây.

# Bước 2: Cấu hình vào Bảng điều khiển thông minh
Đảm bảo phiên bản Bảng điều khiển thông minh của bạn là `0.8.7` trở lên. Đăng nhập vào Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao (Super Admin).

Trước tiên, bạn cần bật tính năng cơ sở tri thức. Trên thanh điều hướng phía trên, nhấn `Từ điển tham số`, trong menu thả xuống nhấn vào trang `Cấu hình tính năng hệ thống`. Trên trang này tích chọn `Cơ sở tri thức` rồi nhấn `Lưu cấu hình`. Khi đó bạn sẽ thấy mục `Cơ sở tri thức` trên thanh điều hướng.

Trên thanh điều hướng phía trên, nhấn `Cấu hình mô hình`, ở thanh điều hướng bên trái nhấn `Cơ sở tri thức`. Tìm `RAG_RAGFlow` trong danh sách và nhấn nút `Chỉnh sửa`.

Trong mục `Địa chỉ dịch vụ`, điền `http://<IP_LAN_dich_vu_ragflow_cua_ban>:8008`, ví dụ IP mạng LAN của dịch vụ ragflow của tôi là `192.168.1.100`, thì tôi sẽ điền `http://192.168.1.100:8008`.

Trong mục `Khóa API`, điền `API Key` đã sao chép trước đó.

Cuối cùng nhấn nút lưu.

# Bước 2: Tạo một cơ sở tri thức
Đăng nhập vào Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao. Trên thanh điều hướng phía trên, nhấn `Cơ sở tri thức`, ở góc dưới bên trái danh sách nhấn nút `Thêm mới`. Điền tên và mô tả cho cơ sở tri thức rồi nhấn lưu.

Để nâng cao khả năng hiểu và truy hồi cơ sở tri thức của mô hình ngôn ngữ lớn, khi tạo cơ sở tri thức bạn nên điền tên và mô tả có ý nghĩa. Ví dụ, nếu bạn muốn tạo một cơ sở tri thức về `Giới thiệu công ty`, thì tên cơ sở tri thức có thể là `Giới thiệu công ty`, và mô tả có thể là `Thông tin liên quan đến công ty như thông tin cơ bản, hạng mục dịch vụ, số điện thoại liên hệ, địa chỉ, v.v.`.

Sau khi lưu, bạn có thể thấy cơ sở tri thức này trong danh sách cơ sở tri thức. Nhấn nút `Xem` của cơ sở tri thức vừa tạo để vào trang chi tiết cơ sở tri thức.

Trong trang chi tiết cơ sở tri thức, nhấn nút `Thêm mới` ở góc dưới bên trái để tải tài liệu lên cơ sở tri thức.

Sau khi tải lên, bạn có thể thấy tài liệu đã tải trong trang chi tiết cơ sở tri thức. Lúc này có thể nhấn nút `Phân tích` của tài liệu để phân tích tài liệu.

Sau khi phân tích hoàn tất, bạn có thể xem thông tin các đoạn (chunk) sau khi phân tích. Trong trang chi tiết cơ sở tri thức, bạn có thể nhấn nút `Kiểm tra truy hồi` để kiểm thử tính năng truy hồi/tìm kiếm của cơ sở tri thức.

# Bước 3: Cho Xiaozhi sử dụng cơ sở tri thức ragflow
Đăng nhập vào Bảng điều khiển thông minh. Trên thanh điều hướng phía trên, nhấn `Agent`, tìm Agent bạn muốn cấu hình và nhấn nút `Cấu hình vai trò`.

Ở bên trái mục Nhận diện ý định, nhấn nút `Chỉnh sửa tính năng`, một hộp thoại sẽ bật lên. Trong hộp thoại hãy chọn cơ sở tri thức bạn muốn thêm vào rồi lưu lại là xong.
