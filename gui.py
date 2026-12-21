"""Discord Self Token — Modern Discord-style Dark Desktop GUI (Local Multi-Account).

Depends exclusively on token_core for credential/LevelDB enumeration, verification, masking,
clipboard copy, and export. Prefers PySide6 and falls back seamlessly to PyQt6 if installed.
Supports live Vietnamese / English language switching (default: Vietnamese).
"""

from __future__ import annotations

import hashlib
import sys
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import Signal, Slot

    QT_BINDING = "PySide6"
except ImportError:
    from PyQt6 import QtCore, QtGui, QtWidgets  # type: ignore[no-redef]
    from PyQt6.QtCore import pyqtSignal as Signal, pyqtSlot as Slot

    QT_BINDING = "PyQt6"

import token_core

# ---------- Theme Palette & Constants ----------

APP_VERSION = "v2.1.3"
APP_TITLE = f"Discord Self Token {APP_VERSION} — POPO STORE"
BRAND_NAME = "POPO STORE"
DISCORD_INVITE_URL = "https://discord.gg/popostore"
MACOS_FDA_SETTINGS_URL = "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"
LOGO_ASSET_REL = "assets/popostore_logo.png"

COLOR_BG_MAIN = "#313338"
COLOR_BG_SIDEBAR = "#1E1F22"
COLOR_BG_SURFACE = "#2B2D31"
COLOR_BG_HOVER = "#383A40"
COLOR_BORDER = "#3F4147"
COLOR_PRIMARY = "#5865F2"
COLOR_PRIMARY_HOVER = "#4752C4"
COLOR_PRIMARY_PRESSED = "#3C45A5"
COLOR_ALIVE = "#57F287"
COLOR_DEAD = "#ED4245"
COLOR_CHECKING = "#FEE75C"
COLOR_MUTED = "#949BA4"
COLOR_TEXT = "#F2F3F5"
COLOR_TEXT_SUB = "#B5BAC1"

AVATAR_SIZE = 36
AVATAR_CDN_BASE = "https://cdn.discordapp.com/avatars"
AVATAR_TIMEOUT_SECONDS = 5.0
AVATAR_PALETTE = (
    "#5865F2",
    "#3BA55C",
    "#EB459E",
    "#FAA61A",
    "#00A8FC",
    "#9B59B6",
    "#E67E22",
)
STRICT_MASK_TEXT = "•" * 36

STATUS_CHECKING = "checking"
STATUS_ALIVE = "alive"
STATUS_INVALID = "invalid"
STATUS_UNCHECKED = "unchecked"

SCOPE_ALL = "all"
SCOPE_PHOENIX = "phoenix"
SCOPE_ELECTRON = "electron"

COL_ACCOUNT = 0
COL_USER_ID = 1
COL_SOURCE = 2
COL_STATUS = 3
COL_TOKEN = 4
COL_ACTIONS = 5

LANG_VI = "vi"
LANG_EN = "en"

TEXTS: dict[str, dict[str, str]] = {
    LANG_VI: {
        "subtitle": f"POPO STORE · {APP_VERSION} · discord.gg/popostore",
        "discord_btn": "Discord POPO STORE",
        "discord_tip": "Tham gia Discord POPO STORE (https://discord.gg/popostore)",
        "act_join_discord": "Tham gia Discord POPO STORE",
        "alive_pill": "Alive: {n}",
        "settings": "⚙ Cài đặt",
        "lang_toggle": "VI / EN",
        "lang_tip": "Chuyển ngôn ngữ Tiếng Việt / English",
        "act_default_mask": "Mặc định che token",
        "act_strict_mask": "Ẩn kỹ toàn bộ ký tự",
        "act_disable_verify": "Chế độ nhanh (bỏ kiểm tra online)",
        "act_load_avatars": "Hiển thị ảnh đại diện",
        "stat_total": "Tổng tài khoản",
        "stat_alive": "Đang hoạt động",
        "stat_dead": "Hết hạn",
        "stat_sources": "Phoenix / Electron",
        "scan_all": "↻ Quét tất cả",
        "scanning": "Đang quét...",
        "scan_all_tip": "Quét toàn bộ tài khoản đã đăng nhập (F5)",
        "scan_phoenix": "Phoenix",
        "scan_phoenix_tip": "Quét Discord bản mới",
        "scan_electron": "Electron",
        "scan_electron_tip": "Quét Discord bản cũ",
        "search_placeholder": "Tìm theo tên hoặc User ID... (Ctrl+F)",
        "privacy_strict": "🛡 Ẩn kỹ",
        "privacy_strict_tip": "Che toàn bộ ký tự token khi chia sẻ màn hình",
        "empty_title": "Chưa tìm thấy tài khoản Discord",
        "empty_desc": (
            "Hãy mở và đăng nhập Discord trên máy tính,\n"
            "sau đó bấm Quét lại hoặc nhấn F5."
        ),
        "empty_macos_perm_title": "Cần cấp quyền Full Disk Access trên macOS",
        "empty_macos_perm_desc": (
            "macOS đang chặn ứng dụng đọc thư mục Discord.\n"
            "Bấm nút bên dưới → chọn dấu (+) → thêm DiscordSelfToken.app → bật công tắc xanh → mở lại app."
        ),
        "btn_open_macos_fda": "⚙ Mở Cài đặt Full Disk Access",
        "empty_retry": "Quét lại",
        "col_account": "Tài khoản",
        "col_uid": "User ID",
        "col_source": "Nguồn",
        "col_status": "Trạng thái",
        "col_token": "Token",
        "col_actions": "Thao tác",
        "main_badge": "Chính",
        "btn_show": "Hiện",
        "btn_hide": "Ẩn",
        "btn_copy": "Copy",
        "token_tip": "Nhấp đúp vào dòng để hiện hoặc ẩn token",
        "copy_selected": "Copy đã chọn",
        "copy_selected_tip": "Copy token của các dòng đang chọn (Ctrl+C)",
        "copy_alive": "Copy tất cả Alive",
        "copy_alive_tip": "Copy toàn bộ token đang hoạt động",
        "show_all": "Hiện tất cả",
        "hide_all": "Ẩn tất cả",
        "toggle_all_tip": "Hiện hoặc ẩn toàn bộ token",
        "export_json": "Xuất JSON",
        "export_json_tip": "Lưu danh sách tài khoản ra file JSON",
        "export_txt": "Xuất TXT",
        "export_txt_tip": "Lưu danh sách token ra file TXT",
        "ready": "Sẵn sàng",
        "not_scanned": "Chưa quét",
        "prog_phoenix": "Đang quét tài khoản Phoenix...",
        "prog_electron": "Đang quét tài khoản Electron...",
        "prog_all": "Đang quét tài khoản...",
        "prog_verifying": "Đang kiểm tra {done}/{total}...",
        "err_read_local": "Không thể đọc dữ liệu Discord",
        "scan_cancelled": "Đã hủy quét",
        "scan_empty": "Không tìm thấy tài khoản Discord",
        "scan_offline_done": "Đã tìm thấy {n} tài khoản",
        "scan_done": "Hoàn tất",
        "user_fallback": "User {uid}",
        "unknown": "Không rõ",
        "checking_title": "Đang kiểm tra...",
        "checking_sub": "Vui lòng chờ",
        "unchecked_title": "Chưa kiểm tra",
        "unchecked_sub": "Chế độ nhanh",
        "invalid_title": "Tài khoản hết hạn",
        "invalid_sub": "Token không còn hiệu lực",
        "badge_alive": "● Alive",
        "badge_alive_tip": "Cập nhật lúc {at}",
        "badge_checking": "● Checking...",
        "badge_checking_tip": "Đang kiểm tra trạng thái",
        "badge_unchecked": "● Offline",
        "badge_unchecked_tip": "Chưa kiểm tra online",
        "badge_invalid": "● Invalid",
        "badge_invalid_tip": "{err}",
        "toast_default_mask_on": "Đã bật chế độ mặc định che token",
        "toast_default_mask_off": "Đã tắt chế độ mặc định che token",
        "toast_strict_on": "Đã bật ẩn kỹ toàn bộ token",
        "toast_strict_off": "Đã tắt chế độ ẩn kỹ",
        "toast_verify_off": "Đã bật chế độ nhanh",
        "toast_verify_on": "Đã bật kiểm tra trạng thái tự động",
        "toast_hide_all": "Đã ẩn toàn bộ token",
        "toast_show_all": "Đang hiện toàn bộ token",
        "toast_copied_one": "Đã copy token của {name}",
        "toast_copy_fail": "Copy thất bại, vui lòng thử lại",
        "toast_select_first": "Vui lòng chọn ít nhất 1 dòng",
        "toast_copied_sel": "Đã copy {n} token đã chọn",
        "toast_no_alive": "Không có token Alive để copy",
        "toast_copied_alive": "Đã copy {n} token Alive",
        "toast_copied_uid": "Đã copy User ID: {uid}",
        "toast_no_export": "Chưa có dữ liệu để xuất",
        "toast_exported_json": "Đã xuất {n} tài khoản ra {name}",
        "toast_exported_txt": "Đã xuất {n} token ra {name}",
        "toast_export_fail": "Xuất file thất bại",
        "ctx_copy_token": "Copy Token",
        "ctx_copy_uid": "Copy User ID",
        "ctx_show_token": "Hiện Token",
        "ctx_hide_token": "Ẩn Token",
        "ctx_copy_selected": "Copy {n} Token đang chọn",
        "ctx_open_profile": "Mở hồ sơ Discord",
        "dlg_export_json": "Lưu file JSON",
        "dlg_json_filter": "JSON Files (*.json);;All Files (*.*)",
        "dlg_export_txt": "Lưu file TXT",
        "dlg_txt_filter": "Text Files (*.txt);;All Files (*.*)",
        "footer_summary": "Cập nhật: {time}  ·  {total} tài khoản ({alive} Alive / {invalid} Invalid{extra})  ·  Đã chọn {sel}",
        "footer_unchecked": " / {n} Offline",
    },
    LANG_EN: {
        "subtitle": f"POPO STORE · {APP_VERSION} · discord.gg/popostore",
        "discord_btn": "POPO STORE Discord",
        "discord_tip": "Join POPO STORE Discord (https://discord.gg/popostore)",
        "act_join_discord": "Join POPO STORE Discord",
        "alive_pill": "Alive: {n}",
        "settings": "⚙ Settings",
        "lang_toggle": "EN / VI",
        "lang_tip": "Switch language Vietnamese / English",
        "act_default_mask": "Mask tokens by default",
        "act_strict_mask": "Strict hide (all characters)",
        "act_disable_verify": "Fast mode (skip online check)",
        "act_load_avatars": "Show account avatars",
        "stat_total": "Total Accounts",
        "stat_alive": "Active",
        "stat_dead": "Expired",
        "stat_sources": "Phoenix / Electron",
        "scan_all": "↻ Scan All",
        "scanning": "Scanning...",
        "scan_all_tip": "Scan all signed-in accounts (F5)",
        "scan_phoenix": "Phoenix",
        "scan_phoenix_tip": "Scan Discord Phoenix",
        "scan_electron": "Electron",
        "scan_electron_tip": "Scan Discord Classic",
        "search_placeholder": "Search by name or User ID... (Ctrl+F)",
        "privacy_strict": "🛡 Strict Hide",
        "privacy_strict_tip": "Hide every token character while screen sharing",
        "empty_title": "No Discord accounts found",
        "empty_desc": (
            "Open and sign in to Discord Desktop on this PC,\n"
            "then click Scan Again or press F5."
        ),
        "empty_macos_perm_title": "macOS Full Disk Access Permission Required",
        "empty_macos_perm_desc": (
            "macOS is blocking this app from reading Discord's data folder.\n"
            "Click the button below → press (+) → add DiscordSelfToken.app → toggle ON → reopen the app."
        ),
        "btn_open_macos_fda": "⚙ Open Full Disk Access Settings",
        "empty_retry": "Scan Again",
        "col_account": "Account",
        "col_uid": "User ID",
        "col_source": "Source",
        "col_status": "Status",
        "col_token": "Token",
        "col_actions": "Actions",
        "main_badge": "Main",
        "btn_show": "Show",
        "btn_hide": "Hide",
        "btn_copy": "Copy",
        "token_tip": "Double-click row to show or hide token",
        "copy_selected": "Copy Selected",
        "copy_selected_tip": "Copy selected token(s) (Ctrl+C)",
        "copy_alive": "Copy All Alive",
        "copy_alive_tip": "Copy all active tokens",
        "show_all": "Show All",
        "hide_all": "Hide All",
        "toggle_all_tip": "Show or hide all tokens",
        "export_json": "Export JSON",
        "export_json_tip": "Save accounts as JSON",
        "export_txt": "Export TXT",
        "export_txt_tip": "Save tokens as TXT",
        "ready": "Ready",
        "not_scanned": "Not scanned",
        "prog_phoenix": "Scanning Phoenix accounts...",
        "prog_electron": "Scanning Electron accounts...",
        "prog_all": "Scanning accounts...",
        "prog_verifying": "Checking {done}/{total}...",
        "err_read_local": "Could not read Discord data",
        "scan_cancelled": "Scan cancelled",
        "scan_empty": "No Discord accounts found",
        "scan_offline_done": "Found {n} accounts",
        "scan_done": "Done",
        "user_fallback": "User {uid}",
        "unknown": "Unknown",
        "checking_title": "Checking...",
        "checking_sub": "Please wait",
        "unchecked_title": "Unchecked",
        "unchecked_sub": "Fast mode",
        "invalid_title": "Expired Account",
        "invalid_sub": "Token is no longer valid",
        "badge_alive": "● Alive",
        "badge_alive_tip": "Checked at {at}",
        "badge_checking": "● Checking...",
        "badge_checking_tip": "Checking status",
        "badge_unchecked": "● Offline",
        "badge_unchecked_tip": "Skipped online check",
        "badge_invalid": "● Invalid",
        "badge_invalid_tip": "{err}",
        "toast_default_mask_on": "Default token masking enabled",
        "toast_default_mask_off": "Default token masking disabled",
        "toast_strict_on": "Strict hide enabled",
        "toast_strict_off": "Strict hide disabled",
        "toast_verify_off": "Fast mode enabled",
        "toast_verify_on": "Auto status check enabled",
        "toast_hide_all": "All tokens hidden",
        "toast_show_all": "Showing all tokens",
        "toast_copied_one": "Copied token for {name}",
        "toast_copy_fail": "Copy failed, please try again",
        "toast_select_first": "Select at least one row first",
        "toast_copied_sel": "Copied {n} selected token(s)",
        "toast_no_alive": "No active tokens to copy",
        "toast_copied_alive": "Copied {n} active token(s)",
        "toast_copied_uid": "Copied User ID: {uid}",
        "toast_no_export": "No data to export",
        "toast_exported_json": "Exported {n} account(s) to {name}",
        "toast_exported_txt": "Exported {n} token(s) to {name}",
        "toast_export_fail": "Export failed",
        "ctx_copy_token": "Copy Token",
        "ctx_copy_uid": "Copy User ID",
        "ctx_show_token": "Show Token",
        "ctx_hide_token": "Hide Token",
        "ctx_copy_selected": "Copy {n} Selected Tokens",
        "ctx_open_profile": "Open Discord Profile",
        "dlg_export_json": "Save JSON File",
        "dlg_json_filter": "JSON Files (*.json);;All Files (*.*)",
        "dlg_export_txt": "Save TXT File",
        "dlg_txt_filter": "Text Files (*.txt);;All Files (*.*)",
        "footer_summary": "Updated: {time}  ·  {total} accounts ({alive} Alive / {invalid} Invalid{extra})  ·  Selected {sel}",
        "footer_unchecked": " / {n} Offline",
    },
}

