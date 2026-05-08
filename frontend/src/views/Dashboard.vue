<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import { useMonitorStore } from '../stores/monitor';
import { useRouter } from 'vue-router';
import Card from '../components/ui/Card.vue';
import CardHeader from '../components/ui/CardHeader.vue';
import CardContent from '../components/ui/CardContent.vue';
import Button from '../components/ui/Button.vue';
import Badge from '../components/ui/Badge.vue';
import StatsCard from '../components/StatsCard.vue';
import SentimentPieChart from '../components/SentimentPieChart.vue';
import TrendChart from '../components/TrendChart.vue';
import WordCloudChart from '../components/WordCloudChart.vue';

const router = useRouter();
const store = useMonitorStore();
const currentTime = ref('');
const currentFilter = ref('全部');
const isRefreshingSummary = ref(false);
const isScraping = ref(false);
const scrapeProgress = ref('');
const realtimePosts = ref([]);
const analyzedCount = ref(0);
const totalCount = ref(0);

const displayPosts = computed(() => {
  if (isScraping.value) {
    return realtimePosts.value;
  }
  return store.posts || [];
});

const updateTime = () => {
  const now = new Date();
  currentTime.value = now.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  });
};

const filterPosts = (filter) => {
  const sentimentMap = { '全部': null, '正面': 'positive', '负面': 'negative', '中性': 'neutral' };
  store.fetchPosts(store.currentKeyword, 1, 100, sentimentMap[filter]);
};

const formatTime = (time) => {
  if (!time) return '';
  const date = new Date(time);
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  });
};

const totalPercent = () => {
  if (!store.summary) return { positive: 0, negative: 0, neutral: 0 };
  const total = store.summary.total || 1;
  return {
    positive: Math.round((store.summary.positive / total) * 100),
    negative: Math.round((store.summary.negative / total) * 100),
    neutral: Math.round((store.summary.neutral / total) * 100)
  };
};

const goToSettings = () => {
  router.push('/settings');
};

const startScrape = async () => {
  if (!store.currentKeyword) {
    alert('请先选择一个监控关键词');
    return;
  }
  if (isScraping.value) return;

  console.log('[Frontend] 开始爬取, keyword:', store.currentKeyword);
  isScraping.value = true;
  realtimePosts.value = [];
  analyzedCount.value = 0;
  totalCount.value = 0;
  scrapeProgress.value = '正在连接...';

  try {
    const url = `/api/dashboard/scrape/stream?keyword=${encodeURIComponent(store.currentKeyword)}&sources=douban`;
    console.log('[Frontend] 发送请求到:', url);

    const response = await fetch(url);

    console.log('[Frontend] 收到响应, status:', response.status);

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const event = JSON.parse(line.slice(6));
            handleSSEEvent(event);
          } catch (e) {
            console.error('解析SSE事件失败:', e);
          }
        }
      }
    }
  } catch (e) {
    scrapeProgress.value = '爬取失败: ' + e.message;
    isScraping.value = false;
  } finally {
    await store.fetchAll(store.currentKeyword);
    realtimePosts.value = [];
    scrapeProgress.value = '爬取完成';
    isScraping.value = false;
  }
};

const handleSSEEvent = (event) => {
  switch (event.type) {
    case 'scraped':
      scrapeProgress.value = `获取到 ${event.source === 'douban' ? '豆瓣' : '微博'} 帖子`;
      break;
    case 'status':
      scrapeProgress.value = event.message;
      break;
    case 'existing':
      analyzedCount.value++;
      const existingPost = event.data;
      existingPost._id = existingPost._id || `existing_${existingPost.url_hash}`;
      realtimePosts.value.push(existingPost);
      break;
    case 'posts_json':
      totalCount.value = event.count;
      scrapeProgress.value = `准备分析 ${event.count} 条评论`;
      break;
    case 'analyzed':
      analyzedCount.value++;
      const post = event.data;
      post._id = `temp_${event.index}`;
      realtimePosts.value.push(post);
      scrapeProgress.value = `分析中 ${analyzedCount.value}/${totalCount.value}`;
      break;
    case 'complete':
      scrapeProgress.value = `完成！共 ${event.total} 条，新分析 ${event.analyzed} 条`;
      break;
    case 'error':
      scrapeProgress.value = `错误: ${event.message}`;
      break;
  }
};

let timeInterval = null;
let refreshInterval = null;

onMounted(async () => {
  updateTime();
  timeInterval = setInterval(updateTime, 1000);
  await store.fetchMonitors();
  if (store.currentKeyword) {
    await store.fetchAll(store.currentKeyword);
    refreshInterval = setInterval(() => {
      store.fetchAll(store.currentKeyword);
    }, 60000);
  }
});

onUnmounted(() => {
  if (timeInterval) clearInterval(timeInterval);
  if (refreshInterval) clearInterval(refreshInterval);
});

const onKeywordChange = () => {
  if (store.currentKeyword) {
    store.fetchAll(store.currentKeyword);
  }
};

