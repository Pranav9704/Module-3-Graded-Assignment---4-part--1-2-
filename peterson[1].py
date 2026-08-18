"""
Two threads share one counter representing Zone-B's compute-credit
balance, starting at 100. Thread A subtracts 40 (a job that just used
up credits), thread B adds 25 (an SLA-breach reimbursement landing at
roughly the same time). Done correctly the order doesn't matter -- the
final value should always be 100 - 40 + 25 = 85.

First we run it completely unsynchronized, with a tiny sleep wedged
between the read and the write so the two threads actually get
interleaved instead of just happening to run one after the other. Then
we run the exact same read-modify-write, but guarded by a textbook
Peterson's Algorithm critical section (flag[] + turn), and show that it
now gets 85 every single time.
"""

import threading
import time

STARTING_BALANCE = 100
SUBTRACT_AMOUNT = 40
ADD_AMOUNT = 25
CORRECT_RESULT = STARTING_BALANCE - SUBTRACT_AMOUNT + ADD_AMOUNT  # 85


# ---------- unsynchronized version ----------

def unsynchronized_run():
    counter = [STARTING_BALANCE]

    def subtract():
        value = counter[0]
        time.sleep(0.001)  # force the interleaving so the race is observable
        counter[0] = value - SUBTRACT_AMOUNT

    def add():
        value = counter[0]
        time.sleep(0.001)
        counter[0] = value + ADD_AMOUNT

    t1 = threading.Thread(target=subtract)
    t2 = threading.Thread(target=add)
    t1.start(); t2.start()
    t1.join(); t2.join()
    return counter[0]


# ---------- Peterson's Algorithm version ----------

class Peterson:
    def __init__(self):
        self.flag = [False, False]
        self.turn = 0

    def lock(self, who):
        other = 1 - who
        self.flag[who] = True
        self.turn = other
        while self.flag[other] and self.turn == other:
            pass  # busy-wait

    def unlock(self, who):
        self.flag[who] = False


def peterson_run():
    counter = [STARTING_BALANCE]
    pl = Peterson()

    def subtract():
        pl.lock(0)
        value = counter[0]
        time.sleep(0.001)
        counter[0] = value - SUBTRACT_AMOUNT
        pl.unlock(0)

    def add():
        pl.lock(1)
        value = counter[0]
        time.sleep(0.001)
        counter[0] = value + ADD_AMOUNT
        pl.unlock(1)

    t1 = threading.Thread(target=subtract)
    t2 = threading.Thread(target=add)
    t1.start(); t2.start()
    t1.join(); t2.join()
    return counter[0]


if __name__ == "__main__":
    print("--- Unsynchronized (race condition expected) ---")
    unsync_results = [unsynchronized_run() for _ in range(5)]
    for i, r in enumerate(unsync_results, 1):
        print(f"Run {i}: {r}")
    all_correct = all(r == CORRECT_RESULT for r in unsync_results)
    print(f"All runs equal to {CORRECT_RESULT}? {all_correct}  "
          f"({'race NOT observed, re-run' if all_correct else 'race condition observed, as expected'})")

    print("\n--- Peterson's Algorithm protected ---")
    peterson_results = [peterson_run() for _ in range(5)]
    for i, r in enumerate(peterson_results, 1):
        print(f"Run {i}: {r}")
    all_correct_p = all(r == CORRECT_RESULT for r in peterson_results)
    print(f"All runs equal to {CORRECT_RESULT}? {all_correct_p}")
