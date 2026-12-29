"""独立的边界和不变量测试，不把合成输入计入 JHora 原版样本。"""

import csv
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
import swisseph as swe
from jhora.horoscope.chart import charts

from jhora_replication.config import ConfigLoadError, load_config
from jhora_replication.dasa_ext import SIGN_ABBR, local_timestamp
from jhora_replication.engine import _jhora8_solar_period, generate_chart
from jhora_replication.ephemeris import jhora8_delta_t_override
from jhora_replication.planet_states import chara_karakas
from jhora_replication.postprocess import apply_postprocess
from jhora_replication.tests import test_formal_acceptance as formal
from jhora_replication.tests.test_jhora_samples import CONFIG_PATH, MAIN_BODIES
from jhora_replication.varga import compute_vargas, nadyamsa
from scripts import compare_jhora


@pytest.mark.parametrize(
    "offset,lat,lon",
    [(-5, 40.71, -74.0), (-3.5, 47.56, -52.71), (5.75, 27.72, 85.32)],
)
@pytest.mark.parametrize("true_nodes", [True, False])
def test_same_instant_across_local_date_change(offset, lat, lon, true_nodes):
    utc = datetime(2000, 2, 29, 1 if offset < 0 else 23, 47, 31)

    def positions(zone):
        local = utc + timedelta(hours=zone)
        return generate_chart({
            "date": local.date().isoformat(), "time": local.time().isoformat(),
            "timezone": zone, "lat": lat, "lon": lon, "true_nodes": true_nodes,
            "strict_ephemeris": True, "include_extended_metrics": True,
        }, config_path=CONFIG_PATH)["vedic"]

    local, reference = positions(offset), positions(0)
    cfg = local["calculation_config"]
    assert cfg["node_mode"] == ("true" if true_nodes else "mean")
    p = local["planet_longitudes"]
    for name in (*MAIN_BODIES, "Sree Lagna"):
        assert p[name] == pytest.approx(reference["planet_longitudes"][name], abs=1e-6)
    assert (p["Ketu"] - p["Rahu"]) % 360 == pytest.approx(180.0, abs=1e-9)
    assert p["Indu Lagna"] % 30 == pytest.approx(p["Moon"] % 30, abs=1e-10)
    assert (p["Bhrigu Bindu"] - p["Rahu"]) % 360 == pytest.approx(
        (p["Moon"] - p["Rahu"]) % 360 / 2, abs=1e-10
    )
    if not true_nodes:
        jd = swe.julday(2000, 2, 29, utc.hour + 47 / 60 + 31 / 3600)
        et = jd + jhora8_delta_t_override(jd) / 86400
        flags = swe.FLG_SWIEPH | swe.FLG_TRUEPOS | swe.FLG_NONUT
        mean = swe.calc(et, swe.MEAN_NODE, flags)[0][0]
        assert p["Rahu"] == pytest.approx((mean - cfg["ayanamsa_degrees"]) % 360, abs=1e-6)


@pytest.mark.parametrize(
    "factor,edge,before,after",
    [
        (9, 30 / 9, "Ar", "Ta"),
        (10, 3, "Ar", "Ta"),
        (30, 5, "Ar", "Aq"),
        (60, 258.5, "Ar", "Ta"),  # case5 月亮位于交界上方 0.52″
        (108, 30 / 108, "Ar", "Ta"),
        (144, 30 / 144, "Ar", "Ta"),
        (150, 30 / 150, "Ar", "Ta"),
    ],
)
def test_varga_edges(factor, edge, before, after):
    # D30 为非等分，交界点本身的归属需要原版另行确认。
    result = compute_vargas(
        {"left": edge - 1e-7, "right": edge + 1e-7}, load_config(CONFIG_PATH),
        charts_mod=charts, sign_abbr=SIGN_ABBR,
    )
    assert result["left"][f"D{factor}"]["rasi"] == before
    assert result["right"][f"D{factor}"]["rasi"] == after


def test_legacy_settings_do_not_leak_into_modern_chart(birth_data):
    modern = dict(birth_data, jhora_compatibility="MODERN")
    before = generate_chart(modern)["vedic"]
    legacy = generate_chart(birth_data)["vedic"]
    after = generate_chart(modern)["vedic"]
    assert legacy["ephemeris"]["delta_t_seconds"] is not None
    assert after["ephemeris"]["delta_t_seconds"] is None
    assert before["planet_longitudes"] == after["planet_longitudes"]
    assert before["calculation_config"] == after["calculation_config"]


