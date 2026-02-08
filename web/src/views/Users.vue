<template>
  <div class="users-container">
    <n-card>
      <template #header>
        <div class="card-header">
          <h2>用户管理</h2>
          <n-button
            type="primary"
            @click="fetchUsers"
          >
            刷新
          </n-button>
        </div>
      </template>

      <!-- 用户列表 -->
      <n-data-table
        :columns="columns"
        :data="users"
        :loading="loading"
        :striped="true"
        :bordered="true"
        :pagination="paginationConfig"
      />

      <!-- 修改密码对话框 -->
      <n-modal
        v-model:show="passwordDialogVisible"
        preset="dialog"
        title="修改密码"
        :style="{ width: '400px' }"
        @after-leave="resetPasswordForm"
      >
        <n-form
          ref="passwordFormRef"
          :model="passwordForm"
          :rules="passwordRules"
          label-width="100px"
        >
          <n-form-item
            label="旧密码"
            path="oldPassword"
          >
            <n-input
              v-model:value="passwordForm.oldPassword"
              type="password"
              placeholder="请输入旧密码"
              show-password-on="click"
            />
          </n-form-item>
          <n-form-item
            label="新密码"
            path="newPassword"
          >
            <n-input
              v-model:value="passwordForm.newPassword"
              type="password"
              placeholder="请输入新密码（至少6位）"
              show-password-on="click"
            />
          </n-form-item>
          <n-form-item
            label="确认密码"
            path="confirmPassword"
          >
            <n-input
              v-model:value="passwordForm.confirmPassword"
              type="password"
              placeholder="请再次输入新密码"
              show-password-on="click"
            />
          </n-form-item>
        </n-form>
        <template #action>
          <n-space>
            <n-button @click="passwordDialogVisible = false">
              取消
            </n-button>
            <n-button
              type="primary"
              @click="handleSubmitPassword"
            >
              确定
            </n-button>
          </n-space>
        </template>
      </n-modal>
    </n-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { useDialog, useMessage, NButton, NTag } from 'naive-ui'
import { useAuthStore } from '@/stores/auth'
import * as usersApi from '@/api/users'

const authStore = useAuthStore()
const dialog = useDialog()
const message = useMessage()

// 状态
const loading = ref(false)
const users = ref([])

// 表格列定义
const columns = reactive([
  { title: 'ID', key: 'id', width: 80 },
  { title: '用户名', key: 'username', width: 150 },
  { title: '姓名', key: 'full_name', width: 150 },
  { title: '邮箱', key: 'email', width: 200 },
  {
    title: '角色',
    key: 'role',
    width: 100,
    render: (row) => {
      return h(NTag, {
        type: row.role === 'admin' ? 'error' : 'primary',
        bordered: false
      }, {
        default: () => row.role === 'admin' ? '管理员' : '普通用户'
      })
    }
  },
  {
    title: '状态',
    key: 'is_active',
    width: 100,
    render: (row) => {
      return h(NTag, {
        type: row.is_active ? 'success' : 'info',
        bordered: false
      }, {
        default: () => row.is_active ? '启用' : '禁用'
      })
    }
  },
  {
    title: '创建时间',
    key: 'created_at',
    width: 180,
    render: (row) => formatDate(row.created_at)
  },
  {
    title: '操作',
    key: 'actions',
    width: 250,
    fixed: 'right',
    render: (row) => {
      return h('div', { class: 'action-buttons' }, [
        row.is_active
          ? h(NButton, {
            size: 'small',
            type: 'warning',
            onClick: () => handleDisable(row)
          }, { default: () => '禁用' })
          : h(NButton, {
            size: 'small',
            type: 'success',
            onClick: () => handleEnable(row)
          }, { default: () => '启用' }),
        h(NButton, {
          size: 'small',
          type: 'primary',
          style: 'margin-left: 8px',
          onClick: () => handleResetPassword(row)
        }, { default: () => '重置密码' })
      ])
    }
  }
])

// 分页配置
const paginationConfig = reactive({
  page: 1,
  pageSize: 20,
  showSizePicker: true,
  pageSizes: [10, 20, 50, 100],
  onChange: (page) => {
    paginationConfig.page = page
    fetchUsers()
  },
  onUpdatePageSize: (pageSize) => {
    paginationConfig.pageSize = pageSize
    paginationConfig.page = 1
    fetchUsers()
  },
  itemCount: 0
})

// 修改密码对话框
const passwordDialogVisible = ref(false)
const passwordFormRef = ref()
const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const passwordRules = {
  oldPassword: [
    { required: true, message: '请输入旧密码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (rule, value) => {
        if (value !== passwordForm.newPassword) {
          return new Error('两次输入的密码不一致')
        }
        return true
      },
      trigger: 'blur'
    }
  ]
}

// 方法
const fetchUsers = async () => {
  loading.value = true
  try {
    const { data } = await usersApi.getUsers({
      page: paginationConfig.page,
      page_size: paginationConfig.pageSize
    })
    users.value = data.data
    paginationConfig.itemCount = data.total
  } catch (error) {
    message.error('获取用户列表失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

const handleDisable = async (row) => {
  dialog.warning({
    title: '确认',
    content: `确定要禁用用户 ${row.username} 吗？`,
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await usersApi.disableUser(row.id)
        message.success('用户已禁用')
        fetchUsers()
      } catch (error) {
        message.error('操作失败')
      }
    }
  })
}

const handleEnable = async (row) => {
  try {
    await usersApi.enableUser(row.id)
    message.success('用户已启用')
    fetchUsers()
  } catch (error) {
    message.error('操作失败')
  }
}

const handleResetPassword = async (row) => {
  dialog.warning({
    title: '确认',
    content: `确定要将用户 ${row.username} 的密码重置为默认密码 "123456" 吗？`,
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await usersApi.resetUserPassword(row.id)
        message.success('密码已重置为：123456')
      } catch (error) {
        message.error('操作失败')
      }
    }
  })
}

const handleSubmitPassword = async () => {
  try {
    await passwordFormRef.value?.validate()
    await usersApi.changeMyPassword(passwordForm)
    message.success('密码修改成功')
    passwordDialogVisible.value = false
    resetPasswordForm()
  } catch (error) {
    message.error(error.response?.data?.detail || '密码修改失败')
  }
}

const resetPasswordForm = () => {
  passwordForm.oldPassword = ''
  passwordForm.newPassword = ''
  passwordForm.confirmPassword = ''
  passwordFormRef.value?.restoreValidation()
}

const formatDate = (timestamp) => {
  if (!timestamp) return '-'
  return new Date(timestamp * 1000).toLocaleString('zh-CN')
}

// 生命周期
onMounted(() => {
  fetchUsers()
})
</script>

<style scoped>
.users-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2 {
  margin: 0;
}

.action-buttons {
  display: flex;
  gap: 8px;
}
</style>
