# -*- coding: utf-8 -*-
"""出生时 Panchanga 分类的边界与输入校验。"""

from __future__ import annotations

import pytest

from jhora_replication.panchanga import compute_birth_panchanga


def test_compute_birth_panchanga_wraps_phase_boundaries() -> None:
    result = compute_birth_panchanga(sun_longitude=359.0, moon_longitude=1.0)

    assert result["tithi"]["number"] == 1
    assert result["tithi"]["name"] == "Sukla Pratipat"
    assert result["karana"]["number"] == 1
    assert result["karana"]["name"] == "Kimstughna"
    assert result["nakshatra"]["number"] == 1
    assert result["yoga"]["number"] == 1


@pytest.mark.parametrize("value", [float("nan"), float("inf"), "bad"])
def test_compute_birth_panchanga_rejects_invalid_longitudes(value: object) -> None:
    with pytest.raises(ValueError, match="经度"):
        compute_birth_panchanga(sun_longitude=value, moon_longitude=0.0)  # type: ignore[arg-type]
