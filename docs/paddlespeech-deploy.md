# Tích hợp PaddleSpeechTTS vào dịch vụ xiaozhi

## Lưu ý trọng tâm
- Ưu điểm: Triển khai cục bộ (offline), tốc độ nhanh
- Nhược điểm: Tính đến ngày 25/09/2025, mô hình mặc định là mô hình tiếng Trung, không hỗ trợ chuyển văn bản tiếng Anh thành giọng nói. Nếu nội dung chứa tiếng Anh sẽ không phát ra âm thanh; nếu cần hỗ trợ đồng thời cả tiếng Trung và tiếng Anh thì cần tự huấn luyện.

## I. Yêu cầu môi trường cơ bản
Hệ điều hành: Windows / Linux / WSL 2

Phiên bản Python: Từ 3.9 trở lên (vui lòng điều chỉnh theo hướng dẫn chính thức của Paddle)

Phiên bản Paddle: Phiên bản chính thức mới nhất   ```https://www.paddlepaddle.org.cn/install```

Công cụ quản lý gói phụ thuộc: conda hoặc venv

## II. Khởi chạy dịch vụ paddlespeech
### 1. Kéo mã nguồn từ kho lưu trữ chính thức của paddlespeech
```bash 
git clone https://github.com/PaddlePaddle/PaddleSpeech.git
```
### 2. Tạo môi trường ảo
```bash

conda create -n paddle_env python=3.10 -y
conda activate paddle_env
```
### 3. Cài đặt paddle
Do kiến trúc CPU và GPU khác nhau, vui lòng tạo môi trường theo phiên bản Python được Paddle hỗ trợ chính thức  
```
https://www.paddlepaddle.org.cn/install
```

### 4. Truy cập vào thư mục paddlespeech
```bash
cd PaddleSpeech
```
### 5. Cài đặt paddlespeech
```bash
pip install pytest-runner -i https://pypi.tuna.tsinghua.edu.cn/simple

# Sử dụng một trong các lệnh dưới đây
pip install paddlepaddle -i https://mirror.baidu.com/pypi/simple
pip install paddlespeech -i https://pypi.tuna.tsinghua.edu.cn/simple
```
### 6. Dùng lệnh để tự động tải mô hình giọng nói
```bash
paddlespeech tts --input "你好，这是一次测试"
```
Bước này sẽ tự động tải và lưu bộ nhớ đệm (cache) mô hình vào thư mục `.paddlespeech/models` cục bộ

### 7. Chỉnh sửa cấu hình tts_online_application.yaml
Tham khảo đường dẫn ```"PaddleSpeech\demos\streaming_tts_server\conf\tts_online_application.yaml"```
Chọn tệp ```tts_online_application.yaml```, mở bằng trình soạn thảo và thiết lập ```protocol``` thành ```websocket```

### 8. Khởi chạy dịch vụ
```yaml
paddlespeech_server start --config_file ./demos/streaming_tts_server/conf/tts_online_application.yaml
# Lệnh khởi chạy mặc định chính thức:
paddlespeech_server start --config_file ./conf/tts_online_application.yaml
```
Vui lòng khởi chạy lệnh theo đúng đường dẫn thực tế của tệp ```tts_online_application.yaml```. Khi thấy nhật ký (log) như sau là khởi chạy thành công:
```
Prefix dict has been built successfully.
[2025-08-07 10:03:11,312] [   DEBUG] __init__.py:166 - Prefix dict has been built successfully.
INFO:     Started server process [2298]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8092 (Press CTRL+C to quit)
```

## III. Chỉnh sửa tệp cấu hình của Xiaozhi
### 1.```main/xiaozhi-server/core/providers/tts/paddle_speech.py```

### 2.```main/xiaozhi-server/data/.config.yaml```
Sử dụng triển khai mô-đun đơn lẻ:
```yaml
selected_module:
  TTS: PaddleSpeechTTS
TTS:
  PaddleSpeechTTS:
      type: paddle_speech
      protocol: websocket 
      url:  ws://127.0.0.1:8092/paddlespeech/tts/streaming  # Địa chỉ URL của dịch vụ TTS, trỏ đến máy chủ cục bộ [mặc định websocket là ws://127.0.0.1:8092/paddlespeech/tts/streaming]
      spk_id: 0  # ID người phát âm, 0 thường biểu thị người phát âm mặc định
      sample_rate: 24000  # Tần số lấy mẫu [mặc định websocket là 24000, mặc định http là 0 để tự động chọn]
      speed: 1.0  # Tốc độ nói, 1.0 là bình thường, >1 là nhanh hơn, <1 là chậm hơn
      volume: 1.0  # Âm lượng, 1.0 là bình thường, >1 là to hơn, <1 là nhỏ hơn
      save_path:   # Đường dẫn lưu tệp
```
### 3. Khởi chạy dịch vụ xiaozhi
```py
python app.py
```
Sau khi chạy `python start.py` trong thư mục `main/digital-human`, mở `http://127.0.0.1:8006/index.html`, kiểm tra kết nối và gửi tin nhắn xem phía paddlespeech có xuất ra log hay không.

Tham khảo log đầu ra:
```
INFO:     127.0.0.1:44312 - "WebSocket /paddlespeech/tts/streaming" [accepted]
INFO:     connection open
[2025-08-07 11:16:33,355] [    INFO] - sentence: 哈哈，怎么突然找我聊天啦？
[2025-08-07 11:16:33,356] [    INFO] - The durations of audio is: 2.4625 s
[2025-08-07 11:16:33,356] [    INFO] - first response time: 0.1143045425415039 s
[2025-08-07 11:16:33,356] [    INFO] - final response time: 0.4777836799621582 s
[2025-08-07 11:16:33,356] [    INFO] - RTF: 0.19402382942625715
[2025-08-07 11:16:33,356] [    INFO] - Other info: front time: 0.06514096260070801 s, first am infer time: 0.008037090301513672 s, first voc infer time: 0.04112648963928223 s,
[2025-08-07 11:16:33,356] [    INFO] - Complete the synthesis of the audio streams
INFO:     connection closed

```
