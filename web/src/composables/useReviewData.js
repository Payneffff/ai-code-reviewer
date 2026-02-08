import { ref, computed } from 'vue'
import { reviewApi } from '@/api/review'
import { useFilterStore } from '@/stores/filter'
import { useReviewStore } from '@/stores/review'
import logger from '@/utils/logger'

/**
 * 审查数据管理 Hook
 */
export function useReviewData() {
  const filterStore = useFilterStore()
  const reviewStore = useReviewStore()

  const loading = ref(false)
  const error = ref(null)

  const loadData = async () => {
    loading.value = true
    error.value = null

    try {
      const params = filterStore.queryParams

      // 并行获取数据和统计
      await Promise.all([
        reviewStore.fetchLogs(params),
        reviewStore.fetchStats(params)
      ])

      if (import.meta.env.MODE === 'development') {
        logger.debug('[ReviewData] Data loaded successfully')
      }
    } catch (err) {
      error.value = err.message
      logger.error('[ReviewData] Failed to load data:', err)
    } finally {
      loading.value = false
    }
  }

  return {
    loading,
    error,
    loadData,
    logs: computed(() => reviewStore.logs),
    total: computed(() => reviewStore.total),
    averageScore: computed(() => reviewStore.averageScore),
    stats: computed(() => reviewStore.stats)
  }
}
