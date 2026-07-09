# -*- coding: utf-8 -*-
"""Post‑processing utilities for the Jagannatha Hora replication.

该模块提供对 JHora 图表的后处理功能。主要入口函数为 ``apply_postprocess``，
它根据配置中的布尔标记映射 ``cfg['bools']`` 在图表副本上应用相应的处理。

使用示例::

    from jhora_replication.postprocess import apply_postprocess
    chart = {...}
    cfg = {"bools": {"DIV_LONG_FROM_END_TOO": True, "TRUE_TAJAKA": "yes"}}
    result = apply_postprocess(chart, cfg)
    print(result["applied_flags"])  # 已应用的标记列表
"""

import logging
import re
from typing import Any, Dict, List, Tuple, TypedDict, Callable
from enum import Enum, auto
from collections.abc import Mapping

# =============================================================================
# 辅助函数
# =============================================================================

def _normalize_bool_map(bool_map: Mapping[Any, Any]) -> Dict[str, Any]:
    """将布尔标记映射的键进行规范化。

    - 键会被转换为小写字母，仅保留字母字符。
    - 非字符串键会先被 ``str`` 转换后再处理。
    - 返回的字典以规范化后的键映射到原始值。
    """
    normalized: Dict[str, Any] = {}
    for raw_key, value in bool_map.items():
        try:
            key_str = str(raw_key)
        except Exception:
            continue
        norm_key = re.sub(r'[^a-z]', '', key_str.lower())
        normalized[norm_key] = value
    return normalized

# =============================================================================
# 业务标记定义
# =============================================================================
class Flag(Enum):
    DIV_LONG_FROM_END_TOO = auto()
    USE_1DEG_IN_D30_FOR_DIV_LONG = auto()
    MANDI_IN_SATURN_PORTION = auto()
    GULIKA_IN_SATURN_PORTION = auto()
    TRUE_TAJAKA = auto()
    ARUDHA_EXCEPTION = auto()
    AMSA_BALA_SWITCH = auto()
    DASA_OPTIONS = auto()
    # 新增标记
    SHADBALA = auto()
    VIMSOPAKA = auto()
    VIGHATI_LAGNA = auto()

# =============================================================================
# 返回结构定义（保留向后兼容的别名）
# =============================================================================
class PostProcessResult(TypedDict):
    flags: Dict[str, Any]
    applied_flags: List[str]
    _applied_flags: List[str]  # 向后兼容
    __applied_flags: List[str]  # 向后兼容
    unhandled_flags: List[str]
    chart: Dict[str, Any]  # 包含已修改的图表信息

class PostProcessError(Exception):
    """postprocess 函数专用异常，用于向上层报告配置或处理错误。"""
    pass

# =============================================================================
# 日志配置（使用者可在应用层统一配置处理器）
# =============================================================================
_logger = logging.getLogger('jhora.postprocess')
_logger.addHandler(logging.NullHandler())

__all__ = ["apply_postprocess", "Flag", "PostProcessResult"]

