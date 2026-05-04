<template>
  <div class="grid grid-cols-4 gap-6">
    <div class="card p-5">
      <div class="text-sm text-[#6B778C] mb-2">监控总量</div>
      <div class="text-3xl font-bold text-[#172B4D]">{{ summary?.total || 0 }}</div>
      <div class="text-xs text-[#97A0AF] mt-1">条数据</div>
    </div>

    <div class="card p-5">
      <div class="text-sm text-[#6B778C] mb-2">正面舆情</div>
      <div class="text-3xl font-bold text-[#36B37E]">{{ summary?.positive || 0 }}</div>
      <div class="text-xs text-[#97A0AF] mt-1">
        占比 {{ summary?.total ? Math.round(summary.positive / summary.total * 100) : 0 }}%
      </div>
    </div>

    <div class="card p-5">
      <div class="text-sm text-[#6B778C] mb-2">负面舆情</div>
      <div class="text-3xl font-bold text-[#FF5630]">{{ summary?.negative || 0 }}</div>
      <div class="text-xs text-[#97A0AF] mt-1">
        占比 {{ summary?.total ? Math.round(summary.negative / summary.total * 100) : 0 }}%
      </div>
    </div>

    <div class="card p-5">
      <div class="text-sm text-[#6B778C] mb-2">今日新增</div>
      <div class="text-3xl font-bold text-[#0052CC]">{{ summary?.today_new || 0 }}</div>
      <div class="text-xs text-[#97A0AF] mt-1">条</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useMonitorStore } from '../stores/monitor'

const store = useMonitorStore()
const summary = computed(() => store.summary)
</script>
