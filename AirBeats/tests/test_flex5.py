# 5-flex sensor unit tests — run with: python tests/test_flex5.py
import csv
import json
import os
import sys
import tempfile
from dataclasses import asdict

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))

import config
from acquisition.serial_reader import SerialReader
from processing.calibration import Calibration
from music.mapping import MusicalMapping
from storage.data_logger import DataLogger

print("=" * 60)
print("5-Flex Sensor Unit Tests")
print("=" * 60)

# =============================================================================
# Test 1: SerialReader._parse_line (13-field valid vs 12-field legacy)
# =============================================================================
print()
reader = SerialReader()

line_13 = "12345,512,310,300,320,305,315,0.12,-0.98,0.05,1.5,-2.5,3.25"
pkt = reader._parse_line(line_13)
assert pkt is not None, "Expected 13-field line to parse successfully"
assert pkt["timestamp_ms"] == 12345
assert pkt["pressure"] == 512
assert len(pkt["flex"]) == 5, f"Expected 5 flex values, got {len(pkt['flex'])}"
assert pkt["flex"] == [310, 300, 320, 305, 315], f"Unexpected flex values: {pkt['flex']}"
assert pkt["accelerometer"] == [0.12, -0.98, 0.05], f"Unexpected accel: {pkt['accelerometer']}"
assert pkt["gyroscope"] == [1.5, -2.5, 3.25], f"Unexpected gyro: {pkt['gyroscope']}"

line_12 = "12345,512,310,300,320,305,0.12,-0.98,0.05,1.5,-2.5,3.25"
pkt_bad = reader._parse_line(line_12)
assert pkt_bad is None, f"Expected 12-field line to return None, got {pkt_bad}"
print("  PASS: SerialReader._parse_line accepts 13 fields and rejects 12 fields")

# =============================================================================
# Test 2: Calibration.load() on a 4-flex JSON appends default Flex5
# =============================================================================
print()
with tempfile.TemporaryDirectory() as tmpdir:
    legacy_path = os.path.join(tmpdir, "legacy_4flex.json")
    cal_src = Calibration()
    legacy_data = {
        "flex": [asdict(f) for f in cal_src.flex[:4]],
        "pressure": asdict(cal_src.pressure),
        "imu": asdict(cal_src.imu),
    }
    with open(legacy_path, "w", encoding="utf-8") as fh:
        json.dump(legacy_data, fh)

    cal_loaded = Calibration()
    ok = cal_loaded.load(legacy_path)
    assert ok, "Calibration.load() should succeed on 4-flex JSON"
    assert len(cal_loaded.flex) == 5, f"Expected 5 flex profiles, got {len(cal_loaded.flex)}"
    assert cal_loaded.flex[4].name == "Flex5", f"Expected 5th profile named Flex5, got {cal_loaded.flex[4].name}"
    assert cal_loaded.flex[4].straight_adc == 315.0
    assert cal_loaded.flex[4].bent_adc == 352.0
    assert cal_loaded.flex[4].is_calibrated is False
print("  PASS: Calibration.load() of 4-flex JSON appends default Flex5 profile")

# =============================================================================
# Test 3: MusicalMapping triggers finger 4 -> MIDI 70 (Bb4)
# =============================================================================
print()
mapping = MusicalMapping(scale_name="pentatonic_minor", root_note=60, base_octave=0)
state = mapping.update({
    "flex_pct": [0.0, 0.0, 0.0, 0.0, 0.9],
    "pressure_pct": 0.5,
    "roll": 0.0,
    "pitch": 0.0,
    "motion_intensity": 0.0,
    "gesture_id": -1,
    "gesture_name": "UNKNOWN",
})
active = state["active_notes"]
assert len(active) == 1, f"Expected 1 active note, got {active}"
assert active[0]["finger"] == 4, f"Expected finger 4, got {active[0]['finger']}"
assert active[0]["midi_note"] == 70, f"Expected MIDI note 70, got {active[0]['midi_note']}"
print("  PASS: MusicalMapping triggers finger 4 at MIDI 70 for flex_pct[4]=0.9")

# =============================================================================
# Test 4: DataLogger writes rows matching header length for 5-flex packet
# =============================================================================
print()
with tempfile.TemporaryDirectory() as tmpdir:
    logger = DataLogger(recording_dir=tmpdir)
    csv_path = logger.start()
    processed_packet = {
        "timestamp_ms": 1000,
        "pressure": 400,
        "flex": [310, 300, 320, 305, 352],
        "accelerometer": [0.0, -1.0, 0.0],
        "gyroscope": [0.0, 0.0, 0.0],
        "flex_pct": [0.0, 0.0, 0.0, 0.0, 1.0],
        "pressure_pct": 0.4,
        "accel_cal": [0.0, -1.0, 0.0],
        "gyro_cal": [0.0, 0.0, 0.0],
        "flex_filtered": [310.0, 300.0, 320.0, 305.0, 352.0],
        "pressure_filtered": 400.0,
        "accel_filtered": [0.0, -1.0, 0.0],
        "gyro_filtered": [0.0, 0.0, 0.0],
        "roll": 0.0,
        "pitch": 0.0,
        "yaw_gyro": 0.0,
        "gyro_magnitude": 0.0,
        "accel_magnitude": 1.0,
        "motion_intensity": 0.0,
        "is_moving": False,
        "gesture_id": -1,
        "gesture_name": "UNKNOWN",
        "gesture_confidence": 0.0,
        "musical_state": state,
    }
    logger.log(processed_packet)
    logger.stop()

    with open(csv_path, "r", newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert len(rows) == 2, f"Expected header + 1 data row, got {len(rows)} rows"
    header_len = len(rows[0])
    row_len = len(rows[1])
    assert row_len == header_len, f"Row length {row_len} != header length {header_len}"
    assert "Flex5" in rows[0] and "flex5_pct" in rows[0] and "flex5_filt" in rows[0]
print(f"  PASS: DataLogger row length ({row_len}) equals header length ({header_len})")

print()
print("=" * 60)
print("All 5-flex sensor tests passed.")
print("=" * 60)
