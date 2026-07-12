# -*- coding: utf-8 -*-
"""扩展 Dasa 系统：Kendradi / Drigdasa / Shoola / Niryana Shoola / Yogini / Tribhagi。

统一输出结构（每行）::

    {"maha": str, "antara": str, "start": "YYYY-MM-DD", "duration_years": float}

JHora 对齐修正包括共主强弱、较强对宫、子期权重与恒星太阳年边界。
"""

from __future__ import annotations

import logging
import math
from typing import Any, Callable, Dict, List, Mapping, Sequence, Tuple

logger = logging.getLogger(__name__)

SIGN_ABBR: Sequence[str] = (
    "Ar",
    "Ta",
    "Ge",
    "Cn",
    "Le",
    "Vi",
    "Li",
    "Sc",
    "Sg",
    "Cp",
    "Aq",
    "Pi",
)
SIGN_INDEX = {name: idx for idx, name in enumerate(SIGN_ABBR)}
PLANET_ABBR: Sequence[str] = (
    "Sun",
    "Moon",
    "Mars",
    "Merc",
    "Jup",
    "Ven",
    "Sat",
    "Rah",
    "Ket",
)
YOGINI_ABBR: Sequence[str] = (
    "Sun",
    "Moon",
    "Mars",
    "Merc",
    "Jup",
    "Ven",
    "Sat",
    "Rah",
)


def _format_start(start: Sequence[Any]) -> str:
    year, month, day = int(start[0]), int(start[1]), int(start[2])
    return f"{year:04d}-{month:02d}-{day:02d}"


def _lord_name(lord: int, *, kind: str) -> str:
    if kind == "sign":
        if 0 <= lord < 12:
            return SIGN_ABBR[lord]
        return str(lord)
    if kind == "yogini":
        if 0 <= lord < len(YOGINI_ABBR):
            return YOGINI_ABBR[lord]
        return str(lord)
    if 0 <= lord < len(PLANET_ABBR):
        return PLANET_ABBR[lord]
    return str(lord)


def _format_rows(
    rows: Sequence[Tuple[Any, ...]],
    *,
    kind: str,
    max_rows: int | None = None,
    origin_jd: float | None = None,
    timezone: float | None = None,
    utils_mod: Any | None = None,
    swe_mod: Any | None = None,
    year_days: float | None = None,
    sequential_clock: bool = False,
) -> List[Dict[str, Any]]:
    formatted: List[Dict[str, Any]] = []
    sequential_offset_years: float | None = None
    for item in rows:
        if len(item) < 3:
            continue
        lords, start, duration = item[0], item[1], item[2]
        if not isinstance(lords, (list, tuple)) or len(lords) < 2:
            continue
        try:
            if all(
                value is not None
                for value in (origin_jd, timezone, utils_mod, swe_mod, year_days)
            ):
                raw_start_jd = utils_mod.julian_day_number(
                    (int(start[0]), int(start[1]), int(start[2])),
                    (float(start[3]) if len(start) > 3 else 0.0, 0, 0),
                )
                raw_offset_years = (
                    raw_start_jd - float(origin_jd)
                ) / float(year_days)
                offset_years = (
                    sequential_offset_years
                    if sequential_clock and sequential_offset_years is not None
                    else raw_offset_years
                )
                display_start = utils_mod.jd_to_gregorian(
                    advance_sidereal_solar_years(
                        float(origin_jd),
                        offset_years,
                        timezone=float(timezone),
                        swe_mod=swe_mod,
                    )
                )
            else:
                display_start = start
            formatted.append(
                {
                    "maha": _lord_name(int(lords[0]), kind=kind),
                    "antara": _lord_name(int(lords[1]), kind=kind),
                    "start": _format_start(display_start),
                    "duration_years": float(duration),
                }
            )
            if sequential_clock:
                sequential_offset_years = offset_years + float(duration)
        except Exception:
            logger.debug("跳过无法格式化的 dasa 行: %r", item, exc_info=True)
            continue
        if max_rows is not None and len(formatted) >= max_rows:
            break
    return formatted


def _maha_sequence(rows: Sequence[Mapping[str, Any]]) -> List[str]:
    seq: List[str] = []
    for row in rows:
        maha = row["maha"]
        if not seq or seq[-1] != maha:
            seq.append(maha)
    return seq


