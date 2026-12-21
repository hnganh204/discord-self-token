"""Local-only multi-account Discord desktop token reader and verifier (Windows & macOS).

Design principles:
1. Only reads Discord desktop sessions already signed in under the current OS user
   (supports both Phoenix 2.0.x and Electron 1.0.x clients across Stable/PTB/Canary/Dev).
2. The only outbound network request is https://discord.com/api/v9/users/@me to verify
   whether each token is alive and read basic account metadata; no third-party servers,
   no analytics, and no telemetry.
3. Raw tokens are never written to logs, exception messages, or automatic disk files.
"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator

from Crypto.Cipher import AES

try:
    import certifi
except ImportError:
    certifi = None  # type: ignore[assignment]

IS_WINDOWS: bool = sys.platform == "win32"
IS_MACOS: bool = sys.platform == "darwin"

if IS_WINDOWS:
    from ctypes import wintypes

# ---------- Constants ----------


def _resolve_base_data_dir() -> Path:
    """Resolve current OS user application data directory dynamically without hardcoded paths."""
    if IS_WINDOWS:
        env_appdata = os.environ.get("APPDATA")
        if env_appdata:
            return Path(env_appdata)
        return Path.home() / "AppData" / "Roaming"
    if IS_MACOS:
        return Path.home() / "Library" / "Application Support"
    env_xdg = os.environ.get("XDG_CONFIG_HOME")
    if env_xdg:
        return Path(env_xdg)
    return Path.home() / ".config"


ROAMING_DIR: Path = _resolve_base_data_dir()
DISCORD_CHANNELS: tuple[str, ...] = (
    "discord",
    "discordptb",
    "discordcanary",
    "discorddevelopment",
)

APP_DIR: Path = ROAMING_DIR / "discord"
LOCAL_STATE: Path = APP_DIR / "Local State"
LEVELDB_DIR: Path = APP_DIR / "Local Storage" / "leveldb"
PHOENIX_DIR: Path = APP_DIR / "phoenix"
PHOENIX_PREFS: Path = PHOENIX_DIR / "roaming_prefs.json"

CRED_SUFFIX: str = "token.com.discord.libdiscord.storage.discord"
CRED_CHANNEL_SUFFIXES: tuple[str, ...] = (
    "token.com.discord.libdiscord.storage.discord",
    "token.com.discord.libdiscord.storage.discordptb",
    "token.com.discord.libdiscord.storage.discordcanary",
    "token.com.discord.libdiscord.storage.discorddevelopment",
)
MACOS_SAFE_STORAGE_SERVICES: dict[str, tuple[tuple[str, str | None], ...]] = {
    "discord": (
        ("discord Safe Storage", "discord Key"),
        ("Discord Safe Storage", "Discord Key"),
        ("Discord Safe Storage", "Discord"),
        ("discord Safe Storage", None),
        ("Discord Safe Storage", None),
    ),
    "discordptb": (
        ("discordptb Safe Storage", "discordptb Key"),
        ("Discord PTB Safe Storage", "Discord PTB Key"),
        ("Discord PTB Safe Storage", "Discord PTB"),
        ("discordptb Safe Storage", None),
    ),
    "discordcanary": (
        ("discordcanary Safe Storage", "discordcanary Key"),
        ("Discord Canary Safe Storage", "Discord Canary Key"),
        ("Discord Canary Safe Storage", "Discord Canary"),
        ("discordcanary Safe Storage", None),
    ),
    "discorddevelopment": (
        ("discorddevelopment Safe Storage", "discorddevelopment Key"),
        ("Discord Development Safe Storage", "Discord Development Key"),
        ("Discord Development Safe Storage", "Discord Development"),
        ("discorddevelopment Safe Storage", None),
    ),
}

CRED_TYPE_GENERIC: int = 1
CRED_MULTI_PREFIX: str = "multi:"
ERROR_NOT_FOUND: int = 1168

SOURCE_PHOENIX: str = "phoenix"
SOURCE_ELECTRON: str = "electron"

DISCORD_ME_URL: str = "https://discord.com/api/v9/users/@me"
HTTP_TIMEOUT_SECONDS: float = 10.0
DEFAULT_VERIFY_WORKERS: int = 4
MAX_VERIFY_WORKERS: int = 8
KEYCHAIN_TIMEOUT_SECONDS: float = 60.0

MASK_PREFIX_LEN: int = 8
MASK_SUFFIX_LEN: int = 4
MASK_DOT_COUNT: int = 24
MASK_CHAR: str = "•"

DPAPI_PREFIX: bytes = b"DPAPI"
AES_GCM_VERSION_PREFIX: bytes = b"v10"
AES_GCM_NONCE_LEN: int = 12
AES_GCM_TAG_LEN: int = 16
MACOS_PBKDF2_SALT: bytes = b"saltysalt"
MACOS_PBKDF2_ITERS: int = 1003
MACOS_AES_KEY_LEN: int = 16
MACOS_AES_CBC_IV: bytes = b" " * 16
TOKEN_KEY_CONTEXT_WINDOW: int = 64

UA: str = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) discord/1.0.9180 Chrome/129.0.6668.100 "
    "Electron/32.2.7 Safari/537.36"
    if IS_MACOS
    else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) discord/1.0.9180 Chrome/129.0.6668.100 "
    "Electron/32.2.7 Safari/537.36"
)

PLAIN_RE: re.Pattern[bytes] = re.compile(
    rb"(?:mfa\.[A-Za-z0-9_-]{70,}|[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{25,})"
)
ENC_RE: re.Pattern[bytes] = re.compile(rb"dQw4w9WgXcQ:([A-Za-z0-9+/=]+)")
_HEX_RE: re.Pattern[str] = re.compile(r"^[0-9a-fA-F]+$")
_KEYCHAIN_BLOB_RE: re.Pattern[str] = re.compile(
    r'^\s*(?:"(svce|acct)"|(0x00000007))\s*<blob>=(?:0x([0-9A-Fa-f]+)\s+)?(?:"([^"]*)")?'
)


# ---------- Win32 Structures (Windows only; safe stubs on macOS/Linux) ----------

if IS_WINDOWS:

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    class CREDENTIALW(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    PCREDENTIALW = ctypes.POINTER(CREDENTIALW)
    PPCREDENTIALW = ctypes.POINTER(PCREDENTIALW)
else:

    class DATA_BLOB:  # type: ignore[no-redef]
        pass

    class CREDENTIALW:  # type: ignore[no-redef]
        pass


# ---------- Masking & Helpers ----------


def mask_token(token: str) -> str:
    """Mask token to first 8 chars + 24 dots + last 4 chars to prevent screen exposure."""
    if not token:
        return ""
    if len(token) <= MASK_PREFIX_LEN + MASK_SUFFIX_LEN:
        return MASK_CHAR * min(len(token), MASK_DOT_COUNT)
    return f"{token[:MASK_PREFIX_LEN]}{MASK_CHAR * MASK_DOT_COUNT}{token[-MASK_SUFFIX_LEN:]}"


def user_id_from_token(token: str) -> str | None:
    """Decode Discord user ID from the first Base64 segment (mfa.* tokens omit user ID)."""
    if not token or token.startswith("mfa."):
        return None
    parts = token.split(".")
    if not parts or not parts[0]:
        return None
    first = parts[0]
    try:
        padded = first + "=" * (-len(first) % 4)
        uid = base64.urlsafe_b64decode(padded).decode("ascii")
    except (ValueError, UnicodeDecodeError):
        return None
    return uid if uid.isdigit() else None


def get_ssl_context() -> ssl.SSLContext:
    """Return an SSLContext backed by certifi CA bundle when available (fixes macOS PyInstaller SSL)."""
    if certifi is not None:
        try:
            ca_file = certifi.where()
            if ca_file and Path(ca_file).exists():
                return ssl.create_default_context(cafile=ca_file)
        except OSError:
            pass
    return ssl.create_default_context()


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- macOS Keychain Helpers ----------


def _run_security_cmd(args: list[str], timeout: float = KEYCHAIN_TIMEOUT_SECONDS) -> str | None:
    """Invoke macOS /usr/bin/security cleanly without ever echoing secrets on failure."""
    try:
        proc = subprocess.run(
            ["/usr/bin/security", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def _decode_keychain_secret_bytes(raw_stdout: str | None) -> bytes | None:
    """Convert `security find-generic-password -w` stdout (UTF-8 text or hex) into raw bytes."""
    if not raw_stdout:
        return None
    stripped = raw_stdout.strip()
    if not stripped:
        return None
    # macOS `security -w` emits hex when a generic password contains NUL/non-UTF-8 bytes (e.g. UTF-16).
    if len(stripped) >= 4 and len(stripped) % 2 == 0 and _HEX_RE.match(stripped):
        try:
            decoded = bytes.fromhex(stripped)
            if decoded:
                return decoded
        except ValueError:
            pass
    return stripped.encode("utf-8")


def _macos_sec_framework_find_generic(service: str, account: str | None = None) -> bytes | None:
    """Query macOS Keychain in-process via Security.framework so GUI .app launches show native Allow prompts."""
    if not IS_MACOS or not service:
        return None
    try:
        sec = ctypes.CDLL("/System/Library/Frameworks/Security.framework/Security")
        sec.SecKeychainFindGenericPassword.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_char_p,
            ctypes.c_uint32,
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_uint32),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
        ]
        sec.SecKeychainFindGenericPassword.restype = ctypes.c_int32
        sec.SecKeychainItemFreeContent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        sec.SecKeychainItemFreeContent.restype = ctypes.c_int32
    except (OSError, AttributeError):
        return None

    svce_b = service.encode("utf-8")
    acct_b = account.encode("utf-8") if account else None
    pw_len = ctypes.c_uint32(0)
    pw_ptr = ctypes.c_void_p()
    status = sec.SecKeychainFindGenericPassword(
        None,
        len(svce_b),
        svce_b,
        len(acct_b) if acct_b else 0,
        acct_b,
        ctypes.byref(pw_len),
        ctypes.byref(pw_ptr),
        None,
    )
    if status != 0 or not pw_ptr.value or pw_len.value == 0:
        return None
    try:
        return ctypes.string_at(pw_ptr.value, pw_len.value)
    finally:
        sec.SecKeychainItemFreeContent(None, pw_ptr)


def _macos_find_generic_password(service: str, account: str | None = None) -> bytes | None:
    # Prefer in-process Security.framework so Finder-launched .app bundles get native Keychain UI prompts.
    direct = _macos_sec_framework_find_generic(service, account)
    if direct:
        return direct
    cmd = ["find-generic-password", "-w", "-s", service]
    if account:
        cmd.extend(["-a", account])
    return _decode_keychain_secret_bytes(_run_security_cmd(cmd))


def _macos_find_generic_password_by_account(account: str) -> bytes | None:
    return _decode_keychain_secret_bytes(_run_security_cmd(["find-generic-password", "-w", "-a", account]))


def _parse_macos_keychain_dump(dump_text: str) -> list[dict[str, str]]:
    """Parse `security dump-keychain` generic password metadata (service, account, label)."""
    items: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    in_genp = False

    def _flush() -> None:
        nonlocal current
        if current and (current.get("svce") or current.get("acct") or current.get("label")):
            items.append(current)
        current = None

    for line in dump_text.splitlines():
        if line.startswith("keychain:"):
            _flush()
            in_genp = False
            continue
        if line.startswith("class:"):
            _flush()
            in_genp = '"genp"' in line
            if in_genp:
                current = {"svce": "", "acct": "", "label": ""}
            continue
        if not in_genp or current is None:
            continue

        match = _KEYCHAIN_BLOB_RE.match(line)
        if not match:
            continue
        field = match.group(1) or match.group(2)
        hex_val, quoted_val = match.group(3), match.group(4)
        value = ""
        if quoted_val is not None:
            value = quoted_val
        elif hex_val:
            try:
                value = bytes.fromhex(hex_val).decode("utf-8", errors="ignore")
            except ValueError:
                value = ""
        if field == "svce":
            current["svce"] = value
        elif field == "acct":
            current["acct"] = value
        elif field == "0x00000007":
            current["label"] = value

    _flush()
    return items


def _macos_enumerate_phoenix_credentials() -> list[tuple[str, bytes]]:
    """Enumerate Discord Phoenix token entries from macOS Keychain (metadata scan + secret read)."""
    dump_text = _run_security_cmd(["dump-keychain"])
    if not dump_text:
        return []

    found: list[tuple[str, bytes]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for meta in _parse_macos_keychain_dump(dump_text):
        svce = meta.get("svce", "")
        acct = meta.get("acct", "")
        label = meta.get("label", "")
        combined_targets = (svce, acct, label)

        matched_target = ""
        for candidate in combined_targets:
            ok, _ = match_phoenix_target(candidate)
            if ok:
                matched_target = candidate
                break
        if not matched_target:
            continue

        pair_key = (svce, acct)
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)

        blob: bytes | None = None
        if svce:
            blob = _macos_find_generic_password(svce, acct or None)
        if not blob and acct:
            blob = _macos_find_generic_password_by_account(acct)
        if not blob:
            continue

        # Normalize target string so downstream match_phoenix_target extracts user_id cleanly.
        normalized_target = matched_target
        if acct and svce in CRED_CHANNEL_SUFFIXES and not acct.endswith(svce):
            normalized_target = f"{acct}:{svce}"
        found.append((normalized_target, blob))

    return found


# ---------- Platform Credential Store, DPAPI & Clipboard ----------


def _get_advapi32() -> Any:
    # use_last_error=True keeps thread-local Win32 error codes isolated from Python internals.
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi32.CredReadW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(PCREDENTIALW),
    ]
    advapi32.CredReadW.restype = wintypes.BOOL
    advapi32.CredEnumerateW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(PPCREDENTIALW),
    ]
    advapi32.CredEnumerateW.restype = wintypes.BOOL
    advapi32.CredFree.argtypes = [ctypes.c_void_p]
    advapi32.CredFree.restype = None
    return advapi32


def cred_read(target: str) -> bytes | None:
    """Read a single generic credential blob by TargetName (Windows Credential Manager / macOS Keychain)."""
    if not target:
        return None
    if IS_MACOS:
        blob = _macos_find_generic_password(target)
        if blob:
            return blob
        # Also handle macOS layout where suffix is service and "<uid>" / "multi:<uid>" is account.
        matched, uid = match_phoenix_target(target)
        if matched and uid:
            for suffix in CRED_CHANNEL_SUFFIXES:
                if target.endswith(suffix):
                    prefix_part = target[: -len(suffix)].rstrip(":")
                    for acct_candidate in (prefix_part, uid):
                        if acct_candidate:
                            blob = _macos_find_generic_password(suffix, acct_candidate)
                            if blob:
                                return blob
        return _macos_find_generic_password_by_account(target)

    if not IS_WINDOWS:
        return None

    try:
        advapi32 = _get_advapi32()
    except OSError:
        return None

    pcred = PCREDENTIALW()
    if not advapi32.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(pcred)):
        return None
    try:
        if not bool(pcred):
            return None
        cred = pcred.contents
        if cred.CredentialBlobSize <= 0 or not bool(cred.CredentialBlob):
            return None
        return ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
    finally:
        if bool(pcred):
            advapi32.CredFree(pcred)


def cred_enumerate(filter_pattern: str | None = None) -> list[tuple[str, bytes]]:
    """Enumerate credentials for the current OS user (Win32 CredEnumerateW / macOS Keychain).

    On Windows, CredEnumerateW only supports trailing wildcards (prefix*), so suffix matching
    passes filter_pattern=None and filters in memory; native memory is released in finally via CredFree.
    """
    if IS_MACOS:
        return _macos_enumerate_phoenix_credentials()
    if not IS_WINDOWS:
        return []

    try:
        advapi32 = _get_advapi32()
    except OSError:
        return []

    count = wintypes.DWORD(0)
    pcreds = PPCREDENTIALW()
    ok = advapi32.CredEnumerateW(filter_pattern, 0, ctypes.byref(count), ctypes.byref(pcreds))
    if not ok:
        # ERROR_NOT_FOUND (1168) or policy restrictions degrade safely to an empty list.
        _ = ctypes.get_last_error()
        return []

    results: list[tuple[str, bytes]] = []
    try:
        if not bool(pcreds) or count.value == 0:
            return []
        for idx in range(count.value):
            cred_ptr = pcreds[idx]
            if not bool(cred_ptr):
                continue
            cred = cred_ptr.contents
            target_name = cred.TargetName or ""
            if not target_name:
                continue
            if cred.CredentialBlobSize <= 0 or not bool(cred.CredentialBlob):
                continue
            blob = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
            results.append((target_name, blob))
    finally:
        if bool(pcreds):
            advapi32.CredFree(pcreds)
    return results


def dpapi_decrypt(blob: bytes) -> bytes:
    """Decrypt Electron Local State AES key using current Windows user DPAPI."""
    if not IS_WINDOWS:
        raise OSError("DPAPI is only available on Windows")
    buf = ctypes.create_string_buffer(blob, len(blob))
    in_blob = DATA_BLOB(len(blob), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = DATA_BLOB()
    ok = ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
    )
    if not ok:
        raise ctypes.WinError()
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out_blob.pbData)


def copy_to_clipboard(text: str) -> bool:
    """Copy Unicode text to the OS clipboard (Win32 API on Windows, pbcopy on macOS)."""
    if IS_MACOS:
        try:
            subprocess.run(
                ["/usr/bin/pbcopy"],
                input=text.encode("utf-8"),
                check=True,
                timeout=5,
            )
            return True
        except (OSError, subprocess.SubprocessError):
            return False

    if not IS_WINDOWS:
        for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            try:
                subprocess.run(cmd, input=text.encode("utf-8"), check=True, timeout=5)
                return True
            except (OSError, subprocess.SubprocessError):
                continue
        return False

    cf_unicodetext = 13
    gmem_moveable = 0x0002
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL

    data = (text + "\0").encode("utf-16-le")
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        handle = kernel32.GlobalAlloc(gmem_moveable, len(data))
        if not handle:
            return False
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            kernel32.GlobalFree(handle)
            return False
        ctypes.memmove(pointer, data, len(data))
        kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(cf_unicodetext, handle):
            # Only free global handle when SetClipboardData fails; otherwise OS owns it.
            kernel32.GlobalFree(handle)
            return False
        return True
    finally:
        user32.CloseClipboard()


# ---------- Phoenix (Discord 2.0.x) ----------


def decode_cred_token(blob: bytes | None) -> str | None:
    """Decode credential blob (supports both UTF-16-LE and UTF-8)."""
    if not blob:
        return None
    try:
        if len(blob) >= 2 and blob[1] == 0:
            text = blob.decode("utf-16-le", errors="strict").strip()
        else:
            text = blob.decode("utf-8").strip()
    except (UnicodeDecodeError, ValueError):
        return None
    cleaned = text.strip("\x00").strip('"').strip()
    return cleaned or None


def match_phoenix_target(target_name: str) -> tuple[bool, str]:
    """Check whether a credential TargetName belongs to Discord Phoenix and extract user_id.

    Supports Stable / PTB / Canary / Development suffixes and target formats:
    - "<uid>:token.com.discord.libdiscord.storage.discord"
    - "multi:<uid>:token.com.discord.libdiscord.storage.discord"
    - "token.com.discord.libdiscord.storage.discord" (no prefix)
    """
    if not target_name:
        return False, ""

    matched_suffix = ""
    for suffix in CRED_CHANNEL_SUFFIXES:
        if target_name == suffix or target_name.endswith(f":{suffix}") or target_name.endswith(suffix):
            matched_suffix = suffix
            break
    if not matched_suffix:
        return False, ""
    if target_name == matched_suffix:
        return True, ""

    colon_suffix = f":{matched_suffix}"
    if target_name.endswith(colon_suffix):
        prefix = target_name[: -len(colon_suffix)].strip()
    else:
        prefix = target_name[: -len(matched_suffix)].rstrip(":").strip()

    if not prefix:
        return True, ""
    if prefix.startswith(CRED_MULTI_PREFIX):
        prefix = prefix[len(CRED_MULTI_PREFIX) :].strip()
    if ":" in prefix:
        # Handle any future namespace prefix by picking the trailing numeric snowflake segment.
        segments = [seg.strip() for seg in prefix.split(":") if seg.strip()]
        for seg in reversed(segments):
            if seg.isdigit():
                return True, seg
        return True, segments[-1] if segments else ""
    return True, prefix


def _iter_channel_app_dirs() -> list[Path]:
    """Return existing Discord client profile folders on this device (default channel first)."""
    dirs: list[Path] = []
    seen: set[str] = set()

    def _add(path: Path) -> None:
        key = str(path).casefold()
        if key not in seen:
            seen.add(key)
            dirs.append(path)

    _add(APP_DIR)
    for channel in DISCORD_CHANNELS[1:]:
        candidate = ROAMING_DIR / channel
        if candidate.exists():
            _add(candidate)
    return dirs


def _collect_phoenix_known_user_ids() -> list[str]:
    """Collect user IDs recorded in Phoenix local config/session files as fallback supplement."""
    uids: list[str] = []
    seen: set[str] = set()

    def _add(val: Any) -> None:
        if val is None:
            return
        text = str(val).strip()
        if text and text not in seen:
            seen.add(text)
            uids.append(text)

    phoenix_dirs: list[tuple[Path, Path]] = [(PHOENIX_DIR, PHOENIX_PREFS)]
    for app_dir in _iter_channel_app_dirs()[1:]:
        p_dir = app_dir / "phoenix"
        phoenix_dirs.append((p_dir, p_dir / "roaming_prefs.json"))

    for p_dir, prefs_path in phoenix_dirs:
        try:
            prefs = json.loads(prefs_path.read_text(encoding="utf-8"))
            _add(prefs.get("desktop.main_account"))
        except (OSError, ValueError, TypeError):
            pass

        sessions = [p_dir / "session.json"]
        accounts_dir = p_dir / "accounts"
        if accounts_dir.exists():
            try:
                sessions.extend(sorted(accounts_dir.glob("*/session.json")))
            except OSError:
                pass

        for path in sessions:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                _add(data.get("user_id"))
            except (OSError, ValueError, TypeError):
                continue
    return uids


def active_phoenix_user_id() -> str | None:
    """Get the currently active main account user_id for Discord Phoenix."""
    try:
        prefs = json.loads(PHOENIX_PREFS.read_text(encoding="utf-8"))
        uid = prefs.get("desktop.main_account")
        if uid:
            return str(uid)
    except (OSError, ValueError, TypeError):
        pass

    sessions = [PHOENIX_DIR / "session.json"]
    accounts_dir = PHOENIX_DIR / "accounts"
    if accounts_dir.exists():
        try:
            sessions += sorted(accounts_dir.glob("*/session.json"))
        except OSError:
            pass

    best: list[tuple[float, str]] = []
    for path in sessions:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            uid = data.get("user_id")
            if uid:
                best.append((path.stat().st_mtime, str(uid)))
        except (OSError, ValueError, TypeError):
            continue
    if not best:
        return None
    best.sort(reverse=True)
    return best[0][1]


def iter_phoenix_tokens(user_id: str | None = None) -> Iterator[str]:
    """Legacy single-account iterator: yields Phoenix token(s) for user_id or main_account."""
    uid = user_id or active_phoenix_user_id()
    if not uid:
        return
    for prefix in ("", CRED_MULTI_PREFIX):
        blob = cred_read(f"{prefix}{uid}:{CRED_SUFFIX}")
        token = decode_cred_token(blob) if blob else None
        if token:
            yield token


def enumerate_phoenix_accounts() -> list[dict[str, Any]]:
    """Enumerate all Discord Phoenix accounts stored in the OS credential vault.

    Combines full enumeration (Windows CredEnumerateW / macOS Keychain) with Phoenix local
    session files so every account previously signed into this machine is discovered.
    """
    main_uid = active_phoenix_user_id() or ""
    accounts: list[dict[str, Any]] = []
    seen_tokens: set[str] = set()

    def _append(target_name: str, blob: bytes | None, parsed_uid: str = "") -> None:
        token = decode_cred_token(blob)
        if not token or token in seen_tokens:
            return
        seen_tokens.add(token)
        uid = parsed_uid or user_id_from_token(token) or ""
        accounts.append(
            {
                "token": token,
                "user_id": uid,
                "source": SOURCE_PHOENIX,
                "target": target_name,
                "is_main": bool(main_uid and uid == main_uid),
            }
        )

    for target_name, blob in cred_enumerate(None):
        matched, parsed_uid = match_phoenix_target(target_name)
        if matched:
            _append(target_name, blob, parsed_uid)

    # Fallback: read any known session user_id directly if enumeration skipped it.
    for uid in _collect_phoenix_known_user_ids():
        for prefix in ("", CRED_MULTI_PREFIX):
            target = f"{prefix}{uid}:{CRED_SUFFIX}"
            blob = cred_read(target)
            if blob:
                _append(target, blob, uid)

    accounts.sort(key=lambda item: (0 if item.get("is_main") else 1, item.get("user_id") or ""))
    return accounts


# ---------- Electron (Discord 1.0.x) ----------


def derive_macos_safe_storage_key(password: str | bytes) -> bytes:
    """Derive 16-byte Chromium macOS os_crypt AES-128-CBC key via PBKDF2-HMAC-SHA1."""
    pwd_bytes = password.encode("utf-8") if isinstance(password, str) else password
    return hashlib.pbkdf2_hmac("sha1", pwd_bytes, MACOS_PBKDF2_SALT, MACOS_PBKDF2_ITERS, dklen=MACOS_AES_KEY_LEN)


def _load_macos_aes_key(channel_name: str) -> bytes | None:
    """Discover exact case-sensitive macOS Safe Storage service/account first, then fetch secret once."""
    ch_low = channel_name.lower()
    expected_svce_low = f"{ch_low} safe storage"
    alt_svce_low = f"{ch_low.replace('discord', 'discord ').strip()} safe storage"

    # Prefer exact metadata discovered via `security dump-keychain` (zero password prompts)
    # so we only trigger a single Keychain Allow prompt with the exact case-sensitive target.
    discovered_pairs: list[tuple[str, str | None]] = []
    dump_text = _run_security_cmd(["dump-keychain"])
    if dump_text:
        for meta in _parse_macos_keychain_dump(dump_text):
            svce = meta.get("svce", "")
            acct = meta.get("acct", "") or None
            svce_l = svce.lower()
            if svce_l in (expected_svce_low, alt_svce_low):
                pair = (svce, acct)
                if pair not in discovered_pairs:
                    discovered_pairs.append(pair)

    fallback_pairs = list(
        MACOS_SAFE_STORAGE_SERVICES.get(ch_low, MACOS_SAFE_STORAGE_SERVICES["discord"])
    )
    candidates = discovered_pairs or fallback_pairs

    for service, account in candidates:
        raw = _macos_find_generic_password(service, account)
        if not raw and account:
            raw = _macos_find_generic_password(service)
        if not raw:
            continue
        secret = raw.decode("utf-8", errors="ignore").strip()
        if secret:
            return derive_macos_safe_storage_key(secret)
    return None


def _load_aes_key_from(local_state_path: Path, channel_name: str = "discord") -> bytes | None:
    """Load Electron LevelDB AES key (DPAPI Local State on Windows, Safe Storage Keychain on macOS)."""
    if IS_MACOS:
        return _load_macos_aes_key(channel_name)
    if not IS_WINDOWS:
        return None
    try:
        state = json.loads(local_state_path.read_text(encoding="utf-8"))
        wrapped = base64.b64decode(state["os_crypt"]["encrypted_key"])
    except (OSError, KeyError, ValueError, TypeError):
        return None
    if not wrapped.startswith(DPAPI_PREFIX):
        return None
    try:
        return dpapi_decrypt(wrapped[len(DPAPI_PREFIX) :])
    except OSError:
        return None


def load_aes_key() -> bytes | None:
    """Load default Discord Electron LevelDB AES key for the current OS."""
    return _load_aes_key_from(LOCAL_STATE, "discord")


def _strip_pkcs7_padding(data: bytes, block_size: int = 16) -> bytes:
    if not data or len(data) % block_size != 0:
        raise ValueError("invalid padded block length")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size:
        raise ValueError("invalid PKCS#7 padding")
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("corrupted PKCS#7 padding")
    return data[:-pad_len]


def decrypt_token(b64_value: str, key: bytes) -> str:
    """Decrypt a dQw4w9WgXcQ:<base64> token (AES-256-GCM on Windows, AES-128-CBC on macOS)."""
    blob = base64.b64decode(b64_value)
    if len(blob) < 4 or blob[:3] not in (b"v10", b"v11"):
        raise ValueError("unexpected cipher version")

    # macOS Chromium os_crypt derives a 16-byte key and encrypts with AES-128-CBC + PKCS#7.
    if len(key) == MACOS_AES_KEY_LEN:
        ciphertext = blob[3:]
        if not ciphertext or len(ciphertext) % 16 != 0:
            raise ValueError("invalid AES-CBC ciphertext length")
        raw_plain = AES.new(key, AES.MODE_CBC, iv=MACOS_AES_CBC_IV).decrypt(ciphertext)
        plain = _strip_pkcs7_padding(raw_plain, 16)
        return plain.decode("utf-8").strip().strip('"').strip()

    # Windows Chromium os_crypt uses a 32-byte key with AES-256-GCM (v10 + 12B nonce + ct + 16B tag).
    min_len = len(AES_GCM_VERSION_PREFIX) + AES_GCM_NONCE_LEN + AES_GCM_TAG_LEN
    if len(blob) < min_len or blob[: len(AES_GCM_VERSION_PREFIX)] != AES_GCM_VERSION_PREFIX:
        raise ValueError("unexpected cipher version")
    nonce_start = len(AES_GCM_VERSION_PREFIX)
    nonce_end = nonce_start + AES_GCM_NONCE_LEN
    nonce = blob[nonce_start:nonce_end]
    ciphertext = blob[nonce_end:-AES_GCM_TAG_LEN]
    tag = blob[-AES_GCM_TAG_LEN:]
    plain = AES.new(key, AES.MODE_GCM, nonce=nonce).decrypt_and_verify(ciphertext, tag)
    return plain.decode("utf-8").strip().strip('"').strip()


def _is_token_key_value(data: bytes, value_start: int) -> bool:
    context = data[max(0, value_start - TOKEN_KEY_CONTEXT_WINDOW) : value_start]
    return b"token" in context


def _iter_leveldb_tokens_in(leveldb_dir: Path, key: bytes | None) -> Iterator[str]:
    if not leveldb_dir.exists():
        return
    try:
        files = sorted(
            (p for p in leveldb_dir.glob("*") if p.suffix in (".ldb", ".log")),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return

    entries: list[tuple[float, bool, int, bytes]] = []
    for path in files:
        try:
            data = path.read_bytes()
            mtime = path.stat().st_mtime
        except OSError:
            continue
        for match in PLAIN_RE.finditer(data):
            entries.append(
                (mtime, _is_token_key_value(data, match.start()), match.start(), match.group(0))
            )
        if key:
            for match in ENC_RE.finditer(data):
                try:
                    token = decrypt_token(match.group(1).decode("ascii"), key)
                except (ValueError, UnicodeDecodeError):
                    continue
                entries.append(
                    (
                        mtime,
                        _is_token_key_value(data, match.start()),
                        match.start(),
                        token.encode("utf-8"),
                    )
                )
    entries.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    seen: set[str] = set()
    for _, _, _, raw in entries:
        token = raw.decode("utf-8", errors="ignore")
        if token and token not in seen:
            seen.add(token)
            yield token


def iter_leveldb_tokens() -> Iterator[str]:
    """Electron (legacy): scan all plaintext and encrypted tokens in LevelDB, sorted and deduplicated."""
    key = load_aes_key()
    yield from _iter_leveldb_tokens_in(LEVELDB_DIR, key)


def enumerate_electron_tokens() -> list[str]:
    """Return all deduplicated tokens across installed Discord Electron channels (no truncation)."""
    tokens: list[str] = []
    seen: set[str] = set()

    for token in iter_leveldb_tokens():
        if token and token not in seen:
            seen.add(token)
            tokens.append(token)

    for app_dir in _iter_channel_app_dirs()[1:]:
        ldb_dir = app_dir / "Local Storage" / "leveldb"
        if not ldb_dir.exists():
            continue
        ch_key = _load_aes_key_from(app_dir / "Local State", app_dir.name)
        for token in _iter_leveldb_tokens_in(ldb_dir, ch_key):
            if token and token not in seen:
                seen.add(token)
                tokens.append(token)

    return tokens


# ---------- Unified Enumeration & Concurrent Verification ----------


def enumerate_all_tokens(
    include_phoenix: bool = True,
    include_electron: bool = True,
) -> list[dict[str, Any]]:
    """Merge Phoenix and Electron token candidates and deduplicate by token.

    Deduplication rule:
    - Identical token in both Phoenix and Electron is kept once (Phoenix takes precedence).
    - Different tokens belonging to the same user_id are both preserved and verified separately.
    """
    candidates: list[dict[str, Any]] = []
    seen_tokens: set[str] = set()

    if include_phoenix:
        for item in enumerate_phoenix_accounts():
            token = item.get("token") or ""
            if not token or token in seen_tokens:
                continue
            seen_tokens.add(token)
            uid = item.get("user_id") or user_id_from_token(token) or ""
            candidates.append(
                {
                    "token": token,
                    "user_id": uid,
                    "source": SOURCE_PHOENIX,
                    "is_main": bool(item.get("is_main", False)),
                }
            )

    if include_electron:
        for token in enumerate_electron_tokens():
            if not token or token in seen_tokens:
                continue
            seen_tokens.add(token)
            candidates.append(
                {
                    "token": token,
                    "user_id": user_id_from_token(token) or "",
                    "source": SOURCE_ELECTRON,
                    "is_main": False,
                }
            )

    return candidates


def _sanitize_network_error(exc: BaseException) -> str:
    """Convert network/HTTP exceptions into clean messages without ever including tokens."""
    if isinstance(exc, urllib.error.HTTPError):
        reason = (exc.reason or "").strip()
        return f"{exc.code} {reason}".strip()
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return f"Timeout ({int(HTTP_TIMEOUT_SECONDS)}s)"
    if isinstance(exc, urllib.error.URLError):
        reason_obj = exc.reason
        if isinstance(reason_obj, (TimeoutError, socket.timeout)):
            return f"Timeout ({int(HTTP_TIMEOUT_SECONDS)}s)"
        if isinstance(reason_obj, socket.gaierror):
            return "Network unavailable (DNS failed)"
        if isinstance(reason_obj, OSError):
            return f"Connection failed ({reason_obj.__class__.__name__})"
        return "Network connection failed"
    if isinstance(exc, (json.JSONDecodeError, ValueError)):
        return "Invalid response format"
    if isinstance(exc, OSError):
        return f"Network error ({exc.__class__.__name__})"
    return "Verification failed"


def fetch_me_detailed(
    token: str,
    timeout: float = HTTP_TIMEOUT_SECONDS,
) -> tuple[dict[str, Any] | None, str | None]:
    """Verify a single token against discord.com/api/v9/users/@me -> (user_dict, error_text)."""
    req = urllib.request.Request(
        DISCORD_ME_URL,
        headers={"Authorization": token, "User-Agent": UA},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=get_ssl_context()) as resp:
            data = json.load(resp)
            if isinstance(data, dict) and data.get("id"):
                return data, None
            return None, "Response missing user ID"
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        socket.timeout,
        json.JSONDecodeError,
        ValueError,
        OSError,
    ) as exc:
        return None, _sanitize_network_error(exc)


def fetch_me(token: str) -> dict[str, Any] | None:
    """Legacy API: return /users/@me JSON dict if alive, otherwise None."""
    me, _ = fetch_me_detailed(token, timeout=HTTP_TIMEOUT_SECONDS)
    return me


def build_unchecked_result(candidate: dict[str, Any] | str) -> dict[str, Any]:
    """Format an enumerated candidate into the standard schema when offline/no-verify mode is active."""
    if isinstance(candidate, str):
        token = candidate
        source = SOURCE_ELECTRON
        uid = user_id_from_token(token) or ""
        is_main = False
    else:
        token = str(candidate.get("token") or "")
        source = str(candidate.get("source") or SOURCE_ELECTRON)
        uid = str(candidate.get("user_id") or user_id_from_token(token) or "")
        is_main = bool(candidate.get("is_main", False))
    return {
        "token": token,
        "user_id": uid,
        "username": "",
        "global_name": None,
        "avatar": None,
        "source": source,
        "alive": False,
        "error": "Unchecked (fast mode)",
        "checked_at": _now_iso(),
        "is_main": is_main,
        "unchecked": True,
    }


def verify_single_candidate(
    candidate: dict[str, Any] | str,
    timeout: float = HTTP_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Verify one candidate token and return the unified result dictionary."""
    if isinstance(candidate, str):
        token = candidate
        source = SOURCE_ELECTRON
        fallback_uid = user_id_from_token(token) or ""
        is_main = False
    else:
        token = str(candidate.get("token") or "")
        source = str(candidate.get("source") or SOURCE_ELECTRON)
        fallback_uid = str(candidate.get("user_id") or user_id_from_token(token) or "")
        is_main = bool(candidate.get("is_main", False))

    if not token:
        return {
            "token": "",
            "user_id": fallback_uid,
            "username": "",
            "global_name": None,
            "avatar": None,
            "source": source,
            "alive": False,
            "error": "Empty token",
            "checked_at": _now_iso(),
            "is_main": is_main,
        }

    me, err = fetch_me_detailed(token, timeout=timeout)
    checked_at = _now_iso()
    if me:
        return {
            "token": token,
            "user_id": str(me.get("id") or fallback_uid),
            "username": str(me.get("username") or ""),
            "global_name": me.get("global_name"),
            "avatar": me.get("avatar"),
            "source": source,
            "alive": True,
            "error": None,
            "checked_at": checked_at,
            "is_main": is_main,
        }
    return {
        "token": token,
        "user_id": fallback_uid,
        "username": "",
        "global_name": None,
        "avatar": None,
        "source": source,
        "alive": False,
        "error": err or "Verification failed",
        "checked_at": checked_at,
        "is_main": is_main,
    }


