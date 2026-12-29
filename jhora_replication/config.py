"""jhora_replication.config
================================
模块说明
--------
此模块负责读取项目根目录下的 ``config/jhora.ini`` 配置文件，并将配置解析为结构化的 ``ConfigResult`` 对象。

主要职责包括：

* 根据给定或默认路径读取 INI 文件。
* 将布尔、枚举和数值型配置分别收集到 ``bools``、``enums``、``numeric`` 三个字典中。
* 为缺失的配置段落提供明确的警告或默认值。
* 在出现文件缺失、解析错误或类型转换错误时抛出统一的 ``ConfigLoadError``，并记录完整的堆栈信息。

日志级别默认设为 ``WARNING``，可以通过环境变量 ``JHORA_LOG_LEVEL`` 或 ``load_config`` 参数 ``log_level`` 动态调整。
"""

import configparser
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, Union, Set
from decimal import Decimal, InvalidOperation

# 默认配置文件路径，位于项目根目录的 ``config/jhora.ini``
DEFAULT_CONFIG_PATH: Path = Path(__file__).parents[1] / "config" / "jhora.ini"

# ---------------------------------------------------------------------------
# 日志配置（模块首次导入时执行）
# ---------------------------------------------------------------------------
_logger = logging.getLogger(__name__)
def _init_logger(log_level: str | int | None = None) -> logging.Logger:
    """Initialize and configure the module logger.

    This function is idempotent – it only adds a ``StreamHandler`` if the logger
    has no handlers attached.  It can be called repeatedly without creating
    duplicate handlers, which avoids the repeated‑configuration problem when the
    module is imported from many places.
    """
    logger = logging.getLogger(__name__)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.propagate = False
    level = log_level or os.getenv('JHORA_LOG_LEVEL', 'WARNING').upper()
    logger.setLevel(getattr(logging, str(level).upper(), logging.WARNING))
    return logger

# Initialize the logger for this module at import time.  Subsequent imports will
# reuse the same logger without adding additional handlers.
_logger = _init_logger()

# ---------------------------------------------------------------------------
# 公共常量（遵循《代码整洁之道》命名规范）
# ---------------------------------------------------------------------------
from typing import Final

BOOL_KEYS: Final[frozenset[str]] = frozenset({
    "DivLongFromEndToo",
    "Use1DegInD30ForDivLong",
    "MandiInSaturnPortion",
    "GulikaInSaturnPortion",
    "TrueTajaka",
})
# Required keys now include both boolean and enum keys for future extensibility
REQUIRED_KEYS: Final[Set[str]] = BOOL_KEYS.union({"HouseTypeWanted", "HouseCuspsInMiddle"})

ENUM_KEYS: Final[frozenset[str]] = frozenset({"HouseTypeWanted", "HouseCuspsInMiddle"})

# 映射：小写键名 -> 原始键名
_BOOL_KEY_MAP: Dict[str, str] = {k.lower(): k for k in BOOL_KEYS}
_ENUM_KEY_MAP: Dict[str, str] = {k.lower(): k for k in ENUM_KEYS}

__all__ = ["DEFAULT_CONFIG_PATH", "load_config", "ConfigResult", "ConfigLoadError"]

# ---------------------------------------------------------------------------
# 异常定义
# ---------------------------------------------------------------------------
class ConfigLoadError(RuntimeError):
    """在加载配置文件时抛出的统一异常。

    包装底层异常，使调用方能够统一捕获并获得易读的错误信息。
    """
    pass

# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------
@dataclass
class ConfigResult:
    """结构化的配置返回对象，包含布尔、枚举、数值和字符串配置。"""

    bools: Dict[str, Any] = field(default_factory=dict)
    enums: Dict[str, Any] = field(default_factory=dict)
    numeric: Dict[str, Any] = field(default_factory=dict)
    strings: Dict[str, Any] = field(default_factory=dict)
    def __getitem__(self, key: str) -> Any:
        """Allow dict‑style access, e.g. config['enums'].

        Parameters
        ----------
        key: str
            The attribute name to retrieve.

        Returns
        -------
        Any
            The attribute value if it exists.

        Raises
        ------
        KeyError
            If ``key`` is not a string or the attribute does not exist.
        """
        if not isinstance(key, str):
            raise KeyError(f"Invalid config attribute: {key!r}")
        if hasattr(self, key):
            return getattr(self, key)
        raise KeyError(f"Invalid config attribute: {key!r}")

    def __repr__(self) -> str:
        """Return a developer‑friendly representation of the config result using ``repr`` for each attribute.

        This provides an unambiguous debugging view of the stored dictionaries.
        """
        return (
            f"ConfigResult(bools={repr(self.bools)}, "
            f"enums={repr(self.enums)}, "
            f"numeric={repr(self.numeric)}, "
            f"strings={repr(self.strings)})"
        )

