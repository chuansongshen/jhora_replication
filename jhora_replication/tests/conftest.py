import pathlib
import pytest

# Ensure repository root is on sys.path for imports
import sys, os

top = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if top not in sys.path:
    sys.path.insert(0, top)

@pytest.fixture(scope="module")
def birth_data() -> dict:
    """Birth data matching the reference chart in ``zhao.txt``."""
    return {
        "date": "1987-02-16",
        "time": "02:10:00",
        "timezone": 8,
        "lat": 35.7,
        "lon": 117.91666666666667,
        "altitude": 0,
    }
