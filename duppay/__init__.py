"""Detect duplicate and double-paid vendor invoices (accounts-payable control)."""

from .detector import (
    normalize_vendor,
    find_duplicates,
    Payment,
    DuplicateGroup,
)

__all__ = [
    "normalize_vendor",
    "find_duplicates",
    "Payment",
    "DuplicateGroup",
]
__version__ = "1.0.0"
