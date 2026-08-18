"""
Non-preemptive priority scheduling, run twice on the same JOBS list:
once as plain priority (a job's effective priority is just its fixed
priority) and once with aging (a job that's been sitting in the ready
queue gets its effective priority number nudged down over time so it
doesn't starve).

At every dispatch decision we look at whichever jobs have arrived and
not run yet, work out each one's effective priority *at that instant*,
and pick the lowest number (lower number = higher priority). Ties go to
earlier arrival_time, then lower job_id.

Aging formula for a ready job at the moment of a dispatch decision:
    effective_priority = max(1, priority - (ticks waited) // 3)
where "ticks waited" is how long it's been sitting ready, i.e.
current_clock - arrival_time.
"""

from jobs import JOBS


def tie_key(job):
    return (job["arrival_time"], job["job_id"])


def run_priority(jobs, use_aging):
    remaining = sorted(jobs, key=tie_key)
    clock = 0
    records = []

    while remaining:
        ready = [j for j in remaining if j["arrival_time"] <= clock]
        if not ready:
            clock = min(j["arrival_time"] for j in remaining)
            ready = [j for j in remaining if j["arrival_time"] <= clock]

        def eff_priority(j):
            if not use_aging:
                return j["priority"]
            waited = clock - j["arrival_time"]
            return max(1, j["priority"] - waited // 3)

        pick = min(ready, key=lambda j: (eff_priority(j), j["arrival_time"], j["job_id"]))
        start = clock
        finish = start + pick["burst_time"]
        waiting = start - pick["arrival_time"]
        turnaround = finish - pick["arrival_time"]
        records.append({**pick, "start": start, "finish": finish,
                         "waiting": waiting, "turnaround": turnaround})
        clock = finish
        remaining.remove(pick)

    records.sort(key=lambda r: r["job_id"])
    return records


def print_table(title, records):
    print(f"\n--- Priority scheduling ({title}) ---")
    print(f"{'Job':<8}{'Arrival':>9}{'Burst':>7}{'Priority':>9}{'Start':>7}{'Waiting':>9}")
    for r in records:
        print(f"{r['job_id']:<8}{r['arrival_time']:>9}{r['burst_time']:>7}{r['priority']:>9}"
              f"{r['start']:>7}{r['waiting']:>9}")
    longest = max(records, key=lambda r: r["waiting"])
    print(f"Longest-waiting job: {longest['job_id']} (waited {longest['waiting']})")
    return longest


if __name__ == "__main__":
    no_aging = run_priority(JOBS, use_aging=False)
    aging = run_priority(JOBS, use_aging=True)

    longest_no_aging = print_table("no aging", no_aging)
    longest_aging = print_table("with aging", aging)

    wait_no_aging = {r["job_id"]: r["waiting"] for r in no_aging}
    wait_aging = {r["job_id"]: r["waiting"] for r in aging}

    print("\n--- Check ---")
    print(f"No-aging longest wait: {longest_no_aging['job_id']}")
    print(f"Aging longest wait:    {longest_aging['job_id']}")
    print(f"Z3-J02 wait, no aging: {wait_no_aging['Z3-J02']}")
    print(f"Z3-J02 wait, aging:    {wait_aging['Z3-J02']}")
    assert longest_no_aging["job_id"] == "Z3-J02"
    assert longest_aging["job_id"] != "Z3-J02"
    assert wait_aging["Z3-J02"] < wait_no_aging["Z3-J02"]
    print("All checks passed.")
