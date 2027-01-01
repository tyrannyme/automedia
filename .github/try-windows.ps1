# The setup as a person runs it, without its window. Then the command answers, and it goes away again.
param([Parameter(Mandatory)] [string] $Release)
$ErrorActionPreference = 'Stop'
$setup = (Resolve-Path "$Release\Automedia-*-Setup.exe").Path
$run = Start-Process $setup '/S' -PassThru -Wait
if ($run.ExitCode) { throw "The setup ended with $($run.ExitCode)" }
$key = Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall | Get-ItemProperty | Where-Object DisplayName -like 'Automedia*'
$home_ = $key.InstallLocation; if (!$home_) { $home_ = Split-Path ($key.UninstallString -replace '^"([^"]+)".*', '$1') }
$program = (Get-ChildItem $home_ -Recurse -Filter automedia.exe | Where-Object Length -gt 1MB | Select-Object -First 1).FullName
if (!$program) { throw "automedia.exe isn't in $home_" }
$room = Join-Path $env:RUNNER_TEMP 'room'; New-Item -ItemType Directory -Force $room | Out-Null
& $program --version
& python (Join-Path $PSScriptRoot 'try.py') $program $room
if ($LASTEXITCODE) { exit 1 }
& $program stop --library "$room\library" --port 47999
Start-Process (($key.UninstallString -replace '^"([^"]+)".*', '$1')) '/S' -Wait
