#!/bin/bash
# Generic bank statement converter wrapper
# Converts bank exports to standardized format for Actual Budget import
# Usage: ./convert_bank_statement.sh <bank_type> <input_file> [output_file]
# Examples:
#   ./convert_bank_statement.sh bbva bbva_export.xlsx
#   ./convert_bank_statement.sh bbva-pdf bbva_statement.pdf
#   ./convert_bank_statement.sh revolut account-statement.csv revolut_clean.csv

set -e

usage() {
    echo "Bank Statement Converter for Actual Budget"
    echo ""
    echo "Usage: ./convert_bank_statement.sh <bank_type> <input_file> [output_file]"
    echo ""
    echo "Supported banks:"
    echo "  bbva      - BBVA Spain (Excel .xlsx format)"
    echo "  bbva-pdf  - BBVA Spain (PDF format)"
    echo "  revolut   - Revolut (CSV format)"
    echo ""
    echo "Examples:"
    echo "  ./convert_bank_statement.sh bbva bbva_export.xlsx"
    echo "  ./convert_bank_statement.sh bbva-pdf bbva_statement.pdf"
    echo "  ./convert_bank_statement.sh revolut account-statement.csv revolut_clean.csv"
    exit 1
}

if [ $# -lt 2 ]; then
    usage
fi

BANK_TYPE="$1"
INPUT_FILE="$2"
OUTPUT_FILE="${3:-}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

case "$BANK_TYPE" in
    bbva|bbva-pdf|revolut)
        ;;
    *)
        echo "ERROR: Unknown bank type '$BANK_TYPE'"
        echo "Supported types: bbva, bbva-pdf, revolut"
        exit 1
        ;;
esac

if [ ! -f "$INPUT_FILE" ]; then
    echo "ERROR: Input file not found: $INPUT_FILE"
    exit 1
fi

case "$BANK_TYPE" in
    bbva)
        uv run "$SCRIPT_DIR/convert_bbva_to_csv.py" "$INPUT_FILE" $OUTPUT_FILE
        ;;
    bbva-pdf)
        uv run "$SCRIPT_DIR/convert_bbva_pdf_to_csv.py" "$INPUT_FILE" $OUTPUT_FILE
        ;;
    revolut)
        uv run "$SCRIPT_DIR/convert_revolut_to_csv.py" "$INPUT_FILE" $OUTPUT_FILE
        ;;
esac
