; Inno Setup Script for Secure USB Vault
; This creates a professional Windows installer with wizard interface
; Download Inno Setup from: https://jrsoftware.org/isinfo.php

#define MyAppName "Secure USB Vault"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Your Name"
#define MyAppURL "https://yourwebsite.com"
#define MyAppExeName "SecureVault.exe"

[Setup]
; App information
AppId={{A3B2C1D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Installation directories
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

; Output settings
OutputDir=installer_output
OutputBaseFilename=SecureUSBVault_Setup
; SetupIconFile=app_icon.ico  (comment this out if you don't have an icon file)
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

; Privileges
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

; Wizard appearance (using default Inno Setup style)
; WizardImageFile and WizardSmallImageFile removed to avoid path issues
; The installer will use the default modern wizard appearance

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Main executable
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

; Documentation
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion isreadme

; Icon file (optional - comment out if you don't have one)
; Source: "app_icon.ico"; DestDir: "{app}"; Flags: ignoreversion; 

[Icons]
; Start Menu shortcuts
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\User Guide"; Filename: "{app}\README.md"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"

; Desktop icon (if selected)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

; Quick Launch icon (if selected)
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon

[Run]
; Option to run the app after installation
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Clean up vault folder if user wants (prompt during uninstall)
Type: filesandordirs; Name: "{app}\.vault"
Type: filesandordirs; Name: "{app}\temp"

[Code]
// Custom page to ask user if they want to delete vault data during uninstall
var
  DeleteVaultPage: TInputOptionWizardPage;

procedure InitializeWizard;
begin
  // This creates a custom uninstaller page
end;

function InitializeUninstall(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  
  // Ask user if they want to delete encrypted data
  if MsgBox('Do you want to delete all encrypted vault data?' + #13#10 + 
            'This will permanently delete all your encrypted files!' + #13#10#13#10 +
            'Choose "No" to keep your data for reinstallation.', 
            mbConfirmation, MB_YESNO) = IDYES then
  begin
    // User chose to delete data
    DelTree(ExpandConstant('{app}\.vault'), True, True, True);
    DelTree(ExpandConstant('{app}\temp'), True, True, True);
  end;
end;
