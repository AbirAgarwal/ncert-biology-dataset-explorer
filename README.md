# NCERT Biology Dataset Explorer

A small Python utility for checking the NCERT Biology PDF corpus against its
metadata. It counts physical PDF pages, compares them with `physical_page_count`
in `manifest.json`, and checks the page records in `pages.jsonl` for missing or
duplicate IDs and page positions.

## Requirements

- Python **3.12.10**
- The NCERT Biology dataset files, stored locally
- `manifest.json` and `pages.jsonl` from the RAGUnderPressure repository

## Setup

1. Download and extract the NCERT Biology dataset from the Google Drive folder
   linked in [RAGUnderPressure Task 02](https://github.com/opencodeiiita/RAGUnderPressure/issues/40).
2. Keep the extracted folder structure and original PDF filenames unchanged.
   The dataset should contain paths such as:

   ```text
   NCERT_RAG_DATA/
   ├── Class_11/
   │   └── Biology/
   │       └── The Living World.pdf
   └── Class_12/
       └── Biology/
           └── ...
   ```

3. Obtain `manifest.json` and `pages.jsonl` from the
   [RAGUnderPressure data directory](https://github.com/opencodeiiita/RAGUnderPressure/tree/main/data).
   Keep both files in a local `data/` directory alongside this repository:

   ```text
   project-folder/
   ├── data/
   │   ├── manifest.json
   │   └── pages.jsonl
   ├── NCERT_RAG_DATA/
   └── ncert-biology-dataset-explorer/
       ├── README.md
       └── scripts/
           └── validate_dataset.py
   ```

4. Install the dependency:

   ```bash
   python -m pip install PyMuPDF
   ```

## Run the validation

Run this from the directory that contains `data/`, `NCERT_RAG_DATA/`, and the
cloned/downloaded project folder. Adjust the script path if you place this
repository elsewhere.

```bash
python ncert-biology-dataset-explorer/scripts/validate_dataset.py --manifest data/manifest.json --pages data/pages.jsonl --pdf-root .
```

The script prints per-document PDF page counts, class totals, total PDFs/pages,
missing or unreadable PDFs, page-count mismatches, duplicate Page IDs, and
missing, out-of-range, or duplicate physical page positions. It exits with
status `0` when all checks pass, `1` when validation issues are found, and `2`
when the inputs or environment are invalid.

## Empty-PDF-folder test

This test checks that the script identifies missing PDFs while still reading
the two metadata files. Create an empty directory and run the same command with
that directory as `--pdf-root`:

```bash
mkdir empty-pdf-folder
python ncert-biology-dataset-explorer/scripts/validate_dataset.py --manifest data/manifest.json --pages data/pages.jsonl --pdf-root empty-pdf-folder
```

The expected behavior is that all manifest PDFs are reported as missing while
metadata-level checks (Page IDs and physical page positions) still run. The
validation result should report `ISSUES FOUND`. Do not replace the real dataset
with this folder when performing the full validation.

## Expected dataset totals

According to the Task 02 instructions, the complete dataset is expected to
contain:

| Dataset section | PDFs | Physical pages |
|---|---:|---:|
| Class 11 | 19 | 252 |
| Class 12 | 13 | 228 |
| **Total** | **32** | **480** |

The metadata is expected to contain 480 unique Page IDs with no missing or
duplicate physical page positions. These are task-specified expected values;
record the results from your own run in your submission report.

## Notes

- The script does not download, modify, or redistribute textbook PDFs.
- Do not commit the textbook PDFs or extracted textbook content to GitHub.
- A physical page number is one-based. It is not the same as a zero-based
  Python/PyMuPDF page index.
