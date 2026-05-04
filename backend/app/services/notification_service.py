import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

class NotificationService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD

    async def send_email(self, to_email: str, subject: str, content: str):
        if not self.smtp_user or not self.smtp_password:
            print("邮件配置不完整，跳过发送")
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = to_email
            msg['Subject'] = subject

            msg.attach(MIMEText(content, 'html', 'utf-8'))

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            return True
        except Exception as e:
            print(f"邮件发送失败: {e}")
            return False

    async def send_serverchan(self, title: str, content: str):
        if not settings.SERVERCHAN_SKEY:
            print("Server酱配置不完整，跳过发送")
            return False

        try:
            async with httpx.AsyncClient() as client:
                await client.get(
                    f"https://sctapi.ftqq.com/{settings.SERVERCHAN_SKEY}.send",
                    params={
                        "title": title,
                        "content": content
                    }
                )
            return True
        except Exception as e:
            print(f"Server酱发送失败: {e}")
            return False

    async def send_pushplus(self, title: str, content: str):
        if not settings.PUSHPLUS_TOKEN:
            print("PushPlus配置不完整，跳过发送")
            return False

        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    "http://www.pushplus.plus/send",
                    data={
                        "token": settings.PUSHPLUS_TOKEN,
                        "title": title,
                        "content": content
                    }
                )
            return True
        except Exception as e:
            print(f"PushPlus发送失败: {e}")
            return False

    async def send_alert(self, keyword: str, reason: str, negative_count: int, total_count: int):
        title = f"🚨 舆情预警：{keyword}"
        content = f"""
        <h2>舆情预警通知</h2>
        <p><strong>关键词：</strong>{keyword}</p>
        <p><strong>触发时间：</strong>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><strong>预警原因：</strong>{reason}</p>
        <p><strong>负面数量：</strong>{negative_count}/{total_count}</p>
        """

        tasks = []
        if self.smtp_user:
            tasks.append(self.send_email(self.smtp_user, title, content))
        if settings.SERVERCHAN_SKEY:
            tasks.append(self.send_serverchan(title, content.replace("<br>", "\n").replace("<h2>", "").replace("</h2>", "").replace("<strong>", "*").replace("</strong>", "*").replace("<p>", "").replace("</p>", "\n")))
        if settings.PUSHPLUS_TOKEN:
            tasks.append(self.send_pushplus(title, content))

        return all(tasks) if tasks else False

import httpx
from datetime import datetime
notification_service = NotificationService()
