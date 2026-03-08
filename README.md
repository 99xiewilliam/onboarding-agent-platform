# Onboarding Agent Platform

Enterprise onboarding platform with `Next.js + FastAPI + RAG`.

## Project structure

- `web`: Next.js bilingual frontend (admin + learner)
- `api`: FastAPI backend (auth, docs, rag chat, plans, reports)
- `docs`: architecture and API design notes
- `scripts`: local startup scripts

## Quick start

### 1) Backend

```bash
cd /Users/xiaohaoxie/Desktop/onboarding-agent-platform/api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### 2) Frontend

```bash
cd /Users/xiaohaoxie/Desktop/onboarding-agent-platform/web
npm install
npm run dev
```

Open `http://localhost:3000/zh/login`.

Default accounts:
- `admin` / `admin123`
- `learner` / `learner123`
