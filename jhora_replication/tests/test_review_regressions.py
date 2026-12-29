"""入口配置、异常和正式验收的边界回归。"""

import re
from datetime import date, timedelta

import pytest

from jhora_replication import generate_chart
from jhora_replication.config import ConfigLoadError, load_config
from jhora_replication.tests import test_formal_acceptance as formal
from jhora_replication.tests import test_jhora_samples as samples


@pytest.mark.parametrize("extended", [False, True])
@pytest.mark.parametrize("field", ["antara", "start"])
def test_late_dasa_error_after_twenty_valid_date_differences(extended, field):
    sample = "case1.txt"
    path = samples._sample_path(sample)
    if extended:
        key, title = formal.DASHA_SECTIONS[0]
        rows = formal.metrics._parse_dasa_section(
            path.read_text(encoding="utf-8"), title
        )
    else:
        key, title = formal.MAIN_DASHA_SECTIONS[0]
        rows = samples._parse_reference_planet_dasa(path, title, limit=None)
    for row in rows[:20]:
        row["start"] = (
            date.fromisoformat(row["start"]) + timedelta(days=1)
        ).isoformat()
    rows[20][field] = "BAD" if field == "antara" else "1900-01-01"
    if extended:
        bundle = {
            "sample": sample,
            "metrics_text": path.read_text(encoding="utf-8"),
            "chart": {"vedic": {"extended_dasa": {key: rows}}},
        }
        with pytest.raises(AssertionError, match=rows[20][field]):
            formal.test_formal_extended_dasha_all_rows_exact(bundle, key, title)
    else:
        bundle = {"sample": sample, "path": path, "chart": {"vedic": {key: rows}}}
        with pytest.raises(AssertionError, match=rows[20][field]):
            formal.test_formal_main_dasha_all_visible_rows_exact(bundle, key, title)


def test_dasa_abbreviations_do_not_accept_unknown_planets():
    ref = {"maha": "Ma", "antara": "Su", "start": "2000-01-01"}
    actual = dict(ref, maha="Mars", antara="Sugar")
    with pytest.raises(AssertionError, match="Sugar"):
        formal._assert_dasha_rows("test", "Tribhagi", [actual], [ref], planetary=True)


def test_sudasa_whole_table_shift_is_a_precision_regression(tmp_path):
    bundle = formal.load_case_bundle("case1.txt", tmp_path)
    rows = bundle["chart"]["vedic"]["extended_dasa"]["sudasa"]
    for row in rows:
        row["start"] = (date.fromisoformat(row["start"]) + timedelta(days=1)).isoformat()
    # 原有兼容性检查接受一天误差，逐行精度回归必须检出整表偏移。
    formal.test_formal_extended_dasha_all_rows_exact(bundle, "sudasa", "Sudasa")
    differences = formal.dasha_date_differences(bundle)
    assert len(differences) == 144
    assert all(row[1] == "sudasa" and row[-1] == 1 for row in differences)
    with pytest.raises(AssertionError, match="144 行起日回退"):
        formal.test_precision_dasha_dates(bundle)


def test_dasa_year_settings_affect_main_and_extended_dates(tmp_path):
    path = tmp_path / "sidereal.ini"
    config = samples.CONFIG_PATH.read_text(encoding="utf-8")
    path.write_text(
        re.sub(r"(?m)^(YearDefinition=\d+ )7$", r"\g<1>1", config),
        encoding="utf-8",
    )
    birth = formal.metrics._parse_birth_data(samples._sample_path("case1.txt"))
    tropical = generate_chart(birth)["vedic"]
    sidereal = generate_chart(birth, path)["vedic"]
    assert tropical["vimsottari"][-1]["start"] != sidereal["vimsottari"][-1]["start"]
    for key, _ in formal.DASHA_SECTIONS:
        first = tropical["extended_dasa"][key]
        second = sidereal["extended_dasa"][key]
        assert len(first) == len(second) > 0
        assert any(a["start"] != b["start"] for a, b in zip(first, second))


def test_config_error_keeps_original_cause(tmp_path):
    path = tmp_path / "bad.ini"
    with pytest.raises(ConfigLoadError, match="not found"):
        load_config(path)
    path.write_text("missing section header", encoding="utf-8")
    with pytest.raises(ConfigLoadError, match="parse"):
        load_config(path)


def test_default_chart_reuses_upagrahas(birth_data):
    chart = generate_chart(birth_data)
    values = chart["vedic"]["planet_longitudes"]
    assert chart["upagrahas"] == {"Mandi": values["Maandi"], "Gulika": values["Gulika"]}


@pytest.mark.parametrize(
    ("name", "day", "offset"),
    [
        ("Asia/Shanghai", "2000-02-29", 8),
        ("America/New_York", "2020-07-01", -4),
        ("America/New_York", "2020-01-01", -5),
        ("Asia/Kathmandu", "2020-01-01", 5.75),
    ],
)
def test_local_timezone_uses_birth_date(birth_data, name, day, offset):
    birth = dict(birth_data, date=day, timezone=name)
    zone = generate_chart(birth)
    numeric = generate_chart(dict(birth, timezone=offset))
    assert zone["vedic"]["planet_longitudes"] == numeric["vedic"]["planet_longitudes"]
    assert birth["timezone"] == name


@pytest.mark.parametrize("time, offset", [("01:30:00", -4), ("01:30:00-05:00", -5)])
def test_repeated_local_time_uses_first_occurrence_or_explicit_offset(
    birth_data, time, offset
):
    birth = dict(birth_data, date="2020-11-01", time=time, timezone="America/New_York")
    zone = generate_chart(birth)
    numeric = generate_chart(dict(birth, time="01:30:00", timezone=offset))
    assert zone["vedic"]["planet_longitudes"] == numeric["vedic"]["planet_longitudes"]


