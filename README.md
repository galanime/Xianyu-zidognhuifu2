# 闲鱼 AI 智能运营助手

本仓库用于实现一个本地优先的闲鱼 AI 运营助手 MVP，目标形态是 **Electron 桌面端 + FastAPI 本地服务 + SQLite 本地数据存储**。

## 当前已落地
- Vue 3 + Vite 桌面工作台 UI，已拆分为：总览 / 选品雷达 / 文案生成 / 自动客服 4 个操作面板
- FastAPI 本地服务，已提供系统概览、选品、文案、客服控制、对话历史、回复规则等 API
- SQLite 自动初始化与默认状态数据
- 免费版额度控制：选品条数 / 文案生成次数 / 自动客服时长
- mock 自动客服策略引擎：意图识别、敏感词拦截、回复规则库、模拟消息处理
- Electron 主进程基础窗口壳（用于后续桌面打包整合）
- 后端 smoke tests

## 当前仍为 mock / 安全占位
- 真实闲鱼站点抓取尚未接入
- 真实 Android/Appium/uiautomator2 自动化尚未接入
- 真实大模型 API 默认未启用，当前仍走 mock provider
- 真实 Excel 导出 / 在线激活码校验尚未接入

## 目录结构
- Vue 3 + Vite renderer，包含 Electron 主进程入口（当前默认开发方式仍是先运行 Vite renderer，Electron 仅提供主进程壳与后续打包入口）
- `apps/backend`：FastAPI 本地服务、SQLite 初始化、mock 业务逻辑、测试
- `apps/automation`：未来 Android 自动化驱动与工作流占位目录

## 本地开发

### 安装依赖
```bash
npm install
python -m pip install -r apps/backend/requirements.txt
```

### 启动后端
```bash
npm run dev:backend
```

### 启动桌面前端（renderer）
```bash
npm run dev:desktop
```

默认地址：
- Backend: `http://127.0.0.1:8000`
- Frontend: `http://localhost:5173`

## 常用命令

### 构建前端
```bash
npm run build:desktop
```

### 运行后端 smoke tests
```bash
npm run test:backend
```

### 健康检查
```bash
curl http://127.0.0.1:8000/api/system/health
curl http://127.0.0.1:8000/api/system/overview
```

## 关键 API

### 系统
- `GET /api/system/health`
- `GET /api/system/overview`

### 选品雷达
- `POST /api/product/refresh`
- `GET /api/product/list`

### 文案生成
- `POST /api/copy/generate`
- `GET /api/copy/history`

### 自动客服
- `POST /api/chat/switch`
- `GET /api/chat/overview`
- `GET /api/chat/history`
- `POST /api/chat/mock-message`
- `GET /api/chat/reply-rules`
- `POST /api/chat/reply-rules`

## 配置说明
- 后端会按以下顺序读取配置文件，后面的优先级更高：项目根目录 `.env` → `apps/backend/.env` → `apps/backend/.env.local`
- 前端 API 地址通过 `VITE_API_BASE_URL` 配置，示例见 `apps/desktop/.env.example`
- 后端示例配置见 `apps/backend/.env.example`

## 合规/风控边界
当前代码明确按以下边界设计：
- 本地优先，聊天记录与运行状态保存在本地 SQLite
- 不做抓包、协议劫持、私有接口调用
- 自动客服默认只做 mock 流程与规则验证
- 敏感词命中时走人工接管，不自动回复
- 真实平台接入与真实设备自动化需在后续单独实现并审查
