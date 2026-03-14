; ============================================================
;  RoboVAI Boost 360 Pro — Inno Setup Script
;  Version 2.2
;  Includes: Desktop Icon, Startup Option, Full Uninstaller
;            with config/log cleanup on uninstall
; ============================================================

#define AppName      "RoboVAI Boost 360 Pro"
#define AppVersion   "2.2"
#define AppExe       "RoboVAI Boost 360.exe"
#define AppPublisher "RoboVAI Tech"
#define AppURL       "https://robovai.tech/"
#define AppId        "D37F2F12-BA1A-45AF-BA43-E62DCD62B7ED"

[Setup]
AppId={{{#AppId}}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} v{#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL={#AppURL}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=E:\apps\organizer\Output
OutputBaseFilename=RoboVAI_Boost_360_Pro_v{#AppVersion}_Setup
SetupIconFile=E:\apps\organizer\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName} v{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=120
PrivilegesRequired=admin
MinVersion=6.1
; Restart if files locked
CloseApplications=yes
RestartIfNeededByRun=yes
; Versioning — allow upgrade-in-place
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} Installer
VersionInfoTextVersion={#AppVersion}

; ── Language ──────────────────────────────────────────────
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

; ── Install options shown to user ─────────────────────────
[Tasks]
Name: "desktopicon";  Description: "Create a Desktop shortcut";    GroupDescription: "Shortcuts:"; Flags: unchecked
Name: "startupicon";  Description: "Launch RoboVAI when Windows starts"; GroupDescription: "Startup:"; Flags: unchecked

; ── Files ─────────────────────────────────────────────────
[Files]
; Main application bundle
Source: "E:\apps\organizer\dist\RoboVAI Boost 360\*"; DestDir: "{app}"; \
  Flags: ignoreversion recursesubdirs createallsubdirs
Source: "E:\apps\organizer\icon.ico"; DestDir: "{app}"; Flags: ignoreversion

; ── Shortcuts ─────────────────────────────────────────────
[Icons]
; Start Menu
Name: "{group}\{#AppName}";       Filename: "{app}\{#AppExe}"; IconFilename: "{app}\icon.ico"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
; Desktop (optional)
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon
; Startup (optional)
Name: "{autostartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\icon.ico"; Tasks: startupicon

; ── Registry ──────────────────────────────────────────────
[Registry]
; Add to "Add/Remove Programs" with extra metadata
Root: HKLM; Subkey: "Software\{#AppPublisher}\{#AppName}"; \
  ValueType: string; ValueName: "InstallPath"; ValueData: "{app}"; Flags: uninsdeletekey
Root: HKLM; Subkey: "Software\{#AppPublisher}\{#AppName}"; \
  ValueType: string; ValueName: "Version";     ValueData: "{#AppVersion}"

; ── Run after install ─────────────────────────────────────
[Run]
Filename: "{app}\{#AppExe}"; \
  Description: "Launch {#AppName} now"; \
  Flags: nowait postinstall skipifsilent

; ── Cleanup on UNINSTALL ──────────────────────────────────
[UninstallRun]
; Remove startup registry key (if user had enabled it)
Filename: "reg"; Parameters: "delete ""HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run"" /v ""{#AppName}"" /f"; \
  Flags: runhidden; RunOnceId: "RemoveStartup"

[UninstallDelete]
; Delete user config and log files left by the app
Type: files;      Name: "{app}\config.json"
Type: files;      Name: "{app}\error.log"
Type: files;      Name: "{app}\error.log.1"
Type: files;      Name: "{app}\error.log.2"
Type: files;      Name: "{app}\error.log.3"
; Remove any leftover temp/cache directories
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\logs"
; Remove the install directory itself if empty after uninstall
Type: dirifempty;  Name: "{app}"

; ── Pascal script for advanced cleanup ────────────────────
[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  AppDataPath : String;
  Msg         : String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    // Ask user if they want to delete saved settings
    Msg := 'Do you want to permanently delete all RoboVAI settings and license data?' + #13#10 + #13#10 +
           'هل تريد حذف جميع بيانات RoboVAI (الإعدادات والترخيص) نهائياً؟' + #13#10 + #13#10 +
           'Click YES to delete everything, NO to keep your settings.';

    if MsgBox(Msg, mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      // Delete AppData roaming folder if it was used
      AppDataPath := ExpandConstant('{userappdata}\RoboVAI');
      if DirExists(AppDataPath) then
        DelTree(AppDataPath, True, True, True);
    end;
  end;
end;
