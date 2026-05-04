import asyncio
import aiohttp
import hashlib
from datetime import datetime
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import random

class BaseSpider:
    def __init__(self):
        self.source = "unknown"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/html",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
        }

    def generate_url_hash(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()

    async def fetch(self, session: aiohttp.ClientSession, url: str) -> Optional[str]:
        try:
            async with session.get(url, headers=self.headers, timeout=10) as response:
                if response.status == 200:
                    return await response.text()
                return None
        except Exception as e:
            print(f"请求失败 {url}: {e}")
            return None

    async def crawl(self, keyword: str) -> List[Dict]:
        raise NotImplementedError


class DoubanSpider(BaseSpider):
    def __init__(self):
        super().__init__()
        self.source = "douban"

    async def crawl(self, keyword: str) -> List[Dict]:
        results = []

        search_url = f"https://www.douban.com/search?q={keyword}&cat=1002"
        async with aiohttp.ClientSession() as session:
            html = await self.fetch(session, search_url)
            if html:
                soup = BeautifulSoup(html, "lxml")
                items = soup.select(".result")

                for item in items[:10]:
                    title_elem = item.select_one(".title")
                    url_elem = item.select_one(".rank-text a")

                    if title_elem and url_elem:
                        content = title_elem.get_text(strip=True)
                        url = url_elem.get("href", "")

                        results.append({
                            "source": self.source,
                            "keyword": keyword,
                            "user": "豆瓣用户",
                            "content": content,
                            "timestamp": datetime.utcnow(),
                            "url": url,
                            "url_hash": self.generate_url_hash(url),
                            "meta": {"platform": "douban"}
                        })

        return results


class WeiboSpider(BaseSpider):
    def __init__(self):
        super().__init__()
        self.source = "weibo"
        self.mobile_headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "Referer": "https://m.weibo.cn",
            "Accept": "application/json, text/plain"
        }

    async def crawl(self, keyword: str) -> List[Dict]:
        results = []

        api_url = f"https://m.weibo.cn/api/container/getIndex?type=wb&q={keyword}&containerid=100103type=1%3D%26q%3D{keyword}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(api_url, headers=self.mobile_headers, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        cards = data.get("data", {}).get("cards", [])

                        for card in cards[:10]:
                            mblog = card.get("mblog", {})
                            if mblog:
                                content = mblog.get("text", "").replace("<br>", " ")
                                soup = BeautifulSoup(content, "lxml")
                                content = soup.get_text(strip=True)

                                created_at = mblog.get("created_at", "")
                                timestamp = datetime.strptime(created_at, "%a %b %d %H:%M:%S +0800 %Y") if created_at else datetime.utcnow()

                                results.append({
                                    "source": self.source,
                                    "keyword": keyword,
                                    "user": mblog.get("user", {}).get("screen_name", "微博用户"),
                                    "content": content[:500],
                                    "timestamp": timestamp,
                                    "url": f"https://weibo.com/{mblog.get('id', '')}",
                                    "url_hash": self.generate_url_hash(f"weibo_{mblog.get('id', '')}"),
                                    "meta": {
                                        "likes": mblog.get("attitudes_count", 0),
                                        "reposts": mblog.get("reposts_count", 0),
                                        "comments": mblog.get("comments_count", 0),
                                        "platform": "weibo"
                                    }
                                })
        except Exception as e:
            print(f"微博爬取失败: {e}")

        return results


async def crawl_all_sources(keyword: str) -> List[Dict]:
    spiders = [DoubanSpider(), WeiboSpider()]
    tasks = [spider.crawl(keyword) for spider in spiders]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_posts = []
    for r in results:
        if isinstance(r, list):
            all_posts.extend(r)

    return all_posts


if __name__ == "__main__":
    async def test():
        posts = await crawl_all_sources("流浪地球")
        print(f"获取到 {len(posts)} 条数据")
        for p in posts[:3]:
            print(p)

    asyncio.run(test())
