from __future__ import annotations

from datetime import datetime, timezone
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from simulator import CanSatSimulator, calculate_descent_rate
from alerts import evaluate_history, evaluate_packet

st.set_page_config(
    page_title="CanSat Ground Segment",
    page_icon="🛰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Retain the established dark engineering-console design.
st.markdown("""
<style>
:root {
  --bg: #0b1220; --surface: #111c2d; --surface2: #162338;
  --border: #29384d; --text: #e5edf6; --muted: #9aabc0;
  --cyan: #53c7d8; --green: #5fc99a; --amber: #e6b45f; --red: #ef737b;
}
.stApp { background: var(--bg); color: var(--text); }
.block-container { max-width: 1560px; padding-top: 1.15rem; padding-bottom: 2rem; }
[data-testid="stSidebar"] { background: #0e1828; border-right: 1px solid var(--border); }
h1,h2,h3 { color: var(--text) !important; letter-spacing: -.02em; }
h1 { font-size: 1.55rem !important; font-weight: 650 !important; }
h2 { font-size: 1.08rem !important; font-weight: 650 !important; }
h3 { font-size: .95rem !important; font-weight: 650 !important; }
p, label, .stMarkdown { color: var(--text); }
[data-testid="stMetric"] {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 6px; padding: 12px 14px; min-height: 96px;
}
[data-testid="stMetricLabel"] { color: var(--muted) !important; font-size: .72rem !important; }
[data-testid="stMetricValue"] { color: var(--text) !important; font-size: 1.42rem !important; }
.stButton > button, .stDownloadButton > button {
  border-radius: 5px; border: 1px solid #3a526d; background: #192a40;
  color: #edf4fb; font-weight: 600; min-height: 2.45rem;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: var(--cyan); color: var(--cyan); background: #1c344c;
}
.stButton > button[kind="primary"] {
  background: #176477; border-color: #2b9eb1; color: white;
}
.stButton > button[kind="primary"]:hover {
  background: #1b7184; border-color: var(--cyan); color: white;
}
.stSelectbox > div > div { background: var(--surface); border-color: var(--border); }
.stRadio [role="radiogroup"] { gap: .5rem; }
hr { border-color: var(--border); }
[data-testid="stDataFrame"] { border: 1px solid var(--border); border-radius: 5px; }
div[data-testid="stAlert"] { border-radius: 5px; }
.section-label {
  color: #8ea5bf; font-size: .68rem; font-weight: 700;
  letter-spacing: .12em; text-transform: uppercase; margin-bottom: .45rem;
}
.panel {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 6px; padding: 13px 15px;
}
.muted { color: var(--muted); font-size: .78rem; }
.system-name { font-size:1.08rem; font-weight:700; letter-spacing:.01em; color:#e5edf6; }
.system-sub { color:var(--muted); font-size:.76rem; margin-top:2px; }
.state-chip {
  display:inline-block; padding:4px 8px; border:1px solid var(--border);
  border-radius:4px; color:#b9c8d8; font-size:.68rem; letter-spacing:.06em;
  background:#111c2d;
}
.phase-track { display:flex; gap:4px; margin:.45rem 0 1rem; }
.phase-step {
  flex:1; text-align:center; padding:8px 4px; border:1px solid var(--border);
  background:#0e1929; color:#8497ad; font-size:.68rem; letter-spacing:.04em;
}
.phase-step.active { background:#123747; border-color:#33899a; color:#a5e8ef; }
.phase-step.done { background:#142c2b; border-color:#326c59; color:#8fdbb8; }
div[data-testid="stCaptionContainer"] p { color: var(--muted); }
</style>
""", unsafe_allow_html=True)

# ---------------------------- Session state --------------------------------
defaults = {
    "simulator": None,
    "packets": [],
    "mission_status": "STANDBY",
    "operating_mode": "Automatic",
    "diagnostic_events": [],
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

def start_mission():
    st.session_state.simulator = CanSatSimulator()
    st.session_state.packets = []
    st.session_state.mission_status = "RUNNING"

def reset_mission():
    st.session_state.simulator = None
    st.session_state.packets = []
    st.session_state.mission_status = "STANDBY"
    st.session_state.diagnostic_events = []

def acquire_one_packet():
    """Acquire exactly one simulated telemetry packet in Manual mode."""
    simulator = st.session_state.simulator
    if simulator is None:
        simulator = CanSatSimulator()
        st.session_state.simulator = simulator
    if st.session_state.mission_status == "LANDED":
        return
    packet = simulator.next_packet()
    st.session_state.packets.append(packet)
    if packet["flight_phase"] == "LANDED":
        st.session_state.mission_status = "LANDED"


def acquire_multiple_packets(count: int = 10):
    """Acquire a small batch of packets for convenient Manual-mode operation."""
    for _ in range(count):
        if st.session_state.mission_status == "LANDED":
            break
        acquire_one_packet()

def run_diagnostic(fault_name: str):
    # Diagnostic packets are isolated from the mission's actual packet history.
    packet = {
        "packet_id": 9000 + len(st.session_state.diagnostic_events) + 1,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mission_time_s": 0,
        "altitude_m": 100.0,
        "temperature_c": 24.0,
        "pressure_hpa": 1001.45,
        "battery_pct": 85.0,
        "flight_phase": "DIAGNOSTIC",
        "data_source": "SIMULATED_TEST",
    }
    descent_rate = 0.0
    if fault_name == "High temperature":
        packet["temperature_c"] = 42.0
    elif fault_name == "Low battery":
        packet["battery_pct"] = 12.0
    elif fault_name == "Excessive descent rate":
        descent_rate = 18.0
    events = evaluate_packet(packet, descent_rate_mps=descent_rate)
    st.session_state.diagnostic_events.insert(0, {
        "scenario": fault_name, "packet": packet, "alerts": events
    })

# ---------------------------- Sidebar ---------------------------------------
with st.sidebar:
    st.markdown("### MISSION CONTROL")
    st.caption("CanSat telemetry acquisition and simulation")

    mode = st.radio(
        "Operating mode",
        ["Automatic", "Manual"],
        index=0 if st.session_state.operating_mode == "Automatic" else 1,
        horizontal=True,
        help="Automatic generates a packet every second. Manual generates one packet each time you request it.",
        key="mode_selector",
    )
    if mode != st.session_state.operating_mode:
        # Operating mode controls packet acquisition; it must not silently
        # change the mission lifecycle state.
        st.session_state.operating_mode = mode
        st.rerun()

    st.markdown("#### Mission operation")
    status = st.session_state.mission_status

    if status in ("STANDBY", "LANDED"):
        if st.button("Start new mission", type="primary", use_container_width=True):
            start_mission()
            st.rerun()
    elif st.session_state.operating_mode == "Automatic" and status == "RUNNING":
        if st.button("Pause mission", use_container_width=True):
            st.session_state.mission_status = "PAUSED"
            st.rerun()
    elif status == "PAUSED":
        if st.button("Resume mission", type="primary", use_container_width=True):
            st.session_state.mission_status = "RUNNING"
            st.rerun()

    if st.session_state.operating_mode == "Manual" and status == "RUNNING":
        if st.button("Acquire next packet", type="primary", use_container_width=True):
            acquire_one_packet()
            st.rerun()
        if st.button("Acquire 10 packets", use_container_width=True):
            acquire_multiple_packets(10)
            st.rerun()

    if st.button("Reset mission", use_container_width=True):
        reset_mission()
        st.rerun()

    st.divider()
    st.markdown("#### FAULT TEST BENCH")
    st.caption("Run isolated diagnostic tests. These do not alter mission telemetry.")
    fault_choice = st.selectbox(
        "Diagnostic scenario",
        ["High temperature", "Low battery", "Excessive descent rate"],
    )
    if st.button("Run diagnostic test", use_container_width=True):
        run_diagnostic(fault_choice)
        st.rerun()

    st.divider()
    st.markdown("#### SIMULATION CONFIGURATION")
    st.markdown(
        '<div class="muted">Maximum altitude&nbsp;&nbsp; <b>500 m</b><br><br>'
        'Flight profile&nbsp;&nbsp; Ascent / Apogee / Descent / Landed<br><br>'
        'Packet interval&nbsp;&nbsp; <b>1 second</b><br><br>'
        'Data source&nbsp;&nbsp; Local software simulator</div>',
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("Software simulation only. No physical CanSat or radio receiver is connected.")

# The dashboard below is rendered in one fragment so all live panels refresh together.

@st.fragment(
    run_every="1s"
    if st.session_state.operating_mode == "Automatic"
    and st.session_state.mission_status == "RUNNING"
    else None
)
def render_dashboard():
    # In automatic mode, one new packet arrives on each timed fragment rerun.
    # All dynamic dashboard components are inside this same fragment, so they
    # refresh together without forcing a full-page rerun every second.
    if (st.session_state.operating_mode == "Automatic"
            and st.session_state.mission_status == "RUNNING"):
        acquire_one_packet()
        if st.session_state.mission_status == "LANDED":
            st.rerun(scope="app")

    # ---------------------------- Prepare data ----------------------------------
    df = pd.DataFrame(st.session_state.packets)
    if not df.empty:
        df["descent_rate_mps"] = calculate_descent_rate(df)
        alerts = evaluate_history(df)
        latest = df.iloc[-1]
        flight_phase = str(latest["flight_phase"])
    else:
        alerts = []
        latest = None
        flight_phase = "STANDBY"

    # ---------------------------- Header ----------------------------------------
    left, right = st.columns([4, 1])
    with left:
        st.markdown(
            '<div class="system-name">CANSAT GROUND SEGMENT '
            '<span style="color:#53c7d8;">/</span> TELEMETRY CONSOLE</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="system-sub">Mission monitoring · Sensor telemetry · Event analysis</div>',
            unsafe_allow_html=True,
        )
    with right:
        display_status = {
            "STANDBY": "STANDBY",
            "RUNNING": "AUTO · RECEIVING" if st.session_state.operating_mode == "Automatic" else "MANUAL · ACTIVE",
            "PAUSED": "PAUSED",
            "LANDED": "MISSION COMPLETE",
        }[st.session_state.mission_status]
        st.markdown(
            f'<div style="text-align:right"><span class="state-chip">{display_status}</span></div>',
            unsafe_allow_html=True,
        )
    st.divider()

    # ---------------------------- Mission status --------------------------------
    st.markdown('<div class="section-label">MISSION STATUS</div>', unsafe_allow_html=True)
    metrics = st.columns(6)
    if latest is None:
        metric_values = [
            ("FLIGHT STATE", "STANDBY"), ("ALTITUDE", "—"), ("TEMPERATURE", "—"),
            ("PRESSURE", "—"), ("BATTERY", "—"), ("PACKETS", "0"),
        ]
    else:
        metric_values = [
            ("FLIGHT STATE", flight_phase),
            ("ALTITUDE", f'{latest["altitude_m"]:.1f} m'),
            ("TEMPERATURE", f'{latest["temperature_c"]:.1f} °C'),
            ("PRESSURE", f'{latest["pressure_hpa"]:.1f} hPa'),
            ("BATTERY", f'{latest["battery_pct"]:.1f} %'),
            ("PACKETS", str(len(df))),
        ]
    for col, (label, value) in zip(metrics, metric_values):
        col.metric(label, value)

    # ---------------------------- Flight phase tracker --------------------------
    phase_sequence = ["ASCENT", "APOGEE", "DESCENT", "LANDED"]
    current_idx = phase_sequence.index(flight_phase) if flight_phase in phase_sequence else -1
    phase_html = '<div class="phase-track">'
    for i, phase in enumerate(phase_sequence):
        css = "done" if current_idx > i else ("active" if current_idx == i else "")
        phase_html += f'<div class="phase-step {css}">{phase}</div>'
    phase_html += "</div>"
    st.markdown(phase_html, unsafe_allow_html=True)

    # ---------------------------- Main dashboard --------------------------------
    main_col, event_col = st.columns([2.15, 1])
    with main_col:
        st.markdown('<div class="section-label">FLIGHT ALTITUDE PROFILE</div>', unsafe_allow_html=True)
        if df.empty:
            st.info(
                "Mission is in standby. Select **Start new mission**. "
                "Automatic mode receives one packet per second; Manual mode waits for Acquire next packet."
            )
        else:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df["mission_time_s"], y=df["altitude_m"],
                mode="lines", name="Altitude",
                line=dict(color="#53c7d8", width=2.5),
                fill="tozeroy", fillcolor="rgba(83,199,216,0.10)",
            ))
            fig.add_trace(go.Scatter(
                x=[latest["mission_time_s"]], y=[latest["altitude_m"]],
                mode="markers", name="Latest packet",
                marker=dict(color="#f0bd68", size=9, line=dict(color="#fff0d4", width=1.5)),
            ))
            fig.update_layout(
                height=350, margin=dict(l=8, r=12, t=12, b=8),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0c1726",
                font=dict(color="#aabbd0", size=11),
                xaxis=dict(title="Mission time (s)", gridcolor="#26364a", zerolinecolor="#26364a"),
                yaxis=dict(title="Altitude (m)", gridcolor="#26364a", zerolinecolor="#26364a", rangemode="tozero"),
                legend=dict(orientation="h", y=1.12, x=0),
                hovermode="x unified",
            )
            st.plotly_chart(fig, use_container_width=True)

    with event_col:
        st.markdown('<div class="section-label">EVENT & ALERT MONITOR</div>', unsafe_allow_html=True)
        if not alerts:
            st.success("No threshold events detected.")
            st.caption("Incoming mission packets are checked against configured sensor thresholds.")
        else:
            for event in alerts[-8:][::-1]:
                msg = f'Packet {event["packet_id"]} · {event["code"]}: {event["message"]}'
                if event["severity"] == "CRITICAL":
                    st.error(msg)
                else:
                    st.warning(msg)

        # Diagnostic tests are intentionally isolated from mission telemetry.
        # Surface their result here so users do not mistake a test alert count
        # for the mission's own alert count.
        if st.session_state.diagnostic_events:
            latest_test = st.session_state.diagnostic_events[0]
            test_alerts = latest_test["alerts"]
            st.markdown('<div class="section-label" style="margin-top:1.0rem;">LATEST DIAGNOSTIC TEST</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="panel"><b>{latest_test["scenario"]}</b><br>'
                f'{len(test_alerts)} alert(s) generated in isolated test</div>',
                unsafe_allow_html=True,
            )
            for test_alert in test_alerts:
                if test_alert["severity"] == "CRITICAL":
                    st.error(f'DIAGNOSTIC · {test_alert["code"]}: {test_alert["message"]}')
                else:
                    st.warning(f'DIAGNOSTIC · {test_alert["code"]}: {test_alert["message"]}')
        else:
            st.markdown('<div class="section-label" style="margin-top:1.0rem;">DIAGNOSTIC TESTS</div>', unsafe_allow_html=True)
            st.caption("Run a test from the Mission Control panel to verify alert detection. Test results remain separate from mission telemetry.")

        st.markdown('<div class="section-label" style="margin-top:1.2rem;">MISSION SUMMARY</div>', unsafe_allow_html=True)
        if df.empty:
            st.markdown('<div class="panel muted">Mission has not started.</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                f'<div class="panel"><b>{len(df)}</b> telemetry packets received<br><br>'
                f'<b>{int(latest["mission_time_s"])} s</b> simulated mission time<br><br>'
                f'<b>{float(df["altitude_m"].max()):.1f} m</b> peak altitude<br><br>'
                f'<b>{len(alerts)}</b> mission alert events recorded</div>',
                unsafe_allow_html=True,
            )

    # ---------------------------- Sensor trends ---------------------------------
    if not df.empty:
        st.divider()
        st.markdown('<div class="section-label">SENSOR TELEMETRY TRENDS</div>', unsafe_allow_html=True)
        sensor_cols = st.columns(3)
        sensors = [
            ("TEMPERATURE", "temperature_c", "°C", "#e6b45f"),
            ("ATMOSPHERIC PRESSURE", "pressure_hpa", "hPa", "#8bb9f2"),
            ("BATTERY LEVEL", "battery_pct", "%", "#5fc99a"),
        ]
        for col, (title, key, unit, color) in zip(sensor_cols, sensors):
            with col:
                st.markdown(f"**{title}**")
                fig = go.Figure(go.Scatter(
                    x=df["mission_time_s"], y=df[key], mode="lines",
                    line=dict(color=color, width=2.2),
                ))
                fig.update_layout(
                    height=230, margin=dict(l=5, r=5, t=8, b=5),
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0c1726",
                    font=dict(color="#9aabc0", size=10),
                    xaxis=dict(title="Time (s)", gridcolor="#26364a"),
                    yaxis=dict(title=unit, gridcolor="#26364a"),
                )
                st.plotly_chart(fig, use_container_width=True)

        st.divider()
        table_col, export_col = st.columns([4, 1])
        with table_col:
            st.markdown('<div class="section-label">TELEMETRY PACKET LOG</div>', unsafe_allow_html=True)
            st.caption("Newest packets appear first. Source: software-generated telemetry.")
        with export_col:
            st.download_button(
                "Export telemetry CSV",
                df.to_csv(index=False).encode("utf-8-sig"),
                file_name="cansat_telemetry.csv",
                mime="text/csv",
                use_container_width=True,
            )
        st.dataframe(df.iloc[::-1], use_container_width=True, hide_index=True)
        if alerts:
            alert_df = pd.DataFrame(alerts)
            st.download_button(
                "Export event log CSV",
                alert_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="cansat_event_log.csv",
                mime="text/csv",
            )

    # ---------------------------- Isolated diagnostics -------------------------
    with st.expander("Diagnostic test results", expanded=bool(st.session_state.diagnostic_events)):
        st.caption("Diagnostic packets are evaluated independently. Their alerts appear in the diagnostic panel and are not added to mission alert totals.")
        if not st.session_state.diagnostic_events:
            st.write("No diagnostic tests have been run.")
        else:
            for test in st.session_state.diagnostic_events:
                packet = test["packet"]
                st.markdown(
                    f'**{test["scenario"]}** · Packet {packet["packet_id"]} · '
                    f'{packet["temperature_c"]:.1f} °C · {packet["battery_pct"]:.1f}% battery'
                )
                for event in test["alerts"]:
                    if event["severity"] == "CRITICAL":
                        st.error(event["message"])
                    else:
                        st.warning(event["message"])
        if st.session_state.diagnostic_events and st.button("Clear diagnostic results"):
            st.session_state.diagnostic_events = []
            st.rerun()

    st.divider()
    st.caption("CanSat Ground Segment · Simulated telemetry data · Hardware receiver not connected")

render_dashboard()
