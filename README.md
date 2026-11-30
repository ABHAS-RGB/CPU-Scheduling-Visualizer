# CPU Scheduling Visualizer (Streamlit)

Interactive dashboard for comparing FCFS, SJF, SRTF, Priority, Preemptive Priority and Round Robin scheduling.

## Run
    pip install -r requirements.txt
    streamlit run app.py

Then open http://localhost:8501.

## Terminal version (no Streamlit needed)
    python cli.py                          # compare all six policies
    python cli.py --policy SRTF            # one policy with Gantt chart and metrics
    python cli.py --file workload.csv      # CSV columns: pid,arrival,burst,priority

## Test
    pip install -r requirements-dev.txt
    pytest -q

## Files
- `scheduler.py` - the scheduling engine and metric calculations (no UI code)
- `cli.py` - terminal front end with an ASCII Gantt chart
- `app.py` - the Streamlit interface and Plotly Gantt charts
- `tests/test_scheduler.py` - unit tests for the engine
- `.streamlit/config.toml` - dark theme
