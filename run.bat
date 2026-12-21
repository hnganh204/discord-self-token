@echo off
setlocal
cd /d "%~dp0"

set "PY_CMD=python"
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo Khong tim thay Python 3.10+. Hay cai Python truoc khi chay tu source.
        pause
        exit /b 1
    )
    set "PY_CMD=py -3"
)

%PY_CMD% -c "import Crypto" >nul 2>nul
if errorlevel 1 (
    echo Dang cai pycryptodome...
    %PY_CMD% -m pip install --quiet pycryptodome
)

if /i "%~1"=="--gui" (
    %PY_CMD% -c "import PySide6" >nul 2>nul
    if errorlevel 1 (
        %PY_CMD% -c "import PyQt6" >nul 2>nul
        if errorlevel 1 (
            echo Dang cai PySide6...
            %PY_CMD% -m pip install --quiet PySide6
        )
    )
    %PY_CMD% gui.py
    endlocal
    exit /b %errorlevel%
)

%PY_CMD% get_own_token.py %*
pause
endlocal
