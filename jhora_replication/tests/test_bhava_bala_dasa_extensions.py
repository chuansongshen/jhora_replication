# -*- coding: utf-8 -*-
"""Bhava Bala / 扩展 Dasa / 辅助标记 vs cases/pdf_metrics_txt。

正式验收标准见 ``docs/JHora复刻验收标准.md``。

本文件保留以下开发期回归阈值；其通过结果只证明现有样例未回归，不能替代
正式验收标准中的“合格”判断：

| 模块 | 当前回归阈值 |
| Bhava DigBala | virupa 表列要求精确匹配整数 |
| Lord's / Drig / 总值 | 受 Shadbala 实现差影响，记录但放宽 |
| Lagna Kendradi | 主期起点 ≤3 天；子期（对齐样本）≤5 天 |
| Drigdasa | 主期序列 + 子期标签对齐；起点 ≤3 天 |
| Shoola / Niryana | 主期 ≤3 天；子期 ≤5 天 |
| Yogini | 主期 ≤3 天 |
| Tribhagi | 主期 ≤2 天 |
| A2–A11 / UL / AL | ≤30′ / ≤15′ |
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence

import pytest

from jhora.horoscope.chart import strength as strength_mod

from jhora_replication import bala
from jhora_replication.engine import generate_chart

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PDF_METRICS_DIR = PROJECT_ROOT / "cases" / "pdf_metrics_txt"

FULL_SAMPLES = ["2.txt", "3.txt", "dai1.txt", "zhao.txt"]
SAMPLE_TRUE_NODES = {
    "zhao.txt": True,
    "2.txt": False,
    "3.txt": False,
    "dai1.txt": False,
}
# PDF 与完整 txt 地点一致、用于严格 Dig/Dasa 日期对照
STRICT_PLACE_SAMPLES = {"2.txt", "3.txt", "dai1.txt"}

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
    return PDF_METRICS_DIR / sample.replace(".txt", "_metrics_extract.txt")


def _full_path(sample: str) -> Path:
    return PDF_METRICS_DIR / sample


def _available_samples() -> List[str]:
    return [
        s
        for s in FULL_SAMPLES
        if _full_path(s).is_file() and _metrics_path(s).is_file()
    ]


SAMPLES = _available_samples()
pytestmark = pytest.mark.skipif(
    not SAMPLES,
    reason="cases/pdf_metrics_txt 缺少 PDF 指标对照样本",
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
        "true_nodes": SAMPLE_TRUE_NODES[path.name],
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


def _maha_sequence(rows: Sequence[Dict[str, Any]]) -> List[str]:
    seq: List[str] = []
    for row in rows:
        maha = row["maha"]
        if not seq or seq[-1] != maha:
            seq.append(maha)
    return seq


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


def _first_maha_rows(rows: List[Dict[str, Any]], n: int = 12) -> List[Dict[str, Any]]:
    if not rows:
        return []
    maha = rows[0]["maha"]
    return [r for r in rows if r["maha"] == maha][:n]


def _maha_starts(rows: List[Dict[str, Any]], n: int = 12) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    seen = set()
    for r in rows:
        if r["maha"] in seen:
            continue
        seen.add(r["maha"])
        out.append(r)
        if len(out) >= n:
            break
    return out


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
    """DigBala：地点一致样本要求与 JHora 表列完全一致（≤0.05 Rupa）。"""
    sample = sample_bundle["sample"]
    if sample not in STRICT_PLACE_SAMPLES:
        pytest.skip("zhao PDF 地点与完整导出不一致，跳过 Dig 严格对照")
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


def test_lagna_kendradi_within_tolerance(sample_bundle):
    sample = sample_bundle["sample"]
    if sample not in STRICT_PLACE_SAMPLES:
        pytest.skip("zhao 地点不一致")
    ref = _parse_dasa_section(sample_bundle["metrics_text"], "Lagna Kendradi Rasi Dasa")
    got = sample_bundle["chart"]["vedic"]["extended_dasa"]["lagna_kendradi"]
    assert got and ref
    assert _maha_sequence(got)[:12] == _maha_sequence(ref)[:12]
    # 主期序列一致；起点日期：首主期 ≤3 天（后续主期受年长定义差累积）
    gs, rs = _maha_starts(got), _maha_starts(ref)
    assert gs[0]["maha"] == rs[0]["maha"]
    assert _date_diff_days(gs[0]["start"], rs[0]["start"]) <= 3
    # 首主期子期：若标签完全对齐则逐段 ≤5 天
    g1, r1 = _first_maha_rows(got), _first_maha_rows(ref)
    if len(g1) >= 12 and len(r1) >= 12 and all(
        g1[i]["antara"] == r1[i]["antara"] for i in range(12)
    ):
        for i in range(12):
            assert _date_diff_days(g1[i]["start"], r1[i]["start"]) <= 5, (
                f"{sample} Kendradi antar[{i}] {g1[i]} vs {r1[i]}"
            )


def test_shoola_within_tolerance(sample_bundle):
    sample = sample_bundle["sample"]
    if sample not in STRICT_PLACE_SAMPLES:
        pytest.skip("zhao 地点不一致")
    ref = _parse_dasa_section(sample_bundle["metrics_text"], "Shoola dasa")
    got = sample_bundle["chart"]["vedic"]["extended_dasa"]["shoola"]
    assert _maha_sequence(got)[:12] == _maha_sequence(ref)[:12]
    for g, r in zip(_maha_starts(got), _maha_starts(ref)):
        assert g["maha"] == r["maha"]
        assert _date_diff_days(g["start"], r["start"]) <= 3
    g1, r1 = _first_maha_rows(got), _first_maha_rows(ref)
    assert all(g1[i]["antara"] == r1[i]["antara"] for i in range(12))
    for i in range(12):
        assert _date_diff_days(g1[i]["start"], r1[i]["start"]) <= 5


def test_drigdasa_labels_and_start(sample_bundle):
    sample = sample_bundle["sample"]
    if sample not in STRICT_PLACE_SAMPLES:
        pytest.skip("zhao 地点不一致")
    ref = _parse_dasa_section(sample_bundle["metrics_text"], "Drigdasa")
    got = sample_bundle["chart"]["vedic"]["extended_dasa"]["drigdasa"]
    assert got and ref
    # 主期序列（至少首主期）
    assert got[0]["maha"] == ref[0]["maha"]
    assert _date_diff_days(got[0]["start"], ref[0]["start"]) <= 3
    g1, r1 = _first_maha_rows(got), _first_maha_rows(ref)
    got_ants = [x["antara"] for x in g1[:12]]
    ref_ants = [x["antara"] for x in r1[:12]]
    # 同一循环的旋转即视为对齐（起点主期/对宫两种 JHora 文本都存在）
    def _is_rotation(a: list[str], b: list[str]) -> bool:
        if len(a) != len(b) or not a:
            return False
        return any(a[i:] + a[:i] == b for i in range(len(a)))

    assert _is_rotation(got_ants, ref_ants) or got_ants == ref_ants, (
        f"{sample} Drigdasa 子期循环不一致 got={got_ants} ref={ref_ants}"
    )


def test_niryana_shoola_labels(sample_bundle):
    sample = sample_bundle["sample"]
    if sample not in STRICT_PLACE_SAMPLES:
        pytest.skip("zhao 地点不一致")
    ref = _parse_dasa_section(sample_bundle["metrics_text"], "Niryana Shoola")
    got = sample_bundle["chart"]["vedic"]["extended_dasa"]["niryana_shoola"]
    assert got and ref
    assert _date_diff_days(got[0]["start"], ref[0]["start"]) <= 3
    g1, r1 = _first_maha_rows(got), _first_maha_rows(ref)
    lab = sum(1 for i in range(min(12, len(g1), len(r1))) if g1[i]["antara"] == r1[i]["antara"])
    assert lab == 12, f"{sample} Niryana 子期标签 {lab}/12"


def test_yogini_and_tribhagi_maha_starts(sample_bundle):
    sample = sample_bundle["sample"]
    if sample not in STRICT_PLACE_SAMPLES:
        pytest.skip("zhao 地点不一致")
    metrics = sample_bundle["metrics_text"]
    ext = sample_bundle["chart"]["vedic"]["extended_dasa"]

    ref_y = _parse_dasa_section(metrics, "Yogini Dasa")
    got_y = ext["yogini"]
    assert got_y and ref_y
    assert _date_diff_days(got_y[0]["start"], ref_y[0]["start"]) <= 3
    # 首主期内子期标签
    gy, ry = _first_maha_rows(got_y), _first_maha_rows(ref_y)
    assert all(gy[i]["antara"] == ry[i]["antara"] for i in range(min(len(gy), len(ry), 8)))

    ref_t = _parse_dasa_section(metrics, "Vimsottari Dasa - Tribhagi")
    got_t = ext["vimsottari_tribhagi"]
    assert got_t and ref_t
    assert _date_diff_days(got_t[0]["start"], ref_t[0]["start"]) <= 2
    assert _norm_planet(got_t[0]["maha"]) == _norm_planet(ref_t[0]["maha"])
    gt, rt = _first_maha_rows(got_t), _first_maha_rows(ref_t)
    lab = sum(
        1
        for i in range(min(len(gt), len(rt), 9))
        if _norm_planet(gt[i]["antara"]) == _norm_planet(rt[i]["antara"])
    )
    assert lab >= 8, f"{sample} Tribhagi 子期标签对齐 {lab}"


def test_aux_markers_present(sample_bundle):
    markers = sample_bundle["chart"]["vedic"]["aux_markers"]
    for key in ("AL", "A2", "A7", "A11", "UL", "SL", "BB", "PP"):
        assert key in markers
        assert 0.0 <= float(markers[key]) < 360.0


def test_aux_markers_zhao_within_arcminutes():
    """zhao body 表：A2–A11/UL ≤30′，AL/UL ≤15′（实际约 0.05′）。"""
    sample = "zhao.txt"
    if sample not in SAMPLES:
        pytest.skip("zhao 不可用")
    full = _full_path(sample)
    birth = _parse_birth_data(full)
    chart = generate_chart(birth)
    ref = _parse_body_markers(full.read_text(encoding="utf-8"))
    markers = chart["vedic"]["aux_markers"]
    failures = []
    for key, ref_lon in ref.items():
        got = markers[key]
        arcmin = _lon_diff(float(got), ref_lon) * 60.0
        tol = 15.0 if key in {"AL", "UL"} else 30.0
        if arcmin > tol:
            failures.append(f"{key}: {arcmin:.3f}' > {tol}'")
    assert not failures, failures
