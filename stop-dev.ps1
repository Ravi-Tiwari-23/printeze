[CmdletBinding()]
param([switch]$Quiet)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$stateFile = Join-Path $projectRoot ".dev\processes.json"

function Get-ChildProcessIds([int]$ParentId) {
    $result = [System.Collections.Generic.List[int]]::new()
    $queue = [System.Collections.Generic.Queue[int]]::new()
    $queue.Enqueue($ParentId)
    while ($queue.Count -gt 0) {
        $current = $queue.Dequeue()
        $children = Get-CimInstance Win32_Process -Filter "ParentProcessId = $current" -ErrorAction SilentlyContinue
        foreach ($child in $children) {
            $childId = [int]$child.ProcessId
            $result.Add($childId)
            $queue.Enqueue($childId)
        }
    }
    return $result
}

function Test-MatchingProcess([int]$ProcessId, [long]$ExpectedStartTicks) {
    $process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($null -eq $process) { return $false }
    if ($ExpectedStartTicks -le 0) { return $false }
    return [Math]::Abs($process.StartTime.ToUniversalTime().Ticks - $ExpectedStartTicks) -lt [TimeSpan]::TicksPerSecond * 3
}

if (-not (Test-Path -LiteralPath $stateFile)) {
    if (-not $Quiet) { Write-Host "No Printeze Shop development processes are recorded." }
    exit 0
}

try {
    $state = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
    $targets = @(
        @{ Id = [int]$state.BackendPid; Started = [long]$state.BackendStartedTicks; Name = "backend" },
        @{ Id = [int]$state.FrontendPid; Started = [long]$state.FrontendStartedTicks; Name = "frontend" }
    )

    # Removing the state first lets start-dev.ps1 treat this as a requested stop.
    Remove-Item -LiteralPath $stateFile -Force

    foreach ($target in $targets) {
        if (-not (Test-MatchingProcess $target.Id $target.Started)) { continue }
        $descendants = @(Get-ChildProcessIds $target.Id)
        [array]::Reverse($descendants)
        foreach ($childId in $descendants) {
            Stop-Process -Id $childId -ErrorAction SilentlyContinue
        }
        Stop-Process -Id $target.Id -ErrorAction SilentlyContinue
        if (-not $Quiet) { Write-Host "Stopped Printeze Shop $($target.Name)." }
    }
}
finally {
    Remove-Item -LiteralPath $stateFile -Force -ErrorAction SilentlyContinue
}
