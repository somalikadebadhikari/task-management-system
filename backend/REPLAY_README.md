# Queue replay for the paper "Escalation Saturation in Hierarchies of Low-Measurability Work"

These files sit in the `backend` folder, because `experiments.py` imports the live delay-risk model (`ml_service.py`).

| File | What it does |
|---|---|
| `generate_data.py` | Synthetic institution generator (also used to fill the demo database) |
| `replay.py` | Discrete-event replay of the escalation policies E1–E5 |
| `experiments.py` | All runs in the paper (30 seeds, sizes 1–16, capacity sweeps, load-dependent model) |
| `make_fig1.py` | Fig. 1 |
| `make_trace.py` | Hour-by-hour trace used to check the replay |
| `results_spread/` | **Results reported in the paper** (deadlines spread over 09:00–17:00) |
| `results_1130_check/` | The same runs with every deadline at 11:30, for comparison |

Fig. 1 in the paper is `results_spread/fig1_c0.5.pdf`. Table I is section A (c = 0.5) of `results_spread/summary.md`, Table II is section C, and the model of Section VI-B is section E.

To reproduce, see `README_CHANGES.md`. In short, from this folder:

    REPLAY_SPREAD=-2.5,5.5 REPLAY_OUT=results_spread python experiments.py
    REPLAY_C=0.5 REPLAY_OUT=results_spread python make_fig1.py

`DATABASE_URL` must be set to any `postgresql://` address; the replay never connects, so a dummy such as
`postgresql://x:x@127.0.0.1:1/x` works.
