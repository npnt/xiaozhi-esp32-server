# Hướng dẫn tích hợp máy chủ mã nguồn mở XiaoZhi ESP32 với HomeAssistant

[TOC]

-----

## Giới thiệu

Tài liệu này sẽ hướng dẫn bạn cách tích hợp thiết bị ESP32 với HomeAssistant.

## Điều kiện tiên quyết

- Đã cài đặt và cấu hình sẵn `HomeAssistant`
- Mô hình tôi lựa chọn trong hướng dẫn này là: ChatGLM miễn phí, có hỗ trợ gọi hàm (functioncall)

## Các thao tác trước khi bắt đầu (Bắt buộc)

### 1. Lấy thông tin địa chỉ mạng của HA

Hãy truy cập địa chỉ mạng Home Assistant của bạn. Ví dụ, địa chỉ HA của tôi là 192.168.4.7 và cổng mặc định là 8123, hãy mở trên trình duyệt:

```
http://192.168.4.7:8123
```

> Cách tra cứu thủ công địa chỉ IP của HA **(chỉ áp dụng khi xiaozhi-esp32-server và HA được triển khai trong cùng một thiết bị mạng [ví dụ: cùng một mạng Wi-Fi])**:
>
> 1. Truy cập vào Home Assistant (giao diện web).
>
> 2. Nhấp vào **Cài đặt (Settings)** ở góc dưới bên trái → **Hệ thống (System)** → **Mạng (Network)**.
>
> 3. Cuộn xuống dưới cùng tới khu vực `Home Assistant website (Home Assistant 网址)`, trong mục `local network (本地网络)`, nhấp vào nút `con mắt` để xem địa chỉ IP đang sử dụng (như `192.168.1.10`) và giao diện mạng. Nhấp `copy link (复制连接)` để sao chép trực tiếp.
>
>    ![image-20250504051716417](images/image-ha-integration-01.png)

Hoặc nếu bạn đã thiết lập địa chỉ OAuth có thể truy cập trực tiếp cho Home Assistant, bạn cũng có thể truy cập thẳng trong trình duyệt:

```
http://homeassistant.local:8123
```

### 2. Đăng nhập `Home Assistant` để lấy khóa phát triển

Đăng nhập `HomeAssistant`, nhấp vào `Ảnh đại diện ở góc dưới bên trái -> Hồ sơ cá nhân`, chuyển sang tab điều hướng `Bảo mật (Security)`, cuộn xuống cuối mục `Mã thông báo truy cập dài hạn (Long-Lived Access Tokens)` để tạo `api_key`, sau đó sao chép và lưu lại. Các phương pháp tiếp theo đều cần sử dụng API key này và nó chỉ xuất hiện một lần duy nhất (mẹo nhỏ: bạn có thể lưu lại hình ảnh mã QR được tạo ra để sau này quét mã QR lấy lại API key).

## Phương pháp 1: Tính năng gọi HA do cộng đồng XiaoZhi cùng xây dựng

### Mô tả tính năng

- Nếu sau này bạn cần thêm thiết bị mới, phương pháp này yêu cầu phải khởi động lại thủ công `máy chủ xiaozhi-esp32-server` để cập nhật thông tin thiết bị **(Quan trọng)**.

- Cần đảm bảo bạn đã tích hợp `Xiaomi Home` trong HomeAssistant và đã nhập các thiết bị Mijia vào `HomeAssistant`.

- Cần đảm bảo `Bảng điều khiển thông minh xiaozhi-esp32-server` hoạt động bình thường.

- `Bảng điều khiển thông minh xiaozhi-esp32-server` và `HomeAssistant` của tôi được triển khai trên cùng một máy ở một cổng khác, phiên bản là `0.3.10`

  ```
  http://192.168.4.7:8002
  ```


### Các bước cấu hình

#### 1. Đăng nhập `HomeAssistant` và tổng hợp danh sách thiết bị cần điều khiển

Đăng nhập `HomeAssistant`, nhấp vào `Cài đặt (Settings)` ở góc dưới bên trái, sau đó vào `Thiết bị & Dịch vụ (Devices & Services)`, rồi nhấp vào `Thực thể (Entities)` ở phía trên.

