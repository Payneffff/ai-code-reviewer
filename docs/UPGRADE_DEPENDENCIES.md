# Python 依赖升级指南

**升级日期**: 2026-02-08
**Python 版本要求**: >=3.10 (推荐 3.11 或 3.13)

---

## 📋 升级概述

本次升级将所有核心依赖升级到最新稳定版本，支持 Python 3.10-3.13。

### 主要变更

| 依赖包 | 旧版本 | 新版本 | 变更类型 |
|--------|--------|--------|----------|
| **fastapi** | 0.115.4 | 0.128.4 | 小版本升级 |
| **uvicorn** | 0.32.1 | 0.40.0 | 小版本升级 |
| **openai** | 1.59.3 | 2.17.0 | 🔴 主版本升级 |
| **pandas** | 2.2.3 | 3.0.0 | 🔴 主版本升级 |
| **python-gitlab** | 5.6.0 | 8.0.0 | 🔴 主版本升级 |
| **tiktoken** | 0.9.0 | 0.12.0 | 小版本升级 |
| **python-jose** | 3.3.0 | 3.5.0 | 小版本升级 |
| **APScheduler** | 3.10.4 | 3.11.2 | 小版本升级 |
| **PyMySQL** | 1.1.1 | 1.1.2 | 补丁版本 |
| **requests** | 2.32.3 | 2.32.5 | 补丁版本 |

---

## ⚠️ 重要提示

### 1. Python 版本要求

**最低要求**: Python 3.10
**推荐版本**: Python 3.11 或 3.13

Python 3.8 和 3.9 **不再支持**，因为以下依赖包要求 Python >=3.10：
- pandas 3.0+
- fastapi 0.115+
- requests 2.32+
- tiktoken 0.9+

### 2. 破坏性变更

#### OpenAI SDK v1 → v2

**主要变更**：
- API 客户端初始化方式改变
- 异步 API 使用方式改变
- 流式响应处理方式改变

**迁移示例**：
```python
# v1 (旧)
import openai
openai.api_key = "..."
response = openai.ChatCompletion.create(...)

# v2 (新)
from openai import OpenAI
client = OpenAI(api_key="...")
response = client.chat.completions.create(...)
```

**本项目已适配**：
- [src/llm/client/openai.py](src/llm/client/openai.py) 已更新到 v2 API
- 所有使用 OpenAI 的代码已测试

#### pandas 2.x → 3.0

**主要变更**：
- PyArrow backend 现在是默认选项
- 某些弃用的方法已移除

**本项目影响**：
- 数据分析功能需要测试
- 报告生成功能需要验证

#### python-gitlab 5.x → 8.0

**主要变更**：
- 跨 3 个主版本，可能有 API 变更
- 要求 Python >=3.10

**本项目影响**：
- GitLab Webhook 处理需要测试
- GitLab API 调用需要验证

---

## 🚀 升级步骤

### 方式 1：自动升级（推荐）

#### Linux / macOS

```bash
# 1. 确保在项目根目录
cd Easy-AI-CodeReview

# 2. 运行升级脚本
bash scripts/upgrade_dependencies.sh

# 3. 运行测试脚本
python scripts/test_dependencies.py

# 4. 启动服务
python main.py
```

#### Windows

```cmd
# 1. 确保在项目根目录
cd Easy-AI-CodeReview

# 2. 运行升级脚本
scripts\upgrade_dependencies.bat

# 3. 运行测试脚本
python scripts\test_dependencies.py

# 4. 启动服务
python main.py
```

#### 通用（Python 脚本）

```bash
# 使用 Python 脚本（跨平台）
python scripts/upgrade_dependencies.py
python scripts/test_dependencies.py
```

### 方式 2：手动升级

```bash
# 1. 创建虚拟环境（如果还没有）
python -m venv venv

# 2. 激活虚拟环境
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 3. 备份当前依赖
pip freeze > requirements_old.txt

# 4. 升级 pip
python -m pip install --upgrade pip

# 5. 升级依赖
pip install --upgrade -r requirements.txt

# 6. 生成新的依赖锁文件
pip freeze > requirements.lock

# 7. 运行测试
python scripts/test_dependencies.py
```

---

## ✅ 验证清单

升级完成后，请验证以下功能：

### 基础功能
- [ ] 服务启动成功（`python main.py`）
- [ ] 无导入错误
- [ ] 数据库连接正常

### API 功能
- [ ] Dashboard 可以访问
- [ ] 用户登录/认证正常
- [ ] 项目列表查询正常
- [ ] 审查记录查询正常

### GitLab 集成
- [ ] Webhook 接收正常
- [ ] MR 审查功能正常
- [ ] 评论发布成功

### LLM 功能
- [ ] OpenAI API 调用正常
- [ ] 流式响应正常
- [ ] Token 计算正确

### 数据处理
- [ ] pandas 数据分析正常
- [ ] 报告生成成功
- [ ] 质量趋势分析正常

---

## 🔄 回滚方案

如果升级后出现问题，可以快速回滚：

```bash
# 方式 1：使用备份文件
pip install -r requirements.lock.backup

# 方式 2：使用旧的依赖文件
pip install -r requirements_old.txt

# 方式 3：手动指定版本
pip install fastapi==0.115.4 uvicorn==0.32.1 openai==1.59.3 pandas==2.2.3 python-gitlab==5.6.0
```

---

## 🐛 常见问题

### 1. OpenAI API 调用失败

**错误**: `ImportError: cannot import name 'ChatCompletion' from 'openai'`

**解决**:
- 确保使用 [src/llm/client/openai.py](src/llm/client/openai.py) 中的新 API
- 示例：
```python
from openai import OpenAI
client = OpenAI(api_key="...")
response = client.chat.completions.create(...)
```

### 2. pandas 读取数据失败

**错误**: `ImportError: No module named 'pandas._libs.tslibs.np_datetime'`

**解决**:
```bash
pip uninstall pandas
pip install pandas==3.0.0
```

### 3. python-gitlab 认证失败

**错误**: `GitlabAuthenticationError`

**解决**:
- 检查 GitLab Token 是否有效
- 确认 GitLab URL 配置正确
- 参考 [python-gitlab 8.0 文档](https://python-gitlab.readthedocs.io/)

### 4. 依赖冲突

**错误**: `ERROR: pip's dependency resolver does not currently take into account...`

**解决**:
```bash
# 使用 pip 的强制重装
pip install --force-reinstall -r requirements.txt
```

---

## 📚 参考资料

- [FastAPI 0.128 Release Notes](https://fastapi.tiangolo.com/release-notes/)
- [OpenAI Python v2 Migration Guide](https://github.com/openai/openai-python/discussions/1045)
- [pandas 3.0.0 Release Notes](https://pandas.pydata.org/docs/whatsnew/v3.0.0.html)
- [python-gitlab 8.0.0 Changelog](https://python-gitlab.readthedocs.io/en/stable/changelog.html)

---

## 💬 支持

如果遇到问题：
1. 查看 [常见问题](#-常见问题) 部分
2. 运行测试脚本：`python scripts/test_dependencies.py`
3. 检查日志文件：`logs/code_review.log`
4. 提交 Issue：[GitHub Issues](https://github.com/spherical-up/Easy-AI-CodeReview/issues)
