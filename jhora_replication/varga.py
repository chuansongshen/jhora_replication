# -*- coding: utf-8 -*-
"""按 JHora 8 配置变体计算标准分盘落座。"""

from __future__ import annotations

import logging
import math
from typing import Any, Mapping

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
        method = _method_for_factor(factor, cfg)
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
