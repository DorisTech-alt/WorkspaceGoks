#define AppName "Goks"
#define AppVersion "1.4.0"

[Setup]
AppId={{B6E4A1F2-7C3D-4E58-9A1B-2F6D8C0E5A47}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Oyafunke adewunmi joel
VersionInfoCompany=Adegoke Technologies Limited
VersionInfoDescription=WorkspaceGoks desktop application
VersionInfoProductName=WorkspaceGoks
VersionInfoProductVersion=1.4.0
VersionInfoCopyright=Copyright (C) 2026 Oyafunke adewunmi joel - Adegoke Technologies Limited
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
InfoBeforeFile=installer\INSTALLATION-ACCESS.txt
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=installer
OutputBaseFilename=GoksSetup
SetupIconFile=assets\goks.ico
UninstallDisplayIcon={app}\Goks.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "startup"; Description: "Start Goks when I sign in to Windows"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "dist\Goks\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\Goks.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Goks.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Goks"; ValueData: """{app}\Goks.exe"""; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\Goks.exe"; Description: "Launch Goks"; Flags: nowait postinstall skipifsilent
