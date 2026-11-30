"""Terminal front end for the scheduling engine (no extra packages needed).

Examples:
    python cli.py                          # compare every policy on the sample workload
    python cli.py --policy RR --quantum 3  # one policy, with Gantt chart and metrics
    python cli.py --file workload.csv      # CSV columns: pid,arrival,burst,priority
"""
import argparse
import csv

from scheduler import POLICIES, compute_metrics, simulate, validate

SAMPLE = [
    {"pid": "P1", "arrival": 0, "burst": 6, "priority": 3},
    {"pid": "P2", "arrival": 1, "burst": 4, "priority": 1},
    {"pid": "P3", "arrival": 2, "burst": 9, "priority": 4},
    {"pid": "P4", "arrival": 3, "burst": 3, "priority": 2},
    {"pid": "P5", "arrival": 5, "burst": 5, "priority": 5},
]


def load_csv(path):
    with open(path, newline="") as fh:
        return [
            {"pid": r["pid"].strip(), "arrival": int(r["arrival"]), "burst": int(r["burst"]), "priority": int(r.get("priority") or 0)}
            for r in csv.DictReader(fh)
        ]


def ascii_gantt(segments):
    bar, axis = "|", ""
    for pid, start, end in segments:
        width = max(3, (end - start) * 2)
        label = (pid or "idle")[:width - 1].center(width)
        bar += label + "|"
        axis += str(start).ljust(width + 1)
    return bar + "\n" + axis + str(segments[-1][2])


def show_policy(procs, policy, quantum):
    segments = simulate(procs, policy, quantum)
    rows, summary = compute_metrics(procs, segments)
    print(f"\n=== {POLICIES[policy]} ===")
    print(ascii_gantt(segments))
    print(f"\n{'Process':<9}{'Arrival':>8}{'Burst':>7}{'Completion':>12}{'Turnaround':>12}{'Waiting':>9}{'Response':>10}")
    for r in rows:
        print(f"{r['Process']:<9}{r['Arrival']:>8}{r['Burst']:>7}{r['Completion']:>12}{r['Turnaround']:>12}{r['Waiting']:>9}{r['Response']:>10}")
    print(f"\nAvg waiting {summary['Avg waiting']:.2f} | avg turnaround {summary['Avg turnaround']:.2f} | "
          f"avg response {summary['Avg response']:.2f} | CPU {summary['CPU utilization %']:.1f}% | "
          f"switches {summary['Context switches']}")


def compare(procs, quantum):
    print(f"\n{'Policy':<32}{'Wait':>8}{'Turn':>8}{'Resp':>8}{'CPU %':>8}{'Switches':>10}")
    for key in POLICIES:
        s = compute_metrics(procs, simulate(procs, key, quantum))[1]
        print(f"{POLICIES[key]:<32}{s['Avg waiting']:>8.2f}{s['Avg turnaround']:>8.2f}{s['Avg response']:>8.2f}"
              f"{s['CPU utilization %']:>8.1f}{s['Context switches']:>10}")


def main():
    ap = argparse.ArgumentParser(description="CPU scheduling simulator")
    ap.add_argument("--policy", choices=list(POLICIES), help="show one policy in detail (default: compare all)")
    ap.add_argument("--quantum", type=int, default=2, help="time quantum for Round Robin")
    ap.add_argument("--file", help="CSV workload: pid,arrival,burst,priority")
    args = ap.parse_args()

    procs = load_csv(args.file) if args.file else SAMPLE
    problems = validate(procs, args.quantum)
    if problems:
        raise SystemExit("\n".join(problems))
    if args.policy:
        show_policy(procs, args.policy, args.quantum)
    else:
        compare(procs, args.quantum)


if __name__ == "__main__":
    main()
