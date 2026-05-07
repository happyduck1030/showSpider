# 舆情监控系统

基于 FastAPI + Vue3 的舆情监控与情感分析系统，支持多源数据采集、实时情感分析与预警通知。

## 功能特性

- **多源数据采集**：支持豆瓣、微博等平台的数据爬取
- **AI 情感分析**：集成阿里百炼 Qwen-3.5 模型，对评论进行情感分析
- **实时预警**：支持邮件、微信（Server酱/PushPlus）通知
- **可视化大屏**：实时展示舆情数据、趋势图表、词云分析
- **持续监控**：支持定时自动爬取和数据更新

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI, MongoDB (Motor), aiohttp |
| 前端 | Vue3, TailwindCSS, ECharts, Pinia |
| AI | 阿里百炼 Qwen-3.5 (qwen3.6-plus) |
| 爬虫 | aiohttp, BeautifulSoup4 |

## 项目结构

```
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   ├── monitors.py    # 监控任务管理
│   │   │   ├── dashboard.py   # 仪表板数据
│   │   │   ├── posts.py       # 帖子管理
│   │   │   ├── alerts.py      # 预警管理
│   │   │   ├── ai.py          # AI 分析
│   │   │   ├── scraper.py     # 爬虫控制
│   │   │   └── mock.py        # 模拟数据
│   │   ├── core/
│   │   │   ├── config.py      # 配置管理
│   │   │   └── database.py    # 数据库连接
│   │   ├── models/
│   │   │   └── schemas.py     # 数据模型
│   │   └── services/
│   │       ├── ai_service.py          # AI 分析服务
│   │       ├── scraper_service.py     # 爬虫服务
│   │       ├── continuous_scraper.py  # 持续爬虫
│   │       ├── alert_engine.py        # 预警引擎
│   │       ├── notification_service.py # 通知服务
│   │       └── scrapers/
│   │           ├── douban_scraper.py  # 豆瓣爬虫
│   │           ├── weibo_scraper.py   # 微博爬虫
│   │           └── douban_login.py    # 豆瓣登录
│   ├── main.py                # 应用入口
│   └── requirements.txt
├── frontend/                   # Vue3 前端
│   ├── src/
│   │   ├── components/        # UI 组件
│   │   ├── views/             # 页面视图
│   │   ├── stores/            # Pinia 状态管理
│   │   └── router/            # 路由配置
│   └── package.json
└── spiders/                    # 独立爬虫模块
    ├── spiders/
    │   └── crawler.py         # 爬虫核心
    └── tasks/
        └── scheduler.py       # 任务调度
```

## 环境要求

- **Python**: 3.10+
- **Node.js**: 18+
- **MongoDB**: 本地安装或使用云数据库
- **阿里百炼 API Key**: 免费额度获取

## 快速开始

### 1. 克隆项目

```bash
cd f:\爬虫项目
```

### 2. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

### 3. 安装前端依赖

```bash
cd frontend
npm install
```

### 4. 配置环境变量

复制 `.env.example` 为 `.env` 并编辑：

```env
# 阿里百炼 API（必须）
ALI_API_KEY=your_api_key_here

# MongoDB 数据库
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=sentiment_monitor
```

