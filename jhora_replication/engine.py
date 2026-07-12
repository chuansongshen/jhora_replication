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
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from typing import TypedDict, Dict, Any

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

def _jhora_true_sunrise_seconds(
    target_date: Any,
    place: Any,
    *,
    swe_mod: Any,
    utils_mod: Any,
    drik_mod: Any,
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
                swe_mod.CALC_RISE
                | swe_mod.BIT_DISC_CENTER
                | swe_mod.BIT_NO_REFRACTION
            ),
            flags=ephemeris_flags,
        )
        if int(rise_result[0]) < 0:
            raise ValueError("指定日期和地点没有可用日出")
        approximate_jd = float(rise_result[1][0])
        swe_mod.set_topo(*geopos)

        def true_altitude(jd_utc: float) -> float:
            equatorial = swe_mod.calc_ut(
                jd_utc,
                swe_mod.SUN,
                ephemeris_flags
                | swe_mod.FLG_EQUATORIAL
                | swe_mod.FLG_TOPOCTR
                | swe_mod.FLG_TRUEPOS,
            )[0]
            altitude = float(
                swe_mod.azalt(
                    jd_utc,
                    swe_mod.EQU2HOR,
                    geopos,
                    0.0,
                    0.0,
                    equatorial[:3],
                )[1]
            )
            if not math.isfinite(altitude):
                raise ValueError("Swiss Ephemeris 返回无效太阳高度")
            return altitude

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
            raise ValueError("无法括住真太阳日出交点")

        for _ in range(28):
            midpoint_jd = (lower_jd + upper_jd) / 2.0
            if true_altitude(midpoint_jd) < 0.0:
                lower_jd = midpoint_jd
            else:
                upper_jd = midpoint_jd
        sunrise_jd = (lower_jd + upper_jd) / 2.0
    except Exception as exc:
        logger.exception(
            "真太阳日出计算失败: date=%s lat=%s lon=%s",
            target_date,
            latitude,
            longitude,
        )
        raise ValueError("无法计算 JHora 真太阳日出") from exc

    seconds = (sunrise_jd - local_midnight_utc_jd) * 86400.0
    logger.debug("JHora 真太阳日出: date=%s seconds=%.6f", target_date, seconds)
    return seconds


