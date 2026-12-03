# AI-Based Task Tracking and Accountability System for Academic Institutions

Tasks in a college pass from the Director to the Principal, then HoDs, then staff, and are usually tracked by email and memory. This system tracks every task, escalates overdue ones up the chain automatically, and gives managers AI summaries and early warnings.

**Live demo:** https://acadtracktaskmanager.netlify.app (the free server sleeps, so the first load can take a minute)

## Features

- Role-based access along the hierarchy, task assignment, status history
- Automatic reminders and escalation (checked every 60 seconds)
- Performance metrics per person and department
- AI summaries: code computes the numbers, a local Llama 3.2 model only rewrites them, and a checker rejects wrong output
- Late-task risk prediction (logistic regression) and unusual-change detection (z-test)
- Type a sentence to fill the new-task form

## Tech stack

React, Vite, Tailwind (Netlify) / FastAPI, SQLAlchemy (Render) / PostgreSQL (Neon) / JWT, bcrypt / APScheduler / pandas, scikit-learn / Ollama

## Run locally

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Edit `.env` first (database URL and secret key). Never commit it. In a second window:

```powershell
cd frontend
npm install
npm run dev
```

Synthetic data: `.\venv\Scripts\python.exe generate_data.py --reset` (from `backend`). Log in as `hod.cs@synthetic-college.com` with password `synthetic123`. Tests: `.\venv\Scripts\python.exe test_module4.py`.

## Results (synthetic data)

Real task records are private, so all results use synthetic data and do not claim accuracy on a real college.

- Risk model on unseen later tasks: accuracy 0.714 (always-on-time baseline 0.700), ROC-AUC 0.68. Late rate by label: Low about 20%, Medium about 32%, High about 54%.
- Anomaly detection found all 3 planted decliners with no false drops.

## Limitations

Synthetic data only, no real-user trial, English-only rule-based sentence parser, and the language model runs locally, so the hosted site shows plain-fact summaries.
