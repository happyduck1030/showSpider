from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.database import Database
from app.core.config import settings

client: AsyncIOMotorClient = None
db: Database = None

async def connect_to_mongo():
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]

    db.posts.create_index([("keyword", 1), ("timestamp", -1)])
    db.posts.create_index([("url_hash", 1)], unique=True)
    db.alerts.create_index([("keyword", 1), ("trigger_time", -1)])
    db.monitors.create_index([("keyword", 1)], unique=True)
    db.ai_summaries.create_index([("keyword", 1)], unique=True)

async def close_mongo_connection():
    global client
    if client:
        client.close()

def get_database() -> Database:
    return db
