import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

MONGODB_URL = "mongodb://localhost:27017"
MONGODB_DB = "sentiment_monitor"

async def remove_duplicate_posts():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB]

    print("开始检查重复数据...")

    pipeline = [
        {"$group": {
            "_id": "$url_hash",
            "count": {"$sum": 1},
            "ids": {"$push": "$_id"}
        }},
        {"$match": {"count": {"$gt": 1}}}
    ]

    duplicate_groups = await db.posts.aggregate(pipeline).to_list(1000)

    if not duplicate_groups:
        print("没有发现重复数据")
        client.close()
        return

    print(f"发现 {len(duplicate_groups)} 组重复数据")

    total_deleted = 0
    for group in duplicate_groups:
        url_hash = group["_id"]
        ids = group["ids"]

        keep_id = ids[0]
        delete_ids = ids[1:]

        result = await db.posts.delete_many({"_id": {"$in": delete_ids}})
        total_deleted += result.deleted_count
        print(f"  url_hash={url_hash}: 保留1条，删除 {len(delete_ids)} 条")

    print(f"\n总共删除了 {total_deleted} 条重复数据")

    all_posts = await db.posts.find().to_list(100000)
    url_hashes = set()
    duplicates = []
    for post in all_posts:
        if post["url_hash"] in url_hashes:
            duplicates.append(post["_id"])
        else:
            url_hashes.add(post["url_hash"])

    if duplicates:
        result = await db.posts.delete_many({"_id": {"$in": duplicates}})
        print(f"二次检查：又删除了 {result.deleted_count} 条残留重复数据")

    client.close()
    print("\n完成！")

if __name__ == "__main__":
    asyncio.run(remove_duplicate_posts())
