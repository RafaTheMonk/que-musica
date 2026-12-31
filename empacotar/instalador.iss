; iscc /DVersao=1.0.0 empacotar\instalador.iss
#ifndef Versao
  #define Versao "0.0.0"
#endif

[Setup]
AppId={{B7C0E5D4-52A6-4C1E-9D0B-6A1F3E7C8D25}
AppName=Que Música
AppVersion={#Versao}
AppVerName=Que Música {#Versao}
AppPublisherURL=https://github.com/RafaTheMonk/que-musica
DefaultDirName={localappdata}\Programs\QueMusica
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\saida
OutputBaseFilename=QueMusica-{#Versao}-windows-instalador
SetupIconFile=..\icone\que-musica.ico
UninstallDisplayIcon={app}\QueMusicaJanela.exe
UninstallDisplayName=Que Música
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=force

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\ferramentas"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\ferramentas"

[Files]
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"
Source: "..\LICENCAS.txt"; DestDir: "{app}"
Source: "..\dist\QueMusica\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Que Música"; Filename: "{app}\QueMusicaJanela.exe"
Name: "{autodesktop}\Que Música"; Filename: "{app}\QueMusicaJanela.exe"

[Run]
Filename: "{app}\QueMusicaJanela.exe"; Description: "Abrir agora"; Flags: nowait postinstall skipifsilent