def sort_verification_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort results with Alive accounts first, then alphabetically by username."""
    return sorted(
        results,
        key=lambda item: (
            0 if item.get("alive") else 1,
            (item.get("username") or item.get("global_name") or item.get("user_id") or "").casefold(),
            str(item.get("user_id") or ""),
        ),
    )


def verify_tokens(
    candidates: list[dict[str, Any] | str],
    max_workers: int = DEFAULT_VERIFY_WORKERS,
    on_result: Callable[[dict[str, Any]], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> list[dict[str, Any]]:
    """Concurrently verify candidate tokens with a bounded thread pool; failures never abort peers."""
    if not candidates:
        return []

    # Cap concurrency to avoid hitting Discord /users/@me rate limits (HTTP 429).
    worker_count = max(1, min(int(max_workers), MAX_VERIFY_WORKERS, len(candidates)))
    results: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=worker_count, thread_name_prefix="token-verify") as pool:
        future_map = {
            pool.submit(verify_single_candidate, candidate): candidate
            for candidate in candidates
        }
        for future in as_completed(future_map):
            if cancel_event is not None and cancel_event.is_set():
                for pending in future_map:
                    pending.cancel()
                break
            candidate = future_map[future]
            try:
                result = future.result()
            except (OSError, ValueError, RuntimeError):
                fallback_source = (
                    candidate.get("source", SOURCE_ELECTRON)
                    if isinstance(candidate, dict)
                    else SOURCE_ELECTRON
                )
                fallback_token = (
                    candidate.get("token", "") if isinstance(candidate, dict) else str(candidate)
                )
                fallback_uid = (
                    candidate.get("user_id", "")
                    if isinstance(candidate, dict)
                    else (user_id_from_token(fallback_token) or "")
                )
                result = {
                    "token": fallback_token,
                    "user_id": fallback_uid,
                    "username": "",
                    "global_name": None,
                    "avatar": None,
                    "source": fallback_source,
                    "alive": False,
                    "error": "Worker error",
                    "checked_at": _now_iso(),
                }
            results.append(result)
            if on_result is not None:
                on_result(result)

    return sort_verification_results(results)


# ---------- Legacy Single-Account Lookup ----------


def find_token(user_id: str | None = None) -> tuple[str | None, dict[str, Any] | None, str | None]:
    """Legacy single-account lookup: Phoenix main account first, fallback to Electron LevelDB."""
    seen: set[str] = set()

    def check(token: str) -> dict[str, Any] | None:
        if not token or token in seen:
            return None
        seen.add(token)
        if user_id and user_id_from_token(token) not in (None, user_id):
            return None
        me = fetch_me(token)
        if me and (not user_id or me.get("id") == user_id):
            return me
        return None

    for source, iterator in (
        (SOURCE_PHOENIX, iter_phoenix_tokens(user_id)),
        (SOURCE_ELECTRON, iter_leveldb_tokens()),
    ):
        for token in iterator:
            me = check(token)
            if me:
                return token, me, source
    return None, None, None


def get_own_token(user_id: str | None = None) -> tuple[str | None, dict[str, Any] | None]:
    """Legacy public API: return (token, me)."""
    token, me, _ = find_token(user_id)
    return token, me


# ---------- Export Helpers (Only invoked on explicit user action) ----------


def _serialize_export_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "token": item.get("token", ""),
        "user_id": item.get("user_id", ""),
        "username": item.get("username", ""),
        "global_name": item.get("global_name"),
        "avatar": item.get("avatar"),
        "source": item.get("source", ""),
        "alive": bool(item.get("alive", False)),
        "error": item.get("error"),
        "checked_at": item.get("checked_at", ""),
    }


def export_results_json(results: list[dict[str, Any]], file_path: str | Path) -> Path:
    """Export account records as UTF-8 JSON array (includes token and account metadata)."""
    path = Path(file_path)
    payload = [_serialize_export_item(item) for item in results]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def is_macos_permission_blocked() -> bool:
    """Detect whether macOS TCC is blocking read access to Discord's Application Support folder."""
    if not IS_MACOS:
        return False
    for target in (LEVELDB_DIR, APP_DIR):
        try:
            if target.exists():
                for entry in target.iterdir():
                    if entry.is_file() and entry.suffix in (".ldb", ".log"):
                        with entry.open("rb") as fh:
                            fh.read(1)
                        return False
                return False
        except PermissionError:
            return True
        except OSError:
            continue
    return False


