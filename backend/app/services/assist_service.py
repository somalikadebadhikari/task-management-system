"""Task-entry helpers (Module 2 extras): auto-categorisation, free-text parsing, assignee suggestion.

Everything here is RULE-BASED and deterministic (plus the late-risk model for the suggestion). Nothing is
created automatically: the parser fills in a form that the person reviews, and says what it could not find.
"""
import calendar
import difflib
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import pandas as pd

from app.services import ml_service as ml

TZ_OFFSET_MINUTES = int(os.getenv("LOCAL_TZ_OFFSET_MINUTES", "330"))      # IST. Timestamps in the database are UTC.
DEFAULT_DEADLINE_HOUR = 17

# ---------------------------------------------------------------- categories
CATEGORY_KEYWORDS: Dict[str, List[Tuple[str, int]]] = {
    "COMPLIANCE": [("naac", 3), ("nba", 3), ("accreditation", 3), ("iqac", 3), ("ugc", 2), ("aicte", 2), ("audit", 2),
                   ("compliance", 3), ("inspection", 2), ("ssr", 2), ("regulatory", 2), ("statutory", 2), ("affiliation", 2)],
    "GRADING": [("internal marks", 3), ("marks", 2), ("grade", 2), ("grading", 3), ("evaluate", 2), ("evaluation", 2),
                ("answer script", 3), ("scripts", 2), ("valuation", 3), ("result", 2), ("mark sheet", 3), ("moderation", 2),
                ("re-evaluation", 3), ("revaluation", 3), ("question paper", 1)],
    "RESEARCH": [("research", 3), ("publication", 3), ("journal", 3), ("conference", 2), ("paper draft", 3), ("thesis", 3),
                 ("phd", 3), ("grant", 2), ("dataset", 2), ("scopus", 3), ("ieee", 3), ("manuscript", 3), ("citation", 2),
                 ("research paper", 3), ("review paper", 3), ("proposal", 1), ("patent", 3), ("literature review", 3)],
    "TEACHING": [("lecture", 3), ("class", 2), ("syllabus", 3), ("course file", 3), ("lesson", 3), ("curriculum", 3),
                 ("course", 2), ("tutorial", 2), ("lab", 2), ("teaching", 3), ("timetable", 2), ("attendance", 2),
                 ("lesson plan", 3), ("course material", 3), ("question bank", 3), ("notes", 1), ("assignment", 1)],
    "ADMIN": [("admission", 3), ("fee", 2), ("fees", 2), ("records", 2), ("register", 2), ("meeting", 2), ("minutes", 2),
              ("circular", 3), ("notice", 2), ("budget", 3), ("purchase", 3), ("procurement", 3), ("stock", 2),
              ("inventory", 3), ("leave", 2), ("event", 2), ("coordinate", 1), ("schedule", 1), ("faculty profile", 3),
              ("office", 1), ("letter", 2), ("document", 1), ("update profile", 2)],
}
CATEGORY_ORDER = ["COMPLIANCE", "GRADING", "RESEARCH", "TEACHING", "ADMIN"]      # tie-break order


def _has(text: str, kw: str) -> bool:
    return re.search(r"(?<![a-z])" + re.escape(kw) + r"(?![a-z])", text) is not None


def categorize(title: str, description: str = "") -> dict:
    """Best category by weighted keyword matches, with the words that decided it. None if nothing matches."""
    t = f"{title} {description}".lower()
    best, best_score, best_kw = None, 0, []
    for cat in CATEGORY_ORDER:
        hits = [(k, w) for k, w in CATEGORY_KEYWORDS[cat] if _has(t, k)]
        score = sum(w for _, w in hits)
        if score > best_score:
            best, best_score, best_kw = cat, score, [k for k, _ in hits]
    return {"category": best, "matched": best_kw, "score": best_score}


# ---------------------------------------------------------------- free-text parsing
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MONTHS["sept"] = 9
TITLES = {"dr", "prof", "mr", "mrs", "ms", "miss", "sir", "madam", "mam"}

PRIORITY_PATTERNS = [
    ("HIGH", r"\b(high[- ]priority|top priority|urgent(?:ly)?|asap|critical|immediately|very important|priority high)\b"),
    ("LOW", r"\b(low[- ]priority|no rush|not urgent|whenever (?:you|possible)|priority low)\b"),
    ("MEDIUM", r"\b(medium[- ]priority|normal priority|priority medium)\b"),
]


