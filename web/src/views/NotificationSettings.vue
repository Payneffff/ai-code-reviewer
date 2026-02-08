<template>
  <div class="notification-settings">
    <n-card :bordered="false">
      <template #header>
        <div class="card-header">
          <span>通知配置</span>
          <n-button
            type="primary"
            @click="showConfigHelp"
          >
            配置说明
          </n-button>
        </div>
      </template>

      <n-tabs
        v-model:value="activeTab"
        type="card"
      >
        <!-- 钉钉配置 -->
        <n-tab-pane
          name="dingtalk"
          tab="钉钉"
        >
          <n-form
            :model="settings.dingtalk"
            label-width="150px"
          >
            <n-form-item label="启用钉钉推送">
              <n-switch v-model:value="settings.dingtalk.enabled" />
              <span class="form-tip">
                启用后,代码审查结果将发送到钉钉群
              </span>
            </n-form-item>

            <n-form-item label="默认 Webhook URL">
              <n-input
                v-model:value="settings.dingtalk.webhook_url"
                placeholder="https://oapi.dingtalk.com/robot/send?access_token=xxx"
                type="password"
                show-password-on="click"
              />
              <span class="form-tip">
                所有项目的默认推送地址(可通过项目级别配置覆盖)
              </span>
            </n-form-item>

            <n-form-item label="测试推送">
              <n-button
                type="success"
                :loading="testing.dingtalk"
                :disabled="!settings.dingtalk.webhook_url"
                @click="testNotification('dingtalk')"
              >
                发送测试消息
              </n-button>
              <span class="form-tip">
                发送一条测试消息验证配置是否正确
              </span>
            </n-form-item>

            <!-- 项目级别配置 -->
            <n-divider title-placement="left">
              项目级别配置
            </n-divider>
            <n-form-item label="添加项目配置">
              <n-space>
                <n-input
                  v-model:value="newDingtalkProject.key"
                  placeholder="项目名称或 URL slug"
                  style="width: 200px"
                />
                <n-input
                  v-model:value="newDingtalkProject.url"
                  placeholder="Webhook URL"
                  type="password"
                  show-password-on="click"
                  style="width: 300px"
                />
                <n-button
                  type="primary"
                  :disabled="!newDingtalkProject.key || !newDingtalkProject.url"
                  @click="addProjectWebhook('dingtalk')"
                >
                  添加
                </n-button>
              </n-space>
              <span class="form-tip">
                为特定项目配置独立的 Webhook URL(优先级高于默认配置)
              </span>
            </n-form-item>

            <n-form-item v-if="hasProjectWebhooks('dingtalk')">
              <n-data-table
                :columns="dingtalkWebhookColumns"
                :data="dingtalkProjectWebhooks"
                :bordered="false"
              />
            </n-form-item>
          </n-form>
        </n-tab-pane>

        <!-- 企业微信配置 -->
        <n-tab-pane
          name="wecom"
          tab="企业微信"
        >
          <n-form
            :model="settings.wecom"
            label-width="150px"
          >
            <n-form-item label="启用企业微信推送">
              <n-switch v-model:value="settings.wecom.enabled" />
              <span class="form-tip">
                启用后,代码审查结果将发送到企业微信群
              </span>
            </n-form-item>

            <n-form-item label="默认 Webhook URL">
              <n-input
                v-model:value="settings.wecom.webhook_url"
                placeholder="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
                type="password"
                show-password-on="click"
              />
            </n-form-item>

            <n-form-item label="测试推送">
              <n-button
                type="success"
                :loading="testing.wecom"
                :disabled="!settings.wecom.webhook_url"
                @click="testNotification('wecom')"
              >
                发送测试消息
              </n-button>
            </n-form-item>
          </n-form>
        </n-tab-pane>

        <!-- 飞书配置 -->
        <n-tab-pane
          name="feishu"
          tab="飞书"
        >
          <n-form
            :model="settings.feishu"
            label-width="150px"
          >
            <n-form-item label="启用飞书推送">
              <n-switch v-model:value="settings.feishu.enabled" />
              <span class="form-tip">
                启用后,代码审查结果将发送到飞书群
              </span>
            </n-form-item>

            <n-form-item label="默认 Webhook URL">
              <n-input
                v-model:value="settings.feishu.webhook_url"
                placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
                type="password"
                show-password-on="click"
              />
            </n-form-item>

            <n-form-item label="测试推送">
              <n-button
                type="success"
                :loading="testing.feishu"
                :disabled="!settings.feishu.webhook_url"
                @click="testNotification('feishu')"
              >
                发送测试消息
              </n-button>
            </n-form-item>
          </n-form>
        </n-tab-pane>

        <!-- 配置说明 -->
        <n-tab-pane
          name="help"
          tab="配置说明"
        >
          <div class="help-content">
            <h3>如何获取 Webhook URL</h3>

            <h4>钉钉机器人</h4>
            <ol>
              <li>进入钉钉群 → 群设置 → 智能群助手</li>
              <li>添加机器人 → 自定义</li>
              <li>设置机器人名称,选择安全设置(建议使用"加签"或"IP地址")</li>
              <li>复制 Webhook URL</li>
            </ol>

            <h4>企业微信机器人</h4>
            <ol>
              <li>进入企业微信群 → 群聊 → 群机器人</li>
              <li>添加机器人 → 创建新机器人</li>
              <li>设置机器人名称,复制 Webhook URL</li>
            </ol>

            <h4>飞书机器人</h4>
            <ol>
              <li>进入飞书群 → 群设置 → 群机器人</li>
              <li>添加机器人 → 自定义机器人</li>
              <li>设置机器人名称和描述,复制 Webhook URL</li>
            </ol>

            <n-divider />

            <h3>项目级别配置</h3>
            <p>
              可以为不同的项目配置独立的 Webhook URL,实现项目消息的分流推送。
            </p>
            <ul>
              <li>
                <strong>项目名称</strong>:使用项目名称(如 "MyProject"),对应环境变量
                <code>DINGTALK_WEBHOOK_URL_MYPROJECT</code>
              </li>
              <li>
                <strong>URL slug</strong>:使用 GitLab URL 的 slug 格式(如 "www_gitlab_com"),
                对应环境变量 <code>DINGTALK_WEBHOOK_URL_WWW_GITLAB_COM</code>
              </li>
            </ul>
            <n-alert
              type="warning"
              title="注意"
              style="margin-top: 15px"
            >
              项目级别配置需要修改环境变量并重启服务才能生效。
              当前界面仅用于查看和测试,实际修改请联系系统管理员。
            </n-alert>
          </div>
        </n-tab-pane>
      </n-tabs>
    </n-card>

    <!-- 配置说明对话框 -->
    <n-modal
      v-model:show="configHelpVisible"
      preset="card"
      title="配置说明"
      style="width: 600px"
    >
      <div class="config-help-content">
        <n-alert
          type="info"
          title="环境变量配置"
          style="margin-bottom: 15px"
        >
          通知配置通过环境变量管理,需要修改 <code>config/.env</code> 文件并重启服务才能生效。
        </n-alert>

        <h4>钉钉配置</h4>
        <n-code
          language="bash"
          :code="`# 启用钉钉推送
