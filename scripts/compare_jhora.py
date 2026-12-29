"""从仓库根目录运行 python -m scripts.compare_jhora [--output-dir 目录]。"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

# PyJHora 导入时会向标准输出打印本地模块搜索路径。
with contextlib.redirect_stdout(io.StringIO()):
    from jhora_replication.tests import test_formal_acceptance as checks


def _write_csv(path: Path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def _report_fields(fields, dates, sample_count, output_dir, label="默认配置"):
    groups = defaultdict(list)
    for sample, value in fields:
        groups[value.module, value.field, value.unit].append((sample, value))

    summary = []
    print(f"{label}，逐列显示一致率与最大误差")
    for (module, field, unit), rows in groups.items():
        worst_case, worst = max(rows, key=lambda row: abs(row[1].difference))
        grade = max((v.grade for _, v in rows), key="SABF".index)
        count = sum(v.same_display for _, v in rows)
        fraction = f"{count / len(rows):.2%}"
        peak = abs(worst.difference)
        half = 0.5 if field == "digbala" else float(checks.PRINTED_HALF_UNIT)
        beyond_half = sum(abs(v.difference) > half for _, v in rows)
        print(f"{grade} {module} {field}  {count}/{len(rows)} {fraction}  "
              f"{peak:.7f} {unit}，超出半个末位 {beyond_half} 项")
        summary.append((
            module, field, grade, count, len(rows), fraction,
            peak, unit, worst_case, worst.item, beyond_half,
        ))
    if output_dir is None:
        return
    for key, size in checks.DASHA_ROW_COUNTS.items():
        changes = [row for row in dates if row[1] == key]
        worst_date = max(changes, key=lambda row: abs(row[-1]), default=None)
        total = sample_count * size
        same = total - len(changes)
        days = abs(worst_date[-1]) if worst_date else 0
        grade = "S" if not days else "B" if days <= checks.DASHA_DATE_PASS_DAYS else "F"
        summary.append((
            "大运起日", key, grade, same, total, f"{same / total:.4%}", days,
            "天", worst_date[0] if worst_date else "",
            f"第{worst_date[2]}行" if worst_date else "", "",
        ))
    _write_csv(
        output_dir / "precision-summary.csv",
        ["模块", "指标", "最低等级", "显示一致数", "可比数", "显示一致率",
         "最大绝对差", "误差单位", "最大差案例", "对象", "超出半个显示末位的数值项"],
        summary,
    )
    header = [
        "案例", "模块", "对象", "指标", "原版显示", "工程显示", "工程原值（角度为度）",
        "差值（工程减原版）", "误差单位", "A级上限", "兼容上限", "等级", "分类或排序差异",
    ]
    details = []
    differences = []
    for sample, v in fields:
        row = (
            sample, v.module, v.item, v.field, v.display(v.reference), v.display(v.actual),
            v.actual, v.difference, v.unit, v.limit, v.formal_limit, v.grade, v.mismatch,
        )
        details.append(row)
        if v.grade != "S":
            differences.append(row)
    _write_csv(output_dir / "precision-fields.csv", header, details)
    _write_csv(output_dir / "precision-differences.csv", header, differences)
    _write_csv(
        output_dir / "shadbala.csv",
        ["案例", "星体", "指标", "原版", "工程", "差值（工程减原版）"],
        ((s, v.item, v.field, v.reference, v.actual, v.difference)
         for s, v in fields if v.module == "Shadbala"),
    )


def _supplement_report(tmp_dir: Path, output_dir: Path | None):
    """分组保留补样数据。同编号交点对照不增加独立输入数。"""
    sup = checks.supplement
    summary, times, nadi = [], [], []
    all_fields, all_dates = [], []
    groups = [
        (root.name, group, ids)
        for root, batches in sup.BATCHES for group, ids in batches.items()
    ]
    for batch, folder, ids in groups:
        group = folder if batch == sup.ROOT.name else batch + folder
        fields, dates = [], []
        errors = []
        for number in ids:
            sample = f"{batch}/{folder}/case{number}.txt"
            bundle = checks.load_case_bundle(sample, tmp_dir)
            vedic = bundle["chart"]["vedic"]
            checks.test_formal_auxiliary_positions(bundle)
            checks.test_formal_config_compatible_varga_placements_match_exactly(bundle)
            checks.test_formal_arudha_markers_meet_acceptance(bundle)
            values = list(checks.precision_fields(bundle))
            fields.extend((sample, v) for v in values)
            grades = Counter(v.grade for v in values)
            changes = checks.dasha_date_differences(bundle)
            dates.extend(changes)
            endpoints = list(sup.maha_differences(bundle))
            for lord, key, reference, actual, diff in endpoints:
                times.append((group, number, lord, key, reference, actual, diff))
                errors.append(abs(diff))
            divisions = list(sup.nadyamsa_rows(bundle["path"]))
            for name, division, index, label in divisions:
                row = vedic["nadyamsa"][name]
                nadi.append((
                    group, number, name, division, row["division"], index, row["index"],
                    label, row["name"],
                ))
            summary.append((
                group, number, vedic["calculation_config"]["node_mode"],
                len(values), *(grades[g] for g in "SABF"),
                max(abs(v.difference) for v in values if v.module == "主盘"),
                len(divisions), sum(checks.DASHA_ROW_COUNTS.values()), len(changes),
                len(endpoints), sum(r[-1] == 0 for r in endpoints),
                max(abs(r[-1]) for r in endpoints),
            ))
        directory = output_dir / "supplement" / group if output_dir else None
        if directory:
            directory.mkdir(parents=True, exist_ok=True)
        _report_fields(fields, dates, len(ids), directory, label=f"补样 {group}")
        all_fields.extend(fields)
        all_dates.extend(dates)
        print(f"{group}共 {len(ids)} 盘，大运起日差异 {len(dates)} 行，"
              f"主期起止同秒 {errors.count(0)}/{len(errors)}，最大差 {max(errors)} 秒")
    if output_dir:
        _write_csv(
            output_dir / "supplement-summary.csv",
            ["组别", "案例号", "交点", "可比数值", "S", "A", "B", "F", "主盘最大差（角秒）",
             "D150 行数", "大运行数", "起日差异数", "主期端点数", "同秒数", "最大秒差"],
            summary,
        )
        _write_csv(
            output_dir / "supplement-maha.csv",
            ["组别", "案例号", "主期", "起止", "原版当地时间", "工程当地时间", "秒差"],
            times,
        )
        _write_csv(
            output_dir / "supplement-d150.csv",
            ["组别", "案例号", "对象", "原版 Division", "工程 Division",
             "原版 Index", "工程 Index", "原版名称", "工程名称"],
            nadi,
        )
    return all_fields, all_dates


def compare(output_dir: Path | None = None) -> None:
    """核对默认配置的数值、名序及日期。打印岁差对照复用 PDF 的默认日期。"""
    checks.test_reference_inventory()
    samples = (*checks.samples.SAMPLES, *checks.PDF_SAMPLES)
    differences = {"default": [], "printed": []}
    fields = []
    with TemporaryDirectory() as tmp:
        for sample in samples:
            bundle = checks.load_case_bundle(sample, Path(tmp))
            dates = checks.dasha_date_differences(bundle)
            differences["default"].extend(dates)
            if sample not in checks.PDF_SAMPLES:
                diagnostic = checks.load_case_bundle(sample, Path(tmp), printed=True)
                dates = checks.dasha_date_differences(diagnostic)
            differences["printed"].extend(dates)
            fields.extend((sample, v) for v in checks.precision_fields(bundle))

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
    _report_fields(fields, differences["default"], len(samples), output_dir)

    for mode, rows in differences.items():
        affected = {row[0] for row in rows}
        counts = Counter(row[1] for row in rows)
        total = sum(checks.DASHA_ROW_COUNTS.values()) * len(samples)
        title = "默认配置" if mode == "default" else "文本打印岁差，PDF 使用默认配置"
        print(f"\n{title}，整盘同日 {len(samples) - len(affected)}/{len(samples)}")
        for key, size in checks.DASHA_ROW_COUNTS.items():
            n = size * len(samples)
            maximum = max((abs(row[-1]) for row in rows if row[1] == key), default=0)
            print(f"{key:24} {n - counts[key]:5}/{n:5} "
                  f"同日率 {(n - counts[key]) / n:.4%}  最大差 {maximum} 天")
        print(f"共 {total} 行，差异 {len(rows)} 行，同日率 {(total - len(rows)) / total:.4%}")
        if output_dir is not None:
            _write_csv(
                output_dir / f"dasha-{mode}.csv",
                ["案例", "大运", "表内行号", "主期", "子期", "原版起日", "工程起日", "相差天数"],
                rows,
            )
    with TemporaryDirectory() as tmp:
        extra_fields, extra_dates = _supplement_report(Path(tmp), output_dir)
    fields.extend(extra_fields)
    grades = Counter(value.grade for _, value in fields)
    count = len(samples) + len(checks.supplement.SAMPLES)
    if output_dir is not None:
        combined = output_dir / "all"
        combined.mkdir(exist_ok=True)
        _report_fields(fields, differences["default"] + extra_dates, count, combined, label="全部导出")
    print(f"共 {count} 组，S 级 {grades['S']}/{len(fields)}（{grades['S'] / len(fields):.2%}），"
          f"A 级 {grades['A']}，B 级 {grades['B']}，F 级 {grades['F']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="核对 JHora 黄经、力量及大运，报告逐列精度")
    parser.add_argument("--output-dir", type=Path, help="写出精度汇总、逐项明细和差异 CSV")
    compare(parser.parse_args().output_dir)
