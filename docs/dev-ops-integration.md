# Phương pháp nâng cấp tự động khi triển khai mã nguồn toàn bộ module

Hướng dẫn này nhằm giúp những người yêu thích việc triển khai mã nguồn toàn bộ module có thể sử dụng các câu lệnh tự động để tự động kéo mã nguồn mới, tự động biên dịch và tự động khởi chạy các cổng dịch vụ, qua đó đạt được hiệu suất nâng cấp hệ thống cao nhất.

Nền tảng kiểm thử của dự án này tại `https://2662r3426b.vicp.fun` đã sử dụng phương pháp này ngay từ khi mở cửa đến nay và đạt hiệu quả rất tốt.

Bạn có thể tham khảo thêm video hướng dẫn do Bilibili creator `毕乐labs` đăng tải: [Hướng dẫn chi tiết từ A-Z tự động cập nhật xiaozhi-server mã nguồn mở và cấu hình điểm truy cập MCP phiên bản mới nhất](https://www.bilibili.com/video/BV15H37zHE7Q)

# Điều kiện tiên quyết
- Máy tính/máy chủ của bạn sử dụng hệ điều hành Linux
- Bạn đã chạy thông suốt toàn bộ quy trình trước đó
- Bạn thích theo sát các tính năng mới nhất nhưng thấy việc triển khai thủ công mỗi lần hơi phiền phức, mong muốn có một phương pháp cập nhật tự động

Điều kiện thứ hai bắt buộc phải đáp ứng, vì một số tệp được đề cập trong hướng dẫn này như môi trường JDK, Node.js, Conda, v.v. đòi hỏi bạn phải từng chạy thông suốt toàn bộ quy trình mới có sẵn; nếu bạn chưa từng chạy thông suốt, khi tôi nhắc đến một tệp nào đó, bạn có thể sẽ không hiểu ý nghĩa của nó.

# Kết quả của hướng dẫn
- Giải quyết vấn đề không thể kéo mã nguồn dự án mới nhất trong mạng nội địa Trung Quốc
- Tự động kéo mã nguồn và biên dịch các tệp frontend
- Tự động kéo mã nguồn, biên dịch các tệp Java, tự động dừng tiến trình trên cổng 8002 và tự động khởi chạy lại cổng 8002
- Tự động kéo mã nguồn Python, tự động dừng tiến trình trên cổng 8000 và tự động khởi chạy lại cổng 8000

# Bước 1: Chọn thư mục dự án của bạn

Ví dụ, tôi quy hoạch thư mục dự án của mình như sau — đây là một thư mục trống mới tạo; nếu bạn không muốn gặp lỗi, có thể làm giống hệt như tôi
```
/home/system/xiaozhi
```

# Bước 2: Clone dự án này
Lúc này, trước tiên cần thực thi câu lệnh đầu tiên để kéo mã nguồn; câu lệnh này phù hợp cho máy chủ và máy tính trong mạng nội địa Trung Quốc mà không cần vượt tường lửa

```
cd /home/system/xiaozhi
git clone https://ghproxy.net/https://github.com/xinnan-tech/xiaozhi-esp32-server.git
```

Sau khi thực thi xong, trong thư mục dự án của bạn sẽ có thêm một thư mục `xiaozhi-esp32-server` — đây chính là mã nguồn của dự án

# Bước 3: Sao chép các tệp nền tảng

Nếu trước đó bạn đã chạy thông suốt toàn bộ quy trình, hẳn bạn sẽ không còn xa lạ với tệp mô hình FunASR `xiaozhi-server/models/SenseVoiceSmall/model.pt` và tệp cấu hình riêng tư của bạn `xiaozhi-server/data/.config.yaml`.

Lúc này bạn cần sao chép tệp `model.pt` sang thư mục mới, bạn có thể làm như sau
```
# Tạo thư mục cần thiết
mkdir -p /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/data/

cp <đường_dẫn_đầy_đủ_tới_.config.yaml_cũ_của_bạn> /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/data/.config.yaml
cp <đường_dẫn_đầy_đủ_tới_model.pt_cũ_của_bạn> /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/models/SenseVoiceSmall/model.pt
```

# Bước 4: Tạo ba tệp biên dịch tự động

## 4.1 Tự động biên dịch module manager-web
Trong thư mục `/home/system/xiaozhi/`, tạo tệp có tên `update_8001.sh` với nội dung như sau

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git fetch --all
git reset --hard
git pull origin main


cd /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-web
npm install
npm run build
rm -rf /home/system/xiaozhi/manager-web
mv /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-web/dist /home/system/xiaozhi/manager-web
```

Sau khi lưu xong, thực thi lệnh cấp quyền
```
chmod 777 update_8001.sh
```
Thực thi xong thì tiếp tục bước dưới

## 4.2 Tự động biên dịch và chạy module manager-api
Trong thư mục `/home/system/xiaozhi/`, tạo tệp có tên `update_8002.sh` với nội dung như sau

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git pull origin main


cd /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-api
rm -rf target
mvn clean package -Dmaven.test.skip=true
cd /home/system/xiaozhi/

# Tìm PID của tiến trình đang chiếm cổng 8002
PID=$(sudo netstat -tulnp | grep 8002 | awk '{print $7}' | cut -d'/' -f1)

rm -rf /home/system/xiaozhi/xiaozhi-esp32-api.jar
mv /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-api/target/xiaozhi-esp32-api.jar /home/system/xiaozhi/xiaozhi-esp32-api.jar

# Kiểm tra xem có tìm thấy PID hay không
if [ -z "$PID" ]; then
  echo "Không tìm thấy tiến trình nào đang chiếm cổng 8002"
else
  echo "Tìm thấy tiến trình đang chiếm cổng 8002, PID là: $PID"
  # Dừng tiến trình
  kill -9 $PID
  kill -9 $PID
  echo "Đã dừng tiến trình $PID"
fi

nohup java -jar xiaozhi-esp32-api.jar --spring.profiles.active=dev &

tail -f nohup.out
```

Sau khi lưu xong, thực thi lệnh cấp quyền
```
chmod 777 update_8002.sh
```
Thực thi xong thì tiếp tục bước dưới

## 4.3 Tự động biên dịch và chạy dự án Python
Trong thư mục `/home/system/xiaozhi/`, tạo tệp có tên `update_8000.sh` với nội dung như sau

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git pull origin main

# Tìm PID của tiến trình đang chiếm cổng 8000
PID=$(sudo netstat -tulnp | grep 8000 | awk '{print $7}' | cut -d'/' -f1)

# Kiểm tra xem có tìm thấy PID hay không
if [ -z "$PID" ]; then
  echo "Không tìm thấy tiến trình nào đang chiếm cổng 8000"
else
  echo "Tìm thấy tiến trình đang chiếm cổng 8000, PID là: $PID"
  # Dừng tiến trình
  kill -9 $PID
  kill -9 $PID
  echo "Đã dừng tiến trình $PID"
fi
cd main/xiaozhi-server
# Khởi tạo môi trường conda
source ~/.bashrc
conda activate xiaozhi-esp32-server
pip install -r requirements.txt
nohup python app.py >/dev/null &
tail -f /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/tmp/server.log
```

Sau khi lưu xong, thực thi lệnh cấp quyền
```
chmod 777 update_8000.sh
```
Thực thi xong thì tiếp tục bước dưới

# Cập nhật hằng ngày

Sau khi đã tạo xong toàn bộ các script trên, khi cập nhật hằng ngày, chúng ta chỉ cần lần lượt thực thi các lệnh sau là có thể tự động cập nhật và khởi chạy

```
cd /home/system/xiaozhi
# Cập nhật và khởi chạy chương trình Java
./update_8001.sh
# Cập nhật chương trình web
./update_8002.sh
# Cập nhật và khởi chạy chương trình Python
./update_8000.sh


# Sau này nếu muốn xem log Java, thực thi lệnh sau
tail -f nohup.out
# Sau này nếu muốn xem log Python, thực thi lệnh sau
tail -f /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/tmp/server.log
```

# Lưu ý
Nền tảng kiểm thử `https://2662r3426b.vicp.fun` sử dụng Nginx để làm reverse proxy. Cấu hình `nginx.conf` chi tiết có thể [tham khảo tại đây](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues/791)

## Câu hỏi thường gặp

### 1. Tại sao không thấy cổng 8001?
Trả lời: Cổng 8001 được dùng cho môi trường phát triển để chạy frontend. Nếu bạn triển khai trên máy chủ, không khuyến nghị dùng `npm run serve` để mở cổng 8001 chạy frontend, mà nên biên dịch thành các tệp html như trong hướng dẫn này rồi dùng Nginx để quản lý truy cập.

### 2. Mỗi lần cập nhật có cần chạy lại câu lệnh SQL thủ công không?
Trả lời: Không cần, vì dự án sử dụng **Liquibase** để quản lý phiên bản cơ sở dữ liệu và sẽ tự động thực thi các script SQL mới.
