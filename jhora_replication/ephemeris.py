# -*- coding: utf-8 -*-
"""Swiss Ephemeris 数据选择、后端核验与 JHora 8 时间兼容。

PySwissEph 在找不到 ``.se1`` 文件时会静默回退到 Moshier。本模块把该行为
显式化：普通运行记录回退状态，正式验收可要求高精度后端并立即报错。
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_PROJECT_EPHEMERIS_DIR = Path(__file__).resolve().parents[1] / "配置" / "ephe"
_REQUIRED_1800_FILES = ("sepl_18.se1", "semo_18.se1")
_J2000 = 2451545.0
_JHORA8_DELTA_T_TABLE_END_YEAR = 2019.0
# JHora 8 / Swiss 2.02.01 随附旧预测表在 2019 年末的兼容节点。
# 它只用于明确请求的 JHORA_8 模式，不替换现代 Swiss 默认 Delta-T。
_JHORA8_DELTA_T_LAST_SECONDS = 69.39
# UTC Ayanamsa 锚定后，JHora 8 / Swiss 2.02 基线仍比旧过渡公式
# 高约 0.094 秒。该版本级修正仅在显式 JHORA_8 模式、2019 年后生效。
_JHORA8_DELTA_T_COMPATIBILITY_SECONDS = 0.094


class EphemerisConfigurationError(RuntimeError):
    """星历目录、数据文件或实际计算后端不满足配置要求。"""


@dataclass(frozen=True)
class EphemerisState:
    """需要在一次排盘结束后恢复的进程级 Swiss 状态。"""

    delta_t_overridden: bool = False


def jhora8_delta_t_seconds(jd_utc: float) -> float:
    """返回 JHora 8 旧 Swiss 过渡公式在 2019 年后的 Delta-T 秒数。

    该公式按年份连续变化，不读取样本名称或参考输出。2019 年以前的样本由
    Swiss 已观测表处理；调用方只在年份大于 2019 时启用本函数。
    """
    year = 2000.0 + (float(jd_utc) - _J2000) / 365.25
    b = 0.01 * (year - 1820.0)
    value = -20.0 + 31.0 * b * b
    if year <= _JHORA8_DELTA_T_TABLE_END_YEAR + 100.0:
        end_b = 0.01 * (_JHORA8_DELTA_T_TABLE_END_YEAR - 1820.0)
        formula_at_end = -20.0 + 31.0 * end_b * end_b
        difference = formula_at_end - _JHORA8_DELTA_T_LAST_SECONDS
        value += difference * (
            year - (_JHORA8_DELTA_T_TABLE_END_YEAR + 100.0)
        ) * 0.01
    return value + _JHORA8_DELTA_T_COMPATIBILITY_SECONDS


def _has_required_files(path: Path) -> bool:
    return all((path / name).is_file() and (path / name).stat().st_size > 0 for name in _REQUIRED_1800_FILES)


def _missing_required_files(path: Path) -> list[str]:
    return [
        name
        for name in _REQUIRED_1800_FILES
        if not (path / name).is_file() or (path / name).stat().st_size <= 0
    ]


def _data_release(path: Path) -> str:
    """从数据文件头识别 JPL 基线，无法可靠识别时返回 ``UNKNOWN``。"""
    releases: list[str] = []
    for name in _REQUIRED_1800_FILES:
        try:
            with (path / name).open("rb") as stream:
                header = stream.read(512)
        except OSError:
            logger.warning("无法读取星历文件头: %s", path / name, exc_info=True)
            return "UNKNOWN"
        release = next(
            (value for value in ("DE431", "DE441") if value.encode() in header),
            None,
        )
        if release is None:
            return "UNKNOWN"
        releases.append(release)
    return releases[0] if len(set(releases)) == 1 else "MIXED"


def _select_path(
    explicit_path: Path | str | None,
    fallback_path: Path | str,
) -> tuple[Path, bool, str]:
    """按显式参数、环境变量、项目本地目录、依赖回退目录选择路径。"""
    if explicit_path is not None:
        return Path(explicit_path).expanduser().resolve(), True, "explicit"

    environment_path = os.environ.get("JHORA_EPHE_PATH")
    if environment_path:
        return Path(environment_path).expanduser().resolve(), True, "environment"

    if _has_required_files(_PROJECT_EPHEMERIS_DIR):
        return _PROJECT_EPHEMERIS_DIR.resolve(), True, "project"

    return Path(fallback_path).expanduser().resolve(), False, "dependency_fallback"


def _backend_name(swe: Any, result_flags: int) -> str:
    if result_flags & int(swe.FLG_MOSEPH):
        return "MOSEPH"
    if result_flags & int(swe.FLG_JPLEPH):
        return "JPLEPH"
    if result_flags & int(swe.FLG_SWIEPH):
        return "SWIEPH"
    return "UNKNOWN"


def configure_ephemeris(
    swe: Any,
    drik: Any,
    *,
    jd_utc: float,
    true_nodes: bool,
    explicit_path: Path | str | None,
    fallback_path: Path | str,
    strict: bool,
    compatibility: str,
) -> tuple[dict[str, Any], EphemerisState]:
    """配置一次排盘使用的星历，并返回可复现元数据与恢复状态。"""
    selected_path, managed_path, path_source = _select_path(
        explicit_path,
        fallback_path,
    )
    if managed_path:
        missing = _missing_required_files(selected_path)
        if missing:
            missing_text = ", ".join(missing)
            raise EphemerisConfigurationError(
                f"星历目录 {selected_path} 缺少或包含空文件: {missing_text}"
            )
    elif strict:
        raise EphemerisConfigurationError(
            "正式模式未找到高精度 Swiss Ephemeris 数据；请设置 JHORA_EPHE_PATH"
        )

    swe.set_ephe_path(str(selected_path))

    compatibility_name = str(compatibility or "MODERN").strip().upper()
    if compatibility_name not in {"MODERN", "JHORA_8"}:
        raise EphemerisConfigurationError(
            f"不支持的星历兼容模式: {compatibility!r}"
        )

    delta_t_seconds: float | None = None
    delta_t_overridden = False
    year = 2000.0 + (float(jd_utc) - _J2000) / 365.25
    if compatibility_name == "JHORA_8" and year > _JHORA8_DELTA_T_TABLE_END_YEAR:
        delta_t_seconds = jhora8_delta_t_seconds(jd_utc)
        swe.set_delta_t_userdef(delta_t_seconds / 86400.0)
        delta_t_overridden = True

    try:
        moon_flags = int(swe.calc_ut(jd_utc, swe.MOON, drik.PLANET_FLAGS)[1])
        node_id = swe.TRUE_NODE if true_nodes else swe.MEAN_NODE
        node_flags = int(swe.calc_ut(jd_utc, node_id, drik.PLANET_FLAGS)[1])
    except Exception as exc:
        if delta_t_overridden:
            swe.set_delta_t_userdef(swe.DELTAT_AUTOMATIC)
        raise EphemerisConfigurationError("无法核验 Swiss Ephemeris 实际后端") from exc

    moon_backend = _backend_name(swe, moon_flags)
    node_backend = _backend_name(swe, node_flags)
    fallback_used = moon_backend == "MOSEPH" or (
        true_nodes and node_backend == "MOSEPH"
    )
    if fallback_used:
        message = (
            "Swiss Ephemeris 已回退到 Moshier；Moon/True Node 无法满足正式精度"
        )
        if strict:
            if delta_t_overridden:
                swe.set_delta_t_userdef(swe.DELTAT_AUTOMATIC)
            raise EphemerisConfigurationError(message)
        logger.warning(message)

    metadata = {
        "path": str(selected_path),
        "path_source": path_source,
        "data_release": _data_release(selected_path),
        "swiss_version": str(getattr(swe, "version", "unknown")),
        "moon_backend": moon_backend,
        "node_backend": node_backend,
        "fallback_used": fallback_used,
        "compatibility": compatibility_name,
        "delta_t_seconds": delta_t_seconds,
        "required_files": list(_REQUIRED_1800_FILES),
    }
    logger.info(
        "Swiss Ephemeris 已配置: source=%s data=%s moon=%s node=%s compatibility=%s",
        path_source,
        metadata["data_release"],
        moon_backend,
        node_backend,
        compatibility_name,
    )
    return metadata, EphemerisState(delta_t_overridden=delta_t_overridden)


def restore_ephemeris_state(swe: Any, state: EphemerisState) -> None:
    """恢复本次排盘覆盖的进程级 Delta-T 状态。"""
    if state.delta_t_overridden:
        swe.set_delta_t_userdef(swe.DELTAT_AUTOMATIC)
        logger.debug("已恢复 Swiss Ephemeris 自动 Delta-T 模式")
