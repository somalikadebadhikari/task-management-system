"""Adds the new AI features to YOUR existing files without replacing them.
Run once from the task_tracker folder (the one that contains 'backend' and 'frontend'):
    backend\\venv\\Scripts\\python.exe apply_patches.py
Each file it changes is first copied to <name>.bak. Running it twice is safe: it skips what is already done."""
import os, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
problems = []


def patch(rel, edits):
    path = os.path.join(ROOT, *rel.split("/"))
    if not os.path.exists(path):
        problems.append(f"{rel}: file not found"); return
    raw = open(path, "rb").read().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    changed = False
    for marker, old, new in edits:
        if (marker(text) if callable(marker) else marker in text):
            print(f"  already done: {rel}"); continue
        if old not in text:
            problems.append(f"{rel}: could not find the line to change:\n      {old.strip()[:110]}"); continue
        text = text.replace(old, new, 1); changed = True
        print(f"  patched: {rel}")
    if changed:
        shutil.copy2(path, path + ".bak")
        open(path, "wb").write(text.replace("\n", nl).encode("utf-8"))


print("Backend")
patch("backend/app/main.py", [
    (lambda t: any(l.startswith("from app.routers import") and "intelligence" in l for l in t.split("\n")), "from app.routers import ", "from app.routers import intelligence, "),
    ("app.include_router(intelligence.router)", "app.include_router(insights.router)\n", "app.include_router(insights.router)\napp.include_router(intelligence.router)\n"),
])
patch("backend/app/models/__init__.py", [
    ("from app.models.ml import MlPrediction", "from app.models.ai import AiSummary\n", "from app.models.ai import AiSummary\nfrom app.models.ml import MlPrediction\n"),
])
print("Frontend")
patch("frontend/src/pages/Dashboard.jsx", [
    ('import RiskPanel from', 'import AiSummary from "../components/AiSummary";\n',
     'import AiSummary from "../components/AiSummary";\nimport RiskPanel from "../components/RiskPanel";\nimport AnomalyPanel from "../components/AnomalyPanel";\n'),
    ("<RiskPanel />", "<AiSummary />\n", "<AiSummary />\n            <RiskPanel />\n"),
    ("lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] items-start", 'lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">', 'lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] items-start">'),
    ("<AnomalyPanel />", '<div className="mt-6"><PerformanceTable /></div>}',
     '<div className="mt-6 space-y-6"><AnomalyPanel /><PerformanceTable /></div>}'),
])
patch("frontend/src/pages/NewTask.jsx", [
    ('import TaskAssist from', 'import { usePageTitle } from "../usePageTitle";\n',
     'import { usePageTitle } from "../usePageTitle";\nimport TaskAssist from "../components/TaskAssist";\n'),
    ("<TaskAssist ", '      <div className="panel mt-6 p-5">',
     '      <TaskAssist form={form} setForm={setForm} team={team.data || []} />\n      <div className="panel mt-6 p-5">'),
])
if problems:
    print("\nNOT APPLIED (send me this list):")
    for p in problems: print(" -", p)
    sys.exit(1)
print("\nAll done.")
