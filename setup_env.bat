@echo off
REM 创建并激活 Windows 下的 Python 虚拟环境，然后安装依赖
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)
call .venv\Scripts\python -m pip install --upgrade pip
call .venv\Scripts\python -m pip install -r requirements.txt
echo Virtual environment created in .venv and dependencies installed (if any).
pause
