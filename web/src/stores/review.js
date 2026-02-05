import { defineStore } from 'pinia'
import { reviewApi } from '@/api/review'

export const useReviewStore = defineStore('review', {
  state: () => ({
    logs: [],
    stats: {
      projectCounts: [],
      projectScores: [],
      authorCounts: [],
      authorScores: [],
      authorCodeLines: []
    },
    total: 0,
    averageScore: 0,
    loading: false,
    error: null
  }),

  getters: {
    // 根据分数获取颜色类型
    getScoreColor: () => (score) => {
      if (score >= 80) return 'success'
      if (score >= 60) return 'warning'
      return 'error'
    },

    hasData: (state) => state.logs.length > 0
  },

  actions: {
    async fetchLogs(params) {
      this.loading = true
      this.error = null

      try {
        const data = await reviewApi.getLogs(params)
        this.logs = data.data || []
        this.total = data.total || 0
        this.averageScore = data.average_score || 0
      } catch (error) {
        console.error('Failed to fetch logs:', error)
        this.error = error.message
        this.logs = []
        this.total = 0
        this.averageScore = 0
      } finally {
        this.loading = false
      }
    },

    async fetchStats(params) {
      try {
        const data = await reviewApi.getStats(params)
        this.stats = {
          projectCounts: data.project_counts || [],
          projectScores: data.project_scores || [],
          authorCounts: data.author_counts || [],
          authorScores: data.author_scores || [],
          authorCodeLines: data.author_code_lines || []
        }
      } catch (error) {
        console.error('Failed to fetch stats:', error)
        this.stats = {
          projectCounts: [],
          projectScores: [],
          authorCounts: [],
          authorScores: [],
          authorCodeLines: []
        }
      }
    },

    clearData() {
      this.logs = []
      this.stats = {
        projectCounts: [],
        projectScores: [],
        authorCounts: [],
        authorScores: [],
        authorCodeLines: []
      }
      this.total = 0
      this.averageScore = 0
      this.error = null
    }
  }
})
