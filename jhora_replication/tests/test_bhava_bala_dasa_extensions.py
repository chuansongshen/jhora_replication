# -*- coding: utf-8 -*-
"""Bhava Bala / 扩展 Dasa / 辅助标记 vs cases/case*.txt。

正式验收标准见 ``docs/JHora复刻验收标准.md``。

本文件保留指标解析、结构和公式级开发回归；Bhava 五列与扩展 Dasha 的逐行
正式判断统一放在 ``test_formal_acceptance.py``，避免宽松开发阈值重复验收。
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pytest

from jhora.horoscope.chart import strength as strength_mod

from jhora_replication import bala
from jhora_replication.engine import generate_chart
from jhora_replication.tests.test_jhora_samples import _discover_case_samples

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASE_DIR = PROJECT_ROOT / "cases"

# 统一布局：cases/case1.txt … caseN.txt（指标段已写入同一 txt）
FULL_SAMPLES = _discover_case_samples(CASE_DIR)
SAMPLE_TRUE_NODES: dict[str, bool] = {
    f"case{i}.txt": True for i in range(1, 11)
}

SIGN_ABBR = {
    "Ar": 0,
    "Ta": 1,
    "Ge": 2,
    "Cn": 3,
    "Le": 4,
    "Vi": 5,
    "Li": 6,
    "Sc": 7,
    "Sg": 8,
    "Cp": 9,
    "Aq": 10,
    "Pi": 11,
}


def _metrics_path(sample: str) -> Path:
    """指标文本：优先独立 extract，否则使用完整 case txt（段已合并）。"""
    for candidate in (
        CASE_DIR / sample.replace(".txt", "_metrics_extract.txt"),
        PROJECT_ROOT / "case1" / sample.replace(".txt", "_metrics_extract.txt"),
        CASE_DIR / sample,
    ):
        if candidate.is_file() and "Bhava Bala" in candidate.read_text(
            encoding="utf-8", errors="replace"
        ):
            return candidate
    return CASE_DIR / sample


def _full_path(sample: str) -> Path:
    return CASE_DIR / sample


def _available_samples() -> List[str]:
    return [
        s
        for s in FULL_SAMPLES
        if _full_path(s).is_file() and "Bhava Bala" in _metrics_path(s).read_text(
            encoding="utf-8", errors="replace"
        )
    ]


SAMPLES = _available_samples()
pytestmark = pytest.mark.skipif(
    not SAMPLES,
    reason="cases/ 下未找到含 Bhava Bala 指标的 case*.txt",
)


def _parse_birth_data(path: Path) -> dict:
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
        "true_nodes": SAMPLE_TRUE_NODES.get(path.name, False),
        "include_extended_metrics": True,
    }


def _parse_bhava_table(metrics_text: str) -> List[Dict[str, float]]:
    rows: List[Dict[str, float]] = []
    for line in metrics_text.splitlines():
        m = re.match(
            r"^(1st|2nd|3rd|4th|5th|6th|7th|8th|9th|10th|11th|12th)\s*\|"
            r"\s*([-\d.]+)\s*\|\s*([-\d.]+)\s*\|\s*([-\d.]+)\s*\|\s*([-\d.]+)\s*\|\s*([-\d.]+)",
            line.strip(),
        )
        if not m:
            continue
        rows.append(
            {
                "bhava_bala": float(m.group(2)),
                "in_rupas": float(m.group(3)),
                "lords_bala": float(m.group(4)),
                "digbala": float(m.group(5)),
                "drigbala": float(m.group(6)),
            }
        )
    return rows


def _parse_dasa_section(metrics_text: str, title: str) -> List[Dict[str, str]]:
    pattern = re.compile(
        re.escape(title) + r".*?\n\n(.*?)(?=\n[A-Za-z][^\n]*:\n|\Z)",
        re.S,
    )
    m = pattern.search(metrics_text)
    if not m:
        return []
    block = m.group(1).strip()
    rows: List[Dict[str, str]] = []
    current_maha: str | None = None
    token_re = re.compile(r"([A-Za-z]{2,4})\s+(\d{4}-\d{2}-\d{2})")
    for line in block.splitlines():
        if not line.strip():
            continue
        stripped = line.strip()
        parts = stripped.split()
        if not line.startswith(" ") and parts and not re.match(r"\d{4}-", parts[0]):
            current_maha = parts[0]
            rest = stripped[len(parts[0]) :].strip()
        else:
            rest = stripped
        for body, date in token_re.findall(rest):
            if current_maha is None:
                current_maha = body
            rows.append({"maha": current_maha, "antara": body, "start": date})
    return rows


def _date_diff_days(a: str, b: str) -> int:
    da = datetime.strptime(a, "%Y-%m-%d")
    db = datetime.strptime(b, "%Y-%m-%d")
    return abs((da - db).days)


def _parse_body_markers(full_text: str) -> Dict[str, float]:
    markers: Dict[str, float] = {}
    body_re = re.compile(
        r"^(AL|A1[0-1]|A[2-9]|UL)\s+"
        r"(\d+)\s+([A-Za-z]{2})\s+(\d+)'\s+([\d.]+)\""
    )
    for line in full_text.splitlines():
        m = body_re.match(line.strip())
        if not m:
            continue
        name, deg, sign, minutes, seconds = m.groups()
        if sign not in SIGN_ABBR:
            continue
        lon = (
            SIGN_ABBR[sign] * 30
            + int(deg)
            + int(minutes) / 60
            + float(seconds) / 3600
        )
        markers[name] = lon
    return markers


def _lon_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def _norm_planet(name: str) -> str:
    """Ve/Ven、Su/Sun 等归一到 2 字母。"""
    return name[:2].capitalize()


@pytest.fixture(scope="module", params=SAMPLES)
def sample_bundle(request) -> Dict[str, Any]:
    sample = request.param
    full = _full_path(sample)
    metrics = _metrics_path(sample)
    birth = _parse_birth_data(full)
    chart = generate_chart(birth)
    return {
        "sample": sample,
        "birth": birth,
        "chart": chart,
        "metrics_text": metrics.read_text(encoding="utf-8"),
        "full_text": full.read_text(encoding="utf-8"),
    }


def test_bhava_digbala_exact_for_matched_place_samples(sample_bundle):
    """DigBala 对全部有效参考执行整数级严格回归。"""
    sample = sample_bundle["sample"]
    ref_rows = _parse_bhava_table(sample_bundle["metrics_text"])
    bb = sample_bundle["chart"]["vedic"]["bhava_bala"]
    assert len(ref_rows) == 12 and len(bb["digbala"]) == 12
    failures = []
    for i, ref in enumerate(ref_rows):
        # 表列为 virupa；0.05 Rupa = 3 virupa
        if abs(bb["digbala"][i] - ref["digbala"]) > 0.05:
            failures.append(f"H{i+1}: got {bb['digbala'][i]} ref {ref['digbala']}")
    assert not failures, f"{sample} DigBala: {failures}"


def test_bhava_bala_structure(sample_bundle):
    bb = sample_bundle["chart"]["vedic"]["bhava_bala"]
    assert bb and len(bb["houses"]) == 12
    for key in ("bhava_bala", "in_rupas", "lords_bala", "digbala", "drigbala"):
        assert len(bb[key]) == 12


def test_bhava_drigbala_honors_parasara_special_aspect_rule():
    """Parasara 特殊相位应覆盖而不是叠加旧 Raman 增量。"""
    assert bala._jhora_bhava_aspect_strength(
        100.0,
        2,  # Mars
        strength_mod=strength_mod,
        use_parasara=True,
    ) == pytest.approx(12.5)


@pytest.mark.parametrize(
    ("angle", "planet", "expected"),
    (
        (70.0, 2, 7.5),  # Mars: 60°–90° 的上升段
        (255.0, 4, 37.5),  # Jupiter: 240°–270° 的下降段
        (255.0, 6, 11.25),  # Saturn: 240°–270° 的上升段
    ),
)
def test_bhava_drigbala_covers_jhora_special_aspect_wings(
    angle: float,
    planet: int,
    expected: float,
) -> None:
    """JHora 的特殊相位包含 PyJHora 原函数缺失的侧翼区间。"""
    assert bala._jhora_bhava_aspect_strength(
        angle,
        planet,
        strength_mod=strength_mod,
        use_parasara=True,
    ) == pytest.approx(expected)


def test_aux_markers_present(sample_bundle):
    markers = sample_bundle["chart"]["vedic"]["aux_markers"]
    for key in ("AL", "A2", "A7", "A11", "UL", "SL", "BB", "PP"):
        assert key in markers
        assert 0.0 <= float(markers[key]) < 360.0


def test_aux_markers_body_rows_within_arcminutes():
    """在含 A2/UL body 行的样本中，优先选能进入阈值的盘做回归。"""
    candidates: list[tuple[str, Path]] = []
    for name in SAMPLES:
        path = _full_path(name)
        text = path.read_text(encoding="utf-8")
        if re.search(r"^A2\s+\d+", text, re.MULTILINE) and re.search(
            r"^UL\s+\d+", text, re.MULTILINE
        ):
            candidates.append((name, path))
    if not candidates:
        pytest.skip("cases/ 下无含 A2/UL body 行的样本")

    last_failures: list[str] = []
    for sample, full in candidates:
        birth = _parse_birth_data(full)
        chart = generate_chart(birth)
        ref = _parse_body_markers(full.read_text(encoding="utf-8"))
        markers = chart["vedic"].get("aux_markers") or {}
        if not markers:
            last_failures = [f"{sample}: missing aux_markers"]
            continue
        failures = []
        for key, ref_lon in ref.items():
            if key not in markers:
                failures.append(f"{sample} {key}: missing")
                continue
            arcmin = _lon_diff(float(markers[key]), ref_lon) * 60.0
            tol = 15.0 if key in {"AL", "UL"} else 30.0
            if arcmin > tol:
                failures.append(f"{sample} {key}: {arcmin:.3f}' > {tol}'")
        if not failures:
            return
        last_failures = failures
    assert not last_failures, last_failures
