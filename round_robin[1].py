"""
Round Robin at two different quantum sizes, run back to back on the same
JOBS list so the context-switch counts can be compared directly.

Context switching itself is free in this simulation (zero cost) -- we're
only counting how many times the *identity* of the running job changes
between one dispatch slice and the next, as a stand-in for how much
switching a real OS (where switching is NOT free) would have had to do.

Boundary rule: if a job's quantum runs out at the exact same tick a new
job shows up, the new arrival gets added to the ready queue first, and
the just-expired job goes to the back of the queue after it.
"""

from collections import deque
from jobs import JOBS


def tie_key(job):
    return (job["arrival_time"], job["job_id"])


def round_robin(jobs, quantum):
    remaining_bt = {j["job_id"]: j["burst_time"] for j in jobs}
    arrival = {j["job_id"]: j["arrival_time"] for j in jobs}
    burst = {j["job_id"]: j["burst_time"] for j in jobs}
    not_arrived = sorted(jobs, key=tie_key)  # jobs not yet placed in the ready queue
    finish_time = {}

    queue = deque()
    clock = 0

    def pull_arrivals(up_to_time):
        # move any job whose arrival_time <= up_to_time into the ready queue,
        # in arrival order (tie-broken by job_id), and remove it from not_arrived
        nonlocal not_arrived
        due = [j for j in not_arrived if j["arrival_time"] <= up_to_time]
        due.sort(key=tie_key)
        for j in due:
            queue.append(j["job_id"])
        not_arrived = [j for j in not_arrived if j["arrival_time"] > up_to_time]

    pull_arrivals(0)

    slices = []  # job_id run in each dispatch slice, in order
    while queue or not_arrived:
        if not queue:
            # CPU idle, jump straight to the next arrival
            clock = not_arrived[0]["arrival_time"]
            pull_arrivals(clock)
            continue

        pid = queue.popleft()
        run_for = min(quantum, remaining_bt[pid])
        clock += run_for
        remaining_bt[pid] -= run_for
        slices.append(pid)

        # new arrivals at this exact tick join the queue before the
        # just-expired job goes back on it
        pull_arrivals(clock)

        if remaining_bt[pid] > 0:
            queue.append(pid)
        else:
            finish_time[pid] = clock

    records = []
    for j in jobs:
        pid = j["job_id"]
        turnaround = finish_time[pid] - arrival[pid]
        waiting = turnaround - burst[pid]
        records.append({**j, "finish": finish_time[pid], "waiting": waiting, "turnaround": turnaround})
    records.sort(key=lambda r: r["job_id"])

    switches = sum(1 for a, b in zip(slices, slices[1:]) if a != b)
    return records, slices, switches


def print_table(title, records, slices, switches):
    print(f"\n--- Round Robin, quantum={title} ---")
    print(f"{'Job':<8}{'Arrival':>9}{'Burst':>7}{'Finish':>8}{'Waiting':>9}{'Turnaround':>12}")
    total_wait = 0
    total_turn = 0
    for r in records:
        print(f"{r['job_id']:<8}{r['arrival_time']:>9}{r['burst_time']:>7}{r['finish']:>8}"
              f"{r['waiting']:>9}{r['turnaround']:>12}")
        total_wait += r["waiting"]
        total_turn += r["turnaround"]
    n = len(records)
    print(f"Average waiting time:    {total_wait / n:.2f}")
    print(f"Average turnaround time: {total_turn / n:.2f}")
    print(f"Dispatch slices: {len(slices)}  ->  {slices}")
    print(f"Context switches: {switches}")
    return total_wait / n, total_turn / n


if __name__ == "__main__":
    for q in (3, 6):
        records, slices, switches = round_robin(JOBS, q)
        print_table(q, records, slices, switches)
