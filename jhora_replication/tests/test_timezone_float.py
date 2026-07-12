from jhora_replication.engine import generate_chart

import pytest


@pytest.mark.parametrize("timezone_value", [8, 8.0, 5.5, -5.0])
def test_numeric_timezone_is_accepted(timezone_value: int | float) -> None:
    birth_data = {
        "date": "1990-01-01",
        "time": "12:00",
        "timezone": timezone_value,
        "lat": 23.5,
        "lon": 120.0,
        "include_extended_metrics": False,
    }
    result = generate_chart(birth_data)
    assert result["vedic"]["planet_longitudes"]
