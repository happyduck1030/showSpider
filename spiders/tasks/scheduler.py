import asyncio
import httpx
import os
from datetime import datetime
from spiders.crawler import crawl_all_sources

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

async def save_posts_to_backend(posts: list):
    if not posts:
        return

    async with httpx.AsyncClient(timeout=30.0) as client:
        for post in posts:
            try:
                response = await client.post(
                    f"{BACKEND_URL}/api/posts",
                    json=post
                )
                if response.status_code == 201:
                    print(f"已保存: {post['content'][:30]}...")
                elif response.status_code == 409:
                    print(f"重复数据: {post['url']}")
                else:
                    print(f"保存失败: {response.status_code}")
            except Exception as e:
                print(f"保存异常: {e}")

async def get_monitored_keywords():
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{BACKEND_URL}/api/monitors")
            if response.status_code == 200:
                monitors = response.json()
                return [m["keyword"] for m in monitors if m.get("active", True)]
            return []
    except Exception as e:
        print(f"获取监控关键词失败: {e}")
        return ["流浪地球3"]

async def run_spider_task():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始爬取任务...")

    keywords = await get_monitored_keywords()
    print(f"监控关键词: {keywords}")

    for keyword in keywords:
        print(f"正在爬取: {keyword}")
        posts = await crawl_all_sources(keyword)
        print(f"获取到 {len(posts)} 条数据")

        if posts:
            await save_posts_to_backend(posts)

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 爬取任务完成")

async def main():
    interval_minutes = int(os.getenv("SPIDER_INTERVAL_MINUTES", "5"))

    while True:
        await run_spider_task()
        await asyncio.sleep(interval_minutes * 60)

if __name__ == "__main__":
    asyncio.run(main())
