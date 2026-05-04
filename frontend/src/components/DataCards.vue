<template>
  <div class="space-y-4">
    <div class="card p-5">
      <div class="flex items-center justify-between">
        <div>
          <div class="text-sm text-[#6B778C]">预警次数</div>
          <div class="text-2xl font-bold text-[#FF5630]">{{ alertCount }}</div>
        </div>
        <div class="w-12 h-12 rounded-full bg-[#FFEBE6] flex items-center justify-center">
          <svg class="w-6 h-6 text-[#FF5630]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
      </div>
    </div>

    <div class="card p-5">
      <div class="flex items-center justify-between">
        <div>
          <div class="text-sm text-[#6B778C]">数据来源</div>
          <div class="text-2xl font-bold text-[#172B4D]">2</div>
        </div>
        <div class="flex gap-2">
          <span class="px-2 py-1 bg-[#E3FCEF] text-[#006644] text-xs rounded">豆瓣</span>
          <span class="px-2 py-1 bg-[#FFEBE6] text-[#BF2600] text-xs rounded">微博</span>
        </div>
      </div>
    </div>

    <div class="card p-5">
      <div class="text-sm text-[#6B778C] mb-3">情感占比</div>
      <div class="space-y-2">
        <div class="flex items-center gap-2">
          <div class="w-12 text-sm text-[#36B37E]">{{ positivePercent }}%</div>
          <div class="flex-1 h-2 bg-[#E3FCEF] rounded-full">
            <div class="h-full bg-[#36B37E] rounded-full" :style="{ width: positivePercent + '%' }"></div>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <div class="w-12 text-sm text-[#6B778C]">{{ neutralPercent }}%</div>
          <div class="flex-1 h-2 bg-[#EAE6FF] rounded-full">
            <div class="h-full bg-[#6B778C] rounded-full" :style="{ width: neutralPercent + '%' }"></div>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <div class="w-12 text-sm text-[#FF5630]">{{ negativePercent }}%</div>
          <div class="flex-1 h-2 bg-[#FFEBE6] rounded-full">
            <div class="h-full bg-[#FF5630] rounded-full" :style="{ width: negativePercent + '%' }"></div>
          </div>
        </div>
      </div>
    </div>

    <div class="card p-5">
      <div class="text-sm text-[#6B778C] mb-3">最新预警</div>
      <div v-if="latestAlert" class="p-3 bg-[#FFEBE6] rounded-lg">
        <div class="text-sm font-medium text-[#BF2600]">{{ latestAlert.reason }}</div>
        <div class="text-xs text-[#6B778C] mt-1">{{ formatTime(latestAlert.trigger_time) }}</div>
      </div>
      <div v-else class="text-sm text-[#97A0AF]">暂无预警</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useMonitorStore } from '../stores/monitor'

const store = useMonitorStore()

const summary = computed(() => store.summary)
const total = computed(() => summary.value?.total || 0)
const positivePercent = computed(() => summary.value?.total ? Math.round(summary.value.positive / summary.value.total * 100) : 0)
const neutralPercent = computed(() => summary.value?.total ? Math.round(summary.value.neutral / summary.value.total * 100) : 0)
const negativePercent = computed(() => summary.value?.total ? Math.round(summary.value.negative / summary.value.total * 100) : 0)

const alertCount = computed(() => 0)

const latestAlert = computed(() => null)

const formatTime = (time) => {
  if (!time) return ''
  return new Date(time).toLocaleString('zh-CN')
}
</script>
