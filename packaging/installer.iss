; Inno Setup recipe. Installs for the signed-in user only, so Windows never asks for an administrator.
[Setup]
AppId={{A7D5E2B4-91C3-4F68-8E0A-3C52D7B6F914}
AppName=Saygac
AppVersion={#Version}
AppVerName=Saygac {#Version}
AppPublisher=Said Sarukhanov
AppPublisherURL=https://github.com/srxnvseid/saygac
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Saygac
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=Saygac-Setup-{#Version}
SetupIconFile=..\build\saygac.ico
UninstallDisplayIcon={app}\Saygac.exe
LicenseFile=..\LICENSE
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
; closing the window only hides Saygac, so it has to be ended before its files can be replaced
CloseApplications=force
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
; ticked by default. It was "desktopicon", unticked, and Windows would remember that for people who already have the app
Name: "desktop"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Saygac\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Saygac"; Filename: "{app}\Saygac.exe"; AppUserModelID: "srxnvseid.Saygac"
Name: "{autodesktop}\Saygac"; Filename: "{app}\Saygac.exe"; Tasks: desktop; AppUserModelID: "srxnvseid.Saygac"

[Run]
Filename: "{app}\Saygac.exe"; Description: "{cm:LaunchProgram,Saygac}"; Flags: nowait postinstall skipifsilent
; Saygac updates itself with /SILENT /RELAUNCH=1
Filename: "{app}\Saygac.exe"; Flags: nowait; Check: Relaunch

[Registry]
; The log and settings stay. Only "Start with Windows" goes, because there is nothing left to start.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "Saygac"; Flags: uninsdeletevalue dontcreatekey

[Code]
function Relaunch: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:RELAUNCH|0}') = '1');
end;
