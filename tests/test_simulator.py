import pandas as pd
from simulator import CanSatSimulator, FlightConfig, calculate_descent_rate


def test_flight_starts_at_ground_and_lands():
    df = CanSatSimulator().generate_flight()
    assert df.iloc[0]["altitude_m"] == 0
    assert df.iloc[-1]["altitude_m"] == 0
    assert df.iloc[-1]["flight_phase"] == "LANDED"


def test_flight_has_all_phases():
    df = CanSatSimulator().generate_flight()
    assert set(["ASCENT", "APOGEE", "DESCENT", "LANDED"]).issubset(set(df["flight_phase"]))


def test_packet_ids_are_unique():
    df = CanSatSimulator().generate_flight()
    assert df["packet_id"].is_unique


def test_data_is_marked_simulated():
    df = CanSatSimulator().generate_flight()
    assert set(df["data_source"]) == {"SIMULATED"}


def test_seed_is_reproducible_for_measurements():
    a = CanSatSimulator(FlightConfig(seed=7)).generate_flight()
    b = CanSatSimulator(FlightConfig(seed=7)).generate_flight()
    pd.testing.assert_series_equal(a["altitude_m"], b["altitude_m"])
    pd.testing.assert_series_equal(a["temperature_c"], b["temperature_c"])


def test_descent_rate_is_nonnegative():
    df = CanSatSimulator().generate_flight()
    rate = calculate_descent_rate(df)
    assert (rate >= 0).all()
