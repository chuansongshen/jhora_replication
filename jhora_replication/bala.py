# -*- coding: utf-8 -*-
"""Bhava Bala（宫位强度）计算。

JHora 表：12 宫 × Bhava Bala / In rupas / Lord's bala / DigBala / DrigBala。

实现策略（对齐实测）：
- **DigBala**：当前配置的 30° 等宫中点 + JHora 方向分类
- **Lord's bala**：宫主 Shadbala 总分（virupas，同源 ``shadbala[p]["rupas"]``）
- **DrigBala**：修正版方面强度——对所有行星按 Bhava Madhya 夹角计分，
  吉凶差分后不再错误地用宫位索引判定凶星（修复 PyJHora 原实现 bug）
- **Bhava Bala** = Lord's bala + DigBala + DrigBala
- **In rupas** = Bhava Bala / 60
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Mapping, Sequence

logger = logging.getLogger(__name__)

_SIGN_LORDS: Sequence[int] = (2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 6, 4)
_HOUSE_LABELS: Sequence[str] = (
    "1st",
    "2nd",
    "3rd",
    "4th",
    "5th",
    "6th",
    "7th",
    "8th",
    "9th",
    "10th",
    "11th",
    "12th",
)
_DIG_BALA_POWERLESS_OFFSETS: Sequence[float] = (
    90.0,
    270.0,
    90.0,
    180.0,
    180.0,
    270.0,
    0.0,
)
# JHora 8 的 D1 Moola Trikona 使用精确黄经区间，不是整个星座。
_MOOLA_TRIKONA_LONGITUDE_RANGES: Sequence[tuple[float, float]] = (
    (120.0, 140.0),  # Sun: Leo 0°–20°
    (34.0, 50.0),  # Moon: Taurus 4°–20°
    (0.0, 12.0),  # Mars: Aries 0°–12°
    (166.0, 170.0),  # Mercury: Virgo 16°–20°
    (240.0, 250.0),  # Jupiter: Sagittarius 0°–10°
    (180.0, 195.0),  # Venus: Libra 0°–15°
    (300.0, 320.0),  # Saturn: Aquarius 0°–20°
)


def _jhora_natonnata_bala(
    ascendant_longitude: float,
    sun_longitude: float,
) -> List[float]:
    """按 JHora 的 Lagna–太阳黄经夹角计算 Natonnata Bala。"""
    angle = (float(ascendant_longitude) - float(sun_longitude) + 90.0) % 360.0
    day_strength = min(angle, 360.0 - angle) / 3.0
    night_strength = 60.0 - day_strength
    return [
        day_strength,
        night_strength,
        night_strength,
        60.0,
        day_strength,
        day_strength,
        night_strength,
    ]


def _jhora_planet_dig_bala(
    ascendant_longitude: float,
    planet_longitudes: Sequence[float],
) -> List[float]:
    """按 JHora 的圆周最短角距计算七曜 DigBala。"""
    if len(planet_longitudes) < 7:
        raise ValueError("DigBala 需要 Sun 到 Saturn 的七个经度")
    values: List[float] = []
    for longitude, offset in zip(
        planet_longitudes[:7],
        _DIG_BALA_POWERLESS_OFFSETS,
    ):
        powerless = (float(ascendant_longitude) + offset) % 360.0
        separation = abs((float(longitude) - powerless) % 360.0)
        values.append(min(separation, 360.0 - separation) / 3.0)
    return values


def _jhora_bhava_dig_bala(
    ascendant_longitude: float,
    *,
    strength_mod: Any,
) -> List[float]:
    """按当前 30° 等宫制计算十二宫 DigBala。"""
    const_mod = strength_mod.const
    ranges_by_anchor = (
        (0, const_mod.nara_rasi_longitudes),
        (3, const_mod.jalachara_rasi_longitudes),
        (9, const_mod.chatushpada_rasis),
        (6, const_mod.keeta_rasis),
    )
    values: List[float] = []
    for house in range(12):
        midpoint = (float(ascendant_longitude) + house * 30.0) % 360.0
        anchors = [
            anchor
            for anchor, ranges in ranges_by_anchor
            if any(float(start) <= midpoint < float(end) for start, end in ranges)
        ]
        if len(anchors) != 1:
            raise ValueError(
                f"宫位中点 {midpoint:.9f}° 的 DigBala 方向分类不唯一: {anchors}"
            )
        offset = ((house - anchors[0] + 6) % 12) - 6
        values.append(abs(60.0 - abs(offset) * 10.0))
    return values


def _jhora_paksha_bala(
    sun_longitude: float,
    moon_longitude: float,
    *,
    benefics: Sequence[int],
    malefics: Sequence[int],
) -> List[float]:
    """按 JHora 的圆周最短角距计算七曜 Paksha Bala。

    PyJHora 4.8.7 直接使用太阳与月亮经度的普通绝对差；两者分处
    360°/0° 两侧时会得到大于 180° 的错误相位，继而产生负强度。
    """
    separation = abs((float(moon_longitude) - float(sun_longitude)) % 360.0)
    separation = min(separation, 360.0 - separation)
    base = round(separation / 3.0, 2)
    values = [base] * 7
    for planet in benefics:
        if 0 <= int(planet) < len(values):
            values[int(planet)] = base
    for planet in malefics:
        if 0 <= int(planet) < len(values):
            values[int(planet)] = round(60.0 - base, 2)
    values[1] = round(values[1] * 2.0, 2)
    return values


def _jhora_benefics_and_malefics(
    sun_longitude: float,
    moon_longitude: float,
    *,
    strength_mod: Any,
    planet_longitudes: Sequence[float] | None = None,
) -> tuple[List[int], List[int]]:
    """返回 JHora Shadbala 使用的七曜吉凶分类。"""
    const_mod = strength_mod.const
    phase = (float(moon_longitude) - float(sun_longitude)) % 360.0
    signs = [
        -1,
        1 if 90.0 <= phase <= 270.0 else -1,
        -1,
        1,
        1,
        1,
        -1,
        -1,
        -1,
    ]

    if planet_longitudes is not None:
        if len(planet_longitudes) < 7:
            raise ValueError("吉凶分类需要 Sun 到 Saturn 的七个经度")
        mercury_longitude = float(planet_longitudes[const_mod.MERCURY_ID])
        score = 0.0
        influenced = False
        special_centers = {
            const_mod.MARS_ID: (90.0, 210.0),
            const_mod.JUPITER_ID: (120.0, 240.0),
            const_mod.SATURN_ID: (60.0, 270.0),
        }
        for planet in range(min(len(planet_longitudes), len(signs))):
            if planet == const_mod.MERCURY_ID:
                continue
            angle = (
                mercury_longitude - float(planet_longitudes[planet])
            ) % 360.0
            if min(angle, 360.0 - angle) <= 15.0 or abs(angle - 180.0) <= 15.0:
                score += signs[planet]
                influenced = True
            for center in special_centers.get(planet, ()):
                if abs(angle - center) <= 15.0:
                    score += 0.75 * signs[planet]
                    influenced = True
        signs[const_mod.MERCURY_ID] = 1 if score > 0.0 or not influenced else -1

    benefics = [planet for planet, sign in enumerate(signs[:7]) if sign > 0]
    malefics = [planet for planet, sign in enumerate(signs[:7]) if sign < 0]
    return benefics, malefics


def _jhora_hora_bala(
    jd: float,
    place: Any,
    *,
    strength_mod: Any,
) -> List[float]:
    """按星期主星和日出后完整小时计算 JHora Hora Bala。"""
    # Sunday 到 Saturday 在 Chaldean Hora 序列中的首个索引。
    weekday_start_indexes = (3, 6, 2, 5, 1, 4, 0)
    weekday = int(strength_mod.drik._vaara(jd)) % 7
    birth_hour = float(strength_mod.utils.jd_to_gregorian(jd)[3])
    sunrise_hour = float(strength_mod.drik.sunrise(jd, place)[0])
    if birth_hour < sunrise_hour:
        weekday = (weekday - 1) % 7
        birth_hour += 24.0
    elapsed_hours = int(birth_hour - sunrise_hour)
    hora_index = (weekday_start_indexes[weekday] + elapsed_hours) % 7
    lord = int(strength_mod.const.hora_bala_hora_order[hora_index])
    values = [0.0] * 7
    values[lord] = 60.0
    return values


def _jhora_sthana_bala(
    jd: float,
    place: Any,
    *,
    strength_mod: Any,
    varga_methods: Mapping[int, int],
) -> List[float]:
    """使用 JHora 当前配置的 Sapta Varga 计算 Sthana Bala。"""
    factors = tuple(int(value) for value in strength_mod.const.sapthavargaja_factors)
    required = set(factors) - {1}
    missing = sorted(required - set(varga_methods))
    if missing:
        raise ValueError(f"Sthana Bala 缺少分盘方法: {missing}")

    charts_mod = strength_mod.charts
    rasi_positions = charts_mod.rasi_chart(jd, place)[
        : strength_mod.const._pp_count_upto_ketu
    ]
    house_to_planets = strength_mod.utils.get_house_planet_list_from_planet_positions(
        rasi_positions
    )
    compound_relations = strength_mod.house._get_compound_relationships_of_planets(
        house_to_planets
    )
    positions_by_factor = {1: rasi_positions}
    for factor in factors:
        if factor == 1:
            continue
        positions_by_factor[factor] = charts_mod.divisional_chart(
            jd,
            place,
            divisional_chart_factor=factor,
            chart_method=int(varga_methods[factor]),
        )[: strength_mod.const._pp_count_upto_ketu]

    sapta_components = [
        strength_mod._sapthavargaja_bala_2(
            positions_by_factor[factor],
            factor,
            compound_relations,
        )
        for factor in factors
    ]
    d1_component = sapta_components[factors.index(1)]
    for planet, (start, end) in enumerate(_MOOLA_TRIKONA_LONGITUDE_RANGES):
        sign, degrees = rasi_positions[planet + 1][1]
        longitude = float(sign) * 30.0 + float(degrees)
        if (
            int(sign) == int(strength_mod.const.moola_trikona_of_planets[planet])
            and not start <= longitude <= end
        ):
            # PyJHora 把整个 Moola Trikona 星座记为 45；区间外应回到本宫 30。
            d1_component[planet] = 30.0
    sapta_total = list(map(sum, zip(*sapta_components)))
    dreshkon_offsets = (0, 8, 0, 4, 0, 8, 4)
    dreshkon = [
        15.0
        if int(positions_by_factor[3][planet + 1][1][0])
        == (
            int(rasi_positions[planet + 1][1][0])
            + dreshkon_offsets[planet]
        )
        % 12
        else 0.0
        for planet in range(7)
    ]
    components = (
        strength_mod._uchcha_bala(rasi_positions),
        sapta_total,
        strength_mod._ojayugama_bala(rasi_positions, positions_by_factor[9]),
        strength_mod._kendra_bala(rasi_positions),
        dreshkon,
    )
    return [round(value, 2) for value in map(sum, zip(*components))]


def _jhora_ayana_bala(planet_longitudes: Sequence[float]) -> List[float]:
    """按 JHora 8 的 15° 分段赤纬表计算 Ayana Bala。"""
    if len(planet_longitudes) < 7:
        raise ValueError("Ayana Bala 需要 Sun 到 Saturn 的七个经度")

    # 每 15° 的赤纬累计值与下一段增量，单位为角分。
    bases = (0.0, 362.0, 703.0, 1002.0, 1238.0, 1388.0)
    increments = (362.0, 341.0, 299.0, 236.0, 150.0, 52.0)
    directions = (1.0, -1.0, 1.0, 1.0, 1.0, 1.0, -1.0)
    values: List[float] = []
    for planet, longitude in enumerate(planet_longitudes[:7]):
        tropical = (float(longitude) + 23.0) % 360.0
        hemisphere = 1.0 if tropical < 180.0 else -1.0
        half_circle = min(tropical, 360.0 - tropical)
        quadrant = min(half_circle, 180.0 - half_circle)
        segment = min(int(quadrant // 15.0), 5)
        declination = (
            bases[segment]
            + (quadrant - segment * 15.0) * increments[segment] / 15.0
        ) / 60.0
        declination *= hemisphere * directions[planet]
        if planet == 3:  # Mercury 的 Ayana 强度始终取正赤纬贡献。
            declination = abs(declination)
        strength = (24.0 + declination) * 1.25
        values.append(strength * 2.0 if planet == 0 else strength)
    return values


def _jhora_cheshta_bala(
    jd: float,
    place: Any,
    *,
    strength_mod: Any,
) -> List[float]:
    """修正 Moon 及五星 Cheshta Bala 的圆周角距。

    JHora 的 Ishta/Kashta Phala 可反解 Cheshta Bala。三份严格样本表明：
    Moon 等于日月最短角距的三分之一；五星沿用 PyJHora 的均值经度
    公式，但最后的 Cheshta Kendra 也必须取圆周最短角距。
    """
    planet_positions = strength_mod.drik.dhasavarga(
        jd,
        place,
        divisional_chart_factor=1,
    )
    sun_true = (
        float(planet_positions[0][1][0]) * 30.0
        + float(planet_positions[0][1][1])
    )
    moon_true = (
        float(planet_positions[1][1][0]) * 30.0
        + float(planet_positions[1][1][1])
    )
    moon_separation = abs((moon_true - sun_true) % 360.0)
    moon_separation = min(moon_separation, 360.0 - moon_separation)

    values = [0.0] * 7
    values[1] = round(moon_separation / 3.0, 2)
    sun_mean = strength_mod.get_planet_mean_longitude(
        jd,
        place,
        strength_mod.const._SUN,
    )
    for planet in (
        strength_mod.const._MARS,
        strength_mod.const._MERCURY,
        strength_mod.const._JUPITER,
        strength_mod.const._VENUS,
        strength_mod.const._SATURN,
    ):
        planet_id = strength_mod.drik.planet_list[planet]
        mean_longitude = strength_mod.get_planet_mean_longitude(
            jd,
            place,
            planet_id,
        )
        seegrocha = sun_mean
        if planet in (strength_mod.const._MERCURY, strength_mod.const._VENUS):
            seegrocha = mean_longitude
            mean_longitude = sun_mean
        true_longitude = (
            float(planet_positions[planet_id][1][0]) * 30.0
            + float(planet_positions[planet_id][1][1])
        )
        average_longitude = 0.5 * (true_longitude + mean_longitude)
        separation = abs((seegrocha - average_longitude) % 360.0)
        separation = min(separation, 360.0 - separation)
        values[planet_id] = round(separation / 3.0, 2)
    return values


def _jhora_planet_drig_bala(
    jd: float,
    place: Any,
    *,
    strength_mod: Any,
) -> List[float]:
    """按 Parasara 特殊相位规则计算七曜 DrigBala。"""
    try:
        planet_positions = strength_mod.charts.rasi_chart(
            jd,
            place,
        )[: strength_mod.const._pp_count_upto_ketu]
    except AttributeError as exc:
        raise RuntimeError(
            "当前 PyJHora 缺少 Parasara 行星相位计算函数"
        ) from exc

    longitudes = [
        float(position[1][0]) * 30.0 + float(position[1][1])
        for position in planet_positions[1:]
    ]
    benefics, malefics = _jhora_benefics_and_malefics(
        longitudes[strength_mod.const.SUN_ID],
        longitudes[strength_mod.const.MOON_ID],
        strength_mod=strength_mod,
        planet_longitudes=longitudes,
    )
    return [
        round(
            (
                sum(
                    _jhora_parasara_aspect_virupas(
                        longitudes[aspected] - longitudes[aspecting],
                        aspecting,
                    )
                    for aspecting in benefics
                )
                - sum(
                    _jhora_parasara_aspect_virupas(
                        longitudes[aspected] - longitudes[aspecting],
                        aspecting,
                    )
                    for aspecting in malefics
                )
            )
            / 4.0,
            2,
        )
        for aspected in strength_mod.const.SUN_TO_SATURN
    ]


def _jhora_parasara_aspect_virupas(angle: float, planet: int) -> float:
    """返回 JHora 8.0 的有向 Parasara 相位强度（virupa）。

    JHora 先计算通用分段曲线，再替换火星、木星和土星的相关区间。
    这些替换包含 PyJHora 4.8.7 原函数遗漏的侧翼区间。
    """
    angle %= 360.0
    if angle < 30.0:
        value = 0.0
    elif angle < 60.0:
        value = 0.5 * (angle - 30.0)
    elif angle < 90.0:
        value = angle - 45.0
    elif angle < 120.0:
        value = 0.5 * (120.0 - angle) + 30.0
    elif angle < 150.0:
        value = 150.0 - angle
    elif angle < 180.0:
        value = 2.0 * (angle - 150.0)
    elif angle < 300.0:
        value = 0.5 * (300.0 - angle)
    else:
        value = 0.0

    if planet == 2:  # Mars
        if 60.0 <= angle < 90.0:
            value = 15.0 + 1.5 * (angle - 60.0)
        elif 90.0 <= angle < 120.0:
            value = 60.0 - (angle - 90.0)
        elif 180.0 <= angle < 210.0:
            value = 60.0
        elif 210.0 <= angle < 240.0:
            value = 60.0 - (angle - 210.0)
    elif planet == 4:  # Jupiter
        if 90.0 <= angle < 120.0:
            value = 45.0 + 0.5 * (angle - 90.0)
        elif 120.0 <= angle < 150.0:
            value = 2.0 * (150.0 - angle)
        elif 210.0 <= angle < 240.0:
            value = 45.0 + 0.5 * (angle - 210.0)
        elif 240.0 <= angle < 270.0:
            value = 60.0 - 1.5 * (angle - 240.0)
    elif planet == 6:  # Saturn
        if 30.0 <= angle < 60.0:
            value = 2.0 * (angle - 30.0)
        elif 60.0 <= angle < 90.0:
            value = 60.0 - 0.5 * (angle - 60.0)
        elif 240.0 <= angle < 270.0:
            value = 30.0 + (angle - 240.0)
        elif 270.0 <= angle < 300.0:
            value = 2.0 * (300.0 - angle)

    return max(0.0, min(60.0, value))


def apply_jhora_shadbala_corrections(
    shadbala_raw: Sequence[Sequence[float]],
    jd: float,
    place: Any,
    *,
    strength_mod: Any,
    varga_methods: Mapping[int, int],
    use_parasara_aspects: bool = True,
) -> List[List[float]]:
    """按 JHora 配置修正 Shadbala 分项并同步汇总列。"""
    corrected = [list(component) for component in shadbala_raw]
    if len(corrected) < 9 or any(len(component) < 7 for component in corrected[:9]):
        raise ValueError("PyJHora Shadbala 返回结构不完整")

    try:
        planet_positions = strength_mod.drik.dhasavarga(
            jd,
            place,
            divisional_chart_factor=1,
        )
        ascendant_position = strength_mod.charts.rasi_chart(jd, place)[0][1]
        ascendant_longitude = (
            float(ascendant_position[0]) * 30.0
            + float(ascendant_position[1])
        )
        sun_longitude = (
            float(planet_positions[0][1][0]) * 30.0
            + float(planet_positions[0][1][1])
        )
        moon_longitude = (
            float(planet_positions[1][1][0]) * 30.0
            + float(planet_positions[1][1][1])
        )
        all_planet_longitudes = [
            float(position[1][0]) * 30.0 + float(position[1][1])
            for position in planet_positions[:9]
        ]
        planet_longitudes = all_planet_longitudes[:7]
        benefics, malefics = _jhora_benefics_and_malefics(
            sun_longitude,
            moon_longitude,
            strength_mod=strength_mod,
            planet_longitudes=all_planet_longitudes,
        )
        new_sthana = _jhora_sthana_bala(
            jd,
            place,
            strength_mod=strength_mod,
            varga_methods=varga_methods,
        )
        old_natonnata = list(strength_mod._nathonnath_bala(jd, place))
        new_natonnata = _jhora_natonnata_bala(
            ascendant_longitude,
            sun_longitude,
        )
        new_dig = _jhora_planet_dig_bala(
            ascendant_longitude,
            planet_longitudes,
        )
        old_paksha = list(strength_mod._paksha_bala(jd, place))
        new_paksha = _jhora_paksha_bala(
            sun_longitude,
            moon_longitude,
            benefics=benefics,
            malefics=malefics,
        )
        old_yuddha = list(strength_mod._yuddha_bala(jd, place))
        old_hora = list(strength_mod._hora_bala(jd, place))
        new_hora = _jhora_hora_bala(
            jd,
            place,
            strength_mod=strength_mod,
        )
        old_ayana = list(strength_mod._ayana_bala(jd, place))
        new_ayana = _jhora_ayana_bala(planet_longitudes)
        new_cheshta = _jhora_cheshta_bala(
            jd,
            place,
            strength_mod=strength_mod,
        )
        new_drig = (
            _jhora_planet_drig_bala(
                jd,
                place,
                strength_mod=strength_mod,
            )
            if use_parasara_aspects
            else list(corrected[5])
        )
    except Exception as exc:
        logger.exception("JHora Shadbala 分项修正失败")
        raise RuntimeError("JHora Shadbala 分项修正失败") from exc

    factors = strength_mod.const.shad_bala_factors
    for planet in range(7):
        sthana_delta = float(new_sthana[planet]) - float(corrected[0][planet])
        natonnata_delta = (
            float(new_natonnata[planet]) - float(old_natonnata[planet])
        )
        dig_delta = float(new_dig[planet]) - float(corrected[2][planet])
        paksha_delta = float(new_paksha[planet]) - float(old_paksha[planet])
        yuddha_delta = -float(old_yuddha[planet])
        hora_delta = float(new_hora[planet]) - float(old_hora[planet])
        ayana_delta = float(new_ayana[planet]) - float(old_ayana[planet])
        cheshta_delta = 0.0
        drig_delta = float(new_drig[planet]) - float(corrected[5][planet])
        corrected[0][planet] = float(new_sthana[planet])
        corrected[1][planet] = round(
            float(corrected[1][planet])
            + natonnata_delta
            + paksha_delta
            + yuddha_delta
            + hora_delta
            + ayana_delta,
            2,
        )
        corrected[2][planet] = round(float(new_dig[planet]), 2)
        # JHora 的 Sun/Moon Cheshta 仅用于 Ishta/Kashta，不计入 Shadbala 总分。
        if planet >= 2:
            cheshta_delta = float(new_cheshta[planet]) - float(corrected[3][planet])
            corrected[3][planet] = float(new_cheshta[planet])
        corrected[5][planet] = float(new_drig[planet])
        corrected[6][planet] = round(
            float(corrected[6][planet])
            + sthana_delta
            + natonnata_delta
            + dig_delta
            + paksha_delta
            + yuddha_delta
            + hora_delta
            + ayana_delta
            + cheshta_delta
            + drig_delta,
            2,
        )
        corrected[7][planet] = round(corrected[6][planet] / 60.0, 2)
        corrected[8][planet] = round(
            corrected[7][planet] / float(factors[planet]),
            2,
        )

    logger.debug(
        "JHora Shadbala 修正: sthana_new=%s natonnata_old=%s natonnata_new=%s "
        "dig_new=%s paksha_old=%s paksha_new=%s yuddha_old=%s "
        "hora_old=%s hora_new=%s ayana_old=%s ayana_new=%s "
        "cheshta_new=%s drig_new=%s",
        new_sthana,
        old_natonnata,
        new_natonnata,
        new_dig,
        old_paksha,
        new_paksha,
        old_yuddha,
        old_hora,
        new_hora,
        old_ayana,
        new_ayana,
        new_cheshta,
        new_drig,
    )
    return corrected


def compute_bhava_bala(
    jd: float,
    place: Any,
    shadbala: Mapping[int, Mapping[str, float]],
    ascendant_longitude: float,
    *,
    strength_mod: Any | None = None,
    use_parasara_aspects: bool = True,
) -> Dict[str, Any]:
    """计算 12 宫 Bhava Bala 表。"""
    if strength_mod is None:
        from jhora.horoscope.chart import strength as strength_mod  # type: ignore

    try:
        dig_list = _jhora_bhava_dig_bala(
            ascendant_longitude,
            strength_mod=strength_mod,
        )
    except Exception:
        logger.exception("等宫制 DigBala 计算失败，回退 PyJHora")
        try:
            dig_list = list(strength_mod._bhava_dig_bala(jd, place))
        except Exception:
            logger.exception("PyJHora DigBala 回退也失败")
            dig_list = [0.0] * 12

    try:
        drig_list = _compute_drigbala(
            jd,
            place,
            ascendant_longitude,
            strength_mod=strength_mod,
            use_parasara_aspects=use_parasara_aspects,
        )
    except Exception:
        logger.exception("DrigBala 计算失败，回退 PyJHora")
        try:
            drig_list = list(strength_mod.bhava_drishti_bala(jd, place))
        except Exception:
            drig_list = [0.0] * 12

    dig_list = _pad12(dig_list)
    drig_list = _pad12(drig_list)

    houses: List[Dict[str, Any]] = []
    lagna_sign = int(float(ascendant_longitude) // 30.0) % 12
    for house_idx in range(12):
        sign = (int(lagna_sign) + house_idx) % 12
        lord = _SIGN_LORDS[sign]
        lord_entry = shadbala.get(lord, {})
        lords_bala = float(lord_entry.get("rupas", 0.0))
        dig = float(dig_list[house_idx])
        drig = float(drig_list[house_idx])
        total = lords_bala + dig + drig
        houses.append(
            {
                "house": house_idx + 1,
                "label": _HOUSE_LABELS[house_idx],
                "sign": sign,
                "lord": lord,
                "bhava_bala": total,
                "in_rupas": total / 60.0,
                "lords_bala": lords_bala,
                "lords_bala_rupas": lords_bala / 60.0,
                "digbala": dig,
                "digbala_rupas": dig / 60.0,
                "drigbala": drig,
                "drigbala_rupas": drig / 60.0,
            }
        )

    result = {
        "houses": houses,
        "bhava_bala": [h["bhava_bala"] for h in houses],
        "in_rupas": [h["in_rupas"] for h in houses],
        "lords_bala": [h["lords_bala"] for h in houses],
        "digbala": [h["digbala"] for h in houses],
        "drigbala": [h["drigbala"] for h in houses],
    }
    logger.debug(
        "Bhava Bala house1=%.2f dig1=%.2f drig1=%.2f",
        result["bhava_bala"][0],
        result["digbala"][0],
        result["drigbala"][0],
    )
    return result


def _compute_drigbala(
    jd: float,
    place: Any,
    ascendant_longitude: float,
    *,
    strength_mod: Any,
    use_parasara_aspects: bool = True,
) -> List[float]:
    """修正版 DrigBala。

    相对 PyJHora ``_bhava_drik_bala`` 的改动：
    1. 使用当前配置的 30° 等宫中点
    2. 对**所有**行星计方面强度（不依赖有缺陷的 aspect 过滤表）
    3. Mercury 固定为吉星；Moon 仅在上弦至下弦（90°–270°）为吉星
    4. 按 ``AspectEvalAsPerParasara`` 选择特殊相位覆盖规则
    5. 吉凶差分后 **不再 /4**（更接近 JHora 表中 virupa 量级）
    """
    from jhora import const  # type: ignore
    from jhora.horoscope.chart import charts  # type: ignore

    pp = charts.rasi_chart(jd, place)[: const._pp_count_upto_ketu]
    pp_planets = pp[1:-2]
    planet_longitudes = [
        float(position[1][0]) * 30.0 + float(position[1][1])
        for position in pp_planets
    ]
    moon_phase = (
        planet_longitudes[const.MOON_ID] - planet_longitudes[const.SUN_ID]
    ) % 360.0
    moon_is_benefic = 90.0 <= moon_phase <= 270.0
    subha = {const.MERCURY_ID, const.JUPITER_ID, const.VENUS_ID}
    asubha = {const.SUN_ID, const.MARS_ID, const.SATURN_ID}
    (subha if moon_is_benefic else asubha).add(const.MOON_ID)

    dkp = [0.0] * 12
    dkm = [0.0] * 12
    for h in range(12):
        h_mid = (float(ascendant_longitude) + h * 30.0) % 360.0
        for p in const.SUN_TO_SATURN:
            p_long = planet_longitudes[p]
            ang = (360.0 + h_mid - p_long) % 360.0
            val = _jhora_bhava_aspect_strength(
                ang,
                p,
                strength_mod=strength_mod,
                use_parasara=use_parasara_aspects,
            )
            if p in subha:
                dkp[h] += val
            elif p in asubha:
                dkm[h] += val
    return [round(dkp[i] - dkm[i], 2) for i in range(12)]


def _jhora_bhava_aspect_strength(
    angle: float,
    planet: int,
    *,
    strength_mod: Any,
    use_parasara: bool,
) -> float:
    """按 JHora 配置选择 Bhava DrigBala 的特殊相位规则。"""
    if not use_parasara:
        return float(strength_mod.__bhava_drik_bala_calc_1(angle, planet))

    value = _jhora_parasara_aspect_virupas(angle, planet)

    if planet not in (
        strength_mod.const.MERCURY_ID,
        strength_mod.const.JUPITER_ID,
    ):
        value *= 0.25
    return round(value, 2)


def _pad12(values: Sequence[Any]) -> List[float]:
    out = [float(v) for v in values[:12]]
    while len(out) < 12:
        out.append(0.0)
    return out
