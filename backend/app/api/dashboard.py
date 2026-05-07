from fastapi import APIRouter, Query
from typing import List, Optional
from datetime import datetime, timedelta
import jieba
from collections import Counter
from app.core.database import get_database
from app.models.schemas import DashboardSummary, TrendDataPoint, WordCloudItem, PostModel, AISummaryModel
from app.services.ai_service import ai_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/summary", response_model=DashboardSummary)
async def get_summary(keyword: str):
    db = get_database()

    total = await db.posts.count_documents({"keyword": keyword})

    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_new = await db.posts.count_documents({"keyword": keyword, "timestamp": {"$gte": today_start}})

    positive = await db.posts.count_documents({"keyword": keyword, "sentiment": "positive"})
    negative = await db.posts.count_documents({"keyword": keyword, "sentiment": "negative"})
    neutral = await db.posts.count_documents({"keyword": keyword, "sentiment": "neutral"})

    latest_alert = await db.alerts.find_one(
        {"keyword": keyword, "resolved": False},
        sort=[("trigger_time", -1)]
    )
    alert_status = "active" if latest_alert else "normal"

    return DashboardSummary(
        total=total,
        positive=positive,
        negative=negative,
        neutral=neutral,
        alert_status=alert_status,
        today_new=today_new
    )

@router.get("/trend", response_model=List[TrendDataPoint])
async def get_trend(keyword: str, hours: int = Query(default=24, ge=1, le=168)):
    db = get_database()

    now = datetime.now()
    start_time = now - timedelta(hours=hours)

    print(f"[Trend API] keyword={keyword}, hours={hours}, now={now}, start={start_time}")

    pipeline = [
        {
            "$match": {
                "keyword": keyword,
                "timestamp": {"$gte": start_time}
            }
        },
        {
            "$group": {
                "_id": {
                    "hour": {"$dateToString": {"format": "%Y-%m-%dT%H:00", "date": "$timestamp"}},
                    "sentiment": "$sentiment"
                },
                "count": {"$sum": 1}
            }
        },
        {
            "$sort": {"_id.hour": 1}
        }
    ]

    results = await db.posts.aggregate(pipeline).to_list(1000)

    print(f"[Trend API] Matched {len(results)} aggregation results")

    trend_map = {}
    for r in results:
        hour = r["_id"]["hour"]
        sentiment = r["_id"]["sentiment"]
        count = r["count"]

        if hour not in trend_map:
            trend_map[hour] = {"time": hour, "positive": 0, "negative": 0, "neutral": 0}

        if sentiment in trend_map[hour]:
            trend_map[hour][sentiment] = count

    return [TrendDataPoint(**v) for v in trend_map.values()]

@router.get("/wordcloud", response_model=List[WordCloudItem])
async def get_wordcloud(keyword: str, limit: int = Query(default=100, ge=10, le=500)):
    db = get_database()

    posts = await db.posts.find({"keyword": keyword}).to_list(1000)

    stopwords = set(['的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'])

    words = []
    for post in posts:
        content = post.get("content", "")
        segs = jieba.cut(content)
        words.extend([w for w in segs if len(w) >= 2 and w not in stopwords])

    word_counts = Counter(words).most_common(limit)

    return [WordCloudItem(name=word, value=count) for word, count in word_counts]

@router.get("/posts", response_model=List[PostModel])
async def get_posts(
    keyword: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    sentiment: Optional[str] = None
):
    db = get_database()

    query = {"keyword": keyword}
    if sentiment:
        query["sentiment"] = sentiment

    skip = (page - 1) * size
    posts = await db.posts.find(query).sort("timestamp", -1).skip(skip).limit(size).to_list(size)

    for p in posts:
        p["_id"] = str(p["_id"])

    return posts

