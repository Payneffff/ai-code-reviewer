/**
 * 分页逻辑 Composable
 *
 * 提供统一的分页逻辑，避免在多个组件中重复代码
 *
 * @param {Function} loadData - 加载数据的函数
 * @param {Object} options - 配置选项
 * @param {number} options.defaultPage - 默认页码（默认：1）
 * @param {number} options.defaultPageSize - 默认每页大小（默认：10）
 * @param {number[]} options.pageSizes - 可选的每页大小列表（默认：[10, 20, 50, 100]）
 * @returns {Object} 分页相关的响应式数据和方法
 *
 * @example
 * // 在组件中使用
 * <script setup>
 * import { usePagination } from '@/composables/usePagination'
 *
 * const loadData = async () => {
 *   // 加载数据的逻辑
 * }
 *
 * const { pagination, handlePageChange, handlePageSizeChange } = usePagination(loadData)
 * </script>
 *
 * <template>
 *   <n-pagination
 *     v-model:page="pagination.page"
 *     v-model:page-size="pagination.pageSize"
 *     :page-count="pagination.pageCount"
 *     :page-sizes="pagination.pageSizes"
 *     @update:page="handlePageChange"
 *     @update:page-size="handlePageSizeChange"
 *   />
 * </template>
 */
import { ref } from 'vue'

export function usePagination(loadData, options = {}) {
  const {
    defaultPage = 1,
    defaultPageSize = 10,
    pageSizes = [10, 20, 50, 100]
  } = options

  const pagination = ref({
    page: defaultPage,
    pageSize: defaultPageSize,
    total: 0,
    pageCount: 0,
    pageSizes
  })

  /**
   * 处理页码变化
   * @param {number} page - 新的页码
   */
  const handlePageChange = (page) => {
    pagination.value.page = page
    if (typeof loadData === 'function') {
      loadData()
    }
  }

  /**
   * 处理每页大小变化
   * @param {number} pageSize - 新的每页大小
   */
  const handlePageSizeChange = (pageSize) => {
    pagination.value.pageSize = pageSize
    pagination.value.page = 1 // 重置到第一页
    if (typeof loadData === 'function') {
      loadData()
    }
  }

  /**
   * 更新分页总数
   * @param {number} total - 总记录数
   */
  const updateTotal = (total) => {
    pagination.value.total = total
    pagination.value.pageCount = Math.ceil(total / pagination.value.pageSize)
  }

  /**
   * 重置分页到初始状态
   */
  const resetPagination = () => {
    pagination.value.page = defaultPage
    pagination.value.pageSize = defaultPageSize
  }

  return {
    pagination,
    handlePageChange,
    handlePageSizeChange,
    updateTotal,
    resetPagination
  }
}

export default usePagination