DISCORD_QSS = f"""
QMainWindow, QWidget#CentralRoot {{
    background-color: {COLOR_BG_MAIN};
    color: {COLOR_TEXT};
    font-family: "Segoe UI", "-apple-system", "SF Pro Text", "Helvetica Neue", "Inter", "Arial", sans-serif;
    font-size: 13px;
}}

QFrame#HeaderBar {{
    background-color: {COLOR_BG_SIDEBAR};
    border-bottom: 1px solid #2A2C31;
}}

QProgressBar#ScanProgressBar {{
    background-color: {COLOR_BG_SIDEBAR};
    border: none;
    max-height: 3px;
    min-height: 3px;
}}

QProgressBar#ScanProgressBar::chunk {{
    background-color: {COLOR_PRIMARY};
    border-radius: 1px;
}}

QLabel#TitleLabel {{
    color: {COLOR_TEXT};
    font-size: 17px;
    font-weight: 700;
}}

QLabel#SubtitleLabel {{
    color: {COLOR_MUTED};
    font-size: 12px;
}}

QFrame#AliveCounterPill {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 15px;
}}

QFrame#StatCard {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
}}

QLabel#StatTitle {{
    color: {COLOR_MUTED};
    font-size: 11px;
    font-weight: 600;
}}

QLabel#StatValue {{
    color: {COLOR_TEXT};
    font-size: 19px;
    font-weight: 700;
}}

QFrame#ToolbarFrame {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
}}

QFrame#TableContainer {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
}}

QFrame#BottomActionBar {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
}}

QFrame#StatusFooter {{
    background-color: {COLOR_BG_SIDEBAR};
    border-top: 1px solid #2A2C31;
}}

QFrame#EmptyCard {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px dashed {COLOR_BORDER};
    border-radius: 14px;
}}

QPushButton {{
    background-color: #3F4147;
    color: {COLOR_TEXT};
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: #4E5058;
}}

QPushButton:pressed {{
    background-color: #35373C;
}}

QPushButton:disabled {{
    background-color: #2E3035;
    color: #6D6F78;
}}

QPushButton#PrimaryButton {{
    background-color: {COLOR_PRIMARY};
    color: #FFFFFF;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {COLOR_PRIMARY_HOVER};
}}

QPushButton#PrimaryButton:pressed {{
    background-color: {COLOR_PRIMARY_PRESSED};
}}

QPushButton#PrimaryButton:disabled {{
    background-color: #3C4270;
    color: #A0A5C8;
}}

QPushButton#SuccessButton {{
    background-color: #248046;
    color: #FFFFFF;
}}

QPushButton#SuccessButton:hover {{
    background-color: #1A6334;
}}

QPushButton#SuccessButton:disabled {{
    background-color: #244032;
    color: #7D9A89;
}}

QPushButton#LangButton {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT_SUB};
    border: 1px solid {COLOR_BORDER};
    border-radius: 7px;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 700;
}}

QPushButton#LangButton:hover {{
    background-color: {COLOR_BG_HOVER};
    color: {COLOR_TEXT};
}}

QPushButton#DiscordButton {{
    background-color: rgba(240, 90, 40, 0.16);
    color: #FFB27D;
    border: 1px solid rgba(240, 90, 40, 0.55);
    border-radius: 15px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 700;
}}

QPushButton#DiscordButton:hover {{
    background-color: #F05A28;
    color: #FFFFFF;
    border-color: #FF7847;
}}

QPushButton#DiscordButton:pressed {{
    background-color: #C94418;
}}

QPushButton#PrivacyToggle {{
    background-color: #232428;
    color: {COLOR_TEXT_SUB};
    border: 1px solid {COLOR_BORDER};
    border-radius: 7px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#PrivacyToggle:hover {{
    border-color: {COLOR_PRIMARY};
    color: {COLOR_TEXT};
}}

QPushButton#PrivacyToggle:checked {{
    background-color: rgba(87, 242, 135, 0.14);
    color: {COLOR_ALIVE};
    border: 1px solid rgba(87, 242, 135, 0.55);
}}

QPushButton#RowActionBtn {{
    background-color: #383A40;
    color: {COLOR_TEXT};
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#RowActionBtn:hover {{
    background-color: #4E5058;
}}

QPushButton#RowCopyBtn {{
    background-color: rgba(88, 101, 242, 0.22);
    color: #C9CDFB;
    border: 1px solid rgba(88, 101, 242, 0.45);
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#RowCopyBtn:hover {{
    background-color: {COLOR_PRIMARY};
    color: #FFFFFF;
}}

QToolButton#SettingsButton {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 7px;
    padding: 6px 12px;
    font-weight: 600;
}}

QToolButton#SettingsButton:hover {{
    background-color: {COLOR_BG_HOVER};
}}

QToolButton#SettingsButton::menu-indicator {{
    image: none;
}}

QLineEdit#SearchInput {{
    background-color: {COLOR_BG_SIDEBAR};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 7px;
    padding: 7px 12px;
    selection-background-color: {COLOR_PRIMARY};
}}

QLineEdit#SearchInput:focus {{
    border: 1px solid {COLOR_PRIMARY};
}}

QTableWidget#AccountsTable {{
    background-color: transparent;
    alternate-background-color: rgba(30, 31, 34, 0.35);
    color: {COLOR_TEXT};
    border: none;
    gridline-color: transparent;
    outline: 0;
    selection-background-color: rgba(88, 101, 242, 0.26);
    selection-color: {COLOR_TEXT};
}}

QTableWidget#AccountsTable::item {{
    padding: 6px 10px;
    border-bottom: 1px solid #35373C;
}}

QTableWidget#AccountsTable::item:selected {{
    background-color: rgba(88, 101, 242, 0.26);
    color: {COLOR_TEXT};
}}

QHeaderView::section {{
    background-color: {COLOR_BG_SIDEBAR};
    color: {COLOR_TEXT_SUB};
    padding: 10px 10px;
    border: none;
    border-bottom: 1px solid {COLOR_BORDER};
    font-size: 12px;
    font-weight: 700;
}}

QHeaderView::section:hover {{
    color: {COLOR_TEXT};
    background-color: #25272B;
}}

QMenu {{
    background-color: {COLOR_BG_SIDEBAR};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    padding: 6px;
}}

QMenu::item {{
    padding: 7px 22px 7px 14px;
    border-radius: 5px;
}}

QMenu::item:selected {{
    background-color: {COLOR_PRIMARY};
    color: #FFFFFF;
}}

QMenu::separator {{
    height: 1px;
    background: {COLOR_BORDER};
    margin: 4px 6px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background: #4E5058;
    min-height: 28px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical:hover {{
    background: #6D6F78;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
    height: 0px;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px 4px 2px 4px;
    border-radius: 5px;
}}

QScrollBar::handle:horizontal {{
    background: #4E5058;
    min-width: 28px;
    border-radius: 5px;
}}

QLabel#ToastLabel {{
    background-color: rgba(88, 101, 242, 0.22);
    color: #D7DCFF;
    border: 1px solid rgba(88, 101, 242, 0.55);
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
}}

QLabel#ToastSuccess {{
    background-color: rgba(87, 242, 135, 0.16);
    color: {COLOR_ALIVE};
    border: 1px solid rgba(87, 242, 135, 0.45);
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
}}

QLabel#ToastWarn {{
    background-color: rgba(237, 66, 69, 0.16);
    color: #FF8A8C;
    border: 1px solid rgba(237, 66, 69, 0.45);
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
}}
"""


