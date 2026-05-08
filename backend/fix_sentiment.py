import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

MONGODB_URL = "mongodb://localhost:27017"
MONGODB_DB = "sentiment_monitor"

async def fix_invalid_sentiment():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB]

    print("查找 sentiment 为 'already_analyzed' 或 null 的帖子...")

    # 查找 sentiment 无效的帖子
    invalid_posts = await db.posts.find({
        "$or": [
            {"sentiment": "already_analyzed"},
            {"sentiment": None},
            {"sentiment": ""},
            {"sentiment": {"$exists": False}}
        ]
    }).to_list(1000)

    print(f"找到 {len(invalid_posts)} 条无效 sentiment 的帖子")

    # 将这些帖子的 sentiment 设为 null，以便重新分析
    result = await db.posts.update_many(
        {
            "$or": [
                {"sentiment": "already_analyzed"},
                {"sentiment": None},
                {"sentiment": ""},
                {"sentiment": {"$exists": False}}
            ]
        },
        {"$set": {"sentiment": None}}
    )

    print(f"更新了 {result.modified_count} 条帖子的 sentiment 为 None")

    # 验证
    null_count = await db.posts.count_documents({"sentiment": None})
    print(f"\n现在 sentiment 为 None 的帖子: {null_count} 条")

    client.close()
    print("\n完成！这些帖子将在下次爬取时被重新分析。")

if __name__ == "__main__":
    asyncio.run(fix_invalid_sentiment())
