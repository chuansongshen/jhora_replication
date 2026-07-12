"""Parametrized tests for planetary longitudes.

Loads a reference chart from ``cases/case*.txt`` and compares main-body
longitudes against :func:`jhora_replication.engine.generate_chart`.

For each main body the absolute difference must be less than or equal to
``5`` degrees.
"""

from __future__ import annotations

import pathlib
import re
from datetime import datetime

import pytest

from jhora_replication.engine import generate_chart
from jhora_replication.tests.test_jhora_samples import _discover_case_samples

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "jhora.ini"
_CASE_DIR = PROJECT_ROOT / "cases"
_CASE_FILES = [_CASE_DIR / name for name in _discover_case_samples(_CASE_DIR)]
SAMPLE_TXT = _CASE_FILES[0] if _CASE_FILES else _CASE_DIR / "case1.txt"
pytestmark = pytest.mark.skipif(
    not SAMPLE_TXT.is_file(),
    reason="cases/ 下未找到 case*.txt，跳过 JHora 案例对照测试",
)


def _parse_birth_data(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8")
    date_text = re.search(r"^Date:\s+(.+)$", text, re.MULTILINE).group(1).strip()
    time_text = re.search(r"^Time:\s+(.+)$", text, re.MULTILINE).group(1).strip()
    hour, minute, second = [int(part) for part in time_text.split(":")]
    place = re.search(
        r'^Place:\s+(\d+)\s+([EW])\s+(\d+)\'\s+(\d+)"\s*,\s*'
        r'(\d+)\s+([NS])\s+(\d+)\'\s+(\d+)"',
        text,
        re.MULTILINE,
    )
    if place is None:
        raise ValueError(f"无法解析出生地点: {path}")
    lon_deg, lon_dir, lon_min, lon_sec, lat_deg, lat_dir, lat_min, lat_sec = place.groups()
    lon = int(lon_deg) + int(lon_min) / 60 + int(lon_sec) / 3600
    lat = int(lat_deg) + int(lat_min) / 60 + int(lat_sec) / 3600
    if lon_dir == "W":
        lon = -lon
    if lat_dir == "S":
        lat = -lat
    date = datetime.strptime(date_text, "%B %d, %Y")
    tz_match = re.search(
        r"^Time Zone:\s+(\d+):(\d+):(\d+)\s+\((East|West)",
        text,
        re.MULTILINE,
    )
    if not tz_match:
        raise ValueError(f"无法解析时区: {path}")
    tz_offset = (
        int(tz_match.group(1))
        + int(tz_match.group(2)) / 60
        + int(tz_match.group(3)) / 3600
    )
    if tz_match.group(4) == "West":
        tz_offset = -tz_offset
    tz_value: int | float = (
        int(tz_offset) if float(tz_offset).is_integer() else tz_offset
    )
    ayanamsa_match = re.search(
        r"^Ayanamsa:\s+(\d+)-(\d+)-([\d.]+)",
        text,
        re.MULTILINE,
    )
    ayanamsa = None
    if ayanamsa_match:
        ayanamsa = (
            int(ayanamsa_match.group(1))
            + int(ayanamsa_match.group(2)) / 60
            + float(ayanamsa_match.group(3)) / 3600
        )
    return {
        "date": date.strftime("%Y-%m-%d"),
        "time": f"{hour:02d}:{minute:02d}:{second:02d}",
        "timezone": tz_value,
        "lat": lat,
        "lon": lon,
        "altitude": 0,
        "ayanamsa": ayanamsa,
        # case1–10 导出使用真交点
        "true_nodes": SAMPLE_TXT.name
        in {f"case{i}.txt" for i in range(1, 11)},
        "include_extended_metrics": False,
    }


@pytest.fixture(scope="module")
def birth_data() -> dict:
    """Birth data parsed from the first available cases/case*.txt sample."""
    return _parse_birth_data(SAMPLE_TXT)


SIGN_OFFSETS = {
    "Ar": 0.0,
    "Ta": 30.0,
    "Ge": 60.0,
    "Cn": 90.0,
    "Le": 120.0,
    "Vi": 150.0,
    "Li": 180.0,
    "Sc": 210.0,
    "Sg": 240.0,
    "Cp": 270.0,
    "Aq": 300.0,
    "Pi": 330.0,
}

MAIN_BODIES = [
    "Lagna",
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
    "Rahu",
    "Ketu",
]


def _dms_to_decimal(degree: str, sign: str, minutes: str, seconds: str) -> float:
    """Convert a body line fragment into absolute decimal degrees."""
    return (
        SIGN_OFFSETS[sign]
        + float(degree)
        + float(minutes) / 60.0
        + float(seconds) / 3600.0
    )


def _parse_reference_longitudes(path: pathlib.Path) -> dict[str, float]:
    refs: dict[str, float] = {}
    body_section = False
    # 兼容 "Jupiter (R) - AmK"、"Sun - AK" 等标注
    pattern = re.compile(
        r"^(Lagna|Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)"
        r"(?:\s*\([^)]*\))?"
        r"(?:\s*-\s*\S+)?"
        r"\s+(\d+)\s+([A-Za-z]{2})\s+(\d+)'\s+([\d.]+)\""
    )
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("Body") and "Longitude" in stripped:
            body_section = True
            continue
        if not body_section:
            continue
        if stripped.startswith("Notes") or stripped.startswith("---"):
            break
        match = pattern.match(stripped)
        if not match:
            continue
        name, deg, sign, minutes, seconds = match.groups()
        if name in MAIN_BODIES and name not in refs:
            refs[name] = _dms_to_decimal(deg, sign, minutes, seconds)
        if len(refs) == len(MAIN_BODIES):
            break
    return refs


def _angular_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def test_main_body_longitudes_within_five_degrees(birth_data: dict) -> None:
    chart = generate_chart(birth_data, config_path=CONFIG_PATH)
    actual = chart["vedic"]["planet_longitudes"]
    expected = _parse_reference_longitudes(SAMPLE_TXT)
    assert expected, f"未能从 {SAMPLE_TXT.name} 解析参考星位"
    failures = []
    for body in MAIN_BODIES:
        if body not in actual or body not in expected:
            failures.append(f"{body}: missing")
            continue
        diff = _angular_diff(float(actual[body]), expected[body])
        if diff > 5.0:
            failures.append(f"{body}: {diff:.4f}°")
    assert not failures, f"{SAMPLE_TXT.name} 超过 5°: {failures}"
