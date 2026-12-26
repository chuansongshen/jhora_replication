"""Tests for local JHora reference-file discovery."""

from pathlib import Path

import pytest

from jhora_replication.tests import test_bhava_bala_dasa_extensions as metrics
from jhora_replication.tests.test_jhora_samples import (
    _discover_case_samples,
    _parse_birth_data,
    _sample_path,
)
from scripts import extract_pdf_metrics as pdf


def test_discover_case_samples_ignores_metrics_sidecars(tmp_path: Path) -> None:
    """纯指标侧写文件不能被当成完整出生案例。"""
    for name in ("case1.txt", "case2.txt", "case1_metrics_extract.txt", "case-note.txt"):
        (tmp_path / name).touch()

    assert _discover_case_samples(tmp_path) == ["case1.txt", "case2.txt"]


def test_pdf_without_full_export_only_writes_metrics(tmp_path):
    source = _sample_path("case11.pdf")
    pdf.process_pdf(source, output_dir=tmp_path)
    assert _discover_case_samples(tmp_path) == []
    sidecar = tmp_path / "case11_metrics_extract.txt"
    assert len(metrics._parse_bhava_table(sidecar.read_text(encoding="utf-8"))) == 12
    with pytest.raises(ValueError, match="缺少出生日期"):
        _parse_birth_data(sidecar)
    with pytest.raises(ValueError, match="无法仅合并"):
        pdf.process_pdf(source, output_dir=tmp_path, write_sidecar=False)


def test_merge_preserves_full_reference_and_is_repeatable(tmp_path, monkeypatch):
    monkeypatch.setattr(metrics, "CASE_DIR", tmp_path)
    name = "case1.txt"
    source = _sample_path(name).read_text(encoding="utf-8")
    header, table = source.split(pdf.SECTION_TITLE)
    original = header.rstrip().removesuffix("=" * 72).rstrip()
    table = table.strip().removeprefix("=" * 72).lstrip()
    full = tmp_path / name
    full.write_text(original, encoding="utf-8")
    sidecar = tmp_path / "case1_metrics_extract.txt"
    sidecar.write_text(table, encoding="utf-8")
    assert metrics._metrics_path(name) == sidecar
    assert len(metrics._parse_body_markers(metrics._full_path(name).read_text())) == 12
    pdf.merge_into_txt(full, table)
    merged = full.read_text(encoding="utf-8")
    assert merged.startswith(original)
    assert metrics._metrics_path(name) == full
    pdf.merge_into_txt(full, table)
    assert full.read_text(encoding="utf-8") == merged


def test_merge_refuses_to_overwrite_incomplete_export(tmp_path):
    full = tmp_path / "case1.txt"
    full.write_text("House | Bhava Bala", encoding="utf-8")
    with pytest.raises(ValueError, match="拒绝覆盖"):
        pdf.merge_into_txt(full, "new metrics")
    assert full.read_text(encoding="utf-8") == "House | Bhava Bala"
