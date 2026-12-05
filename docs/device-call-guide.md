# Hướng dẫn sử dụng plugin gọi chéo giữa các thiết bị

## Tổng quan

Tính năng gọi giữa các thiết bị cho phép giao tiếp hai chiều qua kênh thoại/dữ liệu giữa hai thiết bị đã được cấu hình. Khi thiết bị A gọi thiết bị B, hệ thống thực hiện theo quy trình sau:

```
Thiết bị A → Kiểm tra phân quyền → MQTT Gateway → Đánh thức từ xa thiết bị B → Thiết lập kết nối → Thiết lập cuộc gọi
```
## Điều kiện tiên quyết để sử dụng tính năng này
1. Bạn phải có ít nhất hai thiết bị, mỗi thiết bị bắt buộc phải có model là `ESP32-S3`, vì chỉ có `ESP32-S3` mới hỗ trợ tính năng đánh thức từ xa.
2. Thiết bị của bạn phải có `hai micro`. Tuy nhiên, nếu thiết bị của bạn chỉ có `một micro` và bạn chỉ muốn trải nghiệm thử tính năng này thì vẫn được, nhưng sẽ có hiện tượng giật lag rõ rệt.
3. Bạn phải sử dụng phương thức [Triển khai toàn bộ module](Deployment_all.md) cho dự án này, vì bạn cần `Bảng điều khiển thông minh` để quản lý quyền và giao tiếp của thiết bị.
4. Bạn phải cài đặt và cấu hình hoàn chỉnh [Dịch vụ MQTT Gateway](mqtt-gateway-integration.md) phiên bản từ ngày `27/05/2026` trở đi; nếu bạn đã triển khai dịch vụ MQTT Gateway trước đó, vui lòng xác nhận phiên bản mã nguồn là phiên bản sau ngày `27/05/2026`.

Trên đây là các điều kiện bắt buộc để sử dụng tính năng này, phần tiếp theo sẽ hướng dẫn chi tiết.

## Các bước cấu hình

### Bước 1: Bật tính năng Danh bạ

1. Xác nhận phiên bản Bảng điều khiển thông minh của bạn là `0.9.4` trở lên.
2. Đăng nhập vào trang quản trị Bảng điều khiển thông minh
3. Truy cập **Cấu hình tính năng hệ thống**
4. Trong danh sách tính năng bên trái, tích chọn **Danh bạ**
5. Nhấn **Lưu cấu hình** để xác nhận

### Bước 2: Cấu hình quyền gọi giữa các thiết bị

1. Trên thanh menu phía trên của Bảng điều khiển thông minh, nhấn vào **Danh bạ**
2. Bên dưới mục Agent ở phía bên trái, chọn thiết bị A của bạn trong danh sách thiết bị (hỗ trợ tìm kiếm theo địa chỉ MAC hoặc tên ghi chú)
3. Trong bảng chi tiết bên phải, tìm mục thiết lập tên gọi của thiết bị đích B, ví dụ **"Tiểu Vương"**
4. Tích chọn ô **Quyền gọi** của thiết bị B
5. Nhấn **Lưu**

**Lưu ý phân quyền hai chiều:** Nếu cần thiết bị A và thiết bị B giao tiếp qua lại với nhau, bắt buộc phải cấu hình quyền cho đối phương ở cả hai phía trên Bảng điều khiển thông minh. Ví dụ:

- Tích chọn thiết bị B trong cấu hình của thiết bị A → Thiết bị A có thể giao tiếp với thiết bị B
- Tích chọn thiết bị A trong cấu hình của thiết bị B → Thiết bị B có thể giao tiếp với thiết bị A

### Bước 3: Thêm công cụ gọi vào cấu hình Agent

1. Trên thanh menu phía trên của Bảng điều khiển thông minh, nhấn vào **Quản lý Agent**
2. Tại Agent tương ứng vừa cấu hình danh bạ thiết bị, nhấn **Chỉnh sửa vai trò**
3. Trong bảng chi tiết bên phải, nhấn **Chỉnh sửa tính năng**
4. Tích chọn công cụ **Thiết bị gọi thiết bị**
5. Nhấn **Lưu cấu hình** để xác nhận
6. Nhấn **Lưu cấu hình** một lần nữa ở màn hình bên ngoài, sau đó khởi động lại thiết bị

### Bước 4: Thêm công cụ đánh thức từ xa phía firmware

1. Bổ sung công cụ MCP đánh thức từ xa trên nền tảng mã nguồn [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32), hỗ trợ các phiên bản từ 2.1.0 đến 2.2.6 (phiên bản ngày 29/05/2026)
2. Trong tệp application.h, thêm khai báo hàm đánh thức từ xa
    ```cpp
    void RemoteWakeup(const std::string& reason);
    ```
