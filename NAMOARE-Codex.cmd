@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "root=%CD:\=/%"
call codex.cmd -c "mcp_servers.namoare={command='node',args=['%root%/tools/namoare.mjs'],enabled=true}" %*
set "result=%errorlevel%"
popd
exit /b %result%
