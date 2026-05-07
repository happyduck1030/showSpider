import httpx
import asyncio
import hashlib
import json
import re
from datetime import datetime
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from app.core.config import settings

class DoubanScraper:
    def __init__(self):
        self.base_url = "https://movie.douban.com"
        self.search_url = "https://movie.douban.com/j/search_subjects"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
        self.cookie_value = f'"{settings.DOUBAN_DBLC2}"'
        self.client: Optional[httpx.Client] = None

    def __enter__(self):
        self.client = httpx.Client(
            headers=self.headers,
            cookies={"dbcl2": self.cookie_value},
            timeout=60.0,
            follow_redirects=True
        )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            self.client.close()

    def _generate_url_hash(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()

    def _parse_timestamp(self, time_str: str) -> datetime:
        try:
            if not time_str:
                return datetime.now()
            if "分钟前" in time_str:
                return datetime.now()
            elif "小时前" in time_str:
                return datetime.now()
            elif "今天" in time_str:
                parts = time_str.replace("今天", "").strip().split(":")
                if len(parts) >= 2:
                    return datetime.now().replace(hour=int(parts[0]), minute=int(parts[1]), second=0)
            elif "-" in time_str and time_str.count("-") >= 2:
                return datetime.strptime(time_str.strip(), "%Y-%m-%d %H:%M:%S")
            return datetime.now()
        except:
            return datetime.now()

    def search_movie(self, keyword: str) -> List[Dict]:
        try:
            params = {
                "type": "movie",
                "tag": keyword,
                "page_limit": 20,
                "page_start": 0
            }
            print(f"正在搜索豆瓣关键词: {keyword}")
            response = self.client.get(self.search_url, params=params)
            print(f"搜索响应状态: {response.status_code}")

            if response.status_code != 200:
                print(f"搜索请求失败: {response.status_code}")
                return []

            try:
                data = response.json()
            except Exception as json_err:
                print(f"JSON解析失败: {json_err}")
                return []

            subjects = data.get("subjects", [])
            print(f"找到 {len(subjects)} 个电影")
            return subjects
        except Exception as e:
            print(f"豆瓣搜索失败: {e}")
            return []

    def get_comments(self, movie_id: str, keyword: str = "", page: int = 0) -> List[Dict]:
        comments_url = f"https://movie.douban.com/subject/{movie_id}/comments"
        comments_data = []

        try:
            params = {"start": page * 20, "limit": 20, "status": "P", "sort": "new_score"}
            print(f"正在获取评论页: {page}")

            response = self.client.get(comments_url, params=params)
            print(f"评论页响应状态: {response.status_code}")

            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.text, "html.parser")
            comment_items = soup.select("div.comment-item")

            if not comment_items:
                print(f"未找到评论元素")

            for item in comment_items[:10]:
                try:
                    user_elem = item.select_one("span.user-info a")
                    content_elem = item.select_one("span.short")
                    rating_elem = item.select_one("span.rating")
                    date_elem = item.select_one("span.comment-time")

                    if content_elem:
                        comment = {
                            "source": "douban",
                            "keyword": keyword,
                            "user": user_elem.text.strip() if user_elem else "匿名用户",
                            "content": content_elem.text.strip(),
                            "timestamp": self._parse_timestamp(date_elem.text.strip() if date_elem else ""),
                            "sentiment": "",
                            "confidence": 0,
                            "meta": {
                                "likes": 0,
                                "reposts": 0,
                                "comments": 0,
                                "platform": "douban",
                                "rating": rating_elem.get("class", [""])[1] if rating_elem else ""
                            },
                            "url": f"https://movie.douban.com/subject/{movie_id}/",
                            "url_hash": self._generate_url_hash(f"douban_{movie_id}_{content_elem.text.strip()}")
                        }
                        comments_data.append(comment)
                except Exception as e:
                    print(f"解析评论失败: {e}")
                    continue

            print(f"本页获取 {len(comments_data)} 条评论")
            return comments_data
        except Exception as e:
            print(f"获取豆瓣评论失败: {e}")
            return []

    def scrape_keyword(self, keyword: str, max_pages: int = 1, max_comments: int = 20) -> List[Dict]:
        all_comments = []

        movies = self.search_movie(keyword)

        if not movies:
            print(f"未找到关于'{keyword}'的电影，尝试去除数字后缀搜索")
            keyword_stripped = re.sub(r'\d+$', '', keyword).strip()
            if keyword_stripped and keyword_stripped != keyword:
                movies = self.search_movie(keyword_stripped)

        if not movies:
            print(f"未找到关于'{keyword}'或'{keyword_stripped}'的电影")
            return all_comments

        for movie in movies[:2]:
            if len(all_comments) >= max_comments:
                break
            movie_id = movie.get("id", "")
            movie_title = movie.get("title", "")
            print(f"正在爬取电影: {movie_title} (ID: {movie_id})")

            for page in range(max_pages):
                comments = self.get_comments(movie_id, keyword, page)
                if not comments:
                    break
                for comment in comments:
                    if len(all_comments) >= max_comments:
                        break
                    all_comments.append(comment)
                if len(all_comments) >= max_comments:
                    break
                import time
                time.sleep(0.5)

        print(f"共获取 {len(all_comments)} 条评论")
        return all_comments[:max_comments]

def run_douban_scraper(keyword: str, max_pages: int = 1, max_comments: int = 20) -> List[Dict]:
    with DoubanScraper() as scraper:
        return scraper.scrape_keyword(keyword, max_pages=max_pages, max_comments=max_comments)

async def run_douban_scraper_async(keyword: str, max_pages: int = 1, max_comments: int = 20) -> List[Dict]:
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, run_douban_scraper, keyword, max_pages, max_comments)