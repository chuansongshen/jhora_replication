import re
from datetime import datetime
from pathlib import Path

import pytest

from jhora_replication.engine import generate_chart


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "jhora.ini"
CASE_DIR = PROJECT_ROOT / "cases"


def _discover_case_samples(case_dir: Path) -> list[str]:
    """只发现 ``case数字.txt``，避免误收指标侧写文件。"""
    samples = []
    for path in case_dir.glob("case*.txt"):
        match = re.fullmatch(r"case([1-9]\d*)\.txt", path.name)
        if match:
            samples.append((int(match.group(1)), path.name))
    return [name for _, name in sorted(samples)]


# 统一样本布局：cases/case1.txt … cases/caseN.txt
SAMPLES = _discover_case_samples(CASE_DIR)
# 当前 case1–10 与 jhora.ini 分盘/特殊 Lagna 一致，无配置无效集
SUN_BASED_SPECIAL_LAGNA_CONFIG_INVALID: set[str] = set()


def _sample_path(sample: str) -> Path:
    """解析 cases/ 下样本路径。"""
    return CASE_DIR / sample


pytestmark = pytest.mark.skipif(
    not SAMPLES,
    reason="cases/ 下未找到 case*.txt 样本",
)
MAIN_BODIES = [
    "Lagna",
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
    "Rahu",
    "Ketu",
]
UPAGRAHAS = ["Maandi", "Gulika"]
SOLAR_UPAGRAHAS = ["Dhooma", "Vyatipata", "Parivesha", "Indra Chapa", "Upaketu"]
PLANETARY_UPAGRAHAS = ["Kaala", "Mrityu", "Artha Prahara", "Yama Ghantaka"]
SPECIAL_LAGNAS = [
    "Bhava Lagna",
    "Hora Lagna",
    "Ghati Lagna",
    "Vighati Lagna",
    "Sree Lagna",
    "Pranapada Lagna",
    "Indu Lagna",
    "Bhrigu Bindu",
    "Varnada Lagna",
    "Kunda",
]
VARNADA_LAGNA = "Varnada Lagna"
SUNRISE_BASED_LAGNAS = [
    "Bhava Lagna",
    "Hora Lagna",
    "Ghati Lagna",
    "Vighati Lagna",
]
SPHUTAS = [
    "Prana Sphuta",
    "Deha Sphuta",
    "Tithi Sphuta",
    "Yoga Sphuta",
    "Avayoga Sphuta",
    "Rahu Tithi Sphuta",
    "Kshetra Sphuta",
    "Beeja Sphuta",
    "TriSphuta",
    "ChatusSphuta",
    "PanchaSphuta",
    "Mrityu Sphuta",
    "Sookshma TriSphuta",
    "Yogi Sphuta",
]
ASHTAKAVARGA_ROWS = {
    "As": "Lagna",
    "Su": "Sun",
    "Mo": "Moon",
    "Ma": "Mars",
    "Me": "Mercury",
    "Ju": "Jupiter",
    "Ve": "Venus",
    "Sa": "Saturn",
}
CHART_BODY_NAMES = {**ASHTAKAVARGA_ROWS, "Ra": "Rahu", "Ke": "Ketu"}
SIGN_BASE = {
    "Ar": 0,
    "Ta": 30,
    "Ge": 60,
    "Cn": 90,
    "Le": 120,
    "Vi": 150,
    "Li": 180,
    "Sc": 210,
    "Sg": 240,
    "Cp": 270,
    "Aq": 300,
    "Pi": 330,
}


