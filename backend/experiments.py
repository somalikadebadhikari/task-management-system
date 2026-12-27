"""Robustness experiments for the escalation-saturation paper. Run from the backend folder:
    python experiments.py                 # 30 seeds (1..30), all experiments
    python experiments.py --seeds 5       # quicker check
Writes CSV files and summary.md to replay_results/. Nothing is written to any database.

  A  Seeds:     5 policies x sizes 1,2,4,8,16 x capacity 0.5 and 1, every seed -> means with 95% CIs
  B  Capacity:  every recipient's capacity c in 0.25..4, 16 copies
  C  Middle:    Director at c = 1, Heads of Department and Principal at c_mid in 0.25..4, 16 copies
  D  Baseline:  E5 forwards a random share of tasks equal to E3's (in A, B, C)
  E  p-model:   equation (1) with a load-dependent acting probability, calibrated on sizes 1-2,
                predicting the apex-load curve at sizes 4, 8, 16
"""
import argparse
import math
import os
import pickle

# One maths thread per worker: many workers each starting a full thread pool ran out of memory.
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import optimize, stats

SIZES = [1, 2, 4, 8, 16]
CAPS = [0.5, 1.0]
SWEEP = [0.25, 0.5, 1.0, 2.0, 4.0]
OUT = os.environ.get("REPLAY_OUT", "replay_results")
METRICS = ["apex_load", "never_acted", "mean_ttr", "peak_queue"]


def run_seed(seed):
    """Run every experiment for one seed; cached in replay_results/seeds/ so a rerun skips finished seeds."""
    path = f"{OUT}/seeds/seed_{seed}.pkl"
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    res = _run_seed(seed)
    os.makedirs(f"{OUT}/seeds", exist_ok=True)
    pickle.dump(res, open(path, "wb"))
    return res


def _run_seed(seed):
    import replay as R
    w = R.World(seed)
    rows = []
    for p in R.POLICIES:
        for k in SIZES:
            for c in CAPS:
                rows.append({"exp": "A", "seed": seed, **R.replay(w, p, k=k, c_apex=c, seed=seed)})
        for c in SWEEP:
            rows.append({"exp": "B", "seed": seed, **R.replay(w, p, k=16, c_apex=c, seed=seed)})
            rows.append({"exp": "C", "seed": seed, **R.replay(w, p, k=16, c_apex=1.0, c_mid=c, seed=seed)})
    flows = []                                        # per-level flows for the p-model
    for k in SIZES:
        for c in (0.0, 1.0):
            d = R.replay(w, "E1", k=k, c_apex=c, seed=seed, detail=True)
            for role in ("HOD", "PRINCIPAL", "DIRECTOR"):
                flows.append({"seed": seed, "k": k, "c": c, "role": role,
                              "arrivals": d["arrivals"].get(role, 0), "acted": d["acted"].get(role, 0),
                              "forwarded": d["forwarded"].get(role, 0), "ended": d["ended"].get(role, 0)})
    return rows, flows, w.copies[0].history_escalations


def ci(x):
    x = np.asarray(x, float)
    m = x.mean()
    if len(x) < 2:
        return m, m, m
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / math.sqrt(len(x))
    return m, m - h, m + h


def fmt(x, pct=False, d=2):
    m, lo, hi = ci(x)
    if pct:
        return f"{100*m:.1f}% [{100*lo:.1f}, {100*hi:.1f}]"
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


