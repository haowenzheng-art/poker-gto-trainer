;!@echo off
; Generate Installer for Poker GTO Trainer
; Build with: makensis poker_gto_trainer.nsi

!define APPNAME "Poker GTO Trainer"
!define PUBLISHER "GTO Training Labs"
!define VERSION "1.0.0"
!define EXENAME "PokerGTOTrainer.exe"

; Installer configuration
!define MUI_PRODUCT "${APPNAME}"
!define MUI_VERSION "${VERSION}"

; Include standard headers
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

; General settings
Name "${APPNAME}"
OutFile "${APPNAME}_${VERSION}_Setup.exe"
InstallDir "$PROGRAMFILES\${PUBLISHER}\${APPNAME}"
InstallDirRegKey HKCU "Software\${PUBLISHER}\${APPNAME}" "InstallPath"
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
    File "${EXENAME}"

    ; Data directory
    File /r "data"

    ; Create shortcuts
    CreateDirectory "$SMPROGRAMS\$StartMenuFolder"
    CreateShortcut "$SMPROGRAMS\$StartMenuFolder\${APPNAME}.lnk" "$INSTDIR\${EXENAME}"
    CreateShortcut "$SMPROGRAMS\$StartMenuFolder\Uninstall.lnk" "$INSTDIR\uninstall.exe"

    ; Desktop shortcut
    CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\${EXENAME}"

    ; Registry keys for uninstaller
    WriteRegStr HKCU "Software\${PUBLISHER}\${APPNAME}" "InstallPath" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayName" "${APPNAME}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayVersion" "${VERSION}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "Publisher" "${PUBLISHER}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "UninstallString" "$INSTDIR\uninstall.exe"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoRepair" 1

    ; Create uninstaller
    WriteUninstaller "$INSTDIR\uninstall.exe"

SectionEnd

Section "Add to PATH" SecPath
    ; Add application directory to PATH
    Environ::SetExpandValue "HKCU" "Environment" "PATH" "%PATH%;$INSTDIR"
    SendMessage ${HWND_BROADCAST} ${WM_WININICHANGE} 0 "STR:Environment" ${0}
SectionEnd

Section "-Post"
    ; Refresh icons
    RefreshShellIcons
SectionEnd

; Uninstaller Section
Section "Uninstall"
    ; Remove files and directories
    Delete "$INSTDIR\${EXENAME}"
    Delete "$INSTDIR\uninstall.exe"
    RMDir /r "$INSTDIR\data"
    RMDir "$INSTDIR"
    RMDir "$INSTDIR\.."

    ; Remove shortcuts
    Delete "$SMPROGRAMS\$StartMenuFolder\${APPNAME}.lnk"
    Delete "$SMPROGRAMS\$StartMenuFolder\Uninstall.lnk"
    RMDir "$SMPROGRAMS\$StartMenuFolder"

    Delete "$DESKTOP\${APPNAME}.lnk"

    ; Remove registry keys
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}"
    DeleteRegKey HKCU "Software\${PUBLISHER}\${APPNAME}"

    ; Refresh icons
    RefreshShellIcons

SectionEnd

; Section Descriptions
LangString DESC_SecMain ${LANG_ENGLISH} "Install main application and data files."
LangString DESC_SecPath ${LANG_ENGLISH} "Add application directory to system PATH."

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} $(DESC_SecMain)
    !insertmacro MUI_DESCRIPTION_TEXT ${SecPath} $(DESC_SecPath)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; Functions
Function RefreshShellIcons
    System::Call 'shell32.dll::SHChangeNotify(i, i, i, i) v (0x08000000, 0, 0, 0)'
FunctionEnd

Function .onInit
    ; Check if already installed
    ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "UninstallString"
    StrCmp $R0 "" done

    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION \
        "${APPNAME} is already installed. $\n$\nClick OK to remove the previous version or Cancel to cancel this upgrade." \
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
    MessageBox MB_YESNO "Are you sure you want to completely remove ${APPNAME}?" IDYES +2
    Abort
FunctionEnd
