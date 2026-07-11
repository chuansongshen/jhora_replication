# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

English | [简体中文](README.zh-CN.md)

`jhora_replication` is a Python project that aims to replicate the core chart calculation behavior of Jagannatha Hora, also known as JHora. It provides a programmatic `generate_chart` entry point for producing structured Vedic astrology chart data from birth details and a JHora-style configuration file.

This project is an independent open-source implementation. It is not affiliated with, endorsed by, or distributed by the Jagannatha Hora project.

## Current Accuracy Against Jagannatha Hora

This section has two parts on purpose:

1. **Baseline metrics** — long-standing core chart comparison (pre–this-round feature work).
2. **This-round metrics** — items added or reworked in the latest pass (Bhava Bala, extra Dasa systems, aux markers).

All modules now use one acceptance specification: [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md). It distinguishes pass, investigation, and failure; the statuses below have been updated to that standard.

---

### 1. Baseline metrics (original)

Recomputed on 2026-07-11 from seven local JHora text exports under `cases/`: `zhao`, `2`, `3`, `dai1`, `4`, `5`, and `6`. These are the historical core outputs, not the new optional block.

#### Formal acceptance model

- Continuous values must meet the pass threshold; the diagnostic band is not a pass.
- Rasi, Nakshatra, Pada, Varga placement, and Dasha order must match exactly.
- A/B/C grades are no longer used, and a majority of close values cannot replace item-by-item acceptance.
- Where earlier detail tables and the final summary differ, the formal suite uses section 10's final thresholds: `10″` for ordinary planets and `0.01 Rupa` for two-decimal Bhava Bala values.

#### Measured baseline vs JHora

| Area | Measured vs JHora | Formal target | Status |
| --- | --- | --- | --- |
| Ordinary planetary longitudes (excluding Moon) | Max `0.009″`, mean `0.004″` | Pass ≤10″; diagnose ≤36″ | ✅ Pass |
| Moon longitude | Max `0.008″`, mean `0.003″` | Pass ≤1″; diagnose ≤10″ | ✅ Pass |
| Lagna | Max `0.007″`, mean `0.003″` | Pass ≤30″; diagnose ≤1′ | ✅ Pass |
| MC / equal-house reference longitudes | Values are now emitted for the configured 30° equal-house system; current exports contain no printed references | Pass ≤30″; diagnose ≤1′ | ⚠️ Not formally accepted |
| Rahu / Ketu | Max `0.279″`, mean `0.086″` | Pass ≤10″; diagnose ≤36″ | ✅ Pass |
| Nakshatra / Pada / Rasi / Navamsa labels | Seven samples × ten main bodies × four label classes: `280` checks and `0` mismatches | Must match; Varga must not cross wrong boundary | ✅ Pass |
| Birth Panchanga | Tithi, Nakshatra, Yoga, and Karana: `28` names and `28` displayed percentages all match | Names/numbers must match; no transition-time reference is present | ✅ Tested scope passes |
| Config-compatible Vargas D2–D144 | `1,360` body placements match; `180` placements from six differently configured variants are explicitly excluded as invalid references | Every comparable Varga placement must match | ✅ Tested scope passes |
| Time-based Upagrahas (Maandi, Gulika, Kaala, …) | Max `0.985′`, mean `0.320′` | Pass ≤1′; diagnose ≤5′ | ✅ Pass |
| Solar Upagrahas | Max `0.0001′`, mean `0.0001′` | Pass ≤1′ | ✅ Pass |
| Bhava / Hora / Ghati / Vighati Lagna (current config) | `16` values across four samples: max `0.030′`, mean `0.007′` | Pass ≤1′; diagnose ≤5′ | ✅ Pass |
| Varnada / Sree / Indu Lagna (current config) | `12` values across four samples: max `0.165′`, mean `0.056′` | Pass ≤1′; diagnose ≤5′ | ✅ Pass |
| Kunda | Max `0.0067′`, mean `0.0041′` | Special-Lagna pass ≤1′; diagnose ≤5′ | ✅ Pass |
| Pranapada | Max `0.347′`, mean `0.191′` | Pass ≤1′; diagnose ≤5′ | ✅ Pass |
| Sphutas | Max `0.506′`, mean `0.075′` | The formal standard does not yet define a separate Sphuta class | ⚠️ Not formally accepted |
| Vimsottari / Ashtottari | All `580` rows comparable under the current configuration match in stage labels and dates | All stages and dates must match | ✅ Pass |
| Tested Ashtakavarga scope | All `672` main-matrix integers and `49` Graha Pinda integers match | Tested structure must match exactly | ✅ Tested scope passes |

