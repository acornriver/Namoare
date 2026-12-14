param([switch]$Mcp,[switch]$Git,[switch]$Firmware,[switch]$KiCad)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
function Test-LastCommand { if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE)" } }
if ($Git -and !(Test-Path .git)) {
  git init -b main
  Test-LastCommand
}
if ($Mcp) {
  $server=(Resolve-Path tools/namoare.mjs).Path
  codex mcp add namoare -- node $server
  Test-LastCommand
}
if ($KiCad) {
  winget install --exact --id KiCad.KiCad --source winget
  Test-LastCommand
}
if ($Firmware) {
  if (!(Test-Path .venv/Scripts/python.exe)) {
    uv venv --python 3.12 .venv
    Test-LastCommand
  }
  uv pip install --python .venv/Scripts/python.exe platformio
  Test-LastCommand
  & .\.venv\Scripts\pio.exe run -e beacon -e headset -e headset2
  Test-LastCommand
}
if ($Mcp -eq $false) { Write-Host "Project MCP launcher: .\NAMOARE-Codex.ps1" }
node tools/test.mjs
Test-LastCommand

