"""Test suite for verifying that all specified divisional charts are generated for key planets.

This file checks that each division listed in ``DIVISIONS`` appears in the varga
results for a set of core planets (Sun, Moon, Mars). The test ensures the
engine's post‑processing correctly populates the division data for each planet.
"""

import pathlib
import pytest
from jhora_replication.engine import generate_chart

# Resolve configuration path relative to the project root.
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "jhora.ini"

# Constants – keep at module level for clarity and style compliance.
DIVISIONS = ["D5", "D8", "D11", "D108", "D150"]
PLANETS = ["Sun", "Moon", "Mars"]

@pytest.fixture(scope="module")
def birth_data() -> dict:
    """Sample birth data used for chart generation in tests."""
    return {
        "date": "1987-02-16",
        "time": "02:10:00",
        "timezone": 8,
        "lat": 35.7,
        "lon": 117.91666666666667,
        "altitude": 0,
    }

@pytest.mark.parametrize("division", DIVISIONS)
@pytest.mark.parametrize("planet", PLANETS)
def test_division_populated(division, planet, birth_data):
    """Assert that each ``division`` is present for ``planet`` in the generated chart.

    Args:
        division: The division identifier (e.g., "D5").
        planet: The planetary body whose varga dictionary is examined.
        birth_data: Fixture providing sample natal data.
    """
    chart = generate_chart(birth_data, config_path=str(CONFIG_PATH))
    vargas = chart.get("vargas", {})
    planet_divs = vargas.get(planet, {})
    assert division in planet_divs, f"{division} missing in {planet} vargas"
    value = planet_divs[division]
    assert isinstance(value, dict), f"{division} for {planet} should contain a result"
    assert {"rasi", "longitude"} <= set(value), f"{division} for {planet} is incomplete"
