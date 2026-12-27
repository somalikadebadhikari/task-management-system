# Replay robustness results (30 seeds: 1-30)

Means with 95% confidence intervals across seeds (t-distribution). For replay seed s, copy j of the five departments is generated from seed s*100 + j (its own people, tendencies and 3,000 tasks, with its own E3 risk model); a size-k institution is copies 0..k-1 under one Principal and one Director. The Principal's own tasks come from copy 0 only.

History escalations of copy 0 per seed (c = 0): mean 315, range 263-358.

## A. Policies at 16 copies, c = 0.5 (Table IV with confidence intervals)

| Policy | Apex load (per day) | Never acted | Mean TTR (days) | Peak queue | Apex load cut vs E1 |
|---|---|---|---|---|---|
| E1 conventional | 1.29 [1.26, 1.32] | 41.0% [40.8, 41.2] | 0.34 [0.34, 0.34] | 7.0 [6.6, 7.3] | - |
| E2 capped | 0.02 [0.01, 0.02] | 41.1% [40.9, 41.4] | 0.35 [0.34, 0.35] | 1.0 [0.9, 1.1] | 98.5 [98.1, 98.9]% |
| E3 risk-weighted | 0.67 [0.64, 0.70] | 40.5% [40.3, 40.7] | 0.34 [0.34, 0.34] | 4.8 [4.5, 5.2] | 48.0 [46.4, 49.5]% |
| E4 load-aware | 1.04 [1.02, 1.06] | 40.0% [39.8, 40.2] | 0.34 [0.33, 0.34] | 2.5 [2.3, 2.7] | 19.2 [18.1, 20.2]% |
| E5 random (matched) | 0.54 [0.52, 0.55] | 40.5% [40.3, 40.7] | 0.34 [0.34, 0.34] | 3.8 [3.5, 4.0] | 58.3 [57.2, 59.4]% |

## A. Policies at 16 copies, c = 1 (Table IV with confidence intervals)

| Policy | Apex load (per day) | Never acted | Mean TTR (days) | Peak queue | Apex load cut vs E1 |
|---|---|---|---|---|---|
| E1 conventional | 0.80 [0.78, 0.83] | 26.2% [25.9, 26.4] | 0.22 [0.22, 0.23] | 5.1 [4.7, 5.4] | - |
| E2 capped | 0.02 [0.01, 0.02] | 27.8% [27.5, 28.0] | 0.24 [0.23, 0.24] | 1.0 [0.8, 1.1] | 97.6 [97.0, 98.2]% |
| E3 risk-weighted | 0.49 [0.47, 0.51] | 26.5% [26.2, 26.8] | 0.23 [0.23, 0.23] | 4.0 [3.6, 4.4] | 38.9 [36.9, 41.0]% |
| E4 load-aware | 0.78 [0.76, 0.80] | 26.0% [25.7, 26.2] | 0.22 [0.22, 0.23] | 3.1 [3.0, 3.2] | 3.2 [2.8, 3.7]% |
| E5 random (matched) | 0.38 [0.36, 0.39] | 26.7% [26.4, 27.0] | 0.23 [0.23, 0.23] | 2.9 [2.6, 3.2] | 53.2 [51.8, 54.5]% |

## A. Apex load by institution size (Fig. 1 with confidence intervals), c = 1

| Size | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 1 | 0.02 [0.02, 0.03] | 0.02 [0.01, 0.02] | 0.02 [0.02, 0.03] | 0.02 [0.02, 0.03] | 0.02 [0.02, 0.03] |
| 2 | 0.04 [0.03, 0.04] | 0.02 [0.01, 0.02] | 0.03 [0.02, 0.03] | 0.04 [0.03, 0.04] | 0.03 [0.02, 0.03] |
| 4 | 0.10 [0.08, 0.11] | 0.02 [0.01, 0.02] | 0.06 [0.05, 0.07] | 0.09 [0.08, 0.11] | 0.05 [0.04, 0.06] |
| 8 | 0.28 [0.26, 0.29] | 0.02 [0.01, 0.02] | 0.17 [0.16, 0.19] | 0.28 [0.26, 0.29] | 0.13 [0.12, 0.15] |
| 16 | 0.80 [0.78, 0.83] | 0.02 [0.01, 0.02] | 0.49 [0.47, 0.51] | 0.78 [0.76, 0.80] | 0.38 [0.36, 0.39] |

