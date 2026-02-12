@echo off
REM 依赖升级脚本 (Windows)
REM 用途：使用 uv 升级 Python 依赖到最新版本
REM 使用方法：scripts\upgrade_dependencies.bat

setlocal enabledelayedexpansion

echo ================================================
echo   AI Code Reviewer 依赖升级脚本 (uv)
echo ================================================
echo.

REM 检查 Python 版本
echo 🔍 检查 Python 版本...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 Python！
    echo    请先安装 Python 3.10 或更高版本
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo 当前 Python 版本: %PYTHON_VERSION%
echo.

REM 提取主版本号和次版本号
for /f "tokens=1,2 delims=." %%a in ("%PYTHON_VERSION%") do (
    set MAJOR=%%a
    set MINOR=%%b
)

REM 检查是否满足最低版本要求 (Python >= 3.10)
if %MAJOR% lss 3 (
    echo ❌ 错误: Python 版本过低！
    echo    要求: Python ^>= 3.10
    echo    当前: Python %PYTHON_VERSION%
    echo.
    echo 请升级 Python 版本：
    echo   - 推荐: Python 3.11 或 3.13
    echo   - 下载: https://www.python.org/downloads/
    pause
    exit /b 1
)

if %MAJOR% equ 3 (
    if %MINOR% lss 10 (
        echo ❌ 错误: Python 版本过低！
        echo    要求: Python ^>= 3.10
        echo    当前: Python %PYTHON_VERSION%
        echo.
        echo 请升级 Python 版本：
        echo   - 推荐: Python 3.11 或 3.13
        echo   - 下载: https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

echo ✅ Python 版本符合要求
echo.

REM 检查 uv 是否已安装
echo 🔍 检查 uv 包管理器...
uv --version >nul 2>&1
if errorlevel 1 (
    echo ❌ uv 未安装！
    echo.
    echo 请安装 uv 包管理器：
    echo   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('uv --version') do set UV_VERSION=%%i
echo ✅ uv 已安装: %UV_VERSION%
echo.

REM 备份当前依赖
echo 💾 备份当前依赖列表...
if exist "uv.lock" (
    copy /Y uv.lock uv.lock.backup >nul
    echo ✅ 已备份到 uv.lock.backup
) else (
    echo ✅ 无需备份（uv.lock 不存在）
)
echo.

REM 升级依赖
echo 📦 升级项目依赖...
echo 这可能需要几分钟时间，请耐心等待...
echo.

uv sync --upgrade

if errorlevel 1 (
    echo.
    echo ❌ 依赖升级失败！
    echo 请查看错误信息，可能需要手动解决冲突
    pause
    exit /b 1
)

echo.
echo ✅ 依赖升级成功！
echo.

REM 验证关键依赖
echo 🔍 验证关键依赖...
python -c "import fastapi; import uvicorn; import openai; import pandas; print('✅ 所有关键依赖验证通过')"

if errorlevel 1 (
    echo.
    echo ❌ 部分依赖验证失败
    echo 请检查错误信息
    pause
    exit /b 1
)

echo.
echo ================================================
echo   🎉 依赖升级完成！
echo ================================================
echo.
echo 下一步：
echo   1. 运行测试: uv run pytest
echo   2. 启动服务: uv run python main.py
echo.
echo 如果有问题，可以恢复备份：
echo   copy uv.lock.backup uv.lock
echo   uv sync
echo.
pause