Tiếp theo, tìm kiếm công tắc bạn cần điều khiển trong mục Thực thể. Sau khi kết quả hiện ra, trong danh sách hãy nhấp vào một kết quả, lúc này giao diện công tắc sẽ xuất hiện.

Trên giao diện công tắc, hãy thử nhấp vào công tắc để xem thiết bị có bật/tắt theo thao tác nhấp của chúng ta hay không. Nếu điều khiển được thì chứng tỏ thiết bị đang kết nối mạng bình thường.

Sau đó, trên bảng điều khiển công tắc, tìm nút cài đặt; sau khi nhấp vào, bạn có thể xem `Mã định danh thực thể` của công tắc này.

Chúng ta mở một trình soạn thảo Notepad và sắp xếp một dòng dữ liệu theo định dạng như sau:

Vị trí + dấu phẩy tiếng Anh + Tên thiết bị + dấu phẩy tiếng Anh + `Mã định danh thực thể` + dấu chấm phẩy tiếng Anh

Ví dụ, tôi ở công ty và có một chiếc đèn đồ chơi, mã định danh của nó là switch.cuco_cn_460494544_cp1_on_p_2_1, vậy dòng dữ liệu sẽ viết như sau:

```
公司,玩具灯,switch.cuco_cn_460494544_cp1_on_p_2_1;
```

Tất nhiên, cuối cùng có thể tôi cần điều khiển hai chiếc đèn, kết quả cuối cùng của tôi sẽ là:

```
公司,玩具灯,switch.cuco_cn_460494544_cp1_on_p_2_1;
公司,台灯,switch.iot_cn_831898993_socn1_on_p_2_1;
```

Đoạn ký tự này được chúng ta gọi là "Chuỗi danh sách thiết bị", cần lưu lại cẩn thận để dùng ở bước sau.

#### 2. Đăng nhập `Bảng điều khiển thông minh`

![image-20250504051716417](images/image-ha-integration-06.png)

Sử dụng tài khoản quản trị viên để đăng nhập `Bảng điều khiển thông minh` (智控台). Trong mục `智能体管理` (Quản lý Agent), tìm Agent của bạn rồi nhấp vào `配置角色` (Cấu hình vai trò).

Đặt chế độ nhận diện ý định thành `外挂的大模型意图识别` (Nhận diện ý định bằng LLM gắn ngoài) hoặc `大模型自主函数调用` (LLM tự chủ gọi hàm). Lúc này bạn sẽ thấy nút `编辑功能` (Chỉnh sửa tính năng) ở bên phải. Nhấp vào nút `编辑功能`, hộp thoại `功能管理` (Quản lý tính năng) sẽ bật lên.

Trong hộp thoại `功能管理`, bạn cần tích chọn `HomeAssistant设备状态查询` (Truy vấn trạng thái thiết bị HomeAssistant) và `HomeAssistant设备状态修改` (Thay đổi trạng thái thiết bị HomeAssistant).

Sau khi tích chọn, trong mục `已选功能` (Tính năng đã chọn), nhấp vào `HomeAssistant设备状态查询`, rồi trong phần `参数配置` (Cấu hình tham số) hãy cấu hình địa chỉ `HomeAssistant`, khóa API và chuỗi danh sách thiết bị của bạn.

Sau khi chỉnh sửa xong, nhấp vào `保存配置` (Lưu cấu hình), lúc này hộp thoại `功能管理` sẽ ẩn đi, bạn nhấp tiếp vào lưu cấu hình Agent.

Sau khi lưu thành công, bạn có thể đánh thức thiết bị để thao tác.

#### 3. Đánh thức thiết bị để điều khiển

Thử nói với ESP32: "Bật đèn XXX"

## Phương pháp 2: XiaoZhi sử dụng trợ lý giọng nói của Home Assistant làm công cụ LLM

### Mô tả tính năng

