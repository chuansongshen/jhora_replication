"""Tests for local JHora reference-file discovery."""

from pathlib import Path

from jhora_replication.tests.test_jhora_samples import _discover_case_samples


def test_discover_case_samples_ignores_metrics_sidecars(tmp_path: Path) -> None:
    """纯指标侧写文件不能被当成完整出生案例。"""
    for name in ("case1.txt", "case2.txt", "case1_metrics_extract.txt", "case-note.txt"):
        (tmp_path / name).touch()

    assert _discover_case_samples(tmp_path) == ["case1.txt", "case2.txt"]
