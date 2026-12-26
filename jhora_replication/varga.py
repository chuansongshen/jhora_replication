# -*- coding: utf-8 -*-
"""按 JHora 8 配置变体计算标准分盘落座。"""

from __future__ import annotations

import logging
import math
from bisect import bisect_right
from fractions import Fraction
from typing import Any, Mapping

from .planet_states import PLANETS, dignity, is_home, relationships

logger = logging.getLogger(__name__)

VARGA_FACTORS = (
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    16,
    20,
    24,
    27,
    30,
    40,
    45,
    60,
    81,
    108,
    144,
    150,
)

# JHora 数字偏好与 PyJHora 标准方法的对应关系。当前配置和三份采用
# Traditional 变体的参考导出共同覆盖了这里列出的取值。
_PREFERENCE_METHODS: Mapping[int, tuple[str, Mapping[int, int]]] = {
    2: ("HoraPreference", {6: 1}),              # Uma-Shambhu
    3: ("D3Preference", {0: 5, 1: 1}),         # US / Traditional
    4: ("D4Preference", {0: 1}),
    5: ("D5Preference", {0: 1}),
    7: ("D7Preference", {0: 2, 1: 1}),         # 7-1 / Traditional
    8: ("D8Preference", {0: 1}),
    9: ("D9Preference", {0: 1}),
    10: ("D10Preference", {0: 3, 1: 1}),       # 5-8 / Traditional
    11: ("D11Preference", {0: 1}),
    12: ("D12Preference", {0: 1}),
    16: ("D16Preference", {0: 2, 1: 1}),       # Reverse / Traditional
    20: ("D20Preference", {0: 1}),
    24: ("D24Preference", {1: 2, 0: 1}),       # Reverse / Traditional
    27: ("D27Preference", {0: 1}),
    30: ("D30Preference", {0: 1}),
    60: ("D60Preference", {0: 3, 1: 1}),       # reverse-from-Aries / Traditional
    108: ("D108Preference", {1: 1}),
}


# Chandra Kala Nadi 取十六分盘全部不同的分界。先按有理数去重，再转为黄经。
_NADI_STARTS = tuple(map(float, sorted({
    Fraction(30 * i, factor)
    for factor in (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60)
    for i in range(factor)
})))


def varnada_sign(asc: int, hora: int, offset: int) -> int:
    """奇座从白羊顺数，偶座从双鱼逆数。同向相加，反向取差。"""
    lagna, hora = (asc + offset) % 12, (hora + offset) % 12
    a = lagna + 1 if lagna % 2 == 0 else 12 - lagna
    h = hora + 1 if hora % 2 == 0 else 12 - hora
    count = a + h if lagna % 2 == hora % 2 else abs(a - h)
    return (count - 1 if lagna % 2 == 0 else -count) % 12


def nadyamsa(longitudes: Mapping[str, float]) -> dict[str, dict[str, int]]:
    """D150 专表的 Division 和 Index，独立于通用等分盘的星座。"""
    divisions = {k: bisect_right(_NADI_STARTS, v % 30) for k, v in longitudes.items()}
    for offset in range(12):
        key = "Varnada Lagna" if offset == 0 else f"V{offset + 1}"
        if key in divisions:
            divisions[key] = 1 + varnada_sign(
                divisions["Lagna"] - 1, divisions["Hora Lagna"] - 1, offset,
            )
    result = {}
    for key, division in divisions.items():
        modality = int(longitudes[key] // 30) % 3
        index = (division, 151 - division, (division + 74) % 150 + 1)[modality]
        result[key] = {"division": division, "index": index}
    return result


def _method_for_factor(factor: int, cfg: Any) -> int:
    preference = _PREFERENCE_METHODS.get(factor)
    if preference is None:
        return 1
    key, methods = preference
    numeric = getattr(cfg, "numeric", {})
    if key not in numeric:
        raise ValueError(f"配置缺少分盘偏好 {key}")
    value = int(numeric[key])
    if value not in methods:
        raise ValueError(f"暂不支持 {key}={value} 的 JHora 分盘变体")
    return int(methods[value])


def compute_vargas(
    planet_longitudes: Mapping[str, float],
    cfg: Any,
    *,
    charts_mod: Any,
    sign_abbr: tuple[str, ...],
    traditional: bool = False,
) -> dict[str, dict[str, dict[str, Any]]]:
    """计算全部已配置分盘，并保留分盘内经度与所用方法。"""
    positions = []
    for body, raw_longitude in planet_longitudes.items():
        try:
            longitude = float(raw_longitude)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{body} 经度不是有效数字") from exc
        if not math.isfinite(longitude):
            raise ValueError(f"{body} 经度不是有限值")
        longitude %= 360.0
        positions.append([body, (int(longitude // 30), longitude % 30.0)])

    result = {body: {} for body in planet_longitudes}
    for factor in VARGA_FACTORS:
        method = 1 if traditional else _method_for_factor(factor, cfg)
        try:
            divided = charts_mod.divisional_positions_from_rasi_positions(
                positions,
                divisional_chart_factor=factor,
                chart_method=method,
            )
        except Exception as exc:
            logger.exception("D%d 分盘计算失败（method=%d）", factor, method)
            raise RuntimeError(f"D{factor} 分盘计算失败") from exc
        if len(divided) != len(positions):
            raise RuntimeError(
                f"D{factor} 分盘返回天体数异常: {len(divided)} != {len(positions)}"
            )
        for body, (sign, longitude) in divided:
            sign_index = int(sign) % 12
            result[str(body)][f"D{factor}"] = {
                "longitude": sign_index * 30.0 + float(longitude),
                "rasi": sign_abbr[sign_index],
                "method": method,
            }
    return result


def compute_vimsopaka(
    longitudes: Mapping[str, float],
    vargas: Mapping[str, Any],
    *,
    from_rasi: bool,
) -> dict[str, dict[int, list[Any]]]:
    """复用当前 INI 的落座，返回各星的有利分盘数、名称、20 分制加权分。"""
    from jhora import const

    methods = {
        "shadvarga": const.shadvarga_amsa_vimsopaka,
        "sapthavarga": const.sapthavarga_amsa_vimsopaka,
        "dhasavarga": const.dhasavarga_amsa_vimsopaka,
        "shodhasavarga": const.shodhasa_varga_amsa_vimsopaka,
    }
    signs = {1: [int(longitudes[name] // 30) for name in PLANETS]}
    for factor in set().union(*methods.values()) - {1}:
        signs[factor] = [
            int(vargas[name][f"D{factor}"]["longitude"] // 30) for name in PLANETS
        ]

    result = {}
    for method, weights in methods.items():
        scores = {}
        for planet in range(len(PLANETS)):
            favorable = []
            total = 0.0
            for factor, weight in weights.items():
                sign = signs[factor][planet]
                if (
                    sign == const.moola_trikona_of_planets[planet]
                    or is_home(planet, sign, const)
                    or dignity(planet, sign, const) == 1
                ):
                    favorable.append(f"D{factor}")
                owner = const.house_owners[sign]
                if owner == planet:
                    points = 20
                else:
                    chart = signs[1] if from_rasi else signs[factor]
                    _, compound = relationships(planet, owner, chart, const)
                    points = const.vimsopaka_bala_scores[compound]
                total += weight * points
            scores[planet] = [len(favorable), "/".join(favorable), total / 20]
        result[method] = scores
    return result
