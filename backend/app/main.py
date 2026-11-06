from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import scheduler
from app.routers import alerts, auth, dashboard, tasks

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

# Allow the React dev server to call this API during development.
# Tighten this list before any real deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(tasks.router)
app.include_router(alerts.router)


@app.get("/")
def health_check():
    return {"status": "ok"}
