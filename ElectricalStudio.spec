# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['devices.ct_mfs_win', 'devices.re7ml_win', 'devices.grt8_win', 'devices.grt8x1_win', 'devices.grt8k1_win', 'devices.erx20_win', 'devices.mcb10_win', 'devices.vg531t_win', 'devices.e5cn_win', 'devices.ch702_win', 'devices.h7cc_win', 'devices.pesaje_win', 'devices.rtd_win', 'devices.logo_win'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ElectricalStudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icono.ico'],
)
