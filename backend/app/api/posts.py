from fastapi import APIRouter, HTTPException, Body
from datetime import datetime
from bson import ObjectId
from app.core.database import get_database
from app.models.schemas import PostModel
from app.services.ai_service import ai_service

router = APIRouter(prefix="/api/posts", tags=["posts"])

@router.post("", status_code=201)
async def create_post(post: dict = Body(...)):
    db = get_database()

    url_hash = post.get("url_hash")
    if url_hash:
        existing = await db.posts.find_one({"url_hash": url_hash})
        if existing:
            raise HTTPException(status_code=409, detail="帖子已存在")

    sentiment_result = await ai_service.analyze_sentiment(post.get("content", ""))
    post["sentiment"] = sentiment_result.sentiment
    post["confidence"] = sentiment_result.confidence
    post["created_at"] = datetime.utcnow()

    result = await db.posts.insert_one(post)
    post["_id"] = str(result.inserted_id)

    return {"id": str(result.inserted_id), "sentiment": sentiment_result.model_dump()}

@router.get("")
async def get_posts(
    keyword: str,
    page: int = 1,
    size: int = 20,
    sentiment: str = None
):
    db = get_database()

    query = {"keyword": keyword}
    if sentiment:
        query["sentiment"] = sentiment

    print(f"[Posts API] keyword={keyword}, sentiment={sentiment}, query={query}")

    skip = (page - 1) * size
    posts = await db.posts.find(query).sort("timestamp", -1).skip(skip).limit(size).to_list(size)

    print(f"[Posts API] Found {len(posts)} posts")

    for p in posts:
        p["_id"] = str(p["_id"])

    return posts