DINGTALK_ENABLED=1
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxx

# 项目级别配置(可选)
DINGTALK_WEBHOOK_URL_MYPROJECT=https://oapi.dingtalk.com/robot/send?access_token=yyy`"
        />

        <h4>企业微信配置</h4>
        <n-code
          language="bash"
          :code="`# 启用企业微信推送
WECOM_ENABLED=1
WECOM_WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx`"
        />

        <h4>飞书配置</h4>
        <n-code
          language="bash"
          :code="`# 启用飞书推送
FEISHU_ENABLED=1
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx`"
        />

        <n-alert
          type="warning"
          title="重启服务"
          style="margin-top: 15px"
        >
          修改配置后,请重启服务:<code>docker-compose restart</code> 或 <code>systemctl restart easy-ai-codereview</code>
        </n-alert>
      </div>

      <template #footer>
        <n-button
          type="primary"
          @click="configHelpVisible = false"
        >
          我知道了
        </n-button>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed, h } from 'vue'
import { useMessage, useDialog, NButton, NCode } from 'naive-ui'
import api from '@/api'

const message = useMessage()
const dialog = useDialog()

// 设置数据
const settings = reactive({
  dingtalk: {
    enabled: false,
    webhook_url: '',
    webhook_urls: {}
  },
  wecom: {
    enabled: false,
    webhook_url: '',
    webhook_urls: {}
  },
  feishu: {
    enabled: false,
    webhook_url: '',
    webhook_urls: {}
  }
})

// 新增项目配置
const newDingtalkProject = reactive({
  key: '',
  url: ''
})

// 状态
const activeTab = ref('dingtalk')
const configHelpVisible = ref(false)
const testing = reactive({
  dingtalk: false,
  wecom: false,
  feishu: false
})

// 钉钉 Webhook 表格列
const dingtalkWebhookColumns = [
  {
    title: '项目标识',
    key: 'key',
    width: 200
  },
  {
    title: 'Webhook URL',
    key: 'url',
    ellipsis: {
      tooltip: true
    }
  },
  {
    title: '操作',
    key: 'actions',
    width: 150,
    render: (row, index) => {
      return h('div', { style: 'display: flex; gap: 8px; justify-content: center' }, [
        h(NButton, {
          size: 'small',
          type: 'primary',
          onClick: () => testProjectWebhook('dingtalk', row)
        }, { default: () => '测试' }),
        h(NButton, {
          size: 'small',
          type: 'error',
          onClick: () => removeProjectWebhook('dingtalk', index)
        }, { default: () => '删除' })
      ])
    }
  }
]

// 计算属性
const dingtalkProjectWebhooks = computed(() => {
  return Object.entries(settings.dingtalk.webhook_urls).map(([key, url]) => ({
    key,
    url
  }))
})

const hasProjectWebhooks = (platform) => {
  return Object.keys(settings[platform].webhook_urls).length > 0
}

// 获取配置
const fetchSettings = async () => {
  try {
    const response = await api.get('/settings/notification')
    Object.assign(settings, response.data)
  } catch (error) {
    console.error('获取配置失败:', error)
    message.error('获取通知配置失败')
  }
}

// 显示配置说明
const showConfigHelp = () => {
  configHelpVisible.value = true
}

// 测试通知
const testNotification = async (platform) => {
  testing[platform] = true
  try {
    await api.post('/settings/notification/test', {
      platform,
      webhook_url: settings[platform].webhook_url,
      msg_type: 'text',
      title: '测试消息'
    })
    message.success('测试消息已发送,请检查对应群聊')
  } catch (error) {
    console.error('测试失败:', error)
    message.error('测试失败: ' + (error.response?.data?.error || error.message))
  } finally {
    testing[platform] = false
  }
}

// 添加项目 Webhook
const addProjectWebhook = (platform) => {
  if (platform === 'dingtalk') {
    const { key, url } = newDingtalkProject
    settings.dingtalk.webhook_urls[key] = url
    newDingtalkProject.key = ''
    newDingtalkProject.url = ''
    message.success('项目配置已添加(需要修改环境变量并重启服务)')
  }
}

// 测试项目 Webhook
const testProjectWebhook = async (platform, row) => {
  testing[platform] = true
  try {
    await api.post('/settings/notification/test', {
      platform,
      webhook_url: row.url,
      msg_type: 'text',
      title: '测试消息'
    })
    message.success('测试消息已发送')
  } catch (error) {
    console.error('测试失败:', error)
    message.error('测试失败: ' + (error.response?.data?.error || error.message))
  } finally {
    testing[platform] = false
  }
}

// 删除项目 Webhook
const removeProjectWebhook = (platform, index) => {
  if (platform === 'dingtalk') {
    const key = dingtalkProjectWebhooks.value[index].key
    delete settings.dingtalk.webhook_urls[key]
    message.success('项目配置已删除(需要修改环境变量并重启服务)')
  }
}

onMounted(() => {
  fetchSettings()
})
</script>

<style scoped>
.config-help-content h4 {
  margin-top: 15px;
  margin-bottom: 10px;
  color: #303133;
}

.config-help-content code {
  font-family: 'Courier New', monospace;
  font-size: 13px;
  color: #e6a23c;
}
</style>

<style scoped>
.notification-settings {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.form-tip {
  margin-left: 10px;
  font-size: 12px;
  color: #909399;
}

.help-content {
  line-height: 1.8;
}

.help-content h3 {
  margin-top: 0;
  color: #303133;
}

.help-content h4 {
  color: #606266;
  margin-top: 20px;
}

.help-content ol,
.help-content ul {
  margin-left: 20px;
}

.help-content code {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 3px;
  color: #e6a23c;
}
</style>
