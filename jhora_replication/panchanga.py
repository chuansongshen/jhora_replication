# -*- coding: utf-8 -*-
"""由已对齐的太阳、月亮黄经计算出生时 Panchanga 分类。"""

from __future__ import annotations

import logging
import math
from typing import Any

logger = logging.getLogger(__name__)

_TITHI_BASE_NAMES = (
    "Pratipat",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashthi",
    "Sapthami",
    "Ashtami",
    "Navami",
    "Dasami",
    "Ekadasi",
    "Dwadasi",
    "Trayodasi",
    "Chaturdasi",
)
TITHI_NAMES = (
    *(f"Sukla {name}" for name in _TITHI_BASE_NAMES),
    "Pournimasya",
    *(f"Krishna {name}" for name in _TITHI_BASE_NAMES),
    "Amavasya",
)

NAKSHATRA_NAMES = (
    "Aswini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigasira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Aslesha",
    "Magha",
    "Poorva Phalguni",
    "Uttara Phalguni",
    "Hastha",
    "Chitra",
    "Swati",
    "Visakha",
    "Anuradha",
    "Jyeshtha",
    "Moola",
    "Poorvashadha",
    "Uttarashadha",
    "Sravanam",
    "Dhanishta",
    "Satabhisha",
    "Poorvabhadra",
    "Uttarabhadra",
    "Revati",
)

YOGA_NAMES = (
    "Vishkambha",
    "Priti",
    "Ayushman",
    "Saubhagya",
    "Sobhana",
    "Atiganda",
    "Sukarman",
    "Dhriti",
    "Soola",
    "Ganda",
    "Vriddhi",
    "Dhruva",
    "Vyaghata",
    "Harshana",
    "Vajra",
    "Siddhi",
    "Vyatipata",
    "Variyan",
    "Parigha",
    "Siva",
    "Siddha",
    "Sadhya",
    "Subha",
    "Sukla",
    "Brahma",
    "Indra",
    "Vaidhriti",
)


def _karana_name(number: int) -> str:
    if number == 1:
        return "Kimstughna"
    if number == 58:
        return "Sakuna"
    if number == 59:
        return "Chatushpada"
    if number == 60:
        return "Naga"
    repeating = ("Bava", "Balava", "Kaulava", "Taitila", "Garija", "Vanija", "Vishti")
    return repeating[(number - 2) % len(repeating)]


def _longitude(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        logger.error("%s 经度不是有效数字: %r", label, value)
        raise ValueError(f"{label}经度不是有效数字") from exc
    if not math.isfinite(result):
        logger.error("%s 经度不是有限值: %r", label, value)
        raise ValueError(f"{label}经度不是有限值")
    return result % 360.0


def _segment(value: float, size: float, names: tuple[str, ...] | None = None) -> dict[str, Any]:
    number = int(value // size) + 1
    fraction_left = (size - value % size) / size
    result: dict[str, Any] = {
        "number": number,
        "fraction_left": fraction_left,
        "percent_left": fraction_left * 100.0,
    }
    if names is not None:
        result["name"] = names[number - 1]
    return result


def compute_birth_panchanga(
    *,
    sun_longitude: float,
    moon_longitude: float,
) -> dict[str, dict[str, Any]]:
    """计算出生时 Tithi、Nakshatra、Yoga 和 Karana。

    这里只使用与主星位相同的恒星黄经，避免 Panchanga 再走一条可能采用
    不同星历或岁差设置的计算路径。
    """
    sun = _longitude(sun_longitude, "太阳")
    moon = _longitude(moon_longitude, "月亮")
    phase = (moon - sun) % 360.0

    tithi = _segment(phase, 12.0, TITHI_NAMES)
    nakshatra = _segment(moon, 360.0 / 27.0, NAKSHATRA_NAMES)
    yoga = _segment((moon + sun) % 360.0, 360.0 / 27.0, YOGA_NAMES)
    karana = _segment(phase, 6.0)
    karana["name"] = _karana_name(int(karana["number"]))

    logger.debug(
        "出生 Panchanga: tithi=%s nakshatra=%s yoga=%s karana=%s",
        tithi["name"],
        nakshatra["name"],
        yoga["name"],
        karana["name"],
    )
    return {
        "tithi": tithi,
        "nakshatra": nakshatra,
        "yoga": yoga,
        "karana": karana,
    }
