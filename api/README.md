# Onboarding Agent API

## Run

```bash
cd /Users/xiaohaoxie/Desktop/onboarding-agent-platform/api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Default users
- admin: `admin` / `admin123`
- learner: `learner` / `learner123`
