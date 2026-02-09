import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { projectApi } from '@/api/projects'

export const useProjectStore = defineStore('project', () => {
  // 状态
  const projects = ref([])
  const currentProject = ref(null)
  const stats = ref(null)
  const loading = ref(false)
  const error = ref(null)

  // 分页状态
  const pagination = ref({
    page: 1,
    pageSize: 20,
    total: 0
  })

  // 计算属性
  const hasProjects = computed(() => projects.value.length > 0)
  const isLoading = computed(() => loading.value)

  // 方法

  /**
   * 获取项目列表
   */
  const fetchProjects = async (params = {}) => {
    loading.value = true
    error.value = null

    try {
      const queryParams = {
        page: params.page || pagination.value.page,
        page_size: params.page_size || pagination.value.pageSize,
        search: params.search || undefined
      }

      const response = await projectApi.list(queryParams)

      // 统一格式：直接返回数据
      projects.value = response.data || []
      pagination.value = {
        page: response.page || 1,
        pageSize: response.page_size || 20,
        total: response.total || 0
      }
    } catch (err) {
      error.value = err.message || '获取项目列表失败'
      console.error('Failed to fetch projects:', err)
      projects.value = []
      pagination.value = { page: 1, pageSize: 20, total: 0 }
    } finally {
      loading.value = false
    }
  }

  /**
   * 获取项目详情
   */
  const fetchProjectDetail = async (projectId) => {
    loading.value = true
    error.value = null

    try {
      currentProject.value = await projectApi.getDetail(projectId)
    } catch (err) {
      error.value = err.message || '获取项目详情失败'
      console.error('Failed to fetch project detail:', err)
      currentProject.value = null
    } finally {
      loading.value = false
    }
  }

  /**
   * 获取项目统计信息
   */
  const fetchProjectStats = async (projectId) => {
    loading.value = true
    error.value = null

    try {
      stats.value = await projectApi.getStats(projectId)
    } catch (err) {
      error.value = err.message || '获取项目统计失败'
      console.error('Failed to fetch project stats:', err)
      stats.value = null
    } finally {
      loading.value = false
    }
  }

  /**
   * 获取项目完整信息（详情 + 统计）
   */
  const fetchProjectComplete = async (projectId) => {
    loading.value = true
    error.value = null

    try {
      const [detail, statsData] = await Promise.all([
        projectApi.getDetail(projectId),
        projectApi.getStats(projectId)
      ])

      currentProject.value = detail.data
      stats.value = statsData.data
    } catch (err) {
      error.value = err.message || '获取项目信息失败'
      console.error('Failed to fetch project complete info:', err)
      currentProject.value = null
      stats.value = null
    } finally {
      loading.value = false
    }
  }

  /**
   * 更新分页
   */
  const updatePagination = (page, pageSize) => {
    pagination.value.page = page
    if (pageSize) {
      pagination.value.pageSize = pageSize
    }
  }

  /**
   * 重置状态
   */
  const reset = () => {
    projects.value = []
    currentProject.value = null
    stats.value = null
    error.value = null
    pagination.value = {
      page: 1,
      pageSize: 20,
      total: 0
    }
  }

  return {
    // 状态
    projects,
    currentProject,
    stats,
    loading,
    error,
    pagination,

    // 计算属性
    hasProjects,
    isLoading,

    // 方法
    fetchProjects,
    fetchProjectDetail,
    fetchProjectStats,
    fetchProjectComplete,
    updatePagination,
    reset
  }
})
