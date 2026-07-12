#!/usr/bin/env python3
"""从案例 PDF 抽取 Bhava Bala / Dasa 扩展 / 辅助标记，写入对应 txt。

默认扫描 ``cases/`` 与 ``case1/`` 下的 ``*.pdf``，输出写到 PDF 所在目录：
  - ``{stem}.txt``：完整参考文本（若已存在则合并指标段）
  - ``{stem}_metrics_extract.txt``：纯指标抽取

用法:
    python scripts/extract_pdf_metrics.py
    python scripts/extract_pdf_metrics.py --cases-dir cases --output-dir cases
    python scripts/extract_pdf_metrics.py --pdf case1/case1.pdf --output-dir case1
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Iterable

try:
    import fitz  # PyMuPDF
except ImportError as exc:  # pragma: no cover
    raise SystemExit("需要安装 PyMuPDF: pip install pymupdf") from exc

HOUSE_ORD = [
    "1st", "2nd", "3rd", "4th", "5th", "6th",
    "7th", "8th", "9th", "10th", "11th", "12th",
]
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NUM_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
SECTION_TITLE = "Bhava Bala / Dasa extensions / Aux markers (extracted from PDF)"


def cluster_rows(words: list[tuple[float, float, str]], tol: float = 2.5):
    items = sorted(words, key=lambda t: (t[0], t[1]))
    rows: list = []
    for y, x, text in items:
        if not rows or abs(y - rows[-1][0]) > tol:
            rows.append([y, [(x, text)]])
        else:
            rows[-1][1].append((x, text))
    out = []
    for y, cells in rows:
        cells.sort(key=lambda c: c[0])
        out.append((y, cells))
    return out


def page_words(page) -> list[tuple[float, float, str]]:
    return [(w[1], w[0], w[4]) for w in page.get_text("words")]


def row_texts(cells) -> list[str]:
    return [t for _, t in cells]


def format_pair(body: str, date: str, body_width: int = 4) -> str:
    return f"{body:<{body_width}} {date}"


def format_dasa_block(title: str, mahas: list[tuple[str, list[tuple[str, str]]]]) -> str:
    max_body = 3
    for lord, ants in mahas:
        max_body = max(max_body, len(lord))
        for body, _ in ants:
            max_body = max(max_body, len(body))
    bw = max_body
    lines = [title, ""]
    for lord, ants in mahas:
        if not ants:
            continue
        first = [f"{lord:<{bw}}"]
        for body, date in ants[:6]:
            first.append(format_pair(body, date, bw))
        lines.append("  ".join(first).rstrip())
        if len(ants) > 6:
            second = [" " * bw]
            for body, date in ants[6:]:
                second.append(format_pair(body, date, bw))
            lines.append("  ".join(second).rstrip())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse_dasa_rows(rows, start_title_substr: str, stop_title_substrs: Iterable[str]):
    start_idx = None
    for i, (_y, cells) in enumerate(rows):
        joined = " ".join(row_texts(cells))
        if start_title_substr in joined:
            start_idx = i + 1
            break
    if start_idx is None:
        return []

    mahas: list[tuple[str, list[tuple[str, str]]]] = []
    i = start_idx
    while i < len(rows):
        _y, cells = rows[i]
        texts = row_texts(cells)
        joined = " ".join(texts)
        if any(s in joined for s in stop_title_substrs):
            break
        if not texts:
            i += 1
            continue
        if DATE_RE.match(texts[-1]):
            lord = texts[0]
            rest = texts[1:]
            pairs: list[tuple[str, str]] = []
            j = 0
            while j + 1 < len(rest):
                body, date = rest[j], rest[j + 1]
                if DATE_RE.match(date):
                    pairs.append((body, date))
                    j += 2
                else:
                    j += 1
            if i + 1 < len(rows):
                _y2, cells2 = rows[i + 1]
                texts2 = row_texts(cells2)
                joined2 = " ".join(texts2)
                if (
                    texts2
                    and not any(s in joined2 for s in stop_title_substrs)
                    and DATE_RE.match(texts2[-1])
                    and len(pairs) < 12
                    and len(texts2) >= 2
                    and DATE_RE.match(texts2[1])
                ):
                    j = 0
                    while j + 1 < len(texts2) and len(pairs) < 12:
                        body, date = texts2[j], texts2[j + 1]
                        if DATE_RE.match(date):
                            pairs.append((body, date))
                            j += 2
                        else:
                            j += 1
                    i += 1
            if pairs:
                mahas.append((lord, pairs))
        i += 1
    return mahas


def extract_bhava_bala(page) -> str:
    rows = cluster_rows(page_words(page), tol=2.5)
    in_bhava = False
    bhava_rows: list[tuple] = []
    shad_rows: list[list[str]] = []
    in_shad = False
    planet_names = {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"}

    for _y, cells in rows:
        texts = row_texts(cells)
        joined = " ".join(texts)
        if "House" in texts and "Bhava" in joined and "Bala" in joined:
            in_bhava = True
            in_shad = False
            continue
        if "Planet" in texts and "Shadbala" in joined:
            in_bhava = False
            in_shad = True
            continue
        if in_bhava:
            idx = None
            for k, tok in enumerate(texts):
                if tok in HOUSE_ORD:
                    idx = k
                    break
            if idx is not None and idx + 5 < len(texts):
                house = texts[idx]
                bb, ir, lb, dig, drig = texts[idx + 1 : idx + 6]
                if all(NUM_RE.match(v) for v in (bb, ir, lb, dig, drig)):
                    bhava_rows.append((house, bb, ir, lb, dig, drig))
        if in_shad:
            if texts and texts[0] in planet_names:
                vals: list[str] = []
                for tok in texts[1:]:
                    if NUM_RE.match(tok):
                        vals.append(tok)
                    if len(vals) == 5:
                        break
                if len(vals) == 5:
                    shad_rows.append([texts[0]] + vals)
            elif shad_rows and texts and texts[0] not in planet_names:
                if not (texts and NUM_RE.match(texts[0])):
                    in_shad = False

    if not bhava_rows:
        return ""

    seen: set[str] = set()
    uniq = []
    for row in bhava_rows:
        if row[0] not in seen:
            seen.add(row[0])
            uniq.append(row)

    lines = ["House | Bhava Bala | In rupas | Lord’s bala | DigBala | DrigBala"]
    for house, bb, ir, lb, dig, drig in uniq:
        lines.append(f"{house:<5} | {bb:<10} | {ir:<8} | {lb:<12} | {dig:<7} | {drig}")
    lines.append("")
    if shad_rows:
        lines.append("Planet   | Shadbala | In rupas | % Strength | IshtaPhala | KashtaPhala")
        for row in shad_rows:
            planet, shad, ir, pct, ishta, kashta = row
            lines.append(
                f"{planet:<8} | {shad:<8} | {ir:<8} | {pct:<10} | {ishta:<10} | {kashta}"
            )
        lines.append("")
    return "\n".join(lines)


def extract_dasa_page_sections(page, sections: list[tuple[str, str, list[str]]]) -> str:
    rows = cluster_rows(page_words(page), tol=2.0)
    chunks = []
    for start, title, stops in sections:
        mahas = parse_dasa_rows(rows, start, stops)
        if mahas:
            chunks.append(format_dasa_block(title, mahas))
    return "\n".join(chunks)


def extract_chart_markers(page) -> list[str]:
    words = page.get_text("words")
    markers_wanted = {
        "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11",
        "UL", "SL", "BB", "PP", "AL",
    }
    marks = [(w[4], w[0], w[1]) for w in words if w[4] in markers_wanted]
    if not marks:
        return []
    mid = page.rect.width / 2
    left = {m[0] for m in marks if m[1] < mid}
    right = {m[0] for m in marks if m[1] >= mid}
    order = ["A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "UL", "SL", "BB", "PP", "AL"]
    lines = []
    left_s = [m for m in order if m in left]
    right_s = [m for m in order if m in right]
    if left_s:
        lines.append("Left chart markers: " + ", ".join(left_s))
    if right_s:
        lines.append("Right chart markers: " + ", ".join(right_s))
    return lines


def extract_body_special_lagnas(page) -> str:
    rows = cluster_rows(page_words(page), tol=2.0)
    lines = []
    for _y, cells in rows:
        texts = row_texts(cells)
        joined = " ".join(texts)
        if "'" not in joined:
            continue
        if any(
            k in joined
            for k in (
                "Sree Lagna",
                "Bhava Lagna",
                "Hora Lagna",
                "Ghati Lagna",
                "Vighati Lagna",
                "Varnada Lagna",
            )
        ):
            lines.append(joined)
        if texts and texts[0] == "Lagna" and "Longitude" not in joined:
            lines.append(joined)
    if not lines:
        return ""
    return "Special Lagna / related body longitudes (from PDF page 1):\n\n" + "\n".join(lines) + "\n"


def extract_all(pdf_path: Path) -> str:
    doc = fitz.open(pdf_path)
    parts: list[str] = [f"# Extracted metrics from {pdf_path.name}", ""]

    p0 = doc[0]
    body_spec = extract_body_special_lagnas(p0)
    if body_spec:
        parts.append(body_spec)

    marker_lines: list[str] = []
    ml = extract_chart_markers(p0)
    if ml:
        marker_lines.append("[page 1 Rasi/Navamsa]")
        marker_lines.extend(ml)
    for pi in range(min(8, doc.page_count), doc.page_count):
        ml = extract_chart_markers(doc[pi])
        if ml:
            marker_lines.append(f"[page {pi + 1} divisional charts]")
            marker_lines.extend(ml)
    if marker_lines:
        parts.append("Auxiliary markers on charts (A2–A11, UL, SL, BB, PP, AL):")
        parts.append("")
        parts.extend(marker_lines)
        parts.append("")
        parts.append(
            "Note: A2–A11/UL/SL/BB/PP appear as diagram labels on charts in the PDF; "
            "longitude rows for A2–A11/UL (when present) are already in body-details of "
            "full calculation text exports."
        )
        parts.append("")

    if doc.page_count >= 2:
        bb = extract_bhava_bala(doc[1])
        if bb:
            parts.append(bb)

    if doc.page_count >= 5:
        parts.append(
            extract_dasa_page_sections(
                doc[4],
                [
                    (
                        "Lagna Kendradi Rasi Dasa",
                        "Lagna Kendradi Rasi Dasa of D-1 (fructification of yogas):",
                        ["Drigdasa"],
                    ),
                    (
                        "Drigdasa",
                        "Drigdasa of D-1 (religious and spiritual activities):",
                        ["Shoola"],
                    ),
                ],
            )
        )
    if doc.page_count >= 6:
        parts.append(
            extract_dasa_page_sections(
                doc[5],
                [
                    ("Shoola dasa", "Shoola dasa (troubles and death):", ["Niryana Shoola"]),
                    (
                        "Niryana Shoola",
                        "Niryana Shoola Dasa (death):",
                        ["Vimsottari", "Tribhagi", "Yogini"],
                    ),
                ],
            )
        )
    if doc.page_count >= 7:
        parts.append(
            extract_dasa_page_sections(
                doc[6],
                [("Tribhagi", "Vimsottari Dasa - Tribhagi variation ():", ["Yogini"])],
            )
        )
    if doc.page_count >= 8:
        parts.append(
            extract_dasa_page_sections(
                doc[7],
                [
                    (
                        "Yogini Dasa",
                        "Yogini Dasa (with planets replacing Yoginis):",
                        ["END_OF_PAGE_SENTINEL"],
                    )
                ],
            )
        )

    text = "\n".join(p for p in parts if p is not None)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def merge_into_txt(txt_path: Path, metrics: str) -> str:
    section_header = "\n\n" + "=" * 72 + "\n" + SECTION_TITLE + "\n" + "=" * 72 + "\n\n"

    if not txt_path.exists():
        content = (
            f"# Auto-generated reference extract for {txt_path.stem}\n"
            f"# Source: {txt_path.stem}.pdf\n"
            + section_header
            + metrics
        )
        txt_path.write_text(content, encoding="utf-8")
        return f"created {txt_path.name}"

    original = txt_path.read_text(encoding="utf-8", errors="replace")
    if SECTION_TITLE in original:
        idx = original.index(SECTION_TITLE)
        start = original.rfind("=" * 10, 0, idx)
        if start == -1:
            start = idx
        prefix = original[:start].rstrip() + "\n"
        txt_path.write_text(prefix + section_header + metrics, encoding="utf-8")
        return f"replaced prior extract section in {txt_path.name}"

    m = re.search(r"(?m)^House\s*\|?\s*Bhava Bala", original)
    if m:
        tail = original[m.start() :]
        if "Lagna Kendradi" in tail or "Drigdasa" in tail or len(tail) < 20000:
            prefix = original[: m.start()].rstrip() + "\n"
            txt_path.write_text(prefix + section_header + metrics, encoding="utf-8")
            return f"replaced trailing Bhava/Dasa block in {txt_path.name}"

    txt_path.write_text(original.rstrip() + "\n" + section_header + metrics, encoding="utf-8")
    return f"appended metrics to {txt_path.name}"


def process_pdf(
    pdf_path: Path,
    *,
    output_dir: Path,
    write_sidecar: bool = True,
) -> None:
    print(f"Processing {pdf_path} ...")
    metrics = extract_all(pdf_path)
    houses = re.findall(
        r"(?m)^(1st|2nd|3rd|4th|5th|6th|7th|8th|9th|10th|11th|12th)\s*\|", metrics
    )
    if len(houses) != 12:
        print(f"  WARN: expected 12 Bhava houses, got {len(houses)}: {houses}", file=sys.stderr)
    for key in [
        "Bhava Bala",
        "Lagna Kendradi",
        "Drigdasa",
        "Shoola dasa",
        "Niryana Shoola",
        "Tribhagi",
        "Yogini",
    ]:
        if key not in metrics:
            print(f"  WARN: missing section: {key}", file=sys.stderr)

    output_dir.mkdir(parents=True, exist_ok=True)
    if write_sidecar:
        sidecar = output_dir / f"{pdf_path.stem}_metrics_extract.txt"
        sidecar.write_text(metrics, encoding="utf-8")
        print(f"  wrote {sidecar}")

    txt_path = output_dir / f"{pdf_path.stem}.txt"
    status = merge_into_txt(txt_path, metrics)
    print(f"  {status} -> {txt_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf",
        action="append",
        type=Path,
        help="指定 PDF（可重复）。默认处理 cases/ 下全部 PDF。",
    )
    parser.add_argument(
        "--no-sidecar",
        action="store_true",
        help="不写 *_metrics_extract.txt 纯抽取文件",
    )
    parser.add_argument(
        "--cases-dir",
        type=Path,
        default=None,
        help="扫描 PDF 的目录；默认同时扫描 cases/ 与 case1/",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="输出目录；默认与各 PDF 同目录",
    )
    args = parser.parse_args(argv)

    repo = Path(__file__).resolve().parents[1]
    if args.pdf:
        pdfs = [p if p.is_absolute() else repo / p for p in args.pdf]
    elif args.cases_dir is not None:
        cases_dir = args.cases_dir if args.cases_dir.is_absolute() else repo / args.cases_dir
        pdfs = sorted(cases_dir.glob("*.pdf"))
    else:
        pdfs = []
        for folder in (repo / "cases", repo / "case1"):
            if folder.is_dir():
                pdfs.extend(sorted(folder.glob("*.pdf")))
        # 去重（同一路径只处理一次）
        pdfs = sorted({p.resolve(): p for p in pdfs}.values(), key=lambda p: str(p))

    if not pdfs:
        print("未找到 PDF", file=sys.stderr)
        return 1

    for pdf in pdfs:
        if not pdf.exists():
            print(f"不存在: {pdf}", file=sys.stderr)
            return 1
        out = args.output_dir
        if out is None:
            out_dir = pdf.parent
        else:
            out_dir = out if out.is_absolute() else repo / out
        process_pdf(
            pdf,
            output_dir=out_dir,
            write_sidecar=not args.no_sidecar,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
