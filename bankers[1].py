"""
Banker's Algorithm over 4 zone-controller processes and 3 resource types
(R0 = compute slots, R1 = network channels, R2 = storage buffers).

We compute Need = Max - Allocation, run the standard safety algorithm on
the starting state, then check two hypothetical requests -- each one
evaluated fresh against the *original* state, not against each other.
"""

AVAILABLE = [3, 3, 2]
MAX_NEED = {"P0": [7, 5, 3], "P1": [3, 2, 2], "P2": [9, 0, 2], "P3": [2, 2, 2]}
ALLOCATION = {"P0": [0, 1, 0], "P1": [2, 0, 0], "P2": [3, 0, 2], "P3": [2, 1, 1]}

PROCESSES = ["P0", "P1", "P2", "P3"]


def compute_need(max_need, allocation):
    return {p: [max_need[p][i] - allocation[p][i] for i in range(len(AVAILABLE))] for p in PROCESSES}


def fits(request, limit):
    return all(request[i] <= limit[i] for i in range(len(request)))


def safety_check(available, allocation, need):
    work = list(available)
    finished = {p: False for p in PROCESSES}
    sequence = []

    progressed = True
    while progressed:
        progressed = False
        for p in PROCESSES:
            if not finished[p] and fits(need[p], work):
                work = [work[i] + allocation[p][i] for i in range(len(work))]
                finished[p] = True
                sequence.append(p)
                progressed = True

    is_safe = all(finished.values())
    return is_safe, sequence


def try_request(process, request, available, allocation, need):
    """Evaluate a request against a fresh copy of the given state, without mutating it."""
    if not fits(request, need[process]):
        return False, "request exceeds the process's declared Need", None
    if not fits(request, available):
        return False, "request exceeds Available", None

    # tentatively grant it on a scratch copy of the state
    trial_available = [available[i] - request[i] for i in range(len(available))]
    trial_allocation = {p: list(allocation[p]) for p in allocation}
    trial_need = {p: list(need[p]) for p in need}
    trial_allocation[process] = [trial_allocation[process][i] + request[i] for i in range(len(request))]
    trial_need[process] = [trial_need[process][i] - request[i] for i in range(len(request))]

    safe, sequence = safety_check(trial_available, trial_allocation, trial_need)
    if safe:
        return True, "grant is safe", sequence
    else:
        return False, "granting this would leave the system in an unsafe state (no safe sequence exists)", None


if __name__ == "__main__":
    need = compute_need(MAX_NEED, ALLOCATION)
    print("Need matrix:")
    for p in PROCESSES:
        print(f"  {p}: {need[p]}")

    safe, sequence = safety_check(AVAILABLE, ALLOCATION, need)
    print(f"\nInitial state safe? {safe}")
    print(f"Safe sequence: {sequence}")

    print("\n--- Request (a): P1 requests [1, 0, 2] ---")
    granted, reason, seq = try_request("P1", [1, 0, 2], AVAILABLE, ALLOCATION, need)
    print(f"Granted? {granted} -- {reason}")
    if seq:
        print(f"Resulting safe sequence: {seq}")

    print("\n--- Request (b): P0 requests [2, 0, 2] ---")
    granted, reason, seq = try_request("P0", [2, 0, 2], AVAILABLE, ALLOCATION, need)
    print(f"Granted? {granted} -- {reason}")
