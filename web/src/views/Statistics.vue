<template>
  <div class="statistics">
    <n-card :bordered="false">
      <n-page-header title="统计分析" />

      <n-space vertical :size="24" fill style="width: 100%">
        <!-- 项目统计 -->
        <n-card :bordered="false" :title="null">
          <template #header>
            <h3>项目统计</h3>
          </template>
          <n-data-table
            v-if="stats.project_counts && stats.project_counts.length > 0"
            :columns="projectColumns"
            :data="stats.project_counts"
            :bordered="false"
            :striped="true"
          />
          <n-empty v-else description="暂无项目数据" />
        </n-card>

        <!-- 开发者统计 -->
        <n-card :bordered="false" :title="null">
          <template #header>
            <h3>开发者统计</h3>
          </template>
          <n-data-table
            v-if="stats.author_counts && stats.author_counts.length > 0"
            :columns="authorColumns"
            :data="stats.author_counts"
            :bordered="false"
            :striped="true"
          />
          <n-empty v-else description="暂无开发者数据" />
        </n-card>

        <!-- 趋势分析 -->
        <n-card :bordered="false" :title="null">
          <template #header>
            <div
              style="
                display: flex;
                justify-content: space-between;
                align-items: center;
              "
            >
              <h3>代码质量趋势</h3>
              <n-space>
                <n-select
                  v-model:value="trendDays"
                  @update:value="fetchTrends"
                  style="width: 120px"
                  :options="[
                    { label: '最近7天', value: 7 },
                    { label: '最近30天', value: 30 },
                    { label: '最近90天', value: 90 }
                  ]"
                />
                <n-select
                  v-model:value="trendInterval"
                  @update:value="fetchTrends"
                  style="width: 100px"
                  :options="[
                    { label: '按天', value: 'daily' },
                    { label: '按周', value: 'weekly' }
                  ]"
                />
              </n-space>
            </div>
          </template>

          <!-- 分数趋势图 -->
          <div
            v-if="trendData.trend_data && trendData.trend_data.length > 0"
            style="height: 300px"
          >
            <h4>审查分数趋势</h4>
            <div ref="scoreChartRef" style="height: 250px"></div>
          </div>

          <!-- 审查数量趋势 -->
          <div
            v-if="trendData.trend_data && trendData.trend_data.length > 0"
            style="height: 300px; margin-top: 20px"
          >
            <h4>审查数量趋势</h4>
            <div ref="countChartRef" style="height: 250px"></div>
          </div>

          <n-empty
            v-if="!trendData.trend_data || trendData.trend_data.length === 0"
            description="暂无趋势数据"
          />
        </n-card>

        <!-- 整体趋势 -->
        <n-card :bordered="false" :title="null">
          <template #header>
            <h3>整体统计</h3>
          </template>
          <n-grid :cols="4" :x-gap="16">
            <n-gi>
              <n-statistic label="总提交数" :value="totalCommits" />
            </n-gi>
            <n-gi>
              <n-statistic
                label="平均分数"
                :value="averageScore"
                :precision="1"
              >
                <template #prefix>
                  <n-icon :color="getScoreColor(averageScore)" :component="TrendingUp" />
                </template>
              </n-statistic>
            </n-gi>
            <n-gi>
              <n-statistic label="参与人数" :value="authorCount" />
            </n-gi>
            <n-gi>
              <n-statistic label="项目数量" :value="projectCount" />
            </n-gi>
          </n-grid>
        </n-card>
      </n-space>
    </n-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, h } from "vue";
import { useMessage } from "naive-ui";
import { TrendingUp } from "@vicons/ionicons5";
import { reviewApi } from "@/api/review";
import * as echarts from "echarts";
import { NTag } from "naive-ui";

const message = useMessage();

const stats = ref({});
const loading = ref(false);
const trendData = ref({});
const trendDays = ref(30);
const trendInterval = ref("daily");
const scoreChartRef = ref(null);
const countChartRef = ref(null);
let scoreChart = null;
let countChart = null;

// 项目表格列定义
const projectColumns = [
  {
    title: "项目名称",
    key: "name",
    width: 200,
    ellipsis: {
      tooltip: true
    }
  },
  {
    title: "提交次数",
    key: "count",
    width: 120
  },
  {
    title: "平均分数",
    key: "avg_score",
    width: 120,
    render: (row) => {
      const score = getAverageScore(row.name, "project");
      return h(NTag, {
        type: getScoreType(score),
        size: "small"
      }, {
        default: () => score.toFixed(1)
      });
    }
  }
];

// 开发者表格列定义
const authorColumns = [
  {
    title: "开发者",
    key: "name",
    width: 150
  },
  {
    title: "提交次数",
    key: "count",
    width: 120
  },
  {
    title: "平均分数",
    key: "avg_score",
    width: 120,
    render: (row) => {
      const score = getAverageScore(row.name, "author");
      return h(NTag, {
        type: getScoreType(score),
        size: "small"
      }, {
        default: () => score.toFixed(1)
      });
    }
  },
  {
    title: "代码行数",
    key: "code_lines",
    width: 120,
    render: (row) => {
      return getCodeLines(row.name);
    }
  }
];

