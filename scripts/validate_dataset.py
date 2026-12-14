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


def load_manifest(path: Path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    docs = payload.get("documents")
    if not isinstance(docs, list):
        raise ValueError("manifest.json must contain a 'documents' list")
    return payload, docs


def load_pages(path: Path):
    records = []
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON on {path.name}:{line_no}: {exc}") from exc
    return records


def validate(manifest_path: Path, pages_path: Path, pdf_root: Path) -> int:
    manifest, documents = load_manifest(manifest_path)
    pages = load_pages(pages_path)
    errors = []
    docs_by_id = {}
    for doc in documents:
        doc_id = doc.get("document_id")
        if not doc_id:
            errors.append("Manifest document missing document_id")
        elif doc_id in docs_by_id:
            errors.append(f"Duplicate manifest document_id: {doc_id}")
        else:
            docs_by_id[doc_id] = doc

    page_ids = [p.get("page_id") for p in pages]
    id_counts = Counter(page_ids)
    duplicate_ids = sorted(pid for pid, count in id_counts.items() if pid and count > 1)
    missing_ids = sum(not pid for pid in page_ids)
    errors.extend(f"Duplicate Page ID: {pid}" for pid in duplicate_ids)
    if missing_ids:
        errors.append(f"Missing/empty Page IDs: {missing_ids}")

    refs = defaultdict(list)
    unknown_refs = []
    for record in pages:
        doc_id = record.get("document_id")
        if doc_id not in docs_by_id:
            unknown_refs.append(doc_id)
        else:
            refs[doc_id].append(record.get("physical_page_number"))
    if unknown_refs:
        errors.append(f"Page records reference unknown document IDs: {len(unknown_refs)}")

    class_pdf = Counter()
    class_pages = Counter()
    missing_pdfs, mismatches, position_issues = [], [], []
    print(f"Corpus version: {manifest.get('corpus_version', 'unknown')}")
    print("\nPDF and physical-page counts")
    for doc in documents:
        doc_id = doc.get("document_id", "UNKNOWN")
        class_no = doc.get("class", "Unknown")
        class_pdf[class_no] += 1
        expected = doc.get("physical_page_count")
        rel = doc.get("relative_path") or doc.get("pdf_filename")
        pdf_path = pdf_root / rel if rel else None
        if not pdf_path or not pdf_path.is_file():
            missing_pdfs.append(str(pdf_path) if pdf_path else doc_id)
            print(f"Class {class_no} | {doc_id}: MISSING PDF ({rel})")
        else:
            try:
                with fitz.open(pdf_path) as pdf:
                    actual = pdf.page_count
                class_pages[class_no] += actual
                status = "OK" if actual == expected else f"MISMATCH (expected {expected})"
                print(f"Class {class_no} | {doc_id}: {actual} pages — {status}")
                if actual != expected:
                    mismatches.append((doc_id, expected, actual))
            except Exception as exc:
                missing_pdfs.append(f"{pdf_path} (unreadable: {exc})")
                print(f"Class {class_no} | {doc_id}: UNREADABLE PDF ({exc})")

        expected_positions = set(range(1, (expected or 0) + 1))
        raw_positions = refs.get(doc_id, [])
        valid_positions = [p for p in raw_positions if isinstance(p, int) and not isinstance(p, bool)]
        missing = sorted(expected_positions - set(valid_positions))
        invalid = [p for p in raw_positions if not isinstance(p, int) or isinstance(p, bool)]
        out_of_range = sorted(p for p in valid_positions if p < 1 or (expected and p > expected))
        duplicates = sorted(p for p, count in Counter(valid_positions).items() if count > 1)
        if missing or invalid or out_of_range or duplicates:
            position_issues.append((doc_id, missing, invalid, out_of_range, duplicates))

    print("\nClass totals")
    for cls in sorted(class_pdf, key=str):
        print(f"Class {cls}: {class_pdf[cls]} PDFs, {class_pages[cls]} readable PDF pages")
    print(f"TOTAL: {sum(class_pdf.values())} PDFs, {sum(class_pages.values())} readable PDF pages")
    print("\nPage metadata checks")
    print(f"Page records: {len(pages)}")
    print(f"Unique non-empty Page IDs: {len({p for p in page_ids if p})}")
    print(f"Missing/empty Page IDs: {missing_ids}")
    print(f"Duplicate Page IDs: {len(duplicate_ids)}")
    print(f"Documents with page-position issues: {len(position_issues)}")
    print(f"Unknown document references: {len(unknown_refs)}")
    print("\nSummary")
    print(f"Missing/unreadable PDFs: {len(missing_pdfs)}")
    print(f"PDF page-count mismatches: {len(mismatches)}")
    print(f"Page-position issue documents: {len(position_issues)}")
    if missing_pdfs:
        for item in missing_pdfs: print(f"  MISSING: {item}")
    if mismatches:
        for item in mismatches: print(f"  MISMATCH: {item}")
    if position_issues:
        for item in position_issues: print(f"  PAGE POSITIONS: {item}")
    if errors:
        for error in errors: print(f"  ERROR: {error}")
    failed = bool(missing_pdfs or mismatches or position_issues or errors)
    print("\nVALIDATION RESULT:", "ISSUES FOUND" if failed else "ALL CHECKS PASSED")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NCERT Biology PDFs and page metadata.")
    parser.add_argument("--manifest", type=Path, required=True, help="Path to manifest.json")
    parser.add_argument("--pages", type=Path, required=True, help="Path to pages.jsonl")
    parser.add_argument("--pdf-root", type=Path, required=True, help="Directory containing NCERT_RAG_DATA/")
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
