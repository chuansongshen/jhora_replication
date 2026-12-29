# JHora Replication

**English** · [简体中文](README.zh-CN.md) | [Installation](#installation) · [Usage](#usage) · [Calculation profiles](#calculation-profiles) · [Output fields](#output-fields) · [Accuracy](#accuracy) · [Validation](#validation)

`jhora_replication` is an open-source Python library for Vedic astrology. It aims to reproduce the chart calculations of **Jagannatha Hora 8.0 (JHora)** with high precision. Supply a birth date, local time, time zone and coordinates to calculate a chart locally with your chosen settings. The JHora desktop application is not required.

- **For chart research**, vary the birth time one second at a time to see when the Moon crosses a nakshatra boundary or changes signs in the Navamsa (D9). Keep the birth details fixed to compare Rahu and Ketu under true and mean node settings.
- **For application development**, `generate_chart` returns a Python dictionary with the main chart, divisional charts, Panchanga and planetary strengths. Enable extended calculations to include house strengths and get major periods and subperiods across 12 dasha systems for batch analysis or reporting.

**How closely do the results match JHora?** In [103 complete exports](#accuracy), all 1,030 main-chart longitudes match at the displayed precision of 0.01″. Names, order and start dates agree across all 165,418 dasha rows. In the 83 exports with timestamps, Vimsottari major period boundaries differ by at most one second.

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

**By default, the engine reads the calculation options from the INI.** Pass the preferences exported from JHora’s menu at the time of calculation. The bundled INI now has the verified settings for the author’s recommended methods (B), keeping the original 20 charts on those methods. Older copies of the bundled INI contain the traditional settings (A) and now produce traditional charts.

| Reference exports | `config_path` for `generate_chart` | Nodes |
| --- | --- | --- |
| [Cases 1–20](cases/) | Omit for the [project settings](config/jhora.ini) | True |
| Cases 21–42 | [First batch](cases/待验收/默认/jhora.ini) | True |
| Cases 21, 22, 27, 28 and 30 with mean nodes | [Mean-node settings](cases/待验收/平均交点/jhora.ini) | Mean |
| Cases 43–68 | [Second batch](cases/第二轮/定向/jhora.ini) | True |
| Cases 69–78 | [Third batch A, traditional](cases/第三轮/A/jhora.ini) | True |
| Cases 79–98 | [Third batch B, author’s recommendations](cases/第三轮/B/jhora.ini) | True |

The example’s `"jhora_profile": "traditional"` still selects the traditional methods explicitly. Omit it or use `"ini"` to follow the file.

- By default, `generate_chart` reads the **configuration file** [`config/jhora.ini`](config/jhora.ini) in the working directory. From another directory, use `generate_chart(birth, config_path="/path/to/config/jhora.ini")`. Explicit `true_nodes` and `ayanamsa` (in degrees) override the corresponding INI settings.
- To select a different **ephemeris directory**, set `birth["ephemeris_path"]` or `JHORA_EPHE_PATH`. The example enables `strict_ephemeris` to raise an error if high-precision data is unavailable.
- The example enables **extended calculations** with `include_extended_metrics` for house strengths, ten additional dasha systems and auxiliary markers. This option defaults to `False`.

<details>
<summary>How the profiles interpret the settings</summary>

The bundled INI selects True Pushya ([ID 21](https://github.com/normalmystic/JHoraKit/blob/main/JHoraInternals.md)), true nodes and tropical solar years. The `ini` profile also supports True Citra (ID 17). The `traditional` profile requires JHora 8 compatibility and True Pushya. It uses the Sun at sunrise for special lagnas, eight Chara Karakas ranked by exact degree, sign-based Arudhas and sidereal solar returns for period boundaries. See the [configuration comparison](docs/JHora复刻验收标准.md#22-输入必须完全一致).

Inspect `chart["vedic"]["calculation_config"]` to check a run. `year_definition` retains the INI value and `jhora_year_definition` gives the active JHora code, 3 for true sidereal solar years or 7 for true tropical solar years. `effective_year_definition` gives the internal PyJHora conversion code. `special_lagna_sun`, `chara_karaka_mode`, `arudha_mode` and `node_mode` record the other active options.

The [ephemeris notes](docs/JHora复刻验收标准.md#21-参考版本) document differences between JHora 8.0 and the current runtime. Chara Karaka ties and planetary activities follow P. V. R. Narasimha Rao’s [calculation notes](https://www.vedicastrologer.org/articles/c_karaka.pdf#page=4) and [chapter on planetary states](https://www.vedicastrologer.org/articles/vedic_astro_textbook.pdf#page=204).

</details>

## Output fields

Use `vedic = chart["vedic"]` after the example above to try these lookups.

| Result | Lookup | Contents |
| --- | --- | --- |
| Main chart | `vedic["body_details"]["Moon"]` | Lunar longitude, sign, nakshatra, pada and D9 sign. All longitudes are in `vedic["planet_longitudes"]` |
| Divisional charts | `chart["vargas"]["Moon"]["D9"]` | Longitude within the division, sign and calculation method |
| Unequal D150 | `vedic["nadyamsa"]["Moon"]` | `division`, `index` and `name` from JHora’s dedicated table. D150 in `vargas` uses equal divisions |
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
- `aux_markers` includes SL, BB and PP. Longitude-based Arudhas add longitudes for AL, A2–A11 and UL. Sign-based calculations report just their signs. JHora’s `Yoga Sphuta (Sun-Moon)` and `Yoga Sphuta` map to `Yoga Sphuta` and `Yogi Sphuta` respectively.

</details>

## Accuracy

The fixed set contains **98 distinct birth inputs and 103 complete exports**, including five reruns with mean nodes. Four configuration controls for case 25 are assessed separately.

| Comparison | Original 20 | [First 27](docs/JHora补样清单.md) | [Next 26](docs/JHora第二轮验收结果.md) | [Third 30](docs/JHora第三轮修复回归.md) | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Main-chart longitudes matching at 0.01″ | 200 / 200 | 270 / 270 | 260 / 260 | 300 / 300 | **1,030 / 1,030** |
| Dasha names, order and start dates matching | 32,120 / 32,120 | 43,362 / 43,362 | 41,756 / 41,756 | 48,180 / 48,180 | **165,418 / 165,418** |
| Numeric fields matching the display (grade S) | 2,769 / 2,770 | 5,229 / 5,238 | 5,036 / 5,044 | 6,047 / 6,060 | **19,081 / 19,112** |
| Different display within the high-precision limit (grade A) | 1 | 9 | 8 | 13 | **31** |

Longitudes, ayanamsa and strengths match the display in **99.84%** of comparisons. Main-chart longitude errors stay below 0.005″. Dasha dates and divisional placements are counted separately. All 18,260 placements, 3,486 displayed Shadbala components and 4,648 D150 divisions, indices and names in the additional exports agree.

### Remaining differences and coverage limits

- The **31 display differences** span Bhava Bala (9), special lagnas (7), Sphuta (6), time-based Upagrahas (4), Shadbala (3) and ayanamsa (2). The [reports](#validation) show individual errors and limits.
- **Second-level checks** cover nine Vimsottari major periods. Of 1,494 start and end values, 918 match to the second and 576 differ by one second. A shared boundary counts in each column. The sidereal time correction uses the first batch for calibration. Subperiods and other systems have date-only checks.
- The **reference exports** omit a separate D150 sign column and Panchanga transition times. In setting A, the count for Rahu in the ten-division table changed after restarting JHora.
- The **initial blind runs** passed 282/300 checks for the first ten charts, 551/600 for the [next twenty](docs/JHora第二轮验收结果.md) and 819/900 for the [last thirty](docs/JHora第三轮验收结果.md). Five of the last thirty charts initially met all high-precision criteria. All thirty passed [after the fixes](docs/JHora第三轮修复回归.md). All three batches now contribute to regression testing.

[Formal acceptance](docs/JHora复刻验收标准.md) requires exact categorical results and numeric errors within each diagnostic limit. [Fixed-sample regression](docs/JHora复刻验收标准.md#95-固定样本的精度回归) also requires grade A or better for every graded field, identical dasha start dates and grade S for main-chart longitudes, Kunda and the additional Shadbala components. Fields without valid references remain unverified.

<details>
<summary>Measured errors and formal limits for the original 20 charts</summary>

The following results use ten text files and ten PDFs with the bundled INI, pinned DE431 data and extended calculations. The text files cover 22 divisional charts and the PDFs cover 19. The PDFs give only signs for Arudhas.

| Area | Measured result | Formal limit or requirement |
| --- | --- | --- |
| Ordinary planetary longitudes (excluding Moon) | Max `0.0050″`, mean `0.0027″` (120 values) | ≤36″ (target ≤10″) |
| Moon longitude | Max `0.0047″`, mean `0.0023″` (20 values) | ≤10″ (target ≤1″) |
| Lagna | Max `0.0049″`, mean `0.0022″` (20 values) | ≤1′ (target ≤30″) |
| Rahu / Ketu | Max `0.00472″`, mean `0.0025″` (40 values) | ≤36″ (target ≤10″) |
| Nakshatra / Pada / Rasi / Navamsa labels | All `800` main body labels match (20×10×4) | Must match |
| Birth Panchanga | All four names and numbers, printed percentages, and Hora lords match | Names/numbers must match |
| Config-compatible Vargas D2–D144 | All 2,200 text and 1,900 PDF placements match | Every comparable placement must match |
| Vimsopaka | 720 scores and percentages. Maximum differences of 0.005 points and 0.005 percentage points. All 80 sets of leaders agree | Printed precision, including ties |
| Vaiseshikamsas | All 360 cells in the ten- and sixteen-division tables agree. A blank indicates fewer than two favorable divisions | Exact printed counts |
| Chara Karaka and planetary states | 160 roles and 180 rows of age, alertness, mood and activity match | Exact match |
| Time-based Upagrahas (Maandi, Gulika, Kaala, …) | Max `0.00502″`, mean `0.0025″` (80 values) | ≤5′ (target ≤1′) |
| Solar Upagrahas | Max `0.0050″`, mean `0.0030″` (50 values) | ≤5′ (target ≤1′) |
| Bhava / Hora / Ghati / Vighati Lagna | Max `0.00499″`, mean `0.00258″` (80 values) | ≤5′ (target ≤1′) |
| Varnada / Sree / Indu Lagna | Max `0.00495″`, mean `0.0025″` (50 values) | ≤5′ (target ≤1′) |
| Kunda | Max `0.00476″`, mean `0.00292″` (10 values) | ≤5′ (target ≤1′) |
| Pranapada | Max `0.00432″`, mean `0.00219″` (10 values) | ≤5′ (target ≤1′) |
| V2 to V12 | Maximum error of `0.00487″` across 110 longitudes | ≤5′ and matching categories |
| Sphutas (§8.3) | Maximum error of `0.00495″` for 40 important points and `0.00495″` for 100 ordinary or multi-sum points | ≤2′ for important points, ≤5′ for others |
| Vimsottari / Ashtottari | All 1,620 Vimsottari and 1,280 Ashtottari dates match | Exact names and order, dates within one day |
| Tested Ashtakavarga scope | All 1,920 Bhinna values, 480 Pinda values including Lagna, and 120 PDF SAV totals match | Exact integer match |
| Planetary Shadbala | All 700 cells match at two decimals. Maximum differences of 0.00495 virupa for totals and 0.00489 percentage points for strength. All distinguishable ranks agree | ≤0.01 per field and correct ranking |
| DigBala | All `240/240` values match exactly | ≤1 virupa |
| DrigBala | Maximum difference of 0.00499 virupa (about 0.000083 Rupa) across 240 values | ≤0.03 Rupa |
| Lord’s bala / Bhava total | Maximum errors of 0.00495 virupa for lords, 0.00499 virupa for totals and 0.00495 Rupa for the Rupa column. Across five columns all 1,200 cells and all 20 rankings match | ≤0.03 Rupa and correct ranking |
| Extended Dasa | Names, order and dates agree for all 29,220 rows across 200 tables | Names and order exact, dates within one day |
| AL / A2–A11 / UL | All 240 signs match. The 120 longitudes in text exports have max error `0.00496″`, mean `0.0026″` | ≤5′ (target ≤1′), signs exact |
| BB (Bhrigu Bindu) | Max `0.00496″` across ten text exports | ≤1′ (target ≤10″) |

A separate sensitivity check used the rounded ayanamsa from each text export and kept the default settings for the PDFs. Eight start dates across six charts then differed by one day.

The Sudasa transition from Pisces to Aries, setting B’s final D150 division, the fallback for an unassigned MK, Venus motion parameters, the microarcsecond adjustment to the automatic True Pushya ascendant and the 6° threshold for Kopita are inferred from samples. See the [regression report](docs/JHora第三轮修复回归.md) for scope and limitations.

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

Tests use the ten text files and ten PDFs at the top level of [`cases/`](cases/), [27 first-batch exports](cases/待验收/索引.csv), [26 second-batch exports](docs/JHora第二轮录入表.csv), [30 third-batch exports](docs/JHora第三轮录入表.csv) and four configuration controls. The [reading copies](cases/阅读版/) add no cases. All 3,853 tests passed, including 3,469 formal acceptance tests.

The last command writes the comparison reports to `tmp/jhora/`.

| What to check | Files |
| --- | --- |
| Grades, individual values and differences below grade S for the original 20 charts | `precision-summary.csv`, `precision-fields.csv`, `precision-differences.csv` |
| Start date differences for default and printed ayanamsa runs, plus planetary strengths | `dasha-default.csv`, `dasha-printed.csv`, `shadbala.csv` |
| Additional charts, major period times and D150 breakdowns | `supplement-summary.csv`, `supplement-maha.csv`, `supplement-d150.csv` |
| The combined summary and 31 display differences across all 103 exports | `all/precision-summary.csv`, `all/precision-differences.csv` and group reports in `supplement/<group>/` |

## Project Layout

| Purpose | Files |
| --- | --- |
| Chart generation | [Entry point](jhora_replication/engine.py) · [Configuration](jhora_replication/config.py) · [INI parser](jhora_replication/jhora_config.py) · [Ephemeris](jhora_replication/ephemeris.py) · [Post-processing](jhora_replication/postprocess.py) |
| Calculations | [Vargas](jhora_replication/varga.py) · [Strengths](jhora_replication/bala.py) · [Dashas](jhora_replication/dasa_ext.py) · [Planetary states](jhora_replication/planet_states.py) · [Auxiliary points](jhora_replication/aux_markers.py) · [Panchanga](jhora_replication/panchanga.py) |
| Acceptance and tests | [Acceptance criteria](docs/JHora复刻验收标准.md) · [Thresholds and tests](jhora_replication/tests/test_formal_acceptance.py) · [Full suite](jhora_replication/tests/) · [Sample coverage](docs/JHora补样清单.md) |
| Data tools | [Ephemeris installer](scripts/install_ephemeris.py) · [Comparison reports](scripts/compare_jhora.py) · [PDF metrics](scripts/extract_pdf_metrics.py) · [Reference exports](cases/待验收/README.md) |

## License

The project code is available under the [MIT License](LICENSE). This independent project is unaffiliated with Jagannatha Hora.