Superlinearity: apex load at 16 copies relative to 16 x the one-copy load (1.0 = proportional). As a ratio of means: 2.19 [1.80, 2.73] (bootstrap over seeds). Counting only the departments' share, leaving out the Principal's own escalations, which do not grow with size: 13.25 [9.09, 22.36] times (ratio of means, bootstrap over seeds).

## B. Capacity sweep: every recipient at capacity c, 16 copies

Apex load per day:

| c_apex | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 1.61 [1.58, 1.65] | 0.02 [0.01, 0.02] | 0.80 [0.77, 0.82] | 0.85 [0.83, 0.87] | 0.63 [0.61, 0.65] |
| 0.5 | 1.29 [1.26, 1.32] | 0.02 [0.01, 0.02] | 0.67 [0.64, 0.70] | 1.04 [1.02, 1.06] | 0.54 [0.52, 0.55] |
| 1 | 0.80 [0.78, 0.83] | 0.02 [0.01, 0.02] | 0.49 [0.47, 0.51] | 0.78 [0.76, 0.80] | 0.38 [0.36, 0.39] |
| 2 | 0.40 [0.38, 0.42] | 0.02 [0.01, 0.02] | 0.27 [0.25, 0.29] | 0.40 [0.38, 0.42] | 0.21 [0.19, 0.22] |
| 4 | 0.09 [0.08, 0.10] | 0.02 [0.01, 0.02] | 0.07 [0.06, 0.08] | 0.09 [0.08, 0.10] | 0.05 [0.05, 0.06] |

Share of escalated tasks never acted on:

| c_apex | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 57.5% [57.3, 57.7] | 57.4% [57.3, 57.6] | 57.0% [56.8, 57.2] | 56.6% [56.4, 56.8] | 57.0% [56.9, 57.2] |
| 0.5 | 41.0% [40.8, 41.2] | 41.1% [40.9, 41.4] | 40.5% [40.3, 40.7] | 40.0% [39.8, 40.2] | 40.5% [40.3, 40.7] |
| 1 | 26.2% [25.9, 26.4] | 27.8% [27.5, 28.0] | 26.5% [26.2, 26.8] | 26.0% [25.7, 26.2] | 26.7% [26.4, 27.0] |
| 2 | 13.3% [13.1, 13.5] | 14.9% [14.6, 15.1] | 13.8% [13.5, 14.0] | 13.3% [13.1, 13.5] | 14.0% [13.8, 14.2] |
| 4 | 7.6% [7.4, 7.8] | 7.9% [7.7, 8.2] | 7.7% [7.5, 7.9] | 7.6% [7.4, 7.8] | 7.8% [7.5, 8.0] |

## C. Middle-manager sweep: Director at c = 1, HODs and Principal at c_mid, 16 copies

Apex load per day:

| c_mid | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 1.61 [1.58, 1.65] | 0.02 [0.01, 0.02] | 0.80 [0.77, 0.82] | 1.03 [1.01, 1.06] | 0.63 [0.61, 0.65] |
| 0.5 | 1.29 [1.26, 1.32] | 0.02 [0.01, 0.02] | 0.67 [0.64, 0.70] | 1.07 [1.05, 1.10] | 0.54 [0.52, 0.55] |
| 1 | 0.80 [0.78, 0.83] | 0.02 [0.01, 0.02] | 0.49 [0.47, 0.51] | 0.78 [0.76, 0.80] | 0.38 [0.36, 0.39] |
| 2 | 0.40 [0.38, 0.42] | 0.02 [0.01, 0.02] | 0.27 [0.25, 0.29] | 0.40 [0.38, 0.42] | 0.21 [0.19, 0.22] |
| 4 | 0.09 [0.08, 0.10] | 0.02 [0.01, 0.02] | 0.07 [0.06, 0.08] | 0.09 [0.08, 0.10] | 0.05 [0.05, 0.06] |

Share of escalated tasks never acted on:

| c_mid | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 55.2% [55.0, 55.4] | 57.4% [57.3, 57.6] | 55.6% [55.4, 55.8] | 54.6% [54.4, 54.8] | 55.8% [55.7, 56.0] |
| 0.5 | 39.9% [39.6, 40.1] | 41.1% [40.9, 41.4] | 39.8% [39.6, 40.0] | 39.0% [38.7, 39.2] | 40.0% [39.8, 40.2] |
| 1 | 26.2% [25.9, 26.4] | 27.8% [27.5, 28.0] | 26.5% [26.2, 26.8] | 26.0% [25.7, 26.2] | 26.7% [26.4, 27.0] |
| 2 | 13.8% [13.6, 14.1] | 14.9% [14.6, 15.1] | 14.1% [13.8, 14.3] | 13.8% [13.6, 14.1] | 14.2% [14.0, 14.4] |
| 4 | 7.7% [7.5, 7.9] | 7.9% [7.7, 8.2] | 7.8% [7.5, 8.0] | 7.7% [7.5, 7.9] | 7.8% [7.6, 8.1] |

