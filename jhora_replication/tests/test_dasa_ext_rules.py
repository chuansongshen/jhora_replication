# -*- coding: utf-8 -*-
"""扩展 Dasha 中不依赖本地案例文件的规则回归。"""

from __future__ import annotations

import math

import pytest

from jhora import const, utils
from jhora.horoscope.chart import house

from jhora_replication import dasa_ext


def _planet_positions(
    overrides: dict[int, tuple[int, float]] | None = None,
) -> list[list[object]]:
    """构造 Ascendant + Sun..Ketu 的最小 D1 位置表。"""
    positions: list[list[object]] = [[const._ascendant_symbol, (0, 0.0)]]
    defaults = [(planet, (planet, 10.0 + planet)) for planet in range(9)]
    for planet, position in defaults:
        if overrides and planet in overrides:
            position = overrides[planet]
        positions.append([planet, position])
    return positions


def test_aquarius_dasha_owner_uses_rahu_when_saturn_is_in_aquarius() -> None:
    positions = _planet_positions(
        {
            const.SATURN_ID: (const.AQUARIUS, 18.0),
            const.RAHU_ID: (const.TAURUS, 12.0),
        }
    )

    owner = dasa_ext._jhora_dasha_owner(
        const.AQUARIUS,
        positions,
        const_mod=const,
        house_mod=house,
        utils_mod=utils,
    )

    assert owner == const.RAHU_ID


@pytest.mark.parametrize(
    "shared_sign, expected",
    [(const.TAURUS, const.RAHU_ID), (const.PISCES, const.SATURN_ID)],
)
def test_aquarius_colords_sharing_a_sign(shared_sign, expected):
    positions = _planet_positions({
        const.SATURN_ID: (shared_sign, 29.0),
        const.RAHU_ID: (shared_sign, 11.0),
        const.KETU_ID: ((shared_sign + 6) % 12, 11.0),
    })
    owner = dasa_ext._jhora_dasha_owner(
        const.AQUARIUS, positions, const_mod=const, house_mod=house, utils_mod=utils,
    )
    assert owner == expected


def test_aquarius_owner_ignores_ascendant_when_counting_companions():
    positions = _planet_positions({
        const.SUN_ID: (const.VIRGO, 7.0),
        const.MERCURY_ID: (const.LEO, 19.0),
        const.JUPITER_ID: (const.GEMINI, 12.0),
        const.VENUS_ID: (const.LEO, 7.0),
        const.SATURN_ID: (const.LEO, 3.0),
        const.RAHU_ID: (const.VIRGO, 23.0),
        const.KETU_ID: (const.PISCES, 23.0),
    })
    for ascendant in (const.ARIES, const.VIRGO, const.LEO):
        positions[0][1] = (ascendant, 6.0)
        assert dasa_ext._jhora_dasha_owner(
            const.AQUARIUS, positions, const_mod=const, house_mod=house, utils_mod=utils,
        ) == const.SATURN_ID


@pytest.mark.parametrize(
    ("sign", "owner", "owner_position", "expected_years"),
    (
        (const.GEMINI, const.MERCURY_ID, (const.VIRGO, 12.0), 4.0),
        (const.VIRGO, const.MERCURY_ID, (const.VIRGO, 12.0), 12.0),
        (const.AQUARIUS, const.RAHU_ID, (const.SAGITTARIUS, 12.0), 2.0),
        (const.AQUARIUS, const.RAHU_ID, (const.TAURUS, 12.0), 10.0),
    ),
)
def test_narayana_duration_uses_jhora_dignity_exceptions(
    sign: int,
    owner: int,
    owner_position: tuple[int, float],
    expected_years: float,
) -> None:
    positions = _planet_positions({owner: owner_position})

    duration = dasa_ext._narayana_duration_for_owner(
        sign,
        owner,
        positions,
        const_mod=const,
        utils_mod=utils,
    )

    assert duration == expected_years


def test_drig_shoola_strength_uses_dynamic_aquarius_owner_oddity() -> None:
    # 传统 Saturn 比较打平，但动态 Rahu 宫主能够区分 Aquarius/Leo。
    positions = _planet_positions(
        {
            const.SUN_ID: (const.VIRGO, 18.4),
            const.MOON_ID: (const.LIBRA, 20.0),
            const.MARS_ID: (const.SAGITTARIUS, 15.0),
            const.MERCURY_ID: (const.VIRGO, 8.0),
            const.JUPITER_ID: (const.VIRGO, 5.0),
            const.VENUS_ID: (const.LIBRA, 10.0),
            const.SATURN_ID: (const.SCORPIO, 18.9),
            const.RAHU_ID: (const.LEO, 19.5),
            const.KETU_ID: (const.AQUARIUS, 19.5),
        }
    )

    stronger = dasa_ext._jhora_stronger_opposite_sign(
        const.AQUARIUS,
        positions,
        const_mod=const,
        house_mod=house,
        utils_mod=utils,
    )

    assert stronger == const.LEO


