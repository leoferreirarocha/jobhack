; Per-user installer. Build: ISCC.exe /DVersion=0.23.0 installer.iss
#ifndef Version
  #error Pass the version with /DVersion=x.y.z
#endif

#ifndef Dist
  #define Dist "dist"
#endif

[Setup]
AppId={{6B0B6C0E-6E0B-4C35-9C0B-3B7C3E0D7A21}
AppName=JobHack
AppVersion={#Version}
AppPublisher=JobHack
AppPublisherURL=https://github.com/leoferreirarocha/jobhack
VersionInfoVersion={#Version}
VersionInfoProductName=JobHack
VersionInfoProductVersion={#Version}
VersionInfoProductTextVersion={#Version}
VersionInfoDescription=JobHack Setup
DefaultDirName={localappdata}\Programs\JobHack
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Dist}
OutputBaseFilename=JobHack-Setup
SetupIconFile=public\app.ico
UninstallDisplayIcon={app}\JobHack.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[CustomMessages]
en.InUse=JobHack is open. Quit it in Settings and try again.
pt.InUse=O JobHack está aberto. Encerre em Preferências e tente de novo.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
Type: filesandordirs; Name: "{app}\extension"

[Files]
Source: "{#Dist}\JobHack.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Dist}\extension\*"; DestDir: "{app}\extension"; Flags: ignoreversion recursesubdirs
Source: "THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "PRIVACY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\JobHack"; Filename: "{app}\JobHack.exe"
Name: "{autodesktop}\JobHack"; Filename: "{app}\JobHack.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\JobHack.exe"; Description: "{cm:LaunchProgram,JobHack}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Tasks, startup entry and link. The candidate's data stays on the computer.
Filename: "{app}\JobHack.exe"; Parameters: "--remove"; RunOnceId: "remove"; Flags: runhidden waituntilterminated

[Code]
function InUse(Path: String): Boolean;
var
  Stream: TFileStream;
begin
  Result := False;
  if FileExists(Path) then
    try
      Stream := TFileStream.Create(Path, fmOpenReadWrite or fmShareExclusive);
      Stream.Free;
    except
      Result := True;
    end;
end;

function Relaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  I, Limit: Integer;
  Target: String;
begin
  // An update waits for the running app to close. A person gets the message sooner.
  Target := ExpandConstant('{app}\JobHack.exe');
  if WizardSilent then Limit := 480 else Limit := 12;
  Result := '';
  for I := 1 to Limit do
  begin
    if not InUse(Target) then Exit;
    Sleep(500);
  end;
  Result := CustomMessage('InUse');
end;

procedure DeinitializeSetup;
var
  Code: Integer;
  Target: String;
begin
  // The app opens again after an update, also when the files were not replaced.
  if not Relaunch then Exit;
  try
    Target := ExpandConstant('{app}\JobHack.exe');
  except
    Exit;
  end;
  if FileExists(Target) then
    Exec(Target, '--updated', '', SW_SHOWNORMAL, ewNoWait, Code);
end;
