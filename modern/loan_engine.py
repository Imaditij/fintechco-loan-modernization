"""Modern loan amortization & penal interest engine.

Ported from the legacy Java engine (legacy/) by an external contractor, Q3 2026.
Status: unit tests green. UAT reconciliation against legacy statements: FAILED (ticket LEND-2291).
"""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext

CENT = Decimal("0.01")
GRACE_DAYS = 15
PENAL_SPREAD_BPS = 200
CAP_PCT = Decimal("0.05")
MIN_CHARGE = Decimal("5.00")


def monthly_rate(annual_rate_bps: int) -> Decimal:
    """Annual rate in basis points -> monthly decimal rate."""
    return Decimal(annual_rate_bps) / Decimal(10000) / Decimal(12)


def daily_rate(annual_rate_bps: int) -> Decimal:
    """Annual rate in basis points -> daily decimal rate (360-day year)."""
    return Decimal(annual_rate_bps) / Decimal(10000) / Decimal(360)


def days_late(due_date: str, paid_date: str) -> int:
    return (dt.date.fromisoformat(paid_date) - dt.date.fromisoformat(due_date)).days


def monthly_payment(principal: Decimal, annual_rate_bps: int, tenure_months: int) -> Decimal:
    """Standard reducing-balance installment, rounded to the nearest cent."""
    r = monthly_rate(annual_rate_bps)
    if r == 0:
        return (principal / tenure_months).quantize(CENT, ROUND_HALF_UP)
    with localcontext() as ctx:
        ctx.prec = 28
        growth = (1 + r) ** tenure_months
        emi = principal * r * growth / (growth - 1)
    return emi.quantize(CENT, ROUND_HALF_UP)


def schedule(principal: Decimal, annual_rate_bps: int, tenure_months: int) -> list[dict]:
    r = monthly_rate(annual_rate_bps)
    payment = monthly_payment(principal, annual_rate_bps, tenure_months)
    rows, balance = [], principal
    for i in range(1, tenure_months + 1):
        interest = (balance * r).quantize(CENT, ROUND_HALF_EVEN)
        if i == tenure_months:  # final installment clears the balance
            principal_part, pay = balance, balance + interest
        else:
            principal_part, pay = payment - interest, payment
        balance -= principal_part
        rows.append({"number": i, "payment": pay, "interest": interest,
                     "principal": principal_part, "balance": balance})
    return rows


def penal_interest(overdue: Decimal, contract_rate_bps: int, due_date: str, paid_date: str) -> Decimal:
    """Penal interest on an overdue installment: 15-day grace, contract rate + 2% p.a., 5% cap, $5 minimum."""
    late = days_late(due_date, paid_date)
    if late <= GRACE_DAYS:
        return Decimal("0.00")
    charge = overdue * daily_rate(contract_rate_bps + PENAL_SPREAD_BPS) * late
    charge = min(charge, overdue * CAP_PCT)
    charge = max(charge, MIN_CHARGE)
    return charge.quantize(CENT, ROUND_HALF_EVEN)


def compute_case(principal_cents: int, annual_rate_bps: int, tenure_months: int,
                 due_date: str, paid_date: str) -> dict:
    """Same inputs/outputs as legacy BatchRunner, for one loan."""
    principal = Decimal(principal_cents).scaleb(-2)
    rows = schedule(principal, annual_rate_bps, tenure_months)
    return {
        "monthly_payment": rows[0]["payment"],
        "first_interest": rows[0]["interest"],
        "final_payment": rows[-1]["payment"],
        "total_interest": sum((r["interest"] for r in rows), Decimal("0.00")),
        "penal_interest": penal_interest(rows[0]["payment"], annual_rate_bps, due_date, paid_date),
    }
