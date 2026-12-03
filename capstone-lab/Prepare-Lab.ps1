# Phase 1 only: creates powered-off VM hardware. No OS, network access, or services.
[CmdletBinding()]
param([string]$LabRoot = 'F:\Capstone-DMZ-Lab')
$ErrorActionPreference = 'Stop'
$VBox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
function Invoke-VBox {
    param([string[]]$Arguments)
    $result = & $VBox @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) { throw "VBoxManage failed: $($Arguments -join ' ')`n$($result -join "`n")" }
    $result
}
if (-not (Test-Path -LiteralPath $VBox)) { throw 'VirtualBox is not installed at the expected path.' }
$LabRoot = [IO.Path]::GetFullPath($LabRoot)
if ($LabRoot -ne 'F:\Capstone-DMZ-Lab') { throw 'This reviewed deployment is scoped to F:\Capstone-DMZ-Lab.' }
if (Test-Path -LiteralPath $LabRoot) { throw 'Lab folder already exists. Inspect it before attempting a new deployment.' }
if ((Get-PSDrive F).Free -lt 65GB) { throw 'At least 65 GiB free on F: is required for disks and working headroom.' }
$machines = @(
    @{ Name='Capstone-Firewall'; MemoryMB=1024; CPUs=1; DiskMB=12288; Networks=@('capstone-mgmt','capstone-dmz','capstone-protected') },
    @{ Name='Capstone-DMZ'; MemoryMB=3072; CPUs=2; DiskMB=25600; Networks=@('capstone-dmz') },
    @{ Name='Capstone-Protected'; MemoryMB=1024; CPUs=1; DiskMB=15360; Networks=@('capstone-protected') }
)
$registered = @(Invoke-VBox -Arguments @('list','vms'))
foreach ($machine in $machines) {
    if ($registered | Where-Object { $_ -match ('^"' + [regex]::Escape($machine.Name) + '" ') }) {
        throw "VM already registered: $($machine.Name). No existing VM will be modified."
    }
}
New-Item -ItemType Directory -Path $LabRoot | Out-Null
foreach ($machine in $machines) {
    $name = $machine.Name
    Write-Host "Creating powered-off hardware for $name"
    Invoke-VBox -Arguments @('createvm','--name',$name,'--ostype','Ubuntu_64','--basefolder',$LabRoot,'--register')
    $settings = @('modifyvm',$name,'--memory',"$($machine.MemoryMB)",'--cpus',"$($machine.CPUs)",
        '--cpuexecutioncap','80','--vram','16','--graphicscontroller','vmsvga','--accelerate3d','off',
        '--ioapic','on','--boot1','disk','--boot2','dvd','--boot3','none','--boot4','none',
        '--clipboard-mode','disabled','--draganddrop','disabled','--vrde','off',
        '--audio-enabled','off','--usb','off','--usbehci','off','--usbxhci','off',
        '--nested-hw-virt','off','--uart1','off','--uart2','off')
    for ($i = 1; $i -le 8; $i++) {
        if ($i -le $machine.Networks.Count) {
            $settings += @("--nic$i",'intnet',"--intnet$i",$machine.Networks[$i-1],
                "--nictype$i",'82540EM',"--nicpromisc$i",'deny',"--cableconnected$i",'off')
        } else { $settings += @("--nic$i",'none') }
    }
    Invoke-VBox -Arguments $settings
    $disk = Join-Path $LabRoot "$name\$name.vdi"
    Invoke-VBox -Arguments @('createmedium','disk','--filename',$disk,'--size',"$($machine.DiskMB)",'--format','VDI','--variant','Standard')
    Invoke-VBox -Arguments @('storagectl',$name,'--name','SATA','--add','sata','--controller','IntelAhci','--portcount','2','--bootable','on')
    Invoke-VBox -Arguments @('storageattach',$name,'--storagectl','SATA','--port','0','--device','0','--type','hdd','--medium',$disk)
    Invoke-VBox -Arguments @('storageattach',$name,'--storagectl','SATA','--port','1','--device','0','--type','dvddrive','--medium','emptydrive')
}
& (Join-Path $PSScriptRoot 'Verify-Lab.ps1') -LabRoot $LabRoot