const refreshAiSummary = async () => {
  if (!store.currentKeyword) return;
  isRefreshingSummary.value = true;
  try {
    await store.refreshAiSummary(store.currentKeyword);
  } finally {
    isRefreshingSummary.value = false;
  }
};

watch(() => store.currentKeyword, (newKeyword) => {
  if (newKeyword) {
    store.fetchAll(newKeyword);
  }
});
</script>

<template>
  <div class="min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-100">
    <header class="sticky top-0 z-50 bg-white/80 backdrop-blur-lg border-b border-slate-200">
      <div class="max-w-7xl mx-auto px-6 py-4">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <div class="w-10 h-10 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center">
              <svg class="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
            </div>
            <div>
              <h1 class="text-xl font-bold text-slate-900">舆情监控系统</h1>
              <p class="text-sm text-slate-500">{{ currentTime }}</p>
            </div>
          </div>
          <div class="flex items-center gap-4">
            <select
              v-if="store.monitors.length > 1"
              v-model="store.currentKeyword"
              class="px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              @change="onKeywordChange"
            >
              <option v-for="m in store.monitors" :key="m._id" :value="m.keyword">
                {{ m.keyword }}
              </option>
            </select>
            <Badge v-if="store.currentKeyword" :variant="store.alertStatus === 'normal' ? 'positive' : 'danger'">
              {{ store.alertStatus === 'normal' ? '系统正常' : '预警中' }}
            </Badge>
            <Button variant="ghost" @click="goToSettings">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              系统设置
            </Button>
          </div>
        </div>
      </div>
    </header>

    <div v-if="!store.currentKeyword || store.monitors.length === 0" class="flex items-center justify-center h-96">
      <div class="text-center">
        <svg class="w-24 h-24 mx-auto mb-6 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
        <h2 class="text-2xl font-bold text-slate-700 mb-2">暂无监控任务</h2>
        <p class="text-slate-500 mb-6">添加关键词开始监控舆情数据</p>
        <Button variant="primary" @click="goToSettings">
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
          </svg>
          去添加监控关键词
        </Button>
      </div>
    </div>

    <main v-else class="max-w-7xl mx-auto px-6 py-8">
      <div class="mb-6 flex items-center justify-between">
        <div>
          <h2 class="text-2xl font-bold text-slate-900">{{ store.currentKeyword }}</h2>
          <p class="text-slate-500">实时舆情监控 · AI 情感分析</p>
        </div>
        <div class="flex items-center gap-4">
          <div v-if="isScraping || scrapeProgress" class="flex items-center gap-2 px-4 py-2 bg-blue-50 rounded-lg">
            <svg class="w-4 h-4 text-blue-500 animate-spin" v-if="isScraping" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <span class="text-sm text-blue-700">{{ scrapeProgress }}</span>
            <span v-if="totalCount > 0" class="text-xs text-blue-500">{{ analyzedCount }}/{{ totalCount }}</span>
          </div>
          <Button variant="primary" @click="startScrape" :disabled="isScraping">
            <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            {{ isScraping ? '爬取中...' : '开始爬取' }}
          </Button>
        </div>
      </div>

      <div class="grid grid-cols-4 gap-6 mb-6">
        <StatsCard
          title="监控总量"
          :value="store.summary?.total || 0"
          icon="database"
          variant="blue"
        />
        <StatsCard
          title="正面舆情"
          :value="store.summary?.positive || 0"
          :percent="totalPercent().positive + '%'"
          icon="thumbUp"
          variant="green"
        />
        <StatsCard
          title="负面舆情"
          :value="store.summary?.negative || 0"
          :percent="totalPercent().negative + '%'"
          icon="thumbDown"
          variant="red"
        />
        <StatsCard
          title="中性舆情"
          :value="store.summary?.neutral || 0"
          :percent="totalPercent().neutral + '%'"
          icon="minus"
          variant="gray"
        />
      </div>

      <div class="grid grid-cols-3 gap-6 mb-6">
        <Card class="col-span-1">
          <CardHeader>
            <h3 class="font-semibold text-slate-900">情感分布</h3>
          </CardHeader>
          <CardContent>
            <SentimentPieChart v-if="store.summary" :data="store.summary" />
            <div v-else class="h-64 flex items-center justify-center text-slate-400">
              加载中...
            </div>
          </CardContent>
        </Card>

        <Card class="col-span-2">
          <CardHeader>
            <div class="flex items-center justify-between w-full">
              <h3 class="font-semibold text-slate-900">AI 舆情分析总结</h3>
              <button
                @click="refreshAiSummary"
                class="flex items-center gap-1 px-3 py-1 text-sm text-blue-600 hover:text-blue-800 hover:bg-blue-50 rounded-lg transition-colors"
              >
                <svg class="w-4 h-4" :class="{ 'animate-spin': isRefreshingSummary }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                重新生成
              </button>
            </div>
          </CardHeader>
          <CardContent>
            <div v-if="store.aiSummary" class="space-y-4">
              <div class="p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl">
                <p class="text-slate-700 leading-relaxed">{{ store.aiSummary.summary }}</p>
              </div>
              <div class="flex items-center gap-3">
                <span class="text-sm text-slate-500">观众情绪：</span>
                <Badge :variant="store.aiSummary.main_sentiment === 'positive' ? 'positive' : store.aiSummary.main_sentiment === 'negative' ? 'danger' : 'neutral'">
                  {{ store.aiSummary.audience_mood }}
                </Badge>
              </div>
              <div v-if="store.aiSummary.key_themes && store.aiSummary.key_themes.length > 0">
                <span class="text-sm text-slate-500">热门主题：</span>
                <div class="flex flex-wrap gap-2 mt-2">
                  <Badge v-for="(theme, idx) in store.aiSummary.key_themes" :key="idx" variant="neutral" size="sm">
                    {{ theme }}
                  </Badge>
                </div>
              </div>
              <div v-if="store.aiSummary.recommendations" class="p-3 bg-amber-50 rounded-lg">
                <p class="text-sm text-amber-800">
                  <span class="font-medium">建议：</span>{{ store.aiSummary.recommendations }}
                </p>
              </div>
            </div>
            <div v-else class="h-64 flex items-center justify-center text-slate-400">
              正在生成 AI 总结...
            </div>
          </CardContent>
        </Card>
      </div>

      <div class="grid grid-cols-3 gap-6 mb-6">
        <Card class="col-span-2">
          <CardHeader>
            <h3 class="font-semibold text-slate-900">词云分析</h3>
          </CardHeader>
          <CardContent>
            <WordCloudChart v-if="store.wordcloud.length > 0" :data="store.wordcloud" />
            <div v-else class="h-64 flex items-center justify-center text-slate-400">
              暂无词云数据
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h3 class="font-semibold text-slate-900">最新舆情</h3>
          </CardHeader>
          <CardContent>
            <div class="space-y-3">
              <div v-for="post in (realtimePosts.length > 0 ? realtimePosts : (store.posts || [])).slice(0, 10)" :key="post._id" class="flex items-start gap-3 p-3 bg-slate-50 rounded-lg">
                <Badge :variant="post.sentiment === 'positive' ? 'positive' : post.sentiment === 'negative' ? 'danger' : 'neutral'" size="sm">
                  {{ post.source === 'douban' ? '豆瓣' : '微博' }}
                </Badge>
                <div class="flex-1 min-w-0">
                  <p class="text-sm text-slate-700 truncate">{{ post.content }}</p>
                  <p class="text-xs text-slate-400 mt-1">{{ formatTime(post.timestamp) }}</p>
                </div>
              </div>
              <div v-if="(!store.posts || store.posts.length === 0) && realtimePosts.length === 0" class="text-center text-slate-400 py-8">
                暂无舆情数据
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div class="flex items-center justify-between">
            <h3 class="font-semibold text-slate-900">舆情列表 ({{ store.posts?.length || 0 }} 条)</h3>
            <div class="flex gap-2">
              <Button
                v-for="filter in ['全部', '正面', '负面', '中性']"
                :key="filter"
                :variant="currentFilter === filter ? 'primary' : 'ghost'"
                size="sm"
                @click="currentFilter = filter; filterPosts(filter)"
              >
                {{ filter }}
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div class="space-y-4">
            <div
              v-for="post in displayPosts"
              :key="post._id"
              class="flex items-start gap-4 p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors"
            >
              <Badge :variant="post.sentiment === 'positive' ? 'positive' : post.sentiment === 'negative' ? 'danger' : 'neutral'">
                {{ post.sentiment === 'positive' ? '正面' : post.sentiment === 'negative' ? '负面' : '中性' }}
              </Badge>
              <div class="flex-1 min-w-0">
                <p class="text-slate-700">{{ post.content }}</p>
                <div class="flex items-center gap-4 mt-2 text-sm text-slate-400">
                  <span>{{ post.user }}</span>
                  <span>{{ post.source === 'douban' ? '豆瓣' : '微博' }}</span>
                  <span>{{ formatTime(post.timestamp) }}</span>
                </div>
              </div>
              <div class="flex items-center gap-4 text-sm text-slate-400">
                <span class="flex items-center gap-1">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
                  </svg>
                  {{ post.meta?.likes || 0 }}
                </span>
                <span class="flex items-center gap-1">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                  </svg>
                  {{ post.meta?.comments || 0 }}
                </span>
              </div>
            </div>
            <div v-if="(!store.posts || store.posts.length === 0) && realtimePosts.length === 0" class="py-12 text-center">
              <svg class="w-16 h-16 mx-auto mb-4 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              <p class="text-slate-500">暂无舆情数据</p>
              <p class="text-sm text-slate-400 mt-1">请在设置中添加监控关键词并爬取数据</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </main>
  </div>
</template>