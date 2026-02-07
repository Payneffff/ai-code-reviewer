/**
 * 用户管理相关 API
 */
import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

/**
 * 用户登录
 */
export function login(credentials) {
  return axios.post(`${BASE_URL}/api/auth/login`, credentials)
}

/**
 * 获取当前用户信息
 */
export function getCurrentUser() {
  return axios.get(`${BASE_URL}/api/auth/me`, {
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}

/**
 * 获取用户列表（管理员）
 */
export function getUsers(params) {
  return axios.get(`${BASE_URL}/api/users`, {
    params,
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}

/**
 * 禁用用户（管理员）
 */
export function disableUser(userId) {
  return axios.put(`${BASE_URL}/api/users/${userId}/disable`, {}, {
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}

/**
 * 启用用户（管理员）
 */
export function enableUser(userId) {
  return axios.put(`${BASE_URL}/api/users/${userId}/enable`, {}, {
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}

/**
 * 重置用户密码（管理员）
 */
export function resetUserPassword(userId) {
  return axios.put(`${BASE_URL}/api/users/${userId}/reset-password`, {}, {
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}

/**
 * 修改自己的密码
 */
export function changeMyPassword(data) {
  return axios.put(`${BASE_URL}/api/users/me/password`, data, {
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}

/**
 * 获取我的项目列表
 */
export function getMyProjects() {
  return axios.get(`${BASE_URL}/api/users/me/projects`, {
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token')}`
    }
  })
}
