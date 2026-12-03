#Requires -RunAsAdministrator
# Второй этап: удалить уцелевшие WMI-подписки и вернуть Defender

$ErrorActionPreference = 'Continue'
$log = 'C:\Temp\opencode\fix_remaining.log'
function Write-Log {
    param($m)
    $line = '[{0}] {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $m
    Write-Host $line
    Add-Content -LiteralPath $log -Value $line -Encoding UTF8
}
Write-Log '=== START ==='

# --- 1. Удаление WMI от имени администратора (legacy WMI) ---
foreach ($name in @('NRP', 'LUN')) {
    try {
        $bindings = Get-WmiObject -Namespace root\subscription -Class __FilterToConsumerBinding -ErrorAction Stop |
            Where-Object { ("$($_.Filter)" -match "Name=`"$name`"") -or ("$($_.Consumer)" -match "Name=`"$name`"") }
        foreach ($b in $bindings) { Remove-WmiObject -InputObject $b -Force -ErrorAction Stop; Write-Log "binding removed: $name" }

        $consumers = Get-WmiObject -Namespace root\subscription -Class CommandLineEventConsumer -Filter "Name='$name'" -ErrorAction Stop
        foreach ($c in $consumers) { Remove-WmiObject -InputObject $c -Force -ErrorAction Stop; Write-Log "consumer removed: $name" }

        $filters = Get-WmiObject -Namespace root\subscription -Class __EventFilter -Filter "Name='$name'" -ErrorAction Stop
        foreach ($f in $filters) { Remove-WmiObject -InputObject $f -Force -ErrorAction Stop; Write-Log "filter removed: $name" }
    } catch { Write-Log "WMI ERROR for $name : $($_.Exception.Message)" }
}

# --- 2. Если осталось — удаляем через задачу от SYSTEM ---
$left = Get-CimInstance -Namespace root/subscription -ClassName __EventFilter -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -in @('NRP', 'LUN') }
if ($left) {
    Write-Log 'Admin removal failed. Falling back to SYSTEM scheduled task...'
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument '-NoProfile -ExecutionPolicy Bypass -File "C:\Temp\opencode\remove_wmi_system.ps1"'
    $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddSeconds(10)
    Register-ScheduledTask -TaskName 'CleanupWmiMalware' -Action $action -Principal $principal -Trigger $trigger -Force | Out-Null
    Start-ScheduledTask -TaskName 'CleanupWmiMalware'
    Start-Sleep -Seconds 10
    Unregister-ScheduledTask -TaskName 'CleanupWmiMalware' -Confirm:$false -ErrorAction SilentlyContinue
    Write-Log 'SYSTEM task executed.'
} else { Write-Log 'No WMI leftovers after admin removal.' }

# --- 3. Проверка WMI ---
$left = Get-CimInstance -Namespace root/subscription -ClassName __EventFilter -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -in @('NRP', 'LUN') }
if ($left) { Write-Log 'STILL PRESENT: NRP/LUN' } else { Write-Log 'WMI CLEAN' }

# --- 4. Возвращаем Defender ---
$def = 'HKLM:\SOFTWARE\Microsoft\Windows Defender'
Remove-ItemProperty -Path $def -Name DisableAntiSpyware, DisableAntiVirus -ErrorAction SilentlyContinue
Write-Log 'Removed DisableAntiSpyware / DisableAntiVirus'
try { Set-Service -Name WinDefend -StartupType Automatic -ErrorAction Stop; Write-Log 'WinDefend startup: Automatic' }
catch { Write-Log "Set-Service ERROR: $($_.Exception.Message)" }
try { Start-Service -Name WinDefend -ErrorAction Stop; Write-Log 'WinDefend started' }
catch { Write-Log "Start-Service ERROR: $($_.Exception.Message)" }
try { Set-MpPreference -DisableRealtimeMonitoring $false -ErrorAction Stop; Write-Log 'Real-time protection ON' }
catch { Write-Log "Set-MpPreference ERROR: $($_.Exception.Message)" }

Start-Sleep -Seconds 5
$status = Get-MpComputerStatus -ErrorAction SilentlyContinue | Select-Object AntivirusEnabled, RealTimeProtectionEnabled | Format-List | Out-String
Write-Log $status
Write-Log '=== DONE ==='
