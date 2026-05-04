# 舆情监控系统 - 本地运行版

基于 FastAPI + Vue3 的舆情监控与情感分析系统，无需Docker，本地运行。

## 功能特性

- 多源数据采集（豆瓣、微博）
- 阿里百炼 Qwen-3.6 情感分析（仅需API Key）
- 实时预警通知（邮件/微信，可选）
- Motherduck 风格可视化大屏

## 本地运行要求

1. **Python 3.10+**
2. **Node.js 18+**
3. **MongoDB**（本地安装或使用云数据库）
4. **阿里百炼 API Key**（免费额度）

## 快速启动

### 1. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 安装前端依赖

```bash
cd frontend
npm install
```

### 3. 配置环境变量

编辑 `backend/.env` 文件，填入你的配置：

```env
ALI_API_KEY=你的阿里百炼API Key
MONGODB_URL=mongodb://localhost:27017
```

获取阿里百炼 API Key: <https://bailian.console.aliyun.com/>

### 4. 启动 MongoDB

确保本地 MongoDB 运行中，或修改 `.env` 中的 `MONGODB_URL` 指向你的MongoDB地址。

### 5. 启动后端服务

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 6. 启动前端服务

```bash
cd frontend
npm run dev
```

### 7. 启动爬虫（可选）

```bash
cd spiders
python -m tasks.scheduler
```

## 访问地址

- 前端大屏: <http://localhost:3000>
- API文档: <http://localhost:8000/docs>

## 项目结构

```
├── backend/          # FastAPI 后端
│   ├── app/
│   │   ├── api/      # API路由
│   │   ├── core/     # 配置
│   │   ├── models/   # 数据模型
│   │   └── services/  # 业务逻辑
│   └── main.py
├── frontend/          # Vue3 前端
│   ├── src/
│   │   ├── components/  # 可视化组件
│   │   ├── views/      # 页面
│   │   └── stores/     # 状态管理
│   └── package.json
└── spiders/          # 爬虫模块
    ├── spiders/       # 爬虫实现
    └── tasks/         # 调度任务
```

## 技术栈

- **后端**: FastAPI, MongoDB, aiohttp
- **前端**: Vue3, TailwindCSS, ECharts
- **AI**: 阿里百炼 Qwen-3.6
- **爬虫**: aiohttp, BeautifulSoup4

