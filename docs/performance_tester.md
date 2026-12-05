# Hướng dẫn sử dụng công cụ kiểm thử hiệu năng cho Nhận dạng giọng nói (ASR), Mô hình ngôn ngữ lớn (LLM), Tổng hợp giọng nói phi luồng, Tổng hợp giọng nói luồng (TTS) và Mô hình thị giác (VLLM)

1. Tạo thư mục `data` trong thư mục `main/xiaozhi-server`
2. Tạo tệp `.config.yaml` trong thư mục `data`
3. Trong `.data/config.yaml`, điền các tham số cấu hình cho nhận dạng giọng nói, mô hình ngôn ngữ lớn, tổng hợp giọng nói luồng và mô hình thị giác của bạn
Ví dụ:
```
LLM:
  ChatGLMLLM:
    # Định nghĩa loại API của LLM
    type: openai
    # glm-4-flash là miễn phí, nhưng vẫn cần đăng ký và điền api_key
    # Có thể tìm api key của bạn tại đây https://bigmodel.cn/usercenter/proj-mgmt/apikeys
    model_name: glm-4-flash
    url: https://open.bigmodel.cn/api/paas/v4/
    api_key: API key web chat-glm của bạn

TTS:

VLLM:

ASR:
```
4. Chạy `performance_tester.py` trong thư mục `main/xiaozhi-server`: 
```
python performance_tester.py
```
