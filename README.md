# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

English | [简体中文](README.zh-CN.md)

`jhora_replication` is a Python project that aims to replicate the core chart calculation behavior of Jagannatha Hora, also known as JHora. It provides a programmatic `generate_chart` entry point for producing structured Vedic astrology chart data from birth details and a JHora-style configuration file.

This project is an independent open-source implementation. It is not affiliated with, endorsed by, or distributed by the Jagannatha Hora project.

## Current Accuracy Against Jagannatha Hora

The figures below were measured against 14 local Jagannatha Hora text exports in `cases/` on 2026-07-09. Angular values are in degrees. Dasha values are start-date differences in calendar days.

| Area | Compared items | Difference from Jagannatha Hora |
| --- | --- | --- |
| Core longitudes | Lagna, Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu | Max `0.006946°`, mean `0.000605°` |
| Rahu / Ketu | Node longitudes | Max `0.006946°`, mean `0.001869°` |
| Upagrahas | Maandi, Gulika, Kaala, Mrityu, Artha Prahara, Yama Ghantaka | Max `0.016405°`, mean `0.005475°` |
| Solar Upagrahas | Dhooma, Vyatipata, Parivesha, Indra Chapa, Upaketu | Max `0.000125°`, mean `0.000022°` |
| Special Lagnas | Bhava, Hora, Ghati, Sree, Pranapada, Indu, Bhrigu Bindu, Varnada, Kunda | Max `0.616307°`, mean `0.135944°` |
| Sunrise-based Lagnas | Bhava Lagna, Hora Lagna, Ghati Lagna | Max `0.616307°`, mean `0.336935°` |
| Pranapada Lagna | Pranapada Lagna | Max `0.105367°`, mean `0.056318°` |
| Sphutas | Prana, Deha, Tithi, Yoga, Avayoga, Rahu Tithi, Kshetra, Beeja, TriSphuta | Max `0.036545°`, mean `0.003323°` |
| Rasi / Nakshatra / Pada / Navamsa labels | Main bodies | `0` mismatches |
| Vimsottari Dasha | First 18 rows per sample | Max `4` days, mean `1.762` days, `0` sequence mismatches, `0` rows over 4 days |
| Ashtottari Dasha | First 18 rows per sample | Max `4` days, mean `1.560` days, `0` sequence mismatches, `0` rows over 4 days |
| Ashtakavarga | Bhinna rows, Bhinna cells, Graha Pinda | `0` differences |

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test,dev]"
```

Requires Python 3.10 or newer.

## Usage

```python
from jhora_replication import generate_chart

birth = {
    "date": "1990-01-01",
    "time": "12:00:00",
    "timezone": 8,
    "lat": 39.9042,
    "lon": 116.4074,
    "altitude": 0,
}

chart = generate_chart(birth, config_path="配置/jhora.ini")
print(chart["vedic"]["planet_longitudes"])
```

## Validation

```bash
python -m pytest jhora_replication/tests
```

The JHora comparison tests use local exported samples under `cases/`.

## Project Layout

| Path | Purpose |
| --- | --- |
| `jhora_replication/engine.py` | Main chart generation entry point |
| `jhora_replication/config.py` | Runtime configuration loading |
| `jhora_replication/jhora_config.py` | JHora INI parsing |
| `jhora_replication/postprocess.py` | Result normalization after calculation |
| `jhora_replication/tests/` | Pytest regression tests |
| `配置/jhora.ini` | Default JHora-style configuration |
| `cases/` | Local Jagannatha Hora comparison exports |

## License

This project is released under the [MIT License](LICENSE), a permissive open-source license.
