"""Command-line interface for the duplicate-payment detector.

Reads a payments CSV with columns: vendor, amount, invoice, date (ISO).

Usage:
    python cli.py sample_data/payments.csv
    python cli.py ap.csv --near-days 14
"""

from __future__ import annotations

import argparse
import csv
from datetime import date

from duppay import Payment, find_duplicates


def _load(path: str) -> list[Payment]:
    payments: list[Payment] = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        required = {"vendor", "amount", "invoice", "date"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"CSV missing columns: {', '.join(sorted(missing))}")
        for i, r in enumerate(reader, start=2):  # row 1 is the header
            payments.append(Payment(
                vendor=r["vendor"],
                amount=float(str(r["amount"]).replace(",", "").replace("$", "")),
                invoice=r["invoice"],
                pay_date=date.fromisoformat(r["date"].strip()),
                row=i,
            ))
    return payments


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Detect duplicate and double-paid vendor invoices."
    )
    parser.add_argument("csv_path", help="Payments CSV (vendor, amount, invoice, date)")
    parser.add_argument("--near-days", type=int, default=7,
                        help="Date window for same-vendor/amount double-pays (default 7)")
    args = parser.parse_args(argv)

    try:
        payments = _load(args.csv_path)
    except FileNotFoundError:
        print(f"File not found: {args.csv_path}")
        return 2

    groups = find_duplicates(payments, near_days=args.near_days)
    if not groups:
        print(f"No duplicate payments found across {len(payments)} records.")
        return 0

    exposure = sum(g.amount for g in groups)
    print(f"Found {len(groups)} suspected duplicate group(s) "
          f"across {len(payments)} payments - ${exposure:,.2f} at risk:\n")
    for g in groups:
        print("  " + g.describe())
        print()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
