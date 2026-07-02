# Poker GTO Trainer - Build and Installation Guide

## Building the Executable

### Prerequisites

1. Install Python 3.8 or later
2. Install dependencies:
   ```
   pip install pyinstaller pyqt6 treys rich matplotlib
   ```

### Build Process

1. Open a terminal in the `build/` directory
2. Run the build script:
   ```bash
   python build.py
   ```

This will:
- Check all dependencies
- Clean previous build artifacts
- Build the standalone executable with PyInstaller
- Verify the build
- Create a release package ZIP

### Output Location

After successful build:
- Executable: `dist/PokerGTOTrainer.exe`
- Release package: `PokerGTOTrainer_v1.0.0_YYYYMMDD.zip`

## Running the Application

### GUI Version (Default)
```bash
./PokerGTOTrainer.exe
# or
./PokerGTOTrainer.exe --gui
```

### Console Version
```bash
./PokerGTOTrainer.exe --console
```

## Creating Windows Installer

### Prerequisites

1. Install NSIS (Nullsoft Scriptable Install System)
   - Download from: https://nsis.sourceforge.io/

### Generate Installer

1. First, build the executable using `python build.py`
2. Copy the generated files to the `build/` directory:
   ```
   cp dist/PokerGTOTrainer.exe build/
   cp -r dist/data build/
   ```
3. Generate NSIS script:
   ```bash
   python installer.py
   ```
4. Build the installer with NSIS:
   ```bash
   makensis build/poker_gto_trainer.nsi
   ```

### Output

- Installer: `Poker GTO Trainer_1.0.0_Setup.exe`

### Installing

Run the installer and follow the setup wizard:
- Choose installation directory
- Select components (Main Application, Add to PATH)
- Create desktop shortcut
- Complete installation

### Uninstalling

Use the uninstaller:
- Go to: Start Menu → Programs → Poker GTO Trainer → Uninstall
- Or run: `uninstall.exe` from installation directory

## Troubleshooting

### Build Fails

- Ensure all dependencies are installed
- Check that `main.py` exists in project root
- Verify `data/` directory contains required files

### Missing Icons

- Place your icon file at `build/icon.ico`
- Recommended size: 256x256 pixels
- Supports multiple resolutions in one ICO file

### Runtime Errors

- Check that data directory is present alongside executable
- Verify all subdirectories are copied correctly
- Run with `--console` flag for error messages

## Advanced Configuration

### Customizing build.spec

Edit `build/build.spec` to:
- Add more hidden imports
- Include additional data files
- Exclude unwanted modules
- Change output filename

### Updating Version

Edit `build/version_info.txt` and update version numbers in:
- `build.spec`
- `build/installer.py`

## Support

For issues or questions:
- Check console output for error messages
- Verify all dependencies are correctly installed
- Ensure data files are properly included

## License

Copyright © 2026 GTO Training Labs
All rights reserved.
