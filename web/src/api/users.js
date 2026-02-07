/**
 * 用户管理相关 API
 */
import request from './request'

/**
 * 用户登录
 */
export function login(credentials) {
  return request.post('/auth/login', credentials)
}

/**
 * 获取当前用户信息
 */
export function getCurrentUser() {
  return request.get('/auth/me')
}

/**
 * 获取用户列表（管理员）
 */
export function getUsers(params) {
  return request.get('/users', { params })
}

/**
 * 禁用用户（管理员）
 */
export function disableUser(userId) {
  return request.put(`/users/${userId}/disable`, {})
}

/**
 * 启用用户（管理员）
 */
export function enableUser(userId) {
  return request.put(`/users/${userId}/enable`, {})
}

/**
 * 重置用户密码（管理员）
 */
export function resetUserPassword(userId) {
  return request.put(`/users/${userId}/reset-password`, {})
}

/**
 * 修改自己的密码
 */
export function changeMyPassword(data) {
  return request.put('/users/me/password', data)
}

/**
 * 获取我的项目列表
 */
export function getMyProjects() {
  return request.get('/users/me/projects')
}
