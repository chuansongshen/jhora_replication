import pytest
from jhora_replication.engine import generate_chart

def test_float_timezone_is_accepted():
    birth_data = {
        "date": "1990-01-01",
        "time": "12:00",
        "timezone": 8.0,  # 浮点时区
        "lat": 23.5,
        "lon": 120.0,
    }
    result = generate_chart(birth_data)
    assert isinstance(result, dict)
    assert "vedic" in result and "pyjhora" in result
