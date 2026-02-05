import { defineStore } from 'pinia'
import { reviewApi } from '@/api/review'

export const useFilterStore = defineStore('filter', {
  state: () => ({
    reviewType: 'push', // 'mr' | 'push'
    dateRange: null,
    authors: [],
    projectNames: [],
    // 可用选项
    availableAuthors: [],
    availableProjects: []
  }),

  getters: {
    queryParams: (state) => {
      return {
        type: state.reviewType,
        updated_at_gte: state.dateRange?.[0] ? Math.floor(state.dateRange[0] / 1000) : null,
        updated_at_lte: state.dateRange?.[1] ? Math.floor(state.dateRange[1] / 1000) : null,
        authors: state.authors,
        project_names: state.projectNames
      }
    }
  },

  actions: {
    setReviewType(type) {
      this.reviewType = type
    },

    async fetchFilterOptions() {
      try {
        const data = await reviewApi.getFilterOptions({ type: this.reviewType })
        this.availableAuthors = data.authors || []
        this.availableProjects = data.project_names || []
      } catch (error) {
        console.error('Failed to fetch filter options:', error)
        this.availableAuthors = []
        this.availableProjects = []
      }
    },

    reset() {
      this.reviewType = 'push'
      this.dateRange = null
      this.authors = []
      this.projectNames = []
    }
  }
})
