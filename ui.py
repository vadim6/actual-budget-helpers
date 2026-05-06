#!/usr/bin/env python3
# /// script
# requires-python = ">=3.14"
# dependencies = ["openpyxl>=3.1.5", "pdfminer-six>=20260107"]
# ///
import csv
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import openpyxl

sys.path.insert(0, str(Path(__file__).parent))
from convert_bbva_pdf_to_csv import convert as convert_bbva_pdf
from convert_bbva_to_csv import convert_bbva_to_csv
from convert_revolut_to_csv import convert_revolut_to_csv

BANKS = {
    "bbva": "BBVA Excel",
    "bbva-pdf": "BBVA PDF",
    "revolut": "Revolut",
}
BANK_KEYS = list(BANKS.keys())
BANK_LABELS = list(BANKS.values())

STATEMENTS_DIR = Path(__file__).parent / "statements"


def detect_bank(filepath: str) -> tuple[str | None, str]:
    p = Path(filepath)
    ext = p.suffix.lower()

    if ext == ".xlsx":
        try:
            wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
            if wb.active.title == "Informe BBVA":
                return "bbva", "sheet name: Informe BBVA"
        except Exception:
            pass
        return "bbva", "xlsx (assumed BBVA)"

    if ext == ".pdf":
        try:
            with open(filepath, "rb") as f:
                header = f.read(2048).decode("latin-1", errors="ignore")
            if "BBVA" in header:
                return "bbva-pdf", "PDF contains BBVA marker"
        except Exception:
            pass
        return "bbva-pdf", "pdf (assumed BBVA PDF)"

    if ext == ".csv":
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                first = f.readline().strip()
            if "Type" in first and "Started Date" in first and "Product" in first:
                return "revolut", "header matches Revolut format"
        except Exception:
            pass
        return None, "unknown CSV format"

    return None, f"unsupported extension: {ext}"