# ---------- Avatar & App Icon Drawing ----------


def make_initials_avatar(label: str, seed: str, size: int = AVATAR_SIZE) -> QtGui.QPixmap:
    """Draw a circular initial placeholder avatar for offline or missing CDN images."""
    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)

    digest = hashlib.md5((seed or label or "?").encode("utf-8")).digest()
    bg_hex = AVATAR_PALETTE[digest[0] % len(AVATAR_PALETTE)]

    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(bg_hex))
    painter.drawEllipse(0, 0, size, size)

    letter = (label.strip()[:1] or "?").upper()
    font = QtGui.QFont("Segoe UI", max(10, int(size * 0.42)), QtGui.QFont.Weight.Bold)
    painter.setFont(font)
    painter.setPen(QtGui.QColor("#FFFFFF"))
    painter.drawText(
        QtCore.QRect(0, 0, size, size),
        QtCore.Qt.AlignmentFlag.AlignCenter,
        letter,
    )
    painter.end()
    return pixmap


def make_circular_pixmap(raw_bytes: bytes, size: int = AVATAR_SIZE) -> QtGui.QPixmap | None:
    """Crop downloaded public avatar bytes into an antialiased circular QPixmap."""
    image = QtGui.QImage.fromData(raw_bytes)
    if image.isNull():
        return None
    scaled = QtGui.QPixmap.fromImage(image).scaled(
        size,
        size,
        QtCore.Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        QtCore.Qt.TransformationMode.SmoothTransformation,
    )
    output = QtGui.QPixmap(size, size)
    output.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(output)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    path = QtGui.QPainterPath()
    path.addEllipse(0.0, 0.0, float(size), float(size))
    painter.setClipPath(path)
    x_off = (size - scaled.width()) // 2
    y_off = (size - scaled.height()) // 2
    painter.drawPixmap(x_off, y_off, scaled)
    painter.end()
    return output


