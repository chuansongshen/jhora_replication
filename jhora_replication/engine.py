"""Engine orchestrator for Jagannatha Hora replication.

Provides the public function `generate_chart` which loads configuration,
validates input, calls the two astrology engines, merges their results,
applies JHora-specific post-processing, and returns the final chart
dictionary.
"""

from __future__ import annotations

import logging
import math
import os
from pathlib import Path
from . import postprocess
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from typing import TypedDict, Dict, Any, Callable

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
# The original implementation used ``logging.basicConfig`` at import time, which
# configures the *root* logger and may unintentionally affect other modules in
# the host application.  Instead we configure a dedicated logger for this module.
# If the logger already has handlers (e.g. the application set up logging), we
# respect that configuration.
logger = logging.getLogger(__name__)
if not logger.handlers:
    _env_level = os.getenv('JHORA_LOG_LEVEL', 'INFO').upper()
    _valid_levels = {name for name in logging._nameToLevel if isinstance(name, str)}
    _level = _env_level if _env_level in _valid_levels else 'INFO'
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s')
    )
    logger.addHandler(handler)
    logger.setLevel(_level)
    # Prevent messages from propagating to the root logger to avoid duplicate output.
    logger.propagate = False

# TypedDict for the chart return value (simplified representation).
class ChartDict(TypedDict, total=True):
    vedic: Dict[str, Any]
    pyjhora: Dict[str, Any]
    _applied_flags: list[str]

__all__ = ["generate_chart"]


def _solar_altitude_function(place: Any, swe_mod: Any, flags: int) -> Callable[[float], float]:
    geopos = (float(place.longitude), float(place.latitude), float(place.elevation))
    swe_mod.set_topo(*geopos)
    flags |= swe_mod.FLG_EQUATORIAL | swe_mod.FLG_TOPOCTR | swe_mod.FLG_TRUEPOS

    def altitude(jd_utc: float) -> float:
        equatorial = swe_mod.calc_ut(jd_utc, swe_mod.SUN, flags)[0]
        value = float(swe_mod.azalt(
            jd_utc, swe_mod.EQU2HOR, geopos, 0.0, 0.0, equatorial[:3],
        )[1])
        if not math.isfinite(value):
            raise ValueError("Swiss Ephemeris 返回无效太阳高度")
        return value

    return altitude


def _jhora8_solar_period(
    birth_jd: float, altitude: Callable[[float], float],
) -> tuple[float, float, float] | None:
    """返回出生前日出、其后日落、下一次日出的 UTC 儒略日。"""
    def crossing(start: float, direction: int) -> float | None:
        # Swiss 2.02 swecl.c 按两小时累加，返回第 20 次二分的中点。
        # 改变起点或继续二分会改变毫秒位，Vighati 每毫秒移动 0.3″。
        left = start
        height = direction * altitude(left)
        for _ in range(13):
            right = left + 1 / 12
            next_height = direction * altitude(right)
            if height < 0 <= next_height:
                for _ in range(20):
                    mid = (left + right) / 2
                    if direction * altitude(mid) < 0:
                        left = mid
                    else:
                        right = mid
                return mid
            left, height = right, next_height
        return None

    # 根据原版特殊上升点反推的搜索起点。先找下一次日出，再向前
    # 回溯一天半，使搜索区间包含出生前的日出，包括跨午夜的情形。
    following = crossing(birth_jd, 1)
    if following is None:
        return None
    previous = crossing(following - 1.5, 1)
    if previous is None or not previous <= birth_jd < following:
        return None
    sunset = crossing(previous, -1)
    if sunset is None or not previous < sunset < following:
        return None
    return previous, sunset, following


def _jhora_true_solar_event_seconds(
    target_date: Any,
    place: Any,
    *,
    swe_mod: Any,
    utils_mod: Any,
    drik_mod: Any,
    sunset: bool = False,
) -> float:
    """返回 JHora 真太阳中心过真实地平线的当地日内秒数。

    ``swe_rise_trans`` 只用于取得可靠初值。当前 Swiss/Python 组合不会在该
    接口中落实 ``FLG_TRUEPOS``，因此最终交点必须用真太阳的站心赤道坐标与
    真实高度直接求根。
    """
    jd_at_utc_midnight = utils_mod.gregorian_to_jd(
        drik_mod.Date(target_date.year, target_date.month, target_date.day)
    )
    _, latitude, longitude, timezone = place
    geopos = (float(longitude), float(latitude), float(place.elevation))
    local_midnight_utc_jd = jd_at_utc_midnight - float(timezone) / 24.0
    ephemeris_flags = int(drik_mod.PLANET_FLAGS) & int(
        swe_mod.FLG_JPLEPH | swe_mod.FLG_SWIEPH | swe_mod.FLG_MOSEPH
    )
    if ephemeris_flags == 0:
        ephemeris_flags = int(swe_mod.FLG_SWIEPH)

    try:
        rise_result = swe_mod.rise_trans(
            local_midnight_utc_jd,
            swe_mod.SUN,
            geopos=geopos,
            rsmi=(
                (swe_mod.CALC_SET if sunset else swe_mod.CALC_RISE)
                | swe_mod.BIT_DISC_CENTER
                | swe_mod.BIT_NO_REFRACTION
            ),
            flags=ephemeris_flags,
        )
        if int(rise_result[0]) < 0:
            raise ValueError("指定日期和地点没有可用的日出或日落")
        approximate_jd = float(rise_result[1][0])
        altitude = _solar_altitude_function(place, swe_mod, ephemeris_flags)

        def true_altitude(jd_utc: float) -> float:
            value = altitude(jd_utc)
            return -value if sunset else value

        half_window_seconds = 300.0
        lower_jd = approximate_jd - half_window_seconds / 86400.0
        upper_jd = approximate_jd + half_window_seconds / 86400.0
        lower_altitude = true_altitude(lower_jd)
        upper_altitude = true_altitude(upper_jd)
        for _ in range(5):
            if lower_altitude <= 0.0 < upper_altitude:
                break
            half_window_seconds *= 2.0
            lower_jd = approximate_jd - half_window_seconds / 86400.0
            upper_jd = approximate_jd + half_window_seconds / 86400.0
            lower_altitude = true_altitude(lower_jd)
            upper_altitude = true_altitude(upper_jd)
        else:
            raise ValueError("无法括住真太阳地平线交点")

        for _ in range(28):
            midpoint_jd = (lower_jd + upper_jd) / 2.0
            if true_altitude(midpoint_jd) < 0.0:
                lower_jd = midpoint_jd
            else:
                upper_jd = midpoint_jd
        event_jd = (lower_jd + upper_jd) / 2.0
    except Exception as exc:
        logger.exception(
            "真太阳过地平线计算失败: sunset=%s date=%s lat=%s lon=%s",
            sunset,
            target_date,
            latitude,
            longitude,
        )
        raise ValueError("无法计算 JHora 真太阳过地平线时刻") from exc

    seconds = (event_jd - local_midnight_utc_jd) * 86400.0
    logger.debug("真太阳过地平线: sunset=%s date=%s seconds=%.6f", sunset, target_date, seconds)
    return seconds


