# Zone Job-Scheduler & Deadlock-Safety Engine

Part 1 of the assignment: a fixed set of 8 sensor-processing jobs run
through several CPU scheduling algorithms, a race-condition demo fixed
with Peterson's Algorithm, a Banker's Algorithm deadlock-avoidance
check, and a small paging/segmentation address translator.

Part 2 — the cloud/security/IoT deployment blueprint covering Tasks
9-14, built around Part 1's engine as the fixed compute core — lives at
[`docs/architecture_blueprint.md`](docs/architecture_blueprint.md).

## Files

| File | What it does |
|---|---|
| `jobs.py` | The fixed 8-job list. Every other script imports this, nothing re-types it. |
| `fcfs_sjf_srtf.py` | FCFS, non-preemptive SJF, and SRTF, with a waiting/turnaround table for each. |
| `round_robin.py` | Round Robin at quantum 3 and quantum 6, with context-switch counts. |
| `priority_scheduling.py` | Priority scheduling, with and without aging. |
| `peterson.py` | The Zone-B credit-counter race condition, unsynchronized vs. Peterson's-Algorithm-protected. |
| `bankers.py` | Banker's Algorithm safety check plus the two hypothetical requests. |
| `memory_translator.py` | Paging and segmentation address translation, including the fault cases. |

## Running it

Nothing here needs a virtual environment or third-party packages, just
plain Python 3:

```bash
python3 fcfs_sjf_srtf.py
python3 round_robin.py
python3 priority_scheduling.py
python3 peterson.py
python3 bankers.py
python3 memory_translator.py
```

Each script prints its own table(s) straight to stdout, and
`fcfs_sjf_srtf.py` / `priority_scheduling.py` also assert their own
correctness conditions (ordering of averages, which job ends up
longest-waiting) so a broken change fails loudly instead of silently.

## Task 8 — which algorithm would I actually run in production?

Measured numbers, all from this exact job list:

| Algorithm | Avg waiting | Avg turnaround | Other notes |
|---|---|---|---|
| FCFS | 17.12 | 22.62 | — |
| Non-preemptive SJF | 13.00 | 18.50 | — |
| SRTF | **11.50** | **17.00** | — |
| Round Robin, q=3 | 22.62 | 28.12 | 16 context switches over 17 slices |
| Round Robin, q=6 | 20.38 | 25.88 | 10 context switches over 11 slices |
| Priority, no aging | 14.125 | — | longest wait: Z3-J02 at 33 ticks |
| Priority, with aging | 17.125 | — | longest wait: Z2-J03 at 29 ticks |

**Pick: the SJF/SRTF family (specifically SRTF).** It has the lowest
average waiting time of everything tested, 11.50, and the lowest
average turnaround, 17.00. Zone-controller jobs are short bursts of
sensor processing where responsiveness matters, and SRTF is what gets
jobs off the queue fastest on average.

Why not the other three:

- **FCFS** — average waiting time of 17.12 is 49% higher than SRTF's
  11.50. A single long job like Z2-J01 (burst 9) sitting at the front
  of the queue drags out everything behind it (the classic convoy
  effect), which is exactly what happens here.
- **Round Robin** — even the *better* of the two quanta tested (q=6)
  only gets average waiting down to 20.38, still worse than SRTF's
  11.50, and it pays for that with real context-switch overhead: 16
  switches at q=3 versus SRTF's single preemption pattern driven purely
  by remaining time, not a fixed clock tick.
- **Priority scheduling** — the no-aging run's average waiting (14.125)
  is closer to SRTF but still 23% higher, and it starves low-priority
  jobs badly: Z3-J02 waits 33 ticks with no aging. Turning aging on
  fixes the starvation (Z3-J02's wait drops to 23) but *raises* the
  overall average to 17.125, trading fairness for throughput in a way
  SRTF doesn't have to.
