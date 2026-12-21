<div align="center">

<img src="assets/popostore_banner.png" alt="POPO STORE" width="240" />

# Discord Self Token

**Local-Only Multi-Account Discord Desktop Token Manager for Windows & macOS**  
By **[POPO STORE](https://discord.gg/popostore)**

[![Discord Server](https://img.shields.io/badge/Discord-POPO%20STORE-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/popostore)
[![Latest Release](https://img.shields.io/github/v/release/hnganh204/discord-self-token?style=for-the-badge&color=57F287&label=Download)](https://github.com/hnganh204/discord-self-token/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-F05A28?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Windows%20%7C%20macOS-0078D6?style=for-the-badge)](#english)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](#option-2--run-from-source-python-310)
[![Privacy](https://img.shields.io/badge/100%25%20Local--Only-No%20Upload-57F287?style=for-the-badge)](#security--privacy)

**[🇬🇧 English Guide](#-english)** &nbsp;|&nbsp; **[🇻🇳 Hướng dẫn Tiếng Việt](#-tiếng-việt)** &nbsp;|&nbsp; **[📥 Download Latest](https://github.com/hnganh204/discord-self-token/releases/latest)** &nbsp;|&nbsp; **[💬 Discord POPO STORE](https://discord.gg/popostore)**

</div>

---

<a id="english"></a>
## 🇬🇧 English

A **100% local-only** open-source desktop utility for **Windows & macOS** to inspect, verify, and copy **your own Discord account tokens** directly from Discord Desktop sessions already signed in on your computer.

> Free and open for everyone in the community to use — please do **not** repackage or resell this tool.

### Key Features

- **100% Local-Only & Open Source**: No backend server, no analytics, no telemetry, no upload, and no Administrator/root privileges required.
- **More Stable Desktop Sessions**: Reads directly from your Discord Desktop app instead of temporary browser tabs/cookies.
- **Multi-Account Support (Phoenix & Electron)**:
  - **Windows**: Enumerates all signed-in accounts from Windows Credential Manager (`CredEnumerateW`) and Electron LevelDB (`Local State` DPAPI + AES-256-GCM) across Stable / PTB / Canary / Development.
  - **macOS**: Reads native macOS Keychain via `Security.framework` (`discord Safe Storage`) and decrypts Electron LevelDB (`PBKDF2` + AES-128-CBC) + Phoenix Keychain entries across Apple Silicon & Intel Macs.
- **Privacy Masking by Default**: Every token is masked (`first 8 chars + 24 dots + last 4 chars`) on launch, plus a 1-click **🛡 Strict Hide** toggle that hides all characters for screen sharing. Copying writes straight to the clipboard without revealing plaintext.
- **Modern Discord-Style Dark GUI & Full CLI**:
  - Live per-row verification (`Alive` / `Invalid`), avatar previews, search (`Ctrl+F`), sort, multi-select (`Ctrl`/`Shift`), copy selected (`Ctrl+C`), copy all Alive, manual **JSON / TXT** export, and live **VI / EN** switching.

---

### Step-by-Step User Guide (No Python · No Terminal Needed)

> **Before starting:** Make sure you are already signed in to your account(s) on the **Discord Desktop app** on your computer.

#### 💻 Windows (10 / 11)
1. Open **[GitHub Releases (Latest)](https://github.com/hnganh204/discord-self-token/releases/latest)** and download **`DiscordSelfToken.exe`**.
2. **Double-click `DiscordSelfToken.exe`** to open it.
   - *If Windows SmartScreen shows a blue warning popup (because the open-source binary is unsigned)*: click **More info** → click **Run anyway**.
3. Wait a few seconds while the app scans all accounts signed in on Discord Desktop.
4. Click **Copy** on any account row — the token is copied directly to your clipboard while staying masked on screen.

#### 🍎 macOS (Apple Silicon M1/M2/M3/M4 & Intel — Click-Only Setup)
1. **Check which Mac chip you have**: click the **Apple logo ()** at the top-left corner → **About This Mac**:
   - If it says **Apple M1 / M2 / M3 / M4** → download **`DiscordSelfToken-macOS-AppleSilicon.zip`**
   - If it says **Intel** → download **`DiscordSelfToken-macOS-Intel.zip`**
2. Open **[GitHub Releases (Latest)](https://github.com/hnganh204/discord-self-token/releases/latest)**, download the matching `.zip` file, and **double-click the `.zip`** to extract **`DiscordSelfToken.app`**.
3. **Double-click `DiscordSelfToken.app`**:
   - On first open, macOS will show a Gatekeeper security popup → click **Done** *(do **NOT** click **Move to Trash**)*.
4. Open **System Settings → Privacy & Security**, scroll down near the bottom, and click **Open Anyway** → confirm with your Mac password or Touch ID.
5. **Grant Full Disk Access (required on macOS 15+ / 26 so the app can read Discord's folder)**:
   - Stay in **System Settings → Privacy & Security → Full Disk Access** *(or click the **⚙ Open Full Disk Access Settings** button inside the app)*.
   - Click **`+`** → select **`DiscordSelfToken.app`** → toggle it **ON** → reopen the app.
6. When macOS asks for Keychain permission (`discord Safe Storage`), enter your Mac login password and click **Always Allow**.
   - *Steps 3–6 are a **one-time setup**. Next time, simply double-click `DiscordSelfToken.app` normally!*

<details>
<summary>Fallback for older macOS (if "Open Anyway" does not appear)</summary>

1. Open **Terminal**.
2. Type `xattr -cr ` *(make sure there is a trailing space at the end)*.
3. **Drag and drop `DiscordSelfToken.app`** from Finder into the Terminal window and press **Enter**.
4. Double-click **`DiscordSelfToken.app`** to launch.
</details>

#### 🎛️ Controls & Shortcuts
| Action | Button / Shortcut |
|---|---|
| Rescan all accounts | **↻ Scan All** or `F5` |
| Filter by username / display name / User ID | Search box or `Ctrl+F` |
| Show / hide one token | **Double-click row** or click **Show / Hide** |
| Hide every character (for screen sharing) | **🛡 Strict Hide** |
| Copy selected row(s) | **Copy Selected** or `Ctrl+C` |
| Copy all verified active accounts | **Copy All Alive** |
| Switch Vietnamese / English UI | **VI / EN** (top right) |
| Export accounts to file (manual only) | **Export JSON** / **Export TXT** |

#### 🛠️ Troubleshooting
| Issue | Solution |
|---|---|
| Empty list / No accounts found | Open and sign in to **Discord Desktop** first, then press `F5` / **Scan All**. On **macOS**, enable **System Settings → Privacy & Security → Full Disk Access** for `DiscordSelfToken.app`, then reopen and click **Always Allow** on the Keychain prompt. |
| Windows SmartScreen warning | Unsigned open-source build — click **More info → Run anyway**, or build from source below. |
| macOS says app is blocked / unverified | Click **Done** (not Move to Trash), then go to **System Settings → Privacy & Security → Open Anyway**. |
| Using Vencord? | **Vencord (installed into official Discord)** works automatically! |

---

<a id="option-2--run-from-source-python-310"></a>
### Option 2 — Run or Build from Source (Python 3.10+)

```powershell
pip install -r requirements.txt

# Launch GUI
python gui.py
# or on Windows
run.bat --gui

# Legacy CLI usage
python get_own_token.py                 # print active main account token
python get_own_token.py --check         # masked info only
python get_own_token.py --copy          # copy token to clipboard
python get_own_token.py --user-id <id>  # fetch a specific account by user ID
python get_own_token.py --diag          # zero-secret diagnostic counts

# Build standalone binaries with PyInstaller
pip install pyinstaller
pyinstaller --clean --noconfirm DiscordSelfToken.spec
pyinstaller --clean --noconfirm DiscordSelfTokenCLI.spec
```

### Project Structure

| Path | Description |
|---|---|
| `token_core.py` | Cross-platform core: Windows Credential Manager / DPAPI + macOS `Security.framework` Keychain / PBKDF2 AES-128-CBC, bounded concurrent verifier, masking, sorting, JSON/TXT export |
| `get_own_token.py` | Backward-compatible Python API & CLI entry point |
| `gui.py` | Modern dark Qt GUI (`PySide6` preferred, automatic `PyQt6` fallback) with live VI / EN switcher |
| `assets/` | Transparent POPO STORE logo (`popostore_logo.png`, `popostore_banner.png`), `.ico`, and `.icns` |
| `mobile/` | Companion mobile browser userscript (`self-token.user.js` & `README-mobile.md`) |
| `.github/workflows/build.yml` | Automated Windows + macOS (Apple Silicon & Intel) PyInstaller CI/Release pipeline |

<a id="security--privacy"></a>
### Security & Privacy

- Never share your Discord token with anyone (including admins/staff), never paste it in public chats, and never commit exported files to Git.
- Exported `JSON` / `TXT` files are only written when you manually click Export and choose a path; `.gitignore` automatically ignores `discord_tokens_*.json` and `discord_tokens_*.txt`.
- The only outbound network request is `https://discord.com/api/v9/users/@me` (optional; disable via **⚙ Settings → Fast mode**).

---

<a id="tiếng-việt"></a>
## 🇻🇳 Tiếng Việt

Công cụ mã nguồn mở **chạy 100% cục bộ (local-only)** trên **Windows & macOS** giúp quét, kiểm tra trạng thái sống/hết hạn và sao chép **mã phiên / user token Discord của chính bạn** trực tiếp từ ứng dụng Discord Desktop đã đăng nhập trên máy tính.

> **POPO STORE** chia sẻ hoàn toàn miễn phí và công khai cho cộng đồng — ai cần cứ tải về sử dụng thoải mái, **nghiêm cấm mọi hành vi mang đi bán lại**.

### Điểm nổi bật

- **100% Cục bộ & Công khai mã nguồn**: Không có máy chủ trung gian, không upload, không theo dõi/tracking, không cần quyền Administrator/root.
- **Lấy trực tiếp từ ứng dụng máy tính (Desktop)**: Bền và ổn định hơn nhiều so với phiên trình duyệt web, không bị văng khi dọn cookie trình duyệt.
- **Hỗ trợ đa tài khoản trên cả Windows & macOS**:
  - Quét một lần ra toàn bộ tài khoản đã từng đăng nhập (hỗ trợ cả Discord bản mới **Phoenix**, bản cũ **Electron**, các kênh Stable / PTB / Canary / Development và **Vencord** cài trên Discord gốc).
  - Tự động hiển thị ảnh đại diện, tên tài khoản và phân loại rõ ràng **● Alive / ● Invalid**.
- **Bảo mật màn hình mặc định**: Toàn bộ token được che kín sẵn (`8 ký tự đầu + 24 dấu tròn + 4 ký tự cuối`), kèm nút **🛡 Ẩn kỹ** che sạch cả đầu lẫn đuôi khi chia sẻ màn hình. Bấm **Copy** ghi thẳng vào bộ nhớ tạm mà không làm lộ trên màn hình.
- **Song ngữ Việt / Anh**: Chuyển đổi ngay giữa **VI / EN** trên góc phải ứng dụng.

---

### Hướng dẫn tải & mở chi tiết (Chỉ bấm chuột · Không cần Python · Không cần Terminal)

> 💡 **Lưu ý trước khi mở:** Hãy đảm bảo bạn đã đăng nhập sẵn tài khoản trên **ứng dụng Discord Desktop** trên máy tính trước khi mở tiện ích.

#### 💻 1. Trên máy tính Windows (10 / 11)
1. Mở trang **[Tải bản mới nhất (GitHub Releases)](https://github.com/hnganh204/discord-self-token/releases/latest)** và tải file **`DiscordSelfToken.exe`**.
2. **Nhấp đúp (double-click)** vào **`DiscordSelfToken.exe`** để mở.
   - *Nếu Windows hiện bảng cảnh báo màu xanh (SmartScreen)*: bấm **More info (Thông tin thêm)** → chọn **Run anyway (Vẫn chạy)**.
3. Chờ vài giây app tự quét ra đầy đủ các tài khoản đang đăng nhập trên máy.
4. Bấm nút **Copy** ở tài khoản bạn cần là xong!

#### 🍎 2. Trên máy Mac (macOS — chỉ bấm chuột, làm đúng 1 lần duy nhất)
1. **Kiểm tra máy Mac của bạn dùng chip nào**: bấm vào biểu tượng **Quả táo ()** góc trên bên trái màn hình → chọn **About This Mac (Giới thiệu về máy Mac này)**:
   - Nếu thấy ghi **Apple M1 / M2 / M3 / M4** → tải file **`DiscordSelfToken-macOS-AppleSilicon.zip`**
   - Nếu thấy ghi **Intel** → tải file **`DiscordSelfToken-macOS-Intel.zip`**
2. Mở trang **[Tải bản mới nhất (GitHub Releases)](https://github.com/hnganh204/discord-self-token/releases/latest)**, tải đúng file `.zip` ở trên rồi **nhấp đúp vào file `.zip`** để giải nén ra biểu tượng **`DiscordSelfToken.app`**.
3. **Nhấp đúp mở `DiscordSelfToken.app`**:
   - Khi macOS hiện bảng thông báo chặn lần đầu, bấm **Done (Xong)** *(tuyệt đối **KHÔNG** bấm Move to Trash / Chuyển vào thùng rác)*.
4. Mở **System Settings (Cài đặt hệ thống)** → chọn **Privacy & Security (Quyền riêng tư & Bảo mật)** → kéo xuống gần cuối trang → bấm nút **Open Anyway (Vẫn mở)** → xác nhận bằng mật khẩu máy hoặc Touch ID.
5. **Bật quyền Full Disk Access (bắt buộc trên macOS 15 / 26 để app đọc được thư mục Discord)**:
   - Vẫn trong **System Settings → Privacy & Security → Full Disk Access** *(hoặc bấm ngay nút **⚙ Mở Cài đặt Full Disk Access** trong app)*.
   - Bấm dấu **`+`** → chọn **`DiscordSelfToken.app`** → bật công tắc xanh lên → mở lại app.
6. Khi macOS hiện bảng hỏi quyền truy cập Keychain (`discord Safe Storage`), nhập mật khẩu đăng nhập máy Mac rồi bấm **Always Allow (Luôn cho phép)**.
   - *Bước 3–6 chỉ phải làm đúng **1 lần duy nhất**. Từ lần sau cứ nhấp đúp mở thẳng `DiscordSelfToken.app` như app bình thường!*

<details>
<summary>Cách dự phòng nếu máy Mac không hiện nút "Open Anyway"</summary>

1. Mở **Terminal**.
2. Gõ `xattr -cr ` *(nhớ có 1 dấu cách ở cuối)*.
3. **Kéo thả thẳng icon `DiscordSelfToken.app`** từ Finder vào cửa sổ Terminal rồi bấm **Enter**.
4. Nhấp đúp mở **`DiscordSelfToken.app`**.
</details>

#### 🎛️ Các nút & phím tắt trong app
| Thao tác | Nút / Phím tắt |
|---|---|
| Quét lại toàn bộ tài khoản | **↻ Quét tất cả** hoặc `F5` |
| Tìm kiếm theo tên / User ID | Ô tìm kiếm hoặc `Ctrl+F` |
| Xem tạm / Ẩn lại 1 dòng | **Nhấp đúp vào dòng** hoặc bấm **Hiện / Ẩn** |
| Che kín cả đầu lẫn đuôi khi share màn hình | **🛡 Ẩn kỹ** |
| Copy các dòng đang chọn | **Copy đã chọn** hoặc `Ctrl+C` |
| Copy toàn bộ tài khoản còn sống | **Copy tất cả Alive** |
| Đổi giao diện Tiếng Việt / English | **VI / EN** (góc trên bên phải) |
| Lưu ra file (chỉ lưu khi tự bấm) | **Xuất JSON** / **Xuất TXT** |

#### 🛠️ Xử lý lỗi thường gặp
| Vấn đề | Cách xử lý |
|---|---|
| Mở lên không thấy tài khoản nào | Hãy mở và đăng nhập **Discord Desktop** trên máy trước rồi bấm `F5` / **Quét tất cả**. Trên **macOS**, vào **System Settings → Privacy & Security → Full Disk Access** thêm `DiscordSelfToken.app` rồi mở lại và bấm **Always Allow** khi hỏi Keychain. |
| Windows hiện bảng cảnh báo xanh | Do app mã nguồn mở chưa mua chữ ký số — bấm **More info → Run anyway** hoặc tự chạy từ mã nguồn Python. |
| macOS báo chặn không cho mở | Bấm **Done** (không xóa file), sau đó vào **System Settings → Privacy & Security → Open Anyway**. |
| Dùng Vencord có nhận không? | **Có!** Vencord cài trực tiếp vào Discord gốc hoạt động bình thường 100%. |

---

### Chạy hoặc tự đóng gói từ mã nguồn (Python 3.10+)

```powershell
pip install -r requirements.txt

# Mở giao diện GUI
python gui.py
# hoặc trên Windows
run.bat --gui

# Chế độ dòng lệnh (CLI)
python get_own_token.py                 # in token tài khoản chính còn sống
python get_own_token.py --check         # chỉ in thông tin đã che
python get_own_token.py --copy          # copy thẳng token vào clipboard
python get_own_token.py --user-id <id>  # lấy đúng token theo user ID
python get_own_token.py --diag          # kiểm tra chẩn đoán (không in token)

# Tự đóng gói bản độc lập (PyInstaller)
pip install pyinstaller
pyinstaller --clean --noconfirm DiscordSelfToken.spec
pyinstaller --clean --noconfirm DiscordSelfTokenCLI.spec
```

### Lưu ý bảo mật

- Tuyệt đối không gửi token/mã phiên cho bất kỳ ai (kể cả Admin/Staff), không dán lên nhóm chat công khai và không commit file export lên GitHub.
- Tính năng xuất `JSON` / `TXT` chỉ ghi file khi bạn chủ động bấm xuất và chọn đường dẫn lưu.
- Công cụ chỉ đọc dữ liệu phiên đăng nhập của chính tài khoản máy tính hiện hành.

---

## 💬 Community & License / Cộng đồng & Giấy phép

- **Discord Server:** [https://discord.gg/popostore](https://discord.gg/popostore)
- **License:** Released under the **[MIT License](LICENSE)** — Copyright © 2026 **POPO STORE**.
