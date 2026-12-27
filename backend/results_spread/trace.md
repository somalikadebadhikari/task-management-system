# Hour-by-hour trace of three escalated tasks

Replay seed 1, 16 copies (copy j generated from seed 1*100 + j), every recipient at capacity c = 1 per day. Times are simulated clock times in the synthetic history (it ends Sat 31 Oct 23:59). Capacity accrues 1/24 per hour up to max(1, c) = 1; at each hour a recipient with capacity >= 1 acts on the first escalation in its queue. Promotion is checked one interval (24 h) after arrival. 'Position p of n' = place in that recipient's first-in-first-out queue of n unacted escalations. E3 forwards if risk >= 0.6; E4 forwards if the next recipient holds fewer than max(1, 3c) = 3 unacted, else holds and retries hourly; E5 forwards a random share of tasks equal to E3's share.

## Task 1: "Conduct remedial class for CS204" (copy 0, task 1028, episode 0)

Assigned to a staff member; deadline Tue 14 Jul 11:30; first escalation one day later (Wed 15 Jul 09:47); submitted by the assignee Fri 17 Jul 11:34. Chain: HOD -> PRINCIPAL -> DIRECTOR. Predicted late-risk 0.81.

### E1 conventional: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 09:47 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 10:00 to Wed 15 Jul 11:00 (2 h) | waits at HOD: position 1 of 1 (capacity 0.75 to 0.79) |
| Wed 15 Jul 12:00 to Wed 15 Jul 15:00 (4 h) | waits at HOD: position 1 of 2 (capacity 0.83 to 0.96) |
| Wed 15 Jul 16:00 | **ACTED ON by HOD** |

### E2 capped: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 09:47 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 10:00 to Wed 15 Jul 11:00 (2 h) | waits at HOD: position 1 of 1 (capacity 0.75 to 0.79) |
| Wed 15 Jul 12:00 to Wed 15 Jul 15:00 (4 h) | waits at HOD: position 1 of 2 (capacity 0.83 to 0.96) |
| Wed 15 Jul 16:00 | **ACTED ON by HOD** |

### E3 risk-weighted: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 09:47 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 10:00 to Wed 15 Jul 11:00 (2 h) | waits at HOD: position 1 of 1 (capacity 0.75 to 0.79) |
| Wed 15 Jul 12:00 to Wed 15 Jul 15:00 (4 h) | waits at HOD: position 1 of 2 (capacity 0.83 to 0.96) |
| Wed 15 Jul 16:00 | **ACTED ON by HOD** |

### E4 load-aware: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 09:47 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 10:00 to Wed 15 Jul 11:00 (2 h) | waits at HOD: position 1 of 1 (capacity 0.75 to 0.79) |
| Wed 15 Jul 12:00 to Wed 15 Jul 15:00 (4 h) | waits at HOD: position 1 of 2 (capacity 0.83 to 0.96) |
| Wed 15 Jul 16:00 | **ACTED ON by HOD** |

### E5 random (matched): acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 09:47 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 10:00 to Wed 15 Jul 11:00 (2 h) | waits at HOD: position 1 of 1 (capacity 0.75 to 0.79) |
| Wed 15 Jul 12:00 to Wed 15 Jul 15:00 (4 h) | waits at HOD: position 1 of 2 (capacity 0.83 to 0.96) |
| Wed 15 Jul 16:00 | **ACTED ON by HOD** |

## Task 2: "Set question bank for MA102" (copy 0, task 658, episode 0)

Assigned to a staff member; deadline Thu 25 Jun 11:30; first escalation one day later (Fri 26 Jun 16:00); submitted by the assignee Fri 26 Jun 22:32. Chain: HOD -> PRINCIPAL -> DIRECTOR. Predicted late-risk 0.61.

### E1 conventional: submitted

| Time | Event |
|---|---|
| Fri 26 Jun 16:00 | **arrives at HOD (queue now 1 unacted)** |
| Fri 26 Jun 17:00 to Fri 26 Jun 22:00 (6 h) | waits at HOD: position 1 of 1 (capacity 0.17 to 0.38) |
| Fri 26 Jun 22:32 | **ends: task submitted (never acted on)** |

### E2 capped: submitted

| Time | Event |
|---|---|
| Fri 26 Jun 16:00 | **arrives at HOD (queue now 1 unacted)** |
| Fri 26 Jun 17:00 to Fri 26 Jun 22:00 (6 h) | waits at HOD: position 1 of 1 (capacity 0.17 to 0.38) |
| Fri 26 Jun 22:32 | **ends: task submitted (never acted on)** |

### E3 risk-weighted: submitted

| Time | Event |
|---|---|
| Fri 26 Jun 16:00 | **arrives at HOD (queue now 1 unacted)** |
| Fri 26 Jun 17:00 to Fri 26 Jun 22:00 (6 h) | waits at HOD: position 1 of 1 (capacity 0.17 to 0.38) |
| Fri 26 Jun 22:32 | **ends: task submitted (never acted on)** |

### E4 load-aware: submitted

| Time | Event |
|---|---|
| Fri 26 Jun 16:00 | **arrives at HOD (queue now 1 unacted)** |
| Fri 26 Jun 17:00 to Fri 26 Jun 22:00 (6 h) | waits at HOD: position 1 of 1 (capacity 0.17 to 0.38) |
| Fri 26 Jun 22:32 | **ends: task submitted (never acted on)** |

### E5 random (matched): submitted

| Time | Event |
|---|---|
| Fri 26 Jun 16:00 | **arrives at HOD (queue now 1 unacted)** |
| Fri 26 Jun 17:00 to Fri 26 Jun 22:00 (6 h) | waits at HOD: position 1 of 1 (capacity 0.17 to 0.38) |
| Fri 26 Jun 22:32 | **ends: task submitted (never acted on)** |
