"""本命盘的 Chara Karaka、年龄、清醒程度、情绪和活动状态。"""

from __future__ import annotations

from itertools import groupby
from typing import Any, Mapping, Sequence

PLANETS = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu",
)
_ROLES = ("AK", "AmK", "BK", "MK", "PiK", "PK", "GK", "DK")
_AGES = ("Baala", "Kumara", "Yuva", "Vriddha", "Mrita")
_ACTIVITIES = (
    "Sayana", "Upavesana", "Netrapani", "Prakasana", "Gamana", "Aagamana",
    "Sabha", "Aagama", "Bhojana", "NrityaLipsa", "Kautuka", "Nidra",
)


def d1_positions(longitudes: Mapping[str, float]) -> list:
    """将排盘入口的实际黄经转换为 PyJHora 使用的位置序列。"""
    return [
        ("L" if i == 0 else i - 1, (int(longitudes[name] // 30), longitudes[name] % 30))
        for i, name in enumerate(("Lagna", *PLANETS))
    ]


def chara_karakas(
    longitudes: Mapping[str, float], *, eight_planets: bool = False,
    shadbala: Sequence[float] | None = None,
) -> dict[str, str]:
    """按八星制或七、八星混合制分配角色，保留一星兼任的情况。"""
    from jhora.horoscope.chart import house

    degrees = [longitudes[name] % 30 for name in PLANETS[:7]]
    if eight_planets:
        degrees.append(30 - longitudes["Rahu"] % 30)
        order = sorted(range(8), key=degrees.__getitem__, reverse=True)
        return dict(zip(_ROLES, (PLANETS[p] for p in order)))
    if len(set(map(int, degrees))) == 7:
        order = sorted(range(7), key=degrees.__getitem__, reverse=True)
        order.insert(5, order[3])
        return dict(zip(_ROLES, (PLANETS[p] for p in order)))

    degrees.append(30 - longitudes["Rahu"] % 30)
    order = sorted(range(8), key=degrees.__getitem__, reverse=True)
    result = {"AK": PLANETS[order[0]]}
    # 除 AK 外，同一整度内推进最多者获得最后一个角色，空缺由固定星补位。
    positions = d1_positions(longitudes)
    father, mother = house.sthira_karakas(positions)[:2]
    # 混合制的 MK 空缺由月亮、火星中六力较强者补位。
    if shadbala is not None and shadbala[1] != shadbala[2]:
        mother = 1 if shadbala[1] > shadbala[2] else 2
    fixed = {
        "AmK": "Mercury", "BK": "Mars", "MK": PLANETS[mother],
        "PiK": PLANETS[father], "PK": "Saturn", "GK": "Mercury",
    }
    index = 1
    for _, group in groupby(order[1:], key=lambda p: int(degrees[p])):
        tied = list(group)
        roles = _ROLES[index : index + len(tied)]
        for role in roles[:-1]:
            result[role] = fixed[role]
        result[roles[-1]] = PLANETS[tied[0]]
        index += len(tied)
    return result


def relationships(
    planet: int, owner: int, signs: Sequence[int], const: Any,
) -> tuple[int, int]:
    """返回自然关系和复合关系。两交点共用自然关系，临时关系按各自位置取。"""
    natural = const.planet_relations[min(planet, const.RAHU_ID)][owner]
    distance = (signs[owner] - signs[planet]) % 12
    adjustment = 1 if distance in const.temporary_friend_raasi_positions else -1
    return natural, natural + adjustment


def is_home(planet: int, sign: int, const: Any) -> bool:
    return (
        const.house_owners[sign] == planet
        or (planet == const.RAHU_ID and sign == const.AQUARIUS)
        or (planet == const.KETU_ID and sign == const.SCORPIO)
    )


def dignity(planet: int, sign: int, const_mod: Any) -> int:
    """擢升为 1，落陷为 -1。水星在处女座兼有本宫和擢升身份。"""
    if planet == const_mod.RAHU_ID:
        exalted = const_mod.TAURUS
    elif planet == const_mod.KETU_ID:
        exalted = const_mod.SCORPIO
    else:
        exalted = int(const_mod.planet_deep_exaltation_longitudes[planet] // 30)
    return int(sign == exalted) - int(sign == (exalted + 6) % 12)


def planet_states(
    longitudes: Mapping[str, float], elapsed_seconds: float, *, use_compound: bool,
) -> dict[str, dict[str, Any]]:
    """年龄按宫内每 6° 分段，活动用出生时正在运行的第几个 Ghati。"""
    from jhora import const

    asc = int(longitudes["Lagna"] // 30)
    signs = [int(longitudes[name] // 30) for name in PLANETS]
    birth_star = int(longitudes["Moon"] * 27 / 360) + 1
    ghati = int(elapsed_seconds // 1440) + 1
    malefics = (
        const.SUN_ID, const.MARS_ID, const.SATURN_ID, const.RAHU_ID, const.KETU_ID,
    )
    result = {}
    for p, name in enumerate(PLANETS):
        longitude = longitudes[name]
        sign = signs[p]
        degree = longitude % 30
        age_index = int(degree // 6)
        owner = const.house_owners[sign]
        own = is_home(p, sign, const)
        exalted = dignity(p, sign, const) == 1
        natural, compound = relationships(p, owner, signs, const)
        relation = compound if use_compound else natural
        if own or exalted:
            alertness = "Jaagrita"
        elif relation < const._NEUTRAL_SAMAM:
            alertness = "Sushupta"
        else:
            alertness = "Swapna"

        mood = []
        if exalted:
            mood.append("Deepta")
        if own:
            mood.append("Swastha")
        if owner != p:
            mood.append(("Duhkhita", "Duhkhita", "Deena", "Saanta", "Mudita")[compound])
        companions = sum(q != p and signs[q] == sign for q in malefics)
        if companions >= 2:
            mood.append("Vikala")
        if owner in malefics:
            mood.append("Khala")
        distance = abs((longitude - longitudes["Sun"] + 180) % 360 - 180)
        # Kopita 的日距界线由导出样本推断，与强度表的燃烧判据分开。
        if p != const.SUN_ID and distance < 6:
            mood.append("Kopita")
        if (sign - asc) % 12 == 4 and companions:
            mood.append("Lajjita")
        if exalted or sign == const.moola_trikona_of_planets[p]:
            mood.append("Garvita")

        star = int(longitude * 27 / 360) + 1
        navamsa = int(degree * 9 / 30) + 1
        activity = star * (p + 1) * navamsa + birth_star + ghati + asc + 1
        result[name] = {
            "age": _AGES[age_index if sign in const.odd_signs else 4 - age_index],
            "alertness": alertness,
            "mood": mood,
            "activity": _ACTIVITIES[(activity - 1) % 12],
        }
    return result
