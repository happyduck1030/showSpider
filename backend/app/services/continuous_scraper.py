import asyncio
import json
from datetime import datetime
from typing import List, Dict, AsyncGenerator
from app.services.scrapers.douban_scraper import run_douban_scraper_async
from app.services.scrapers.weibo_scraper import WeiboScraper
from app.services.ai_service import AIService
from app.core.database import get_database

class ContinuousScraper:
    def __init__(self):
        self.ai_service = AIService()
        self.is_running = False
        self._task = None
        self._background_tasks: Dict[str, asyncio.Task] = {}

    async def _analyze_and_store_background(self, keyword: str, posts: List[Dict]):
        try:
            db = get_database()
            if db is None:
                return

            analyzed_count = 0
            for post in posts:
                try:
                    sentiment_result = await self.ai_service.analyze_sentiment(post["content"])
                    post["sentiment"] = sentiment_result.sentiment
                    post["confidence"] = sentiment_result.confidence
                    post["analyzed_at"] = datetime.utcnow()
                    analyzed_count += 1
                    print(f"[{keyword}] AI分析: {post['sentiment']} ({post['content'][:30]}...)")
                    await asyncio.sleep(0.3)
                except Exception as e:
                    print(f"[{keyword}] AI分析失败: {e}")
                    continue

            if analyzed_count > 0:
                try:
                    await db.posts.insert_many(posts, ordered=False)
                    print(f"[{keyword}] 存储 {analyzed_count} 条分析后的数据到数据库")
                except Exception as e:
                    if "E11000 duplicate key error" in str(e):
                        print(f"[{keyword}] 部分数据已存在，跳过重复")
                    else:
                        print(f"[{keyword}] 存储失败: {e}")
        except Exception as e:
            print(f"[{keyword}] 后台分析任务失败: {e}")
        finally:
            self._background_tasks.pop(keyword, None)

    async def scrape_and_analyze_keyword_stream(self, keyword: str, sources: List[str] = None) -> AsyncGenerator[Dict, None]:
        if sources is None:
            sources = ["douban", "weibo"]

        try:
            all_posts = []

            if "douban" in sources:
                try:
                    douban_posts = await run_douban_scraper_async(keyword)
                    all_posts.extend(douban_posts)
                    print(f"[{keyword}] 豆瓣获取 {len(douban_posts)} 条数据")
                    for post in douban_posts:
                        yield {"type": "scraped", "source": "douban", "data": post, "keyword": keyword}
                except Exception as e:
                    print(f"[{keyword}] 豆瓣爬取失败: {e}")
                    yield {"type": "error", "source": "douban", "message": str(e), "keyword": keyword}

            if "weibo" in sources:
                try:
                    async with WeiboScraper() as weibo:
                        weibo_posts = await weibo.scrape_keyword(keyword, max_pages=2)
                    all_posts.extend(weibo_posts)
                    print(f"[{keyword}] 微博获取 {len(weibo_posts)} 条数据")
                    for post in weibo_posts:
                        yield {"type": "scraped", "source": "weibo", "data": post, "keyword": keyword}
                except Exception as e:
                    print(f"[{keyword}] 微博爬取失败: {e}")
                    yield {"type": "error", "source": "weibo", "message": str(e), "keyword": keyword}

            if not all_posts:
                yield {"type": "complete", "total": 0, "analyzed": 0, "keyword": keyword}
                return

            yield {"type": "status", "message": f"共获取 {len(all_posts)} 条，正在发送评论数据...", "keyword": keyword}

            db = get_database()
            existing_analyzed = {}
            if db is not None:
                existing_docs = await db.posts.find(
                    {"url_hash": {"$in": [p.get("url_hash") for p in all_posts]}},
                    {"url_hash": 1, "sentiment": 1}
                ).to_list(len(all_posts))
                for doc in existing_docs:
                    if doc.get("sentiment") in ("positive", "negative", "neutral"):
                        existing_analyzed[doc["url_hash"]] = doc["sentiment"]

            posts_to_analyze = []
            for post in all_posts:
                url_hash = post.get("url_hash")
                if url_hash in existing_analyzed:
                    post["sentiment"] = existing_analyzed[url_hash]
                    post["confidence"] = 0.0
                    post["analyzed_at"] = datetime.utcnow()
                    post["skipped"] = True
                    yield {
                        "type": "analyzed",
                        "source": post.get("source", "unknown"),
                        "data": post,
                        "progress": f"已缓存/{len(all_posts)}",
                        "keyword": keyword,
                        "skipped": True
                    }
                else:
                    posts_to_analyze.append(post)

            if not posts_to_analyze:
                yield {"type": "complete", "total": len(all_posts), "analyzed": 0, "keyword": keyword, "message": "所有评论已分析过"}
                return

            posts_json = json.dumps([{"index": i, **p} for i, p in enumerate(posts_to_analyze)], ensure_ascii=False, default=str)
            yield {"type": "posts_json", "data": posts_json, "count": len(posts_to_analyze), "keyword": keyword}

            sentiment_map = {}
            async for result in self.ai_service.batch_analyze_sentiment_stream(posts_to_analyze):
                if "error" in result:
                    print(f"流式分析出错: {result['error']}")
                    continue

                idx = result["index"]
                sentiment = result["sentiment"]
                url_hash = result.get("url_hash")

                if url_hash and idx < len(posts_to_analyze):
                    post = posts_to_analyze[idx]
                    post["sentiment"] = sentiment
                    post["confidence"] = 0.8
                    post["analyzed_at"] = datetime.utcnow()

                    yield {
                        "type": "analyzed",
                        "source": post.get("source", "unknown"),
                        "data": post,
                        "progress": f"{len(sentiment_map) + 1}/{len(posts_to_analyze)}",
                        "keyword": keyword,
                        "index": idx
                    }

                    sentiment_map[idx] = sentiment

            if sentiment_map and db is not None:
                try:
                    for post in posts_to_analyze:
                        if post.get("sentiment") in ("positive", "negative", "neutral"):
                            await db.posts.update_one(
                                {"url_hash": post.get("url_hash")},
                                {"$set": post},
                                upsert=True
                            )
                    print(f"[{keyword}] 存储 {len(sentiment_map)} 条分析后的数据到数据库")
                except Exception as e:
                    print(f"[{keyword}] 存储失败: {e}")

            yield {"type": "complete", "total": len(all_posts), "analyzed": len(sentiment_map), "keyword": keyword}

        except Exception as e:
            print(f"[{keyword}] 流式爬取失败: {e}")
            yield {"type": "error", "message": str(e), "keyword": keyword}

    async def scrape_and_analyze_keyword(self, keyword: str, sources: List[str] = None) -> Dict:
        if sources is None:
            sources = ["douban", "weibo"]

        results = {
            "keyword": keyword,
            "scraped_count": 0,
            "analyzed_count": 0,
            "success": True,
            "error": None,
            "posts": []
        }

        try:
            all_posts = []

            if "douban" in sources:
                try:
                    douban_posts = await run_douban_scraper_async(keyword)
                    all_posts.extend(douban_posts)
                    print(f"[{keyword}] 豆瓣获取 {len(douban_posts)} 条数据")
                except Exception as e:
                    print(f"[{keyword}] 豆瓣爬取失败: {e}")

            if "weibo" in sources:
                try:
                    async with WeiboScraper() as weibo:
                        weibo_posts = await weibo.scrape_keyword(keyword, max_pages=2)
                        all_posts.extend(weibo_posts)
                    print(f"[{keyword}] 微博获取 {len(weibo_posts)} 条数据")
                except Exception as e:
                    print(f"[{keyword}] 微博爬取失败: {e}")

            results["scraped_count"] = len(all_posts)

            if not all_posts:
                print(f"[{keyword}] 没有获取到新数据")
                return results

            for post in all_posts:
                post["analyzed_at"] = None

            results["posts"] = all_posts
            results["analyzed_count"] = 0

            if keyword in self._background_tasks and not self._background_tasks[keyword].done():
                self._background_tasks[keyword].cancel()
                print(f"[{keyword}] 取消之前的后台分析任务")

            self._background_tasks[keyword] = asyncio.create_task(
                self._analyze_and_store_background(keyword, all_posts)
            )
            print(f"[{keyword}] 已启动后台AI分析任务")

        except Exception as e:
            results["success"] = False
            results["error"] = str(e)
            print(f"[{keyword}] 爬取失败: {e}")

        return results

    async def run_once(self):
        db = get_database()
        if db is None:
            print("数据库未连接，等待...")
            return

        monitors = await db.monitors.find({"active": True}).to_list(100)
        print(f"找到 {len(monitors)} 个活跃监控任务")

        for monitor in monitors:
            keyword = monitor["keyword"]
            sources = monitor.get("sources", ["douban", "weibo"])
            print(f"开始处理关键词: {keyword}")
            await self.scrape_and_analyze_keyword(keyword, sources)
            await asyncio.sleep(5)

    async def start_continuous(self, interval_minutes: int = 30):
        self.is_running = True
        print(f"持续爬虫服务启动，间隔 {interval_minutes} 分钟")

        while self.is_running:
            try:
                await self.run_once()
            except Exception as e:
                print(f"持续爬虫出错: {e}")

            for _ in range(interval_minutes):
                if not self.is_running:
                    break
                await asyncio.sleep(60)

        print("持续爬虫服务已停止")

    def stop(self):
        self.is_running = False
        if self._task:
            self._task.cancel()

continuous_scraper = ContinuousScraper()