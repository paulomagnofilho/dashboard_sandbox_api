@echo off
setlocal
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
echo Atualizando o painel a partir da planilha salva...
echo.
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" -c "import openpyxl" >nul 2>&1
    if not errorlevel 1 (
        "%~dp0.venv\Scripts\python.exe" "%~dp0atualizar_painel.py"
        goto resultado
    )
)
py -3 -c "import openpyxl" >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0atualizar_painel.py"
    goto resultado
)
python -c "import openpyxl" >nul 2>&1
if not errorlevel 1 (
    python "%~dp0atualizar_painel.py"
    goto resultado
)
echo Python com openpyxl nao foi localizado neste computador.
echo O painel anterior foi preservado.
echo.
pause
exit /b 1

:resultado
if errorlevel 1 (
    echo.
    pause
    exit /b 1
)
echo.
echo Abra o HTML ou pressione Ctrl+R se o painel ja estiver aberto.
pause

