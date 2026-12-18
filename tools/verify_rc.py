#!/usr/bin/env python3
"""Unified deterministic verification and graded Diagnosis CLI (QUA.3, QUA.5, QUA.8, QUA.9, GLO.41-GLO.43, SLP.30).

Usage:
    python3 tools/verify_rc.py [--fast | --full] [--double-pass] [--with-tests] [--json] [--root PATH]
    python3 tools/verify_rc.py --print-hashes [--root PATH]
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import logic_verifier  # noqa: E402
import measure  # noqa: E402

DECLARATIVE_KINDS = ("definition", "rule", "claim")
LOGIC_ONLY_DETAILS = {
    "malformed formalisation",
    "missing or stale formalisation",
    "minimal unsatisfiable subset",
    "missing formalisation",
}
ELAPSED_RE = re.compile(r"\bin \d+\.\d+s\b")


def compute_source_hashes(glossary_path: Path, doc_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """Parse glossary and draft and compute SLP.11 16-char SHA-256 hashes for declarative elements."""
    els = [e for p in (glossary_path, doc_path) for e in measure.parse(p, [])]
    defs: Dict[str, str] = {}
    owners: Dict[str, set] = {}
    for e in els:
        if e["kind"] == "definition" and "defines" in e["meta"]:
            term = e["meta"]["defines"]
            defs.setdefault(term, e["text"])
            for variant in e["meta"].get("variants", "").split(","):
                v = variant.strip().lower()
                if v:
                    owners.setdefault(v, set()).add(term)
    term_of = {v: sorted(ts)[0] for v, ts in owners.items()}
    hashes: Dict[str, str] = {}
    for e in els:
        if e["kind"] in DECLARATIVE_KINDS:
            uses = {
                term_of[u.strip().lower()]
                for u in measure.MARK.findall(e["text"])
                if u.strip().lower() in term_of
            }
            payload = {
                "id": e["id"],
                "kind": e["kind"],
                "text": e["text"],
                "defs": {t: defs[t] for t in sorted(uses) if t in defs},
            }
            digest = hashlib.sha256(
                json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
            ).hexdigest()[:16]
            hashes[e["id"]] = digest
    return els, hashes


def check_formal_fast(
    els: List[Dict[str, Any]],
    hashes: Dict[str, str],
    formal_path: Path,
) -> Tuple[List[Dict[str, Any]], bool]:
    """Validate formalization JSON syntax, ALC axiom shapes, and SLP.11 source_hash freshness."""
    violations: List[Dict[str, Any]] = []
    if not formal_path.is_file():
        violations.append({"figure": "form", "elements": ["formalization.json"], "detail": "missing formalisation"})
        return violations, False
    try:
        formal = json.loads(formal_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        violations.append({"figure": "form", "elements": ["formalization.json"], "detail": "malformed formalisation"})
        return violations, False

    ok_f = isinstance(formal, dict) and isinstance(formal.get("elements"), dict)
    fels = formal["elements"] if ok_f else {}
    if not ok_f or formal.get("logic") not in (None, "ALC"):
        violations.append({"figure": "form", "elements": ["formal.json"], "detail": "malformed formalisation"})

    bad = set()
    for eid, entry in sorted(fels.items()):
        if not isinstance(entry, dict) or (
            "axioms" in entry
            and (not isinstance(entry["axioms"], list) or any(not logic_verifier.ok_ax(a) for a in entry["axioms"]))
        ):
            bad.add(eid)
            violations.append({"figure": "form", "elements": [eid], "detail": "malformed formalisation"})

    for e in els:
        if e["kind"] in DECLARATIVE_KINDS:
            eid = e["id"]
            entry = fels.get(eid)
            axs = entry.get("axioms") if isinstance(entry, dict) else None
            if (
                eid not in fels
                or (isinstance(entry, dict) and entry.get("source_hash") != hashes[eid])
                or (eid not in bad and not axs)
            ):
                violations.append(
                    {"figure": "completeness", "elements": [eid], "detail": "missing or stale formalisation"}
                )

    return violations, len(violations) == 0


def run_tests_once(root: Path) -> Tuple[str, str]:
    """Run python3 -m unittest discover -s tests in root; return (status, normalized_signature)."""
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return "fail", "missing_tests_dir"
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=str(root),
        capture_output=True,
        text=True,
    )
    status = "pass" if proc.returncode == 0 else "fail"
    norm_err = ELAPSED_RE.sub("in <TIME>", proc.stderr.strip())
    norm_out = ELAPSED_RE.sub("in <TIME>", proc.stdout.strip())
    sig = json.dumps({"rc": proc.returncode, "out": norm_out, "err": norm_err}, sort_keys=True)
    return status, sig


def _classify_severity(violations: List[Dict[str, Any]], slop: int, repeatable: Optional[bool], tests_status: str) -> str:
    has_mus = any(v["figure"] == "fit" and v["detail"] == "minimal unsatisfiable subset" for v in violations)
    if has_mus or (repeatable is False) or (tests_status == "fail"):
        return "critical"
    if slop == 0:
        return "none"
    high_form_prefixes = ("invalid kind", "missing key", "duplicate identifier", "stray text", "missing ")
    if any(
        v["figure"] in ("fit", "truthfulness")
        or (v["figure"] == "form" and ("malformed" in v["detail"] or v["detail"].startswith(high_form_prefixes)))
        for v in violations
    ):
        return "high"
    return "medium"


def build_diagnosis(
    violations: List[Dict[str, Any]],
    redundant: List[str],
    mode: str,
    double_pass: bool,
    repeatable: Optional[bool],
    checks: Dict[str, str],
    verifiability_share: float,
) -> Tuple[Dict[str, Any], int]:
    """Assemble graded Diagnosis payload and exit code from verification results."""
    totals = {f: sum(1 for v in violations if v["figure"] == f) for f in measure.FIGURES}
    totals["economy"] = len(redundant)
    slop = sum(totals[f] for f in measure.FIGURES)
    totals["slop"] = slop

    affected = sorted({eid for v in violations for eid in v["elements"]} | set(redundant))
    tests_ok = checks["tests"] != "fail"
    repeatable_ok = repeatable is not False
    tolerable = (slop == 0) and repeatable_ok and tests_ok

    severity = _classify_severity(violations, slop, repeatable, checks["tests"])
    urgency = "none" if tolerable else "immediate"
    tolerability = "tolerable" if tolerable else "intolerable"
    if tolerable:
        location = "none"
    elif (not repeatable_ok) or (not tests_ok):
        location = "quality"
    else:
        location = "task"
    recommended_response = "accept" if tolerable else "correct"

    result: Dict[str, Any] = {
        "mode": mode,
        "double_pass": double_pass,
        "repeatable": repeatable,
        "slop": slop,
        "totals": totals,
        "diagnosis": {
            "scope": {
                "defect_count": slop,
                "affected_elements": affected,
            },
            "severity": severity,
            "urgency": urgency,
            "tolerability": tolerability,
            "location": location,
            "recommended_response": recommended_response,
        },
        "verifiability_share": verifiability_share,
        "checks": checks,
        "violations": violations,
        "redundant": redundant,
    }
    return result, (0 if tolerable else 1)


def run_single_pass(root: Path, mode: str, with_tests: bool) -> Tuple[Dict[str, Any], int, str]:
    """Execute one verification pass in fast or full mode."""
    glossary = root / "docs" / "glossary.md"
    doc = root / "docs" / "methodology-draft.md"
    formal = root / "docs" / "formalization.json"

    missing = [p.name for p in (glossary, doc) if not p.is_file()]
    if missing:
        violations = [{"figure": "form", "elements": [name], "detail": "missing artefact"} for name in sorted(missing)]
        redundant: List[str] = []
        checks = {
            "measure": "fail",
            "logic": "fail" if not formal.is_file() else "skipped",
            "tests": "skipped",
        }
    elif mode == "fast":
        mech_raw = measure.measure([glossary, doc])
        mech_v = [{"figure": f, "elements": [w], "detail": d} for f, w, d in mech_raw]
        els, hashes = compute_source_hashes(glossary, doc)
        formal_v, formal_ok = check_formal_fast(els, hashes, formal)
        violations = mech_v + formal_v
        redundant = []
        checks = {
            "measure": "pass" if not mech_v else "fail",
            "logic": "fast" if formal_ok else "fail",
            "tests": "skipped",
        }
    else:
        if not formal.is_file():
            mech_raw = measure.measure([glossary, doc])
            mech_v = [{"figure": f, "elements": [w], "detail": d} for f, w, d in mech_raw]
            violations = mech_v + [{"figure": "form", "elements": ["formalization.json"], "detail": "missing formalisation"}]
            redundant = []
            checks = {
                "measure": "pass" if not mech_v else "fail",
                "logic": "fail",
                "tests": "skipped",
            }
        else:
            try:
                lv_res = logic_verifier.verify(str(glossary), str(doc), str(formal))
                violations = lv_res["violations"]
                redundant = lv_res["redundant"]
                mech_count = sum(1 for v in violations if v["detail"] not in LOGIC_ONLY_DETAILS)
                logic_count = len(violations) - mech_count + len(redundant)
                checks = {
                    "measure": "pass" if mech_count == 0 else "fail",
                    "logic": "pass" if logic_count == 0 else "fail",
                    "tests": "skipped",
                }
            except json.JSONDecodeError:
                mech_raw = measure.measure([glossary, doc])
                mech_v = [{"figure": f, "elements": [w], "detail": d} for f, w, d in mech_raw]
                violations = mech_v + [{"figure": "form", "elements": ["formalization.json"], "detail": "malformed formalisation"}]
                redundant = []
                checks = {
                    "measure": "pass" if not mech_v else "fail",
                    "logic": "fail",
                    "tests": "skipped",
                }

    violations.sort(key=lambda v: (measure.FIGURES.index(v["figure"]), v["elements"], v["detail"]))
    test_sig = "skipped"
    if with_tests:
        test_status, test_sig = run_tests_once(root)
        checks["tests"] = test_status

    payload, exit_code = build_diagnosis(
        violations=violations,
        redundant=redundant,
        mode=mode,
        double_pass=False,
        repeatable=None,
        checks=checks,
        verifiability_share=1.0,
    )
    return payload, exit_code, test_sig


def run_suite(root: Path, mode: str, double_pass: bool, with_tests: bool) -> Tuple[Dict[str, Any], int]:
    """Run verification suite once or twice (--double-pass) and return Diagnosis and exit code."""
    p1, rc1, tsig1 = run_single_pass(root, mode, with_tests)
    if not double_pass:
        return p1, rc1

    p2, rc2, tsig2 = run_single_pass(root, mode, with_tests)
    c1 = json.dumps(p1, sort_keys=True, ensure_ascii=False)
    c2 = json.dumps(p2, sort_keys=True, ensure_ascii=False)
    repeatable = (c1 == c2) and (rc1 == rc2) and (tsig1 == tsig2)

    if repeatable:
        v_share = 1.0
    else:
        checks_ok = [
            p1["checks"]["measure"] == p2["checks"]["measure"] and p1["violations"] == p2["violations"],
            p1["checks"]["logic"] == p2["checks"]["logic"] and p1["redundant"] == p2["redundant"],
        ]
        if with_tests:
            checks_ok.append(tsig1 == tsig2)
        v_share = round(sum(1 for ok in checks_ok if ok) / len(checks_ok), 4)

    return build_diagnosis(
        violations=p2["violations"],
        redundant=p2["redundant"],
        mode=mode,
        double_pass=True,
        repeatable=repeatable,
        checks=p2["checks"],
        verifiability_share=v_share,
    )


def format_human(res: Dict[str, Any]) -> str:
    """Format Diagnosis JSON as readable diagnostic lines."""
    lines = []
    for v in res["violations"]:
        lines.append(f"{v['figure']}\t{','.join(v['elements'])}\t{v['detail']}")
    for r in res["redundant"]:
        lines.append(f"economy\t{r}\tredundant")
    t = res["totals"]
    d = res["diagnosis"]
    c = res["checks"]
    lines.append("totals\t" + "  ".join(f"{f}={t[f]}" for f in measure.FIGURES) + f"  slop={res['slop']}")
    lines.append(
        "diagnosis\t"
        f"severity={d['severity']}  urgency={d['urgency']}  "
        f"tolerability={d['tolerability']}  location={d['location']}  "
        f"response={d['recommended_response']}  repeatable={res['repeatable']}  "
        f"verifiability_share={res['verifiability_share']}"
    )
    lines.append(f"checks\tmeasure={c['measure']}  logic={c['logic']}  tests={c['tests']}")
    return "\n".join(lines)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Unified verification and graded Diagnosis CLI.")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--fast", action="store_true", help="Run measure + formalization syntax and hash freshness only.")
    mode_group.add_argument("--full", action="store_true", help="Run full measure + ALC logic verification (default).")
    parser.add_argument("--double-pass", action="store_true", help="Run selected suite twice and verify repeatability.")
    parser.add_argument("--with-tests", action="store_true", help="Run unittest suite (twice under --double-pass).")
    parser.add_argument("--json", action="store_true", help="Emit graded Diagnosis as JSON.")
    parser.add_argument("--root", type=Path, default=TOOLS_DIR.parent, help="Workspace root directory.")
    parser.add_argument("--print-hashes", action="store_true", help="Print SLP.11 source_hash JSON map and exit.")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()

    if args.print_hashes:
        glossary = root / "docs" / "glossary.md"
        doc = root / "docs" / "methodology-draft.md"
        if not glossary.is_file() or not doc.is_file():
            sys.stderr.write(f"Missing glossary or methodology-draft under {root / 'docs'}\n")
            return 1
        _, hashes = compute_source_hashes(glossary, doc)
        print(json.dumps(hashes, sort_keys=True, indent=2, ensure_ascii=False))
        return 0

    mode = "fast" if args.fast else "full"
    res, exit_code = run_suite(root, mode=mode, double_pass=args.double_pass, with_tests=args.with_tests)
    if args.json:
        print(json.dumps(res, sort_keys=True, ensure_ascii=False))
    else:
        print(format_human(res))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
