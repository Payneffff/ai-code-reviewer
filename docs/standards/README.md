# 开发规范文档

本目录包含 AI Code Reviewer 项目的开发规范和标准。

## 📋 规范列表

### 1. [时间处理规范](backend-time-standard.md)

**适用范围**: 前端 + 后端

**核心原则**:
- 数据库存储：UTC Unix 时间戳（秒）
- 后端格式化：服务器系统时区（自动检测）
- 前端格式化：浏览器本地时区（自动检测）

**关键要点**:
- ✅ 统一使用 UTC Unix 时间戳存储
- ✅ 后端使用 `int(time.time())` 获取时间戳
- ✅ 前端使用 `formatTimestamp()` 和 `formatRelativeTime()` 格式化
- ❌ 后端 API 不返回格式化时间
- ❌ 不使用 `datetime.now()` 或 `datetime.utcnow()`

### 2. [安全配置指南](security-guide.md)

**适用范围**: 全栈

**核心内容**:
- 密钥管理（JWT、数据库密码、API Token）
- XSS 防护（DOMPurify 清理）
- SQL 注入防护（参数化查询）
- 认证与授权（JWT 配置、权限控制）
- Webhook 验证（签名验证、IP 白名单）
- 日志安全（敏感信息过滤）

**安全检查清单**:
- [ ] 所有密钥已更换为强密钥
- [ ] `config/.env` 文件权限为 600
- [ ] XSS 防护已启用（DOMPurify）
- [ ] 所有 Webhook 签名验证已配置
- [ ] 日志级别设置为 INFO
- [ ] HTTPS 已启用（生产环境）
- [ ] 默认密码已更改

---

## 📖 使用指南

### 新功能开发

在开发新功能前，请先阅读相关规范：

1. **涉及时间处理？** → 阅读 [时间处理规范](backend-time-standard.md)
2. **涉及安全/认证？** → 阅读 [安全配置指南](security-guide.md)
3. **API 开发？** → 确保遵循时间规范和安全规范

### 代码审查

在提交 PR 前，请确保：

1. 时间处理符合规范（后端返回时间戳，前端格式化显示）
2. 安全检查通过（无 SQL 注入风险、XSS 防护到位）
3. 敏感信息不泄露（无密钥、Token 在日志中）

---

## 🔗 相关资源

- **项目主 README**: [../../README.md](../README.md)
- **开发指南**: [../../CLAUDE.md](../CLAUDE.md)
- **文档中心**: [../README.md](../README.md)

---

**最后更新**: 2026-02-13
**维护者**: AI Code Reviewer Team
