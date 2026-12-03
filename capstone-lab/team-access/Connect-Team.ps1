[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$IdentityFile,
    [string]$RelayHost,
    [int]$RelayPort=0
)
$ErrorActionPreference='Stop'
if(-not (Test-Path -LiteralPath $IdentityFile -PathType Leaf)){throw 'Your SSH private-key file was not found.'}
if(-not $RelayHost -or $RelayPort -eq 0){
    $endpoint=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'endpoint.json') -Raw | ConvertFrom-Json
    if(-not $RelayHost){$RelayHost=$endpoint.host}
    if($RelayPort -eq 0){$RelayPort=$endpoint.port}
}
if($RelayPort -lt 1 -or $RelayPort -gt 65535){throw 'Invalid relay port.'}
$known=Join-Path $PSScriptRoot 'known_hosts'
if(-not (Test-Path -LiteralPath $known)){throw 'The trusted server-key file is missing.'}
Write-Host 'Opening private local ports: Redis 127.0.0.1:16379; MongoDB 127.0.0.1:27018'
Write-Host 'Leave this terminal open. Press Ctrl+C to disconnect.'
$sshArgs=@('-F','NUL','-p',"$RelayPort",'-i',$IdentityFile,
    '-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes',
    '-o',('UserKnownHostsFile="'+$known.Replace('\','/')+'"'),'-o','HostKeyAlias=capstone-firewall',
    '-o','PasswordAuthentication=no','-o','KbdInteractiveAuthentication=no',
    '-o','ForwardAgent=no','-o','ConnectTimeout=20','-o','ServerAliveInterval=15',
    '-o','ExitOnForwardFailure=yes','-N',
    '-L','127.0.0.1:16379:10.20.10.10:6379',
    '-L','127.0.0.1:27018:10.20.10.10:27017',"capstone-team@$RelayHost")
& ssh.exe @sshArgs
if($LASTEXITCODE -ne 0){throw 'Tunnel closed or could not connect. Check endpoint expiry and public-key enrollment.'}
