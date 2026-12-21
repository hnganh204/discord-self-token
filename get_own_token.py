"""Lay user token Discord cua chinh minh tu client desktop dang dang nhap.

Ho tro 2 doi client:
- Phoenix (Discord ban moi): account dang dang nhap lay tu
  `%APPDATA%\\discord\\phoenix\\roaming_prefs.json` (`desktop.main_account`),
  token doc tu Windows Credential Manager (target `<uid>:token.com.discord...`).
- Electron (Discord ban cu): token plaintext hoac ma hoa `dQw4w9WgXcQ:`
  (AES-256-GCM, key trong `Local State` duoc bao bang DPAPI) trong LevelDB;
  uu tien ban ghi key `token` moi nhat = account dang dang nhap.

Cach dung:
    python get_own_token.py                 # in token con song
    python get_own_token.py --check         # thong tin da che, khong in token
    python get_own_token.py --copy          # copy token vao clipboard
    python get_own_token.py --user-id 123   # chi lay token cua dung user id
"""

from __future__ import annotations

import argparse
import sys

import token_core
from token_core import (
    APP_DIR,
    CRED_SUFFIX,
    CREDENTIALW,
    DATA_BLOB,
    DEFAULT_VERIFY_WORKERS,
    DISCORD_ME_URL,
    ENC_RE,
    HTTP_TIMEOUT_SECONDS,
    LEVELDB_DIR,
    LOCAL_STATE,
    PHOENIX_DIR,
    PHOENIX_PREFS,
    PLAIN_RE,
    SOURCE_ELECTRON,
    SOURCE_PHOENIX,
    UA,
    _is_token_key_value,
    active_phoenix_user_id,
    build_unchecked_result,
    copy_to_clipboard,
    cred_enumerate,
    cred_read,
    decode_cred_token,
    decrypt_token,
    dpapi_decrypt,
    enumerate_all_tokens,
    enumerate_electron_tokens,
    enumerate_phoenix_accounts,
    export_results_json,
    export_results_txt,
    fetch_me,
    fetch_me_detailed,
    find_token,
    get_own_token,
    iter_leveldb_tokens,
    iter_phoenix_tokens,
    load_aes_key,
    mask_token,
    match_phoenix_target,
    sort_verification_results,
    user_id_from_token,
    verify_single_candidate,
    verify_tokens,
)

__all__ = [
    "APP_DIR",
    "LOCAL_STATE",
    "LEVELDB_DIR",
    "PHOENIX_DIR",
    "PHOENIX_PREFS",
    "CRED_SUFFIX",
    "UA",
    "PLAIN_RE",
    "ENC_RE",
    "DISCORD_ME_URL",
    "HTTP_TIMEOUT_SECONDS",
    "DEFAULT_VERIFY_WORKERS",
    "SOURCE_PHOENIX",
    "SOURCE_ELECTRON",
    "DATA_BLOB",
    "CREDENTIALW",
    "cred_read",
    "cred_enumerate",
    "active_phoenix_user_id",
    "decode_cred_token",
    "match_phoenix_target",
    "iter_phoenix_tokens",
    "enumerate_phoenix_accounts",
    "dpapi_decrypt",
    "copy_to_clipboard",
    "load_aes_key",
    "decrypt_token",
    "user_id_from_token",
    "iter_leveldb_tokens",
    "enumerate_electron_tokens",
    "enumerate_all_tokens",
    "_is_token_key_value",
    "fetch_me",
    "fetch_me_detailed",
    "verify_single_candidate",
    "verify_tokens",
    "sort_verification_results",
    "build_unchecked_result",
    "find_token",
    "get_own_token",
    "mask_token",
    "export_results_json",
    "export_results_txt",
    "pause_if_interactive",
    "main",
]


def pause_if_interactive(force: bool = False) -> None:
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return
    if force or len(sys.argv) == 1:
        try:
            input("\nNhan Enter de thoat...")
        except EOFError:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="chi in thong tin da che")
    parser.add_argument("--copy", action="store_true", help="copy token vao clipboard")
    parser.add_argument("--user-id", help="chi lay token cua user id nay")
    parser.add_argument("--diag", action="store_true", help="in thong tin chan doan (khong in token)")
    args = parser.parse_args()

    if args.diag:
        for k, v in token_core.diagnose_local_sources().items():
            print(f"{k}={v}")
        return

    if not token_core.APP_DIR.exists():
        print("Khong thay Discord desktop. Dang nhap client truoc.")
        pause_if_interactive(force=True)
        sys.exit(1)
    token, me, source = find_token(args.user_id)
    if not token or not me:
        print("Khong tim thay token con song. Dang nhap lai Discord desktop roi chay lai.")
        pause_if_interactive(force=True)
        sys.exit(1)
    if args.check:
        print(
            f"alive user={me.get('username')} id={me.get('id')} source={source} "
            f"token={token[:8]}...{token[-4:]} len={len(token)}"
        )
    elif args.copy:
        if copy_to_clipboard(token):
            print(
                f"Da copy token vao clipboard (user={me.get('username')} id={me.get('id')} source={source})."
            )
        else:
            print("Copy clipboard that bai. Chay khong kem --copy de xem token roi copy tay.")
            print(token)
    else:
        print(token)
    pause_if_interactive()


if __name__ == "__main__":
    main()
