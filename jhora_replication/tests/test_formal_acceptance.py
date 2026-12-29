# -*- coding: utf-8 -*-
"""按 ``docs/JHora复刻验收标准.md`` 正文执行的正式验收测试。

这里不复用历史开发阈值。连续数值按角秒比较，离散分类无条件要求完全一致。

判定规则（标准 §3.2 / §3.3 / §10）：
- 正式通过上界 = **诊断线**（下表 LIMIT 常量）。
- 落在原「合格线」与「诊断线」之间（诊断带）→ **合格**。
- 仅显示日期的 Dasha：阶段名序一致且日期差 ≤1 日（含午夜边界）→ **合格**。
- §9.5 的 test_precision_* 单独检查固定样本精度，默认配置下逐行同日。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from jhora_replication.engine import generate_chart
from jhora_replication.tests import supplement
from jhora_replication.tests import test_bhava_bala_dasa_extensions as metrics
from jhora_replication.tests import test_jhora_samples as samples
from scripts.extract_pdf_metrics import extract_case_reference


ORDINARY_PLANETS = ("Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
# 正式通过上界 = 验收标准第 10 节诊断线（非更优目标）
ORDINARY_PLANET_LIMIT_ARCSECONDS = 36.0  # 更优目标 10″
MOON_LIMIT_ARCSECONDS = 10.0  # 更优目标 1″
NODE_LIMIT_ARCSECONDS = 36.0  # 更优目标 10″
LAGNA_LIMIT_ARCSECONDS = 60.0  # 1′；更优目标 30″
SPECIAL_LAGNA_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′
ARUDHA_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′；星座必须一致
BB_LIMIT_ARCSECONDS = 60.0
AYANAMSA_REGRESSION_ARCSECONDS = 1.0  # INI 与文本配置对照，非星位验收阈值
NODE_OPPOSITION_TOLERANCE_DEGREES = 1e-10
BHAVA_RUPA_LIMIT = 0.03  # 更优目标 0.01 Rupa
BHAVA_VIRUPA_LIMIT = 1.0
# 仅日期 Dasha：相差 ≤1 个日历日仍判定合格（标准 §3.3 / §7.2）
DASHA_DATE_PASS_DAYS = 1
MAHA_PRECISION_SECONDS = 1
PANCHANGA_PERCENT_DECIMALS = 2
PRINTED_HALF_UNIT = Decimal("0.005")  # 两位小数显示值对应的半个末位单位
SHADBALA_LIMIT = 0.01  # 每列按原版各自的末位比较，百分比使用百分点
SHADBALA_FIELDS = (
    "virupas", "in_rupas", "strength_percent", "ishta_phala", "kashta_phala",
)
# §9.5 锁定星历的 A 级回归线。宫位各列保留原版单位，见 precision_fields。
PRECISION_POSITION_ARCSECONDS = 0.01
PRECISION_UPAGRAHA_ARCSECONDS = 0.2
PRECISION_KUNDA_ARCSECONDS = 0.1
PRECISION_LAGNA_ARCSECONDS = {
    "Bhava Lagna": 0.2, "Hora Lagna": 0.3, "Ghati Lagna": 0.6,
    "Vighati Lagna": 3.0, "Pranapada Lagna": 3.0,
}
PRECISION_BHAVA = {
    "bhava_bala": 0.01, "lords_bala": 0.01, "drigbala": 0.01,
    "in_rupas": 0.01, "digbala": 0,
}
ARUDHA_NAMES = ("AL",) + tuple(f"A{i}" for i in range(2, 12)) + ("UL",)
MAIN_LIMITS_ARCSECONDS = {
    **dict.fromkeys(ORDINARY_PLANETS, ORDINARY_PLANET_LIMIT_ARCSECONDS),
    "Moon": MOON_LIMIT_ARCSECONDS, "Rahu": NODE_LIMIT_ARCSECONDS,
    "Ketu": NODE_LIMIT_ARCSECONDS, "Lagna": LAGNA_LIMIT_ARCSECONDS,
}
# Sphuta：正式通过上界 = 可接受范围（标准 §8.3）；单位角分
# 重要 Sphuta（Nakshatra/Pada）≤2′；其余数学/多点相加 ≤5′；仅 Rāśi ≤15′
SPHUTA_IMPORTANT_LIMIT_ARCMINUTES = 2.0  # 更优目标 30″
SPHUTA_ORDINARY_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′
SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′
SPHUTA_LAGNA_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′
SPHUTA_RASI_ONLY_LIMIT_ARCMINUTES = 15.0
# 当前已实现且纳入正式验收的 Sphuta 分型（名称 → 正式上界角分）
SPHUTA_FORMAL_LIMITS_ARCMINUTES: dict[str, float] = {
    # 重要 Sphuta：Tithi / Yoga 类，用于 Nakshatra、Pada 判断
    "Tithi Sphuta": SPHUTA_IMPORTANT_LIMIT_ARCMINUTES,
    "Yoga Sphuta": SPHUTA_IMPORTANT_LIMIT_ARCMINUTES,
    "Yogi Sphuta": SPHUTA_IMPORTANT_LIMIT_ARCMINUTES,
    "Rahu Tithi Sphuta": SPHUTA_IMPORTANT_LIMIT_ARCMINUTES,
    # 普通 Sphuta：数学组合点
    "Prana Sphuta": SPHUTA_ORDINARY_LIMIT_ARCMINUTES,
    "Deha Sphuta": SPHUTA_ORDINARY_LIMIT_ARCMINUTES,
    "Avayoga Sphuta": SPHUTA_ORDINARY_LIMIT_ARCMINUTES,
    # 多点相加 Sphuta
    "Mrityu Sphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
    "Sookshma TriSphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
    "ChatusSphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
    "PanchaSphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
    "TriSphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
    "Beeja Sphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
    "Kshetra Sphuta": SPHUTA_MULTI_SUM_LIMIT_ARCMINUTES,
}
DASHA_SECTIONS = (
    ("lagna_kendradi", "Lagna Kendradi Rasi Dasa"),
    ("drigdasa", "Drigdasa"),
    ("shoola", "Shoola dasa"),
    ("niryana_shoola", "Niryana Shoola Dasa"),
    ("vimsottari_tribhagi", "Vimsottari Dasa - Tribhagi variation"),
    ("yogini", "Yogini Dasa"),
    ("moola", "Moola Dasa"),
    ("kalachakra", "Kalachakra Dasa"),
    ("narayana", "Narayana Dasa"),
    ("sudasa", "Sudasa"),
)
MAIN_DASHA_SECTIONS = (
    ("vimsottari", "Vimsottari Dasa"),
    ("ashtottari", "Ashtottari Dasa"),
)
DASHA_ROW_COUNTS = {
    "vimsottari": 81, "ashtottari": 64, "lagna_kendradi": 144,
    "drigdasa": 144, "shoola": 144, "niryana_shoola": 144,
    "vimsottari_tribhagi": 243, "yogini": 192, "moola": 81,
    "kalachakra": 81, "narayana": 144, "sudasa": 144,
}
PDF_SAMPLES = tuple(f"case{i}.pdf" for i in range(11, 21))
CURRENT_CONFIG_SAMPLES = tuple(samples.SAMPLES)
SUN_BASED_SPECIAL_LAGNAS = (
    "Bhava Lagna",
    "Hora Lagna",
    "Ghati Lagna",
    "Vighati Lagna",
)
PDF_VARGAS = {
    "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D11", "D12",
    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60",
}


def _arcseconds(left: float, right: float) -> float:
    return samples._angular_diff(left, right) * 3600.0


def _dasha_name_errors(row, reference, planetary):
    for field in ("maha", "antara"):
        got, want = str(row.get(field)), str(reference[field])
        if planetary:
            got, want = metrics._norm_planet(got), metrics._norm_planet(want)
        if got != want:
            yield field, row.get(field), reference[field]


def _assert_dasha_rows(sample, title, actual, expected, *, planetary=False):
    """检查所有行，只截断失败报告。日期容差不得影响名序比较。"""
    assert expected, f"{sample} 缺少 {title} 参考行"
    assert len(actual) == len(
        expected
    ), f"{sample} {title} 行数不一致: actual={len(actual)}, expected={len(expected)}"
    failures = []
    max_days = 0
    for index, (row, reference) in enumerate(zip(actual, expected), 1):
        for error in _dasha_name_errors(row, reference, planetary):
            failures.append((index, *error))
        days = metrics._date_diff_days(row["start"], reference["start"])
        max_days = max(max_days, days)
        if days > DASHA_DATE_PASS_DAYS:
            failures.append((index, "start", row["start"], reference["start"]))
    assert not failures, (
        f"{sample} {title} 共 {len(failures)} 处差异，最大日期差 {max_days} 天，"
        f"前 20 处（行号、字段、实算、参考）: {failures[:20]}"
    )


@pytest.fixture(
    scope="module",
    params=[
        *(pytest.param((s, False), id=f"ini-{s}") for s in (*samples.SAMPLES, *PDF_SAMPLES)),
        *(pytest.param((s, True), id=f"printed-{s}") for s in samples.SAMPLES),
        *(pytest.param((s, False), id=s.removeprefix("待验收/")) for s in supplement.SAMPLES),
    ],
)
def formal_extended_bundle(request, tmp_path_factory) -> dict:
    sample, printed = request.param
    return load_case_bundle(sample, tmp_path_factory.mktemp("reference"), printed=printed)


def load_case_bundle(sample: str, tmp_dir: Path, *, printed: bool = False) -> dict:
    """验收与差异报告共用一份输入和同一份原版数据。"""
    path = samples._sample_path(sample)
    diagrams = {}
    config_path = samples.CONFIG_PATH
    node_mode = "true"
    if sample in supplement.SAMPLES:
        if printed:
            raise ValueError("补样只使用出生资料和原版配置")
        text, diagrams = supplement.reference(path, tmp_dir)
        mean = path.parent.name == "平均交点"
        config_path = supplement.config_path(path)
        node_mode = "mean" if mean else "true"
    elif sample in PDF_SAMPLES:
        if printed:
            raise ValueError(f"{sample} 没有打印岁差")
        text, diagrams = extract_case_reference(path)
        path = tmp_dir / path.with_suffix(".txt").name
        path.write_text(text, encoding="utf-8")
    else:
        text = metrics._metrics_path(sample).read_text(encoding="utf-8")
    birth = metrics._parse_birth_data(path)
    reference = birth.pop("ayanamsa")
    if sample not in PDF_SAMPLES:
        assert reference is not None, f"{sample} 缺少打印岁差"
    if printed:
        birth["ayanamsa"] = reference
    birth["strict_ephemeris"] = True
    chart = generate_chart(birth, config_path=config_path)
    vedic = chart["vedic"]
    if sample in supplement.SAMPLES:
        recommended = sample in supplement.RECOMMENDED
        config = vedic["calculation_config"]
        assert config["jhora_year_definition"] == (7 if recommended else 3)
        assert config["special_lagna_sun"] == ("birth" if recommended else "sunrise")
        assert config["chara_karaka_mode"] == ("mixed" if recommended else "eight")
        assert config["arudha_mode"] == ("longitude" if recommended else "sign")
    ephemeris = vedic["ephemeris"]
    if (
        ephemeris["data_release"] != "DE431"
        or ephemeris["compatibility"] != "JHORA_8"
        or ephemeris["fallback_used"]
        or vedic["calculation_config"]["node_mode"] != node_mode
    ):
        raise ValueError(f"{sample} 参考配置不匹配，需要 JHora 8、DE431 和 {node_mode} 交点")
    return {
        "sample": sample,
        "path": path,
        "birth": birth,
        "printed": printed,
        "reference_ayanamsa": reference,
        "diagrams": diagrams,
        "chart": chart,
        "metrics_text": text,
    }


def test_reference_inventory():
    supplement.check_inventory()
    expected = {f"case{i}.txt" for i in range(1, 11)}
    assert expected <= set(samples.SAMPLES)
    assert set(DASHA_ROW_COUNTS) == {k for k, _ in MAIN_DASHA_SECTIONS + DASHA_SECTIONS}
    for sample in PDF_SAMPLES:
        assert samples._sample_path(sample).is_file(), sample


def test_case25_restart_references():
    """原版 A 重启后只有 Rahu 十盘计数冲突，其他字段及 B 必须可重复。"""
    folder = supplement.ROUND2 / "配置"
    for group in ("A", "B"):
        first = folder / f"{group}-即时"
        restart = folder / f"{group}-重启"
        for name in ("jhora.ini", "case25-Vimsottari.txt"):
            assert (first / name).read_bytes() == (restart / name).read_bytes()
    assert (folder / "B-即时/case25.txt").read_bytes() == (
        folder / "B-重启/case25.txt"
    ).read_bytes()
    assert (folder / "A-即时/jhora.ini").read_bytes() == (
        supplement.ROUND2 / "定向/jhora.ini"
    ).read_bytes()
    for name in ("case25.txt", "case25-Vimsottari.txt"):
        assert (folder / "A-即时" / name).read_bytes() == (
            supplement.ROOT / "默认" / name
        ).read_bytes()
    first, restart = (
        (folder / f"A-{phase}/case25.txt").read_text(encoding="utf-8").splitlines()
        for phase in ("即时", "重启")
    )
    changes = [(a.split(), b.split()) for a, b in zip(first, restart, strict=True) if a != b]
    assert changes == [(["Rahu", "2-Paarijaata", "2-Bhedaka"], ["Rahu", "2-Bhedaka"])]


@pytest.mark.parametrize("group", ["A", "B"])
@pytest.mark.parametrize("phase", ["即时", "重启"])
def test_case25_exported_preferences(group, phase):
    """仅用每次导出的偏好和出生资料，核对 TXT 的六套大运和两组联动选项。"""
    path = supplement.ROUND2 / "配置" / f"{group}-{phase}/case25.txt"
    birth = metrics._parse_birth_data(path)
    assert birth == metrics._parse_birth_data(supplement.ROOT / "默认/case25.txt")
    ayanamsa = birth.pop("ayanamsa")
    birth["strict_ephemeris"] = True
    chart = generate_chart(birth, config_path=path.with_name("jhora.ini"))
    vedic = chart["vedic"]
    config = vedic["calculation_config"]
    assert config["node_mode"] == "true"
    assert vedic["ephemeris"]["data_release"] == "DE431"
    assert config["jhora_year_definition"] == (3 if group == "A" else 7)
    assert config["special_lagna_sun"] == ("sunrise" if group == "A" else "birth")
    assert config["chara_karaka_mode"] == ("eight" if group == "A" else "mixed")
    assert config["arudha_mode"] == ("sign" if group == "A" else "longitude")
    bundle = {
        "sample": str(path.relative_to(samples.CASE_DIR)), "path": path, "birth": birth,
        "reference_ayanamsa": ayanamsa, "printed": False, "chart": chart,
        "metrics_text": path.read_text(encoding="utf-8"),
    }
    test_formal_ini_positions_and_categories(bundle)
    test_formal_auxiliary_positions(bundle)
    test_formal_chara_karakas(bundle)
    test_formal_config_compatible_varga_placements_match_exactly(bundle)
    test_formal_shadbala_all_columns_and_ranking(bundle)
    test_formal_vimsopaka_scores_and_ranking(bundle)
    test_formal_planet_states(bundle)
    test_formal_ashtakavarga(bundle)
    test_formal_birth_panchanga_categories_and_display_precision(bundle)
    test_formal_hora_lord(bundle)
    if group == "A":
        assert set(vedic["arudha_signs"]) == set(ARUDHA_NAMES)
        assert not set(ARUDHA_NAMES).intersection(vedic["aux_markers"])
    else:
        test_formal_arudha_markers_meet_acceptance(bundle)
    # A 的两份文本除已登记的计数冲突外完全相同。
    if group == "B" or phase == "即时":
        test_formal_vaiseshikamsa_counts(bundle)
    for value in _position_fields(bundle, arudha_longitudes=group == "B"):
        assert value.grade in ({"S"} if value.module == "主盘" else {"S", "A"}), value
    sections = MAIN_DASHA_SECTIONS + tuple(
        pair for pair in DASHA_SECTIONS if pair[0] in {"moola", "kalachakra", "narayana", "sudasa"}
    )
    assert not dasha_date_differences(bundle, sections)
    endpoints = list(supplement.maha_differences(bundle))
    assert len(endpoints) == 18
    assert all(row[-1] == 0 for row in endpoints), endpoints


@pytest.mark.parametrize("number, lord, clock", [(47, "Ven", "23:59:59"), (48, "Sat", "00:00:00")])
def test_midnight_maha_transition(number, lord, clock, tmp_path):
    bundle = load_case_bundle(f"第二轮/定向/case{number}.txt", tmp_path)
    vedic = bundle["chart"]["vedic"]
    times = supplement.maha(bundle["path"])
    i = next(i for i, row in enumerate(times) if row[0] == lord)
    start = times[i][1]
    assert start.time().isoformat() == clock
    assert vedic["vimsottari_maha"][i]["start"] == start.isoformat()
    assert vedic["vimsottari_maha"][i - 1]["end"] == start.isoformat()
    assert vedic["vimsottari"][9 * i]["start"] == start.date().isoformat()


def _assert_main_positions(sample, actual, expected):
    limits = MAIN_LIMITS_ARCSECONDS
    failures = {}
    for body, reference in expected.items():
        if body not in limits:
            continue
        if body not in actual:
            failures[body] = {"expected": reference, "actual": "missing"}
            continue
        error = _arcseconds(float(actual[body]), reference)
        if error > limits[body]:
            failures[body] = {
                "actual": float(actual[body]),
                "expected": reference,
                "error_arcseconds": error,
                "limit_arcseconds": limits[body],
            }
    assert not failures, f"{sample} 正式星位验收失败: {failures}"


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_main_positions_meet_acceptance_lines(sample: str) -> None:
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    _assert_main_positions(
        sample, chart["vedic"]["planet_longitudes"], samples._parse_reference_longitudes(path)
    )


def test_formal_ini_positions_and_categories(formal_extended_bundle):
    """主验收只使用出生资料和 INI，文本另做一次固定打印岁差的对照。"""
    bundle = formal_extended_bundle
    path = bundle["path"]
    reference = bundle["reference_ayanamsa"]
    vedic = bundle["chart"]["vedic"]
    config = vedic["calculation_config"]
    if reference is not None:
        assert (
            _arcseconds(config["ayanamsa_degrees"], reference)
            <= AYANAMSA_REGRESSION_ARCSECONDS
        )
    _assert_main_positions(
        bundle["sample"],
        vedic["planet_longitudes"],
        samples._parse_reference_longitudes(path),
    )
    _assert_categories(path, vedic["body_details"], samples.MAIN_BODIES)
    if bundle["sample"] in supplement.SAMPLES:
        for token, body in samples.CHART_BODY_NAMES.items():
            assert bundle["diagrams"]["Rasi"][token] == vedic["body_details"][body]["rasi"]


def _assert_categories(path, actual, names):
    expected = samples._parse_reference_body_details(path, names)
    for body, reference in expected.items():
        for field, value in reference.items():
            assert str(actual[body][field]) == value, (path.name, body, field)


def _auxiliary_names(sample):
    names = [
        *samples.UPAGRAHAS,
        *SUN_BASED_SPECIAL_LAGNAS,
        "Varnada Lagna",
        "Sree Lagna",
    ]
    if sample not in PDF_SAMPLES:
        names.extend(
            [
                *samples.PLANETARY_UPAGRAHAS,
                *samples.SOLAR_UPAGRAHAS,
                "Pranapada Lagna",
                "Kunda",
                *(f"V{i}" for i in range(2, 13)),
                "Indu Lagna",
                "Bhrigu Bindu",
            ]
        )
    return names


def test_formal_auxiliary_positions(formal_extended_bundle):
    """PDF 首页仅列 Maandi、Gulika 和六个特殊上升点。"""
    bundle = formal_extended_bundle
    names = _auxiliary_names(bundle["sample"])
    vedic = bundle["chart"]["vedic"]
    refs = samples._parse_reference_named_longitudes(bundle["path"], names)
    for name, ref in refs.items():
        actual = vedic["planet_longitudes"][name]
        limit = (
            BB_LIMIT_ARCSECONDS
            if name == "Bhrigu Bindu"
            else SPECIAL_LAGNA_LIMIT_ARCMINUTES * 60
        )
        assert _arcseconds(actual, ref) <= limit, (name, actual, ref)
        assert int(actual // 30) == int(ref // 30), (name, actual, ref)
    _assert_categories(bundle["path"], vedic["body_details"], names)
    if bundle["sample"] not in PDF_SAMPLES:
        expected = supplement.solar_events(bundle["path"], bundle["birth"])
        actual = vedic["solar_events"]
        for field in ("sunrise", "sunset"):
            assert actual[field] == expected[field]
        assert round(actual["janma_ghatis"], 4) == expected["janma_ghatis"]


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_discrete_categories_match_exactly(sample: str) -> None:
    """星座、Nakshatra、Pada、Navamsa 在边界附近也不得豁免。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = chart["vedic"]["body_details"]
    expected = samples._parse_reference_body_details(path)

    failures = {}
    for body, expected_row in expected.items():
        actual_row = actual.get(body)
        if actual_row is None:
            failures[body] = {"expected": expected_row, "actual": None}
            continue
        fields = {
            "rasi": (actual_row.get("rasi"), expected_row["rasi"]),
            "nakshatra": (
                actual_row.get("nakshatra"),
                expected_row["nakshatra"],
            ),
            "pada": (str(actual_row.get("pada")), expected_row["pada"]),
            "navamsa": (actual_row.get("navamsa"), expected_row["navamsa"]),
        }
        mismatches = {
            name: {"actual": pair[0], "expected": pair[1]}
            for name, pair in fields.items()
            if pair[0] != pair[1]
        }
        if mismatches:
            failures[body] = mismatches
    assert not failures, f"{sample} 离散分类不一致: {failures}"


