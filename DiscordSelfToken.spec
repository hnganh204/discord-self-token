# -*- mode: python ; coding: utf-8 -*-
import importlib.util
import sys
from PyInstaller.utils.hooks import collect_data_files

IS_MACOS = sys.platform == "darwin"

# Prefer PySide6; fall back automatically to PyQt6 if only PyQt6 is installed on the build host.
_has_pyside6 = importlib.util.find_spec("PySide6") is not None
_qt_pkg = "PySide6" if _has_pyside6 else "PyQt6"
_other_qt = "PyQt6" if _has_pyside6 else "PySide6"
_icon_file = "assets/popostore_icon.icns" if IS_MACOS else "assets/popostore_icon.ico"

_hidden = [
    "token_core",
    "get_own_token",
    "certifi",
    "Crypto",
    "Crypto.Cipher",
    "Crypto.Cipher.AES",
    "Crypto.Cipher._mode_cbc",
    "Crypto.Cipher._mode_gcm",
    "Crypto.Cipher._raw_aes",
    "Crypto.Cipher._raw_cbc",
    "Crypto.Cipher._raw_ecb",
    "Crypto.Cipher._raw_ctr",
    "Crypto.Cipher._raw_ocb",
    "Crypto.Util",
    "Crypto.Util._raw_api",
    f"{_qt_pkg}.QtCore",
    f"{_qt_pkg}.QtGui",
    f"{_qt_pkg}.QtWidgets",
]

_excludes = [
    _other_qt,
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
    f"{_qt_pkg}.QtQml",
    f"{_qt_pkg}.QtQuick",
    f"{_qt_pkg}.QtQuickWidgets",
    f"{_qt_pkg}.QtMultimedia",
    f"{_qt_pkg}.QtMultimediaWidgets",
    f"{_qt_pkg}.QtWebEngineCore",
    f"{_qt_pkg}.QtWebEngineWidgets",
    f"{_qt_pkg}.Qt3DCore",
    f"{_qt_pkg}.QtSql",
    f"{_qt_pkg}.QtNetwork",
    f"{_qt_pkg}.QtPdf",
    f"{_qt_pkg}.QtSvg",
    f"{_qt_pkg}.QtOpenGL",
    f"{_qt_pkg}.QtOpenGLWidgets",
    f"{_qt_pkg}.QtDBus",
    f"{_qt_pkg}.QtBluetooth",
    f"{_qt_pkg}.QtPositioning",
    f"{_qt_pkg}.QtSensors",
    f"{_qt_pkg}.QtSerialPort",
    f"{_qt_pkg}.QtTest",
]

a = Analysis(
    ["gui.py"],
    pathex=["."],
    binaries=[],
    datas=[("assets/popostore_logo.png", "assets")] + collect_data_files("certifi"),
    hiddenimports=_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=_excludes,
    noarchive=False,
    optimize=1,
)

# Strip unused Qt6 plugins & translation packs without breaking required platform/image libraries.
_DROP_WIN_BINARIES = {
    "opengl32sw.dll",
    "d3dcompiler_47.dll",
    "qt6pdf.dll",
    "qt6svg.dll",
    "qt6network.dll",
    "qt6opengl.dll",
    "qt6dbus.dll",
    "qpdf.dll",
    "qsvg.dll",
    "qsvgicon.dll",
    "qtiff.dll",
    "qwebp.dll",
    "qgif.dll",
    "qicns.dll",
    "qtga.dll",
    "qwbmp.dll",
    "qdirect2d.dll",
    "qminimal.dll",
}

_DROP_MAC_PLUGINS = {
    "libqpdf.dylib",
    "libqsvg.dylib",
    "libqsvgicon.dylib",
    "libqtiff.dylib",
    "libqwebp.dylib",
    "libqgif.dylib",
    "libqicns.dylib",
    "libqtga.dylib",
    "libqwbmp.dylib",
}


def _keep_binary(entry):
    dest = entry[0].replace("\\", "/").lower()
    fname = dest.rsplit("/", 1)[-1]
    if IS_MACOS:
        if fname in _DROP_MAC_PLUGINS:
            return False
    else:
        if fname in _DROP_WIN_BINARIES:
            return False
    if "/translations/" in dest or "/tls/" in dest or "/networkinformation/" in dest:
        return False
    return True


def _keep_data(entry):
    dest = entry[0].replace("\\", "/").lower()
    if "/translations/" in dest or dest.endswith(".qm"):
        return False
    return True


a.binaries = [b for b in a.binaries if _keep_binary(b)]
a.datas = [d for d in a.datas if _keep_data(d)]

pyz = PYZ(a.pure)

if IS_MACOS:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="DiscordSelfToken",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=_icon_file,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="DiscordSelfToken",
    )
    app = BUNDLE(
        coll,
        name="DiscordSelfToken.app",
        icon=_icon_file,
        bundle_identifier="com.popostore.discord-self-token",
        info_plist={
            "CFBundleDisplayName": "Discord Self Token",
            "CFBundleName": "Discord Self Token",
            "CFBundleShortVersionString": "2.1.2",
            "CFBundleVersion": "2.1.2",
            "NSHighResolutionCapable": True,
        },
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="DiscordSelfToken",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        icon=_icon_file,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
