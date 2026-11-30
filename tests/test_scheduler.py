import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from scheduler import simulate, compute_metrics, validate

def P(pid, a, b, pr=1):
    return {"pid": pid, "arrival": a, "burst": b, "priority": pr}

def test_fcfs():
    ps = [P("A", 0, 3), P("B", 1, 2)]
    assert simulate(ps, "FCFS") == [("A", 0, 3), ("B", 3, 5)]

def test_sjf_picks_shortest_ready():
    ps = [P("A", 0, 5), P("B", 1, 4), P("C", 2, 1)]
    assert [s[0] for s in simulate(ps, "SJF")] == ["A", "C", "B"]

def test_priority():
    ps = [P("A", 0, 2, 3), P("B", 0, 2, 1)]
    assert [s[0] for s in simulate(ps, "Priority")] == ["B", "A"]

def test_round_robin_classic():
    ps = [P("A", 0, 5), P("B", 1, 3), P("C", 2, 1)]
    assert simulate(ps, "RR", 2) == [("A", 0, 2), ("B", 2, 4), ("C", 4, 5), ("A", 5, 7), ("B", 7, 8), ("A", 8, 9)]

def test_idle_gap():
    ps = [P("A", 0, 2), P("B", 5, 1)]
    assert simulate(ps, "FCFS") == [("A", 0, 2), (None, 2, 5), ("B", 5, 6)]
    _, s = compute_metrics(ps, simulate(ps, "FCFS"))
    assert abs(s["CPU utilization %"] - 50) < 1e-9

def test_metrics():
    ps = [P("A", 0, 3), P("B", 1, 2)]
    rows, s = compute_metrics(ps, simulate(ps, "FCFS"))
    assert rows[1]["Waiting"] == 2 and rows[1]["Turnaround"] == 4 and rows[1]["Response"] == 2
    assert s["Context switches"] == 1

def test_validate():
    assert validate([], 2)
    assert validate([P("A", 0, 0)], 2)
    assert validate([P("A", 0, 1), P("A", 0, 1)], 2)
    assert not validate([P("A", 0, 1)], 2)

def test_srtf_preempts_for_shorter_job():
    ps = [P("A", 0, 5), P("B", 1, 2)]
    assert simulate(ps, "SRTF") == [("A", 0, 1), ("B", 1, 3), ("A", 3, 7)]

def test_preemptive_priority():
    ps = [P("A", 0, 4, 3), P("B", 2, 1, 1)]
    assert simulate(ps, "PPri") == [("A", 0, 2), ("B", 2, 3), ("A", 3, 5)]

def test_srtf_keeps_running_process_on_tie():
    ps = [P("A", 0, 3), P("B", 1, 2)]  # at t=1 A has 2 left, B has 2: A continues
    assert simulate(ps, "SRTF")[0] == ("A", 0, 3)
