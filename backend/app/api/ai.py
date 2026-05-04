from fastapi import APIRouter
from app.models.schemas import SentimentAnalysisResult
from app.services.ai_service import ai_service

router = APIRouter(prefix="/api/ai", tags=["ai"])

@router.post("/analyze", response_model=SentimentAnalysisResult)
async def analyze_text(text: str):
    result = await ai_service.analyze_sentiment(text)
    return result

@router.post("/batch-analyze")
async def batch_analyze(texts: list[str]):
    results = await ai_service.batch_analyze(texts)
    return {"results": [r.model_dump() for r in results]}
