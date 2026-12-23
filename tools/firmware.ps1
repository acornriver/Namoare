$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Check-NamoareExit { if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE)" } }
if (!(Test-Path '.venv\Scripts\python.exe')) {
    uv venv --python 3.12 .venv
    Check-NamoareExit
}
if (!(Test-Path '.venv\Scripts\pio.exe')) {
    uv pip install --python .venv/Scripts/python.exe platformio
    Check-NamoareExit
}
$pio=(Resolve-Path '.venv\Scripts\pio.exe').Path
& $pio run -e beacon -e headset -e headset2
Check-NamoareExit
& $pio run -d namsan/field/radio -e beacon1 -e fan11 -e receiver11 -e receiver12
Check-NamoareExit
