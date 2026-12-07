[Setup]
AppId={{A4C7485B-31B6-40F4-8EDF-C78473D9B08D}
AppName=Video2Pictures
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Video2Pictures
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Video2Pictures.exe
OutputBaseFilename=Video2Pictures-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
#ifdef ChineseMessages
Name: "zhcn"; MessagesFile: "{#ChineseMessages}"
#else
Name: "en"; MessagesFile: "compiler:Default.isl"
#endif

[Files]
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Video2Pictures"; Filename: "{app}\Video2Pictures.exe"; WorkingDir: "{app}"
