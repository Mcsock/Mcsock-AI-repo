$ErrorActionPreference = 'Stop'

$repo = Split-Path -Parent $PSScriptRoot
$linksScript = Join-Path $repo '_tools\links.py'
if (-not (Test-Path -LiteralPath $linksScript)) {
    throw "Missing links checker at $linksScript"
}

$skipDirs = @()
foreach ($shelf in @('skills', 'design', 'mcp-servers', 'tools')) {
    $shelfPath = Join-Path $repo $shelf
    if (Test-Path -LiteralPath $shelfPath) {
        foreach ($dir in (Get-ChildItem -LiteralPath $shelfPath -Directory)) {
            if ($dir.Name -notlike '.*') {
                $skipDirs += @('--skip', $dir.Name)
            }
        }
    }
}

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
$pythonExe = if ($pythonCmd) { $pythonCmd.Source } else { 'C:\Python314\python.exe' }
if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Python executable not found."
}

& $pythonExe -I $linksScript $repo @skipDirs
exit $LASTEXITCODE
