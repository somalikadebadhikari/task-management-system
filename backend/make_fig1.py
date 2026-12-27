"""Fig. 1: escalations reaching the Director per day as the institution grows (c = 1), five policies,
mean over 30 seeds with 95% confidence intervals. Black-and-white, IEEE single-column width.
Run from the backend folder after experiments.py:   python make_fig1.py
Writes replay_results/fig1.pdf and replay_results/fig1.png."""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

OUT = os.environ.get("REPLAY_OUT", "replay_results")
SIZES = [1, 2, 4, 8, 16]
C = float(os.environ.get("REPLAY_C", "1"))            # capacity shown: 0.5 or 1
STYLE = {   # policy: (label, line style, marker, fill)
    "E1": ("E1 conventional", "-", "o", "black"),
    "E2": ("E2 capped", "--", "s", "black"),
    "E3": ("E3 risk-weighted", "-.", "^", "white"),
    "E4": ("E4 load-aware", ":", "D", "white"),
    "E5": ("E5 random (matched)", (0, (5, 1, 1, 1, 1, 1)), "v", "0.6"),
}

df = pd.read_csv(f"{OUT}/runs.csv")
a = df[(df.exp == "A") & (df.c_apex == C)]
n_seeds = a.seed.nunique()

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "font.size": 8, "axes.linewidth": 0.6, "lines.linewidth": 1.0})
fig, ax = plt.subplots(figsize=(3.5, 2.5))
for p, (label, ls, mk, fill) in STYLE.items():
    m, h = [], []
    for k in SIZES:
        x = a[(a.policy == p) & (a.k == k)].apex_load.to_numpy()
        m.append(x.mean())
        h.append(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / math.sqrt(len(x)))
    ax.errorbar(SIZES, m, yerr=h, label=label, color="black", linestyle=ls, marker=mk, markersize=3.5,
                markerfacecolor=fill, markeredgewidth=0.7, capsize=2, elinewidth=0.6)
ax.axhline(C, color="0.45", linewidth=0.7)
ax.text(0.95 if C < 0.9 else 4.0, C + 0.015, f"Director's capacity ({C:g} per day)", fontsize=6.5, color="0.3", va="bottom")
ax.set_xscale("log", base=2)
ax.set_xticks(SIZES)
ax.set_xticklabels([str(k) for k in SIZES])
ax.set_xlabel("Copies of the five-department institution")
ax.set_ylabel("Escalations to Director per day")
ax.set_ylim(0, 1.45)
ax.legend(facecolor="white", edgecolor="none", framealpha=1, fontsize=6.5, loc="upper left")
ax.tick_params(width=0.6, length=3)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout(pad=0.3)
fig.savefig(f"{OUT}/fig1_c{C:g}.pdf")
fig.savefig(f"{OUT}/fig1_c{C:g}.png", dpi=300)
print(f"Saved {OUT}/fig1.pdf ({n_seeds} seeds, c = {C:g})")
