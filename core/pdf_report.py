"""
Zero-dependency PDF 1.4 Report Generator for Chandu AI Lab Experiments.
Produces clean, valid, multi-page PDF documents with zero external dependencies.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List


def _pdf_escape(text: str) -> str:
    safe = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in str(text or ""))
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_text(text: str, max_chars: int = 86) -> List[str]:
    words = str(text or "").split()
    if not words:
        return [""]
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def build_experiments_pdf(experiments: List[Dict[str, Any]], analysis_text: str = "") -> bytes:
    """Build a formatted PDF 1.4 report of all logged ML experiments."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_runs = len(experiments)
    best_acc = max((float(e.get("accuracy", 0.0) or 0.0) for e in experiments), default=0.0)
    low_loss = min((float(e.get("loss", 0.0) or 0.0) for e in experiments), default=0.0)

    # Prepare lines as (font_key, font_size, text)
    doc_lines: List[tuple[str, int, str]] = [
        ("F2", 18, "CHANDU AI LAB - EXPERIMENT REPORT"),
        ("F1", 10, f"Generated: {generated_at}   |   Total Runs: {total_runs}"),
        ("F1", 10, "-" * 88),
        ("F2", 12, "EXECUTIVE SUMMARY"),
        ("F1", 10, f"Best Accuracy: {best_acc:.4f}    |    Lowest Loss: {low_loss:.4f}"),
        ("F1", 10, ""),
        ("F2", 12, "EXPERIMENT RUNS"),
        ("F2", 9, f"{'#':<3} {'Project':<18} {'Model':<18} {'Dataset':<14} {'Acc':<8} {'Loss':<8}"),
        ("F1", 9, "-" * 88),
    ]

    for idx, exp in enumerate(experiments, 1):
        name = str(exp.get("name", ""))[:17]
        model = str(exp.get("model", ""))[:17]
        dataset = str(exp.get("dataset", ""))[:13]
        acc = f"{float(exp.get('accuracy', 0.0) or 0.0):.4f}"
        loss = f"{float(exp.get('loss', 0.0) or 0.0):.4f}"
        doc_lines.append(("F1", 9, f"{idx:<3} {name:<18} {model:<18} {dataset:<14} {acc:<8} {loss:<8}"))
        notes = str(exp.get("notes", "")).strip()
        if notes:
            for nl in _wrap_text(f"    Notes: {notes}", 84):
                doc_lines.append(("F1", 8, nl))

    if analysis_text.strip():
        doc_lines.append(("F1", 10, ""))
        doc_lines.append(("F2", 12, "AI ANALYSIS"))
        for raw_line in analysis_text.splitlines():
            for wl in _wrap_text(raw_line, 86):
                doc_lines.append(("F1", 9, wl))

    # Paginate into Letter pages (612 x 792 pt)
    pages_streams: List[bytes] = []
    y = 750
    cmds: List[str] = []

    def _flush_page() -> None:
        nonlocal cmds, y
        pages_streams.append("\n".join(cmds).encode("latin-1"))
        cmds = []
        y = 750

    for font_key, size, text in doc_lines:
        line_h = size + 5
        if y - line_h < 52:
            _flush_page()
        escaped = _pdf_escape(text)
        cmds.append(f"BT /{font_key} {size} Tf 48 {y} Td ({escaped}) Tj ET")
        y -= line_h

    if cmds or not pages_streams:
        _flush_page()

    # Assemble PDF 1.4 objects
    objects: List[bytes] = []
    # 1: Catalog, 2: Pages, 3: F1 Courier, 4: F2 Courier-Bold
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

    page_obj_ids = []
    base_id = 5
    for i in range(len(pages_streams)):
        page_obj_ids.append(base_id + i * 2)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids).encode("ascii")
    objects.append(
        b"2 0 obj\n<< /Type /Pages /Kids [" + kids_str + b"] /Count "
        + str(len(page_obj_ids)).encode("ascii")
        + b" >>\nendobj\n"
    )
    objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")
    objects.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Bold >>\nendobj\n")

    for i, stream in enumerate(pages_streams):
        page_id = base_id + i * 2
        content_id = page_id + 1
        objects.append(
            f"{page_id} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>\nendobj\n".encode("ascii")
        )
        objects.append(
            f"{content_id} 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream\nendobj\n"
        )

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)
