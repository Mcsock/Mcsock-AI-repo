[CmdletBinding()]
param(
    [ValidateSet('Export', 'Apply')]
    [string]$Mode = 'Export',
    [switch]$DryRun,
    [switch]$IncludeTemplates,
    [string]$HomeDir = [System.Environment]::GetFolderPath('UserProfile')
)

$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$personalRoot = Join-Path $repoRoot 'personal-config'
if (-not $homeDir) {
    $homeDir = $env:USERPROFILE
}
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$localRules = '<!-- mcsock:local-rules -->'

function Write-Utf8File {
    param(
        [string]$Path,
        [string]$Content
    )
    if ($DryRun) {
        Write-Host "[DRY-RUN] Write $Path" -ForegroundColor Gray
        return
    }
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    [System.IO.File]::WriteAllText($Path, $Content, $utf8NoBom)
    Write-Host "[OK] Wrote $Path" -ForegroundColor Green
}

function Copy-FileSafe {
    param(
        [string]$Source,
        [string]$Destination
    )
    if (-not (Test-Path -LiteralPath $Source)) {
        Write-Warning "Missing source file: $Source"
        return
    }
    if ($DryRun) {
        Write-Host "[DRY-RUN] Copy $Source -> $Destination" -ForegroundColor Gray
        return
    }
    $dir = Split-Path -Parent $Destination
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    Copy-Item -LiteralPath $Source -Destination $Destination -Force
    Write-Host "[OK] Copied $Destination" -ForegroundColor Green
}

