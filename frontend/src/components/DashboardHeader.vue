<template>
  <div class="bg-white rounded-lg border border-[#DFE1E6] shadow-sm">
    <div class="px-6 py-4 border-b border-[#DFE1E6] flex items-center justify-between">
      <div class="flex items-center gap-4">
        <h1 class="text-xl font-semibold text-[#172B4D]">舆情监控大屏</h1>
        <select
          v-model="currentKeyword"
          class="px-3 py-1.5 border border-[#DFE1E6] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[#0052CC]"
          @change="onKeywordChange"
        >
          <option v-for="m in monitors" :key="m._id" :value="m.keyword">
            {{ m.keyword }}
          </option>
        </select>
      </div>

      <div class="flex items-center gap-6">
        <div class="flex items-center gap-2">
          <div
            class="w-3 h-3 rounded-full"
            :class="alertStatus === 'active' ? 'bg-[#FF5630] animate-pulse' : 'bg-[#36B37E]'"
          ></div>
          <span class="text-sm font-medium" :class="alertStatus === 'active' ? 'text-[#FF5630]' : 'text-[#36B37E]'">
            {{ alertStatus === 'active' ? '预警中' : '正常' }}
          </span>
        </div>

        <div class="text-sm text-[#6B778C]">
          {{ currentTime }}
        </div>

        <router-link
          to="/settings"
          class="px-4 py-1.5 text-sm font-medium text-[#0052CC] hover:bg-[#DEEBFF] rounded transition-colors"
        >
          设置
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useMonitorStore } from '../stores/monitor'

const store = useMonitorStore()
const currentTime = ref('')

const currentKeyword = computed({
  get: () => store.currentKeyword,
  set: (val) => {
    store.currentKeyword = val
    store.fetchAll(val)
  }
})

const monitors = computed(() => store.monitors)
const alertStatus = computed(() => store.alertStatus)

const updateTime = () => {
  const now = new Date()
  currentTime.value = now.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

const onKeywordChange = () => {
  store.fetchAll(currentKeyword.value)
}

let timeInterval = null

onMounted(() => {
  updateTime()
  timeInterval = setInterval(updateTime, 1000)
  store.fetchMonitors()
})

onUnmounted(() => {
  if (timeInterval) clearInterval(timeInterval)
})
</script>
