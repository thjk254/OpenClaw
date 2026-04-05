# OpenClaw

全能王  我的员工

## 安装（Windows）

1. 在仓库根目录打开 PowerShell 或 CMD。
2. 运行下面任一脚本来创建虚拟环境并安装依赖：

- Windows CMD（双击或运行）： `setup_env.bat`
- PowerShell：在 PowerShell 中运行 `.
setup_env.ps1`（如有权限限制，请先运行 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`）

3. 激活虚拟环境：

- CMD: `.\.venv\Scripts\activate.bat`
- PowerShell: `.\.venv\Scripts\Activate.ps1`

依赖请写入 `requirements.txt`，每行一个包。
