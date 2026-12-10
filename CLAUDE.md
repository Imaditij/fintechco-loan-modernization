# FinTechCo · Loan Engine Modernization

## Context
- `legacy/` is the Java loan amortization & penal interest engine from the traditional banking division
  (2009–2013, no tests, little documentation). It produces the numbers on customer statements today.
- `modern/loan_engine.py` is a Python port by an external contractor. Its unit tests pass, but UAT
  reconciliation against legacy statements failed (see `docs/LEND-2291.md`).
- `parity/` is the shadow-test harness owned by QA / Model Risk. It runs the same generated cases
  through both engines and compares every output field to the cent.

## The goal
The modern engine must reproduce the legacy engine's outputs exactly, case for case.
Legacy behaviour is the specification, even where it looks wrong. If you believe legacy behaviour is a
bug, do NOT "fix" it in the port: keep parity and record it in `docs/DECISIONS.md` for a human to decide.

## How to check your work
- `python3 -m parity.run_parity` (10,000 cases) prints mismatches and writes `out/parity_report.html`.
- `python3 -m pytest -q` runs unit tests plus the parity gate.

## Rules
- Never edit anything under `legacy/`, `parity/`, `tests/test_parity.py` or `.github/`. (IT policy enforces this.)
- Money is `decimal.Decimal`, never float.
- Keep `compute_case()`'s signature and output keys unchanged; the harness depends on them.
- Work on a feature branch (`fix/...` or `feat/...`), never on `main`. Small commits, conventional messages.
- Run `python3 -m pytest -q` before every commit (a company-wide hook enforces this).
- Never read, print or commit secrets.
