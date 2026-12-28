#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that Markdown table cells and headings survive in a rendered PDF.

Usage:
    python scripts/check_pdf_text.py <report.pdf> <report.final.md>

Every non-separator table cell and every H2/H3 heading in the Markdown source
is normalized (Markdown emphasis/backticks/backslashes removed, whitespace
ignored) and looked up in the PDF text layer.

Exit codes:
    0  all checked items were found
    1  one or more items are missing from the PDF text layer
    2  bad input or missing dependency (PyMuPDF / ``pymupdf``)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MISSING_DEPENDENCY = (
    "缺少依赖 pymupdf。请在运行此脚本的 Python 环境安装："
    "pip install pymupdf，或用 uv pip install --python <该解释器> pymupdf；"
    "本项目已完成安装，请使用 D:\\proj\\reports\\.venv\\Scripts\\python.exe"
)


def norm(text: str) -> str:
    """Normalize Markdown/PDF text for whitespace-insensitive comparison."""
    text = text.replace("**", "").replace("`", "").replace("\\", "")
    return re.sub(r"\s+", "", text)


def check(pdf_path: Path, markdown_path: Path) -> tuple[int, list[tuple[str, str]]]:
    """Return (checked_item_count, missing_items) for one PDF/Markdown pair."""
    try:
        import pymupdf
    except ImportError as exc:  # pragma: no cover - depends on caller's environment
        raise RuntimeError(MISSING_DEPENDENCY) from exc

    with pymupdf.open(pdf_path) as document:
        pdf_text = "\n".join(page.get_text() for page in document)

    normalized_pdf = norm(pdf_text)
    lines = markdown_path.read_text(encoding="utf-8-sig").splitlines()

    checked = 0
    missing: list[tuple[str, str]] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|"):
            for cell in [part.strip() for part in stripped.strip("|").split("|")]:
                normalized_cell = norm(cell)
                if len(normalized_cell) < 2 or set(normalized_cell) <= set("-: "):
                    continue
                checked += 1
                if normalized_cell not in normalized_pdf:
                    missing.append(("CELL", cell[:50]))
        elif stripped.startswith("## ") or stripped.startswith("### "):
            heading = norm(stripped.lstrip("#").strip())
            checked += 1
            if heading and heading not in normalized_pdf:
                missing.append(("HEAD", heading[:50]))

    return checked, missing


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(
        description="检查 final.md 的表格单元格与 H2/H3 标题是否都出现在 PDF 文本层。",
    )
    parser.add_argument("pdf", type=Path, help="渲染后的 PDF 文件")
    parser.add_argument("markdown", type=Path, help="渲染前的 Markdown 源文件（通常是 {filename}.final.md）")
    args = parser.parse_args(argv)

    for label, path in (("PDF", args.pdf), ("Markdown", args.markdown)):
        if not path.is_file():
            print(f"找不到 {label} 文件：{path}", file=sys.stderr)
            return 2

    try:
        checked, missing = check(args.pdf, args.markdown)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:  # invalid PDF / unreadable file: report, do not traceback
        print(f"检查失败：{exc}", file=sys.stderr)
        return 2

    print(f"检查项 {checked}｜缺失 {len(missing)}")
    for kind, value in missing:
        print("  MISS", kind, value)
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
