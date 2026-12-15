# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect Flet data files
flet_data = collect_data_files('flet')
flet_runtime = collect_data_files('flet_runtime')
flet_desktop = collect_data_files('flet_desktop')

# Collect all data files
datas = []
datas += flet_data
datas += flet_runtime
datas += flet_desktop

# Hidden imports for Flet
hiddenimports = []
hiddenimports += collect_submodules('flet')
hiddenimports += collect_submodules('flet_runtime')
hiddenimports += collect_submodules('flet_desktop')
hiddenimports += ['pyvirtualcam', 'cv2']

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='CamFilterPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
