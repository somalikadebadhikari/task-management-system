# Replay with spread deadlines

Run from the `backend` folder. `DATABASE_URL` must be set to a `postgresql://` address because `ml_service.py`
imports the database module; the replay never connects, so a dummy such as `postgresql://x:x@127.0.0.1:1/x` works.

    REPLAY_SPREAD=-2.5,5.5 REPLAY_OUT=results_spread python experiments.py    # deadlines 09:00-17:00 (default)
    REPLAY_SPREAD=0,0      REPLAY_OUT=results_1130   python experiments.py    # original, all at 11:30
    REPLAY_C=0.5 REPLAY_OUT=results_spread python make_fig1.py                # figure at c = 0.5 (or 1)

In Windows PowerShell set the variables first, e.g. `$env:REPLAY_SPREAD="-2.5,5.5"`.
Use a new REPLAY_OUT folder for each setting: finished seeds are cached in REPLAY_OUT/seeds.

## Changes from the original scripts
- `replay.py`: new REPLAY_SPREAD. Each task's late episode (deadline, first escalation, submission) moves together by
  a random number of hours, so generated outcomes, lateness and risk scores are unchanged.
- `experiments.py`: REPLAY_OUT; the mean of per-seed growth ratios is removed (undefined when a seed has no
  one-copy apex load), leaving ratios of means.
  The load-dependent model (section E) is fitted separately at c = 0.5 and c = 1, with mu = c; `p_model.csv`
  holds both fits. `--from-csv` rebuilds `summary.md` and `p_model.csv` from the saved `runs.csv`, `flows.csv`
  and `history.csv` without rerunning the seeds, e.g. `REPLAY_OUT=results_spread python experiments.py --from-csv`.
- `make_fig1.py`: REPLAY_OUT, REPLAY_C, shorter axis labels; output named fig1_c0.5 / fig1_c1.
- `make_trace.py`: REPLAY_OUT. It still prints each task's generated 11:30 deadline; the escalation times are shifted.
- `generate_data.py`: unchanged.

`results_1130_check` is the original setting rerun; its runs.csv values match the original runs.csv.
