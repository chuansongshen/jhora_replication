"""jhora_replication package

Provides generate_chart(birth_data, config_path="config/jhora.ini") -> dict
"""

from .engine import generate_chart

# Exported symbols for the package
__all__ = ["generate_chart"]
