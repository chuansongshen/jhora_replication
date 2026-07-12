# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

English | [简体中文](README.zh-CN.md)

`jhora_replication` is a Python project that aims to replicate the core chart calculation behavior of Jagannatha Hora, also known as JHora. It provides a programmatic `generate_chart` entry point for producing structured Vedic astrology chart data from birth details and a JHora-style configuration file.

This project is an independent open-source implementation. It is not affiliated with, endorsed by, or distributed by the Jagannatha Hora project.

## Current Accuracy Against Jagannatha Hora

All modules use one acceptance specification: [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md).

**Judgment rule (§3.2 / §3.3 / §10):** the formal pass upper bound is the **diagnostic line**. Values inside the diagnostic band (between the tighter target line and the diagnostic line) and allowed boundary cases (e.g. date-only Dasha off by ≤1 calendar day) count as **Pass**. Discrete mismatches or errors above the diagnostic line are **Fail**. Reference-invalid / not-yet-accepted items are neither pass nor fail.

Re-verified on 2026-07-12 against ten versioned JHora text exports under `cases/`: **`case1.txt` … `case10.txt`**.

- Current chart setting: **`Calculation Options as recommended by author`**; the reproducible values are stored in `config/jhora.ini`.
- True nodes (`true_nodes=True`) for all samples; `config/jhora.ini` case-compatible set (`D3Preference=0`, `D7Preference=0`, `UserSelectedAyanamsa=17`, etc.).
- case8–10 re-integrated with the same INI Varga methods; DigBala is exact on all ten charts.
- Pytest: full suite **`501 passed`**; formal suite **`221 passed`**; **0 failures, 0 xfails, 0 skipped**.

### Formal acceptance model

- Continuous values: error ≤ **diagnostic line** → Pass (tighter “target” lines are for reporting only).
- Rasi, Nakshatra, Pada, Varga placement, and Dasha stage names/order must match exactly.
- Boundary / diagnostic-band cases that still satisfy the rules above → Pass (including date-only Dasha with ≤1 calendar-day difference).
- A/B/C grades are not used; a majority of close values cannot replace item-by-item acceptance.
- Formal assert limits follow section 10’s diagnostic column (e.g. ordinary planets `36″`, Moon `10″`, special Lagna/Upagraha `5′`, Bhava Bala `0.03 Rupa`, date-only Dasha ≤1 day).

### Measured results

