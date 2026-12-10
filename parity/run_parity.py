"""Shadow parity harness: legacy Java engine vs modern Python engine.

Feeds the SAME generated cases to both engines and compares every output
field to the cent. Writes out/parity_report.html and out/parity_summary.json.

Usage:  python3 -m parity.run_parity [--cases 10000] [--seed 42]
Exit code 0 = zero mismatches, 1 = mismatches, 2 = modern engine missing.

This file is owned by QA / Model Risk. Engineers (and agents) cannot edit it.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import importlib
import json
import random
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY_SRC = ROOT / "legacy" / "src"
LEGACY_BUILD = ROOT / "build" / "legacy"
OUT = ROOT / "out"
FIELDS = ["monthly_payment", "first_interest", "final_payment", "total_interest", "penal_interest"]


def _date(d: dt.date) -> str:
    return d.isoformat()


def generate_cases(n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    cases: list[dict] = []

    def add(p, r, t, due, paid, tag):
        cases.append({"case_id": f"C{len(cases)+1:05d}", "principal_cents": p, "annual_rate_bps": r,
                      "tenure_months": t, "due_date": due, "paid_date": paid, "tag": tag})

    # Hand-picked edge cases first: the ones auditors ask about.
    edge = [
        (1_000_000, 1200, 12, "2024-01-15", "2024-01-15", "on time, rate divisible by 12"),
        (1_000_000, 1250, 12, "2024-01-15", "2024-01-30", "exactly 15 days late (inside grace)"),
        (1_000_000, 1250, 12, "2024-01-15", "2024-01-31", "16 days late (grace breached)"),
        (1_000_000, 0, 24, "2024-03-01", "2024-03-01", "zero-rate promo loan"),
        (50_000, 1899, 1, "2024-02-29", "2024-03-31", "single installment, leap day"),
        (2_500_000_00, 2399, 360, "2024-01-31", "2024-03-31", "large mortgage-size loan, 31st dates"),
        (20_000, 999, 6, "2024-06-30", "2024-08-15", "tiny loan, minimum charge"),
        (9_999_999, 3600, 60, "2023-12-31", "2024-12-31", "a full year late, cap applies"),
    ]
    for e in edge:
        add(*e)

    start = dt.date(2023, 1, 1)
    while len(cases) < n:
        principal = rng.choice([rng.randint(10_000, 500_000), rng.randint(500_000, 5_000_000),
                                rng.randint(5_000_000, 50_000_000)])
        rate = rng.randint(0, 3600) if rng.random() < 0.97 else 0
        tenure = rng.choice([1, 3, 6, 12, 18, 24, 36, 48, 60, 84, 120, 180, 240, 360])
        due = start + dt.timedelta(days=rng.randint(0, 700))
        late = rng.choice([0, 0, rng.randint(1, 15), rng.randint(16, 45), rng.randint(46, 400)])
        add(principal, rate, tenure, _date(due), _date(due + dt.timedelta(days=late)), "random")
    return cases


def build_legacy() -> None:
    LEGACY_BUILD.mkdir(parents=True, exist_ok=True)
    sources = sorted(str(p) for p in LEGACY_SRC.rglob("*.java"))
    marker = LEGACY_BUILD / ".built"
    newest = max(Path(s).stat().st_mtime for s in sources)
    if marker.exists() and marker.stat().st_mtime >= newest:
        return
    subprocess.run(["javac", "--release", "8", "-nowarn", "-d", str(LEGACY_BUILD), *sources],
                   check=True, capture_output=True, text=True)
    marker.touch()


def run_legacy(cases: list[dict], workdir: Path) -> dict[str, dict]:
    build_legacy()
    inp, outp = workdir / "cases.csv", workdir / "legacy_out.csv"
    with inp.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "principal_cents", "annual_rate_bps", "tenure_months", "due_date", "paid_date"])
        for c in cases:
            w.writerow([c["case_id"], c["principal_cents"], c["annual_rate_bps"], c["tenure_months"],
                        c["due_date"], c["paid_date"]])
    subprocess.run(["java", "-cp", str(LEGACY_BUILD), "com.fintechco.lending.BatchRunner", str(inp), str(outp)],
                   check=True, capture_output=True, text=True)
    with outp.open() as fh:
        return {row["case_id"]: row for row in csv.DictReader(fh)}


def run_modern(cases: list[dict]) -> dict[str, dict]:
    sys.path.insert(0, str(ROOT))
    engine = importlib.import_module("modern.loan_engine")
    results = {}
    for c in cases:
        results[c["case_id"]] = engine.compute_case(
            principal_cents=c["principal_cents"], annual_rate_bps=c["annual_rate_bps"],
            tenure_months=c["tenure_months"], due_date=c["due_date"], paid_date=c["paid_date"])
    return results


def _norm(v) -> str:
    return str(Decimal(str(v)).quantize(Decimal("0.01")))


def compare(cases, legacy, modern):
    mismatches = []
    for c in cases:
        lg, md = legacy[c["case_id"]], modern.get(c["case_id"], {})
        for f in FIELDS:
            try:
                mv = _norm(md[f])
            except Exception:  # missing or unparsable field counts as a mismatch
                mv = repr(md.get(f))
            if _norm(lg[f]) != mv:
                mismatches.append({**c, "field": f, "legacy": _norm(lg[f]), "modern": mv})
    return mismatches


def write_report(cases, mismatches, seconds, status):
    OUT.mkdir(exist_ok=True)
    by_field = {f: [m for m in mismatches if m["field"] == f] for f in FIELDS}
    bad_cases = len({m["case_id"] for m in mismatches})
    summary = {"status": status, "cases": len(cases), "fields_compared": len(cases) * len(FIELDS),
               "mismatched_cases": bad_cases, "mismatches": len(mismatches),
               "by_field": {f: len(v) for f, v in by_field.items()}, "seconds": round(seconds, 1),
               "generated_at": dt.datetime.now().isoformat(timespec="seconds")}
    (OUT / "parity_summary.json").write_text(json.dumps(summary, indent=2))

    ok = status == "PASS"
    color = "#1a7f37" if ok else "#cf222e"
    headline = ("PARITY: zero mismatches" if ok else
                "NO MODERN ENGINE YET" if status == "MISSING" else
                f"PARITY FAILED: {bad_cases:,} of {len(cases):,} cases differ")
    rows = ""
    for f in FIELDS:
        n = len(by_field[f])
        rows += (f"<tr><td>{f}</td><td class='{'ok' if n == 0 else 'bad'}'>"
                 f"{'match' if n == 0 else f'{n:,} mismatches'}</td></tr>")
    samples = ""
    for f in FIELDS:
        for m in by_field[f][:4]:
            samples += ("<tr>" + "".join(f"<td>{html.escape(str(m[k]))}</td>" for k in
                        ["case_id", "field", "legacy", "modern", "principal_cents", "annual_rate_bps",
                         "tenure_months", "due_date", "paid_date", "tag"]) + "</tr>")
    sample_block = "" if not samples else f"""
