from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from app.services.scraper_service import scraper_service

router = APIRouter(prefix="/api/scraper", tags=["scraper"])

class ScrapeRequest(BaseModel):
    keyword: str
    sources: Optional[List[str]] = None

class ScrapeResponse(BaseModel):
    keyword: str
    scraped_count: int
    analyzed_count: int
    success: bool
    error: Optional[str] = None

@router.post("/scrape", response_model=ScrapeResponse)
async def scrape_keyword(request: ScrapeRequest):
    result = await scraper_service.scrape_and_analyze(
        keyword=request.keyword,
        sources=request.sources
    )
    return ScrapeResponse(**result)

@router.post("/scrape/douban")
async def scrape_douban(keyword: str):
    result = await scraper_service.scrape_douban_only(keyword)
    return ScrapeResponse(**result)

@router.post("/scrape/weibo")
async def scrape_weibo(keyword: str):
    result = await scraper_service.scrape_weibo_only(keyword)
    return ScrapeResponse(**result)

@router.get("/status")
async def get_scraper_status():
    return {
        "status": "ready",
        "supported_sources": ["douban", "weibo"],
        "ai_model": "qwen-turbo"
    }