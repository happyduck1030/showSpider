import asyncio
from datetime import datetime
from typing import List, Dict
from app.services.scrapers.douban_scraper import run_douban_scraper_async
from app.services.scrapers.weibo_scraper import WeiboScraper
from app.core.database import get_database

class ScraperService:
    async def scrape_and_analyze(self, keyword: str, sources: List[str] = None) -> Dict:
        if sources is None:
            sources = ["douban"]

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
                douban_posts = await run_douban_scraper_async(keyword)
                all_posts.extend(douban_posts)

            if "weibo" in sources:
                print("跳过微博爬虫（Cookie过期）")

            results["scraped_count"] = len(all_posts)
            results["posts"] = all_posts

            db = get_database()
            if db is not None and all_posts:
                for post in all_posts:
                    post["analyzed_at"] = datetime.utcnow()
                await db.posts.insert_many(all_posts)
                results["analyzed_count"] = len(all_posts)

        except Exception as e:
            results["success"] = False
            results["error"] = str(e)

        return results

    async def scrape_douban_only(self, keyword: str) -> Dict:
        results = {
            "keyword": keyword,
            "scraped_count": 0,
            "analyzed_count": 0,
            "success": True,
            "error": None,
            "posts": []
        }

        try:
            posts = await run_douban_scraper_async(keyword)
            results["scraped_count"] = len(posts)
            results["posts"] = posts

            db = get_database()
            if db is not None and posts:
                for post in posts:
                    post["analyzed_at"] = datetime.utcnow()
                await db.posts.insert_many(posts)
                results["analyzed_count"] = len(posts)

        except Exception as e:
            results["success"] = False
            results["error"] = str(e)

        return results

    async def scrape_weibo_only(self, keyword: str) -> Dict:
        results = {
            "keyword": keyword,
            "scraped_count": 0,
            "analyzed_count": 0,
            "success": True,
            "error": None,
            "posts": []
        }

        try:
            async with WeiboScraper() as weibo:
                posts = await weibo.scrape_keyword(keyword, max_pages=2)

            results["scraped_count"] = len(posts)
            results["posts"] = posts

            db = get_database()
            if db is not None and posts:
                for post in posts:
                    post["analyzed_at"] = datetime.utcnow()
                await db.posts.insert_many(posts)
                results["analyzed_count"] = len(posts)

        except Exception as e:
            results["success"] = False
            results["error"] = str(e)

        return results

scraper_service = ScraperService()