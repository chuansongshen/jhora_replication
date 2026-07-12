# Arudha Formal Acceptance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the existing AL, A2–A11, and UL calculations pass the formal JHora acceptance line across all ten reference cases, while keeping MC/house cusps explicitly unaccepted until an independent JHora numeric reference exists.

**Architecture:** Keep the public `compute_aux_markers()` interface unchanged. Correct the internal Arudha exception test to use the configured 30° equal-house midpoint and add a local co-lord selector that honors node-reversed advancement. Add one formal test over all 120 marker values and small rule tests; do not alter MC/cusp calculation or unrelated marker formulas.

**Tech Stack:** Python 3.10+, pytest, existing PyJHora/JHora modules, Swiss Ephemeris-backed chart output.

## Global Constraints

- Formal Arudha upper bound is `5′`; sign placement must also match.
- `HouseTypeWanted=1` and `HouseCuspsInMiddle=1` define the current 30° equal-house midpoint model.
- `NodesInArudhas=1` and `HousesFromNodesReversed=1` are active in `config/jhora.ini`.
- Do not add dependencies, sample-specific offsets, or inferred MC/cusp references.
- Missing inputs must log and skip the affected marker using the existing behavior.

### Task 1: Add Failing Formal Arudha Tests

**Files:**
- Modify: `jhora_replication/tests/test_formal_acceptance.py`
- Create: `jhora_replication/tests/test_aux_marker_rules.py`

**Interfaces:**
- The formal test calls `generate_chart()` and compares `vedic["aux_markers"]` against `_parse_body_markers()` for `AL`, `A2`–`A11`, and `UL`.
- Rule tests call the internal helper introduced in Task 2 through its module-qualified name.

- [ ] **Step 1: Add the formal marker parameterization and rule cases.**

  Add a formal test that records every marker mismatch instead of stopping at the first row. Add rule cases for an exception whose raw Arudha lies in the same/opposite equal-house midpoint and for Aquarius/Leo node co-lord selection with reversed node advancement.

- [ ] **Step 2: Run the new tests before changing production code.**

  Run:

  ```bash
  python -m pytest jhora_replication/tests/test_aux_marker_rules.py jhora_replication/tests/test_formal_acceptance.py -k arudha -q
  ```

  Expected: the formal test fails on the current 17 Arudha outliers; the rule tests fail where the current sign-based exception or fixed co-lord behavior disagrees.

### Task 2: Correct Arudha Rules

**Files:**
- Modify: `jhora_replication/aux_markers.py`
- Test: `jhora_replication/tests/test_aux_marker_rules.py`

**Interfaces:**
- Keep `compute_aux_markers(jd, place, planet_longitudes, *, nodes_in_arudhas=True, arudhas_mod=None) -> Dict[str, float]` unchanged.
- Add private helpers only: one for dynamic Scorpio/Aquarius co-lord selection and one for equal-house exception detection.

- [ ] **Step 1: Implement the equal-house midpoint exception.**

  Replace the current `ar_sign == house_sign` check with:

  ```python
  relative_house = int((((arudha - lagna) % 360.0) / 30.0) + 0.5) % 12
  is_exception = relative_house in {house, (house + 6) % 12}
  ```

  Apply the existing 270° relocation only when `is_exception` is true.

- [ ] **Step 2: Implement dynamic node co-lord selection.**

  For Scorpio/Mars-Ketu and Aquarius/Saturn-Rahu, compare the two candidate planets using the existing JHora strength ordering (co-planets, relevant aspects, dignity, modality), then compare traditional advancement against `30° - node_degree` when the comparison reaches longitude. Use the selected candidate’s longitude in the existing degree formula. For all other signs retain the current fixed lord table.

- [ ] **Step 3: Preserve missing-input handling and add debug logging.**

  If a candidate lord longitude is absent, log at debug level and fall back to the traditional lord when available; otherwise skip that marker as today.

- [ ] **Step 4: Run focused tests.**

  Run:

  ```bash
  python -m pytest jhora_replication/tests/test_aux_marker_rules.py jhora_replication/tests/test_formal_acceptance.py -k arudha -q
  ```

  Expected: all 120 marker comparisons pass and the rule tests pass.

### Task 3: Update Acceptance Records and Verify

**Files:**
- Modify: `README.md`
- Modify: `README.zh-CN.md`
- Modify: `progress.md`
- Modify: `findings.md`
- Modify: `task_plan.md`

**Interfaces:**
- No public API changes.

- [ ] **Step 1: Replace the partial Arudha status with measured results.**

  Record `120/120` values within `5′`, state that MC/12 cusps remain unaccepted because no independent JHora numeric reference is present, and keep the limitation visible.

- [ ] **Step 2: Run the complete verification set.**

  Run:

  ```bash
  python -m pytest jhora_replication/tests/test_formal_acceptance.py -q
  python -m pytest jhora_replication/tests -q
  python -m compileall -q jhora_replication
  git diff --check
  ```

  Expected: no failures, xfails, or skips in the current case-backed suites.

- [ ] **Step 3: Commit the implementation and records.**

  ```bash
  git add jhora_replication/aux_markers.py jhora_replication/tests/test_aux_marker_rules.py jhora_replication/tests/test_formal_acceptance.py README.md README.zh-CN.md progress.md findings.md task_plan.md
  git commit -m "fix: formally accept arudha markers"
  ```
