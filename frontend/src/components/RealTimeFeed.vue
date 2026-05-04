<template>
  <div class="card">
    <div class="card-header flex items-center justify-between">
      <span>最新舆情</span>
      <div class="flex gap-2">
        <button
          v-for="s in sentiments"
          :key="s.value"
          class="px-3 py-1 text-xs rounded-full transition-colors"
          :class="selectedSentiment === s.value
            ? 'bg-[#0052CC] text-white'
            : 'bg-[#F7F8FA] text-[#6B778C] hover:bg-[#DFE1E6]'"
          @click="selectedSentiment = s.value"
        >
          {{ s.label }}
        </button>
      </div>
    </div>
    <div class="card-body p-0">
      <div class="max-h-[400px] overflow-y-auto">
        <div
          v-for="post in posts"
          :key="post._id"
          class="p-4 border-b border-[#DFE1E6] hover:bg-[#F7F8FA] transition-colors"
        >
          <div class="flex items-start gap-3">
            <div class="flex-1">
              <div class="flex items-center gap-2 mb-1">
                <span class="px-2 py-0.5 text-xs rounded" :class="getSourceClass(post.source)">
                  {{ post.source === 'douban' ? '豆瓣' : '微博' }}
                </span>
                <span class="text-sm text-[#6B778C]">{{ post.user }}</span>
                <span class="text-xs text-[#97A0AF]">{{ formatTime(post.timestamp) }}</span>
              </div>
              <p class="text-sm text-[#172B4D] line-clamp-2">{{ post.content }}</p>
              <div class="mt-2 flex items-center gap-3">
                <span
                  class="badge"
                  :class="getSentimentClass(post.sentiment)"
                >
                  {{ getSentimentLabel(post.sentiment) }}
                </span>
                <span v-if="post.confidence" class="text-xs text-[#97A0AF]">
                  置信度: {{ (post.confidence * 100).toFixed(0) }}%
                </span>
              </div>
            </div>
          </div>
        </div>
        <div v-if="posts.length === 0" class="p-8 text-center text-[#97A0AF]">
          暂无数据
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useMonitorStore } from '../stores/monitor'

const store = useMonitorStore()
const selectedSentiment = ref(null)

const sentiments = [
  { label: '全部', value: null },
  { label: '正面', value: 'positive' },
  { label: '负面', value: 'negative' },
  { label: '中性', value: 'neutral' }
]

const posts = computed(() => store.posts)

watch(selectedSentiment, (val) => {
  store.fetchPosts(store.currentKeyword, 1, 20, val)
})

const getSourceClass = (source) => {
  return source === 'douban'
    ? 'bg-[#E3FCEF] text-[#006644]'
    : 'bg-[#FFEBE6] text-[#BF2600]'
}

const getSentimentClass = (sentiment) => {
  const classes = {
    positive: 'badge-positive',
    negative: 'badge-negative',
    neutral: 'badge-neutral'
  }
  return classes[sentiment] || 'badge-neutral'
}

const getSentimentLabel = (sentiment) => {
  const labels = {
    positive: '正面',
    negative: '负面',
    neutral: '中性'
  }
  return labels[sentiment] || '未知'
}

const formatTime = (time) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>
