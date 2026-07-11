# -*- coding: utf-8 -*-
"""星历安装脚本的离线、完整性校验测试。"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from scripts import install_ephemeris as installer


def test_default_manifest_pins_de431_assets() -> None:
    """正式安装清单必须固定到不可变的 DE431 历史资产。"""
    commit = "b51a083390bf3cdc93a6ba466cbc83b846c4cfc4"
    expected = {
        "sepl_18.se1": (
            484_055,
            "0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1",
        ),
        "semo_18.se1": (
            1_304_771,
            "ecfa54dbf5bc0b5a9bc3e04ed28629a821e98625eacae38f4070593bba0e2980",
        ),
    }

    assert {spec.name for spec in installer.EPHEMERIS_FILES} == set(expected)
    for spec in installer.EPHEMERIS_FILES:
        assert f"/{commit}/ephe/{spec.name}" in spec.url
        assert (spec.size, spec.sha256) == expected[spec.name]


def _spec(name: str, content: bytes) -> installer.EphemerisFile:
    return installer.EphemerisFile(
        name=name,
        url=f"https://example.invalid/{name}",
        size=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
    )


def test_install_from_directory_validates_and_installs_atomically(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    files = {
        "sepl_18.se1": b"planet-data",
        "semo_18.se1": b"moon-data",
    }
    monkeypatch.setattr(
        installer,
        "EPHEMERIS_FILES",
        tuple(_spec(name, content) for name, content in files.items()),
    )
    source = tmp_path / "source"
    source.mkdir()
    for name, content in files.items():
        (source / name).write_bytes(content)

    target = tmp_path / "target"
    installer.install_from_directory(source, target)

    assert {path.name: path.read_bytes() for path in target.iterdir()} == files
    assert not list(target.glob("*.tmp"))


def test_install_from_directory_rejects_corrupt_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        installer,
        "EPHEMERIS_FILES",
        (_spec("sepl_18.se1", b"expected"),),
    )
    source = tmp_path / "source"
    source.mkdir()
    (source / "sepl_18.se1").write_bytes(b"corrupt")

    with pytest.raises(installer.EphemerisInstallError, match="完整性校验失败"):
        installer.install_from_directory(source, tmp_path / "target")
