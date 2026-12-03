# Keep this foreground SSH connection open while using the clients.
$ErrorActionPreference = 'Stop'
Write-Host 'Opening loopback-only tunnels: Redis 127.0.0.1:16379, MongoDB 127.0.0.1:27018'
Write-Host 'Credentials: F:\Capstone-DMZ-Lab\private\simulator-client.json'
Write-Host 'Keep this terminal open. Press Ctrl+C to close the tunnels.'
& ssh.exe -F 'F:\Capstone-DMZ-Lab\private\ssh-config' -o ExitOnForwardFailure=yes -N `
    -L '127.0.0.1:16379:10.20.10.10:6379' `
    -L '127.0.0.1:27018:10.20.10.10:27017' capstone-firewall
if ($LASTEXITCODE -ne 0) { throw 'SSH tunnel closed or could not be opened.' }
