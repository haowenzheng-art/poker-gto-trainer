#!/usr/bin/env python3
"""
NSIS Installer Script Generator for Poker GTO Trainer
Generates Windows installer script for use with NSIS (Nullsoft Scriptable Install System)
"""
import os
import sys
from pathlib import Path


def log(message):
    """Print formatted log message."""
    print(f"[INSTALLER] {message}")


def generate_nsis_script():
    """Generate the NSIS installer script."""

    # Paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    dist_dir = project_root / 'dist'

    # Version info
    version = "1.0.0"
    app_name = "Poker GTO Trainer"
    publisher = "GTO Training Labs"

    nsis_script = f''';!@echo off
; Generate Installer for Poker GTO Trainer
; Build with: makensis poker_gto_trainer.nsi

!define APPNAME "{app_name}"
!define PUBLISHER "{publisher}"
!define VERSION "{version}"
!define EXENAME "PokerGTOTrainer.exe"

; Installer configuration
!define MUI_PRODUCT "${{APPNAME}}"
!define MUI_VERSION "${{VERSION}}"

; Include standard headers
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

; General settings
Name "${{APPNAME}}"
OutFile "${{APPNAME}}_${{VERSION}}_Setup.exe"
InstallDir "$PROGRAMFILES\\${{PUBLISHER}}\\${{APPNAME}}"
InstallDirRegKey HKCU "Software\\${{PUBLISHER}}\\${{APPNAME}}" "InstallPath"
RequestExecutionLevel admin

; Variables
Var StartMenuFolder

; Interface settings
!define MUI_ABORTWARNING
!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"

; Pages
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "../LICENSE"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_STARTMENU Application $StartMenuFolder
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

; Languages
!insertmacro MUI_LANGUAGE "English"

; Installer Sections
Section "Main Application" SecMain
    SectionIn RO

    SetOutPath $INSTDIR

    ; Main executable
    File "${{EXENAME}}"

    ; Data directory
    File /r "data"

    ; Create shortcuts
    CreateDirectory "$SMPROGRAMS\\$StartMenuFolder"
    CreateShortcut "$SMPROGRAMS\\$StartMenuFolder\\${{APPNAME}}.lnk" "$INSTDIR\\${{EXENAME}}"
    CreateShortcut "$SMPROGRAMS\\$StartMenuFolder\\Uninstall.lnk" "$INSTDIR\\uninstall.exe"

    ; Desktop shortcut
    CreateShortcut "$DESKTOP\\${{APPNAME}}.lnk" "$INSTDIR\\${{EXENAME}}"

    ; Registry keys for uninstaller
    WriteRegStr HKCU "Software\\${{PUBLISHER}}\\${{APPNAME}}" "InstallPath" "$INSTDIR"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "DisplayName" "${{APPNAME}}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "DisplayVersion" "${{VERSION}}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "Publisher" "${{PUBLISHER}}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "UninstallString" "$INSTDIR\\uninstall.exe"
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "NoModify" 1
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "NoRepair" 1

    ; Create uninstaller
    WriteUninstaller "$INSTDIR\\uninstall.exe"

SectionEnd

Section "Add to PATH" SecPath
    ; Add application directory to PATH
    Environ::SetExpandValue "HKCU" "Environment" "PATH" "%PATH%;$INSTDIR"
    SendMessage ${{HWND_BROADCAST}} ${{WM_WININICHANGE}} 0 "STR:Environment" ${{0}}
SectionEnd

Section "-Post"
    ; Refresh icons
    RefreshShellIcons
SectionEnd

; Uninstaller Section
Section "Uninstall"
    ; Remove files and directories
    Delete "$INSTDIR\\${{EXENAME}}"
    Delete "$INSTDIR\\uninstall.exe"
    RMDir /r "$INSTDIR\\data"
    RMDir "$INSTDIR"
    RMDir "$INSTDIR\\.."

    ; Remove shortcuts
    Delete "$SMPROGRAMS\\$StartMenuFolder\\${{APPNAME}}.lnk"
    Delete "$SMPROGRAMS\\$StartMenuFolder\\Uninstall.lnk"
    RMDir "$SMPROGRAMS\\$StartMenuFolder"

    Delete "$DESKTOP\\${{APPNAME}}.lnk"

    ; Remove registry keys
    DeleteRegKey HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}"
    DeleteRegKey HKCU "Software\\${{PUBLISHER}}\\${{APPNAME}}"

    ; Refresh icons
    RefreshShellIcons

SectionEnd

; Section Descriptions
LangString DESC_SecMain ${{LANG_ENGLISH}} "Install main application and data files."
LangString DESC_SecPath ${{LANG_ENGLISH}} "Add application directory to system PATH."

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${{SecMain}} $(DESC_SecMain)
    !insertmacro MUI_DESCRIPTION_TEXT ${{SecPath}} $(DESC_SecPath)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; Functions
Function RefreshShellIcons
    System::Call 'shell32.dll::SHChangeNotify(i, i, i, i) v (0x08000000, 0, 0, 0)'
FunctionEnd

Function .onInit
    ; Check if already installed
    ReadRegStr $R0 HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APPNAME}}" "UninstallString"
    StrCmp $R0 "" done

    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION \\
        "${{APPNAME}} is already installed. $\\n$\\nClick OK to remove the previous version or Cancel to cancel this upgrade." \\
        IDOK uninst
    Abort

    uninst:
    ClearErrors
    ExecWait '$R0 _?=$INSTDIR'

    ifErrors no_remove_uninstaller done
    no_remove_uninstaller:

done:
FunctionEnd

Function un.onInit
    ; Confirm uninstallation
    MessageBox MB_YESNO "Are you sure you want to completely remove ${{APPNAME}}?" IDYES +2
    Abort
FunctionEnd
'''

    # Write NSIS script
    output_file = script_dir / 'poker_gto_trainer.nsi'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(nsis_script)

    return output_file


def create_readme():
    """Create a README for the installer build."""

    readme_content = '''# Poker GTO Trainer - Build and Installation Guide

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
'''

    output_file = Path(__file__).parent.parent / 'BUILD.md'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(readme_content)

    return output_file


def main():
    """Generate installer components."""
    log("=" * 60)
    log("Poker GTO Trainer - NSIS Installer Generator")
    log("=" * 60)
    print()

    # Generate NSIS script
    log("Generating NSIS installer script...")
    nsis_file = generate_nsis_script()
    log(f"  [OK] Created: {nsis_file}")

    print()

    # Create BUILD.md
    log("Creating BUILD documentation...")
    readme_file = create_readme()
    log(f"  [OK] Created: {readme_file}")

    print()
    log("=" * 60)
    log("Installer components generated successfully!")
    log("=" * 60)
    print()
    log("Next steps:")
    log("1. Build the executable: python build.py")
    log("2. Copy files to build/ directory")
    log("3. Build installer: makensis build/poker_gto_trainer.nsi")
    print()
    log("Note: Install NSIS from https://nsis.sourceforge.io/")


if __name__ == "__main__":
    main()