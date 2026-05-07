# 舆情监控系统 - 技术文档

本文档深入剖析系统架构、Python 高级特性、大模型集成设计与实现细节。

---

## 目录

1. [系统架构概览](#1-系统架构概览)
2. [Python 异步编程深度解析](#2-python-异步编程深度解析)
3. [大模型集成与 Prompt Engineering](#3-大模型集成与-prompt-engineering)
4. [数据库设计与性能优化](#4-数据库设计与性能优化)
5. [爬虫技术实现详解](#5-爬虫技术实现详解)
6. [预警系统与通知机制](#6-预警系统与通知机制)
7. [大模型微调指南](#7-大模型微调指南)
8. [依赖与扩展](#8-依赖与扩展)

---

## 1. 系统架构概览

### 1.1 技术架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        前端 Vue3 + ECharts                        │
│                    http://localhost:3000                          │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI 后端服务                            │
│                     http://localhost:8000                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Monitors │  │Dashboard  │  │  Posts   │  │  Alerts  │       │
│  │   API    │  │   API     │  │   API    │  │   API    │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│  ┌─────────────────────────────────────────────────────┐       │
│  │                    服务层 (Services)                  │       │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐    │       │
│  │  │ AIService  │  │ScraperSvc   │  │AlertEngine │    │       │
│  │  └────────────┘  └────────────┘  └────────────┘    │       │
│  └─────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   MongoDB       │  │  阿里百炼 API   │  │  通知服务       │
│   异步驱动      │  │  qwen3.6-plus  │  │  邮件/微信      │
│   (Motor)       │  │                 │  │                 │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### 1.2 核心技术栈

| 组件 | 技术选型 | 版本 | 用途 |
|------|----------|------|------|
| Web 框架 | FastAPI | 0.109.2 | 高性能异步 API |
| 异步 HTTP | httpx | 0.26.0 | AI API 调用、通知推送 |
| 异步 HTTP (爬虫) | aiohttp | 3.9.3 | 高并发爬虫请求 |
| MongoDB 驱动 | Motor | 3.3.2 | 异步数据库操作 |
| HTML 解析 | BeautifulSoup4 | 4.12.3 | 网页内容解析 |
| 中文分词 | jieba | 0.42.1 | 词云分析 |
| 数据验证 | Pydantic | 2.6.1 | 类型校验与模型定义 |
| 大模型 | 阿里百炼 | qwen3.6-plus | 情感分析与评论总结 |

### 1.3 项目目录结构

```
backend/
├── app/
│   ├── api/                      # API 路由层
│   │   ├── monitors.py           # 监控任务 CRUD
│   │   ├── dashboard.py         # 仪表板数据聚合
│   │   ├── posts.py             # 帖子管理
│   │   ├── alerts.py            # 预警管理
│   │   ├── ai.py                # AI 分析接口
│   │   └── scraper.py           # 爬虫控制
│   │
│   ├── core/                     # 核心配置
│   │   ├── config.py            # 环境配置管理
│   │   └── database.py          # MongoDB 连接
│   │
│   ├── models/                    # 数据模型
│   │   └── schemas.py           # Pydantic 模型定义
│   │
│   └── services/                 # 业务逻辑层
│       ├── ai_service.py         # AI 服务封装
│       ├── scraper_service.py    # 爬虫调度
│       ├── continuous_scraper.py # 持续爬虫
│       ├── alert_engine.py       # 预警引擎
│       ├── notification_service.py # 通知服务
│       └── scrapers/             # 爬虫实现
│           ├── douban_scraper.py
│           ├── weibo_scraper.py
│           └── douban_login.py
│
└── main.py                       # 应用入口
```

---

## 2. Python 异步编程深度解析

### 2.1 异步编程核心概念

本系统大量使用 Python 异步编程以实现高并发处理能力。

#### 2.1.1 async/await 语法

```python
# 定义异步函数
async def fetch_data(url: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.json()

# 调用异步函数
result = await fetch_data("https://api.example.com")
```

#### 2.1.2 异步上下文管理器

```python
# AIService 中的异步上下文管理器使用
class WeiboScraper:
    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            timeout=60.0,
            follow_redirects=True
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()  # 异步关闭连接
```

### 2.2 httpx 异步客户端

项目中 AI 服务和微博爬虫使用 `httpx.AsyncClient` 进行异步 HTTP 请求：

```python
# ai_service.py - 调用阿里百炼 API
async def analyze_sentiment(self, text: str) -> SentimentAnalysisResult:
    headers = {
        "Authorization": f"Bearer {self.api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "qwen3.6-plus",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1
    }

    # 异步 POST 请求，超时 30 秒
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(self.api_url, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()

    return self._parse_result(result)
```

### 2.3 aiohttp 异步客户端

独立爬虫模块使用 `aiohttp` 实现高并发爬取：

```python
# crawler.py - 高并发爬虫实现
class BaseSpider:
    async def fetch(self, session: aiohttp.ClientSession, url: str) -> Optional[str]:
        try:
            async with session.get(url, headers=self.headers, timeout=10) as response:
                if response.status == 200:
                    return await response.text()
                return None
        except Exception as e:
            print(f"请求失败 {url}: {e}")
            return None

# 并发执行多个爬虫
async def crawl_all_sources(keyword: str) -> List[Dict]:
    spiders = [DoubanSpider(), WeiboSpider()]

    # 使用 asyncio.gather 并发执行所有爬虫
    tasks = [spider.crawl(keyword) for spider in spiders]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 合并结果
    all_posts = []
    for r in results:
        if isinstance(r, list):
            all_posts.extend(r)

    return all_posts
```

### 2.4 事件循环与线程池

对于同步阻塞的爬虫代码，使用 `run_in_executor` 桥接到异步环境：

```python
# douban_scraper.py - 同步转异步
def run_douban_scraper(keyword: str) -> List[Dict]:
    """同步爬取函数"""
    with DoubanScraper() as scraper:
        return scraper.scrape_keyword(keyword, max_pages=2)

async def run_douban_scraper_async(keyword: str) -> List[Dict]:
    """异步包装器 - 将同步函数放到线程池执行"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, run_douban_scraper, keyword)
```

### 2.5 异步流式响应

持续爬虫支持 SSE（Server-Sent Events）流式响应：

```python
# monitors.py - 流式爬取接口
@router.post("/{monitor_id}/scrape/stream")
async def scrape_monitor_stream(monitor_id: str):
    async def event_generator():
        async for post in continuous_scraper.scrape_and_analyze_keyword_stream(
            keyword=monitor["keyword"],
            sources=monitor.get("sources", ["douban", "weibo"])
        ):
            # 实时推送每个分析结果
            yield f"data: {json.dumps(post, default=str)}\n\n"
            await asyncio.sleep(0.1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
```

### 2.6 后台任务管理

```python
# continuous_scraper.py - 后台任务管理
class ContinuousScraper:
    def __init__(self):
        self._background_tasks: Dict[str, asyncio.Task] = {}

    async def scrape_and_analyze_keyword(self, keyword: str, sources: List[str]):
        # 创建后台任务
        self._background_tasks[keyword] = asyncio.create_task(
            self._analyze_and_store_background(keyword, all_posts)
        )

        # 取消旧任务（如果存在）
        if keyword in self._background_tasks and not self._background_tasks[keyword].done():
            self._background_tasks[keyword].cancel()
```

### 2.7 异步编程最佳实践

| 实践 | 说明 |
|------|------|
| 使用 `async with` | 确保资源正确释放 |
| 设置合理超时 | `httpx.AsyncClient(timeout=30.0)` |
| 错误处理 | 捕获具体异常而非 broad except |
| 并发控制 | 使用 `asyncio.Semaphore` 限制并发数 |
| 取消任务 | 使用 `task.cancel()` 取消长时间运行的任务 |
| 避免阻塞 | 同步 I/O 使用 `run_in_executor` |

---

## 3. 大模型集成与 Prompt Engineering

### 3.1 阿里百炼 API 集成

#### 3.1.1 API 配置

```python
# config.py
class Settings:
    ALI_API_KEY: str = os.getenv("ALI_API_KEY", "")
    API_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

# ai_service.py
class AIService:
    def __init__(self):
        self.api_key = settings.ALI_API_KEY
        self.api_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        self.model = "qwen3.6-plus"  # 模型选择
```

#### 3.1.2 API 调用封装

```python
async def analyze_sentiment(self, text: str) -> SentimentAnalysisResult:
    prompt = f"""你是一位专业的影视评论情感分析师...

影评内容：{text}

请返回JSON格式的分析结果：
{{"sentiment": "positive/negative/neutral", "confidence": 0.0~1.0, "reason": "一句话情感分析理由"}}"""

    headers = {
        "Authorization": f"Bearer {self.api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": self.model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,  # 低温度确保稳定输出
        "max_tokens": 500
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(self.api_url, headers=headers, json=payload)
        response.raise_for_status()
        return self._parse_response(response.json())
```

### 3.2 Prompt Engineering 策略

#### 3.2.1 情感分析 Prompt

```python
SENTIMENT_ANALYSIS_PROMPT = """你是一位专业的影视评论情感分析师。你的任务是对观众的中文影评进行情感分析，并给出专业的分析意见。

请仔细阅读下面的影评内容，从观众的角度分析其情感倾向：

影评内容：{text}

分析要求：
1. 正面情感（positive）：表达喜爱、赞美、推荐等正面情绪
2. 负面情感（negative）：表达批评、失望、吐槽等负面情绪
3. 中性情感（neutral）：客观陈述或情绪不明显

请返回JSON格式的分析结果：
{{"sentiment": "positive/negative/neutral", "confidence": 0.0~1.0, "reason": "一句话情感分析理由"}}

输出示例：
{{"sentiment": "positive", "confidence": 0.92, "reason": "观众对剧情和特效给予高度评价"}}"""
```

**设计策略**：
- **角色设定**：明确 AI 扮演"专业影评分析师"
- **任务描述**：清晰定义分析任务
- **输出格式**：严格限定 JSON 结构
- **示例引导**：提供输出示例

#### 3.2.2 评论总结 Prompt

```python
REVIEW_SUMMARY_PROMPT = """你是专业的影视行业评论分析师。现在需要对一部电影的观众评论进行全面分析和总结。

电影名称：{keyword}

评论统计：
- 正面评论：{positive_count}条
- 负面评论：{negative_count}条
- 中性评论：{neutral_count}条

观众评论示例：
正面评论示例：
{positive_samples}

负面评论示例：
{negative_samples}

中性评论示例：
{neutral_samples}

请根据以上数据，从以下维度进行专业分析：

1. 总结（summary）：用一段话概括观众对该影片的整体评价
2. 主流情感（main_sentiment）：positive/negative/neutral
3. 观众情绪（audience_mood）：形容词描述，如"热烈讨论中"、"口碑两极分化"
4. 关键主题（key_themes）：3-5个观众讨论最多的关键词
5. 建议（recommendations）：针对片方或观众的建议

请返回JSON格式：
{{"summary": "...", "main_sentiment": "...", "audience_mood": "...", "key_themes": [...], "recommendations": "..."}}"""
```

**设计策略**：
- **few-shot learning**：提供评论示例
- **结构化输出**：明确的分析维度
- **字数限制**：避免过长回复

### 3.3 模型参数调优

```python
payload = {
    "model": "qwen3.6-plus",
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.1,        # 低温度：更确定性输出
    "top_p": 0.95,             # nucleus sampling
    "max_tokens": 500,         # 最大令牌数
    "stream": False            # 非流式
}
```

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| temperature | 0.1~0.3 | 分析任务用低温度确保一致性 |
| top_p | 0.9~0.95 | 控制采样多样性 |
| max_tokens | 500~1000 | 足够长度但避免过长 |
| presence_penalty | 0 | 避免重复已说内容 |
| frequency_penalty | 0 | 避免重复词 |

### 3.4 响应解析与错误处理

```python
async def _parse_response(self, response: dict) -> SentimentAnalysisResult:
    try:
        content = response["choices"][0]["message"]["content"]
        # 清理 markdown 代码块
        content = content.strip().replace("```json", "").replace("```", "").strip()
        parsed = json.loads(content)

        # 验证情感值
        sentiment = parsed.get("sentiment", "neutral").strip().lower()
        if sentiment not in ("positive", "negative", "neutral"):
            sentiment = "neutral"

        return SentimentAnalysisResult(
            sentiment=sentiment,
            confidence=float(parsed.get("confidence", 0.5)),
            reason=parsed.get("reason", "")
        )
    except (json.JSONDecodeError, KeyError) as e:
        # 降级处理
        return SentimentAnalysisResult(
            sentiment="neutral",
            confidence=0.5,
            reason=f"解析失败: {str(e)}"
        )
```

### 3.5 批处理优化

```python
async def batch_analyze(self, texts: List[str]) -> List[SentimentAnalysisResult]:
    """并发批量分析，使用信号量控制并发数"""
    semaphore = asyncio.Semaphore(5)  # 限制同时5个请求

    async def bounded_analyze(text: str):
        async with semaphore:
            return await self.analyze_sentiment(text)

    tasks = [bounded_analyze(text) for text in texts]
    return await asyncio.gather(*tasks)
```

---

## 4. 数据库设计与性能优化

### 4.1 MongoDB 异步驱动

```python
# database.py - Motor 异步驱动
from motor.motor_asyncio import AsyncIOMotorClient

client: AsyncIOMotorClient = None
db: Database = None

async def connect_to_mongo():
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]

    # 创建索引
    db.posts.create_index([("keyword", 1), ("timestamp", -1)])
    db.posts.create_index([("url_hash", 1)], unique=True)
    db.alerts.create_index([("keyword", 1), ("trigger_time", -1)])
    db.monitors.create_index([("keyword", 1)], unique=True)
```

### 4.2 数据模型

#### 4.2.1 PostModel（帖子）

```python
class PostModel(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    source: str                              # 数据源: douban/weibo
    keyword: str                             # 关联关键词
    user: str                                # 用户名
    content: str                             # 评论内容
    timestamp: datetime                     # 发布时间
    sentiment: Optional[str] = None         # 情感: positive/negative/neutral
    confidence: Optional[float] = None       # 置信度 0.0~1.0
    meta: dict = Field(default_factory=dict) # 扩展数据
    url: str                                # 原文链接
    url_hash: str                           # URL 哈希（去重）
    created_at: datetime                    # 入库时间
```

#### 4.2.2 AlertModel（预警）

```python
class AlertModel(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    keyword: str                             # 关键词
    trigger_time: datetime                  # 触发时间
    reason: str                              # 触发原因
    negative_count: int                     # 负面数量
    total_count: int                        # 总量
    resolved: bool = False                   # 是否已解决
    resolved_at: Optional[datetime] = None # 解决时间
```

### 4.3 索引设计

```python
# posts 集合索引
db.posts.create_index([("keyword", 1), ("timestamp", -1)])  # 按关键词和时间查询
db.posts.create_index([("url_hash", 1)], unique=True)        # URL 去重

# alerts 集合索引
db.alerts.create_index([("keyword", 1), ("trigger_time", -1)])  # 关键词预警查询

# monitors 集合索引
db.monitors.create_index([("keyword", 1)], unique=True)  # 关键词唯一性
```

### 4.4 聚合查询

情感统计聚合：

```python
pipeline = [
    {
        "$match": {
            "keyword": keyword,
            "timestamp": {"$gte": window_start}
        }
    },
    {
        "$group": {
            "_id": "$sentiment",
            "count": {"$sum": 1}
        }
    }
]
results = await db.posts.aggregate(pipeline).to_list(100)
```

趋势数据聚合：

```python
pipeline = [
    {
        "$match": {
            "keyword": keyword,
            "timestamp": {"$gte": start_time}
        }
    },
    {
        "$group": {
            "_id": {
                "hour": {"$dateToString": {"format": "%Y-%m-%dT%H:00", "date": "$timestamp"}},
                "sentiment": "$sentiment"
            },
            "count": {"$sum": 1}
        }
    },
    {
        "$sort": {"_id.hour": 1}
    }
]
```

---

## 5. 爬虫技术实现详解

### 5.1 豆瓣爬虫架构

```python
class DoubanScraper:
    def __init__(self):
        self.base_url = "https://movie.douban.com"
        self.search_url = "https://movie.douban.com/j/search_subjects"
        self.client: Optional[httpx.Client] = None

    def __enter__(self):
        """同步上下文管理器"""
        self.client = httpx.Client(
            cookies={"dbcl2": f'"{settings.DOUBAN_DBLC2}"'},
            timeout=60.0,
            follow_redirects=True
        )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            self.client.close()
```

#### 5.1.1 搜索电影

```python
def search_movie(self, keyword: str) -> List[Dict]:
    params = {
        "type": "movie",
        "tag": keyword,
        "page_limit": 20,
        "page_start": 0
    }
    response = self.client.get(self.search_url, params=params)
    data = response.json()
    return data.get("subjects", [])
```

#### 5.1.2 解析评论

```python
def get_comments(self, movie_id: str, keyword: str = "", page: int = 0) -> List[Dict]:
    comments_url = f"https://movie.douban.com/subject/{movie_id}/comments"
    params = {"start": page * 20, "limit": 20, "status": "P", "sort": "new_score"}

    response = self.client.get(comments_url, params=params)
    soup = BeautifulSoup(response.text, "html.parser")
    comment_items = soup.select("div.comment-item")

    for item in comment_items[:10]:
        user_elem = item.select_one("span.user-info a")
        content_elem = item.select_one("span.short")
        rating_elem = item.select_one("span.rating")

        comment = {
            "source": "douban",
            "keyword": keyword,
            "user": user_elem.text.strip() if user_elem else "匿名用户",
            "content": content_elem.text.strip(),
            "timestamp": self._parse_timestamp(date_elem.text.strip()),
            "url": f"https://movie.douban.com/subject/{movie_id}/",
            "url_hash": self._generate_url_hash(f"douban_{movie_id}_{content}")
        }
```

### 5.2 微博爬虫架构

```python
class WeiboScraper:
    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            headers=self.headers,
            cookies={"SUB": settings.WEIBO_SUB, "SUBP": settings.WEIBO_SUBP},
            timeout=60.0
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
```

#### 5.2.1 PC 端 API 爬取

```python
async def search_keyword(self, keyword: str, page: int = 1) -> List[Dict]:
    params = {"q": keyword, "page": page, "count": 20, "type": "all"}

    response = await self.client.get(self.search_url, params=params)
    data = response.json()

    posts = []
    if data.get("ok") == 1:
        grp_data = data.get("data", {}).get("group", [])
        for item in grp_data:
            text = self._extract_text_from_content(item.get("text", ""))
            post = {
                "source": "weibo",
                "keyword": keyword,
                "user": item.get("user", {}).get("screen_name", "匿名用户"),
                "content": text,
                "timestamp": self._parse_timestamp(str(item.get("created_at", ""))),
                "url": f"https://weibo.com/detail/{item.get('id', '')}"
            }
            posts.append(post)
    return posts
```

#### 5.2.2 移动端降级方案

```python
async def search_keyword_mobile(self, keyword: str, page: int = 1) -> List[Dict]:
    search_url = f"https://s.weibo.com/weibo?q={keyword}&page={page}"
    response = await self.client.get(search_url)

    soup = BeautifulSoup(response.text, "html.parser")
    cards = soup.select("div.card-wrap")

    posts = []
    for card in cards:
        user_elem = card.select_one("a.name")
        content_elem = card.select_one("p.txt")

        if content_elem:
            text = self._extract_text_from_content(content_elem.get_text())
            post = {
                "source": "weibo",
                "keyword": keyword,
                "user": user_elem.get_text(strip=True) if user_elem else "匿名用户",
                "content": text,
                "timestamp": datetime.now()
            }
            posts.append(post)
    return posts
```

### 5.3 数据去重

```python
def _generate_url_hash(self, url: str) -> str:
    """MD5 哈希用于数据去重"""
    return hashlib.md5(url.encode()).hexdigest()

# 存储时检查重复
existing = await db.posts.find_one({"url_hash": url_hash})
if existing:
    raise HTTPException(status_code=409, detail="帖子已存在")
```

### 5.4 反爬应对策略

| 策略 | 实现 |
|------|------|
| User-Agent 轮换 | 随机 User-Agent |
| 请求间隔 | `await asyncio.sleep(2)` |
| Cookie 认证 | 存储登录 Cookie |
| 降级方案 | PC API 失败自动切换移动端 |
| 超时设置 | `timeout=60.0` |

---

## 6. 预警系统与通知机制

### 6.1 预警引擎

```python
class AlertEngine:
    def __init__(self):
        self.negative_threshold = settings.NEGATIVE_THRESHOLD      # 10
        self.negative_ratio_threshold = settings.NEGATIVE_RATIO_THRESHOLD  # 0.6
        self.cooldown_minutes = settings.ALERT_COOLDOWN_MINUTES    # 30

    async def check_alert(self, keyword: str) -> AlertModel | None:
        # 1. 聚合最近 10 分钟的情感数据
        window_start = datetime.utcnow() - timedelta(minutes=10)
        pipeline = [
            {"$match": {"keyword": keyword, "timestamp": {"$gte": window_start}}},
            {"$group": {"_id": "$sentiment", "count": {"$sum": 1}}}
        ]
        results = await db.posts.aggregate(pipeline).to_list(100)

        # 2. 计算负面比例
        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
        for r in results:
            if r["_id"] in sentiment_counts:
                sentiment_counts[r["_id"]] = r["count"]

        total = sum(sentiment_counts.values())
        negative_ratio = sentiment_counts["negative"] / total if total > 0 else 0

        # 3. 检查冷却期
        recent_alert = await db.alerts.find_one({
            "keyword": keyword,
            "trigger_time": {"$gte": datetime.utcnow() - timedelta(minutes=self.cooldown_minutes)},
            "resolved": False
        })
        if recent_alert:
            return None

        # 4. 触发条件
        if (sentiment_counts["negative"] >= self.negative_threshold and
            negative_ratio >= self.negative_ratio_threshold):
            return AlertModel(
                keyword=keyword,
                trigger_time=datetime.utcnow(),
                reason=f"10分钟内负面帖子数量达{sentiment_counts['negative']}条，占比{int(negative_ratio*100)}%"
            )
```

### 6.2 通知服务

```python
class NotificationService:
    async def send_email(self, to_email: str, subject: str, content: str):
        msg = MIMEMultipart()
        msg['From'] = self.smtp_user
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(content, 'html', 'utf-8'))

        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.send_message(msg)

    async def send_serverchan(self, title: str, content: str):
        async with httpx.AsyncClient() as client:
            await client.get(
                f"https://sctapi.ftqq.com/{settings.SERVERCHAN_SKEY}.send",
                params={"title": title, "content": content}
            )

    async def send_pushplus(self, title: str, content: str):
        async with httpx.AsyncClient() as client:
            await client.post(
                "http://www.pushplus.plus/send",
                data={"token": settings.PUSHPLUS_TOKEN, "title": title, "content": content}
            )

    async def send_alert(self, keyword: str, reason: str, negative_count: int, total_count: int):
        """同时发送多种通知"""
        tasks = []
        if self.smtp_user:
            tasks.append(self.send_email(...))
        if settings.SERVERCHAN_SKEY:
            tasks.append(self.send_serverchan(...))
        if settings.PUSHPLUS_TOKEN:
            tasks.append(self.send_pushplus(...))

        return all(await asyncio.gather(*tasks))
```

### 6.3 预警触发流程

```
爬取数据 → 情感分析 → 存储数据库
                           │
                           ▼
                    AlertEngine.check_alert()
                           │
            ┌──────────────┴──────────────┐
            │                             │
      触发预警条件                    未触发条件
            │                             │
            ▼                             ▼
    创建 Alert 记录              不做任何操作
            │
            ▼
    NotificationService.send_alert()
            │
            ▼
    ┌───────┴───────┐
    │   邮件通知    │
    │  Server酱    │
    │  PushPlus    │
    └──────────────┘
```

---

## 7. 大模型微调指南

> 当前系统使用阿里百炼 API（qwen3.6-plus），无需本地微调。如需本地部署或微调，请参考以下指南。

### 7.1 微调适用场景

| 场景 | 说明 |
|------|------|
| 数据隐私要求 | 敏感数据不能发送到第三方 API |
| 特定领域优化 | 影视评论的专业术语和表达方式 |
| 成本控制 | 大量请求时本地部署更经济 |
| 定制化需求 | 特殊的情感分类标准 |

### 7.2 微调数据准备

```python
# 微调数据集格式
training_data = [
    {
        "messages": [
            {"role": "system", "content": "你是一位专业的影视评论情感分析师"},
            {"role": "user", "content": "这部电影太精彩了，剧情紧凑，特效震撼！"},
            {"role": "assistant", "content": '{"sentiment": "positive", "confidence": 0.95, "reason": "表达了强烈的赞美和推荐"}'}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "你是一位专业的影视评论情感分析师"},
            {"role": "user", "content": "失望透顶，剧情拖沓，演技尴尬"},
            {"role": "assistant", "content": '{"sentiment": "negative", "confidence": 0.92, "reason": "表达了明显的失望和不满"}'}
        ]
    }
]

# 导出为 JSONL 格式
with open("sentiment_train.jsonl", "w", encoding="utf-8") as f:
    for item in training_data:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
```

### 7.3 微调平台选择

| 平台 | 特点 | 适用场景 |
|------|------|----------|
| 阿里百炼 | 易用、低成本 | 快速开始 |
| 火山引擎 | 丰富算力 | 大规模训练 |
| 讯飞星火 | 中文优化 | 中文任务 |
| OpenAI | 生态完善 | 国际标准 |
| 本地部署 (LLaMA) | 完全可控 | 最高隐私 |

### 7.4 本地模型部署

如需本地部署，推荐使用以下模型：

```python
# 使用 vLLM 部署
# pip install vllm

from vllm import LLM, SamplingParams

llm = LLM(model="Qwen/Qwen2.5-7B-Instruct")
sampling_params = SamplingParams(temperature=0.1, max_tokens=500)

# 本地推理
outputs = llm.generate([prompt], sampling_params)
```

### 7.5 从 API 迁移到本地

如需将系统从阿里百炼 API 迁移到本地模型：

```python
class LocalAIService:
    def __init__(self, model_path: str):
        from vllm import LLM, SamplingParams
        self.llm = LLM(model=model_path)
        self.sampling_params = SamplingParams(
            temperature=0.1,
            max_tokens=500
        )

    async def analyze_sentiment(self, text: str) -> SentimentAnalysisResult:
        # 同步调用转换为异步
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self._sync_analyze,
            text
        )

    def _sync_analyze(self, text: str) -> SentimentAnalysisResult:
        outputs = self.llm.generate([self.prompt.format(text=text)], self.sampling_params)
        # 解析输出...
```

---

## 8. 依赖与扩展

### 8.1 核心依赖

```txt
# requirements.txt
fastapi==0.109.2              # Web 框架
uvicorn[standard]==0.27.1     # ASGI 服务器
motor==3.3.2                  # MongoDB 异步驱动
pymongo==4.6.1               # MongoDB 同步驱动
pydantic==2.6.1              # 数据验证
pydantic-settings==2.1.0      # 配置管理
httpx==0.26.0                 # 异步 HTTP 客户端
aiohttp==3.9.3               # 异步 HTTP（爬虫）
beautifulsoup4==4.12.3       # HTML 解析
lxml==5.1.0                   # XML/HTML 解析器
jieba==0.42.1                # 中文分词
python-dotenv==1.0.1         # 环境变量加载
python-jose[cryptography]==3.3.0  # JWT
passlib[bcrypt]==1.7.4        # 密码加密
email-validator==2.1.0        # 邮箱验证
requests==2.31.0              # 同步 HTTP
```

### 8.2 可选扩展

```txt
# 性能优化
uvloop==0.19.0               # 更快的 asyncio 事件循环
orjson==3.9.0                # 更快的 JSON 解析

# 监控
prometheus-client==0.19.0     # Prometheus 指标
opentelemetry-api==1.22.0    # 链路追踪

# 缓存
redis==5.0.0                  # Redis 缓存
aiocache==0.12.0             # 异步缓存

# 限流
slowapi==0.1.9                # API 限流
```

### 8.3 开发依赖

```txt
# 测试
pytest==7.4.0
pytest-asyncio==0.21.0
pytest-cov==4.1.0

# 代码质量
black==23.12.0
ruff==0.1.0
mypy==1.7.0
```

---

## 附录

### A. API 响应格式

```json
// 情感分析响应
{
    "sentiment": "positive",
    "confidence": 0.92,
    "reason": "观众对剧情和特效给予高度评价"
}

// 预警响应
{
    "keyword": "流浪地球3",
    "trigger_time": "2025-01-01T12:00:00Z",
    "reason": "10分钟内负面帖子数量达12条，占比65%",
    "negative_count": 12,
    "total_count": 18,
    "resolved": false
}
```

### B. 错误码说明

| 错误码 | 说明 |
|--------|------|
| 409 | 数据重复（如帖子已存在） |
| 400 | 参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### C. 配置项速查

```env
# 必填
ALI_API_KEY=your_api_key

# 数据库
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=sentiment_monitor

# 爬虫 Cookie
WEIBO_SUB=xxx
DOUBAN_DBLC2=xxx

# 预警阈值
NEGATIVE_THRESHOLD=10
NEGATIVE_RATIO_THRESHOLD=0.6
ALERT_COOLDOWN_MINUTES=30
```

---

*文档版本：1.0.0*
*最后更新：2025-01-01*