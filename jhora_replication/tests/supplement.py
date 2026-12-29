"""JHora 8 补样索引、原版附表与 PDF 首页。不得用输出字段补出生参数。"""

from __future__ import annotations

import csv
import re
from datetime import datetime, timedelta
from pathlib import Path

import fitz

from jhora_replication.tests import test_jhora_samples as samples
from scripts import extract_pdf_metrics as pdf

ROOT = samples.CASE_DIR / "待验收"
ROUND2 = samples.CASE_DIR / "第二轮"
ROUND3 = samples.CASE_DIR / "第三轮"
GROUPS = {
    "默认": (*range(21, 31), 41, 42),
    "平均交点": (21, 22, 27, 28, 30),
    "盲测": tuple(range(31, 41)),
}
ROUND2_GROUPS = {"定向": range(43, 49), "盲测": range(49, 69)}
ROUND3_GROUPS = {"A": range(69, 79), "B": range(79, 99)}
BATCHES = ((ROOT, GROUPS), (ROUND2, ROUND2_GROUPS), (ROUND3, ROUND3_GROUPS))
SAMPLES = tuple(
    f"{root.name}/{group}/case{number}.txt"
    for root, groups in BATCHES
    for group, numbers in groups.items()
    for number in numbers
)
RECOMMENDED = frozenset(s for s in SAMPLES if s.startswith(f"{ROUND3.name}/B/"))
SIGN_ONLY = frozenset(SAMPLES) - RECOMMENDED
COMPONENTS = ("sthana", "kaala", "dig", "cheshta_bala", "drik", "naisargika")


def config_path(path: Path) -> Path:
    if path.parent.parent == ROUND3:
        return path.with_name("jhora.ini")
    if path.parent.parent == ROUND2:
        return ROUND2 / "定向/jhora.ini"
    group = "平均交点" if path.parent.name == "平均交点" else "默认"
    return ROOT / group / "jhora.ini"


def check_inventory():
    default = (ROOT / "默认/jhora.ini").read_text(encoding="utf-8")
    assert (ROUND2 / "定向/jhora.ini").read_text(encoding="utf-8") == default.replace(
        "RasiDasaToBeDisplayed=39", "RasiDasaToBeDisplayed=28",
    )
    assert default.count("TrueNodes=1") == 1
    assert (ROOT / "平均交点/jhora.ini").read_text(encoding="utf-8") == default.replace(
        "TrueNodes=1", "TrueNodes=0",
    )
    names = {}
    _check_index(ROOT, ROOT / "索引.csv", names)
    _check_index(ROUND2, samples.PROJECT_ROOT / "docs/JHora第二轮录入表.csv", names)
    assert set(names) == set(range(1, 151))
    for group, previous in (("A", "定向"), ("B", "配置/B-即时")):
        prior = (ROUND2 / previous / "jhora.ini").read_text(encoding="utf-8")
        assert (ROUND3 / group / "jhora.ini").read_text(encoding="utf-8") == prior.replace(
            "RasiDasaToBeDisplayed=28", "RasiDasaToBeDisplayed=39",
        )
    _check_index(ROUND3, samples.PROJECT_ROOT / "docs/JHora第三轮录入表.csv", names)


def _check_index(root, index_path, names):
    with index_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected = {s for s in SAMPLES if s.startswith(root.name + "/")}
    assert len(rows) == len(expected)
    assert {root.name + "/" + r["完整文本"] for r in rows} == expected
    for row in rows:
        group, case = row["组别"], row["编号"]
        mean = group == "平均交点"
        assert row["交点"] == ("平均" if mean else "真")
        path = root / row["完整文本"]
        assert root / row["配置文件"] == config_path(path)
        for field, suffix in zip(
            ("完整文本", "原始PDF", "D150", "七曜力量", "大运起止"),
            (".txt", ".pdf", "-D150.txt", "-Shadbala.txt", "-Vimsottari.txt"),
        ):
            assert row[field] == f"{group}/{case}{suffix}"
            assert (root / row[field]).is_file(), row[field]
        birth = samples._parse_birth_data(path)
        local = datetime.fromisoformat(row["当地时间（公历）"])
        assert local.isoformat(" ") == birth["date"] + " " + birth["time"]
        minutes = round(abs(birth["timezone"]) * 60)
        sign = "-" if birth["timezone"] < 0 else "+"
        assert row["UTC偏移"] == f"UTC{sign}{minutes // 60:02}:{minutes % 60:02}"
        assert local - timedelta(hours=birth["timezone"]) == datetime.fromisoformat(row["UTC时间"])
        assert float(row["海拔（米）"]) == birth["altitude"] and row["夏令时"] == "关闭"
        assert f'{row["经度"]}, {row["纬度"]}' in path.read_text(encoding="utf-8")
        if mean:
            assert birth == samples._parse_birth_data(root / "默认" / path.name)
        for _, _, index, label in nadyamsa_rows(path):
            assert names.setdefault(index, label) == label, (path, index)


