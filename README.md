# CanSat Telemetry Monitoring and Visualization System

A lightweight academic software prototype that simulates a CanSat flight and displays telemetry at a virtual ground station.

## Important scope statement
This application generates **simulated** telemetry. It does not connect to a physical CanSat, satellite, GPS receiver or sensor. Flight equations and thresholds are simplified for educational demonstration and are not flight-validated engineering models.

## Features
- Simulated mission phases: ASCENT, APOGEE, DESCENT and LANDED
- Unique telemetry packet IDs and timestamps
- Altitude, temperature, pressure and battery readings
- Descent-rate calculation
- Threshold-based warning and critical alerts
- Fault injection for demonstration
- Interactive Plotly graphs and telemetry table
- CSV export for telemetry and alerts
- Unit tests for simulation and alert logic

## Requirements
- Windows 10/11
- Python 3.10 or newer
- Internet access for installing Python packages

## Installation
Open Command Prompt in this project folder and run:

```bash
py -m pip install -r requirements.txt
```

## Run the dashboard

```bash
py -m streamlit run app.py
```

Open `http://localhost:8501` if the browser does not open automatically.

## Run tests

```bash
py -m pytest -q
```

## Demonstration
1. Click **Generate full flight** to load a complete simulated mission.
2. Explain the four mission phases and telemetry graphs.
3. Use the fault-injection selector and click **Next packet** to demonstrate high-temperature or low-battery alerts.
4. Export the telemetry CSV.

For the fast-descent demonstration, first generate packets until the mission is in DESCENT, then select **Fast descent** and generate another packet.

## Architecture
- `simulator.py`: flight profile and telemetry packet generation
- `alerts.py`: threshold-based alert evaluation
- `app.py`: Streamlit ground-station user interface
- `tests/`: automated unit tests
- `data/`: example telemetry dataset
- `docs/`: architecture diagram

## Simplifying assumptions
- One simulation step represents one second of mission time.
- The altitude profile is a piecewise linear educational model.
- Temperature and pressure are illustrative approximations with small seeded noise.
- Battery consumption is a simplified linear drain model.
- Alerts use configurable example thresholds; they are not certified safety limits.
