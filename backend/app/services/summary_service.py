"""AI summaries (Module 4, step 2).

DESIGN: the language model never touches the numbers.
  1. CODE computes every fact, including the direction of every trend ("down 7 points from 75%").
  2. The facts are written as plain sentences. Those sentences ARE the fallback summary.
  3. The LLM (Ollama, local) is only asked to rewrite those sentences as one short paragraph.
  4. A CHECKER compares the paragraph with the facts: any number, person name or trend direction that
     does not match, or any invented cause or praise, rejects it and the fact sentences are used instead.
So a summary is either correct-by-construction or checked, never a free-running guess.
"""
import os
import re
from datetime import datetime, timedelta
from typing import Callable, List, Optional, Tuple

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import AiSummary, User
from app.models.task import utcnow
from app.services import metrics_service as ms

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
CACHE_HOURS = float(os.getenv("SUMMARY_CACHE_HOURS", "6"))
MAX_NAMES = 3


# ---- 1. facts ----------------------------------------------------------------------------------
def pct(x: float) -> int:
    return int(round(x * 100))


def _names(rows: List[dict], n: int = MAX_NAMES) -> str:
    return ", ".join(r["name"] for r in rows[:n])


def scope_for(user: User) -> str:
    return {"STAFF": "PERSONAL", "HOD": "DEPARTMENT"}.get(user.role, "INSTITUTION")


def build_facts(db: Session, user: User, user_ids: List, days: int = 30, as_of: Optional[datetime] = None) -> dict:
    """Everything the summary may say, as sentences written by code."""
    as_of = as_of or ms.as_of_now()
    scope = scope_for(user)
    lines: List[str] = []
    names_allowed: List[str] = []

    if scope == "PERSONAL":
        head = ms.scope_metrics(db, [user.id], days, as_of)
    else:
        head = ms.scope_metrics(db, user_ids, days, as_of)
    cur, prev, tr, per = head["current"], head["previous"], head["trend"], head["period"]

    if cur["due_tasks"] == 0:
        lines.append(f"No tasks fell due in the last {days} days ({per['start']} to {per['end']}).")
    else:
        who = "You" if scope == "PERSONAL" else "The team"
        s = (f"In the last {days} days ({per['start']} to {per['end']}), {cur['due_tasks']} tasks fell due"
             f" and {pct(cur['on_time_rate'])}% were finished on time")
        if tr["direction"] == "up":
            s += f", up {abs(tr['change_points'])} points from {pct(prev['on_time_rate'])}% in the previous {days} days."
        elif tr["direction"] == "down":
            s += f", down {abs(tr['change_points'])} points from {pct(prev['on_time_rate'])}% in the previous {days} days."
        elif tr["direction"] == "flat":
            s += f", about the same as the {pct(prev['on_time_rate'])}% in the previous {days} days."
        else:
            s += "."
        lines.append(s)
        late = cur["late_tasks"]
        if late:
            lines.append(f"{late} tasks were late, with an average delay of {round(cur['avg_delay_hours'])} hours.")
        if scope != "PERSONAL":
            lines.append(f"{cur['escalated_tasks']} of the tasks that fell due were escalated.")

    if scope == "PERSONAL":
        open_rows = db.execute(text(
            "SELECT COUNT(*) FILTER (WHERE completed_at IS NULL) AS open_n, "
            "COUNT(*) FILTER (WHERE completed_at IS NULL AND deadline < :now) AS overdue_n, "
            "COUNT(*) FILTER (WHERE completed_at IS NULL AND deadline >= :now AND deadline < :soon) AS soon_n "
            "FROM tasks WHERE assignee_id = :u"),
            {"u": user.id, "now": as_of, "soon": as_of + timedelta(days=7)}).one()
        lines.append(f"You have {open_rows.open_n} open tasks, {open_rows.overdue_n} overdue and "
                     f"{open_rows.soon_n} due within the next 7 days.")
    else:
        if scope == "INSTITUTION":
            deps = [d for d in ms.departments_table(db, user_ids, days, as_of)
                    if d["department_id"] != "none"      # institution-level tasks are not a department to rank
                    and d["current"]["on_time_rate"] is not None and d["current"]["due_tasks"] >= ms.MIN_TASKS_FOR_FLAG]
            if len(deps) >= 2:
                best = max(deps, key=lambda d: d["current"]["on_time_rate"])
                worst = min(deps, key=lambda d: d["current"]["on_time_rate"])
                lines.append(f"Highest on-time rate: {best['department']} ({pct(best['current']['on_time_rate'])}%). "
                             f"Lowest: {worst['department']} ({pct(worst['current']['on_time_rate'])}%).")
                names_allowed += [best["department"], worst["department"]]
        people = [p for p in ms.people_table(db, user_ids, days, as_of) if p["role"] != "DIRECTOR"]
        declining = sorted([p for p in people if "DECLINING" in p["flags"]],
                           key=lambda p: p["trend"]["change_points"] if p["trend"]["change_points"] is not None else 0)
        if declining:
            parts = [f"{p['name']} ({pct(p['previous']['on_time_rate'])}% to {pct(p['current']['on_time_rate'])}%)"
                     for p in declining[:MAX_NAMES]]
            extra = f" and {len(declining) - MAX_NAMES} others" if len(declining) > MAX_NAMES else ""
            lines.append("On-time rate has dropped by at least 20 points for: " + ", ".join(parts) + extra + ".")
            names_allowed += [p["name"] for p in declining[:MAX_NAMES]]
        over = sorted([p for p in people if "OVERLOADED" in p["flags"]], key=lambda p: -p["current"]["workload"])
        if over:
            parts = [f"{p['name']} ({p['current']['workload']})" for p in over[:MAX_NAMES]]
            lines.append(f"{len(over)} people have {ms.OVERLOAD_OPEN_TASKS} or more open tasks: " + ", ".join(parts) + ".")
            names_allowed += [p["name"] for p in over[:MAX_NAMES]]
        hp = [p for p in people if "HIGH_PERFORMER" in p["flags"]]
        if hp:
            lines.append(f"{len(hp)} people finished at least {pct(ms.HIGH_PERFORMER_ON_TIME)}% of their tasks on time "
                         f"with few escalations.")

    all_names = [r[0] for r in db.execute(text("SELECT name FROM users")).all()]
    return {"scope": scope, "days": days, "period": per, "lines": lines, "names_allowed": names_allowed,
            "all_names": all_names, "direction": tr["direction"], "headline": {
                "due_tasks": cur["due_tasks"], "on_time_pct": pct(cur["on_time_rate"]) if cur["on_time_rate"] is not None else None,
                "prev_on_time_pct": pct(prev["on_time_rate"]) if prev["on_time_rate"] is not None else None,
                "score": cur["score"], "prev_score": prev["score"], "workload": cur["workload"]}}


