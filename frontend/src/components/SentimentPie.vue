<template>
  <div class="card h-full">
    <div class="card-header">情感分布</div>
    <div class="card-body">
      <div ref="chartRef" class="w-full h-[280px]"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { useMonitorStore } from '../stores/monitor'

const store = useMonitorStore()
const chartRef = ref(null)
let chart = null

const initChart = () => {
  if (!chartRef.value) return

  chart = echarts.init(chartRef.value)

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      right: 20,
      top: 'center',
      textStyle: {
        color: '#6B778C'
      }
    },
    series: [
      {
        name: '情感分布',
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 4,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: false,
          position: 'center'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 18,
            fontWeight: 'bold'
          }
        },
        data: [
          { value: 0, name: '正面', itemStyle: { color: '#36B37E' } },
          { value: 0, name: '负面', itemStyle: { color: '#FF5630' } },
          { value: 0, name: '中性', itemStyle: { color: '#6B778C' } }
        ]
      }
    ]
  }

  chart.setOption(option)
}

watch(() => store.summary, (newSummary) => {
  if (chart && newSummary) {
    chart.setOption({
      series: [{
        data: [
          { value: newSummary.positive, name: '正面', itemStyle: { color: '#36B37E' } },
          { value: newSummary.negative, name: '负面', itemStyle: { color: '#FF5630' } },
          { value: newSummary.neutral, name: '中性', itemStyle: { color: '#6B778C' } }
        ]
      }]
    })
  }
}, { deep: true })

onMounted(() => {
  initChart()
  window.addEventListener('resize', () => chart?.resize())
})

onUnmounted(() => {
  window.removeEventListener('resize', () => chart?.resize())
  chart?.dispose()
})
</script>
