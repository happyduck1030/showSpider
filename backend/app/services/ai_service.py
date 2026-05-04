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

        prompt = f"""你是一位专业的影视评论情感分析师。你的任务是对观众的中文影评进行情感分析，并给出专业的分析意见。

请仔细阅读下面的影评内容，从观众的角度分析其情感倾向：

影评内容：{text}

请返回JSON格式的分析结果：
{{"sentiment": "positive/negative/neutral", "confidence": 0.0~1.0, "reason": "一句话情感分析理由"}}"""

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

        prompt = f"""你是专业的影视行业评论分析师。现在需要对一部电影的观众评论进行全面分析和总结。

电影名称：{keyword}

评论统计：
- 正面评论：{positive_count}条
- 负面评论：{negative_count}条
- 中性评论：{neutral_count}条

观众评论示例：
正面评论示例：
{chr(10).join([f"- {c}" for c in sample_positive[:3]]) if sample_positive else "无"}

负面评论示例：
{chr(10).join([f"- {c}" for c in sample_negative[:3]]) if sample_negative else "无"}

中性评论示例：
{chr(10).join([f"- {c}" for c in sample_neutral[:3]]) if sample_neutral else "无"}

请根据以上数据，从以下维度进行专业分析：

1. 总结（summary）：用一段话概括观众对该影片的整体评价，包括剧情、演技、视觉效果等方面的看法（100字以内）

2. 主流情感（main_sentiment）：positive/negative/neutral

3. 观众情绪（audience_mood）：用一个形容词描述观众整体情绪，如"热烈讨论中"、"口碑两极分化"、"普遍满意"等

4. 关键主题（key_themes）：提取3-5个观众讨论最多的关键词或主题，如"剧情紧凑"、"演技炸裂"、"特效震撼"等

5. 建议（recommendations）：针对片方或观众的建议（50字以内）

请返回JSON格式：
{{"summary": "...", "main_sentiment": "...", "audience_mood": "...", "key_themes": [...], "recommendations": "..."}}"""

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