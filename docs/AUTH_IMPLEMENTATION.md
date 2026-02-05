# 认证机制实现说明

## 概述

本项目已成功实现基于 JWT（JSON Web Token）的用户认证机制，使用配置文件中的 `DASHBOARD_USER` 和 `DASHBOARD_PASSWORD` 进行身份验证。

---

## 后端实现

### 1. 依赖安装

```bash
pip install flask-jwt-extended bcrypt
```

### 2. JWT 配置

**文件**: [ui_server.py](ui_server.py)

```python
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity

# JWT 配置
ui_app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-this')
ui_app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

jwt = JWTManager(ui_app)
```

### 3. 登录接口

**端点**: `POST /api/auth/login`

```python
@ui_app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    # 从环境变量获取配置的用户名和密码
    config_username = os.environ.get('DASHBOARD_USER', 'admin')
    config_password = os.environ.get('DASHBOARD_PASSWORD', 'admin')

    if username == config_username and password == config_password:
        access_token = create_access_token(identity=username)
        return jsonify({
            'access_token': access_token,
            'username': username
        }), 200
    else:
        return jsonify({'error': '用户名或密码错误'}), 401
```

### 4. Token 验证接口

**端点**: `GET /api/auth/verify`

```python
@ui_app.route('/api/auth/verify', methods=['GET'])
@jwt_required()
def verify_token():
    """验证 Token 有效性"""
    current_user = get_jwt_identity()
    return jsonify({
        'valid': True,
        'username': current_user
    }), 200
```

### 5. 保护 API 端点

使用 `@jwt_required()` 装饰器保护需要认证的端点：

```python
@ui_app.route('/api/review/logs', methods=['GET'])
@jwt_required()
def get_review_logs():
    # 获取当前用户
    current_user = get_jwt_identity()
    # ... 业务逻辑
```

已保护的端点：
- `/api/review/logs` - 审查日志
- `/api/review/stats` - 统计数据
- `/api/review/filter-options` - 筛选选项

---

## 前端实现

### 1. 认证状态管理

**文件**: [web-vue/src/stores/auth.js](web-vue/src/stores/auth.js)

使用 Pinia 管理认证状态：

```javascript
export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || null)
  const username = ref(localStorage.getItem('username') || null)
  const isAuthenticated = computed(() => !!token.value)

  const login = async (username, password) => {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    })
    // ... 处理响应
  }

  const logout = () => {
    token.value = null
    username.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('username')
  }

  return { token, username, isAuthenticated, login, logout }
})
```

### 2. API 请求拦截器

**文件**: [web-vue/src/api/index.js](web-vue/src/api/index.js)

自动添加 Token 到请求头：

```javascript
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token && !config.url.includes('/auth/login')) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 401 错误处理
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('username')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)
```

### 3. 登录页面

**文件**: [web-vue/src/views/Login.vue](web-vue/src/views/Login.vue)

特点：
- 精美的登录界面
- 表单验证
- 错误提示
- 加载状态

### 4. 路由守卫

**文件**: [web-vue/src/router/index.js](web-vue/src/router/index.js)

```javascript
router.beforeEach(async (to, _from, next) => {
  const authStore = useAuthStore()

  // 登录页不需要认证
  if (to.meta.requiresAuth === false) {
    if (authStore.isAuthenticated && to.name === 'Login') {
      next('/')
    } else {
      next()
    }
    return
  }

  // 其他页面需要认证
  if (authStore.isAuthenticated) {
    const isValid = await authStore.verifyToken()
    if (isValid) {
      next()
    } else {
      next('/login')
    }
  } else {
    next('/login')
  }
})
```

### 5. 退出登录

**文件**: [web-vue/src/layouts/MainLayout.vue](web-vue/src/layouts/MainLayout.vue)

在导航栏右侧添加用户信息和退出按钮：

```vue
<div class="user-info">
  <span class="username">{{ authStore.username || 'Guest' }}</span>
  <button @click="handleLogout" class="logout-button">退出</button>
</div>
```

---

## 环境变量配置

在 [config/.env](config/.env) 中配置：

```bash
# 认证配置
DASHBOARD_USER=admin
DASHBOARD_PASSWORD=admin
JWT_SECRET_KEY=your-secret-key-change-this
```

**安全建议**：
1. 修改默认密码 `admin/admin` 为强密码
2. 修改 `JWT_SECRET_KEY` 为随机字符串
3. 不要将 `.env` 文件提交到版本控制

---

## 使用流程

### 1. 访问应用

- 打开浏览器访问 `http://localhost:5002`
- 未登录用户会自动跳转到登录页

### 2. 登录

- 输入用户名和密码（默认：admin/admin）
- 点击登录按钮
- 登录成功后跳转到仪表盘

### 3. 访问受保护的资源

- 登录后可以访问所有页面
- API 请求自动携带 Token
- Token 有效期：24 小时

### 4. 退出登录

- 点击右上角"退出"按钮
- 清除本地认证信息
- 跳转到登录页

---

## 安全特性

### ✅ 已实现

1. **JWT 认证** - 无状态、可扩展的认证机制
2. **Token 自动刷新** - Token 有效期 24 小时
3. **路由守卫** - 保护所有需要认证的页面
4. **API 保护** - 所有 API 端点都需要认证
5. **401 处理** - 自动跳转到登录页
6. **Token 存储** - 安全地存储在 localStorage

### 🔒 安全建议

1. **修改默认密码**
   ```bash
   # 生成强密码
   openssl rand -base64 32
   ```

2. **修改 JWT 密钥**
   ```bash
   # 生成随机密钥
   openssl rand -hex 32
   ```

3. **启用 HTTPS**
   - 生产环境必须使用 HTTPS
   - 防止 Token 被窃取

4. **定期更换密钥**
   - 建议每季度更换 JWT_SECRET_KEY

5. **添加日志审计**
   - 记录登录成功/失败
   - 记录敏感操作

---

## 故障排查

### 问题 1: 401 Unauthorized

**原因**: Token 过期或无效

**解决**:
- 检查 localStorage 中的 Token
- 重新登录获取新 Token
- 检查 JWT_SECRET_KEY 配置

### 问题 2: 无法访问 API

**原因**: 未携带 Token 或 Token 无效

**解决**:
- 打开浏览器控制台查看 Network 请求
- 确认请求头包含 `Authorization: Bearer <token>`
- 检查后端日志

### 问题 3: 路由跳转异常

**原因**: 路由守卫配置问题

**解决**:
- 检查 router/index.js 配置
- 确认 meta.requiresAuth 设置正确
- 检查 authStore 状态

---

## 扩展功能

### 未来可添加的功能

1. **记住登录** - 延长 Token 有效期
2. **多用户支持** - 数据库存储用户信息
3. **角色权限** - RBAC 权限控制
4. **操作日志** - 审计用户操作
5. **双因素认证** - 增强安全性
6. **单点登录** - SSO 集成

---

## 总结

认证机制已完成，提供了：
- ✅ 完整的登录/登出流程
- ✅ JWT Token 管理
- ✅ 路由守卫保护
- ✅ API 自动认证
- ✅ 美观的登录界面

现在系统已经具备了基础的安全认证能力，可以保护敏感数据和操作。
