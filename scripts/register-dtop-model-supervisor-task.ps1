#Requires -Version 5.1
<#
.SYNOPSIS
  Register or update scheduled task "Dtop Model Supervisor" (headless conhost on a repetition interval).
#>
[CmdletBinding()]
param(
    [ValidateRange(5, 120)]
    [int]$IntervalMinutes = 12,
    [switch]$Unregister
)

$ErrorActionPreference = 'Stop'

$taskName = 'Dtop Model Supervisor'
$scriptPath = 'C:\ai\bonsai-demo\scripts\dtop-model-supervisor.ps1'

if ($Unregister) {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Removed: $taskName"
    exit 0
}

if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Missing supervisor script: $scriptPath"
}

$psArgs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$scriptPath`""
$action = New-ScheduledTaskAction -Execute 'C:\Windows\System32\conhost.exe' -Argument "--headless powershell.exe $psArgs"

# Preserve the existing principal so re-register (e.g. from the Host Ops Tray
# "Repair" button) does NOT undo the boot self-heal that set the supervisor to
# S4U + Highest. Only fall back to S4U + Highest when no task exists yet.
$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
$existingEnabled = if ($existing) { $existing.State -ne 'Disabled' } else { $true }
if ($existing -and $existing.Principal) {
    $principal = New-ScheduledTaskPrincipal -UserId $existing.Principal.UserId -LogonType $existing.Principal.LogonType -RunLevel $existing.Principal.RunLevel
} else {
    $principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType S4U -RunLevel Highest
}

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1)

$startAt = (Get-Date).AddMinutes(1)
$timeTrigger = New-ScheduledTaskTrigger -Once -At $startAt -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes)
$logonTrigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$bootTrigger = New-ScheduledTaskTrigger -AtStartup

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger @($logonTrigger, $bootTrigger, $timeTrigger) `
    -Settings $settings `
    -Principal $principal `
    -Description 'Keep active-model.json lane healthy on :8080/:8888; 2-strike restart via hidden child only.' `
    -Force | Out-Null

# Preserve the prior enabled/disabled state so re-register does not toggle the task.
if ($existing -and -not $existingEnabled) {
    Disable-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
}

Write-Host "Registered: $taskName (logon + boot + every $IntervalMinutes min, conhost --headless)"
Get-ScheduledTask -TaskName $taskName | Select-Object TaskName, State | Format-Table -AutoSize
Get-ScheduledTaskInfo -TaskName $taskName | Format-List LastRunTime, NextRunTime