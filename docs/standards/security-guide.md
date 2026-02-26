# 安全配置指南

## 密钥管理

| 要求 | 说明 |
|------|------|
| 生成 | `uv run python scripts/setup/generate_secrets.py` |
| 配置文件 | `config/.env` |
| 文件权限 | `chmod 600 config/.env` |
| 版本控制 | **不可**提交到 Git |
| 轮换周期 | 每 3-6 个月 |

## Webhook 验证

```bash
# config/.env
GITHUB_WEBHOOK_SECRET=your-github-secret
GITLAB_WEBHOOK_SECRET=your-gitlab-secret
GITEA_WEBHOOK_SECRET=your-gitea-secret
```

验证代码位于 `src/utils/messaging/webhook.py`

## 安全检查清单

### 部署前必查

- [ ] 所有密钥已更换为强密钥
- [ ] `config/.env` 文件权限为 600
- [ ] `.env` 文件未提交到 Git
- [ ] Webhook 签名验证已配置
- [ ] HTTPS 已启用（生产环境）

### 定期检查

- [ ] 密钥轮换（每 3-6 个月）
- [ ] 依赖更新（安全补丁）

---

**最后更新**: 2026-02-26
