"""Tests for JHora house-system configuration and equal-house geometry."""

import pathlib

import pytest

from jhora_replication import aux_markers
from jhora_replication.config import load_config
from jhora_replication.engine import generate_chart
from jhora_replication.jhora_config import HouseTypeWanted, get_config

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "jhora.ini"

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
    chart = generate_chart(birth_data, config_path=str(PROJECT_ROOT / "config" / "jhora.ini"))
    # Reference lagna from zhao.txt: 17 Sc 49' 14.19" -> decimal ~17.8206
    expected = 17 + 49/60 + 14.19/3600
    assert abs(chart["lagna"] - expected) <= 5


def test_cusps_length(config, birth_data):
    """30° 等宫制应返回 12 个连续宫位参考经度。"""
    chart = generate_chart(birth_data, config_path=str(PROJECT_ROOT / "config" / "jhora.ini"))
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


def test_arudha_node_flags_are_forwarded_from_config(
    birth_data: dict,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    """Arudha 计算必须使用当前 INI 中实际生效的节点开关。"""
    config_text = CONFIG_PATH.read_text(encoding="utf-8")
    config_text = config_text.replace("HousesFromNodesReversed=1", "HousesFromNodesReversed=0")
    config_text = config_text.replace("NodesInArudhas=1", "NodesInArudhas=0")
    config_path = tmp_path / "jhora.ini"
    config_path.write_text(config_text, encoding="utf-8")

    received: dict[str, bool] = {}

    def capture_flags(*args, **kwargs):
        received.update(kwargs)
        return {}

    monkeypatch.setattr(aux_markers, "compute_aux_markers", capture_flags)
    generate_chart(
        {**birth_data, "include_extended_metrics": True},
        config_path=config_path,
    )

    assert received == {
        "nodes_in_arudhas": False,
        "houses_from_nodes_reversed": False,
    }


def test_generate_chart_reports_configured_flags(birth_data: dict) -> None:
    """结果必须保留当前 INI 中实际应用的五个关键标志。"""
    chart = generate_chart(birth_data, config_path=CONFIG_PATH)
    expected = {
        "DivLongFromEndToo",
        "Use1DegInD30ForDivLong",
        "MandiInSaturnPortion",
        "GulikaInSaturnPortion",
        "TrueTajaka",
    }
    assert expected <= set(chart.get("__applied_flags", []))
