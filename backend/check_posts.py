import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

MONGODB_URL = "mongodb://localhost:27017"
MONGODB_DB = "sentiment_monitor"

async def check_posts():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB]

    keyword = "阿凡达"  # 或者你想要的关键词

    print(f"检查 keyword='{keyword}' 的帖子，按 _id 倒序：")
    posts = await db.posts.find({"keyword": keyword}).sort([("_id", -1)]).limit(10).to_list(10)

    print(f"共 {await db.posts.count_documents({'keyword': keyword})} 条帖子")
    print(f"\n前 10 条（最新）：")
    for i, p in enumerate(posts):
        print(f"{i+1}. _id={p['_id']}, sentiment={p.get('sentiment')}, content={p.get('content', '')[:40]}...")

    client.close()

if __name__ == "__main__":
    asyncio.run(check_posts())
