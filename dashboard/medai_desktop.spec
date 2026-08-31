# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path


repo_root = Path(SPECPATH).resolve().parent

a = Analysis(
    [str(repo_root / "dashboard/app_server.py")],
    pathex=[str(repo_root)],
    binaries=[],
    datas=[(str(repo_root / "dashboard/static"), "dashboard/static")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["cv2", "numpy", "pandas", "pydicom", "PIL", "torch", "ultralytics"],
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
    name="MedAI",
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
    version=str(repo_root / "dashboard/version_info.txt"),
)
