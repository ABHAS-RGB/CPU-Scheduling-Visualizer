"""Scheduling engine: four CPU scheduling policies plus metric calculations.

A process is a dict: {"pid": str, "arrival": int, "burst": int, "priority": int}.
A schedule is a list of segments (pid, start, end); pid is None while the CPU is idle.
"""

POLICIES = {
    "FCFS": "First Come First Served",
    "SJF": "Shortest Job First",
    "SRTF": "Shortest Remaining Time First",
    "Priority": "Priority",
    "PPri": "Preemptive Priority",
    "RR": "Round Robin",
}

NOTES = {
    "FCFS": "Non-preemptive. Processes run in the order they arrive.",
    "SJF": "Non-preemptive. The ready process with the shortest burst runs next.",
    "SRTF": "Preemptive. Every time unit the process with the least remaining time runs, so a short new arrival can interrupt a long job.",
    "Priority": "Non-preemptive. The ready process with the lowest priority number runs next.",
    "PPri": "Preemptive. Every time unit the highest-priority ready process runs, so an urgent arrival can interrupt the current one.",
    "RR": "Preemptive. Each process runs for at most one quantum, then rejoins the back of the queue.",
}


def validate(procs, quantum):
    """Return a list of human-readable problems (empty list means the input is fine)."""
    errors = []
    if not procs:
        return ["Add at least one process."]
    names = [p["pid"] for p in procs]
    if any(not n for n in names):
        errors.append("Every process needs a name.")
    if len(set(names)) != len(names):
        errors.append("Process names must be unique.")
    for p in procs:
        if p["arrival"] < 0:
            errors.append(f"{p['pid']}: arrival cannot be negative.")
        if p["burst"] < 1:
            errors.append(f"{p['pid']}: burst must be at least 1.")
    if quantum < 1:
        errors.append("Time quantum must be at least 1.")
    return errors


def _append(segments, pid, start, end):
    if segments and segments[-1][0] == pid and segments[-1][2] == start:
        segments[-1] = (pid, segments[-1][1], end)
    else:
        segments.append((pid, start, end))


def _round_robin(procs, quantum):
    n = len(procs)
    order = sorted(range(n), key=lambda i: (procs[i]["arrival"], i))
    remaining = [p["burst"] for p in procs]
    queue, segments = [], []
    clock = nxt = finished = 0

    def admit():
        nonlocal nxt
        while nxt < n and procs[order[nxt]]["arrival"] <= clock:
            queue.append(order[nxt])
            nxt += 1

    while finished < n:
        admit()
        if not queue:  # CPU idles until the next arrival
            wake = procs[order[nxt]]["arrival"]
            _append(segments, None, clock, wake)
            clock = wake
            continue
        i = queue.pop(0)
        run = min(quantum, remaining[i])
        _append(segments, procs[i]["pid"], clock, clock + run)
        clock += run
        remaining[i] -= run
        admit()  # arrivals during this slice queue up before the preempted process
        if remaining[i] > 0:
            queue.append(i)
        else:
            finished += 1
    return segments


def _non_preemptive(procs, policy):
    keys = {
        "FCFS": lambda i: (procs[i]["arrival"], i),
        "SJF": lambda i: (procs[i]["burst"], procs[i]["arrival"], i),
        "Priority": lambda i: (procs[i]["priority"], procs[i]["arrival"], i),
    }
    pending = set(range(len(procs)))
    segments, clock = [], 0
    while pending:
        ready = [i for i in pending if procs[i]["arrival"] <= clock]
        if not ready:
            wake = min(procs[i]["arrival"] for i in pending)
            _append(segments, None, clock, wake)
            clock = wake
            continue
        i = min(ready, key=keys[policy])
        _append(segments, procs[i]["pid"], clock, clock + procs[i]["burst"])
        clock += procs[i]["burst"]
        pending.remove(i)
    return segments


def _preemptive(procs, policy):
    """SRTF and preemptive priority: re-decide every time unit."""
    n = len(procs)
    remaining = [p["burst"] for p in procs]
    key = (lambda i: remaining[i]) if policy == "SRTF" else (lambda i: procs[i]["priority"])
    segments, clock, current, finished = [], 0, None, 0
    while finished < n:
        ready = [i for i in range(n) if remaining[i] > 0 and procs[i]["arrival"] <= clock]
        if not ready:
            wake = min(procs[i]["arrival"] for i in range(n) if remaining[i] > 0)
            _append(segments, None, clock, wake)
            clock, current = wake, None
            continue
        # ties: keep the running process, then earlier arrival, then list order
        i = min(ready, key=lambda x: (key(x), x != current, procs[x]["arrival"], x))
        _append(segments, procs[i]["pid"], clock, clock + 1)
        clock += 1
        remaining[i] -= 1
        current = i
        if remaining[i] == 0:
            finished += 1
    return segments


def simulate(procs, policy, quantum=2):
    if policy == "RR":
        return _round_robin(procs, quantum)
    if policy in ("SRTF", "PPri"):
        return _preemptive(procs, policy)
    return _non_preemptive(procs, policy)


def compute_metrics(procs, segments):
    """Per-process rows and a summary dict for a finished schedule."""
    rows = []
    for p in procs:
        mine = [s for s in segments if s[0] == p["pid"]]
        completion = max(s[2] for s in mine)
        first_start = min(s[1] for s in mine)
        turnaround = completion - p["arrival"]
        rows.append({
            "Process": p["pid"],
            "Arrival": p["arrival"],
            "Burst": p["burst"],
            "Priority": p["priority"],
            "Completion": completion,
            "Turnaround": turnaround,
            "Waiting": turnaround - p["burst"],
            "Response": first_start - p["arrival"],
        })

    total = segments[-1][2]
    busy = sum(e - s for pid, s, e in segments if pid is not None)
    busy_segments = [s[0] for s in segments if s[0] is not None]
    switches = sum(1 for a, b in zip(busy_segments, busy_segments[1:]) if a != b)
    n = len(rows)
    summary = {
        "Avg waiting": sum(r["Waiting"] for r in rows) / n,
        "Avg turnaround": sum(r["Turnaround"] for r in rows) / n,
        "Avg response": sum(r["Response"] for r in rows) / n,
        "CPU utilization %": busy / total * 100,
        "Throughput": n / total,
        "Context switches": switches,
        "Total time": total,
    }
    return rows, summary
