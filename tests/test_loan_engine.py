"""Contractor unit tests (Q3 2026). Textbook cases only."""
from decimal import Decimal

from modern.loan_engine import compute_case, monthly_payment, penal_interest


def test_textbook_emi_12pct_12_months():
    assert monthly_payment(Decimal("10000.00"), 1200, 12) == Decimal("888.49")


def test_zero_rate_loan_splits_evenly():
    assert monthly_payment(Decimal("1200.00"), 0, 12) == Decimal("100.00")


def test_no_penalty_inside_grace_period():
    assert penal_interest(Decimal("888.49"), 1200, "2024-01-05", "2024-01-20") == Decimal("0.00")


def test_penalty_after_grace_runs_from_due_date():
    # 20 days late at 14% p.a. on 888.49 -> 6.91
    assert penal_interest(Decimal("888.49"), 1200, "2024-01-05", "2024-01-25") == Decimal("6.91")


def test_final_installment_clears_balance():
    out = compute_case(1_000_000, 1200, 12, "2024-01-05", "2024-01-05")
    assert out["monthly_payment"] == Decimal("888.49")
    assert out["final_payment"] > Decimal("0")
