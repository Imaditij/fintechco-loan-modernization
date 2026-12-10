"""Release gate owned by QA / Model Risk: the modern engine must match the legacy engine."""
from parity.run_parity import run


def test_modern_engine_matches_legacy_to_the_cent():
    summary = run(n=3000, seed=7, verbose=False)
    assert summary["status"] != "MISSING", "modern/loan_engine.py with compute_case() does not exist yet"
    assert summary["mismatches"] == 0, (
        f"{summary['mismatched_cases']} of {summary['cases']} cases differ from legacy: {summary['by_field']}. "
        "Run `python3 -m parity.run_parity` and open out/parity_report.html for examples.")
