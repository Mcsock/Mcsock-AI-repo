[CmdletBinding(DefaultParameterSetName='Check')]
param(
    [Parameter(ParameterSetName='Check')][switch]$Check,
    [Parameter(ParameterSetName='DryRun', Mandatory)][switch]$DryRun,
    [Parameter(ParameterSetName='Sync', Mandatory)][switch]$Sync,
    [Parameter(ParameterSetName='Rollback', Mandatory)][switch]$Rollback,
    [Parameter(ParameterSetName='Probe', Mandatory)][switch]$Probe,
    [Parameter(ParameterSetName='Benchmark', Mandatory)][switch]$Benchmark,
    [string]$HomeDir = [Environment]::GetFolderPath('UserProfile'),
    [Parameter(ParameterSetName='Probe')][switch]$Registry,
    [switch]$Online,
    [switch]$Install
)

$ErrorActionPreference = 'Stop'
$python = (Get-Command python.exe -ErrorAction Stop).Source
if ($Probe) {
    if ($PSBoundParameters.ContainsKey('HomeDir')) { throw 'Probe uses only the installed user profile.' }
    $probeArgs = @('-I','-B','-X','utf8',(Join-Path $PSScriptRoot 'probe_tools.py'))
    if ($Online) { $probeArgs += '--online' }
    elseif ($Registry) { $probeArgs += '--registry' }
    & $python @probeArgs
    exit $LASTEXITCODE
}
if ($Benchmark) {
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'test_agent_doctor.py')
    exit $LASTEXITCODE
}
$mode = $PSCmdlet.ParameterSetName.ToLowerInvariant()
$parameters = @('-I','-X','utf8',(Join-Path $PSScriptRoot 'agent_doctor.py'),$mode,'--home',$HomeDir)
if ($Online) { $parameters += '--online' }
if ($Install) { $parameters += '--install' }
if (-not $Rollback) {
    & (Join-Path $PSScriptRoot 'check-icm.ps1')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $python @parameters
exit $LASTEXITCODE
