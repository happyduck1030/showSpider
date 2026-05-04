<template>
  <transition name="slide">
    <div
      v-if="show"
      class="fixed top-0 left-0 right-0 z-50 bg-[#FF5630] text-white px-6 py-4 shadow-lg"
    >
      <div class="max-w-[1600px] mx-auto flex items-center justify-between">
        <div class="flex items-center gap-4">
          <div class="w-10 h-10 rounded-full bg-white bg-opacity-20 flex items-center justify-center animate-pulse">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <div>
            <div class="font-bold text-lg">🚨 舆情预警</div>
            <div class="text-sm opacity-90">{{ alertReason }}</div>
          </div>
        </div>
        <div class="flex items-center gap-4">
          <span class="text-sm">{{ currentTime }}</span>
          <button
            class="px-4 py-2 bg-white bg-opacity-20 hover:bg-opacity-30 rounded transition-colors"
            @click="dismiss"
          >
            关闭
          </button>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'
import { useMonitorStore } from '../stores/monitor'

const store = useMonitorStore()
const show = ref(false)
const currentTime = ref('')

const alertReason = computed(() => '负面舆情激增，请及时关注')

watch(() => store.alertStatus, (newStatus) => {
  if (newStatus === 'active') {
    show.value = true
  }
}, { immediate: true })

const updateTime = () => {
  currentTime.value = new Date().toLocaleString('zh-CN')
}

let timeInterval = null

const dismiss = () => {
  show.value = false
}

onUnmounted(() => {
  if (timeInterval) clearInterval(timeInterval)
})
</script>

<style scoped>
.slide-enter-active,
.slide-leave-active {
  transition: transform 0.3s ease;
}

.slide-enter-from,
.slide-leave-to {
  transform: translateY(-100%);
}
</style>
