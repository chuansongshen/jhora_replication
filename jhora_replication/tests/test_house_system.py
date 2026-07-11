"""Tests for JHora house-system configuration and equal-house geometry."""

import pathlib

import pytest

from jhora_replication.config import load_config
from jhora_replication.engine import generate_chart
from jhora_replication.jhora_config import HouseTypeWanted, get_config

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "配置" / "jhora.ini"

@pytest.fixture(scope="module")
def config():
    return load_config(str(CONFIG_PATH))


def test_house_system_flags(config):
    # Expected values from the INI (both set to 1)
    assert config["enums"].get("HouseTypeWanted") == 1
    assert config["enums"].get("HouseCuspsInMiddle") == 1


def test_jhora_house_type_one_means_equal_houses():
    """JHora 8.0 菜单中的编号 1 是 30° 等宫制。"""
    config = get_config(CONFIG_PATH)
    assert config.enums["HouseTypeWanted"] is HouseTypeWanted.EQUAL


def test_lagna_value(config, birth_data):
    """Verify that lagna value is close to the JHora reference."""
    chart = generate_chart(birth_data, config_path=str(PROJECT_ROOT / "配置" / "jhora.ini"))
    # Reference lagna from zhao.txt: 17 Sc 49' 14.19" -> decimal ~17.8206
    expected = 17 + 49/60 + 14.19/3600
    assert abs(chart["lagna"] - expected) <= 5


def test_cusps_length(config, birth_data):
    """30° 等宫制应返回 12 个连续宫位参考经度。"""
    chart = generate_chart(birth_data, config_path=str(PROJECT_ROOT / "配置" / "jhora.ini"))
    assert "cusps" in chart
    assert isinstance(chart["cusps"], list)
    assert len(chart["cusps"]) == 12
    assert all(value is not None for value in chart["cusps"])
    lagna = chart["vedic"]["planet_longitudes"]["Lagna"]
    for index, cusp in enumerate(chart["cusps"]):
        assert (float(cusp) - lagna) % 360 == pytest.approx(index * 30)


def test_midheaven_is_exposed(config, birth_data):
    """MC 是正式验收项，输出不应再缺失。"""
    chart = generate_chart(birth_data, config_path=CONFIG_PATH)
    assert 0.0 <= chart["mc"] < 360.0


def test_effective_house_and_aspect_config_is_reported(config, birth_data):
    """影响 Bhava/Shadbala 的实际配置必须随结果返回。"""
    chart = generate_chart(birth_data, config_path=CONFIG_PATH)
    metadata = chart["vedic"]["calculation_config"]

    assert metadata["house_type_id"] == 1
    assert metadata["house_type"] == "EQUAL"
    assert metadata["house_cusps_in_middle"] is True
    assert metadata["aspect_eval_as_per_parasara"] is True
