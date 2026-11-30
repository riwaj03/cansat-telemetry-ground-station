"""Deterministic CanSat flight and telemetry simulation.

All generated readings are illustrative and are not measurements from real hardware.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
import numpy as np
import pandas as pd


@dataclass
class FlightConfig:
    ascent_seconds: int = 20
    apogee_hold_seconds: int = 4
    descent_seconds: int = 50
    maximum_altitude_m: float = 500.0
    battery_start_pct: float = 100.0
    battery_drain_pct_per_second: float = 0.35
    seed: int = 42


class CanSatSimulator:
    """Generate repeatable telemetry packets for an illustrative CanSat mission."""

    def __init__(self, config: Optional[FlightConfig] = None):
        self.config = config or FlightConfig()
        self.rng = np.random.default_rng(self.config.seed)
        self.mission_time = 0
        self.packet_id = 0
        self.started_at = datetime.now(timezone.utc)

    @property
    def total_duration(self) -> int:
        c = self.config
        return c.ascent_seconds + c.apogee_hold_seconds + c.descent_seconds

    def _flight_state(self, t: int):
        c = self.config
        if t <= c.ascent_seconds:
            fraction = t / max(c.ascent_seconds, 1)
            altitude = c.maximum_altitude_m * fraction
            phase = "ASCENT"
        elif t <= c.ascent_seconds + c.apogee_hold_seconds:
            altitude = c.maximum_altitude_m
            phase = "APOGEE"
        elif t < self.total_duration:
            elapsed = t - c.ascent_seconds - c.apogee_hold_seconds
            fraction = elapsed / max(c.descent_seconds, 1)
            altitude = c.maximum_altitude_m * (1 - fraction)
            phase = "DESCENT"
        else:
            altitude = 0.0
            phase = "LANDED"
        return max(0.0, float(altitude)), phase

    def next_packet(self, fault: Optional[str] = None) -> dict:
        """Return one packet. fault may be high_temp, low_battery or fast_descent."""
        t = min(self.mission_time, self.total_duration)
        altitude, phase = self._flight_state(t)

        # Simplified illustrative environmental model, not a validated atmospheric model.
        temperature = 24.0 - (altitude / 500.0) * 3.3 + self.rng.normal(0, 0.25)
        pressure = 1013.25 - (altitude * 0.118) + self.rng.normal(0, 0.35)
        battery = max(0.0, self.config.battery_start_pct -
                      self.config.battery_drain_pct_per_second * t +
                      self.rng.normal(0, 0.08))

        if fault == "high_temp":
            temperature = 42.0 + self.rng.normal(0, 0.2)
        elif fault == "low_battery":
            battery = 12.0
        elif fault == "fast_descent" and phase == "DESCENT":
            # The fault is represented in the reported altitude trajectory on the next packet.
            altitude = max(0.0, altitude - 25.0)

        self.packet_id += 1
        packet = {
            "packet_id": self.packet_id,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mission_time_s": t,
            "altitude_m": round(altitude, 2),
            "temperature_c": round(float(temperature), 2),
            "pressure_hpa": round(max(0.0, float(pressure)), 2),
            "battery_pct": round(float(np.clip(battery, 0, 100)), 2),
            "flight_phase": phase,
            "data_source": "SIMULATED",
        }
        if self.mission_time < self.total_duration:
            self.mission_time += 1
        return packet

    def generate_flight(self) -> pd.DataFrame:
        """Generate a complete flight profile from launch through landing."""
        packets = [self.next_packet() for _ in range(self.total_duration + 1)]
        df = pd.DataFrame(packets)
        df["descent_rate_mps"] = -df["altitude_m"].diff().fillna(0)
        return df


def calculate_descent_rate(df: pd.DataFrame) -> pd.Series:
    """Calculate positive descent speed in m/s from sequential altitude readings."""
    if df.empty:
        return pd.Series(dtype=float)
    return (-df["altitude_m"].diff().fillna(0)).clip(lower=0)
