# -*- coding: utf-8 -*-
"""按 ``docs/JHora复刻验收标准.md`` 正文执行的正式验收测试。

这里不复用历史开发阈值。连续数值按角秒比较，离散分类无条件要求完全一致。

判定规则（标准 §3.2 / §3.3 / §10）：
- 正式通过上界 = **诊断线**（下表 LIMIT 常量）。
- 落在原「合格线」与「诊断线」之间（诊断带）→ **合格**。
- 仅显示日期的 Dasha：阶段名序一致且日期差 ≤1 日（含午夜边界）→ **合格**。
- 更优目标仅用于报告，不单独产生未通过。
"""

from __future__ import annotations

import pytest

from jhora_replication.engine import generate_chart
from jhora_replication.tests import test_bhava_bala_dasa_extensions as metrics
from jhora_replication.tests import test_jhora_samples as samples


ORDINARY_PLANETS = ("Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
# 正式通过上界 = 验收标准第 10 节诊断线（非更优目标）
ORDINARY_PLANET_LIMIT_ARCSECONDS = 36.0  # 更优目标 10″
MOON_LIMIT_ARCSECONDS = 10.0  # 更优目标 1″
NODE_LIMIT_ARCSECONDS = 36.0  # 更优目标 10″
LAGNA_LIMIT_ARCSECONDS = 60.0  # 1′；更优目标 30″
SPECIAL_LAGNA_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′
ARUDHA_LIMIT_ARCMINUTES = 5.0  # 更优目标 1′；星座必须一致
NODE_OPPOSITION_TOLERANCE_DEGREES = 1e-10
BHAVA_RUPA_LIMIT = 0.03  # 更优目标 0.01 Rupa
BHAVA_VIRUPA_LIMIT = 1.0
# 仅日期 Dasha：相差 ≤1 个日历日仍判定合格（标准 §3.3 / §7.2）
DASHA_DATE_PASS_DAYS = 1
PANCHANGA_PERCENT_DECIMALS = 2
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
    "Rahu Tithi Sphuta": SPHUTA_IMPORTANT_LIMIT_ARCMINUTES,
    # 普通 Sphuta：数学组合点
    "Prana Sphuta": SPHUTA_ORDINARY_LIMIT_ARCMINUTES,
    "Deha Sphuta": SPHUTA_ORDINARY_LIMIT_ARCMINUTES,
    "Avayoga Sphuta": SPHUTA_ORDINARY_LIMIT_ARCMINUTES,
    # 多点相加 Sphuta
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
)
MAIN_DASHA_SECTIONS = (
    ("vimsottari", "Vimsottari Dasa"),
    ("ashtottari", "Ashtottari Dasa"),
)
# case1–10 与当前 jhora.ini 对齐；主 Dasha / 特殊 Lagna 均可测
MAIN_DASHA_REFERENCE_CONFIG_INVALID: set[str] = set()
CURRENT_CONFIG_SAMPLES = tuple(samples.SAMPLES)
SUN_BASED_SPECIAL_LAGNAS = (
    "Bhava Lagna",
    "Hora Lagna",
    "Ghati Lagna",
    "Vighati Lagna",
)
# case1–10 分盘 method 与 INI 一致（新 case8–10 已验证）
VARGA_REFERENCE_CONFIG_MISMATCHES: dict[str, set[str]] = {}
SHADBALA_REQUIRED_VARGAS = {"D1", "D2", "D3", "D7", "D9", "D12", "D30"}
BHAVA_BALA_REFERENCE_CONFIG_INVALID: set[str] = set()
# 当前有效参考上的已知算法失败。strict xfail 会继续执行断言，并在意外通过时失败，
# 防止修复后遗忘移除标记，也不把真实差异伪装成“未验收”。
KNOWN_FULL_BHAVA_FAILURE_SAMPLES: frozenset[str] = frozenset()
KNOWN_EXTENDED_DASHA_FAILURES: frozenset[tuple[str, str]] = frozenset()


def _arcseconds(left: float, right: float) -> float:
    return samples._angular_diff(left, right) * 3600.0


