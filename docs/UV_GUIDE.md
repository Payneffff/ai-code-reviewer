# UV 包管理器使用指南

## 概述

uv 是一个极速的 Python 包管理器，由 Astral 开发（Ruff 的同一个团队），比 pip 快 10-100 倍。

**项目已完全迁移至 uv**，所有依赖管理、环境管理、脚本执行均使用 uv。

---

## 安装 uv

### Linux / macOS

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 验证安装

```bash
uv --version
```

---

## 常用命令

### 依赖管理

```bash
# 同步依赖（安装 pyproject.toml 中的所有依赖）
uv sync

# 同步开发依赖
uv sync --group dev

# 同步测试依赖
uv sync --group test

# 同步所有依赖组
uv sync --all-groups
```

### 添加依赖

```bash
# 添加生产依赖
uv add package-name

# 添加开发依赖
uv add --dev package-name

# 添加特定版本
uv add package-name==1.0.0

# 添加到特定依赖组
uv add --group test pytest
```

### 升级依赖

```bash
# 升级所有依赖
uv sync --upgrade

# 升级特定包
uv lock --upgrade-package package-name

# 升级到最新版本
uv sync --upgrade-package package-name
```

### 移除依赖

```bash
# 移除依赖
uv remove package-name
```

---

## 运行脚本

### 基本用法

```bash
# 运行 Python 脚本
uv run python script.py

# 运行测试
uv run pytest

# 运行开发服务器
uv run python main.py

# 运行特定命令
uv run ruff check .
uv run ruff format .
```

### 与常用工具集成

```bash
# pytest
uv run pytest tests/
uv run pytest tests/ -v --cov=src

# ruff
uv run ruff check src/
uv run ruff format src/

# FastAPI 启动
uv run uvicorn app:app --reload
```

---

## 依赖组 (Dependency Groups)

项目配置了以下依赖组：

### production (默认)

生产环境依赖，包括：
- FastAPI、Uvicorn
- LLM 客户端
- 数据库驱动
- 其他核心依赖

### dev

开发工具依赖：
- ruff（代码检查和格式化）

### test

测试依赖：
- pytest
- pytest-cov
- pytest-asyncio

---

## 项目文件说明

### pyproject.toml

项目配置文件，定义了：
- 项目元数据
- 依赖列表
- 工具配置（ruff 等）

**重要**：所有依赖变更都应修改 `pyproject.toml`。

### uv.lock

依赖锁文件，自动生成，**不应手动编辑**。

确保所有环境使用完全相同的依赖版本。

---

**运行脚本：**

```bash
# 旧方式 (pip + venv)
source venv/bin/activate  # Linux/macOS
# 或 venv\Scripts\activate  # Windows
python script.py

# 新方式 (uv)
uv run python script.py
```

---

## 环境管理

uv 自动管理虚拟环境，无需手动创建。

### 虚拟环境位置

默认在 `.venv` 目录，可通过环境变量 `UV_VIRTUAL_ENV` 自定义。

### 清理环境

```bash
# 删除虚拟环境
rm -rf .venv

# 重新创建
uv sync
```

---

## 性能优化

### 使用缓存

uv 自动缓存下载的包和构建的 wheel，显著提升重复安装速度。

### 并行安装

uv 自动并行安装依赖，充分利用多核 CPU。

### 镜像源配置

```bash
# 使用国内镜像
export UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple/
```

或创建 `.uvrc` 配置文件：

```ini
preferred-packages = ["fastapi", "uvicorn"]
index-url = "https://pypi.tuna.tsinghua.edu.cn/simple/"
```

---

## 常见问题

### Q: uv 快吗？

A: 非常快！uv 比传统的包管理方式快 **10-100 倍**，得益于并行安装和优化的缓存机制。

### Q: 如何添加新依赖？

A: 使用 `uv add package-name`。它会自动更新 `pyproject.toml` 和 `uv.lock`。

### Q: 如何升级依赖？

A: 使用 `uv sync --upgrade` 升级所有依赖，或 `uv lock --upgrade-package package-name` 升级特定包。

### Q: 虚拟环境在哪？

A: uv 自动在 `.venv` 目录管理虚拟环境，无需手动创建。

---

## IDE 集成

### VS Code

创建 `.vscode/settings.json`：

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/Scripts/python.exe",
  "python.terminal.activateEnvironment": false,
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": false,
  "python.linting.ruffEnabled": true
}
```

### PyCharm

1. Settings → Project → Python Interpreter
2. 选择 `.venv` 中的解释器
3. Tools → External Tools → 添加 "uv run" 工具

---

## 相关资源

- **uv 官方文档**: https://docs.astral.sh/uv/
- **uv GitHub**: https://github.com/astral-sh/uv
- **项目主 README**: [README.md](../README.md)
- **项目开发指南**: [CLAUDE.md](../CLAUDE.md)

---

**最后更新**: 2026-02-13
**维护者**: AI Code Reviewer Team
