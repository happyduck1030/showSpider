from datetime import datetime, timedelta
from app.core.database import get_database
from app.core.config import settings
from app.models.schemas import AlertModel
import httpx

class AlertEngine:
    def __init__(self):
        self.negative_threshold = settings.NEGATIVE_THRESHOLD
        self.negative_ratio_threshold = settings.NEGATIVE_RATIO_THRESHOLD
        self.cooldown_minutes = settings.ALERT_COOLDOWN_MINUTES

    async def check_alert(self, keyword: str) -> AlertModel | None:
        db = get_database()

        window_start = datetime.utcnow() - timedelta(minutes=10)

        pipeline = [
            {
                "$match": {
                    "keyword": keyword,
                    "timestamp": {"$gte": window_start}
                }
            },
            {
                "$group": {
                    "_id": "$sentiment",
                    "count": {"$sum": 1}
                }
            }
        ]

        results = await db.posts.aggregate(pipeline).to_list(100)

        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
        for r in results:
            if r["_id"] in sentiment_counts:
                sentiment_counts[r["_id"]] = r["count"]

        total = sum(sentiment_counts.values())
        negative = sentiment_counts["negative"]
        negative_ratio = negative / total if total > 0 else 0

        recent_alert = await db.alerts.find_one({
            "keyword": keyword,
            "trigger_time": {"$gte": datetime.utcnow() - timedelta(minutes=self.cooldown_minutes)},
            "resolved": False
        })

        if recent_alert:
            return None

        if negative >= self.negative_threshold and negative_ratio >= self.negative_ratio_threshold:
            alert = AlertModel(
                keyword=keyword,
                trigger_time=datetime.utcnow(),
                reason=f"10分钟内负面帖子数量达{negative}条，占比{int(negative_ratio*100)}%",
                negative_count=negative,
                total_count=total
            )

            result = await db.alerts.insert_one(alert.model_dump(by_alias=True, exclude={"id"}))
            alert.id = str(result.inserted_id)

            return alert

        return None

    async def resolve_alert(self, alert_id: str):
        db = get_database()
        await db.alerts.update_one(
            {"_id": alert_id},
            {"$set": {"resolved": True, "resolved_at": datetime.utcnow()}}
        )

alert_engine = AlertEngine()
