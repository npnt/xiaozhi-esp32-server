# Hướng dẫn cấu hình Digital Human trên máy All-in-One

Dự án này dùng để triển khai một hệ thống hiển thị Digital Human hoàn chỉnh trên các thiết bị kiến trúc x86 (như mini PC, máy tính công nghiệp, máy tính thông thường, v.v.), thực hiện các tính năng sau:
- Tự động vào trình duyệt toàn màn hình Kiosk khi khởi động, hiển thị trang web được chỉ định
- Chạy nền dịch vụ phát hiện từ đánh thức (wake word), hỗ trợ tương tác bằng giọng nói

> **Lưu ý**: Tài liệu này lấy **Mini PC Intel N100 (Tianhong QN10-100B4)** làm ví dụ minh họa triển khai; các thiết bị x86 khác có thể tham khảo để điều chỉnh (lưu ý sự khác biệt về cấu hình mạng và thiết bị card âm thanh).

## Môi trường áp dụng

| Hạng mục | Mô tả |
|------|------|
| Phần cứng ví dụ | Tianhong QN10-100B4 (Intel N100) |
| Hệ điều hành | Ubuntu 24.04 LTS (Noble Numbat) |
| Người dùng ví dụ | xz (vui lòng thay thế theo tình huống thực tế) |
| Mạng | Kết nối Wi-Fi, IP tĩnh (có thể đổi sang mạng dây tùy nhu cầu) |

## Quy trình triển khai

1. Khởi tạo hệ thống (đổi mirror nguồn, kết nối mạng)
2. Cài đặt thành phần đồ họa và trình duyệt Kiosk
3. Cấu hình tự động đăng nhập và giao diện đồ họa
4. Triển khai dịch vụ từ đánh thức (môi trường Python + micro)
5. Tối ưu tốc độ khởi động và ẩn thông tin khởi động

---


### Khởi tạo hệ thống (đổi mirror nguồn, kết nối mạng)

```
sudo cp /etc/apt/sources.list /etc/apt/sources.list.bak

sudo tee /etc/apt/sources.list > /dev/null <<EOF
deb http://mirrors.aliyun.com/ubuntu/ noble main restricted universe multiverse
# deb-src http://mirrors.aliyun.com/ubuntu/ noble main restricted universe multiverse

deb http://mirrors.aliyun.com/ubuntu/ noble-security main restricted universe multiverse
# deb-src http://mirrors.aliyun.com/ubuntu/ noble-security main restricted universe multiverse

deb http://mirrors.aliyun.com/ubuntu/ noble-updates main restricted universe multiverse
# deb-src http://mirrors.aliyun.com/ubuntu/ noble-updates main restricted universe multiverse

deb http://mirrors.aliyun.com/ubuntu/ noble-proposed main restricted universe multiverse
# deb-src http://mirrors.aliyun.com/ubuntu/ noble-proposed main restricted universe multiverse

deb http://mirrors.aliyun.com/ubuntu/ noble-backports main restricted universe multiverse
# deb-src http://mirrors.aliyun.com/ubuntu/ noble-backports main restricted universe multiverse
EOF

echo 'Acquire::ForceIPv4 "true";' | sudo tee /etc/apt/apt.conf.d/99force-ipv4
```


Cài đặt công cụ quản lý mạng (có thể bỏ qua nếu đã tồn tại)

Bash

```
sudo apt update
sudo apt install network-manager -y
sudo systemctl start NetworkManager
sudo systemctl enable NetworkManager
```


Thiết lập mật khẩu Wi-Fi, IP tĩnh

> **Nhắc nhở**: Tên Wi-Fi, mật khẩu và địa chỉ IP trong các lệnh dưới đây đều là ví dụ, vui lòng thay thế bằng thông tin thực tế của bạn.

Bash

```
sudo nmcli device wifi connect "MERCURY_1812" password "12345678"

sudo nmcli connection modify "MERCURY_1812" ipv4.addresses "192.168.0.86/24" ipv4.gateway "192.168.0.1" ipv4.dns "8.8.8.8,114.114.114.114" ipv4.method "manual"

sudo nmcli connection up "MERCURY_1812"
```


