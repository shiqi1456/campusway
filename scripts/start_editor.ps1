param([switch]$NoBrowser, [ValidateSet('app','editor')][string]$Page = 'app', [ValidateRange(1,65535)][int]$Port = 8765)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
# Migrate only this project's legacy Node static server, never an unrelated port owner.
try {
    $old = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/__ub_editor_health" -TimeoutSec 1
    if ($old.app -eq 'ub-route-workbench' -and $old.backend -ne 'FastAPI') {
        $legacyScript = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'serve_editor.mjs'))
        Get-CimInstance Win32_Process -Filter "Name = 'node.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($legacyScript) } | ForEach-Object { Stop-Process -Id $_.ProcessId }
    }
} catch {}
. (Join-Path $PSScriptRoot 'find_python.ps1')
$pythonPath = Find-CampusWayPython -ProjectRoot $projectRoot
Write-Host "CampusWay | start`nProject: $projectRoot`nPython: $pythonPath`n"
$launchArguments = @((Join-Path $PSScriptRoot 'start_backend.py'), '--page', $Page, '--port', $Port)
if ($NoBrowser) { $launchArguments += '--no-browser' }
& $pythonPath @launchArguments
if ($LASTEXITCODE -ne 0) { throw 'Python backend could not start. See the error above.' }
