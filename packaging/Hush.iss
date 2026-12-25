; The Windows installer. Build dist/Hush first, then: iscc /DVersion=1.0.0 packaging\Hush.iss
; It installs for one person, so Windows never asks for an administrator.
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6C0C2B7E-6C1B-4B62-9C53-6B2F3B5E7A41}
AppName=Hush
AppVersion={#Version}
AppVerName=Hush {#Version}
AppPublisher=Hush
AppPublisherURL=https://github.com/gege010/hush
AppSupportURL=https://github.com/gege010/hush/issues
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Hush
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern
WizardSmallImageFile=small.bmp
WizardImageFile=side.bmp
SetupIconFile=..\assets\hush.ico
UninstallDisplayIcon={app}\Hush.exe
UninstallDisplayName=Hush
OutputDir=..\dist
OutputBaseFilename=Hush-Setup
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
CloseApplications=force
RestartApplications=no

[Messages]
SetupAppTitle=Hush
SetupWindowTitle=Hush
FinishedHeadingLabel=Hush is ready
FinishedLabelNoIcons=Meetings, transcripts and notes stay on this computer.
FinishedLabel=Meetings, transcripts and notes stay on this computer.
ClickFinish=

[Tasks]
Name: desktop; Description: "Put Hush on the desktop"; GroupDescription: "Shortcuts:"
Name: startup; Description: "Start Hush with Windows, so it can offer to record calls"; GroupDescription: "Shortcuts:"; Flags: unchecked

[InstallDelete]
; Files of an older version must not mix with the new ones.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Hush\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Hush"; Filename: "{app}\Hush.exe"; AppUserModelID: "Hush.Hush"
Name: "{autodesktop}\Hush"; Filename: "{app}\Hush.exe"; AppUserModelID: "Hush.Hush"; Tasks: desktop

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Hush"; ValueData: """{app}\Hush.exe"" --quiet"; Tasks: startup
; hush://meeting/... opens a meeting. A link can only open something, never start it.
Root: HKCU; Subkey: "Software\Classes\hush"; ValueType: string; ValueData: "URL:Hush"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\hush"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\hush\shell\open\command"; ValueType: string; ValueData: """{app}\Hush.exe"" ""%1"""

[Run]
Filename: "{app}\Hush.exe"; Description: "Open Hush"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Hush.exe"; Flags: nowait; Check: Reopen

[Code]
function Reopen: Boolean;
begin
  Result := ExpandConstant('{param:REOPEN|0}') = '1';
end;

{ 0 when no copy of Hush is running any more, 2 when it is recording. }
function CloseHush: Integer;
begin
  Result := 0;
  if FileExists(ExpandConstant('{app}\Hush.exe')) then
    if not Exec(ExpandConstant('{app}\Hush.exe'), '--quit', '', SW_HIDE, ewWaitUntilTerminated, Result) then
      Result := 0;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if CloseHush = 2 then
    Result := 'Hush is recording a meeting. Finish it, then run this again.';
end;

function InitializeUninstall: Boolean;
begin
  Result := CloseHush <> 2;
  if not Result then
    SuppressibleMsgBox('Hush is recording a meeting. Finish it, then try again.', mbInformation, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Models: String;
begin
  if Step <> usPostUninstall then
    Exit;
  RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Hush');
  Models := ExpandConstant('{localappdata}\Hush\models');
  if DirExists(Models) then
    if SuppressibleMsgBox('Also delete the downloaded AI models? They take several gigabytes and can be downloaded again.' + #13#10#13#10 + 'Your meetings are kept either way.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(Models, True, True, True);
end;