def _local_to_utc(dt_local: datetime) -> datetime:
    return dt_local - timedelta(minutes=TZ_OFFSET_MINUTES)


def _parse_time(t: str) -> Optional[Tuple[int, int, Tuple[int, int]]]:
    """(hour, minute, span) for the first clock time in t."""
    m = re.search(r"\b(?:at |by )?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", t)
    if m:
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        if not 1 <= h <= 12 or mi > 59:
            return None
        h = h % 12 + (12 if m.group(3) == "pm" else 0)
        return h, mi, m.span()
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", t)
    if m:
        return int(m.group(1)), int(m.group(2)), m.span()
    m = re.search(r"\b(?:by |before )?(noon|midday)\b", t)
    if m:
        return 12, 0, m.span()
    m = re.search(r"\b(?:by |before )?(?:end of day|eod|close of business|cob)\b", t)
    if m:
        return 17, 0, m.span()
    return None


def _next_weekday(today: datetime, idx: int, mode: str) -> datetime:
    """mode: 'bare' = coming one (never today), 'this' = coming one (today counts), 'next' = in the next calendar week."""
    if mode == "next":
        monday_next = today + timedelta(days=7 - today.weekday())
        return monday_next + timedelta(days=idx)
    ahead = (idx - today.weekday()) % 7
    if ahead == 0 and mode == "bare":
        ahead = 7
    return today + timedelta(days=ahead)