# ---------------------------------------------------------------------------
# 内部帮助函数
# ---------------------------------------------------------------------------
def _resolve_path(custom_path: Union[str, Path, None]) -> Path:
    """Parse the provided configuration file path.

    Args:
        custom_path: Optional path supplied by the caller. It may be a string,
            :class:`~pathlib.Path`, or ``None``.

    Returns:
        A :class:`~pathlib.Path` object representing an absolute, fully resolved path.

    Raises:
        :class:`OSError`: Propagate any OS‑level errors raised by ``Path`` operations.
    """
    # Environment variable overrides default when no custom_path provided
    if custom_path is None:
        env_path = os.getenv('JHORA_CONFIG_PATH')
        if env_path:
            return Path(env_path).expanduser().resolve()
    path = Path(custom_path) if custom_path is not None else DEFAULT_CONFIG_PATH
    return path.expanduser().resolve()

def _convert(value: str) -> Union[bool, int, Decimal, str]:
    """将字符串值转换为相应的 Python 类型。

    参数
+------
+    value: ``str``
+        待转换的原始字符串。
+
    返回值
+------
+    Union[bool, int, float, Decimal, str]
+        根据内容返回 ``bool``、``int``、``float``、``Decimal``，或在无法解析时返回原始字符串。
+
    异常
+------
+    本函数不抛出异常，所有解析错误都会回退为返回原始字符串。
+
    转换规则
+    --------
+    - ``"true"``, ``"false"``, ``"1"``, ``"0"`` → ``bool``
+    - 能被 ``int`` 解析的 → ``int``
+    - 能被 ``Decimal`` 解析且包含小数点的 → ``Decimal``（高精度数值）
+    - 其余尝试 ``float`` → ``float``
+    - 仍无法解析 → 原始字符串
+    """
    # 首先尝试解析为整数，以免 "0" 被误判为布尔值
    try:
        return int(value)
    except ValueError:
        pass
    # 然后尝试使用 Decimal 获取高精度浮点数
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError):
        pass
    # 布尔值判断（在数值解析失败后进行）
    low = value.strip().lower()
    if low in ("true", "false", "yes", "no", "1", "0"):
        return low in ("true", "yes", "1")
    # 最后尝试普通 float（更宽松的解析）
    try:
        return float(value)
    except ValueError:
        return value