def _group_by_maha(rows: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
    groups: List[List[Dict[str, Any]]] = []
    for row in rows:
        if not groups or groups[-1][0]["maha"] != row["maha"]:
            groups.append([row])
        else:
            groups[-1].append(row)
    return groups


def _relabel_antaras(group: List[Dict[str, Any]], order: Sequence[str]) -> None:
    """保持时间轴不变，仅重标 antara 名称。"""
    n = min(len(group), len(order))
    for i in range(n):
        group[i]["antara"] = order[i]


def _align_drigdasa(
    rows: List[Dict[str, Any]],
    *,
    planet_positions: Sequence[Any],
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
) -> List[Dict[str, Any]]:
    """JHora/PVR Paper Drigdasa 的较强宫起点与三类星座子期顺序。"""
    for group in _group_by_maha(rows):
        parent_name = group[0]["maha"]
        if parent_name not in SIGN_INDEX:
            continue
        parent = SIGN_INDEX[parent_name]
        seed = _jhora_stronger_sign_for_drig_shoola(
            parent,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        direction = 1 if parent in const_mod.odd_signs else -1
        if parent in const_mod.movable_signs:
            order = [(seed + direction * index) % 12 for index in range(12)]
        elif parent in const_mod.fixed_signs:
            step = 5 * direction
            order = [(seed + step * index) % 12 for index in range(12)]
        else:
            step = 3 * direction
            # PyJHora 4.8.7 把双体星座的后两个四宫组顺序写反了。
            bases = [
                seed,
                (seed + 4 * direction) % 12,
                (seed + 8 * direction) % 12,
            ]
            order = [
                (base + step * index) % 12
                for base in bases
                for index in range(4)
            ]
        _relabel_antaras(group, [SIGN_ABBR[index] for index in order])
    return rows


def _rebuild_niryana_shoola(
    rows: List[Dict[str, Any]],
    *,
    origin_jd: float,
    timezone: float,
    planet_positions: Sequence[Any],
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
    swe_mod: Any,
) -> List[Dict[str, Any]]:
    """按 JHora 的起宫、方向和恒星太阳时钟重建 Niryana Shoola。"""
    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    asc = int(p_to_h[const_mod._ascendant_symbol])
    second = (asc + 1) % 12
    dasha_seed = int(
        house_mod.stronger_rasi_from_planet_positions(
            planet_positions,
            second,
            (second + 6) % 12,
        )
    )
    base_dasha_direction = 1 if dasha_seed in const_mod.odd_signs else -1
    dasha_direction = base_dasha_direction
    if int(p_to_h[const_mod.SATURN_ID]) == dasha_seed:
        dasha_direction = 1
    if int(p_to_h[const_mod.KETU_ID]) == dasha_seed:
        dasha_direction *= -1

    groups = _group_by_maha(rows)
    major_progression = [
        (dasha_seed + dasha_direction * index) % 12 for index in range(12)
    ]
    if len(groups) != len(major_progression):
        logger.warning(
            "Niryana Shoola 父周期数量异常: actual=%d expected=%d",
            len(groups),
            len(major_progression),
        )

    offset_years = 0.0
    for group, parent in zip(groups, major_progression):
        for row in group:
            row["maha"] = SIGN_ABBR[parent]
        stronger = _jhora_stronger_opposite_sign(
            parent,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        owner = _jhora_dasha_owner(
            stronger,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        seed = int(p_to_h[owner])
        direction = 1 if seed in const_mod.odd_signs else -1
        if int(p_to_h[const_mod.SATURN_ID]) == stronger:
            direction = 1
        if (
            base_dasha_direction > 0
            and int(p_to_h[const_mod.KETU_ID]) == stronger
        ):
            direction *= -1

        if parent in const_mod.fixed_signs:
            duration = 8.0
        elif parent in const_mod.dual_signs:
            duration = 9.0
        else:
            duration = 7.0
        child_duration = duration / 12.0
        for index, row in enumerate(group):
            start_jd = advance_sidereal_solar_years(
                origin_jd,
                offset_years + index * child_duration,
                timezone=timezone,
                swe_mod=swe_mod,
            )
            row["antara"] = SIGN_ABBR[(seed + direction * index) % 12]
            row["start"] = _format_start(utils_mod.jd_to_gregorian(start_jd))
            row["duration_years"] = child_duration
        offset_years += duration
    return rows


def _scorpio_dasha_owner(
    planet_positions: Sequence[Any],
    *,
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
) -> int:
    """按 JHora 的 Dasha 强弱规则选择天蝎宫主（Mars/Ketu）。"""
    mars = int(const_mod.MARS_ID)
    ketu = int(const_mod.KETU_ID)
    scorpio = int(const_mod.SCORPIO)
    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    house_to_planets = utils_mod.get_house_planet_list_from_planet_positions(
        planet_positions
    )
    mars_house = int(p_to_h[mars])
    ketu_house = int(p_to_h[ketu])

    # Jaimini 共主基础例外：传统宫主自居而节点不自居时取节点，
    # 节点自居而传统宫主不自居时取传统宫主。
    if mars_house == scorpio and ketu_house != scorpio:
        return ketu
    if ketu_house == scorpio and mars_house != scorpio:
        return mars

    def companion_count(planet: int, sign: int) -> int:
        return sum(
            int(p_to_h[p]) == sign
            for p in const_mod.SUN_TO_KETU
            if int(p) != planet
        )

    mars_companions = companion_count(mars, mars_house)
    ketu_companions = companion_count(ketu, ketu_house)
    if mars_companions != ketu_companions:
        return mars if mars_companions > ketu_companions else ketu

    def aspect_score(sign: int) -> int:
        dispositor = int(const_mod.house_owners[sign])
        relevant = (int(const_mod.MERCURY_ID), int(const_mod.JUPITER_ID), dispositor)
        aspects = house_mod.aspected_planets_of_the_raasi(house_to_planets, sign)
        return sum(int(p_to_h[p]) == sign for p in relevant) + sum(
            p in aspects for p in relevant
        )

    mars_score = aspect_score(mars_house)
    ketu_score = aspect_score(ketu_house)
    if mars_score != ketu_score:
        return mars if mars_score > ketu_score else ketu

    mars_dignity = int(const_mod.house_strengths_of_planets[mars][mars_house])
    ketu_dignity = int(const_mod.house_strengths_of_planets[ketu][ketu_house])
    if mars_dignity != ketu_dignity:
        return mars if mars_dignity > ketu_dignity else ketu

    def modality_rank(sign: int) -> int:
        if sign in const_mod.dual_signs:
            return 3
        if sign in const_mod.fixed_signs:
            return 2
        return 1

    mars_rank = modality_rank(mars_house)
    ketu_rank = modality_rank(ketu_house)
    if mars_rank != ketu_rank:
        return mars if mars_rank > ketu_rank else ketu

    mars_degree = float(planet_positions[mars + 1][1][1])
    ketu_degree = float(planet_positions[ketu + 1][1][1])
    return mars if mars_degree > ketu_degree else ketu


def _jhora_dasha_owner(
    sign: int,
    planet_positions: Sequence[Any],
    *,
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
) -> int:
    if sign == int(const_mod.SCORPIO):
        return _scorpio_dasha_owner(
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
    if sign == int(const_mod.AQUARIUS):
        # 水瓶由 Saturn/Rahu 共同守护；Dasha 必须按盘面强弱选择。
        # 固定使用 Saturn 会在其自居水瓶时违反共同守护星例外。
        return int(
            house_mod.house_owner_from_planet_positions(
                planet_positions,
                sign,
                check_during_dhasa=True,
            )
        )
    return int(const_mod.house_owners[sign])


def _jhora_stronger_opposite_sign(
    parent: int,
    planet_positions: Sequence[Any],
    *,
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
) -> int:
    opposite = (parent + 6) % 12
    pair = {parent, opposite}
    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    if int(const_mod.SCORPIO) in pair and int(p_to_h[const_mod.KETU_ID]) == int(
        const_mod.SCORPIO
    ):
        return int(const_mod.SCORPIO)
    if int(const_mod.AQUARIUS) in pair and int(p_to_h[const_mod.RAHU_ID]) == int(
        const_mod.AQUARIUS
    ):
        return int(const_mod.AQUARIUS)
    return int(
        house_mod.stronger_rasi_from_planet_positions(
            planet_positions,
            parent,
            opposite,
        )
    )


def _jhora_stronger_sign_for_drig_shoola(
    parent: int,
    planet_positions: Sequence[Any],
    *,
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
) -> int:
    """按 JHora 的共同守护星奇偶规则比较 Drig/Shoola 对宫。"""
    opposite = (parent + 6) % 12
    stronger = int(
        house_mod.stronger_rasi_from_planet_positions(
            planet_positions,
            parent,
            opposite,
        )
    )
    if int(const_mod.AQUARIUS) not in {parent, opposite}:
        return stronger

    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    aquarius = int(const_mod.AQUARIUS)
    leo = (aquarius + 6) % 12
    dynamic_owner = _jhora_dasha_owner(
        aquarius,
        planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
    )
    saturn = int(const_mod.SATURN_ID)
    if dynamic_owner == saturn:
        return stronger

    def has_different_oddity(sign: int, owner: int) -> bool:
        return (sign in const_mod.odd_signs) != (
            int(p_to_h[owner]) in const_mod.odd_signs
        )

    traditional_aquarius = has_different_oddity(aquarius, saturn)
    dynamic_aquarius = has_different_oddity(aquarius, dynamic_owner)
    leo_oddity = has_different_oddity(leo, int(const_mod.SUN_ID))
    # 仅在传统 Saturn 无法区分、动态共同守护星能够区分时修正；
    # 更高优先级的行星数量、相位等结果仍由上游成熟实现保留。
    if traditional_aquarius == leo_oddity and dynamic_aquarius != leo_oddity:
        return aquarius if dynamic_aquarius else leo
    return stronger


def _narayana_duration_for_owner(
    sign: int,
    owner: int,
    planet_positions: Sequence[Any],
    *,
    const_mod: Any,
    utils_mod: Any,
) -> float:
    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    owner_house = int(p_to_h[owner])
    if sign in const_mod.even_footed_signs:
        duration = int(utils_mod.count_rasis(owner_house, sign)) - 1
    else:
        duration = int(utils_mod.count_rasis(sign, owner_house)) - 1
    owner_in_sign = duration <= 0
    if owner_in_sign:
        duration = 12
    # PyJHora 的表会把 Mercury/Virgo 记为「本宫」而遮蔽其擢升身份。
    # JHora 对节点只采用 Taurus/Scorpio 轴上的尊贵加减，不采用表中
    # 其余节点状态；宫主自居得到 12 年时不再叠加擢升年。
    if owner <= int(const_mod.SATURN_ID):
        dignity = int(const_mod.house_strengths_of_planets[owner][owner_house])
        mercury_exalted = (
            owner == int(const_mod.MERCURY_ID)
            and owner_house == int(const_mod.VIRGO)
        )
        if not owner_in_sign and (
            dignity == int(const_mod._EXALTED_UCCHAM) or mercury_exalted
        ):
            duration += 1
        elif dignity == int(const_mod._DEBILITATED_NEECHAM):
            duration -= 1
    elif owner == int(const_mod.RAHU_ID):
        if owner_house == int(const_mod.TAURUS):
            duration += 1
        elif owner_house == int(const_mod.SCORPIO):
            duration -= 1
    elif owner == int(const_mod.KETU_ID):
        if owner_house == int(const_mod.SCORPIO):
            duration += 1
        elif owner_house == int(const_mod.TAURUS):
            duration -= 1
    return float(duration)


def _rebuild_kendradi(
    rows: List[Dict[str, Any]],
    *,
    origin_jd: float,
    timezone: float,
    planet_positions: Sequence[Any],
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
    swe_mod: Any,
) -> List[Dict[str, Any]]:
    """用 JHora 宫主强弱、子期起点和恒星太阳时钟重建 Kendradi。"""
    groups = _group_by_maha(rows)
    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    asc = int(p_to_h[const_mod._ascendant_symbol])
    dasha_seed = _jhora_stronger_opposite_sign(
        asc,
        planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
    )
    base_dasha_direction = 1 if dasha_seed in const_mod.odd_signs else -1
    dasha_direction = base_dasha_direction
    if int(p_to_h[const_mod.SATURN_ID]) == dasha_seed:
        dasha_direction = 1
    if int(p_to_h[const_mod.KETU_ID]) == dasha_seed:
        dasha_direction *= -1

    kendra_offsets = sum(house_mod.kendras()[:3], [])
    major_progression = [
        (dasha_seed + dasha_direction * (offset - 1)) % 12
        for offset in kendra_offsets
    ]
    if len(groups) != len(major_progression):
        logger.warning(
            "Kendradi 父周期数量异常: actual=%d expected=%d",
            len(groups),
            len(major_progression),
        )
    offset_years = 0.0
    for group, parent in zip(groups, major_progression):
        for row in group:
            row["maha"] = SIGN_ABBR[parent]
        owner = _jhora_dasha_owner(
            parent,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        duration = _narayana_duration_for_owner(
            parent,
            owner,
            planet_positions,
            const_mod=const_mod,
            utils_mod=utils_mod,
        )
        stronger = _jhora_stronger_opposite_sign(
            parent,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        child_owner = _jhora_dasha_owner(
            stronger,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        child_seed = int(p_to_h[child_owner])
        child_direction = 1 if child_seed in const_mod.odd_signs else -1
        # JHora 在较强对宫中应用 Saturn/Ketu 方向例外；例外属于
        # 每个父周期，不能从首个周期推导后复用于全部父周期。
        if int(p_to_h[const_mod.SATURN_ID]) == stronger:
            child_direction = 1
        if (
            base_dasha_direction < 0
            and int(p_to_h[const_mod.KETU_ID]) == stronger
        ):
            child_direction *= -1
        child_duration = duration / 12.0
        for index, row in enumerate(group):
            start_jd = advance_sidereal_solar_years(
                origin_jd,
                offset_years + index * child_duration,
                timezone=timezone,
                swe_mod=swe_mod,
            )
            row["antara"] = SIGN_ABBR[(child_seed + child_direction * index) % 12]
            row["start"] = _format_start(utils_mod.jd_to_gregorian(start_jd))
            row["duration_years"] = child_duration
        offset_years += duration
    return rows


def _align_shoola(
    rows: List[Dict[str, Any]],
    *,
    planet_positions: Sequence[Any],
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
) -> List[Dict[str, Any]]:
    """按 JHora 的本宫与七宫强弱规则设置 Shoola 子期起点。"""
    for group in _group_by_maha(rows):
        parent_name = group[0]["maha"]
        if parent_name not in SIGN_INDEX:
            continue
        parent = SIGN_INDEX[parent_name]
        stronger = _jhora_stronger_sign_for_drig_shoola(
            parent,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        order = [SIGN_ABBR[(int(stronger) + i) % 12] for i in range(12)]
        _relabel_antaras(group, order)
    return rows


def _weighted_yogini_rows(
    rows: Sequence[Tuple[Any, ...]],
    *,
    origin_jd: float,
    timezone: float,
    utils_mod: Any,
    swe_mod: Any,
    year_days: float,
) -> List[Dict[str, Any]]:
    """按 Yogini 1–8 年权重重建 Antardasha 时间轴。

    PyJHora 4.8.7 已返回正确的主期起点和子期顺序，但把每个主期平均分成
    八份。JHora 使用子期主星本身的 1–8 年权重，权重总和为 36。
    """
    weights = {1: 1, 0: 2, 4: 3, 2: 4, 3: 5, 6: 6, 5: 7, 7: 8}
    groups: List[List[Tuple[Any, ...]]] = []
    for item in rows:
        if len(item) < 3 or not isinstance(item[0], (tuple, list)):
            continue
        if not groups or groups[-1][0][0][0] != item[0][0]:
            groups.append([item])
        else:
            groups[-1].append(item)

    formatted: List[Dict[str, Any]] = []
    for group in groups:
        lords = group[0][0]
        start = group[0][1]
        maha_lord = int(lords[0])
        maha_years = sum(float(item[2]) for item in group)
        raw_start_jd = utils_mod.julian_day_number(
            (int(start[0]), int(start[1]), int(start[2])),
            (float(start[3]) if len(start) > 3 else 0.0, 0, 0),
        )
        offset_years = (raw_start_jd - float(origin_jd)) / float(year_days)
        for item in group:
            child_lord = int(item[0][1])
            if child_lord not in weights:
                raise ValueError(f"未知 Yogini 子期主星: {child_lord}")
            child_years = maha_years * weights[child_lord] / 36.0
            start_jd = advance_sidereal_solar_years(
                float(origin_jd),
                offset_years,
                timezone=float(timezone),
                swe_mod=swe_mod,
            )
            formatted.append(
                {
                    "maha": _lord_name(maha_lord, kind="yogini"),
                    "antara": _lord_name(child_lord, kind="yogini"),
                    "start": _format_start(utils_mod.jd_to_gregorian(start_jd)),
                    "duration_years": child_years,
                }
            )
            offset_years += child_years
    return formatted


def _advance_solar_years(
    origin_jd: float,
    years: float,
    *,
    timezone: float,
    swe_mod: Any,
    sidereal: bool,
) -> float:
    """按太阳回归尺度把小数年换算为本地 JD。"""
    flags = int(swe_mod.FLG_SWIEPH | swe_mod.FLG_SPEED)
    if sidereal:
        flags |= int(swe_mod.FLG_SIDEREAL)

    def solar_state(local_jd: float) -> Tuple[float, float]:
        values = swe_mod.calc_ut(
            float(local_jd) - float(timezone) / 24.0,
            swe_mod.SUN,
            flags,
        )[0]
        longitude = float(values[0])
        speed = float(values[3])
        if not math.isfinite(longitude) or not math.isfinite(speed) or speed == 0.0:
            raise ValueError("Swiss Ephemeris 返回无效的太阳状态")
        return longitude, speed

    origin_longitude, _ = solar_state(origin_jd)
    target_longitude = (origin_longitude + 360.0 * float(years)) % 360.0
    mean_year = 365.25636 if sidereal else 365.24219
    candidate = float(origin_jd) + float(years) * mean_year
    for _ in range(10):
        longitude, speed = solar_state(candidate)
        error = (longitude - target_longitude + 180.0) % 360.0 - 180.0
        candidate -= error / speed
        if abs(error) <= 1e-9:
            return candidate
    raise RuntimeError("JHora 太阳年边界在 10 次迭代后仍未收敛")


def advance_sidereal_solar_years(
    origin_jd: float,
    years: float,
    *,
    timezone: float,
    swe_mod: Any,
) -> float:
    """按 JHora 的恒星太阳尺度把小数年换算为本地 JD。

    JHora 的 Dasha 边界以恒星太阳每前进 360° 为一年；直接把
    小数年乘以平均年长会在各季节产生 1–4 天偏差。这里以平均
    恒星年作初值，再用太阳实际经度和速度收敛到目标时刻。
    """
    return _advance_solar_years(
        origin_jd,
        years,
        timezone=timezone,
        swe_mod=swe_mod,
        sidereal=True,
    )


def advance_tropical_solar_years(
    origin_jd: float,
    years: float,
    *,
    timezone: float,
    swe_mod: Any,
) -> float:
    """按 JHora 的回归太阳尺度把小数年换算为本地 JD。"""
    return _advance_solar_years(
        origin_jd,
        years,
        timezone=timezone,
        swe_mod=swe_mod,
        sidereal=False,
    )


def compute_extended_dasas(
    jd: float,
    place: Any,
    dob: Tuple[int, int, int],
    tob: Tuple[int, int, int],
    *,
    const_mod: Any | None = None,
    cfg: Any | None = None,
) -> Dict[str, Any]:
    """计算全部扩展 Dasa，返回结构化结果。"""
    if const_mod is None:
        from jhora import const as const_mod  # type: ignore

    from jhora import utils as utils_mod  # type: ignore
    from jhora.horoscope.chart import charts as charts_mod, house as house_mod  # type: ignore
    from jhora.horoscope.dhasa.graha import vimsottari, yogini  # type: ignore
    from jhora.horoscope.dhasa.raasi import (  # type: ignore
        drig,
        lagna_kendraadhi,
        niryaana,
        shoola,
    )
    from jhora.panchanga import drik as drik_mod  # type: ignore
    import swisseph as swe_mod  # type: ignore

    depth = const_mod.MAHA_DHASA_DEPTH.ANTARA
    year_definition = 3
    if cfg is not None:
        raw_definition = getattr(cfg, "strings", {}).get("YearDefinition")
        if raw_definition is not None:
            try:
                year_definition = int(str(raw_definition).split()[-1])
            except (ValueError, IndexError) as exc:
                raise ValueError(
                    f"无法解析 JHora YearDefinition: {raw_definition!r}"
                ) from exc
    try:
        year_type = const_mod.DHASA_YEAR_DURATION(year_definition)
    except ValueError as exc:
        raise ValueError(f"不支持的 JHora YearDefinition: {year_definition}") from exc

    dasha_year_days = drik_mod.dhasa_year_duration(
        jd=jd,
        place=place,
        dhasa_duration_type=year_type,
    )
    clock_kwargs = {
        "origin_jd": jd,
        "timezone": float(place.timezone),
        "utils_mod": utils_mod,
        "swe_mod": swe_mod,
        "year_days": dasha_year_days,
    }
    rasi_planet_positions = charts_mod.divisional_chart(jd, place)[
        : const_mod._pp_count_upto_ketu
    ]
    result: Dict[str, Any] = {}

    kendradi = _safe_compute(
        "lagna_kendradi",
        lambda: _format_rows(
            lagna_kendraadhi.lagna_kendradhi_rasi_dhasa(
                dob,
                tob,
                place,
                dhasa_level_index=depth,
                round_duration=False,
                dhasa_duration_type=year_type,
            ),
            kind="sign",
            max_rows=144,
            **clock_kwargs,
        ),
    )
    result["lagna_kendradi"] = _rebuild_kendradi(
        kendradi,
        origin_jd=jd,
        timezone=float(place.timezone),
        planet_positions=rasi_planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
        swe_mod=swe_mod,
    )

    drig_rows = _safe_compute(
        "drigdasa",
        lambda: _format_rows(
            drig.get_dhasa_antardhasa(
                jd,
                place,
                dhasa_method=const_mod.DRIG_TYPE.PVR_PAPER,
                dhasa_level_index=depth,
                round_duration=False,
                dhasa_duration_type=year_type,
            ),
            kind="sign",
            max_rows=144,
            **clock_kwargs,
        ),
    )
    result["drigdasa"] = _align_drigdasa(
        drig_rows,
        planet_positions=rasi_planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
    )

    shoola_rows = _safe_compute(
        "shoola",
        lambda: _format_rows(
            shoola.get_dhasa_bhukthi(
                dob,
                tob,
                place,
                dhasa_level_index=2,
                house_index=1,
                antardhasa_seed_option=2,
                round_duration=False,
                dhasa_duration_type=year_type,
            ),
            kind="sign",
            **clock_kwargs,
        ),
    )
    result["shoola"] = _align_shoola(
        shoola_rows,
        planet_positions=rasi_planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
    )
    niryana_rows = _safe_compute(
        "niryana_shoola",
        lambda: _format_rows(
            niryaana.get_dhasa_bhukthi(
                dob,
                tob,
                place,
                dhasa_level_index=2,
                round_duration=False,
                dhasa_duration_type=year_type,
            ),
            kind="sign",
            max_rows=144,
            **clock_kwargs,
        ),
    )
    result["niryana_shoola"] = _rebuild_niryana_shoola(
        niryana_rows,
        origin_jd=jd,
        timezone=float(place.timezone),
        planet_positions=rasi_planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
        swe_mod=swe_mod,
    )
    result["yogini"] = _safe_compute(
        "yogini",
        lambda: _weighted_yogini_rows(
            yogini.get_dhasa_bhukthi(
                dob,
                tob,
                place,
                dhasa_level_index=depth,
                round_duration=False,
                dhasa_duration_type=year_type,
            ),
            origin_jd=jd,
            timezone=float(place.timezone),
            utils_mod=utils_mod,
            swe_mod=swe_mod,
            year_days=dasha_year_days,
        ),
    )
    result["vimsottari_tribhagi"] = _safe_compute(
        "vimsottari_tribhagi",
        lambda: _format_rows(
            vimsottari.get_vimsottari_dhasa_bhukthi(
                jd,
                place,
                use_tribhagi_variation=True,
                dhasa_level_index=depth,
                dhasa_duration_type=year_type,
            )[1],
            kind="planet",
            sequential_clock=True,
            **clock_kwargs,
        ),
    )

    for key in ("lagna_kendradi", "drigdasa", "shoola", "niryana_shoola", "yogini", "vimsottari_tribhagi"):
        rows = result.get(key) or []
        if rows:
            result[f"{key}_maha_sequence"] = _maha_sequence(rows)

    return result


def _safe_compute(name: str, fn: Callable[[], List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    try:
        rows = fn()
        logger.debug("%s 生成 %d 行", name, len(rows))
        return rows
    except Exception:
        logger.exception("%s 计算失败，返回空列表", name)
        return []