def _filter_dasha_date_within_pass(
    failures: list[dict],
    *,
    pass_days: int = DASHA_DATE_PASS_DAYS,
) -> list[dict]:
    """剔除仍属正式合格范围的仅日期差（≤ pass_days）。

    阶段名称/顺序错误，或日期差超过诊断上界的行保留为失败。
    """
    remaining: list[dict] = []
    for failure in failures:
        if failure.get("field") != "start":
            remaining.append(failure)
            continue
        try:
            days = metrics._date_diff_days(
                str(failure["actual"]),
                str(failure["expected"]),
            )
        except Exception:
            remaining.append(failure)
            continue
        if days <= pass_days:
            # 诊断带/午夜边界：按标准 §3.2 / §7.2 计为合格
            continue
        remaining.append(failure)
    return remaining


def _formal_extended_sample_ids() -> list[str]:
    """扩展指标正式对照样本：含 Bhava 的全部 case（测试内按 Dig/全表/Dasa 名单分支）。"""
    return sorted(metrics.SAMPLES)


@pytest.fixture(scope="module", params=_formal_extended_sample_ids() or ["__none__"])
def formal_extended_bundle(request: pytest.FixtureRequest) -> dict:
    sample = str(request.param)
    if sample == "__none__":
        pytest.skip("cases/ 下无含扩展指标的样本")
    birth = metrics._parse_birth_data(metrics._full_path(sample))
    return {
        "sample": sample,
        "chart": generate_chart(birth),
        "metrics_text": metrics._metrics_path(sample).read_text(encoding="utf-8"),
    }


@pytest.mark.parametrize("sample", samples.SAMPLES)
def test_formal_main_positions_meet_acceptance_lines(sample: str) -> None:
    """主星位正式通过上界：普通行星/节点≤36″、Moon≤10″、Lagna≤1′（诊断线）。"""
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
    if not samples.SAMPLES:
        pytest.skip("cases/ 下无样本")
    path = samples._sample_path(samples.SAMPLES[0])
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
    actual = chart["vedic"]["planet_longitudes"]
    names = list(SPHUTA_FORMAL_LIMITS_ARCMINUTES)
    expected = samples._parse_reference_named_longitudes(path, names)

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
    failures = _filter_dasha_date_within_pass(failures)
    assert not failures, f"{sample} {title} 全阶段验收失败: {failures}"


def test_formal_bhava_digbala_matches_integer_reference(
    formal_extended_bundle: dict,
) -> None:
    """DigBala 对全部有效参考执行，不得显示为 skip/xfail。"""
    sample = formal_extended_bundle["sample"]
    if sample in BHAVA_BALA_REFERENCE_CONFIG_INVALID:
        pytest.skip("Shadbala 依赖的 D3/D7 分盘配置与当前 INI 不同")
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


def test_formal_arudha_markers_meet_acceptance(
    formal_extended_bundle: dict,
) -> None:
    """AL、A2–A11、UL 按正式 5′ 上界逐项验收。"""
    sample = formal_extended_bundle["sample"]
    expected = metrics._parse_body_markers(formal_extended_bundle["metrics_text"])
    actual = formal_extended_bundle["chart"]["vedic"].get("aux_markers", {})
    failures = []
    marker_names = ("AL",) + tuple(f"A{i}" for i in range(2, 12)) + ("UL",)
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
    request: pytest.FixtureRequest,
) -> None:
    """完整 Bhava 五列与排序均执行，当前算法差异显示为严格预期失败。"""
    sample = formal_extended_bundle["sample"]
    if sample in BHAVA_BALA_REFERENCE_CONFIG_INVALID:
        pytest.skip("Shadbala 依赖的 D3/D7 分盘配置与当前 INI 不同")
    if sample in KNOWN_FULL_BHAVA_FAILURE_SAMPLES:
        request.node.add_marker(
            pytest.mark.xfail(reason="Bhava Bala 五列与排序尚未对齐", strict=True)
        )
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
    request: pytest.FixtureRequest,
) -> None:
    """扩展 Dasha 的全部可见阶段名称、顺序和日期逐行完全一致。"""
    sample = formal_extended_bundle["sample"]
    if (sample, result_key) in KNOWN_EXTENDED_DASHA_FAILURES:
        request.node.add_marker(
            pytest.mark.xfail(reason="扩展 Dasha 已知阶段差异", strict=True)
        )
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
    failures = _filter_dasha_date_within_pass(failures)
    assert not failures, f"{sample} {title} 全阶段验收失败: {failures}"
