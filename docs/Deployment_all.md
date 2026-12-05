# Sơ đồ kiến trúc triển khai
![Vui lòng tham khảo - Sơ đồ kiến trúc cài đặt toàn bộ module](../docs/images/deploy2.png)
# Cách 1: Chạy toàn bộ module bằng Docker
Từ phiên bản `0.8.2` trở đi, Docker image do dự án này phát hành chỉ hỗ trợ `kiến trúc x86`. Nếu cần triển khai trên CPU `kiến trúc arm64`, bạn có thể tự biên dịch `image arm64` trên máy cục bộ theo [hướng dẫn này](docker-build.md).

## 1. Cài đặt Docker

Nếu máy tính của bạn chưa cài đặt Docker, bạn có thể cài đặt theo hướng dẫn tại đây: [Cài đặt Docker](https://www.runoob.com/docker/ubuntu-docker-install.html)

Có hai cách cài đặt toàn bộ module bằng Docker: bạn có thể [sử dụng script tự động](./Deployment_all.md#11-script-tự-động) (tác giả [@VanillaNahida](https://github.com/VanillaNahida))  
Script sẽ tự động tải xuống các tệp và tệp cấu hình cần thiết cho bạn, hoặc bạn cũng có thể sử dụng [triển khai thủ công](./Deployment_all.md#12-triển-khai-thủ-công) để dựng từ đầu.



### 1.1 Script tự động
Triển khai đơn giản và nhanh chóng, bạn có thể tham khảo [video hướng dẫn](https://www.bilibili.com/video/BV17bbvzHExd/), hướng dẫn dạng văn bản như sau:
> [!NOTE]  
> Tạm thời chỉ hỗ trợ triển khai một chạm trên máy chủ Ubuntu; các hệ điều hành khác chưa được thử nghiệm nên có thể phát sinh một số lỗi lạ

Sử dụng công cụ SSH để kết nối tới máy chủ và thực thi script sau với quyền root
```bash
sudo bash -c "$(wget -qO- https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/main/docker-setup.sh)"
```

Script sẽ tự động hoàn tất các thao tác sau:
> 1. Cài đặt Docker
> 2. Cấu hình nguồn image (mirror)
> 3. Tải xuống / kéo (pull) image
> 4. Tải xuống tệp mô hình nhận dạng giọng nói
> 5. Hướng dẫn cấu hình phía server
>

Sau khi thực thi xong và cấu hình đơn giản, hãy tham khảo thêm 3 việc quan trọng nhất được đề cập ở mục [4. Chạy chương trình](#4-chạy-chương-trình) và [5. Khởi động lại xiaozhi-esp32-server](#5-khởi-động-lại-xiaozhi-esp32-server); hoàn thành 3 mục cấu hình đó là có thể sử dụng được.

### 1.2 Triển khai thủ công

#### 1.2.1 Tạo thư mục

Sau khi cài đặt xong, bạn cần chọn một thư mục để lưu các tệp cấu hình cho dự án này, ví dụ chúng ta có thể tạo một thư mục mới tên là `xiaozhi-server`.

Sau khi tạo xong thư mục, bạn cần tạo thư mục `data` và thư mục `models` bên dưới `xiaozhi-server`, đồng thời tạo thêm thư mục `SenseVoiceSmall` bên dưới `models`.

Cấu trúc thư mục cuối cùng như sau:

```
xiaozhi-server
  ├─ data
  ├─ models
     ├─ SenseVoiceSmall
```

#### 1.2.2 Tải xuống tệp mô hình nhận dạng giọng nói

Mô hình nhận dạng giọng nói của dự án này mặc định sử dụng mô hình `SenseVoiceSmall` để chuyển giọng nói thành văn bản. Vì mô hình khá lớn nên cần tải riêng; sau khi tải xong, đặt tệp `model.pt`
vào thư mục `models/SenseVoiceSmall`. Chọn một trong hai đường dẫn tải xuống dưới đây.

- Đường dẫn 1: Tải từ ModelScope (Alibaba) [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt)
- Đường dẫn 2: Tải từ Baidu Netdisk [SenseVoiceSmall](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna) Mã trích xuất:
  `qvna`


#### 1.2.3 Tải xuống tệp cấu hình

Bạn cần tải xuống hai tệp cấu hình: `docker-compose_all.yaml` và `config_from_api.yaml`. Cần tải hai tệp này từ kho lưu trữ của dự án.

##### 1.2.3.1 Tải xuống docker-compose_all.yaml

Mở [liên kết này](../main/xiaozhi-server/docker-compose_all.yml) bằng trình duyệt.

Ở phía bên phải của trang, tìm nút có tên `RAW`, bên cạnh nút `RAW` có biểu tượng tải xuống, nhấp vào nút tải xuống để tải tệp `docker-compose_all.yml`. Lưu tệp vào thư mục
`xiaozhi-server` của bạn.

Hoặc thực thi trực tiếp `wget https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml` để tải xuống.

Sau khi tải xong, quay lại hướng dẫn này để tiếp tục.

##### 1.2.3.2 Tải xuống config_from_api.yaml

Mở [liên kết này](../main/xiaozhi-server/config_from_api.yaml) bằng trình duyệt.

Ở phía bên phải của trang, tìm nút có tên `RAW`, bên cạnh nút `RAW` có biểu tượng tải xuống, nhấp vào nút tải xuống để tải tệp `config_from_api.yaml`. Lưu tệp vào thư mục `data` bên dưới
`xiaozhi-server` của bạn, sau đó đổi tên tệp `config_from_api.yaml` thành `.config.yaml`.

Hoặc thực thi trực tiếp `wget https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/config_from_api.yaml` để tải xuống và lưu lại.

Sau khi tải xong các tệp cấu hình, hãy kiểm tra lại toàn bộ các tệp bên trong `xiaozhi-server` như sau:

```
xiaozhi-server
  ├─ docker-compose_all.yml
  ├─ data
    ├─ .config.yaml
  ├─ models
     ├─ SenseVoiceSmall
       ├─ model.pt
```

Nếu cấu trúc thư mục tệp của bạn giống như trên, hãy tiếp tục bước tiếp theo. Nếu không, hãy kiểm tra kỹ lại xem bạn có bỏ sót thao tác nào không.

## 2. Sao lưu dữ liệu

Nếu trước đó bạn đã chạy thành công Bảng điều khiển thông minh và có lưu thông tin khóa bí mật trên đó, vui lòng sao chép dữ liệu quan trọng từ Bảng điều khiển thông minh ra trước. Vì trong quá trình nâng cấp, dữ liệu cũ có thể bị ghi đè.

## 3. Xóa các image và container phiên bản cũ
Tiếp theo mở công cụ dòng lệnh, sử dụng `Terminal` hoặc `Command Line` để đi tới thư mục `xiaozhi-server` của bạn và thực thi các lệnh sau

```
docker compose -f docker-compose_all.yml down

docker stop xiaozhi-esp32-server
docker rm xiaozhi-esp32-server

docker stop xiaozhi-esp32-server-web
docker rm xiaozhi-esp32-server-web

docker stop xiaozhi-esp32-server-db
docker rm xiaozhi-esp32-server-db

docker stop xiaozhi-esp32-server-redis
docker rm xiaozhi-esp32-server-redis

docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:server_latest
docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:web_latest
```

## 4. Chạy chương trình
Thực thi lệnh sau để khởi chạy các container phiên bản mới

```
docker compose -f docker-compose_all.yml up -d
```

Sau khi thực thi xong, chạy tiếp lệnh sau để xem thông tin log.

```
docker logs -f xiaozhi-esp32-server-web
```

Khi bạn thấy log đầu ra như sau, điều đó có nghĩa là `Bảng điều khiển thông minh` của bạn đã khởi động thành công.

```
2025-xx-xx 22:11:12.445 [main] INFO  c.a.d.s.b.a.DruidDataSourceAutoConfigure - Init DruidDataSource
2025-xx-xx 21:28:53.873 [main] INFO  xiaozhi.AdminApplication - Started AdminApplication in 16.057 seconds (process running for 17.941)
http://localhost:8002/xiaozhi/doc.html
```

Lưu ý lúc này mới chỉ có `Bảng điều khiển thông minh` chạy được; nếu cổng 8000 của `xiaozhi-esp32-server` báo lỗi thì tạm thời đừng bận tâm.

Lúc này, bạn cần dùng trình duyệt mở `Bảng điều khiển thông minh`, liên kết: http://127.0.0.1:8002, đăng ký người dùng đầu tiên. Người dùng đầu tiên sẽ là Quản trị viên cấp cao (Super Admin), các người dùng về sau đều là người dùng thông thường. Người dùng thông thường chỉ có thể liên kết thiết bị và cấu hình AI Agent; Quản trị viên cấp cao có thể thực hiện quản lý mô hình, quản lý người dùng, cấu hình tham số và các chức năng khác.

Tiếp theo cần làm ba việc quan trọng:

### Việc quan trọng thứ nhất

Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `参数管理` (Quản lý tham số) trên thanh menu trên cùng, tìm dòng dữ liệu đầu tiên trong danh sách có mã tham số là `server.secret`, sao chép `参数值` (giá trị tham số) của nó.

Cần giải thích thêm về `server.secret`: `giá trị tham số` này rất quan trọng, dùng để giúp phía `Server` của chúng ta kết nối với `manager-api`. `server.secret` là khóa bí mật được tạo ngẫu nhiên tự động mỗi lần triển khai mới module manager từ đầu.

Sau khi sao chép `giá trị tham số`, mở tệp `.config.yaml` trong thư mục `data` dưới `xiaozhi-server`. Lúc này nội dung tệp cấu hình của bạn trông sẽ như sau:

```
manager-api:
  url:  http://127.0.0.1:8002/xiaozhi
  secret: giá trị server.secret của bạn
```
1. Sao chép `giá trị tham số` của `server.secret` mà bạn vừa lấy từ `Bảng điều khiển thông minh` dán vào trường `secret` trong tệp `.config.yaml`.

2. Vì bạn triển khai bằng Docker, hãy sửa `url` thành `http://xiaozhi-esp32-server-web:8002/xiaozhi` như dưới đây

3. Vì bạn triển khai bằng Docker, hãy sửa `url` thành `http://xiaozhi-esp32-server-web:8002/xiaozhi` như dưới đây

4. Vì bạn triển khai bằng Docker, hãy sửa `url` thành `http://xiaozhi-esp32-server-web:8002/xiaozhi` như dưới đây

Kết quả sẽ tương tự như thế này
```
manager-api:
  url: http://xiaozhi-esp32-server-web:8002/xiaozhi
  secret: 12345678-xxxx-xxxx-xxxx-123456789000
```

Sau khi lưu lại, tiếp tục làm việc quan trọng thứ hai

### Việc quan trọng thứ hai

Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `模型配置` (Cấu hình mô hình) trên thanh menu trên cùng, sau đó ở thanh bên trái nhấp vào `大语言模型` (Mô hình ngôn ngữ lớn), tìm dòng dữ liệu đầu tiên `智谱AI` (Zhipu AI), nhấp vào nút `修改` (Chỉnh sửa),
khi hộp thoại chỉnh sửa bật lên, điền khóa `智谱AI` bạn đã đăng ký vào mục `API密钥` (API Key). Sau đó nhấn lưu.

## 5. Khởi động lại xiaozhi-esp32-server

Tiếp theo mở công cụ dòng lệnh, sử dụng `Terminal` hoặc `Command Line` và nhập
```
docker restart xiaozhi-esp32-server
docker logs -f xiaozhi-esp32-server
```
Nếu bạn thấy log tương tự như sau, đó là dấu hiệu Server đã khởi động thành công.

```
25-02-23 12:01:09[core.websocket_server] - INFO - Địa chỉ Websocket là      ws://xxx.xx.xx.xx:8000/xiaozhi/v1/
25-02-23 12:01:09[core.websocket_server] - INFO - =======Địa chỉ trên là địa chỉ giao thức websocket, vui lòng không truy cập bằng trình duyệt=======
25-02-23 12:01:09[core.websocket_server] - INFO - Nếu muốn kiểm thử websocket hãy khởi chạy module digital-human và mở trình duyệt để kiểm thử tương tác
25-02-23 12:01:09[core.websocket_server] - INFO - =======================================================
```

Do bạn triển khai toàn bộ module nên có hai địa chỉ giao diện (endpoint) quan trọng cần ghi vào thiết bị esp32.

Giao diện OTA:
```
http://IP mạng LAN máy chủ host của bạn:8002/xiaozhi/ota/
```

Giao diện Websocket:
```
ws://IP máy chủ host của bạn:8000/xiaozhi/v1/
```

### Việc quan trọng thứ ba

Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `参数管理` (Quản lý tham số) trên thanh menu trên cùng, tìm mã tham số `server.websocket`, nhập `Giao diện Websocket` của bạn vào.

Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `参数管理` (Quản lý tham số) trên thanh menu trên cùng, tìm mã tham số `server.ota`, nhập `Giao diện OTA` của bạn vào.

Tiếp theo, bạn có thể bắt đầu thao tác với thiết bị esp32 của mình; bạn có thể `tự biên dịch firmware esp32` hoặc cấu hình sử dụng `firmware phiên bản 1.6.1 trở lên do Xia Ge biên dịch sẵn`. Chọn một trong hai:

1. [Biên dịch firmware esp32 của riêng bạn](firmware-build.md).

2. [Cấu hình máy chủ tùy chỉnh dựa trên firmware do Xia Ge biên dịch sẵn](firmware-setting.md).


# Cách 2: Chạy toàn bộ module bằng mã nguồn cục bộ

## 1. Cài đặt cơ sở dữ liệu MySQL

Nếu máy cục bộ đã cài đặt sẵn MySQL, bạn có thể trực tiếp tạo cơ sở dữ liệu có tên `xiaozhi_esp32_server` trong cơ sở dữ liệu.

```sql
CREATE DATABASE xiaozhi_esp32_server CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Nếu chưa có MySQL, bạn có thể cài đặt MySQL thông qua Docker

```
docker run --name xiaozhi-esp32-server-db -e MYSQL_ROOT_PASSWORD=123456 -p 3306:3306 -e MYSQL_DATABASE=xiaozhi_esp32_server -e MYSQL_INITDB_ARGS="--character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci" -e TZ=Asia/Shanghai -d mysql:latest
```

## 2. Cài đặt Redis

Nếu chưa có Redis, bạn có thể cài đặt Redis thông qua Docker

```
docker run --name xiaozhi-esp32-server-redis -d -p 6379:6379 redis
```

## 3. Chạy chương trình manager-api

3.1 Cài đặt JDK21, thiết lập biến môi trường JDK

3.2 Cài đặt Maven, thiết lập biến môi trường Maven

3.3 Sử dụng công cụ lập trình VSCode, cài đặt các plugin liên quan đến môi trường Java

3.4 Sử dụng công cụ lập trình VSCode để mở module manager-api

Cấu hình thông tin kết nối cơ sở dữ liệu trong `src/main/resources/application-dev.yml`

```
spring:
  datasource:
    username: root
    password: 123456
```
Cấu hình thông tin kết nối Redis trong `src/main/resources/application-dev.yml`
```
spring:
    data:
      redis:
        host: localhost
        port: 6379
        password:
        database: 0
```

3.5 Chạy chương trình chính

Dự án này là dự án SpringBoot, cách khởi chạy như sau:
Mở `Application.java` và chạy phương thức `Main` để khởi động

```
Đường dẫn tệp:
src/main/java/xiaozhi/AdminApplication.java
```

Khi bạn thấy log đầu ra như sau, điều đó có nghĩa là `manager-api` của bạn đã khởi động thành công.

```
2025-xx-xx 22:11:12.445 [main] INFO  c.a.d.s.b.a.DruidDataSourceAutoConfigure - Init DruidDataSource
2025-xx-xx 21:28:53.873 [main] INFO  xiaozhi.AdminApplication - Started AdminApplication in 16.057 seconds (process running for 17.941)
http://localhost:8002/xiaozhi/doc.html
```

## 4. Chạy chương trình manager-web

4.1 Cài đặt nodejs

4.2 Sử dụng công cụ lập trình VSCode để mở module manager-web

Dùng lệnh terminal đi vào thư mục manager-web

```
npm install
```
Sau đó khởi chạy
```
npm run serve
```

Lưu ý, nếu endpoint của manager-api của bạn không nằm ở `http://localhost:8002`, trong quá trình phát triển hãy sửa đường dẫn trong
`main/manager-web/.env.development`

Sau khi chạy thành công, bạn cần dùng trình duyệt mở `Bảng điều khiển thông minh`, liên kết: http://127.0.0.1:8001, đăng ký người dùng đầu tiên. Người dùng đầu tiên sẽ là Quản trị viên cấp cao (Super Admin), các người dùng về sau đều là người dùng thông thường. Người dùng thông thường chỉ có thể liên kết thiết bị và cấu hình AI Agent; Quản trị viên cấp cao có thể thực hiện quản lý mô hình, quản lý người dùng, cấu hình tham số và các chức năng khác.


Quan trọng: Sau khi đăng ký thành công, sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `模型配置` (Cấu hình mô hình) trên thanh menu trên cùng, sau đó ở thanh bên trái nhấp vào `大语言模型` (Mô hình ngôn ngữ lớn), tìm dòng dữ liệu đầu tiên `智谱AI` (Zhipu AI), nhấp vào nút `修改` (Chỉnh sửa),
khi hộp thoại chỉnh sửa bật lên, điền khóa `智谱AI` bạn đã đăng ký vào mục `API密钥` (API Key). Sau đó nhấn lưu.

Quan trọng: Sau khi đăng ký thành công, sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `模型配置` (Cấu hình mô hình) trên thanh menu trên cùng, sau đó ở thanh bên trái nhấp vào `大语言模型` (Mô hình ngôn ngữ lớn), tìm dòng dữ liệu đầu tiên `智谱AI` (Zhipu AI), nhấp vào nút `修改` (Chỉnh sửa),
khi hộp thoại chỉnh sửa bật lên, điền khóa `智谱AI` bạn đã đăng ký vào mục `API密钥` (API Key). Sau đó nhấn lưu.

Quan trọng: Sau khi đăng ký thành công, sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `模型配置` (Cấu hình mô hình) trên thanh menu trên cùng, sau đó ở thanh bên trái nhấp vào `大语言模型` (Mô hình ngôn ngữ lớn), tìm dòng dữ liệu đầu tiên `智谱AI` (Zhipu AI), nhấp vào nút `修改` (Chỉnh sửa),
khi hộp thoại chỉnh sửa bật lên, điền khóa `智谱AI` bạn đã đăng ký vào mục `API密钥` (API Key). Sau đó nhấn lưu.

## 5. Cài đặt môi trường Python

Dự án này sử dụng `conda` để quản lý môi trường phụ thuộc. Nếu không tiện cài đặt `conda`, bạn cần cài đặt sẵn `libopus` và `ffmpeg` tùy theo hệ điều hành thực tế.
Nếu chọn sử dụng `conda`, sau khi cài đặt xong hãy bắt đầu thực thi các lệnh sau.

Lưu ý quan trọng! Người dùng Windows có thể cài đặt `Anaconda` để quản lý môi trường. Sau khi cài đặt xong `Anaconda`, tìm kiếm từ khóa liên quan đến `anaconda` trong menu `Start`,
tìm `Anaconda Prompt` và chạy nó với quyền Quản trị viên (Run as administrator). Như hình dưới đây.

![conda_prompt](./images/conda_env_1.png)

Sau khi chạy, nếu bạn thấy dòng chữ `(base)` ở đầu cửa sổ dòng lệnh, điều đó có nghĩa là bạn đã vào môi trường `conda` thành công. Khi đó bạn có thể thực thi các lệnh sau.

![conda_env](./images/conda_env_2.png)

```
conda remove -n xiaozhi-esp32-server --all -y
conda create -n xiaozhi-esp32-server python=3.10 -y
conda activate xiaozhi-esp32-server

# Thêm kênh nguồn Tsinghua
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge

conda install libopus -y
conda install ffmpeg -y

# Khi triển khai trên môi trường Linux, nếu gặp lỗi thiếu thư viện động như libiconv.so.2, vui lòng cài đặt bằng lệnh sau
conda install libiconv -y
```

Lưu ý, các lệnh trên không phải cứ chạy một loạt là thành công ngay, bạn cần thực thi từng bước một; sau mỗi bước, hãy kiểm tra log đầu ra để xem đã thành công hay chưa.

## 6. Cài đặt các gói phụ thuộc của dự án

Trước tiên bạn cần tải mã nguồn của dự án này, mã nguồn có thể tải bằng lệnh `git clone`. Nếu bạn chưa quen với lệnh `git clone`,

bạn có thể mở địa chỉ này bằng trình duyệt `https://github.com/xinnan-tech/xiaozhi-esp32-server.git`

Sau khi mở trang, tìm nút màu xanh lá cây có chữ `Code`, nhấp vào đó, bạn sẽ thấy nút `Download ZIP`.

Nhấp vào đó để tải gói nén mã nguồn của dự án. Sau khi tải về máy tính, giải nén nó; lúc này tên thư mục có thể là `xiaozhi-esp32-server-main`.
Bạn cần đổi tên nó thành `xiaozhi-esp32-server`, bên trong thư mục này, đi vào thư mục `main`, rồi đi vào `xiaozhi-server`. Hãy ghi nhớ đường dẫn thư mục `xiaozhi-server` này.

```
# Tiếp tục sử dụng môi trường conda
conda activate xiaozhi-esp32-server
# Đi tới thư mục gốc dự án của bạn, sau đó vào main/xiaozhi-server
cd main/xiaozhi-server
pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/
pip install -r requirements.txt
```

### 7. Tải xuống tệp mô hình nhận dạng giọng nói

Mô hình nhận dạng giọng nói của dự án này mặc định sử dụng mô hình `SenseVoiceSmall` để chuyển giọng nói thành văn bản. Vì mô hình khá lớn nên cần tải riêng; sau khi tải xong, đặt tệp `model.pt`
vào thư mục `models/SenseVoiceSmall`. Chọn một trong hai đường dẫn tải xuống dưới đây.

- Đường dẫn 1: Tải từ ModelScope (Alibaba) [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt)
- Đường dẫn 2: Tải từ Baidu Netdisk [SenseVoiceSmall](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna) Mã trích xuất:
  `qvna`

## 8. Cấu hình tệp dự án

Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `参数管理` (Quản lý tham số) trên thanh menu trên cùng, tìm dòng dữ liệu đầu tiên trong danh sách có mã tham số là `server.secret`, sao chép `参数值` (giá trị tham số) của nó.

Cần giải thích thêm về `server.secret`: `giá trị tham số` này rất quan trọng, dùng để giúp phía `Server` của chúng ta kết nối với `manager-api`. `server.secret` là khóa bí mật được tạo ngẫu nhiên tự động mỗi lần triển khai mới module manager từ đầu.

Nếu thư mục `xiaozhi-server` của bạn chưa có `data`, bạn cần tạo thư mục `data`.
Nếu bên dưới `data` chưa có tệp `.config.yaml`, bạn có thể sao chép tệp `config_from_api.yaml` trong thư mục `xiaozhi-server` vào `data`, và đổi tên thành `.config.yaml`.

Sau khi sao chép `giá trị tham số`, mở tệp `.config.yaml` trong thư mục `data` dưới `xiaozhi-server`. Lúc này nội dung tệp cấu hình của bạn trông sẽ như sau:

```
manager-api:
  url: http://127.0.0.1:8002/xiaozhi
  secret: giá trị server.secret của bạn
```

Sao chép `giá trị tham số` của `server.secret` mà bạn vừa lấy từ `Bảng điều khiển thông minh` dán vào trường `secret` trong tệp `.config.yaml`.

Kết quả sẽ tương tự như thế này
```
manager-api:
  url: http://127.0.0.1:8002/xiaozhi
  secret: 12345678-xxxx-xxxx-xxxx-123456789000
```

## 9. Chạy dự án

```
# Đảm bảo thực thi trong thư mục xiaozhi-server
conda activate xiaozhi-esp32-server
python app.py
```

Nếu bạn thấy log tương tự như sau, đó là dấu hiệu dịch vụ của dự án đã khởi động thành công.

```
25-02-23 12:01:09[core.websocket_server] - INFO - Server is running at ws://xxx.xx.xx.xx:8000/xiaozhi/v1/
25-02-23 12:01:09[core.websocket_server] - INFO - =======Địa chỉ trên là địa chỉ giao thức websocket, vui lòng không truy cập bằng trình duyệt=======
25-02-23 12:01:09[core.websocket_server] - INFO - Nếu muốn kiểm thử websocket hãy khởi chạy module digital-human và mở trình duyệt để kiểm thử tương tác
25-02-23 12:01:09[core.websocket_server] - INFO - =======================================================
```

Do bạn triển khai toàn bộ module nên có hai địa chỉ giao diện (endpoint) quan trọng.

Giao diện OTA:
```
http://IP mạng LAN máy tính của bạn:8002/xiaozhi/ota/
```

Giao diện Websocket:
```
ws://IP mạng LAN máy tính của bạn:8000/xiaozhi/v1/
```

Vui lòng nhất thiết ghi hai địa chỉ giao diện trên vào Bảng điều khiển thông minh: chúng sẽ ảnh hưởng đến việc cấp phát địa chỉ websocket và tính năng tự động nâng cấp.

1. Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `参数管理` (Quản lý tham số) trên thanh menu trên cùng, tìm mã tham số `server.websocket`, nhập `Giao diện Websocket` của bạn vào.

2. Sử dụng tài khoản Quản trị viên cấp cao để đăng nhập vào Bảng điều khiển thông minh, tìm mục `参数管理` (Quản lý tham số) trên thanh menu trên cùng, tìm mã tham số `server.ota`, nhập `Giao diện OTA` của bạn vào.


Tiếp theo, bạn có thể bắt đầu thao tác với thiết bị esp32 của mình; bạn có thể `tự biên dịch firmware esp32` hoặc cấu hình sử dụng `firmware phiên bản 1.6.1 trở lên do Xia Ge biên dịch sẵn`. Chọn một trong hai:

1. [Biên dịch firmware esp32 của riêng bạn](firmware-build.md).

2. [Cấu hình máy chủ tùy chỉnh dựa trên firmware do Xia Ge biên dịch sẵn](firmware-setting.md).

# Câu hỏi thường gặp
Dưới đây là một số câu hỏi thường gặp để tham khảo:

1. [Tại sao những gì tôi nói lại bị Tiểu Trí nhận dạng ra rất nhiều tiếng Hàn, tiếng Nhật, tiếng Anh](./FAQ.md)<br/>
2. [Tại sao xuất hiện lỗi "TTS 任务出错 文件不存在" (Lỗi tác vụ TTS: Tệp không tồn tại)?](./FAQ.md)<br/>
3. [TTS thường xuyên thất bại, thường xuyên quá thời gian chờ (timeout)](./FAQ.md)<br/>
4. [Dùng Wifi kết nối được máy chủ tự dựng, nhưng chế độ 4G lại không kết nối được](./FAQ.md)<br/>
5. [Làm thế nào để tăng tốc độ phản hồi hội thoại của Tiểu Trí?](./FAQ.md)<br/>
6. [Tôi nói rất chậm, khi ngắt quãng Tiểu Trí cứ hay nói chen vào](./FAQ.md)<br/>
## Hướng dẫn liên quan đến triển khai
1. [Cách tự động kéo mã nguồn mới nhất của dự án, tự động biên dịch và khởi chạy](./dev-ops-integration.md)<br/>
2. [Cách triển khai cổng MQTT để bật giao thức MQTT+UDP](./mqtt-gateway-integration.md)<br/>
3. [Cách tích hợp với Nginx](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues/791)<br/>
## Hướng dẫn liên quan đến mở rộng
1. [Cách bật đăng ký Bảng điều khiển thông minh bằng số điện thoại](./ali-sms-integration.md)<br/>
2. [Cách tích hợp HomeAssistant để điều khiển nhà thông minh](./homeassistant-integration.md)<br/>
3. [Cách bật mô hình thị giác để chụp ảnh nhận diện vật thể](./mcp-vision-integration.md)<br/>
4. [Cách triển khai điểm truy cập MCP](./mcp-endpoint-enable.md)<br/>
5. [Cách kết nối vào điểm truy cập MCP](./mcp-endpoint-integration.md)<br/>
6. [Cách bật nhận dạng vân âm (voiceprint)](./voiceprint-integration.md)<br/>
7. [Hướng dẫn cấu hình nguồn plugin tin tức](./newsnow_plugin_config.md)<br/>
8. [Hướng dẫn sử dụng plugin thời tiết](./weather-integration.md)<br/>
## Hướng dẫn liên quan đến nhân bản giọng nói và triển khai giọng nói cục bộ
1. [Cách nhân bản âm sắc trên Bảng điều khiển thông minh](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [Cách triển khai và tích hợp giọng nói cục bộ index-tts](./index-stream-integration.md)<br/>
3. [Cách triển khai và tích hợp giọng nói cục bộ fish-speech](./fish-speech-integration.md)<br/>
4. [Cách triển khai và tích hợp giọng nói cục bộ PaddleSpeech](./paddlespeech-deploy.md)<br/>
## Hướng dẫn kiểm thử hiệu năng
1. [Hướng dẫn kiểm thử tốc độ từng thành phần](./performance_tester.md)<br/>
2. [Kết quả kiểm thử được công bố định kỳ](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>
