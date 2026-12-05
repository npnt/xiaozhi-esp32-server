Đăng nhập AutoDL và thuê image
Chọn image:
```
PyTorch / 2.1.0 / 3.10(ubuntu22.04) / cuda 12.1
```

Sau khi máy khởi động xong, thiết lập tăng tốc học thuật
```
source /etc/network_turbo
```

Truy cập vào thư mục làm việc
```
cd autodl-tmp/
```

Tải mã nguồn dự án về
```
git clone https://gitclone.com/github.com/fishaudio/fish-speech.git ; cd fish-speech
```

Cài đặt các thư viện phụ thuộc
```
pip install -e.
```

Nếu báo lỗi, hãy cài đặt portaudio
```
apt-get install portaudio19-dev -y
```

Sau khi cài đặt xong, chạy lệnh
```
pip install torch==2.3.1 torchvision==0.18.1 torchaudio==2.3.1 --index-url https://download.pytorch.org/whl/cu121
```

Tải mô hình
```
cd tools
python download_models.py 
```

Sau khi tải xong mô hình, khởi chạy API
```
python -m tools.api_server --listen 0.0.0.0:6006 
```

Sau đó mở trình duyệt và truy cập trang danh sách instance của AutoDL
```
https://autodl.com/console/instance/list
```

Như hình dưới đây, nhấp vào nút `自定义服务` (Dịch vụ tùy chỉnh) của máy vừa tạo để bật dịch vụ chuyển tiếp cổng (port forwarding)
![Dịch vụ tùy chỉnh](images/fishspeech/autodl-01.png)

Sau khi thiết lập xong dịch vụ chuyển tiếp cổng, trên máy tính cục bộ của bạn hãy mở địa chỉ `http://localhost:6006/` để truy cập API của fish-speech
![Xem trước dịch vụ](images/fishspeech/autodl-02.png)


Nếu bạn triển khai đơn mô-đun, cấu hình cốt lõi như sau
```
selected_module:
  TTS: FishSpeech
TTS:
  FishSpeech:
    reference_audio: ["config/assets/wakeup_words.wav",]
    reference_text: ["哈啰啊，我是小智啦，声音好听的台湾女孩一枚，超开心认识你耶，最近在忙啥，别忘了给我来点有趣的料哦，我超爱听八卦的啦",]
    api_key: "123"
    api_url: "http://127.0.0.1:6006/v1/tts"
```

Sau đó khởi động lại dịch vụ
