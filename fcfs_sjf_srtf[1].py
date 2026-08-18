"""
Runs the same JOBS list through three scheduling policies -- FCFS,
non-preemptive SJF, and SRTF -- and prints a waiting/turnaround table for
each plus the averages, so they can be compared directly.

Tie-breaking rule used everywhere below: if two ready jobs are tied on
whatever the algorithm is sorting by, the one with the earlier
arrival_time goes first, and if that's still tied, the one with the
lower job_id (plain string comparison) goes first. This particular job
list never actually produces a tie, but the rule is here anyway.
"""

from jobs import JOBS


def tie_key(job):
    return (job["arrival_time"], job["job_id"])


def print_table(title, records):
    print(f"\n--- {title} ---")
    print(f"{'Job':<8}{'Arrival':>9}{'Burst':>7}{'Start':>7}{'Finish':>8}{'Waiting':>9}{'Turnaround':>12}")
    total_wait = 0
    total_turn = 0
    for r in records:
        print(f"{r['job_id']:<8}{r['arrival_time']:>9}{r['burst_time']:>7}{r['start']:>7}"
              f"{r['finish']:>8}{r['waiting']:>9}{r['turnaround']:>12}")
        total_wait += r["waiting"]
        total_turn += r["turnaround"]
    n = len(records)
    avg_wait = total_wait / n
    avg_turn = total_turn / n
    print(f"Average waiting time:    {avg_wait:.2f}")
    print(f"Average turnaround time: {avg_turn:.2f}")
    return avg_wait, avg_turn


def fcfs(jobs):
    order = sorted(jobs, key=tie_key)
    clock = 0
    records = []
    for job in order:
        start = max(clock, job["arrival_time"])
        finish = start + job["burst_time"]
        waiting = start - job["arrival_time"]
        turnaround = finish - job["arrival_time"]
        records.append({**job, "start": start, "finish": finish,
                         "waiting": waiting, "turnaround": turnaround})
        clock = finish
    return records


def sjf_nonpreemptive(jobs):
    remaining = sorted(jobs, key=tie_key)
    clock = 0
    records = []
    while remaining:
        ready = [j for j in remaining if j["arrival_time"] <= clock]
        if not ready:
            # nothing has arrived yet, jump clock to the next arrival
            clock = min(j["arrival_time"] for j in remaining)
            ready = [j for j in remaining if j["arrival_time"] <= clock]
        # smallest burst time first, ties by arrival then job_id
        pick = min(ready, key=lambda j: (j["burst_time"], j["arrival_time"], j["job_id"]))
        start = max(clock, pick["arrival_time"])
        finish = start + pick["burst_time"]
        waiting = start - pick["arrival_time"]
        turnaround = finish - pick["arrival_time"]
        records.append({**pick, "start": start, "finish": finish,
                         "waiting": waiting, "turnaround": turnaround})
        clock = finish
        remaining.remove(pick)
    records.sort(key=lambda r: r["job_id"])
    return records


def srtf(jobs):
    remaining_time = {j["job_id"]: j["burst_time"] for j in jobs}
    start_time = {}
    finish_time = {}
    clock = 0
    completed = 0
    n = len(jobs)
    by_id = {j["job_id"]: j for j in jobs}

    while completed < n:
        ready = [j for j in jobs if j["arrival_time"] <= clock and remaining_time[j["job_id"]] > 0]
        if not ready:
            clock += 1
            continue
        pick = min(ready, key=lambda j: (remaining_time[j["job_id"]], j["arrival_time"], j["job_id"]))
        pid = pick["job_id"]
        if pid not in start_time:
            start_time[pid] = clock
        remaining_time[pid] -= 1
        clock += 1
        if remaining_time[pid] == 0:
            finish_time[pid] = clock
            completed += 1

    records = []
    for j in jobs:
        pid = j["job_id"]
        waiting = finish_time[pid] - j["arrival_time"] - j["burst_time"]
        turnaround = finish_time[pid] - j["arrival_time"]
        records.append({**j, "start": start_time[pid], "finish": finish_time[pid],
                         "waiting": waiting, "turnaround": turnaround})
    records.sort(key=lambda r: r["job_id"])
    return records


if __name__ == "__main__":
    fcfs_avg_wait, fcfs_avg_turn = print_table("FCFS", fcfs(JOBS))
    sjf_avg_wait, sjf_avg_turn = print_table("Non-preemptive SJF", sjf_nonpreemptive(JOBS))
    srtf_avg_wait, srtf_avg_turn = print_table("SRTF", srtf(JOBS))

    print("\n--- Summary ---")
    print(f"FCFS avg waiting: {fcfs_avg_wait:.2f}")
    print(f"SJF  avg waiting: {sjf_avg_wait:.2f}")
    print(f"SRTF avg waiting: {srtf_avg_wait:.2f}")
    assert srtf_avg_wait < sjf_avg_wait < fcfs_avg_wait, "expected SRTF < SJF < FCFS on this job list"
    print("Ordering check passed: SRTF < SJF < FCFS")