Baseline notes:

- Varga quality is judged by **boundary consistency**, not average error alone.
- Real-world birth-time uncertainty does not relax software replication thresholds.
- Common mismatch sources: Ayanāṃśa, true vs mean nodes, coordinates, timezone/DST, Varga rules.
- The passing Moon and node measurements require the pinned DE431 Swiss Ephemeris data and JHora 8 compatibility mode; silent Moshier fallback is rejected by the formal tests.
- Lagna now uses the tropical ascendant minus JHora's displayed ayanamsa. Sunrise-based points use the true Sun's centre crossing the true horizon, matching JHora's configured sunrise definition.
- Custom Ayanamsa is anchored at UTC, and main Dasha under the current configuration uses tropical solar years; this removes date crossings caused by local-time anchoring and the wrong year scale.
- The text charts provide strict D2–D144 references. Six variants in `2`, `3`, and `dai1` differ from the current INI and are treated as invalid references, never as passes or failures.
- Vimsottari / Ashtottari now compare every visible stage whose configuration can be confirmed. The `435` rows in `2`, `3`, and `dai1` are excluded as invalid references because the same Dasha year settings were not recorded and other configuration differences are already confirmed.
- Bhava/Hora/Ghati/Vighati in `2`, `3`, and `dai1` use the sunrise-Sun base instead of the current INI's birth-Sun base, so those `12` values are excluded as configuration-invalid references.

---

### 2. This-round metrics (new / reworked)

**Scope of this round** (not mixed into the baseline table above):

| Group | Items |
| --- | --- |
| Bhava Bala table | `Bhava Bala`, `In rupas`, `Lord’s bala`, `DigBala`, `DrigBala` (12 houses) |
| Extra Dasa systems | Lagna Kendradi Rasi Dasa, Drigdasa, Shoola, Niryana Shoola, Yogini, Vimsottari Tribhagi |
| Aux markers | `AL`, `A2`–`A11`, `UL`, `SL`, `BB`, `PP` |

**How to enable:** `birth_data["include_extended_metrics"] = True` (default `False`).

**Code:** `jhora_replication/bala.py`, `dasa_ext.py`, `aux_markers.py`; tests in `tests/test_bhava_bala_dasa_extensions.py`.

**References:** `cases/pdf_metrics_txt/` (`2` / `3` / `dai1` are place-matched, but their D3/D7 settings differ from the current INI and therefore invalidate full Bhava Bala acceptance; `zhao` supplies Arudha body rows). Formal targets are defined in [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md).

#### This-round measured results

