# NCERT Biology Dataset Explorer

A small Python validator for the NCERT Biology PDF corpus. It compares physical PDF page counts with `manifest.json` and checks the page records in `pages.jsonl` for missing/duplicate IDs, unknown document references, and missing, invalid, out-of-range, or duplicate physical-page positions.

## Requirements

- Python 3.12.10 (the version specified by the task)
- PyMuPDF

The implementation was executed and verified in this environment with **Python 3.13.5**. It has not yet been independently executed under Python 3.12.10, so do not interpret the environment test as a 3.12.10 test.

## Setup

Install the dependency:

```bash
python -m pip install PyMuPDF
```

Keep the original dataset and metadata outside this repository. The expected local layout is:

```text
your-workspace/
├── data/
│   ├── manifest.json
│   ├── pages.jsonl
│   └── NCERT_RAG_DATA/
│       ├── Class_11/Biology/*.pdf
│       └── Class_12/Biology/*.pdf
└── ncert-biology-dataset-explorer/
    └── scripts/validate_dataset.py
```

## Run

From the `ncert-biology-dataset-explorer` repository root, run:

```bash
python scripts/validate_dataset.py --manifest ../data/manifest.json --pages ../data/pages.jsonl --pdf-root ../data
```

Adjust the paths if your local folders are arranged differently. `--pdf-root` must be the directory immediately containing `NCERT_RAG_DATA/`, because the manifest paths include that folder name.

Exit codes:

- `0`: all checks passed
- `1`: validation completed but data issues were found
- `2`: setup, metadata, or input error

## Verified results for corpus `ncert-bio-v1`

Executed against the supplied original dataset:

| Class | PDFs | Readable physical pages |
|---|---:|---:|
| Class 11 | 19 | 252 |
| Class 12 | 13 | 228 |
| **Total** | **32** | **480** |

The run found 0 missing/unreadable PDFs, 0 page-count mismatches, 480 page records, 480 unique non-empty Page IDs, 0 missing/empty IDs, 0 duplicate IDs, 0 page-position issue documents, and 0 unknown document references. Result: `ALL CHECKS PASSED` (exit code 0).

### Empty-PDF-folder test

The same metadata files were retained while the PDF root contained no chapter PDFs. The validator reported all 32 PDFs missing, 0 readable PDF pages, and returned exit code 1 with `VALIDATION RESULT: ISSUES FOUND`, as expected.

## Notes

- Do not commit the textbook PDFs or extracted textbook content to this repository.
- Keep `manifest.json` and `pages.jsonl` local for validation unless the task maintainers explicitly request otherwise.
- The report for the upstream contribution is a separate file and should be the only file in the submission PR.
