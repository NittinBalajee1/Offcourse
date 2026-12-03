# Export only simulator data, never its account configuration or private keys.
$ErrorActionPreference = 'Stop'
$destination = Join-Path $PSScriptRoot 'synthetic-data'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
foreach ($engine in @('mongo','redis')) {
    $data = & ssh.exe -F 'F:\Capstone-DMZ-Lab\private\ssh-config' capstone-dmz "sudo -n cat /var/lib/capstone-$engine/state.json"
    if ($LASTEXITCODE -ne 0) { throw "Could not export $engine data" }
    $data | ConvertFrom-Json | Out-Null
    $data | Set-Content -LiteralPath (Join-Path $destination "$engine-state.json") -Encoding utf8
}
Write-Host 'Exported synthetic data to the OneDrive project folder. No credentials exported.'
python (Join-Path $PSScriptRoot 'decode_exports.py')
if ($LASTEXITCODE -ne 0) { throw 'Readable snapshot generation failed; raw exports were preserved.' }