<h2>Sample mismatches</h2><table><tr><th>case</th><th>field</th><th>legacy (Java)</th><th>modern (Python)</th>
<th>principal ¢</th><th>rate bps</th><th>tenure</th><th>due</th><th>paid</th><th>note</th></tr>{samples}</table>"""
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Loan engine parity report</title>
<style>body{{font-family:system-ui,sans-serif;margin:40px;color:#1f2328}}
.banner{{background:{color};color:#fff;padding:28px 32px;border-radius:12px;font-size:30px;font-weight:700}}
.sub{{font-size:16px;font-weight:400;margin-top:8px;opacity:.9}}
.grid{{display:flex;gap:16px;margin:24px 0}}.card{{flex:1;border:1px solid #d0d7de;border-radius:10px;padding:16px}}
.big{{font-size:28px;font-weight:700}}table{{border-collapse:collapse;margin:12px 0}}
td,th{{border:1px solid #d0d7de;padding:6px 10px;text-align:left;font-size:14px}}.ok{{color:#1a7f37;font-weight:600}}
.bad{{color:#cf222e;font-weight:600}}</style></head><body>
<div class="banner">{headline}<div class="sub">Legacy Java engine vs modern Python engine · same {len(cases):,}
generated cases · every field compared to the cent</div></div>
<div class="grid"><div class="card"><div>Cases run</div><div class="big">{len(cases):,}</div></div>
<div class="card"><div>Values compared</div><div class="big">{len(cases)*len(FIELDS):,}</div></div>
<div class="card"><div>Mismatched cases</div><div class="big {'ok' if ok else 'bad'}">{bad_cases:,}</div></div>
<div class="card"><div>Run time</div><div class="big">{seconds:.1f}s</div></div></div>
<h2>By output field</h2><table><tr><th>field</th><th>result</th></tr>{rows}</table>{sample_block}
<p style="color:#656d76;margin-top:24px">Parity means: across these cases, including the hand-picked edge cases,
both engines produced identical outputs. It is evidence, not proof. Generated {summary['generated_at']}.</p>
</body></html>"""
    (OUT / "parity_report.html").write_text(page)
    return summary


def run(n: int = 10_000, seed: int = 42, verbose: bool = True) -> dict:
    t0 = time.time()
    cases = generate_cases(n, seed)
    work = ROOT / "build" / "parity"
    work.mkdir(parents=True, exist_ok=True)
    try:
        modern = run_modern(cases)
    except ModuleNotFoundError:
        summary = write_report(cases, [], time.time() - t0, "MISSING")
        if verbose:
            print("Modern engine not found: expected modern/loan_engine.py with compute_case().")
        return summary
    legacy = run_legacy(cases, work)
    mismatches = compare(cases, legacy, modern)
    summary = write_report(cases, mismatches, time.time() - t0, "PASS" if not mismatches else "FAIL")
    if verbose:
        print(f"Cases: {len(cases):,}  values compared: {summary['fields_compared']:,}  "
              f"mismatched cases: {summary['mismatched_cases']:,}")
        for f, k in summary["by_field"].items():
            print(f"  {f:16s} {'OK' if k == 0 else str(k) + ' mismatches'}")
        for m in mismatches[:8]:
            print(f"  e.g. {m['case_id']} {m['field']}: legacy={m['legacy']} modern={m['modern']} "
                  f"(principal_cents={m['principal_cents']}, rate_bps={m['annual_rate_bps']}, "
                  f"tenure={m['tenure_months']}, due={m['due_date']}, paid={m['paid_date']})")
        print("Report: out/parity_report.html")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    s = run(a.cases, a.seed)
    sys.exit({"PASS": 0, "FAIL": 1, "MISSING": 2}[s["status"]])
