import axios from 'axios'
import { defineStore } from 'pinia'

const api = axios.create({
  baseURL: '/api',
  timeout: 300000
})

export const useMonitorStore = defineStore('monitor', {
  state: () => ({
    monitors: [],
    currentKeyword: '',
    summary: null,
    trend: [],
    wordcloud: [],
    posts: [],
    alertStatus: 'normal',
    aiSummary: null,
    loading: false,
    scraperStatus: {
      is_running: false,
      message: '爬虫服务已停止'
    }
  }),

  actions: {
    async fetchMonitors() {
      try {
        const res = await api.get('/monitors')
        this.monitors = res.data
        if (this.monitors.length > 0 && !this.currentKeyword) {
          this.currentKeyword = this.monitors[0].keyword
        }
      } catch (e) {
        console.error('获取监控列表失败', e)
      }
    },

    async addMonitor(keyword, sources = ['douban', 'weibo']) {
      try {
        await api.post('/monitors', null, { params: { keyword, sources: sources.join(',') } })
        await this.fetchMonitors()
        const monitor = this.monitors.find(m => m.keyword === keyword)
        if (monitor) {
          await this.scrapeMonitor(monitor._id)
        }
      } catch (e) {
        console.error('添加监控失败', e)
        throw e
      }
    },

    async removeMonitor(id) {
      try {
        await api.delete(`/monitors/${id}`)
        await this.fetchMonitors()
      } catch (e) {
        console.error('删除监控失败', e)
      }
    },

    async scrapeMonitor(monitorId) {
      try {
        const res = await api.post(`/monitors/${monitorId}/scrape`)
        return res.data
      } catch (e) {
        console.error('爬取失败', e)
        throw e
      }
    },

    async scrapeAllMonitors() {
      try {
        await api.post('/monitors/scrape-all')
      } catch (e) {
        console.error('批量爬取失败', e)
      }
    },

    async fetchScraperStatus() {
      try {
        const res = await api.get('/monitors/scraper-status')
        this.scraperStatus = res.data
      } catch (e) {
        console.error('获取爬虫状态失败', e)
      }
    },

    async startContinuousScraper(intervalMinutes = 30) {
      try {
        await api.post('/monitors/start-continuous', null, { params: { interval_minutes: intervalMinutes } })
        await this.fetchScraperStatus()
      } catch (e) {
        console.error('启动持续爬虫失败', e)
      }
    },

    async stopContinuousScraper() {
      try {
        await api.post('/monitors/stop-continuous')
        await this.fetchScraperStatus()
      } catch (e) {
        console.error('停止持续爬虫失败', e)
      }
    },

    async fetchSummary(keyword) {
      try {
        const res = await api.get('/dashboard/summary', { params: { keyword } })
        this.summary = res.data
      } catch (e) {
        console.error('获取摘要失败', e)
      }
    },

    async fetchTrend(keyword, hours = 24) {
      try {
        const res = await api.get('/dashboard/trend', { params: { keyword, hours } })
        this.trend = res.data
      } catch (e) {
        console.error('获取趋势失败', e)
      }
    },

    async fetchWordcloud(keyword, limit = 100) {
      try {
        const res = await api.get('/dashboard/wordcloud', { params: { keyword, limit } })
        this.wordcloud = res.data
      } catch (e) {
        console.error('获取词云失败', e)
      }
    },

    async fetchPosts(keyword, page = 1, size = 100, sentiment = null) {
      try {
        const params = { keyword, page, size }
        if (sentiment) params.sentiment = sentiment
        const res = await api.get('/posts', { params })
        this.posts = res.data
      } catch (e) {
        console.error('获取帖子失败', e)
      }
    },

    async fetchAlertStatus(keyword) {
      try {
        const res = await api.get('/alerts/status', { params: { keyword } })
        this.alertStatus = res.data.status
      } catch (e) {
        console.error('获取预警状态失败', e)
      }
    },

    async fetchAiSummary(keyword) {
      try {
        const res = await api.get('/dashboard/summary/ai', { params: { keyword } })
        this.aiSummary = res.data
      } catch (e) {
        console.error('获取AI总结失败', e)
      }
    },

    async refreshAiSummary(keyword) {
      try {
        const res = await api.post('/dashboard/summary/ai/refresh', null, { params: { keyword } })
        this.aiSummary = res.data
      } catch (e) {
        console.error('刷新AI总结失败', e)
        throw e
      }
    },

    async testAlert() {
      try {
        await api.post('/alerts/test', { keyword: this.currentKeyword })
      } catch (e) {
        console.error('测试预警失败', e)
      }
    },

    async fetchAll(keyword) {
      if (!keyword) return
      this.loading = true
      try {
        await Promise.all([
          this.fetchSummary(keyword),
          this.fetchTrend(keyword),
          this.fetchWordcloud(keyword),
          this.fetchPosts(keyword),
          this.fetchAlertStatus(keyword),
          this.fetchAiSummary(keyword)
        ])
      } finally {
        this.loading = false
      }
    }
  }
})