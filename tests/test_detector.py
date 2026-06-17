"""Tests for the duplicate-payment detector."""

from datetime import date

import pytest

from duppay import Payment, find_duplicates, normalize_vendor


def _p(vendor, amount, invoice, day, row):
    return Payment(vendor, amount, invoice, date(2026, 5, day), row)


@pytest.mark.parametrize(
    "raw,normalized",
    [
        ("ACME Corp.", "acme"),
        ("acme corporation", "acme"),
        ("Globex, Inc.", "globex"),
        ("Initech LLC", "initech"),
    ],
)
def test_normalize_vendor(raw, normalized):
    assert normalize_vendor(raw) == normalized


def test_exact_duplicate_detected():
    payments = [
        _p("ACME Corp", 1200.00, "INV-100", 1, 2),
        _p("acme corporation", 1200.00, "inv100", 5, 3),  # same after normalization
    ]
    groups = find_duplicates(payments)
    assert len(groups) == 1
    assert groups[0].reason == "exact"


def test_near_duplicate_detected():
    payments = [
        _p("Globex", 500.00, "A-1", 1, 2),
        _p("Globex", 500.00, "A-2", 4, 3),   # different invoice, 3 days apart
    ]
    groups = find_duplicates(payments, near_days=7)
    assert len(groups) == 1
    assert groups[0].reason == "near"


def test_near_duplicate_outside_window_not_flagged():
    payments = [
        _p("Globex", 500.00, "A-1", 1, 2),
        _p("Globex", 500.00, "A-2", 20, 3),  # 19 days apart
    ]
    assert find_duplicates(payments, near_days=7) == []


def test_different_amounts_not_flagged():
    payments = [
        _p("ACME", 100.00, "1", 1, 2),
        _p("ACME", 200.00, "2", 2, 3),
    ]
    assert find_duplicates(payments) == []


def test_different_vendors_not_flagged():
    payments = [
        _p("ACME", 100.00, "1", 1, 2),
        _p("Globex", 100.00, "1", 1, 3),
    ]
    assert find_duplicates(payments) == []


def test_bucket_with_exact_classified_once_as_exact():
    # Three same-vendor/amount payments (two share an invoice) form one bucket,
    # classified once as "exact" and containing all three records.
    payments = [
        _p("ACME", 300.00, "INV9", 1, 2),
        _p("ACME", 300.00, "INV9", 1, 3),       # exact dup of row 2
        _p("ACME", 300.00, "INV-OTHER", 2, 4),  # same bucket, different invoice
    ]
    groups = find_duplicates(payments)
    assert len(groups) == 1
    assert groups[0].reason == "exact"
    assert len(groups[0].payments) == 3


def test_exposure_and_sorting():
    payments = [
        _p("Big", 9000.00, "B1", 1, 2),
        _p("Big", 9000.00, "B1", 1, 3),    # exact, large
        _p("Small", 50.00, "S1", 1, 4),
        _p("Small", 50.00, "S2", 2, 5),    # near, small
    ]
    groups = find_duplicates(payments)
    # Exact first, then by descending amount.
    assert groups[0].reason == "exact"
    assert groups[0].amount == 9000.00


def test_describe_renders():
    payments = [
        _p("ACME", 1200.00, "INV-100", 1, 2),
        _p("ACME", 1200.00, "INV-100", 5, 3),
    ]
    text = find_duplicates(payments)[0].describe()
    assert "ACME" in text
    assert "1,200.00" in text


def test_no_duplicates_returns_empty():
    payments = [
        _p("A", 1, "1", 1, 2),
        _p("B", 2, "2", 2, 3),
        _p("C", 3, "3", 3, 4),
    ]
    assert find_duplicates(payments) == []
