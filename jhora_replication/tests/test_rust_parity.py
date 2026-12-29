"""Rust 与 Python 的公开行为对照。以下输入不计入 JHora 原版样本。"""

import struct
from pathlib import Path

import pytest
from jhora.horoscope.chart import charts

from jhora_replication.config import load_config
from jhora_replication.dasa_ext import SIGN_ABBR
from jhora_replication.engine import generate_chart
from jhora_replication.varga import compute_vargas
from rust.scripts import install_de431_bsp as bsp

CONFIG = Path(__file__).resolve().parents[2] / "config" / "jhora.ini"


def test_historical_chart_survives_mode_switch():
    """历史盘使用长期恒星时，穿插现代模式后，角度与交运时刻都应可复现。"""
    birth = {
        "date": "1832-09-20",
        "time": "12:27:05",
        "timezone": 0,
        "lat": 15.4,
        "lon": -12.25,
        "include_extended_metrics": False,
    }
    first = generate_chart(birth, CONFIG)["vedic"]
    modern = generate_chart({**birth, "jhora_compatibility": "MODERN"}, CONFIG)["vedic"]
    again = generate_chart(birth, CONFIG)["vedic"]
    assert first["planet_longitudes"] != modern["planet_longitudes"]
    assert first["planet_longitudes"] == again["planet_longitudes"]
    assert first["vimsottari_maha"] == again["vimsottari_maha"]
    assert first["vimsottari_maha"][0]["start"].split("T")[0] == "1814-04-24"


def test_mixed_pik_same_sign():
    chart = generate_chart(
        {
            "date": "2025-03-25",
            "time": "12:00:00",
            "timezone": 8,
            "lat": 39.9,
            "lon": 116.4,
        }
    )
    assert chart["vedic"]["chara_karakas"]["PiK"] == "Sun"


def test_non_parasara_drik_and_house_order(tmp_path):
    config = tmp_path / "jhora.ini"
    config.write_text(
        CONFIG.read_text(encoding="utf-8").replace(
            "AspectEvalAsPerParasara=1", "AspectEvalAsPerParasara=0"
        ),
        encoding="utf-8",
    )
    chart = generate_chart(
        {
            "date": "20250322",
            "time": "020303",
            "timezone": 8,
            "lat": 39.9,
            "lon": 116 + 23 / 60,
            "include_extended_metrics": True,
        },
        config,
    )
    assert [chart["shadbala"][p]["drik"] for p in range(7)] == [
        -14.73,
        3.69,
        -27.91,
        -14.03,
        -37.19,
        -14.46,
        -15.74,
    ]
    houses = sorted(
        chart["vedic"]["bhava_bala"]["houses"], key=lambda h: h["bhava_bala"]
    )
    assert [h["house"] for h in houses] == [2, 3, 4, 1, 7, 8, 9, 10, 5, 12, 6, 11]


def test_exact_varga_edges_match_python():
    result = compute_vargas(
        {"five": 5.0, "ten": 10.0},
        load_config(CONFIG),
        charts_mod=charts,
        sign_abbr=SIGN_ABBR,
    )
    assert result["five"]["D30"]["rasi"] == "Ar"
    assert [result["ten"][f"D{n}"]["rasi"] for n in (9, 27, 108, 150)] == [
        "Ge",
        "Sg",
        "Ge",
        "Ta",
    ]


def _synthetic_spk(path: Path) -> None:
    """每个天体用一条常量记录，独立验证裁剪器，不依赖下载的星历。"""
    data = bytearray(4096)
    struct.pack_into("<8sii", data, 0, b"DAF/SPK ", 2, 6)
    data[88:96] = b"LTL-IEEE"
    struct.pack_into("<ddd", data, 1024, 0, 0, len(bsp.VEDIC_TARGETS))
    radius = 201 * 365.25 * 86400
    first = 385
    for index, (tid, name) in enumerate(bsp.VEDIC_TARGETS):
        struct.pack_into(
            "<dd6i",
            data,
            1048 + 40 * index,
            -radius,
            radius,
            tid,
            3 if tid == 301 else 0,
            1,
            2,
            first,
            first + 8,
        )
        struct.pack_into("40s", data, 2048 + 40 * index, name.encode())
        struct.pack_into(
            "<9d", data, (first - 1) * 8, 0, radius, 1, 2, 3, -radius, 2 * radius, 5, 1
        )
        first += 9
    struct.pack_into("<iii", data, 76, 2, 2, first)
    path.write_bytes(data)


def test_bsp_custom_window_and_atomic_failure(tmp_path):
    source, target = tmp_path / "source.bsp", tmp_path / "mobile.bsp"
    _synthetic_spk(source)
    with pytest.raises(bsp.De431InstallError, match="DAF/SPK"):
        bsp.verify_slice(CONFIG, 1900, 2100)
    _, digest = bsp.build_de431_slice(
        target,
        start_year=1900,
        end_year=2030,
        births=True,
        local_source=source,
    )
    assert bsp.verify_slice(target, 1900, 2030, births=True, sha256=digest) == digest
    original = target.read_bytes()
    with pytest.raises(bsp.De431InstallError, match="SHA-256"):
        bsp.verify_slice(target, 1900, 2030, births=True, sha256="0" * 64)
    with pytest.raises(bsp.De431InstallError, match="覆盖不足"):
        bsp.build_de431_slice(
            target,
            start_year=1900,
            end_year=2100,
            births=True,
            local_source=source,
        )
    with pytest.raises(bsp.De431InstallError, match="SHA-256"):
        bsp.build_de431_slice(target, local_source=source)
    assert target.read_bytes() == original
    assert not list(tmp_path.glob("*.bsp.tmp"))
