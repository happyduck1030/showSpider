import httpx
import asyncio
import re
import json
from app.core.config import settings

class DoubanLogin:
    def __init__(self):
        self.base_url = "https://www.douban.com"
        self.login_url = "https://accounts.douban.com/j/mobile/login/basic"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://accounts.douban.com/"
        }
        self.client: httpx.AsyncClient = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            headers=self.headers,
            timeout=30.0,
            follow_redirects=True
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()

    async def login(self, username: str, password: str) -> dict:
        try:
            data = {
                "username": username,
                "password": password,
                "remember": "true",
                "ck": ""
            }

            print(f"正在尝试登录豆瓣账号: {username}")
            response = await self.client.post(self.login_url, data=data)
            print(f"登录响应状态: {response.status_code}")

            try:
                result = response.json()
            except:
                try:
                    result = json.loads(response.content.decode('gbk'))
                except:
                    result = {"status": "error", "description": "响应解析失败"}

            print(f"登录响应结果: {result}")

            if result.get("status") == "success" or result.get("code") == 0:
                cookies = dict(self.client.cookies)
                print(f"登录成功! Cookie keys: {list(cookies.keys())}")
                return {
                    "success": True,
                    "cookies": cookies,
                    "douban_ck": cookies.get("ck", ""),
                    "douban_bid": cookies.get("bid", "")
                }
            else:
                return {
                    "success": False,
                    "error": result.get("description", "登录失败")
                }

        except Exception as e:
            print(f"豆瓣登录失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e)
            }

async def login_douban(username: str, password: str) -> dict:
    async with DoubanLogin() as login:
        return await login.login(username, password)