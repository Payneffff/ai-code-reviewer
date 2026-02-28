# Scripts 工具集

本目录包含 AI Code Reviewer 项目的维护、诊断和管理脚本。

## 📁 目录结构

```
scripts/
├── setup/              # 初始化和设置脚本
├── maintenance/        # 维护和升级脚本
├── debug/              # 调试和诊断工具
├── restore/            # 数据恢复工具
└── README.md           # 本文档
```

---

## 🚀 初始化脚本 (setup/)

### generate_secrets.py
**用途**：生成 JWT 密钥和其他安全密钥

**使用场景**：
- 首次部署时生成密钥
- 密钥泄露时重新生成

**命令**：
```bash
uv run python scripts/setup/generate_secrets.py
```

**输出**：
- `JWT_SECRET_KEY` - JWT 认证密钥
- 自动更新到 `config/.env`

---

### check_env.py
**用途**：检查环境配置是否完整

**使用场景**：
- 部署前验证配置
- 故障排查时检查环境

**命令**：
```bash
uv run python scripts/setup/check_env.py
```

**检查项**：
- 环境变量是否存在
- Ollama 服务是否可用
- MySQL 连接是否正常
- GitLab 访问令是否有效

---

### create_mysql_database.py
**用途**：创建 MySQL 数据库和表结构

**使用场景**：
- 首次部署时初始化数据库
- 重新初始化数据库（⚠️ 会删除现有数据）

**命令**：
```bash
uv run python scripts/setup/create_mysql_database.py
```

**⚠️ 警告**：
- 此脚本会删除现有数据库并重新创建
- 仅用于开发/测试环境

---

## 🔧 维护脚本 (maintenance/)

### upgrade_dependencies.py
**用途**：升级 Python 依赖包

**使用场景**：
- 定期更新依赖到最新版本
- 修复安全漏洞

**命令**：
```bash
uv run python scripts/maintenance/upgrade_dependencies.py
```

**功能**：
- 更新 `requirements.txt` 中的包
- 兼容性检查

---

## 🐛 调试工具 (debug/)

### check_issues.py
**用途**：检查问题列表数据状态

**使用场景**：
- 问题列表无数据时排查
- 验证数据库记录

**命令**：
```bash
uv run python scripts/debug/check_issues.py
```

**输出**：
- `review_issues` 表记录数
- `mr_review_log` 表记录数
- `push_review_log` 表记录数
- 最近的审查记录

---

## ⚠️ 危险工具 (restore/)

### restore_review_issues.py
**用途**：从备份恢复问题记录

**使用场景**：
- 误删除数据后恢复
- 数据迁移时使用

**命令**：
```bash
uv run python scripts/restore/restore_review_issues.py <backup_file>
```

**⚠️ 警告**：
- 仅用于紧急恢复
- 使用前请备份数据库

---

## 🛠️ 诊断工具

### diagnose_gitlab_api.py
**用途**：诊断 GitLab API 连接问题

**使用场景**：
- Webhook 连接失败时排查
- GitLab API 调用异常时检查

**命令**：
```bash
uv run python scripts/diagnose_gitlab_api.py
```

**检查项**：
- GitLab 连接状态
- Access Token 有效性
- 权限范围检查

---

## 🗑️ 数据清理工具

### clear_production_data.py
**用途**：清理生产环境数据

**使用场景**：
- 测试后清理数据
- 重置系统状态

**命令**：
```bash
uv run python scripts/clear_production_data.py
```

**⚠️ 警告**：
- 此脚本会删除所有数据
- 仅用于开发/测试环境
- 生产环境禁止使用

---

## 📝 脚本开发规范

### 命名规范

- 文件名：小写字母 + 下划线，如 `check_env.py`
- 函数名：小写字母 + 下划线，如 `check_database()`
- 类名：大驼峰，如 `DatabaseChecker`

### 脚本结构

每个脚本应包含：

1. **文档字符串**：说明用途、参数、使用场景
2. **安全检查**：环境验证、权限检查
3. **错误处理**：异常捕获和用户友好提示
4. **日志记录**：重要操作的日志输出

### 模板

```python
#!/usr/bin/env python3
"""
脚本用途说明

详细描述脚本的功能和使用场景。

使用方法:
    python script_name.py [options]

作者: AI Code Reviewer
日期: 2026-02-28
"""

import sys
import logging

logger = logging.getLogger(__name__)

def main():
    """主函数"""
    try:
        # 脚本逻辑
        pass
    except Exception as e:
        logger.error(f"脚本执行失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

---

## 🔍 快速参考

### 故障排查流程

1. **检查环境配置**
   ```bash
   uv run python scripts/setup/check_env.py
   ```

2. **检查数据库状态**
   ```bash
   uv run python scripts/debug/check_issues.py
   ```

3. **诊断 GitLab 连接**
   ```bash
   uv run python scripts/diagnose_gitlab_api.py
   ```

### 维护任务

| 任务 | 脚本 | 频率 |
|------|------|------|
| 升级依赖 | `maintenance/upgrade_dependencies.py` | 每月 |
| 环境检查 | `setup/check_env.py` | 每次部署前 |
| 数据清理 | `clear_production_data.py` | 仅测试环境 |

---

## ⚡ 最佳实践

1. **运行前检查**
   - 确认当前环境（开发/生产）
   - 备份重要数据
   - 在测试环境先验证

2. **日志记录**
   - 所有脚本都应输出日志
   - 重要操作前/后都应记录

3. **错误处理**
   - 不要静默失败
   - 提供清晰的错误信息
   - 适当的退出码

4. **安全第一**
   - 危险操作需要二次确认
   - 敏感数据不要记录到日志
   - 使用参数化查询防止注入

---

## 📞 获取帮助

如果脚本执行遇到问题：

1. 查看脚本内的文档字符串
2. 检查 `config/.env` 配置
3. 查看日志文件 `logs/code_review.log`
4. 参考项目主文档：[README.md](../README.md)
