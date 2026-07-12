# -*- coding: utf-8 -*-
"""扩展 Dasha 中不依赖本地案例文件的规则回归。"""

from __future__ import annotations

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

    stronger = dasa_ext._jhora_stronger_sign_for_drig_shoola(
        const.AQUARIUS,
        positions,
        const_mod=const,
        house_mod=house,
        utils_mod=utils,
    )

    assert stronger == const.LEO
