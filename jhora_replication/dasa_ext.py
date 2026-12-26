# -*- coding: utf-8 -*-
"""计算本命盘的扩展 Dasa 系统。

统一输出结构（每行）::

    {"maha": str, "antara": str, "start": "YYYY-MM-DD", "duration_years": float}

JHora 对齐修正包括共主强弱、较强对宫、子期权重与太阳年边界。
"""

from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta
from functools import partial
from typing import Any, Callable, Dict, List, Mapping, Sequence, Tuple

from .ephemeris import jhora8_delta_t_override
from .planet_states import d1_positions, dignity, is_home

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
NAKSHATRA_ABBR = (
    "Aswi", "Bhar", "Krit", "Rohi", "Mrig", "Ardr", "Puna", "Push", "Asre",
    "Magh", "PPha", "UPha", "Hast", "Chit", "Swat", "Visa", "Anu", "Jye",
    "Mool", "PSha", "USha", "Srav", "Dhan", "Sata", "PBha", "UBha", "Reva",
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
    advance_years: Callable[..., float],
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
                    advance_years(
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
        seed = _jhora_stronger_opposite_sign(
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
    advance_years: Callable[..., float],
    origin_jd: float,
    timezone: float,
    planet_positions: Sequence[Any],
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
    swe_mod: Any,
) -> List[Dict[str, Any]]:
    """按 JHora 的起宫、方向和太阳年换算重建 Niryana Shoola。"""
    p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
        planet_positions
    )
    asc = int(p_to_h[const_mod._ascendant_symbol])
    second = (asc + 1) % 12
    dasha_seed = _jhora_stronger_opposite_sign(
        second, planet_positions, const_mod=const_mod,
        house_mod=house_mod, utils_mod=utils_mod,
    )
    dasha_direction = 1 if dasha_seed in const_mod.odd_signs else -1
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
        if int(p_to_h[const_mod.KETU_ID]) == stronger:
            direction *= -1

        if parent in const_mod.fixed_signs:
            duration = 8.0
        elif parent in const_mod.dual_signs:
            duration = 9.0
        else:
            duration = 7.0
        child_duration = duration / 12.0
        for index, row in enumerate(group):
            start_jd = advance_years(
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
        if (
            planet_positions[const_mod.SATURN_ID + 1][1][0]
            == planet_positions[const_mod.RAHU_ID + 1][1][0]
        ):
            return int(const_mod.SATURN_ID)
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
    """比较对宫。天蝎和水瓶的相位计两位宫主，奇偶及推进度用较强宫主。"""
    opposite = (parent + 6) % 12
    co_lords = {
        const_mod.SCORPIO: const_mod.KETU_ID,
        const_mod.AQUARIUS: const_mod.RAHU_ID,
    }
    if parent in co_lords or opposite in co_lords:
        p_to_h = utils_mod.get_planet_house_dictionary_from_planet_positions(
            planet_positions
        )
        houses = utils_mod.get_house_planet_list_from_planet_positions(planet_positions)

        def strength(sign: int) -> tuple[int, int, bool, bool, float]:
            occupants = [p for p in const_mod.SUN_TO_KETU if p_to_h[p] == sign]
            relevant = [
                const_mod.MERCURY_ID,
                const_mod.JUPITER_ID,
                const_mod.house_owners[sign],
            ]
            if sign in co_lords:
                relevant.append(co_lords[sign])
            aspects = house_mod.aspected_planets_of_the_raasi(houses, sign)
            support = sum(p in occupants or p in aspects for p in relevant)
            exalted = any(
                const_mod.house_strengths_of_planets[p][sign]
                == const_mod._EXALTED_UCCHAM
                for p in occupants
            )
            owner = _jhora_dasha_owner(
                sign,
                planet_positions,
                const_mod=const_mod,
                house_mod=house_mod,
                utils_mod=utils_mod,
            )
            different_parity = sign % 2 != p_to_h[owner] % 2
            degree = float(planet_positions[owner + 1][1][1])
            if owner in (const_mod.RAHU_ID, const_mod.KETU_ID):
                degree = 30.0 - degree
            return len(occupants), support, exalted, different_parity, degree

        left, right = strength(parent), strength(opposite)
        if left != right:
            return parent if left > right else opposite

    return int(
        house_mod.stronger_rasi_from_planet_positions(
            planet_positions, parent, opposite
        )
    )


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


def _weighted_periods(
    order: Sequence[int],
    years: Sequence[float],
    subperiods: Sequence[Sequence[int]],
    *,
    weights: Sequence[float] | None = None,
    names: Sequence[str] = SIGN_ABBR,
    offset: float = 0.0,
    first_fraction: float = 1.0,
    advance_years: Callable[..., float],
    origin_jd: float,
    timezone: float,
    utils_mod: Any,
    swe_mod: Any,
) -> List[Dict[str, Any]]:
    """按权重划分子期。每个起日都从出生时刻换算，避免累积日期舍入误差。"""
    rows = []
    for i, parent in enumerate(order):
        duration = years[parent] * (first_fraction if i == 0 else 1.0)
        children = subperiods[i]
        parts = [weights[p] if weights is not None else 1 for p in children]
        total = sum(parts)
        elapsed = 0.0
        for child, part in zip(children, parts):
            start = advance_years(
                origin_jd,
                offset + duration * elapsed / total,
                timezone=timezone,
                swe_mod=swe_mod,
            )
            rows.append({
                "maha": names[parent],
                "antara": names[child],
                "start": _format_start(utils_mod.jd_to_gregorian(start)),
                "duration_years": duration * part / total,
            })
            elapsed += part
        offset += duration
    return rows


def local_timestamp(jd: float, swe_mod: Any, *, period_boundary: bool = False) -> str:
    year, month, day, hour = swe_mod.revjul(jd)
    seconds = round(hour * 3600)
    # 交运取新阶段生效的首个整秒。回算 JD 避免整秒自身的浮点误差再进一秒。
    if period_boundary and swe_mod.julday(year, month, day, seconds / 3600) < jd:
        seconds += 1
    instant = datetime(year, month, day) + timedelta(seconds=seconds)
    return instant.isoformat(timespec="seconds")


def lunar_periods(
    moon: float, *, system: str, **clock: Any,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """直接使用未舍入月亮，避免换宿前一角秒内提前进入下一主期。"""
    mansion = moon * 27 / 360
    if system == "yogini":
        cycle = [1, 0, 4, 2, 3, 6, 5, 7]
        weights = [2, 1, 4, 5, 3, 7, 6, 8]
        first = (int(mansion) + 3) % len(cycle)
        repeats, divisor = 3, 1
    elif system in ("vimsottari", "vimsottari_tribhagi"):
        cycle = [8, 5, 0, 1, 2, 7, 4, 6, 3]
        weights = [6, 10, 7, 17, 16, 20, 19, 18, 7]
        first = int(mansion) % len(cycle)
        repeats = divisor = 3 if system == "vimsottari_tribhagi" else 1
    else:
        raise ValueError(f"未知月宿大运 {system}")
    order = (cycle[first:] + cycle[:first]) * repeats
    children = [(order * 2)[i:i + len(cycle)] for i in range(len(order))]
    years = [w / divisor for w in weights]
    offset = -(mansion % 1) * years[order[0]]
    rows = _weighted_periods(
        order, years, children, weights=weights, names=PLANET_ABBR, offset=offset, **clock,
    )
    maha = []
    if system == "vimsottari":
        def timestamp(years_from_birth: float) -> str:
            jd = clock["advance_years"](
                clock["origin_jd"], years_from_birth,
                timezone=clock["timezone"], swe_mod=clock["swe_mod"],
            )
            return local_timestamp(jd, clock["swe_mod"], period_boundary=True)

        start = timestamp(offset)
        for lord in order:
            offset += years[lord]
            end = timestamp(offset)
            maha.append({"maha": PLANET_ABBR[lord], "start": start, "end": end})
            start = end
    return rows, maha


def _kalachakra_periods(
    moon: float, *, const_mod: Any, **clock: Any,
) -> List[Dict[str, Any]]:
    """以 D1 月亮所在 Pada 为首期，按该 Pada 已走过的比例回溯起日。"""
    position = (moon % 360) * 108 / 360
    years = const_mod.kalachakra_dhasa_duration

    def sign(index: int) -> int:
        return const_mod.kalachakra_navamsa[index // 4][index % 4]

    def label(index: int) -> str:
        return f"{NAKSHATRA_ABBR[index // 4]}{index % 4 + 1}"

    # 每六宿为一轮，前三宿顺行，后三宿逆行。逆行子期从第 72 个
    # Pada 起算，跨越首尾时按完整的 27 宿循环。
    parents = [(int(position) + i) % 108 for i in range(9)]
    children = []
    for parent in parents:
        start = (parent % 12) * 9
        if parent % 24 < 12:
            children.append([start + i for i in range(9)])
        else:
            children.append([(71 - start - i) % 108 for i in range(9)])
    order = [sign(index) for index in parents]
    rows = _weighted_periods(
        order, years, [[sign(index) for index in group] for group in children],
        weights=years, offset=-(position % 1) * years[order[0]], **clock,
    )
    for i, row in enumerate(rows):
        group, index = divmod(i, 9)
        row["maha_pada"] = label(parents[group])
        row["antara_pada"] = label(children[group][index])
    return rows


def _moola_years(
    planet: int, sign: int, *, const_mod: Any, no_correction: bool,
) -> int:
    base = const_mod.vimsottari_dict[planet]
    roots = {
        const_mod.RAHU_ID: const_mod.AQUARIUS,
        const_mod.KETU_ID: const_mod.SCORPIO,
    }
    root = roots.get(planet, const_mod.moola_trikona_of_planets[planet])
    if sign == root:
        return base if no_correction else abs(base - 12)
    distance = (root - sign) % 12
    return abs(base - distance - dignity(planet, sign, const_mod)) or base


def _moola_periods(
    signs: Sequence[int],
    degrees: Sequence[float],
    ascendant: int,
    strength: Callable[..., tuple],
    *,
    const_mod: Any,
    options: Mapping[str, Any],
    **clock: Any,
) -> List[Dict[str, Any]]:
    candidates = [
        sign for key, sign in (
            ("LagnaUsedInMoolaDasa", ascendant),
            ("SunUsedInMoolaDasa", signs[const_mod.SUN_ID]),
            ("MoonUsedInMoolaDasa", signs[const_mod.MOON_ID]),
        )
        if options.get(key, 1)
    ]
    if not candidates:
        raise ValueError("Moola Dasa 至少需要启用一个起点")
    # 同星数优先上升宫。仅日、月所在宫并列时再比较其宫力。
    seed = max(candidates, key=lambda s: (signs.count(s), s == ascendant, strength(s, moola=True)))
    direction = 1 if seed in const_mod.odd_signs else -1

    def rank(planet: int) -> tuple:
        sign = signs[planet]
        # 先分角宫、续宫、果宫，再按星座和同宫行星的强弱排期。
        group = (direction * (sign - seed)) % 3
        own = is_home(planet, sign, const_mod) or (
            planet <= const_mod.SATURN_ID
            and const_mod.moola_trikona_of_planets[planet] == sign
        )
        return (
            -group, strength(sign, moola=True), dignity(planet, sign, const_mod),
            own, degrees[planet],
        )

    order = sorted(range(9), key=rank, reverse=True)
    years = [
        _moola_years(
            p, sign, const_mod=const_mod,
            no_correction=bool(options.get("MoolaDasaNoCorrectionInMoolaTrikona", 0)),
        )
        for p, sign in enumerate(signs)
    ]
    children = [order[i:] + order[:i] for i in range(9)]
    return _weighted_periods(
        order, years, children, weights=years, names=PLANET_ABBR, **clock,
    )


def _rasi_dasas(
    positions: Sequence[Any],
    sree_lagna: tuple[int, float],
    *,
    const_mod: Any,
    house_mod: Any,
    options: Mapping[str, Any],
    **clock: Any,
) -> Dict[str, Any]:
    """Kendradi、Narayana 和 Sudasa 共用宫主、年数及子期方向。"""
    utils_mod = clock["utils_mod"]
    mods = dict(const_mod=const_mod, house_mod=house_mod, utils_mod=utils_mod)
    asc = int(positions[0][1][0])
    signs = [int(pos[0]) for _, pos in positions[1:]]
    degrees = [
        float(pos[1]) if p <= const_mod.SATURN_ID else 30 - float(pos[1])
        for p, pos in positions[1:]
    ]
    saturn, ketu = signs[const_mod.SATURN_ID], signs[const_mod.KETU_ID]
    owners = [_jhora_dasha_owner(i, positions, **mods) for i in range(12)]
    stronger = [_jhora_stronger_opposite_sign(i, positions, **mods) for i in range(12)]
    years = [
        _narayana_duration_for_owner(
            i, owner, positions, const_mod=const_mod, utils_mod=utils_mod,
        )
        for i, owner in enumerate(owners)
    ]

    def direction(start: int, reference: int) -> int:
        step = 1 if start in const_mod.odd_signs or reference == saturn else -1
        return -step if reference == ketu else step

    def children(order: Sequence[int], *, from_owner: bool) -> list[list[int]]:
        result = []
        for parent in order:
            reference = stronger[parent]
            start = signs[owners[reference]] if from_owner else reference
            step = direction(start, reference)
            result.append([(start + step * i) % 12 for i in range(12)])
        return result

    houses = utils_mod.get_house_planet_list_from_planet_positions(positions)

    def strength(sign: int, *, moola: bool = False) -> tuple:
        occupants = [p for p, r in enumerate(signs) if r == sign]
        aspected = house_mod.aspected_planets_of_the_raasi(houses, sign)
        supported = set(occupants).union(aspected)
        # 四宫相比时，共主提供的支持只计一次。
        lords = {const_mod.house_owners[sign]}
        if sign == const_mod.SCORPIO:
            lords.add(const_mod.KETU_ID)
        if sign == const_mod.AQUARIUS:
            lords.add(const_mod.RAHU_ID)
        support = sum(
            p in supported for p in (const_mod.MERCURY_ID, const_mod.JUPITER_ID)
        ) + bool(lords & supported)
        dignities = [dignity(p, sign, const_mod) for p in occupants]
        owner = owners[sign]
        return (
            len(occupants), moola and -1 not in dignities, support, 1 in dignities,
            signs[owner] % 2 != sign % 2, degrees[owner],
        )

    seed = stronger[asc]
    step = direction(seed, seed)
    kendradi = [
        (seed + step * (offset - 1)) % 12
        for offset in sum(house_mod.kendras()[:3], [])
    ]
    progression = const_mod.narayana_dhasa_normal_progression
    if seed == saturn:
        progression = const_mod.narayana_dhasa_saturn_exception_progression
    elif seed == ketu:
        progression = const_mod.narayana_dhasa_ketu_exception_progression
    narayana = progression[seed]

    def sudasa_seed(group: int) -> int:
        candidates = range(group, 12, 3)
        exalted = {
            sign for p, sign in enumerate(signs[:7])
            if sign in candidates and dignity(p, sign, const_mod) == 1
        }
        # 同组多宫有七曜擢升时，先比较宫主异奇偶。这一分支从原版
        # 导出推断，目前只有一张参考盘能区分它与单纯比较宫内星数的结果。
        if len(exalted) > 1:
            return max(exalted, key=lambda i: (signs[owners[i]] % 2 != i % 2, strength(i)))
        return max(candidates, key=strength)

    sree, longitude = sree_lagna
    step = direction(sree, sree)
    sudasa = []
    for group in range(3):
        start = sudasa_seed((sree + group) % 3)
        sudasa.extend((start + step * 3 * i) % 12 for i in range(4))

    return {
        "lagna_kendradi": _weighted_periods(
            kendradi, years, children(kendradi, from_owner=True), **clock,
        ),
        "narayana": _weighted_periods(
            narayana, years, children(narayana, from_owner=True), **clock,
        ),
        "sudasa": _weighted_periods(
            sudasa, years, children(sudasa, from_owner=False),
            first_fraction=1 - longitude / 30, **clock,
        ),
        "moola": _safe_compute(
            "moola",
            lambda: _moola_periods(
                signs, degrees, asc, strength,
                const_mod=const_mod, options=options, **clock,
            ),
        ),
    }


def _align_shoola(
    rows: List[Dict[str, Any]],
    *,
    planet_positions: Sequence[Any],
    const_mod: Any,
    house_mod: Any,
    utils_mod: Any,
    traditional: bool = False,
) -> List[Dict[str, Any]]:
    """按 JHora 的本宫与七宫强弱规则设置 Shoola 子期起点。"""
    if traditional:
        seed = _jhora_stronger_opposite_sign(
            int(planet_positions[0][1][0]), planet_positions,
            const_mod=const_mod, house_mod=house_mod, utils_mod=utils_mod,
        )
    for i, group in enumerate(_group_by_maha(rows)):
        if traditional:
            # Shoola 每宫固定九年，主期起宫和子期都须用同一套对宫比较。
            for row in group:
                row["maha"] = SIGN_ABBR[(seed + i) % 12]
        parent_name = group[0]["maha"]
        if parent_name not in SIGN_INDEX:
            continue
        parent = SIGN_INDEX[parent_name]
        stronger = _jhora_stronger_opposite_sign(
            parent,
            planet_positions,
            const_mod=const_mod,
            house_mod=house_mod,
            utils_mod=utils_mod,
        )
        order = [SIGN_ABBR[(int(stronger) + i) % 12] for i in range(12)]
        _relabel_antaras(group, order)
    return rows


def _advance_solar_years(
    origin_jd: float,
    years: float,
    *,
    timezone: float,
    swe_mod: Any,
    sidereal: bool,
    jhora8: bool = False,
    true_pushya: bool = False,
) -> float:
    """按太阳回归尺度把小数年换算为本地 JD。"""
    flags = int(swe_mod.FLG_SWIEPH | swe_mod.FLG_SPEED)
    if true_pushya:
        flags |= swe_mod.FLG_TRUEPOS | swe_mod.FLG_NONUT
    elif sidereal:
        flags |= int(swe_mod.FLG_SIDEREAL)

    birth_delta = jhora8_delta_t_override(origin_jd - timezone / 24) if jhora8 else None

    def solar_state(local_jd: float) -> Tuple[float, float]:
        utc = local_jd - timezone / 24
        # 出生时的 ΔT 覆盖值不能沿用到几十年后的太阳回归。预测区间
        # 直接传入每个求根时刻对应的历书时。
        delta = jhora8_delta_t_override(utc) if jhora8 else None
        restore_delta = delta is None and birth_delta is not None
        if restore_delta:
            swe_mod.set_delta_t_userdef(swe_mod.DELTAT_AUTOMATIC)
        try:
            if delta is None:
                values = swe_mod.calc_ut(utc, swe_mod.SUN, flags)[0]
            else:
                values = swe_mod.calc(utc + delta / 86400, swe_mod.SUN, flags)[0]
            longitude = float(values[0])
            if true_pushya:
                # 逐时刻取恒星位置，不能把出生时的岁差固定到下一世纪。
                if delta is None:
                    star = swe_mod.fixstar_ut("JHora8Asellus", utc, flags)[0]
                else:
                    star = swe_mod.fixstar("JHora8Asellus", utc + delta / 86400, flags)[0]
                longitude -= star[0] - 106.0
        finally:
            if restore_delta:
                swe_mod.set_delta_t_userdef(birth_delta / 86400)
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
    jhora8: bool = False,
) -> float:
    """按 JHora 的恒星太阳尺度把小数年换算为本地 JD。

    恒星年配置以恒星太阳每前进 360° 为一年；直接把
    小数年乘以平均年长会在各季节产生 1–4 天偏差。这里以平均
    恒星年作初值，再用太阳实际经度和速度收敛到目标时刻。
    """
    return _advance_solar_years(
        origin_jd,
        years,
        timezone=timezone,
        swe_mod=swe_mod,
        jhora8=jhora8,
        sidereal=True,
    )


def advance_tropical_solar_years(
    origin_jd: float,
    years: float,
    *,
    timezone: float,
    swe_mod: Any,
    jhora8: bool = False,
) -> float:
    """按 JHora 的回归太阳尺度把小数年换算为本地 JD。"""
    return _advance_solar_years(
        origin_jd,
        years,
        timezone=timezone,
        swe_mod=swe_mod,
        jhora8=jhora8,
        sidereal=False,
    )


def dasha_year_settings(
    cfg: Any, jd: float, place: Any, *, const_mod: Any, drik_mod: Any,
    jhora8: bool = False, traditional: bool = False,
) -> tuple[Any, float, Callable[..., float]]:
    """主期和扩展系统共用年长及起日换算。当前 INI 的各组年定义相同。"""
    raw = getattr(cfg, "strings", {}).get(
        "YearDefinition", getattr(cfg, "numeric", {}).get("YearDefinition", 3)
    )
    durations = const_mod.DHASA_YEAR_DURATION
    if traditional:
        raw = durations.MEAN_SIDEREAL_YEAR.value
    try:
        year_type = durations(int(str(raw).split()[-1]))
    except (ValueError, IndexError) as exc:
        raise ValueError(f"不支持的 JHora YearDefinition: {raw!r}") from exc
    days = drik_mod.dhasa_year_duration(
        jd=jd, place=place, dhasa_duration_type=year_type
    )
    if traditional:
        return year_type, days, partial(
            _advance_solar_years, sidereal=True, jhora8=jhora8, true_pushya=True,
        )
    if year_type in (durations.MEAN_TROPICAL_YEAR, durations.TRUE_TROPICAL_YEAR):
        return year_type, days, partial(advance_tropical_solar_years, jhora8=jhora8)
    if year_type in (durations.MEAN_SIDEREAL_YEAR, durations.TRUE_SIDEREAL_YEAR):
        return year_type, days, partial(advance_sidereal_solar_years, jhora8=jhora8)

    # 其他年制沿用 PyJHora 算出的日数，不能套用太阳回归时刻。
    def advance_by_days(origin_jd, years, **kwargs):
        return origin_jd + years * days

    return year_type, days, advance_by_days


def compute_extended_dasas(
    jd: float,
    place: Any,
    dob: Tuple[int, int, int],
    tob: Tuple[int, int, int],
    *,
    const_mod: Any | None = None,
    cfg: Any | None = None,
    longitudes: Mapping[str, float] | None = None,
    year_settings: tuple[Any, float, Callable[..., float]] | None = None,
    traditional: bool = False,
) -> Dict[str, Any]:
    """计算全部扩展 Dasa，返回结构化结果。"""
    if const_mod is None:
        from jhora import const as const_mod  # type: ignore

    from jhora import utils as utils_mod  # type: ignore
    from jhora.horoscope.chart import charts as charts_mod, house as house_mod  # type: ignore
    from jhora.horoscope.dhasa.raasi import (  # type: ignore
        drig,
        niryaana,
        shoola,
    )
    from jhora.panchanga import drik as drik_mod  # type: ignore
    import swisseph as swe_mod  # type: ignore

    depth = const_mod.MAHA_DHASA_DEPTH.ANTARA
    year_type, dasha_year_days, advance_years = year_settings or dasha_year_settings(
        cfg,
        jd,
        place,
        const_mod=const_mod,
        drik_mod=drik_mod,
    )
    clock_kwargs = {
        "advance_years": advance_years,
        "origin_jd": jd,
        "timezone": float(place.timezone),
        "utils_mod": utils_mod,
        "swe_mod": swe_mod,
    }
    if longitudes is None:
        rasi_planet_positions = charts_mod.divisional_chart(jd, place)[
            : const_mod._pp_count_upto_ketu
        ]
        sree_lagna = drik_mod.sree_lagna(jd, place)
    else:
        rasi_planet_positions = d1_positions(longitudes)
        sree = longitudes["Sree Lagna"]
        sree_lagna = (int(sree // 30), sree % 30)
    result = _rasi_dasas(
        rasi_planet_positions,
        sree_lagna,
        const_mod=const_mod,
        house_mod=house_mod,
        options=getattr(cfg, "numeric", {}),
        **clock_kwargs,
    )
    moon_sign, moon_degree = rasi_planet_positions[const_mod.MOON_ID + 1][1]
    result["kalachakra"] = _kalachakra_periods(
        moon_sign * 30 + moon_degree, const_mod=const_mod, **clock_kwargs,
    )
    for key in ("yogini", "vimsottari_tribhagi"):
        result[key], _ = lunar_periods(
            moon_sign * 30 + moon_degree, system=key, **clock_kwargs,
        )
    clock_kwargs["year_days"] = dasha_year_days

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
        traditional=traditional,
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
        advance_years=advance_years,
        timezone=float(place.timezone),
        planet_positions=rasi_planet_positions,
        const_mod=const_mod,
        house_mod=house_mod,
        utils_mod=utils_mod,
        swe_mod=swe_mod,
    )

    for key, rows in list(result.items()):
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
