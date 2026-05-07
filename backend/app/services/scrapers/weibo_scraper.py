import httpx
import asyncio
import hashlib
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from app.core.config import settings

class WeiboScraper:
    def __init__(self):
        self.base_url = "https://weibo.com"
        self.api_url = "https://weibo.com/ajax/statuses/mblogTimeline"
        self.search_url = "https://weibo.com/ajax/search"
        self.mobile_search_url = "https://m.weibo.cn/api/container/getIndex"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://weibo.com"
        }
        self.mobile_headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://m.weibo.cn"
        }
        self.cookies = {
            "SUB": settings.WEIBO_SUB,
            "SUBP": settings.WEIBO_SUBP
        }
        self.client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            headers=self.headers,
            cookies=self.cookies,
            timeout=60.0,
            follow_redirects=True
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()

    def _generate_url_hash(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        try:
            if timestamp_str and timestamp_str.isdigit():
                return datetime.fromtimestamp(int(timestamp_str))
            return datetime.now()
        except:
            return datetime.now()

    def _extract_text_from_content(self, content: str) -> str:
        if not content:
            return ""
        text = re.sub(r'<[^>]+>', '', content)
        text = re.sub(r'#\w+#', '', text)
        text = re.sub(r'@\w+', '', text)
        return text.strip()

    async def search_keyword(self, keyword: str, page: int = 1) -> List[Dict]:
        try:
            params = {
                "q": keyword,
                "page": page,
                "count": 20,
                "type": "all"
            }

            print(f"正在搜索微博关键词(PC端): {keyword}, 页码: {page}")
            response = await self.client.get(self.search_url, params=params)
            print(f"微博搜索响应状态: {response.status_code}")

            if response.status_code != 200:
                print(f"微博搜索请求失败: {response.status_code}")
                return await self.search_keyword_mobile(keyword, page)

            try:
                data = response.json()
            except Exception as json_err:
                print(f"微博JSON解析失败: {json_err}")
                print(f"响应文本: {response.text[:500]}")
                return await self.search_keyword_mobile(keyword, page)

            posts = []
            if data.get("ok") == 1:
                grp_data = data.get("data", {}).get("group", [])
                print(f"获取到 {len(grp_data)} 条数据")

                for item in grp_data:
                    text = self._extract_text_from_content(item.get("text", ""))
                    if not text:
                        continue

                    post = {
                        "source": "weibo",
                        "keyword": keyword,
                        "user": item.get("user", {}).get("screen_name", "匿名用户"),
                        "content": text,
                        "timestamp": self._parse_timestamp(str(item.get("created_at", ""))),
                        "sentiment": "",
                        "confidence": 0,
                        "meta": {
                            "likes": item.get("attitudes_count", 0),
                            "reposts": item.get("reposts_count", 0),
                            "comments": item.get("comments_count", 0),
                            "platform": "weibo"
                        },
                        "url": f"https://weibo.com/detail/{item.get('id', '')}",
                        "url_hash": self._generate_url_hash(f"weibo_{item.get('id', '')}")
                    }
                    posts.append(post)
            else:
                print(f"PC端API返回失败，尝试移动端API: {str(data)[:200]}")
                return await self.search_keyword_mobile(keyword, page)

            print(f"解析出 {len(posts)} 条微博")
            return posts
        except Exception as e:
            print(f"微博搜索失败: {e}")
            return await self.search_keyword_mobile(keyword, page)

    async def search_keyword_mobile(self, keyword: str, page: int = 1) -> List[Dict]:
        try:
            from bs4 import BeautifulSoup
            
            search_url = f"https://s.weibo.com/weibo?q={keyword}&page={page}"
            
            print(f"正在搜索微博关键词(网页版): {keyword}, 页码: {page}")
            response = await self.client.get(search_url)
            print(f"微博网页搜索响应状态: {response.status_code}")

            if response.status_code != 200:
                print(f"微博网页搜索请求失败: {response.status_code}")
                return []

            soup = BeautifulSoup(response.text, "html.parser")
            cards = soup.select("div.card-wrap")
            
            posts = []
            for card in cards:
                try:
                    user_elem = card.select_one("a.name")
                    content_elem = card.select_one("p.txt")
                    time_elem = card.select_one("span.time")
                    stats_elem = card.select("div.card-act > ul > li")
                    
                    if not content_elem:
                        continue
                    
                    text = self._extract_text_from_content(content_elem.get_text(strip=True))
                    if not text:
                        continue

                    likes = 0
                    reposts = 0
                    comments = 0
                    
                    for stat in stats_elem:
                        stat_text = stat.get_text(strip=True)
                        if '赞' in stat_text:
                            likes = int(stat_text.replace('赞', '').strip()) if stat_text.replace('赞', '').strip().isdigit() else 0
                        elif '转发' in stat_text:
                            reposts = int(stat_text.replace('转发', '').strip()) if stat_text.replace('转发', '').strip().isdigit() else 0
                        elif '评论' in stat_text:
                            comments = int(stat_text.replace('评论', '').strip()) if stat_text.replace('评论', '').strip().isdigit() else 0

                    post = {
                        "source": "weibo",
                        "keyword": keyword,
                        "user": user_elem.get_text(strip=True) if user_elem else "匿名用户",
                        "content": text,
                        "timestamp": self._parse_timestamp(time_elem.get_text(strip=True) if time_elem else ""),
                        "sentiment": "",
                        "confidence": 0,
                        "meta": {
                            "likes": likes,
                            "reposts": reposts,
                            "comments": comments,
                            "platform": "weibo"
                        },
                        "url": f"https://s.weibo.com/weibo?q={keyword}",
                        "url_hash": self._generate_url_hash(f"weibo_web_{keyword}_{len(posts)}")
                    }
                    posts.append(post)
                except Exception as e:
                    continue

            print(f"网页版解析出 {len(posts)} 条微博")
            return posts
        except Exception as e:
            print(f"微博网页搜索失败: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def get_timeline(self, page: int = 1) -> List[Dict]:
        try:
            params = {
                "page": page,
                "count": 20
            }

            print(f"正在获取微博广场第{page}页...")
            response = await self.client.get(self.api_url, params=params)
            print(f"响应状态: {response.status_code}")

            if response.status_code != 200:
                return []

            data = response.json()
            posts = []

            if data.get("ok") == 1:
                posts_data = data.get("data", {}).get("list", [])
                for item in posts_data:
                    text = self._extract_text_from_content(item.get("text", ""))
                    if not text:
                        continue

                    post = {
                        "source": "weibo",
                        "keyword": "",
                        "user": item.get("user", {}).get("screen_name", "匿名用户"),
                        "content": text,
                        "timestamp": self._parse_timestamp(str(item.get("created_at", ""))),
                        "sentiment": "",
                        "confidence": 0,
                        "meta": {
                            "likes": item.get("attitudes_count", 0),
                            "reposts": item.get("reposts_count", 0),
                            "comments": item.get("comments_count", 0),
                            "platform": "weibo"
                        },
                        "url": f"https://weibo.com/detail/{item.get('id', '')}",
                        "url_hash": self._generate_url_hash(f"weibo_{item.get('id', '')}")
                    }
                    posts.append(post)

            return posts
        except Exception as e:
            print(f"获取微博广场失败: {e}")
            return []

    async def scrape_keyword(self, keyword: str, max_pages: int = 2, max_posts: int = 20) -> List[Dict]:
        all_posts = []
        login_required = False

        for page in range(1, max_pages + 1):
            if len(all_posts) >= max_posts:
                break
            print(f"正在爬取关键词'{keyword}'第{page}页...")
            posts = await self.search_keyword(keyword, page)

            if not posts and page == 1:
                print(f"第{page}页没有获取到数据，检查是否需要登录...")
                login_required = True
                break

            if not posts:
                print(f"第{page}页没有获取到数据")
                break

            for post in posts:
                if len(all_posts) >= max_posts:
                    break
                all_posts.append(post)
            await asyncio.sleep(2)

        if login_required:
            print(f"微博需要登录才能爬取数据，Cookie可能已过期")

        print(f"共获取 {len(all_posts)} 条微博")
        return all_posts[:max_posts]

    async def scrape_timeline(self, max_pages: int = 3) -> List[Dict]:
        all_posts = []

        for page in range(1, max_pages + 1):
            posts = await self.get_timeline(page)
            if not posts:
                break
            all_posts.extend(posts)
            await asyncio.sleep(2)

        return all_posts

async def run_weibo_scraper(keyword: str) -> List[Dict]:
    async with WeiboScraper() as scraper:
        return await scraper.scrape_keyword(keyword, max_pages=2)