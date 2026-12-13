@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ERRORLEVEL="
set "DIR=%~dp0"
if exist "%DIR%python.path" goto configured

where py >nul 2>&1
if errorlevel 1 goto fallback
py -3 "%DIR%nb_host.py" %*
exit /b %ERRORLEVEL%

:fallback
python "%DIR%nb_host.py" %*
exit /b %ERRORLEVEL%

:configured
set "NB_PY="
set /p NB_PY=<"%DIR%python.path"
if not defined NB_PY goto invalid
"%NB_PY%" "%DIR%nb_host.py" %*
exit /b %ERRORLEVEL%

:invalid
>&2 echo NiusBurner: could not read an interpreter from python.path
exit /b 1
