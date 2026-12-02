; Glass Convert — Inno Setup 6 орнатқыш сценарийі
; Жинау: build_installer.bat  (немесе: ISCC /DMyAppVersion=1.1.0 installer.iss)

#define MyAppName "Glass Convert"
#define MyAppExe "GlassConvert.exe"
#ifndef MyAppVersion
  #define MyAppVersion "1.1.1"
#endif

[Setup]
AppId={{8E3B6C2A-5F1D-4C7B-9A2E-6D4F1B3C9E70}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=Glass Convert
VersionInfoVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName={#MyAppName}
OutputDir=Output
OutputBaseFilename=GlassConvert-Setup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
; іске қосылып тұрған бағдарламаны анықтау және жабу (жаңарту кезінде)
AppMutex=GlassConvertMutex
CloseApplications=force
RestartApplications=no
ShowLanguageDialog=auto

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
ru.AutoStart=Запускать вместе с Windows
en.AutoStart=Start with Windows
ru.Extra=Дополнительно:
en.Extra=Additional:

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:AutoStart}"; GroupDescription: "{cm:Extra}"

[Files]
Source: "dist\GlassConvert\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; жаңартуда ескі кітапханалар қалмауы үшін
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "GlassConvert"; ValueData: """{app}\{#MyAppExe}"" --minimized"; Tasks: autostart

[Run]
; қалыпты орнату: соңында «Іске қосу» белгісі
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent runasoriginaluser
; тыныш жаңарту: орнатқан соң бағдарламаны өзі қайта ашады (әкімші құқығынсыз)
Filename: "{app}\{#MyAppExe}"; Flags: nowait runasoriginaluser; Check: WizardSilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#MyAppExe} /F"; Flags: runhidden; RunOnceId: "KillApp"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'GlassConvert');
end;