def test_shadbala_flag_preserves_five_columns(birth_data):
    scores = generate_chart(birth_data)["shadbala"]
    result = apply_postprocess({"shadbala": scores}, {"bools": {"Shadbala": True}})
    assert result["chart"]["shadbala"] == scores
    for values in scores.values():
        assert values["virupas"] == pytest.approx(sum(
            values[field] for field in ("sthana", "kaala", "dig", "chesta", "naisargika", "drik")
        ))
        for key in ("ishta_phala", "kashta_phala"):
            assert 0 <= values[key] <= 60


@pytest.mark.parametrize(
    "time,sign,star,pada,navamsa",
    [("02:03:03", "Sc", "Jye", 4, "Pi"), ("02:03:04", "Sg", "Mool", 1, "Ar")],
)
def test_moon_d9_and_pada_cross_together(time, sign, star, pada, navamsa):
    chart = generate_chart({
        "date": "2025-03-22", "time": time, "timezone": 8,
        "lon": 116 + 23 / 60, "lat": 39.9, "strict_ephemeris": True,
    }, config_path=CONFIG_PATH)
    moon = chart["vedic"]["body_details"]["Moon"]
    assert abs(moon["longitude"] - 240) < 1 / 3600
    assert (moon["rasi"], moon["nakshatra"], moon["pada"]) == (sign, star, pada)
    assert moon["navamsa"] == chart["vargas"]["Moon"]["D9"]["rasi"] == navamsa


def test_sun_does_not_change_sign_one_arcsecond_early(birth_data):
    original = generate_chart(birth_data)["vedic"]
    ayana = original["calculation_config"]["ayanamsa_degrees"]
    shift = original["planet_longitudes"]["Sun"] % 30 + 0.5 / 3600
    chart = generate_chart(dict(birth_data, ayanamsa=ayana + shift))
    sun = chart["vedic"]["planet_longitudes"]["Sun"]
    assert sun % 30 == pytest.approx(30 - 0.5 / 3600, abs=1e-8)


def test_birth_ayanamsa_applies_at_the_same_instant(tmp_path):
    bundle = formal.load_case_bundle("case5.txt", tmp_path)
    birth = bundle["birth"]
    vedic = bundle["chart"]["vedic"]
    stamp = datetime.fromisoformat(f"{birth['date']}T{birth['time']}")
    jd = swe.julday(stamp.year, stamp.month, stamp.day, stamp.hour + stamp.minute / 60)
    utc = jd - birth["timezone"] / 24
    et = utc + jhora8_delta_t_override(utc) / 86400
    flags = swe.FLG_SWIEPH | swe.FLG_TRUEPOS | swe.FLG_NONUT
    tropical = swe.calc(et, swe.SUN, flags)[0][0]
    sidereal = vedic["planet_longitudes"]["Sun"]
    ayana = vedic["calculation_config"]["ayanamsa_degrees"]
    assert formal._arcseconds(sidereal + ayana, tropical) < 1e-6


def test_solar_period_requires_two_rises_and_a_set():
    assert _jhora8_solar_period(2451545.0, lambda jd: 1.0) is None
    assert _jhora8_solar_period(2451545.0, lambda jd: -1.0) is None


@pytest.mark.parametrize(
    "sample,offset", [("case1.txt", 0), ("case6.txt", 240), ("case7.txt", 120)]
)
def test_pranapada_uses_unrounded_time_since_last_sunrise(sample, offset, tmp_path):
    bundle = formal.load_case_bundle(sample, tmp_path)
    positions = bundle["chart"]["vedic"]["planet_longitudes"]
    actual = positions["Pranapada Lagna"]
    assert actual == pytest.approx((positions["Vighati Lagna"] + offset) % 360, abs=1e-9)
    fields = list(formal.precision_fields(bundle))
    assert next(v for v in fields if v.item == "Pranapada Lagna").grade == "S"
    assert all(v.grade == "S" for v in fields if v.module == "时间型 Upagraha")


@pytest.mark.parametrize(
    "sample,planet,field",
    [("case2.txt", "Mercury", "virupas"), ("case15.pdf", "Saturn", "ishta_phala")],
)
def test_shadbala_printed_last_digit(sample, planet, field, tmp_path):
    fields = formal.precision_fields(formal.load_case_bundle(sample, tmp_path))
    result = next(v for v in fields if v.item == planet and v.field == field)
    assert result.grade == "S", result


