param([string]$Root = (Split-Path -Parent $PSScriptRoot))

$ErrorActionPreference = 'Stop'

$source = Split-Path -Parent $PSScriptRoot
$repo = $Root
$linksScript = Join-Path $source '_tools\links.py'
if (-not (Test-Path -LiteralPath $linksScript)) {
    throw "Missing links checker at $linksScript"
}

$skipDirs = @('--skip', 'graphify-out')
$unlisted = @()
foreach ($shelf in @('skills', 'design', 'mcp-servers', 'tools')) {
    $shelfPath = Join-Path $repo $shelf
    if (Test-Path -LiteralPath $shelfPath) {
        $table = Join-Path $shelfPath 'CONTEXT.md'
        $rows = if (Test-Path -LiteralPath $table) { @(Get-Content -LiteralPath $table -Encoding UTF8 | Where-Object { $_ -like '|*' } | ForEach-Object { $_.Split('|')[1].Trim(' ', '`') }) } else { @() }
        foreach ($dir in (Get-ChildItem -LiteralPath $shelfPath -Directory)) {
            if ($dir.Name -notlike '.*') {
                $skipDirs += @('--skip', $dir.Name)
                if ($rows -notcontains $dir.Name) {
                    $unlisted += "$shelf/$($dir.Name): no row in $shelf/CONTEXT.md"
                }
            }
        }
    }
}

if ($unlisted) {
    $unlisted
    exit 1
}

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
$pythonExe = if ($pythonCmd) { $pythonCmd.Source } else { 'C:\Python314\python.exe' }
if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Python executable not found."
}

& $pythonExe -I $linksScript $repo @skipDirs
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$docs = @(git -C $repo ls-files -co --exclude-standard -- '*.md' | Where-Object {
    $_ -notmatch '^"?(skills|design|mcp-servers|tools)/[^/]+/|^anti-claudex/gemini-plugin-cc/|^\.claude/|^\.specify/templates/' -and
    (Test-Path -LiteralPath (Join-Path $repo $_))
} | Sort-Object -Unique)
if ($docs.Count -eq 0) {
    throw 'Git lists no documents to check.'
}
$steFindings = & $pythonExe -I (Join-Path $source 'skills\asd-ste100\scripts\ste-lint.py') --disable passive-voice,present-perfect,synonym-rotation @($docs | ForEach-Object { Join-Path $repo $_ })
if ($LASTEXITCODE -ne 0) {
    $steFindings
    exit 1
}

function Get-EstimatedTokens {
    param([string]$RelPath)
    $full = Join-Path $repo $RelPath
    if (-not (Test-Path -LiteralPath $full)) {
        throw "Missing ICM file: $RelPath"
    }
    return [int][math]::Round(((Get-Item -LiteralPath $full).Length / 4.0))
}

$agentsPath = Join-Path $repo 'AGENTS.md'
$agentsLines = (Get-Content -LiteralPath $agentsPath).Count
$agentsTokens = Get-EstimatedTokens -RelPath 'AGENTS.md'
if ($agentsLines -gt 60) {
    throw "AGENTS.md exceeds 60-line cap ($agentsLines lines)"
}
if ($agentsTokens -gt 650) {
    throw "AGENTS.md exceeds 650-token cap ($agentsTokens tokens)"
}

$requiredContracts = @(
    'CONTEXT.md',
    'skills\CONTEXT.md',
    'design\CONTEXT.md',
    'mcp-servers\CONTEXT.md',
    'tools\CONTEXT.md',
    'personal-config\CONTEXT.md',
    '_shared\CONTEXT.md',
    '_tools\CONTEXT.md',
    'scripts\CONTEXT.md',
    'specs\CONTEXT.md'
)
foreach ($rel in $requiredContracts) {
    $full = Join-Path $repo $rel
    if (-not (Test-Path -LiteralPath $full)) {
        throw "Missing contract: $rel"
    }
    $raw = Get-Content -LiteralPath $full -Raw -Encoding UTF8
    $trimmed = $raw.TrimStart([char]0xFEFF)
    if (-not $trimmed.StartsWith('---')) {
        throw "$rel is missing YAML frontmatter"
    }
    if ($raw -notmatch '(?m)^## Inputs\b') {
        throw "$rel is missing '## Inputs' section"
    }
    if ($raw -notmatch '(?m)^## Check\b') {
        throw "$rel is missing '## Check' section"
    }
}

$designTrackFiles = @(
    'AGENTS.md',
    'CONTEXT.md',
    'personal-config\CONTEXT.md',
    'design\CONTEXT.md',
    '_shared\design-guide.md'
)
$backendTrackFiles = @(
    'AGENTS.md',
    'CONTEXT.md',
    'personal-config\CONTEXT.md',
    'skills\CONTEXT.md',
    '_shared\backend-guide.md'
)

$designTokens = ($designTrackFiles | ForEach-Object { Get-EstimatedTokens -RelPath $_ } | Measure-Object -Sum).Sum
$backendTokens = ($backendTrackFiles | ForEach-Object { Get-EstimatedTokens -RelPath $_ } | Measure-Object -Sum).Sum
if ($designTokens -ge 4500) {
    throw "Design Track cold-start exceeds 4500-token budget ($designTokens tokens)"
}
if ($backendTokens -ge 4500) {
    throw "Backend Track cold-start exceeds 4500-token budget ($backendTokens tokens)"
}

Write-Output "[PASS] AGENTS.md: $agentsLines lines, $agentsTokens est. tokens"
Write-Output "[PASS] Contracts validated: $($requiredContracts.Count)/$($requiredContracts.Count) (frontmatter + Inputs + Check)"
Write-Output "[PASS] ASD-STE100: $($docs.Count) documents, 0 hard violations"
Write-Output "[PASS] Cold-start Design Track: $designTokens est. tokens (< 4500)"
Write-Output "[PASS] Cold-start Backend Track: $backendTokens est. tokens (< 4500)"
exit 0