- Phương pháp này có một nhược điểm khá nghiêm trọng — **phương pháp này không thể sử dụng tính năng plugin function_call của hệ sinh thái mã nguồn mở XiaoZhi**, vì việc sử dụng Home Assistant làm công cụ LLM cho XiaoZhi sẽ chuyển giao khả năng nhận diện ý định cho Home Assistant. Tuy nhiên, **phương pháp này cho phép trải nghiệm các tính năng thao tác nguyên bản của Home Assistant mà khả năng trò chuyện của XiaoZhi vẫn giữ nguyên**. Nếu thực sự thấy bất tiện, bạn có thể sử dụng [Phương pháp 3](##Phương pháp 3: Sử dụng dịch vụ MCP của Home Assistant (Khuyến nghị)) cũng được Home Assistant hỗ trợ để trải nghiệm tối đa các tính năng của Home Assistant.

### Các bước cấu hình:

#### 1. Cấu hình trợ lý giọng nói LLM của Home Assistant.

**Bạn cần cấu hình sẵn trợ lý giọng nói hoặc công cụ mô hình lớn (LLM) trên Home Assistant.**

#### 2. Lấy Agent ID của trợ lý giọng nói trên Home Assistant.

1. Truy cập vào trang Home Assistant. Nhấp vào `Công cụ nhà phát triển (Developer Tools)` ở bên trái.
2. Trong giao diện `Công cụ nhà phát triển` vừa mở, nhấp vào tab `Hành động (Actions)` (như thao tác 1 trong hình), trong thanh tùy chọn `Hành động` trên trang, tìm hoặc nhập `conversation.process` và chọn `Conversation: Process` (như thao tác 2 trong hình).

![image-20250504043539343](images/image-ha-integration-02.png)

3. Trên trang, tích chọn tùy chọn `Agent` (`代理(agent)`), trong mục `Conversation agent` (`对话代理`) vừa chuyển sang trạng thái sáng, chọn tên trợ lý giọng nói bạn đã cấu hình ở Bước 1; như trong hình, tôi đã cấu hình sẵn là `ZhipuAi` và chọn nó.

![image-20250504043854760](images/image-ha-integration-03.png)

4. Sau khi chọn xong, nhấp vào `Chuyển sang chế độ YAML (Go to YAML mode)` ở góc dưới bên trái biểu mẫu.

![image-20250504043951126](images/image-ha-integration-04.png)

5. Sao chép giá trị của `agent-id` trong đó, ví dụ trong hình minh họa của tôi là `01JP2DYMBDF7F4ZA2DMCF2AGX2` (chỉ mang tính tham khảo).

![image-20250504044046466](images/image-ha-integration-05.png)

6. Chuyển sang tệp `config.yaml` của máy chủ mã nguồn mở `xiaozhi-esp32-server`, trong phần cấu hình LLM, tìm Home Assistant, thiết lập địa chỉ mạng Home Assistant, API key và `agent_id` vừa tra cứu được.
7. Sửa thuộc tính `selected_module` trong tệp `config.yaml`: đặt `LLM` thành `HomeAssistant` và `Intent` thành `nointent`.
8. Khởi động lại máy chủ mã nguồn mở `xiaozhi-esp32-server` để sử dụng bình thường.

## Phương pháp 3: Sử dụng dịch vụ MCP của Home Assistant (Khuyến nghị)

### Mô tả tính năng

- Bạn cần tích hợp và cài đặt sẵn tích hợp HA trong Home Assistant — [Model Context Protocol Server](https://www.home-assistant.io/integrations/mcp_server/).

- Phương pháp này và Phương pháp 2 đều là giải pháp chính thức do HA cung cấp; điểm khác với Phương pháp 2 là bạn có thể sử dụng bình thường các plugin cộng đồng mã nguồn mở của máy chủ `xiaozhi-esp32-server`, đồng thời cho phép bạn tùy ý sử dụng bất kỳ mô hình LLM lớn nào hỗ trợ tính năng `function_call`.

### Các bước cấu hình

#### 1. Cài đặt tích hợp dịch vụ MCP của Home Assistant.

Trang web chính thức của tích hợp — [Model Context Protocol Server](https://www.home-assistant.io/integrations/mcp_server/).

Hoặc làm theo các thao tác thủ công dưới đây.

> - Truy cập trang **[Cài đặt > Thiết bị và dịch vụ (Settings > Devices & Services.)](https://my.home-assistant.io/redirect/integrations)** trên Home Assistant.
>
> - Ở góc dưới bên phải, chọn nút **[Thêm tích hợp (Add Integration)](https://my.home-assistant.io/redirect/config_flow_start?domain=mcp_server)**.
>
> - Chọn **Model Context Protocol Server** từ danh sách.
>
> - Làm theo hướng dẫn trên màn hình để hoàn tất thiết lập.

#### 2. Cấu hình thông tin cấu hình MCP cho máy chủ mã nguồn mở XiaoZhi


Vào thư mục `data`, tìm tệp `.mcp_server_settings.json`.

Nếu thư mục `data` của bạn không có tệp `.mcp_server_settings.json`:
- Hãy sao chép tệp `mcp_server_settings.json` nằm ở thư mục gốc `xiaozhi-server` vào thư mục `data` và đổi tên thành `.mcp_server_settings.json`
- Hoặc [tải tệp này xuống](https://github.com/xinnan-tech/xiaozhi-esp32-server/blob/main/main/xiaozhi-server/mcp_server_settings.json) vào thư mục `data` và đổi tên thành `.mcp_server_settings.json`


Chỉnh sửa phần nội dung này bên trong `"mcpServers"`:

```json
"Home Assistant": {
      "command": "mcp-proxy",
      "args": [
        "http://YOUR_HA_HOST/mcp_server/sse"
      ],
      "env": {
        "API_ACCESS_TOKEN": "YOUR_API_ACCESS_TOKEN"
      }
},
```

Lưu ý:

1. **Thay thế cấu hình:**
   - Thay thế `YOUR_HA_HOST` trong `args` bằng địa chỉ dịch vụ HA của bạn; nếu địa chỉ dịch vụ của bạn đã bao gồm chuỗi `https`/`http` (ví dụ `http://192.168.1.101:8123`), bạn chỉ cần điền `192.168.1.101:8123` là được.
   - Thay thế `YOUR_API_ACCESS_TOKEN` của `API_ACCESS_TOKEN` trong `env` bằng khóa phát triển `api key` bạn đã lấy ở bước trước.
2. **Nếu cấu hình bạn thêm vào nằm trong dấu ngoặc của `"mcpServers"` và phía sau không còn cấu hình `mcpServers` nào mới nữa, bạn cần xóa dấu phẩy `,` ở cuối**, nếu không quá trình phân tích cú pháp có thể bị lỗi.

**Kết quả cuối cùng tham khảo như sau**:

```json
 "mcpServers": {
    "Home Assistant": {
      "command": "mcp-proxy",
      "args": [
        "http://192.168.1.101:8123/mcp_server/sse"
      ],
      "env": {
        "API_ACCESS_TOKEN": "abcd.efghi.jkl"
      }
    }
  }
```

#### 3. Cấu hình hệ thống cho máy chủ mã nguồn mở XiaoZhi

1. **Chọn bất kỳ một mô hình LLM nào hỗ trợ `function_call` làm trợ lý trò chuyện LLM cho XiaoZhi (nhưng không chọn Home Assistant làm công cụ LLM)**. Trong hướng dẫn này tôi chọn mô hình ChatGLM miễn phí có hỗ trợ gọi hàm `functioncall`, tuy nhiên đôi khi việc gọi hàm chưa thật ổn định; nếu muốn ưu tiên sự ổn định, khuyến nghị đặt LLM thành: `DoubaoLLM`, với `model_name` cụ thể sử dụng là: `doubao-1-5-pro-32k-250115`.

2. Chuyển sang tệp `config.yaml` của máy chủ mã nguồn mở `xiaozhi-esp32-server`, thiết lập cấu hình mô hình LLM của bạn và điều chỉnh `Intent` trong cấu hình `selected_module` thành `function_call`.

3. Khởi động lại máy chủ mã nguồn mở `xiaozhi-esp32-server` để sử dụng bình thường.
