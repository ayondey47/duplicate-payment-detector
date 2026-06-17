# Duplicate Payment Detector

[![tests](https://github.com/ayondey47/duplicate-payment-detector/actions/workflows/tests.yml/badge.svg)](https://github.com/ayondey47/duplicate-payment-detector/actions/workflows/tests.yml)

A dependency-free **accounts-payable control** that finds duplicate vendor
payments — one of the most common and recoverable sources of loss in AP. It
flags two patterns:

- **Exact duplicates** — same vendor, amount, and invoice number (the same
  invoice paid twice).
- **Near duplicates / double-pays** — same vendor and amount within a short date
  window but a *different* invoice number, the signature of an accidental double
  payment or a manipulated re-submission.

Vendor names are normalized first (case, punctuation, and legal suffixes like
`Inc`/`LLC` removed), so `ACME Corp.` and `acme corporation` group together.

## Install

Python 3.10+ standard library only.

```bash
git clone https://github.com/ayondey47/duplicate-payment-detector.git
cd duplicate-payment-detector
```

## Usage

```bash
python cli.py sample_data/payments.csv
python cli.py ap_export.csv --near-days 14
```

```
$ python cli.py sample_data/payments.csv
Found 3 suspected duplicate group(s) across 10 payments - $1,950.50 at risk:

  [EXACT duplicate] ACME Corp. $1,200.00
      row 2 (inv INV-1001, 2026-05-01), row 5 (inv inv1001, 2026-05-06)

  [Possible double-pay] Globex LLC $450.50
      row 3 (inv G-204, 2026-05-02), row 7 (inv G-209, 2026-05-05)
```

Note it does **not** flag the two Initech invoices in the sample — same vendor
and amount, but 22 days apart with distinct invoice numbers, i.e. legitimately
separate bills. Exit code is `1` when duplicates are found.

The CSV needs columns: `vendor`, `amount`, `invoice`, `date` (ISO `YYYY-MM-DD`).

## Library use

```python
from datetime import date
from duppay import Payment, find_duplicates

payments = [
    Payment("ACME Corp", 1200.00, "INV-100", date(2026, 5, 1), row=2),
    Payment("acme corporation", 1200.00, "inv100", date(2026, 5, 6), row=3),
]
for group in find_duplicates(payments, near_days=7):
    print(group.reason, group.amount, group.describe())
```

## Tests

```bash
python -m pytest
```

13 tests cover vendor normalization, exact and near detection, the date window,
the "separate invoices" non-match case, and bucket classification.

## License

MIT — see [LICENSE](LICENSE).
