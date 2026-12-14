#!/usr/bin/env python3
"""Validate NCERT Biology PDFs against manifest.json and pages.jsonl."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("ERROR: PyMuPDF is not installed. Run: python -m pip install PyMuPDF")
    raise SystemExit(2)


def load_manifest(path: Path) -> tuple[dict, list[dict]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    documents = payload.get("documents")
    if not isinstance(documents, list):
        raise ValueError("manifest.json must contain a 'documents' list")
    return payload, documents


def load_pages(path: Path) -> list[dict]:
    records = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on {path.name}:{line_number}: {exc}") from exc
    return records


def validate(manifest_path: Path, pages_path: Path, pdf_root: Path) -> int:
    manifest, documents = load_manifest(manifest_path)
    pages = load_pages(pages_path)

    docs_by_id = {}
    for doc in documents:
        doc_id = doc.get("document_id")
        if not doc_id:
            print("ERROR: manifest document missing document_id")
            continue
        if doc_id in docs_by_id:
            print(f"ERROR: duplicate document_id in manifest: {doc_id}")
        docs_by_id[doc_id] = doc

    page_ids = [p.get("page_id") for p in pages]
    page_id_counts = Counter(page_ids)
    duplicate_ids = sorted(pid for pid, count in page_id_counts.items() if pid and count > 1)
    missing_page_ids = sum(1 for pid in page_ids if not pid)

    refs_by_doc = defaultdict(list)
    for record in pages:
        doc_id = record.get("document_id")
        position = record.get("physical_page_number")
        if doc_id not in docs_by_id:
            print(f"ERROR: page references unknown document_id: {doc_id}")
            continue
        refs_by_doc[doc_id].append(position)

    print(f"Corpus version: {manifest.get('corpus_version', 'unknown')}")
    print("\nPDF and physical-page counts")
    print("-" * 68)

    class_pdf_counts = Counter()
    class_page_counts = Counter()
    missing_pdfs = []
    count_mismatches = []
    page_position_issues = []

    for doc in documents:
        doc_id = doc.get("document_id")
        class_no = doc.get("class", "Unknown")
        class_pdf_counts[class_no] += 1
        expected = doc.get("physical_page_count")
        relative_path = doc.get("relative_path") or doc.get("pdf_filename")
        pdf_path = pdf_root / relative_path if relative_path else None

        if not pdf_path or not pdf_path.is_file():
            missing_pdfs.append(str(pdf_path) if pdf_path else f"{doc_id}: no PDF path")
            print(f"Class {class_no} | {doc_id}: MISSING PDF ({relative_path})")
        else:
            try:
                with fitz.open(pdf_path) as pdf:
                    actual = pdf.page_count
                class_page_counts[class_no] += actual
                status = "OK" if actual == expected else f"MISMATCH (expected {expected})"
                print(f"Class {class_no} | {doc_id}: {actual} pages — {status}")
                if actual != expected:
                    count_mismatches.append((doc_id, expected, actual))
            except Exception as exc:
                missing_pdfs.append(f"{pdf_path} (could not open: {exc})")
                print(f"Class {class_no} | {doc_id}: UNREADABLE PDF ({exc})")

        positions = refs_by_doc.get(doc_id, [])
        valid_positions = [p for p in positions if isinstance(p, int)]
        expected_positions = set(range(1, (expected or 0) + 1))
        actual_positions = set(valid_positions)
        missing_positions = sorted(expected_positions - actual_positions)
        out_of_range = sorted(p for p in valid_positions if p < 1 or (expected and p > expected))
        duplicate_positions = sorted(
            p for p, count in Counter(valid_positions).items() if count > 1
        )
        if missing_positions or out_of_range or duplicate_positions:
            page_position_issues.append(
                (doc_id, missing_positions, out_of_range, duplicate_positions)
            )

    print("\nClass totals")
    for class_no in sorted(class_pdf_counts, key=lambda x: str(x)):
        print(
            f"Class {class_no}: {class_pdf_counts[class_no]} PDFs, "
            f"{class_page_counts[class_no]} readable PDF pages"
        )
    print(
        f"TOTAL: {sum(class_pdf_counts.values())} PDFs, "
        f"{sum(class_page_counts.values())} readable PDF pages"
    )

    print("\nPage metadata checks")
    print(f"Page records: {len(pages)}")
    print(f"Unique non-empty Page IDs: {len({p for p in page_ids if p})}")
    print(f"Missing/empty Page IDs: {missing_page_ids}")
    print(f"Duplicate Page IDs: {len(duplicate_ids)}")
    if duplicate_ids:
        for page_id in duplicate_ids:
            print(f"  DUPLICATE Page ID: {page_id}")
    if page_position_issues:
        print(f"Documents with page-position issues: {len(page_position_issues)}")
        for doc_id, missing, out_of_range, duplicates in page_position_issues:
            print(f"  {doc_id}: missing={missing}, out_of_range={out_of_range}, duplicate_positions={duplicates}")
    else:
        print("Missing, out-of-range, or duplicate page positions: 0")

    print("\nSummary")
    print(f"Missing/unreadable PDFs: {len(missing_pdfs)}")
    for item in missing_pdfs:
        print(f"  MISSING: {item}")
    print(f"PDF page-count mismatches: {len(count_mismatches)}")
    for doc_id, expected, actual in count_mismatches:
        print(f"  {doc_id}: expected {expected}, found {actual}")

    failed = bool(
        missing_pdfs or count_mismatches or duplicate_ids or missing_page_ids
        or page_position_issues
    )
    print("\nVALIDATION RESULT:", "ISSUES FOUND" if failed else "ALL CHECKS PASSED")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare NCERT Biology PDFs with manifest and page metadata."
    )
    parser.add_argument("--manifest", type=Path, required=True,
                        help="Path to data/manifest.json")
    parser.add_argument("--pages", type=Path, required=True,
                        help="Path to data/pages.jsonl")
    parser.add_argument("--pdf-root", type=Path, required=True,
                        help="Root directory containing NCERT_RAG_DATA/")
    args = parser.parse_args()

    for path in (args.manifest, args.pages):
        if not path.is_file():
            print(f"ERROR: metadata file not found: {path}")
            return 2
    if not args.pdf_root.is_dir():
        print(f"ERROR: PDF root directory not found: {args.pdf_root}")
        return 2

    try:
        return validate(args.manifest, args.pages, args.pdf_root)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
