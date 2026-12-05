# Hướng dẫn tích hợp thành phần bộ nhớ PowerMem

## Giới thiệu

[PowerMem](https://www.powermem.ai/) là thành phần bộ nhớ cho Agent được OceanBase phát hành mã nguồn mở, thực hiện tóm tắt ký ức và truy xuất thông minh thông qua LLM cục bộ, cung cấp khả năng quản lý bộ nhớ hiệu quả cao cho các tác nhân AI (AI Agent).

Thông tin chi phí: Bản thân PowerMem là mã nguồn mở miễn phí, chi phí thực tế phụ thuộc vào LLM và cơ sở dữ liệu bạn lựa chọn:
- Sử dụng SQLite + LLM miễn phí (như Zhipu `glm-4-flash`) = **Hoàn toàn miễn phí**
- Sử dụng LLM đám mây hoặc cơ sở dữ liệu đám mây = Tính phí theo dịch vụ tương ứng

> 💡 **Mẹo tối ưu hiệu năng**: PowerMem kết hợp với OceanBase sẽ khai thác tối đa hiệu năng; SQLite chỉ được khuyến nghị sử dụng trong trường hợp tài nguyên hạn chế.

- **GitHub**: https://github.com/oceanbase/powermem
- **Trang chủ chính thức**: https://www.powermem.ai/
- **Ví dụ sử dụng**: https://github.com/oceanbase/powermem/tree/main/examples

## Tính năng nổi bật

- **Tóm tắt cục bộ**: Thực hiện tóm tắt và trích xuất ký ức tại máy cục bộ thông qua LLM
- **Hồ sơ người dùng**: Tự động trích xuất thông tin người dùng (tên, nghề nghiệp, sở thích, v.v.) thông qua `UserMemory`, liên tục cập nhật hồ sơ người dùng
- **Quên thông minh**: Dựa trên đường cong quên Ebbinghaus, tự động "quên" các thông tin nhiễu đã lỗi thời
- **Đa dạng backend lưu trữ**: Hỗ trợ OceanBase (khuyến nghị, hiệu năng tốt nhất), SeekDB (khuyến nghị, lưu trữ hợp nhất cho ứng dụng AI), PostgreSQL, SQLite (nhẹ, phương án dự phòng)
- **Hỗ trợ nhiều LLM**: Qwen (Tongyi Qianwen), Zhipu (`glm-4-flash` miễn phí), OpenAI, v.v.
- **Truy xuất thông minh**: Khả năng truy xuất ngữ nghĩa dựa trên tìm kiếm vector
- **Triển khai riêng tư**: Hỗ trợ hoàn toàn việc triển khai riêng tư (private deployment) tại chỗ
- **Thao tác bất đồng bộ**: Quản lý bộ nhớ bất đồng bộ hiệu suất cao

## Cài đặt

PowerMem đã được thêm vào danh sách phụ thuộc của dự án. Nếu cần cài đặt thủ công:

```bash
pip install powermem
```

## Hướng dẫn cấu hình

### Cấu hình cơ bản

Cấu hình PowerMem trong `config.yaml`:

```yaml
selected_module:
  Memory: powermem

Memory:
  powermem:
    type: powermem
    # Có bật tính năng hồ sơ người dùng hay không
    # Hỗ trợ hồ sơ người dùng: oceanbase, seekdb, sqlite (powermem 0.3.0+)
    enable_user_profile: true
    
    # ========== Cấu hình LLM ==========
    llm:
      provider: openai  # Tùy chọn: qwen, openai, zhipu, v.v.
      config:
        api_key: API key LLM của bạn
        model: qwen-plus
        # openai_base_url: https://api.openai.com/v1  # Tùy chọn, địa chỉ dịch vụ tùy chỉnh
    
    # ========== Cấu hình Embedding ==========
    embedder:
      provider: openai  # Tùy chọn: qwen, openai, v.v.
      config:
        api_key: API key mô hình embedding của bạn
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
        # embedding_dims: 1024  # Số chiều vector, cần cấu hình nếu khác 1536
    
    # ========== Cấu hình Database ==========
    vector_store:
      provider: sqlite  # Tùy chọn: oceanbase (khuyến nghị), seekdb (khuyến nghị), postgres, sqlite (nhẹ)
      config: {}  # SQLite không cần cấu hình thêm
```

### Chi tiết tham số cấu hình

#### Cấu hình LLM

| Tham số | Mô tả | Giá trị tùy chọn |
|------|------|--------|
| `llm.provider` | Nhà cung cấp LLM | `qwen`, `openai`, `zhipu`, v.v. |
| `llm.config.api_key` | Khóa API | - |
| `llm.config.model` | Tên mô hình | Chọn theo nhà cung cấp |
| `llm.config.openai_base_url` | Địa chỉ dịch vụ tùy chỉnh (tùy chọn) | - |

#### Cấu hình Embedding

| Tham số | Mô tả | Giá trị tùy chọn |
|------|------|--------|
| `embedder.provider` | Nhà cung cấp mô hình embedding | `qwen`, `openai`, v.v. |
| `embedder.config.api_key` | Khóa API | - |
| `embedder.config.model` | Tên mô hình | Chọn theo nhà cung cấp |
| `embedder.config.openai_base_url` | Địa chỉ dịch vụ tùy chỉnh (tùy chọn) | - |

#### Cấu hình Database

| Tham số | Mô tả | Giá trị tùy chọn |
|------|------|--------|
| `vector_store.provider` | Loại backend lưu trữ | `oceanbase` (khuyến nghị), `seekdb` (khuyến nghị), `postgres`, `sqlite` (nhẹ) |
| `vector_store.config` | Cấu hình kết nối cơ sở dữ liệu | Thiết lập theo `provider` |

### Giải thích chế độ bộ nhớ

PowerMem hỗ trợ hai chế độ bộ nhớ:

| Chế độ | Cấu hình | Tính năng | Yêu cầu lưu trữ |
|------|------|------|----------|
| **Bộ nhớ thông thường** | `enable_user_profile: false` | Lưu trữ và truy xuất ký ức hội thoại | Hỗ trợ tất cả cơ sở dữ liệu |
| **Hồ sơ người dùng** | `enable_user_profile: true` | Bộ nhớ + Tự động trích xuất hồ sơ người dùng | oceanbase, seekdb, sqlite |

> 📌 **Lưu ý phiên bản**: Từ phiên bản PowerMem 0.3.0+, tính năng hồ sơ người dùng hỗ trợ ba backend lưu trữ là OceanBase, SeekDB và SQLite.

### Sử dụng Qwen / Tongyi Qianwen (Khuyến nghị)

1. Truy cập [Nền tảng Alibaba Cloud Bailian](https://bailian.console.aliyun.com/) để đăng ký tài khoản
2. Lấy khóa API tại trang [Quản lý API Key](https://bailian.console.aliyun.com/?apiKey=1#/api-key)
3. Cấu hình như sau:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: qwen
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: qwen-plus
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    vector_store:
      provider: sqlite
      config: {}
```

### Sử dụng LLM miễn phí của Zhipu (Phương án miễn phí hoàn toàn)

Zhipu cung cấp mô hình `glm-4-flash` miễn phí, kết hợp với SQLite có thể sử dụng hoàn toàn miễn phí:

1. Truy cập [Nền tảng mở Zhipu AI](https://bigmodel.cn/) để đăng ký tài khoản
2. Lấy khóa API tại trang [API Keys](https://bigmodel.cn/usercenter/proj-mgmt/apikeys)
3. Cấu hình như sau:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: openai  # Sử dụng chế độ tương thích openai
      config:
        api_key: xxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxx
        model: glm-4-flash
        openai_base_url: https://open.bigmodel.cn/api/paas/v4/
    embedder:
      provider: openai
      config:
        api_key: xxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxx
        model: embedding-3
        openai_base_url: https://open.bigmodel.cn/api/paas/v4/
    vector_store:
      provider: sqlite
      config: {}
```

### Sử dụng OpenAI

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: gpt-4o-mini
        openai_base_url: https://api.openai.com/v1
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-3-small
        openai_base_url: https://api.openai.com/v1
    vector_store:
      provider: sqlite
      config: {}
```

### Sử dụng OceanBase (Phương án hiệu năng tốt nhất)

OceanBase là đối tác tối ưu nhất của PowerMem, giúp khai thác tối đa hiệu năng:

1. Triển khai cơ sở dữ liệu OceanBase (hỗ trợ triển khai mã nguồn mở cục bộ hoặc dùng dịch vụ đám mây)
   - Triển khai mã nguồn mở: https://github.com/oceanbase/oceanbase
   - Dịch vụ đám mây: https://www.oceanbase.com/
2. Cấu hình như sau:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: qwen
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: qwen-plus
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    vector_store:
      provider: oceanbase
      config:
        host: 127.0.0.1
        port: 2881
        user: root@test
        password: your_password
        db_name: powermem
        collection_name: memories  # Giá trị mặc định
        embedding_model_dims: 1536  # Số chiều vector embedding, tham số bắt buộc
```

## Cô lập bộ nhớ theo thiết bị

PowerMem tự động sử dụng ID thiết bị (`device_id`) làm `user_id` để cô lập bộ nhớ. Điều này có nghĩa là:

- Mỗi thiết bị có không gian bộ nhớ riêng biệt
- Bộ nhớ giữa các thiết bị khác nhau được cô lập hoàn toàn
- Nhiều cuộc hội thoại trên cùng một thiết bị có thể chia sẻ ngữ cảnh bộ nhớ

## Hồ sơ người dùng (UserMemory)

PowerMem cung cấp lớp `UserMemory`, có thể tự động trích xuất thông tin hồ sơ người dùng từ các cuộc hội thoại.

> 📌 **Lưu ý phiên bản**: Từ phiên bản PowerMem 0.3.0+, tính năng hồ sơ người dùng hỗ trợ ba backend lưu trữ là OceanBase, SeekDB và SQLite.

### Bật hồ sơ người dùng

Chỉ cần thiết lập `enable_user_profile: true` trong cấu hình để bật:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true  # Bật hồ sơ người dùng
    llm:
      provider: qwen
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: qwen-plus
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    vector_store:
      provider: sqlite  # Hỗ trợ hồ sơ người dùng: oceanbase, seekdb, sqlite
      config: {}
```

### Khả năng của hồ sơ người dùng

| Khả năng | Mô tả |
|------|------|
| **Trích xuất thông tin** | Tự động trích xuất tên, tuổi, nghề nghiệp, sở thích, v.v. từ hội thoại |
| **Cập nhật liên tục** | Không ngừng hoàn thiện hồ sơ người dùng theo tiến trình hội thoại |
| **Truy xuất hồ sơ** | Kết hợp hồ sơ người dùng với tìm kiếm ký ức để nâng cao độ liên quan của kết quả truy xuất |
| **Quên thông minh** | Dựa trên đường cong quên Ebbinghaus, làm mờ dần thông tin lỗi thời |

### Nguyên lý hoạt động

Sau khi bật hồ sơ người dùng, khi truy vấn bộ nhớ, Xiaozhi sẽ tự động trả về:
1. **Hồ sơ người dùng**: Thông tin cơ bản, sở thích, thói quen của người dùng, v.v.
2. **Ký ức liên quan**: Các ký ức lịch sử có liên quan đến cuộc hội thoại hiện tại

> ✅ **Lưu ý phiên bản**: Từ phiên bản PowerMem 0.3.0+, tính năng hồ sơ người dùng hỗ trợ ba backend lưu trữ là OceanBase, SeekDB và SQLite.

## So sánh với các thành phần bộ nhớ khác

| Tính năng | PowerMem | mem0ai | mem_local_short |
|------|----------|--------|-----------------|
| Cách thức hoạt động | Tóm tắt cục bộ | API đám mây | Tóm tắt cục bộ |
| Vị trí lưu trữ | DB cục bộ/đám mây | Đám mây | Tệp YAML cục bộ |
| Chi phí | Tùy thuộc LLM và DB | Miễn phí 1000 lượt/tháng | Hoàn toàn miễn phí |
| Truy xuất thông minh | ✅ Tìm kiếm vector | ✅ Tìm kiếm vector | ❌ Trả về toàn bộ |
| Hồ sơ người dùng | ✅ UserMemory | ❌ | ❌ |
| Quên thông minh | ✅ Đường cong quên | ❌ | ❌ |
| Triển khai riêng tư | ✅ Hỗ trợ | ❌ Chỉ đám mây | ✅ Hỗ trợ |
| Hỗ trợ cơ sở dữ liệu | OceanBase (Khuyến nghị)/SeekDB/PostgreSQL/SQLite | - | Tệp YAML |

## Câu hỏi thường gặp

### 1. Lỗi khóa API

Nếu xuất hiện lỗi `API key is required`, vui lòng kiểm tra:
- `llm_api_key` và `embedding_api_key` đã được điền chính xác chưa
- Khóa API còn hiệu lực hay không

### 2. Mô hình không tồn tại

Nếu xuất hiện lỗi mô hình không tồn tại, vui lòng xác nhận:
- Tên `llm_model` và `embedding_model` đã chính xác chưa
- Dịch vụ mô hình tương ứng đã được kích hoạt chưa

### 3. Hết thời gian kết nối (Timeout)

Nếu xảy ra lỗi hết thời gian kết nối, có thể thử:
- Kiểm tra kết nối mạng
- Nếu sử dụng proxy, hãy cấu hình `llm_base_url` và `embedding_base_url`

## Kiểm thử xác minh

Có thể kiểm tra xem PowerMem có hoạt động bình thường trong môi trường ảo hay không:

```bash
# Kích hoạt môi trường ảo
source .venv/bin/activate

# Kiểm thử import PowerMem
python -c "from powermem import AsyncMemory; print('PowerMem 导入成功')"

# Kiểm thử import UserMemory (tính năng hồ sơ người dùng)
python -c "from powermem import UserMemory; print('UserMemory 导入成功')"
```

## Tài nguyên khác

- [Tài liệu chính thức PowerMem](https://www.powermem.ai/)
- [Kho lưu trữ GitHub PowerMem](https://github.com/oceanbase/powermem)
- [Ví dụ sử dụng PowerMem](https://github.com/oceanbase/powermem/tree/main/examples)
- [Trang chủ OceanBase](https://www.oceanbase.com/)
- [GitHub OceanBase](https://github.com/oceanbase/oceanbase)
- [GitHub SeekDB](https://github.com/oceanbase/seekdb) (Cơ sở dữ liệu tìm kiếm AI nguyên bản)
- [Nền tảng Alibaba Cloud Bailian](https://bailian.console.aliyun.com/)