def test_formal_ephemeris_reports_high_precision_backend() -> None:
    """正式模式必须证明实际使用 Swiss 文件，而不是静默回退 Moshier。"""
    required = {f"case{i}.txt" for i in range(1, 11)}
    assert required.issubset(samples.SAMPLES), required.difference(samples.SAMPLES)
    path = samples._sample_path(samples.SAMPLES[0])
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    metadata = chart["vedic"].get("ephemeris")
    assert metadata, "结果缺少 ephemeris 可复现元数据"
    assert metadata["moon_backend"] == "SWIEPH"
    assert metadata["node_backend"] in {"SWIEPH", "ANALYTIC"}
    assert metadata["fallback_used"] is False
    assert metadata["path_source"] in {"environment", "explicit", "project"}
    assert metadata["data_release"] == "DE431"


def test_nodes_are_exactly_opposite(formal_extended_bundle) -> None:
    positions = formal_extended_bundle["chart"]["vedic"]["planet_longitudes"]
    separation = (float(positions["Ketu"]) - float(positions["Rahu"])) % 360.0
    assert abs(separation - 180.0) <= NODE_OPPOSITION_TOLERANCE_DEGREES


@pytest.mark.parametrize("sample", CURRENT_CONFIG_SAMPLES)
def test_formal_sun_based_special_lagnas_meet_current_config(sample: str) -> None:
    """当前配置下四类特殊 Lagna 须在诊断线 5′ 内且星座一致。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = chart["vedic"]["planet_longitudes"]
    expected = samples._parse_reference_named_longitudes(
        path,
        list(SUN_BASED_SPECIAL_LAGNAS),
    )

    failures = {}
    for body, reference in expected.items():
        longitude = float(actual[body])
        error_arcminutes = samples._angular_diff(longitude, reference) * 60.0
        if (
            error_arcminutes > SPECIAL_LAGNA_LIMIT_ARCMINUTES
            or int(longitude // 30) != int(reference // 30)
        ):
            failures[body] = {
                "error_arcminutes": error_arcminutes,
                "actual": longitude,
                "expected": reference,
            }
    assert not failures, f"{sample} 特殊 Lagna 正式验收失败: {failures}"


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_kunda_meets_acceptance(sample: str) -> None:
    """Kunda 按特殊 Lagna 诊断线（5′）验收。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = float(chart["vedic"]["planet_longitudes"]["Kunda"])
    expected = samples._parse_reference_named_longitudes(path, ["Kunda"])["Kunda"]
    error_arcminutes = samples._angular_diff(actual, expected) * 60.0
    assert int(actual // 30) == int(expected // 30)
    assert error_arcminutes <= SPECIAL_LAGNA_LIMIT_ARCMINUTES, (
        f"{sample} Kunda 误差 {error_arcminutes:.6f}′ 超过 "
        f"{SPECIAL_LAGNA_LIMIT_ARCMINUTES:g}′"
    )


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_pranapada_lagna_meets_acceptance(sample: str) -> None:
    """Pranapada Lagna 星座须一致，连续经度误差不得超过诊断线 5′。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = float(chart["vedic"]["planet_longitudes"]["Pranapada Lagna"])
    expected = samples._parse_reference_named_longitudes(
        path,
        ["Pranapada Lagna"],
    )["Pranapada Lagna"]
    error_arcminutes = samples._angular_diff(actual, expected) * 60.0
    assert int(actual // 30) == int(expected // 30)
    assert error_arcminutes <= SPECIAL_LAGNA_LIMIT_ARCMINUTES, (
        f"{sample} Pranapada Lagna 误差 {error_arcminutes:.6f}′ 超过 "
        f"{SPECIAL_LAGNA_LIMIT_ARCMINUTES:g}′"
    )


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_varnada_lagna_meets_acceptance(sample: str) -> None:
    """Varnada 的星座和连续经度必须满足特殊 Lagna 正式上界。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = float(chart["vedic"]["planet_longitudes"][samples.VARNADA_LAGNA])
    expected = samples._parse_reference_named_longitudes(
        path,
        [samples.VARNADA_LAGNA],
    )[samples.VARNADA_LAGNA]
    error_arcminutes = samples._angular_diff(actual, expected) * 60.0
    assert int(actual // 30) == int(expected // 30)
    assert error_arcminutes <= SPECIAL_LAGNA_LIMIT_ARCMINUTES, (
        f"{sample} Varnada Lagna 误差 {error_arcminutes:.6f}′ 超过 "
        f"{SPECIAL_LAGNA_LIMIT_ARCMINUTES:g}′"
    )


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_sphutas_meet_typed_acceptance_lines(sample: str) -> None:
    """Sphuta 按 §8.3 分型：重要 ≤2′，普通/多点相加 ≤5′；星座须一致。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    _assert_sphutas(path, chart)


def _assert_sphutas(path, chart):
    sample = path.name
    actual = chart["vedic"]["planet_longitudes"]
    names = list(SPHUTA_FORMAL_LIMITS_ARCMINUTES)
    expected = samples._parse_reference_named_longitudes(path, names)

    _assert_categories(
        path, chart["vedic"]["body_details"],
        names,
    )
    failures: dict[str, dict] = {}
    for body, limit_arcminutes in SPHUTA_FORMAL_LIMITS_ARCMINUTES.items():
        if body not in expected:
            failures[body] = {"error": "missing_reference"}
            continue
        if body not in actual:
            failures[body] = {"error": "missing_actual"}
            continue
        longitude = float(actual[body])
        reference = float(expected[body])
        error_arcminutes = samples._angular_diff(longitude, reference) * 60.0
        sign_mismatch = int(longitude // 30) % 12 != int(reference // 30) % 12
        if error_arcminutes > limit_arcminutes or sign_mismatch:
            failures[body] = {
                "error_arcminutes": error_arcminutes,
                "limit_arcminutes": limit_arcminutes,
                "actual": longitude,
                "expected": reference,
                "sign_mismatch": sign_mismatch,
            }
    assert not failures, f"{sample} Sphuta 正式验收失败: {failures}"


def test_formal_birth_panchanga_categories_and_display_precision(formal_extended_bundle):
    """核对四类 Panchanga 名称、序号和各自印出的剩余比例。"""
    sample = formal_extended_bundle["sample"]
    path = formal_extended_bundle["path"]
    actual = formal_extended_bundle["chart"]["vedic"].get("panchanga")
    expected = samples._parse_reference_panchanga(path)
    assert actual, f"{sample} 缺少 Panchanga 输出"

    failures = {}
    for key, expected_row in expected.items():
        actual_row = actual.get(key)
        if actual_row is None:
            failures[key] = {"expected": expected_row, "actual": None}
            continue
        mismatches = {}
        actual_name = str(actual_row.get("name") or "")
        expected_name = str(expected_row["name"] or "")

        def _norm_panchanga_name(value: str) -> str:
            # JHora 文本拼写变体：Taitula/Taitila、Anuraadha/Anuradha、Aardra/Ardra 等
            text = value.strip().lower()
            aliases = {
                "taitula": "taitila",
                "anuraadha": "anuradha",
                "aardra": "ardra",
                "dhanishtha": "dhanishta",
                "soubhagya": "saubhagya",
                "satabhishak": "satabhisha",
                "aasresha": "aslesha",
            }
            text = aliases.get(text, text)
            for src, dst in (("aa", "a"), ("ii", "i"), ("uu", "u")):
                text = text.replace(src, dst)
            return text

        if _norm_panchanga_name(actual_name) != _norm_panchanga_name(expected_name):
            mismatches["name"] = {
                "actual": actual_row.get("name"),
                "expected": expected_row["name"],
            }
        if int(actual_row.get("number", -1)) != int(expected_row["number"]):
            mismatches["number"] = {
                "actual": actual_row.get("number"),
                "expected": expected_row["number"],
            }
        if "percent_left" in expected_row and round(
            float(actual_row.get("percent_left", -1.0)),
            PANCHANGA_PERCENT_DECIMALS,
        ) != float(expected_row["percent_left"]):
            mismatches["percent_left"] = {
                "actual": actual_row.get("percent_left"),
                "expected": expected_row["percent_left"],
            }
        if mismatches:
            failures[key] = mismatches
    assert not failures, f"{sample} Panchanga 正式验收失败: {failures}"


def test_formal_config_compatible_varga_placements_match_exactly(formal_extended_bundle):
    """先核对各盘标题中的算法变体，再检查每一个落座。"""
    bundle = formal_extended_bundle
    sample = bundle["sample"]
    actual = bundle["chart"]["vargas"]
    if sample in PDF_SAMPLES:
        diagrams = bundle["diagrams"]
        labels = "\n".join(diagrams)
        expected = {}
        for title, signs in diagrams.items():
            placements = {
                body: signs[token] for token, body in samples.CHART_BODY_NAMES.items()
            }
            if title == "Rasi":
                details = bundle["chart"]["vedic"]["body_details"]
                assert placements == {
                    body: details[body]["rasi"] for body in placements
                }
            else:
                factor = title.split()[0].replace("-", "")
                expected[factor] = placements
        assert set(expected) == PDF_VARGAS
    else:
        expected = samples._parse_reference_varga_placements(bundle["path"])
        labels = bundle["path"].read_text(encoding="utf-8")
    methods = samples._parse_reference_varga_methods(labels)
    if sample in supplement.SAMPLES:
        assert set(expected) == PDF_VARGAS | {"D81", "D108", "D144"}
        variants = {
            "D3": 5, "D7": 2, "D10": 3, "D16": 2, "D24": 2, "D60": 3,
        } if sample in supplement.RECOMMENDED else {}
        assert all(methods[k] == variants.get(k, 1) for k in expected)
        assert bundle["chart"]["vedic"]["nadyamsa"] == {
            key: {"division": division, "index": index, "name": label}
            for key, division, index, label in supplement.nadyamsa_rows(bundle["path"])
        }
    failures = []
    for factor, expected_rows in expected.items():
        assert int(actual["Lagna"][factor]["method"]) == methods[factor], (
            sample,
            factor,
        )
        for body, expected_sign in expected_rows.items():
            actual_sign = actual[body][factor]["rasi"]
            if actual_sign != expected_sign:
                failures.append((factor, body, actual_sign, expected_sign))
    assert not failures, f"{sample} 分盘落座不一致: {failures}"


def dasha_date_differences(bundle, sections=MAIN_DASHA_SECTIONS + DASHA_SECTIONS):
    """按表记录原版与工程的日期差，正数表示工程日期较晚。"""
    vedic = bundle["chart"]["vedic"]
    differences = []
    for key, title in sections:
        if (key, title) in MAIN_DASHA_SECTIONS:
            rows = vedic[key]
            refs = samples._parse_reference_planet_dasa(bundle["path"], title, limit=None)
        else:
            rows = vedic["extended_dasa"][key]
            refs = metrics._parse_dasa_section(bundle["metrics_text"], title)
        if not (len(rows) == len(refs) == DASHA_ROW_COUNTS[key]):
            raise AssertionError(
                f"{bundle['sample']} {title} 行数不完整，工程 {len(rows)}，"
                f"原版 {len(refs)}，应为 {DASHA_ROW_COUNTS[key]}"
            )
        planetary = key in {"vimsottari_tribhagi", "yogini", "moola"}
        for index, (row, ref) in enumerate(zip(rows, refs), 1):
            errors = list(_dasha_name_errors(row, ref, planetary))
            if errors:
                raise AssertionError(f"{bundle['sample']} {title} 第 {index} 行名序不符 {errors}")
            if index > 1 and row["start"] < rows[index - 2]["start"]:
                raise AssertionError(f"{bundle['sample']} {title} 第 {index} 行起日倒退")
            if row["start"] != ref["start"]:
                diff = date.fromisoformat(row["start"]) - date.fromisoformat(ref["start"])
                differences.append((
                    bundle["sample"], key, index, ref["maha"], ref["antara"],
                    ref["start"], row["start"], diff.days,
                ))
    return differences


def test_precision_dasha_dates(formal_extended_bundle):
    """主验收保护逐行同日，打印岁差只作诊断对照，不能掩盖默认结果。"""
    bundle = formal_extended_bundle
    differences = dasha_date_differences(bundle)
    if bundle["printed"]:
        assert all(abs(row[-1]) <= DASHA_DATE_PASS_DAYS for row in differences)
    else:
        assert not differences, f"{len(differences)} 行起日回退，前 20 行 {differences[:20]}"


@dataclass(frozen=True)
class PrecisionField:
    """按原版字段的末位与单位比较，角度输入为度、误差为角秒。"""

    module: str
    item: str
    field: str
    unit: str
    reference: float
    actual: float
    limit: float
    formal_limit: float
    mismatch: str = ""

    @property
    def difference(self) -> float:
        if self.unit == "角秒":
            return math.remainder(self.actual - self.reference, 360) * 3600
        return float(Decimal(str(self.actual)) - Decimal(str(self.reference)))

    def display(self, value: float) -> str:
        number = Decimal(str(value))
        if self.unit == "角秒":
            # 先对整圆的百分之一角秒取整，再拆星座，处理 59.995″ 和 360° 进位。
            ticks = int((number * 360000).to_integral_value(rounding=ROUND_HALF_UP))
            degrees, fraction = divmod(ticks % (360 * 360000), 360000)
            minute, second = divmod(fraction, 6000)
            if self.item == "Ayanamsa":
                return f"{degrees}-{minute:02}-{second / 100:05.2f}"
            sign, degree = divmod(degrees, 30)
            return f"{degree} {tuple(samples.SIGN_BASE)[sign]} {minute:02}' {second / 100:05.2f}″"
        step = Decimal("1") if self.field == "digbala" else Decimal("0.01")
        return str(number.quantize(step, rounding=ROUND_HALF_UP))

    @property
    def same_display(self) -> bool:
        return self.display(self.actual) == self.display(self.reference)

    @property
    def grade(self) -> str:
        error = abs(self.difference)
        if self.mismatch or not math.isfinite(error) or error > self.formal_limit:
            return "F"
        if error > self.limit:
            return "B"
        return "S" if self.same_display else "A"


def _angle_limits(name):
    if name in MAIN_LIMITS_ARCSECONDS:
        return "主盘", PRECISION_POSITION_ARCSECONDS, MAIN_LIMITS_ARCSECONDS[name]
    if name in ARUDHA_NAMES:
        return "Arudha", PRECISION_POSITION_ARCSECONDS, ARUDHA_LIMIT_ARCMINUTES * 60
    if name in SPHUTA_FORMAL_LIMITS_ARCMINUTES:
        formal = SPHUTA_FORMAL_LIMITS_ARCMINUTES[name] * 60
        return "Sphuta", PRECISION_POSITION_ARCSECONDS, formal
    formal = SPECIAL_LAGNA_LIMIT_ARCMINUTES * 60
    if name in (*samples.UPAGRAHAS, *samples.PLANETARY_UPAGRAHAS):
        return "时间型 Upagraha", PRECISION_UPAGRAHA_ARCSECONDS, formal
    if name in PRECISION_LAGNA_ARCSECONDS:
        return name, PRECISION_LAGNA_ARCSECONDS[name], formal
    if name == "Kunda":
        return name, PRECISION_KUNDA_ARCSECONDS, formal
    if name == "Bhrigu Bindu":
        return name, PRECISION_POSITION_ARCSECONDS, BB_LIMIT_ARCSECONDS
    if name in samples.SOLAR_UPAGRAHAS:
        return "太阳派生 Upagraha", PRECISION_POSITION_ARCSECONDS, formal
    return "其他特殊上升点", PRECISION_POSITION_ARCSECONDS, formal


def _position_fields(bundle, *, arudha_longitudes):
    path = bundle["path"]
    vedic = bundle["chart"]["vedic"]
    if not bundle["printed"] and bundle["reference_ayanamsa"] is not None:
        yield PrecisionField(
            "岁差", "Ayanamsa", "ayanamsa", "角秒", bundle["reference_ayanamsa"],
            vedic["calculation_config"]["ayanamsa_degrees"],
            PRECISION_POSITION_ARCSECONDS, AYANAMSA_REGRESSION_ARCSECONDS,
        )

    names = _auxiliary_names(bundle["sample"])
    if bundle["sample"] not in PDF_SAMPLES:
        names.extend(SPHUTA_FORMAL_LIMITS_ARCMINUTES)
    refs = samples._parse_reference_longitudes(path)
    refs.update(samples._parse_reference_named_longitudes(path, names))
    if arudha_longitudes:
        markers = metrics._parse_body_markers(path.read_text(encoding="utf-8"))
        refs.update({name: markers[name] for name in ARUDHA_NAMES})
    categories = samples._parse_reference_body_details(path, list(refs))
    for name, ref in refs.items():
        source = "aux_markers" if name in ARUDHA_NAMES else "planet_longitudes"
        module, limit, formal = _angle_limits(name)
        mismatch = ", ".join(
            key for key, value in categories[name].items()
            if str(vedic["body_details"][name][key]) != value
        )
        yield PrecisionField(
            module, name, "longitude", "角秒", ref, vedic[source][name],
            limit, formal, mismatch,
        )


def precision_fields(bundle):
    """供回归断言和逐项报告共用。PDF 不补造岁差、Arudha 黄经等缺失字段。"""
    path = bundle["path"]
    vedic = bundle["chart"]["vedic"]
    sample = bundle["sample"]
    yield from _position_fields(
        bundle, arudha_longitudes=sample not in PDF_SAMPLES and sample not in supplement.SIGN_ONLY,
    )
    bhava = vedic["bhava_bala"]
    houses = metrics._parse_bhava_table(bundle["metrics_text"])
    if len(houses) != 12:
        raise ValueError(f"{path.name} 需要 12 宫力量，实际 {len(houses)} 宫")
    ranking = sorted(range(12), key=lambda i: houses[i]["bhava_bala"], reverse=True)
    order = sorted(range(12), key=lambda i: bhava["bhava_bala"][i], reverse=True)
    for i, row in enumerate(houses):
        for key, limit in PRECISION_BHAVA.items():
            unit = "Rupa" if key == "in_rupas" else "virupa"
            formal = BHAVA_RUPA_LIMIT if unit == "Rupa" else BHAVA_RUPA_LIMIT * 60
            if key == "digbala":
                formal = BHAVA_VIRUPA_LIMIT
            yield PrecisionField(
                "Bhava Bala", f"第{i + 1}宫", key, unit, row[key], bhava[key][i],
                limit, formal, "宫位排序" if key == "bhava_bala" and ranking != order else "",
            )

    scores = bundle["chart"]["shadbala"]
    refs = shadbala_reference(path)
    units = dict(zip(SHADBALA_FIELDS, ("virupa", "Rupa", "百分点", "分", "分")))
    for i, row in enumerate(refs):
        for key, reference in row.items():
            inverted = any(
                reference > other[key] and scores[i][key] <= scores[j][key]
                for j, other in enumerate(refs)
            )
            yield PrecisionField(
                "Shadbala", samples.MAIN_BODIES[i + 1], key, units[key], reference,
                scores[i][key], SHADBALA_LIMIT, SHADBALA_LIMIT, "排序" if inverted else "",
            )
    if bundle["sample"] in supplement.SAMPLES:
        components = list(supplement.shadbala(path))
        for i, name, rupas, parts in components:
            assert refs[i]["in_rupas"] == rupas
            for key, reference in parts.items():
                inverted = any(
                    reference > other[key] and scores[i][key] <= scores[j][key]
                    for j, _, _, other in components
                )
                yield PrecisionField(
                    "七曜分项", name, key, "virupa", reference, scores[i][key],
                    SHADBALA_LIMIT, SHADBALA_LIMIT, "排序" if inverted else "",
                )


def test_precision_angles_and_bhava(formal_extended_bundle):
    bundle = formal_extended_bundle
    if not bundle["printed"] and bundle["sample"] not in PDF_SAMPLES:
        _assert_sphutas(bundle["path"], bundle["chart"])
    failures = []
    for value in precision_fields(bundle):
        if not bundle["printed"] and value.module in ("主盘", "七曜分项", "Kunda"):
            # 已逐项对齐的原版显示值另行锁定，保留其余列原有分级。
            assert value.grade == "S", (bundle["sample"], value)
        # 手动输入打印岁差会放大组合点的舍入误差。只在这组对照保留原诊断线。
        diagnostic = bundle["printed"] and (
            value.item in ARUDHA_NAMES or value.item in SPHUTA_FORMAL_LIMITS_ARCMINUTES
            or value.item in ("Sree Lagna", "Kunda")
        )
        grade = value.grade
        if grade == "F" or (not diagnostic and grade == "B"):
            failures.append(value)
    assert not failures, (bundle["sample"], failures)


@pytest.mark.parametrize("result_key,title", MAIN_DASHA_SECTIONS)
def test_formal_main_dasha_all_visible_rows_exact(
    formal_extended_bundle: dict,
    result_key: str,
    title: str,
) -> None:
    """主 Dasha 逐行比较主期、子期和起日。"""
    bundle = formal_extended_bundle
    actual = bundle["chart"]["vedic"].get(result_key, [])
    expected = samples._parse_reference_planet_dasa(bundle["path"], title, limit=None)
    _assert_dasha_rows(bundle["sample"], title, actual, expected)
    if result_key == "vimsottari" and bundle["sample"] in supplement.SAMPLES:
        differences = list(supplement.maha_differences(bundle))
        assert len(differences) == 18
        assert max(abs(row[-1]) for row in differences) <= MAHA_PRECISION_SECONDS, [
            row for row in differences if abs(row[-1]) > MAHA_PRECISION_SECONDS
        ]


def test_formal_bhava_digbala_matches_integer_reference(
    formal_extended_bundle: dict,
) -> None:
    """DigBala 对全部有效参考执行，不得显示为 skip/xfail。"""
    sample = formal_extended_bundle["sample"]
    expected = metrics._parse_bhava_table(formal_extended_bundle["metrics_text"])
    actual = formal_extended_bundle["chart"]["vedic"]["bhava_bala"]
    assert len(expected) == 12 and len(actual["houses"]) == 12

    dig_failures = []
    for index, expected_row in enumerate(expected):
        error_virupa = abs(float(actual["digbala"][index]) - expected_row["digbala"])
        if error_virupa > BHAVA_VIRUPA_LIMIT:
            dig_failures.append(
                {
                    "house": index + 1,
                    "error_virupa": error_virupa,
                    "actual": float(actual["digbala"][index]),
                    "expected": expected_row["digbala"],
                }
            )
    assert not dig_failures, f"{sample} DigBala 正式验收失败: {dig_failures}"


def test_formal_bhava_drigbala_meets_acceptance(
    formal_extended_bundle: dict,
) -> None:
    """DrigBala 对全部有效参考按 Rupa 正式上界独立验收。"""
    sample = formal_extended_bundle["sample"]
    expected = metrics._parse_bhava_table(formal_extended_bundle["metrics_text"])
    actual = formal_extended_bundle["chart"]["vedic"]["bhava_bala"]["drigbala"]
    failures = []
    for index, expected_row in enumerate(expected):
        error_rupa = abs(float(actual[index]) - expected_row["drigbala"]) / 60.0
        if error_rupa > BHAVA_RUPA_LIMIT:
            failures.append(
                {
                    "house": index + 1,
                    "error_rupa": error_rupa,
                    "actual": float(actual[index]),
                    "expected": expected_row["drigbala"],
                }
            )
    assert not failures, f"{sample} DrigBala 正式验收失败: {failures}"


def test_formal_arudha_markers_meet_acceptance(formal_extended_bundle):
    """精确经度取完整文本的 body 表，PDF 盘图只提供星座。"""
    bundle = formal_extended_bundle
    sample = bundle["sample"]
    actual = bundle["chart"]["vedic"]["aux_markers"]
    marker_names = ARUDHA_NAMES
    if sample in supplement.SIGN_ONLY:
        assert bundle["chart"]["vedic"]["arudha_signs"] == {
            key: bundle["diagrams"]["Rasi"][key] for key in marker_names
        }
        return
    if sample in PDF_SAMPLES or sample in supplement.RECOMMENDED:
        signs = tuple(samples.SIGN_BASE)
        for name in marker_names:
            assert signs[int(actual[name] // 30)] == bundle["diagrams"]["Rasi"][name], name
        if sample in PDF_SAMPLES:
            return

    _assert_categories(bundle["path"], bundle["chart"]["vedic"]["body_details"], marker_names)
    expected = metrics._parse_body_markers(bundle["path"].read_text(encoding="utf-8"))
    failures = []
    for name in marker_names:
        if name not in expected or name not in actual:
            failures.append({"marker": name, "error_arcminutes": "missing"})
            continue
        longitude = float(actual[name])
        reference = float(expected[name])
        error_arcminutes = _arcseconds(longitude, reference) / 60.0
        sign_mismatch = int(longitude // 30) % 12 != int(reference // 30) % 12
        if error_arcminutes > ARUDHA_LIMIT_ARCMINUTES or sign_mismatch:
            failures.append(
                {
                    "marker": name,
                    "actual": longitude,
                    "expected": reference,
                    "error_arcminutes": error_arcminutes,
                    "sign_mismatch": sign_mismatch,
                }
            )
    assert not failures, f"{sample} Arudha 正式验收失败: {failures}"


def test_formal_bhava_bala_all_columns_and_ranking(
    formal_extended_bundle: dict,
) -> None:
    """完整 Bhava 五列与排序均执行。"""
    sample = formal_extended_bundle["sample"]
    expected = metrics._parse_bhava_table(formal_extended_bundle["metrics_text"])
    actual = formal_extended_bundle["chart"]["vedic"]["bhava_bala"]
    assert len(expected) == 12 and len(actual["houses"]) == 12

    failures = []
    raw_virupa_fields = ("bhava_bala", "lords_bala", "drigbala")
    for index, expected_row in enumerate(expected):
        for field in raw_virupa_fields:
            error_rupa = abs(float(actual[field][index]) - expected_row[field]) / 60.0
            if error_rupa > BHAVA_RUPA_LIMIT:
                failures.append(
                    {
                        "house": index + 1,
                        "field": field,
                        "error_rupa": error_rupa,
                        "actual": float(actual[field][index]),
                        "expected": expected_row[field],
                    }
                )
        in_rupas_error = abs(
            float(actual["in_rupas"][index]) - expected_row["in_rupas"]
        )
        if in_rupas_error > BHAVA_RUPA_LIMIT:
            failures.append(
                {
                    "house": index + 1,
                    "field": "in_rupas",
                    "error_rupa": in_rupas_error,
                    "actual": float(actual["in_rupas"][index]),
                    "expected": expected_row["in_rupas"],
                }
            )

    expected_ranking = sorted(
        range(12),
        key=lambda index: expected[index]["bhava_bala"],
        reverse=True,
    )
    actual_ranking = sorted(
        range(12),
        key=lambda index: float(actual["bhava_bala"][index]),
        reverse=True,
    )
    assert actual_ranking == expected_ranking, (
        f"{sample} 宫位强度排序不一致: actual={actual_ranking}, "
        f"expected={expected_ranking}"
    )
    assert not failures, f"{sample} Bhava Bala 正式验收失败: {failures}"


@pytest.mark.parametrize("result_key,title", DASHA_SECTIONS)
def test_formal_extended_dasha_all_rows_exact(
    formal_extended_bundle: dict,
    result_key: str,
    title: str,
) -> None:
    """逐行核对扩展 Dasha，名序必须一致，仅日期允许相差一天。"""
    sample = formal_extended_bundle["sample"]
    expected = metrics._parse_dasa_section(
        formal_extended_bundle["metrics_text"], title
    )
    actual = formal_extended_bundle["chart"]["vedic"]["extended_dasa"][result_key]
    if result_key == "kalachakra" and sample not in PDF_SAMPLES:
        text = formal_extended_bundle["metrics_text"]
        block = text.split("Kalachakra Dasa", 1)[1].split("Narayana Dasa", 1)[0]
        labels = re.findall(r"\(([A-Za-z]+[1-4])\)", block)
        assert len(labels) == 9 * 10
        for index, row in enumerate(actual):
            group, position = divmod(index, 9)
            assert row["maha_pada"] == labels[group * 10]
            assert row["antara_pada"] == labels[group * 10 + 1 + position]
    _assert_dasha_rows(
        sample,
        title,
        actual,
        expected,
        planetary=result_key in {"vimsottari_tribhagi", "yogini", "moola"},
    )


def test_formal_hora_lord(formal_extended_bundle):
    """以导出中打印的小时主星检查日出换日和午后边界。"""
    text = formal_extended_bundle["path"].read_text(encoding="utf-8")
    match = re.search(r"^Hora Lord:\s+(\w+)|, (\w+) Hora$", text, re.MULTILINE)
    assert match, formal_extended_bundle["sample"]
    expected = match.group(1) or match.group(2)
    assert formal_extended_bundle["chart"]["vedic"]["solar_events"]["hora_lord"] == expected


def test_formal_ashtakavarga(formal_extended_bundle):
    """核对八张 Bhinna 表、三列 Pinda 及 PDF 另列的 SAV 合计。"""
    bundle = formal_extended_bundle
    actual = bundle["chart"]["vedic"]["ashtakavarga"]
    path = bundle["path"]
    if bundle["sample"] in PDF_SAMPLES:
        # PDF 按星座顺序存放每组 12 个值，行名在组末。Pinda 的行名则在组首。
        text = path.read_text(encoding="utf-8")
        table = text.split("Ashtakavarga of Rasi Chart:", 1)[1].split(
            "Vimsottari Dasa", 1
        )[0]
        cells = table.split()
        bhinna = {}
        for abbr, body in samples.ASHTAKAVARGA_ROWS.items():
            end = cells.index(abbr)
            bhinna[body] = list(map(int, cells[end - 12 : end]))
        end = cells.index("SAV")
        assert actual["samudhaya"] == list(map(int, cells[end - 12 : end]))
    else:
        bhinna = samples._parse_reference_ashtakavarga_bhinna(path)
    assert actual["bhinna"] == bhinna
    text = " ".join(path.read_text(encoding="utf-8").split())
    cells = text.split("Sodhya Pinda Rasi Pinda Graha Pinda", 1)[1].split()
    for index, (abbr, body) in enumerate(samples.ASHTAKAVARGA_ROWS.items()):
        label, *values = cells[index * 4 : index * 4 + 4]
        assert label == (body if bundle["sample"] in PDF_SAMPLES else abbr)
        assert len(values) == 3
        for field, value in zip(("sodhya", "rasi", "graha"), values):
            assert actual["pinda"][field][body] == int(value), (body, field)


def shadbala_reference(path: Path):
    """优先读 TXT 的原始表。PDF 提取的五列表有竖线分隔。"""
    text = " ".join(path.read_text(encoding="utf-8").replace("|", " ").split())
    heading = "Planet Shadbala In rupas % Strength IshtaPhala KashtaPhala"
    _, found, body = text.partition(heading)
    if not found:
        raise ValueError(f"{path.name} 缺少原版 Shadbala 五列表")
    cells = body.split()
    rows = []
    for i, name in enumerate(samples.MAIN_BODIES[1:8]):
        row = cells[6 * i:6 * i + 6]
        if len(row) != 6 or row[0] != name:
            raise ValueError(f"{path.name} Shadbala 行缺失或错序 {name}")
        rows.append(dict(zip(SHADBALA_FIELDS, map(float, row[1:]))))
    return rows


def test_formal_shadbala_all_columns_and_ranking(formal_extended_bundle):
    bundle = formal_extended_bundle
    refs = shadbala_reference(bundle["path"])
    actual = bundle["chart"]["shadbala"]
    assert actual == bundle["chart"]["vedic"]["shadbala"]
    assert set(actual) == set(range(7))
    for i, row in enumerate(refs):
        got = actual[i]
        assert got["rupas"] == got["virupas"]
        assert got["in_rupas"] == pytest.approx(got["virupas"] / 60)
        assert got["strength_percent"] == pytest.approx(got["strength"] * 100)
        for key, reference in row.items():
            assert abs(got[key] - reference) <= SHADBALA_LIMIT, (
                bundle["sample"], samples.MAIN_BODIES[i + 1], key, got[key], reference
            )
            # 两个打印分数不同就必须能区分高低，不能舍入成并列。
            for j, other in enumerate(refs):
                if reference > other[key]:
                    assert got[key] > actual[j][key], (key, i, j)


def test_formal_vimsopaka_scores_and_ranking(formal_extended_bundle):
    """从原版四列读分数和百分比，包括交点。只允许最后一位的显示舍入。"""
    bundle = formal_extended_bundle
    text = " ".join(bundle["path"].read_text(encoding="utf-8").split())
    heading = (
        "Vimsopaka Dasa Varga (10) Shodasa Varga (16) "
        "Sapta Varga (7) Shad Varga (6)"
    )
    cells = text.split(heading, 1)[1].split()
    actual = bundle["chart"]["vimsopaka"]
    methods = ("dhasavarga", "shodhasavarga", "sapthavarga", "shadvarga")
    failures = []
    for column, method in enumerate(methods):
        expected = []
        scores = []
        for index, name in enumerate(samples.MAIN_BODIES[1:]):
            row = cells[index * 9 : index * 9 + 9]
            assert row[0] == name
            score = Decimal(str(actual[method][index][2]))
            reference = Decimal(row[1 + 2 * column])
            percent = Decimal(row[2 + 2 * column].strip("()%"))
            scores.append(score)
            # 最小权重为 0.5，得分步长为 1/40。还原并列关系，避免
            # case8 的同分项 11.275 分别显示为 11.27 和 11.28。
            expected.append((percent * 8).to_integral_value() / 40)
            if max(abs(score - reference), abs(score * 5 - percent)) > PRINTED_HALF_UNIT:
                failures.append((method, name, score, reference, percent))
        assert scores == expected, (method, scores, expected)
        # 用打印分数独立核对第一名，包含并列。
        printed = [Decimal(cells[i * 9 + 1 + 2 * column]) for i in range(9)]
        assert {i for i, value in enumerate(scores) if value == max(scores)} == {
            i for i, value in enumerate(printed) if value == max(printed)
        }
    assert not failures, (bundle["sample"], failures)


def test_formal_chara_karakas(formal_extended_bundle):
    """TXT 和 PDF 首页的行星名后都注明了角色，包括一星兼任的情况。"""
    bundle = formal_extended_bundle
    text = bundle["path"].read_text(encoding="utf-8")
    header = text.split("Navamsa", 1)[1].split("Maandi", 1)[0]
    expected = {}
    for name, roles in re.findall(r"^(\w+)(?: \(R\))? - (\S+)\s+\d+ ", header, re.M):
        for role in roles.split("/"):
            assert role not in expected
            expected[role] = name
    assert len(expected) == 8
    if bundle["sample"] not in PDF_SAMPLES:
        table = text.split("Chara karaka Planet", 1)[1].split("Ashtakavarga", 1)[0]
        assert expected == dict(re.findall(r"^(\w+K)\s+(\w+)", table, re.M))
    assert bundle["chart"]["vedic"]["chara_karakas"] == expected


def test_formal_planet_states(formal_extended_bundle):
    """从原始英文表读取四列。Mood 的全部标签及排列顺序都要相同。"""
    bundle = formal_extended_bundle
    text = " ".join(bundle["path"].read_text(encoding="utf-8").split())
    states, activity = text.split("Mood (D-1)", 1)[1].split("Planet Activity", 1)
    names = samples.MAIN_BODIES[1:]
    actual = bundle["chart"]["vedic"]["planet_states"]
    assert set(actual) == set(names)
    for i, name in enumerate(names):
        block = states.split(name + " ", 1)[1]
        if i < len(names) - 1:
            block = block.split(names[i + 1] + " ", 1)[0]
        age, alertness, *mood = re.findall(r"(\w+) \(", block)
        assert mood
        assert actual[name] == {
            "age": age,
            "alertness": alertness,
            "mood": mood,
            "activity": activity.split(name + " ", 1)[1].split()[0],
        }


def test_formal_vaiseshikamsa_counts(formal_extended_bundle):
    """核对 Vimsopaka 附带的有利分盘数。原版只在两盘及以上标注级别。"""
    bundle = formal_extended_bundle
    text = bundle["path"].read_text(encoding="utf-8")
    table = text.split("Vaiseshikamsas", 1)[1].split("Vimsopaka", 1)[0]
    lines = table.split("(16)", 1)[1].splitlines()[1:]
    actual = bundle["chart"]["vimsopaka"]
    for i, name in enumerate(samples.MAIN_BODIES[1:]):
        if bundle["sample"] in PDF_SAMPLES:
            # 第二页的文本层每个单元格各占一行，包括留白。
            body, first, second = lines[i * 3 : i * 3 + 3]
        else:
            line = lines[i + 1]
            body, first, second = line[:15], line[15:31], line[31:]
        assert body.strip() == name
        for key, cell in (("dhasavarga", first), ("shodhasavarga", second)):
            count = actual[key][i][0]
            if cell.strip():
                assert count == int(cell.split("-")[0]), (name, key)
            else:
                assert count < 2, (name, key)
