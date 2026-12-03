$ErrorActionPreference='Stop'
$Host.UI.RawUI.WindowTitle='Capstone database simulators'
$viewer=Join-Path $PSScriptRoot 'open_databases.py'
& python.exe -i $viewer
