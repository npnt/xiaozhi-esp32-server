# Hướng dẫn khởi chạy Digital Human (digital-human)

## Tổng quan

Trang kiểm thử tích hợp tính năng đánh thức bằng giọng nói độ chính xác cao dựa trên **Sherpa-ONNX**, hỗ trợ tùy chỉnh từ đánh thức và phát hiện theo thời gian thực. Sử dụng mô hình phát hiện từ khóa (KWS) gọn nhẹ, mang lại tốc độ phản hồi ở mức mili-giây.

## Mô hình từ đánh thức

### Tải xuống mô hình (Bắt buộc)

**Lưu ý quan trọng**: Dự án không bao gồm sẵn các tệp mô hình, cần tải xuống và cấu hình trước.

### Địa chỉ tải mô hình chính thức

- **Danh sách mô hình chính thức**: <https://csukuangfj.github.io/sherpa/onnx/kws/pretrained_models/index.html>
- **Mô hình khuyến nghị**: `sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01`

### Các bước tải xuống và cấu hình

#### 1. Tải gói mô hình

```bash
# Cách 1: Tải trực tiếp (Khuyến nghị)
cd main/digital-human/wakeword_runtime/
wget https://github.com/k2-fsa/sherpa-onnx/releases/download/kws-models/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01.tar.bz2

# Giải nén
tar xvf sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01.tar.bz2

# Cách 2: Sử dụng ModelScope
pip install modelscope
python -c "
from modelscope import snapshot_download
snapshot_download('pkufool/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01', cache_dir='./models')
"
```

#### 2. Cấu hình tệp mô hình

Sau khi tải xuống, gói mô hình bao gồm các tệp sau:

```
sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01/
├── encoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx    # Ưu tiên tốc độ
├── encoder-epoch-12-avg-2-chunk-16-left-64.onnx
├── encoder-epoch-99-avg-1-chunk-16-left-64.int8.onnx    # Ưu tiên tốc độ
├── encoder-epoch-99-avg-1-chunk-16-left-64.onnx         # Ưu tiên độ chính xác
├── decoder-epoch-12-avg-2-chunk-16-left-64.onnx
├── decoder-epoch-99-avg-1-chunk-16-left-64.onnx         # Ưu tiên độ chính xác
├── joiner-epoch-12-avg-2-chunk-16-left-64.int8.onnx     # Ưu tiên tốc độ
├── joiner-epoch-12-avg-2-chunk-16-left-64.onnx
├── joiner-epoch-99-avg-1-chunk-16-left-64.int8.onnx     # Ưu tiên tốc độ
├── joiner-epoch-99-avg-1-chunk-16-left-64.onnx          # Ưu tiên độ chính xác
├── tokens.txt                    # Bảng ánh xạ Token (Bắt buộc)
├── keywords_raw.txt              # Có thể đi kèm trong gói mô hình (Tùy chọn, runtime không phụ thuộc)
├── keywords.txt                  # Có sẵn
├── test_wavs/                    # Âm thanh kiểm thử (Tùy chọn)
├── configuration.json            # Siêu dữ liệu mô hình (Tùy chọn)
└── README.md                     # Tài liệu hướng dẫn (Tùy chọn)
```

#### 3. Chọn phương án cấu hình

**Phương án 1: Ưu tiên độ chính xác (Khuyến nghị)**

```bash
cd sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01

# Tạo thư mục mô hình
mkdir -p ../models

# Sao chép bộ 3 tệp epoch-99 fp32 ưu tiên độ chính xác
cp encoder-epoch-99-avg-1-chunk-16-left-64.onnx ../models/encoder.onnx
cp decoder-epoch-99-avg-1-chunk-16-left-64.onnx ../models/decoder.onnx
cp joiner-epoch-99-avg-1-chunk-16-left-64.onnx ../models/joiner.onnx

# Sao chép tệp đi kèm
cp tokens.txt ../models/tokens.txt
# keywords_raw.txt nếu có đi kèm trong gói mô hình thì có thể giữ lại; runtime không phụ thuộc vào tệp này
```

**Phương án 2: Ưu tiên tốc độ**

```bash
cd sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01

# Tạo thư mục mô hình
mkdir -p ../models

# Sao chép bộ 3 tệp epoch-99 int8 ưu tiên tốc độ
cp encoder-epoch-99-avg-1-chunk-16-left-64.int8.onnx ../models/encoder.onnx
cp decoder-epoch-99-avg-1-chunk-16-left-64.onnx ../models/decoder.onnx
cp joiner-epoch-99-avg-1-chunk-16-left-64.int8.onnx ../models/joiner.onnx

# Sao chép tệp đi kèm
cp tokens.txt ../models/tokens.txt
```

**Lưu ý**:

- **Không trộn lẫn fp32 và int8**: Cả ba tệp mô hình phải duy trì cùng một độ chính xác nhất quán
- **Ưu tiên chọn epoch-99**: Được huấn luyện đầy đủ hơn epoch-12, cho độ chính xác cao hơn
- **Các tệp bắt buộc**: `encoder.onnx` + `decoder.onnx` + `joiner.onnx` + `tokens.txt` + `keywords.txt`

