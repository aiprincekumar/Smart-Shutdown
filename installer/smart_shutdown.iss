; Smart Shutdown - Inno Setup 6 Installer Script
; Developer: Atul Verma (aiprincekumar)

#define MyAppName "Smart Shutdown"
#define MyAppVersion "2.0.2"
#define MyAppPublisher "Atul Verma"
#define MyAppURL "https://github.com/aiprincekumar/Smart-Shutdown"
#define MyAppExeName "SmartShutdown.exe"

[Setup]
AppId={{8F4E2C1A-9B7D-4E3A-A1C5-6D2E8F0A3B4C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\output
OutputBaseFilename=Setup_Smart_Shutdown_v{#MyAppVersion}
SetupIconFile=..\assets\smart_shutdown.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
WizardStyle=modern
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startupicon"; Description: "Start {#MyAppName} silently in system tray automatically with Windows"; GroupDescription: "Startup Options:"; Flags: unchecked

[Files]
Source: "..\dist\smart_shutdown.dist\*"; DestDir: "{app}"; Excludes: "_nuitka_temp.exe"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\Smart_Shutdown"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--tray"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#MyAppExeName}"; Flags: runhidden; RunOnceId: "KillSmartShutdown"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\*"
Type: files; Name: "{userstartup}\Smart_Shutdown.lnk"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  DataDir, SettingsFile, BackupFile, MigratedFile: String;
  Choice: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    DataDir := ExpandConstant('{localappdata}\Smart Shutdown');
    SettingsFile := DataDir + '\smart_shutdown_settings.json';
    BackupFile := DataDir + '\smart_shutdown_settings.json.bak';
    MigratedFile := DataDir + '\.v2_defaults_migrated';

    if FileExists(SettingsFile) and (not WizardSilent()) then
    begin
      Choice := MsgBox(
        'Existing Smart Shutdown settings configuration was found.' + #13#10 + #13#10 +
        'Do you want to reset your settings to the new v2.0.2 defaults?' + #13#10 + #13#10 +
        '- Click YES to reset to default settings.' + #13#10 +
        '- Click NO to keep your existing settings.',
        mbConfirmation, MB_YESNO
      );
      if Choice = IDYES then
      begin
        if FileExists(SettingsFile) then DeleteFile(SettingsFile);
        if FileExists(BackupFile) then DeleteFile(BackupFile);
        if FileExists(MigratedFile) then DeleteFile(MigratedFile);
      end
      else
      begin
        ForceDirectories(DataDir);
        SaveStringToFile(MigratedFile, 'v2.0.2-kept-existing', False);
      end;
    end;
  end;
end;
