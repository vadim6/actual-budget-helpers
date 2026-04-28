#!/usr/bin/env python3
"""
Convert BBVA bank export Excel file to CSV format for Actual Budget import.

The script reads the BBVA xlsx export and converts it to a clean CSV with:
- Date: Transaction date
- Payee: Merchant/recipient name
- Amount: Transaction amount
- Notes: Additional transaction details
"""

import openpyxl
import csv
import sys
from pathlib import Path
from datetime import datetime


def convert_bbva_to_csv(input_file, output_file=None):
    """
    Convert BBVA Excel export to CSV format.
    
    Args:
        input_file: Path to the input .xlsx file
        output_file: Path to the output .csv file (defaults to input_file.csv)
    
    Returns:
        bool: True if successful, False otherwise
    """
    
    try:
        # Set output file name if not provided
        if output_file is None:
            output_file = Path(input_file).stem + '.csv'
        
        print(f"Loading Excel file: {input_file}")
        
        # Load workbook
        wb = openpyxl.load_workbook(input_file)
        ws = wb.active  # Use the first/active sheet
        
        print(f"Processing sheet: {ws.title}")
        print(f"Total rows: {ws.max_row}")
        
        # Find header row (usually row 5 based on analysis)
        header_row = None
        for row_idx in range(1, min(15, ws.max_row)):
            row_data = [cell.value for cell in ws[row_idx]]
            # Look for row containing "Eff. Date" or "Date"
            if 'Eff. Date' in row_data or (row_data.count('Date') >= 1 and 'Item' in row_data):
                header_row = row_idx
                print(f"Found header row: {header_row}")
                break
        
        if header_row is None:
            print("ERROR: Could not find header row in the Excel file")
            return False
        
        # Get column indices
        headers = [cell.value for cell in ws[header_row]]
        print(f"Headers: {headers}")
        
        try:
            eff_date_col = headers.index('Eff. Date') + 1
            item_col = headers.index('Item') + 1
            transaction_col = headers.index('Transaction') + 1
            amount_col = headers.index('Amount') + 1
        except ValueError as e:
            print(f"ERROR: Could not find required column: {e}")
            return False
        
        # Read transactions
        transactions = []
        start_row = header_row + 1
        
        for row_idx in range(start_row, ws.max_row + 1):
            row = ws[row_idx]
            
            # Get values
            eff_date_val = row[eff_date_col - 1].value
            item_val = row[item_col - 1].value
            transaction_val = row[transaction_col - 1].value
            amount_val = row[amount_col - 1].value
            
            # Skip empty rows
            if eff_date_val is None or amount_val is None:
                continue
            
            # Format the transaction date (use Eff. Date)
            if isinstance(eff_date_val, datetime):
                date_str = eff_date_val.strftime('%m/%d/%Y')
            else:
                date_str = str(eff_date_val)
            
            # Use Item column as-is for Payee
            payee = str(item_val).strip() if item_val else ""
            
            # Map Transaction column to Notes
            notes = str(transaction_val).strip() if transaction_val else ""
            
            # Amount as-is
            amount_str = str(amount_val)
            
            transactions.append({
                'Date': date_str,
                'Payee': payee,
                'Amount': amount_str,
                'Notes': notes
            })
        
        print(f"Found {len(transactions)} transactions")
        
        # Write CSV file
        if transactions:
            csv_headers = ['Date', 'Payee', 'Amount', 'Notes']
            
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_headers)
                writer.writeheader()
                writer.writerows(transactions)
            
            print(f"✓ CSV file created: {output_file}")
            print(f"  Total transactions: {len(transactions)}")
            
            # Show sample
            print(f"\nFirst 3 transactions:")
            for i, t in enumerate(transactions[:3], 1):
                print(f"  {i}. {t['Date']} | {t['Payee'][:40]:40} | {t['Amount']:>10}")
            
            return True
        else:
            print("ERROR: No transactions found in the Excel file")
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 convert_bbva_to_csv.py <input_file.xlsx> [output_file.csv]")
        print("\nExample:")
        print("  python3 convert_bbva_to_csv.py bbva_example.xlsx bbva_transactions.csv")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_bbva_to_csv(input_file, output_file)
    sys.exit(0 if success else 1)
