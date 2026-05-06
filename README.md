# actual-budget-helpers

Converts bank statement exports to CSV for importing into [Actual Budget](https://actualbudget.org).

Supports BBVA (Excel and PDF) and Revolut. Comes with a CLI wrapper and a simple GUI.

## Supported banks

| Bank type | Input format | How to get the file |
|-----------|-------------|---------------------|
| `bbva` | `.xlsx` | BBVA online banking → export to Excel |
| `bbva-pdf` | `.pdf` | BBVA monthly statement (MIME-wrapped PDF accepted) |
| `revolut` | `.csv` | Revolut app → Statements → CSV |

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/your-username/actual-budget-helpers
cd actual-budget-helpers
```

No explicit install step needed — `uv` resolves dependencies on first run.

## Usage

### GUI

```bash
uv run ui.py
```

Pick a file, confirm the bank type (auto-detected), and click **Convert**. Output lands in `statements/`.

### CLI

```bash
./convert_bank_statement.sh <bank_type> <input_file> [output_file]
```

Examples:

```bash
./convert_bank_statement.sh bbva bbva_export.xlsx
./convert_bank_statement.sh bbva-pdf bbva_statement.pdf
./convert_bank_statement.sh revolut account-statement.csv revolut_clean.csv
```

If `output_file` is omitted, a name is generated automatically.

## Output format

All converters produce the same CSV columns:

| Column | Format | Example |
|--------|--------|---------|
| `Date` | MM/DD/YYYY | `04/15/2025` |
| `Payee` | string | `Mercadona` |
| `Amount` | decimal | `-42.50` |
| `Notes` | string | `Compra` |

This matches the Actual Budget import format. In Actual, go to **Account → Import → CSV** and map the columns.

## Dependencies

- [`openpyxl`](https://openpyxl.readthedocs.io/) — BBVA Excel parsing
- [`pdfminer.six`](https://pdfminersix.readthedocs.io/) — BBVA PDF parsing (coordinate-based layout analysis)
