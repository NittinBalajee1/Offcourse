[CmdletBinding()]
param([string]$LabRoot = 'F:\Capstone-DMZ-Lab')
$ErrorActionPreference = 'Stop'
$VBox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$machines = @(
    @{ Name='Capstone-Firewall'; Memory=1024; CPUs=1; Networks=@('capstone-mgmt','capstone-dmz','capstone-protected') },
    @{ Name='Capstone-DMZ'; Memory=3072; CPUs=2; Networks=@('capstone-dmz') },
    @{ Name='Capstone-Protected'; Memory=1024; CPUs=1; Networks=@('capstone-protected') }
)
$checks = @()
foreach ($machine in $machines) {
    $raw = & $VBox showvminfo $machine.Name --machinereadable 2>&1
    if ($LASTEXITCODE -ne 0) { throw ($raw -join "`n") }
    $values = @{}
    foreach ($line in $raw) {
        if ($line -match '^([^=]+)=(.*)$') { $values[$matches[1].Trim('"')] = $matches[2].Trim('"') }
    }
    $expected = @{
        VMState='poweroff'; memory="$($machine.Memory)"; cpus="$($machine.CPUs)";
        cpuexecutioncap='80'; clipboard='disabled'; draganddrop='disabled'; vrde='off';
        accelerate3d='off'; usb='off'; ehci='off'; xhci='off'; 'nested-hw-virt'='off'
    }
    for ($i=1; $i -le 8; $i++) {
        $expected["nic$i"] = if ($i -le $machine.Networks.Count) { 'intnet' } else { 'none' }
        if ($i -le $machine.Networks.Count) {
            $expected["intnet$i"] = $machine.Networks[$i-1]
            $expected["cableconnected$i"] = 'off'
        }
    }
    foreach ($key in $expected.Keys) {
        $checks += [pscustomobject]@{ VM=$machine.Name; Check=$key; Expected=$expected[$key]; Actual=$values[$key]; Passed=($values[$key] -eq $expected[$key]) }
    }
    $checks += [pscustomobject]@{ VM=$machine.Name; Check='NoSharedFolders'; Expected=$true; Actual= -not [bool]($raw -match '^SharedFolder'); Passed= -not [bool]($raw -match '^SharedFolder') }
    $raw | Set-Content -LiteralPath (Join-Path $LabRoot "$($machine.Name)-hardware.txt")
}
$report = [pscustomobject]@{
    RecordedAt=(Get-Date).ToString('o'); Phase='1: powered-off hardware only';
    GuestOSInstalled=$false; RuntimeIsolationTested=$false; DatabaseServicesInstalled=$false;
    Checks=$checks
}
$report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $LabRoot 'phase1-verification.json')
$failed = @($checks | Where-Object { -not $_.Passed })
if ($failed.Count) { $failed | Format-Table; throw "$($failed.Count) hardware verification checks failed." }
Write-Host "PASS: $($checks.Count) hardware checks. All three VMs remain powered off, with cables disconnected."
Write-Host 'NOT TESTED: operating systems, guest firewall enforcement, isolation traffic, or database connectivity.'
