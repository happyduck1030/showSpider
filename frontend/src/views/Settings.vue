<script setup>
import { ref, onMounted } from 'vue';
import { useMonitorStore } from '../stores/monitor';
import Card from '../components/ui/Card.vue';
import CardHeader from '../components/ui/CardHeader.vue';
import CardContent from '../components/ui/CardContent.vue';
import Button from '../components/ui/Button.vue';
import Badge from '../components/ui/Badge.vue';

const store = useMonitorStore();
const newKeyword = ref('');
const isScraping = ref(false);
const isScrapingAll = ref(false);
const scrapeResult = ref(null);
const scrapeProgress = ref('');
const scrapedPosts = ref([]);
const alertSettings = ref({
  negativeThreshold: 10,
  negativeRatio: 60,
  cooldownMinutes: 30
});
let scrapeThrottleTimer = null;

const throttleScrape = (callback, delay = 3000) => {
  if (scrapeThrottleTimer) {
    alert('请稍候，正在爬取中...');
    return true;
  }
  scrapeThrottleTimer = setTimeout(() => {
    scrapeThrottleTimer = null;
  }, delay);
  return false;
};

const addMonitor = async () => {
  if (!newKeyword.value.trim()) return;
  if (throttleScrape()) return;
  try {
    isScraping.value = true;
    await store.addMonitor(newKeyword.value.trim());
    newKeyword.value = '';
  } catch (e) {
    alert('添加失败，该关键词可能已存在');
  } finally {
    isScraping.value = false;
  }
};

const removeMonitor = async (id) => {
  if (confirm('确定要删除该监控任务吗？')) {
    await store.removeMonitor(id);
  }
};

