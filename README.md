# JHora Replication

**English** · [简体中文](README.zh-CN.md) | [Installation](#installation) · [Usage](#usage) · [Calculation profiles](#calculation-profiles) · [Output fields](#output-fields) · [Accuracy](#accuracy) · [Validation](#validation)

`jhora_replication` is an open-source Python library for Vedic astrology. It aims to reproduce the chart calculations of **Jagannatha Hora 8.0 (JHora)** with high precision. Supply a birth date, local time, time zone and coordinates to calculate a chart locally with your chosen settings. The JHora desktop application is not required.

- **For chart research**, vary the birth time one second at a time to see when the Moon crosses a nakshatra boundary or changes signs in the Navamsa (D9). Keep the birth details fixed to compare Rahu and Ketu under true and mean node settings.
- **For application development**, `generate_chart` returns a Python dictionary with the main chart, divisional charts, Panchanga and planetary strengths. Enable extended calculations to include house strengths and get major periods and subperiods across 12 dasha systems for batch analysis or reporting.

**How closely do the results match JHora?** Across [47 reference exports](#accuracy), all 470 main-chart longitudes match at the displayed precision of 0.01″. Period names, order and start dates agree across all 75,482 dasha rows. In the 27 exports with second-level timestamps, Vimsottari major period boundaries differ by at most one second.

## Installation

Use Python 3.10 or later. Run these commands from the repository root. In Windows PowerShell, replace the second line with `.\.venv\Scripts\Activate.ps1`.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python scripts/install_ephemeris.py
```

The last command downloads the pinned DE431 ephemeris files `sepl_18.se1` and `semo_18.se1` to `ephe/` and verifies their SHA-256 hashes. For offline installation, append `--source-dir /path/to/ephe` to that command, pointing to a directory containing both files.

## Usage

[Case 27](cases/待验收/默认/case27.txt) and [case 28](cases/待验收/默认/case28.txt) use the same location in Beijing, one second apart. They let you check how the Moon’s nakshatra and Navamsa placement change as it crosses a sign boundary.

```python
from jhora_replication import generate_chart

birth = {
    "date": "2025-03-22",
    "timezone": 8,
    "lat": 39.9,
    "lon": 116 + 23 / 60,
    "jhora_profile": "traditional",
    "strict_ephemeris": True,
    "include_extended_metrics": True,
}

for time in ("02:03:03", "02:03:04"):
    birth["time"] = time
    chart = generate_chart(birth)
    moon = chart["vedic"]["body_details"]["Moon"]
    print(time, moon["rasi"], moon["nakshatra"], moon["pada"], moon["navamsa"])
```

The two lines show local time, the Moon’s sign, nakshatra, pada and Navamsa (D9) sign.

```text
02:03:03 Sc Jye 4 Pi
02:03:04 Sg Mool 1 Ar
```

The Moon moves from 29°59′59.74″ Scorpio (Sc) to 0°00′00.25″ Sagittarius (Sg). Its D9 placement changes from Pisces (Pi) to Aries (Ar).

For your own chart, supply local `date` and `time`, with `lat` and `lon` in decimal degrees, positive north and east. `timezone` accepts a UTC offset in hours (such as `5.75` or `-3.5`) or a time zone name such as `Asia/Shanghai`. For named zones, a skipped local time raises an error. A repeated time defaults to its first occurrence unless you include a UTC offset in `time`.

## Calculation profiles

**Use `ini` for cases 1–20 and `traditional` for cases 21–42.** Both batches have identical default INI files, yet their JHora exports use different D3, D7, D10, D16, D24 and D60 methods. For other charts, check the divisional chart headings and node settings in the original export.

| Reference exports | Settings in `birth` | Nodes |
| --- | --- | --- |
| [Cases 1–20](cases/) | Omit `jhora_profile` or set it to `"ini"` | True by default |
| Cases 21–42 in the [default](cases/待验收/默认/) and [blind](cases/待验收/盲测/) groups | `"jhora_profile": "traditional"` | True |
| Cases 21, 22, 27, 28 and 30 in the [mean-node group](cases/待验收/平均交点/) | Add `"true_nodes": False` to the `traditional` settings | Mean |

- By default, `generate_chart` reads the **configuration file** [`config/jhora.ini`](config/jhora.ini) in the working directory. From another directory, use `generate_chart(birth, config_path="/path/to/config/jhora.ini")`. Explicit `true_nodes` and `ayanamsa` (in degrees) override the corresponding INI settings.
- To select a different **ephemeris directory**, set `birth["ephemeris_path"]` or `JHORA_EPHE_PATH`. The example enables `strict_ephemeris` to raise an error if high-precision data is unavailable.
- The example enables **extended calculations** with `include_extended_metrics` for house strengths, ten additional dasha systems and auxiliary markers. This option defaults to `False`.

<details>
<summary>How the profiles interpret the settings</summary>

The bundled INI selects True Pushya ([ID 21](https://github.com/normalmystic/JHoraKit/blob/main/JHoraInternals.md)), true nodes and tropical solar years. The `ini` profile also supports True Citra (ID 17). The `traditional` profile requires JHora 8 compatibility and True Pushya. It uses the Sun at sunrise for special lagnas, eight Chara Karakas ranked by exact degree, sign-based Arudhas and sidereal solar returns for period boundaries. These rules were inferred from the [reference exports](docs/JHora复刻验收标准.md#22-输入必须完全一致).

Inspect `chart["vedic"]["calculation_config"]` to check a run. `year_definition` retains the raw INI value, `effective_year_definition` records the year system used, and `jhora_profile` and `node_mode` identify the active profile and nodes.

The [ephemeris notes](docs/JHora复刻验收标准.md#21-参考版本) document differences between JHora 8.0 and the current runtime. Chara Karaka ties and planetary activities follow P. V. R. Narasimha Rao’s [calculation notes](https://www.vedicastrologer.org/articles/c_karaka.pdf#page=4) and [chapter on planetary states](https://www.vedicastrologer.org/articles/vedic_astro_textbook.pdf#page=204).

</details>

## Output fields

Use `vedic = chart["vedic"]` after the example above to try these lookups.

| Result | Lookup | Contents |
| --- | --- | --- |
| Main chart | `vedic["body_details"]["Moon"]` | Lunar longitude, sign, nakshatra, pada and D9 sign. All longitudes are in `vedic["planet_longitudes"]` |
| Divisional charts | `chart["vargas"]["Moon"]["D9"]` | Longitude within the division, sign and calculation method |
| Unequal D150 | `vedic["nadyamsa"]["Moon"]` | `division` and `index` from JHora’s dedicated table. D150 in `vargas` uses equal divisions |
| Panchanga and solar events | `vedic["panchanga"]`, `vedic["solar_events"]` | Tithi, Nakshatra, Yoga, Karana, local sunrise and sunset, Janma Ghatis and Hora lord |
| Dashas | `vedic["vimsottari_maha"][0]` | `maha`, `start` and `end` for the first major period. See `vimsottari` and `ashtottari` for major and subperiods |
| Strengths and scores | `chart["shadbala"]`, `chart["vimsopaka"]` | Six strength components for the seven planets, divisional scores and favorable divisions |
| Extended results | `vedic["bhava_bala"]`, `vedic["extended_dasa"]`, `vedic["aux_markers"]` | House strengths, additional dashas and auxiliary points. In the traditional profile, `vedic["arudha_signs"]` holds AL through UL |
| Runtime data | `vedic["ephemeris"]` | Data release, active backends and fallback status (`fallback_used`) |

<details>
<summary>Units, aliases and extended dasha systems</summary>

- `chart["shadbala"][p]` uses planet IDs 0 (Sun) through 6 (Saturn). `rupas` is a legacy alias for the total in `virupas`. Use `in_rupas` for the converted value. `strength` is a ratio and `strength_percent` is a percentage. `cheshta_bala` matches the printed motion component. The total uses `chesta`, which is zero for the Sun and Moon.
- `vedic["bhava_bala"]` contains `bhava_bala`, `in_rupas`, `lords_bala`, `digbala` and `drigbala`. Each of `sodhya`, `rasi` and `graha` in `vedic["ashtakavarga"]["pinda"]` includes Lagna and the seven planets.
- `vedic["chara_karakas"]` maps roles to planets, and `vedic["planet_states"]` describes the nine planetary states. `chart["mc"]` and `chart["cusps"]` give the midheaven and twelve house reference longitudes.
- `extended_dasa` contains `lagna_kendradi`, `drigdasa`, `shoola`, `niryana_shoola`, `yogini`, `vimsottari_tribhagi`, `moola`, `kalachakra`, `narayana` and `sudasa`, each with a corresponding `*_maha_sequence`.
- `aux_markers` includes SL, BB and PP. The `ini` profile adds longitudes for AL, A2–A11 and UL. The `traditional` profile reports only signs for these Arudhas. JHora’s `Yoga Sphuta (Sun-Moon)` and `Yoga Sphuta` map to `Yoga Sphuta` and `Yogi Sphuta` respectively.

</details>

## Accuracy

The fixed reference set contains **42 distinct birth inputs and 47 JHora 8.0 exports**. It covers 20 original inputs, 22 new inputs and five reruns with mean nodes. Each export contributes ten main-chart longitudes and 1,606 rows across 12 dasha systems.

| Comparison | Original 20 | [Additional 27](docs/JHora补样清单.md) | Total |
| --- | ---: | ---: | ---: |
| Main-chart longitudes matching at 0.01″ | 200 / 200 | 270 / 270 | **470 / 470** |
| Dasha names, order and start dates matching | 32,120 / 32,120 | 43,362 / 43,362 | **75,482 / 75,482** |
| Numeric fields matching the displayed value (grade S) | 2,758 / 2,770 | 5,166 / 5,238 | **7,924 / 8,008** |
| Different display, within the high-precision limit (grade A) | 12 | 72 | **84** |

Numeric fields cover longitudes, ayanamsa and strengths, including the main-chart longitudes above. Dasha dates and divisional placements are counted separately. The maximum absolute error in main-chart longitude was below 0.005″. All 5,940 divisional placements, 1,134 displayed Shadbala components and 1,512 D150 division/index pairs in the additional exports matched.

### Remaining differences and coverage limits

- The **84 display differences** span Kunda (29), Bhava Bala (19), Sphuta (14), Shadbala (12), time-based Upagrahas (5) and special lagnas (5). The [difference reports](#validation) show raw values, errors and limits.
- Only the 27 additional exports give **second-level timestamps** for nine Vimsottari major periods per chart. Of 486 start and end values, 275 match to the second and 211 differ by one second. A shared boundary counts once in each column. Subperiods and other dasha systems have date-only checks.
- The **reference exports** omit a separate D150 sign column and Panchanga transition times. They cannot establish agreement beyond the printed precision.
- The **first blind run** passed 282 of 300 checks across ten charts. After the fixes, those charts joined the regression set. Other configurations and new charts still require independent comparisons.

[Formal acceptance](docs/JHora复刻验收标准.md) requires exact categorical results and numeric errors within each diagnostic limit. [Fixed-sample regression](docs/JHora复刻验收标准.md#95-固定样本的精度回归) also requires grade A or better for every graded field, identical dasha start dates and grade S for main-chart longitudes and the additional Shadbala components. Fields without valid references remain unverified.

<details>
<summary>Measured errors and formal limits for the original 20 charts</summary>

The following results use ten text files and ten PDFs with the bundled INI, pinned DE431 data and extended calculations. The text files cover 22 divisional charts and the PDFs cover 19. The PDFs give only signs for Arudhas.

| Area | Measured result | Formal limit or requirement |
| --- | --- | --- |
| Ordinary planetary longitudes (excluding Moon) | Max `0.0050″`, mean `0.0027″` (120 values) | ≤36″ (target ≤10″) |
| Moon longitude | Max `0.0047″`, mean `0.0023″` (20 values) | ≤10″ (target ≤1″) |
| Lagna | Max `0.0048″`, mean `0.0022″` (20 values) | ≤1′ (target ≤30″) |
| Rahu / Ketu | Max `0.00472″`, mean `0.0025″` (40 values) | ≤36″ (target ≤10″) |
| Nakshatra / Pada / Rasi / Navamsa labels | All `800` main body labels match (20×10×4) | Must match |
| Birth Panchanga | All four names and numbers, printed percentages, and Hora lords match | Names/numbers must match |
| Config-compatible Vargas D2–D144 | All 2,200 text and 1,900 PDF placements match | Every comparable placement must match |
| Vimsopaka | 720 scores and percentages. Maximum differences of 0.005 points and 0.005 percentage points. All 80 sets of leaders agree | Printed precision, including ties |
| Vaiseshikamsas | All 360 cells in the ten- and sixteen-division tables agree. A blank indicates fewer than two favorable divisions | Exact printed counts |
| Chara Karaka and planetary states | 160 roles and 180 rows of age, alertness, mood and activity match | Exact match |
| Time-based Upagrahas (Maandi, Gulika, Kaala, …) | Max `0.00513″`, mean `0.0025″` (80 values) | ≤5′ (target ≤1′) |
| Solar Upagrahas | Max `0.0050″`, mean `0.0030″` (50 values) | ≤5′ (target ≤1′) |
| Bhava / Hora / Ghati / Vighati Lagna | Max `0.00499″`, mean `0.00258″` (80 values) | ≤5′ (target ≤1′) |
| Varnada / Sree / Indu Lagna | Max `0.0049″`, mean `0.0025″` (50 values) | ≤5′ (target ≤1′) |
| Kunda | Max `0.0133″`, mean `0.0081″` (10 values) | ≤5′ (target ≤1′) |
| Pranapada | Max `0.00432″`, mean `0.00219″` (10 values) | ≤5′ (target ≤1′) |
| V2 to V12 | Maximum error of `0.0048″` across 110 longitudes | ≤5′ and matching categories |
| Sphutas (`8.3) | Maximum error of `0.00495″` for 40 important points and `0.00511″` for 100 ordinary or multi-sum points | ≤2′ for important points, ≤5′ for others |
| Vimsottari / Ashtottari | All 1,620 Vimsottari and 1,280 Ashtottari dates match | Exact names and order, dates within one day |
| Tested Ashtakavarga scope | All 1,920 Bhinna values, 480 Pinda values including Lagna, and 120 PDF SAV totals match | Exact integer match |
| Planetary Shadbala | All 700 cells match at two decimals. Maximum differences of 0.00495 virupa for totals and 0.00485 percentage points for strength. All distinguishable ranks agree | ≤0.01 per field and correct ranking |
| DigBala | All `240/240` values match exactly | ≤1 virupa |
| DrigBala | Maximum difference of 0.00499 virupa (about 0.000083 Rupa) across 240 values | ≤0.03 Rupa |
| Lord’s bala / Bhava total | Maximum errors of 0.00495 virupa for lords, 0.00536 virupa for totals and 0.00495 Rupa for the Rupa column. Across five columns 1,198 of 1,200 cells and all 20 rankings match | ≤0.03 Rupa and correct ranking |
| Extended Dasa | Names, order and dates agree for all 29,220 rows across 200 tables | Names and order exact, dates within one day |
| AL / A2–A11 / UL | All 240 signs match. The 120 longitudes in text exports have max error `0.00495″`, mean `0.0026″` | ≤5′ (target ≤1′), signs exact |
| BB (Bhrigu Bindu) | Max `0.00496″` across ten text exports | ≤1′ (target ≤10″) |

The two differences in displayed house strength totals occur in house 8 of case 13 and house 3 of case 20. A separate sensitivity check used the rounded ayanamsa from each text export and kept the default settings for the PDFs. Seven start dates across five charts then differed by one day.

Only case 19 distinguishes the inferred Sudasa rule for breaking ties by the parity of the sign lord. This rule and the inferred 6° solar separation threshold for Kopita need more reference cases.

</details>

## Validation

Run these commands in the environment created above. The full suite includes the formal acceptance tests, so you can skip the third line when running the entire suite.

```bash
python -m pip install -e ".[test]"
python -m pip check
python -m pytest -q -ra jhora_replication/tests/test_formal_acceptance.py
python -m pytest -q -ra jhora_replication/tests
python -m scripts.compare_jhora --output-dir tmp/jhora
```

Tests read the ten text files and ten PDFs at the top level of [`cases/`](cases/) and the 27 sets of exports in the [sample index](cases/待验收/索引.csv). The [reading copies](cases/阅读版/) add no cases. The latest run passed all 2,149 tests, including 1,782 formal acceptance tests.

The last command writes the comparison reports to `tmp/jhora/`.

| What to check | Files |
| --- | --- |
| Grades, individual values and differences below grade S for the original 20 charts | `precision-summary.csv`, `precision-fields.csv`, `precision-differences.csv` |
| Start date differences for default and printed ayanamsa runs, plus planetary strengths | `dasha-default.csv`, `dasha-printed.csv`, `shadbala.csv` |
| Additional charts, major period times and D150 breakdowns | `supplement-summary.csv`, `supplement-maha.csv`, `supplement-d150.csv` |
| The 72 display differences in the additional exports | `supplement/<group>/precision-differences.csv` for each group (`默认`, `盲测`, `平均交点`) |

## Project Layout

| Purpose | Files |
| --- | --- |
| Chart generation | [Entry point](jhora_replication/engine.py) · [Configuration](jhora_replication/config.py) · [INI parser](jhora_replication/jhora_config.py) · [Ephemeris](jhora_replication/ephemeris.py) · [Post-processing](jhora_replication/postprocess.py) |
| Calculations | [Vargas](jhora_replication/varga.py) · [Strengths](jhora_replication/bala.py) · [Dashas](jhora_replication/dasa_ext.py) · [Planetary states](jhora_replication/planet_states.py) · [Auxiliary points](jhora_replication/aux_markers.py) · [Panchanga](jhora_replication/panchanga.py) |
| Acceptance and tests | [Acceptance criteria](docs/JHora复刻验收标准.md) · [Thresholds and tests](jhora_replication/tests/test_formal_acceptance.py) · [Full suite](jhora_replication/tests/) · [Sample coverage](docs/JHora补样清单.md) |
| Data tools | [Ephemeris installer](scripts/install_ephemeris.py) · [Comparison reports](scripts/compare_jhora.py) · [PDF metrics](scripts/extract_pdf_metrics.py) · [Reference exports](cases/待验收/README.md) |

## License

The project code is available under the [MIT License](LICENSE). This independent project is unaffiliated with Jagannatha Hora.
