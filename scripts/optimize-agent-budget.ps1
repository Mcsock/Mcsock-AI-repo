[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$SkipAntigravity,
    [switch]$SkipCodex,
    [switch]$SkipAgentsRoot,
    [string]$HomeDir = ''
)

$ErrorActionPreference = 'Stop'

$homePath = if ([string]::IsNullOrWhiteSpace($HomeDir)) {
    [System.Environment]::GetFolderPath('UserProfile')
}
else {
    $HomeDir
}
if ([string]::IsNullOrWhiteSpace($homePath)) {
    $homePath = $env:USERPROFILE
}
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Ensure-Directory {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) {
        return
    }
    if ($DryRun) {
        Write-Host "[DRY-RUN] mkdir $Path" -ForegroundColor Gray
        return
    }
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
}

function Write-Utf8NoBom {
    param(
        [string]$Path,
        [string]$Content
    )
    if ($DryRun) {
        Write-Host "[DRY-RUN] write $Path" -ForegroundColor Gray
        return
    }
    $parent = Split-Path -Parent $Path
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    [System.IO.File]::WriteAllText($Path, $Content, $utf8NoBom)
}

function Move-SkillDir {
    param(
        [string]$Source,
        [string]$Destination
    )
    if (-not (Test-Path -LiteralPath $Source)) {
        return $false
    }
    if (Test-Path -LiteralPath $Destination) {
        return $false
    }
    if ($DryRun) {
        Write-Host "[DRY-RUN] move $Source -> $Destination" -ForegroundColor Gray
        return $true
    }
    $parent = Split-Path -Parent $Destination
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    Move-Item -LiteralPath $Source -Destination $Destination -Force
    return $true
}

function Remove-SkillDir {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return $false
    }
    if ($DryRun) {
        Write-Host "[DRY-RUN] remove $Path" -ForegroundColor Gray
        return $true
    }
    Remove-Item -LiteralPath $Path -Recurse -Force
    return $true
}

$dropNonWindows = @('agent-desktop-linux', 'agent-desktop-macos')

$packOrder = @(
    'pack-design',
    'pack-game-re',
    'pack-replica',
    'pack-web-desktop-tools',
    'pack-dev-extra'
)

$packDefs = @{
    'pack-design' = @{
        displayName = 'Design & Media Pack'
        description = 'On-demand UI/UX, design systems, branding, banners, slides, and fal.ai asset generation skills.'
        skills = @(
            'banner-design', 'brand', 'design', 'design-system',
            'fal-assets', 'slides', 'ui-styling', 'ui-ux-pro-max'
        )
    }
    'pack-game-re' = @{
        displayName = 'Game Modding & RE Pack'
        description = 'On-demand game modding, binary reverse engineering, Blitz3D, asset pipeline skills, and the REA MCP server.'
        skills = @(
            'mod-any-game', 'port-a-mod', 'mashup-mods', 'publish-mod',
            'game-automation', 'game-recon', 'game-research-websearch',
            'blitz3d-decomp', 'asset-pipeline', 'showcase-video',
            'share-field-notes', 'reverse-engineering', 'reverse-engineer-anything',
            'rea-analysis-optimization', 'rea-changelog-update',
            'rea-ci-tests-audit', 'rea-tool-design'
        )
    }
    'pack-replica' = @{
        displayName = 'Replica Clone-App Pack'
        description = 'On-demand Replica workflow skills for app recon, architecture, design tokens, rebuild, QA, rebranding, and launch.'
        skills = @(
            'replica-architect', 'replica-backend', 'replica-brand',
            'replica-build', 'replica-deploy', 'replica-design',
            'replica-diff', 'replica-entrepreneur', 'replica-launch',
            'replica-recon', 'replica-test'
        )
    }
    'pack-web-desktop-tools' = @{
        displayName = 'Web, Desktop & Ontology Tools Pack'
        description = 'On-demand Chrome DevTools specialized audits, agent-desktop FFI/Jev, Android CLI, CLI-Anything, Context7 CLI, and NVIDIA Auto Ontology skills.'
        skills = @(
            'a11y-debugging', 'agent-desktop', 'agent-desktop-ffi',
            'agent-reach', 'android-cli', 'chrome-devtools-cli',
            'cli-anything', 'context7-cli', 'cookie-debugging',
            'debug-optimize-lcp', 'find-docs', 'inspect-in-devtools',
            'jev-desktop', 'memory-leak-debugging', 'troubleshooting',
            'nvidia-ontology-management', 'nvidia-ontology-query',
            'nvidia-ontology-setup'
        )
    }
    'pack-dev-extra' = @{
        displayName = 'Extended Dev & Writing Pack'
        description = 'On-demand extended software engineering, TDD, spec/ticket planning, Matt Pocock workflows, Ponytail sub-commands, and writing skills.'
        skills = @(
            'ask-matt', 'chief-of-staff', 'claude-handoff', 'codebase-design',
            'domain-modeling', 'effort-calibrator', 'git-guardrails-claude-code',
            'grill-me', 'grill-with-docs', 'grilling', 'handoff',
            'implement', 'implement-spec', 'improve-codebase-architecture',
            'loop-me', 'markdown-memory', 'migrate-to-shoehorn',
            'ponytail-audit', 'ponytail-debt', 'ponytail-gain',
            'ponytail-help', 'ponytail-review', 'pr', 'prototype',
            'regrounding-summary', 'research', 'retro', 'scaffold-exercises',
            'setup-matt-pocock-skills', 'setup-pre-commit', 'setup-ts-deep-modules',
            'skill-autopilot', 'skill-inspector', 'skill-refactorer',
            'software-factory', 'subagent-orchestration', 'tdd', 'teach',
            'to-questionnaire', 'to-spec', 'to-tickets', 'triage',
            'wait-what', 'wayfinder', 'wizard', 'writing-beats',
            'writing-fragments', 'writing-shape'
        )
    }
}

