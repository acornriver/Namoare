$ErrorActionPreference = 'Stop'
$server = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'tools/namoare.mjs')).Path.Replace('\','/')
$config = "mcp_servers.namoare={command='node',args=['" + $server + "'],enabled=true}"
Push-Location -LiteralPath $PSScriptRoot
try {
  & codex -c $config @args
  if ($LASTEXITCODE -ne 0) { throw "Codex exited with code $LASTEXITCODE" }
} finally { Pop-Location }