### Cấu trúc tệp mô hình cuối cùng

Sau khi cấu hình hoàn tất, các tệp mô hình phải được đặt trong thư mục `wakeword_runtime/models/`, đường dẫn đầy đủ là `main/digital-human/wakeword_runtime/models/`:

```
wakeword_runtime/models/
├── encoder.onnx      # Mô hình encoder (sau khi đổi tên)
├── decoder.onnx      # Mô hình decoder (sau khi đổi tên)
├── joiner.onnx       # Mô hình joiner (sau khi đổi tên)
├── tokens.txt        # Bảng ánh xạ Token Pinyin (phiên bản 228 dòng)
├── keywords.txt      # Tệp cấu hình từ khóa (tự động tạo khi khởi chạy lần đầu)
└── keywords_raw.txt  # Tùy chọn, runtime không phụ thuộc
```

## Cách khởi chạy

Chạy lệnh sau tại thư mục `main/digital-human`:

```bash
pip install -r wakeword_runtime/requirements.txt
python start.py
```

Địa chỉ mặc định sau khi khởi chạy:

- Địa chỉ trang web: `http://127.0.0.1:8006/index.html`
- Địa chỉ cầu nối sự kiện: `ws://127.0.0.1:8006/wakeword-ws`
- Kiểm tra trạng thái: `http://127.0.0.1:8006/health`

Cách dừng:

- Nhấn `Ctrl+C` trên terminal đang chạy
- Thao tác này sẽ đồng thời dừng dịch vụ trang tĩnh, cầu nối sự kiện và tiến trình phát hiện từ đánh thức

## Giải thích tệp cấu hình

Tệp cấu hình nằm tại [main/digital-human/wakeword_runtime/config.json](../main/digital-human/wakeword_runtime/config.json).

Các mục cấu hình chính hiện tại:

```json
{
  "wakeword": {
    "enabled": true
  },
  "model_dir": "models",
  "audio": {
    "input_device": null,
    "sample_rate": 16000,
    "channels": 1
  },
  "detector": {
    "num_threads": 4,
    "provider": "cpu",
    "max_active_paths": 2,
    "keywords_score": 1.8,
    "keywords_threshold": 0.1,
    "num_trailing_blanks": 1,
    "cooldown_seconds": 1.5
  },
  "logging": {
    "level": "INFO",
    "dir": "logs",
    "file": "wakeword-runtime.log"
  }
}
```

Ý nghĩa các trường:

| Tham số | Mô tả |
| --- | --- |
| `wakeword.enabled` | Có bật phát hiện từ đánh thức cục bộ hay không |
| `model_dir` | Thư mục chứa mô hình và bảng từ vựng |
| `audio.input_device` | Thiết bị đầu vào micro, mặc định sử dụng thiết bị mặc định của hệ thống |
| `audio.sample_rate` | Tần số lấy mẫu, mặc định `16000` |
| `audio.channels` | Số kênh âm thanh, mặc định `1` |
| `detector.num_threads` | Số luồng của bộ phát hiện |
| `detector.provider` | Provider suy luận, hiện tại thường là `cpu` |
| `detector.max_active_paths` | Số đường tìm kiếm |
| `detector.keywords_score` | Điểm tăng cường từ khóa |
| `detector.keywords_threshold` | Ngưỡng phát hiện |
| `detector.num_trailing_blanks` | Số khoảng trống theo sau |
| `detector.cooldown_seconds` | Thời gian chờ giữa các lần kích hoạt liên tiếp |
| `logging.level` | Mức độ ghi log |
| `logging.dir` | Thư mục lưu log |
| `logging.file` | Tên tệp log |

## Quy trình sử dụng khuyến nghị

### Lần đầu sử dụng

1. Chuẩn bị các tệp mô hình và `tokens.txt` trong thư mục `models/`
2. Xác nhận tệp `models/keywords.txt` tồn tại
3. Chạy `python start.py` trong thư mục `digital-human`
4. Mở trình duyệt truy cập `http://127.0.0.1:8006/index.html`
5. Vào trang cài đặt để kiểm tra cấu hình "Từ đánh thức"

### Thay đổi từ đánh thức

1. Mở phần cài đặt trên trang Digital Human
2. Chuyển sang tab "Từ đánh thức"
3. Sửa đổi trạng thái kích hoạt hoặc danh sách từ đánh thức
4. Nhấn "Áp dụng từ đánh thức"
5. Quyết định có khởi động lại ngay hay không dựa theo thông báo gợi ý

### Tắt từ đánh thức

1. Chuyển "Bật từ đánh thức cục bộ" sang tắt (vô hiệu hóa)
2. Nhấn "Áp dụng từ đánh thức"
3. Khuyến nghị khởi động lại một lần ngay sau đó

Sau khi tắt:

- Trang web và cầu nối sự kiện vẫn hoạt động bình thường
- Tiến trình phát hiện từ đánh thức sẽ không tiếp tục chạy
