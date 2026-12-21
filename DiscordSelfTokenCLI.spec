# -*- mode: python ; coding: utf-8 -*-

_hidden = [
    "token_core",
    "Crypto",
    "Crypto.Cipher",
    "Crypto.Cipher.AES",
    "Crypto.Cipher._raw_aes",
    "Crypto.Cipher._raw_ecb",
    "Crypto.Cipher._raw_ctr",
    "Crypto.Cipher._raw_ocb",
    "Crypto.Util",
    "Crypto.Util._raw_api",
]

_excludes = [
    "PySide6",
    "PyQt6",
    "tkinter",
    "setuptools",
    "pkg_resources",
    "distutils",
    "pydoc",
    "pydoc_data",
    "doctest",
    "unittest",
    "lib2to3",
    "xmlrpc",
    "pdb",
    "Crypto.PublicKey",
    "Crypto.Signature",
    "Crypto.Math",
    "Crypto.Protocol",
]

a = Analysis(
    ["get_own_token.py"],
    pathex=["."],
    binaries=[],
    datas=[],
    hiddenimports=_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=_excludes,
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="DiscordSelfTokenCLI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    icon="assets/popostore_icon.ico",
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
