from fastapi import APIRouter
from datetime import datetime, timedelta
import random
from typing import List, Dict

router = APIRouter(prefix="/api/mock", tags=["mock"])

# 内存存储模拟数据
mock_data_store = []

@router.post("/generate")
async def generate_mock_data():
    global mock_data_store
    
    keywords = ["流浪地球3", "哪吒2", "射雕英雄传"]
    
    sentiments = ["positive", "negative", "neutral"]
    sources = ["douban", "weibo"]
    users = ["用户A", "用户B", "用户C", "电影爱好者", "书虫", "影评人"]
    
    positive_comments = [
        "太棒了！画面精美，剧情紧凑，强烈推荐！",
        "非常好看，值得一看",
        "特效很棒，演员演技在线",
        "超出预期，五星好评",
        "感人至深，泪目了",
        "国产电影的骄傲！",
        "一定要去电影院看",
        "剧情反转很精彩",
        "配乐也很好听",
        "看完还想再看一遍"
    ]
    
    negative_comments = [
        "太失望了，不如预期",
        "剧情拖沓，浪费时间",
        "特效一般，不值票价",
        "演技尴尬，看不下去",
        "完全看不懂想表达什么",
        "浪费了两个小时",
        "不推荐，别踩坑",
        "和预告片差太多",
        "结尾太烂了",
        "还不如在家看电视剧"
    ]
    
    neutral_comments = [
        "中规中矩，无功无过",
        "可以一看",
        "还行吧",
        "画面不错，剧情一般",
        "有优点也有缺点",
        "适合打发时间",
        "见仁见智",
        "看个人喜好",
        "期望值不要太高",
        "整体来说还可以"
    ]

    new_posts = []
    for keyword in keywords:
        for _ in range(50):
            sentiment = random.choice(sentiments)
            source = random.choice(sources)
            
            if sentiment == "positive":
                content = random.choice(positive_comments)
            elif sentiment == "negative":
                content = random.choice(negative_comments)
            else:
                content = random.choice(neutral_comments)
            
            post = {
                "_id": f"mock_{keyword}_{len(mock_data_store) + len(new_posts) + 1}",
                "source": source,
                "keyword": keyword,
                "user": random.choice(users),
                "content": content,
                "timestamp": (datetime.utcnow() - timedelta(hours=random.randint(0, 24))).isoformat() + "Z",
                "sentiment": sentiment,
                "confidence": round(random.uniform(0.7, 0.99), 2),
                "meta": {
                    "likes": random.randint(0, 100),
                    "reposts": random.randint(0, 50),
                    "comments": random.randint(0, 30),
                    "platform": source
                },
                "url": f"https://example.com/{keyword}/{random.randint(1, 1000)}"
            }
            
            new_posts.append(post)

    mock_data_store.extend(new_posts)
    
    return {"message": f"已生成 {len(new_posts)} 条模拟数据"}

@router.delete("/clear")
async def clear_mock_data():
    global mock_data_store
    count = len(mock_data_store)
    mock_data_store = []
    return {"message": f"已删除 {count} 条数据"}

@router.get("/posts")
async def get_mock_posts(keyword: str = None, sentiment: str = None, page: int = 1, size: int = 20):
    global mock_data_store
    
    filtered = mock_data_store
    
    if keyword:
        filtered = [p for p in filtered if p["keyword"] == keyword]
    
    if sentiment:
        filtered = [p for p in filtered if p["sentiment"] == sentiment]
    
    start = (page - 1) * size
    end = start + size
    
    return {
        "data": filtered[start:end],
        "total": len(filtered),
        "page": page,
        "size": size
    }

@router.get("/summary")
async def get_mock_summary(keyword: str = None):
    global mock_data_store
    
    filtered = mock_data_store
    if keyword:
        filtered = [p for p in filtered if p["keyword"] == keyword]
    
    positive = sum(1 for p in filtered if p["sentiment"] == "positive")
    negative = sum(1 for p in filtered if p["sentiment"] == "negative")
    neutral = sum(1 for p in filtered if p["sentiment"] == "neutral")
    total = len(filtered)
    
    return {
        "total": total,
        "positive": positive,
        "negative": negative,
        "neutral": neutral,
        "today_new": random.randint(0, total),
        "alert_status": "normal"
    }

@router.get("/trend")
async def get_mock_trend(keyword: str = None, hours: int = 24):
    global mock_data_store
    
    filtered = mock_data_store
    if keyword:
        filtered = [p for p in filtered if p["keyword"] == keyword]
    
    trend = []
    now = datetime.utcnow()
    
    for i in range(hours):
        hour_start = now - timedelta(hours=i)
        hour_end = hour_start + timedelta(hours=1)
        
        hour_filtered = [
            p for p in filtered 
            if datetime.fromisoformat(p["timestamp"].rstrip("Z")) >= hour_start
            and datetime.fromisoformat(p["timestamp"].rstrip("Z")) < hour_end
        ]
        
        positive = sum(1 for p in hour_filtered if p["sentiment"] == "positive")
        negative = sum(1 for p in hour_filtered if p["sentiment"] == "negative")
        neutral = sum(1 for p in hour_filtered if p["sentiment"] == "neutral")
        
        trend.append({
            "time": hour_start.isoformat() + "Z",
            "positive": positive if positive > 0 else random.randint(0, 5),
            "negative": negative if negative > 0 else random.randint(0, 3),
            "neutral": neutral if neutral > 0 else random.randint(0, 4)
        })
    
    return trend[::-1]

@router.get("/wordcloud")
async def get_mock_wordcloud(keyword: str = None, limit: int = 100):
    words = [
        {"name": "电影", "value": 200}, {"name": "好看", "value": 180},
        {"name": "精彩", "value": 150}, {"name": "剧情", "value": 140},
        {"name": "特效", "value": 130}, {"name": "演员", "value": 120},
        {"name": "推荐", "value": 110}, {"name": "感动", "value": 100},
        {"name": "失望", "value": 90}, {"name": "期待", "value": 85},
        {"name": "画面", "value": 80}, {"name": "配乐", "value": 75},
        {"name": "演技", "value": 70}, {"name": "故事", "value": 65},
        {"name": "情怀", "value": 60}, {"name": "经典", "value": 55},
        {"name": "震撼", "value": 50}, {"name": "遗憾", "value": 45},
        {"name": "无聊", "value": 40}, {"name": "值得", "value": 35},
        {"name": "一般", "value": 30}, {"name": "浪费", "value": 25}
    ]
    
    return words[:limit]
