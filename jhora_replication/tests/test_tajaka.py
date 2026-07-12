# -*- coding: utf-8 -*-
"""Tests for Tajaka solar motion and sidereal year constants.

This test ensures that the post‑processing step for the Tajaka calculations adds the required keys to the resulting chart.
"""

import pathlib
import pytest
from jhora_replication.engine import generate_chart

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "jhora.ini"

def test_tajaka_solar_motion_and_sidereal_year(birth_data):
    """Verify Tajaka post‑process adds the expected fields.

    The ``generate_chart`` function applies the post‑processing defined in
    ``jhora_replication.postprocess``. After generation, the ``tajaka`` mapping
    should contain ``solar_motion`` set to ``"exact"`` and ``sidereal_year`` set
    to ``365.256364``.
    """
    # Ensure the tajaka mapping exists before checking its contents
    chart = generate_chart(birth_data, config_path=CONFIG_PATH)
    # Use get to avoid KeyError if tajaka is missing; test will still fail on missing expected fields.
    tajaka = chart.get("tajaka", {})
    assert tajaka, "generate_chart 未返回 tajaka 键或其子映射为空"
    assert tajaka.get("solar_motion") == "exact", "Tajaka solar_motion not set to 'exact'"
    assert tajaka.get("sidereal_year") == 365.256364, "Tajaka sidereal_year constant incorrect"
