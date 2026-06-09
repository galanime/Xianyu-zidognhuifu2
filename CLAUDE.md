# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Install dependencies

```bash
npm install
python -m pip install -r apps/backend/requirements.txt
```

### Local development

```bash
# FastAPI backend on http://127.0.0.1:8000
npm run dev:backend

# Vite/Vue desktop renderer on http://localhost:5173
npm run dev:desktop
```

The renderer talks to the backend through `VITE_API_BASE_URL` and defaults to `http://127.0.0.1:8000`.

### Build

```bash
npm run build:desktop
```

### Tests

```bash
npm run test:backend
```

There is no frontend test runner or lint script configured yet.

### Backend smoke checks

```bash
curl http://127.0.0.1:8000/api/system/health
curl http://127.0.0.1:8000/api/system/overview
# Interactive docs
# http://127.0.0.1:8000/docs
```

## Architecture overview

This repository is a local-first MVP for a Xianyu operations assistant. It is a lightweight monorepo with three active areas:

- `apps/desktop`: Vue 3 + Vite renderer plus an Electron main-process shell.
- `apps/backend`: FastAPI local backend backed by SQLite.
- `apps/automation`: placeholder directory for future Android automation drivers/workflows.

The current product shape is deliberately split into three user-facing modules plus a system dashboard:

- Product radar (`选品雷达`)
- Copy generation (`文案生成`)
- Auto customer service (`自动客服`)
- System/status dashboard (`总览`)

## Backend flow

`apps/backend/app/main.py` builds the FastAPI app, configures logging, initializes SQLite on startup, and mounts all routes under `/api`.

The backend uses a simple layered structure:

- `app/api/*.py`: HTTP route layer.
- `app/services/*.py`: business logic and policy logic.
- `app/schemas/*.py`: Pydantic request/response contracts.
- `app/db/database.py`: SQLite bootstrap schema, app-state helpers, default seed data.
- `app/providers/mock_ai.py`: current copy-generation provider.

### Important backend design details

- The backend is **stateful** even in mock mode. It persists app state, quotas, copy history, product history, chat history, and reply rules to SQLite.
- `app_state` is used as the control plane for local runtime state such as:
  - VIP tier
  - product/copy/chat quota usage
  - chat enabled flag
  - chat time range
  - current account/device placeholder
- `reply_rule` stores local auto-reply templates for the mock customer-service flow.
- `product_service.py` implements category cooldown and free-tier quota checks.
- `copy_service.py` enforces daily quota and strips banned marketing terms from generated copy.
- `chat_service.py` is the main policy engine for the MVP auto-CS module:
  - on/off scheduling state
  - daily hour quota
  - intent detection
  - sensitive-term interception
  - rule-based auto replies
  - mock inbound-message simulation

### Implemented backend endpoints

System:
- `GET /api/system/health`
- `GET /api/system/overview`

Product:
- `POST /api/product/refresh`
- `GET /api/product/list`

Copy:
- `POST /api/copy/generate`
- `GET /api/copy/history`

Chat:
- `POST /api/chat/switch`
- `GET /api/chat/overview`
- `GET /api/chat/history`
- `POST /api/chat/mock-message`
- `GET /api/chat/reply-rules`
- `POST /api/chat/reply-rules`

## Configuration

Backend settings live in `apps/backend/app/core/settings.py`.

Important configuration behavior:
- Env files are loaded in this order, with later files taking precedence:
  - repository root `.env`
  - `apps/backend/.env`
  - `apps/backend/.env.local`
- Frontend API configuration is environment-driven through `VITE_API_BASE_URL`.
- Backend CORS is no longer wildcard by default; it is driven by `ALLOWED_ORIGINS`.

Relevant example files:
- `apps/backend/.env.example`
- `apps/desktop/.env.example`

## Desktop flow

The renderer is no longer just a health-check page. `apps/desktop/src/App.vue` is a single-file MVP workbench that contains:

- system overview cards
- quota visibility
- product refresh/list workflow
- copy generation/history workflow
- chat control/overview/history workflow
- reply-rule management
- mock inbound-message testing

There is no router or global state library yet; the UI is implemented as a single operational dashboard component. If you expand the desktop app further, the natural next refactor is:
- typed API client module
- per-feature components
- router-based module pages

## Electron status

`apps/desktop/electron/main.ts` now contains a minimal BrowserWindow shell for dev/prod loading, but packaging is still incomplete:
- Electron is declared in the desktop workspace, but there is still no packager/builder config.
- There is still no preload bridge yet.
- The default daily development path is still `npm run dev:desktop` for the renderer; launching the Electron shell itself is not wired into a root script yet.

Treat Electron as a shell scaffold, not a finished packaging pipeline.

## Automation module

`apps/automation` still contains no real device-control code. The implemented customer-service flow is a **mock automation simulation** in backend policy code, not a real Android driver.

That distinction matters when making changes:
- safe to extend: intent detection, rules, throttling policy, risk interception, local state, test harnesses
- not yet implemented: Appium/uiautomator2/ADB live device control

## Testing status

Backend smoke tests exist in:
- `apps/backend/tests/test_api.py`

They use `fastapi.testclient`, swap `database.DB_PATH` to a temp SQLite file, initialize schema, and cover:
- system endpoints
- product refresh/list
- copy generate/history
- chat switch/overview/history
- mock message handling
- reply rule CRUD

There are still no frontend tests or lint scripts.

## Product/Compliance boundaries reflected in code

The repository intentionally keeps high-risk functionality in mock mode:
- no real Xianyu crawling yet
- no real device automation yet
- no packet interception or private API integration
- no cloud-first chat storage
- sensitive chat terms force manual handling instead of auto reply

When extending the project, preserve these boundaries unless the user explicitly asks for a reviewed implementation path.