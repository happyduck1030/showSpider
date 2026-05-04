import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    ALI_API_KEY: str = os.getenv("ALI_API_KEY", "")

    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    MONGODB_DB: str = os.getenv("MONGODB_DB", "sentiment_monitor")

    WEIBO_SUB: str = os.getenv("WEIBO_SUB", "_2A25E9r2BDeRhGeBP6FUU9C_FyzWIHXVnjb9JrDV8PUNbmtAYLVSlkW9NRXchiiEcbbjDyOSXtU3XbAPyN8-Zt5Gw")
    WEIBO_SUBP: str = os.getenv("WEIBO_SUBP", "0033WrSXqPxfM725Ws9jqgMF55529P9D9WWWaKn6rd6VHgIbNUHolG0H5NHD95QceKeNSKBp1K54Ws4Dqcjri--Ri-isiKnRi--fiKnfiKyFi--fiKy2iK.Ni--Ni-8hiK.41K2c")
    DOUBAN_DBLC2: str = os.getenv("DOUBAN_DBLC2", "")

    SERVERCHAN_SKEY: str = os.getenv("SERVERCHAN_SKEY", "")
    PUSHPLUS_TOKEN: str = os.getenv("PUSHPLUS_TOKEN", "")

    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.qq.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")

    SPIDER_INTERVAL_MINUTES: int = int(os.getenv("SPIDER_INTERVAL_MINUTES", "5"))
    NEGATIVE_THRESHOLD: int = int(os.getenv("NEGATIVE_THRESHOLD", "10"))
    NEGATIVE_RATIO_THRESHOLD: float = float(os.getenv("NEGATIVE_RATIO_THRESHOLD", "0.6"))
    ALERT_COOLDOWN_MINUTES: int = int(os.getenv("ALERT_COOLDOWN_MINUTES", "30"))

    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

settings = Settings()