$agyMoved = 0
$agyRemoved = 0
$agyMcpIsolated = $false

if (-not $SkipAntigravity) {
    $geminiCfg = Join-Path $homePath '.gemini\config'
    $geminiSkills = Join-Path $geminiCfg 'skills'
    $geminiPlugins = Join-Path $geminiCfg 'plugins'
    $geminiMcp = Join-Path $geminiCfg 'mcp_config.json'

    foreach ($packName in $packOrder) {
        $def = $packDefs[$packName]
        $packDir = Join-Path $geminiPlugins $packName
        $packSkillsDir = Join-Path $packDir 'skills'
        $manifestPath = Join-Path $packDir 'plugin.json'

        if ((Test-Path -LiteralPath $geminiSkills) -or (Test-Path -LiteralPath $packDir)) {
            Ensure-Directory -Path $packSkillsDir
            if (-not (Test-Path -LiteralPath $manifestPath)) {
                $manifestObj = [ordered]@{
                    name = $packName
                    displayName = $def.displayName
                    version = '1.0.0'
                    description = $def.description
                    disabled = $true
                }
                $manifestJson = ($manifestObj | ConvertTo-Json -Depth 10) + "`n"
                Write-Utf8NoBom -Path $manifestPath -Content $manifestJson
            }
        }

        if (Test-Path -LiteralPath $geminiSkills) {
            foreach ($skillName in $def.skills) {
                $src = Join-Path $geminiSkills $skillName
                $dst = Join-Path $packSkillsDir $skillName
                if (Move-SkillDir -Source $src -Destination $dst) {
                    $agyMoved++
                }
            }
        }
    }

    if (Test-Path -LiteralPath $geminiSkills) {
        foreach ($dropName in $dropNonWindows) {
            if (Remove-SkillDir -Path (Join-Path $geminiSkills $dropName)) {
                $agyRemoved++
            }
        }
    }

    if (Test-Path -LiteralPath $geminiMcp) {
        $mcpRaw = [System.IO.File]::ReadAllText($geminiMcp, $utf8NoBom)
        $mcpObj = $mcpRaw | ConvertFrom-Json
        if ($null -ne $mcpObj.mcpServers -and ($mcpObj.mcpServers.PSObject.Properties.Name -contains 'rea')) {
            $mcpBak = "$geminiMcp.pre-slim.bak"
            if (-not (Test-Path -LiteralPath $mcpBak)) {
                if ($DryRun) {
                    Write-Host "[DRY-RUN] backup $geminiMcp -> $mcpBak" -ForegroundColor Gray
                }
                else {
                    Copy-Item -LiteralPath $geminiMcp -Destination $mcpBak -Force
                }
            }
            $reaNode = $mcpObj.mcpServers.rea
            $packMcpPath = Join-Path $geminiPlugins 'pack-game-re\mcp_config.json'
            $packMcpObj = [ordered]@{
                mcpServers = [ordered]@{
                    rea = $reaNode
                }
            }
            Write-Utf8NoBom -Path $packMcpPath -Content (($packMcpObj | ConvertTo-Json -Depth 10) + "`n")
            [void]$mcpObj.mcpServers.PSObject.Properties.Remove('rea')
            Write-Utf8NoBom -Path $geminiMcp -Content (($mcpObj | ConvertTo-Json -Depth 10) + "`n")
            $agyMcpIsolated = $true
        }
    }
}

$codexMoved = 0
$codexRemoved = 0
$codexTomlUpdated = $false

