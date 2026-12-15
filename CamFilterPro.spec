# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ['main.py'],
    datas=collect_data_files('flet') + collect_data_files('flet_desktop'),
    hiddenimports=['flet_desktop'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name='CamFilterPro',
    console=False,
)
