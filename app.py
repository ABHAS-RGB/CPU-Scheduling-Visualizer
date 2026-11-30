import random
import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from scheduler import NOTES, POLICIES, compute_metrics, simulate, validate

st.set_page_config(page_title="CPU Scheduling Visualizer", page_icon="🖥️", layout="wide")

PALETTE = ["#7aa2f7", "#f5b942", "#5fd3a8", "#f7768e", "#bb9af7", "#7dcfff", "#e0af68", "#9ece6a"]
IDLE_COLOR = "#2a3350"
SAMPLE = [("P1", 0, 6, 3), ("P2", 1, 4, 1), ("P3", 2, 9, 4), ("P4", 3, 3, 2), ("P5", 5, 5, 5)]
COLUMNS = ["Process", "Arrival", "Burst", "Priority"]

st.markdown(
    """
    <style>
    .block-container {max-width: 1100px; padding-top: 2.5rem;}
    h1 {letter-spacing: -0.02em; font-weight: 800;}
    div[data-testid="stMetric"] {border: 1px solid #26304a; border-radius: 10px; padding: 12px 16px;}
    </style>
    """,
    unsafe_allow_html=True,
)


def make_frame(rows):
    return pd.DataFrame(rows, columns=COLUMNS)


def gantt_figure(rows_by_label, procs, upto=None, total=None):
    """One horizontal timeline per label. `upto` clips the chart to a point in time."""
    colors = {p["pid"]: PALETTE[i % len(PALETTE)] for i, p in enumerate(procs)}
    fig = go.Figure()
    seen = set()
    for label, segments in rows_by_label.items():
        for pid, start, end in segments:
            if upto is not None:
                if start >= upto:
                    continue
                end = min(end, upto)
            name = pid or "Idle"
            fig.add_trace(go.Bar(
                y=[label], x=[end - start], base=[start], orientation="h",
                name=name, legendgroup=name, showlegend=name not in seen,
                marker=dict(color=colors.get(pid, IDLE_COLOR), line=dict(color="#0e131f", width=2),
                            pattern_shape="/" if pid is None else ""),
                text=[name if pid else ""], textposition="inside", insidetextanchor="middle",
                textfont=dict(color="#0b1020", size=14),
                hovertemplate=f"{name}: {start} to {end}<extra></extra>",
            ))
            seen.add(name)
    height = 120 + 62 * len(rows_by_label)
    fig.update_layout(
        barmode="overlay", height=height, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#151c2c", font=dict(color="#e7ecf6"),
        xaxis=dict(range=[0, total], title="Time", gridcolor="#26304a", dtick=1 if total <= 30 else None),
        yaxis=dict(autorange="reversed"), legend=dict(orientation="h", y=-0.35),
    )
    return fig


# ---------- state ----------
if "frame" not in st.session_state:
    st.session_state.frame = make_frame(SAMPLE)
    st.session_state.version = 0

st.title("CPU Scheduling Visualizer")
st.caption("Edit a workload, pick a policy, and watch the CPU timeline build. A lower priority number means a higher priority.")

tab_work, tab_sim, tab_cmp = st.tabs(["Workload", "Simulator", "Compare"])

# ---------- workload ----------
with tab_work:
    c1, c2, _ = st.columns([1, 1, 4])
    if c1.button("Load sample", width="stretch"):
        st.session_state.frame = make_frame(SAMPLE)
        st.session_state.version += 1
        st.rerun()
    if c2.button("Random", width="stretch"):
        n = random.randint(4, 6)
        st.session_state.frame = make_frame(
            [(f"P{i+1}", random.randint(0, 8), random.randint(1, 9), random.randint(1, 5)) for i in range(n)]
        )
        st.session_state.version += 1
        st.rerun()

    edited = st.data_editor(
        st.session_state.frame, num_rows="dynamic", width="stretch",
        key=f"editor_{st.session_state.version}",
        column_config={
            "Process": st.column_config.TextColumn("Process", required=True),
            "Arrival": st.column_config.NumberColumn("Arrival", min_value=0, step=1, format="%d"),
            "Burst": st.column_config.NumberColumn("Burst", min_value=1, step=1, format="%d"),
            "Priority": st.column_config.NumberColumn("Priority", step=1, format="%d"),
        },
    )
    st.caption("Use the empty row at the bottom to add a process. Select a row and press Delete to remove it.")

