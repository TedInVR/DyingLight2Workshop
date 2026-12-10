$ErrorActionPreference = 'Stop'
$name = 'Dying Light 2 Workshop'
if (Get-Process -Name $name -ErrorAction SilentlyContinue) { throw 'Quit Workshop before installing.' }
$destination = Join-Path $env:LOCALAPPDATA 'Programs'
New-Item -ItemType Directory -Force -Path $destination | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
foreach ($folder in @($name, "$name Development")) {
  $source = Join-Path $PSScriptRoot $folder
  if (-not (Test-Path $source)) { throw "Extract the whole ZIP first. Missing $folder" }
  $target = Join-Path $destination $folder
  if (Test-Path $target) { Move-Item $target "$target.previous-$stamp" }
  Copy-Item $source $target -Recurse
  Get-ChildItem $target -Recurse -File | Unblock-File
}
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) "$name.lnk"))
$link.TargetPath = Join-Path $destination "$name\$name.exe"
$link.WorkingDirectory = Join-Path $destination $name
$link.Save()
Start-Process $link.TargetPath
