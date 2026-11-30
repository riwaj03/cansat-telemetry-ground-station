from alerts import evaluate_packet, AlertThresholds


def packet(**overrides):
    p = {"packet_id": 1, "temperature_c": 24.0, "battery_pct": 80.0,
         "altitude_m": 100.0, "flight_phase": "ASCENT"}
    p.update(overrides)
    return p


def test_no_alert_for_normal_packet():
    assert evaluate_packet(packet()) == []


def test_high_temperature_warning():
    alerts = evaluate_packet(packet(temperature_c=38))
    assert any(a["code"] == "TEMP_HIGH" for a in alerts)


def test_critical_temperature():
    alerts = evaluate_packet(packet(temperature_c=55))
    assert any(a["severity"] == "CRITICAL" for a in alerts)


def test_low_battery_warning():
    alerts = evaluate_packet(packet(battery_pct=20))
    assert any(a["code"] == "BATTERY_LOW" for a in alerts)


def test_critical_battery():
    alerts = evaluate_packet(packet(battery_pct=10))
    assert any(a["code"] == "BATTERY_CRITICAL" for a in alerts)


def test_excessive_descent_rate():
    alerts = evaluate_packet(packet(), descent_rate_mps=15)
    assert any(a["code"] == "DESCENT_RATE_HIGH" for a in alerts)


def test_custom_thresholds():
    thresholds = AlertThresholds(warning_temp_c=30)
    alerts = evaluate_packet(packet(temperature_c=31), thresholds=thresholds)
    assert any(a["code"] == "TEMP_HIGH" for a in alerts)


def test_diagnostic_high_temperature_scenario_triggers_warning():
    alerts = evaluate_packet(packet(temperature_c=42.0))
    assert any(a["code"] == "TEMP_HIGH" and a["severity"] == "WARNING" for a in alerts)


def test_diagnostic_low_battery_scenario_triggers_critical():
    alerts = evaluate_packet(packet(battery_pct=12.0))
    assert any(a["code"] == "BATTERY_CRITICAL" and a["severity"] == "CRITICAL" for a in alerts)


def test_diagnostic_excessive_descent_scenario_triggers_critical():
    alerts = evaluate_packet(packet(), descent_rate_mps=18.0)
    assert any(a["code"] == "DESCENT_RATE_HIGH" and a["severity"] == "CRITICAL" for a in alerts)


def test_history_detects_descent_rate_from_consecutive_packets():
    import pandas as pd
    from alerts import evaluate_history

    history = pd.DataFrame([
        {"packet_id": 1, "mission_time_s": 1, "altitude_m": 100.0,
         "temperature_c": 24.0, "battery_pct": 90.0},
        {"packet_id": 2, "mission_time_s": 2, "altitude_m": 80.0,
         "temperature_c": 24.0, "battery_pct": 89.0},
    ])
    alerts = evaluate_history(history)
    assert any(a["code"] == "DESCENT_RATE_HIGH" for a in alerts)
