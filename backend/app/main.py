import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import scheduler
from app.routers import alerts, auth, dashboard, tasks, updates, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start_scheduler()      # background escalation checks start with the server
    yield
    scheduler.stop_scheduler()


app = FastAPI(
    lifespan=lifespan,
    title="AI-Based Task Tracking and Accountability System",
    # keeps your token in the browser so a page refresh does not log you out of /docs
    swagger_ui_parameters={"persistAuthorization": True},
)

# Which websites may call this API from a browser. For the deployed site, set CORS_ORIGINS in the environment
# to the site's address, e.g. CORS_ORIGINS=https://your-site.netlify.app  (several can be comma-separated).
ALLOWED_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "Content-Disposition"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(tasks.router)
app.include_router(updates.router)
app.include_router(alerts.router)
app.include_router(users.router)


@app.get("/")
def health_check():
    return {"status": "ok"}
