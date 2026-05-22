@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   棒球投手测评 - 正在启动...
echo ========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    echo 下载: https://www.python.org/downloads/
    echo 安装时勾选 "Add python.exe to PATH"
    pause
    exit /b 1
)

echo 正在检查依赖...
python -m pip install -r requirements.txt -q
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

echo.
python run_web.py
if errorlevel 1 (
    echo.
    echo [错误] 服务启动失败，请查看上方报错信息
    pause
    exit /b 1
)

pause