### Bước 1: Cài đặt các thành phần đồ họa cốt lõi và trình duyệt

Ở đây chúng tôi theo đuổi "chủ nghĩa tối giản", kiên quyết không cài các môi trường desktop dư thừa (như GNOME/KDE), chỉ cài đặt driver tầng dưới, trình quản lý cửa sổ nhẹ nhất (Openbox), công cụ ẩn con trỏ chuột và trình duyệt Chromium.

Bash

```
sudo timedatectl set-timezone Asia/Shanghai


sudo apt install net-tools vim fonts-wqy-microhei fonts-wqy-zenhei alsa-utils pulseaudio -y
sudo apt install --no-install-recommends xserver-xorg x11-xserver-utils xinit openbox unclutter -y

wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install ./google-chrome-stable_current_amd64.deb -y
rm google-chrome-stable_current_amd64.deb

sudo apt purge snapd -y

```

### Bước 2: Cấu hình tự động đăng nhập không cần mật khẩu trên TTY1 khi khởi động

Để tránh sự bất tiện khi phải nhập thủ công tài khoản và mật khẩu, chúng ta sửa đổi dịch vụ systemd để hệ thống tự động đăng nhập với tư cách `xz` ngay khi khởi động. Tại đây sử dụng lệnh ghi một chạm để tránh hoàn toàn lỗi lưu tệp do thao tác `nano` hoặc `vi` không đúng cách.

**1. Tạo thư mục cấu hình:**

Bash

```
sudo mkdir -p /etc/systemd/system/getty@tty1.service.d/
```

**2. Ghi quy tắc tự động đăng nhập:**

Bash

```
echo -e "[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin xz --noclear %I \$TERM" | sudo tee /etc/systemd/system/getty@tty1.service.d/override.conf
```

**3. Tải lại dịch vụ và đặt mục tiêu khởi động mặc định:**

Bash

```
sudo systemctl daemon-reload
sudo systemctl set-default multi-user.target
```

### Bước 3: Cấu hình tự động khởi chạy giao diện đồ họa sau khi đăng nhập

Sau khi tự động đăng nhập, hệ thống mặc định dừng ở giao diện dòng lệnh nền đen chữ trắng; chúng ta cần cấu hình script để ngay khi đăng nhập sẽ lập tức khởi chạy môi trường đồ họa X11.

**1. Logic kích hoạt khởi chạy `startx`:**

Ghi nối trực tiếp đoạn mã kích hoạt vào tệp cấu hình môi trường cá nhân của bạn:

Bash

```
cat << 'EOF' >> ~/.bash_profile
if [ -z "$DISPLAY" ] && [ "$(fgconsole)" -eq 1 ]; then
    exec startx
fi
EOF
```

**2. Chỉ định `startx` khởi chạy Openbox:**

Bash

```
echo "exec openbox-session" > ~/.xinitrc
```

### Bước 4: Cấu hình Openbox và trình duyệt "vững như bàn thạch"

Đây là bước cốt lõi nhất: tắt chế độ ngủ màn hình, ẩn con trỏ chuột, khóa trình duyệt toàn màn hình và viết một "vòng lặp vô hạn" đảm bảo trình duyệt có thể hồi sinh ngay lập tức ngay cả khi bị đóng ngoài ý muốn.

**1. Tạo thư mục cấu hình Openbox:**

Bash

```
mkdir -p ~/.config/openbox
```

**2. Ghi script tự động khởi chạy (`autostart`):**

Sao chép toàn bộ đoạn mã dưới đây và nhấn Enter (lệnh này sẽ tự động ghi tất cả các quy tắc bảo vệ vào tệp):

Bash

```
cat << 'EOF' > ~/.config/openbox/autostart
# Tắt trình bảo vệ màn hình
xset -dpms
xset s noblank
xset s off

# Ẩn con trỏ chuột
unclutter -idle 0.1 -root &

# Vòng lặp vô hạn khởi chạy Chromium (tự khởi động lại ngay trong vài giây nếu bị lỗi hoặc bị đóng)
while true; do
    google-chrome \
        --kiosk \
        --no-first-run \
        --no-default-browser-check \
        --disable-infobars \
        --disable-session-crashed-bubble \
        --disable-translate \
        --disable-external-intent-requests \
        --autoplay-policy=no-user-gesture-required \
        --use-fake-ui-for-media-stream \
        "https://www.douyin.com"
    sleep 2
done &
EOF
```