def _validate_birth_data(birth_data: Dict[str, Any]) -> None:
    """Validate required fields in ``birth_data``.

    The required keys are ``date``, ``time``, ``timezone``, ``lat`` and ``lon``.
    ``date`` and ``time`` must be ISO‑8601 strings; they are combined and parsed
    with :class:`datetime.datetime`. ``timezone`` must be a valid IANA time‑zone
    identifier. ``lat`` and ``lon`` (and optional ``altitude``) must be numeric.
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
        _date_parser.isoparse(f"{birth_data['date']}T{birth_data['time']}")
    except ImportError as exc:
        logger.exception("dateutil 未安装，无法解析日期时间")
        raise ImportError("python-dateutil is required for parsing date and time") from exc
    except Exception as exc:
        logger.exception("date 或 time 不是有效的 ISO8601 格式")
        raise ValueError("date and time must be ISO8601 strings") from exc

    try:
        # Accept both IANA timezone strings and numeric hour offsets.
        # 数字偏移既可能是整数（8），也可能是从 JHora 文本解析出的浮点（8.0、
        # 5.5 等半小时时区），两者都应走偏移分支；只有字符串才交给 ZoneInfo。
        tz = birth_data["timezone"]
        if isinstance(tz, bool):
            # bool 是 int 的子类，但不是合法时区，需显式拒绝。
            raise ValueError(f"Invalid timezone value: {tz}")
        if isinstance(tz, (int, float)):
            # Numeric offset (e.g., 8 for UTC+8, 5.5 for UTC+5:30)
            from datetime import timezone, timedelta
            _tz = timezone(timedelta(hours=tz))
        else:
            _tz = ZoneInfo(tz)
    except ZoneInfoNotFoundError as exc:
        logger.exception("无效的时区标识")
        raise ValueError(f"Invalid timezone identifier: {birth_data['timezone']}") from exc
    except Exception as exc:
        logger.exception("时区格式错误")
        raise ValueError(f"Invalid timezone value: {birth_data['timezone']}") from exc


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
            from jhora.horoscope.chart import ashtakavarga, charts, sphuta, strength as strength_mod  # type: ignore
            from jhora.horoscope.dhasa.graha import ashtottari, vimsottari  # type: ignore
            from jhora.panchanga import drik  # type: ignore
            import swisseph as swe  # type: ignore
    except ImportError as exc:
        logger.exception("Unable to import jhora, proceeding with empty result")
        return {}
    from . import ephemeris as ephemeris_mod

    ephemeris_state: ephemeris_mod.EphemerisState | None = None
    ephemeris_metadata: Dict[str, Any] = {}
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
        jd_utc = jd - float(birth_data["timezone"]) / 24.0

        ayanamsa = birth_data.get("ayanamsa")
        if ayanamsa is None:
            drik.set_ayanamsa_mode("TRUE_CITRA", jd=jd)
        else:
            drik.set_ayanamsa_mode(
                "SIDM_USER",
                ayanamsa_value=float(ayanamsa),
                jd=jd_utc,
            )
        node_setting = birth_data.get("true_nodes")
        if node_setting is None:
            true_nodes = bool(getattr(cfg, "numeric", {}).get("TrueNodes", 0)) if cfg else False
        elif isinstance(node_setting, str):
            true_nodes = node_setting.strip().lower() in {"1", "true", "yes"}
        else:
            true_nodes = bool(node_setting)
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
        planet_names = {
            0: "Sun",
            1: "Moon",
            2: "Mars",
            3: "Mercury",
            4: "Jupiter",
            5: "Venus",
            6: "Saturn",
            7: "Rahu",
            8: "Ketu",
        }
        dasa_names = {
            0: "Sun",
            1: "Moon",
            2: "Mars",
            3: "Merc",
            4: "Jup",
            5: "Ven",
            6: "Sat",
            7: "Rah",
            8: "Ket",
        }
        sign_abbr = (
            "Ar",
            "Ta",
            "Ge",
            "Cn",
            "Le",
            "Vi",
            "Li",
            "Sc",
            "Sg",
            "Cp",
            "Aq",
            "Pi",
        )
        nakshatra_abbr = (
            "Aswi",
            "Bhar",
            "Krit",
            "Rohi",
            "Mrig",
            "Ardr",
            "Puna",
            "Push",
            "Asre",
            "Magh",
            "PPha",
            "UPha",
            "Hast",
            "Chit",
            "Swat",
            "Visa",
            "Anu",
            "Jye",
            "Mool",
            "PSha",
            "USha",
            "Srav",
            "Dhan",
            "Sata",
            "PBha",
            "UBha",
            "Reva",
        )
        _, tropical_angles = swe.houses_ex(
            jd_utc,
            float(place.latitude),
            float(place.longitude),
            flags=swe.FLG_SWIEPH,
        )
        tropical_ascendant = float(tropical_angles[0])
        tropical_midheaven = float(tropical_angles[1])
        ayanamsa_at_birth = (
            float(ayanamsa)
            if ayanamsa is not None
            else float(drik.get_ayanamsa_value(jd_utc))
        )
        full_ascendant = (tropical_ascendant - ayanamsa_at_birth) % 360.0
        full_midheaven = (tropical_midheaven - ayanamsa_at_birth) % 360.0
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
        for planet_id, (sign, longitude) in drik.dhasavarga(jd, place, 1):
            if planet_id in planet_names:
                planet_longitudes[planet_names[planet_id]] = sign * 30 + longitude

        missing = sorted(set(planet_names.values()) - set(planet_longitudes))
        if missing:
            raise RuntimeError(f"PyJHora did not return required bodies: {missing}")

        def _hours(clock_text: str) -> float:
            parts = [
                int(part)
                for part in clock_text.replace(" AM", "").replace(" PM", "").split(":")
            ]
            return parts[0] + parts[1] / 60 + parts[2] / 3600

        def _upagraha_longitude(planet_index: int, use_middle: bool = True) -> float:
            local_hours = time.hour + time.minute / 60 + time.second / 3600
            sunrise = _hours(
                drik.sunrise(
                    utils.gregorian_to_jd(drik.Date(date.year, date.month, date.day)),
                    place,
                )[1]
            )
            sunset = _hours(
                drik.sunset(
                    utils.gregorian_to_jd(drik.Date(date.year, date.month, date.day)),
                    place,
                )[1]
            )
            period_date = date
            rulers = const.day_rulers
            start = sunrise
            end = sunset
            if local_hours < sunrise:
                period_date = date - timedelta(days=1)
                start = _hours(
                    drik.sunset(
                        utils.gregorian_to_jd(
                            drik.Date(
                                period_date.year,
                                period_date.month,
                                period_date.day,
                            )
                        ),
                        place,
                    )[1]
                )
                end = sunrise + 24
                local_hours += 24
                rulers = const.night_rulers
            elif local_hours > sunset:
                end_date = date + timedelta(days=1)
                start = sunset
                end = _hours(
                    drik.sunrise(
                        utils.gregorian_to_jd(
                            drik.Date(end_date.year, end_date.month, end_date.day)
                        ),
                        place,
                    )[1]
                ) + 24
                rulers = const.night_rulers
            weekday_jd = utils.julian_day_number(
                (period_date.year, period_date.month, period_date.day),
                (12, 0, 0),
            )
            day_number = drik.vaara(weekday_jd, place)
            planet_part = rulers[day_number].index(planet_index)
            one_part = (end - start) / 8
            upagraha_time = start + planet_part * one_part
            if use_middle:
                upagraha_time += one_part / 2
            asc_date = period_date
            if upagraha_time >= 24:
                asc_date = period_date + timedelta(days=1)
            sign, longitude, *_ = drik.ascendant(
                swe.julday(asc_date.year, asc_date.month, asc_date.day, upagraha_time % 24),
                place,
            )
            return (sign * 30 + longitude) % 360

        sunrise_seconds_cache: Dict[tuple[int, int, int], float] = {}

        def _cached_true_sunrise_seconds(target_date: Any) -> float:
            key = (target_date.year, target_date.month, target_date.day)
            if key not in sunrise_seconds_cache:
                sunrise_seconds_cache[key] = _jhora_true_sunrise_seconds(
                    target_date,
                    place,
                    swe_mod=swe,
                    utils_mod=utils,
                    drik_mod=drik,
                )
            return sunrise_seconds_cache[key]

        def _special_ascendant_longitude(lagna_rate_factor: float) -> float:
            """按 JHora 日出基准计算 Bhava/Hora/Ghati/Vighati Lagna。"""
            local_seconds = time.hour * 3600 + time.minute * 60 + time.second
            sunrise_date = date
            sunrise_seconds = _cached_true_sunrise_seconds(date)
            if local_seconds < sunrise_seconds:
                sunrise_date = date - timedelta(days=1)
                sunrise_seconds = _cached_true_sunrise_seconds(sunrise_date)
                elapsed_minutes = (
                    local_seconds + 24 * 3600 - sunrise_seconds
                ) / 60.0
            else:
                elapsed_minutes = (local_seconds - sunrise_seconds) / 60.0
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
            local_seconds = time.hour * 3600 + time.minute * 60 + time.second
            sunrise_seconds = _cached_true_sunrise_seconds(date)
            if local_seconds < sunrise_seconds:
                sunrise_date = date - timedelta(days=1)
                sunrise_seconds = _cached_true_sunrise_seconds(sunrise_date)
                elapsed_seconds = local_seconds + 24 * 3600 - sunrise_seconds
            else:
                elapsed_seconds = local_seconds - sunrise_seconds
            # JHora reports Janma Ghatis to 4 decimals; Pranapada uses that ghati unit.
            janma_ghatis = round(elapsed_seconds / 1440.0, 4)
            sun_longitude = planet_longitudes["Sun"]
            sun_sign, _ = drik.dasavarga_from_long(sun_longitude, 1)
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
        special_lagnas = {
            "Sree Lagna": drik.sree_lagna,
            "Indu Lagna": drik.indu_lagna,
            "Bhrigu Bindu": drik.bhrigu_bindhu_lagna,
        }
        for body, fn in special_lagnas.items():
            sign, longitude = fn(jd, place)
            planet_longitudes[body] = sign * 30 + longitude
        # PyJHora 的方法 1 会在内部重算 Hora Lagna，绕过当前 JHora 配置的
        # 连续特殊 Lagna 路径。沿用同一 BV Raman 计数规则，但复用上面已经
        # 对齐并输出的 Lagna/Hora Lagna，避免两套 Hora 定义产生整宫偏差。
        lagna_sign = int(planet_longitudes["Lagna"] // 30) % 12
        hora_sign = int(planet_longitudes["Hora Lagna"] // 30) % 12
        lagna_is_odd = lagna_sign in const.odd_signs
        hora_is_odd = hora_sign in const.odd_signs
        lagna_count = lagna_sign + 1 if lagna_is_odd else 12 - lagna_sign
        hora_count = hora_sign + 1 if hora_is_odd else 12 - hora_sign
        if lagna_is_odd == hora_is_odd:
            varnada_count = (lagna_count + hora_count) % 12
        else:
            varnada_count = abs(lagna_count - hora_count) % 12
        varnada_sign = (
            (varnada_count - 1) % 12
            if lagna_is_odd
            else (-varnada_count) % 12
        )
        planet_longitudes["Varnada Lagna"] = (
            varnada_sign * 30 + planet_longitudes["Lagna"] % 30
        )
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
        avayoga_sign, avayoga_longitude = sphuta.avayogi_sphuta(
            (date.year, date.month, date.day),
            (time.hour, time.minute, time.second),
            place,
        )
        planet_longitudes["Avayoga Sphuta"] = (
            avayoga_sign * 30 + avayoga_longitude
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

        body_details = {}
        for body, longitude in planet_longitudes.items():
            navamsa_sign, _ = drik.dasavarga_from_long(longitude, 9)
            nakshatra_index = int(longitude / (360 / 27)) % 27
            pada = int((longitude % (360 / 27)) / (360 / 108)) + 1
            body_details[body] = {
                "longitude": longitude,
                "nakshatra": nakshatra_abbr[nakshatra_index],
                "pada": pada,
                "rasi": sign_abbr[int(longitude // 30) % 12],
                "navamsa": sign_abbr[navamsa_sign],
            }
        from .varga import compute_vargas

        vargas = compute_vargas(
            planet_longitudes,
            cfg,
            charts_mod=charts,
            sign_abbr=sign_abbr,
        )
        ashtaka_chart = utils.get_house_planet_list_from_planet_positions(
            charts.rasi_chart(jd, place)
        )
        bhinna_ashtakavarga, samudhaya_ashtakavarga, _ = (
            ashtakavarga.get_ashtaka_varga(ashtaka_chart)
        )
        # PyJHora 的 Pinda 计算会就地做 sodhana，传副本避免改坏主矩阵。
        _, graha_pindas, _ = ashtakavarga.sodhaya_pindas(
            [list(row) for row in bhinna_ashtakavarga],
            ashtaka_chart,
        )
        ashtakavarga_result = {
            "bhinna": {
                "Lagna": bhinna_ashtakavarga[7],
                "Sun": bhinna_ashtakavarga[0],
                "Moon": bhinna_ashtakavarga[1],
                "Mars": bhinna_ashtakavarga[2],
                "Mercury": bhinna_ashtakavarga[3],
                "Jupiter": bhinna_ashtakavarga[4],
                "Venus": bhinna_ashtakavarga[5],
                "Saturn": bhinna_ashtakavarga[6],
            },
            "samudhaya": samudhaya_ashtakavarga,
            "pinda": {
                "graha": {
                    "Sun": int(graha_pindas[0]),
                    "Moon": int(graha_pindas[1]),
                    "Mars": int(graha_pindas[2]),
                    "Mercury": int(graha_pindas[3]),
                    "Jupiter": int(graha_pindas[4]),
                    "Venus": int(graha_pindas[5]),
                    "Saturn": int(graha_pindas[6]),
                },
            },
        }
        from .panchanga import compute_birth_panchanga

        panchanga_result = compute_birth_panchanga(
            sun_longitude=planet_longitudes["Sun"],
            moon_longitude=planet_longitudes["Moon"],
        )
        _, dasa_rows = vimsottari.get_vimsottari_dhasa_bhukthi(
            jd,
            place,
            dhasa_level_index=const.MAHA_DHASA_DEPTH.ANTARA,
            dhasa_duration_type=const.DHASA_YEAR_DURATION.MEAN_SIDEREAL_YEAR,
        )
        def _format_dasa_rows(rows: list[Any]) -> list[dict[str, Any]]:
            from .dasa_ext import advance_tropical_solar_years

            formatted = []
            for lords, start_date, duration_years in rows:
                if len(lords) < 2:
                    continue
                year, month, day, start_hour = start_date
                raw_start_jd = utils.julian_day_number(
                    (int(year), int(month), int(day)),
                    (float(start_hour), 0, 0),
                )
                offset_years = (raw_start_jd - jd) / 365.25636
                display_start = utils.jd_to_gregorian(
                    advance_tropical_solar_years(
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

        vimsottari_rows = _format_dasa_rows(dasa_rows)
        ashtottari_rows = _format_dasa_rows(
            ashtottari.get_ashtottari_dhasa_bhukthi(
                jd,
                place,
                dhasa_level_index=const.MAHA_DHASA_DEPTH.ANTARA,
                dhasa_duration_type=const.DHASA_YEAR_DURATION.MEAN_SIDEREAL_YEAR,
            )
        )
        # ---- Real implementations for Shadbala, Vimsopaka, and extra Dasa ----
        # Shadbala lives in PyJHora's strength module in the supported version.
        from . import bala as bala_mod

        use_parasara_aspects = bool(
            getattr(cfg, "numeric", {}).get(
                "AspectEvalAsPerParasara",
                1,
            )
        )
        calculation_config = {
            "ayanamsa_degrees": ayanamsa_at_birth,
            "node_mode": "true" if true_nodes else "mean",
            "house_type_id": house_type,
            "house_type": house_type_name,
            "house_cusps_in_middle": house_cusps_in_middle,
            "aspect_eval_as_per_parasara": use_parasara_aspects,
            "year_definition": getattr(cfg, "strings", {}).get(
                "YearDefinition"
            ),
            "year_length": getattr(cfg, "strings", {}).get("YearLength"),
        }
        shadbala_raw = bala_mod.apply_jhora_shadbala_corrections(
            strength_mod.shad_bala(jd, place),
            jd,
            place,
            strength_mod=strength_mod,
            varga_methods={
                factor: int(vargas["Lagna"][f"D{factor}"]["method"])
                for factor in strength_mod.const.sapthavargaja_factors
                if factor != 1
            },
            use_parasara_aspects=use_parasara_aspects,
        )
        shadbala_result = {}
        planets = list(range(7))  # Sun..Saturn indices (Ketu excluded)
        for p in planets:
            shadbala_result[p] = {
                "sthana": shadbala_raw[0][p],
                "kaala": shadbala_raw[1][p],
                "dig": shadbala_raw[2][p],
                "chesta": shadbala_raw[3][p],
                "naisargika": shadbala_raw[4][p],
                "drik": shadbala_raw[5][p],
                "rupas": shadbala_raw[6][p],
                "strength": shadbala_raw[8][p],
            }
        # Vimsopaka: compute each variant via PyJHora chart helpers
        vimsopaka_result = {
            "shadvarga": charts.vimsopaka_shadvarga_of_planets(jd, place),
            "sapthavarga": charts.vimsopaka_sapthavarga_of_planets(jd, place),
            "dhasavarga": charts.vimsopaka_dhasavarga_of_planets(jd, place),
            "shodhasavarga": charts.vimsopaka_shodhasavarga_of_planets(jd, place),
        }
        # Extra Dasa series – placeholders (currently empty lists)
        extra_dasa_names = ["D6", "D7", "D10", "D12", "D16", "D20", "D24", "D27", "D60", "D66", "D78"]
        extra_dasa_result = {name: [] for name in extra_dasa_names}

        # ---- Bhava Bala / 扩展 Dasa / 辅助标记 ----
        # 扩展 Dasa 计算较重；可通过 birth_data["include_extended_metrics"]=False 关闭。
        from . import aux_markers as aux_markers_mod
        from . import dasa_ext as dasa_ext_mod

        # 默认关闭以控制耗时；需要时传入 include_extended_metrics=True
        include_extended = birth_data.get("include_extended_metrics", False)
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
                    const_mod=const,
                    cfg=cfg,
                )
            except Exception:
                logger.exception("扩展 Dasa 计算失败")
                extended_dasa_result = {}

            try:
                aux_marker_result = aux_markers_mod.compute_aux_markers(
                    jd,
                    place,
                    planet_longitudes,
                    nodes_in_arudhas=bool(
                        getattr(cfg, "numeric", {}).get("NodesInArudhas", 1)
                    ),
                    houses_from_nodes_reversed=bool(
                        getattr(cfg, "numeric", {}).get(
                            "HousesFromNodesReversed",
                            1,
                        )
                    ),
                )
                aux_markers_mod.merge_markers_into_longitudes(
                    planet_longitudes, aux_marker_result
                )
            except Exception:
                logger.exception("辅助标记计算失败")
                aux_marker_result = {}
        else:
            logger.debug("已跳过扩展指标（include_extended_metrics=False）")

        return {
            "planet_longitudes": planet_longitudes,
            "body_details": body_details,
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
        raise RuntimeError("Failed to calculate chart with jhora") from exc
    finally:
        if ephemeris_state is not None:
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
    _validate_birth_data(data)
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
    }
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
    vedic_data = {k: v for k, v in filtered_data.items() if k != "true_nodes"}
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
    if "planet_longitudes" in pj_result and "planet_longitudes" not in ve_result:
        ve_result["planet_longitudes"] = dict(pj_result["planet_longitudes"])
    if "body_details" in pj_result and "body_details" not in ve_result:
        ve_result["body_details"] = dict(pj_result["body_details"])
    if "vimsottari" in pj_result and "vimsottari" not in ve_result:
        ve_result["vimsottari"] = list(pj_result["vimsottari"])
    if "ashtottari" in pj_result and "ashtottari" not in ve_result:
        ve_result["ashtottari"] = list(pj_result["ashtottari"])
    if "ashtakavarga" in pj_result and "ashtakavarga" not in ve_result:
        ve_result["ashtakavarga"] = dict(pj_result["ashtakavarga"])
    for key in (
        "shadbala",
        "vimsopaka",
        "extra_dasa",
        "bhava_bala",
        "extended_dasa",
        "aux_markers",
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
    # 辅助标记已写入 pyjhora.planet_longitudes，同步到 vedic 槽
    if "planet_longitudes" in pj_result and "planet_longitudes" in ve_result:
        ve_result["planet_longitudes"].update(pj_result["planet_longitudes"])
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
    # Compute derived Sphuta values and add to vedic section.
    pl = merged["vedic"]["planet_longitudes"]
    if "Gulika" in pl and "Sun" in pl and "Prana Sphuta" in pl and "Deha Sphuta" in pl:
        mrityu = (pl["Gulika"] * 7 + pl["Sun"]) % 360
        merged["vedic"]["mrityu_sphuta"] = mrityu
        sookshma = (pl["Prana Sphuta"] + pl["Deha Sphuta"] + mrityu) % 360
        merged["vedic"]["sookshma_trisphuta"] = sookshma
        logger.debug(
            "Mrityu Sphuta: %.3f, Sookshma TriSphuta: %.3f",
            mrityu,
            sookshma,
        )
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