## D. Random-promotion baseline (E5) against risk-weighted (E3)

E5 forwards a random share of escalated tasks equal to the share E3 forwards (its risk >= 0.60), so any difference comes from WHICH tasks are forwarded, not how many.

| Setting | E3 apex load | E5 apex load | E3 minus E5 (paired) | E3 never acted | E5 never acted |
|---|---|---|---|---|---|
| 1 copies, c = 1 | 0.02 [0.02, 0.03] | 0.02 [0.02, 0.03] | -0.00 [-0.00, 0.00] | 15.0% [14.1, 15.8] | 15.0% [14.1, 15.9] |
| 2 copies, c = 1 | 0.03 [0.02, 0.03] | 0.03 [0.02, 0.03] | 0.00 [-0.00, 0.00] | 17.1% [16.4, 17.8] | 17.1% [16.4, 17.8] |
| 4 copies, c = 1 | 0.06 [0.05, 0.07] | 0.05 [0.04, 0.06] | 0.01 [0.00, 0.01] | 20.1% [19.6, 20.5] | 20.2% [19.7, 20.7] |
| 8 copies, c = 1 | 0.17 [0.16, 0.19] | 0.13 [0.12, 0.15] | 0.04 [0.03, 0.05] | 23.5% [23.1, 23.8] | 23.7% [23.3, 24.1] |
| 16 copies, c = 1 | 0.49 [0.47, 0.51] | 0.38 [0.36, 0.39] | 0.11 [0.10, 0.13] | 26.5% [26.2, 26.8] | 26.7% [26.4, 27.0] |

## E. Load-dependent acting probability: does equation (1) predict the curve?

Acting probability q(rho) = exp(-theta * rho), rho = arrivals per day / (people x capacity), with each recipient's capacity mu = c. theta is fitted separately for each capacity, on sizes 1-2 only; sizes 4-16 are out-of-sample predictions. Inputs (escalations starting at each level, share still open after one interval) are measured from the task stream at each size with no one acting (c = 0), so they are the same at both capacities. 'Constant p' keeps the one-copy acting probabilities, so the departments' part of apex load grows in proportion to size and the Principal's own part stays fixed.

### c = 0.5: theta = 0.58

| Size | Replay apex load [95% CI] | Load-dependent p | Error | Constant p | Error |
|---|---|---|---|---|---|
| 1 (fit) | 0.05 [0.05, 0.06] | 0.05 | -13% | 0.05 | +0% |
| 2 (fit) | 0.10 [0.09, 0.11] | 0.11 | +3% | 0.09 | -16% |
| 4 | 0.25 [0.23, 0.26] | 0.27 | +11% | 0.16 | -37% |
| 8 | 0.57 [0.55, 0.59] | 0.63 | +10% | 0.29 | -49% |
| 16 | 1.29 [1.26, 1.32] | 1.30 | +1% | 0.56 | -56% |

Largest error at sizes not used for fitting: 11%. One-copy error: -13% (two copies: +3%).

### c = 1: theta = 0.24

| Size | Replay apex load [95% CI] | Load-dependent p | Error | Constant p | Error |
|---|---|---|---|---|---|
| 1 (fit) | 0.02 [0.02, 0.03] | 0.02 | +5% | 0.02 | +0% |
| 2 (fit) | 0.04 [0.03, 0.04] | 0.04 | +0% | 0.03 | -27% |
| 4 | 0.10 [0.08, 0.11] | 0.08 | -12% | 0.03 | -64% |
| 8 | 0.28 [0.26, 0.29] | 0.24 | -14% | 0.05 | -82% |
| 16 | 0.80 [0.78, 0.83] | 0.73 | -10% | 0.08 | -90% |

Largest error at sizes not used for fitting: 14%. One-copy error: +5% (two copies: +0%).

Measured inputs (mean across seeds, per day at one copy): escalations starting at HOD 1.002, at Principal 0.267, at Director 0.019; share still open after one interval: HOD 0.32, Principal 0.24.
