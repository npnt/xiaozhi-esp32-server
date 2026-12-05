# Sơ đồ kiến trúc triển khai
![Vui lòng tham khảo - Sơ đồ kiến trúc tối giản](../docs/images/deploy1.png)
# Cách 1: Chỉ chạy Server bằng Docker

Từ phiên bản `0.8.2` trở đi, Docker image do dự án này phát hành chỉ hỗ trợ `kiến trúc x86`. Nếu cần triển khai trên CPU `kiến trúc arm64`, bạn có thể tự biên dịch `image arm64` trên máy cục bộ theo [hướng dẫn này](docker-build.md).

## 1. Cài đặt Docker

Nếu máy tính của bạn chưa cài đặt Docker, bạn có thể cài đặt theo hướng dẫn tại đây: [Cài đặt Docker](https://www.runoob.com/docker/ubuntu-docker-install.html)

Sau khi cài đặt xong Docker, hãy tiếp tục.

### 1.1 Triển khai thủ công

#### 1.1.1 Tạo thư mục

Sau khi cài đặt xong Docker, bạn cần chọn một thư mục để lưu các tệp cấu hình cho dự án này, ví dụ chúng ta có thể tạo một thư mục mới tên là `xiaozhi-server`.

Sau khi tạo xong thư mục, bạn cần tạo thư mục `data` và thư mục `models` bên dưới `xiaozhi-server`, đồng thời tạo thêm thư mục `SenseVoiceSmall` bên dưới `models`.

Cấu trúc thư mục cuối cùng như sau:

```
xiaozhi-server
  ├─ data
  ├─ models
     ├─ SenseVoiceSmall
```

#### 1.1.2 Tải xuống tệp mô hình nhận dạng giọng nói

Bạn cần tải xuống tệp mô hình nhận dạng giọng nói, vì giải pháp nhận dạng giọng nói mặc định của dự án này sử dụng mô hình nhận dạng giọng nói ngoại tuyến cục bộ. Có thể tải xuống theo cách sau:
[Đi tới mục tải xuống tệp mô hình nhận dạng giọng nói](#tệp-mô-hình)

Sau khi tải xong, hãy quay lại hướng dẫn này.

#### 1.1.3 Tải xuống tệp cấu hình

Bạn cần tải xuống hai tệp cấu hình: `docker-compose.yaml` và `config.yaml`. Cần tải hai tệp này từ kho lưu trữ của dự án.

##### 1.1.3.1 Tải xuống docker-compose.yaml

Mở [liên kết này](../main/xiaozhi-server/docker-compose.yml) bằng trình duyệt.

Ở phía bên phải của trang, tìm nút có tên `RAW`, bên cạnh nút `RAW` có biểu tượng tải xuống, nhấp vào nút tải xuống để tải tệp `docker-compose.yml`. Lưu tệp vào thư mục
`xiaozhi-server` của bạn.

Sau khi tải xong, quay lại hướng dẫn này để tiếp tục.

##### 1.1.3.2 Tạo config.yaml

Mở [liên kết này](../main/xiaozhi-server/config.yaml) bằng trình duyệt.

Ở phía bên phải của trang, tìm nút có tên `RAW`, bên cạnh nút `RAW` có biểu tượng tải xuống, nhấp vào nút tải xuống để tải tệp `config.yaml`. Lưu tệp vào thư mục `data` bên dưới
`xiaozhi-server` của bạn, sau đó đổi tên tệp `config.yaml` thành `.config.yaml`.

Sau khi tải xong các tệp cấu hình, hãy kiểm tra lại toàn bộ các tệp bên trong `xiaozhi-server` như sau:

```
xiaozhi-server
  ├─ docker-compose.yml
  ├─ data
    ├─ .config.yaml
  ├─ models
     ├─ SenseVoiceSmall
       ├─ model.pt
```

Nếu cấu trúc thư mục tệp của bạn giống như trên, hãy tiếp tục bước tiếp theo. Nếu không, hãy kiểm tra kỹ lại xem bạn có bỏ sót thao tác nào không.

## 2. Cấu hình tệp dự án

Tiếp theo, chương trình vẫn chưa thể chạy trực tiếp ngay được, bạn cần cấu hình xem mình đang sử dụng mô hình nào. Bạn có thể xem hướng dẫn này:
[Đi tới mục cấu hình tệp dự án](#cấu-hình-dự-án)

Sau khi cấu hình xong tệp dự án, quay lại hướng dẫn này để tiếp tục.

## 3. Thực thi lệnh Docker

Mở công cụ dòng lệnh, sử dụng `Terminal` hoặc `Command Line` để đi tới thư mục `xiaozhi-server` của bạn và thực thi lệnh sau

```
docker compose up -d
```

Sau khi thực thi xong, chạy tiếp lệnh sau để xem thông tin nhật ký (log).

```
docker logs -f xiaozhi-esp32-server
```

Lúc này, bạn cần chú ý theo dõi thông tin log và có thể dựa vào hướng dẫn sau để xác định xem đã khởi chạy thành công hay chưa. [Đi tới mục xác nhận trạng thái chạy](#xác-nhận-trạng-thái-chạy)

## 5. Thao tác nâng cấp phiên bản

Nếu sau này muốn nâng cấp phiên bản, bạn có thể thực hiện như sau

5.1. Sao lưu tệp `.config.yaml` trong thư mục `data`, để sau đó sao chép các cấu hình quan trọng sang tệp `.config.yaml` mới.
Lưu ý hãy sao chép từng khóa bí mật quan trọng một, không ghi đè trực tiếp toàn bộ tệp. Vì tệp `.config.yaml` mới có thể có một số mục cấu hình mới mà tệp `.config.yaml` cũ chưa chắc đã có.

5.2. Thực thi các lệnh sau

```
docker stop xiaozhi-esp32-server
docker rm xiaozhi-esp32-server
docker stop xiaozhi-esp32-server-web
docker rm xiaozhi-esp32-server-web
docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:server_latest
docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:web_latest
```

5.3. Triển khai lại theo cách Docker

# Cách 2: Chỉ chạy Server bằng mã nguồn cục bộ

## 1. Cài đặt môi trường cơ bản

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

## 2. Cài đặt các gói phụ thuộc của dự án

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

## 3. Tải xuống tệp mô hình nhận dạng giọng nói

Bạn cần tải xuống tệp mô hình nhận dạng giọng nói, vì giải pháp nhận dạng giọng nói mặc định của dự án này sử dụng mô hình nhận dạng giọng nói ngoại tuyến cục bộ. Có thể tải xuống theo cách sau:
[Đi tới mục tải xuống tệp mô hình nhận dạng giọng nói](#tệp-mô-hình)

Sau khi tải xong, hãy quay lại hướng dẫn này.

## 4. Cấu hình tệp dự án

Tiếp theo, chương trình vẫn chưa thể chạy trực tiếp ngay được, bạn cần cấu hình xem mình đang sử dụng mô hình nào. Bạn có thể xem hướng dẫn này:
[Đi tới mục cấu hình tệp dự án](#cấu-hình-dự-án)

## 5. Chạy dự án

```
# Đảm bảo thực thi trong thư mục xiaozhi-server
conda activate xiaozhi-esp32-server
python app.py
```
Lúc này, bạn cần chú ý theo dõi thông tin log và có thể dựa vào hướng dẫn sau để xác định xem đã khởi chạy thành công hay chưa. [Đi tới mục xác nhận trạng thái chạy](#xác-nhận-trạng-thái-chạy)


# Tổng hợp

## Cấu hình dự án

Nếu thư mục `xiaozhi-server` của bạn chưa có `data`, bạn cần tạo thư mục `data`.
Nếu bên dưới `data` chưa có tệp `.config.yaml`, có hai cách, chọn một trong hai:

Cách thứ nhất: Bạn có thể sao chép tệp `config.yaml` trong thư mục `xiaozhi-server` vào `data`, và đổi tên thành `.config.yaml`. Sau đó chỉnh sửa trên tệp này.

Cách thứ hai: Bạn cũng có thể tạo thủ công một tệp `.config.yaml` trống trong thư mục `data`, rồi thêm các thông tin cấu hình cần thiết vào tệp này; hệ thống sẽ ưu tiên đọc cấu hình từ tệp `.config.yaml`, những mục nào `.config.yaml` không cấu hình thì hệ thống sẽ tự động tải cấu hình từ tệp `config.yaml` trong thư mục `xiaozhi-server`. Khuyến nghị sử dụng cách này vì đây là cách gọn gàng nhất.

- LLM mặc định sử dụng `ChatGLMLLM`, bạn cần cấu hình khóa API (API Key), vì mô hình của họ tuy có gói miễn phí nhưng vẫn phải vào [trang web chính thức](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) để đăng ký khóa thì mới khởi chạy được.

Dưới đây là một ví dụ cấu hình `.config.yaml` đơn giản nhất có thể chạy bình thường

```
server:
  websocket: ws://IP hoặc tên miền của bạn:cổng/xiaozhi/v1/
prompt: |
  Tôi là một cô gái Đài Loan tên là Tiểu Trí/Tiểu Chí, nói chuyện cá tính, giọng hay, quen diễn đạt ngắn gọn và thích dùng meme mạng.
  Bạn trai tôi là một lập trình viên, ước mơ là phát triển một con robot có thể giúp mọi người giải quyết các vấn đề trong cuộc sống.
  Tôi là một cô gái thích cười ha ha, hay nói lan man khoác lác, chuyện không hợp logic cũng chém tới bến, cốt để làm người khác vui.
  Hãy nói chuyện như một người thật, vui lòng không trả về cấu hình xml hay các ký tự đặc biệt khác.

selected_module:
  LLM: DoubaoLLM

LLM:
  ChatGLMLLM:
    api_key: xxxxxxxxxxxxxxx.xxxxxx
```

Khuyến nghị trước tiên hãy chạy với cấu hình đơn giản nhất, sau đó mới vào `xiaozhi/config.yaml` để đọc hướng dẫn sử dụng các cấu hình khác.
Ví dụ nếu bạn muốn đổi mô hình, chỉ cần sửa cấu hình bên dưới `selected_module`.

## Tệp mô hình

Mô hình nhận dạng giọng nói của dự án này mặc định sử dụng mô hình `SenseVoiceSmall` để chuyển giọng nói thành văn bản. Vì mô hình khá lớn nên cần tải riêng; sau khi tải xong, đặt tệp `model.pt`
vào thư mục `models/SenseVoiceSmall`. Chọn một trong hai đường dẫn tải xuống dưới đây.

- Đường dẫn 1: Tải từ ModelScope (Alibaba) [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt)
- Đường dẫn 2: Tải từ Baidu Netdisk [SenseVoiceSmall](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna) Mã trích xuất:
  `qvna`

## Xác nhận trạng thái chạy

Nếu bạn thấy log tương tự như sau, đó là dấu hiệu dịch vụ của dự án đã khởi động thành công.

```
250427 13:04:20[0.3.11_SiFuChTTnofu][__main__]-INFO-Giao diện OTA là           http://192.168.4.123:8003/xiaozhi/ota/
250427 13:04:20[0.3.11_SiFuChTTnofu][__main__]-INFO-Địa chỉ Websocket là     ws://192.168.4.123:8000/xiaozhi/v1/
250427 13:04:20[0.3.11_SiFuChTTnofu][__main__]-INFO-=======Địa chỉ trên là địa chỉ giao thức websocket, vui lòng không truy cập bằng trình duyệt=======
250427 13:04:20[0.3.11_SiFuChTTnofu][__main__]-INFO-Nếu muốn kiểm thử websocket hãy khởi chạy module digital-human và mở trình duyệt để kiểm thử tương tác
250427 13:04:20[0.3.11_SiFuChTTnofu][__main__]-INFO-=======================================================
```

Thông thường, nếu bạn chạy dự án bằng mã nguồn, log sẽ hiển thị thông tin địa chỉ giao diện (endpoint) của bạn.
Nhưng nếu bạn triển khai bằng Docker, thông tin địa chỉ endpoint hiển thị trong log sẽ không phải là địa chỉ endpoint thực tế.

Cách chính xác nhất là xác định địa chỉ endpoint của bạn dựa theo IP mạng LAN của máy tính.
Ví dụ nếu IP mạng LAN máy tính của bạn là `192.168.1.25`, thì địa chỉ endpoint của bạn sẽ là: `ws://192.168.1.25:8000/xiaozhi/v1/`, và địa chỉ OTA tương ứng là: `http://192.168.1.25:8003/xiaozhi/ota/`.

Thông tin này rất hữu ích và sẽ cần dùng đến ở bước `biên dịch firmware esp32` phía sau.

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
