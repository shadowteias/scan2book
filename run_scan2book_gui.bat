@echo off
setlocal
set "BASE=%~dp0"
set "GUIEXE=%BASE%runtime\Scripts\scan2book-gui.exe"
set "PYW=%BASE%runtime\Scripts\pythonw.exe"
if exist "%GUIEXE%" (
  "%GUIEXE%"
  exit /b %errorlevel%
)
if not exist "%PYW%" (
  echo Bundled runtime not found.
  echo Expected one of:
  echo   %GUIEXE%
  echo   %PYW%
  pause
  exit /b 1
)
"%PYW%" -m scan2book.gui
