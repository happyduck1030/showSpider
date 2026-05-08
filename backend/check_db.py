import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

MONGODB_URL = "mongodb://localhost:27017"
MONGODB_DB = "sentiment_monitor"

async def check_posts():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB]

    print("检查数据库中的帖子...")
    posts = await db.posts.find({}, {"url_hash": 1, "content": 1, "sentiment": 1, "keyword": 1}).limit(30).to_list(30)

    print(f"数据库中共有 {await db.posts.count_documents({})} 条帖子")
    print(f"\n前 30 条帖子:")
    for i, p in enumerate(posts):
        print(f"{i+1}. keyword={p.get('keyword')}, sentiment={p.get('sentiment')}, content={p.get('content', '')[:50]}...")

    # 检查有 sentiment 的帖子
    with_sentiment = await db.posts.count_documents({"sentiment": {"$in": ["positive", "negative", "neutral"]}})
    without_sentiment = await db.posts.count_documents({"sentiment": {"$in": ["positive", "negative", "neutral"]}, "$exists": False})

    print(f"\n有 sentiment 的帖子: {with_sentiment}")
    print(f"没有 sentiment 的帖子: {without_sentiment}")

    # 检查 sentiment 字段的值分布
    pipeline = [
        {"$group": {"_id": "$sentiment", "count": {"$sum": 1}}}
    ]
    sentiment_dist = await db.posts.aggregate(pipeline).to_list(10)
    print(f"\nSentiment 分布: {sentiment_dist}")

    client.close()

if __name__ == "__main__":
    asyncio.run(check_posts())
