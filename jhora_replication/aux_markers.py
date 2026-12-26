# -*- coding: utf-8 -*-
"""辅助标记：A2–A11、UL、SL、BB、PP（及 AL）。

对齐 JHora 配置（见 ``config/jhora.ini``）：
- ``NodesInArudhas=1``：天蝎/水瓶按传统宫主与 Ketu/Rahu 动态比较
- ``HousesFromNodesReversed=1``：共同守护星比较时节点按逆向推进度计算
- 度数公式：``arudha = (2 * lord_longitude - house_reference) mod 360``
  其中 ``house_reference = Lagna + (house_index * 30°)``（等宫制自 Lagna 起算）

命名：
- AL / A2..A11：Bhava Arudha（1..11 宫）
- UL：Upapada（12 宫 Arudha）
- SL：Sree Lagna
- BB：Bhrigu Bindu
- PP：Pranapada Lagna
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Mapping, MutableMapping, Optional, Sequence

logger = logging.getLogger(__name__)

_MARKER_ORDER = (
    "AL",
    "A2",
    "A3",
    "A4",
    "A5",
    "A6",
    "A7",
    "A8",
    "A9",
    "A10",
    "A11",
    "UL",
    "SL",
    "BB",
    "PP",
)

# 黄道宫主：Ar..Pi。节点表用于共同守护星比较缺少完整输入时的兼容回退。
_SIGN_LORDS_TRAD: Sequence[int] = (2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 6, 4)
_SIGN_LORDS_NODES: Sequence[int] = (2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 7, 4)
_PLANET_KEYS: Sequence[str] = (
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
    "Rahu",
    "Ketu",
)


def compute_aux_markers(
    jd: float,
    place: Any,
    planet_longitudes: Mapping[str, float],
    *,
    nodes_in_arudhas: bool = True,
    houses_from_nodes_reversed: bool = True,
    arudhas_mod: Any | None = None,
) -> Dict[str, float]:
    """计算辅助标记绝对黄道经度（0..360）。"""
    del jd, place, arudhas_mod  # 度数公式仅依赖 planet_longitudes

    markers: Dict[str, float] = {}
    lagna = planet_longitudes.get("Lagna")
    if lagna is None:
        logger.warning("缺少 Lagna，无法计算 Arudha 标记")
    else:
        markers.update(
            _degree_bhava_arudhas(
                float(lagna),
                planet_longitudes,
                nodes_in_arudhas=nodes_in_arudhas,
                houses_from_nodes_reversed=houses_from_nodes_reversed,
            )
        )

    # 特殊点：优先用引擎已算经度
    _map_existing = {
        "SL": ("Sree Lagna", "Sree"),
        "BB": ("Bhrigu Bindu",),
        "PP": ("Pranapada Lagna", "Pranapada"),
    }
    for key, candidates in _map_existing.items():
        val = _first_present(planet_longitudes, candidates)
        if val is not None:
            markers[key] = float(val) % 360.0

    logger.debug("辅助标记数量=%d keys=%s", len(markers), sorted(markers))
    return markers


def merge_markers_into_longitudes(
    planet_longitudes: MutableMapping[str, float],
    markers: Mapping[str, float],
) -> None:
    """将标记写入 ``planet_longitudes``（就地修改）。"""
    for key in _MARKER_ORDER:
        if key in markers:
            planet_longitudes[key] = markers[key]


def arudha_signs(
    longitudes: Mapping[str, float], *, nodes_in_arudhas: bool,
    houses_from_nodes_reversed: bool,
) -> dict[str, int]:
    """传统盘图按星座计数，仅返回盘图能核对的星座。"""
    asc = int(longitudes["Lagna"] // 30)
    result = {}
    for offset, marker in enumerate(_MARKER_ORDER[:12]):
        sign = (asc + offset) % 12
        lord = _SIGN_LORDS_TRAD[sign]
        if nodes_in_arudhas and sign in (7, 10):
            lord = _select_node_colord_lord(
                sign, longitudes, houses_from_nodes_reversed=houses_from_nodes_reversed,
            )
        projected = (2 * int(longitudes[_PLANET_KEYS[lord]] // 30) - sign) % 12
        if (projected - sign) % 6 == 0:
            projected = (projected + 9) % 12
        result[marker] = projected
    return result


def _degree_bhava_arudhas(
    lagna: float,
    planet_longitudes: Mapping[str, float],
    *,
    nodes_in_arudhas: bool,
    houses_from_nodes_reversed: bool = True,
) -> Dict[str, float]:
    """JHora 风格度数 Arudha。"""
    lords = _SIGN_LORDS_NODES if nodes_in_arudhas else _SIGN_LORDS_TRAD
    lord_long: Dict[int, float] = {}
    for idx, name in enumerate(_PLANET_KEYS):
        if name in planet_longitudes:
            lord_long[idx] = float(planet_longitudes[name]) % 360.0

    out: Dict[str, float] = {}
    for house in range(12):
        house_sign = int((lagna // 30.0 + house) % 12)
        lord = lords[house_sign]
        if nodes_in_arudhas and house_sign in (7, 10):
            lord = _select_node_colord_lord(
                house_sign,
                planet_longitudes,
                houses_from_nodes_reversed=houses_from_nodes_reversed,
            )
        if lord not in lord_long:
            logger.debug("缺少宫主 %s 经度，跳过 house=%d", lord, house + 1)
            continue
        # 等宫制：第 h 宫参考点 = Lagna + h*30°
        ref_long = (lagna + house * 30.0) % 360.0
        arudha = (2.0 * lord_long[lord] - ref_long) % 360.0
        # ExceptionsInBhavaArudhas：按等宫宫中点判断本宫/对宫。
        relative_house = int((((arudha - lagna) % 360.0) / 30.0) + 0.5) % 12
        if relative_house in {house, (house + 6) % 12}:
            arudha = (arudha + 270.0) % 360.0

        if house == 0:
            out["AL"] = arudha
        elif house == 11:
            out["UL"] = arudha
        else:
            out[f"A{house + 1}"] = arudha
    return out


def _select_node_colord_lord(
    sign: int,
    planet_longitudes: Mapping[str, float],
    *,
    houses_from_nodes_reversed: bool,
) -> int:
    """按 JHora 共同守护星规则选择 Scorpio/Aquarius 宫主。"""
    from jhora import const, utils
    from jhora.horoscope.chart import house as house_mod

    pairs = {
        7: (const.MARS_ID, const.KETU_ID),
        10: (const.SATURN_ID, const.RAHU_ID),
    }
    traditional, node = pairs[sign]
    names = _PLANET_KEYS
    if any(name not in planet_longitudes for name in names):
        logger.debug("共同宫主比较缺少行星经度: sign=%d", sign)
        return int(traditional)

    positions = [["L", (int(float(planet_longitudes["Lagna"]) // 30), 0.0)]]
    positions.extend(
        [
            index,
            (
                int(float(planet_longitudes[name]) // 30) % 12,
                float(planet_longitudes[name]) % 30.0,
            ),
        ]
        for index, name in enumerate(names)
    )
    p_to_h = utils.get_planet_house_dictionary_from_planet_positions(positions)
    house_to_planets = utils.get_house_planet_list_from_planet_positions(positions)
    traditional_house = int(p_to_h[traditional])
    node_house = int(p_to_h[node])

    if traditional_house == sign and node_house != sign:
        return int(node)
    if node_house == sign and traditional_house != sign:
        return int(traditional)

    def companion_count(planet: int, house: int) -> int:
        return sum(
            int(p_to_h[p]) == house
            for p in const.SUN_TO_KETU
            if int(p) != planet
        )

    traditional_companions = companion_count(traditional, traditional_house)
    node_companions = companion_count(node, node_house)
    if traditional_companions != node_companions:
        return int(
            traditional
            if traditional_companions > node_companions
            else node
        )

    def aspect_score(house: int) -> int:
        dispositor = int(const.house_owners[house])
        relevant = (int(const.MERCURY_ID), int(const.JUPITER_ID), dispositor)
        aspects = house_mod.aspected_planets_of_the_raasi(
            house_to_planets,
            house,
        )
        return sum(int(p_to_h[p]) == house for p in relevant) + sum(
            p in aspects for p in relevant
        )

    traditional_aspects = aspect_score(traditional_house)
    node_aspects = aspect_score(node_house)
    if traditional_aspects != node_aspects:
        return int(
            traditional if traditional_aspects > node_aspects else node
        )

    # 共主比较的这一步只判断擢升。入庙的枚举值更大，不能据此判强。
    traditional_exalted = (
        const.house_strengths_of_planets[traditional][traditional_house]
        == const._EXALTED_UCCHAM
    )
    node_exalted = (
        const.house_strengths_of_planets[node][node_house] == const._EXALTED_UCCHAM
    )
    if traditional_exalted != node_exalted:
        return int(traditional if traditional_exalted else node)

    def modality_rank(house: int) -> int:
        if house in const.dual_signs:
            return 3
        if house in const.fixed_signs:
            return 2
        return 1

    traditional_modality = modality_rank(traditional_house)
    node_modality = modality_rank(node_house)
    if traditional_modality != node_modality:
        return int(
            traditional if traditional_modality > node_modality else node
        )

    traditional_degree = float(planet_longitudes[names[traditional]]) % 30.0
    node_degree = float(planet_longitudes[names[node]]) % 30.0
    if houses_from_nodes_reversed:
        node_degree = 30.0 - node_degree
    return int(traditional if traditional_degree > node_degree else node)


def _first_present(
    mapping: Mapping[str, float], names: tuple[str, ...]
) -> Optional[float]:
    for name in names:
        if name in mapping:
            return float(mapping[name])
    return None