def template_summary(facts: dict) -> str:
    """The fallback: the facts, in order, as plain sentences."""
    return " ".join(facts["lines"])


# ---- 2. the model ------------------------------------------------------------------------------
def build_prompt(facts: dict) -> str:
    bullet = "\n".join(f"- {l}" for l in facts["lines"])
    audience = "the person themselves" if facts["scope"] == "PERSONAL" else "a manager"
    return (
        f"You write short status notes for {audience} at a college.\n"
        "Rewrite the FACTS below as ONE paragraph of at most 4 sentences.\n"
        "Rules:\n"
        "- Use only the facts. Copy every number and every name exactly as written.\n"
        "- Keep each trend direction exactly as stated (up stays up, down stays down).\n"
        "- Do not give reasons, causes, advice, opinions or praise. Do not add anything that is not in the facts.\n"
        "- Plain, neutral wording. No headings or bullet points.\n\n"
        f"FACTS:\n{bullet}\n\nParagraph:"
    )


def call_ollama(prompt: str) -> str:
    r = httpx.post(f"{OLLAMA_URL}/api/generate", timeout=OLLAMA_TIMEOUT, json={
        "model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
        "options": {"temperature": 0.2, "num_predict": 220}})
    r.raise_for_status()
    return r.json().get("response", "").strip()


# ---- 3. the checker ----------------------------------------------------------------------------
BANNED = re.compile(r"\b(because|due to|caused|cause of|reason|likely|probably|perhaps|suggests?|should|recommend\w*|"
                    r"excellent|great|outstanding|impressive|commendable|unfortunately|fortunately|concerning|"
                    r"worrying|alarming|good news|bad news)\b", re.I)
