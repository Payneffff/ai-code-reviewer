<template>
  <div class="stat-card" :class="`stat-card-${type}`">
    <div class="stat-icon">
      <el-icon :size="32">
        <component :is="icon" />
      </el-icon>
    </div>
    <div class="stat-content">
      <div class="stat-label">{{ label }}</div>
      <div class="stat-value">{{ displayValue }}</div>
      <div v-if="trend" class="stat-trend" :class="trendClass">
        <el-icon :size="14">
          <IconEpCaretTop v-if="trend > 0" />
          <IconEpCaretBottom v-else />
        </el-icon>
        <span>{{ Math.abs(trend) }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  label: {
    type: String,
    required: true
  },
  value: {
    type: [String, Number],
    default: '-'
  },
  type: {
    type: String,
    default: 'primary',
    validator: (value) => ['primary', 'success', 'warning', 'danger', 'info'].includes(value)
  },
  icon: {
    type: [String, Object],
    default: null
  },
  trend: {
    type: Number,
    default: null
  }
})

const displayValue = computed(() => {
  if (typeof props.value === 'number') {
    return props.value.toLocaleString()
  }
  return props.value
})

const trendClass = computed(() => {
  if (!props.trend) return ''
  return props.trend > 0 ? 'trend-up' : 'trend-down'
})
</script>

<style scoped>
.stat-card {
  position: relative;
  padding: var(--spacing-lg);
  background: white;
  border-radius: var(--radius-lg);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  border: 1px solid var(--border-color-light);
  display: flex;
  align-items: center;
  gap: var(--spacing-md);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 4px;
  height: 100%;
  transition: all 0.3s ease;
}

.stat-card-primary::before {
  background: linear-gradient(180deg, var(--primary-color) 0%, #66b1ff 100%);
}

.stat-card-success::before {
  background: linear-gradient(180deg, #67c23a 0%, #85ce61 100%);
}

.stat-card-warning::before {
  background: linear-gradient(180deg, #e6a23c 0%, #f0c78a 100%);
}

.stat-card-danger::before {
  background: linear-gradient(180deg, #f56c6c 0%, #f89898 100%);
}

.stat-card-info::before {
  background: linear-gradient(180deg, #909399 0%, #b1b3b8 100%);
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  border-color: var(--primary-color);
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all 0.3s ease;
}

.stat-card-primary .stat-icon {
  background: linear-gradient(135deg, rgba(64, 158, 255, 0.1) 0%, rgba(102, 177, 255, 0.1) 100%);
  color: var(--primary-color);
}

.stat-card-success .stat-icon {
  background: linear-gradient(135deg, rgba(103, 194, 58, 0.1) 0%, rgba(133, 206, 97, 0.1) 100%);
  color: #67c23a;
}

.stat-card-warning .stat-icon {
  background: linear-gradient(135deg, rgba(230, 162, 60, 0.1) 0%, rgba(240, 199, 138, 0.1) 100%);
  color: #e6a23c;
}

.stat-card-danger .stat-icon {
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.1) 0%, rgba(248, 152, 152, 0.1) 100%);
  color: #f56c6c;
}

.stat-card-info .stat-icon {
  background: linear-gradient(135deg, rgba(144, 147, 153, 0.1) 0%, rgba(177, 179, 184, 0.1) 100%);
  color: #909399;
}

.stat-card:hover .stat-icon {
  transform: scale(1.1);
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  margin-bottom: 4px;
}

.stat-trend {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 12px;
  font-weight: 500;
  padding: 2px 8px;
  border-radius: 12px;
}

.stat-trend.trend-up {
  color: #67c23a;
  background: rgba(103, 194, 58, 0.1);
}

.stat-trend.trend-down {
  color: #f56c6c;
  background: rgba(245, 108, 108, 0.1);
}

/* 响应式 */
@media (max-width: 768px) {
  .stat-card {
    padding: var(--spacing-md);
  }

  .stat-icon {
    width: 48px;
    height: 48px;
  }

  .stat-value {
    font-size: 24px;
  }
}
</style>
