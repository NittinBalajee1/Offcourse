# Deploy official Ubuntu cloud-image disks without starting guests or enabling networking.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = 'F:\Capstone-DMZ-Lab'
$vbox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$image = Join-Path $root 'images\noble-server-cloudimg-amd64.vmdk'
function Run-VBox {
    param([string[]]$Arguments)
    & $vbox @Arguments
    if ($LASTEXITCODE -ne 0) { throw "VBoxManage failed: $($Arguments -join ' ')" }
}
$line = @(Get-Content -LiteralPath (Join-Path $root 'images\SHA256SUMS') | Where-Object { $_ -match '\s\*?noble-server-cloudimg-amd64\.vmdk$' })
if ($line.Count -ne 1) { throw 'Missing or ambiguous image checksum.' }
$digest = (Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash
if ($digest -ne ($line[0] -split '\s+')[0]) { throw 'Image checksum mismatch.' }
$machines = @(
    @{ Name='Capstone-Firewall'; SizeMB=12288 },
    @{ Name='Capstone-DMZ'; SizeMB=25600 },
    @{ Name='Capstone-Protected'; SizeMB=15360 }
)
# Preflight all machines before making changes.
foreach ($machine in $machines) {
    $info = & $vbox showvminfo $machine.Name --machinereadable
    if ($LASTEXITCODE -ne 0 -or $info -notcontains 'VMState="poweroff"') { throw "$($machine.Name) must exist and be powered off." }
    $destination = Join-Path $root "$($machine.Name)\Ubuntu-System.vdi"
    if (Test-Path -LiteralPath $destination) { throw "Destination already exists: $destination. Inspect before retrying." }
}
foreach ($machine in $machines) {
    $destination = Join-Path $root "$($machine.Name)\Ubuntu-System.vdi"
    Run-VBox -Arguments @('clonemedium','disk',$image,$destination,'--format','VDI','--variant','Standard')
    Run-VBox -Arguments @('modifymedium','disk',$destination,'--resize',"$($machine.SizeMB)")
    # Original empty phase-1 disks are retained, detached, for rollback.
    Run-VBox -Arguments @('storageattach',$machine.Name,'--storagectl','SATA','--port','0','--device','0','--type','hdd','--medium',$destination)
    $info = & $vbox showvminfo $machine.Name --machinereadable
    $expected = '"SATA-0-0"="' + $destination.Replace('\','\\') + '"'
    if ($LASTEXITCODE -ne 0 -or $info -notcontains $expected) { throw 'Ubuntu disk attachment verification failed.' }
    Write-Output "Ubuntu system disk staged: $($machine.Name). First boot has not been executed."
}
[pscustomobject]@{
    RecordedAt=(Get-Date).ToString('o'); Source='https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.vmdk';
    SHA256=$digest; Distribution='Ubuntu Server 24.04 LTS AMD64';
    Status='System disks staged; first-boot provisioning and boot verification pending';
    Machines=$machines.Name; NetworkEnabled=$false; FirstBootExecuted=$false
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'ubuntu-staging.json')
& (Join-Path $PSScriptRoot 'Verify-Lab.ps1')
