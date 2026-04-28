#!/usr/bin/env python3
"""
Convert BBVA monthly PDF statement to CSV for Actual Budget import.

Columns in output: Date, Payee, Amount, Notes
"""

import csv
import re
import sys
import io
import logging
from pathlib import Path

logging.getLogger('pdfminer').setLevel(logging.ERROR)

from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextLine, LTTextBox


# X-coordinate thresholds (in PDF points, consistent across BBVA statements)
DATE_X_MAX = 10       # transaction header lines start here
SUBLINE_X_MAX = 100   # merchant/description sub-lines
AMOUNT_X_MIN = 390
AMOUNT_X_MAX = 465
BALANCE_X_MIN = 510

DATE_PATTERN = re.compile(r'^(\d{2}/\d{2}) (\d{2}/\d{2}) (.+)$')
CARD_PREFIX = re.compile(r'^\d{16}\s+')
MANDATE_PREFIX = re.compile(r'^N\s+\d{10,}\s+(?:PRI |ESO |)?')


def unwrap_mime(path: str) -> bytes:
    """Strip MIME envelope if present, return raw PDF bytes."""
    data = open(path, 'rb').read()
    start = data.find(b'%PDF-')
    if start == 0:
        return data
    if start > 0:
        end = data.rfind(b'%%EOF')
        return data[start: end + 5] if end > start else data[start:]
    raise ValueError(f"No PDF content found in {path}")


def extract_year(path_bytes: bytes) -> str:
    """Extract statement year from 'Fecha de emisión: DD/MM/YYYY' line."""
    from pdfminer.high_level import extract_text
    text = extract_text(io.BytesIO(path_bytes))
    m = re.search(r'Fecha de emisi[oó]n:\s*\d{2}/\d{2}/(\d{4})', text)
    if m:
        return m.group(1)
    m = re.search(r'EXTRACTO DE \w+ (\d{4})', text)
    if m:
        return m.group(1)
    raise ValueError("Could not determine statement year from PDF")


def parse_amount(text: str) -> str:
    """Convert Spanish decimal format '-1.234,56' → '-1234.56'."""
    return text.replace('.', '').replace(',', '.')


def clean_payee(subline: str) -> str:
    """Strip card number or mandate code prefix from sub-line."""
    s = CARD_PREFIX.sub('', subline)
    s = MANDATE_PREFIX.sub('', s)
    return s.strip()


def get_page_elements(page):
    """Return sorted (y, x, text) list for a single PDF page."""
    elements = []
    for el in page:
        if isinstance(el, LTTextBox):
            for line in el:
                if isinstance(line, LTTextLine):
                    text = line.get_text().strip()
                    if text:
                        elements.append((round(line.y0, 1), round(line.x0, 1), text))
    return sorted(elements, key=lambda e: -e[0])


def parse_transactions(pdf_bytes: bytes, year: str):
    transactions = []
    for page in extract_pages(io.BytesIO(pdf_bytes)):
        transactions.extend(_parse_page(page, year))
    return transactions


def _parse_page(page, year: str):
    elements = get_page_elements(page)

    # Group elements sharing the same y (within 1.5 pt tolerance) into rows
    rows = []
    for y, x, text in elements:
        if rows and abs(y - rows[-1][0]) <= 1.5:
            rows[-1][1].append((x, text))
        else:
            rows.append((y, [(x, text)]))

    transactions = []
    i = 0
    while i < len(rows):
        y, items = rows[i]
        items_sorted = sorted(items, key=lambda t: t[0])

        # Find the main concept element (leftmost, x < DATE_X_MAX)
        header_items = [(x, t) for x, t in items_sorted if x <= DATE_X_MAX]
        if not header_items:
            i += 1
            continue

        _, header_text = header_items[0]
        m = DATE_PATTERN.match(header_text)
        if not m:
            i += 1
            continue

        oper_date, _valor_date, concept = m.group(1), m.group(2), m.group(3).strip()

        # Amount is on the same row
        amount_items = [(x, t) for x, t in items_sorted if AMOUNT_X_MIN <= x <= AMOUNT_X_MAX]
        if not amount_items:
            i += 1
            continue
        raw_amount = amount_items[0][1]

        # Sub-line: next row, elements at x <= SUBLINE_X_MAX (collect all, sort by x)
        subline = ''
        if i + 1 < len(rows):
            next_y, next_items = rows[i + 1]
            next_subline_items = [(x, t) for x, t in next_items if x <= SUBLINE_X_MAX]
            # If next row has a date pattern it's a new transaction, not a sub-line
            next_header = [t for x, t in next_items if x <= DATE_X_MAX]
            if next_subline_items and not (next_header and DATE_PATTERN.match(next_header[0])):
                subline = ' '.join(t for _, t in sorted(next_subline_items))
                # Also grab any fragments from that row at intermediate x (city, country)
                extra = [(x, t) for x, t in next_items if SUBLINE_X_MAX < x < AMOUNT_X_MIN]
                if extra:
                    subline += ' ' + ' '.join(t for _, t in sorted(extra))
                i += 1  # consume sub-line row

        payee = clean_payee(subline) if subline else concept
        dd, mm = oper_date.split('/')
        date_str = f'{mm}/{dd}/{year}'
        amount_str = parse_amount(raw_amount)

        transactions.append({
            'Date': date_str,
            'Payee': payee,
            'Amount': amount_str,
            'Notes': concept,
        })
        i += 1

    return transactions



def convert(input_file: str, output_file: str | None = None) -> bool:
    if output_file is None:
        output_file = Path(input_file).stem + '.csv'

    print(f"Reading: {input_file}")
    try:
        pdf_bytes = unwrap_mime(input_file)
    except ValueError as e:
        print(f"ERROR: {e}")
        return False

    try:
        year = extract_year(pdf_bytes)
        print(f"Statement year: {year}")
    except ValueError as e:
        print(f"ERROR: {e}")
        return False

    transactions = parse_transactions(pdf_bytes, year)
    print(f"Found {len(transactions)} transactions")

    if not transactions:
        print("ERROR: No transactions found")
        return False

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Date', 'Payee', 'Amount', 'Notes'])
        writer.writeheader()
        writer.writerows(transactions)

    print(f"✓ CSV written: {output_file}")
    print("\nFirst 5 transactions:")
    for t in transactions[:5]:
        print(f"  {t['Date']} | {t['Payee'][:45]:45} | {t['Amount']:>10} | {t['Notes'][:30]}")

    return True


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 convert_bbva_pdf_to_csv.py <input.pdf> [output.csv]")
        sys.exit(1)

    ok = convert(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    sys.exit(0 if ok else 1)