# ---------------------------------------------------------------------------
# 主函数
# ---------------------------------------------------------------------------
def load_config(
    ini_path: Union[str, Path, None] = None,
    *,
    log_level: Union[int, str, None] = None,
    encoding: str = "utf-8",
) -> ConfigResult:
    """读取 ``jhora.ini`` 并返回结构化的 ``ConfigResult`` 对象。

    参数
    ----
    ini_path: 可选的配置文件路径。若 ``None`` 使用默认路径 ``DEFAULT_CONFIG_PATH``。
    log_level: 可选的日志级别（如 ``"DEBUG"`` 或 ``logging.DEBUG``），用于临时覆盖默认日志级别。
    encoding: 读取配置文件时使用的字符编码，默认 ``utf-8``。若文件使用其他编码，将抛出 ``UnicodeDecodeError`` 并包装为 ``ConfigLoadError``。
    """
    # 保存原始日志级别，使用上下文管理器式恢复，以免全局修改影响其他调用
    original_level = _logger.level
    if log_level is not None:
        if isinstance(log_level, int):
            level = log_level
        else:
            level = getattr(logging, str(log_level).upper(), None)
        if level is None:
            raise ConfigLoadError(f"Invalid log_level {log_level}") from None
        _logger.setLevel(level)
    try:
        config_path = _resolve_path(ini_path)
        if not config_path.is_file():
            _logger.error("配置文件未找到: %s", config_path)
            raise ConfigLoadError(f"Configuration file not found: {config_path}")
        parser = configparser.ConfigParser(strict=False)
        parser.optionxform = str  # 保持键名大小写
        try:
            text = config_path.read_text(encoding=encoding)
            parser.read_string(text, source=str(config_path))
            # 原版按大运系统重复写入 YearDefinition，ConfigParser 只保留末行。
            # 当前各系统共用回归时钟，避免把混合年制静默解释为最后一种。
            years = set()
            calculation = False
            for line in text.splitlines():
                if line.lstrip().startswith("["):
                    calculation = line.strip().startswith("[CalculationPreferences]")
                if not calculation:
                    continue
                key, _, value = line.partition("=")
                if key.strip() == "YearDefinition":
                    years.add(value.split()[-1] if value.strip() else "")
            if len(years) > 1:
                raise ConfigLoadError("尚不支持同一 INI 混用多种 YearDefinition")
            _logger.debug("成功读取配置文件 %s", config_path)
        except UnicodeDecodeError as exc:
            _logger.exception("读取配置文件时出现编码错误: %s", exc)
            raise ConfigLoadError("Failed to decode配置文件; 检查文件编码") from exc
        except configparser.Error as exc:  # pragma: no cover
            _logger.exception("读取配置文件时出现解析错误: %s", exc)
            raise ConfigLoadError("Failed to parse configuration file") from exc
        except OSError as exc:  # pragma: no cover
            _logger.exception("读取配置文件时出现 I/O 错误: %s", exc)
            raise ConfigLoadError("Failed to read configuration file due to I/O error") from exc

        result = ConfigResult()
        # ---------------------------------------------------------------
        # 解析 CalculationPreferences
        # ---------------------------------------------------------------
        if "CalculationPreferences" in parser:
            for raw_key, raw_val in parser["CalculationPreferences"].items():
                # 使用大小写不敏感的键匹配
                low_key = raw_key.lower()
                if low_key in _BOOL_KEY_MAP:
                    orig_key = _BOOL_KEY_MAP[low_key]
                    conv = _convert(raw_val)
                    result.bools[orig_key] = conv
                    _logger.debug("布尔配置 %s=%s", orig_key, result.bools[orig_key])
                    continue
                if low_key in _ENUM_KEY_MAP:
                    orig_key = _ENUM_KEY_MAP[low_key]
                    try:
                        enum_val = int(raw_val)
                    except ValueError:
                        enum_val = _convert(raw_val)
                    result.enums[orig_key] = enum_val
                    _logger.debug("枚举配置 %s=%s", orig_key, enum_val)
                    continue
                # 对于数值和字符串键，保持原始大小写键名
                orig_key = raw_key
                converted = _convert(raw_val)
                if isinstance(converted, (int, float, Decimal)) and not isinstance(converted, bool):
                    result.numeric[orig_key] = converted
                    _logger.debug("数值配置 %s=%s", orig_key, converted)
                else:
                    result.strings[orig_key] = converted
                    _logger.debug("字符串配置 %s=%s", orig_key, converted)
        else:
            _logger.warning("配置文件中缺少 [CalculationPreferences] 部分")
        # ---------------------------------------------------------------
        # 处理可选的其他章节（提供提示或默认值）
        # ---------------------------------------------------------------
        if "DisplayPreferences" not in parser:
            _logger.info("未在配置中找到 [DisplayPreferences]，使用默认显示设置")
            result.strings["DisplayMode"] = "standard"
        if "CurrentState" not in parser:
            _logger.info("未在配置中找到 [CurrentState]，使用默认状态")
            result.strings["CurrentState"] = "unknown"
        # 检查必需键是否全部存在
        missing_keys = [key for key in REQUIRED_KEYS if key not in result.bools and key not in result.enums]
        if missing_keys:
            _logger.error("缺少必需的布尔配置键: %s, 在配置文件: %s", ", ".join(missing_keys), config_path)
            raise ConfigLoadError(f"Missing required configuration keys: {', '.join(missing_keys)}")
        return result
    finally:
        _logger.setLevel(original_level)
