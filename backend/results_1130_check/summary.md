# Replay robustness results (30 seeds: 1-30)

Means with 95% confidence intervals across seeds (t-distribution). For replay seed s, copy j of the five departments is generated from seed s*100 + j (its own people, tendencies and 3,000 tasks, with its own E3 risk model); a size-k institution is copies 0..k-1 under one Principal and one Director. The Principal's own tasks come from copy 0 only.

History escalations of copy 0 per seed (c = 0): mean 315, range 263-358.

## A. Policies at 16 copies, c = 0.5 (Table IV with confidence intervals)

| Policy | Apex load (per day) | Never acted | Mean TTR (days) | Peak queue | Apex load cut vs E1 |
|---|---|---|---|---|---|
| E1 conventional | 1.41 [1.38, 1.44] | 41.3% [41.1, 41.6] | 0.34 [0.34, 0.35] | 8.3 [7.9, 8.6] | - |
| E2 capped | 0.02 [0.01, 0.02] | 40.9% [40.7, 41.1] | 0.34 [0.34, 0.35] | 1.0 [0.9, 1.2] | 98.6 [98.3, 99.0]% |
| E3 risk-weighted | 0.74 [0.72, 0.77] | 40.3% [40.1, 40.5] | 0.34 [0.33, 0.34] | 5.7 [5.3, 6.1] | 47.5 [46.0, 49.1]% |
| E4 load-aware | 1.06 [1.04, 1.08] | 39.7% [39.5, 39.9] | 0.33 [0.33, 0.34] | 2.3 [2.1, 2.5] | 24.9 [23.9, 26.0]% |
| E5 random (matched) | 0.59 [0.57, 0.60] | 40.4% [40.2, 40.6] | 0.34 [0.34, 0.34] | 4.1 [3.9, 4.4] | 58.6 [57.6, 59.5]% |

## A. Policies at 16 copies, c = 1 (Table IV with confidence intervals)

| Policy | Apex load (per day) | Never acted | Mean TTR (days) | Peak queue | Apex load cut vs E1 |
|---|---|---|---|---|---|
| E1 conventional | 1.05 [1.02, 1.08] | 26.9% [26.7, 27.2] | 0.23 [0.23, 0.23] | 7.2 [6.9, 7.5] | - |
| E2 capped | 0.02 [0.01, 0.02] | 27.5% [27.3, 27.7] | 0.23 [0.23, 0.24] | 1.0 [0.9, 1.1] | 98.2 [97.7, 98.6]% |
| E3 risk-weighted | 0.62 [0.60, 0.64] | 26.5% [26.2, 26.7] | 0.23 [0.22, 0.23] | 5.1 [4.7, 5.4] | 40.7 [39.1, 42.4]% |
| E4 load-aware | 0.91 [0.89, 0.94] | 25.6% [25.3, 25.8] | 0.22 [0.22, 0.22] | 3.1 [3.0, 3.2] | 13.2 [12.3, 14.1]% |
| E5 random (matched) | 0.47 [0.46, 0.49] | 26.7% [26.5, 27.0] | 0.23 [0.23, 0.23] | 4.1 [3.8, 4.4] | 54.8 [53.4, 56.1]% |

## A. Apex load by institution size (Fig. 1 with confidence intervals), c = 1

| Size | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 1 | 0.03 [0.02, 0.04] | 0.02 [0.01, 0.02] | 0.03 [0.02, 0.03] | 0.03 [0.02, 0.04] | 0.02 [0.02, 0.03] |
| 2 | 0.06 [0.05, 0.07] | 0.02 [0.01, 0.02] | 0.04 [0.04, 0.05] | 0.06 [0.05, 0.07] | 0.04 [0.03, 0.04] |
| 4 | 0.16 [0.15, 0.18] | 0.02 [0.01, 0.02] | 0.10 [0.09, 0.12] | 0.16 [0.14, 0.17] | 0.08 [0.07, 0.09] |
| 8 | 0.42 [0.40, 0.43] | 0.02 [0.01, 0.02] | 0.25 [0.24, 0.27] | 0.38 [0.37, 0.39] | 0.19 [0.18, 0.20] |
| 16 | 1.05 [1.02, 1.08] | 0.02 [0.01, 0.02] | 0.62 [0.60, 0.64] | 0.91 [0.89, 0.94] | 0.47 [0.46, 0.49] |