3. Trong tệp application.cc, thêm hàm đánh thức từ xa
    ```cpp
    void Application::RemoteWakeup(const std::string& reason){
        if (!protocol_) {
            return;
        }

        auto state = GetDeviceState();
        
        if (state == kDeviceStateIdle) {
            audio_service_.EncodeWakeWord();

            if (!protocol_->IsAudioChannelOpened()) {
                SetDeviceState(kDeviceStateConnecting);
                if (!protocol_->OpenAudioChannel()) {
                    audio_service_.EnableWakeWordDetection(true);
                    return;
                }
            }
            std::string wake_word = reason;
    #if CONFIG_USE_AFE_WAKE_WORD || CONFIG_USE_CUSTOM_WAKE_WORD
            // Encode and send the wake word data to the server
            while (auto packet = audio_service_.PopWakeWordPacket()) {
                protocol_->SendAudio(std::move(packet));
            }
            // Set the chat state to wake word detected
            protocol_->SendWakeWordDetected(wake_word);
            SetListeningMode(aec_mode_ == kAecOff ? kListeningModeAutoStop : kListeningModeRealtime);
    #else
            // Set flag to play popup sound after state changes to listening
            // (PlaySound here would be cleared by ResetDecoder in EnableVoiceProcessing)
            play_popup_on_listening_ = true;
            SetListeningMode(aec_mode_ == kAecOff ? kListeningModeAutoStop : kListeningModeRealtime);
    #endif
        } else if (state == kDeviceStateSpeaking) {
            AbortSpeaking(kAbortReasonWakeWordDetected);
            SetDeviceState(kDeviceStateIdle);
        } else if (state == kDeviceStateActivating) {
            SetDeviceState(kDeviceStateIdle);
        }
    }
    ```
4. Trong tệp mcp_server.cc, thêm công cụ đánh thức từ xa
    ```cpp
    AddUserOnlyTool("self.remote_wakeup", "Remote wakeup function with configurable parameters",
        PropertyList({
            Property("reason", kPropertyTypeString, "Wakeup reason"),
        }),
        [this](const PropertyList& properties) -> ReturnValue {
            std::string reason = properties["reason"].value<std::string>();
            ESP_LOGI(TAG, "Wakeup reason=%s", reason.c_str());
            auto& app = Application::GetInstance();
            app.RemoteWakeup(reason);
            return true;
    ```
5. Thực hiện biên dịch và nạp firmware theo [Hướng dẫn biên dịch và nạp firmware](firmware-build.md)
6. Cho dù thiết bị của bạn có 1 micro hay 2 micro, vui lòng tích chọn bật tính năng AEC trong bước biên dịch!
7. Cho dù thiết bị của bạn có 1 micro hay 2 micro, vui lòng tích chọn bật tính năng AEC trong bước biên dịch!
8. Cho dù thiết bị của bạn có 1 micro hay 2 micro, vui lòng tích chọn bật tính năng AEC trong bước biên dịch!

### Bước 5: Cấu hình dịch vụ MQTT Gateway

1. Triển khai dịch vụ MQTT Gateway, tham khảo [Tài liệu tích hợp MQTT Gateway](mqtt-gateway-integration.md)
2. Nếu đã triển khai, vui lòng xác nhận phiên bản mã nguồn là phiên bản ngày 27/05/2026

## Hướng dẫn quy trình gọi

Chuẩn bị hai thiết bị, sau khi đã cấu hình xong quyền liên lạc trên Bảng điều khiển thông minh và thêm công cụ gọi vào Agent, hãy nói với một trong các thiết bị XiaoZhi: "Gọi XXX", sau đó quan sát xem thiết bị B có phản hồi hay không.

## Câu hỏi thường gặp

### Q: Thiết bị B không phản hồi cuộc gọi?

- Kiểm tra xem thiết bị B có đang trực tuyến hay không (trạng thái thiết bị trên Bảng điều khiển thông minh)
- Xác nhận firmware của thiết bị B đã tích hợp đúng công cụ đánh thức từ xa
- Kiểm tra kết nối MQTT Gateway có hoạt động bình thường không
- Xác minh cấu hình phân quyền hai chiều đã đầy đủ chưa

### Q: Hệ thống báo "Không có quyền gọi"?

- Kiểm tra trên Bảng điều khiển thông minh xem thiết bị A đã tích chọn quyền gọi tới thiết bị B chưa
- Xác nhận đã lưu cấu hình (không chỉ sửa đổi mà quên lưu)

### Q: Làm thế nào để xác nhận tính năng Danh bạ đã được bật?

- Nếu thanh menu phía trên của Bảng điều khiển thông minh hiển thị mục "Danh bạ", nghĩa là tính năng đã được bật

### Q: Tôi bảo thiết bị gọi "Trương Sơn", nhưng nó cứ nhận diện thành "Trương Tam" thì phải làm sao?
- Bạn có thể tra cứu tài liệu của dịch vụ ASR đang sử dụng để xác nhận xem có hỗ trợ nhận diện từ khóa nóng (hotword) hay không.
- Nếu bạn đang dùng `FunASRServer`, bạn có thể thêm "Trương Sơn" vào `tệp hotword` trong container, rồi khởi động lại container.
- Nếu bạn đang dùng dịch vụ của `Volcengine`, bạn có thể thêm `tệp hotword` trong `bảng điều khiển Volcengine`, sau đó quay lại `trang cấu hình mô hình` trên Bảng điều khiển thông minh và cấu hình `tên tệp hotword` vào mục `TTS của Volcengine`.
