/**
 * 系统设置 API
 */

import request from './request'

export const settingsApi = {
  /**
   * 获取通知配置
   * @returns {Promise} 通知配置数据
   */
  getNotificationSettings() {
    return request.get('/settings/notification')
  },

  /**
   * 测试通知发送
   * @param {Object} data 测试参数
   * @param {string} data.platform 平台 (dingtalk/wecom/feishu)
   * @param {string} data.webhook_url Webhook URL
   * @param {string} data.msg_type 消息类型
   * @param {string} data.title 消息标题
   * @returns {Promise} 测试结果
   */
  testNotification(data) {
    return request.post('/settings/notification/test', data)
  },

  /**
   * 获取系统时区配置
   * @returns {Promise} 时区配置
   */
  getTimezoneConfig() {
    return request.get('/settings/timezone')
  }
}
