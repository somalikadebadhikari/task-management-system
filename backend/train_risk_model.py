"""Train the late-task risk model and print an honest evaluation. Run from the backend folder:
    python train_risk_model.py   (with the venv active, or use the venv python)"""
import json, os, sys
os.environ.setdefault("SCHEDULER_ENABLED", "false")
sys.path.insert(0, ".")
from app.database import SessionLocal
from app.services import ml_service

rep = ml_service.train(SessionLocal())
print(json.dumps(rep, indent=2))
