# -*- coding: utf-8 -*-
"""Swiss Ephemeris 数据选择、后端核验与 JHora 8 时间兼容。

PySwissEph 在找不到 ``.se1`` 文件时会静默回退到 Moshier。本模块把该行为
显式化：普通运行记录回退状态，正式验收可要求高精度后端并立即报错。
"""

from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_PROJECT_EPHEMERIS_DIR = Path(__file__).resolve().parents[1] / "ephe"
_REQUIRED_1800_FILES = ("sepl_18.se1", "semo_18.se1")
_J2000 = 2451545.0
# Swiss Ephemeris 2.02 (2015-08，3fd04da7) 的年初 ΔT，单位为秒。
# 每行十年，从 1800 到 2019。末四个值是当年的预报，不用今天的实测值替代。
_DELTA_T_START = 1800
_DELTA_T_SECONDS = (
    13.70, 13.40, 13.10, 12.90, 12.70, 12.60, 12.50, 12.50, 12.50, 12.50,
    12.50, 12.50, 12.50, 12.50, 12.50, 12.50, 12.50, 12.40, 12.30, 12.20,
    12.00, 11.70, 11.40, 11.10, 10.60, 10.20, 9.60, 9.10, 8.60, 8.00,
    7.50, 7.00, 6.60, 6.30, 6.00, 5.80, 5.70, 5.60, 5.60, 5.60,
    5.70, 5.80, 5.90, 6.10, 6.20, 6.30, 6.50, 6.60, 6.80, 6.90,
    7.10, 7.20, 7.30, 7.40, 7.50, 7.60, 7.70, 7.70, 7.80, 7.80,
    7.88, 7.82, 7.54, 6.97, 6.40, 6.02, 5.41, 4.10, 2.92, 1.82,
    1.61, 0.10, -1.02, -1.28, -2.69, -3.24, -3.64, -4.54, -4.71, -5.11,
    -5.40, -5.42, -5.20, -5.46, -5.46, -5.79, -5.63, -5.64, -5.80, -5.66,
    -5.87, -6.01, -6.19, -6.64, -6.44, -6.47, -6.09, -5.76, -4.66, -3.74,
    -2.72, -1.54, -0.02, 1.24, 2.64, 3.86, 5.37, 6.14, 7.75, 9.13,
    10.46, 11.53, 13.36, 14.65, 16.01, 17.20, 18.24, 19.06, 20.25, 20.95,
    21.16, 22.25, 22.41, 23.03, 23.49, 23.62, 23.86, 24.49, 24.34, 24.08,
    24.02, 24.00, 23.87, 23.95, 23.86, 23.93, 23.73, 23.92, 23.96, 24.02,
    24.33, 24.83, 25.30, 25.70, 26.24, 26.77, 27.28, 27.78, 28.25, 28.71,
    29.15, 29.57, 29.97, 30.36, 30.72, 31.07, 31.35, 31.68, 32.18, 32.68,
    33.15, 33.59, 34.00, 34.47, 35.03, 35.73, 36.54, 37.43, 38.29, 39.20,
    40.18, 41.17, 42.23, 43.37, 44.49, 45.48, 46.46, 47.52, 48.53, 49.59,
    50.54, 51.38, 52.17, 52.96, 53.79, 54.34, 54.87, 55.32, 55.82, 56.30,
    56.86, 57.57, 58.31, 59.12, 59.98, 60.78, 61.63, 62.30, 62.97, 63.47,
    63.83, 64.09, 64.30, 64.47, 64.57, 64.69, 64.85, 65.15, 65.46, 65.78,
    66.07, 66.32, 66.60, 66.907, 67.281, 67.644, 68.01, 68.50, 69.00, 69.50,
)
_DELTA_T_END = _DELTA_T_START + len(_DELTA_T_SECONDS) - 1


class EphemerisConfigurationError(RuntimeError):
    """星历目录、数据文件或实际计算后端不满足配置要求。"""


@dataclass(frozen=True)
class EphemerisState:
    """需要在一次排盘结束后恢复的进程级 Swiss 状态。"""

    delta_t_overridden: bool = False