def test_display_grades_and_circular_carry():
    angle = formal.PrecisionField("主盘", "Sun", "longitude", "角秒", 0, 359.999999, 0.01, 36)
    assert angle.grade == "S"
    assert angle.difference == pytest.approx(-0.0036)
    assert angle.display(29.999999) == angle.display(30)
    assert replace(angle, actual=0.006 / 3600).grade == "A"
    assert replace(angle, actual=0.02 / 3600).grade == "B"
    assert replace(angle, actual=37 / 3600).grade == "F"
    assert replace(angle, mismatch="navamsa").grade == "F"


def test_precision_csv_keeps_bhava_units_and_discrete_errors(tmp_path):
    bundle = formal.load_case_bundle("case1.txt", tmp_path)
    vedic = bundle["chart"]["vedic"]
    reference = formal.metrics._parse_bhava_table(bundle["metrics_text"])[0]
    vedic["bhava_bala"]["lords_bala"][0] = reference["lords_bala"] + 0.02
    vedic["body_details"]["Moon"]["rasi"] = "invalid"
    fields = [(bundle["sample"], v) for v in formal.precision_fields(bundle)]
    compare_jhora._report_fields(fields, [], 1, tmp_path)
    with (tmp_path / "precision-summary.csv").open(encoding="utf-8-sig") as stream:
        summary = list(csv.DictReader(stream))
    lords = next(row for row in summary if row["指标"] == "lords_bala")
    assert lords["最低等级"] == "B"
    assert lords["超出半个显示末位的数值项"] == "1"
    with (tmp_path / "precision-differences.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert all(row["等级"] != "S" for row in rows)
    lord = next(r for r in rows if r["指标"] == "lords_bala" and r["对象"] == "第1宫")
    assert (lord["误差单位"], lord["等级"]) == ("virupa", "B")
    moon = next(r for r in rows if r["模块"] == "主盘" and r["对象"] == "Moon")
    assert (moon["分类或排序差异"], moon["等级"]) == ("rasi", "F")


def test_report_rejects_an_unpinned_ephemeris(tmp_path, monkeypatch):
    chart = formal.load_case_bundle("case1.txt", tmp_path)["chart"]
    chart["vedic"]["ephemeris"]["data_release"] = "UNKNOWN"
    monkeypatch.setattr(formal, "generate_chart", lambda *args, **kwargs: chart)
    with pytest.raises(ValueError, match="DE431"):
        formal.load_case_bundle("case1.txt", tmp_path)


def test_date_report_rejects_wrong_sequence_even_when_dates_match(tmp_path):
    bundle = formal.load_case_bundle("case1.txt", tmp_path)
    bundle["chart"]["vedic"]["vimsottari"][-1]["maha"] = "unknown"
    with pytest.raises(AssertionError, match="名序不符"):
        formal.dasha_date_differences(bundle)


def test_nonuniform_nadyamsa_edges_and_index_wrap():
    results = nadyamsa({
        "first": 0.21, "second": 0.5, "before": 75 - 1e-7, "after": 75,
        "last": 360 - 1e-7, "wrap": 360,
    })
    assert results["first"] == {"division": 1, "index": 1, "name": "Vasudha"}
    assert results["second"] == {"division": 2, "index": 2, "name": "Vaishnavi"}
    assert results["before"] == {"division": 75, "index": 150, "name": "Parameswari"}
    assert results["after"] == {"division": 76, "index": 1, "name": "Vasudha"}
    assert results["last"] == {"division": 150, "index": 75, "name": "Trailokya Mohanakari"}
    assert results["wrap"] == results["first"]


def test_recommended_nadyamsa_last_half_degree_and_varnadas():
    edges = {"before": 29.5 - 1e-7, "edge": 29.5, "after": 30 - 1e-7, "next": 30}
    traditional = nadyamsa(edges)
    recommended = nadyamsa(edges, recommended=True)
    assert [v["division"] for v in traditional.values()] == [149, 150, 150, 1]
    assert [v["division"] for v in recommended.values()] == [149, 1, 1, 1]
    points = nadyamsa({
        "Lagna": 0.5, "Hora Lagna": 15, "Varnada Lagna": 30.5, "V2": 60.5,
    }, recommended=True)
    assert points["Varnada Lagna"]["division"] == points["V2"]["division"] == 2
    assert points["Varnada Lagna"]["index"] == 149
    assert points["V2"]["index"] == 77


def test_kunda_uses_full_lagna_and_manual_ayanamsa_bypasses_calibration(birth_data):
    chart = generate_chart(birth_data, config_path=CONFIG_PATH)["vedic"]
    ayanamsa = chart["calculation_config"]["ayanamsa_degrees"]
    manual = generate_chart(dict(birth_data, ayanamsa=ayanamsa), config_path=CONFIG_PATH)["vedic"]
    auto, explicit = (v["planet_longitudes"] for v in (chart, manual))
    for points in (auto, explicit):
        assert points["Kunda"] == (points["Lagna"] * 81) % 360
    assert (explicit["Lagna"] - auto["Lagna"]) * 3600 == pytest.approx(1e-6, abs=2e-10)


def test_only_vacant_mixed_mk_uses_moon_mars_strength():
    points = {
        "Lagna": 10, "Sun": 29, "Moon": 56, "Mars": 83, "Mercury": 109.8,
        "Jupiter": 139.3, "Venus": 165, "Saturn": 192, "Rahu": 234, "Ketu": 54,
    }
    for moon, mars, expected in ((400, 300, "Moon"), (300, 400, "Mars")):
        strength = [350, moon, mars, 350, 350, 350, 350]
        assert chara_karakas(points, shadbala=strength)["MK"] == expected
        assert chara_karakas(points, eight_planets=True, shadbala=strength)["MK"] == "Mercury"


def test_period_boundary_is_first_whole_second_after_transition():
    jd = swe.julday(2024, 2, 29, 23 + 59 / 60 + 59 / 3600)
    assert local_timestamp(jd, swe, period_boundary=True) == "2024-02-29T23:59:59"
    assert local_timestamp(jd + 0.1 / 86400, swe, period_boundary=True) == "2024-03-01T00:00:00"
    assert local_timestamp(jd + 0.1 / 86400, swe) == "2024-02-29T23:59:59"


def test_maha_time_check_detects_gap_and_two_second_shift(tmp_path):
    bundle = formal.load_case_bundle("待验收/默认/case27.txt", tmp_path)
    periods = bundle["chart"]["vedic"]["vimsottari_maha"]
    reference = formal.supplement.maha(bundle["path"])[0][2]
    periods[0]["end"] = (reference + timedelta(seconds=2)).isoformat()
    with pytest.raises(AssertionError):
        list(formal.supplement.maha_differences(bundle))
    periods[1]["start"] = periods[0]["end"]
    with pytest.raises(AssertionError):
        formal.test_formal_main_dasha_all_visible_rows_exact(bundle, *formal.MAIN_DASHA_SECTIONS[0])


def test_traditional_profile_is_explicit_and_does_not_leak(birth_data):
    original = generate_chart(birth_data)
    traditional = generate_chart(dict(birth_data, jhora_profile="traditional"))
    after = generate_chart(birth_data)
    assert original["vargas"] == after["vargas"]
    assert original["vedic"]["vimsottari"] == after["vedic"]["vimsottari"]
    assert original["vedic"]["calculation_config"]["effective_year_definition"] == 3
    assert traditional["vedic"]["calculation_config"]["effective_year_definition"] == 1
    assert original["vargas"]["Lagna"]["D3"]["method"] == 5
    assert traditional["vargas"]["Lagna"]["D3"]["method"] == 1
    with pytest.raises(ValueError, match="jhora_profile"):
        generate_chart(dict(birth_data, jhora_profile="unknown"))


def test_one_division_does_not_switch_other_preferences(tmp_path, birth_data):
    path = tmp_path / "single-division.ini"
    source = formal.supplement.ROUND2 / "定向/jhora.ini"
    text = source.read_text(encoding="utf-8")
    path.write_text(text.replace("D3Preference=0", "D3Preference=4"), encoding="utf-8")
    chart = generate_chart(birth_data, path)
    lagna = chart["vargas"]["Lagna"]
    assert lagna["D3"]["method"] == 5
    assert all(lagna[k]["method"] == 1 for k in ("D7", "D10", "D16", "D24", "D60"))
    assert chart["vedic"]["calculation_config"]["jhora_year_definition"] == 3
    path.write_text(text.replace("YearDefinition=0 3", "YearDefinition=0 7"), encoding="utf-8")
    with pytest.raises(ConfigLoadError, match="YearDefinition"):
        load_config(path)


def test_unsupported_karaka_setting_does_not_assume_recommended_mode(tmp_path, birth_data):
    path = tmp_path / "unknown-karaka.ini"
    text = CONFIG_PATH.read_text(encoding="utf-8")
    path.write_text(
        text.replace("CharaKarakaDefinition=3", "CharaKarakaDefinition=99"), encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="CharaKarakaDefinition=99"):
        generate_chart(birth_data, path)
