"""Hour-by-hour trace of three escalated tasks through every policy, for checking the replay by hand.
Run from the backend folder:   python make_trace.py
Writes replay_results/trace.md. Setting: replay seed 1, 16 copies, every recipient at capacity c = 1 per day.
The three tasks come from copy 0 and are chosen for their different fates under E1: one reaches the Director,
one is acted on by its Head of Department, one ends because the assignee submits it before anyone acts.
Consecutive hours in which a task waits in the same place, at the same queue position, are shown as one line."""
import os
import random
from datetime import timedelta

import replay as R

SEED, K, C = 1, 16, 1.0


def when(h):
    return (R.T0 + timedelta(hours=h)).strftime("%a %d %b %H:%M")


def fate(lines):
    acted = [t for _, t in lines if t.startswith("ACTED ON")]
    if acted:
        return acted[0].replace("ACTED ON by ", "acted on by ")
    if any(t.startswith("ends") for _, t in lines):
        return "submitted"
    return "open"


def compress(lines):
    out, run = [], None
    for t, text in lines:
        if text.startswith("waits at"):
            head = text.split(", capacity")[0]
            capv = text.split("capacity ")[1]
            if run and run[2] == head:
                run[1], run[4] = t, capv
                continue
            if run:
                out.append(run)
            run = [t, t, head, capv, capv]
        else:
            if run:
                out.append(run)
                run = None
            out.append([t, None, text])
    if run:
        out.append(run)
    rows = []
    for r in out:
        if r[1] is None:
            rows.append(f"| {when(r[0])} | **{r[2]}** |")
        elif r[0] == r[1]:
            rows.append(f"| {when(r[0])} | {r[2]} (capacity {r[3]}) |")
        else:
            n = int(round(r[1] - r[0])) + 1
            rows.append(f"| {when(r[0])} to {when(r[1])} ({n} h) | {r[2]} (capacity {r[3]} to {r[4]}) |")
    return rows


def main():
    w = R.World(SEED, K)
    eps = [e for e in w.copies[0].episodes if e["assignee_role"] == "STAFF" and e["end"] > e["first"] + 2 * R.INTERVAL]
    quick = [e for e in w.copies[0].episodes if e["assignee_role"] == "STAFF" and e["end"] < e["first"] + 3 * R.INTERVAL]
    cand = random.Random(7).sample(eps, min(80, len(eps))) + random.Random(8).sample(quick, min(80, len(quick)))
    keys = [(e["copy"], e["task"], e["episode"]) for e in cand]
    e1 = R.replay(w, "E1", k=K, c_apex=C, seed=SEED, trace=keys)["trace"]
    pick = {}
    for key in keys:
        f = fate(e1[key])
        tag = "DIRECTOR" if any("arrives at DIRECTOR" in t for _, t in e1[key]) else \
              "HOD" if f == "acted on by HOD" else "submitted" if f == "submitted" else None
        if tag and tag not in pick:
            pick[tag] = key
    order = [pick[t] for t in ("DIRECTOR", "HOD", "submitted") if t in pick]
    by_key = {(e["copy"], e["task"], e["episode"]): e for e in cand}
    runs = {p: R.replay(w, p, k=K, c_apex=C, seed=SEED, trace=order)["trace"] for p in R.POLICIES}
    bound = max(1, 3 * C)

    L = ["# Hour-by-hour trace of three escalated tasks", "",
         f"Replay seed {SEED}, {K} copies (copy j generated from seed {SEED}*100 + j), every recipient at capacity "
         f"c = {C:g} per day. Times are simulated clock times in the synthetic history (it ends "
         f"{when(R.END)}). Capacity accrues {C:g}/24 per hour up to max(1, c) = {max(1, C):g}; at each hour "
         "a recipient with capacity >= 1 acts on the first escalation in its queue. Promotion is checked one "
         "interval (24 h) after arrival. 'Position p of n' = place in that recipient's first-in-first-out queue "
         f"of n unacted escalations. E3 forwards if risk >= {R.RISK_CUTOFF}; E4 forwards if the next recipient "
         f"holds fewer than max(1, 3c) = {bound:g} unacted, else holds and retries hourly; E5 forwards a random "
         "share of tasks equal to E3's share.", ""]
    for n, key in enumerate(order, 1):
        e = by_key[key]
        L += [f"## Task {n}: \"{e['title']}\" (copy {key[0]}, task {key[1]}, episode {key[2]})", "",
              f"Assigned to a staff member; deadline {e['deadline']:%a %d %b %H:%M}; first escalation one day "
              f"later ({when(e['first'])}); "
              + (f"submitted by the assignee {when(e['end'])}" if e['end'] <= R.END else "never submitted in the history")
              + f". Chain: {' -> '.join(r[0] for r in e['chain'])}. Predicted late-risk {e['risk']:.2f}.", ""]
        for p in R.POLICIES:
            lines = runs[p][key]
            L += [f"### {R.NAMES[p]}: {fate(lines)}", "", "| Time | Event |", "|---|---|"] + compress(lines) + [""]
    L = [s.replace("-0.00", "0.00") for s in L]          # floating-point noise after spending capacity
    open(os.environ.get("REPLAY_OUT", "replay_results") + "/trace.md", "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