**获取阿里百炼 API Key**：[https://bailian.console.aliyun.com/](https://bailian.console.aliyun.com/)

### 5. 启动 MongoDB

确保本地 MongoDB 运行中：

```bash
mongod --dbpath /path/to/data
```

或修改 `.env` 中的 `MONGODB_URL` 指向云数据库。

### 6. 启动后端服务

```bash
cd backend
uvicorn main:app --reload --port 8000
```

后端启动后可访问：
- API 文档: [http://localhost:8000/docs](http://localhost:8000/docs)
- 健康检查: [http://localhost:8000/health](http://localhost:8000/health)

### 7. 启动前端服务

```bash
cd frontend
npm run dev
```

前端访问地址: [http://localhost:3000](http://localhost:3000)

### 8. 启动持续爬虫（可选）

```bash
cd spiders
python -m tasks.scheduler
```

## 配置说明

### 阿里百炼 API

```env
ALI_API_KEY=your_api_key_here
```

### MongoDB

```env
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=sentiment_monitor
```

### 微博 Cookie（可选，用于微博数据爬取）

```env
WEIBO_SUB=your_weibo_sub_cookie
WEIBO_SUBP=your_weibo_subp_cookie
```

### 豆瓣 Cookie（可选，用于豆瓣数据爬取）

```env
DOUBAN_DBLC2=your_douban_cookie
```

### 通知服务（可选）

**Server酱**：
```env
SERVERCHAN_SKEY=your_sckey
```

**PushPlus**：
```env
PUSHPLUS_TOKEN=your_token
```

**邮件通知**：
```env
SMTP_HOST=smtp.qq.com
SMTP_PORT=587
SMTP_USER=your_email@qq.com
SMTP_PASSWORD=your授权码
```

### 爬虫调度配置

```env
SPIDER_INTERVAL_MINUTES=5      # 爬虫执行间隔（分钟）
NEGATIVE_THRESHOLD=10          # 负面预警阈值（数量）
NEGATIVE_RATIO_THRESHOLD=0.6   # 负面预警阈值（比例）
ALERT_COOLDOWN_MINUTES=30       # 预警冷却时间（分钟）
```

## API 文档

### 监控任务 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/monitors` | 获取所有监控任务 |
| POST | `/api/monitors` | 创建监控任务 |
| DELETE | `/api/monitors/{id}` | 删除监控任务 |
| POST | `/api/monitors/{id}/scrape` | 手动执行爬取 |
| POST | `/api/monitors/{id}/scrape/stream` | 流式爬取（实时返回） |
| POST | `/api/monitors/scrape-all` | 爬取所有监控任务 |
| POST | `/api/monitors/start-continuous` | 启动持续爬虫 |
| POST | `/api/monitors/stop-continuous` | 停止持续爬虫 |
| GET | `/api/monitors/scraper-status` | 获取爬虫状态 |

### 仪表板 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/dashboard/summary` | 获取舆情摘要 |
| GET | `/api/dashboard/trend` | 获取情感趋势数据 |
| GET | `/api/dashboard/wordcloud` | 获取词云数据 |
| GET | `/api/dashboard/posts` | 获取帖子列表 |
| GET | `/api/dashboard/summary/ai` | 获取 AI 分析总结 |

### 帖子 API

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/posts` | 创建帖子（含情感分析） |
| GET | `/api/posts` | 获取帖子列表 |

### 预警 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/alerts` | 获取预警列表 |
| POST | `/api/alerts/{id}/resolve` | 解决预警 |

## 数据模型

### MonitorModel（监控任务）

```python
{
    "keyword": str,           # 监控关键词
    "sources": List[str],    # 数据源 ["douban", "weibo"]
    "active": bool,           # 是否启用
    "created_at": datetime   # 创建时间
}
```

### PostModel（帖子）

```python
{
    "source": str,            # 数据源
    "keyword": str,           # 关联关键词
    "user": str,              # 用户
    "content": str,           # 内容
    "timestamp": datetime,    # 发布时间
    "sentiment": str,         # 情感 (positive/negative/neutral)
    "confidence": float,      # 置信度
    "url": str,               # 原文链接
    "created_at": datetime   # 创建时间
}
```

### AlertModel（预警）

```python
{
    "keyword": str,           # 关键词
    "trigger_time": datetime, # 触发时间
    "reason": str,            # 触发原因
    "negative_count": int,    # 负面数量
    "total_count": int,       # 总数量
    "resolved": bool,         # 是否已解决
    "resolved_at": datetime   # 解决时间
}
```

## 使用示例

### 创建监控任务

```bash
curl -X POST "http://localhost:8000/api/monitors?keyword=流浪地球3&sources=douban"
```

### 获取舆情摘要

```bash
curl "http://localhost:8000/api/dashboard/summary?keyword=流浪地球3"
```

### 获取情感趋势

```bash
curl "http://localhost:8000/api/dashboard/trend?keyword=流浪地球3&hours=24"
```

## 开发指南

### 添加新的数据源

1. 在 `backend/app/services/scrapers/` 下创建新的爬虫类
2. 实现 `scrape_keyword` 方法
3. 在 `scraper_service.py` 中注册新爬虫

### 添加新的通知渠道

1. 在 `notification_service.py` 中添加新的通知方法
2. 在 `.env` 中添加对应配置
3. 在 `alert_engine.py` 中调用新渠道

## 常见问题

### Q: 微博爬取失败？
A: 微博 Cookie 可能已过期，需要在浏览器中重新获取新的 Cookie。

### Q: AI 分析失败？
A: 检查 `ALI_API_KEY` 是否正确配置，以及 API 额度是否充足。

### Q: MongoDB 连接失败？
A: 确保 MongoDB 服务已启动，或检查 `MONGODB_URL` 配置。

## 许可证

MIT License