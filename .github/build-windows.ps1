# Finishes the two Windows programs: build-windows.ps1 CODE.tar.gz OUT. Blood writes them on Linux as LLVM code for Windows.
# This needs Clang and Microsoft's C++ build tools.
param([Parameter(Mandatory)] [string] $Code, [Parameter(Mandatory)] [string] $Out)
$ErrorActionPreference = 'Stop'
$work = New-Item -ItemType Directory -Force (Join-Path $PWD 'build\windows')
& tar.exe xzf (Resolve-Path $Code) -C $work.FullName
if ($LASTEXITCODE) { exit 1 }
foreach ($name in 'automedia', 'automedia-window') {
  Push-Location (Join-Path $work "win-$name")
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File finish.ps1
  $failed = $LASTEXITCODE
  Pop-Location
  if ($failed) { Write-Output "$name could not be built"; exit 1 }
  Copy-Item (Join-Path $work "win-$name\blood0.exe") (Join-Path $Out "$name.exe")
}
Copy-Item 'out\codecs\windows\ffmpeg.exe' $Out
Copy-Item -Recurse -Force 'out\codecs\windows\notices' $Out
