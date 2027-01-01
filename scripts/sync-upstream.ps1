[CmdletBinding()]
param(
    [string[]]$Only = @()
)

$ErrorActionPreference = 'Stop'

$env:PATH = "C:\Program Files\Git\cmd;C:\Program Files\GitHub CLI;" + $env:PATH
$base = Split-Path -Parent $PSScriptRoot

$repos = @(
    [PSCustomObject]@{ Cat = "skills";      Name = "karpathy-skills";   Url = "https://github.com/multica-ai/andrej-karpathy-skills.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "replica-skills";    Url = "https://github.com/Jakeschincariol/replica-skill.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "spec-kit";          Url = "https://github.com/github/spec-kit.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "universal-modder";  Url = "https://github.com/rehan-remade/universal-modder.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "mattpocock-skills"; Url = "https://github.com/mattpocock/skills.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "fable-5-skills";    Url = "https://github.com/kpab/claude-fable-5-skills.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "ui-ux-pro-max";     Url = "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "icm-architect";     Url = "https://github.com/RinDig/icm-architect.git" },
    [PSCustomObject]@{ Cat = "skills";      Name = "asd-ste100";        Url = "https://github.com/danyuchn/asd-ste100-skill.git" },
    [PSCustomObject]@{ Cat = "mcp-servers"; Name = "context7";          Url = "https://github.com/upstash/context7.git" },
    [PSCustomObject]@{ Cat = "mcp-servers"; Name = "chrome-devtools";   Url = "https://github.com/ChromeDevTools/chrome-devtools-mcp.git" },
    [PSCustomObject]@{ Cat = "mcp-servers"; Name = "rea";               Url = "https://github.com/morluto/rea.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "graphify";          Url = "https://github.com/Graphify-Labs/graphify.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "agent-reach";       Url = "https://github.com/Panniantong/Agent-Reach.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "skillspector";      Url = "https://github.com/NVIDIA/SkillSpector.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "ponytail";          Url = "https://github.com/DietrichGebert/ponytail.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "agent-desktop";     Url = "https://github.com/vercel-labs/agent-desktop.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "auto-ontology";     Url = "https://github.com/NVIDIA/auto-ontology.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "design-md";         Url = "https://github.com/google-labs-code/design.md.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "cli-anything";      Url = "https://github.com/HKUDS/CLI-Anything.git" },
    [PSCustomObject]@{ Cat = "tools";       Name = "rust-anything";     Url = "https://github.com/erkamyaman/rust-anything.git"; Prune = @("demo", "website", "docs/assets") },
    [PSCustomObject]@{ Cat = "tools";       Name = "fast-anything";     Url = "https://github.com/EL4CTEO/fast-anything.git";    Prune = @("tests", "scripts/qa", "docs/assets", "docs/benchmarks") },
    [PSCustomObject]@{ Cat = "tools";       Name = "ast-grep";          Url = "https://github.com/ast-grep/agent-skill.git" },
    [PSCustomObject]@{ Cat = "mcp-servers"; Name = "figma-context-mcp"; Url = "https://github.com/GLips/Figma-Context-MCP.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "impeccable";        Url = "https://github.com/pbakaus/impeccable.git";       Prune = @("tests/oracle", "demos") },
    [PSCustomObject]@{ Cat = "design";      Name = "hallmark";          Url = "https://github.com/Nutlope/hallmark.git";         Prune = @("site") },
    [PSCustomObject]@{ Cat = "design";      Name = "astryx";            Url = "https://github.com/meta/astryx.git";              Prune = @("apps/docsite", ".github/visual-baseline", "internal/vibe-tests") },
    [PSCustomObject]@{ Cat = "design";      Name = "shadcn-ui";         Url = "https://github.com/shadcn-ui/ui.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "tailwindcss";       Url = "https://github.com/tailwindlabs/tailwindcss.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "magicui";           Url = "https://github.com/magicuidesign/magicui.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "remotion-skills";   Url = "https://github.com/remotion-dev/skills.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "manim";             Url = "https://github.com/ManimCommunity/manim.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "motion";            Url = "https://github.com/motiondivision/motion.git";    Prune = @(".yarn/cache", ".yarn/releases") },
    [PSCustomObject]@{ Cat = "design";      Name = "gsap-skills";       Url = "https://github.com/greensock/gsap-skills.git" },
    [PSCustomObject]@{ Cat = "design";      Name = "excalidraw";        Url = "https://github.com/excalidraw/excalidraw.git";  Prune = @("scripts/woff2") },
    [PSCustomObject]@{ Cat = "design";      Name = "three.js";          Url = "https://github.com/mrdoob/three.js.git";          Prune = @("examples/models", "examples/textures", "examples/screenshots", "examples/sounds", "manual/examples", "manual/resources") },
    [PSCustomObject]@{ Cat = "design";      Name = "rembg";             Url = "https://github.com/danielgatis/rembg.git";        Prune = @("examples", "tests/results", "tests/fixtures") }
)

$onlyList = @($Only | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$unknown = @($onlyList | Where-Object { $_ -notin $repos.Name -and $_ -notin @($repos | ForEach-Object { "$($_.Cat)/$($_.Name)" }) })
if ($unknown.Count) { throw "Unknown repository: $($unknown -join ', ')" }
$selectedRepos = if ($onlyList.Count -gt 0) {
    $repos | Where-Object { $onlyList -contains $_.Name -or $onlyList -contains "$($_.Cat)/$($_.Name)" }
} else {
    $repos
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Mcsock-AI-repo: Syncing $($selectedRepos.Count) upstream repositories" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$tempDir = Join-Path $env:TEMP ("sync_upstream_" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

$failures = @()
$updated = 0
try {
    foreach ($r in $selectedRepos) {
        $catDir = Join-Path $base $r.Cat
        if (-not (Test-Path -LiteralPath $catDir)) {
            New-Item -ItemType Directory -Path $catDir -Force | Out-Null
        }
        $targetDir = Join-Path $catDir $r.Name
        $cloneDir = Join-Path $tempDir $r.Name
        $backupDir = Join-Path $tempDir ($r.Name + '.previous')
        $expectedTarget = [IO.Path]::GetFullPath($targetDir)
        if (-not $expectedTarget.StartsWith($base + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Upstream target is outside the repository: $targetDir"
        }
        Write-Host "-> Checking $($r.Cat)/$($r.Name) ($($r.Url))..." -ForegroundColor Yellow
        try {
            $localChanges = git -C $base status --porcelain -- "$($r.Cat)/$($r.Name)"
            if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect local changes.' }
            if ($localChanges) { throw 'Local changes must be preserved before syncing this folder.' }
            $pruneList = @()
            if ($r.PSObject.Properties['Prune'] -and $r.Prune) {
                $pruneList = @($r.Prune)
            }
            if ($pruneList.Count -gt 0) {
                git clone --depth 1 --filter=blob:none --no-checkout --quiet $r.Url $cloneDir
                if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $cloneDir '.git'))) {
                    throw 'Upstream sparse clone failed. The existing folder was preserved.'
                }
                $patterns = @('/*') + ($pruneList | ForEach-Object { "!/" + $_.TrimStart('/') })
                git -C $cloneDir sparse-checkout init --no-cone
                if ($LASTEXITCODE -ne 0) { throw 'Sparse-checkout init failed.' }
                git -C $cloneDir sparse-checkout set @patterns
                if ($LASTEXITCODE -ne 0) { throw 'Sparse-checkout pattern setup failed.' }
                git -C $cloneDir checkout --quiet
                if ($LASTEXITCODE -ne 0) { throw 'Sparse-checkout checkout failed.' }
            } else {
                git clone --depth 1 --quiet $r.Url $cloneDir
                if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $cloneDir '.git'))) {
                    throw 'Upstream clone failed. The existing folder was preserved.'
                }
            }
            $commitInfo = git -C $cloneDir log -1 --format="%h | %ci | %s"
            if ($LASTEXITCODE -ne 0) { throw 'Cannot verify upstream commit.' }
            Write-Host "   Latest upstream: $commitInfo" -ForegroundColor Gray
            $gitDirectory = (Resolve-Path -LiteralPath (Join-Path $cloneDir '.git')).ProviderPath
            if ($gitDirectory -ne (Join-Path $cloneDir '.git') -or
                    -not $gitDirectory.StartsWith($tempDir + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
                throw 'Unexpected clone metadata path.'
            }
            Remove-Item -LiteralPath $gitDirectory -Recurse -Force
            $resolvedClone = [IO.Path]::GetFullPath($cloneDir)
            if ($pruneList.Count -gt 0) {
                foreach ($relPrune in $pruneList) {
                    $prunePath = [IO.Path]::GetFullPath((Join-Path $resolvedClone $relPrune))
                    if (-not $prunePath.StartsWith($resolvedClone + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
                        throw "Unexpected prune path: $relPrune"
                    }
                    if (Test-Path -LiteralPath $prunePath) {
                        Remove-Item -LiteralPath $prunePath -Recurse -Force
                    }
                }
            }
            if (Test-Path -LiteralPath $targetDir) {
                $resolvedTarget = (Resolve-Path -LiteralPath $targetDir).ProviderPath
                if ($resolvedTarget -ne $expectedTarget -or
                        ((Get-Item -LiteralPath $resolvedTarget -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                    throw 'Unexpected upstream target path.'
                }
                Move-Item -LiteralPath $resolvedTarget -Destination $backupDir
            }
            Move-Item -LiteralPath $cloneDir -Destination $targetDir
            $updated++
            Write-Host "   [OK] Synced: $($r.Cat)/$($r.Name)" -ForegroundColor Green
        }
        catch {
            if ((Test-Path -LiteralPath $backupDir) -and -not (Test-Path -LiteralPath $targetDir)) {
                Move-Item -LiteralPath $backupDir -Destination $targetDir
            }
            $failures += "$($r.Name): $($_.Exception.Message)"
            Write-Warning $failures[-1]
        }
    }
}
finally {
    Write-Host "Staging and previous copies: $tempDir" -ForegroundColor Gray
}

Write-Host "Synced $updated/$($selectedRepos.Count) upstream repositories." -ForegroundColor Cyan
if ($failures.Count) { throw ($failures -join [Environment]::NewLine) }

if ($updated -gt 0) {
    & (Join-Path $PSScriptRoot 'agent-doctor.ps1') -Check
    if ($LASTEXITCODE -eq 2) {
        Write-Warning 'Installed copies differ. Review tracked changes and run agent-doctor.ps1 -DryRun before -Sync.'
    } elseif ($LASTEXITCODE -ne 0) {
        throw 'Post-update Agent Doctor check failed.'
    }
}
