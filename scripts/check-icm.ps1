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

function Start-Program {
    param([string]$Path, [string[]]$Words)
    $start = New-Object Diagnostics.ProcessStartInfo $Path, (($Words | ForEach-Object { '"' + ($_ -replace '(\\+)$', '$1$1') + '"' }) -join ' ')
    $start.UseShellExecute = $false
    $start.RedirectStandardOutput = $true
    $start.StandardOutputEncoding = New-Object Text.UTF8Encoding $false
    $process = [Diagnostics.Process]::Start($start)
    return @{ Process = $process; Text = $process.StandardOutput.ReadToEndAsync() }
}

function Receive-Program {
    param($Program)
    $lines = $Program.Text.Result.TrimEnd("`r", "`n") -split '\r?\n'
    $Program.Process.WaitForExit()
    return $lines
}

$python = @('-I', '-X', 'utf8')
$vendored = @('skills', 'design', 'mcp-servers', 'tools') | ForEach-Object { ":(exclude,glob)$_/*/**" }
$links = Start-Program $pythonExe ($python + (Join-Path $source 'scripts\icm_links.py') + $repo + $skipDirs)
$tracked = Start-Program 'git' (@('-c', 'core.quotePath=false', '-C', $repo, 'ls-files', '--', '*.md') + $vendored)
$status = Start-Program 'git' @('-c', 'core.quotePath=false', '-C', $repo, 'status', '--porcelain=v2', '-uall', '--no-renames')

$known = @(Receive-Program $tracked | Where-Object { $_ })
$new = @(Receive-Program $status | Where-Object { $_ -clike '[?] *.md' } | ForEach-Object { $_.Substring(2) })
$linksLines = Receive-Program $links
$linksLines
if ($links.Process.ExitCode -ne 0) {
    exit $links.Process.ExitCode
}

$docs = @($known + $new | Where-Object {
    $_ -notmatch '^"?(skills|design|mcp-servers|tools)/[^/]+/|^anti-claudex/gemini-plugin-cc/|^\.claude/|^\.specify/templates/' -and
    (Test-Path -LiteralPath (Join-Path $repo $_))
} | Sort-Object -Unique)
if ($docs.Count -eq 0) {
    throw 'Git lists no documents to check.'
}
$paths = @($docs | ForEach-Object { Join-Path $repo $_ })
$steWords = $python + (Join-Path $source 'skills\asd-ste100\scripts\ste-lint.py') + '--disable' + 'passive-voice,present-perfect,synonym-rotation'
$parts = [math]::Min(4, $paths.Count)
$steRuns = @(for ($part = 0; $part -lt $parts; $part++) {
    Start-Program $pythonExe ($steWords + @(for ($number = $part; $number -lt $paths.Count; $number += $parts) { $paths[$number] }))
})
$structureRun = Start-Program $pythonExe ($python + (Join-Path $source 'scripts\icm_structure.py') + $repo + $paths)
$steLines = @($steRuns | ForEach-Object { Receive-Program $_ })
$structure = Receive-Program $structureRun
if ($steRuns | Where-Object { $_.Process.ExitCode -ne 0 }) {
    Receive-Program (Start-Program $pythonExe ($steWords + $paths))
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

if ($structureRun.Process.ExitCode -ne 0) {
    $structure
    exit 1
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
Write-Output $structure
Write-Output "[PASS] ASD-STE100: $($docs.Count) documents, 0 hard violations"
Write-Output "[PASS] Cold-start Design Track: $designTokens est. tokens (< 4500)"
Write-Output "[PASS] Cold-start Backend Track: $backendTokens est. tokens (< 4500)"
exit 0