def _parse_birth_data(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    date_match = re.search(r"^Date:\s+(.+)$", text, re.MULTILINE)
    time_match = re.search(r"^Time:\s+(.+)$", text, re.MULTILINE)
    if not date_match or not time_match:
        raise ValueError(f"{path} 缺少出生日期或时间，不是完整案例")
    date_text = date_match.group(1).strip()
    time_text = time_match.group(1).strip()
    hour, minute, second = [int(part) for part in time_text.split(":")]
    place = re.search(
        r'^Place:\s+(\d+)\s+([EW])\s+(\d+)\'\s+(\d+)"\s*,\s*'
        r'(\d+)\s+([NS])\s+(\d+)\'\s+(\d+)"',
        text,
        re.MULTILINE,
    )
    if place is None:
        raise ValueError(f"无法解析出生地点: {path}")
    lon_deg, lon_dir, lon_min, lon_sec, lat_deg, lat_dir, lat_min, lat_sec = (
        place.groups()
    )
    lon = int(lon_deg) + int(lon_min) / 60 + int(lon_sec) / 3600
    lat = int(lat_deg) + int(lat_min) / 60 + int(lat_sec) / 3600
    if lon_dir == "W":
        lon = -lon
    if lat_dir == "S":
        lat = -lat
    date = datetime.strptime(date_text, "%B %d, %Y")
    # Parse timezone line, e.g., "Time Zone: 8:00:00 (East of GMT)"
    tz_match = re.search(
        r"^Time Zone:\s+(\d+):(\d+):(\d+)\s+\((East|West)",
        text,
        re.MULTILINE,
    )
    if not tz_match:
        raise ValueError(f"无法解析时区: {path}")
    tz_hour = int(tz_match.group(1))
    tz_min = int(tz_match.group(2))
    tz_sec = int(tz_match.group(3))
    tz_offset = tz_hour + tz_min / 60 + tz_sec / 3600
    if tz_match.group(4) == "West":
        tz_offset = -tz_offset
    tz_value: int | float = int(tz_offset) if isinstance(tz_offset, float) and tz_offset.is_integer() else tz_offset
    ayanamsa_match = re.search(
        r"^Ayanamsa:\s+(\d+)-(\d+)-([\d.]+)",
        text,
        re.MULTILINE,
    )
    ayanamsa = None
    if ayanamsa_match:
        ayanamsa = (
            int(ayanamsa_match.group(1))
            + int(ayanamsa_match.group(2)) / 60
            + float(ayanamsa_match.group(3)) / 3600
        )
    return {
        "date": date.strftime("%Y-%m-%d"),
        "time": f"{hour:02d}:{minute:02d}:{second:02d}",
        "timezone": tz_value,
        "lat": lat,
        "lon": lon,
        "altitude": 0,
        "ayanamsa": ayanamsa,
        # 主回归只比对星位/Vimsottari 等，关闭扩展 Dasa 以保持测试速度
        "include_extended_metrics": False,
    }


def _parse_reference_longitudes(
    path: Path,
    bodies: list[str] | None = None,
) -> dict[str, float]:
    wanted = bodies or MAIN_BODIES
    refs: dict[str, float] = {}
    body_section = False
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("Body") and "Longitude" in stripped:
            body_section = True
            continue
        if not body_section or not stripped:
            continue
        if stripped.startswith("+"):
            break
        match = re.search(
            r"^(?P<body>.+?)\s+(?P<deg>\d+)\s+(?P<sign>[A-Za-z]{2})\s+"
            r"(?P<minute>\d+)'\s+(?P<second>[\d.]+)\"",
            stripped,
        )
        if not match:
            continue
        body = match.group("body").split()[0]
        if body not in wanted or body in refs:
            continue
        refs[body] = (
            SIGN_BASE[match.group("sign")]
            + int(match.group("deg"))
            + int(match.group("minute")) / 60
            + float(match.group("second")) / 3600
        )
    missing = set(wanted) - set(refs)
    if missing:
        raise ValueError(f"{path.name} 缺少主星位: {sorted(missing)}")
    return refs


def _disambiguate_yoga(line: str) -> str:
    if re.match(r"^Yoga Sphuta\s+\d", line):
        return line.replace("Yoga Sphuta", "Yogi Sphuta", 1)
    return line


def _parse_reference_named_longitudes(path: Path, bodies: list[str]) -> dict[str, float]:
    refs: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = _disambiguate_yoga(line.strip())
        for body in bodies:
            if body in refs or not stripped.startswith(body):
                continue
            match = re.search(
                r"\s+(?P<deg>\d+)\s+(?P<sign>[A-Za-z]{2})\s+"
                r"(?P<minute>\d+)'\s+(?P<second>[\d.]+)\"",
                stripped,
            )
            if match:
                refs[body] = (
                    SIGN_BASE[match.group("sign")]
                    + int(match.group("deg"))
                    + int(match.group("minute")) / 60
                    + float(match.group("second")) / 3600
                )
    missing = set(bodies) - set(refs)
    if missing:
        raise ValueError(f"{path.name} 缺少星位: {sorted(missing)}")
    return refs


def _parse_reference_body_details(
    path: Path, bodies: list[str] = MAIN_BODIES,
) -> dict[str, dict[str, str]]:
    refs: dict[str, dict[str, str]] = {}
    body_section = False
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = _disambiguate_yoga(line.strip())
        if stripped.startswith("Body") and "Longitude" in stripped:
            body_section = True
            continue
        if not body_section or not stripped:
            continue
        if stripped.startswith("+"):
            break
        match = re.search(
            r"^(?P<body>.+?)\s+\d+\s+[A-Za-z]{2}\s+\d+'\s+[\d.]+\"\s+"
            r"(?P<nakshatra>\S+)\s+(?P<pada>\d+)\s+"
            r"(?P<rasi>[A-Za-z]{2})\s+(?P<navamsa>[A-Za-z]{2})$",
            stripped,
        )
        if not match:
            continue
        body = re.split(r" \(| - ", match.group("body"))[0].strip()
        if body in bodies and body not in refs:
            refs[body] = {
                "nakshatra": match.group("nakshatra"),
                "pada": match.group("pada"),
                "rasi": match.group("rasi"),
                "navamsa": match.group("navamsa"),
            }
    missing = set(bodies) - set(refs)
    if missing:
        raise ValueError(f"{path.name} 缺少主星座信息: {sorted(missing)}")
    return refs


def _parse_reference_panchanga(path: Path) -> dict[str, dict[str, str | float | int]]:
    """解析 JHora 页首的 Panchanga 分类和显示到两位小数的剩余比例。"""
    text = path.read_text(encoding="utf-8")
    longitudes = _parse_reference_longitudes(path, ["Sun", "Moon"])
    sun = longitudes["Sun"]
    moon = longitudes["Moon"]
    phase = (moon - sun) % 360.0
    numbers = {
        "tithi": int(phase // 12.0) + 1,
        "nakshatra": int(moon // (360.0 / 27.0)) + 1,
        "yoga": int(((sun + moon) % 360.0) // (360.0 / 27.0)) + 1,
        "karana": int(phase // 6.0) + 1,
    }
    result: dict[str, dict[str, str | float | int]] = {}
    if "Lunar day:" in text:
        # 报告首页只显示 Tithi 和 Nakshatra 的剩余百分比。
        calendar = re.search(
            r"^Lunar day: .*? ((?:Sukla|Krishna) \w+|Amavasya|Pournimasya) "
            r"\(([\d.]+)% left\)\nNakshatra: (.+?) \(([\d.]+)% left\)\n"
            r"\w+, (.+?) Yoga, (.+?) Karana,",
            text,
            re.MULTILINE,
        )
        if calendar is None:
            raise ValueError(f"{path.name} 缺少 PDF 历法字段")
        tithi, t_pct, nakshatra, n_pct, yoga, karana = calendar.groups()
        for key, name in zip(numbers, (tithi, nakshatra, yoga, karana)):
            result[key] = {"name": name, "number": numbers[key]}
        result["tithi"]["percent_left"] = float(t_pct)
        result["nakshatra"]["percent_left"] = float(n_pct)
        return result
    for key in ("Tithi", "Nakshatra", "Yoga", "Karana"):
        match = re.search(
            rf"^{key}:\s+(.+?)\s+\([A-Za-z]{{2}}\)\s+\(([\d.]+)% left\)$",
            text,
            re.MULTILINE,
        )
        if match is None:
            raise ValueError(f"{path.name} 缺少 {key} 参考值")
        result[key.lower()] = {
            "name": match.group(1).strip(),
            "number": numbers[key.lower()],
            "percent_left": float(match.group(2)),
        }
    return result


def _parse_reference_varga_placements(path: Path) -> dict[str, dict[str, str]]:
    """解析 JHora 南印度式文本盘中的全部 D-N 天体落座。"""
    text = path.read_text(encoding="utf-8")
    border = r"\+-----------------------------------------------\+"
    blocks = re.findall(border + r"\n(.*?)\n" + border, text, re.DOTALL)
    body_names = CHART_BODY_NAMES
    signs = ("Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi")
    # 南印度式盘的星座位置固定；None 是中间标题区域，不属于宫格。
    slots = (
        (range(0, 5), (11, 0, 1, 2)),
        (range(6, 11), (10, None, 3)),
        (range(12, 17), (9, None, 4)),
        (range(18, 23), (8, 7, 6, 5)),
    )
    token_pattern = re.compile(r"\b(As|Su|Mo|Ma|Me|Ju|Ve|Sa|Ra|Ke)(?:R)?\b")
    result: dict[str, dict[str, str]] = {}
    for block in blocks:
        factor_match = re.search(r"D-(\d+)(?:\D|$)", block)
        if factor_match is None:
            continue
        factor = f"D{factor_match.group(1)}"
        rows = block.splitlines()
        placements: dict[str, str] = {}
        for line_indexes, sign_indexes in slots:
            for line_index in line_indexes:
                cells = rows[line_index].split("|")[1:-1]
                for cell, sign_index in zip(cells, sign_indexes):
                    if sign_index is None:
                        continue
                    for token in token_pattern.findall(cell):
                        placements[body_names[token]] = signs[sign_index]
        if set(placements) != set(MAIN_BODIES):
            missing = sorted(set(MAIN_BODIES) - set(placements))
            raise ValueError(f"{path.name} {factor} 缺少天体: {missing}")
        result[factor] = placements
    if not result:
        raise ValueError(f"{path.name} 缺少可解析的分盘文本图")
    return result


def _parse_reference_varga_methods(text: str | Path) -> dict[str, int]:
    """从 D-N 标题缩写解析该导出实际采用的分盘变体。"""
    if isinstance(text, Path):
        text = text.read_text(encoding="utf-8")
    matches = re.findall(r"D-(\d+)(?:\s+\(([^)]+)\))?", text)
    variant_methods = {
        (2, "US"): 1,
        (3, "US"): 5,
        (7, "7-1"): 2,
        (10, "5-8"): 3,
        (16, "Rev"): 2,
        (24, "Rev"): 2,
        (60, "RvAr"): 3,
    }
    result: dict[str, int] = {}
    for factor_text, variant in matches:
        factor = int(factor_text)
        key = f"D{factor}"
        if key in result:
            continue
        if not variant or variant == "Trd":
            result[key] = 1
            continue
        method = variant_methods.get((factor, variant))
        if method is None:
            raise ValueError(f"{key} 包含未知变体: {variant}")
        result[key] = method
    return result


def _angular_diff(left: float, right: float) -> float:
    diff = abs(left - right) % 360
    return min(diff, 360 - diff)


def _parse_reference_planet_dasa(
    path: Path,
    heading: str,
    limit: int | None = 18,
) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    start = text.find(heading)
    if start == -1:
        raise ValueError(f"{path.name} 缺少 {heading}")
    next_headings = [
        "Vimsottari Dasa",
        "Moola Dasa",
        "Ashtottari Dasa",
        "Kalachakra Dasa",
        "Narayana Dasa",
        "Sudasa",
        "Lagna Kendradi",
        "Drigdasa",
        "Shoola dasa",
    ]
    next_starts = [
        next_start
        for next_heading in next_headings
        if (next_start := text.find(next_heading, start + len(heading))) != -1
    ]
    end = min(next_starts) if next_starts else len(text)
    tokens = re.findall(
        r"\b(?:Ven|Sun|Moon|Mars|Rah|Jup|Sat|Merc|Ket)\b|\d{4}-\d{2}-\d{2}",
        text[start:end],
    )
    rows = []
    maha = None
    i = 0
    while i + 1 < len(tokens) and (limit is None or len(rows) < limit):
        if (
            tokens[i] in PLANET_ABBR
            and tokens[i + 1] in PLANET_ABBR
            and i + 2 < len(tokens)
            and re.match(r"\d{4}", tokens[i + 2])
        ):
            maha = tokens[i]
            rows.append({"maha": maha, "antara": tokens[i + 1], "start": tokens[i + 2]})
            i += 3
        elif maha and tokens[i] in PLANET_ABBR and re.match(r"\d{4}", tokens[i + 1]):
            rows.append({"maha": maha, "antara": tokens[i], "start": tokens[i + 1]})
            i += 2
        else:
            i += 1
    if limit is not None and len(rows) < limit:
        raise ValueError(f"{path.name} {heading} 记录不足: {len(rows)}")
    return rows


def _parse_reference_vimsottari(path: Path, limit: int = 18) -> list[dict[str, str]]:
    return _parse_reference_planet_dasa(path, "Vimsottari Dasa", limit)


def _parse_reference_ashtakavarga_bhinna(path: Path) -> dict[str, list[int]]:
    rows: dict[str, list[int]] = {}
    in_section = False
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped == "Ashtakavarga of Rasi Chart:":
            in_section = True
            continue
        if not in_section:
            continue
        match = re.match(r"^(As|Su|Mo|Ma|Me|Ju|Ve|Sa)\s+(.+)$", stripped)
        if not match:
            continue
        values = [int(token.rstrip("*")) for token in match.group(2).split()]
        if len(values) != 12:
            raise ValueError(f"{path.name} Ashtakavarga 列数异常: {stripped}")
        rows[ASHTAKAVARGA_ROWS[match.group(1)]] = values
        if len(rows) == len(ASHTAKAVARGA_ROWS):
            return rows
    missing = set(ASHTAKAVARGA_ROWS.values()) - set(rows)
    raise ValueError(f"{path.name} 缺少 Ashtakavarga 行: {sorted(missing)}")


def _parse_reference_ashtakavarga_graha_pinda(path: Path) -> dict[str, int]:
    rows: dict[str, int] = {}
    in_section = False
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("Sodhya Pinda"):
            in_section = True
            continue
        if not in_section:
            continue
        match = re.match(
            r"^(Su|Mo|Ma|Me|Ju|Ve|Sa)\s+\d+\s+\d+\s+(\d+)$",
            stripped,
        )
        if match:
            rows[ASHTAKAVARGA_ROWS[match.group(1)]] = int(match.group(2))
            if len(rows) == 7:
                return rows
    missing = set(ASHTAKAVARGA_ROWS.values()) - {"Lagna"} - set(rows)
    raise ValueError(f"{path.name} 缺少 Graha Pinda 行: {sorted(missing)}")


def _distance_to_boundary(longitude: float, step: float) -> float:
    remainder = longitude % step
    return min(remainder, step - remainder)


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_main_longitudes(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_longitudes(path)

    failures = {
        body: _angular_diff(float(generated[body]), reference)
        for body, reference in refs.items()
        if body not in generated or _angular_diff(float(generated[body]), reference) > 5
    }
    assert not failures, f"{sample} 超过 5° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_nodes_precisely(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_longitudes(path, ["Rahu", "Ketu"])

    failures = {
        body: _angular_diff(float(generated[body]), reference)
        for body, reference in refs.items()
        if body not in generated or _angular_diff(float(generated[body]), reference) > 0.01
    }
    assert not failures, f"{sample} Rahu/Ketu 超过 0.01° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_upagraha_longitudes(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_longitudes(path, UPAGRAHAS)

    failures = {}
    for body, reference in refs.items():
        if body not in generated:
            failures[body] = "missing"
            continue
        diff = _angular_diff(float(generated[body]), reference)
        if diff > 5:
            failures[body] = diff
    assert not failures, f"{sample} Upagraha 超过 5° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_solar_upagraha_longitudes(
    sample: str,
):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_named_longitudes(path, SOLAR_UPAGRAHAS)

    failures = {}
    for body, reference in refs.items():
        if body not in generated:
            failures[body] = "missing"
            continue
        diff = _angular_diff(float(generated[body]), reference)
        if diff > 5:
            failures[body] = diff
    assert not failures, f"{sample} 太阳派生点超过 5° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_planetary_upagraha_longitudes(
    sample: str,
):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_named_longitudes(path, PLANETARY_UPAGRAHAS)

    failures = {}
    for body, reference in refs.items():
        if body not in generated:
            failures[body] = "missing"
            continue
        diff = _angular_diff(float(generated[body]), reference)
        if diff > 5:
            failures[body] = diff
    assert not failures, f"{sample} 行星 Upagraha 超过 5° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_upagrahas_precisely(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = {
        **_parse_reference_longitudes(path, UPAGRAHAS),
        **_parse_reference_named_longitudes(path, PLANETARY_UPAGRAHAS),
    }

    failures = {
        body: _angular_diff(float(generated[body]), reference)
        for body, reference in refs.items()
        if body not in generated or _angular_diff(float(generated[body]), reference) > 0.05
    }
    assert not failures, f"{sample} Upagraha 超过 0.05° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_special_lagna_longitudes(
    sample: str,
):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_named_longitudes(
        path,
        [body for body in SPECIAL_LAGNAS if body != VARNADA_LAGNA],
    )

    failures = {}
    for body, reference in refs.items():
        if body not in generated:
            failures[body] = "missing"
            continue
        diff = _angular_diff(float(generated[body]), reference)
        if diff > 5:
            failures[body] = diff
    assert not failures, f"{sample} 特殊 Lagna 超过 5° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_sunrise_based_lagnas(sample: str):
    if sample in SUN_BASED_SPECIAL_LAGNA_CONFIG_INVALID:
        pytest.skip("参考使用日出太阳基准，与当前特殊 Lagna 配置不同")
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_named_longitudes(path, SUNRISE_BASED_LAGNAS)

    failures = {
        body: _angular_diff(float(generated[body]), reference)
        for body, reference in refs.items()
        if body not in generated or _angular_diff(float(generated[body]), reference) > 0.75
    }
    assert not failures, f"{sample} 日出基准 Lagna 超过 0.75° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_pranapada_lagna_precisely(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_named_longitudes(path, ["Pranapada Lagna"])

    diff = _angular_diff(float(generated["Pranapada Lagna"]), refs["Pranapada Lagna"])
    assert diff <= 0.106, f"{sample} Pranapada Lagna 超过 0.106° 阈值: {diff}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_sphuta_longitudes(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("planet_longitudes", {})
    refs = _parse_reference_named_longitudes(path, SPHUTAS)

    failures = {}
    for body, reference in refs.items():
        if body not in generated:
            failures[body] = "missing"
            continue
        diff = _angular_diff(float(generated[body]), reference)
        if diff > 5:
            failures[body] = diff
    assert not failures, f"{sample} Sphuta 超过 5° 阈值: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_rasi_navamsa(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("body_details", {})
    refs = _parse_reference_body_details(path)
    ref_longitudes = _parse_reference_longitudes(path)

    failures = {}
    for body, expected in refs.items():
        actual = generated.get(body)
        if not actual:
            failures[body] = {"expected": expected, "actual": actual}
            continue
        longitude_diff = _angular_diff(float(actual["longitude"]), ref_longitudes[body])
        stable_rasi = longitude_diff < _distance_to_boundary(ref_longitudes[body], 30)
        stable_nakshatra = longitude_diff < _distance_to_boundary(
            ref_longitudes[body],
            360 / 27,
        )
        stable_navamsa = longitude_diff < _distance_to_boundary(
            ref_longitudes[body],
            360 / 108,
        )
        if (
            stable_rasi
            and actual.get("rasi") != expected["rasi"]
            or stable_nakshatra
            and actual.get("nakshatra") != expected["nakshatra"]
            or stable_navamsa
            and actual.get("navamsa") != expected["navamsa"]
            or stable_navamsa
            and str(actual.get("pada")) != expected["pada"]
        ):
            failures[body] = {
                "expected": expected,
                "actual": actual,
                "longitude_diff": longitude_diff,
            }
    assert not failures, f"{sample} Rasi/Navamsa 不一致: {failures}"


PLANET_ABBR = {"Ven", "Sun", "Moon", "Mars", "Rah", "Jup", "Sat", "Merc", "Ket"}


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_vimsottari(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("vimsottari", [])[:18]
    refs = _parse_reference_vimsottari(path)

    failures = {}
    for index, (actual, expected) in enumerate(zip(generated, refs)):
        same_lords = (
            actual.get("maha") == expected["maha"]
            and actual.get("antara") == expected["antara"]
        )
        day_diff = abs(
            (
                datetime.fromisoformat(actual.get("start", "0001-01-01"))
                - datetime.fromisoformat(expected["start"])
            ).days
        )
        if not same_lords or day_diff > 4:
            failures[index] = {
                "expected": expected,
                "actual": actual,
                "day_diff": day_diff,
            }
    assert len(generated) >= len(refs)
    assert not failures, f"{sample} Vimsottari 不一致: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_ashtottari(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("ashtottari", [])[:18]
    refs = _parse_reference_planet_dasa(path, "Ashtottari Dasa")

    failures = {}
    for index, (actual, expected) in enumerate(zip(generated, refs)):
        same_lords = (
            actual.get("maha") == expected["maha"]
            and actual.get("antara") == expected["antara"]
        )
        day_diff = abs(
            (
                datetime.fromisoformat(actual.get("start", "0001-01-01"))
                - datetime.fromisoformat(expected["start"])
            ).days
        )
        if not same_lords or day_diff > 4:
            failures[index] = {
                "expected": expected,
                "actual": actual,
                "day_diff": day_diff,
            }
    assert len(generated) >= len(refs)
    assert not failures, f"{sample} Ashtottari 不一致: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_ashtakavarga_bhinna(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = chart.get("vedic", {}).get("ashtakavarga", {}).get("bhinna", {})
    refs = _parse_reference_ashtakavarga_bhinna(path)

    failures = {
        body: {"expected": expected, "actual": generated.get(body)}
        for body, expected in refs.items()
        if generated.get(body) != expected
    }
    assert not failures, f"{sample} Ashtakavarga 不一致: {failures}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_generate_chart_matches_jhora_sample_ashtakavarga_graha_pinda(sample: str):
    path = _sample_path(sample)
    chart = generate_chart(_parse_birth_data(path), config_path=CONFIG_PATH)
    generated = (
        chart.get("vedic", {})
        .get("ashtakavarga", {})
        .get("pinda", {})
        .get("graha", {})
    )
    refs = _parse_reference_ashtakavarga_graha_pinda(path)

    failures = {
        body: {"expected": expected, "actual": generated.get(body)}
        for body, expected in refs.items()
        if generated.get(body) != expected
    }
    assert not failures, f"{sample} Graha Pinda 不一致: {failures}"
