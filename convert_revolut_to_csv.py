#!/usr/bin/env python3
"""
Convert Revolut bank export CSV file to standardized format for Actual Budget import.

The script reads the Revolut CSV export and converts it to a clean CSV with:
- Date: Transaction started date
- Payee: Description/merchant name
- Amount: Transaction amount
- Notes: Transaction type
"""

import csv
import sys
from pathlib import Path
from datetime import datetime


def convert_revolut_to_csv(input_file, output_file=None):
    """
    Convert Revolut CSV export to standardized format.
    
    Args:
        input_file: Path to the input .csv file
        output_file: Path to the output .csv file (defaults to input_file_clean.csv)
    
    Returns:
        bool: True if successful, False otherwise
    """
    
    try:
        # Set output file name if not provided
        if output_file is None:
            output_file = Path(input_file).stem + '_clean.csv'
        
        print(f"Loading CSV file: {input_file}")
        
        # Read input CSV
        transactions = []
        
        with open(input_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            if not reader.fieldnames:
                print("ERROR: Could not read CSV headers")
                return False
            
            print(f"Headers: {reader.fieldnames}")
            
            # Validate required columns
            required_cols = {'Type', 'Started Date', 'Description', 'Amount'}
            if not required_cols.issubset(set(reader.fieldnames)):
                print(f"ERROR: Missing required columns. Need: {required_cols}")
                print(f"Found: {set(reader.fieldnames)}")
                return False
            
            # Process each row
            for row_num, row in enumerate(reader, start=2):
                # Get values
                transaction_type = row.get('Type', '').strip()
                started_date = row.get('Started Date', '').strip()
                description = row.get('Description', '').strip()
                amount = row.get('Amount', '').strip()
                
                # Skip rows with missing critical data
                if not started_date or not amount or not description:
                    print(f"Skipping row {row_num}: missing critical data")
                    continue
                
                # Parse and format date
                try:
                    # Started Date format: "2026-01-31 08:37:43"
                    date_obj = datetime.strptime(started_date, '%Y-%m-%d %H:%M:%S')
                    date_str = date_obj.strftime('%m/%d/%Y')
                except ValueError:
                    print(f"Warning row {row_num}: Could not parse date '{started_date}'")
                    date_str = started_date
                
                # Prepare clean data
                transactions.append({
                    'Date': date_str,
                    'Payee': description,
                    'Amount': amount,
                    'Notes': transaction_type
                })
        
        print(f"Found {len(transactions)} transactions")
        
        # Write output CSV
        if transactions:
            csv_headers = ['Date', 'Payee', 'Amount', 'Notes']
            
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_headers)
                writer.writeheader()
                writer.writerows(transactions)
            
            print(f"✓ CSV file created: {output_file}")
            print(f"  Total transactions: {len(transactions)}")
            
            # Show sample
            print(f"\nFirst 5 transactions:")
            for i, t in enumerate(transactions[:5], 1):
                payee_display = (t['Payee'][:45] + '...') if len(t['Payee']) > 45 else t['Payee']
                print(f"  {i}. {t['Date']} | {payee_display:48} | {t['Amount']:>10} | {t['Notes']}")
            
            return True
        else:
            print("ERROR: No transactions found in the CSV file")
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 convert_revolut_to_csv.py <input_file.csv> [output_file.csv]")
        print("\nExample:")
        print("  python3 convert_revolut_to_csv.py account-statement.csv revolut_transactions.csv")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = convert_revolut_to_csv(input_file, output_file)
    sys.exit(0 if success else 1)
