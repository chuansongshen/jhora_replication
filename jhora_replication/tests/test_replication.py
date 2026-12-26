"""Parametrized tests for planetary longitudes.

Loads a reference chart from ``cases/case*.txt`` and compares main-body
longitudes against :func:`jhora_replication.engine.generate_chart`.

For each main body the absolute difference must be less than or equal to
``5`` degrees.
"""

from __future__ import annotations

import pathlib
import re

import pytest

from jhora_replication.engine import generate_chart
from jhora_replication.tests.test_jhora_samples import (
    _discover_case_samples,
    _parse_birth_data,
)

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "jhora.ini"
_CASE_DIR = PROJECT_ROOT / "cases"
_CASE_FILES = [_CASE_DIR / name for name in _discover_case_samples(_CASE_DIR)]
SAMPLE_TXT = _CASE_FILES[0] if _CASE_FILES else _CASE_DIR / "case1.txt"
pytestmark = pytest.mark.skipif(
    not SAMPLE_TXT.is_file(),
    reason="cases/ 下未找到 case*.txt，跳过 JHora 案例对照测试",
)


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
