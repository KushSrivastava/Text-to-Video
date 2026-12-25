@echo off
set "PATH=%~dp0tools\node;%PATH%"
if "%~1"=="mcp" (cd /d "%~dp0" & node --env-file-if-exists=.env src/server.mjs) else node --env-file-if-exists="%~dp0.env" "%~dp0src\cli.mjs" %*
