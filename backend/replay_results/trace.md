# Hour-by-hour trace of three escalated tasks

Replay seed 1, 16 copies (copy j generated from seed 1*100 + j), every recipient at capacity c = 1 per day. Times are simulated clock times in the synthetic history (it ends Sat 31 Oct 23:59). Capacity accrues 1/24 per hour up to max(1, c) = 1; at each hour a recipient with capacity >= 1 acts on the first escalation in its queue. Promotion is checked one interval (24 h) after arrival. 'Position p of n' = place in that recipient's first-in-first-out queue of n unacted escalations. E3 forwards if risk >= 0.6; E4 forwards if the next recipient holds fewer than max(1, 3c) = 3 unacted, else holds and retries hourly; E5 forwards a random share of tasks equal to E3's share.

## Task 1: "Verify marks entry for MA210" (copy 0, task 1265, episode 0)

Assigned to a staff member; deadline Sat 25 Jul 11:30; first escalation one day later (Sun 26 Jul 11:30); submitted by the assignee Thu 30 Jul 05:04. Chain: HOD -> PRINCIPAL -> DIRECTOR. Predicted late-risk 0.63.

### E1 conventional: acted on by DIRECTOR

| Time | Event |
|---|---|
| Sun 26 Jul 11:30 | **arrives at HOD (queue now 2 unacted)** |
| Sun 26 Jul 12:00 to Mon 27 Jul 11:00 (24 h) | waits at HOD: position 1 of 1 (capacity 0.00 to 0.96) |
| Mon 27 Jul 11:30 | **FORWARDED from HOD (E1 forwards)** |
| Mon 27 Jul 11:30 | **arrives at PRINCIPAL (queue now 3 unacted)** |
| Mon 27 Jul 12:00 to Tue 28 Jul 11:00 (24 h) | waits at PRINCIPAL: position 1 of 2 (capacity 0.00 to 0.96) |
| Tue 28 Jul 11:30 | **FORWARDED from PRINCIPAL (E1 forwards)** |
| Tue 28 Jul 11:30 | **arrives at DIRECTOR (queue now 1 unacted)** |
| Tue 28 Jul 12:00 | **ACTED ON by DIRECTOR** |

### E2 capped: acted on by HOD

| Time | Event |
|---|---|
| Sun 26 Jul 11:30 | **arrives at HOD (queue now 2 unacted)** |
| Sun 26 Jul 12:00 to Mon 27 Jul 11:00 (24 h) | waits at HOD: position 1 of 1 (capacity 0.00 to 0.96) |
| Mon 27 Jul 11:30 | **stays at HOD (E2 never forwards beyond the immediate superior)** |
| Mon 27 Jul 12:00 | **ACTED ON by HOD** |

### E3 risk-weighted: acted on by DIRECTOR

| Time | Event |
|---|---|
| Sun 26 Jul 11:30 | **arrives at HOD (queue now 2 unacted)** |
| Sun 26 Jul 12:00 to Mon 27 Jul 11:00 (24 h) | waits at HOD: position 1 of 1 (capacity 0.00 to 0.96) |
| Mon 27 Jul 11:30 | **FORWARDED from HOD (risk 0.63 >= 0.6)** |
| Mon 27 Jul 11:30 | **arrives at PRINCIPAL (queue now 3 unacted)** |
| Mon 27 Jul 12:00 to Mon 27 Jul 13:00 (2 h) | waits at PRINCIPAL: position 2 of 3 (capacity 0.00 to 0.04) |
| Mon 27 Jul 14:00 to Tue 28 Jul 11:00 (22 h) | waits at PRINCIPAL: position 1 of 2 (capacity 0.08 to 0.96) |
| Tue 28 Jul 11:30 | **FORWARDED from PRINCIPAL (risk 0.63 >= 0.6)** |
| Tue 28 Jul 11:30 | **arrives at DIRECTOR (queue now 1 unacted)** |
| Tue 28 Jul 12:00 to Tue 28 Jul 13:00 (2 h) | waits at DIRECTOR: position 1 of 2 (capacity 0.92 to 0.96) |
| Tue 28 Jul 14:00 | **ACTED ON by DIRECTOR** |

### E4 load-aware: acted on by DIRECTOR

