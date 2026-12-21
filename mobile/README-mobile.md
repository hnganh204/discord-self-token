# Discord Self Token — bản mobile (không cần PC)

Dành cho member không có PC: lấy token Discord của chính họ ngay trên điện thoại bằng trình duyệt đang đăng nhập `discord.com`.

File: `self-token.user.js` (userscript, chạy local trong trang discord.com — **không gửi token đi đâu**).

## Cách hoạt động

- Userscript đọc token từ phiên web Discord của chính bạn (`localStorage` / store nội bộ của Discord web).
- Hiện nút nổi **Token** ở góc dưới phải trang Discord.
- Bấm **Token** → panel có `Copy token`, `Hiện/Ẩn token`, `Lấy lại`.
- Token mặc định che `MTExNjk5••••••••••••••••••••••••vz90`, bấm `Copy token` là copy token thật vào clipboard.
- Kết nối mạng: không có. Script không gọi đi đâu cả.

## Cài trên Android

1. Cài một trình duyệt hỗ trợ userscript:
   - **Firefox** (Android) + extension **Tampermonkey** (hoặc Violentmonkey), hoặc
   - **Lemur Browser / Mises Browser** + Tampermonkey.
2. Mở Tampermonkey → **Create a new script** → dán toàn bộ nội dung `self-token.user.js` → Save.
3. Mở `https://discord.com/app`, đăng nhập bằng account muốn lấy token.
4. Bấm nút **Token** góc dưới phải → **Copy token**.

## Cài trên iOS

1. Cài app **Userscripts** (App Store, miễn phí) và bật extension Userscripts cho Safari.
2. Mở app Userscripts → tạo/chọn thư mục script → thêm file `self-token.user.js` (hoặc copy nội dung vào).
3. Mở Safari → `https://discord.com/app`, đăng nhập.
4. Bấm nút **Token** → **Copy token**.

## Giữ token lâu sống

- Dùng **một profile trình duyệt riêng** chỉ để đăng nhập Discord web; không xoá dữ liệu trang/cookie của profile đó.
- Không dùng tab ẩn danh; không bấm Log Out / Log Out All Devices.
- Không đổi mật khẩu / email / 2FA nếu không cần.
- Token web là token của phiên trình duyệt: xoá site data, đăng xuất, đổi pass → token chết; đăng nhập lại rồi bấm **Lấy lại**.

## Cảnh báo cho member

- **Đừng cài APK / app "Discord Token Extractor", mod menu, "tool get token" lạ** — không root thì không thể đọc token từ app Discord chính thức; các app đó gần như chắc chắn là malware bóc token của chính bạn.
- Token = quyền vào tài khoản. Không gửi cho ai, không dán vào web lạ, không commit lên GitHub.
- Dùng token chạy automation/self-bot trái ToS Discord, có thể bị khoá tài khoản.
