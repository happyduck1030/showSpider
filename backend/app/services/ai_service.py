import httpx
import json
import asyncio
from app.core.config import settings
from app.models.schemas import SentimentAnalysisResult

class AIService:
    def __init__(self):
        self.api_key = settings.ALI_API_KEY
        self.api_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    async def analyze_sentiment(self, text: str) -> SentimentAnalysisResult:
        if not text or len(text.strip()) < 2:
            return SentimentAnalysisResult(
                sentiment="neutral",
                confidence=0.5,
                reason="文本过短无法分析"
            )

        prompt = f"""分析以下影评的情感倾向（仅返回JSON）：

影评：{text}

{{"sentiment": "positive/negative/neutral", "confidence": 0.0~1.0, "reason": "简短理由"}}"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "qwen3.6-plus",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()

                content = result["choices"][0]["message"]["content"]
                content = content.strip().replace("```json", "").replace("```", "").strip()
                parsed = json.loads(content)

                sentiment_raw = parsed.get("sentiment", "neutral")
                sentiment = sentiment_raw.strip().lower()
                if sentiment not in ("positive", "negative", "neutral"):
                    sentiment = "neutral"

                return SentimentAnalysisResult(
                    sentiment=sentiment,
                    confidence=float(parsed.get("confidence", 0.5)),
                    reason=parsed.get("reason", "")
                )
        except Exception as e:
            print(f"AI分析失败: {e}")
            return SentimentAnalysisResult(
                sentiment="neutral",
                confidence=0.5,
                reason=f"分析失败: {str(e)}"
            )

    async def summarize_reviews(self, keyword: str, positive_count: int, negative_count: int, neutral_count: int, sample_positive: list, sample_negative: list, sample_neutral: list) -> dict:
        if not sample_positive and not sample_negative and not sample_neutral:
            return {
                "summary": "暂无足够的评论数据进行分析",
                "main_sentiment": "unknown",
                "audience_mood": "暂无数据",
                "key_themes": [],
                "recommendations": "请先收集足够的观众评论数据"
            }

        prompt = f"""分析电影《{keyword}》的观众评论。

统计：正面{positive_count}条 负面{negative_count}条 中性{neutral_count}条

{chr(10).join([f"正面：{c[:50]}..." for c in sample_positive[:2]]) if sample_positive else "无正面评论"}
{chr(10).join([f"负面：{c[:50]}..." for c in sample_negative[:2]]) if sample_negative else "无负面评论"}
{chr(10).join([f"中性：{c[:50]}..." for c in sample_neutral[:2]]) if sample_neutral else "无中性评论"}

返回JSON（100字内总结，3-5个关键词）：
{{"summary": "...", "main_sentiment": "positive/negative/neutral", "audience_mood": "...", "key_themes": [...], "recommendations": "..."}}"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "qwen3.6-plus",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()

                content = result["choices"][0]["message"]["content"]
                content = content.strip().replace("```json", "").replace("```", "").strip()
                parsed = json.loads(content)

                return {
                    "summary": parsed.get("summary", "分析失败"),
                    "main_sentiment": parsed.get("main_sentiment", "unknown"),
                    "audience_mood": parsed.get("audience_mood", "暂无数据"),
                    "key_themes": parsed.get("key_themes", []),
                    "recommendations": parsed.get("recommendations", "")
                }
        except Exception as e:
            print(f"AI总结失败: {e}")
            return {
                "summary": f"分析失败: {str(e)}",
                "main_sentiment": "unknown",
                "audience_mood": "分析异常",
                "key_themes": [],
                "recommendations": "请稍后重试"
            }

ai_service = AIService()