def _validate_birth_data(birth_data: Dict[str, Any]) -> float:
    """Validate birth data and return the UTC offset in hours at birth.

    The required keys are ``date``, ``time``, ``timezone``, ``lat`` and ``lon``.
    ``date`` and ``time`` must be ISO‑8601 strings; they are combined and parsed
    with :class:`datetime.datetime`. ``timezone`` accepts IANA names or hour offsets.
    ``lat`` and ``lon`` (and optional ``altitude``) must be numeric.
    Raises ``ValueError`` with a descriptive message on failure.
    """
    required_keys = ["date", "time", "timezone", "lat", "lon"]
    missing = [k for k in required_keys if k not in birth_data]
    if missing:
        logger.error("birth_data 缺少必需键: %s", missing)
        raise ValueError(f"Missing required birth_data key(s): {', '.join(missing)}")

    try:
        float(birth_data["lat"])
        float(birth_data["lon"])
    except (TypeError, ValueError) as exc:
        logger.exception("纬度或经度无法转换为浮点数")
        raise ValueError("Latitude and longitude must be numeric") from exc
    if "altitude" in birth_data:
        try:
            float(birth_data["altitude"])
        except (TypeError, ValueError) as exc:
            logger.exception("海拔高度无法转换为浮点数")
            raise ValueError("Altitude must be numeric") from exc
    if birth_data.get("ayanamsa") is not None:
        try:
            float(birth_data["ayanamsa"])
        except (TypeError, ValueError) as exc:
            logger.exception("岁差值无法转换为浮点数")
            raise ValueError("Ayanamsa must be numeric") from exc

    try:
        # Use dateutil.parser for broader ISO‑8601 support (including timezone offsets and milliseconds)
        from dateutil import parser as _date_parser
        local = _date_parser.isoparse(f"{birth_data['date']}T{birth_data['time']}")
    except ImportError as exc:
        logger.exception("dateutil 未安装，无法解析日期时间")
        raise ImportError("python-dateutil is required for parsing date and time") from exc
    except Exception as exc:
        logger.exception("date 或 time 不是有效的 ISO8601 格式")
        raise ValueError("date and time must be ISO8601 strings") from exc

    try:
        tz = birth_data["timezone"]
        if isinstance(tz, bool):
            raise ValueError(f"Invalid timezone value: {tz}")
        if isinstance(tz, (int, float)):
            zone = timezone(timedelta(hours=tz))
        else:
            zone = ZoneInfo(tz)
    except ZoneInfoNotFoundError as exc:
        logger.exception("无效的时区标识")
        raise ValueError(f"Invalid timezone identifier: {birth_data['timezone']}") from exc
    except Exception as exc:
        logger.exception("时区格式错误")
        raise ValueError(f"Invalid timezone value: {birth_data['timezone']}") from exc

    # 夏令时跳过的本地时刻无法往返 UTC。重叠时刻优先用显式偏移，否则取第一次。
    wall = local.replace(tzinfo=None)
    zoned = wall.replace(tzinfo=zone)
    if local.utcoffset() is not None and local.utcoffset() != zoned.utcoffset():
        zoned = zoned.replace(fold=1)
        if local.utcoffset() != zoned.utcoffset():
            raise ValueError("出生时间的 UTC 偏移与指定时区不一致")
    if zoned.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != wall:
        raise ValueError(f"指定时区不存在该本地时间: {local} {tz}")
    return zoned.utcoffset().total_seconds() / 3600.0


def _apply_postprocess(chart: Dict[str, Any], cfg: Any) -> Dict[str, Any]:
    """Delegate to the ``postprocess`` module for final adjustments.

    Guarantees a dictionary is returned even if the postprocess function
    unexpectedly returns ``None`` (defensive programming). Also catches any
    exception raised by ``apply_postprocess`` and falls back to returning the
    original ``chart`` unchanged, ensuring the generation pipeline does not
    break due to post‑processing errors.
    """
    try:
        result = postprocess.apply_postprocess(chart, cfg)
    except Exception as exc:
        logger.error("postprocess.apply_postprocess raised an exception; proceeding with original chart", exc_info=exc)
        return chart
    if result is None:
        logger.warning("postprocess.apply_postprocess returned None; using empty dict instead")
        return {}
    return result


def _call_vedic_engine(birth_data: Dict[str, Any], house_type: str | None = None) -> Dict[str, Any]:
    """Invoke ``vedic_astro_engine_lite``.

    Parameters
    ----------
    birth_data: dict
        Birth data passed to the engine.
    house_type: str or None, optional
        Optional house-system identifier understood by the external engine.

    Raises ``ImportError`` if the library cannot be imported and ``RuntimeError``
    if the call fails for any other reason.
    """
    logger.debug("Attempting to import vedic_astro_engine_lite for Vedic calculations.")
    try:
        from vedic_astro_engine_lite import calculate_chart  # type: ignore
    except ImportError:
        logger.info("vedic_astro_engine_lite 未安装，改用 jhora 计算结果")
        return {}
    logger.debug("Successfully imported vedic_astro_engine_lite.")
    try:
        if house_type:
            return calculate_chart(**birth_data, house_type=house_type)
        else:
            return calculate_chart(**birth_data)
    except Exception as exc:
        logger.exception("Error while calling VedicAstroEngineLite")
        raise RuntimeError("Failed to calculate chart with VedicAstroEngineLite") from exc



