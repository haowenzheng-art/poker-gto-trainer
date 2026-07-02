# -*- mode: python ; coding: utf-8 -*-

"""
PyInstaller spec file for Poker GTO Trainer

Build command: pyinstaller poker_trainer.spec --clean
"""

import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Configuration
block_cipher = None

# Collect data files
datas = [
    ('data', 'data'),  # Strategy data files
]

# Collect all submodules for key packages
hiddenimports = [
    'PyQt6',
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'treys',
    'rich',
]

# Additional hidden imports from collect_submodules
hiddenimports += collect_submodules('treys')
hiddenimports += collect_submodules('rich')

# Analysis
a = Analysis(
    ['main.py'],  # Main entry point (create this file)
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude unnecessary modules to reduce size
        'matplotlib',
        'scipy',
        'pandas',
        'numpy',
        'PIL',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Remove unnecessary files from the distribution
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
    console=False,  # Set to False for GUI application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico',  # Add icon file if available
    version_file=None,  # Add version info file for Windows
)