**3. Vô hiệu hóa phím tắt thoát `Alt+F4`:**

Để ngăn người khác cắm bàn phím vào và cưỡng chế đóng cửa sổ, chúng ta sẽ loại bỏ phím tắt hệ thống mặc định này của Openbox.

Bash

```
cp /etc/xdg/openbox/rc.xml ~/.config/openbox/
sed -i '/<keybind key="A-F4">/,/<\/keybind>/d' ~/.config/openbox/rc.xml
```

### Bước 5: Khởi động lại và nghiệm thu kết quả

Nếu rút dây mạng hoặc không cần đợi tất cả kết nối mạng sẵn sàng, có thể vô hiệu hóa dịch vụ chờ mạng để tránh bị khựng khi khởi động

Bash

```
sudo systemctl mask systemd-networkd-wait-online.service
sudo systemctl mask NetworkManager-wait-online.service
```

Ẩn thông tin khởi động (GRUB)

Bash

```
sudo sed -i 's/GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="quiet loglevel=3 systemd.show_status=false vt.global_cursor_default=0"/g' /etc/default/grub

echo 'GRUB_TIMEOUT_STYLE="hidden"' | sudo tee -a /etc/default/grub
echo 'GRUB_RECORDFAIL_TIMEOUT=0' | sudo tee -a /etc/default/grub

sudo update-grub
```

Đặt âm lượng lên 100%, sau đó khởi động lại:

Bash

```
amixer -q sset Master 100% unmute
sudo reboot
```

### Triển khai dịch vụ từ đánh thức

Để triển khai dịch vụ phát hiện từ đánh thức trên máy All-in-One, cần cài đặt môi trường Python, tải lên các tệp dự án, cấu hình micro của Camera và thiết lập tự khởi chạy cùng hệ thống.

#### 1. Cài đặt Miniconda

```bash
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
~/miniconda3/bin/conda init bash
source ~/.bashrc
rm Miniconda3-latest-Linux-x86_64.sh
```


Đảm bảo tự động kích hoạt môi trường conda khi đăng nhập

```bash
if ! grep -q '.bashrc' ~/.bash_profile; then
    cat << 'EOF' >> ~/.bash_profile

if [ -f ~/.bashrc ]; then
    . ~/.bashrc
fi
EOF
fi
```


#### 2. Tạo môi trường ảo Python

```bash
conda create -n test python=3.10 -y
conda activate test
```

Nếu xuất hiện lỗi `Terms of Service have not been accepted`, hãy thực thi:

```bash
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r
```

#### 3. Tải lên tệp dự án

Tải toàn bộ thư mục `main/digital-human/` từ máy phát triển lên thư mục `~/digital-human/` trên máy All-in-One:

```bash
# Thực thi trên máy phát triển (thay <IP_máy_all_in_one> bằng IP thực tế)
scp -r main/digital-human/ xz@<IP_máy_all_in_one>:~/digital-human/
```

#### 4. Cài đặt thư viện phụ thuộc hệ thống

Dịch vụ từ đánh thức cần thư viện thu âm thanh và plugin ALSA PulseAudio:

```bash
sudo apt install libportaudio2 portaudio19-dev libasound2-plugins -y
```

#### 5. Cài đặt thư viện phụ thuộc Python

```bash
cd ~/digital-human/wakeword_runtime
pip install numpy
pip install -r requirements.txt
```

#### 6. Tải xuống mô hình từ đánh thức

Các tệp mô hình không nằm trong dự án mà cần được tải xuống và cấu hình riêng; xem chi tiết tại mục "Tải mô hình" trong [docs/digital-human-wakeword.md](digital-human-wakeword.md).

#### 7. Sửa đổi script tự động khởi chạy Openbox

Cần bổ sung cấu hình PulseAudio và micro của Camera vào `autostart`, đồng thời đổi địa chỉ Chrome sang trang kiểm thử.

Trước tiên hãy xác nhận tên thiết bị micro của Camera trong PulseAudio:

```bash
pulseaudio --start
pactl list sources short
```

Tìm dòng có chứa `USB_Camera`, ghi lại tên đầy đủ, ví dụ:

```
alsa_input.usb-SN0002_2K_USB_Camera_46435000_P030D00_SN0002-02.mono-fallback
```

Sau đó ghi đè toàn bộ nội dung vào `autostart` (thay `TARGET_MIC` bằng tên thiết bị thực tế của bạn):

```bash
cat << 'EOF' > ~/.config/openbox/autostart
# 1. Khởi động dịch vụ âm thanh và chờ một lát
pulseaudio --start
sleep 1

# 2. Khóa micro của Camera (vui lòng thay bằng tên thiết bị thực tế của bạn)
TARGET_MIC="alsa_input.usb-SN0002_2K_USB_Camera_46435000_P030D00_SN0002-02.mono-fallback"

# 3. Đặt làm micro mặc định của hệ thống
pactl set-default-source "$TARGET_MIC"

# 4. Bỏ tắt tiếng (unmute)
pactl set-source-mute "$TARGET_MIC" 0

# 5. Kéo âm lượng lên 100%
pactl set-source-volume "$TARGET_MIC" 100%

# --- Cấu hình môi trường desktop tối giản và trình duyệt ---

# Tắt trình bảo vệ màn hình
xset -dpms
xset s noblank
xset s off

# Ẩn con trỏ chuột
unclutter -idle 0.1 -root &

# Vòng lặp vô hạn khởi chạy trình duyệt (tự khởi động lại ngay trong vài giây nếu bị lỗi hoặc bị đóng)
while true; do
    google-chrome \
        --kiosk \
        --no-first-run \
        --no-default-browser-check \
        --disable-infobars \
        --disable-session-crashed-bubble \
        --disable-translate \
        --disable-external-intent-requests \
        --autoplay-policy=no-user-gesture-required \
        --use-fake-ui-for-media-stream \
        "http://127.0.0.1:8006/index.html"
    sleep 2
done &
EOF
```

#### 8. Cấu hình dịch vụ từ đánh thức tự khởi chạy cùng hệ thống

Tạo tệp dịch vụ systemd để dịch vụ từ đánh thức tự động chạy khi khởi động máy.

Trước tiên xác nhận UID của người dùng hiện tại:

```bash
id -u $(whoami)
```

Sau đó thay thế `1000` bên dưới bằng UID vừa tra cứu được (thông thường người dùng đầu tiên có UID là 1000):

```bash
sudo tee /etc/systemd/system/digital-human.service << 'EOF'
[Unit]
Description=Digital Human Runtime
After=network.target sound.target

[Service]
Type=simple
User=xz
Environment=XDG_RUNTIME_DIR=/run/user/1000
Environment=PULSE_SERVER=unix:/run/user/1000/pulse/native
WorkingDirectory=/home/xz/digital-human
ExecStartPre=/bin/sleep 10
ExecStart=/home/xz/miniconda3/envs/test/bin/python start.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

> **Lưu ý quan trọng**:
> - `User=xz` — Thay bằng tên người dùng thực tế của bạn
> - `/run/user/1000` — Thay bằng UID thực tế của bạn
> - Đường dẫn trong `WorkingDirectory` và `ExecStart` — Thay bằng đường dẫn triển khai thực tế của bạn
> - Các biến môi trường PulseAudio trong `Environment` **bắt buộc phải giữ lại**, nếu không dịch vụ từ đánh thức và trình duyệt sẽ không thể sử dụng đồng thời micro của Camera

Kích hoạt và khởi chạy dịch vụ:

```bash
sudo systemctl daemon-reload
sudo systemctl enable digital-human
sudo systemctl start digital-human
```

#### 9. Các lệnh quản lý dịch vụ thường dùng

```bash
sudo systemctl start digital-human     # Khởi chạy ngay lập tức
sudo systemctl stop digital-human      # Dừng dịch vụ
sudo systemctl restart digital-human   # Khởi động lại
sudo systemctl status digital-human    # Xem trạng thái
journalctl -u digital-human -f         # Xem log theo thời gian thực
```