def parse_date(t: str, now_local: datetime) -> Optional[Tuple[datetime, Tuple[int, int]]]:
    """(local date at 00:00, text span) for the first date expression found."""
    today = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    t = t.lower()
    pats = [
        (r"\bday after tomorrow\b", lambda m: today + timedelta(days=2)),
        (r"\btomorrow\b", lambda m: today + timedelta(days=1)),
        (r"\b(?:today|tonight)\b", lambda m: today),
        (r"\bin (\d{1,3}) (day|days|week|weeks)\b", lambda m: today + timedelta(days=int(m.group(1)) * (7 if m.group(2).startswith("week") else 1))),
        (r"\bend of (?:the |this )?week\b", lambda m: _next_weekday(today, 4, "this")),
        (r"\bend of (?:the |this )?month\b", lambda m: today.replace(day=calendar.monthrange(today.year, today.month)[1])),
        (r"\bnext week\b", lambda m: today + timedelta(days=7)),
        (r"\b(this|next)\s+(" + "|".join(WEEKDAYS) + r")\b", lambda m: _next_weekday(today, WEEKDAYS.index(m.group(2)), m.group(1))),
        (r"\b(?:by|on|before|until|till|due)?\s*(" + "|".join(WEEKDAYS) + r")\b", lambda m: _next_weekday(today, WEEKDAYS.index(m.group(1)), "bare")),
    ]
    for pat, fn in pats:
        m = re.search(pat, t)
        if m:
            return fn(m), m.span()
    # explicit dates
    mon = "|".join(sorted(MONTHS, key=len, reverse=True))
    explicit = [
        (r"\b(\d{4})-(\d{2})-(\d{2})\b", lambda m: (int(m.group(1)), int(m.group(2)), int(m.group(3)))),
        (r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", lambda m: ((int(m.group(3)) + (2000 if int(m.group(3)) < 100 else 0)) if m.group(3) else None, int(m.group(2)), int(m.group(1)))),
        (r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(" + mon + r")\.?(?:,?\s+(\d{4}))?\b", lambda m: (int(m.group(3)) if m.group(3) else None, MONTHS[m.group(2)], int(m.group(1)))),
        (r"\b(" + mon + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b", lambda m: (int(m.group(3)) if m.group(3) else None, MONTHS[m.group(1)], int(m.group(2)))),
    ]
    for pat, fn in explicit:
        m = re.search(pat, t)
        if not m:
            continue
        y, mo, d = fn(m)
        try:
            dt = datetime(y or today.year, mo, d)
            if y is None and dt < today:
                dt = datetime(today.year + 1, mo, d)
            return dt, m.span()
        except ValueError:
            continue
    return None


def _name_words(name: str) -> List[str]:
    return [w for w in re.findall(r"[A-Za-z]+", name.lower()) if w not in TITLES and len(w) >= 3]


def match_assignee(text: str, team: List[dict]) -> dict:
    """Find who the text names. Exact full-name match beats first/last-name match; a spelling slip is tolerated.
    If two people tie, nobody is chosen and both are returned for the person to pick."""
    low = text.lower()
    words = re.findall(r"[a-z]+", low)
    scored = []
    for m in team:
        parts = _name_words(m["name"])
        if not parts:
            continue
        full = " ".join(parts)
        if full in low:
            s = 10 + len(parts)
        else:
            exact = sum(1 for p in parts if p in words)
            fuzzy = sum(1 for p in parts if p not in words and len(p) >= 5 and difflib.get_close_matches(p, [w for w in words if len(w) >= 5], n=1, cutoff=0.86))
            s = exact * 3 + fuzzy * 2
        if s:
            scored.append((s, m))
    if not scored:
        return {"chosen": None, "candidates": [], "span": None}
    scored.sort(key=lambda x: -x[0])
    top = [m for s, m in scored if s == scored[0][0]]
    cands = [{"id": m["id"], "name": m["name"]} for m in top]
    chosen = cands[0] if len(top) == 1 else None
    return {"chosen": chosen, "candidates": cands, "matched_words": _name_words(top[0]["name"])}


def _strip(text: str, spans: List[Tuple[int, int]]) -> str:
    out, last = [], 0
    for a, b in sorted(spans):
        if a < last:
            continue
        out.append(text[last:a]); last = b
    out.append(text[last:])
    return "".join(out)


LEAD_IN = re.compile(r"^\s*(?:please\s+)?(?:(?:ask|tell|remind|get|request|assign|give)\s+(?:this\s+to\s+|it\s+to\s+)?)?", re.I)


def parse_task_text(text: str, team: List[dict], now_utc: Optional[datetime] = None) -> dict:
    """Turn 'Ask Rahul Singh to upload NAAC data by 15 Dec, high priority' into form fields."""
    now_local = (now_utc or datetime.utcnow()) + timedelta(minutes=TZ_OFFSET_MINUTES)
    raw = " ".join(text.split())
    low = raw.lower()
    spans: List[Tuple[int, int]] = []

    priority, p_src = "MEDIUM", "default"
    for level, pat in PRIORITY_PATTERNS:
        m = re.search(pat, low)
        if m:
            priority, p_src = level, "stated"; spans.append(m.span()); break

    deadline_utc, deadline_text = None, None
    d = parse_date(low, now_local)
    tm = _parse_time(low)
    if d or tm:
        day = d[0] if d else now_local.replace(hour=0, minute=0, second=0, microsecond=0)
        h, mi = (tm[0], tm[1]) if tm else (DEFAULT_DEADLINE_HOUR, 0)
        local_dt = day.replace(hour=h, minute=mi)
        if d is None and local_dt <= now_local:                    # only a time was given and it has passed: tomorrow
            local_dt += timedelta(days=1)
        deadline_utc = _local_to_utc(local_dt)
        deadline_text = local_dt.strftime("%a %d %b %Y, %I:%M %p").replace(" 0", " ")
        if d:
            a, b = d[1]
            # swallow a preceding 'by/on/before/due'
            pre = re.search(r"(?:\b(?:by|on|before|until|till|due|due on|due by)\s+)$", low[:a])
            spans.append((pre.start() if pre else a, b))
        if tm:
            a, b = tm[2]
            pre = re.search(r"(?:\b(?:at|by|before)\s+)$", low[:a])
            spans.append((pre.start() if pre else a, b))

    who = match_assignee(raw, team)
    est = None
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b", low)
    if m and not re.search(r"\b(?:at|by)\s+\d+\s*h\b", low):
        est = float(m.group(1)); spans.append(m.span())

    # title: remove the lead-in ("Ask X to"), the date/priority phrases and the assignee name, then tidy
    rest = _strip(raw, spans)
    if who["candidates"]:
        names = set()
        for c in who["candidates"]:
            names.update(re.findall(r"[A-Za-z]+", c["name"]))
        lead = re.match(r"^\s*(?:please\s+)?(?:ask|tell|remind|get|request|assign|give)\s+(?:this\s+(?:task\s+)?to\s+|it\s+to\s+)?((?:[A-Za-z.]+\s+){0,3}?)(?=to\b|:|,|-)", rest, re.I)
        if lead and any(w in names or difflib.get_close_matches(w, list(names), n=1, cutoff=0.86) for w in re.findall(r"[A-Za-z]+", lead.group(1)) if w.lower() not in TITLES):
            rest = rest[lead.end():]
            rest = re.sub(r"^\s*(?:to\b|:|,|-)\s*", "", rest, flags=re.I)
        elif re.match(r"^\s*(?:(?:dr|prof|mr|mrs|ms)\.?\s+)?(?:(?:" + "|".join(re.escape(n) for n in names) + r")\s+){1,3}(?:needs to|has to|should|must|will|is to|to)\b", rest, re.I):
            rest = re.sub(r"^\s*(?:(?:dr|prof|mr|mrs|ms)\.?\s+)?(?:(?:" + "|".join(re.escape(n) for n in names) + r")\s+){1,3}(?:needs to|has to|should|must|will|is to|to)\s+", "", rest, flags=re.I)
        else:
            rest = re.sub(r"\b(?:for|to|assign(?:ed)?(?: to)?)\s+(?:(?:dr|prof|mr|mrs|ms)\.?\s+)?" + r"(?:" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")\b(?:\s+(?:" + "|".join(re.escape(n) for n in names) + r")\b)*", "", rest, flags=re.I)
    rest = re.sub(r"^\s*(?:please\s+)?(?:remember to\s+|need to\s+|must\s+)", "", rest, flags=re.I)
    rest = re.sub(r"\s*[,;]\s*(?=[,;]|$)", "", rest)
    rest = re.sub(r"[\s,;:\-]+$", "", rest)
    rest = re.sub(r"^[\s,;:\-]+", "", rest)
    rest = re.sub(r"\s{2,}", " ", rest).strip()
    title = (rest[:1].upper() + rest[1:])[:200] if rest else ""

    cat = categorize(title or raw)
    missing = []
    if not who["chosen"]:
        missing.append("assignee")
    if deadline_utc is None:
        missing.append("deadline")
    if not title:
        missing.append("title")
    return {"title": title, "assignee": who["chosen"], "assignee_candidates": who["candidates"],
            "priority": priority, "priority_source": p_src, "category": cat["category"], "category_keywords": cat["matched"],
            "deadline": deadline_utc.isoformat(timespec="minutes") if deadline_utc else None, "deadline_text": deadline_text,
            "estimated_hours": est, "missing": missing}


# ---------------------------------------------------------------- assignee suggestion
def suggest_assignees(db, candidates: List[dict], category: Optional[str], priority: str, deadline: datetime,
                      estimated_hours: Optional[float], as_of: Optional[datetime] = None, limit: int = 5) -> List[dict]:
    """Rank people for a new task by predicted chance of finishing it late (lowest first); equal risk is broken by
    lighter workload. If the risk model is unavailable, falls back to recent on-time record minus workload."""
    from app.services.metrics_service import as_of_now
    as_of = as_of or as_of_now()
    df = ml.load_task_frame(db)
    by_user = {u: g for u, g in df.groupby("user_id")}
    empty = df.iloc[0:0]
    try:
        bundle = ml.get_model(db)
    except Exception:
        bundle = None
    task = {"priority": priority, "category": category, "estimated_hours": float(estimated_hours) if estimated_hours else float("nan"),
            "deadline": deadline, "assigned_at": as_of}
    rows, states = [], []
    for c in candidates:
        st = ml.person_state(by_user.get(str(c["id"]), empty), as_of)
        states.append(st)
        rows.append(ml.feature_row(task, st, as_of))
    outside = False
    if bundle:
        for f, (lo, hi) in bundle.get("clip", {}).items():
            if f in ("days_allowed", "estimated_hours") and rows and not (lo <= rows[0][f] <= hi):
                outside = True
        risk = ml.predict_risk(bundle, rows)
    else:
        risk = [1 - max(0.0, min(1.0, s["recent_on_time"] - 0.03 * s["open_load"])) for s in states]
    out = []
    for c, st, r, row in zip(candidates, states, risk, rows):
        g = by_user.get(str(c["id"]), empty)
        same_cat = int((g["category"] == category).sum()) if category and len(g) else 0
        reasons = [f"{st['open_load']} open task{'s' if st['open_load'] != 1 else ''}",
                   f"{round(st['recent_on_time'] * 100)}% of recent tasks on time"]
        if same_cat:
            reasons.append(f"{same_cat} earlier {category.lower()} task{'s' if same_cat != 1 else ''}")
        out.append({"user_id": str(c["id"]), "name": c["name"], "role": c.get("role"), "department": c.get("department"),
                    "predicted_late_risk": round(float(r), 3), "level": ml.risk_label(float(r)),
                    "open_tasks": st["open_load"], "reasons": reasons, "method": "model" if bundle else "rule",
                    "rough": outside})
    out.sort(key=lambda o: (round(o["predicted_late_risk"] / 0.03), o["open_tasks"]))
    return out[:limit]
