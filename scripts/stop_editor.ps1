$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'find_python.ps1')
$pythonPath = Find-CampusWayPython -ProjectRoot $projectRoot
& $pythonPath (Join-Path $PSScriptRoot 'stop_backend.py')
if ($LASTEXITCODE -ne 0) { throw 'CampusWay could not stop. See the error above.' }
$legacyScript = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'serve_editor.mjs'))
Get-CimInstance Win32_Process -Filter "Name = 'node.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($legacyScript) } | ForEach-Object { Stop-Process -Id $_.ProcessId }
