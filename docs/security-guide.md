# AI Code Reviewer 安全配置指南

## 目录

1. [密钥管理](#密钥管理)
2. [XSS 防护](#xss-防护)
3. [SQL 注入防护](#sql-注入防护)
4. [认证与授权](#认证与授权)
5. [Webhook 验证](#webhook-验证)
6. [日志安全](#日志安全)
7. [配置文件权限](#配置文件权限)

---

## 密钥管理

### 生成强密钥

**JWT 密钥：**
```bash
# 使用项目提供的脚本生成
python scripts/setup/generate_secrets.py

# 或手动生成（Python）
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**数据库密码：**
```bash
# 生成强密码（至少 16 位，包含大小写字母、数字、特殊字符）
python -c "import secrets; print(secrets.token_urlsafe(16))"
```

### 密钥存储规范

1. **使用环境变量**：所有密钥必须通过 `config/.env` 文件配置
2. **文件权限**：`config/.env` 文件权限应设置为 `600`（仅所有者可读写）
   ```bash
   chmod 600 config/.env
   ```

3. **版本控制**：`config/.env` 文件绝不能提交到 Git 仓库
   ```bash
   # 确保 .gitignore 包含以下条目
   config/.env
   .env
   ```

4. **定期轮换**：建议每 3-6 个月更换一次密钥

### 密钥更换流程

1. 生成新密钥
2. 更新 `config/.env` 文件
3. 重启服务
4. 验证功能正常
5. 撤销旧密钥（如适用）

---

## XSS 防护

### Markdown 渲染安全

项目使用 **DOMPurify** 对 Markdown 渲染内容进行清理，防止 XSS 攻击。

**实现位置：** `web/src/components/common/MarkdownRenderer.vue`

**关键代码：**
```javascript
import DOMPurify from 'dompurify'

const renderedContent = computed(() => {
  if (!props.content) return ''
  const rawHtml = md.render(props.content)
  return DOMPurify.sanitize(rawHtml)  // 清理 HTML
})
```

### XSS 防护最佳实践

1. **始终清理用户输入**：所有来自用户的内容（评论、描述等）都应经过清理
2. **使用 v-html 谨慎**：只在必要时使用 `v-html`，且必须配合 DOMPurify
3. **内容安全策略（CSP）**：建议在生产环境配置 CSP 头

**示例 CSP 配置（Nginx）：**
```nginx
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:;";
```

---

## SQL 注入防护

### 参数化查询

项目所有数据库查询都使用**参数化绑定**，有效防止 SQL 注入。

**后端实现（Python）：**
```python
# ✅ 安全：使用参数化查询
cursor.execute('''
    SELECT * FROM mr_review_log WHERE project_name = %s
''', (project_name,))

# ❌ 危险：字符串拼接（禁止使用）
cursor.execute(f"SELECT * FROM mr_review_log WHERE project_name = '{project_name}'")
```

### 查询验证

1. **输入验证**：所有用户输入都应进行验证
2. **类型检查**：使用 Pydantic 模型进行类型验证
3. **长度限制**：对字符串输入设置合理的长度限制

---

## 认证与授权

### JWT 认证

项目使用 JWT（JSON Web Token）进行身份认证。

**配置：**
```bash
# config/.env
JWT_SECRET_KEY=your-secret-key-here  # 必须保密
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
```

### 权限控制

**角色类型：**
- `admin`：管理员，拥有所有权限
- `user`：普通用户，只能查看项目

**权限检查示例：**
```python
from dependencies import get_current_user_async

@router.get("/api/admin/settings")
async def admin_settings(current_user: dict = Depends(get_current_user_async)):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    # ...
```

### 安全建议

1. **使用 HTTPS**：生产环境必须使用 HTTPS 传输 Token
2. **Token 存储**：前端使用 localStorage 存储（考虑 XSS 风险）
3. **Token 过期**：设置合理的过期时间（建议 24 小时）
4. **刷新 Token**：实现 Token 刷新机制（可选）

---

## Webhook 验证

### 签名验证

Git 平台（GitLab/GitHub/Gitea）发送 Webhook 时会携带签名，用于验证请求来源。

**配置：**
```bash
# config/.env
GITHUB_WEBHOOK_SECRET=your-github-secret
GITLAB_WEBHOOK_SECRET=your-gitlab-secret
GITEA_WEBHOOK_SECRET=your-gitea-secret
```

**实现位置：** `src/utils/messaging/webhook.py`

**验证代码：**
```python
import hmac
import hashlib

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """验证 Webhook 签名"""
    hash_alg, signature = signature.split('=', 1)
    if hash_alg != 'sha256':
        return False

    mac = hmac.new(secret.encode(), msg=payload, digestmod=hashlib.sha256)
    expected_signature = mac.hexdigest()
    return hmac.compare_digest(expected_signature, signature)
```

### 安全建议

1. **始终验证签名**：所有 Webhook 端点都应验证签名
2. **使用强密钥**：Webhook Secret 应使用随机生成的强密钥
3. **IP 白名单**：配置 Webhook IP 白名单（可选）
4. **限流**：对 Webhook 端点实施限流保护

---

## 日志安全

### 敏感信息过滤

**禁止记录到日志的敏感信息：**
- 密码
- Token
- API 密钥
- 个人身份信息（PII）

**示例：**
```python
# ✅ 安全：脱敏处理
logger.info(f"User login: user_id={user_id}, username={username[:3]}***")

# ❌ 危险：记录敏感信息
logger.info(f"User login: token={token}, password={password}")
```

### 日志级别

**推荐配置：**
- `DEBUG`：开发环境
- `INFO`：生产环境
- `ERROR`：错误日志
- `CRITICAL`：严重错误

**配置：**
```bash
# config/.env
LOG_LEVEL=INFO  # 生产环境使用 INFO
```

---

## 配置文件权限

### 文件权限设置

**敏感文件权限：**
```bash
# 配置文件（仅所有者可读写）
chmod 600 config/.env

# 日志文件（仅所有者可写）
chmod 600 logs/*.log

# 密钥文件（仅所有者可读）
chmod 400 config/keys/*.pem
```

### 验证权限

```bash
# 检查文件权限
ls -la config/.env

# 预期输出：
# -rw------- 1 user group 1234 Jan 1 12:00 .env
#            ^^^^^^^^
#            600 权限
```

---

## 安全检查清单

### 部署前检查

- [ ] 所有密钥已更换为强密钥
- [ ] `config/.env` 文件权限为 600
- [ ] `.env` 文件未提交到 Git 仓库
- [ ] XSS 防护已启用（DOMPurify）
- [ ] 所有 Webhook 签名验证已配置
- [ ] 日志级别设置为 INFO
- [ ] HTTPS 已启用（生产环境）
- [ ] 默认密码已更改
- [ ] 数据库备份策略已实施

### 定期检查

- [ ] 密钥轮换（每 3-6 个月）
- [ ] 依赖更新（安全补丁）
- [ ] 访问日志审查
- [ ] 安全漏洞扫描

---

## 安全事件响应

### 发现安全漏洞时的处理流程

1. **立即隔离**：将受影响的系统下线或隔离
2. **评估影响**：确定数据泄露范围和影响程度
3. **通知用户**：如涉及用户数据，及时通知受影响用户
4. **修复漏洞**：应用安全补丁或修复代码
5. **验证修复**：确保漏洞已彻底修复
6. **文档记录**：记录事件详情和响应过程
7. **预防措施**：实施额外安全措施防止类似事件

### 报告安全漏洞

如发现项目安全漏洞，请通过以下方式报告：
- 发送邮件至：security@example.com
- 或提交私有 Issue 到代码仓库

---

## 参考资源

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [CWE Top 25](https://cwe.mitre.org/top25/)
- [Python 安全最佳实践](https://python.readthedocs.io/en/stable/library/security_warnings.html)
- [Vue.js 安全指南](https://vuejs.org/guide/best-practices/security.html)
