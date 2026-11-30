function Find-CampusWayPython {
    param([string]$ProjectRoot)
    $candidates = @(
        (Join-Path $ProjectRoot '.venv/Scripts/python.exe'),
        (Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
    )
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        foreach ($version in @('-3.12', '-3')) {
            try {
                $resolved = & $pyLauncher.Source $version -c 'import sys; print(sys.executable)' 2>$null
                if ($LASTEXITCODE -eq 0 -and $resolved) { $candidates += [string]($resolved | Select-Object -Last 1) }
            } catch { }
        }
    }
    foreach ($name in @('python3.12', 'python', 'python3')) {
        $command = Get-Command $name -ErrorAction SilentlyContinue
        if ($command -and $command.Source -notlike '*WindowsApps*') { $candidates += $command.Source }
    }
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { continue }
        try {
            & $candidate -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>$null
            if ($LASTEXITCODE -eq 0) { return $candidate }
        } catch { }
    }
    throw 'Install Python 3.12 from https://www.python.org/downloads/windows/ and run again. Python 3.11+ is required.'
}
