# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

English | [简体中文](README.zh-CN.md)

`jhora_replication` is a Python project that aims to replicate the core chart calculation behavior of Jagannatha Hora, also known as JHora. It provides a programmatic `generate_chart` entry point for producing structured Vedic astrology chart data from birth details and a JHora-style configuration file.

This project is an independent open-source implementation. It is not affiliated with, endorsed by, or distributed by the Jagannatha Hora project.

## Current Accuracy Against Jagannatha Hora

All modules use one acceptance specification: [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md).

**Judgment rule (§3.2 / §3.3 / §10):** the formal pass upper bound is the **diagnostic line**. Values inside the diagnostic band (between the tighter target line and the diagnostic line) and allowed boundary cases (e.g. date-only Dasha off by ≤1 calendar day) count as **Pass**. Discrete mismatches or errors above the diagnostic line are **Fail**. Reference-invalid / not-yet-accepted items are neither pass nor fail.

The suite covers **42 birth inputs and 47 reference exports**. Five of the 22 new inputs also have mean-node controls. **2,149 tests passed**, including **1,782 formal checks**, with no failures, skips or expected failures.

- All 470 main chart longitudes match at the printed precision of 0.01″. All 75,482 Dasha rows match in names, order and start date.
- The new exports match all 1,134 printed Shadbala components and all 1,512 D150 Division and Index pairs. Of the 486 Vimsottari start and end timestamps, 275 match to the second and 211 differ by one second. Adjacent periods share an endpoint, counted in both columns.
- The new batch uses the same default INI but prints different divisional methods. Pass `jhora_profile="traditional"` and `include_extended_metrics=True` in the birth data to reproduce it. The table below covers the original 20 charts with the default `ini` profile.

### Original 20 charts