| Area | Measured vs JHora | Target | Status |
| --- | --- | --- | --- |
| **DigBala** (12×3 houses) | Observed max `0` virupa / `0` Rupa | Integer virupa must match | ⚠️ Diagnostic only; full reference config is invalid |
| **Lord’s bala** | Observed max difference `1.6983 Rupa` | Pass ≤0.01 Rupa; diagnose ≤0.03 Rupa | ⚪ Reference invalid; not formally accepted |
| **DrigBala** | Observed max difference `0.4537 Rupa` | Pass ≤0.01 Rupa; diagnose ≤0.03 Rupa | ⚪ Reference invalid; not formally accepted |
| **Bhava Bala total** | Observed max difference `2.1340 Rupa`; In Rupas `2.1312`; rankings differ | Pass ≤0.01 Rupa; diagnose ≤0.03 Rupa; ranking must match | ⚪ Reference invalid; not formally accepted |
| **Lagna Kendradi Rasi Dasa** | `432` rows, no stage-label mismatch; one date differs by one day | Same date passes; one day is diagnostic | ⚠️ Needs investigation |
| **Shoola Dasa** | `432` rows, no stage-label mismatch; one date differs by one day | Same date passes; one day is diagnostic | ⚠️ Needs investigation |
| **Drigdasa** | All `432` rows match in stage labels and dates | All stages and dates must match | ✅ Pass |
| **Niryana Shoola Dasa** | `432` rows, no stage-label mismatch; one date differs by one day | Same date passes; one day is diagnostic | ⚠️ Needs investigation |
| **Yogini Dasa** | All `576` rows match in stage labels and dates | All stages and dates must match | ✅ Pass |
| **Vimsottari Tribhagi** | All `729` rows match in stage labels and dates | All stages and dates must match | ✅ Pass |
| **AL / A2–A11 / UL** (zhao) | 12 items: max `0.0034′`, mean `0.0003′`, no sign mismatches | Exact mode pass ≤1′ | ✅ Pass |
| **SL (Sree Lagna)** | Seven-sample max `0.273′`, no sign mismatches | Pass ≤1′; diagnose ≤5′ | ✅ Pass |
| **BB (Bhrigu Bindu)** | Seven-sample max `0.140″`, no sign mismatches | Pass ≤10″; diagnose ≤1′ | ✅ Pass |
| **PP (Pranapada Lagna)** | Seven-sample max `0.347′`, mean `0.191′`, no sign mismatches | Pass ≤1′; diagnose ≤5′ | ✅ Pass |

#### This-round API keys

| Key | Content |
| --- | --- |
| `vedic["bhava_bala"]` | 12-house table: `bhava_bala`, `in_rupas`, `lords_bala`, `digbala`, `drigbala` |
| `vedic["extended_dasa"]` | `lagna_kendradi`, `drigdasa`, `shoola`, `niryana_shoola`, `yogini`, `vimsottari_tribhagi` (+ `*_maha_sequence`) |
| `vedic["aux_markers"]` | `AL`, `A2`–`A11`, `UL`, `SL`, `BB`, `PP` (also merged into `planet_longitudes`) |
| `vedic["panchanga"]` | Birth Tithi, Nakshatra, Yoga, and Karana with number and fraction/percent left |
| `vedic["calculation_config"]` | Effective ayanamsa, node mode, house-system id/name, cusp placement, aspect rule, and source year settings |
| top-level `vargas` | Configured D2–D150 placements, in-Varga longitude, and selected method |
| top-level `mc` / `cusps` | Sidereal MC and 12 reference longitudes for the configured 30° equal-house system |

This-round notes:

- The three place-matched Bhava PDFs use D3/D7 variants different from the current INI. Because Saptavargaja Bala depends on D1/D2/D3/D7/D9/D12/D30, section 2.2 of the acceptance specification requires the full Bhava comparison to be excluded rather than counted as a failure.
- DigBala is exactly equal in those files as a useful diagnostic, but it does not make the configuration-invalid full Bhava table a formal pass.
- Arudha: `2×lord − (Lagna+h×30°)` with `NodesInArudhas` (Aquarius→Rahu), matching `配置/jhora.ini`.
- Paksha and Cheshta now use circular shortest-arc calculations across 360°/0°; this reduces the Lord’s bala and full Bhava Bala errors without sample-specific offsets.
- Natonnata now follows JHora's Lagna–Sun longitude arc rather than a civil-clock approximation.
- Planetary DigBala now folds the planet-to-powerless-direction separation into the circular `0°–180°` range, preventing values above 60 virupa near `0°/360°`. On the configuration-invalid diagnostic files, Lord’s MAE falls from `34.91` to `33.60 virupa` and total MAE from `39.30` to `38.42 virupa`; the maximum changes by only rounding-level `0.0002 Rupa`.
- `AspectEvalAsPerParasara=1` is honored for both planetary Shadbala and Bhava special aspects, including JHora's Mars/Jupiter/Saturn side ranges. Across the 36 Bhava DrigBala values, MAE falls from `9.88` to `7.84 virupa`, RMSE from `13.14` to `11.20`, and the maximum from `35.29` to `27.22`.
- Static verification against the JHora 8.0 menu confirms `HouseTypeWanted=1` means 30° equal houses, not Placidus/Koch. MC and the 12 configured house reference longitudes are now populated accordingly.
- The effective house, cusp, node, ayanamsa, aspect, and source year settings are emitted with every result so future JHora references can be rejected early when their configuration differs.
- Until a same-configuration Bhava/Shadbala export is available, the observed Lord’s/total differences cannot be separated reliably into algorithm error versus input-configuration difference; no sample offset is applied.
- Extra Dasa systems compare every parseable stage in the place-matched `2`, `3`, and `dai1` samples; a first start no longer represents the whole system.
- The three one-day Dasa differences occur at date-only midnight boundaries. They remain investigation items and are not counted as passes.
- Do not merge these rows into the baseline table when reporting historical core accuracy.

