# 🔧 故障排除指南

> 常见问题的诊断和解决方案

---

## 📋 目录

- [GitLab API 相关问题](#gitlab-api-相关问题)
- [对话审查问题](#对话审查问题)
- [数据库问题](#数据库问题)
- [LLM 相关问题](#llm-相关问题)

---

## GitLab API 相关问题

### 问题：提交有改动但无法获取代码变更

**症状**：
- AI 返回"未获取到代码变更数据"
- 但 GitLab Web 界面显示该提交确实有代码变更

**原因**：

1. **`gitlab_project_id` 为 `None`**
   - 数据库中项目记录的 `gitlab_project_id` 字段为空
   - 导致使用 URL 编码路径而非数字 ID 调用 API
   - 某些 GitLab API 端点对 URL 编码路径支持不完整

2. **GitLab API 限制**
   - 某些提交类型（如 merge commit）不返回完整 diffs
   - 大文件/二进制文件可能不返回 diff 内容
   - GitLab API 配置可能限制 diff 大小

**解决方案**：

1. **运行诊断工具**（推荐）：
   ```bash
   uv run python scripts/diagnose_gitlab_api.py \
     "http://192.168.10.10:3380/portal/portal-mms-biz" \
     "12383402f02922f0e8ee0020cfaa96453ebcc0df"
   ```

   诊断工具会：
   - 测试 GitLab API 连接
   - 查找项目的数字 ID
   - 测试提交 API 是否返回 diffs
   - 给出数据库修复建议

2. **手动更新数据库**：
   ```sql
   UPDATE projects
   SET gitlab_project_id = <GitLab项目数字ID>
   WHERE id = <项目ID>;
   ```

3. **触发 Webhook 自动更新**：
   - 在 GitLab 项目中进行一次 push 或创建 MR
   - Webhook 会自动更新 `gitlab_project_id`

4. **查看 Web UI**：
   - 当 AI 提示"未获取到详细 diff 内容"但显示 stats 时
   - 点击 AI 返回的 Web URL 查看完整变更

**相关文件**：
- [src/service/git_service.py](../src/service/git_service.py) - GitLab API 调用封装
- [scripts/diagnose_gitlab_api.py](../scripts/diagnose_gitlab_api.py) - 诊断工具

---

### 问题：GitLab API 返回 404/502 错误

**症状**：
- `404 Project Not Found`
- `502 Bad Gateway`

**解决方案**：

1. **检查 GitLab 服务状态**：
   ```bash
   curl -I http://your-gitlab-url/api/v4/version
   ```

2. **验证环境变量**：
   ```bash
   echo $GITLAB_URL
   echo $GITLAB_ACCESS_TOKEN
   ```

3. **检查 token 权限**：
   - Token 应有 `api`、`read_repository` 权限
   - 在 GitLab User Settings → Access Tokens 中重新生成

---

### 问题：获取文件内容失败 (404)

**症状**：
```
❌ 文件不存在(404)
项目ID: xxx
分支: dev
文件路径: src/file.py
```

**可能原因**：

1. 文件路径编码问题
2. 分支不正确
3. 文件在该分支中确实不存在

**解决方案**：

1. 使用 `get_file_tree` 确认文件存在
2. 检查分支名称是否正确
3. 在 GitLab Web 界面确认文件路径

---

## 对话审查问题

### 问题：AI 达到最大迭代次数

**症状**：
- AI 连续调用工具后停止
- 前端显示"达到最大探索深度"

**原因**：
- AI 在目录结构中连续探索（如：src → src/api → src/api/routes）
- 达到工具调用次数限制（默认 10 次）

**解决方案**（已实施）：

1. **增加迭代次数限制**：5 → 10
2. **在 80% 阈值时记录警告日志**
3. **达到限制时返回友好提示**
4. **提示词中添加"避免过度探索"指南**

**用户操作**：
- 收到提示后，具体指定要查看的文件或提交
- 例如："查看 src/utils/code_reviewer.py 的代码"

---

### 问题：AI 回复过于简略

**症状**：
- AI 只返回简单的"OK"或"已查看"
- 没有主动分析或延伸

**解决方案**（已实施）：

1. **优化提示词** - 添加"主动探索指南"：
   - 展示文件后主动检查（函数长度、注释、命名规范）
   - 获取提交后主动分析（提交频率、质量趋势）

2. **启用主动探索模式**：
   - 用户提问后主动延伸
   - 工具调用后主动总结

**相关文件**：
- [config/prompt_templates.yml](../config/prompt_templates.yml) - 提示词配置
- [src/service/chat_review_service.py](../src/service/chat_review_service.py) - 对话审查服务

---

## 数据库问题

### 问题：gitlab_project_id 为 None

**症状**：
```python
# 查看数据库
SELECT id, name, gitlab_project_id FROM projects;
# 结果: 1, 'Portal Mms Biz', NULL
```

**影响**：
- GitLab API 调用使用 URL 编码路径
- 某些 API 端点可能不工作

**解决方案**：

```sql
-- 方法1: 手动更新
UPDATE projects
SET gitlab_project_id = <从GitLab获取的数字ID>
WHERE id = 1;

-- 方法2: 通过 Webhook 自动更新
-- 在 GitLab 中进行一次 push，webhook 会自动更新此字段
```

**预防**：
- 新项目会通过 webhook 自动设置此字段
- 定期检查并更新老项目

---

## LLM 相关问题

### 问题：OpenAI 兼容 LLM 服务连接失败

**症状**：
```
Error: Connection error to LLM service
```

**解决方案**：

1. **检查目标服务是否可访问**：
   ```bash
   # 智谱
   curl https://open.bigmodel.cn/api/paas/v4/models

   # llama.cpp
   curl http://127.0.0.1:8080/v1/models
   ```

2. **验证配置**：
   ```bash
   # .env 文件
   LLM_PROVIDER=openai
   LLM_BACKEND=zhipu
   LLM_API_BASE_URL=https://open.bigmodel.cn/api/paas/v4
   LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
   LLM_MODEL=glm-4.7-flash
   LLM_API_KEY=your_glm_api_key_here
   LLM_ENABLE_THINKING=false
   ```

3. **如果使用 llama.cpp，检查本地模型服务与模型名**：
   ```bash
   curl http://127.0.0.1:8080/v1/models
   ```

---

### 问题：AI 审查结果不准确

**症状**：
- AI 报告误报
- 遗漏明显的问题

**解决方案**：

1. **使用智能策略系统**：
   - 标记误报：`POST /api/issues/{id}/false-positive`
   - 创建自定义规则
   - AI 会自动学习避免重复误报

2. **优化提示词**：
   - 在管理后台配置项目上下文（language、architecture）
   - 添加自定义提示词

3. **调整模型**：
   - 在 `glm-4.7-flash`、`Qwen3.5`、`Gemma4` 之间切换对比

**相关文档**：
- [智能策略系统指南](guides/strategy-system.md)

---

## 诊断工具

### GitLab API 诊断

```bash
# 使用方法
uv run python scripts/diagnose_gitlab_api.py <项目URL> <提交SHA>

# 示例
uv run python scripts/diagnose_gitlab_api.py \
  "http://192.168.10.10:3380/portal/portal-mms-biz" \
  "12383402f02922f0e8ee0020cfaa96453ebcc0df"
```

**功能**：
- 测试 GitLab API 连接
- 查找项目数字 ID
- 对比使用 URL 路径 vs 数字 ID 的差异
- 诊断提交 diff API 行为

### 对话审查工具测试

```bash
# 测试所有对话审查工具
uv run python scripts/test_tools.py
```

**功能**：
- 测试 get_commits
- 测试 get_commit_diff
- 测试 get_file_tree
- 测试 get_branches
- 测试 compare_branches

---

## 获取帮助

如果以上解决方案无法解决问题：

1. 📖 查看 [主 README](../README.md#常见问题faq)
2. 🐛 [提交 Issue](https://github.com/Payneffff/ai-code-reviewer/issues)
3. 💬 [讨论区](https://github.com/Payneffff/ai-code-reviewer/discussions)

**提交 Issue 时请提供**：
- 错误日志（`logs/code_review.log`）
- GitLab 版本
- 数据库版本
- 环境变量配置（脱敏后）
- 重现步骤

---

**最后更新**: 2026-02-27
