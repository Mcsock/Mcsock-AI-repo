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
    $kept = Join-Path (Split-Path -Parent (Split-Path -Parent $Path)) "skills-removed\$stamp"
    $moved = Move-SkillDir -Source $Path -Destination (Join-Path $kept (Split-Path -Leaf $Path))
    Write-Host "Moved $Path to $kept" -ForegroundColor Gray
    return $moved
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$dropNonWindows = @('agent-desktop-linux', 'agent-desktop-macos')

$catalog = Get-Content -LiteralPath (Join-Path $PSScriptRoot '..\personal-config\skills.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$packOrder = @($catalog.packs.PSObject.Properties.Name)
$packDefs = @{}
foreach ($packName in $packOrder) {
    $pack = $catalog.packs.$packName
    if ($packName -notmatch '^pack-[a-z0-9-]+$' -or @($pack.skills.PSObject.Properties.Name -notmatch '^[a-z0-9-]+$').Count) {
        throw "Invalid pack or skill name in skills.json"
    }
    $packDefs[$packName] = @{
        displayName = $pack.displayName
        description = $pack.description
        skills = @($pack.skills.PSObject.Properties.Name)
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
            $packMcpObj = if (Test-Path -LiteralPath $packMcpPath) { [System.IO.File]::ReadAllText($packMcpPath, $utf8NoBom) | ConvertFrom-Json } else { [pscustomobject]@{} }
            if ($null -eq $packMcpObj.mcpServers) {
                $packMcpObj | Add-Member -NotePropertyName mcpServers -NotePropertyValue ([pscustomobject]@{}) -Force
            }
            $packMcpObj.mcpServers | Add-Member -NotePropertyName rea -NotePropertyValue $reaNode -Force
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

            $isEnabled = [regex]'(?m)^(\s*enabled\s*=\s*)true\b'
            if ($isEnabled.IsMatch($secBody)) {
                $secBodyUpdated = $isEnabled.Replace($secBody, '${1}false', 1)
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
