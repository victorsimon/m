import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import contradiction  # noqa: E402
import verifier  # noqa: E402
from contradiction import aggregate, commands, formal_problem, pairs, score, z3_verdict  # noqa: E402

SMT = '(set-logic UF) ; (check-sat) in a comment\n(declare-const p Bool)\n(assert (! p :named a1))\n(assert (! (not |x)y|) :named b1))'


def reply(smt2=SMT, clauses=None):
    clauses = clauses or [{"source": "a", "assertions": ["a1"]}, {"source": "b", "assertions": ["b1"]}]
    return {"status": "encoded", "smt2": smt2, "clauses": clauses}


class Z3VerdictTest(unittest.TestCase):
    def test_error_invalidates_even_when_sat_follows(self):
        self.assertEqual(z3_verdict('(error "line 5: unknown sort")\nsat\n')[0], "invalid")

    def test_sat_unsat_unknown(self):
        self.assertEqual(z3_verdict("sat\n(model)")[0], "compatible")
        self.assertEqual(z3_verdict("unsat\n(a1 b1)"), ("contradiction", "(a1 b1)"))
        self.assertEqual(z3_verdict("unknown\n")[0], "invalid")
        self.assertEqual(z3_verdict("")[0], "invalid")


class FormalReplyTest(unittest.TestCase):
    def test_commands_skip_comments_and_quoted_symbols(self):
        self.assertEqual(commands(SMT), ["set-logic", "declare-const", "assert", "assert"])

    def test_valid_and_refer(self):
        self.assertIsNone(formal_problem(reply()))
        self.assertIsNone(formal_problem({"status": "refer", "smt2": "", "clauses": [], "note": "two readings"}))

    def test_rejections(self):
        cases = {
            "solver command": reply(SMT + "\n(check-sat)"),
            "unnamed assertion": reply(SMT + "\n(assert p)"),
            "unlisted name": reply(clauses=[{"source": "a", "assertions": ["a1"]}, {"source": "b", "assertions": []}]),
            "one statement only": reply(clauses=[{"source": "a", "assertions": ["a1", "b1"]}]),
            "unbalanced": reply(SMT + "\n(assert"),
            "bad status": {"status": "sat"},
        }
        for name, r in cases.items():
            self.assertIsNotNone(formal_problem(r), name)


class AggregateTest(unittest.TestCase):
    def test_unanimity_or_refer(self):
        self.assertEqual(aggregate(["compatible"] * 3), "compatible")
        self.assertEqual(aggregate(["contradiction"] * 3), "contradiction")
        self.assertEqual(aggregate(["compatible", "compatible", "refer"]), "refer")
        self.assertEqual(aggregate(["contradiction", "compatible", "compatible"]), "refer")
        self.assertEqual(aggregate(["compatible", "compatible"]), "incomplete")


class PairsTest(unittest.TestCase):
    def test_only_pairs_sharing_a_term(self):
        els = [{"id": "A", "uses": {"t"}}, {"id": "B", "uses": {"t", "u"}}, {"id": "C", "uses": {"v"}}]
        self.assertEqual([(a["id"], b["id"]) for a, b in pairs(els)], [("A", "B")])


class ScoreTest(unittest.TestCase):
    def test_invalid_and_wrong_fail_refer_does_not(self):
        labels = {"x": {"contradiction": True}, "y": {"contradiction": False}}
        rows = [{"id": "x", "method": "m", "verdict": "contradiction"}, {"id": "y", "method": "m", "verdict": "refer"},
                {"id": "x", "method": "n", "verdict": "invalid"}, {"id": "y", "method": "o", "verdict": "contradiction"}]
        s = score(rows, labels)
        self.assertEqual((s["m"]["correct"], s["m"]["refer"], s["m"]["passes"]), (1, 1, True))
        self.assertFalse(s["n"]["passes"])
        self.assertEqual((s["o"]["wrong_ids"], s["o"]["passes"]), (["y"], False))


class JudgeExitStatusTest(unittest.TestCase):
    """The real CLI over synthetic recorded judgements: no model, network or credential is used."""

    PLAIN = "Every task has an owner."

    def judge_cli(self, verdicts, *flags):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            glossary, doc, record = (root / name for name in ("glossary.md", "doc.md", "record.jsonl"))
            glossary.write_text("[GLO.1] {kind: definition; defines: Task; variants: task}\nA unit of work.\n")
            text = "Every [[task]] has an owner.\n"
            doc.write_text("[TSK.1] {kind: rule; derives: INTENT}\n" + text
                           + "[TSK.2] {kind: rule; derives: INTENT}\n" + text)
            state = {"a": self.PLAIN, "b": self.PLAIN, "definitions": {"Task": "A unit of work."}}
            record.write_text(json.dumps({
                "ids": ["TSK.1", "TSK.2"], "input_hash": verifier.input_hash(state),
                "template": contradiction.TEMPLATE_SHA256[:12], "model": contradiction.MODEL,
                "runs": [{"verdict": v, "evidence": "synthetic"} for v in verdicts]}) + "\n")
            before = record.read_text()
            # Without a key, a missing recorded run cannot reach any model: the request fails before it is sent.
            env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
            result = subprocess.run([sys.executable, str(Path(contradiction.__file__)), "judge",
                                     str(glossary), str(doc), str(record), *flags],
                                    capture_output=True, text=True, env=env)
            rows = [json.loads(line) for line in record.read_text().splitlines()]
            return result, rows, before == record.read_text()

    def counts(self, **n):
        return "\t".join(f"{k}={n.get(k, 0)}" for k in ("contradiction", "compatible", "refer", "incomplete"))

    def test_compatible_only_exits_zero(self):
        result, rows, _ = self.judge_cli(["compatible"] * 3)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(self.counts(compatible=1), result.stdout)
        self.assertEqual([r["verdict"] for r in rows], ["compatible"])

    def test_contradiction_exits_nonzero_with_diagnostics(self):
        result, rows, _ = self.judge_cli(["contradiction"] * 3)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(self.counts(contradiction=1), result.stdout)
        self.assertIn("  CONTRADICTION\tTSK.1,TSK.2\tsynthetic", result.stdout)
        self.assertEqual([r["verdict"] for r in rows], ["contradiction"])

    def test_referral_exits_nonzero_with_diagnostics(self):
        result, rows, _ = self.judge_cli(["compatible", "compatible", "refer"])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(self.counts(refer=1), result.stdout)
        self.assertIn("  REFER\tTSK.1,TSK.2\tsynthetic", result.stdout)
        self.assertEqual([r["verdict"] for r in rows], ["refer"])

    def test_incomplete_exits_nonzero_without_credentials(self):
        result, rows, _ = self.judge_cli(["compatible", "compatible"])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(self.counts(incomplete=1), result.stdout)
        self.assertIn("  INCOMPLETE\tTSK.1,TSK.2\t", result.stdout)
        self.assertEqual([r["verdict"] for r in rows], ["incomplete"])

    def test_dry_run_still_exits_zero_and_keeps_the_record(self):
        result, _rows, unchanged = self.judge_cli(["contradiction"] * 3, "--dry-run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), "pairs\t1")
        self.assertTrue(unchanged)


if __name__ == "__main__":
    unittest.main()
