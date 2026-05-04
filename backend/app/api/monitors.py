from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import List
from datetime import datetime
from bson import ObjectId
from app.core.database import get_database
from app.models.schemas import MonitorModel
from app.services.continuous_scraper import continuous_scraper
import asyncio
import json

router = APIRouter(prefix="/api/monitors", tags=["monitors"])

@router.get("", response_model=List[MonitorModel])
async def get_monitors():
    db = get_database()
    monitors = await db.monitors.find().to_list(100)
    for m in monitors:
        m["_id"] = str(m["_id"])
    return monitors

@router.post("", response_model=MonitorModel)
async def create_monitor(keyword: str, sources: List[str] = ["douban", "weibo"]):
    db = get_database()

    existing = await db.monitors.find_one({"keyword": keyword})
    if existing:
        raise HTTPException(status_code=400, detail="该关键词已存在")

    monitor = MonitorModel(keyword=keyword, sources=sources)
    result = await db.monitors.insert_one(monitor.model_dump(by_alias=True, exclude={"id"}))
    monitor.id = str(result.inserted_id)
    return monitor

@router.delete("/{monitor_id}")
async def delete_monitor(monitor_id: str):
    db = get_database()
    try:
        oid = ObjectId(monitor_id)
    except:
        raise HTTPException(status_code=400, detail="无效的ID格式")

    result = await db.monitors.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="监控任务不存在")
    return {"message": "删除成功"}

@router.post("/{monitor_id}/scrape")
async def scrape_monitor(monitor_id: str):
    db = get_database()
    try:
        oid = ObjectId(monitor_id)
    except:
        raise HTTPException(status_code=400, detail="无效的ID格式")

    monitor = await db.monitors.find_one({"_id": oid})
    if not monitor:
        raise HTTPException(status_code=404, detail="监控任务不存在")

    result = await continuous_scraper.scrape_and_analyze_keyword(
        keyword=monitor["keyword"],
        sources=monitor.get("sources", ["douban", "weibo"])
    )
    return result

@router.post("/{monitor_id}/scrape/stream")
async def scrape_monitor_stream(monitor_id: str):
    db = get_database()
    try:
        oid = ObjectId(monitor_id)
    except:
        raise HTTPException(status_code=400, detail="无效的ID格式")

    monitor = await db.monitors.find_one({"_id": oid})
    if not monitor:
        raise HTTPException(status_code=404, detail="监控任务不存在")

    async def event_generator():
        async for post in continuous_scraper.scrape_and_analyze_keyword_stream(
            keyword=monitor["keyword"],
            sources=monitor.get("sources", ["douban", "weibo"])
        ):
            yield f"data: {json.dumps(post, default=str)}\n\n"
            await asyncio.sleep(0.1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@router.post("/scrape-all")
async def scrape_all_monitors():
    await continuous_scraper.run_once()
    return {"message": "已开始爬取所有监控任务"}

@router.get("/scraper-status")
async def get_scraper_status():
    return {
        "is_running": continuous_scraper.is_running,
        "message": "爬虫服务运行中" if continuous_scraper.is_running else "爬虫服务已停止"
    }

@router.post("/start-continuous")
async def start_continuous_scraper(interval_minutes: int = 30):
    if continuous_scraper.is_running:
        return {"message": "爬虫服务已在运行中"}

    continuous_scraper._task = asyncio.create_task(
        continuous_scraper.start_continuous(interval_minutes)
    )
    return {"message": f"爬虫服务已启动，每 {interval_minutes} 分钟执行一次"}

@router.post("/stop-continuous")
async def stop_continuous_scraper():
    continuous_scraper.stop()
    return {"message": "爬虫服务已停止"}