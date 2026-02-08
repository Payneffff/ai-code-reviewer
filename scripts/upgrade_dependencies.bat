@echo off
REM 依赖升级脚本 (Windows)
REM 用途：升级 Python 依赖到最新版本
REM 使用方法：scripts\upgrade_dependencies.bat

setlocal enabledelayedexpansion

echo ================================================
echo   Easy-AI-CodeReview 依赖升级脚本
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
    echo    要求: Python ^= 3.10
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
        echo    要求: Python ^= 3.10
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

REM 创建虚拟环境（如果不存在）
if not exist "venv" (
    echo 📦 创建虚拟环境...
    python -m venv venv
    echo ✅ 虚拟环境创建成功
) else (
    echo 📦 虚拟环境已存在
)
echo.

REM 激活虚拟环境
echo 🔄 激活虚拟环境...
call venv\Scripts\activate.bat
echo ✅ 虚拟环境已激活
echo.

REM 备份当前依赖
echo 💾 备份当前依赖列表...
if exist "requirements.lock" (
    copy /Y requirements.lock requirements.lock.backup >nul
    echo ✅ 已备份到 requirements.lock.backup
) else (
    pip freeze > requirements.lock.backup
    echo ✅ 已保存当前依赖到 requirements.lock.backup
)
echo.

REM 升级 pip
echo ⬆️  升级 pip...
python -m pip install --upgrade pip
echo ✅ pip 已升级到最新版本
echo.

REM 升级依赖
echo 📦 升级项目依赖...
echo 这可能需要几分钟时间，请耐心等待...
echo.

pip install --upgrade -r requirements.txt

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

REM 生成新的依赖锁文件
echo 🔒 生成依赖锁文件...
pip freeze > requirements.lock
echo ✅ 已生成 requirements.lock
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
echo   1. 运行测试: python scripts\test_dependencies.py
echo   2. 启动服务: python main.py
echo.
echo 如果有问题，可以恢复备份：
echo   pip install -r requirements.lock.backup
echo.
pause
