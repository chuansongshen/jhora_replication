# -*- coding: utf-8 -*-
"""Swiss Ephemeris 可复现配置层测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from jhora_replication.ephemeris import (
    EphemerisConfigurationError,
    configure_ephemeris,
    jhora8_delta_t_override,
    jhora8_delta_t_seconds,
    restore_ephemeris_state,
)


class _FakeSwe:
    FLG_JPLEPH = 1
    FLG_SWIEPH = 2
    FLG_MOSEPH = 4
    MOON = 1
    TRUE_NODE = 11
    MEAN_NODE = 10
    DELTAT_AUTOMATIC = -1e-10
    version = "test"

    def __init__(self, result_flag: int = FLG_SWIEPH) -> None:
        self.result_flag = result_flag
        self.paths: list[str] = []
        self.delta_t_values: list[float] = []

    def set_ephe_path(self, value: str) -> None:
        self.paths.append(value)

    def calc_ut(self, _jd: float, _body: int, _flags: int):
        return ((0.0,) * 6, self.result_flag)

    def set_delta_t_userdef(self, value: float) -> None:
        self.delta_t_values.append(value)


class _FakeDrik:
    PLANET_FLAGS = 2


def _write_placeholder_ephemeris(path: Path) -> None:
    path.mkdir()
    (path / "sepl_18.se1").write_bytes(b"planet data based on DE431")
    (path / "semo_18.se1").write_bytes(b"moon data based on DE431")


def test_configure_ephemeris_uses_explicit_directory_and_reports_backend(
    tmp_path: Path,
) -> None:
    _write_placeholder_ephemeris(tmp_path / "ephe")
    swe = _FakeSwe()

    metadata, state = configure_ephemeris(
        swe,
        _FakeDrik,
        jd_utc=2459618.0875,
        true_nodes=True,
        explicit_path=tmp_path / "ephe",
        fallback_path=tmp_path / "fallback",
        strict=True,
        compatibility="JHORA_8",
    )

    assert swe.paths == [str((tmp_path / "ephe").resolve())]
    assert metadata["moon_backend"] == "SWIEPH"
    assert metadata["node_backend"] == "SWIEPH"
    assert metadata["fallback_used"] is False
    assert metadata["compatibility"] == "JHORA_8"
    assert metadata["data_release"] == "DE431"
    assert state.delta_t_overridden is True

    restore_ephemeris_state(swe, state)
    assert swe.delta_t_values[-1] == swe.DELTAT_AUTOMATIC


def test_configure_ephemeris_rejects_incomplete_explicit_directory(
    tmp_path: Path,
) -> None:
    incomplete = tmp_path / "ephe"
    incomplete.mkdir()
    (incomplete / "sepl_18.se1").write_bytes(b"planet")

    with pytest.raises(EphemerisConfigurationError, match="semo_18.se1"):
        configure_ephemeris(
            _FakeSwe(),
            _FakeDrik,
            jd_utc=2459618.0875,
            true_nodes=True,
            explicit_path=incomplete,
            fallback_path=tmp_path / "fallback",
            strict=True,
            compatibility="JHORA_8",
        )


def test_configure_ephemeris_rejects_moshier_in_strict_mode(tmp_path: Path) -> None:
    _write_placeholder_ephemeris(tmp_path / "ephe")
    with pytest.raises(EphemerisConfigurationError, match="Moshier"):
        configure_ephemeris(
            _FakeSwe(_FakeSwe.FLG_MOSEPH),
            _FakeDrik,
            jd_utc=2459618.0875,
            true_nodes=True,
            explicit_path=tmp_path / "ephe",
            fallback_path=tmp_path / "fallback",
            strict=True,
            compatibility="MODERN",
        )


def test_jhora8_delta_t_is_a_version_rule_not_a_sample_rule() -> None:
    value_2022 = jhora8_delta_t_seconds(2459618.0875)
    value_2023 = jhora8_delta_t_seconds(2459983.0875)

    assert 74.2 <= value_2022 <= 74.4
    assert value_2023 > value_2022


@pytest.mark.parametrize(
    "year,seconds",
    [
        (1800, 13.70 - 0.000091 * 0.2 * 155**2),
        (1898, -4.66 - 0.000091 * 0.2 * 57**2),
        (1900, -2.72 - 0.000091 * 0.2 * 55**2),
        (2000, 63.83),
        (2016, 68.01),
        (2019, 69.50),
    ],
)
def test_jhora8_delta_t_table_and_transition(year, seconds):
    jd = 2451545 + (year - 2000) * 365.2425
    assert jhora8_delta_t_override(jd) == pytest.approx(seconds, abs=1e-8)
    assert jhora8_delta_t_override(jd + 1e-5) == pytest.approx(seconds, abs=1e-6)
    if year == 1800:
        assert jhora8_delta_t_override(jd - 1) is None
    else:
        assert jhora8_delta_t_override(jd - 1e-5) == pytest.approx(seconds, abs=1e-6)
