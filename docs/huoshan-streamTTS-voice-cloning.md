# Hướng dẫn cấu hình tổng hợp giọng nói song luồng Volcano + nhân bản giọng nói trên Bảng điều khiển thông minh

Hướng dẫn này gồm 4 giai đoạn: Giai đoạn chuẩn bị, Giai đoạn cấu hình, Giai đoạn nhân bản và Giai đoạn sử dụng, chủ yếu giới thiệu quy trình cấu hình tổng hợp giọng nói song luồng Volcano + nhân bản giọng nói thông qua Bảng điều khiển thông minh.

## Giai đoạn 1: Chuẩn bị
Quản trị viên cấp cao cần kích hoạt trước dịch vụ Volcano Engine để lấy `App Id` và `Access Token`. Mặc định Volcano Engine sẽ tặng kèm một tài nguyên âm sắc. Tài nguyên âm sắc này cần được sao chép vào dự án.

Nếu bạn muốn nhân bản nhiều âm sắc, cần mua và kích hoạt thêm nhiều tài nguyên âm sắc. Chỉ cần sao chép ID giọng nói (`S_xxxxx`) của từng tài nguyên âm sắc vào dự án này, sau đó phân bổ cho các tài khoản trong hệ thống sử dụng. Dưới đây là các bước chi tiết:

### 1. Kích hoạt dịch vụ Volcano Engine
Truy cập https://console.volcengine.com/speech/app , tạo ứng dụng trong mục quản lý ứng dụng, tích chọn mô hình lớn tổng hợp giọng nói và mô hình lớn sao chép giọng nói.

### 2. Lấy ID tài nguyên âm sắc
Truy cập https://console.volcengine.com/speech/service/9999 để sao chép 3 thông tin gồm: `App Id`, `Access Token` và ID giọng nói (`S_xxxxx`). Như hình minh họa:

![Lấy tài nguyên âm sắc](images/image-clone-integration-01.png)

## Giai đoạn 2: Cấu hình dịch vụ Volcano Engine

### 1. Điền cấu hình Volcano Engine

Đăng nhập Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao, nhấp vào 【模型配置】 (Cấu hình mô hình) ở phía trên, sau đó nhấp vào 【语音合成】 (Tổng hợp giọng nói) ở bên trái trang cấu hình mô hình, tìm kiếm "火山双流式语音合成" (Tổng hợp giọng nói song luồng Volcano), nhấp Chỉnh sửa, điền `App Id` của Volcano Engine vào trường 【应用ID】 (ID ứng dụng) và điền `Access Token` vào trường 【访问令牌】 (Token truy cập). Sau đó lưu lại.

### 2. Phân bổ ID tài nguyên âm sắc cho tài khoản hệ thống

Đăng nhập Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao, nhấp vào `参数字典` (Từ điển tham số) ở phía trên, trong menu thả xuống nhấp vào trang `系统功能配置` (Cấu hình tính năng hệ thống). Trên trang này, tích chọn `音色克隆` (Nhân bản giọng nói) và nhấp Lưu cấu hình. Sau đó bạn sẽ thấy nút `音色克隆` trên menu phía trên.

Đăng nhập Bảng điều khiển thông minh bằng tài khoản quản trị viên cấp cao, nhấp vào 【音色克隆】 (Nhân bản giọng nói), 【音色资源】 (Tài nguyên âm sắc) ở phía trên.

Nhấp nút Thêm mới, tại mục 【平台名称】 (Tên nền tảng) chọn "火山双流式语音合成";

Tại mục 【音色资源ID】 (ID tài nguyên âm sắc), điền ID tài nguyên giọng nói Volcano Engine của bạn (`S_xxxxx`), điền xong nhấn Enter;

Tại mục 【归属账号】 (Tài khoản sở hữu), chọn tài khoản hệ thống bạn muốn phân bổ (bạn có thể phân bổ cho chính mình). Sau đó nhấp Lưu.

## Giai đoạn 3: Nhân bản giọng nói

Nếu sau khi đăng nhập, bạn nhấp vào 【音色克隆】 》 【音色克隆】 ở phía trên mà hiển thị 【您的账号暂无音色资源请联系管理员分配音色资源】 (Tài khoản của bạn hiện chưa có tài nguyên âm sắc, vui lòng liên hệ quản trị viên để được phân bổ tài nguyên âm sắc), điều đó có nghĩa là ở Giai đoạn 2 bạn chưa phân bổ ID tài nguyên âm sắc cho tài khoản này. Hãy quay lại Giai đoạn 2 để phân bổ tài nguyên âm sắc cho tài khoản tương ứng.

Nếu sau khi đăng nhập, bạn nhấp vào 【音色克隆】 》 【音色克隆】 ở phía trên và thấy được danh sách âm sắc tương ứng, hãy tiếp tục.

Trong danh sách sẽ hiển thị các âm sắc tương ứng. Chọn một tài nguyên âm sắc và nhấp vào nút 【上传音频】 (Tải lên âm thanh). Sau khi tải lên, bạn có thể nghe thử âm thanh hoặc cắt một đoạn âm thanh nhất định. Sau khi xác nhận, nhấp vào nút 【上传音频】.
![Tải lên âm thanh](images/image-clone-integration-02.png)

Sau khi tải âm thanh lên, âm sắc tương ứng trong danh sách sẽ chuyển sang trạng thái "待复刻" (Chờ sao chép). Nhấp vào nút 【立即复刻】 (Sao chép ngay). Chờ 1~2 giây để hệ thống trả về kết quả.

Nếu sao chép thất bại, hãy di chuột vào biểu tượng "Thông tin lỗi" (错误信息) để xem nguyên nhân thất bại.

Nếu sao chép thành công, âm sắc tương ứng trong danh sách sẽ chuyển sang trạng thái "训练成功" (Huấn luyện thành công). Lúc này bạn có thể nhấp vào nút chỉnh sửa ở cột 【声音名称】 (Tên giọng nói) để đổi tên tài nguyên âm sắc, giúp thuận tiện cho việc lựa chọn và sử dụng về sau.

## Giai đoạn 4: Sử dụng

Nhấp vào 【智能体管理】 (Quản lý Agent) ở phía trên, chọn một Agent bất kỳ và nhấp vào nút 【配置角色】 (Cấu hình vai trò).

Ở mục Tổng hợp giọng nói (TTS), chọn "火山双流式语音合成". Trong danh sách, tìm tài nguyên âm sắc có tên chứa "克隆音色" (Giọng nhân bản) như trong hình, chọn nó rồi nhấp Lưu.
![Chọn âm sắc](images/image-clone-integration-03.png)

Tiếp theo, bạn có thể đánh thức XiaoZhi và trò chuyện cùng thiết bị.