UP_WORDS = re.compile(r"\b(improv\w*|increas\w*|rose|risen|rising|gain\w*|better|higher|up)\b", re.I)
DOWN_WORDS = re.compile(r"\b(declin\w*|drop\w*|fell|fall\w*|decreas\w*|worse|lower|down|slipp\w*)\b", re.I)
NUM = re.compile(r"\d+(?:\.\d+)?")


def check_summary(text_: str, facts: dict) -> Tuple[bool, str]:
    """(ok, reason). Conservative: when in doubt, reject and use the template."""
    t = text_.strip()
    if not t:
        return False, "empty"
    if len(t) > 900:
        return False, "too long"
    if re.search(r"^\s*([-*•]|#|\d+\.)\s", t, re.M):
        return False, "has list or heading formatting"
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]
    if len(sentences) > 5:
        return False, f"{len(sentences)} sentences"
    allowed = set(NUM.findall(" ".join(facts["lines"])))
    allowed |= {str(facts["days"])}
    bad = [n for n in NUM.findall(t) if n not in allowed]
    if bad:
        return False, f"number not in the facts: {bad[0]}"
    m = BANNED.search(t)
    if m:
        return False, f"unsupported wording: '{m.group(0)}'"
    for name in facts["all_names"]:
        if name and name in t and name not in facts["names_allowed"] and name not in " ".join(facts["lines"]):
            return False, f"mentions someone not in the facts: {name}"
    # trend direction: the headline sentence says up/down/flat; the paragraph must not say the opposite
    if facts["direction"] == "down" and UP_WORDS.search(t):
        return False, f"says a rise ('{UP_WORDS.search(t).group(0)}') but the trend is down"
    if facts["direction"] == "up" and DOWN_WORDS.search(t) and not _only_declining_people(t, facts):
        return False, f"says a fall ('{DOWN_WORDS.search(t).group(0)}') but the trend is up"
    return True, "ok"


def _only_declining_people(t: str, facts: dict) -> bool:
    """When the overall trend is up, 'dropped' is still legitimate in the sentence about declining people."""
    return any("dropped" in l for l in facts["lines"]) and "dropped" in t.lower() and not DOWN_WORDS.search(
        t.lower().replace("dropped", ""))


# ---- 4. generate, store, read back ---------------------------------------------------------------
def generate_summary(db: Session, user: User, user_ids: List, days: int = 30,
                     llm: Optional[Callable[[str], str]] = None, as_of: Optional[datetime] = None,
                     use_llm: bool = True) -> AiSummary:
    """Build facts, try the model, check it, fall back to the template, and store the result."""
    facts = build_facts(db, user, user_ids, days, as_of)
    body, source, model, note = template_summary(facts), "template", None, None
    if use_llm and facts["headline"]["due_tasks"] > 0:
        try:
            out = (llm or call_ollama)(build_prompt(facts))
            ok, why = check_summary(out, facts)
            if ok:
                body, source, model = out.strip(), "llm", OLLAMA_MODEL
            else:
                note = f"AI text rejected: {why}"
        except Exception as e:                                  # Ollama not running, timeout, bad reply
            note = f"AI unavailable: {type(e).__name__}"
    per = facts["period"]
    row = AiSummary(user_id=user.id, scope_type=facts["scope"], department_id=user.department_id,
                    period_start=datetime.fromisoformat(per["start"]).date(), period_end=datetime.fromisoformat(per["end"]).date(),
                    summary_text=body, source=source, model_name=model, period_days=days,
                    facts={k: facts[k] for k in ("scope", "days", "period", "lines", "headline")}, check_note=note)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def latest_summary(db: Session, user: User, days: int = 30) -> Optional[AiSummary]:
    return (db.query(AiSummary).filter(AiSummary.user_id == user.id, AiSummary.scope_type == scope_for(user),
                                       AiSummary.period_days == days)
            .order_by(AiSummary.generated_at.desc()).first())


def is_fresh(row: AiSummary) -> bool:
    return (utcnow() - row.generated_at) < timedelta(hours=CACHE_HOURS)