@router.get("/summary/ai")
async def get_ai_summary(keyword: str):
    db = get_database()

    existing = await db.ai_summaries.find_one({"keyword": keyword})
    if existing:
        existing["_id"] = str(existing["_id"])
        return existing

    positive_posts = await db.posts.find({"keyword": keyword, "sentiment": "positive"}).limit(2).to_list(2)
    negative_posts = await db.posts.find({"keyword": keyword, "sentiment": "negative"}).limit(2).to_list(2)
    neutral_posts = await db.posts.find({"keyword": keyword, "sentiment": "neutral"}).limit(2).to_list(2)

    sample_positive = [p.get("content", "") for p in positive_posts if p.get("content")]
    sample_negative = [p.get("content", "") for p in negative_posts if p.get("content")]
    sample_neutral = [p.get("content", "") for p in neutral_posts if p.get("content")]

    print(f"[AI Summary] keyword={keyword}, positive={len(sample_positive)}, negative={len(sample_negative)}, neutral={len(sample_neutral)}")

    summary = await ai_service.summarize_reviews(
        keyword=keyword,
        positive_count=len(positive_posts),
        negative_count=len(negative_posts),
        neutral_count=len(neutral_posts),
        sample_positive=sample_positive,
        sample_negative=sample_negative,
        sample_neutral=sample_neutral
    )

    now = datetime.utcnow()
    ai_summary = AISummaryModel(
        keyword=keyword,
        summary=summary.get("summary", ""),
        main_sentiment=summary.get("main_sentiment", "unknown"),
        audience_mood=summary.get("audience_mood", ""),
        key_themes=summary.get("key_themes", []),
        recommendations=summary.get("recommendations", ""),
        positive_count=len(positive_posts),
        negative_count=len(negative_posts),
        neutral_count=len(neutral_posts),
        created_at=now,
        updated_at=now
    )

    await db.ai_summaries.update_one(
        {"keyword": keyword},
        {"$set": ai_summary.model_dump(by_alias=True, exclude={"id"})},
        upsert=True
    )

    result = await db.ai_summaries.find_one({"keyword": keyword})
    result["_id"] = str(result["_id"])
    return result

@router.post("/summary/ai/refresh")
async def refresh_ai_summary(keyword: str):
    db = get_database()

    positive_posts = await db.posts.find({"keyword": keyword, "sentiment": "positive"}).limit(2).to_list(2)
    negative_posts = await db.posts.find({"keyword": keyword, "sentiment": "negative"}).limit(2).to_list(2)
    neutral_posts = await db.posts.find({"keyword": keyword, "sentiment": "neutral"}).limit(2).to_list(2)

    sample_positive = [p.get("content", "") for p in positive_posts if p.get("content")]
    sample_negative = [p.get("content", "") for p in negative_posts if p.get("content")]
    sample_neutral = [p.get("content", "") for p in neutral_posts if p.get("content")]

    print(f"[AI Summary Refresh] keyword={keyword}, positive={len(sample_positive)}, negative={len(sample_negative)}, neutral={len(sample_neutral)}")

    summary = await ai_service.summarize_reviews(
        keyword=keyword,
        positive_count=len(positive_posts),
        negative_count=len(negative_posts),
        neutral_count=len(neutral_posts),
        sample_positive=sample_positive,
        sample_negative=sample_negative,
        sample_neutral=sample_neutral
    )

    now = datetime.utcnow()
    ai_summary = AISummaryModel(
        keyword=keyword,
        summary=summary.get("summary", ""),
        main_sentiment=summary.get("main_sentiment", "unknown"),
        audience_mood=summary.get("audience_mood", ""),
        key_themes=summary.get("key_themes", []),
        recommendations=summary.get("recommendations", ""),
        positive_count=len(positive_posts),
        negative_count=len(negative_posts),
        neutral_count=len(neutral_posts),
        created_at=now,
        updated_at=now
    )

    await db.ai_summaries.update_one(
        {"keyword": keyword},
        {"$set": ai_summary.model_dump(by_alias=True, exclude={"id"})},
        upsert=True
    )

    result = await db.ai_summaries.find_one({"keyword": keyword})
    result["_id"] = str(result["_id"])
    return result
