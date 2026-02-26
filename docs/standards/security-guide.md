# 安全配置指南

---

## 密钥管理

### 生成密钥

```bash
# 使用项目脚本生成
uv run python scripts/setup/generate_secrets.py

# 或手动生成
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 存储规范

| 要求 | 说明 |
|------|------|
| 配置文件 | `config/.env` |
| 文件权限 | `chmod 600 config/.env` |
| 版本控制 | **不可**提交到 Git |
| 轮换周期 | 每 3-6 个月 |

---

## XSS 防护

### Markdown 渲染

**位置**: `web/src/components/common/MarkdownRenderer.vue`

```javascript
import DOMPurify from 'dompurify'

const renderedContent = computed(() => {
  const rawHtml = md.render(props.content)
  return DOMPurify.sanitize(rawHtml)  // 清理 HTML
})
```

### 最佳实践

- ✅ 始终清理用户输入内容
- ✅ 使用 `v-html` 时必须配合 DOMPurify
- ✅ 生产环境配置 CSP 头

---

## SQL 注入防护

### 参数化查询

```python
# ✅ 安全：参数化查询
cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))

# ❌ 危险：字符串拼接
cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
```

### 输入验证

- 使用 Pydantic 模型进行类型验证
- 对字符串输入设置长度限制

---

## 认证与授权

### JWT 配置

```bash
# config/.env
JWT_SECRET_KEY=your-secret-key-here  # 必须保密
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
```

### 权限控制

```python
from dependencies import get_current_user_async

@router.get("/api/admin/settings")
async def admin_settings(current_user: dict = Depends(get_current_user_async)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
```

### 安全建议

- 生产环境必须使用 HTTPS
- Token 存储在 localStorage
- 设置合理的过期时间（建议 24 小时）

---

## Webhook 验证

### 签名配置

```bash
# config/.env
GITHUB_WEBHOOK_SECRET=your-github-secret
GITLAB_WEBHOOK_SECRET=your-gitlab-secret
GITEA_WEBHOOK_SECRET=your-gitea-secret
```

### 验证代码

**位置**: `src/utils/messaging/webhook.py`

```python
import hmac
import hashlib

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    hash_alg, signature = signature.split('=', 1)
    if hash_alg != 'sha256':
        return False

    mac = hmac.new(secret.encode(), msg=payload, digestmod=hashlib.sha256)
    expected_signature = mac.hexdigest()
    return hmac.compare_digest(expected_signature, signature)
```

---

## 日志安全

### 敏感信息过滤

**禁止记录**: 密码、Token、API 密钥、个人身份信息

```python
# ✅ 安全：脱敏处理
logger.info(f"User login: user_id={user_id}, username={username[:3]}***")

# ❌ 危险：记录敏感信息
logger.info(f"User login: token={token}")
```

### 日志级别

| 环境 | 级别 |
|------|------|
| 开发 | DEBUG |
| 生产 | INFO |

---

## 安全检查清单

### 部署前必查

- [ ] 所有密钥已更换为强密钥
- [ ] `config/.env` 文件权限为 600
- [ ] `.env` 文件未提交到 Git
- [ ] XSS 防护已启用（DOMPurify）
- [ ] Webhook 签名验证已配置
- [ ] 日志级别设置为 INFO
- [ ] HTTPS 已启用（生产环境）

### 定期检查

- [ ] 密钥轮换（每 3-6 个月）
- [ ] 依赖更新（安全补丁）
- [ ] 访问日志审查

---

## 相关资源

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Python 安全最佳实践](https://python.readthedocs.io/en/stable/library/security_warnings.html)
- [Vue.js 安全指南](https://vuejs.org/guide/best-practices/security.html)

---

**最后更新**: 2026-02-26
