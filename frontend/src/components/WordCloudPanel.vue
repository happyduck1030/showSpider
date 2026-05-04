<template>
  <div class="card h-full">
    <div class="card-header">词云分析</div>
    <div class="card-body">
      <div ref="chartRef" class="w-full h-[350px]"></div>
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
    backgroundColor: 'transparent',
    tooltip: {
      show: true,
      formatter: (params) => `${params.name}: ${params.value}`
    },
    series: [{
      type: 'wordCloud',
      shape: 'circle',
      left: 'center',
      top: 'center',
      width: '90%',
      height: '90%',
      sizeRange: [14, 60],
      rotationRange: [-45, 45],
      rotationStep: 15,
      gridSize: 8,
      drawOutOfBound: false,
      textStyle: {
        fontFamily: 'Inter, sans-serif',
        fontWeight: 'bold',
        color: () => {
          const colors = ['#0052CC', '#36B37E', '#FFAB00', '#FF5630', '#6554C0', '#00B8D9']
          return colors[Math.floor(Math.random() * colors.length)]
        }
      },
      data: store.wordcloud.map(item => ({
        name: item.name,
        value: item.value
      }))
    }]
  }

  chart.setOption(option)
}

watch(() => store.wordcloud, () => {
  if (chart) {
    chart.setOption({
      series: [{
        data: store.wordcloud.map(item => ({
          name: item.name,
          value: item.value
        }))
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