const fetchStats = async () => {
  loading.value = true;
  try {
    const data = await reviewApi.getStats();
    stats.value = data;
  } catch (error) {
    console.error("获取统计数据失败:", error);
    message.error("获取统计数据失败");
  } finally {
    loading.value = false;
  }
};

const getAverageScore = (name, type) => {
  if (type === "project") {
    const item = stats.value.project_scores?.find((s) => s.name === name);
    return item?.average_score || 0;
  } else {
    const item = stats.value.author_scores?.find((s) => s.name === name);
    return item?.average_score || 0;
  }
};

const getCodeLines = (name) => {
  const item = stats.value.author_code_lines?.find((s) => s.name === name);
  return item?.code_lines || 0;
};

const totalCommits = computed(() => {
  return (
    stats.value.project_counts?.reduce((sum, item) => sum + item.count, 0) || 0
  );
});

const averageScore = computed(() => {
  if (!stats.value.project_scores || stats.value.project_scores.length === 0)
    return 0;
  const sum = stats.value.project_scores.reduce(
    (sum, item) => sum + item.average_score,
    0,
  );
  return sum / stats.value.project_scores.length;
});

const authorCount = computed(() => {
  return stats.value.author_counts?.length || 0;
});

const projectCount = computed(() => {
  return stats.value.project_counts?.length || 0;
});

const getScoreType = (score) => {
  if (typeof score !== "number" || isNaN(score)) return "default";
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "error";
};

const getScoreColor = (score) => {
  if (typeof score !== "number" || isNaN(score)) return "#909399";
  if (score >= 80) return "#67c23a";
  if (score >= 60) return "#e6a23c";
  return "#f56c6c";
};

// 获取趋势数据
const fetchTrends = async () => {
  try {
    const data = await reviewApi.getTrends({
      days: trendDays.value,
      interval: trendInterval.value,
    });
    trendData.value = data;

    // 等待 DOM 更新后渲染图表
    await nextTick();
    renderCharts();
  } catch (error) {
    console.error("获取趋势数据失败:", error);
  }
};

// 渲染图表
const renderCharts = () => {
  if (!trendData.value.trend_data || trendData.value.trend_data.length === 0) {
    return;
  }

  const trendDataList = trendData.value.trend_data;
  const xAxisData = trendDataList.map((item) => {
    // 格式化日期显示
    if (trendInterval.value === "weekly") {
      return `第${item.period.week}周`;
    }
    return item.period;
  });

  // 分数趋势图
  if (scoreChartRef.value) {
    if (!scoreChart) {
      scoreChart = echarts.init(scoreChartRef.value);
    }
    scoreChart.setOption({
      tooltip: {
        trigger: "axis",
      },
      xAxis: {
        type: "category",
        data: xAxisData,
      },
      yAxis: {
        type: "value",
        name: "分数",
        min: 0,
        max: 100,
      },
      series: [
        {
          name: "平均分",
          type: "line",
          data: trendDataList.map((item) => item.avg_score.toFixed(1)),
          smooth: true,
          lineStyle: {
            width: 3,
            color: "#409EFF",
          },
          itemStyle: {
            color: "#409EFF",
          },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: "rgba(64, 158, 255, 0.3)" },
              { offset: 1, color: "rgba(64, 158, 255, 0.05)" },
            ]),
          },
        },
        {
          name: "最高分",
          type: "line",
          data: trendDataList.map((item) => item.max_score),
          smooth: true,
          lineStyle: {
            type: "dashed",
            color: "#67C23A",
          },
        },
        {
          name: "最低分",
          type: "line",
          data: trendDataList.map((item) => item.min_score),
          smooth: true,
          lineStyle: {
            type: "dashed",
            color: "#F56C6C",
          },
        },
      ],
      legend: {
        data: ["平均分", "最高分", "最低分"],
      },
    });
  }

  // 审查数量趋势图
  if (countChartRef.value) {
    if (!countChart) {
      countChart = echarts.init(countChartRef.value);
    }
    countChart.setOption({
      tooltip: {
        trigger: "axis",
        axisPointer: {
          type: "shadow",
        },
      },
      xAxis: {
        type: "category",
        data: xAxisData,
      },
      yAxis: {
        type: "value",
        name: "数量",
      },
      series: [
        {
          name: "审查次数",
          type: "bar",
          data: trendDataList.map((item) => item.review_count),
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: "#83bff6" },
              { offset: 1, color: "#188df0" },
            ]),
          },
          barWidth: "60%",
        },
      ],
      legend: {
        data: ["审查次数"],
      },
    });
  }
};

onMounted(() => {
  fetchStats();
  fetchTrends();

  // 监听窗口大小变化，调整图表大小
  window.addEventListener("resize", () => {
    scoreChart?.resize();
    countChart?.resize();
  });
});
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
}

h3 {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 600;
  color: #34495e;
}
</style>
