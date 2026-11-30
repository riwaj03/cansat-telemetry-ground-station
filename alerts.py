"""Threshold-based telemetry alert engine."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
import pandas as pd


@dataclass(frozen=True)
class AlertThresholds:
    warning_temp_c: float = 35.0
    critical_temp_c: float = 50.0
    warning_battery_pct: float = 25.0
    critical_battery_pct: float = 15.0
    maximum_altitude_m: float = 550.0
    maximum_descent_rate_mps: float = 12.0


def evaluate_packet(packet: dict, descent_rate_mps: float = 0.0,
                    thresholds: AlertThresholds | None = None) -> list[dict]:
    """Evaluate one telemetry packet and return zero or more alert records."""
    th = thresholds or AlertThresholds()
    alerts = []
    temp = float(packet["temperature_c"])
    battery = float(packet["battery_pct"])
    altitude = float(packet["altitude_m"])

    if temp >= th.critical_temp_c:
        alerts.append({"severity": "CRITICAL", "code": "TEMP_CRITICAL",
                       "message": f"Critical temperature: {temp:.1f} °C"})
    elif temp >= th.warning_temp_c:
        alerts.append({"severity": "WARNING", "code": "TEMP_HIGH",
                       "message": f"High temperature: {temp:.1f} °C"})

    if battery <= th.critical_battery_pct:
        alerts.append({"severity": "CRITICAL", "code": "BATTERY_CRITICAL",
                       "message": f"Critical battery level: {battery:.1f}%"})
    elif battery <= th.warning_battery_pct:
        alerts.append({"severity": "WARNING", "code": "BATTERY_LOW",
                       "message": f"Low battery level: {battery:.1f}%"})

    if altitude > th.maximum_altitude_m:
        alerts.append({"severity": "WARNING", "code": "ALTITUDE_LIMIT",
                       "message": f"Altitude threshold exceeded: {altitude:.1f} m"})

    if descent_rate_mps > th.maximum_descent_rate_mps:
        alerts.append({"severity": "CRITICAL", "code": "DESCENT_RATE_HIGH",
                       "message": f"Excessive descent rate: {descent_rate_mps:.1f} m/s"})

    return alerts


def evaluate_history(df: pd.DataFrame) -> list[dict]:
    """Evaluate all rows in chronological order and attach computed descent rate."""
    if df.empty:
        return []
    alerts = []
    previous_altitude = None
    previous_time = None
    for row in df.to_dict("records"):
        rate = 0.0
        if previous_altitude is not None:
            dt = max(1, int(row["mission_time_s"]) - int(previous_time))
            rate = max(0.0, (previous_altitude - float(row["altitude_m"])) / dt)
        for alert in evaluate_packet(row, rate):
            alerts.append({
                "packet_id": row["packet_id"],
                "mission_time_s": row["mission_time_s"],
                **alert
            })
        previous_altitude = float(row["altitude_m"])
        previous_time = row["mission_time_s"]
    return alerts