| Area | Measured vs JHora | Formal target (pass = ≤ diagnostic) | Status |
| --- | --- | --- | --- |
| Ordinary planetary longitudes (excluding Moon) | Max `0.012″`, mean `0.004″` (60 values) | Formal ≤36″ (target ≤10″) | ✅ Pass |
| Moon longitude | Max `0.061″`, mean `0.019″` (10 values) | Formal ≤10″ (target ≤1″) | ✅ Pass |
| Lagna | Max `0.008″`, mean `0.005″` | Formal ≤1′ (target ≤30″) | ✅ Pass |
| Rahu / Ketu | Max `0.460″`, mean `0.279″` (20 values) | Formal ≤36″ (target ≤10″) | ✅ Pass |
| Nakshatra / Pada / Rasi / Navamsa labels | `400` checks (10×10×4), `0` mismatches | Must match | ✅ Pass |
| Birth Panchanga | Tithi / Nakshatra / Yoga / Karana names, numbers, and displayed % match | Names/numbers must match | ✅ Pass |
| Config-compatible Vargas D2–D144 | `2,200` placements match under current INI | Every comparable placement must match | ✅ Pass |
| Time-based Upagrahas (Maandi, Gulika, Kaala, …) | Max `1.022′`, mean `0.359′` (60 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Solar Upagrahas | Max `0.0001′`, mean `0.0001′` (50 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Bhava / Hora / Ghati / Vighati Lagna | `40` values: max `0.033′`, mean `0.007′` | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Varnada / Sree / Indu Lagna | `30` values: max `0.311′`, mean `0.060′` | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Kunda | Max `0.0075′`, mean `0.0037′` (10 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Pranapada | Max `0.361′`, mean `0.140′` (10 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Sphutas (typed, §8.3) | Important max `0.008′` (n=30); ordinary/multi-sum max `0.621′`, mean `0.198′` (n=60) | Important formal ≤2′; ordinary/multi formal ≤5′ | ✅ Pass |
| Vimsottari / Ashtottari | Vimsottari `810/810` exact; Ashtottari `638/640` exact + `2` date-only 1-day (counts as pass) | Names/order exact; date-only ≤1 day passes | ✅ Pass |
| Tested Ashtakavarga scope | Bhinna `960/960`, Graha Pinda `70/70` | Exact integer match | ✅ Pass |
| DigBala | All `120/120` house values across 10 references match exactly | Formal difference ≤1 virupa | ✅ Pass |
| DrigBala | All `120/120` values pass; max difference `0.02 virupa` (`0.00033 Rupa`) | Formal ≤0.03 Rupa | ✅ Pass |
| Lord’s bala / Bhava total | All 10 references execute; Lord’s and total max differences are both `0.0044 Rupa`; rankings match in `10/10` cases | Formal ≤0.03 Rupa; ranking must match | ✅ Pass |
| Extended Dasa (Kendradi / Drig / Shoola / Niryana / Yogini / Tribhagi) | All `60/60` chart-system comparisons pass; every stage name and order matches | Names/order exact; date-only ≤1 day passes | ✅ Pass |
| AL / A2–A11 / UL | All `120/120` values across 10 references pass; max difference `0.0154′` (`0.926″`), mean `0.000612′` (`0.0367″`); all signs match | Formal ≤5′ (target ≤1′); signs exact | ✅ Pass |
| BB (Bhrigu Bindu) | Max `0.261″` | Formal ≤1′ (target ≤10″) | ✅ Pass |

### Notes and extended output

- Varga quality is judged by **boundary consistency**, not average error alone.
- Real-world birth-time uncertainty does not relax software replication thresholds.
- Common mismatch sources: Ayanāṃśa, true vs mean nodes, coordinates, timezone/DST, Varga rules.
- The passing Moon and node measurements require the pinned DE431 Swiss Ephemeris data and JHora 8 compatibility mode; silent Moshier fallback is rejected by the formal tests.
- Lagna now uses the tropical ascendant minus JHora's displayed ayanamsa. Sunrise-based points use the true Sun's centre crossing the true horizon, matching JHora's configured sunrise definition.
- Custom Ayanamsa is anchored at UTC, and main Dasha under the current configuration uses tropical solar years; this removes date crossings caused by local-time anchoring and the wrong year scale.
- The text charts provide strict D2–D144 references under the current INI.
- Vimsottari / Ashtottari full-stage comparison covers case1–10.
- Time-based Upagraha max may exceed the tighter `1′` target but stays under the formal `5′` diagnostic bound → Pass.
- Every valid DigBala, full Bhava, extended Dasa, and Arudha reference executes; no valid-reference mismatch is hidden by `skip` or `xfail`.
- Arudha equal-house midpoint exceptions, dynamic Scorpio/Aquarius co-lords, and reversed node advancement follow the active JHora settings.

**How to enable:** `birth_data["include_extended_metrics"] = True` (default `False`).

**Code:** `jhora_replication/bala.py`, `dasa_ext.py`, `aux_markers.py`; tests in `tests/test_bhava_bala_dasa_extensions.py`.

**References:** metrics sections embedded in `cases/case1.txt` … `case10.txt`. Formal targets: [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md).

#### Extended output keys

| Key | Content |
| --- | --- |
| `vedic["bhava_bala"]` | 12-house table: `bhava_bala`, `in_rupas`, `lords_bala`, `digbala`, `drigbala` |
| `vedic["extended_dasa"]` | `lagna_kendradi`, `drigdasa`, `shoola`, `niryana_shoola`, `yogini`, `vimsottari_tribhagi` (+ `*_maha_sequence`) |
| `vedic["aux_markers"]` | `AL`, `A2`–`A11`, `UL`, `SL`, `BB`, `PP` (also merged into `planet_longitudes`) |
| `vedic["panchanga"]` | Birth Tithi, Nakshatra, Yoga, and Karana with number and fraction/percent left |
| `vedic["calculation_config"]` | Effective ayanamsa, node mode, house-system id/name, cusp placement, aspect rule, and source year settings |
| top-level `vargas` | Configured D2–D150 placements, in-Varga longitude, and selected method |
| top-level `mc` / `cusps` | Sidereal MC and 12 reference longitudes for the configured 30° equal-house system |

#### Reference coverage notes

- Panchanga transition times: not in exports.
- D150: no printed reference.
- Ephemeris: pinned DE431 data; runtime Swiss Ephemeris `2.10.03` (reference environment notes `2.02.01`).
- Re-verified 2026-07-12 (case1–10): formal **`221 passed`**; full **`501 passed`**; **0 failures, 0 xfails, 0 skipped**.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test,dev]"
python scripts/install_ephemeris.py
```

Requires Python 3.10 or newer. The final command installs and validates the two pinned DE431 Swiss Ephemeris data files needed for the formal Moon/node accuracy. For an offline installation, pass `--source-dir /path/to/files`.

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
    # Optional: Bhava Bala, Kendradi/Drigdasa/Shoola/Yogini/Tribhagi, AL/A2–A11/UL…
    "include_extended_metrics": True,
}

chart = generate_chart(birth, config_path="config/jhora.ini")
print(chart["vedic"]["planet_longitudes"])
print(chart["vedic"]["panchanga"]["tithi"])
print(chart["vargas"]["Moon"]["D9"])
print(chart["vedic"]["bhava_bala"]["digbala"])
print(chart["vedic"]["extended_dasa"]["lagna_kendradi_maha_sequence"])
print(chart["vedic"]["aux_markers"]["A2"])
```

## Validation

```bash
python -m pytest jhora_replication/tests
```

- Core JHora comparison tests use samples under `cases/case1.txt` … `case10.txt`.
- Formal acceptance checks live in `jhora_replication/tests/test_formal_acceptance.py`.
- Formal numeric thresholds are centralized at the top of that file, as required by section 9.4 of the acceptance specification.
- Extended-metric tests live in `jhora_replication/tests/test_bhava_bala_dasa_extensions.py`.
- Arudha rule tests live in `jhora_replication/tests/test_aux_marker_rules.py`.
- Rebuild PDF metric extracts (if needed): `python scripts/extract_pdf_metrics.py`.

## Project Layout

| Path | Purpose |
| --- | --- |
| `jhora_replication/engine.py` | Main chart generation entry point |
| `jhora_replication/bala.py` | Bhava Bala (Dig / Lord / Drig / total) |
| `jhora_replication/dasa_ext.py` | Kendradi, Drigdasa, Shoola, Niryana Shoola, Yogini, Tribhagi |
| `jhora_replication/aux_markers.py` | AL, A2–A11, UL, SL, BB, PP |
| `jhora_replication/panchanga.py` | Birth Tithi, Nakshatra, Yoga, and Karana |
| `jhora_replication/varga.py` | JHora-configured divisional chart methods and placements |
| `jhora_replication/config.py` | Runtime configuration loading |
| `jhora_replication/jhora_config.py` | JHora INI parsing |
| `jhora_replication/postprocess.py` | Result normalization after calculation |
| `jhora_replication/tests/` | Pytest regression tests |
| `scripts/extract_pdf_metrics.py` | Extract metrics from `cases/*.pdf` |
| `config/jhora.ini` | Default JHora-style configuration |
| `cases/` | Versioned Jagannatha Hora comparison exports (`case1.txt` … `case10.txt`) |

## License

This project is released under the [MIT License](LICENSE), a permissive open-source license.