def diagnose_local_sources() -> dict[str, Any]:
    """Return zero-secret diagnostic counts for local Discord storage & decryption health."""
    key = load_aes_key()
    enc_found = 0
    enc_ok = 0
    enc_fail_types: set[str] = set()
    plain_found = 0
    if LEVELDB_DIR.exists():
        for path in LEVELDB_DIR.glob("*"):
            if path.suffix not in (".ldb", ".log"):
                continue
            try:
                data = path.read_bytes()
            except OSError:
                continue
            plain_found += len(PLAIN_RE.findall(data))
            for match in ENC_RE.finditer(data):
                enc_found += 1
                if key:
                    try:
                        tok = decrypt_token(match.group(1).decode("ascii"), key)
                        if tok:
                            enc_ok += 1
                    except Exception as exc:
                        enc_fail_types.add(f"{exc.__class__.__name__}:{str(exc)[:32]}")
    return {
        "platform": sys.platform,
        "app_dir_exists": APP_DIR.exists(),
        "leveldb_exists": LEVELDB_DIR.exists(),
        "phoenix_exists": PHOENIX_DIR.exists(),
        "aes_key_len": len(key) if key else 0,
        "enc_found": enc_found,
        "enc_decrypted_ok": enc_ok,
        "enc_fail_types": sorted(enc_fail_types),
        "plain_found": plain_found,
        "phoenix_count": len(enumerate_phoenix_accounts()),
        "certifi_loaded": certifi is not None,
    }


def export_results_txt(results: list[dict[str, Any]], file_path: str | Path) -> Path:
    """Export raw tokens as UTF-8 plain text (one token per line)."""
    path = Path(file_path)
    lines = [str(item.get("token", "")).strip() for item in results if item.get("token")]
    content = "\n".join(lines) + ("\n" if lines else "")
    path.write_text(content, encoding="utf-8")
    return path
