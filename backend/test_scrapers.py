import asyncio
from app.services.scrapers.douban_scraper import run_douban_scraper_async
from app.services.scrapers.weibo_scraper import WeiboScraper

async def test_scrapers():
    keyword = "阿凡达"

    print(f"=== 测试豆瓣爬虫 ===")
    try:
        douban_posts = await run_douban_scraper_async(keyword)
        print(f"豆瓣获取 {len(douban_posts)} 条")
        for i, p in enumerate(douban_posts[:3]):
            print(f"  {i+1}. {p.get('content', '')[:50]}...")
    except Exception as e:
        print(f"豆瓣失败: {e}")

    print(f"\n=== 测试微博爬虫 ===")
    try:
        async with WeiboScraper() as weibo:
            weibo_posts = await weibo.scrape_keyword(keyword, max_pages=1, max_posts=10)
        print(f"微博获取 {len(weibo_posts)} 条")
        for i, p in enumerate(weibo_posts[:3]):
            print(f"  {i+1}. {p.get('content', '')[:50]}...")
    except Exception as e:
        print(f"微博失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_scrapers())
