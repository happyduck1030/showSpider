<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  data: {
    type: Object,
    required: true
  }
})

const chartRef = ref(null)
let chart = null

const initChart = () => {
  if (!chartRef.value) return
  
  chart = echarts.init(chartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#E5E7EB',
      borderWidth: 1,
      textStyle: {
        color: '#374151'
      }
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: {
        color: '#6B7280'
      },
      itemWidth: 12,
      itemHeight: 12
    },
    series: [
      {
        name: '情感分布',
        type: 'pie',
        radius: ['55%', '80%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 8,
          borderColor: '#fff',
          borderWidth: 3
        },
        label: {
          show: false
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 18,
            fontWeight: 'bold',
            color: '#1F2937'
          }
        },
        data: [
          { value: props.data.positive || 0, name: '正面', itemStyle: { color: '#10B981' } },
          { value: props.data.negative || 0, name: '负面', itemStyle: { color: '#EF4444' } },
          { value: props.data.neutral || 0, name: '中性', itemStyle: { color: '#6B7280' } }
        ]
      }
    ]
  }
  
  chart.setOption(option)
}

const updateChart = () => {
  if (chart) {
    chart.setOption({
      series: [
        {
          data: [
            { value: props.data.positive || 0, name: '正面', itemStyle: { color: '#10B981' } },
            { value: props.data.negative || 0, name: '负面', itemStyle: { color: '#EF4444' } },
            { value: props.data.neutral || 0, name: '中性', itemStyle: { color: '#6B7280' } }
          ]
        }
      ]
    })
  }
}

watch(() => props.data, () => {
  updateChart()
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

<template>
  <div ref="chartRef" class="w-full h-64"></div>
</template>
