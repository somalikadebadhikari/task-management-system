from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel


class SummaryOut(BaseModel):
    id: str
    text: str
    source: str                      # 'llm' = written by the local model and checked; 'template' = plain facts
    model_name: Optional[str] = None
    generated_at: datetime
    period_start: date
    period_end: date
    days: int
    scope: str
    check_note: Optional[str] = None
    refreshing: bool = False         # an AI version is being written in the background right now
