[CmdletBinding(DefaultParameterSetName='Check')]
param(
    [Parameter(ParameterSetName='Check')][switch]$Check,
    [Parameter(ParameterSetName='DryRun', Mandatory)][switch]$DryRun,
    [Parameter(ParameterSetName='Sync', Mandatory)][switch]$Sync,
    [Parameter(ParameterSetName='Rollback', Mandatory)][switch]$Rollback,
    [Parameter(ParameterSetName='Benchmark', Mandatory)][switch]$Benchmark,
    [string]$HomeDir = [Environment]::GetFolderPath('UserProfile'),
    [switch]$Online
)

$ErrorActionPreference = 'Stop'
$python = (Get-Command python.exe -ErrorAction Stop).Source
if ($Benchmark) {
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'test_agent_doctor.py')
    exit $LASTEXITCODE
}
$mode = $PSCmdlet.ParameterSetName.ToLowerInvariant()
$parameters = @('-I','-X','utf8',(Join-Path $PSScriptRoot 'agent_doctor.py'),$mode,'--home',$HomeDir)
if ($Online) { $parameters += '--online' }
if (-not $Rollback) {
    & (Join-Path $PSScriptRoot 'check-icm.ps1')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $python @parameters
exit $LASTEXITCODE
