# Installs, opens, updates and removes Hush for real. Meant for a throwaway machine such as GitHub's runners.
param([string]$Setup, [string]$Shots)
$ErrorActionPreference = "Stop"
$env:HUSH_HOME = Join-Path $env:TEMP "hush-try"
$app = "$env:LOCALAPPDATA\Programs\Hush"; $exe = "$app\Hush.exe"
$run = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
function Must($ok, $what) { if (-not $ok) { throw "FAILED: $what" }; Write-Host "ok   $what" }
function Running { @(Get-Process Hush -ErrorAction SilentlyContinue) }
function Shot($name) {
    Add-Type -AssemblyName System.Windows.Forms, System.Drawing
    $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $i = New-Object Drawing.Bitmap $b.Width, $b.Height
    [Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size); New-Item -Force -ItemType Directory $Shots | Out-Null; $i.Save("$Shots\$name.png")
}
# Start-Process -Wait would also wait for the Hush that an update opens again.
function Install($more) { $t = Get-Date; $p = Start-Process $Setup (@("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LOG=$env:TEMP\setup.log") + $more) -PassThru; $null = $p.Handle; Must ($p.WaitForExit(240000)) "setup ended"; Must ($p.ExitCode -eq 0) ("setup finished in {0:n0} s" -f ((Get-Date) - $t).TotalSeconds) }

$w = Start-Process $Setup -PassThru; Start-Sleep 5; Shot "wizard"; Get-Process Hush-Setup* | Stop-Process -Force; Start-Sleep 1
Install "/TASKS=desktop,startup"
Must (Test-Path $exe) "program files"
Must (Test-Path "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Hush.lnk") "Start menu shortcut"
Must (Test-Path "$([Environment]::GetFolderPath('Desktop'))\Hush.lnk") "desktop shortcut"
Must ((Get-ItemProperty $run).Hush -like "*Hush.exe*--quiet*") "starts with Windows"
$link = "HKCU:\Software\Classes\hush"
Must ((Get-ItemProperty "$link\shell\open\command")."(default)" -like "*Hush.exe*%1*") "hush:// links open Hush"
$entry = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*" | Where-Object DisplayName -eq "Hush"
Must ($entry.DisplayVersion -eq (Get-Item $exe).VersionInfo.ProductVersion) "listed in Installed apps as $($entry.DisplayVersion)"
$t = Get-Date; $p = Start-Process $exe -PassThru
while ($p.MainWindowHandle -eq [IntPtr]::Zero -and ((Get-Date) - $t).TotalSeconds -lt 60) { Start-Sleep -Milliseconds 200; $p.Refresh() }
Must ($p.MainWindowHandle -ne [IntPtr]::Zero) ("window after {0:n1} s" -f ((Get-Date) - $t).TotalSeconds)
Start-Sleep 6; Shot "app"; $p.Refresh(); Write-Host ("     memory {0:n0} MB" -f ($p.WorkingSet64 / 1MB))
$null = $p.CloseMainWindow(); Start-Sleep 3; $p.Refresh()
Must (-not $p.HasExited) "closing the window keeps Hush in the tray"
Start-Process "hush://meeting/none"; Start-Sleep 6
Must ((Running).Count -eq 1) "a link goes to the Hush that is open"
Install "/REOPEN=1"
Must ($p.HasExited) "update closed the old copy"
Start-Sleep 5; Must ((Running).Count -eq 1) "update opened Hush again"
$u = Start-Process "$app\unins000.exe" "/VERYSILENT", "/SUPPRESSMSGBOXES" -PassThru; Must ($u.WaitForExit(120000)) "uninstaller ended"; Start-Sleep 5
Must ((Running).Count -eq 0) "uninstall closed Hush"
Must (-not (Test-Path $exe)) "program removed"
Must (-not (Test-Path $link)) "links forgotten"
Must (-not (Get-ItemProperty $run).Hush) "no longer starts with Windows"
Must (Test-Path "$env:HUSH_HOME\library") "meetings are kept"
if (Test-Path "$env:HUSH_HOME\library\hush.log") { Write-Host "--- log"; Get-Content "$env:HUSH_HOME\library\hush.log" }
