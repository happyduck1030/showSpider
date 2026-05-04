from fastapi import APIRouter, HTTPException, Query
from typing import List
from datetime import datetime
from bson import ObjectId
from app.core.database import get_database
from app.models.schemas import AlertModel
from app.services.alert_engine import alert_engine
from app.services.notification_service import notification_service

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

@router.get("/status")
async def get_alert_status(keyword: str):
    db = get_database()

    latest_alert = await db.alerts.find_one(
        {"keyword": keyword, "resolved": False},
        sort=[("trigger_time", -1)]
    )

    if latest_alert:
        return {
            "status": "active",
            "alert": AlertModel(**latest_alert, id=str(latest_alert["_id"]))
        }

    return {"status": "normal", "alert": None}

@router.post("/test")
async def test_alert(keyword: str = "测试关键词"):
    alert = AlertModel(
        keyword=keyword,
        trigger_time=datetime.utcnow(),
        reason="测试预警 - 这是一条测试预警消息",
        negative_count=15,
        total_count=20
    )

    success = await notification_service.send_alert(
        keyword=keyword,
        reason=alert.reason,
        negative_count=alert.negative_count,
        total_count=alert.total_count
    )

    return {"success": success, "message": "测试预警已发送" if success else "发送失败"}

@router.get("/history", response_model=List[AlertModel])
async def get_alert_history(
    keyword: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100)
):
    db = get_database()

    skip = (page - 1) * size
    alerts = await db.alerts.find({"keyword": keyword}).sort("trigger_time", -1).skip(skip).limit(size).to_list(size)

    for a in alerts:
        a["_id"] = str(a["_id"])

    return [AlertModel(**a, id=str(a["_id"])) for a in alerts]

@router.post("/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    try:
        await alert_engine.resolve_alert(alert_id)
        return {"message": "预警已解除"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
