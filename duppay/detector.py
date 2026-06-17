"""Duplicate-payment detection core — pure functions, no I/O.

Duplicate vendor payments are one of the most common (and recoverable) sources
of loss in accounts payable: the same invoice paid twice, or two invoices for
the same amount to the same vendor a few days apart. This module flags both:

* **Exact duplicates** — same vendor, amount, and invoice number.
* **Near duplicates** — same vendor and amount within a short date window but a
  different invoice number, the signature of an accidental double payment or a
  manipulated re-submission.

Vendor names are normalized first (case, punctuation, and legal suffixes
removed) so "ACME Corp." and "acme corporation" group together.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from itertools import combinations


_SUFFIXES = {"inc", "llc", "ltd", "co", "corp", "corporation", "company",
             "incorporated", "limited", "lp", "llp", "plc"}


def normalize_vendor(name: str) -> str:
    """Lowercase, strip punctuation, and drop legal suffixes for matching."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (name or "").lower())
    tokens = [t for t in cleaned.split() if t and t not in _SUFFIXES]
    return " ".join(tokens)


@dataclass(frozen=True)
class Payment:
    """A single vendor payment record."""

    vendor: str
    amount: float
    invoice: str
    pay_date: date
    row: int = 0   # source row, for reporting

    @property
    def norm_vendor(self) -> str:
        return normalize_vendor(self.vendor)

    @property
    def norm_invoice(self) -> str:
        return re.sub(r"[^a-z0-9]", "", self.invoice.lower())


@dataclass
class DuplicateGroup:
    """A set of payments suspected to be duplicates."""

    reason: str            # "exact" | "near"
    payments: list[Payment]

    @property
    def amount(self) -> float:
        return self.payments[0].amount

    def describe(self) -> str:
        rows = ", ".join(f"row {p.row} (inv {p.invoice}, {p.pay_date})"
                         for p in self.payments)
        tag = "EXACT duplicate" if self.reason == "exact" else "Possible double-pay"
        return (f"[{tag}] {self.payments[0].vendor} "
                f"${self.amount:,.2f}\n      {rows}")


def find_duplicates(payments, near_days: int = 7) -> list[DuplicateGroup]:
    """Find exact and near-duplicate payments.

    Payments are bucketed by (normalized vendor, amount). Each bucket of two or
    more is classified once:

    * **exact** — two payments in the bucket share the same invoice number.
    * **near**  — otherwise, two payments fall within ``near_days`` of each other
      (same vendor and amount, different invoice = a likely double payment).

    A bucket whose payments have distinct invoices spread beyond the window is
    treated as legitimately separate invoices and is not flagged.
    """
    by_vendor_amount: dict[tuple, list[Payment]] = {}
    for p in payments:
        by_vendor_amount.setdefault((p.norm_vendor, round(p.amount, 2)), []).append(p)

    groups: list[DuplicateGroup] = []
    for members in by_vendor_amount.values():
        if len(members) < 2:
            continue
        members = sorted(members, key=lambda p: p.row)

        invoices = [p.norm_invoice for p in members]
        has_exact = len(set(invoices)) < len(invoices)
        within_window = any(
            abs((a.pay_date - b.pay_date).days) <= near_days
            for a, b in combinations(members, 2)
        )

        if has_exact:
            groups.append(DuplicateGroup("exact", members))
        elif within_window:
            groups.append(DuplicateGroup("near", members))

    groups.sort(key=lambda g: (g.reason != "exact", -g.amount))
    return groups
