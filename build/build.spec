# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller Specification File for Poker GTO Trainer
Builds standalone executable for Windows
"""

block_cipher = None

# Collect all hidden imports
hiddenimports = [
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'matplotlib.backends.backend_qt5agg',
    'matplotlib.pyplot',
    'treys',
    'rich',
    'rich.console',
    'rich.table',
    'sqlite3',
    'numpy',
    'pandas',
]

# Collect all Python packages
a = Analysis(
    ['../main.py'],
    pathex=[],
    binaries=[],
    datas=[
        # Data directory - contains poker training data
        ('../data', 'data'),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'unittest',
        'test',
        'distutils',
    ],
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
    name='PokerGTOTrainer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Keep console for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='../build/version_info.txt',  # Windows version info
    icon='../build/icon.ico',  # Application icon
)