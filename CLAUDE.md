# actual-budget-helpers

Converts bank statement exports to CSV for [Actual Budget](https://actualbudget.org) import.

## Setup

Uses `uv`. Dependencies (`openpyxl`, `pdfminer.six`) are declared in `pyproject.toml`.

## Usage

```bash
./convert_bank_statement.sh <bank_type> <input_file> [output_file]
```

| Bank type | Input format | Source |
|-----------|-------------|--------|
| `bbva` | `.xlsx` Excel export | BBVA online banking |
| `bbva-pdf` | `.pdf` monthly statement | BBVA (MIME-wrapped PDF accepted) |
| `revolut` | `.csv` export | Revolut app |

## Output format

All converters produce the same CSV: `Date` (MM/DD/YYYY), `Payee`, `Amount`, `Notes`.

## Scripts

- `convert_bank_statement.sh` — wrapper, dispatches to the right converter via `uv run`
- `convert_bbva_to_csv.py` — parses BBVA Excel export
- `convert_bbva_pdf_to_csv.py` — parses BBVA PDF using coordinate-based layout analysis (pdfminer)
- `convert_revolut_to_csv.py` — parses Revolut CSV
