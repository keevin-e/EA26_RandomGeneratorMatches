# -*- mode: python ; coding: utf-8 -*-
# Ejecutable de un solo archivo. all_random.json se incluye como copia de respaldo;
# si hay un all_random.json junto al ejecutable, main.py usa ese (ver ruta_datos).
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    # pyfiglet carga sus fuentes (.flf) como archivos de datos, no como módulos.
    datas=[('all_random.json', '.')] + collect_data_files('pyfiglet'),
    hiddenimports=['pyfiglet.fonts'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['requests', 'bs4'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)
