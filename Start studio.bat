@echo off
cd /d "%~dp0"
if not exist "tools\node\node.exe" call setup.bat
set "PATH=%~dp0tools\node;%PATH%"
title Animated video studio
node --env-file-if-exists=.env src/web.mjs
pause
