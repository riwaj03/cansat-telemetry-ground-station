# Project Status

## Project
CanSat Telemetry Monitoring and Visualization System Using Python

## Current implementation
- [x] Deterministic simulated flight profile
- [x] Mission phases: ASCENT, APOGEE, DESCENT, LANDED
- [x] Telemetry packets with IDs, timestamps and SIMULATED source label
- [x] Temperature, pressure, altitude and battery simulation
- [x] Descent-rate calculation
- [x] Threshold-based warning and critical alerts
- [x] Streamlit dashboard
- [x] Fault-injection controls
- [x] Telemetry and alert CSV export
- [x] Unit tests for simulator and alert engine
- [x] README and architecture diagram

## Verification still required on the target laptop
- [ ] Install dependencies
- [ ] Run `py -m pytest -q`
- [ ] Launch Streamlit dashboard
- [ ] Verify charts, buttons and CSV downloads in browser
- [ ] Capture actual screenshots for report and presentation

## Limitations
This is a software-only educational simulation. No physical CanSat hardware, sensors, radio link or real satellite data are used. The simplified flight and environmental models are illustrative, not validated for actual flight operations.
