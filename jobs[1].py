"""
Fixed input for all of Part 1. Nothing in this file should ever be edited
by the other scripts -- they just `from jobs import JOBS` and treat it as
read-only.

Only two of the five fields per job actually correspond to real PCB
(Process Control Block) fields:
  - job_id   -> the Process ID field of the PCB
  - priority -> the "scheduling information" field of the PCB (lower
                number = higher priority, same convention used in the
                priority-scheduling script)

The other three fields (arrival_time, burst_time, zone) aren't PCB fields
at all -- they're just metadata the simulator needs to know when a job
shows up, how long it runs, and which zone it belongs to.
"""

JOBS = [
    {"job_id": "Z1-J01", "zone": "Zone-A", "arrival_time": 0, "burst_time": 8, "priority": 3},
    {"job_id": "Z1-J02", "zone": "Zone-A", "arrival_time": 1, "burst_time": 4, "priority": 1},
    {"job_id": "Z2-J01", "zone": "Zone-B", "arrival_time": 2, "burst_time": 9, "priority": 4},
    {"job_id": "Z2-J02", "zone": "Zone-B", "arrival_time": 3, "burst_time": 5, "priority": 2},
    {"job_id": "Z3-J01", "zone": "Zone-C", "arrival_time": 4, "burst_time": 2, "priority": 1},
    {"job_id": "Z3-J02", "zone": "Zone-C", "arrival_time": 5, "burst_time": 6, "priority": 5},
    {"job_id": "Z1-J03", "zone": "Zone-A", "arrival_time": 6, "burst_time": 3, "priority": 2},
    {"job_id": "Z2-J03", "zone": "Zone-B", "arrival_time": 8, "burst_time": 7, "priority": 3},
]