- The shipped INI sets `TrueNodes=1`, `UserSelectedAyanamsa=21`, `D3Preference=0`, and `D7Preference=0`. All main positions are tested using birth data and the INI alone. The maximum difference from the ten printed ayanamsas was `0.0049″`.
- Supported ayanamsa IDs are 17 (True Citra) and 21 (True Pushya), checked against the [empirical JHora INI mapping](https://github.com/normalmystic/JHoraKit/blob/main/JHoraInternals.md). The offset `DeltaFromUserSelectedAyanamsa` is in degrees. An explicit `ayanamsa` overrides both selection and offset. An explicit `true_nodes` overrides the node setting.
- With the default INI, all 720 Vimsopaka scores match at the precision of the printed tables. All 80 sets of top-ranked planets agree.
- With extended metrics enabled, all 32,120 rows across 12 Dasha systems and 20 charts match in names, order and start date. Reusing the printed ayanamsas in ten text cases while leaving the PDFs unchanged gives 32,113 exact dates and seven one-day differences across five charts. The table below uses the default INI.

### Formal acceptance model

- The diagnostic limits define formal compatibility. Separate precision checks in section 9.5 require an exact date match for every period under the default INI.
- Rasi, Nakshatra, Pada, Varga placement, and Dasha stage names/order must match exactly.
- Boundary / diagnostic-band cases that still satisfy the rules above → Pass (including date-only Dasha with ≤1 calendar-day difference).
- Default precision checks require grade A or higher. Of 2,770 comparable numeric fields, 2,758 match the printed values (S) and 12 meet the precision limits (A). All 200 main chart positions match at display precision. Dates and other discrete checks are counted separately.
- Formal assert limits follow section 10’s diagnostic column (e.g. ordinary planets `36″`, Moon `10″`, special Lagna/Upagraha `5′`, Bhava Bala `0.03 Rupa`, date-only Dasha ≤1 day).

### Measured results

| Area | Measured vs JHora | Formal target (pass = ≤ diagnostic) | Status |
| --- | --- | --- | --- |
| Ordinary planetary longitudes (excluding Moon) | Max `0.0050″`, mean `0.0027″` (120 values) | Formal ≤36″ (target ≤10″) | ✅ Pass |
| Moon longitude | Max `0.0047″`, mean `0.0023″` (20 values) | Formal ≤10″ (target ≤1″) | ✅ Pass |
| Lagna | Max `0.0048″`, mean `0.0022″` (20 values) | Formal ≤1′ (target ≤30″) | ✅ Pass |
| Rahu / Ketu | Max `0.00472″`, mean `0.0025″` (40 values) | Formal ≤36″ (target ≤10″) | ✅ Pass |
| Nakshatra / Pada / Rasi / Navamsa labels | All `800` main body labels match (20×10×4) | Must match | ✅ Pass |
| Birth Panchanga | All four names and numbers, printed percentages, and Hora lords match | Names/numbers must match | ✅ Pass |
| Config-compatible Vargas D2–D144 | All 2,200 text and 1,900 PDF placements match | Every comparable placement must match | ✅ Pass |
| Vimsopaka | 720 scores and percentages. Maximum differences of 0.005 points and 0.005 percentage points. All 80 sets of leaders agree | Printed precision, including ties | ✅ Pass |
| Vaiseshikamsas | All 360 cells in the ten- and sixteen-division tables agree. A blank indicates fewer than two favorable divisions | Exact printed counts | ✅ Pass |
| Chara Karaka and planetary states | 160 roles and 180 rows of age, alertness, mood and activity match | Exact match | ✅ Pass |
| Time-based Upagrahas (Maandi, Gulika, Kaala, …) | Max `0.00513″`, mean `0.0025″` (80 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Solar Upagrahas | Max `0.0050″`, mean `0.0030″` (50 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Bhava / Hora / Ghati / Vighati Lagna | Max `0.00499″`, mean `0.00258″` (80 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Varnada / Sree / Indu Lagna | Max `0.0049″`, mean `0.0025″` (50 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Kunda | Max `0.0133″`, mean `0.0081″` (10 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| Pranapada | Max `0.00432″`, mean `0.00219″` (10 values) | Formal ≤5′ (target ≤1′) | ✅ Pass |
| V2 to V12 | Maximum error of `0.0048″` across 110 longitudes | ≤5′ and matching categories | ✅ Pass |
| Sphutas (§8.3) | Maximum error of `0.00495″` for 40 important points and `0.00511″` for 100 ordinary or multi-sum points | ≤2′ for important points, ≤5′ for others | ✅ Pass |
| Vimsottari / Ashtottari | All 1,620 Vimsottari and 1,280 Ashtottari dates match | Names/order exact; date-only ≤1 day passes | ✅ Pass |
| Tested Ashtakavarga scope | All 1,920 Bhinna values, 480 Pinda values including Lagna, and 120 PDF SAV totals match | Exact integer match | ✅ Pass |
| Planetary Shadbala | All 700 cells match at two decimals. Maximum differences of 0.00495 virupa for totals and 0.00485 percentage points for strength. All distinguishable ranks agree | ≤0.01 per field and correct ranking | ✅ Pass |
| DigBala | All `240/240` values match exactly | Formal difference ≤1 virupa | ✅ Pass |
| DrigBala | Maximum difference of 0.00499 virupa (about 0.000083 Rupa) across 240 values | Formal ≤0.03 Rupa | ✅ Pass |
| Lord’s bala / Bhava total | Maximum errors of 0.00495 virupa for lords, 0.00536 virupa for totals and 0.00495 Rupa for the Rupa column. Across five columns 1,198 of 1,200 cells and all 20 rankings match | Formal ≤0.03 Rupa and correct ranking | ✅ Pass |
| Extended Dasa | Names, order and dates agree for all 29,220 rows across 200 tables | Names and order exact, dates within one day | ✅ Pass |
| AL / A2–A11 / UL | All 240 signs match. The 120 longitudes in text exports have max error `0.00495″`, mean `0.0026″` | Formal ≤5′ (target ≤1′); signs exact | ✅ Pass |
| BB (Bhrigu Bindu) | Max `0.00496″` across ten text exports | Formal ≤1′ (target ≤10″) | ✅ Pass |

### Notes and extended output

- Varga quality is judged by **boundary consistency**, not average error alone.
- Real-world birth-time uncertainty does not relax software replication thresholds.
- Common mismatch sources: Ayanāṃśa, true vs mean nodes, coordinates, timezone/DST, Varga rules.
- The passing Moon and node measurements require the pinned DE431 Swiss Ephemeris data and JHora 8 compatibility mode; silent Moshier fallback is rejected by the formal tests.
- Primary comparisons use birth details, the INI and an explicit calculation profile. JHora 8 compatibility uses the legacy ΔT table and True Pushya catalog, anchors the ayanamsa at birth UTC and applies the lunar coordinate conversion to the Moon and true nodes. See [sources and acceptance criteria](docs/JHora复刻验收标准.md#21-参考版本).
- All shipped `YearDefinition` entries are 3. The default profile uses tropical solar years. The traditional profile uses sidereal solar returns inferred from the new exports. Mixed year definitions across systems remain unverified.
- The time and longitude conventions, Mercury mean daily rate and annual corrections in planetary motion are inferred. The new exports cover 00, 01, 30 and 59 seconds within a minute, sub-minute coordinates and negative time zones. Two Bhava totals still differ at the last displayed digit, in house 8 of case13 and house 3 of case20.
- The suite checks all 22 divisional charts in each text export (D2 through D144) and all 19 in each PDF (D2 through D60), including the variants printed in chart titles.
- JHora 8 mode uses true solar center crossings, retains full elapsed time for Pranapada and adjusts the ayanamsa at each time-based Upagraha. Solar returns use ΔT for each period.
- Extended output covers all 68 position rows per text chart and all 18 per PDF. The field `Yoga Sphuta` corresponds to `Yoga Sphuta (Sun-Moon)`. The second printed `Yoga Sphuta` appears as `Yogi Sphuta`. Both `mrityu_sphuta` and `sookshma_trisphuta` remain available.
- Tests cover the first cycle of the four new systems under the shipped INI. Only case19 distinguishes the inferred Sudasa rule that prioritizes lord parity when multiple signs in a group contain exalted classical planets. The inferred 6° solar separation threshold for Kopita needs more boundary examples.
- The [Chara Karaka calculation](https://www.vedicastrologer.org/articles/c_karaka.pdf#page=4) and [activity states](https://www.vedicastrologer.org/articles/vedic_astro_textbook.pdf#page=204) follow P. V. R. Narasimha Rao’s descriptions.
- Every valid DigBala, full Bhava, extended Dasa, and Arudha reference executes; no valid-reference mismatch is hidden by `skip` or `xfail`.
- Arudha equal-house midpoint exceptions, dynamic Scorpio/Aquarius co-lords, and reversed node advancement follow the active JHora settings.

**How to enable:** `birth_data["include_extended_metrics"] = True` (default `False`).

**Code:** `jhora_replication/bala.py`, `dasa_ext.py`, `aux_markers.py`; tests in `tests/test_bhava_bala_dasa_extensions.py`.

The suite uses ten original text exports, ten original PDFs and 27 new export bundles. See the [acceptance specification](docs/JHora复刻验收标准.md).

#### Extended output keys

| Key | Content |
| --- | --- |
| `vedic["bhava_bala"]` | 12-house table: `bhava_bala`, `in_rupas`, `lords_bala`, `digbala`, `drigbala` |
| Top-level and `vedic` `shadbala` | Planet indices 0–6. `virupas` retains the legacy alias `rupas`. Use `in_rupas` for Rupa, `strength` for the full-precision ratio, `strength_percent` for the percentage, plus `ishta_phala` and `kashta_phala` |
| `vedic["ashtakavarga"]["pinda"]` | `sodhya`, `rasi` and `graha` each include Lagna and seven planets. Existing graha iterators now also see Lagna |
| `vedic["extended_dasa"]` | `lagna_kendradi`, `drigdasa`, `shoola`, `niryana_shoola`, `yogini`, `vimsottari_tribhagi`, `moola`, `kalachakra`, `narayana`, `sudasa` and `*_maha_sequence`. Kalachakra includes `maha_pada` and `antara_pada` |
| `vedic["aux_markers"]` | `SL`, `BB`, `PP` and, under the default profile, `AL`, `A2`–`A11`, `UL`. Longitudes also appear in `planet_longitudes` |
| `vedic["panchanga"]` | Birth Tithi, Nakshatra, Yoga, and Karana with number and fraction/percent left |
| `vedic["calculation_config"]` | Effective ayanamsa, node mode, house-system id/name, cusp placement, aspect rule, and source year settings |
| `vedic["chara_karakas"]`, `vedic["planet_states"]` | Role assignments and each planet’s age, alertness, moods and activity |
| `vimsopaka` at the top level and in `vedic` | Favorable division count, division names and score out of 20 by method and planet index (Sun 0 through Ketu 8) |
| top-level `vargas` | Configured D2–D150 placements, in-Varga longitude, and selected method |
| `vedic["nadyamsa"]` | Nonuniform D150 `division` and `index`, separate from the generic equal division chart |
| `vedic["solar_events"]`, `vedic["vimsottari_maha"]` | Local sunrise and sunset, Janma Ghatis, Hora Lord and nine local period boundaries with start and end timestamps |
| `vedic["arudha_signs"]` | Traditional extended results give AL through UL by sign without assigning inferred longitudes |
| `shadbala[p]["cheshta_bala"]` | Displayed motion strength. The total uses `chesta`, which is zero for the Sun and Moon |
| top-level `mc` / `cusps` | Sidereal MC and 12 reference longitudes for the configured 30° equal-house system |

#### Reference coverage notes

- Panchanga transition times: not in exports.
- The nonuniform D150 table has no Rasi column. The name check covers consistency within the reference data only.
- The new exports cover negative and fractional UTC offsets, mean nodes and divisional boundaries. Synthetic tests are counted separately.
- Ephemeris: pinned DE431 data; runtime Swiss Ephemeris `2.10.03` (reference environment notes `2.02.01`).
- PDF checks cover printed fields. Arudha signs are visible, while exact Arudha longitudes, Sphuta and Bhrigu Bindu longitudes, and remaining percentages for Yoga and Karana are checked only in the text exports.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test,dev]"
python -m pip check
python scripts/install_ephemeris.py
```

Requires Python 3.10 or newer. The final command installs and validates the two pinned DE431 Swiss Ephemeris data files needed for the formal Moon/node accuracy. For an offline installation, pass `--source-dir /path/to/files`.

## Usage

Use a UTC hour offset such as `5.5` or an IANA zone such as `Asia/Shanghai` for `timezone`. Zone offsets are evaluated at birth. A skipped local time raises an error. For a repeated time the earlier occurrence is used unless `time` contains an explicit offset.

```python
from jhora_replication import generate_chart

birth = {
    "date": "1990-01-01",
    "time": "12:00:00",
    "timezone": 8,
    "lat": 39.9042,
    "lon": 116.4074,
    "altitude": 0,
    # Enable Bhava Bala, ten extended Dasha systems and Arudha markers
    "include_extended_metrics": True,
}

chart = generate_chart(birth, config_path="config/jhora.ini")
print(chart["vedic"]["planet_longitudes"])
print(chart["vedic"]["panchanga"]["tithi"])
print(chart["vargas"]["Moon"]["D9"])
print(chart["vimsopaka"]["shadvarga"][5][2])
print(chart["vedic"]["chara_karakas"]["AK"])
print(chart["vedic"]["planet_states"]["Moon"])
print(chart["vedic"]["extended_dasa"]["sudasa"][0])
print(chart["vedic"]["bhava_bala"]["digbala"])
print(chart["vedic"]["extended_dasa"]["lagna_kendradi_maha_sequence"])
print(chart["vedic"]["aux_markers"]["A2"])
```

## Validation

```bash
python -m pytest -q -ra jhora_replication/tests/test_formal_acceptance.py
python -m pytest -q -ra jhora_replication/tests
python -m scripts.compare_jhora --output-dir tmp/jhora
```

- Tests read the original ten text files and ten PDFs plus 27 export bundles in `cases/待验收/`. No extraction step is needed.
- The comparison command writes `precision-summary.csv` (grades), `precision-fields.csv` (numeric details) and `precision-differences.csv` (numeric rows below S), plus two date comparisons and the default Shadbala results. A date file with only its header means every date matched.
- `supplement-summary.csv` summarizes each export. `supplement-maha.csv` and `supplement-d150.csv` give the endpoint and division comparisons. Per-group reports are in `supplement/`.
- Formal acceptance checks live in `jhora_replication/tests/test_formal_acceptance.py`.
- Formal numeric thresholds are centralized at the top of that file, as required by section 9.4 of the acceptance specification.
- Extended-metric tests live in `jhora_replication/tests/test_bhava_bala_dasa_extensions.py`.
- Arudha rule tests live in `jhora_replication/tests/test_aux_marker_rules.py`.
- `python scripts/extract_pdf_metrics.py` writes `*_metrics_extract.txt` and updates the metrics section of an existing full export. It never creates a partial `caseN.txt`.

## Project Layout

| Path | Purpose |
| --- | --- |
| `jhora_replication/engine.py` | Main chart generation entry point |
| `jhora_replication/bala.py` | Bhava Bala, Shadbala, Phala and Pinda |
| `jhora_replication/dasa_ext.py` | Ten extended Dasha systems, solar returns and subperiod dates |
| `jhora_replication/planet_states.py` | Chara Karaka, planetary states and relationships |
| `jhora_replication/aux_markers.py` | AL, A2–A11, UL, SL, BB, PP |
| `jhora_replication/panchanga.py` | Birth Tithi, Nakshatra, Yoga, and Karana |
| `jhora_replication/varga.py` | Configured divisional charts, placements and Vimsopaka scores |
| `jhora_replication/config.py` | Runtime configuration loading |
| `jhora_replication/jhora_config.py` | JHora INI parsing |
| `jhora_replication/postprocess.py` | Result normalization after calculation |
| `jhora_replication/tests/` | Pytest regression tests |
| `scripts/extract_pdf_metrics.py` | Extract metrics from `cases/*.pdf` |
| `config/jhora.ini` | Default JHora-style configuration |
| `cases/` | Original case1–20 and the case21–42 exports with mean-node controls in `待验收/` |

## License

This project is released under the [MIT License](LICENSE), a permissive open-source license.
