<template>
  <div
    class="stat-card"
    :class="`stat-card-${type}`"
  >
    <div class="stat-icon">
      <n-icon :size="32">
        <component :is="icon" />
      </n-icon>
    </div>
    <div class="stat-content">
      <div class="stat-label">
        {{ label }}
      </div>
      <div class="stat-value">
        {{ displayValue }}
      </div>
      <div
        v-if="trend"
        class="stat-trend"
        :class="trendClass"
      >
        <n-icon :size="14">
          <CaretUp v-if="trend > 0" />
          <CaretDown v-else />
        </n-icon>
        <span>{{ Math.abs(trend) }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { CaretUp, CaretDown } from '@vicons/ionicons5'
import { formatNumber } from '@/utils/format'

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
    validator: (value) =>
      ['primary', 'success', 'warning', 'danger', 'info'].includes(value)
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
    return formatNumber(props.value)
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
  padding: 20px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  border: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  gap: 16px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.stat-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  width: 4px;
  height: 100%;
  transition: all 0.3s ease;
}

.stat-card-primary::before {
  background: linear-gradient(180deg, #009688 0%, #33a99e 100%);
}

.stat-card-success::before {
  background: linear-gradient(180deg, #13c2c2 0%, #3fc9c9 100%);
}

.stat-card-warning::before {
  background: linear-gradient(180deg, #fa8c16 0%, #fb9d42 100%);
}

.stat-card-danger::before {
  background: linear-gradient(180deg, #f5222d 0%, #f64c4c 100%);
}

.stat-card-info::before {
  background: linear-gradient(180deg, #909399 0%, #a6a9ad 100%);
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  border-color: #009688;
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
  background: linear-gradient(135deg, rgba(0, 150, 136, 0.1) 0%, rgba(51, 169, 158, 0.1) 100%);
  color: #009688;
}

.stat-card-success .stat-icon {
  background: linear-gradient(135deg, rgba(19, 194, 194, 0.1) 0%, rgba(63, 201, 201, 0.1) 100%);
  color: #13c2c2;
}

.stat-card-warning .stat-icon {
  background: linear-gradient(135deg, rgba(250, 140, 22, 0.1) 0%, rgba(251, 157, 66, 0.1) 100%);
  color: #fa8c16;
}

.stat-card-danger .stat-icon {
  background: linear-gradient(135deg, rgba(245, 34, 45, 0.1) 0%, rgba(246, 76, 76, 0.1) 100%);
  color: #f5222d;
}

.stat-card-info .stat-icon {
  background: linear-gradient(135deg, rgba(144, 147, 153, 0.1) 0%, rgba(166, 169, 173, 0.1) 100%);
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
  color: #909399;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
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
  color: #13c2c2;
  background: rgba(19, 194, 194, 0.1);
}

.stat-trend.trend-down {
  color: #f5222d;
  background: rgba(245, 34, 45, 0.1);
}

@media (max-width: 768px) {
  .stat-card {
    padding: 16px;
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