Superlinearity: apex load at 16 copies relative to 16 x the one-copy load (1.0 = proportional). As a ratio of means: 2.22 [1.85, 2.73] (bootstrap over seeds). Counting only the departments' share, leaving out the Principal's own escalations, which do not grow with size: 6.21 [4.66, 8.96] times (ratio of means, bootstrap over seeds).

## B. Capacity sweep: every recipient at capacity c, 16 copies

Apex load per day:

| c_apex | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 1.69 [1.66, 1.73] | 0.02 [0.01, 0.02] | 0.83 [0.81, 0.86] | 0.82 [0.80, 0.85] | 0.67 [0.64, 0.69] |
| 0.5 | 1.41 [1.38, 1.44] | 0.02 [0.01, 0.02] | 0.74 [0.72, 0.77] | 1.06 [1.04, 1.08] | 0.59 [0.57, 0.60] |
| 1 | 1.05 [1.02, 1.08] | 0.02 [0.01, 0.02] | 0.62 [0.60, 0.64] | 0.91 [0.89, 0.94] | 0.47 [0.46, 0.49] |
| 2 | 0.54 [0.52, 0.56] | 0.02 [0.01, 0.02] | 0.35 [0.33, 0.37] | 0.54 [0.52, 0.56] | 0.27 [0.25, 0.28] |
| 4 | 0.14 [0.13, 0.16] | 0.02 [0.01, 0.02] | 0.10 [0.09, 0.12] | 0.14 [0.13, 0.16] | 0.08 [0.07, 0.08] |

Share of escalated tasks never acted on:

| c_apex | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 57.8% [57.6, 57.9] | 57.3% [57.1, 57.5] | 57.0% [56.8, 57.2] | 56.4% [56.3, 56.6] | 57.0% [56.8, 57.2] |
| 0.5 | 41.3% [41.1, 41.6] | 40.9% [40.7, 41.1] | 40.3% [40.1, 40.5] | 39.7% [39.5, 39.9] | 40.4% [40.2, 40.6] |
| 1 | 26.9% [26.7, 27.2] | 27.5% [27.3, 27.7] | 26.5% [26.2, 26.7] | 25.6% [25.3, 25.8] | 26.7% [26.5, 27.0] |
| 2 | 13.1% [12.8, 13.3] | 15.0% [14.8, 15.3] | 13.7% [13.4, 13.9] | 13.0% [12.8, 13.2] | 14.0% [13.7, 14.2] |
| 4 | 7.6% [7.4, 7.8] | 8.1% [7.9, 8.4] | 7.7% [7.5, 8.0] | 7.6% [7.4, 7.8] | 7.9% [7.6, 8.1] |

## C. Middle-manager sweep: Director at c = 1, HODs and Principal at c_mid, 16 copies

Apex load per day:

| c_mid | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 1.69 [1.66, 1.73] | 0.02 [0.01, 0.02] | 0.83 [0.81, 0.86] | 1.02 [1.00, 1.04] | 0.67 [0.64, 0.69] |
| 0.5 | 1.41 [1.38, 1.44] | 0.02 [0.01, 0.02] | 0.74 [0.72, 0.77] | 1.10 [1.08, 1.12] | 0.59 [0.57, 0.60] |
| 1 | 1.05 [1.02, 1.08] | 0.02 [0.01, 0.02] | 0.62 [0.60, 0.64] | 0.91 [0.89, 0.94] | 0.47 [0.46, 0.49] |
| 2 | 0.54 [0.52, 0.56] | 0.02 [0.01, 0.02] | 0.35 [0.33, 0.37] | 0.54 [0.52, 0.56] | 0.27 [0.25, 0.28] |
| 4 | 0.14 [0.13, 0.16] | 0.02 [0.01, 0.02] | 0.10 [0.09, 0.12] | 0.14 [0.13, 0.16] | 0.08 [0.07, 0.08] |

Share of escalated tasks never acted on:

| c_mid | E1 conventional | E2 capped | E3 risk-weighted | E4 load-aware | E5 random (matched) |
|---|---|---|---|---|---|
| 0.25 | 55.3% [55.2, 55.5] | 57.3% [57.1, 57.5] | 55.5% [55.3, 55.7] | 54.4% [54.2, 54.6] | 55.7% [55.6, 55.9] |
| 0.5 | 40.0% [39.8, 40.3] | 40.9% [40.6, 41.1] | 39.6% [39.4, 39.8] | 38.5% [38.3, 38.7] | 39.8% [39.6, 40.0] |
| 1 | 26.9% [26.7, 27.2] | 27.5% [27.3, 27.7] | 26.5% [26.2, 26.7] | 25.6% [25.3, 25.8] | 26.7% [26.5, 27.0] |
| 2 | 13.7% [13.5, 14.0] | 15.1% [14.8, 15.3] | 14.1% [13.8, 14.3] | 13.7% [13.5, 14.0] | 14.2% [14.0, 14.5] |
| 4 | 7.8% [7.6, 8.0] | 8.1% [7.9, 8.4] | 7.9% [7.6, 8.1] | 7.8% [7.6, 8.0] | 7.9% [7.7, 8.2] |

