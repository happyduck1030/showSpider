from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from bson import ObjectId

class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v, handler=None):
        if isinstance(v, ObjectId):
            return str(v)
        if isinstance(v, str) and ObjectId.is_valid(v):
            return v
        raise ValueError("Invalid ObjectId")

class PostModel(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    source: str
    keyword: str
    user: str
    content: str
    timestamp: datetime
    sentiment: Optional[str] = None
    confidence: Optional[float] = None
    meta: dict = Field(default_factory=dict)
    url: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str, datetime: lambda v: v.isoformat()}

class MonitorModel(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    keyword: str
    sources: List[str] = ["douban", "weibo"]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    active: bool = True

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str, datetime: lambda v: v.isoformat()}

class AlertModel(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    keyword: str
    trigger_time: datetime = Field(default_factory=datetime.utcnow)
    reason: str
    negative_count: int
    total_count: int
    resolved: bool = False
    resolved_at: Optional[datetime] = None

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str, datetime: lambda v: v.isoformat()}

class SentimentAnalysisResult(BaseModel):
    sentiment: str
    confidence: float
    reason: Optional[str] = None

class DashboardSummary(BaseModel):
    total: int
    positive: int
    negative: int
    neutral: int
    alert_status: str
    today_new: int

class TrendDataPoint(BaseModel):
    time: str
    positive: int
    negative: int
    neutral: int

class WordCloudItem(BaseModel):
    name: str
    value: int

class AISummaryModel(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    keyword: str
    summary: str
    main_sentiment: str
    audience_mood: str
    key_themes: List[str] = []
    recommendations: str = ""
    positive_count: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str, datetime: lambda v: v.isoformat()}
