# Câu hỏi thường gặp ❓

### 1. Tại sao những gì tôi nói lại bị Tiểu Trí nhận dạng ra rất nhiều tiếng Hàn, tiếng Nhật, tiếng Anh? 🇰🇷

Gợi ý: Kiểm tra xem trong thư mục `models/SenseVoiceSmall` đã có tệp `model.pt` chưa; nếu chưa thì cần tải về, xem tại đây [Tải xuống tệp mô hình nhận dạng giọng nói](Deployment.md#tệp-mô-hình)

### 2. Tại sao xuất hiện lỗi "TTS 任务出错 文件不存在" (Lỗi tác vụ TTS: Tệp không tồn tại)? 📁

Gợi ý: Kiểm tra xem bạn đã cài đặt đúng hai thư viện `libopus` và `ffmpeg` bằng `conda` chưa.

Nếu chưa cài đặt, hãy tiến hành cài đặt:

```
conda install conda-forge::libopus
conda install conda-forge::ffmpeg
```

### 3. TTS thường xuyên thất bại, thường xuyên quá thời gian chờ (timeout) ⏰

Gợi ý: Nếu `EdgeTTS` thường xuyên thất bại, trước tiên hãy kiểm tra xem bạn có đang bật proxy (VPN) hay không. Nếu có, hãy thử tắt proxy rồi thử lại;  
Nếu sử dụng Doubao TTS của Volcengine mà thường xuyên lỗi, khuyến nghị dùng bản trả phí vì bản dùng thử chỉ hỗ trợ tối đa 2 luồng đồng thời (concurrency).

### 4. Dùng Wifi kết nối được máy chủ tự dựng, nhưng chế độ 4G lại không kết nối được 🔐

Nguyên nhân: Firmware của Xia Ge ở chế độ 4G bắt buộc phải sử dụng kết nối bảo mật.

Cách giải quyết: Hiện có hai cách để giải quyết. Chọn một trong hai:

1. Sửa mã nguồn. Tham khảo video này để xử lý: https://www.bilibili.com/video/BV18MfTYoE85

2. Dùng nginx để cấu hình chứng chỉ SSL. Tham khảo hướng dẫn: https://icnt94i5ctj4.feishu.cn/docx/GnYOdMNJOoRCljx1ctecsj9cnRe

### 5. Làm thế nào để tăng tốc độ phản hồi hội thoại của Tiểu Trí? ⚡

Cấu hình mặc định của dự án này là phương án chi phí thấp; khuyến nghị người mới bắt đầu nên dùng các mô hình miễn phí mặc định trước để giải quyết vấn đề "chạy được", sau đó mới tối ưu để "chạy nhanh".  
Nếu cần cải thiện tốc độ phản hồi, bạn có thể thử thay đổi từng thành phần. Từ phiên bản `0.5.2`, dự án hỗ trợ cấu hình streaming, giúp tăng tốc độ phản hồi khoảng `2.5 giây` so với các phiên bản đầu, cải thiện đáng kể trải nghiệm người dùng.

| Tên module | Thiết lập miễn phí cho người mới | Cấu hình streaming |
|:---:|:---:|:---:|
| ASR (Nhận dạng giọng nói) | FunASR (Cục bộ) | 👍XunfeiStreamASR (iFlytek Streaming) |
| LLM (Mô hình ngôn ngữ lớn) | glm-4-flash (Zhipu) | 👍qwen-flash (Alibaba Bailian) |
| VLLM (Mô hình ngôn ngữ thị giác) | glm-4v-flash (Zhipu) | 👍qwen3.5-flash (Alibaba Bailian) |
| TTS (Tổng hợp giọng nói) | EdgeTTS (Microsoft) | 👍HuoshanDoubleStreamTTS (Volcengine Streaming) |
| Intent (Nhận diện ý định) | function_call (Gọi hàm) | function_call (Gọi hàm) |
| Memory (Bộ nhớ) | mem_local_short (Bộ nhớ ngắn hạn cục bộ) | mem_local_short (Bộ nhớ ngắn hạn cục bộ) |

Nếu bạn quan tâm đến thời gian xử lý của từng thành phần, vui lòng xem [Báo cáo kiểm thử hiệu năng các thành phần Tiểu Trí](https://github.com/xinnan-tech/xiaozhi-performance-research); bạn có thể thực hiện kiểm thử thực tế trong môi trường của mình theo phương pháp trong báo cáo.

### 6. Tôi nói rất chậm, khi ngắt quãng Tiểu Trí cứ hay nói chen vào 🗣️

Gợi ý: Tìm đoạn cấu hình sau trong tệp cấu hình và tăng giá trị của `min_silence_duration_ms` lên (ví dụ đổi thành `1000`):

```yaml
VAD:
  SileroVAD:
    threshold: 0.5
    model_dir: models/snakers4_silero-vad
    min_silence_duration_ms: 700  # Nếu khoảng ngắt khi nói dài, có thể tăng giá trị này lên
```

### 7. Hướng dẫn liên quan đến triển khai
1. [Cách triển khai tối giản](./Deployment.md)<br/>
2. [Cách triển khai toàn bộ module](./Deployment_all.md)<br/>
3. [Cách triển khai cổng MQTT để bật giao thức MQTT+UDP](./mqtt-gateway-integration.md)<br/>
4. [Cách tự động kéo mã nguồn mới nhất của dự án, tự động biên dịch và khởi chạy](./dev-ops-integration.md)<br/>
5. [Cách tích hợp với Nginx](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues/791)<br/>
6. [Cách tự biên dịch Docker image sau khi chỉnh sửa mã nguồn](./docker-build.md)<br/>

### 8. Hướng dẫn liên quan đến biên dịch firmware
1. [Cách tự biên dịch firmware Tiểu Trí](./firmware-build.md)<br/>
2. [Cách sửa địa chỉ OTA dựa trên firmware do Xia Ge biên dịch sẵn](./firmware-setting.md)<br/>
3. [Cách cấu hình tự động nâng cấp firmware OTA khi triển khai đơn module](./ota-upgrade-guide.md)<br/>

### 9. Hướng dẫn liên quan đến mở rộng
1. [Cách bật đăng ký Bảng điều khiển thông minh bằng số điện thoại](./ali-sms-integration.md)<br/>
2. [Cách tích hợp HomeAssistant để điều khiển nhà thông minh](./homeassistant-integration.md)<br/>
3. [Cách bật mô hình thị giác để chụp ảnh nhận diện vật thể](./mcp-vision-integration.md)<br/>
4. [Cách triển khai điểm truy cập MCP](./mcp-endpoint-enable.md)<br/>
5. [Cách kết nối vào điểm truy cập MCP](./mcp-endpoint-integration.md)<br/>
6. [Cách lấy thông tin thiết bị bằng phương thức MCP](./mcp-get-device-info.md)<br/>
7. [Cách bật nhận dạng vân âm (voiceprint)](./voiceprint-integration.md)<br/>
8. [Hướng dẫn cấu hình nguồn plugin tin tức](./newsnow_plugin_config.md)<br/>
9. [Hướng dẫn tích hợp kho tri thức ragflow](./ragflow-integration.md)<br/>
10. [Cách triển khai nguồn ngữ cảnh (context provider)](./context-provider-integration.md)<br/>
11. [Cách tích hợp bộ nhớ thông minh PowerMem](./powermem-integration.md)<br/>
12. [Cách cấu hình plugin thời tiết để tra cứu thời tiết](./weather-integration.md)<br/>
13. [Cách bật plugin gọi thiết bị](./device-call-guide.md)<br/>
14. [Cách bật tính năng tìm kiếm trực tuyến](./web-search-integration.md)<br/>

### 10. Hướng dẫn liên quan đến nhân vật số (digital-human)
1. [Cách khởi chạy nhân vật số digital-human](./digital-human-wakeword.md)<br/>
2. [Cách triển khai nhân vật số digital-human trên máy chủ mini N100](./all-in-one-digital-human-setup.md)<br/>

### 11. Hướng dẫn liên quan đến nhân bản giọng nói và triển khai giọng nói cục bộ
1. [Cách nhân bản âm sắc trên Bảng điều khiển thông minh](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [Cách triển khai và tích hợp giọng nói cục bộ index-tts](./index-stream-integration.md)<br/>
3. [Cách triển khai và tích hợp giọng nói cục bộ fish-speech](./fish-speech-integration.md)<br/>
4. [Cách triển khai và tích hợp giọng nói cục bộ PaddleSpeech](./paddlespeech-deploy.md)<br/>

### 12. Hướng dẫn kiểm thử hiệu năng
1. [Hướng dẫn kiểm thử tốc độ từng thành phần](./performance_tester.md)<br/>
2. [Kết quả kiểm thử được công bố định kỳ](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>

### 13. Nếu có thêm câu hỏi, bạn có thể liên hệ và phản hồi cho chúng tôi 💬

Bạn có thể gửi câu hỏi của mình tại [issues](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues).