# Clean the table into a list of process dicts.
edited = edited.dropna(how="all")
procs, problems = [], []
if edited.isna().any().any():
    problems.append("Fill in every cell of each process row.")
else:
    procs = [
        {"pid": str(r.Process).strip(), "arrival": int(r.Arrival), "burst": int(r.Burst), "priority": int(r.Priority)}
        for r in edited.itertuples()
    ]

with tab_sim:
    policy_col, quantum_col = st.columns([3, 1])
    policy = policy_col.radio("Scheduling policy", list(POLICIES), horizontal=True,
                              format_func=lambda k: POLICIES[k])
    quantum = quantum_col.number_input("Time quantum", min_value=1, value=2, step=1, disabled=policy != "RR")

if not problems:
    problems = validate(procs, quantum)
if problems:
    for p in problems:
        tab_work.error(p)
    with tab_sim:
        st.info("Fix the workload to see the simulation.")
    with tab_cmp:
        st.info("Fix the workload to see the comparison.")
    st.stop()

# ---------- simulator ----------
segments = simulate(procs, policy, quantum)
rows, summary = compute_metrics(procs, segments)
total = summary["Total time"]

with tab_sim:
    st.caption(f"{POLICIES[policy]}. {NOTES[policy]}")
    play_col, slider_col = st.columns([1, 4])
    play = play_col.button("Play timeline", type="primary", width="stretch")
    t = slider_col.slider("Time cursor", 0, total, total, help="Drag to step through the schedule.")
    chart = st.empty()
    status = st.empty()

    def draw(at):
        chart.plotly_chart(gantt_figure({POLICIES[policy]: segments}, procs, upto=at, total=total),
                           width="stretch", key=f"g{at}{time.time()}")
        running = next((pid for pid, s, e in segments if s <= at < e), "done")
        status.caption(f"t = {at}: " + ("idle" if running is None else "all processes finished" if running == "done" else f"{running} is running"))

    if play:
        for at in range(0, total + 1):
            draw(at)
            time.sleep(0.45)
    else:
        draw(t)

    m = st.columns(6)
    m[0].metric("Avg waiting", f"{summary['Avg waiting']:.2f}")
    m[1].metric("Avg turnaround", f"{summary['Avg turnaround']:.2f}")
    m[2].metric("Avg response", f"{summary['Avg response']:.2f}")
    m[3].metric("CPU utilization", f"{summary['CPU utilization %']:.1f}%")
    m[4].metric("Throughput", f"{summary['Throughput']:.2f}")
    m[5].metric("Context switches", summary["Context switches"])
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    with st.expander("How the metrics are calculated"):
        st.markdown(
            "- **Turnaround** = completion − arrival\n"
            "- **Waiting** = turnaround − burst\n"
            "- **Response** = first time on the CPU − arrival\n"
            "- **CPU utilization** = busy time ÷ total time × 100\n"
            "- **Throughput** = processes completed ÷ total time\n"
            "- **Context switches** = changes from one process to a different one (idle time excluded)"
        )

# ---------- compare ----------
with tab_cmp:
    results = {}
    for key in POLICIES:
        segs = simulate(procs, key, quantum)
        results[key] = (segs, compute_metrics(procs, segs)[1])
    longest = max(s["Total time"] for _, s in results.values())
    st.plotly_chart(
        gantt_figure({POLICIES[k]: v[0] for k, v in results.items()}, procs, total=longest),
        width="stretch",
    )
    table = pd.DataFrame({POLICIES[k]: v[1] for k, v in results.items()}).T.drop(columns="Total time")
    lower_better = ["Avg waiting", "Avg turnaround", "Avg response", "Context switches"]
    higher_better = ["CPU utilization %", "Throughput"]

    def highlight(col):
        best = col.min() if col.name in lower_better else col.max()
        return ["color: #5fd3a8; font-weight: 800" if abs(v - best) < 1e-9 else "" for v in col]

    st.dataframe(table.style.apply(highlight).format("{:.2f}"), width="stretch")
    st.caption("The best value in each column is highlighted.")
    st.download_button("Download comparison (CSV)", table.round(2).to_csv().encode(),
                       "scheduling_comparison.csv", "text/csv")
