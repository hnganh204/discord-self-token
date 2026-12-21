<div align="center">

<img src="assets/popostore_banner.png" alt="POPO STORE" width="240" />

# Discord Self Token

**Local-Only Multi-Account Discord Desktop Token Manager for Windows**  
By **[POPO STORE](https://discord.gg/popostore)**

[![Discord Server](https://img.shields.io/badge/Discord-POPO%20STORE-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/popostore)
[![Latest Release](https://img.shields.io/github/v/release/hnganh204/discord-self-token?include_prereleases&style=for-the-badge&color=57F287&label=Download)](https://github.com/hnganh204/discord-self-token/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-F05A28?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Windows%20%7C%20macOS-0078D6?style=for-the-badge)](#english)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](#english)
[![Privacy](https://img.shields.io/badge/100%25%20Local--Only-No%20Upload-57F287?style=for-the-badge)](#security--privacy)

**[🇬🇧 English](#-english)** &nbsp;|&nbsp; **[🇻🇳 Tiếng Việt](#-tiếng-việt)** &nbsp;|&nbsp; **[💬 Discord Server (discord.gg/popostore)](https://discord.gg/popostore)**

</div>

---

<a id="english"></a>
## 🇬🇧 English

A **100% local-only** open-source developer utility for Windows to inspect, verify, and copy **your own Discord account tokens** from Discord Desktop sessions already signed in on your machine.

### Key Features

- **100% Local-Only & Open Source (MIT)**: No backend server, no analytics, no telemetry, no upload, and no Administrator privileges required.
- **Single Optional Network Check**: The only API call is `https://discord.com/api/v9/users/@me` to verify whether tokens are alive and display account metadata (can be disabled in Settings for strict offline enumeration). Public Discord CDN avatars load without sending any `Authorization` header or token.
- **Privacy Masking by Default**: Every token is masked (`first 8 chars + 24 dots + last 4 chars`) by default, with a 1-click **🛡 Strict Mask** toggle that hides all characters for screen sharing. Copying writes directly to the clipboard without exposing plaintext on screen.
- **Multi-Account across Both Client Generations**:
  - **Discord Phoenix (2.0.x)**: Enumerates all signed-in accounts from Windows Credential Manager via Win32 `CredEnumerateW` (supports `<uid>:...`, `multi:<uid>:...`, prefix-less targets, and Stable / PTB / Canary / Development channels).
  - **Discord Electron (1.0.x)**: Scans LevelDB (`*.ldb`, `*.log`) for plaintext and `dQw4w9WgXcQ:` AES-256-GCM encrypted tokens decrypted via your Windows user DPAPI key in `Local State`.
- **Modern Discord-Style Dark GUI & Full CLI Compatibility**:
  - Live per-row concurrent verification (4-thread rate-limited pool, 10s timeout), search (`Ctrl+F`), sort, multi-select (`Ctrl`/`Shift`), copy selected (`Ctrl+C`), copy all alive, manual export to **JSON / TXT**, and live **VI / EN** language switching.
  - Adaptive window sizing & HiDPI scaling for any Windows 10/11 screen — zero hardcoded paths or device names.
  - Legacy CLI (`get_own_token.py` / `DiscordSelfTokenCLI.exe`) retains 100% backward compatibility (`--check`, `--copy`, `--user-id`).

### Project Structure

| Path | Description |
|---|---|
| `token_core.py` | Core logic: Phoenix `CredEnumerateW` enumeration, Electron LevelDB decryption, bounded concurrent verifier, masking, sorting, JSON/TXT export, Win32 clipboard |
| `get_own_token.py` | Backward-compatible Python API & CLI entry point |
| `gui.py` | Modern dark Qt GUI (`PySide6` preferred, automatic `PyQt6` fallback) with live VI / EN switcher |
| `assets/` | Transparent POPO STORE logo (`popostore_logo.png`, `popostore_banner.png`) & multi-size `.ico` |
| `requirements.txt` | Python dependencies (`pycryptodome`, `PySide6`) |
| `DiscordSelfToken.spec` | PyInstaller onefile GUI build spec (with embedded icon & assets) |
| `DiscordSelfTokenCLI.spec` | PyInstaller onefile CLI build spec |
| `run.bat` | Quick launcher from source (`run.bat --gui` for GUI, default runs CLI) |

### Quick Start

#### Option 1 — Standalone App (Windows & macOS — No Python Required)
- **Windows (10/11)**:
  1. Download `DiscordSelfToken.exe` from **[GitHub Releases](https://github.com/hnganh204/discord-self-token/releases/latest)**.
  2. Double-click `DiscordSelfToken.exe` *(if Windows SmartScreen shows a warning, click **More info → Run anyway**)*.
- **macOS (Apple Silicon M1/M2/M3/M4 & Intel — No Terminal Needed)**:
  1. Download the matching ZIP from **[GitHub Releases](https://github.com/hnganh204/discord-self-token/releases/latest)** (`AppleSilicon.zip` for M-series Macs, `Intel.zip` for Intel Macs) and extract **`DiscordSelfToken.app`**.
  2. Double-click **`DiscordSelfToken.app`**. When macOS displays a security notice, click **Done** *(do not click Move to Trash)*.
  3. Open **System Settings → Privacy & Security**, scroll down to the bottom, and click **Open Anyway** → confirm with your Mac password or Touch ID.
  4. When macOS asks for Keychain permission (`discord Safe Storage`), enter your Mac password and click **Always Allow**. From the next launch onward, just double-click **`DiscordSelfToken.app`** directly!

  <details>
  <summary>Fallback if "Open Anyway" does not appear (Terminal drag-and-drop)</summary>

  Open **Terminal**, type `xattr -cr ` (with a trailing space), drag **`DiscordSelfToken.app`** into the Terminal window, press **Enter**, then double-click the app.
  </details>

#### Option 2 — Run from Source (Python 3.10+)

```powershell
pip install -r requirements.txt

# Launch GUI
python gui.py
# or
run.bat --gui

# Legacy CLI usage
python get_own_token.py                 # print active main account token
python get_own_token.py --check         # masked info only
python get_own_token.py --copy          # copy token to clipboard
python get_own_token.py --user-id <id>  # fetch a specific account by user ID
```

### Build Standalone Executables (PyInstaller)

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm DiscordSelfToken.spec
pyinstaller --clean --noconfirm DiscordSelfTokenCLI.spec
```

Outputs are written to `dist\DiscordSelfToken.exe` and `dist\DiscordSelfTokenCLI.exe`.

<a id="security--privacy"></a>
### Security & Privacy

- Never share your Discord token, paste it in public chats, or commit exported files to Git.
- Exported `JSON` / `TXT` files are only written when you manually click Export and choose a save location; `.gitignore` ignores `discord_tokens_*.json` and `discord_tokens_*.txt` automatically.
- Using user tokens for automated self-bots violates Discord's Terms of Service. This tool is strictly for inspecting and managing your own local sessions.

---

<a id="tiếng-việt"></a>
## 🇻🇳 Tiếng Việt

Công cụ mã nguồn mở **chạy 100% cục bộ (local-only)** trên Windows giúp đọc, kiểm tra trạng thái sống/chết và quản lý **toàn bộ user token Discord của chính bạn** từ các phiên Discord Desktop đã đăng nhập trên máy.

### Tính năng nổi bật

- **100% Cục bộ & Công khai mã nguồn (MIT)**: Không có server trung gian, không upload, không telemetry/tracking, không cần quyền Administrator.
- **Kết nối mạng duy nhất**: Chỉ gọi `https://discord.com/api/v9/users/@me` để kiểm tra token còn sống (`Alive`) và lấy tên/ID tài khoản (có thể tắt trong `⚙ Cài đặt` để quét offline hoàn toàn). Tải avatar từ Discord CDN công khai hoàn toàn không gửi kèm token hay header `Authorization`.
- **Che kín token mặc định**: Toàn bộ token hiển thị dạng che (`8 ký tự đầu + 24 dấu tròn + 4 ký tự cuối`), kèm nút **🛡 Ẩn kỹ (Strict Mask)** che kín cả đầu lẫn đuôi khi chia sẻ màn hình. Bấm **Copy** ghi thẳng vào clipboard mà không làm lộ trên màn hình.
- **Quét đa tài khoản trên cả 2 thế hệ client**:
  - **Discord Phoenix (2.0.x)**: Dùng Win32 `CredEnumerateW` liệt kê toàn bộ tài khoản đã từng đăng nhập trong Windows Credential Manager (hỗ trợ `<uid>:...`, `multi:<uid>:...`, không tiền tố và cả 4 kênh Stable / PTB / Canary / Development).
  - **Discord Electron (1.0.x)**: Quét toàn bộ LevelDB (`*.ldb`, `*.log`), giải mã token `dQw4w9WgXcQ:` bằng AES-256-GCM với khóa DPAPI từ `Local State`.
- **Giao diện tối phong cách Discord & Tương thích 100% CLI cũ**:
  - Kiểm tra song song từng dòng (giới hạn 4 luồng tránh rate-limit, timeout 10s), lọc tìm kiếm (`Ctrl+F`), sắp xếp theo cột, chọn nhiều dòng (`Ctrl`/`Shift`), copy dòng chọn (`Ctrl+C`), copy tất cả Alive, xuất file **JSON / TXT** thủ công, chuyển nhanh **VI / EN** trực tiếp trên giao diện.
  - Tự động co giãn theo mọi độ phân giải & HiDPI Windows 10/11, không hardcode đường dẫn hay thiết bị.
  - Bản CLI (`get_own_token.py` / `DiscordSelfTokenCLI.exe`) giữ nguyên hoàn toàn các cờ `--check`, `--copy`, `--user-id`.

### Hướng dẫn sử dụng

#### Cách 1 — Dùng bản cài sẵn (Windows & macOS — Không cần cài Python, không cần Terminal)
- **Trên Windows (10 / 11)**:
  1. Tải `DiscordSelfToken.exe` tại **[GitHub Releases](https://github.com/hnganh204/discord-self-token/releases/latest)**.
  2. Double-click mở **`DiscordSelfToken.exe`** *(nếu Windows hiện bảng cảnh báo xanh SmartScreen, bấm **More info → Run anyway**)*.
- **Trên macOS (Chip M1/M2/M3/M4 & Intel — Chỉ bấm chuột, làm 1 lần duy nhất)**:
  1. Tải đúng file ZIP tại **[GitHub Releases](https://github.com/hnganh204/discord-self-token/releases/latest)** (`AppleSilicon.zip` cho Mac chip M, `Intel.zip` cho Mac chip Intel) rồi **giải nén** ra **`DiscordSelfToken.app`**.
  2. Double-click vào **`DiscordSelfToken.app`**. Khi macOS hiện bảng thông báo chặn, bấm **Done** *(tuyệt đối không bấm Move to Trash / Chuyển vào thùng rác)*.
  3. Mở **System Settings (Cài đặt hệ thống) → Privacy & Security (Quyền riêng tư & Bảo mật)** → kéo xuống gần cuối trang bấm **Open Anyway (Vẫn mở)** → xác nhận bằng mật khẩu máy hoặc Touch ID.
  4. Khi macOS hỏi quyền đọc Keychain (`discord Safe Storage`), nhập mật khẩu đăng nhập máy Mac rồi bấm **Always Allow (Luôn cho phép)**. Từ lần sau cứ double-click mở thẳng như app bình thường!

  <details>
  <summary>Cách dự phòng nếu máy Mac cũ không hiện nút "Open Anyway"</summary>

  Mở **Terminal**, gõ `xattr -cr ` *(có 1 dấu cách ở cuối)*, kéo thả icon **`DiscordSelfToken.app`** vào cửa sổ Terminal rồi bấm **Enter**, sau đó double-click mở app.
  </details>

#### Cách 2 — Chạy từ mã nguồn (Python 3.10+)

```powershell
pip install -r requirements.txt

# Mở giao diện GUI
python gui.py
# hoặc
run.bat --gui

# Dùng dòng lệnh CLI
python get_own_token.py                 # in token tài khoản chính còn sống
python get_own_token.py --check         # chỉ in thông tin đã che
python get_own_token.py --copy          # copy thẳng token vào clipboard
python get_own_token.py --user-id <id>  # lấy đúng token theo user ID
```

### Tự đóng gói file `.exe` (PyInstaller)

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm DiscordSelfToken.spec
pyinstaller --clean --noconfirm DiscordSelfTokenCLI.spec
```

File sau khi đóng gói nằm tại `dist\DiscordSelfToken.exe` và `dist\DiscordSelfTokenCLI.exe`.

### Lưu ý bảo mật

- Tuyệt đối không chia sẻ token cho người khác, không dán lên nhóm chat công khai và không đẩy file export token lên GitHub.
- Tính năng xuất `JSON` / `TXT` chỉ ghi file khi bạn chủ động bấm xuất và chọn đường dẫn; `.gitignore` đã tự chặn các file xuất token.
- Công cụ chỉ đọc dữ liệu phiên đăng nhập của chính tài khoản Windows hiện hành trên máy chạy ứng dụng.

---

## 💬 Community & License / Cộng đồng & Giấy phép

- **Discord Server:** [https://discord.gg/popostore](https://discord.gg/popostore)
- **License:** Released under the **[MIT License](LICENSE)** — Copyright © 2026 **POPO STORE**.