def _historical_delta_t(year: float) -> float:
    """年表内按 Bessel 公式插值至四阶，缺邻点时只用可计算的阶次。"""
    values = _DELTA_T_SECONDS
    i = int(year) - _DELTA_T_START
    t = year % 1
    result = values[i]
    if t:
        result += t * (values[i + 1] - values[i])
    if 1 <= i < len(values) - 2:
        differences = [
            values[k + 1] - values[k] if 0 <= k < len(values) - 1 else 0.0
            for k in range(i - 2, i + 3)
        ]
        second = [b - a for a, b in zip(differences, differences[1:])]
        cubic = second[2] - second[1]
        product = t * (t - 1)
        result += product * (second[1] + second[2]) / 4
        result += product * (t - 0.5) * cubic / 6
        if i >= 2:
            fourth = second[0] - second[1] - second[2] + second[3]
            result += product * (t + 1) * (t - 2) * fourth / 48
    if year < 1955:
        # 旧表基于 -26，DE431 的月球潮汐加速度为 -25.80。
        result -= 0.000091 * 0.20 * (year - 1955) ** 2
    return result


def jhora8_delta_t_seconds(jd_utc: float) -> float:
    """复现旧版年表及表末连续过渡的预测公式。"""
    year = 2000.0 + (float(jd_utc) - _J2000) / 365.2425
    if _DELTA_T_START <= year <= _DELTA_T_END:
        return _historical_delta_t(year)
    value = -20 + 0.0031 * (year - 1820) ** 2
    if _DELTA_T_END < year < _DELTA_T_END + 100:
        end_value = -20 + 0.0031 * (_DELTA_T_END - 1820) ** 2
        value += (_DELTA_T_SECONDS[-1] - end_value) * (1 - (year - _DELTA_T_END) / 100)
    return value


def jhora8_delta_t_override(jd_utc: float) -> float | None:
    """兼容表之前继续使用运行库的历史模型。"""
    if jd_utc < _J2000 + (_DELTA_T_START - 2000) * 365.2425:
        return None
    return jhora8_delta_t_seconds(jd_utc)


def jhora8_pushya(swe: Any, jd_utc: float, ephemeris_path: str) -> float:
    """用旧星表中 δ Cancri 的自行和视差计算 True Pushya 岁差。"""
    catalog = Path(__file__).with_name("data")
    flags = swe.FLG_SWIEPH | swe.FLG_NONUT | swe.FLG_TRUEPOS
    # 当前库内置的 deCnc 会优先于同名星表记录，按专用别名查找。
    try:
        swe.set_ephe_path(os.pathsep.join((str(catalog), ephemeris_path)))
        coords, _, _ = swe.fixstar_ut("JHora8Asellus", jd_utc, flags)
        return (coords[0] - 106.0) % 360.0
    finally:
        swe.set_ephe_path(ephemeris_path)


def align_jhora8_lunar_positions(
    swe: Any, jd_utc: float, ayanamsa: float, longitudes: dict[str, float],
    *, true_nodes: bool,
) -> None:
    """还原 Swiss 2.02 读取月球星历时使用的 J2000 黄赤交角。"""
    flags = swe.FLG_SWIEPH | swe.FLG_TRUEPOS | swe.FLG_NONUT | swe.FLG_SPEED
    moon, _ = swe.calc_ut(jd_utc, swe.MOON, flags)
    # 2.10 解码时用星历生成器的 0.409092804 rad，2.02 用 84381.406″。
    tilt = math.degrees(0.409092804) - 84381.406 / 3600
    # 解码差异发生在 J2000，直接旋转当日黄经会把岁差也带入月宿余量。
    epoch_moon = swe.calc_ut(jd_utc, swe.MOON, flags | swe.FLG_J2000)[0]
    rotated = swe.cotrans(epoch_moon[:3], tilt)
    longitudes["Moon"] = (moon[0] + rotated[0] - epoch_moon[0] - ayanamsa) % 360
    if true_nodes:
        # 由黄纬与 dβ/dλ 求瞬时轨道面倾角，旋转其法向量。平均交点不适用。
        latitude = math.radians(moon[1])
        slope = moon[4] / moon[3] / math.cos(latitude) ** 2
        inclination = math.degrees(math.atan(math.hypot(math.tan(latitude), slope)))
        # 用同一月球方向把转轴移回 J2000。直接绕当日春分点旋转会在
        # 节点的低轨道倾角下放大误差，影响交点及 Bhrigu Bindu 的末位。
        precession = moon[0] - epoch_moon[0]
        normal = (
            (longitudes["Rahu"] + ayanamsa - precession - 90) % 360,
            90 - inclination, 1,
        )
        node = (swe.cotrans(normal, tilt)[0] + precession + 90 - ayanamsa) % 360
        longitudes["Rahu"] = node
        longitudes["Ketu"] = (node + 180) % 360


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

    delta_t_seconds = (
        jhora8_delta_t_override(jd_utc) if compatibility_name == "JHORA_8" else None
    )
    delta_t_overridden = delta_t_seconds is not None
    if delta_t_seconds is not None:
        swe.set_delta_t_userdef(delta_t_seconds / 86400.0)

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
