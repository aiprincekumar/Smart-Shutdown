@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0.."

echo [1/1] Compiling smart_shutdown.py with Nuitka (64-bit standalone, LTO)...
set "PYTHON_BIN=python"
if exist ".venv\Scripts\python.exe" set "PYTHON_BIN=.venv\Scripts\python.exe"
"%PYTHON_BIN%" -m nuitka ^
  --standalone ^
  --windows-console-mode=disable ^
  --lto=yes ^
  --jobs=%NUMBER_OF_PROCESSORS% ^
  --enable-plugin=anti-bloat ^
  --enable-plugin=tk-inter ^
  --noinclude-pytest-mode=nofollow ^
  --noinclude-setuptools-mode=nofollow ^
  --nofollow-import-to=unittest,test,pytest,_pytest,doctest,pdb,pdbpp,setuptools,pip,distutils,pkg_resources,email.mime,http.server,xmlrpc,pydoc ^
  --python-flag=no_docstrings ^
  --include-data-files=assets\smart_shutdown.ico=assets\smart_shutdown.ico ^
  --include-package-data=PyLibreHardwareMonitorLib ^
  --output-dir=dist ^
  --output-filename=SmartShutdown.exe ^
  --windows-icon-from-ico=assets\smart_shutdown.ico ^
  --remove-output ^
  smart_shutdown.py

if errorlevel 1 (
    echo [ERROR] Nuitka build failed with exit code %errorlevel%.
    exit /b %errorlevel%
)

if exist ".venv\Lib\site-packages\PyLibreHardwareMonitorLib\dll" (
    echo [2/2] Copying PyLibreHardwareMonitorLib hardware DLLs...
    xcopy /E /I /Y ".venv\Lib\site-packages\PyLibreHardwareMonitorLib\dll" "dist\smart_shutdown.dist\PyLibreHardwareMonitorLib\dll" >nul
)

echo [DONE] Build completed successfully.
endlocal
