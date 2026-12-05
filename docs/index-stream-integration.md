# Hướng dẫn sử dụng IndexStreamTTS

## Chuẩn bị môi trường
### 1. Clone dự án 
```bash 
git clone https://github.com/Ksuriuri/index-tts-vllm.git
```
Truy cập vào thư mục sau khi giải nén
```bash
cd index-tts-vllm
```
Chuyển sang phiên bản chỉ định (sử dụng phiên bản lịch sử VLLM-0.10.2)
```bash
git checkout 224e8d5e5c8f66801845c66b30fa765328fd0be3
```

### 2. Tạo và kích hoạt môi trường conda
```bash 
conda create -n index-tts-vllm python=3.12
conda activate index-tts-vllm
```

### 3. Cài đặt PyTorch, yêu cầu phiên bản 2.8.0 (phiên bản mới nhất)
#### Kiểm tra phiên bản tối đa được card đồ họa hỗ trợ và phiên bản thực tế đã cài đặt
```bash
nvidia-smi
nvcc --version
``` 
#### Phiên bản CUDA tối đa được driver hỗ trợ
```bash
CUDA Version: 12.8
```
#### Phiên bản trình biên dịch CUDA thực tế đã cài đặt
```bash
Cuda compilation tools, release 12.8, V12.8.89
```
#### Khi đó lệnh cài đặt tương ứng (PyTorch mặc định cung cấp cho phiên bản driver 12.8)
```bash
pip install torch torchvision
```
Yêu cầu phiên bản pytorch 2.8.0 (tương ứng với vllm 0.10.2), để biết hướng dẫn cài đặt cụ thể vui lòng tham khảo: [Trang chủ pytorch](https://pytorch.org/get-started/locally/)

### 4. Cài đặt các gói phụ thuộc
```bash 
pip install -r requirements.txt
```

### 5. Tải trọng số mô hình
### Phương án 1: Tải tệp trọng số chính thức rồi chuyển đổi
Đây là tệp trọng số chính thức, chỉ cần tải về một đường dẫn bất kỳ trên máy cục bộ, hỗ trợ trọng số của IndexTTS-1.5  
| HuggingFace                                                   | ModelScope                                                          |
|---------------------------------------------------------------|---------------------------------------------------------------------|
| [IndexTTS](https://huggingface.co/IndexTeam/Index-TTS)        | [IndexTTS](https://modelscope.cn/models/IndexTeam/Index-TTS)        |
| [IndexTTS-1.5](https://huggingface.co/IndexTeam/IndexTTS-1.5) | [IndexTTS-1.5](https://modelscope.cn/models/IndexTeam/IndexTTS-1.5) |

Dưới đây lấy phương pháp cài đặt từ ModelScope làm ví dụ  
#### Lưu ý: git cần được cài đặt và khởi tạo kích hoạt lfs (có thể bỏ qua nếu đã cài đặt)
```bash
sudo apt-get install git-lfs
git lfs install
```
Tạo thư mục mô hình và kéo mô hình về
```bash 
mkdir model_dir
cd model_dir
git clone https://www.modelscope.cn/IndexTeam/IndexTTS-1.5.git
```

#### Chuyển đổi trọng số mô hình
```bash 
bash convert_hf_format.sh /path/to/your/model_dir
```
Ví dụ: mô hình IndexTTS-1.5 bạn tải về được lưu trong thư mục model_dir, hãy thực thi lệnh sau
```bash
bash convert_hf_format.sh model_dir/IndexTTS-1.5
```
Thao tác này sẽ chuyển đổi trọng số mô hình chính thức sang phiên bản tương thích với thư viện transformers, lưu trong thư mục vllm nằm dưới đường dẫn trọng số mô hình, giúp thư viện vllm nạp trọng số mô hình thuận tiện về sau

### 6. Chỉnh sửa API để tương thích với dự án
Dữ liệu trả về của API không tương thích với dự án nên cần điều chỉnh lại để trả về trực tiếp dữ liệu âm thanh
```bash
vi api_server.py
```
```bash 
@app.post("/tts", responses={
    200: {"content": {"application/octet-stream": {}}},
    500: {"content": {"application/json": {}}}
})
async def tts_api(request: Request):
    try:
        data = await request.json()
        text = data["text"]
        character = data["character"]

        global tts
        sr, wav = await tts.infer_with_ref_audio_embed(character, text)

        return Response(content=wav.tobytes(), media_type="application/octet-stream")
        
    except Exception as ex:
        tb_str = ''.join(traceback.format_exception(type(ex), ex, ex.__traceback__))
        print(tb_str)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(tb_str)
            }
        )
```

### 7. Viết script khởi động sh (lưu ý cần chạy trong môi trường conda tương ứng)
```bash 
vi start_api.sh
```
### Dán nội dung dưới đây vào, nhấn `:` rồi nhập `wq` để lưu  
#### Vui lòng tự thay đổi đường dẫn `/home/system/index-tts-vllm/model_dir/IndexTTS-1.5` trong script thành đường dẫn thực tế
```bash
# Kích hoạt môi trường conda
conda activate index-tts-vllm 
echo "Kích hoạt môi trường conda của dự án"
sleep 2
# Tìm PID của tiến trình đang chiếm cổng 11996
PID_VLLM=$(sudo netstat -tulnp | grep 11996 | awk '{print $7}' | cut -d'/' -f1)

# Kiểm tra xem có tìm thấy PID hay không
if [ -z "$PID_VLLM" ]; then
  echo "Không tìm thấy tiến trình nào đang chiếm cổng 11996"
else
  echo "Tìm thấy tiến trình đang chiếm cổng 11996, PID là: $PID_VLLM"
  # Thử kill thông thường trước, đợi 2 giây
  kill $PID_VLLM
  sleep 2
  # Kiểm tra tiến trình còn chạy hay không
  if ps -p $PID_VLLM > /dev/null; then
    echo "Tiến trình vẫn đang chạy, buộc dừng..."
    kill -9 $PID_VLLM
  fi
  echo "Đã dừng tiến trình $PID_VLLM"
fi

# Tìm các tiến trình liên quan đến VLLM::EngineCore
GPU_PIDS=$(ps aux | grep -E "VLLM|EngineCore" | grep -v grep | awk '{print $2}')

# Kiểm tra xem có tìm thấy PID hay không
if [ -z "$GPU_PIDS" ]; then
  echo "Không tìm thấy tiến trình liên quan đến VLLM"
else
  echo "Tìm thấy tiến trình liên quan đến VLLM, PID là: $GPU_PIDS"
  # Thử kill thông thường trước, đợi 2 giây
  kill $GPU_PIDS
  sleep 2
  # Kiểm tra tiến trình còn chạy hay không
  if ps -p $GPU_PIDS > /dev/null; then
    echo "Tiến trình vẫn đang chạy, buộc dừng..."
    kill -9 $GPU_PIDS
  fi
  echo "Đã dừng tiến trình $GPU_PIDS"
fi

# Tạo thư mục tmp (nếu chưa tồn tại)
mkdir -p tmp

# Chạy ngầm api_server.py, chuyển hướng log vào tmp/server.log
nohup python api_server.py --model_dir /home/system/index-tts-vllm/model_dir/IndexTTS-1.5 --port 11996 > tmp/server.log 2>&1 &
echo "api_server.py đã chạy ngầm, vui lòng xem log tại tmp/server.log"
```
Cấp quyền thực thi cho script và chạy script
```bash 
chmod +x start_api.sh
./start_api.sh
```
Log sẽ được xuất ra tệp tmp/server.log, bạn có thể kiểm tra tình trạng log bằng lệnh sau
```bash
tail -f tmp/server.log
```
Nếu bộ nhớ card đồ họa đủ lớn, có thể thêm tham số khởi động ----gpu_memory_utilization vào script để điều chỉnh tỷ lệ chiếm dụng VRAM, giá trị mặc định là 0.25

## Cấu hình âm sắc
index-tts-vllm hỗ trợ đăng ký âm sắc tùy chỉnh thông qua tệp cấu hình, hỗ trợ cấu hình đơn âm sắc và âm sắc kết hợp.  
Cấu hình âm sắc tùy chỉnh trong tệp assets/speaker.json nằm ở thư mục gốc của dự án
### Hướng dẫn định dạng cấu hình
```bash
{
    "Tên người nói 1": [
        "Đường dẫn tệp âm thanh 1.wav",
        "Đường dẫn tệp âm thanh 2.wav"
    ],
    "Tên người nói 2": [
        "Đường dẫn tệp âm thanh 3.wav"
    ]
}
```
### Lưu ý (Sau khi cấu hình nhân vật, cần khởi động lại dịch vụ để đăng ký âm sắc)
Sau khi thêm, cần thêm người nói tương ứng trong Bảng điều khiển thông minh (đối với đơn mô-đun thì thay đổi `voice` tương ứng)