const scrapeSingleMonitor = async (monitor) => {
  if (throttleScrape()) return;
  if (confirm(`立即爬取关键词"${monitor.keyword}"的数据？`)) {
    try {
      isScraping.value = true;
      scrapeResult.value = null;
      scrapedPosts.value = [];
      scrapeProgress.value = '正在连接...';

      const response = await fetch(`/api/monitors/${monitor._id}/scrape/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });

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

      scrapeProgress.value = '爬取完成！';
    } catch (e) {
      alert('爬取失败');
      scrapeProgress.value = '';
    } finally {
      isScraping.value = false;
    }
  }
};

const handleSSEEvent = (event) => {
  switch (event.type) {
    case 'scraped':
      scrapedPosts.value.unshift(event.data);
      scrapeProgress.value = `已爬取 ${event.source === 'douban' ? '豆瓣' : '微博'} 帖子: ${event.data.content?.slice(0, 30)}...`;
      break;
    case 'status':
      scrapeProgress.value = event.message;
      break;
    case 'analyzed':
      const idx = scrapedPosts.value.findIndex(p => p.url_hash === event.data.url_hash);
      if (idx !== -1) {
        scrapedPosts.value[idx] = event.data;
      }
      scrapeProgress.value = `AI分析 ${event.progress}: ${event.data.content?.slice(0, 30)}...`;
      break;
    case 'complete':
      scrapeProgress.value = `完成！共 ${event.total} 条，已分析 ${event.analyzed} 条`;
      scrapeResult.value = { total: event.total, analyzed: event.analyzed };
      break;
    case 'error':
      scrapeProgress.value = `错误: ${event.message}`;
      break;
  }
};

const scrapeAll = async () => {
  if (throttleScrape()) return;
  if (confirm('立即爬取所有监控关键词的数据？')) {
    try {
      isScrapingAll.value = true;
      await store.scrapeAllMonitors();
      alert('已开始爬取，请稍后刷新页面查看数据');
    } catch (e) {
      alert('爬取失败');
    } finally {
      isScrapingAll.value = false;
    }
  }
};

const startContinuous = async () => {
  try {
    await store.startContinuousScraper(30);
    alert('持续爬虫服务已启动，每30分钟自动爬取一次');
  } catch (e) {
    alert('启动失败');
  }
};

const stopContinuous = async () => {
  try {
    await store.stopContinuousScraper();
    alert('持续爬虫服务已停止');
  } catch (e) {
    alert('停止失败');
  }
};

const saveSettings = () => {
  alert('设置已保存');
};

const testAlert = async () => {
  try {
    await store.testAlert();
    alert('测试预警已发送');
  } catch (e) {
    alert('发送失败');
  }
};

const formatDate = (date) => {
  if (!date) return '';
  return new Date(date).toLocaleString('zh-CN');
};

const getSentimentColor = (sentiment) => {
  switch (sentiment) {
    case 'positive': return 'text-green-600 bg-green-50';
    case 'negative': return 'text-red-600 bg-red-50';
    default: return 'text-slate-600 bg-slate-50';
  }
};

onMounted(() => {
  store.fetchMonitors();
  store.fetchScraperStatus();
});
</script>

<template>
  <div class="min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-100">
    <header class="sticky top-0 z-50 bg-white/80 backdrop-blur-lg border-b border-slate-200">
      <div class="max-w-4xl mx-auto px-6 py-4">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <router-link to="/" class="flex items-center gap-2 text-slate-600 hover:text-slate-900 transition-colors">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
              </svg>
              返回大屏
            </router-link>
            <div class="h-6 w-px bg-slate-200"></div>
            <h1 class="text-xl font-bold text-slate-900">系统设置</h1>
          </div>
          <Badge :variant="store.scraperStatus.is_running ? 'positive' : 'neutral'">
            {{ store.scraperStatus.message }}
          </Badge>
        </div>
      </div>
    </header>

    <main class="max-w-4xl mx-auto px-6 py-8">
      <Card class="mb-6">
        <CardHeader>
          <div class="flex items-center justify-between">
            <h3 class="font-semibold text-slate-900">监控任务管理</h3>
            <div class="flex gap-2">
              <Button variant="primary" size="sm" @click="scrapeAll" :disabled="isScrapingAll || isScraping || store.monitors.length === 0 || scrapeThrottleTimer !== null">
                <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                爬取所有
              </Button>
              <Button v-if="!store.scraperStatus.is_running" variant="secondary" size="sm" @click="startContinuous">
                <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                </svg>
                启动持续爬虫
              </Button>
              <Button v-else variant="danger" size="sm" @click="stopContinuous">
                <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                停止持续爬虫
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div class="flex gap-4 mb-6">
            <input
              v-model="newKeyword"
              type="text"
              placeholder="输入关键词，如：哪吒2"
              class="flex-1 px-4 py-2.5 bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              @keyup.enter="addMonitor"
            />
            <Button variant="primary" @click="addMonitor" :disabled="isScraping || scrapeThrottleTimer !== null">
              <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
              </svg>
              {{ isScraping ? '添加并爬取中...' : '添加监控' }}
            </Button>
          </div>

          <div class="border border-slate-200 rounded-xl overflow-hidden">
            <table class="w-full">
              <thead class="bg-slate-50">
                <tr>
                  <th class="px-6 py-4 text-left text-sm font-semibold text-slate-700">关键词</th>
                  <th class="px-6 py-4 text-left text-sm font-semibold text-slate-700">数据源</th>
                  <th class="px-6 py-4 text-left text-sm font-semibold text-slate-700">创建时间</th>
                  <th class="px-6 py-4 text-left text-sm font-semibold text-slate-700">状态</th>
                  <th class="px-6 py-4 text-right text-sm font-semibold text-slate-700">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="monitor in store.monitors"
                  :key="monitor._id"
                  class="border-t border-slate-100 hover:bg-slate-50 transition-colors"
                >
                  <td class="px-6 py-4 font-medium text-slate-900">{{ monitor.keyword }}</td>
                  <td class="px-6 py-4">
                    <div class="flex gap-2">
                      <Badge
                        v-for="source in monitor.sources"
                        :key="source"
                        :variant="source === 'douban' ? 'positive' : 'warning'"
                        size="sm"
                      >
                        {{ source === 'douban' ? '豆瓣' : '微博' }}
                      </Badge>
                    </div>
                  </td>
                  <td class="px-6 py-4 text-sm text-slate-500">{{ formatDate(monitor.created_at) }}</td>
                  <td class="px-6 py-4">
                    <Badge :variant="monitor.active ? 'positive' : 'neutral'" size="sm">
                      {{ monitor.active ? '运行中' : '已停止' }}
                    </Badge>
                  </td>
                  <td class="px-6 py-4 text-right">
                    <Button variant="ghost" size="sm" class="text-blue-500 hover:text-blue-700 mr-2" @click="scrapeSingleMonitor(monitor)">
                      立即爬取
                    </Button>
                    <Button variant="ghost" size="sm" class="text-red-500 hover:text-red-700" @click="removeMonitor(monitor._id)">
                      删除
                    </Button>
                  </td>
                </tr>
              </tbody>
            </table>

            <div v-if="isScraping || scrapedPosts.length > 0" class="border-t border-slate-200 p-6 bg-slate-50">
              <h4 class="font-medium text-slate-900 mb-3 flex items-center gap-2">
                <svg class="w-4 h-4 text-blue-500 animate-spin" v-if="isScraping" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                实时爬取进度
              </h4>
              <p class="text-sm text-slate-600 mb-4" v-if="scrapeProgress">{{ scrapeProgress }}</p>
              <div v-if="scrapeResult" class="mb-4 p-3 bg-green-50 rounded-lg text-sm">
                <p class="text-green-700 font-medium">爬取完成！</p>
                <p class="text-green-600">共爬取 {{ scrapeResult.total }} 条，AI分析 {{ scrapeResult.analyzed }} 条</p>
              </div>
              <div v-if="scrapedPosts.length > 0" class="space-y-3">
                <div
                  v-for="post in scrapedPosts.slice(0, 10)"
                  :key="post.url_hash"
                  class="p-4 bg-white rounded-lg border border-slate-200 hover:border-slate-300 transition-colors"
                >
                  <div class="flex items-start justify-between gap-4">
                    <div class="flex-1">
                      <p class="text-slate-700 text-sm line-clamp-2">{{ post.content }}</p>
                      <div class="flex items-center gap-3 mt-2 text-xs text-slate-500">
                        <span v-if="post.source">来源: {{ post.source === 'douban' ? '豆瓣' : '微博' }}</span>
                        <span v-if="post.author">作者: {{ post.author }}</span>
                        <span v-if="post.time">{{ formatDate(post.time) }}</span>
                      </div>
                    </div>
                    <div v-if="post.sentiment" class="flex flex-col items-end gap-1">
                      <Badge :variant="getSentimentColor(post.sentiment)" size="sm">
                        {{ post.sentiment === 'positive' ? '正面' : post.sentiment === 'negative' ? '负面' : '中性' }}
                      </Badge>
                      <span v-if="post.sentiment_score" class="text-xs text-slate-500">
                        {{ (post.sentiment_score * 100).toFixed(0) }}%
                      </span>
                    </div>
                  </div>
                </div>
                <p v-if="scrapedPosts.length > 10" class="text-sm text-slate-500 text-center">
                  还有 {{ scrapedPosts.length - 10 }} 条数据...
                </p>
              </div>
            </div>
            <div v-if="store.monitors.length === 0" class="p-12 text-center">
              <svg class="w-16 h-16 mx-auto mb-4 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
              </svg>
              <p class="text-slate-500">暂无监控任务</p>
              <p class="text-sm text-slate-400 mt-1">添加关键词开始监控舆情数据</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card class="mb-6">
        <CardHeader>
          <h3 class="font-semibold text-slate-900">预警设置</h3>
        </CardHeader>
        <CardContent>
          <div class="grid grid-cols-3 gap-6 mb-6">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-2">负面阈值（10分钟内）</label>
              <input
                v-model="alertSettings.negativeThreshold"
                type="number"
                class="w-full px-4 py-2.5 bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
              <p class="text-xs text-slate-400 mt-1">触发预警所需的负面帖子数</p>
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-2">负面占比阈值（%）</label>
              <input
                v-model="alertSettings.negativeRatio"
                type="number"
                class="w-full px-4 py-2.5 bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
              <p class="text-xs text-slate-400 mt-1">负面帖子占总帖子的比例</p>
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-2">冷却时间（分钟）</label>
              <input
                v-model="alertSettings.cooldownMinutes"
                type="number"
                class="w-full px-4 py-2.5 bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
              <p class="text-xs text-slate-400 mt-1">同一关键词再次预警的最小间隔</p>
            </div>
          </div>

          <div class="flex gap-4">
            <Button variant="secondary" @click="saveSettings">
              <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
              </svg>
              保存设置
            </Button>
            <Button variant="danger" @click="testAlert">
              <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              发送测试预警
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <h3 class="font-semibold text-slate-900">API 配置</h3>
        </CardHeader>
        <CardContent>
          <div class="space-y-4">
            <div class="flex items-center justify-between p-4 bg-green-50 rounded-xl">
              <div>
                <p class="font-medium text-slate-900">阿里百炼 API</p>
                <p class="text-sm text-slate-500">用于情感分析，API Key 已配置</p>
              </div>
              <Badge variant="positive">已配置</Badge>
            </div>
            <div class="flex items-center justify-between p-4 bg-blue-50 rounded-xl">
              <div>
                <p class="font-medium text-slate-900">豆瓣 Cookie</p>
                <p class="text-sm text-slate-500">用于爬取豆瓣评论数据</p>
              </div>
              <Badge variant="positive">已配置</Badge>
            </div>
            <div class="flex items-center justify-between p-4 bg-amber-50 rounded-xl">
              <div>
                <p class="font-medium text-slate-900">通知服务</p>
                <p class="text-sm text-slate-500">邮件、微信等预警通知方式</p>
              </div>
              <Badge variant="neutral">可选</Badge>
            </div>
          </div>
          <div class="mt-4 p-4 bg-slate-50 rounded-xl">
            <p class="text-sm text-slate-600">
              <span class="font-medium">提示：</span>
              配置文件位于 <code class="px-1.5 py-0.5 bg-white rounded text-slate-700">backend/.env</code>
            </p>
          </div>
        </CardContent>
      </Card>
    </main>
  </div>
</template>