function Get-RepoLabel {
    param([string]$UserHome)
    $repo = $repoRoot.Replace('\', '/')
    $base = $UserHome.Replace('\', '/').TrimEnd('/') + '/'
    if ($repo.StartsWith($base, [System.StringComparison]::OrdinalIgnoreCase)) {
        return '~/' + $repo.Substring($base.Length)
    }
    return $repo
}

function Copy-Rule {
    param(
        [string]$Source,
        [string]$Destination,
        [switch]$Reverse
    )
    if (-not (Test-Path -LiteralPath $Source)) {
        Write-Warning "Missing source file: $Source"
        return
    }
    $text = [System.IO.File]::ReadAllText($Source, $utf8NoBom)
    $label = Get-RepoLabel -UserHome $homeDir
    if ($Reverse) {
        $cut = $text.IndexOf($localRules, [System.StringComparison]::Ordinal)
        if ($cut -ge 0) {
            $text = $text.Substring(0, $cut).TrimEnd() + "`n"
        }
        $text = $text.Replace($label, '<MCSOCK_REPO>')
    }
    else {
        $text = $text.Replace('<MCSOCK_REPO>', $label)
        if (Test-Path -LiteralPath $Destination) {
            $installed = [System.IO.File]::ReadAllText($Destination, $utf8NoBom)
            $cut = $installed.IndexOf($localRules, [System.StringComparison]::Ordinal)
            if ($cut -ge 0) {
                $text = $text.TrimEnd() + "`n`n" + $installed.Substring($cut)
            }
        }
    }
    Write-Utf8File -Path $Destination -Content $text
}

function Sanitize-PathString {
    param(
        [string]$Text,
        [string]$UserHome
    )
    if ([string]::IsNullOrEmpty($Text)) {
        return $Text
    }
    $Text = [regex]::Replace($Text, [regex]::Escape($repoRoot), '<MCSOCK_REPO>', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    $homeSlash = $UserHome.Replace('\', '/')
    $out = [regex]::Replace($Text, [regex]::Escape($UserHome), '<USERPROFILE>', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    $out = [regex]::Replace($out, [regex]::Escape($homeSlash), '<USERPROFILE>', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    return $out
}

$redacted = '<REDACTED>'
$secretName = '(?:token|secret|passw(?:or)?d|pwd|(?<!hot)key|auth\w*|bearer|cookie|credentials?|(?<![a-z])pat)'
$secretFlag = "--?[\w-]*$secretName"
$valueTable = '^(?:env|headers|http_headers)$'
$quoted = '(?:"""[^\n]*?"""|''''''[^\n]*?''''''|"(?:\\.|[^"\\])*"|''[^'']*'')'

function Hide-Secret {
    param([string]$Text)
    $Text = $Text -replace '(://)[^\s/@"'']+@', "`$1$redacted@"
    $Text = $Text -replace '(https?://[^\s?"'']*\?)[^\s"'']+', "`$1$redacted"
    $Text = $Text -replace ('(?i)(' + $secretFlag + '=)[^\s"'',]+'), "`$1$redacted"
    $Text = $Text -replace ('(?i)([\w-]*' + $secretName + '\s*:\s+)[^"''\n]+'), "`$1$redacted"
    $Text = $Text -replace '(?i)(\bbearer\s+)[^\s"'',<]+', "`$1$redacted"
    return $Text -replace '\b(?:sk-|ctx7sk-|gh[opsu]_|github_pat_|xox[a-z]-|glpat-|hf_|npm_|pypi-|AKIA|AIza|eyJ)[\w.-]{8,}', $redacted
}

function Test-PublicValue {
    param(
        [string]$Name,
        [string]$Value
    )
    return ($Name -eq 'REA_ANALYSIS_PROVIDER') -or ($Name -notmatch "(?i)$secretName$" -and $Value -match '^(?:<USERPROFILE>|<MCSOCK_REPO>|[A-Za-z]:[\\/])')
}

function Hide-TomlSecret {
    param(
        [string]$Line,
        [bool]$Values
    )
    $pair = '(?<name>[\w.-]+|"[^"]*"|''[^'']*'')(?<equals>\s*=\s*)(?<value>' + $quoted + ')'
    $Line = [regex]::Replace($Line, $pair, {
        param($match)
        $name = $match.Groups['name'].Value.Trim('"''')
        $value = $match.Groups['value'].Value.Trim('"''')
        $hidden = if ($Values) { -not (Test-PublicValue -Name $name -Value $value) } else { $name -match "(?i)$secretName$" }
        if ($hidden) { return $match.Groups['name'].Value + $match.Groups['equals'].Value + '"' + $redacted + '"' }
        return $match.Value
    })
    $Line = $Line -replace ('(?i)(["'']' + $secretFlag + '["'']\s*,\s*)' + $quoted), ('$1"' + $redacted + '"')
    return Hide-Secret -Text $Line
}

function Sanitize-JsonValue {
    param(
        [string]$Name,
        $Value,
        [string]$UserHome,
        [bool]$Values
    )
    if ($Name -match "(?i)$secretName$") {
        return $redacted
    }
    $clean = Sanitize-JsonNode -Node $Value -UserHome $UserHome -Values ($Name -match $valueTable)
    if ($Values -and $clean -is [string] -and -not (Test-PublicValue -Name $Name -Value $clean)) {
        return $redacted
    }
    return ,$clean
}

function Sanitize-JsonNode {
    param(
        $Node,
        [string]$UserHome,
        [bool]$Values = $false
    )
    if ($null -eq $Node) {
        return $null
    }
    if ($Node -is [string]) {
        return Hide-Secret -Text (Sanitize-PathString -Text $Node -UserHome $UserHome)
    }
    if ($Node -is [System.Collections.IDictionary]) {
        $res = [ordered]@{}
        foreach ($k in $Node.Keys) {
            $res[$k] = Sanitize-JsonValue -Name $k -Value $Node[$k] -UserHome $UserHome -Values $Values
        }
        return $res
    }
    if ($Node -is [pscustomobject]) {
        $res = [ordered]@{}
        foreach ($prop in $Node.PSObject.Properties) {
            $res[$prop.Name] = Sanitize-JsonValue -Name $prop.Name -Value $prop.Value -UserHome $UserHome -Values $Values
        }
        return $res
    }
    if (($Node -is [System.Collections.IEnumerable]) -and -not ($Node -is [string])) {
        $list = New-Object System.Collections.ArrayList
        $last = ''
        foreach ($item in $Node) {
            $clean = if ($last -is [string] -and $last -match "(?i)^$secretFlag$") { $redacted } else { Sanitize-JsonNode -Node $item -UserHome $UserHome }
            [void]$list.Add($clean)
            $last = $item
        }
        return ,$list
    }
    return $Node
}

function ConvertTo-PrettyJson {
    param(
        $Value,
        [int]$Indent = 0
    )
    $pad = ' ' * ($Indent * 2)
    $childPad = ' ' * (($Indent + 1) * 2)
    if ($null -eq $Value) {
        return 'null'
    }
    if ($Value -is [bool]) {
        if ($Value) { return 'true' } else { return 'false' }
    }
    if ($Value -is [byte] -or $Value -is [int16] -or $Value -is [int32] -or $Value -is [int64] -or $Value -is [decimal] -or $Value -is [double] -or $Value -is [single]) {
        return ([System.Convert]::ToString($Value, [System.Globalization.CultureInfo]::InvariantCulture))
    }
    if ($Value -is [string]) {
        $esc = $Value.Replace('\', '\\').Replace('"', '\"').Replace("`r", '\r').Replace("`n", '\n').Replace("`t", '\t')
        return "`"$esc`""
    }
    if ($Value -is [System.Collections.IDictionary]) {
        if ($Value.Count -eq 0) {
            return '{}'
        }
        $items = New-Object System.Collections.Generic.List[string]
        foreach ($k in $Value.Keys) {
            $keyJson = ConvertTo-PrettyJson -Value ([string]$k) -Indent 0
            $valJson = ConvertTo-PrettyJson -Value $Value[$k] -Indent ($Indent + 1)
            $items.Add("$childPad${keyJson}: $valJson")
        }
        return "{`n" + ($items -join ",`n") + "`n$pad}"
    }
    if ($Value -is [System.Collections.IEnumerable]) {
        $arr = New-Object System.Collections.Generic.List[string]
        foreach ($item in $Value) {
            $arr.Add("$childPad" + (ConvertTo-PrettyJson -Value $item -Indent ($Indent + 1)))
        }
        if ($arr.Count -eq 0) {
            return '[]'
        }
        return "[`n" + ($arr -join ",`n") + "`n$pad]"
    }
    return (ConvertTo-PrettyJson -Value ([string]$Value) -Indent 0)
}

function Export-SanitizedCodexConfig {
    param(
        [string]$SourcePath,
        [string]$DestPath,
        [string]$UserHome
    )
    if (-not (Test-Path -LiteralPath $SourcePath)) {
        Write-Warning "Codex config not found at $SourcePath"
        return
    }
    $allowedTopKeys = @(
        'model',
        'model_auto_compact_token_limit',
        'model_reasoning_effort',
        'service_tier',
        'web_search',
        'sandbox_mode',
        'model_reasoning_summary'
    )
    $allowedSections = @(
        'desktop',
        'marketplaces.ponytail',
        'plugins."ponytail@ponytail"',
        'mcp_servers.context7',
        'mcp_servers.rea',
        'mcp_servers.rea.env',
        'mcp_servers.chrome-devtools',
        'mcp_servers.agent-desktop',
        'mcp_servers.fast-anything',
        'windows',
        'sandbox_workspace_write',
        'features',
        'memories'
    )
    $excludedDesktopKeys = @('keepRemoteControlAwakeWhilePluggedIn')

    $lines = [System.IO.File]::ReadAllLines($SourcePath)
    $outLines = New-Object System.Collections.Generic.List[string]
    $currentSection = ''
    $includeSection = $false

    foreach ($line in $lines) {
        $trimmed = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed)) {
            if ($includeSection -and $outLines.Count -gt 0 -and $outLines[$outLines.Count - 1] -ne '') {
                $outLines.Add('')
            }
            continue
        }
        if ($trimmed -match '^\[(.+)\]$') {
            $currentSection = $Matches[1].Trim()
            $includeSection = $allowedSections -contains $currentSection
            if ($includeSection) {
                if ($outLines.Count -gt 0 -and $outLines[$outLines.Count - 1] -ne '') {
                    $outLines.Add('')
                }
                $outLines.Add("[$currentSection]")
            }
            continue
        }
        if ([string]::IsNullOrEmpty($currentSection)) {
            if ($trimmed -match '^([A-Za-z0-9_.-]+)\s*=') {
                $keyName = $Matches[1]
                if ($allowedTopKeys -contains $keyName) {
                    $san = Sanitize-PathString -Text $line -UserHome $UserHome
                    $outLines.Add($san)
                }
            }
            continue
        }
        if (-not $includeSection) {
            continue
        }
        if ($trimmed -match '^([A-Za-z0-9_.-]+)\s*=') {
            $secKey = $Matches[1]
            if ($currentSection -eq 'desktop' -and ($excludedDesktopKeys -contains $secKey)) {
                continue
            }
            $san = Sanitize-PathString -Text $line -UserHome $UserHome
            $holdsValues = ($currentSection -split '\.')[-1] -match $valueTable -or ($secKey -split '\.')[0] -match $valueTable
            $outLines.Add((Hide-TomlSecret -Line $san -Values $holdsValues))
        }
    }

    $content = ($outLines -join "`n").TrimEnd() + "`n"
    Write-Utf8File -Path $DestPath -Content $content
}

function Export-SanitizedAntigravityConfigs {
    param(
        [string]$McpSourcePath,
        [string]$McpDestPath,
        [string]$ConfigSourcePath,
        [string]$ConfigDestPath,
        [string]$UserHome
    )
    if (Test-Path -LiteralPath $McpSourcePath) {
        $mcpRaw = Get-Content -LiteralPath $McpSourcePath -Raw | ConvertFrom-Json
        $mcpSanitized = Sanitize-JsonNode -Node $mcpRaw -UserHome $UserHome
        $mcpJson = (ConvertTo-PrettyJson -Value $mcpSanitized) + "`n"
        Write-Utf8File -Path $McpDestPath -Content $mcpJson
    }
    else {
        Write-Warning "Antigravity MCP config not found at $McpSourcePath"
    }

    if (Test-Path -LiteralPath $ConfigSourcePath) {
        $cfgRaw = Get-Content -LiteralPath $ConfigSourcePath -Raw | ConvertFrom-Json
        $pluginsOut = [ordered]@{}
        if ($null -ne $cfgRaw.plugins) {
            foreach ($prop in ($cfgRaw.plugins.PSObject.Properties | Sort-Object Name)) {
                $val = $prop.Value
                if ($null -ne $val.installedFrom) {
                    $pluginsOut[$prop.Name] = [ordered]@{
                        id          = $val.installedFrom.id
                        marketplace = $val.installedFrom.marketplace
                        version     = $val.installedFrom.version
                    }
                }
            }
        }

        $portableSettingKeys = @(
            'autoExecutionPolicy',
            'enableTerminalSandbox',
            'nonWorkspaceFileAccessPolicy',
            'orchestratorModel',
            'orchestratorExecutorModel',
            'permissionPreset'
        )
        $settingsOut = [ordered]@{}
        if ($null -ne $cfgRaw.userSettings) {
            foreach ($k in $portableSettingKeys) {
                $p = $cfgRaw.userSettings.PSObject.Properties[$k]
                if ($null -ne $p) {
                    $settingsOut[$k] = Sanitize-JsonNode -Node $p.Value -UserHome $UserHome
                }
            }
        }

        $bundle = [ordered]@{
            plugins      = $pluginsOut
            userSettings = $settingsOut
        }
        $cfgJson = (ConvertTo-PrettyJson -Value $bundle) + "`n"
        Write-Utf8File -Path $ConfigDestPath -Content $cfgJson
    }
    else {
        Write-Warning "Antigravity config.json not found at $ConfigSourcePath"
    }
}

$geminiRulesDir = Join-Path $homeDir '.gemini\config\rules'
$geminiMcpFile = Join-Path $homeDir '.gemini\config\mcp_config.json'
$geminiCfgFile = Join-Path $homeDir '.gemini\config\config.json'
$codexAgentsFile = Join-Path $homeDir '.codex\AGENTS.md'
$codexCfgFile = Join-Path $homeDir '.codex\config.toml'
$claudeFile = Join-Path $homeDir '.claude\CLAUDE.md'

$repoAgyRulesDir = Join-Path $personalRoot 'antigravity\rules'
$repoAgyMcpFile = Join-Path $personalRoot 'antigravity\mcp_config.template.json'
$repoAgyCfgFile = Join-Path $personalRoot 'antigravity\plugins-and-settings.template.json'
$repoCodexAgentsFile = Join-Path $personalRoot 'codex\AGENTS.md'
$repoCodexCfgFile = Join-Path $personalRoot 'codex\config.template.toml'
$repoClaudeFile = Join-Path $personalRoot 'claude\CLAUDE.md'

if ($Mode -eq 'Export') {
    if (Test-Path -LiteralPath $geminiRulesDir) {
        Get-ChildItem -LiteralPath $geminiRulesDir -Filter '*.md' -File | ForEach-Object {
            Copy-Rule -Source $_.FullName -Destination (Join-Path $repoAgyRulesDir $_.Name) -Reverse
        }
    }
    Copy-Rule -Source $codexAgentsFile -Destination $repoCodexAgentsFile -Reverse
    Copy-Rule -Source $claudeFile -Destination $repoClaudeFile -Reverse
    Export-SanitizedCodexConfig -SourcePath $codexCfgFile -DestPath $repoCodexCfgFile -UserHome $homeDir
    Export-SanitizedAntigravityConfigs `
        -McpSourcePath $geminiMcpFile `
        -McpDestPath $repoAgyMcpFile `
        -ConfigSourcePath $geminiCfgFile `
        -ConfigDestPath $repoAgyCfgFile `
        -UserHome $homeDir
}
else {
    if (Test-Path -LiteralPath $repoAgyRulesDir) {
        Get-ChildItem -LiteralPath $repoAgyRulesDir -Filter '*.md' -File | ForEach-Object {
            Copy-Rule -Source $_.FullName -Destination (Join-Path $geminiRulesDir $_.Name)
        }
    }
    Copy-Rule -Source $repoCodexAgentsFile -Destination $codexAgentsFile
    Copy-Rule -Source $repoClaudeFile -Destination $claudeFile

    if ($IncludeTemplates) {
        if (Test-Path -LiteralPath $repoAgyMcpFile) {
            $rawJson = [System.IO.File]::ReadAllText($repoAgyMcpFile, $utf8NoBom)
            $expandedJson = $rawJson.Replace('<MCSOCK_REPO>', $repoRoot.Replace('\', '\\')).Replace('<USERPROFILE>', $homeDir.Replace('\', '\\'))
            $targetMcp = if (Test-Path -LiteralPath $geminiMcpFile) { "$geminiMcpFile.from-repo" } else { $geminiMcpFile }
            Write-Utf8File -Path $targetMcp -Content $expandedJson
        }
        if (Test-Path -LiteralPath $repoCodexCfgFile) {
            $rawToml = [System.IO.File]::ReadAllText($repoCodexCfgFile, $utf8NoBom)
            $expandedToml = $rawToml.Replace('<MCSOCK_REPO>', $repoRoot).Replace('<USERPROFILE>/', $homeDir.Replace('\', '/') + '/').Replace('<USERPROFILE>', $homeDir)
            $targetToml = if (Test-Path -LiteralPath $codexCfgFile) { "$codexCfgFile.from-repo" } else { $codexCfgFile }
            Write-Utf8File -Path $targetToml -Content $expandedToml
        }
    }
}