def _call_pyjhora(birth_data: Dict[str, Any], cfg: Any | None = None) -> Dict[str, Any]:
    """Invoke the installed PyJHora package exposed as ``jhora``.

    The package installed in this environment is imported as ``jhora`` rather
    than ``pyjhora``. It returns sign plus in-sign longitude, so this adapter
    exposes absolute longitudes that the rest of this project already expects.
    """
    try:
        import contextlib
        import io

        # PyJHora prints path diagnostics during import; keep library calls quiet.
        with contextlib.redirect_stdout(io.StringIO()):
            from jhora import const  # type: ignore
            from jhora import utils  # type: ignore
            from jhora.horoscope.chart import ashtakavarga, charts, strength as strength_mod  # type: ignore
            from jhora.horoscope.dhasa.graha import ashtottari  # type: ignore
            from jhora.panchanga import drik  # type: ignore
            import swisseph as swe  # type: ignore
    except ImportError:
        logger.exception("Unable to import jhora, proceeding with empty result")
        return {}
    from . import ephemeris as ephemeris_mod

    ephemeris_state: ephemeris_mod.EphemerisState | None = None
    ephemeris_metadata: Dict[str, Any] = {}
    traditional = birth_data.get("jhora_profile") == "traditional"
    try:
        date = datetime.fromisoformat(str(birth_data["date"])).date()
        time = datetime.fromisoformat(
            f"{birth_data['date']}T{birth_data['time']}"
        ).time()
        place = drik.Place(
            "birth_place",
            float(birth_data["lat"]),
            float(birth_data["lon"]),
            float(birth_data["timezone"]),
            float(birth_data.get("altitude", 0)),
        )
        jd = utils.julian_day_number(
            (date.year, date.month, date.day),
            (time.hour, time.minute, time.second + time.microsecond / 1_000_000),
        )
        # 一次换算 UT，避免相减损失的一个 JD 末位被组合点放大。
        jd_utc = swe.julday(
            date.year, date.month, date.day,
            time.hour + time.minute / 60
            + (time.second + time.microsecond / 1e6) / 3600 - place.timezone,
        )

        options = getattr(cfg, "numeric", {})
        strings = getattr(cfg, "strings", {})
        node_setting = birth_data.get("true_nodes")
        if node_setting is None:
            node_setting = options.get("TrueNodes", strings.get("TrueNodes", 0))
        if isinstance(node_setting, str):
            node_setting = node_setting.strip().lower()
        if node_setting not in (0, 1, "0", "1", "false", "true", "no", "yes"):
            raise ValueError(f"不支持的 TrueNodes={node_setting}")
        true_nodes = node_setting in (1, "1", "true", "yes")
        drik.set_planet_list(
            set_rahu_ketu_as_true_nodes=true_nodes,
            include_western_planets=False,
        )
        strict_ephemeris_value = birth_data.get("strict_ephemeris", False)
        if isinstance(strict_ephemeris_value, str):
            strict_ephemeris = strict_ephemeris_value.strip().lower() in {
                "1",
                "true",
                "yes",
            }
        else:
            strict_ephemeris = bool(strict_ephemeris_value)
        ephemeris_metadata, ephemeris_state = ephemeris_mod.configure_ephemeris(
            swe,
            drik,
            jd_utc=jd_utc,
            true_nodes=true_nodes,
            explicit_path=birth_data.get("ephemeris_path"),
            fallback_path=const._ephe_path,
            strict=strict_ephemeris,
            compatibility=str(birth_data.get("jhora_compatibility", "JHORA_8")),
        )
        jhora8 = ephemeris_metadata["compatibility"] == "JHORA_8"
        if traditional and (not jhora8 or options.get("UserSelectedAyanamsa") != 21):
            raise ValueError("传统导出模式需要 JHora 8 和 True Pushya")
        ayanamsa = birth_data.get("ayanamsa")
        if ayanamsa is None:
            selection = options.get(
                "UserSelectedAyanamsa", strings.get("UserSelectedAyanamsa", 17)
            )
            modes = {17: swe.SIDM_TRUE_CITRA, 21: swe.SIDM_TRUE_PUSHYA}
            if selection not in modes:
                raise ValueError(f"不支持的 UserSelectedAyanamsa={selection}")
            swe.set_sid_mode(modes[selection])
            # 固定星取真位置、无章动，再以出生 UTC 锚定，与文本岁差使用同一路径。
            if jhora8 and selection == 21:
                ayanamsa = ephemeris_mod.jhora8_pushya(
                    swe, jd_utc, ephemeris_metadata["path"]
                )
            else:
                _, ayanamsa = swe.get_ayanamsa_ex_ut(
                    jd_utc, swe.FLG_SWIEPH | swe.FLG_TRUEPOS | swe.FLG_NONUT
                )
            offset = "DeltaFromUserSelectedAyanamsa"
            ayanamsa += float(options.get(offset, strings.get(offset, 0)))
        ayanamsa_at_birth = float(ayanamsa)
        if not math.isfinite(ayanamsa_at_birth):
            raise ValueError("岁差必须是有限数值")
        # SIDM_USER 的历元按星历时解释。以同一瞬间的历元锚定，
        # 否则 calc_ut 会把 ΔT 这段时间的岁差又计入出生黄经。
        epoch = jd_utc + swe.deltat_ex(jd_utc, swe.FLG_SWIEPH) if jhora8 else jd_utc
        drik.set_ayanamsa_mode(
            "SIDM_USER", ayanamsa_value=ayanamsa_at_birth, jd=epoch
        )
        from . import dasa_ext as dasa_ext_mod
        from .planet_states import PLANETS, chara_karakas, d1_positions, planet_states

        planet_names = dict(enumerate(PLANETS))
        dasa_names = dasa_ext_mod.PLANET_ABBR
        sign_abbr = dasa_ext_mod.SIGN_ABBR
        nakshatra_abbr = dasa_ext_mod.NAKSHATRA_ABBR

        def _sidereal_angles(utc_jd: float) -> tuple[float, float]:
            # 保留出生时的岁差锚点，只累加到时段上升点的岁差变化。
            # 直接请求 SIDEREAL 宫头还会扣除章动，Gulika 组合点会放大误差。
            ayana = ayanamsa_at_birth
            if jhora8 and utc_jd != jd_utc:
                _, ayana = swe.get_ayanamsa_ex_ut(utc_jd, swe.FLG_SWIEPH | swe.FLG_NONUT)
            _, angles = swe.houses_ex(
                utc_jd, float(place.latitude), float(place.longitude),
                flags=swe.FLG_SWIEPH,
            )
            return (
                (float(angles[0]) - ayana) % 360,
                (float(angles[1]) - ayana) % 360,
            )

        full_ascendant, full_midheaven = _sidereal_angles(jd_utc)
        from .jhora_config import HouseTypeWanted

        house_type_raw = getattr(cfg, "enums", {}).get("HouseTypeWanted", 1)
        house_type = int(getattr(house_type_raw, "value", house_type_raw))
        house_cusps_raw = getattr(cfg, "enums", {}).get(
            "HouseCuspsInMiddle",
            1,
        )
        house_cusps_in_middle = bool(
            int(getattr(house_cusps_raw, "value", house_cusps_raw))
        )
        try:
            house_type_name = HouseTypeWanted(house_type).name
        except ValueError:
            house_type_name = f"UNKNOWN_{house_type}"
            logger.warning("未知的 JHora 宫位系统编号: %s", house_type)
        if house_type == 1:
            # JHora 编号 1 是 30° 等宫制；当前配置以 Lagna 为第一宫中心。
            house_references = [
                (full_ascendant + index * 30.0) % 360.0
                for index in range(12)
            ]
        else:
            logger.warning(
                "尚未实现 JHora 宫位系统 %s 的宫头输出",
                house_type,
            )
            house_references = [None] * 12
        asc_sign = int(full_ascendant // 30)
        asc_longitude = full_ascendant % 30.0
        planet_longitudes = {
            "Lagna": asc_sign * 30 + asc_longitude,
        }
        # PyJHora 4.8.7 的 dasavarga_from_long 在换座前 1″ 内会提前进位。
        # 保留恒星黄经原值，所有分类在计算完成后再分段。
        for planet, planet_id in drik.planet_list.items():
            if planet_id != const.KETU_ID and planet_id in planet_names:
                planet_longitudes[planet_names[planet_id]] = drik.sidereal_longitude(
                    jd_utc, planet,
                )
        if "Rahu" in planet_longitudes:
            planet_longitudes["Ketu"] = (planet_longitudes["Rahu"] + 180) % 360

        missing = sorted(set(planet_names.values()) - set(planet_longitudes))
        if missing:
            raise RuntimeError(f"PyJHora did not return required bodies: {missing}")

        if jhora8 and ephemeris_metadata["moon_backend"] == "SWIEPH":
            ephemeris_mod.align_jhora8_lunar_positions(
                swe, jd_utc, ayanamsa_at_birth, planet_longitudes, true_nodes=true_nodes
            )

        period = None
        if jhora8:
            flags = drik.PLANET_FLAGS & (swe.FLG_JPLEPH | swe.FLG_SWIEPH | swe.FLG_MOSEPH)
            period = _jhora8_solar_period(
                jd_utc, _solar_altitude_function(place, swe, flags or swe.FLG_SWIEPH),
            )
            if period is None:
                logger.warning("未取得连续日出日落，改用逐日地平线求根，日期 %s", date)

        if period is not None:
            sunrise, sunset, following = period
            sunrise_date = datetime(*swe.revjul(sunrise + place.timezone / 24)[:3]).date()
            elapsed_seconds = (jd_utc - sunrise) * 86400
            if jd_utc <= sunset:
                start, end, rulers = sunrise, sunset, const.day_rulers
            else:
                start, end, rulers = sunset, following, const.night_rulers
        else:
            def _solar_seconds(target_date: Any, *, sunset: bool = False) -> float:
                return _jhora_true_solar_event_seconds(
                    target_date, place, swe_mod=swe, utils_mod=utils,
                    drik_mod=drik, sunset=sunset,
                )

            local_seconds = (
                time.hour * 3600 + time.minute * 60 + time.second + time.microsecond / 1e6
            )
            sunrise_date = date
            sunrise = _solar_seconds(date)
            elapsed_seconds = local_seconds - sunrise
            if elapsed_seconds < 0:
                sunrise_date -= timedelta(days=1)
                elapsed_seconds = local_seconds + 86400 - _solar_seconds(sunrise_date)
                start = _solar_seconds(sunrise_date, sunset=True)
                end, rulers = sunrise + 86400, const.night_rulers
            else:
                sunset = _solar_seconds(date, sunset=True)
                if local_seconds <= sunset:
                    start, end, rulers = sunrise, sunset, const.day_rulers
                else:
                    start, rulers = sunset, const.night_rulers
                    end = _solar_seconds(date + timedelta(days=1)) + 86400
            midnight = swe.julday(sunrise_date.year, sunrise_date.month, sunrise_date.day, 0)
            start = midnight + (start / 3600 - place.timezone) / 24
            end = midnight + (end / 3600 - place.timezone) / 24

        weekday_jd = utils.julian_day_number(
            (sunrise_date.year, sunrise_date.month, sunrise_date.day), (12, 0, 0),
        )
        day_number = drik.vaara(weekday_jd, place)
        sunset_utc = end if rulers is const.day_rulers else start
        hora_seconds = elapsed_seconds
        if period is not None:
            # 首页 Hora 把相邻两次日出之间等分为 24 份，力量表取完整民用小时。
            hora_seconds /= following - sunrise

        def _upagraha_longitude(planet_index: int, use_middle: bool = True) -> float:
            planet_part = rulers[day_number].index(planet_index)
            utc_jd = start + (planet_part + (0.5 if use_middle else 0)) * (end - start) / 8
            return _sidereal_angles(utc_jd)[0]

        lagna_sun = planet_longitudes["Sun"]
        if traditional:
            sunrise_utc = jd_utc - elapsed_seconds / 86400
            lagna_sun = drik.sidereal_longitude(sunrise_utc, swe.SUN)

        def _special_ascendant_longitude(lagna_rate_factor: float) -> float:
            """按 JHora 日出基准计算 Bhava/Hora/Ghati/Vighati Lagna。"""
            elapsed_minutes = elapsed_seconds / 60.0
            if traditional:
                return (lagna_sun + elapsed_minutes * lagna_rate_factor) % 360
            continuous_mode = int(
                getattr(cfg, "numeric", {}).get("ContinuousSpecialLagnas", 0)
            )
            if continuous_mode == 0:
                # 当前 JHora 配置的导出以出生时太阳作为连续基准。
                return (
                    planet_longitudes["Sun"]
                    + elapsed_minutes * lagna_rate_factor
                ) % 360
            sunrise_jd = drik.sunrise(
                utils.gregorian_to_jd(
                    drik.Date(
                        sunrise_date.year,
                        sunrise_date.month,
                        sunrise_date.day,
                    )
                ),
                place,
            )[2]
            sunrise_chart = charts.divisional_chart(
                sunrise_jd + place.timezone / 24,
                place,
            )[: const._pp_count_upto_ketu]
            sun_longitude = sunrise_chart[1][1][0] * 30 + sunrise_chart[1][1][1]
            return (sun_longitude + elapsed_minutes * lagna_rate_factor) % 360

        def _pranapada_lagna_longitude() -> float:
            # Janma Ghatis 的四位小数只用于显示，提前舍入会放大为最多 21.6″。
            janma_ghatis = elapsed_seconds / 1440.0
            sun_longitude = planet_longitudes["Sun"]
            sun_sign = int(sun_longitude // 30)
            if sun_sign in const.fixed_signs:
                offset = 240
            elif sun_sign in const.dual_signs:
                offset = 120
            else:
                offset = 0
            return (sun_longitude + janma_ghatis * 120 + offset) % 360

        planet_longitudes["Maandi"] = _upagraha_longitude(6, use_middle=True)
        planet_longitudes["Gulika"] = _upagraha_longitude(6, use_middle=False)
        planet_longitudes["Kaala"] = _upagraha_longitude(0)
        planet_longitudes["Mrityu"] = _upagraha_longitude(2)
        planet_longitudes["Artha Prahara"] = _upagraha_longitude(3)
        planet_longitudes["Yama Ghantaka"] = _upagraha_longitude(4)
        dhooma = (planet_longitudes["Sun"] + 133 + 20 / 60) % 360
        planet_longitudes["Dhooma"] = dhooma
        planet_longitudes["Vyatipata"] = (360 - dhooma) % 360
        planet_longitudes["Parivesha"] = (planet_longitudes["Vyatipata"] + 180) % 360
        planet_longitudes["Indra Chapa"] = (dhooma + 180) % 360
        planet_longitudes["Upaketu"] = (planet_longitudes["Sun"] - 30) % 360
        planet_longitudes["Bhava Lagna"] = _special_ascendant_longitude(0.25)
        planet_longitudes["Hora Lagna"] = _special_ascendant_longitude(0.5)
        planet_longitudes["Ghati Lagna"] = _special_ascendant_longitude(1.25)
        # JHora 的 Vighati Lagna 为 Ghati Lagna 的四倍速度，即 5°/分钟。
        planet_longitudes["Vighati Lagna"] = _special_ascendant_longitude(5.0)
        planet_longitudes["Pranapada Lagna"] = _pranapada_lagna_longitude()
        planet_longitudes["Sree Lagna"] = (
            full_ascendant + 27 * planet_longitudes["Moon"]
        ) % 360
        # 直接取校正过的月亮与交点，避免辅助点再走另一套月球星历。
        moon, rahu = planet_longitudes["Moon"], planet_longitudes["Rahu"]
        ninth_lords = (
            const._house_owners_list[(sign + 8) % 12]
            for sign in (asc_sign, int(moon // 30))
        )
        indu_weights = (30, 16, 6, 8, 10, 12, 1)
        steps = sum(indu_weights[lord] for lord in ninth_lords)
        planet_longitudes["Indu Lagna"] = (moon + (steps - 1) * 30) % 360
        arc = (moon - rahu) % 360 or 360.0
        planet_longitudes["Bhrigu Bindu"] = (rahu + arc / 2) % 360
        # PyJHora 的方法 1 会在内部重算 Hora Lagna，绕过当前 JHora 配置的
        # 连续特殊 Lagna 路径。沿用同一 BV Raman 计数规则，但复用上面已经
        # 对齐并输出的 Lagna/Hora Lagna，避免两套 Hora 定义产生整宫偏差。
        from .varga import compute_vargas, compute_vimsopaka, nadyamsa, varnada_sign

        hora = int(planet_longitudes["Hora Lagna"] // 30)
        for offset in range(12):
            sign = varnada_sign(asc_sign, hora, offset)
            name = "Varnada Lagna" if offset == 0 else f"V{offset + 1}"
            planet_longitudes[name] = sign * 30 + asc_longitude
        planet_longitudes["Kunda"] = (planet_longitudes["Lagna"] * 81) % 360
        planet_longitudes["Prana Sphuta"] = (
            planet_longitudes["Lagna"] * 5 + planet_longitudes["Gulika"]
        ) % 360
        planet_longitudes["Deha Sphuta"] = (
            planet_longitudes["Moon"] * 8 + planet_longitudes["Gulika"]
        ) % 360
        planet_longitudes["Tithi Sphuta"] = (
            planet_longitudes["Moon"] - planet_longitudes["Sun"]
        ) % 360
        planet_longitudes["Yoga Sphuta"] = (
            planet_longitudes["Moon"] + planet_longitudes["Sun"]
        ) % 360
        planet_longitudes["Avayoga Sphuta"] = (
            planet_longitudes["Yoga Sphuta"] + 280
        ) % 360
        planet_longitudes["Rahu Tithi Sphuta"] = (
            planet_longitudes["Rahu"] - planet_longitudes["Sun"]
        ) % 360
        planet_longitudes["Kshetra Sphuta"] = (
            planet_longitudes["Moon"]
            + planet_longitudes["Jupiter"]
            + planet_longitudes["Mars"]
        ) % 360
        planet_longitudes["Beeja Sphuta"] = (
            planet_longitudes["Sun"]
            + planet_longitudes["Jupiter"]
            + planet_longitudes["Venus"]
        ) % 360
        planet_longitudes["TriSphuta"] = (
            planet_longitudes["Moon"]
            + planet_longitudes["Lagna"]
            + planet_longitudes["Gulika"]
        ) % 360

        planet_longitudes["ChatusSphuta"] = (
            planet_longitudes["TriSphuta"] + planet_longitudes["Sun"]
        ) % 360
        planet_longitudes["PanchaSphuta"] = (
            planet_longitudes["ChatusSphuta"] + planet_longitudes["Rahu"]
        ) % 360
        # 原版把日月之和与加 93°20′ 后的点都标为 Yoga Sphuta。
        planet_longitudes["Yogi Sphuta"] = (
            planet_longitudes["Yoga Sphuta"] + 93 + 20 / 60
        ) % 360
        planet_longitudes["Mrityu Sphuta"] = (
            planet_longitudes["Gulika"] * 7 + planet_longitudes["Sun"]
        ) % 360
        planet_longitudes["Sookshma TriSphuta"] = (
            planet_longitudes["Prana Sphuta"]
            + planet_longitudes["Deha Sphuta"]
            + planet_longitudes["Mrityu Sphuta"]
        ) % 360

        nadi = nadyamsa(planet_longitudes)
        vargas = compute_vargas(
            planet_longitudes,
            cfg,
            charts_mod=charts,
            sign_abbr=sign_abbr,
            traditional=traditional,
        )
        if traditional:
            # 传统盘各阶 Varnada 要在该分盘内重新由 Lagna、Hora 计数。
            for factor, lagna in vargas["Lagna"].items():
                a = int(lagna["longitude"] // 30)
                h = int(vargas["Hora Lagna"][factor]["longitude"] // 30)
                for offset in range(12):
                    name = "Varnada Lagna" if offset == 0 else f"V{offset + 1}"
                    sign = varnada_sign(a, h, offset)
                    vargas[name][factor].update(
                        rasi=sign_abbr[sign], longitude=sign * 30 + lagna["longitude"] % 30,
                    )
        # 月球与真交点经过版本换算，分项和本命盘共用同一组位置。
        rasi_positions = d1_positions(planet_longitudes)
        ashtaka_chart = utils.get_house_planet_list_from_planet_positions(rasi_positions)
        bhinna_ashtakavarga, samudhaya_ashtakavarga, _ = (
            ashtakavarga.get_ashtaka_varga(ashtaka_chart)
        )
        from . import bala as bala_mod

        bhinna = {
            name: bhinna_ashtakavarga[index]
            for index, name in enumerate((*PLANETS[:7], "Lagna"))
        }
        ashtakavarga_result = {
            "bhinna": bhinna,
            "samudhaya": samudhaya_ashtakavarga,
            "pinda": bala_mod.compute_pindas(bhinna, planet_longitudes, const_mod=const),
        }
        from .panchanga import compute_birth_panchanga

        panchanga_result = compute_birth_panchanga(
            sun_longitude=planet_longitudes["Sun"],
            moon_longitude=planet_longitudes["Moon"],
        )
        if traditional:
            # 整个回归求根过程共用星表，避免每个时刻反复打开星历。
            swe.set_ephe_path(os.pathsep.join((
                str(Path(__file__).with_name("data")), ephemeris_metadata["path"],
            )))
        year_settings = dasa_ext_mod.dasha_year_settings(
            cfg, jd, place, const_mod=const, drik_mod=drik,
            jhora8=jhora8, traditional=traditional,
        )
        year_type, year_days, advance_years = year_settings
        def _format_dasa_rows(rows: list[Any]) -> list[dict[str, Any]]:
            formatted = []
            for lords, start_date, duration_years in rows:
                if len(lords) < 2:
                    continue
                year, month, day, start_hour = start_date
                raw_start_jd = utils.julian_day_number(
                    (int(year), int(month), int(day)),
                    (float(start_hour), 0, 0),
                )
                offset_years = (raw_start_jd - jd) / year_days
                display_start = utils.jd_to_gregorian(
                    advance_years(
                        jd,
                        offset_years,
                        timezone=float(place.timezone),
                        swe_mod=swe,
                    )
                )
                formatted.append(
                    {
                        "maha": dasa_names[lords[0]],
                        "antara": dasa_names[lords[1]],
                        "start": (
                            f"{int(display_start[0]):04d}-"
                            f"{int(display_start[1]):02d}-"
                            f"{int(display_start[2]):02d}"
                        ),
                        "duration_years": duration_years,
                    }
                )
            return formatted

        vimsottari_rows, maha_rows = dasa_ext_mod.lunar_periods(
            moon, system="vimsottari", advance_years=advance_years, origin_jd=jd,
            timezone=float(place.timezone), utils_mod=utils, swe_mod=swe,
        )
        ashtottari_rows = _format_dasa_rows(
            ashtottari.get_ashtottari_dhasa_bhukthi(
                jd,
                place,
                dhasa_level_index=const.MAHA_DHASA_DEPTH.ANTARA,
                dhasa_duration_type=year_type,
            )
        )
        # ---- Real implementations for Shadbala, Vimsopaka, and extra Dasa ----
        # Shadbala lives in PyJHora's strength module in the supported version.
        use_parasara_aspects = bool(
            getattr(cfg, "numeric", {}).get(
                "AspectEvalAsPerParasara",
                1,
            )
        )
        calculation_config = {
            "jhora_profile": birth_data.get("jhora_profile", "ini"),
            "effective_year_definition": year_type.value,
            "ayanamsa_degrees": ayanamsa_at_birth,
            "node_mode": "true" if true_nodes else "mean",
            "house_type_id": house_type,
            "house_type": house_type_name,
            "house_cusps_in_middle": house_cusps_in_middle,
            "aspect_eval_as_per_parasara": use_parasara_aspects,
            "year_definition": getattr(cfg, "strings", {}).get(
                "YearDefinition", year_type.value
            ),
            "year_length": getattr(cfg, "strings", {}).get("YearLength"),
        }
        shadbala_raw = bala_mod.apply_jhora_shadbala_corrections(
            strength_mod.shad_bala(jd, place),
            jd,
            place,
            strength_mod=strength_mod,
            rasi_positions=rasi_positions,
            varga_methods={
                factor: int(vargas["Lagna"][f"D{factor}"]["method"])
                for factor in strength_mod.const.sapthavargaja_factors
                if factor != 1
            },
            use_parasara_aspects=use_parasara_aspects,
            solar_period=period if traditional else None,
        )
        displayed_motion = bala_mod.display_cheshta(planet_longitudes, shadbala_raw[3])
        phalas = bala_mod.ishta_kashta_phala(
            planet_longitudes, shadbala_raw[3], const_mod=const
        )
        shadbala_result = {}
        for p, (ishta, kashta) in enumerate(phalas):
            shadbala_result[p] = {
                "sthana": shadbala_raw[0][p],
                "kaala": shadbala_raw[1][p],
                "dig": shadbala_raw[2][p],
                "chesta": shadbala_raw[3][p],
                "cheshta_bala": displayed_motion[p],
                "naisargika": shadbala_raw[4][p],
                "drik": shadbala_raw[5][p],
                "rupas": shadbala_raw[6][p],  # 旧接口名，单位仍为 virupa
                "virupas": shadbala_raw[6][p],
                "in_rupas": shadbala_raw[7][p],
                "strength": shadbala_raw[8][p],
                "strength_percent": shadbala_raw[8][p] * 100,
                "ishta_phala": ishta,
                "kashta_phala": kashta,
            }
        vimsopaka_result = compute_vimsopaka(
            planet_longitudes,
            vargas,
            from_rasi=bool(options.get("CompoundRelationshipsFromRasi", 0)),
        )
        # Extra Dasa series – placeholders (currently empty lists)
        extra_dasa_names = ["D6", "D7", "D10", "D12", "D16", "D20", "D24", "D27", "D60", "D66", "D78"]
        extra_dasa_result = {name: [] for name in extra_dasa_names}

        # ---- Bhava Bala / 扩展 Dasa / 辅助标记 ----
        # 扩展 Dasa 计算较重；可通过 birth_data["include_extended_metrics"]=False 关闭。
        from . import aux_markers as aux_markers_mod

        # 默认关闭以控制耗时；需要时传入 include_extended_metrics=True
        include_extended = birth_data.get("include_extended_metrics", False)
        arudha_signs = {}
        if isinstance(include_extended, str):
            include_extended = include_extended.strip().lower() in {"1", "true", "yes"}

        dob = (date.year, date.month, date.day)
        tob = (time.hour, time.minute, time.second)
        bhava_bala_result: dict[str, Any] = {}
        extended_dasa_result: dict[str, Any] = {}
        aux_marker_result: dict[str, float] = {}

        if include_extended:
            try:
                bhava_bala_result = bala_mod.compute_bhava_bala(
                    jd,
                    place,
                    shadbala_result,
                    full_ascendant,
                    rasi_positions=rasi_positions,
                    strength_mod=strength_mod,
                    use_parasara_aspects=use_parasara_aspects,
                )
            except Exception:
                logger.exception("Bhava Bala 计算失败")
                bhava_bala_result = {}

            try:
                extended_dasa_result = dasa_ext_mod.compute_extended_dasas(
                    jd,
                    place,
                    dob,
                    tob,
                    longitudes=planet_longitudes,
                    year_settings=year_settings,
                    traditional=traditional,
                    const_mod=const,
                    cfg=cfg,
                )
            except Exception:
                logger.exception("扩展 Dasa 计算失败")
                extended_dasa_result = {}

            try:
                arudha_options = {
                    "nodes_in_arudhas": bool(options.get("NodesInArudhas", 1)),
                    "houses_from_nodes_reversed": bool(options.get("HousesFromNodesReversed", 1)),
                }
                aux_marker_result = aux_markers_mod.compute_aux_markers(
                    jd, place, planet_longitudes, **arudha_options,
                )
                if traditional:
                    signs = aux_markers_mod.arudha_signs(planet_longitudes, **arudha_options)
                    arudha_signs = {key: sign_abbr[sign] for key, sign in signs.items()}
                    # 传统盘只给落座，不把度数法的黄经混入这套标记。
                    for marker in signs:
                        aux_marker_result.pop(marker, None)
                aux_markers_mod.merge_markers_into_longitudes(
                    planet_longitudes, aux_marker_result
                )
            except Exception:
                logger.exception("辅助标记计算失败")
                aux_marker_result = {}
        else:
            logger.debug("已跳过扩展指标（include_extended_metrics=False）")

        body_details = {}
        for body, longitude in planet_longitudes.items():
            # 每个 Pada 占 10/3 度。后加入的 Arudha 等标记没有分盘表。
            segment = int(longitude * 3 // 10) % 108
            nakshatra_index, pada_index = divmod(segment, 4)
            navamsa = (
                vargas[body]["D9"]["rasi"] if body in vargas
                else sign_abbr[segment % 12]
            )
            body_details[body] = {
                "longitude": longitude,
                "nakshatra": nakshatra_abbr[nakshatra_index],
                "pada": pada_index + 1,
                "rasi": sign_abbr[int(longitude // 30) % 12],
                "navamsa": navamsa,
            }

        return {
            "planet_longitudes": planet_longitudes,
            "body_details": body_details,
            "chara_karakas": chara_karakas(planet_longitudes, eight_planets=traditional),
            "nadyamsa": nadi,
            "vimsottari_maha": maha_rows,
            "solar_events": {
                "sunrise": dasa_ext_mod.local_timestamp(jd - elapsed_seconds / 86400, swe),
                "sunset": dasa_ext_mod.local_timestamp(sunset_utc + place.timezone / 24, swe),
                "janma_ghatis": elapsed_seconds / 1440,
                "hora_lord": PLANETS[bala_mod.hora_lord(day_number, hora_seconds, const)],
            },
            "planet_states": planet_states(
                planet_longitudes, elapsed_seconds,
                use_compound=bool(options.get("UseCompundRelationshipInAvasthas", 0)),
            ),
            "vargas": vargas,
            "vimsottari": vimsottari_rows,
            "ashtottari": ashtottari_rows,
            "ashtakavarga": ashtakavarga_result,
            "panchanga": panchanga_result,
            "shadbala": shadbala_result,
            "vimsopaka": vimsopaka_result,
            "extra_dasa": extra_dasa_result,
            "bhava_bala": bhava_bala_result,
            "extended_dasa": extended_dasa_result,
            "aux_markers": aux_marker_result,
            **({"arudha_signs": arudha_signs} if traditional else {}),
            "ephemeris": ephemeris_metadata,
            "calculation_config": calculation_config,
            "lagna": asc_longitude,
            "lagna_sign": asc_sign,
            "mc": full_midheaven,
            "cusps": house_references,
            "source": "jhora",
        }
    except Exception as exc:
        logger.exception("Error while calling jhora")
        raise RuntimeError(f"Failed to calculate chart with jhora: {exc}") from exc
    finally:
        if ephemeris_state is not None:
            if traditional:
                swe.set_ephe_path(ephemeris_metadata["path"])
            ephemeris_mod.restore_ephemeris_state(swe, ephemeris_state)


def generate_chart(birth_data: Dict[str, Any], config_path: Path | str | None = None) -> ChartDict:
    """Generate a pure‑text natal chart with post‑processing.

    The function performs the following steps:

    1. **Validate** the input ``birth_data`` ensuring required keys are present and
       correctly formatted.
    2. **Load** the JHora configuration file (default ``config/jhora.ini``) and
       parse boolean, enum, numeric and string settings.
    3. **Invoke** the Vedic and PyJHora calculation engines, handling missing
       external dependencies by falling back to empty results.
    4. **Merge** the raw engine outputs into a single chart dictionary.
    5. **Apply** post‑processing via :func:`jhora_replication.postprocess.apply_postprocess`
       which enriches the chart with ``tajaka`` data, division charts, flags, etc.
    6. **Combine** the post‑processed metadata (flags, applied flags) with the
       merged engine data, ensuring compatibility with existing callers.
    7. **Expose** PyJHora longitudes through the historical ``vedic`` result
       slot when the VedicAstroEngineLite dependency is unavailable.

    Parameters
    ----------
    birth_data:
        Mapping containing ``date``, ``time``, ``timezone``, ``lat`` and ``lon``.
        Set ``jhora_profile="traditional"`` for the JHora 8 traditional charts,
        sunrise-based special lagnas, eight karakas and sidereal solar years.
        The default ``"ini"`` preserves the original configuration profile.
        An optional ``altitude`` may also be supplied. The function makes a shallow
        copy to avoid mutating the caller's dictionary.
    config_path:
        Optional path to the ``jhora.ini`` configuration file. If omitted, the
        default configuration located at ``config/jhora.ini`` relative to the project
        root is used.

    Returns
    -------
    ChartDict
        A dictionary containing at least the keys ``vedic``, ``pyjhora`` and
        ``_applied_flags``. Additional keys such as ``tajaka``, ``vargas``,
        ``lagna`` and ``cusps`` may be present depending on the post‑processing
        outcome.

    Raises
    ------
    ValueError
        If required birth‑data fields are missing or malformed.
    FileNotFoundError
        If the configuration file cannot be located.
    RuntimeError
        For configuration loading failures or when required chart components are
        missing after processing.
    """
    data = dict(birth_data)
    data["timezone"] = _validate_birth_data(data)
    # Warn about any unexpected keys in birth_data to avoid engine errors
    allowed_keys = {
        "date",
        "time",
        "timezone",
        "lat",
        "lon",
        "altitude",
        "ayanamsa",
        "true_nodes",
        "include_extended_metrics",
        "ephemeris_path",
        "strict_ephemeris",
        "jhora_compatibility",
        "jhora_profile",
    }
    if data.get("jhora_profile", "ini") not in ("ini", "traditional"):
        raise ValueError("jhora_profile 必须为 ini 或 traditional")
    extra_keys = set(data) - allowed_keys
    if extra_keys:
        logger.warning("birth_data contains unexpected keys that will be ignored: %s", ", ".join(sorted(extra_keys)))
    if config_path is None:
        cfg_path = Path("config/jhora.ini").expanduser().resolve()
    else:
        # Accept both Path objects and strings without double‑wrapping.
        cfg_path = config_path if isinstance(config_path, Path) else Path(config_path)
        cfg_path = cfg_path.expanduser().resolve()
    if not cfg_path.is_file():
        logger.error("配置文件未找到: %s", cfg_path)
        raise FileNotFoundError(f"Configuration file not found: {cfg_path}")

    from .config import load_config
    try:
        cfg = load_config(cfg_path)
        logger.info("Configuration loaded: %d boolean flags", len(cfg.bools))
    except Exception as exc:
        logger.exception("加载配置时发生错误")
        raise RuntimeError(f"Failed to load configuration: {exc}") from exc
    # Filter out any unexpected keys before invoking the engines to avoid potential errors.
    filtered_data = {k: data[k] for k in allowed_keys if k in data}
    vedic_data = {
        k: v for k, v in filtered_data.items() if k not in ("true_nodes", "jhora_profile")
    }
    try:
        # 外部引擎没有已验证的等宫制标识，不再将 JHora 编号 1
        # 错误地传为 Placidus/Koch；MC 和宫位经度由 JHora 适配层计算。
        house_type = None
        ve_result = _call_vedic_engine(vedic_data, house_type=house_type)
    except Exception:
        logger.exception("Vedic engine invocation failed")
        raise
    try:
        pj_result = _call_pyjhora(filtered_data, cfg)
    except Exception:
        logger.exception("PyJHora engine invocation failed")
        raise
    # 同一排盘中黄经和星宿等分类必须来自同一套计算。
    for key in ("planet_longitudes", "body_details"):
        if key in pj_result:
            ve_result.setdefault(key, {}).update(pj_result[key])
    if "vimsottari" in pj_result and "vimsottari" not in ve_result:
        ve_result["vimsottari"] = list(pj_result["vimsottari"])
    if "ashtottari" in pj_result and "ashtottari" not in ve_result:
        ve_result["ashtottari"] = list(pj_result["ashtottari"])
    if "ashtakavarga" in pj_result and "ashtakavarga" not in ve_result:
        ve_result["ashtakavarga"] = dict(pj_result["ashtakavarga"])
    for key in (
        "chara_karakas",
        "nadyamsa",
        "solar_events",
        "vimsottari_maha",
        "planet_states",
        "shadbala",
        "vimsopaka",
        "extra_dasa",
        "bhava_bala",
        "extended_dasa",
        "aux_markers",
        "arudha_signs",
        "ephemeris",
        "panchanga",
        "calculation_config",
    ):
        if key in pj_result and key not in ve_result:
            ve_result[key] = (
                dict(pj_result[key])
                if isinstance(pj_result[key], dict)
                else pj_result[key]
            )
    merged: ChartDict = {"vedic": ve_result, "pyjhora": pj_result}
    if "vargas" in pj_result:
        merged["vargas"] = dict(pj_result["vargas"])
    for key in ("shadbala", "vimsopaka", "extra_dasa"):
        if key in pj_result:
            merged[key] = dict(pj_result[key])
    if "lagna" in pj_result:
        merged["lagna"] = pj_result["lagna"]
        merged["lagna_sign"] = pj_result.get("lagna_sign")
    if "mc" in pj_result:
        merged["mc"] = pj_result["mc"]
    if "cusps" in pj_result:
        merged["cusps"] = list(pj_result["cusps"])
    logger.debug("Merged engine results: %s", merged)
    # 保留早期调用方使用的两个简写字段。
    pl = merged["vedic"]["planet_longitudes"]
    for alias, name in (
        ("mrityu_sphuta", "Mrityu Sphuta"),
        ("sookshma_trisphuta", "Sookshma TriSphuta"),
    ):
        if name in pl:
            merged["vedic"][alias] = pl[name]
    pp_result = _apply_postprocess(merged, cfg)
    # Combine engine results with post‑process data, giving precedence to post‑process keys if overlapping.
    # Use deep copy to avoid mutating the original merged dict.
    import copy
    final_chart = copy.deepcopy(merged)
    # Merge non‑chart metadata (flags, applied_flags, etc.)
    final_chart.update({k: v for k, v in pp_result.items() if k != "chart"})
    # Merge the possibly modified chart content under "chart" key.
    if "chart" in pp_result:
        final_chart.update(pp_result["chart"])
    # Ensure compatibility with existing tests and callers expecting applied flags
    # under the keys "__applied_flags" and "_applied_flags" as well as the
    # explicit "applied_flags" entry returned by postprocess.
    applied = final_chart.get('applied_flags', [])
    final_chart['__applied_flags'] = applied
    final_chart['_applied_flags'] = applied
    logger.info("Post‑processing applied, flags count: %d", len(applied))

    # Verify final_chart conforms to ChartDict structure
    required_keys = {"vedic", "pyjhora", "_applied_flags"}
    missing_keys = required_keys - final_chart.keys()
    if missing_keys:
        logger.error("Final chart missing required keys: %s", missing_keys)
        raise RuntimeError(f"Final chart missing required keys: {', '.join(missing_keys)}")
    return final_chart
