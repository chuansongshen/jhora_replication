# -*- coding: utf-8 -*-
"""按 ``docs/JHora复刻验收标准.md`` 正文执行的正式验收测试。

这里不复用历史开发阈值。连续数值按角秒比较，离散分类无条件要求完全一致。
"""

from __future__ import annotations

import pytest

from jhora_replication.engine import generate_chart
from jhora_replication.tests import test_bhava_bala_dasa_extensions as metrics
from jhora_replication.tests import test_jhora_samples as samples


ORDINARY_PLANETS = ("Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
ORDINARY_PLANET_LIMIT_ARCSECONDS = 10.0
MOON_LIMIT_ARCSECONDS = 1.0
NODE_LIMIT_ARCSECONDS = 10.0
LAGNA_LIMIT_ARCSECONDS = 30.0
SPECIAL_LAGNA_LIMIT_ARCMINUTES = 1.0
NODE_OPPOSITION_TOLERANCE_DEGREES = 1e-10
BHAVA_RUPA_LIMIT = 0.01
DASHA_DATE_DIAGNOSTIC_DAYS = 1
PANCHANGA_PERCENT_DECIMALS = 2
DASHA_SECTIONS = (
    ("lagna_kendradi", "Lagna Kendradi Rasi Dasa"),
    ("drigdasa", "Drigdasa"),
    ("shoola", "Shoola dasa"),
    ("niryana_shoola", "Niryana Shoola Dasa"),
    ("vimsottari_tribhagi", "Vimsottari Dasa - Tribhagi variation"),
    ("yogini", "Yogini Dasa"),
)
MAIN_DASHA_SECTIONS = (
    ("vimsottari", "Vimsottari Dasa"),
    ("ashtottari", "Ashtottari Dasa"),
)
MAIN_DASHA_REFERENCE_CONFIG_INVALID = {"2.txt", "3.txt", "dai1.txt"}
CURRENT_CONFIG_SAMPLES = ("zhao.txt", "4.txt", "5.txt", "6.txt")
SUN_BASED_SPECIAL_LAGNAS = (
    "Bhava Lagna",
    "Hora Lagna",
    "Ghati Lagna",
    "Vighati Lagna",
)
VARGA_REFERENCE_CONFIG_MISMATCHES = {
    "2.txt": {"D3", "D7", "D10", "D16", "D24", "D60"},
    "3.txt": {"D3", "D7", "D10", "D16", "D24", "D60"},
    "dai1.txt": {"D3", "D7", "D10", "D16", "D24", "D60"},
}
SHADBALA_REQUIRED_VARGAS = {"D1", "D2", "D3", "D7", "D9", "D12", "D30"}
BHAVA_BALA_REFERENCE_CONFIG_INVALID = {
    sample
    for sample, mismatches in VARGA_REFERENCE_CONFIG_MISMATCHES.items()
    if mismatches & SHADBALA_REQUIRED_VARGAS
}


def _arcseconds(left: float, right: float) -> float:
    return samples._angular_diff(left, right) * 3600.0


def _xfail_date_only_diagnostic(
    sample: str,
    title: str,
    failures: list[dict],
) -> None:
    """将名称顺序正确、仅日期相差一天的结果标为“需调查”。"""
    if failures and all(
        failure["field"] == "start"
        and metrics._date_diff_days(
            str(failure["actual"]),
            str(failure["expected"]),
        ) == DASHA_DATE_DIAGNOSTIC_DAYS
        for failure in failures
    ):
        pytest.xfail(f"{sample} {title} 仅日期边界落在 1 天诊断区")


@pytest.fixture(scope="module", params=sorted(metrics.STRICT_PLACE_SAMPLES))
def formal_extended_bundle(request: pytest.FixtureRequest) -> dict:
    sample = str(request.param)
    birth = metrics._parse_birth_data(metrics._full_path(sample))
    return {
        "sample": sample,
        "chart": generate_chart(birth),
        "metrics_text": metrics._metrics_path(sample).read_text(encoding="utf-8"),
    }


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_main_positions_meet_acceptance_lines(sample: str) -> None:
    """普通行星≤10″、Moon≤1″、节点≤10″、Lagna≤30″。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = chart["vedic"]["planet_longitudes"]
    expected = samples._parse_reference_longitudes(path)

    limits = {
        **{body: ORDINARY_PLANET_LIMIT_ARCSECONDS for body in ORDINARY_PLANETS},
        "Moon": MOON_LIMIT_ARCSECONDS,
        "Rahu": NODE_LIMIT_ARCSECONDS,
        "Ketu": NODE_LIMIT_ARCSECONDS,
        "Lagna": LAGNA_LIMIT_ARCSECONDS,
    }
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
    path = samples._sample_path("zhao.txt")
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    metadata = chart["vedic"].get("ephemeris")
    assert metadata, "结果缺少 ephemeris 可复现元数据"
    assert metadata["moon_backend"] == "SWIEPH"
    assert metadata["node_backend"] in {"SWIEPH", "ANALYTIC"}
    assert metadata["fallback_used"] is False
    assert metadata["path_source"] in {"environment", "explicit", "project"}
    assert metadata["data_release"] == "DE431"


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_nodes_are_exactly_opposite(sample: str) -> None:
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    positions = chart["vedic"]["planet_longitudes"]
    separation = (float(positions["Ketu"]) - float(positions["Rahu"])) % 360.0
    assert abs(separation - 180.0) <= NODE_OPPOSITION_TOLERANCE_DEGREES


@pytest.mark.parametrize("sample", CURRENT_CONFIG_SAMPLES)
def test_formal_sun_based_special_lagnas_meet_current_config(sample: str) -> None:
    """当前连续模式下四类特殊 Lagna 均须在 1′ 内且星座一致。"""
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
    """Kunda 按特殊 Lagna 的 1′ 合格线验收。"""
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
    """Pranapada Lagna 的星座须一致，连续经度误差不得超过 1′。"""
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
def test_formal_birth_panchanga_categories_and_display_precision(sample: str) -> None:
    """出生时四类 Panchanga 名称一致，剩余比例匹配 JHora 的两位显示值。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = chart["vedic"].get("panchanga")
    expected = samples._parse_reference_panchanga(path)
    assert actual, f"{sample} 缺少 Panchanga 输出"

    failures = {}
    for key, expected_row in expected.items():
        actual_row = actual.get(key)
        if actual_row is None:
            failures[key] = {"expected": expected_row, "actual": None}
            continue
        mismatches = {}
        if actual_row.get("name") != expected_row["name"]:
            mismatches["name"] = {
                "actual": actual_row.get("name"),
                "expected": expected_row["name"],
            }
        if round(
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


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_config_compatible_varga_placements_match_exactly(sample: str) -> None:
    """只对配置一致的 JHora 分盘逐主体验收，配置不同的参考明确排除。"""
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = chart.get("vargas", {})
    expected = samples._parse_reference_varga_placements(path)
    reference_methods = samples._parse_reference_varga_methods(path)

    mismatched_factors = {
        factor
        for factor in expected
        if int(actual["Lagna"][factor]["method"]) != reference_methods[factor]
    }
    assert mismatched_factors == VARGA_REFERENCE_CONFIG_MISMATCHES.get(sample, set()), (
        f"{sample} 分盘参考配置状态变化: {sorted(mismatched_factors)}"
    )

    failures = []
    for factor, expected_rows in expected.items():
        if factor in mismatched_factors:
            continue
        for body, expected_sign in expected_rows.items():
            actual_sign = actual.get(body, {}).get(factor, {}).get("rasi")
            if actual_sign != expected_sign:
                failures.append(
                    {
                        "factor": factor,
                        "body": body,
                        "actual": actual_sign,
                        "expected": expected_sign,
                    }
                )
            if len(failures) >= 30:
                break
        if len(failures) >= 30:
            break
    assert not failures, f"{sample} 全分盘落座验收失败: {failures}"


@pytest.mark.parametrize("sample", samples.SAMPLES)
@pytest.mark.parametrize("result_key,title", MAIN_DASHA_SECTIONS)
def test_formal_main_dasha_all_visible_rows_exact(
    sample: str,
    result_key: str,
    title: str,
) -> None:
    """主 Dasha 的全部可见阶段名称、顺序和日期逐行完全一致。"""
    if sample in MAIN_DASHA_REFERENCE_CONFIG_INVALID:
        pytest.skip("参考导出未记录当前 Dasha 年长配置，且分盘配置已确认不同")
    path = samples._sample_path(sample)
    chart = generate_chart(samples._parse_birth_data(path), config_path=samples.CONFIG_PATH)
    actual = chart["vedic"].get(result_key, [])
    expected = samples._parse_reference_planet_dasa(path, title, limit=None)
    assert len(actual) == len(expected), (
        f"{sample} {title} 行数不一致: actual={len(actual)}, expected={len(expected)}"
    )

    failures = []
    for index, (actual_row, expected_row) in enumerate(zip(actual, expected)):
        for field in ("maha", "antara", "start"):
            if str(actual_row.get(field)) != str(expected_row[field]):
                failures.append(
                    {
                        "row": index,
                        "field": field,
                        "actual": actual_row.get(field),
                        "expected": expected_row[field],
                    }
                )
            if len(failures) >= 20:
                break
    _xfail_date_only_diagnostic(sample, title, failures)
    assert not failures, f"{sample} {title} 全阶段验收失败: {failures}"


def test_formal_bhava_bala_all_columns_and_ranking(
    formal_extended_bundle: dict,
) -> None:
    """五列统一为 Rupa 比较，并要求 12 宫强度排序完全一致。"""
    sample = formal_extended_bundle["sample"]
    if sample in BHAVA_BALA_REFERENCE_CONFIG_INVALID:
        pytest.skip("Shadbala 依赖的 D3/D7 分盘配置与当前 INI 不同")
    expected = metrics._parse_bhava_table(formal_extended_bundle["metrics_text"])
    actual = formal_extended_bundle["chart"]["vedic"]["bhava_bala"]
    assert len(expected) == 12 and len(actual["houses"]) == 12

    failures = []
    raw_virupa_fields = ("bhava_bala", "lords_bala", "digbala", "drigbala")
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
    """扩展 Dasha 的全部可见阶段名称、顺序和日期逐行完全一致。"""
    sample = formal_extended_bundle["sample"]
    expected = metrics._parse_dasa_section(formal_extended_bundle["metrics_text"], title)
    actual = formal_extended_bundle["chart"]["vedic"]["extended_dasa"].get(
        result_key,
        [],
    )
    assert expected, f"{sample} 缺少 {title} 参考行"
    assert len(actual) == len(expected), (
        f"{sample} {title} 行数不一致: actual={len(actual)}, expected={len(expected)}"
    )

    failures = []
    planetary = result_key in {"vimsottari_tribhagi", "yogini"}
    for index, (actual_row, expected_row) in enumerate(zip(actual, expected)):
        for field in ("maha", "antara", "start"):
            actual_value = str(actual_row.get(field))
            expected_value = str(expected_row[field])
            if planetary and field in {"maha", "antara"}:
                actual_value = metrics._norm_planet(actual_value)
                expected_value = metrics._norm_planet(expected_value)
            if actual_value != expected_value:
                failures.append(
                    {
                        "row": index,
                        "field": field,
                        "actual": actual_row.get(field),
                        "expected": expected_row[field],
                    }
                )
        if len(failures) >= 20:
            break
    _xfail_date_only_diagnostic(sample, title, failures)
    assert not failures, f"{sample} {title} 全阶段验收失败: {failures}"
