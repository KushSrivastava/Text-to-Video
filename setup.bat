@echo off
cd /d "%~dp0"
if not exist "tools\node\node.exe" (
  echo Downloading Node.js
  if not exist tools mkdir tools
  curl.exe -fL -sS --retry 5 -o tools\node.zip https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip || goto failed
  certutil -hashfile tools\node.zip SHA256 | findstr /i 97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc >nul || (del tools\node.zip & echo The Node.js download was damaged. & goto failed)
  tar -xf tools\node.zip -C tools || goto failed
  move tools\node-v24.24.0-win-x64 tools\node >nul || goto failed
  del tools\node.zip
)
set "PATH=%~dp0tools\node;%PATH%"
call npm ci --no-fund --no-audit || goto failed
node scripts\setup.mjs %* || goto failed
echo.
echo Setup is finished. Double-click "Start studio.bat" to make a video.
pause
exit /b 0
:failed
echo.
echo Setup did not finish. Check the internet connection and run setup.bat again.
pause
exit /b 1