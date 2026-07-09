"""Tests for house system configuration flags.

Ensures that the INI parsing correctly captures enum-like settings such as
`HouseTypeWanted` and `HouseCuspsInMiddle`.
"""

import pathlib
import pytest
from jhora_replication.config import load_config
from jhora_replication.engine import generate_chart

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "配置" / "jhora.ini"

@pytest.fixture(scope="module")
def config():
    return load_config(str(CONFIG_PATH))

def test_house_system_flags(config):
    # Expected values from the INI (both set to 1)
    assert config["enums"].get("HouseTypeWanted") == 1
    assert config["enums"].get("HouseCuspsInMiddle") == 1


def test_lagna_value(config, birth_data):
    """Verify that lagna value is close to the JHora reference."""
    chart = generate_chart(birth_data, config_path=str(PROJECT_ROOT / "配置" / "jhora.ini"))
    # Reference lagna from zhao.txt: 17 Sc 49' 14.19" -> decimal ~17.8206
    expected = 17 + 49/60 + 14.19/3600
    assert abs(chart["lagna"] - expected) <= 5

def test_cusps_length(config, birth_data):
    """Verify that cusps list is present and has 12 entries for Placidus‑Koch."""
    chart = generate_chart(birth_data, config_path=str(PROJECT_ROOT / "配置" / "jhora.ini"))
    assert "cusps" in chart
    assert isinstance(chart["cusps"], list)
    assert len(chart["cusps"]) == 12