| Time | Event |
|---|---|
| Sun 26 Jul 11:30 | **arrives at HOD (queue now 2 unacted)** |
| Sun 26 Jul 12:00 to Mon 27 Jul 11:00 (24 h) | waits at HOD: position 1 of 1 (capacity 0.00 to 0.96) |
| Mon 27 Jul 11:30 | **FORWARDED from HOD (next recipient holds 2 unacted, bound 3)** |
| Mon 27 Jul 11:30 | **arrives at PRINCIPAL (queue now 3 unacted)** |
| Mon 27 Jul 12:00 to Tue 28 Jul 11:00 (24 h) | waits at PRINCIPAL: position 1 of 1 (capacity 0.00 to 0.96) |
| Tue 28 Jul 11:30 | **FORWARDED from PRINCIPAL (next recipient holds 0 unacted, bound 3)** |
| Tue 28 Jul 11:30 | **arrives at DIRECTOR (queue now 1 unacted)** |
| Tue 28 Jul 12:00 | **ACTED ON by DIRECTOR** |

### E5 random (matched): acted on by DIRECTOR

| Time | Event |
|---|---|
| Sun 26 Jul 11:30 | **arrives at HOD (queue now 2 unacted)** |
| Sun 26 Jul 12:00 to Mon 27 Jul 11:00 (24 h) | waits at HOD: position 1 of 1 (capacity 0.00 to 0.96) |
| Mon 27 Jul 11:30 | **FORWARDED from HOD (random draw forward (share 0.37))** |
| Mon 27 Jul 11:30 | **arrives at PRINCIPAL (queue now 3 unacted)** |
| Mon 27 Jul 12:00 to Mon 27 Jul 15:00 (4 h) | waits at PRINCIPAL: position 2 of 3 (capacity 0.00 to 0.12) |
| Mon 27 Jul 16:00 to Tue 28 Jul 11:00 (20 h) | waits at PRINCIPAL: position 1 of 2 (capacity 0.17 to 0.96) |
| Tue 28 Jul 11:30 | **FORWARDED from PRINCIPAL (random draw forward (share 0.37))** |
| Tue 28 Jul 11:30 | **arrives at DIRECTOR (queue now 1 unacted)** |
| Tue 28 Jul 12:00 | **ACTED ON by DIRECTOR** |

## Task 2: "Conduct remedial class for CS204" (copy 0, task 1028, episode 0)

Assigned to a staff member; deadline Tue 14 Jul 11:30; first escalation one day later (Wed 15 Jul 11:30); submitted by the assignee Fri 17 Jul 13:16. Chain: HOD -> PRINCIPAL -> DIRECTOR. Predicted late-risk 0.81.

### E1 conventional: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 12:00 | **ACTED ON by HOD** |

### E2 capped: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 12:00 | **ACTED ON by HOD** |

### E3 risk-weighted: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 12:00 | **ACTED ON by HOD** |

### E4 load-aware: acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 12:00 | **ACTED ON by HOD** |

### E5 random (matched): acted on by HOD

| Time | Event |
|---|---|
| Wed 15 Jul 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 15 Jul 12:00 | **ACTED ON by HOD** |

## Task 3: "Update course file for MA210" (copy 0, task 1468, episode 0)

Assigned to a staff member; deadline Tue 18 Aug 11:30; first escalation one day later (Wed 19 Aug 11:30); submitted by the assignee Wed 19 Aug 11:58. Chain: HOD -> PRINCIPAL -> DIRECTOR. Predicted late-risk 0.66.

### E1 conventional: submitted

| Time | Event |
|---|---|
| Wed 19 Aug 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 19 Aug 11:58 | **ends: task submitted (never acted on)** |

### E2 capped: submitted

| Time | Event |
|---|---|
| Wed 19 Aug 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 19 Aug 11:58 | **ends: task submitted (never acted on)** |

### E3 risk-weighted: submitted

| Time | Event |
|---|---|
| Wed 19 Aug 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 19 Aug 11:58 | **ends: task submitted (never acted on)** |

### E4 load-aware: submitted

| Time | Event |
|---|---|
| Wed 19 Aug 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 19 Aug 11:58 | **ends: task submitted (never acted on)** |

### E5 random (matched): submitted

| Time | Event |
|---|---|
| Wed 19 Aug 11:30 | **arrives at HOD (queue now 1 unacted)** |
| Wed 19 Aug 11:58 | **ends: task submitted (never acted on)** |
