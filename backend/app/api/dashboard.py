from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from typing import List, Optional
from datetime import datetime, timedelta
import jieba
import json
import asyncio
from collections import Counter
from app.core.database import get_database
from app.models.schemas import DashboardSummary, TrendDataPoint, WordCloudItem, PostModel, AISummaryModel
from app.services.ai_service import ai_service
from app.services.scrapers.douban_scraper import run_douban_scraper_async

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

@router.get("/scrape/stream")
async def scrape_and_analyze_stream(keyword: str, sources: str = "douban,weibo"):
    source_list = sources.split(",") if sources else ["douban", "weibo"]
    print(f"\n\n[Dashboard Stream] ================== 开始 ==================")
    print(f"[Dashboard Stream] keyword={keyword}, sources={source_list}")
    print(f"[Dashboard Stream] flush=True 测试")

    async def event_generator():
        try:
            print(f"[Dashboard Stream] event_generator 开始执行")
            import sys
            sys.stdout.flush()

            db = get_database()
            all_posts = []
            print(f"[Dashboard Stream] 开始爬取来源: douban (微博已禁用)")

            if "douban" in ["douban"]:
                try:
                    douban_posts = await run_douban_scraper_async(keyword)
                    print(f"[Dashboard Stream] 豆瓣获取 {len(douban_posts)} 条")
                    all_posts.extend(douban_posts)
                    for post in douban_posts:
                        yield f"data: {json.dumps({'type': 'scraped', 'source': 'douban', 'data': post}, default=str)}\n\n"
                except Exception as e:
                    print(f"[Dashboard Stream] 豆瓣爬取失败: {e}")
                    yield f"data: {json.dumps({'type': 'error', 'source': 'douban', 'message': str(e)})}\n\n"

            print(f"[Dashboard Stream] 共获取 {len(all_posts)} 条帖子")
            print(f"[Dashboard Stream] 准备查询数据库...")
            if not all_posts:
                yield f"data: {json.dumps({'type': 'complete', 'total': 0, 'analyzed': 0})}\n\n"
                return

            existing_map = {}
            if db is not None:
                url_hashes = [p.get("url_hash") for p in all_posts if p.get("url_hash")]
                print(f"[Dashboard Stream] 查询 {len(url_hashes)} 个url_hash是否已存在")
                if url_hashes:
                    existing_docs = await db.posts.find(
                        {"url_hash": {"$in": url_hashes}},
                        {"url_hash": 1, "sentiment": 1, "content": 1, "user": 1, "source": 1, "timestamp": 1, "meta": 1}
                    ).to_list(len(url_hashes))
                    print(f"[Dashboard Stream] 数据库中找到 {len(existing_docs)} 条已存在的帖子")
                    for doc in existing_docs:
                        existing_map[doc["url_hash"]] = doc

            posts_to_analyze = []
            existing_posts = []
            for post in all_posts:
                url_hash = post.get("url_hash")
                sentiment = None
                if url_hash and url_hash in existing_map:
                    existing = existing_map[url_hash]
                    sentiment = existing.get("sentiment", "")
                    if sentiment in ("positive", "negative", "neutral", "already_analyzed"):
                        existing["_id"] = str(existing.get("_id", ""))
                        existing_posts.append(existing)
                        yield f"data: {json.dumps({'type': 'existing', 'data': existing}, default=str)}\n\n"
                    else:
                        posts_to_analyze.append(post)
                else:
                    posts_to_analyze.append(post)

            print(f"[Dashboard Stream] 已有分析: {len(existing_posts)} 条, 需分析: {len(posts_to_analyze)} 条")
            yield f"data: {json.dumps({'type': 'status', 'message': f'获取 {len(all_posts)} 条，其中 {len(existing_posts)} 条已分析，{len(posts_to_analyze)} 条需分析'})}\n\n"

            new_analyzed = 0
            if posts_to_analyze:
                print(f"[Dashboard Stream] 开始AI分析 {len(posts_to_analyze)} 条帖子")
                posts_json = json.dumps([{"index": i, **p} for i, p in enumerate(posts_to_analyze)], ensure_ascii=False, default=str)
                print(f"[Dashboard Stream] posts_json预览: {posts_json[:500]}")
                yield f"data: {json.dumps({'type': 'posts_json', 'data': posts_json, 'count': len(posts_to_analyze)})}\n\n"

                print(f"[Dashboard Stream] 准备调用 ai_service.batch_analyze_sentiment_stream")
                analysis_count = 0
                async for result in ai_service.batch_analyze_sentiment_stream(posts_to_analyze):
                    print(f"[Dashboard Stream] AI返回结果: {result}")
                    if "error" in result:
                        print(f"[Dashboard Stream] AI分析错误: {result['error']}")
                        continue
                    analysis_count += 1
                    idx = result["index"]
                    sentiment = result["sentiment"]
                    if idx < len(posts_to_analyze):
                        post = posts_to_analyze[idx]
                        post["sentiment"] = sentiment
                        post["confidence"] = 0.8
                        post["analyzed_at"] = datetime.utcnow()
                        new_analyzed += 1
                        yield f"data: {json.dumps({'type': 'analyzed', 'index': idx, 'sentiment': sentiment, 'data': post, 'progress': f'{new_analyzed}/{len(posts_to_analyze)}'})}\n\n"

                print(f"[Dashboard Stream] AI分析完成，共 {analysis_count} 条结果")

                if db is not None and new_analyzed > 0:
                    try:
                        stored = 0
                        for post in posts_to_analyze:
                            if post.get("sentiment") in ("positive", "negative", "neutral"):
                                await db.posts.update_one(
                                    {"url_hash": post.get("url_hash")},
                                    {"$set": post},
                                    upsert=True
                                )
                                stored += 1
                        print(f"[Dashboard Stream] 存储了 {stored} 条新分析结果到数据库")
                    except Exception as e:
                        print(f"存储失败: {e}")

            print(f"[Dashboard Stream] 完成！共 {len(all_posts)} 条，新分析 {new_analyzed} 条")
            yield f"data: {json.dumps({'type': 'complete', 'total': len(all_posts), 'analyzed': new_analyzed, 'existing': len(existing_posts)})}\n\n"

        except Exception as e:
            print(f"Dashboard Stream错误: {e}")
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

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
