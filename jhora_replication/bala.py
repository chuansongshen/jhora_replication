# -*- coding: utf-8 -*-
"""Bhava Bala（宫位强度）计算。

JHora 表：12 宫 × Bhava Bala / In rupas / Lord's bala / DigBala / DrigBala。

实现策略（对齐实测）：
- **DigBala**：``strength._bhava_dig_bala``（与 JHora 整数分一致）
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
        mean_longitude = strength_mod.get_planet_mean_longitude_using_epoch_table(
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
        benefics, malefics = strength_mod.charts.benefics_and_malefics(
            jd,
            place,
            exclude_rahu_ketu=True,
        )
    except AttributeError as exc:
        raise RuntimeError(
            "当前 PyJHora 缺少 Parasara 行星相位计算函数"
        ) from exc

    longitudes = [
        float(position[1][0]) * 30.0 + float(position[1][1])
        for position in planet_positions[1:-2]
    ]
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
    use_parasara_aspects: bool = True,
) -> List[List[float]]:
    """修正 Paksha/Cheshta 圆周角距，并同步 Shadbala 汇总列。"""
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
        planet_longitudes = [
            float(position[1][0]) * 30.0 + float(position[1][1])
            for position in planet_positions[:7]
        ]
        benefics, malefics = strength_mod.charts.benefics_and_malefics(
            jd,
            place,
            exclude_rahu_ketu=True,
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
        logger.exception("JHora Shadbala 圆周角距修正失败")
        raise RuntimeError("JHora Shadbala 圆周角距修正失败") from exc

    factors = strength_mod.const.shad_bala_factors
    for planet in range(7):
        natonnata_delta = (
            float(new_natonnata[planet]) - float(old_natonnata[planet])
        )
        dig_delta = float(new_dig[planet]) - float(corrected[2][planet])
        paksha_delta = float(new_paksha[planet]) - float(old_paksha[planet])
        cheshta_delta = 0.0
        drig_delta = float(new_drig[planet]) - float(corrected[5][planet])
        corrected[1][planet] = round(
            float(corrected[1][planet]) + natonnata_delta + paksha_delta,
            2,
        )
        corrected[2][planet] = round(float(new_dig[planet]), 2)
        if planet != 0:
            cheshta_delta = float(new_cheshta[planet]) - float(corrected[3][planet])
            corrected[3][planet] = float(new_cheshta[planet])
        corrected[5][planet] = float(new_drig[planet])
        corrected[6][planet] = round(
            float(corrected[6][planet])
            + natonnata_delta
            + dig_delta
            + paksha_delta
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
        "JHora Shadbala 修正: natonnata_old=%s natonnata_new=%s "
        "dig_new=%s paksha_old=%s paksha_new=%s "
        "cheshta_new=%s drig_new=%s",
        old_natonnata,
        new_natonnata,
        new_dig,
        old_paksha,
        new_paksha,
        new_cheshta,
        new_drig,
    )
    return corrected


def compute_bhava_bala(
    jd: float,
    place: Any,
    shadbala: Mapping[int, Mapping[str, float]],
    lagna_sign: int,
    *,
    strength_mod: Any | None = None,
    use_parasara_aspects: bool = True,
) -> Dict[str, Any]:
    """计算 12 宫 Bhava Bala 表。"""
    if strength_mod is None:
        from jhora.horoscope.chart import strength as strength_mod  # type: ignore

    try:
        dig_list = list(strength_mod._bhava_dig_bala(jd, place))
    except Exception:
        logger.exception("DigBala 计算失败")
        dig_list = [0.0] * 12

    try:
        drig_list = _compute_drigbala(
            jd,
            place,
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
    *,
    strength_mod: Any,
    use_parasara_aspects: bool = True,
) -> List[float]:
    """修正版 DrigBala。

    相对 PyJHora ``_bhava_drik_bala`` 的改动：
    1. 使用 ``bhava_method=2`` 的 Bhava Madhya（与 DigBala 一致）
    2. 对**所有**行星计方面强度（不依赖有缺陷的 aspect 过滤表）
    3. 以**行星**而非宫位索引划分吉/凶
    4. 按 ``AspectEvalAsPerParasara`` 选择特殊相位覆盖规则
    5. 吉凶差分后 **不再 /4**（更接近 JHora 表中 virupa 量级）
    """
    from jhora import const  # type: ignore
    from jhora import utils  # type: ignore
    from jhora.horoscope.chart import charts  # type: ignore
    from jhora.panchanga import drik  # type: ignore

    pp = charts.rasi_chart(jd, place)[: const._pp_count_upto_ketu]
    pp_planets = pp[1:-2]
    subha = {
        const.MOON_ID,
        const.MERCURY_ID,
        const.JUPITER_ID,
        const.VENUS_ID,
    }
    asubha = {const.SUN_ID, const.MARS_ID, const.SATURN_ID}
    try:
        bm = drik.bhaava_madhya(jd, place, bhava_method=2)
    except TypeError:
        bm = drik.bhaava_madhya(jd, place)

    dkp = [0.0] * 12
    dkm = [0.0] * 12
    for h in range(12):
        h_mid = float(bm[h])
        for p in const.SUN_TO_SATURN:
            p_long = pp_planets[p][1][0] * 30 + pp_planets[p][1][1]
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