@pytest.mark.parametrize(
    ("planet", "sign", "corrected", "uncorrected"),
    [
        (const.MARS_ID, const.ARIES, 5, 7),
        (const.MERCURY_ID, const.VIRGO, 5, 17),
        (const.RAHU_ID, const.AQUARIUS, 6, 18),
        (const.KETU_ID, const.SCORPIO, 5, 7),
        (const.MARS_ID, const.VIRGO, 7, 7),
    ],
)
def test_moola_root_correction_and_zero_remainder(
    planet, sign, corrected, uncorrected,
):
    for no_correction, years in ((False, corrected), (True, uncorrected)):
        assert dasa_ext._moola_years(
            planet, sign, const_mod=const, no_correction=no_correction,
        ) == years


@pytest.mark.parametrize(
    "mansion,previous,current",
    [
        (0, "Rah", "Rah"), (2, "Rah", "Ven"), (5, "Ven", "Sun"),
        (9, "Sun", "Moon"), (12, "Moon", "Mars"), (16, "Mars", "Merc"),
        (19, "Merc", "Sat"), (22, "Sat", "Jup"), (25, "Jup", "Rah"),
    ],
)
def test_ashtottari_boundaries(mansion, previous, current):
    edge = mansion * 360 / 27
    before = math.nextafter(edge or 360, 0)
    for moon, lord in ((before, previous), (edge, current)):
        rows, _ = dasa_ext.lunar_periods(
            moon, system="ashtottari", origin_jd=2451545.0, timezone=0,
            advance_years=lambda jd, years, **kwargs: jd + years * 365,
            utils_mod=utils, swe_mod=None,
        )
        assert len(rows) == 64
        assert rows[0]["maha"] == rows[0]["antara"] == lord
        assert sum(r["duration_years"] for r in rows) == pytest.approx(108)
    # 零点在 Rahu 十二年主期正中间，其余分界都是新主期的起点。
    assert rows[0]["start"] == ("1994-01-02" if mansion == 0 else "2000-01-01")


def test_kalachakra_wraps_from_revati_to_aswini():
    rows = dasa_ext._kalachakra_periods(
        359.0,
        const_mod=const,
        origin_jd=2451545.0,
        timezone=0,
        advance_years=lambda jd, years, **kwargs: jd + years * 365,
        utils_mod=utils,
        swe_mod=None,
    )
    assert len(rows) == 81
    assert rows[0]["maha_pada"] == "Reva4"
    assert rows[9]["maha_pada"] == "Aswi1"
    assert rows[9]["antara_pada"] == "Aswi1"
    assert sum(r["duration_years"] for r in rows[:9]) == pytest.approx(10)
    assert sum(r["duration_years"] for r in rows[9:18]) == pytest.approx(7)
    assert rows[0]["start"] < "2000-01-01" < rows[9]["start"]


def test_dasa_restores_birth_delta_t_after_historical_lookup_error():
    class SolarClock:
        FLG_SWIEPH, FLG_SPEED, SUN, DELTAT_AUTOMATIC = 2, 256, 0, -1e-10
        overrides = []

        def calc(self, jd, planet, flags):
            return ((0.0, 0.0, 0.0, 1.0), flags)

        def calc_ut(self, jd, planet, flags):
            raise ValueError("missing ephemeris")

        def set_delta_t_userdef(self, value):
            self.overrides.append(value)

    clock = SolarClock()
    birth_jd = 2459618.0
    with pytest.raises(ValueError, match="missing ephemeris"):
        # 兼容年表已覆盖 1800 至 2019，回溯到 1792 测试表外异常恢复。
        dasa_ext.advance_tropical_solar_years(
            birth_jd, -230, timezone=0, swe_mod=clock, jhora8=True,
        )
    assert clock.overrides == [
        clock.DELTAT_AUTOMATIC,
        dasa_ext.jhora8_delta_t_override(birth_jd) / 86400,
    ]