#### Items not yet covered by formal acceptance

- MC and 12 equal-house reference longitudes are implemented, but the current JHora exports do not print MC/cusps, so their numerical agreement remains unaccepted rather than claimed as a pass.
- No current Bhava Bala sample has all Shadbala-dependent Varga settings aligned with the current INI; Bhava Bala therefore remains unaccepted, not failed against an invalid reference.
- Birth Tithi, Yoga, Karana, and Nakshatra classifications are accepted, but transition times are not emitted or present in the current chart references.
- D2–D144 config-compatible placements are accepted for the current samples. D150 has no printed reference, and the six variant mismatches described above remain reference-invalid rather than accepted.
- The local ephemeris assets are pinned to the official historical DE431 files. The runtime is Swiss Ephemeris `2.10.03`, while the reference states `2.02.01`; both the data release and runtime are reported in output metadata.
- The `zhao` PDF and full text use different places, so that sample is excluded from strict Bhava Bala and extra-Dasa comparisons.
- Existing regression tests still contain development-era loose thresholds; the separate strict suite reports `77 passed, 9 skipped, 3 xfailed` on 2026-07-11. The three expected failures are date-only Dasha midnight boundaries that differ by exactly one day; `xfail` represents the specification's “needs investigation” state and does not count as a pass. The nine skips comprise six configuration-incomplete main-Dasha references and three Bhava references whose D3/D7 settings differ from the current INI. The remaining regression suite reports `204 passed, 9 skipped`; three of those skips are special-Lagna references with different configuration.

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
    # Optional: Bhava Bala, Kendradi/Drigdasa/Shoola/Yogini/Tribhagi, A2–A11…
    "include_extended_metrics": True,
}

chart = generate_chart(birth, config_path="配置/jhora.ini")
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

- Core JHora comparison tests use samples under `cases/` (and `cases/pdf_metrics_txt/` for PDF-linked charts).
- Formal acceptance checks live in `jhora_replication/tests/test_formal_acceptance.py`.
- Formal numeric thresholds are centralized at the top of that file, as required by section 9.4 of the acceptance specification.
- Extended-metric tests live in `jhora_replication/tests/test_bhava_bala_dasa_extensions.py`.
- Rebuild PDF metric extracts: `python scripts/extract_pdf_metrics.py`.

## Project Layout

| Path | Purpose |
| --- | --- |
| `jhora_replication/engine.py` | Main chart generation entry point |
| `jhora_replication/bala.py` | Bhava Bala (Dig / Lord / Drig / total) |
| `jhora_replication/dasa_ext.py` | Kendradi, Drigdasa, Shoola, Niryana Shoola, Yogini, Tribhagi |
| `jhora_replication/aux_markers.py` | A2–A11, UL, SL, BB, PP |
| `jhora_replication/panchanga.py` | Birth Tithi, Nakshatra, Yoga, and Karana |
| `jhora_replication/varga.py` | JHora-configured divisional chart methods and placements |
| `jhora_replication/config.py` | Runtime configuration loading |
| `jhora_replication/jhora_config.py` | JHora INI parsing |
| `jhora_replication/postprocess.py` | Result normalization after calculation |
| `jhora_replication/tests/` | Pytest regression tests |
| `scripts/extract_pdf_metrics.py` | Extract metrics from `cases/*.pdf` |
| `配置/jhora.ini` | Default JHora-style configuration |
| `cases/` | Local Jagannatha Hora comparison exports |
| `cases/pdf_metrics_txt/` | PDF-linked full texts and pure metric extracts |

## License

This project is released under the [MIT License](LICENSE), a permissive open-source license.