if (-not $SkipCodex) {
    $codexRoot = Join-Path $homePath '.codex'
    $codexSkills = Join-Path $codexRoot 'skills'
    $codexVault = Join-Path $codexRoot 'skills-vault'
    $codexToml = Join-Path $codexRoot 'config.toml'

    if (Test-Path -LiteralPath $codexSkills) {
        foreach ($packName in $packOrder) {
            $vaultPack = Join-Path $codexVault $packName
            foreach ($skillName in $packDefs[$packName].skills) {
                $src = Join-Path $codexSkills $skillName
                $dst = Join-Path $vaultPack $skillName
                if (Move-SkillDir -Source $src -Destination $dst) {
                    $codexMoved++
                }
            }
        }
        foreach ($dropName in $dropNonWindows) {
            if (Remove-SkillDir -Path (Join-Path $codexSkills $dropName)) {
                $codexRemoved++
            }
        }
    }

    if (Test-Path -LiteralPath $codexToml) {
        $tomlRaw = [System.IO.File]::ReadAllText($codexToml, $utf8NoBom)
        $tomlNext = $tomlRaw

        $reaMatch = [regex]::Match($tomlNext, '(?m)^\[mcp_servers\.rea\]\r?\n')
        if ($reaMatch.Success) {
            $afterStart = $reaMatch.Index + $reaMatch.Length
            $afterText = $tomlNext.Substring($afterStart)
            $nextHeader = [regex]::Match($afterText, '(?m)^\[')
            $secLen = if ($nextHeader.Success) { $nextHeader.Index } else { $afterText.Length }
            $secBody = $afterText.Substring(0, $secLen)
            $newline = if ($reaMatch.Value.Contains("`r`n")) { "`r`n" } else { "`n" }

            if ($secBody -match '(?m)^\s*enabled\s*=\s*true\s*$') {
                $secBodyUpdated = [regex]::Replace($secBody, '(?m)^(\s*enabled\s*=\s*)true(\s*)$', '${1}false$2', 1)
                $tomlNext = $tomlNext.Substring(0, $afterStart) + $secBodyUpdated + $tomlNext.Substring($afterStart + $secLen)
            }
            elseif ($secBody -notmatch '(?m)^\s*enabled\s*=') {
                $tomlNext = $tomlNext.Substring(0, $afterStart) + "enabled = false$newline" + $tomlNext.Substring($afterStart)
            }
        }

        $tomlNext = [regex]::Replace(
            $tomlNext,
            '(?ms)(?:\r?\n)*\[\[skills\.config\]\]\r?\npath\s*=\s*[''"][^''"]*\.agents[\\/]+skills[\\/]+agent-desktop-(?:linux|macos)[\\/]+SKILL\.md[''"]\r?\nenabled\s*=\s*(?:true|false)',
            ''
        )

        if ($tomlNext -ne $tomlRaw) {
            $eol = if ($tomlRaw.Contains("`r`n")) { "`r`n" } else { "`n" }
            $tomlNext = $tomlNext.TrimEnd() + $eol
            $tomlBak = "$codexToml.pre-slim.bak"
            if (-not (Test-Path -LiteralPath $tomlBak)) {
                if ($DryRun) {
                    Write-Host "[DRY-RUN] backup $codexToml -> $tomlBak" -ForegroundColor Gray
                }
                else {
                    Copy-Item -LiteralPath $codexToml -Destination $tomlBak -Force
                }
            }
            Write-Utf8NoBom -Path $codexToml -Content $tomlNext
            $codexTomlUpdated = $true
        }
    }
}

$agentsMoved = 0
$agentsRemoved = 0

if (-not $SkipAgentsRoot) {
    $agentsRoot = Join-Path $homePath '.agents'
    $agentsSkills = Join-Path $agentsRoot 'skills'
    $agentsVault = Join-Path $agentsRoot 'skills-vault'

    if (Test-Path -LiteralPath $agentsSkills) {
        foreach ($packName in $packOrder) {
            $vaultPack = Join-Path $agentsVault $packName
            $names = @($packDefs[$packName].skills)
            if ($packName -eq 'pack-dev-extra') {
                $names += 'ponytail'
            }
            foreach ($skillName in $names) {
                $src = Join-Path $agentsSkills $skillName
                $dst = Join-Path $vaultPack $skillName
                if (Move-SkillDir -Source $src -Destination $dst) {
                    $agentsMoved++
                }
            }
        }
        foreach ($dropName in $dropNonWindows) {
            if (Remove-SkillDir -Path (Join-Path $agentsSkills $dropName)) {
                $agentsRemoved++
            }
        }
    }
}

Write-Host "Antigravity: moved=$agyMoved removed=$agyRemoved rea_isolated=$agyMcpIsolated" -ForegroundColor Cyan
Write-Host "Codex:       moved=$codexMoved removed=$codexRemoved toml_updated=$codexTomlUpdated" -ForegroundColor Cyan
Write-Host "SharedRoot:  moved=$agentsMoved removed=$agentsRemoved" -ForegroundColor Cyan