def resource_path(rel_path: str) -> Path:
    """Resolve bundled asset path cleanly for both PyInstaller onefile and source runs."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / rel_path


def load_brand_pixmap(size: int = 44) -> QtGui.QPixmap | None:
    """Load the bundled POPO STORE transparent logo scaled smoothly for HiDPI displays."""
    logo_file = resource_path(LOGO_ASSET_REL)
    if not logo_file.exists():
        return None
    pixmap = QtGui.QPixmap(str(logo_file))
    if pixmap.isNull():
        return None
    return pixmap.scaled(
        size,
        size,
        QtCore.Qt.AspectRatioMode.KeepAspectRatio,
        QtCore.Qt.TransformationMode.SmoothTransformation,
    )


def build_app_icon() -> QtGui.QIcon:
    """Return the POPO STORE logo icon (with built-in fallback if asset is missing)."""
    logo_file = resource_path(LOGO_ASSET_REL)
    if logo_file.exists():
        icon = QtGui.QIcon(str(logo_file))
        if not icon.isNull():
            return icon

    size = 64
    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)

    grad = QtGui.QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QtGui.QColor("#7289DA"))
    grad.setColorAt(1.0, QtGui.QColor("#4752C4"))
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(grad)
    painter.drawRoundedRect(4, 4, size - 8, size - 8, 16, 16)

    painter.setPen(QtGui.QColor("#FFFFFF"))
    font = QtGui.QFont("Segoe UI", 26, QtGui.QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(QtCore.QRect(0, 0, size, size), QtCore.Qt.AlignmentFlag.AlignCenter, "D")
    painter.end()
    return QtGui.QIcon(pixmap)


# ---------- Background Scan Worker & Avatar Bridge ----------


class ScanWorker(QtCore.QObject):
    """Runs credential/LevelDB enumeration and concurrent verification off the UI thread."""

    progress_changed = Signal(str, int, int)
    candidates_enumerated = Signal(list)
    account_verified = Signal(dict)
    scan_finished = Signal(bool, str)

    def __init__(
        self,
        scope: str,
        auto_verify: bool,
        cancel_event: threading.Event,
        lang: str,
    ) -> None:
        super().__init__()
        self._scope = scope
        self._auto_verify = auto_verify
        self._cancel_event = cancel_event
        self._lang = lang

    def _tr(self, key: str, **kwargs: Any) -> str:
        tpl = TEXTS.get(self._lang, TEXTS[LANG_VI])[key]
        return tpl.format(**kwargs) if kwargs else tpl

    @Slot()
    def run(self) -> None:
        include_phoenix = self._scope in (SCOPE_ALL, SCOPE_PHOENIX)
        include_electron = self._scope in (SCOPE_ALL, SCOPE_ELECTRON)

        if self._scope == SCOPE_PHOENIX:
            self.progress_changed.emit(self._tr("prog_phoenix"), 0, 0)
        elif self._scope == SCOPE_ELECTRON:
            self.progress_changed.emit(self._tr("prog_electron"), 0, 0)
        else:
            self.progress_changed.emit(self._tr("prog_all"), 0, 0)

        try:
            candidates = token_core.enumerate_all_tokens(
                include_phoenix=include_phoenix,
                include_electron=include_electron,
            )
        except (OSError, RuntimeError, ValueError, ImportError) as exc:
            self.scan_finished.emit(False, f"{self._tr('err_read_local')} ({exc.__class__.__name__})")
            return

        if self._cancel_event.is_set():
            self.scan_finished.emit(False, self._tr("scan_cancelled"))
            return

        if not candidates:
            self.candidates_enumerated.emit([])
            self.scan_finished.emit(True, self._tr("scan_empty"))
            return

        if not self._auto_verify:
            unchecked_rows = [token_core.build_unchecked_result(c) for c in candidates]
            self.candidates_enumerated.emit(unchecked_rows)
            self.scan_finished.emit(True, self._tr("scan_offline_done", n=len(unchecked_rows)))
            return

        # Emit all candidates immediately in Checking state so rows populate before network finishes.
        initial_rows: list[dict[str, Any]] = []
        for cand in candidates:
            initial_rows.append(
                {
                    "token": cand["token"],
                    "user_id": cand.get("user_id", ""),
                    "username": "",
                    "global_name": None,
                    "avatar": None,
                    "source": cand.get("source", token_core.SOURCE_ELECTRON),
                    "alive": False,
                    "error": None,
                    "checked_at": "",
                    "is_main": bool(cand.get("is_main", False)),
                    "status": STATUS_CHECKING,
                }
            )
        self.candidates_enumerated.emit(initial_rows)

        total = len(candidates)
        completed = 0
        lock = threading.Lock()
        self.progress_changed.emit(self._tr("prog_verifying", done=0, total=total), 0, total)

        def _on_single_done(result: dict[str, Any]) -> None:
            nonlocal completed
            if self._cancel_event.is_set():
                return
            enriched = dict(result)
            enriched["status"] = STATUS_ALIVE if result.get("alive") else STATUS_INVALID
            with lock:
                completed += 1
                done_now = completed
            self.account_verified.emit(enriched)
            self.progress_changed.emit(
                self._tr("prog_verifying", done=done_now, total=total),
                done_now,
                total,
            )

        token_core.verify_tokens(
            candidates,
            max_workers=token_core.DEFAULT_VERIFY_WORKERS,
            on_result=_on_single_done,
            cancel_event=self._cancel_event,
        )

        if self._cancel_event.is_set():
            self.scan_finished.emit(False, self._tr("scan_cancelled"))
            return
        self.scan_finished.emit(True, self._tr("scan_done"))


class AvatarSignalBridge(QtCore.QObject):
    """Transfers downloaded public CDN avatar bytes back to the GUI thread (no token sent)."""

    avatar_loaded = Signal(str, bytes)


# ---------- Custom Table Cell Widgets ----------


@dataclass
class AccountCellWidgets:
    avatar_label: QtWidgets.QLabel
    display_label: QtWidgets.QLabel
    handle_label: QtWidgets.QLabel
    main_tag: QtWidgets.QLabel


class BadgeLabel(QtWidgets.QLabel):
    """Rounded pill badge widget."""

    def __init__(self, parent: QtWidgets.QWidget | None = None, text: str = "") -> None:
        super().__init__(text, parent)
        self.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(25)

    def apply_style(self, text: str, fg_color: str, bg_color: str, border_color: str) -> None:
        self.setText(text)
        self.setStyleSheet(
            f"QLabel {{"
            f"  color: {fg_color};"
            f"  background-color: {bg_color};"
            f"  border: 1px solid {border_color};"
            f"  border-radius: 12px;"
            f"  padding: 2px 10px;"
            f"  font-size: 12px;"
            f"  font-weight: 700;"
            f"}}"
        )


def make_stat_card(
    title: str,
    accent_color: str,
    parent: QtWidgets.QWidget,
) -> tuple[QtWidgets.QFrame, QtWidgets.QLabel, QtWidgets.QLabel]:
    card = QtWidgets.QFrame(parent)
    card.setObjectName("StatCard")
    card.setFixedHeight(62)

    layout = QtWidgets.QVBoxLayout(card)
    layout.setContentsMargins(14, 8, 14, 8)
    layout.setSpacing(2)

    title_lbl = QtWidgets.QLabel(title, card)
    title_lbl.setObjectName("StatTitle")
    value_lbl = QtWidgets.QLabel("0", card)
    value_lbl.setObjectName("StatValue")
    value_lbl.setStyleSheet(f"color: {accent_color}; font-size: 19px; font-weight: 700;")

    layout.addWidget(title_lbl)
    layout.addWidget(value_lbl)
    return card, title_lbl, value_lbl


# ---------- Main Window ----------


class DiscordSelfTokenWindow(QtWidgets.QMainWindow):
    def __init__(self, auto_scan_on_start: bool = True, lang: str = LANG_VI) -> None:
        super().__init__()
        self._lang: str = lang if lang in TEXTS else LANG_VI
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(820, 520)
        self._fit_window_to_screen()

        # In-memory state only (never logged or auto-saved)
        self._records: dict[str, dict[str, Any]] = {}
        self._row_order: list[str] = []
        self._revealed_tokens: set[str] = set()
        self._avatar_cache: dict[str, QtGui.QPixmap] = {}
        self._avatar_pending: set[str] = set()
        self._account_widgets: dict[str, AccountCellWidgets] = {}
        self._status_badges: dict[str, BadgeLabel] = {}
        self._toggle_buttons: dict[str, QtWidgets.QPushButton] = {}
        self._copy_buttons: dict[str, QtWidgets.QPushButton] = {}

        # Privacy defaults: tokens stay masked unless explicitly revealed by user
        self._default_masked: bool = True
        self._strict_mask_mode: bool = False
        self._auto_verify: bool = True
        self._load_cdn_avatars: bool = True
        self._all_revealed: bool = False
        self._last_scan_time: str = ""
        self._scanning: bool = False

        # Sort state (None = default rule: Alive first, then username)
        self._sort_column: int | None = None
        self._sort_ascending: bool = True

        # Background threads
        self._cancel_event = threading.Event()
        self._scan_thread: QtCore.QThread | None = None
        self._scan_worker: ScanWorker | None = None
        self._avatar_bridge = AvatarSignalBridge(self)
        self._avatar_bridge.avatar_loaded.connect(self._on_avatar_bytes_loaded)
        self._avatar_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="avatar-fetch")

        self._toast_timer = QtCore.QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._clear_toast)

        self._build_ui()
        self._setup_shortcuts()
        self._apply_language()
        self._update_counters_and_buttons()

        if auto_scan_on_start:
            QtCore.QTimer.singleShot(150, lambda: self.start_scan(SCOPE_ALL))

    def _tr(self, key: str, **kwargs: Any) -> str:
        tpl = TEXTS[self._lang][key]
        return tpl.format(**kwargs) if kwargs else tpl

    # ----- Responsive Geometry (Adapts to Laptop 1366x768, 125%-200% HiDPI, 4K) -----

    def _fit_window_to_screen(self) -> None:
        screen = QtWidgets.QApplication.primaryScreen()
        if screen is None:
            self.resize(1120, 680)
            return
        avail = screen.availableGeometry()
        width = max(820, min(1140, int(avail.width() * 0.90)))
        height = max(520, min(700, int(avail.height() * 0.88)))
        self.resize(width, height)
        self.move(
            avail.x() + (avail.width() - width) // 2,
            avail.y() + (avail.height() - height) // 2,
        )

    # ----- UI Construction -----

    def _build_ui(self) -> None:
        root = QtWidgets.QWidget(self)
        root.setObjectName("CentralRoot")
        self.setCentralWidget(root)

        outer = QtWidgets.QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._build_header())

        self.progress_bar = QtWidgets.QProgressBar(root)
        self.progress_bar.setObjectName("ScanProgressBar")
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        outer.addWidget(self.progress_bar)

        body = QtWidgets.QWidget(root)
        body_layout = QtWidgets.QVBoxLayout(body)
        body_layout.setContentsMargins(16, 14, 16, 12)
        body_layout.setSpacing(12)

        body_layout.addLayout(self._build_stat_strip())
        body_layout.addWidget(self._build_toolbar())

        self.stack = QtWidgets.QStackedWidget(body)
        self.stack.addWidget(self._build_empty_state())
        self.stack.addWidget(self._build_table_card())
        self.stack.setCurrentIndex(0)
        body_layout.addWidget(self.stack, 1)

        body_layout.addWidget(self._build_bottom_action_bar())
        outer.addWidget(body, 1)
        outer.addWidget(self._build_footer())

    def _build_header(self) -> QtWidgets.QFrame:
        header = QtWidgets.QFrame(self)
        header.setObjectName("HeaderBar")
        header.setFixedHeight(68)

        layout = QtWidgets.QHBoxLayout(header)
        layout.setContentsMargins(18, 10, 18, 10)
        layout.setSpacing(10)

        logo = QtWidgets.QLabel(header)
        brand_pm = load_brand_pixmap(48)
        logo.setPixmap(brand_pm if brand_pm is not None else build_app_icon().pixmap(42, 42))
        logo.setFixedSize(48, 48)
        logo.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        logo.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        logo.setToolTip(DISCORD_INVITE_URL)
        logo.mousePressEvent = lambda _e: self._open_discord_server()
        layout.addWidget(logo)

        title_col = QtWidgets.QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        title_lbl = QtWidgets.QLabel("Discord Self Token", header)
        title_lbl.setObjectName("TitleLabel")
        self.subtitle_lbl = QtWidgets.QLabel("", header)
        self.subtitle_lbl.setObjectName("SubtitleLabel")
        title_col.addWidget(title_lbl)
        title_col.addWidget(self.subtitle_lbl)
        layout.addLayout(title_col)

        layout.addStretch(1)

        self.btn_discord = QtWidgets.QPushButton("", header)
        self.btn_discord.setObjectName("DiscordButton")
        self.btn_discord.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_discord.clicked.connect(self._open_discord_server)
        layout.addWidget(self.btn_discord)

        pill = QtWidgets.QFrame(header)
        pill.setObjectName("AliveCounterPill")
        pill_layout = QtWidgets.QHBoxLayout(pill)
        pill_layout.setContentsMargins(12, 5, 14, 5)
        pill_layout.setSpacing(8)

        self.status_dot = QtWidgets.QLabel("●", pill)
        self.status_dot.setStyleSheet(f"color: {COLOR_MUTED}; font-size: 13px;")
        self.alive_counter_label = QtWidgets.QLabel("", pill)
        self.alive_counter_label.setStyleSheet(f"color: {COLOR_TEXT}; font-weight: 700;")
        pill_layout.addWidget(self.status_dot)
        pill_layout.addWidget(self.alive_counter_label)
        layout.addWidget(pill)

        self.btn_lang = QtWidgets.QPushButton("", header)
        self.btn_lang.setObjectName("LangButton")
        self.btn_lang.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_lang.clicked.connect(self.toggle_language)
        layout.addWidget(self.btn_lang)

        self.btn_settings = QtWidgets.QToolButton(header)
        self.btn_settings.setObjectName("SettingsButton")
        self.btn_settings.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_settings.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)

        settings_menu = QtWidgets.QMenu(self.btn_settings)

        self.act_default_mask = QtGui.QAction("", self)
        self.act_default_mask.setCheckable(True)
        self.act_default_mask.setChecked(True)
        self.act_default_mask.toggled.connect(self._on_default_mask_toggled)
        settings_menu.addAction(self.act_default_mask)

        self.act_strict_mask = QtGui.QAction("", self)
        self.act_strict_mask.setCheckable(True)
        self.act_strict_mask.setChecked(False)
        self.act_strict_mask.toggled.connect(self._on_strict_mask_toggled)
        settings_menu.addAction(self.act_strict_mask)

        settings_menu.addSeparator()

        self.act_disable_verify = QtGui.QAction("", self)
        self.act_disable_verify.setCheckable(True)
        self.act_disable_verify.setChecked(False)
        self.act_disable_verify.toggled.connect(self._on_disable_verify_toggled)
        settings_menu.addAction(self.act_disable_verify)

        self.act_load_avatars = QtGui.QAction("", self)
        self.act_load_avatars.setCheckable(True)
        self.act_load_avatars.setChecked(True)
        self.act_load_avatars.toggled.connect(self._on_load_avatars_toggled)
        settings_menu.addAction(self.act_load_avatars)

        settings_menu.addSeparator()

        self.act_join_discord = QtGui.QAction("", self)
        self.act_join_discord.triggered.connect(self._open_discord_server)
        settings_menu.addAction(self.act_join_discord)

        self.btn_settings.setMenu(settings_menu)
        layout.addWidget(self.btn_settings)
        return header

    def _build_stat_strip(self) -> QtWidgets.QHBoxLayout:
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)

        card_total, self.stat_total_title, self.stat_total = make_stat_card("", COLOR_TEXT, self)
        card_alive, self.stat_alive_title, self.stat_alive = make_stat_card("", COLOR_ALIVE, self)
        card_dead, self.stat_dead_title, self.stat_dead = make_stat_card("", "#FF7A7D", self)
        card_src, self.stat_sources_title, self.stat_sources = make_stat_card("", "#C9CDFB", self)

        for card in (card_total, card_alive, card_dead, card_src):
            row.addWidget(card, 1)
        return row

    def _build_toolbar(self) -> QtWidgets.QFrame:
        bar = QtWidgets.QFrame(self)
        bar.setObjectName("ToolbarFrame")

        layout = QtWidgets.QHBoxLayout(bar)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        self.btn_scan_all = QtWidgets.QPushButton("", bar)
        self.btn_scan_all.setObjectName("PrimaryButton")
        self.btn_scan_all.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_scan_all.clicked.connect(lambda: self.start_scan(SCOPE_ALL))
        layout.addWidget(self.btn_scan_all)

        self.btn_scan_phoenix = QtWidgets.QPushButton("", bar)
        self.btn_scan_phoenix.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_scan_phoenix.clicked.connect(lambda: self.start_scan(SCOPE_PHOENIX))
        layout.addWidget(self.btn_scan_phoenix)

        self.btn_scan_electron = QtWidgets.QPushButton("", bar)
        self.btn_scan_electron.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_scan_electron.clicked.connect(lambda: self.start_scan(SCOPE_ELECTRON))
        layout.addWidget(self.btn_scan_electron)

        layout.addSpacing(4)

        self.search_input = QtWidgets.QLineEdit(bar)
        self.search_input.setObjectName("SearchInput")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._apply_search_filter)
        layout.addWidget(self.search_input, 1)

        self.btn_privacy_strict = QtWidgets.QPushButton("", bar)
        self.btn_privacy_strict.setObjectName("PrivacyToggle")
        self.btn_privacy_strict.setCheckable(True)
        self.btn_privacy_strict.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_privacy_strict.toggled.connect(self._sync_strict_mask_from_button)
        layout.addWidget(self.btn_privacy_strict)

        return bar

    def _build_empty_state(self) -> QtWidgets.QWidget:
        wrapper = QtWidgets.QWidget(self)
        v_layout = QtWidgets.QVBoxLayout(wrapper)
        v_layout.setContentsMargins(40, 32, 40, 32)
        v_layout.addStretch(1)

        card = QtWidgets.QFrame(wrapper)
        card.setObjectName("EmptyCard")
        card.setMaximumWidth(560)
        c_layout = QtWidgets.QVBoxLayout(card)
        c_layout.setContentsMargins(32, 34, 32, 34)
        c_layout.setSpacing(10)
        c_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        icon_lbl = QtWidgets.QLabel("🔐", card)
        icon_lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 38px;")
        c_layout.addWidget(icon_lbl)

        self.empty_title = QtWidgets.QLabel("", card)
        self.empty_title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.empty_title.setStyleSheet(f"color: {COLOR_TEXT}; font-size: 16px; font-weight: 700;")
        c_layout.addWidget(self.empty_title)

        self.empty_desc = QtWidgets.QLabel("", card)
        self.empty_desc.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.empty_desc.setWordWrap(True)
        self.empty_desc.setStyleSheet(f"color: {COLOR_MUTED}; font-size: 13px;")
        c_layout.addWidget(self.empty_desc)

        c_layout.addSpacing(8)
        btn_row = QtWidgets.QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        self.btn_empty_retry = QtWidgets.QPushButton("", card)
        self.btn_empty_retry.setObjectName("PrimaryButton")
        self.btn_empty_retry.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_empty_retry.setMinimumWidth(140)
        self.btn_empty_retry.clicked.connect(lambda: self.start_scan(SCOPE_ALL))
        btn_row.addWidget(self.btn_empty_retry)

        self.btn_macos_fda = QtWidgets.QPushButton("", card)
        self.btn_macos_fda.setObjectName("DiscordButton")
        self.btn_macos_fda.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_macos_fda.clicked.connect(self._open_macos_fda_settings)
        self.btn_macos_fda.setVisible(token_core.IS_MACOS)
        btn_row.addWidget(self.btn_macos_fda)

        c_layout.addLayout(btn_row)

        h_center = QtWidgets.QHBoxLayout()
        h_center.addStretch(1)
        h_center.addWidget(card)
        h_center.addStretch(1)
        v_layout.addLayout(h_center)
        v_layout.addStretch(1)
        return wrapper

    def _build_table_card(self) -> QtWidgets.QFrame:
        container = QtWidgets.QFrame(self)
        container.setObjectName("TableContainer")
        c_layout = QtWidgets.QVBoxLayout(container)
        c_layout.setContentsMargins(1, 1, 1, 1)
        c_layout.setSpacing(0)

        table = QtWidgets.QTableWidget(0, 6, container)
        table.setObjectName("AccountsTable")
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(60)
        table.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        table.customContextMenuRequested.connect(self._show_context_menu)
        table.cellDoubleClicked.connect(self._on_cell_double_clicked)
        table.itemSelectionChanged.connect(self._update_counters_and_buttons)

        header = table.horizontalHeader()
        header.setHighlightSections(False)
        header.setDefaultAlignment(
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter
        )
        header.setSectionResizeMode(COL_ACCOUNT, QtWidgets.QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(COL_USER_ID, QtWidgets.QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(COL_SOURCE, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(COL_STATUS, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(COL_TOKEN, QtWidgets.QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(COL_ACTIONS, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.sectionClicked.connect(self._on_header_clicked)

        table.setColumnWidth(COL_ACCOUNT, 240)
        table.setColumnWidth(COL_USER_ID, 175)
        table.setColumnWidth(COL_SOURCE, 114)
        table.setColumnWidth(COL_STATUS, 122)
        table.setColumnWidth(COL_ACTIONS, 148)

        self.table = table
        c_layout.addWidget(table)
        return container

    def _build_bottom_action_bar(self) -> QtWidgets.QFrame:
        bar = QtWidgets.QFrame(self)
        bar.setObjectName("BottomActionBar")

        layout = QtWidgets.QHBoxLayout(bar)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        self.btn_copy_selected = QtWidgets.QPushButton("", bar)
        self.btn_copy_selected.setObjectName("PrimaryButton")
        self.btn_copy_selected.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_copy_selected.clicked.connect(self.copy_selected_tokens)
        layout.addWidget(self.btn_copy_selected)

        self.btn_copy_alive = QtWidgets.QPushButton("", bar)
        self.btn_copy_alive.setObjectName("SuccessButton")
        self.btn_copy_alive.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_copy_alive.clicked.connect(self.copy_all_alive_tokens)
        layout.addWidget(self.btn_copy_alive)

        self.btn_toggle_all = QtWidgets.QPushButton("", bar)
        self.btn_toggle_all.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_all.clicked.connect(self.toggle_all_visibility)
        layout.addWidget(self.btn_toggle_all)

        layout.addStretch(1)

        self.btn_export_json = QtWidgets.QPushButton("", bar)
        self.btn_export_json.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_export_json.clicked.connect(self.export_json)
        layout.addWidget(self.btn_export_json)

        self.btn_export_txt = QtWidgets.QPushButton("", bar)
        self.btn_export_txt.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_export_txt.clicked.connect(self.export_txt)
        layout.addWidget(self.btn_export_txt)

        return bar

    def _build_footer(self) -> QtWidgets.QFrame:
        footer = QtWidgets.QFrame(self)
        footer.setObjectName("StatusFooter")
        footer.setFixedHeight(38)

        layout = QtWidgets.QHBoxLayout(footer)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(12)

        self.footer_status = QtWidgets.QLabel("", footer)
        self.footer_status.setStyleSheet(f"color: {COLOR_TEXT_SUB}; font-size: 12px;")
        layout.addWidget(self.footer_status, 1)

        self.toast_label = QtWidgets.QLabel("", footer)
        self.toast_label.setObjectName("ToastLabel")
        self.toast_label.setVisible(False)
        layout.addWidget(self.toast_label)

        return footer

    def _setup_shortcuts(self) -> None:
        sc_refresh = QtGui.QShortcut(QtGui.QKeySequence("F5"), self)
        sc_refresh.activated.connect(lambda: self.start_scan(SCOPE_ALL))

        sc_search = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+F"), self)
        sc_search.activated.connect(self._focus_search)

        sc_copy = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+C"), self.table)
        sc_copy.setContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        sc_copy.activated.connect(self.copy_selected_tokens)

    # ----- Language Switching (Vietnamese / English) -----

    def toggle_language(self) -> None:
        self._lang = LANG_EN if self._lang == LANG_VI else LANG_VI
        self._apply_language()
        if self._row_order:
            selected = set(self._get_selected_tokens())
            self._rebuild_table(restore_selection=selected)
        self._update_counters_and_buttons()

    def _open_discord_server(self) -> None:
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(DISCORD_INVITE_URL))

    def _open_macos_fda_settings(self) -> None:
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(MACOS_FDA_SETTINGS_URL))

    def _refresh_empty_state_copy(self) -> None:
        if token_core.IS_MACOS and token_core.is_macos_permission_blocked():
            self.empty_title.setText(self._tr("empty_macos_perm_title"))
            self.empty_desc.setText(self._tr("empty_macos_perm_desc"))
            self.btn_macos_fda.setVisible(True)
        else:
            self.empty_title.setText(self._tr("empty_title"))
            self.empty_desc.setText(self._tr("empty_desc"))
            self.btn_macos_fda.setVisible(token_core.IS_MACOS)

    def _apply_language(self) -> None:
        self.subtitle_lbl.setText(self._tr("subtitle"))
        self.btn_discord.setText(self._tr("discord_btn"))
        self.btn_discord.setToolTip(self._tr("discord_tip"))
        self.btn_lang.setText(self._tr("lang_toggle"))
        self.btn_lang.setToolTip(self._tr("lang_tip"))
        self.btn_settings.setText(self._tr("settings"))

        self.act_default_mask.setText(self._tr("act_default_mask"))
        self.act_strict_mask.setText(self._tr("act_strict_mask"))
        self.act_disable_verify.setText(self._tr("act_disable_verify"))
        self.act_load_avatars.setText(self._tr("act_load_avatars"))
        self.act_join_discord.setText(self._tr("act_join_discord"))

        self.stat_total_title.setText(self._tr("stat_total"))
        self.stat_alive_title.setText(self._tr("stat_alive"))
        self.stat_dead_title.setText(self._tr("stat_dead"))
        self.stat_sources_title.setText(self._tr("stat_sources"))

        self.btn_scan_all.setText(self._tr("scanning") if self._scanning else self._tr("scan_all"))
        self.btn_scan_all.setToolTip(self._tr("scan_all_tip"))
        self.btn_scan_phoenix.setText(self._tr("scan_phoenix"))
        self.btn_scan_phoenix.setToolTip(self._tr("scan_phoenix_tip"))
        self.btn_scan_electron.setText(self._tr("scan_electron"))
        self.btn_scan_electron.setToolTip(self._tr("scan_electron_tip"))

        self.search_input.setPlaceholderText(self._tr("search_placeholder"))
        self.btn_privacy_strict.setText(self._tr("privacy_strict"))
        self.btn_privacy_strict.setToolTip(self._tr("privacy_strict_tip"))

        self.btn_macos_fda.setText(self._tr("btn_open_macos_fda"))
        self.btn_empty_retry.setText(self._tr("empty_retry"))
        self._refresh_empty_state_copy()

        self.table.setHorizontalHeaderLabels(
            [
                self._tr("col_account"),
                self._tr("col_uid"),
                self._tr("col_source"),
                self._tr("col_status"),
                self._tr("col_token"),
                self._tr("col_actions"),
            ]
        )

        self.btn_copy_selected.setText(self._tr("copy_selected"))
        self.btn_copy_selected.setToolTip(self._tr("copy_selected_tip"))
        self.btn_copy_alive.setText(self._tr("copy_alive"))
        self.btn_copy_alive.setToolTip(self._tr("copy_alive_tip"))
        self.btn_toggle_all.setText(self._tr("hide_all") if self._all_revealed else self._tr("show_all"))
        self.btn_toggle_all.setToolTip(self._tr("toggle_all_tip"))
        self.btn_export_json.setText(self._tr("export_json"))
        self.btn_export_json.setToolTip(self._tr("export_json_tip"))
        self.btn_export_txt.setText(self._tr("export_txt"))
        self.btn_export_txt.setToolTip(self._tr("export_txt_tip"))

        if not self._scanning and not self._last_scan_time:
            self.footer_status.setText(self._tr("ready"))

    # ----- Privacy Masking & Toasts -----

    def _format_token_for_display(self, token: str) -> str:
        """Always mask token unless the user explicitly revealed that specific row."""
        if not token:
            return ""
        if token in self._revealed_tokens:
            return token
        if self._strict_mask_mode:
            return STRICT_MASK_TEXT
        return token_core.mask_token(token)

    def _show_toast(self, message: str, level: str = "info", duration_ms: int = 3200) -> None:
        style_id = {
            "success": "ToastSuccess",
            "warn": "ToastWarn",
        }.get(level, "ToastLabel")
        self.toast_label.setObjectName(style_id)
        self.toast_label.style().unpolish(self.toast_label)
        self.toast_label.style().polish(self.toast_label)
        self.toast_label.setText(message)
        self.toast_label.setVisible(True)
        self._toast_timer.start(duration_ms)

    def _clear_toast(self) -> None:
        self.toast_label.setVisible(False)
        self.toast_label.setText("")

    def _focus_search(self) -> None:
        self.search_input.setFocus()
        self.search_input.selectAll()

    # ----- Settings Handlers -----

    def _on_default_mask_toggled(self, checked: bool) -> None:
        self._default_masked = checked
        if checked:
            self._revealed_tokens.clear()
            self._all_revealed = False
            self.btn_toggle_all.setText(self._tr("show_all"))
            self._refresh_all_token_cells()
            self._show_toast(self._tr("toast_default_mask_on"), "info")
        else:
            self._show_toast(self._tr("toast_default_mask_off"), "warn")

    def _sync_strict_mask_from_button(self, checked: bool) -> None:
        if self.act_strict_mask.isChecked() != checked:
            self.act_strict_mask.setChecked(checked)
        else:
            self._on_strict_mask_toggled(checked)

    def _on_strict_mask_toggled(self, checked: bool) -> None:
        self._strict_mask_mode = checked
        if self.btn_privacy_strict.isChecked() != checked:
            self.btn_privacy_strict.blockSignals(True)
            self.btn_privacy_strict.setChecked(checked)
            self.btn_privacy_strict.blockSignals(False)
        if checked:
            self._revealed_tokens.clear()
            self._all_revealed = False
            self.btn_toggle_all.setText(self._tr("show_all"))
        self._refresh_all_token_cells()
        tip = self._tr("toast_strict_on") if checked else self._tr("toast_strict_off")
        self._show_toast(tip, "info")

    def _on_disable_verify_toggled(self, checked: bool) -> None:
        self._auto_verify = not checked
        tip = self._tr("toast_verify_off") if checked else self._tr("toast_verify_on")
        self._show_toast(tip, "info")

    def _on_load_avatars_toggled(self, checked: bool) -> None:
        self._load_cdn_avatars = checked
        if checked:
            for rec in self._records.values():
                self._request_avatar_if_needed(rec)
        else:
            self._refresh_all_account_avatars()

    # ----- Background Scan Lifecycle -----

    def start_scan(self, scope: str = SCOPE_ALL) -> None:
        if self._scanning:
            return
        self._scanning = True
        self._cancel_event.clear()
        self._set_scan_controls_enabled(False)
        self.btn_scan_all.setText(self._tr("scanning"))
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(True)

        # Reset revealed plaintext state on every new scan when default masking is active.
        if self._default_masked:
            self._revealed_tokens.clear()
            self._all_revealed = False
            self.btn_toggle_all.setText(self._tr("show_all"))

        self._scan_thread = QtCore.QThread(self)
        self._scan_worker = ScanWorker(scope, self._auto_verify, self._cancel_event, self._lang)
        self._scan_worker.moveToThread(self._scan_thread)

        self._scan_thread.started.connect(self._scan_worker.run)
        self._scan_worker.progress_changed.connect(self._on_scan_progress)
        self._scan_worker.candidates_enumerated.connect(self._on_candidates_enumerated)
        self._scan_worker.account_verified.connect(self._on_account_verified)
        self._scan_worker.scan_finished.connect(self._on_scan_finished)
        self._scan_worker.scan_finished.connect(self._scan_thread.quit)
        self._scan_thread.finished.connect(self._cleanup_scan_thread)
        self._scan_thread.start()

    def _set_scan_controls_enabled(self, enabled: bool) -> None:
        self.btn_scan_all.setEnabled(enabled)
        self.btn_scan_phoenix.setEnabled(enabled)
        self.btn_scan_electron.setEnabled(enabled)
        self.btn_empty_retry.setEnabled(enabled)

    @Slot(str, int, int)
    def _on_scan_progress(self, text: str, current: int, total: int) -> None:
        self.footer_status.setText(text)
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(current)
        else:
            self.progress_bar.setRange(0, 0)

    @Slot(list)
    def _on_candidates_enumerated(self, rows: list[dict[str, Any]]) -> None:
        self._records.clear()
        self._row_order.clear()
        for row in rows:
            token = str(row.get("token") or "")
            if not token or token in self._records:
                continue
            item = dict(row)
            if "status" not in item:
                if item.get("unchecked"):
                    item["status"] = STATUS_UNCHECKED
                elif item.get("alive"):
                    item["status"] = STATUS_ALIVE
                elif item.get("error"):
                    item["status"] = STATUS_INVALID
                else:
                    item["status"] = STATUS_CHECKING
            self._records[token] = item
            self._row_order.append(token)
            if not self._default_masked and not self._strict_mask_mode:
                self._revealed_tokens.add(token)

        self._rebuild_table()
        self._update_counters_and_buttons()

    @Slot(dict)
    def _on_account_verified(self, result: dict[str, Any]) -> None:
        token = str(result.get("token") or "")
        if not token:
            return
        prev = self._records.get(token, {})
        merged = dict(prev)
        merged.update(result)
        merged["status"] = STATUS_ALIVE if result.get("alive") else STATUS_INVALID
        self._records[token] = merged

        if token not in self._row_order:
            self._row_order.append(token)
            self._rebuild_table()
        else:
            self._update_single_row(token)
        self._request_avatar_if_needed(merged)
        self._update_counters_and_buttons()

    @Slot(bool, str)
    def _on_scan_finished(self, ok: bool, summary: str) -> None:
        self._scanning = False
        self._set_scan_controls_enabled(True)
        self.btn_scan_all.setText(self._tr("scan_all"))
        self.progress_bar.setVisible(False)
        self._last_scan_time = datetime.now().strftime("%H:%M:%S")

        selected_tokens = set(self._get_selected_tokens())
        self._apply_current_sort()
        self._rebuild_table(restore_selection=selected_tokens)
        self._update_counters_and_buttons()

        if not ok:
            self._show_toast(summary, "warn", 4000)
        elif not self._records:
            self._refresh_empty_state_copy()
            self._show_toast(self._tr("scan_empty"), "warn", 3500)

    @Slot()
    def _cleanup_scan_thread(self) -> None:
        if self._scan_worker is not None:
            self._scan_worker.deleteLater()
            self._scan_worker = None
        if self._scan_thread is not None:
            self._scan_thread.deleteLater()
            self._scan_thread = None

    # ----- Sorting & Table Rendering -----

    def _on_header_clicked(self, logical_index: int) -> None:
        if logical_index in (COL_TOKEN, COL_ACTIONS):
            return
        if self._sort_column == logical_index:
            self._sort_ascending = not self._sort_ascending
        else:
            self._sort_column = logical_index
            self._sort_ascending = True
        selected = set(self._get_selected_tokens())
        self._apply_current_sort()
        self._rebuild_table(restore_selection=selected)

    def _apply_current_sort(self) -> None:
        if not self._records:
            self._row_order = []
            return
        if self._sort_column is None:
            sorted_items = token_core.sort_verification_results(list(self._records.values()))
            self._row_order = [item["token"] for item in sorted_items]
            return

        def _sort_key(tok: str) -> tuple[Any, ...]:
            rec = self._records[tok]
            if self._sort_column == COL_ACCOUNT:
                name = (rec.get("global_name") or rec.get("username") or rec.get("user_id") or "").casefold()
                return (name, rec.get("user_id") or "")
            if self._sort_column == COL_USER_ID:
                uid = str(rec.get("user_id") or "")
                return (0 if uid.isdigit() else 1, int(uid) if uid.isdigit() else 0, uid)
            if self._sort_column == COL_SOURCE:
                return (str(rec.get("source") or ""), str(rec.get("username") or "").casefold())
            if self._sort_column == COL_STATUS:
                rank = {STATUS_ALIVE: 0, STATUS_CHECKING: 1, STATUS_UNCHECKED: 2, STATUS_INVALID: 3}.get(
                    rec.get("status", STATUS_INVALID), 4
                )
                return (rank, str(rec.get("username") or "").casefold())
            return (0,)

        self._row_order = sorted(
            self._records.keys(),
            key=_sort_key,
            reverse=not self._sort_ascending,
        )

    def _rebuild_table(self, restore_selection: set[str] | None = None) -> None:
        self._account_widgets.clear()
        self._status_badges.clear()
        self._toggle_buttons.clear()
        self._copy_buttons.clear()

        if not self._row_order:
            self.table.setRowCount(0)
            self.stack.setCurrentIndex(0)
            return

        self.stack.setCurrentIndex(1)
        self.table.setUpdatesEnabled(False)
        try:
            self.table.setRowCount(len(self._row_order))
            for row_idx, token in enumerate(self._row_order):
                rec = self._records[token]
                self._populate_row(row_idx, rec)
                if restore_selection and token in restore_selection:
                    self.table.selectRow(row_idx)
        finally:
            self.table.setUpdatesEnabled(True)
        self._apply_search_filter()

    def _populate_row(self, row_idx: int, rec: dict[str, Any]) -> None:
        token = str(rec["token"])
        self.table.setRowHeight(row_idx, 60)

        # Col 0: Account (circular avatar + display name + @username + Main badge)
        acc_container = QtWidgets.QWidget(self.table)
        acc_container.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        acc_layout = QtWidgets.QHBoxLayout(acc_container)
        acc_layout.setContentsMargins(10, 4, 8, 4)
        acc_layout.setSpacing(10)

        avatar_lbl = QtWidgets.QLabel(acc_container)
        avatar_lbl.setFixedSize(AVATAR_SIZE, AVATAR_SIZE)

        text_col = QtWidgets.QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)

        top_line = QtWidgets.QHBoxLayout()
        top_line.setContentsMargins(0, 0, 0, 0)
        top_line.setSpacing(6)

        display_lbl = QtWidgets.QLabel(acc_container)
        display_lbl.setStyleSheet(f"color: {COLOR_TEXT}; font-weight: 700; font-size: 13px;")
        main_tag = QtWidgets.QLabel(self._tr("main_badge"), acc_container)
        main_tag.setStyleSheet(
            "background-color: rgba(88, 101, 242, 0.25); color: #C9CDFB; "
            "border: 1px solid rgba(88, 101, 242, 0.45); "
            "border-radius: 4px; padding: 1px 5px; font-size: 10px; font-weight: 700;"
        )
        main_tag.setVisible(bool(rec.get("is_main")))
        top_line.addWidget(display_lbl)
        top_line.addWidget(main_tag)
        top_line.addStretch(1)

        handle_lbl = QtWidgets.QLabel(acc_container)
        handle_lbl.setStyleSheet(f"color: {COLOR_MUTED}; font-size: 11px;")

        text_col.addLayout(top_line)
        text_col.addWidget(handle_lbl)

        acc_layout.addWidget(avatar_lbl)
        acc_layout.addLayout(text_col, 1)

        anchor_item = QtWidgets.QTableWidgetItem("")
        anchor_item.setData(QtCore.Qt.ItemDataRole.UserRole, token)
        self.table.setItem(row_idx, COL_ACCOUNT, anchor_item)
        self.table.setCellWidget(row_idx, COL_ACCOUNT, acc_container)
        self._account_widgets[token] = AccountCellWidgets(
            avatar_label=avatar_lbl,
            display_label=display_lbl,
            handle_label=handle_lbl,
            main_tag=main_tag,
        )

        # Col 1: User ID
        uid_item = QtWidgets.QTableWidgetItem(str(rec.get("user_id") or "—"))
        mono_font = QtGui.QFont("Menlo" if token_core.IS_MACOS else "Consolas", 11 if token_core.IS_MACOS else 10)
        uid_item.setFont(mono_font)
        uid_item.setForeground(QtGui.QBrush(QtGui.QColor(COLOR_TEXT_SUB)))
        self.table.setItem(row_idx, COL_USER_ID, uid_item)

        # Col 2: Source badge
        src_wrapper = QtWidgets.QWidget(self.table)
        src_wrapper.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        src_layout = QtWidgets.QHBoxLayout(src_wrapper)
        src_layout.setContentsMargins(6, 4, 6, 4)
        src_badge = BadgeLabel(src_wrapper)
        if rec.get("source") == token_core.SOURCE_PHOENIX:
            src_badge.apply_style(
                "Phoenix",
                "#C9CDFB",
                "rgba(88, 101, 242, 0.20)",
                "rgba(88, 101, 242, 0.50)",
            )
        else:
            src_badge.apply_style(
                "Electron",
                "#FCD47F",
                "rgba(240, 178, 50, 0.16)",
                "rgba(240, 178, 50, 0.45)",
            )
        src_layout.addWidget(src_badge, alignment=QtCore.Qt.AlignmentFlag.AlignCenter)
        self.table.setItem(row_idx, COL_SOURCE, QtWidgets.QTableWidgetItem(""))
        self.table.setCellWidget(row_idx, COL_SOURCE, src_wrapper)

        # Col 3: Status badge
        st_wrapper = QtWidgets.QWidget(self.table)
        st_wrapper.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        st_layout = QtWidgets.QHBoxLayout(st_wrapper)
        st_layout.setContentsMargins(6, 4, 6, 4)
        st_badge = BadgeLabel(st_wrapper)
        st_layout.addWidget(st_badge, alignment=QtCore.Qt.AlignmentFlag.AlignCenter)
        self.table.setItem(row_idx, COL_STATUS, QtWidgets.QTableWidgetItem(""))
        self.table.setCellWidget(row_idx, COL_STATUS, st_wrapper)
        self._status_badges[token] = st_badge

        # Col 4: Masked token
        tok_item = QtWidgets.QTableWidgetItem(self._format_token_for_display(token))
        tok_item.setFont(mono_font)
        tok_item.setForeground(QtGui.QBrush(QtGui.QColor("#D0D4DC")))
        tok_item.setToolTip(self._tr("token_tip"))
        self.table.setItem(row_idx, COL_TOKEN, tok_item)

        # Col 5: Row action buttons (Show/Hide + Copy)
        act_wrapper = QtWidgets.QWidget(self.table)
        act_wrapper.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        act_layout = QtWidgets.QHBoxLayout(act_wrapper)
        act_layout.setContentsMargins(6, 4, 10, 4)
        act_layout.setSpacing(6)

        toggle_label = self._tr("btn_hide") if token in self._revealed_tokens else self._tr("btn_show")
        btn_toggle = QtWidgets.QPushButton(toggle_label, act_wrapper)
        btn_toggle.setObjectName("RowActionBtn")
        btn_toggle.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        btn_toggle.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        btn_toggle.clicked.connect(lambda _checked=False, t=token: self.toggle_single_token(t))

        btn_copy = QtWidgets.QPushButton(self._tr("btn_copy"), act_wrapper)
        btn_copy.setObjectName("RowCopyBtn")
        btn_copy.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        btn_copy.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        btn_copy.clicked.connect(lambda _checked=False, t=token: self.copy_single_token(t))

        act_layout.addWidget(btn_toggle)
        act_layout.addWidget(btn_copy)
        self.table.setItem(row_idx, COL_ACTIONS, QtWidgets.QTableWidgetItem(""))
        self.table.setCellWidget(row_idx, COL_ACTIONS, act_wrapper)
        self._toggle_buttons[token] = btn_toggle
        self._copy_buttons[token] = btn_copy

        self._apply_record_to_row_widgets(row_idx, rec)

    def _update_single_row(self, token: str) -> None:
        if token not in self._row_order:
            return
        row_idx = self._row_order.index(token)
        rec = self._records[token]
        self._apply_record_to_row_widgets(row_idx, rec)
        self._apply_search_filter_for_row(row_idx)

    def _apply_record_to_row_widgets(self, row_idx: int, rec: dict[str, Any]) -> None:
        token = str(rec["token"])
        status = str(rec.get("status") or (STATUS_ALIVE if rec.get("alive") else STATUS_INVALID))
        uid = str(rec.get("user_id") or "")
        username = str(rec.get("username") or "")
        global_name = rec.get("global_name") or ""

        if status == STATUS_ALIVE:
            display_name = global_name or username or self._tr("user_fallback", uid=uid or self._tr("unknown"))
            handle_text = f"@{username}" if username else (f"ID: {uid}" if uid else "")
        elif status == STATUS_CHECKING:
            display_name = self._tr("checking_title")
            handle_text = f"ID: {uid}" if uid else self._tr("checking_sub")
        elif status == STATUS_UNCHECKED:
            display_name = self._tr("unchecked_title")
            handle_text = f"ID: {uid}" if uid else self._tr("unchecked_sub")
        else:
            display_name = global_name or username or self._tr("invalid_title")
            handle_text = str(rec.get("error") or self._tr("invalid_sub"))

        widgets = self._account_widgets.get(token)
        if widgets is not None:
            widgets.display_label.setText(display_name)
            widgets.handle_label.setText(handle_text)
            widgets.main_tag.setText(self._tr("main_badge"))
            widgets.main_tag.setVisible(bool(rec.get("is_main")))
            self._set_avatar_pixmap(widgets.avatar_label, rec, display_name)

        uid_item = self.table.item(row_idx, COL_USER_ID)
        if uid_item is not None:
            uid_item.setText(uid or "—")

        st_badge = self._status_badges.get(token)
        if st_badge is not None:
            if status == STATUS_ALIVE:
                st_badge.apply_style(
                    self._tr("badge_alive"),
                    COLOR_ALIVE,
                    "rgba(87, 242, 135, 0.16)",
                    "rgba(87, 242, 135, 0.48)",
                )
                st_badge.setToolTip(self._tr("badge_alive_tip", at=rec.get("checked_at", "")))
            elif status == STATUS_CHECKING:
                st_badge.apply_style(
                    self._tr("badge_checking"),
                    COLOR_CHECKING,
                    "rgba(254, 231, 92, 0.16)",
                    "rgba(254, 231, 92, 0.45)",
                )
                st_badge.setToolTip(self._tr("badge_checking_tip"))
            elif status == STATUS_UNCHECKED:
                st_badge.apply_style(
                    self._tr("badge_unchecked"),
                    COLOR_MUTED,
                    "rgba(148, 155, 164, 0.16)",
                    "rgba(148, 155, 164, 0.40)",
                )
                st_badge.setToolTip(self._tr("badge_unchecked_tip"))
            else:
                st_badge.apply_style(
                    self._tr("badge_invalid"),
                    "#FF7A7D",
                    "rgba(237, 66, 69, 0.18)",
                    "rgba(237, 66, 69, 0.50)",
                )
                err_msg = rec.get("error") or self._tr("invalid_sub")
                st_badge.setToolTip(self._tr("badge_invalid_tip", err=err_msg))

        tok_item = self.table.item(row_idx, COL_TOKEN)
        if tok_item is not None:
            tok_item.setText(self._format_token_for_display(token))

    # ----- Public CDN Avatar Loader (Zero Auth Headers / Zero Tokens) -----

    def _avatar_cache_key(self, rec: dict[str, Any]) -> str:
        uid = str(rec.get("user_id") or "")
        av = str(rec.get("avatar") or "")
        return f"{uid}:{av}" if uid and av else ""

    def _set_avatar_pixmap(
        self,
        label: QtWidgets.QLabel,
        rec: dict[str, Any],
        display_name: str,
    ) -> None:
        key = self._avatar_cache_key(rec)
        if self._load_cdn_avatars and key and key in self._avatar_cache:
            label.setPixmap(self._avatar_cache[key])
            return
        seed = str(rec.get("user_id") or rec.get("username") or display_name)
        initial_src = str(rec.get("global_name") or rec.get("username") or (rec.get("user_id") or "?"))
        label.setPixmap(make_initials_avatar(initial_src, seed))

    def _request_avatar_if_needed(self, rec: dict[str, Any]) -> None:
        if not self._load_cdn_avatars or not rec.get("alive"):
            return
        key = self._avatar_cache_key(rec)
        if not key or key in self._avatar_cache or key in self._avatar_pending:
            return
        self._avatar_pending.add(key)
        uid = str(rec["user_id"])
        avatar_hash = str(rec["avatar"])
        url = f"{AVATAR_CDN_BASE}/{uid}/{avatar_hash}.png?size=64"

        def _fetch() -> None:
            if self._cancel_event.is_set():
                return
            req = urllib.request.Request(url, headers={"User-Agent": token_core.UA})
            try:
                with urllib.request.urlopen(
                    req,
                    timeout=AVATAR_TIMEOUT_SECONDS,
                    context=token_core.get_ssl_context(),
                ) as resp:
                    raw = resp.read(256 * 1024)
                    if raw and not self._cancel_event.is_set():
                        self._avatar_bridge.avatar_loaded.emit(key, raw)
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError):
                pass

        try:
            self._avatar_pool.submit(_fetch)
        except RuntimeError:
            self._avatar_pending.discard(key)

    @Slot(str, bytes)
    def _on_avatar_bytes_loaded(self, key: str, raw: bytes) -> None:
        self._avatar_pending.discard(key)
        pixmap = make_circular_pixmap(raw, AVATAR_SIZE)
        if pixmap is None:
            return
        self._avatar_cache[key] = pixmap
        self._refresh_all_account_avatars()

    def _refresh_all_account_avatars(self) -> None:
        for token, rec in self._records.items():
            widgets = self._account_widgets.get(token)
            if widgets is not None:
                display_name = widgets.display_label.text()
                self._set_avatar_pixmap(widgets.avatar_label, rec, display_name)

    # ----- Search Filter -----

    def _apply_search_filter(self) -> None:
        for row_idx in range(self.table.rowCount()):
            self._apply_search_filter_for_row(row_idx)
        self._update_counters_and_buttons()

    def _apply_search_filter_for_row(self, row_idx: int) -> None:
        query = self.search_input.text().strip().casefold()
        if not query:
            self.table.setRowHidden(row_idx, False)
            return
        token = self._token_at_row(row_idx)
        rec = self._records.get(token, {})
        haystack = " ".join(
            [
                str(rec.get("username") or ""),
                str(rec.get("global_name") or ""),
                str(rec.get("user_id") or ""),
                str(rec.get("source") or ""),
            ]
        ).casefold()
        self.table.setRowHidden(row_idx, query not in haystack)

    # ----- Row Actions: Show/Hide, Copy, Context Menu, Export -----

    def _token_at_row(self, row_idx: int) -> str:
        item = self.table.item(row_idx, COL_ACCOUNT)
        if item is None:
            return ""
        return str(item.data(QtCore.Qt.ItemDataRole.UserRole) or "")

    def _get_selected_tokens(self) -> list[str]:
        tokens: list[str] = []
        seen: set[str] = set()
        for idx in self.table.selectionModel().selectedRows():
            row = idx.row()
            if self.table.isRowHidden(row):
                continue
            tok = self._token_at_row(row)
            if tok and tok not in seen:
                seen.add(tok)
                tokens.append(tok)
        return tokens

    def _refresh_all_token_cells(self) -> None:
        for row_idx, token in enumerate(self._row_order):
            tok_item = self.table.item(row_idx, COL_TOKEN)
            if tok_item is not None:
                tok_item.setText(self._format_token_for_display(token))
            btn = self._toggle_buttons.get(token)
            if btn is not None:
                btn.setText(self._tr("btn_hide") if token in self._revealed_tokens else self._tr("btn_show"))

    def toggle_single_token(self, token: str) -> None:
        if token in self._revealed_tokens:
            self._revealed_tokens.remove(token)
        else:
            self._revealed_tokens.add(token)
        self._all_revealed = bool(self._records) and len(self._revealed_tokens) == len(self._records)
        self.btn_toggle_all.setText(self._tr("hide_all") if self._all_revealed else self._tr("show_all"))
        self._refresh_all_token_cells()

    def toggle_all_visibility(self) -> None:
        if not self._records:
            return
        if self._all_revealed:
            self._revealed_tokens.clear()
            self._all_revealed = False
            self.btn_toggle_all.setText(self._tr("show_all"))
            self._show_toast(self._tr("toast_hide_all"), "info")
        else:
            self._revealed_tokens = set(self._records.keys())
            self._all_revealed = True
            self.btn_toggle_all.setText(self._tr("hide_all"))
            self._show_toast(self._tr("toast_show_all"), "warn")
        self._refresh_all_token_cells()

    def _on_cell_double_clicked(self, row: int, _col: int) -> None:
        token = self._token_at_row(row)
        if token:
            self.toggle_single_token(token)

    def copy_single_token(self, token: str) -> None:
        if not token:
            return
        if token_core.copy_to_clipboard(token):
            rec = self._records.get(token, {})
            name = rec.get("username") or rec.get("user_id") or self._tr("unknown")
            self._show_toast(self._tr("toast_copied_one", name=name), "success")
        else:
            self._show_toast(self._tr("toast_copy_fail"), "warn")

    def copy_selected_tokens(self) -> None:
        tokens = self._get_selected_tokens()
        if not tokens:
            self._show_toast(self._tr("toast_select_first"), "warn")
            return
        if token_core.copy_to_clipboard("\n".join(tokens)):
            self._show_toast(self._tr("toast_copied_sel", n=len(tokens)), "success")
        else:
            self._show_toast(self._tr("toast_copy_fail"), "warn")

    def copy_all_alive_tokens(self) -> None:
        alive_tokens = [
            tok for tok in self._row_order if self._records.get(tok, {}).get("alive")
        ]
        if not alive_tokens:
            self._show_toast(self._tr("toast_no_alive"), "warn")
            return
        if token_core.copy_to_clipboard("\n".join(alive_tokens)):
            self._show_toast(self._tr("toast_copied_alive", n=len(alive_tokens)), "success")
        else:
            self._show_toast(self._tr("toast_copy_fail"), "warn")

    def _show_context_menu(self, pos: QtCore.QPoint) -> None:
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
        row = index.row()
        token = self._token_at_row(row)
        if not token:
            return
        rec = self._records.get(token, {})
        uid = str(rec.get("user_id") or "")

        menu = QtWidgets.QMenu(self)
        act_copy_tok = menu.addAction(self._tr("ctx_copy_token"))
        act_copy_uid = menu.addAction(self._tr("ctx_copy_uid"))
        act_copy_uid.setEnabled(bool(uid))
        toggle_txt = self._tr("ctx_hide_token") if token in self._revealed_tokens else self._tr("ctx_show_token")
        act_toggle = menu.addAction(toggle_txt)

        selected = self._get_selected_tokens()
        act_copy_sel = None
        if len(selected) > 1:
            menu.addSeparator()
            act_copy_sel = menu.addAction(self._tr("ctx_copy_selected", n=len(selected)))

        menu.addSeparator()
        act_open_profile = menu.addAction(self._tr("ctx_open_profile"))
        act_open_profile.setEnabled(bool(uid and uid.isdigit()))

        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == act_copy_tok:
            self.copy_single_token(token)
        elif chosen == act_copy_uid and uid:
            if token_core.copy_to_clipboard(uid):
                self._show_toast(self._tr("toast_copied_uid", uid=uid), "success")
        elif chosen == act_toggle:
            self.toggle_single_token(token)
        elif act_copy_sel is not None and chosen == act_copy_sel:
            self.copy_selected_tokens()
        elif chosen == act_open_profile and uid:
            QtGui.QDesktopServices.openUrl(QtCore.QUrl(f"https://discord.com/users/{uid}"))

    def _ordered_export_records(self) -> list[dict[str, Any]]:
        return [self._records[tok] for tok in self._row_order if tok in self._records]

    def export_json(self) -> None:
        records = self._ordered_export_records()
        if not records:
            self._show_toast(self._tr("toast_no_export"), "warn")
            return
        default_name = f"discord_tokens_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            self._tr("dlg_export_json"),
            default_name,
            self._tr("dlg_json_filter"),
        )
        if not file_path:
            return
        try:
            saved = token_core.export_results_json(records, file_path)
            self._show_toast(self._tr("toast_exported_json", n=len(records), name=saved.name), "success", 4200)
        except OSError as exc:
            self._show_toast(self._tr("toast_export_fail", err=exc.__class__.__name__), "warn", 4200)

    def export_txt(self) -> None:
        records = self._ordered_export_records()
        if not records:
            self._show_toast(self._tr("toast_no_export"), "warn")
            return
        default_name = f"discord_tokens_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            self._tr("dlg_export_txt"),
            default_name,
            self._tr("dlg_txt_filter"),
        )
        if not file_path:
            return
        try:
            saved = token_core.export_results_txt(records, file_path)
            self._show_toast(self._tr("toast_exported_txt", n=len(records), name=saved.name), "success", 4200)
        except OSError as exc:
            self._show_toast(self._tr("toast_export_fail", err=exc.__class__.__name__), "warn", 4200)

    # ----- Stat Cards, Footer & Button State Sync -----

    def _update_counters_and_buttons(self) -> None:
        total = len(self._records)
        alive = sum(1 for r in self._records.values() if r.get("alive"))
        checking = sum(1 for r in self._records.values() if r.get("status") == STATUS_CHECKING)
        unchecked = sum(1 for r in self._records.values() if r.get("status") == STATUS_UNCHECKED)
        invalid = max(0, total - alive - checking - unchecked)
        phoenix_cnt = sum(1 for r in self._records.values() if r.get("source") == token_core.SOURCE_PHOENIX)
        electron_cnt = sum(1 for r in self._records.values() if r.get("source") == token_core.SOURCE_ELECTRON)
        selected_count = len(self._get_selected_tokens())

        self.stat_total.setText(str(total))
        self.stat_alive.setText(str(alive))
        self.stat_dead.setText(str(invalid))
        self.stat_sources.setText(f"{phoenix_cnt} / {electron_cnt}")

        self.alive_counter_label.setText(self._tr("alive_pill", n=alive))
        dot_color = COLOR_ALIVE if alive > 0 else (COLOR_CHECKING if self._scanning else COLOR_MUTED)
        self.status_dot.setStyleSheet(f"color: {dot_color}; font-size: 13px;")

        self.btn_copy_selected.setEnabled(selected_count > 0)
        self.btn_copy_alive.setEnabled(alive > 0)
        self.btn_toggle_all.setEnabled(total > 0)
        self.btn_export_json.setEnabled(total > 0)
        self.btn_export_txt.setEnabled(total > 0)

        if not self._scanning:
            extra = self._tr("footer_unchecked", n=unchecked) if unchecked else ""
            scan_time = self._last_scan_time or self._tr("not_scanned")
            self.footer_status.setText(
                self._tr(
                    "footer_summary",
                    time=scan_time,
                    total=total,
                    alive=alive,
                    invalid=invalid,
                    extra=extra,
                    sel=selected_count,
                )
            )

    # ----- Clean Shutdown -----

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        self._cancel_event.set()
        self._avatar_pool.shutdown(wait=False, cancel_futures=True)
        if self._scan_thread is not None and self._scan_thread.isRunning():
            self._scan_thread.quit()
            self._scan_thread.wait(2500)
        super().closeEvent(event)


def main() -> None:
    if hasattr(QtCore.Qt, "HighDpiScaleFactorRoundingPolicy"):
        QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
            QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication([])
    app.setApplicationName(APP_TITLE)
    app.setStyle("Fusion")
    app.setStyleSheet(DISCORD_QSS)

    window = DiscordSelfTokenWindow(auto_scan_on_start=True, lang=LANG_VI)
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
