import api from './index'

export const authApi = {
  // 登录
  login(username, password) {
    return api.post('/auth/login', { username, password })
  },

  // 验证 Token
  verifyToken() {
    return api.get('/auth/verify')
  }
}
