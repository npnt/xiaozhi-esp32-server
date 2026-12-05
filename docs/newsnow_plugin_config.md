# Hướng dẫn cấu hình nguồn tin tức cho plugin get_news_from_newsnow

## Tổng quan

Plugin `get_news_from_newsnow` hiện đã hỗ trợ cấu hình động các nguồn tin tức thông qua giao diện quản trị Web mà không cần sửa đổi mã nguồn. Người dùng có thể cấu hình các nguồn tin tức khác nhau cho từng tác tử (agent) trong Bảng điều khiển thông minh (智控台).

## Phương thức cấu hình

### 1. Cấu hình qua giao diện quản trị Web (Khuyên dùng)

1. Đăng nhập vào Bảng điều khiển thông minh (智控台)
2. Vào trang "Cấu hình vai trò (角色配置)"
3. Chọn tác tử cần cấu hình
4. Nhấp vào nút "Chỉnh sửa tính năng (编辑功能)"
5. Tại khu vực cấu hình tham số bên phải, tìm plugin "newsnow新闻聚合" (Tổng hợp tin tức newsnow)
6. Nhập các tên tiếng Trung được phân tách bằng dấu chấm phẩy vào trường "Cấu hình nguồn tin tức (新闻源配置)"

### 2. Phương thức tệp cấu hình

Cấu hình trong `config.yaml`:

```yaml
plugins:
  get_news_from_newsnow:
    url: "https://newsnow.busiyi.world/api/s?id="
    news_sources: "澎湃新闻;百度热搜;财联社;微博;抖音"
```

## Định dạng cấu hình nguồn tin tức

Cấu hình nguồn tin tức sử dụng các tên tiếng Trung phân tách bằng dấu chấm phẩy, có định dạng như sau:

```
Tên_tiếng_Trung_1;Tên_tiếng_Trung_2;Tên_tiếng_Trung_3
```

### Ví dụ cấu hình

```
澎湃新闻;百度热搜;财联社;微博;抖音;知乎;36氪
```

## Các nguồn tin tức được hỗ trợ

Plugin hỗ trợ tên tiếng Trung của các nguồn tin tức sau:

- 澎湃新闻
- 百度热搜
- 财联社
- 微博
- 抖音
- 知乎
- 36氪
- 华尔街见闻
- IT之家
- 今日头条
- 虎扑
- 哔哩哔哩
- 快手
- 雪球
- 格隆汇
- 法布财经
- 金十数据
- 牛客
- 少数派
- 稀土掘金
- 凤凰网
- 虫部落
- 联合早报
- 酷安
- 远景论坛
- 参考消息
- 卫星通讯社
- 百度贴吧
- 靠谱新闻
- Và nhiều nguồn khác...

## Cấu hình mặc định

Nếu không cấu hình nguồn tin tức, plugin sẽ sử dụng cấu hình mặc định sau:

```
澎湃新闻;百度热搜;财联社
```

## Hướng dẫn sử dụng

1. **Cấu hình nguồn tin tức**: Thiết lập tên tiếng Trung của các nguồn tin tức trên giao diện Web hoặc trong tệp cấu hình, phân tách bằng dấu chấm phẩy
2. **Gọi plugin**: Người dùng có thể nói "Phát tin tức" hoặc "Lấy tin tức" (hoặc "播报新闻" / "获取新闻")
3. **Chỉ định nguồn tin tức**: Người dùng có thể nói "Phát tin 澎湃新闻" hoặc "Lấy tin 百度热搜"
4. **Lấy thông tin chi tiết**: Người dùng có thể nói "Giới thiệu chi tiết bản tin này"

## Nguyên lý hoạt động

1. Plugin nhận tên tiếng Trung làm tham số (ví dụ: "澎湃新闻")
2. Dựa trên danh sách nguồn tin tức đã cấu hình, chuyển đổi tên tiếng Trung thành ID tiếng Anh tương ứng (ví dụ: "thepaper")
3. Sử dụng ID tiếng Anh để gọi API lấy dữ liệu tin tức
4. Trả về nội dung tin tức cho người dùng

## Lưu ý

1. Tên tiếng Trung được cấu hình phải khớp hoàn toàn với tên được định nghĩa trong CHANNEL_MAP
2. Sau khi thay đổi cấu hình, cần khởi động lại dịch vụ hoặc tải lại cấu hình
3. Nếu nguồn tin tức được cấu hình không hợp lệ, plugin sẽ tự động sử dụng nguồn tin tức mặc định
4. Giữa nhiều nguồn tin tức phải phân tách bằng dấu chấm phẩy tiếng Anh (`;`), không sử dụng dấu chấm phẩy tiếng Trung (`；`)
