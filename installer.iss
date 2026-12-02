; Script do Inno Setup para criar o instalador do Gerador de Agendas
; Gera um único Setup.exe que instala em %LOCALAPPDATA%\GeradorDeAgendas

#define MyAppName "Gerador de Agendas"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Sua Empresa"
#define MyAppExeName "gui.exe"

[Setup]
AppId={{B8E7D1A4-4F39-4A69-8C91-0C7D2B6F0F1A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\GeradorDeAgendas
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=GeradorDeAgendas-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
; Não exige admin
PrivilegesRequired=lowest

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Ícones adicionais:"; Flags: checkedonce

[Files]
Source: "dist\gui.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\config\*"; DestDir: "{app}\config"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\templates\*"; DestDir: "{app}\templates"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\output\*"; DestDir: "{app}\output"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Executar o Gerador de Agendas agora"; Flags: nowait postinstall skipifsilent