def get_date_range(filepath: str, bank_key: str | None) -> tuple[datetime | None, datetime | None]:
    dates: list[datetime] = []
    try:
        if bank_key == "bbva":
            wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
            ws = wb.active
            eff_col = None
            for row in ws.iter_rows(values_only=True):
                if eff_col is None and "Eff. Date" in row:
                    eff_col = list(row).index("Eff. Date")
                    continue
                if eff_col is not None:
                    val = row[eff_col] if len(row) > eff_col else None
                    if isinstance(val, datetime):
                        dates.append(val)
                    elif isinstance(val, str):
                        try:
                            dates.append(datetime.strptime(val, "%m/%d/%Y"))
                        except ValueError:
                            pass

        elif bank_key == "revolut":
            with open(filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    started = row.get("Started Date", "").strip()
                    if started:
                        try:
                            dates.append(datetime.strptime(started, "%Y-%m-%d %H:%M:%S"))
                        except ValueError:
                            pass
    except Exception:
        pass

    if dates:
        return min(dates), max(dates)
    return None, None


def _date_label(d: datetime) -> str:
    return f"{d.strftime('%B').lower()}_{d.day}"


def make_output_filename(bank_key: str | None, min_d: datetime | None, max_d: datetime | None) -> str:
    slug = (bank_key or "unknown").replace("-", "_")
    if min_d is None:
        now = datetime.now()
        return f"{slug}_{_date_label(now)}.csv"
    return f"{slug}_{_date_label(min_d)}_to_{_date_label(max_d)}.csv"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bank Statement Converter")
        self.resizable(False, False)

        self._file_var = tk.StringVar()
        self._bank_var = tk.StringVar()
        self._outfile_var = tk.StringVar()
        self._status_var = tk.StringVar(value="Select a file to begin.")
        self._detected_key: str | None = None

        self._build()

    def _build(self):
        p = {"padx": 10, "pady": 6}

        tk.Label(self, text="Statement file:").grid(row=0, column=0, sticky="e", **p)
        tk.Entry(self, textvariable=self._file_var, width=52).grid(row=0, column=1, **p)
        tk.Button(self, text="Browse…", command=self._browse).grid(row=0, column=2, padx=(0, 10))

        tk.Label(self, text="Bank:").grid(row=1, column=0, sticky="e", **p)
        frame = tk.Frame(self)
        frame.grid(row=1, column=1, sticky="w", **p)
        self._bank_combo = ttk.Combobox(
            frame, textvariable=self._bank_var, values=BANK_LABELS, state="readonly", width=20
        )
        self._bank_combo.pack(side="left")
        self._detect_lbl = tk.Label(frame, text="", fg="gray")
        self._detect_lbl.pack(side="left", padx=(8, 0))
        self._bank_combo.bind("<<ComboboxSelected>>", self._on_bank_change)

        tk.Label(self, text="Output file:").grid(row=2, column=0, sticky="e", **p)
        tk.Entry(self, textvariable=self._outfile_var, width=52).grid(row=2, column=1, **p)
        tk.Label(self, text="→ statements/").grid(row=2, column=2, sticky="w", padx=(0, 10))

        tk.Button(self, text="Convert", command=self._convert, width=16).grid(
            row=3, column=1, pady=(4, 8)
        )

        self._status_lbl = tk.Label(
            self, textvariable=self._status_var, wraplength=440, justify="left", fg="#333"
        )
        self._status_lbl.grid(row=4, column=0, columnspan=3, padx=10, pady=(0, 10))

    def _browse(self):
        path = filedialog.askopenfilename(
            filetypes=[("Bank statements", "*.xlsx *.pdf *.csv"), ("All files", "*.*")]
        )
        if not path:
            return
        self._file_var.set(path)
        self._auto_detect(path)

    def _auto_detect(self, path: str):
        bank_key, reason = detect_bank(path)
        self._detected_key = bank_key
        if bank_key and bank_key in BANKS:
            self._bank_var.set(BANKS[bank_key])
            self._detect_lbl.config(text=f"auto: {reason}")
        else:
            self._bank_var.set("")
            self._detect_lbl.config(text=f"unknown: {reason}")

        self._refresh_outfile(path, bank_key)

    def _on_bank_change(self, _event=None):
        path = self._file_var.get()
        if path:
            self._refresh_outfile(path, self._current_bank_key())

    def _refresh_outfile(self, path: str, bank_key: str | None):
        min_d, max_d = get_date_range(path, bank_key)
        self._outfile_var.set(make_output_filename(bank_key, min_d, max_d))

    def _current_bank_key(self) -> str | None:
        label = self._bank_var.get()
        for k, v in BANKS.items():
            if v == label:
                return k
        return None

    def _convert(self):
        filepath = self._file_var.get().strip()
        if not filepath:
            messagebox.showerror("Error", "No file selected.")
            return

        bank_key = self._current_bank_key()
        if not bank_key:
            messagebox.showerror("Error", "Select a bank type.")
            return

        outfile = self._outfile_var.get().strip()
        if not outfile:
            messagebox.showerror("Error", "Output filename is empty.")
            return

        STATEMENTS_DIR.mkdir(exist_ok=True)
        output_path = STATEMENTS_DIR / outfile

        self._status_var.set("Converting…")
        self._status_lbl.config(fg="#333")
        self.update()

        try:
            if bank_key == "bbva":
                ok = convert_bbva_to_csv(filepath, str(output_path))
            elif bank_key == "bbva-pdf":
                ok = convert_bbva_pdf(filepath, str(output_path))
            elif bank_key == "revolut":
                ok = convert_revolut_to_csv(filepath, str(output_path))
            else:
                ok = False

            if ok:
                self._status_var.set(f"Saved to: statements/{outfile}")
                self._status_lbl.config(fg="green")
            else:
                self._status_var.set("Conversion failed — check the terminal for details.")
                self._status_lbl.config(fg="red")
        except Exception as e:
            self._status_var.set(f"Error: {e}")
            self._status_lbl.config(fg="red")


if __name__ == "__main__":
    App().mainloop()