# ---------------------------------------------------------------------------
# E: load-dependent p model
# ---------------------------------------------------------------------------
def p_model(flows, runs, days, n_hod_per_copy, c=1.0):
    """Equation (1) with p falling as load rises.
    The inputs describe the task stream only, so they are measured from the c = 0 runs (no one acts) at each
    size k, per seed (the k copies are independent, so they are measured, not multiplied from one copy):
      S_l(k)  escalations that START at level l per day (HOD: staff tasks; Principal: HOD tasks;
              Director: the Principal's own tasks, which exist once and do not grow with k)
      r_l(k)  share of escalations at level l still open one interval later (would be forwarded if not acted on)
    With capacity mu per person, an open escalation at a recipient with utilisation rho = arrivals/(people*mu)
    is acted on before forwarding with probability q(rho) = exp(-theta*rho). Then
      A_H = S_H                       rho_H = A_H/(5k mu)             (HOD load per person does not grow)
      A_P = S_P + A_H r_H (1 - q(rho_H))                              rho_P = A_P/mu
      A_D = S_D + A_P r_P (1 - q(rho_P))     -> apex load
    mu = c, the capacity of each recipient. The observed apex load is E1's at capacity c (experiment A).
    theta is fitted separately for each capacity, on sizes 1 and 2 only; sizes 4, 8 and 16 are predictions."""
    f = flows.copy()
    base = f[f.c == 0].set_index(["seed", "k", "role"])
    seeds = sorted(f.seed.unique())

    def inputs(s, k):
        b = lambda role, col: base.loc[(s, k, role), col] / days
        A_H, F_H = b("HOD", "arrivals"), b("HOD", "forwarded")
        A_P, F_P = b("PRINCIPAL", "arrivals"), b("PRINCIPAL", "forwarded")
        A_D = b("DIRECTOR", "arrivals")
        return {"S_H": A_H, "S_P": A_P - F_H, "S_D": A_D - F_P,
                "r_H": F_H / A_H if A_H else 0, "r_P": F_P / A_P if A_P else 0}

    par = {(s, k): inputs(s, k) for s in seeds for k in SIZES}
    mu = c

    def predict(theta, s, k):
        p = par[(s, k)]
        q = lambda rho: math.exp(-theta * rho)
        A_H = p["S_H"]
        A_P = p["S_P"] + A_H * p["r_H"] * (1 - q(A_H / (n_hod_per_copy * k * mu)))
        A_D = p["S_D"] + A_P * p["r_P"] * (1 - q(A_P / mu))
        return A_D

    obs = runs[(runs.exp == "A") & (runs.policy == "E1") & (runs.c_apex == c)][["seed", "k", "apex_load"]].copy()
    obs["apex"] = obs.apex_load
    calib = obs[obs.k.isin([1, 2])]

    def loss(th):
        return sum((predict(th[0], r.seed, r.k) - r.apex) ** 2 for r in calib.itertuples())

    theta = float(optimize.minimize(loss, [1.0], bounds=[(0.0, 50.0)]).x[0])
    k1 = obs[obs.k == 1].set_index("seed").apex
    rows = []
    for k in SIZES:
        o = obs[obs.k == k].set_index("seed").apex
        pred = pd.Series({s: predict(theta, s, k) for s in seeds})
        # constant p: the departments' contribution to apex load grows in proportion to k; the Principal's
        # own tasks (S_D) do not grow
        sd1 = pd.Series({s: par[(s, 1)]["S_D"] for s in seeds})
        linear = sd1 + k * (k1 - sd1)
        rows.append({"k": k, "replay": o.mean(), "replay_lo": ci(o)[1], "replay_hi": ci(o)[2],
                     "model": pred.mean(), "constant_p": linear.mean(),
                     "model_err_pct": 100 * (pred.mean() - o.mean()) / o.mean(),
                     "constant_p_err_pct": 100 * (linear.mean() - o.mean()) / o.mean(),
                     "fitted": k in (1, 2)})
    out = pd.DataFrame(rows)
    out.insert(0, "c", c)
    out.insert(1, "theta", theta)
    return theta, out, par


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--from-csv", action="store_true",
                    help="rebuild summary.md and p_model.csv from runs.csv, flows.csv and history.csv in REPLAY_OUT")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    if args.from_csv:
        df, fl = pd.read_csv(f"{OUT}/runs.csv"), pd.read_csv(f"{OUT}/flows.csv")
        hist = pd.read_csv(f"{OUT}/history.csv").set_index("seed").history_escalations.to_dict()
        seeds = sorted(df.seed.unique())
    else:
        seeds = list(range(1, args.seeds + 1))
        rows, flows, hist = [], [], {}
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            for s, (r, f, h) in zip(seeds, ex.map(run_seed, seeds)):
                rows += r
                flows += f
                hist[s] = h
                print(f"seed {s} done ({h} escalations in its history)", flush=True)
        df, fl = pd.DataFrame(rows), pd.DataFrame(flows)
        df.to_csv(f"{OUT}/runs.csv", index=False)
        fl.to_csv(f"{OUT}/flows.csv", index=False)
        pd.DataFrame({"seed": list(hist), "history_escalations": list(hist.values())}).to_csv(
            f"{OUT}/history.csv", index=False)

    import replay as R
    L = [f"# Replay robustness results ({len(seeds)} seeds: {seeds[0]}-{seeds[-1]})", "",
         "Means with 95% confidence intervals across seeds (t-distribution). For replay seed s, copy j of the "
         "five departments is generated from seed s*100 + j (its own people, tendencies and 3,000 tasks, with its "
         "own E3 risk model); a size-k institution is copies 0..k-1 under one Principal and one Director. The "
         "Principal's own tasks come from copy 0 only.", "",
         f"History escalations of copy 0 per seed (c = 0): mean {np.mean(list(hist.values())):.0f}, "
         f"range {min(hist.values())}-{max(hist.values())}.", ""]

    # A: Table IV with CIs, both capacities
    for c in CAPS:
        a = df[(df.exp == "A") & (df.k == 16) & (df.c_apex == c)]
        e1 = a[a.policy == "E1"].set_index("seed")
        L += [f"## A. Policies at 16 copies, c = {c:g} (Table IV with confidence intervals)", "",
              "| Policy | Apex load (per day) | Never acted | Mean TTR (days) | Peak queue | Apex load cut vs E1 |",
              "|---|---|---|---|---|---|"]
        for p in R.POLICIES:
            g = a[a.policy == p].set_index("seed")
            cut = 100 * (1 - g.apex_load / e1.apex_load)
            L.append(f"| {R.NAMES[p]} | {fmt(g.apex_load)} | {fmt(g.never_acted, pct=True)} | {fmt(g.mean_ttr)} | "
                     f"{fmt(g.peak_queue, d=1)} | {'-' if p == 'E1' else fmt(cut, d=1) + '%'} |")
        L.append("")

    # Fig 1 with CIs
    L += ["## A. Apex load by institution size (Fig. 1 with confidence intervals), c = 1", "",
          "| Size | " + " | ".join(R.NAMES[p] for p in R.POLICIES) + " |", "|---" * (len(R.POLICIES) + 1) + "|"]
    for k in SIZES:
        cells = [fmt(df[(df.exp == "A") & (df.k == k) & (df.c_apex == 1.0) & (df.policy == p)].apex_load)
                 for p in R.POLICIES]
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    e1 = df[(df.exp == "A") & (df.c_apex == 1.0) & (df.policy == "E1")].pivot(index="seed", columns="k", values="apex_load")
    sd = fl[(fl.c == 0) & (fl.k == 1)].set_index(["seed", "role"])
    sd1 = pd.Series({s: (sd.loc[(s, "DIRECTOR"), "arrivals"] - sd.loc[(s, "PRINCIPAL"), "forwarded"]) / R.DAYS
                     for s in e1.index})
    # departments' share only (the Principal's own escalations do not grow with size). At one copy some seeds
    # have no departmental escalation reaching the Director, so this is a ratio of means with a seed bootstrap.
    dep16, dep1 = (e1[16] - sd1).to_numpy(), (e1[1] - sd1).to_numpy()
    r2 = dep16.mean() / (16 * dep1.mean())
    bs = np.random.default_rng(0).integers(0, len(dep1), (10000, len(dep1)))
    b2 = dep16[bs].mean(1) / (16 * dep1[bs].mean(1))
    rm = e1[16].mean() / (16 * e1[1].mean())
    b1 = e1[16].to_numpy()[bs].mean(1) / (16 * e1[1].to_numpy()[bs].mean(1))
    # mean of per-seed ratios is undefined when a seed has no one-copy apex load, so only ratios of means are given
    L += ["", f"Superlinearity: apex load at 16 copies relative to 16 x the one-copy load (1.0 = proportional). As a ratio of means: {rm:.2f} "
              f"[{np.percentile(b1, 2.5):.2f}, {np.percentile(b1, 97.5):.2f}] (bootstrap over seeds). Counting "
              f"only the departments' share, leaving out the Principal's own escalations, which do not grow "
              f"with size: {r2:.2f} [{np.percentile(b2, 2.5):.2f}, {np.percentile(b2, 97.5):.2f}] times "
              f"(ratio of means, bootstrap over seeds).", ""]

    # B, C sweeps
    for exp, title, col in [("B", "B. Capacity sweep: every recipient at capacity c, 16 copies", "c_apex"),
                            ("C", "C. Middle-manager sweep: Director at c = 1, HODs and Principal at c_mid, 16 copies", "c_mid")]:
        L += [f"## {title}", "", "Apex load per day:", "",
              f"| {col} | " + " | ".join(R.NAMES[p] for p in R.POLICIES) + " |", "|---" * (len(R.POLICIES) + 1) + "|"]
        for c in SWEEP:
            cells = [fmt(df[(df.exp == exp) & (df[col] == c) & (df.policy == p)].apex_load) for p in R.POLICIES]
            L.append(f"| {c:g} | " + " | ".join(cells) + " |")
        L += ["", "Share of escalated tasks never acted on:", "",
              f"| {col} | " + " | ".join(R.NAMES[p] for p in R.POLICIES) + " |", "|---" * (len(R.POLICIES) + 1) + "|"]
        for c in SWEEP:
            cells = [fmt(df[(df.exp == exp) & (df[col] == c) & (df.policy == p)].never_acted, pct=True) for p in R.POLICIES]
            L.append(f"| {c:g} | " + " | ".join(cells) + " |")
        L.append("")

    # D: random vs risk-weighted, paired
    L += ["## D. Random-promotion baseline (E5) against risk-weighted (E3)", "",
          "E5 forwards a random share of escalated tasks equal to the share E3 forwards (its risk >= 0.60), "
          "so any difference comes from WHICH tasks are forwarded, not how many.", "",
          "| Setting | E3 apex load | E5 apex load | E3 minus E5 (paired) | E3 never acted | E5 never acted |", "|---|---|---|---|---|---|"]
    for exp, col, vals in [("A", "k", SIZES)]:
        for k in vals:
            s = df[(df.exp == "A") & (df.k == k) & (df.c_apex == 1.0)]
            e3, e5 = s[s.policy == "E3"].set_index("seed"), s[s.policy == "E5"].set_index("seed")
            L.append(f"| {k} copies, c = 1 | {fmt(e3.apex_load)} | {fmt(e5.apex_load)} | {fmt(e3.apex_load - e5.apex_load)} | "
                     f"{fmt(e3.never_acted, pct=True)} | {fmt(e5.never_acted, pct=True)} |")
    L.append("")

    # E: p-model, fitted separately at each capacity
    n_hod = 5
    fits = [(c, *p_model(fl, df, R.DAYS, n_hod, c)) for c in CAPS]
    pd.concat([pm for _, _, pm, _ in fits]).to_csv(f"{OUT}/p_model.csv", index=False)
    par = fits[0][3]
    L += ["## E. Load-dependent acting probability: does equation (1) predict the curve?", "",
          "Acting probability q(rho) = exp(-theta * rho), rho = arrivals per day / (people x capacity), with each "
          "recipient's capacity mu = c. theta is fitted separately for each capacity, on sizes 1-2 only; sizes 4-16 "
          "are out-of-sample predictions. Inputs (escalations starting at each level, share still open after one "
          "interval) are measured from the task stream at each size with no one acting (c = 0), so they are the "
          "same at both capacities. 'Constant p' keeps the one-copy acting probabilities, so the departments' part "
          "of apex load grows in proportion to size and the Principal's own part stays fixed.", ""]
    for c, theta, pm, _ in fits:
        out_err = pm.loc[~pm.fitted, "model_err_pct"].abs().max()
        L += [f"### c = {c:g}: theta = {theta:.2f}", "",
              "| Size | Replay apex load [95% CI] | Load-dependent p | Error | Constant p | Error |", "|---|---|---|---|---|---|"]
        for r in pm.itertuples():
            tag = " (fit)" if r.fitted else ""
            L.append(f"| {r.k}{tag} | {r.replay:.2f} [{r.replay_lo:.2f}, {r.replay_hi:.2f}] | {r.model:.2f} | "
                     f"{r.model_err_pct:+.0f}% | {r.constant_p:.2f} | {r.constant_p_err_pct:+.0f}% |")
        L += ["", f"Largest error at sizes not used for fitting: {out_err:.0f}%. One-copy error: "
                  f"{pm.loc[pm.k == 1, 'model_err_pct'].iloc[0]:+.0f}% (two copies: "
                  f"{pm.loc[pm.k == 2, 'model_err_pct'].iloc[0]:+.0f}%).", ""]
    mp = pd.DataFrame({s: par[(s, 1)] for s in sorted(fl.seed.unique())}).T.mean()
    L += [f"Measured inputs (mean across seeds, per day at one copy): escalations starting at HOD {mp.S_H:.3f}, "
          f"at Principal {mp.S_P:.3f}, at Director {mp.S_D:.3f}; share still open after one interval: "
          f"HOD {mp.r_H:.2f}, Principal {mp.r_P:.2f}.", ""]
    open(f"{OUT}/summary.md", "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