def test_nonexistent_local_time_is_rejected(birth_data):
    with pytest.raises(ValueError, match="不存在"):
        generate_chart(dict(birth_data, date="2020-03-08", timezone="America/New_York"))


def test_inconsistent_timezone_offset_is_rejected(birth_data):
    with pytest.raises(ValueError, match="偏移与指定时区不一致"):
        generate_chart(
            dict(birth_data, time="12:00:00+09:00", timezone="Asia/Shanghai")
        )


def test_configured_ayanamsa_and_explicit_overrides(tmp_path, birth_data):
    config = samples.CONFIG_PATH.read_text(encoding="utf-8")
    path = tmp_path / "alternate.ini"
    path.write_text(
        config.replace("UserSelectedAyanamsa=21", "UserSelectedAyanamsa=17")
        .replace("TrueNodes=1", "TrueNodes=0")
        .replace(
            "DeltaFromUserSelectedAyanamsa=0.000000", "DeltaFromUserSelectedAyanamsa=1"
        ),
        encoding="utf-8",
    )
    base = generate_chart(birth_data)["vedic"]["calculation_config"]
    changed = generate_chart(birth_data, path)["vedic"]["calculation_config"]
    assert base["node_mode"] == "true"
    assert changed["node_mode"] == "mean"
    assert changed["ayanamsa_degrees"] - base["ayanamsa_degrees"] == pytest.approx(
        2.12, abs=0.02
    )
    explicit = generate_chart(dict(birth_data, ayanamsa=22.5, true_nodes=True), path)
    metadata = explicit["vedic"]["calculation_config"]
    assert metadata["ayanamsa_degrees"] == 22.5
    assert metadata["node_mode"] == "true"


@pytest.mark.parametrize("selection", ["99", "21.5", "wrong"])
def test_unrecognized_ayanamsa_does_not_fall_back_to_default(
    tmp_path, birth_data, selection
):
    config = samples.CONFIG_PATH.read_text(encoding="utf-8")
    path = tmp_path / "unsupported.ini"
    path.write_text(
        config.replace("UserSelectedAyanamsa=21", f"UserSelectedAyanamsa={selection}"),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="UserSelectedAyanamsa"):
        generate_chart(birth_data, path)
    result = generate_chart(dict(birth_data, ayanamsa=23.0), path)
    assert result["vedic"]["calculation_config"]["ayanamsa_degrees"] == 23.0


@pytest.mark.parametrize("field", ["nakshatra", "pada"])
def test_important_sphuta_rejects_wrong_classification(field, monkeypatch):
    path = samples._sample_path("case1.txt")
    chart = generate_chart(samples._parse_birth_data(path))
    chart["vedic"]["body_details"]["Tithi Sphuta"][field] = "BAD"
    monkeypatch.setattr(formal, "generate_chart", lambda *args, **kwargs: chart)
    with pytest.raises(AssertionError, match=field):
        formal.test_formal_sphutas_meet_typed_acceptance_lines(path.name)


def test_bhrigu_bindu_rejects_three_arcminutes_error():
    path = samples._sample_path("case1.txt")
    chart = generate_chart(samples._parse_birth_data(path))
    chart["vedic"]["planet_longitudes"]["Bhrigu Bindu"] += 3 / 60
    bundle = {"sample": path.name, "path": path, "chart": chart}
    with pytest.raises(AssertionError, match="Bhrigu Bindu"):
        formal.test_formal_auxiliary_positions(bundle)


def test_sree_lagna_and_sphuta_aliases_use_the_same_longitudes(birth_data):
    vedic = generate_chart(birth_data)["vedic"]
    points = vedic["planet_longitudes"]
    assert points["Sree Lagna"] == pytest.approx(
        (points["Lagna"] + 27 * points["Moon"]) % 360, abs=1e-9,
    )
    assert vedic["mrityu_sphuta"] == points["Mrityu Sphuta"]
    assert vedic["sookshma_trisphuta"] == points["Sookshma TriSphuta"]
    assert points["Yogi Sphuta"] == pytest.approx(
        (points["Yoga Sphuta"] + 280 / 3) % 360, abs=1e-9,
    )


def test_vimsopaka_flag_preserves_computed_scores(birth_data):
    from jhora_replication.postprocess import apply_postprocess

    scores = generate_chart(birth_data)["vimsopaka"]
    result = apply_postprocess({"vimsopaka": scores}, {"bools": {"Vimsopaka": True}})
    assert result["chart"]["vimsopaka"] == scores


def test_future_solar_return_at_midnight_uses_period_delta_t():
    path = samples._sample_path("case1.txt")
    birth = formal.metrics._parse_birth_data(path)
    birth.pop("ayanamsa")
    actual = generate_chart(birth)["vedic"]["extended_dasa"]
    for system, title, index in (
        ("shoola", "Shoola dasa", 59),
        ("niryana_shoola", "Niryana Shoola Dasa", 67),
    ):
        expected = formal.metrics._parse_dasa_section(path.read_text(encoding="utf-8"), title)
        assert actual[system][index]["start"] == expected[index]["start"]


def test_planet_states_use_circular_distance_and_running_ghati():
    from jhora_replication.planet_states import planet_states

    positions = dict(zip(
        samples.MAIN_BODIES,
        [0, 359, 1, 60, 120, 100, 75, 23, 185, 5],
    ))
    before = planet_states(positions, 1439.99, use_compound=False)
    after = planet_states(positions, 1440, use_compound=False)
    assert "Kopita" in before["Moon"]["mood"]
    assert before["Moon"]["age"] == "Baala"
    assert before["Moon"]["activity"] == "Gamana"
    assert after["Moon"]["activity"] == "Aagamana"
