'''jhora_config.py
===================
模块说明
--------
本模块负责将 `config/jhora.ini` 中的所有键值统一映射为 Python 可直接使用的对象。
相较于 `config.py`，本文件提供 **枚举映射**（Enum）以及 **统一的访问接口**，便于在
VedicAstroEngineLite 与 PyJHora 两套实现中共享同一份配置信息。

实现原则
~~~~~~~~
- 使用中文注释，遵循《代码整洁之道》
- 完整的错误处理与日志打印（遵循项目日志约定）
- 对布尔、枚举、数值、字符串四类配置统一返回 ``ConfigResult``
- 为常用的枚举键提供 ``Enum`` 类型，确保类型安全

使用示例
~~~~~~~~
>>> from jhora_replication.jhora_config import get_config
>>> cfg = get_config()
>>> cfg.enums['HouseTypeWanted']
HouseTypeWanted.EQUAL
'''

import logging
import os
from pathlib import Path
from configparser import ConfigParser
from typing import Dict, Any
from enum import Enum

# ---------------------------------------------------------------------------
# 日志配置（复用 config.py 的日志风格）
# ---------------------------------------------------------------------------
_logger = logging.getLogger(__name__)
if not _logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s')
    handler.setFormatter(formatter)
    _logger.addHandler(handler)
_logger.propagate = False
_logger.setLevel(os.getenv('JHORA_LOG_LEVEL', 'WARNING').upper())

# ---------------------------------------------------------------------------
# 枚举定义（仅列出文档中出现的枚举键）
# ---------------------------------------------------------------------------
class HouseTypeWanted(Enum):
    """JHora 8.0 ``HouseTypeWanted`` 宫位系统编号。"""

    EACH_RASI = 0
    EQUAL = 1
    NAKSHATRA_PADA_EQUAL = 2
    PORPHYRY_SRIPATHI = 3
    PLACIDUS = 4
    KOCH = 5
    REGIOMONTANUS = 6
    CAMPANUS = 7
    AXIAL_ROTATION = 8
    POLICH_PAGE_TOPOCENTRIC = 9
    ALCABITIUS = 10
    SRI_SURYA_SIDDHANTA = 11

class HouseCuspsInMiddle(Enum):
    """宫主位是否位于宫中间
    1 表示是，0 表示否
    """
    TRUE = 1
    FALSE = 0

# YearDefinition 与 YearLength 成对出现，使用同一枚举来表达定义编号
class YearDefinition(Enum):
    """年份定义编号（0‑41）对应的内部代号
    这里保留原始整数值，方便直接比较
    """
    V0 = 0
    V1 = 1
    V2 = 2
    V3 = 3
    V4 = 4
    V5 = 5
    V6 = 6
    V7 = 7
    V8 = 8
    V9 = 9
    V10 = 10
    V11 = 11
    V12 = 12
    V13 = 13
    V14 = 14
    V15 = 15
    V16 = 16
    V17 = 17
    V18 = 18
    V19 = 19
    V20 = 20
    V21 = 21
    V22 = 22
    V23 = 23
    V24 = 24
    V25 = 25
    V26 = 26
    V27 = 27
    V28 = 28
    V29 = 29
    V30 = 30
    V31 = 31
    V32 = 32
    V33 = 33
    V34 = 34
    V35 = 35
    V36 = 36
    V37 = 37
    V38 = 38
    V39 = 39
    V40 = 40
    V41 = 41

# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
def _to_bool(value: str) -> bool:
    """将字符串安全转换为布尔值"""
    lowered = value.strip().lower()
    if lowered in {"true", "yes", "1"}:
        return True
    if lowered in {"false", "no", "0"}:
        return False
    raise ValueError(f"无法将 '{value}' 解析为布尔值")

def _load_ini(path: Path) -> ConfigParser:
    """读取 INI 文件并返回 ``ConfigParser`` 实例
    提供统一的错误信息，以便上层捕获
    """
    # JHora 原生 INI 含有重复键，后出现的值为有效配置。
    parser = ConfigParser(strict=False)
    parser.optionxform = str
    try:
        parser.read(path, encoding="utf-8")
    except Exception as e:
        _logger.error("读取配置文件 %s 时出错: %s", path, e)
        raise
    return parser

# ---------------------------------------------------------------------------
# 主入口函数
# ---------------------------------------------------------------------------
def get_config(ini_path: str | Path | None = None):
    """加载并返回完整的配置信息

    参数
    ----
    ini_path: 可选的 INI 文件路径，若为 ``None`` 则使用默认路径
        ``默认路径 = 项目根目录/config/jhora.ini``

    返回值
    -------
    ConfigResult: 包含四类字典 ``bools``, ``enums``, ``numeric``, ``strings``
    """
    # 解析路径（复用 config.py 中的逻辑）
    from .config import _resolve_path, _convert
    path = _resolve_path(ini_path)
    _logger.debug("加载 JHora 配置文件: %s", path)
    parser = _load_ini(path)

    bools: Dict[str, Any] = {}
    enums: Dict[str, Any] = {}
    numeric: Dict[str, Any] = {}
    strings: Dict[str, Any] = {}

    # 遍历所有段落的键值对
    for section in parser.sections():
        for raw_key, raw_val in parser.items(section):
            key = raw_key.strip()
            val = raw_val.strip()
            try:
                # 先判断是否属于布尔键
                if key in {"DivLongFromEndToo", "Use1DegInD30ForDivLong",
                           "MandiInSaturnPortion", "GulikaInSaturnPortion",
                           "TrueTajaka"}:
                    bools[key] = _to_bool(val)
                    continue
                # 枚举键的特殊处理
                if key == "HouseTypeWanted":
                    enums[key] = HouseTypeWanted(int(val))
                    continue
                if key == "HouseCuspsInMiddle":
                    enums[key] = HouseCuspsInMiddle(int(val))
                    continue
                if key.startswith("YearDefinition"):
                    # 形如 YearDefinition=0 3，取首个整数
                    num = int(val.split()[0])
                    enums[key] = YearDefinition(num)
                    continue
                # 其余键使用通用转换
                converted = _convert(val)
                if isinstance(converted, bool):
                    bools[key] = converted
                elif isinstance(converted, (int, float, )):
                    numeric[key] = converted
                elif isinstance(converted, (str, )):
                    strings[key] = converted
                else:
                    # 退化为字符串保存
                    strings[key] = val
            except Exception as exc:
                _logger.warning("键 %s 的值 %s 解析异常: %s，作为原始字符串保留", key, val, exc)
                strings[key] = val

    # 将结果包装为 ConfigResult，保持与 config.py 接口一致
    from .config import ConfigResult
    result = ConfigResult(bools=bools, enums=enums, numeric=numeric, strings=strings)
    return result

# ---------------------------------------------------------------------------
# 简单的自测入口（仅在直接执行此文件时运行）
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    cfg = get_config()
    print("布尔配置:")
    print(cfg.bools)
    print("枚举配置:")
    print(cfg.enums)
    print("数值配置（示例）:", {k: v for k, v in cfg.numeric.items() if isinstance(v, (int, float)) and k.startswith('YearLength')})
