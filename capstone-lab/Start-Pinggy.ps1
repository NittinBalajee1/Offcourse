# Manual publication only. No auto-reconnect or paid account is used.
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    python '.\test_team_restrictions.py'
    if($LASTEXITCODE -ne 0){throw 'SSH restriction checks failed'}
    python '.\test_simulators.py' --tunnel-config 'F:\Capstone-DMZ-Lab\private\team-ssh-config' --tunnel-host capstone-team-local
    if($LASTEXITCODE -ne 0){throw 'Local simulator precheck failed'}
    python '.\pin_pinggy.py'
    if($LASTEXITCODE -ne 0){throw 'Pinggy host-key pin failed'}
    python '.\pinggy_relay.py' start
    if($LASTEXITCODE -ne 0){throw 'Relay did not start'}
    python '.\test_simulators.py' --tunnel-config 'F:\Capstone-DMZ-Lab\private\team-public-ssh-config' --tunnel-host capstone-team-public
    if($LASTEXITCODE -ne 0){python '.\pinggy_relay.py' stop; throw 'Public test failed; relay stopped'}
    $file=Join-Path $PSScriptRoot 'relay-status.json'
    $status=Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
    $status | Add-Member -NotePropertyName public_circuit_verified -NotePropertyValue $true -Force
    $status | ConvertTo-Json | Set-Content -LiteralPath $file -Encoding utf8
    $runtimePy='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1111-570-0_26.1111.570.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
    if(Test-Path -LiteralPath $runtimePy){
        & $runtimePy '.\build_access_guide.py'
        if($LASTEXITCODE -ne 0){throw 'Guide refresh failed; verify the PDF before sharing'}
    }else{Write-Host 'Refresh the access guide with a Python environment containing ReportLab before sharing it.'}
} finally {Pop-Location}