def reference(path: Path, tmp_dir: Path):
    source = path.with_suffix(".pdf")
    with fitz.open(source) as doc:
        assert len(doc) == 11, source
        page = tmp_dir / f"{path.parent.name}-{path.stem}-pdf.txt"
        page.write_text(pdf.extract_birth_and_positions(doc[0]), encoding="utf-8")
        birth = samples._parse_birth_data(path)
        birth["ayanamsa"] = None
        assert samples._parse_birth_data(page) == birth, source
        assert samples._parse_reference_longitudes(page) == samples._parse_reference_longitudes(path)
        diagrams = pdf._chart_placements([doc[0]])
        metrics = pdf._extract_metrics(doc, source, include_lagnas=False)
    return path.read_text(encoding="utf-8") + "\n" + metrics, diagrams


def sidecar(path: Path, kind: str) -> str:
    return path.with_name(f"{path.stem}-{kind}.txt").read_text(encoding="utf-8").strip()


def nadyamsa_rows(path: Path):
    seen = set()
    for line in sidecar(path, "D150").splitlines()[2:]:
        key, division, index, name = re.fullmatch(r"(.+?)\s+(\d+)\s+(\d+)\s+(.+)", line).groups()
        key = "Yogi Sphuta" if key == "Yoga Sphuta" else key.removesuffix(" (Sun-Moon)")
        key = key.removesuffix(" (R)")
        assert key not in seen and name.strip()
        seen.add(key)
        yield key, int(division), int(index), name
    assert len(seen) == 56, path


def shadbala(path: Path):
    lines = sidecar(path, "Shadbala").splitlines()[2:]
    assert len(lines) == 7
    for i, line in enumerate(lines):
        name, rupas, *parts = line.split()
        assert name == samples.MAIN_BODIES[i + 1]
        yield i, name, float(rupas), dict(zip(COMPONENTS, map(float, parts), strict=True))


def maha(path: Path):
    text = sidecar(path, "Vimsottari")
    rows = re.findall(r"^ *(\w+): (\S+) \((\S+)\) - (\S+) \((\S+)\) *$", text, re.M)
    assert len(rows) == 9, path
    return [
        (name, datetime.strptime(d + " " + t, "%Y-%m-%d %H:%M:%S"),
         datetime.strptime(ed + " " + et, "%Y-%m-%d %H:%M:%S"))
        for name, d, t, ed, et in rows
    ]


def maha_differences(bundle):
    expected = maha(bundle["path"])
    vedic = bundle["chart"]["vedic"]
    actual = vedic["vimsottari_maha"]
    assert len(actual) == len(expected)
    assert len({row[0] for row in expected}) == 9
    for i, (row, (name, start, end)) in enumerate(zip(actual, expected)):
        assert name == row["maha"] == vedic["vimsottari"][9 * i]["maha"]
        assert start.date().isoformat() == vedic["vimsottari"][9 * i]["start"]
        assert row["start"][:10] == vedic["vimsottari"][9 * i]["start"]
        assert start < end and row["start"] < row["end"]
        if i:
            assert start == expected[i - 1][2] and row["start"] == actual[i - 1]["end"]
        for field, reference_time in (("start", start), ("end", end)):
            got = datetime.fromisoformat(row[field])
            yield name, field, reference_time, got, int((got - reference_time).total_seconds())


def solar_events(path: Path, birth: dict):
    text = path.read_text(encoding="utf-8")
    birth_date = datetime.fromisoformat(birth["date"])
    events = {}
    for field in ("Sunrise", "Sunset"):
        clock, other = re.search(
            rf"^{field}:\s+([\d:]+)(?: \((\w+ \d+)\))?", text, re.M,
        ).groups()
        day = birth_date
        if other:
            # 出生在元旦日出前时，原版只标注上年十二月的月日。
            year = birth_date.year - int(other.startswith("December") and birth_date.month == 1)
            day = datetime.strptime(f"{year} {other}", "%Y %B %d")
        events[field.lower()] = day.replace(
            **dict(zip(("hour", "minute", "second"), map(int, clock.split(":")), strict=True))
        ).isoformat(timespec="seconds")
    events["janma_ghatis"] = float(re.search(r"^Janma Ghatis:\s+([\d.]+)", text, re.M)[1])
    return events
