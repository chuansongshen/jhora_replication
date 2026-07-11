# -*- coding: utf-8 -*-
"""辅助标记：A2–A11、UL、SL、BB、PP（及 AL）。

对齐 JHora 配置（见 ``配置/jhora.ini``）：
- ``NodesInArudhas=1``：水瓶宫用 Rahu 作 Arudha 宫主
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

# 黄道宫主：Ar..Pi。NodesInArudhas：水瓶(10) 用 Rahu(7)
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


def _degree_bhava_arudhas(
    lagna: float,
    planet_longitudes: Mapping[str, float],
    *,
    nodes_in_arudhas: bool,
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
        if lord not in lord_long:
            logger.debug("缺少宫主 %s 经度，跳过 house=%d", lord, house + 1)
            continue
        # 等宫制：第 h 宫参考点 = Lagna + h*30°
        ref_long = (lagna + house * 30.0) % 360.0
        arudha = (2.0 * lord_long[lord] - ref_long) % 360.0
        # ExceptionsInBhavaArudhas：若落在本宫或对宫，取自该点起第 10 宫
        ar_sign = int(arudha // 30.0)
        if ar_sign == house_sign or ar_sign == (house_sign + 6) % 12:
            arudha = (arudha + 270.0) % 360.0

        if house == 0:
            out["AL"] = arudha
        elif house == 11:
            out["UL"] = arudha
        else:
            out[f"A{house + 1}"] = arudha
    return out


def _first_present(
    mapping: Mapping[str, float], names: tuple[str, ...]
) -> Optional[float]:
    for name in names:
        if name in mapping:
            return float(mapping[name])
    return None