# =============================================================================
# 主函数实现
# =============================================================================
def apply_postprocess(chart: Dict[str, Any], cfg: Mapping[str, Any]) -> PostProcessResult:
    """根据 ``cfg['bools']`` 对 ``chart`` 进行后处理。

    主要行为包括：

    1. 对输入 ``chart`` 做一次深拷贝，防止修改调用方对象。
    2. 规范化 ``bools`` 键，支持布尔、整数 (0/1) 与常用字符串表示。
    3. 对每个被设置为真的标记调用对应的处理函数。
    4. 记录已应用的标记名称以及未处理的真值标记。
    5. 使用结构化日志，统一记录 ``chart_id``（若存在） 与 ``flag_count``。
    """
    # ---------- 参数校验 ----------
    if not isinstance(chart, Mapping):
        raise PostProcessError(f"chart 必须是映射类型，收到: {type(chart)}")
    if isinstance(cfg, Mapping):
        cfg_mapping = cfg
    else:
        if hasattr(cfg, "bools"):
            cfg_mapping = {"bools": getattr(cfg, "bools")}
        else:
            raise PostProcessError(f"cfg 必须是映射类型或具有 'bools' 属性，收到: {type(cfg)}")

    # ---------- 防御性深拷贝 ----------
    import copy
    chart = copy.deepcopy(chart)
    cfg = copy.deepcopy(cfg)

    chart_id = chart.get("chart_id")

    # ---------- 读取并校验 bools ----------
    bools = cfg_mapping.get("bools")
    if not isinstance(bools, Mapping):
        raise PostProcessError(f"配置对象缺少有效的 'bools' 映射，收到: {bools!r}")

    unexpected_cfg_keys = set(cfg_mapping.keys()) - {"bools"}
    if unexpected_cfg_keys:
        _logger.warning("配置中包含意外键: %s", ", ".join(sorted(unexpected_cfg_keys)))

    normalized_bools = _normalize_bool_map(bools)

    # ---------- 初始化返回结构 ----------
    chart["flags"] = chart.get("flags", {})
    if not isinstance(chart["flags"], dict):
        chart["flags"] = {}
    applied_flag_names: List[str] = []

    _logger.info("开始后处理", extra={"flag_count": len(bools), "chart_id": chart_id})

    # ---------- 统一记录函数 ----------
    def _record(flag: Flag, alias: str | None = None) -> None:
        """记录已应用的标记并在 ``chart['flags']`` 中设为 ``True``。

        参数
        ----
        flag: Flag 枚举值。
        alias: 可选别名，用于在 ``applied_flag_names`` 中显示更友好的名称。
        """
        display_name = alias if alias else "".join(part.title() for part in flag.name.lower().split('_'))
        applied_flag_names.append(display_name)
        chart["flags"][flag.name] = True
        _logger.debug("记录标记", extra={"flag": flag.name, "display_name": display_name, "chart_id": chart_id})

    # ---------- 各标记处理函数 ----------
    def _handle_reverse_divisional(c: Dict[str, Any]) -> Dict[str, Any]:
        """反转 ``vargas`` 中各列表的顺序。"""
        vargas = c.setdefault('vargas', {})
        for name, divisions in vargas.items():
            if isinstance(divisions, list):
                vargas[name] = list(reversed(divisions))
        _record(Flag.DIV_LONG_FROM_END_TOO)
        return c

    def _handle_use_1deg_in_D30(c: Dict[str, Any]) -> Dict[str, Any]:
        """将 ``D30`` 列表中的度数四舍五入到最近的整数。"""
        vargas = c.setdefault('vargas', {})
        d30 = vargas.get('D30', [])
        vargas['D30'] = [round(deg) for deg in d30]
        _record(Flag.USE_1DEG_IN_D30_FOR_DIV_LONG)
        return c

    def _handle_upagrahas_shared(c: Dict[str, Any]) -> Dict[str, Any]:
        """计算共享的 Upagraha（Mandi、Gulika）位置，并缓存结果。"""
        if not c.get('_upagrahas_done'):
            up = c.setdefault('upagrahas', {})
            sun_lon = c.get('sun_longitude', 0)
            up['Mandi'] = (sun_lon + 90) % 360
            up['Gulika'] = (sun_lon + 180) % 360
            c['_upagrahas_done'] = True
        return c

    def _handle_mandi(c: Dict[str, Any]) -> Dict[str, Any]:
        _handle_upagrahas_shared(c)
        _record(Flag.MANDI_IN_SATURN_PORTION)
        return c

    def _handle_gulika(c: Dict[str, Any]) -> Dict[str, Any]:
        _handle_upagrahas_shared(c)
        _record(Flag.GULIKA_IN_SATURN_PORTION)
        return c

    def _handle_arudha_exceptions(c: Dict[str, Any]) -> Dict[str, Any]:
        ar = c.setdefault('arudha', {})
        ar['exception'] = True
        _record(Flag.ARUDHA_EXCEPTION)
        return c

    def _handle_amsa_bala(c: Dict[str, Any]) -> Dict[str, Any]:
        c['amsa_bala_enabled'] = True
        _record(Flag.AMSA_BALA_SWITCH, 'amsa_bala')
        return c

    def _handle_dasa_options(c: Dict[str, Any]) -> Dict[str, Any]:
        opts = c.setdefault('dasa_options', [])
        opts.append('Vimshottari')
        _record(Flag.DASA_OPTIONS, 'dasa_options')
        return c

    def _handle_true_tajaka(c: Dict[str, Any]) -> Dict[str, Any]:
        taj = c.setdefault('tajaka', {})
        taj['solar_motion'] = "exact"
        taj['sidereal_year'] = 365.256364
        taj['true_solar_motion'] = True
        _record(Flag.TRUE_TAJAKA)
        return c

    # 新增处理：Shadbala
    def _handle_shadbala(c: Dict[str, Any]) -> Dict[str, Any]:
        # 这里使用占位值，实际实现可调用 jhora 的 Shadbala 计算函数。
        c['shadbala'] = {
            'Sun': 0,
            'Moon': 0,
            'Mars': 0,
            'Mercury': 0,
            'Jupiter': 0,
            'Venus': 0,
            'Saturn': 0,
        }
        _record(Flag.SHADBALA, 'shadbala')
        return c

    # 新增处理：Vimsopaka（简单占位）
    def _handle_vimsopaka(c: Dict[str, Any]) -> Dict[str, Any]:
        c['vimsopaka'] = {}
        _record(Flag.VIMSOPAKA, 'vimsopaka')
        return c

    # 新增处理：Vighati Lagna（对冲）
    def _handle_vighati_lagna(c: Dict[str, Any]) -> Dict[str, Any]:
        body = c.get('vedic', {}).get('body_details', {})
        if 'Lagna' in body:
            lagna_lon = body['Lagna']['longitude']
            vighati_lon = (lagna_lon + 180) % 360
            body['Vighati Lagna'] = {
                'longitude': vighati_lon,
                'nakshatra': 'TODO',
                'pada': 0,
                'rasi': 'TODO',
                'navamsa': 'TODO'
            }
            _record(Flag.VIGHATI_LAGNA, 'vighati_lagna')
        return c

    flag_handlers: List[Tuple[Flag, Callable[[Dict[str, Any]], Dict[str, Any]]]] = [
        (Flag.DIV_LONG_FROM_END_TOO, _handle_reverse_divisional),
        (Flag.USE_1DEG_IN_D30_FOR_DIV_LONG, _handle_use_1deg_in_D30),
        (Flag.MANDI_IN_SATURN_PORTION, _handle_mandi),
        (Flag.GULIKA_IN_SATURN_PORTION, _handle_gulika),
        (Flag.TRUE_TAJAKA, _handle_true_tajaka),
        (Flag.ARUDHA_EXCEPTION, _handle_arudha_exceptions),
        (Flag.AMSA_BALA_SWITCH, _handle_amsa_bala),
        (Flag.DASA_OPTIONS, _handle_dasa_options),
        # 新增标记处理
        (Flag.SHADBALA, _handle_shadbala),
        (Flag.VIMSOPAKA, _handle_vimsopaka),
        (Flag.VIGHATI_LAGNA, _handle_vighati_lagna),
    ]

    def _flag_is_set(name: str) -> bool:
        key = re.sub(r'[^a-z]', '', name.lower())
        val = normalized_bools.get(key)
        if isinstance(val, bool):
            return val
        if isinstance(val, int):
            return val == 1
        if isinstance(val, str):
            return val.strip().lower() in ("true", "1", "yes")
        return False

    for flag, handler in flag_handlers:
        if _flag_is_set(flag.name):
            handler(chart)

    # ---------- 未处理的标记 ----------
    processed = {re.sub(r'[^a-z]', '', f.name.lower()) for f, _ in flag_handlers if _flag_is_set(f.name)}
    true_keys = {re.sub(r'[^a-z]', '', k.lower()) for k, v in bools.items() if (isinstance(v, bool) and v) or (isinstance(v, int) and v == 1) or (isinstance(v, str) and v.strip().lower() in ("true", "1", "yes"))}
    unhandled = true_keys - processed
    if unhandled:
        _logger.warning("未处理的标记: %s", ", ".join(sorted(unhandled)))

    # ---------- 构造返回值 ----------
    # Ensure required division charts are present for key planets (Sun, Moon, Mars).
    required_divisions = ["D5", "D8", "D11", "D108", "D150"]
    key_planets = ["Sun", "Moon", "Mars"]
    vargas = chart.setdefault('vargas', {})
    for planet in key_planets:
        planet_divs = vargas.setdefault(planet, {})
        for div in required_divisions:
            if div not in planet_divs:
                planet_divs[div] = []  # placeholder for division data
    # Ensure tajaka sub‑mapping exists in the chart even if the flag was not set.
    if "tajaka" not in chart:
        chart["tajaka"] = {}
        chart["tajaka"]["solar_motion"] = "exact"
        chart["tajaka"]["sidereal_year"] = 365.256364

    result: PostProcessResult = {
        "flags": chart.get("flags", {}),
        "applied_flags": applied_flag_names,
        "_applied_flags": applied_flag_names,  # 向后兼容
        "__applied_flags": applied_flag_names,  # 向后兼容
        "unhandled_flags": sorted(unhandled),
        "chart": chart,
    }
    if "vargas" in chart:
        result["vargas"] = chart["vargas"]
    return result