## D. Random-promotion baseline (E5) against risk-weighted (E3)

E5 forwards a random share of escalated tasks equal to the share E3 forwards (its risk >= 0.60), so any difference comes from WHICH tasks are forwarded, not how many.

| Setting | E3 apex load | E5 apex load | E3 minus E5 (paired) | E3 never acted | E5 never acted |
|---|---|---|---|---|---|
| 1 copies, c = 1 | 0.03 [0.02, 0.03] | 0.02 [0.02, 0.03] | 0.00 [0.00, 0.00] | 14.6% [13.7, 15.5] | 14.7% [13.8, 15.5] |
| 2 copies, c = 1 | 0.04 [0.04, 0.05] | 0.04 [0.03, 0.04] | 0.01 [0.00, 0.01] | 16.8% [16.1, 17.5] | 16.9% [16.1, 17.7] |
| 4 copies, c = 1 | 0.10 [0.09, 0.12] | 0.08 [0.07, 0.09] | 0.02 [0.01, 0.03] | 19.7% [19.2, 20.1] | 19.9% [19.5, 20.4] |
| 8 copies, c = 1 | 0.25 [0.24, 0.27] | 0.19 [0.18, 0.20] | 0.06 [0.05, 0.08] | 23.3% [23.0, 23.6] | 23.6% [23.2, 23.9] |
| 16 copies, c = 1 | 0.62 [0.60, 0.64] | 0.47 [0.46, 0.49] | 0.15 [0.13, 0.17] | 26.5% [26.2, 26.7] | 26.7% [26.5, 27.0] |

## E. Load-dependent acting probability: does equation (1) predict the curve?

Acting probability q(rho) = exp(-theta * rho), rho = arrivals per day / (people x capacity), with each recipient's capacity mu = c. theta is fitted separately for each capacity, on sizes 1-2 only; sizes 4-16 are out-of-sample predictions. Inputs (escalations starting at each level, share still open after one interval) are measured from the task stream at each size with no one acting (c = 0), so they are the same at both capacities. 'Constant p' keeps the one-copy acting probabilities, so the departments' part of apex load grows in proportion to size and the Principal's own part stays fixed.

### c = 0.5: theta = 0.74

| Size | Replay apex load [95% CI] | Load-dependent p | Error | Constant p | Error |
|---|---|---|---|---|---|
| 1 (fit) | 0.06 [0.05, 0.07] | 0.05 | -7% | 0.06 | +0% |
| 2 (fit) | 0.13 [0.12, 0.14] | 0.13 | +1% | 0.10 | -23% |
| 4 | 0.30 [0.28, 0.31] | 0.32 | +7% | 0.18 | -40% |
| 8 | 0.64 [0.62, 0.66] | 0.68 | +6% | 0.33 | -48% |
| 16 | 1.41 [1.38, 1.44] | 1.36 | -3% | 0.65 | -54% |

Largest error at sizes not used for fitting: 7%. One-copy error: -7% (two copies: +1%).

### c = 1: theta = 0.58

| Size | Replay apex load [95% CI] | Load-dependent p | Error | Constant p | Error |
|---|---|---|---|---|---|
| 1 (fit) | 0.03 [0.02, 0.04] | 0.03 | +7% | 0.03 | +0% |
| 2 (fit) | 0.06 [0.05, 0.07] | 0.06 | -1% | 0.04 | -37% |
| 4 | 0.16 [0.15, 0.18] | 0.17 | +1% | 0.06 | -63% |
| 8 | 0.42 [0.40, 0.43] | 0.45 | +8% | 0.10 | -75% |
| 16 | 1.05 [1.02, 1.08] | 1.10 | +5% | 0.19 | -82% |

Largest error at sizes not used for fitting: 8%. One-copy error: +7% (two copies: -1%).

Measured inputs (mean across seeds, per day at one copy): escalations starting at HOD 1.002, at Principal 0.267, at Director 0.019; share still open after one interval: HOD 0.32, Principal 0.24.
