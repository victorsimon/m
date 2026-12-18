import hashlib
import json
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import logic_verifier as lv  # noqa: E402
import measure  # noqa: E402


def compute_hashes(glossary_text, doc_text):
    with tempfile.TemporaryDirectory() as d:
        g, doc = Path(d, "g.md"), Path(d, "d.md")
        g.write_text(glossary_text)
        doc.write_text(doc_text)
        els = [e for p in (g, doc) for e in measure.parse(p, [])]
    defs, owners = {}, {}
    for e in els:
        if e["kind"] == "definition" and "defines" in e["meta"]:
            t = e["meta"]["defines"]
            defs.setdefault(t, e["text"])
            for v in e["meta"].get("variants", "").split(","):
                if v.strip():
                    owners.setdefault(v.strip().lower(), set()).add(t)
    term_of = {v: sorted(ts)[0] for v, ts in owners.items()}
    out = {}
    for e in els:
        uses = {term_of[u.strip().lower()] for u in measure.MARK.findall(e["text"]) if u.strip().lower() in term_of}
        payload = {
            "id": e["id"],
            "kind": e["kind"],
            "text": e["text"],
            "defs": {t: defs[t] for t in sorted(uses) if t in defs},
        }
        out[e["id"]] = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    return out


def run_verify(glossary_text, doc_text, formal_obj):
    with tempfile.TemporaryDirectory() as d:
        g, doc, f = Path(d, "glossary.md"), Path(d, "doc.md"), Path(d, "formal.json")
        g.write_text(glossary_text)
        doc.write_text(doc_text)
        f.write_text(json.dumps(formal_obj))
        return lv.verify(str(g), str(doc), str(f))


def build_formal(glossary_text, doc_text, axioms_by_id, overrides=None):
    hashes = compute_hashes(glossary_text, doc_text)
    elements = {
        eid: {"source_hash": hashes[eid], "axioms": axs}
        for eid, axs in axioms_by_id.items()
    }
    if overrides:
        elements.update(overrides)
    return {"logic": "ALC", "elements": elements}


BASE_GLOSSARY = """# Glossary

[GLO.1] {kind: definition; defines: Task; variants: task, tasks}
A unit of work.

[GLO.2] {kind: definition; defines: Owner; variants: owner, owners}
An accountable person.
"""

BASE_DOC = """# Spec

[DOC.1] {kind: rule; derives: INTENT}
Every [[task]] has an [[owner]].

[DOC.2] {kind: claim; derives: DOC.1; evidence: audit.log}
All [[tasks]] are logged.

[DOC.3] {kind: question; derives: DOC.1}
Should [[tasks]] expire?
"""


class LogicVerifierCLITest(unittest.TestCase):
    def test_clean_zero_slop_cli_and_determinism(self):
        formal = build_formal(BASE_GLOSSARY, BASE_DOC, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "DOC.1": [["SubClassOf", "Task", ["Some", "ownedBy", "Owner"]]],
            "DOC.2": [["ClassAssertion", "Task", "t1"]],
        })
        with tempfile.TemporaryDirectory() as d:
            g, doc, f = Path(d, "g.md"), Path(d, "d.md"), Path(d, "formal.json")
            g.write_text(BASE_GLOSSARY)
            doc.write_text(BASE_DOC)
            f.write_text(json.dumps(formal))
            cmd = [sys.executable, str(Path(lv.__file__)), str(g), str(doc), str(f)]
            r1 = subprocess.run(cmd + ["--json"], capture_output=True, text=True)
            r2 = subprocess.run(cmd + ["--json"], capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            self.assertEqual(r1.stdout, r2.stdout)
            data = json.loads(r1.stdout)
            self.assertEqual(data["slop"], 0)
            self.assertEqual(data["economy"], 0)
            self.assertEqual(data["redundant"], [])
            self.assertEqual(data["violations"], [])
            self.assertEqual(data["totals"]["slop"], 0)

            rh = subprocess.run(cmd, capture_output=True, text=True, cwd=d)
            self.assertEqual(rh.returncode, 0)
            self.assertTrue(rh.stdout.strip().endswith("slop=0"))
            self.assertIn("totals\t", rh.stdout)

    def test_nonzero_exit_and_sorting_from_outside_cwd(self):
        doc = """[DOC.1] {kind: rule; derives: INTENT}
Every [[task]] has an [[owner]].

[DOC.2] {kind: rule; derives: INTENT}
Every [[task]] has an [[owner]].
"""
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "DOC.1": [["SubClassOf", "Task", "Owner"]],
            "DOC.2": [["SubClassOf", "Task", "Owner"]],
        })
        with tempfile.TemporaryDirectory() as d:
            g, docp, f = Path(d, "g.md"), Path(d, "d.md"), Path(d, "formal.json")
            g.write_text(BASE_GLOSSARY)
            docp.write_text(doc)
            f.write_text(json.dumps(formal))
            cmd = [sys.executable, str(Path(lv.__file__)), str(g), str(docp), str(f)]
            rj = subprocess.run(cmd + ["--json"], capture_output=True, text=True, cwd=d)
            rh = subprocess.run(cmd, capture_output=True, text=True, cwd=d)
            self.assertEqual(rj.returncode, 1)
            self.assertEqual(rh.returncode, 1)
            data = json.loads(rj.stdout)
            self.assertEqual(data["economy"], 2)
            self.assertEqual(data["slop"], 2)
            self.assertEqual(data["redundant"], ["DOC.1", "DOC.2"])
            self.assertEqual(rh.stdout.splitlines()[-1], "totals\tform=0  fit=0  economy=2  completeness=0  order=0  sharpness=0  truthfulness=0  slop=2")

    def test_freshness_stale_glossary_missing_and_empty(self):
        formal = build_formal(BASE_GLOSSARY, BASE_DOC, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "DOC.1": [["SubClassOf", "Task", ["Some", "ownedBy", "Owner"]]],
            "DOC.2": [],  # empty axioms -> completeness
        })
        # Change GLO.1 text so GLO.1, DOC.1, and DOC.2 hashes become stale, while GLO.2 stays fresh
        modified_glossary = BASE_GLOSSARY.replace("A unit of work.", "A concrete unit of work.")
        res = run_verify(modified_glossary, BASE_DOC, formal)
        comp = sorted(v["elements"][0] for v in res["violations"] if v["figure"] == "completeness")
        self.assertEqual(comp, ["DOC.1", "DOC.2", "GLO.1"])
        # Missing entry completely
        del formal["elements"]["DOC.1"]
        res2 = run_verify(BASE_GLOSSARY, BASE_DOC, formal)
        comp2 = sorted(v["elements"][0] for v in res2["violations"] if v["figure"] == "completeness")
        self.assertEqual(comp2, ["DOC.1", "DOC.2"])

    def test_stale_element_still_participates_in_mus(self):
        doc = """[DOC.1] {kind: rule; derives: INTENT}
Every [[task]] is active.

[DOC.2] {kind: rule; derives: INTENT}
No [[task]] is active.
"""
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "DOC.1": [["SubClassOf", "Task", "Active"]],
            "DOC.2": [["SubClassOf", "Task", ["Not", "Active"]]],
        }, overrides={
            "DOC.2": {"source_hash": "0000000000000000", "axioms": [["SubClassOf", "Task", ["Not", "Active"]]]}
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        figs = {(v["figure"], tuple(v["elements"])) for v in res["violations"]}
        self.assertIn(("completeness", ("DOC.2",)), figs)
        self.assertIn(("fit", ("DOC.1", "DOC.2")), figs)

    def test_malformed_formalisation_variants(self):
        bad_shapes = [
            {"source_hash": "x", "axioms": [["UnknownAxiom", "A", "B"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", "A"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", "_w_Secret", "A"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", ["And", "A"], "B"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", ["Or", "A"], "B"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", ["Not", "A", "B"], "C"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", ["Some", "", "A"], "B"]]},
            {"source_hash": "x", "axioms": [["SubClassOf", ["All", 42, "A"], "B"]]},
            {"source_hash": "x", "axioms": [["DisjointClasses", "A"]]},
            {"source_hash": "x", "axioms": [["ClassAssertion", "A", "_w_ind"]]},
            {"source_hash": "x", "axioms": [["RoleAssertion", "", "a", "b"]]},
            {"source_hash": "x", "axioms": [["DifferentIndividuals", "a"]]},
            {"source_hash": "x", "axioms": "not-a-list"},
            "not-a-dict",
        ]
        hashes = compute_hashes(BASE_GLOSSARY, BASE_DOC)
        for bad in bad_shapes:
            if isinstance(bad, dict):
                bad["source_hash"] = hashes["DOC.1"]
            formal = build_formal(BASE_GLOSSARY, BASE_DOC, {
                "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
                "GLO.2": [["SubClassOf", "Owner", "Person"]],
                "DOC.2": [["ClassAssertion", "Task", "t1"]],
            }, overrides={"DOC.1": bad})
            res = run_verify(BASE_GLOSSARY, BASE_DOC, formal)
            self.assertIn({"figure": "form", "elements": ["DOC.1"], "detail": "malformed formalisation"}, res["violations"])
            self.assertEqual(res["totals"]["completeness"], 0, f"bad={bad} triggered unexpected completeness")


class TableauSemanticsTest(unittest.TestCase):
    def test_witnessed_concept_coherence_and_top_bot(self):
        self.assertFalse(lv.kb_sat([["SubClassOf", "A", "Bot"]]))
        self.assertFalse(lv.kb_sat([["SubClassOf", "Top", "Bot"]]))
        self.assertFalse(lv.kb_sat([["DisjointClasses", "A", "A"]]))
        self.assertFalse(lv.kb_sat([["SubClassOf", "A", "B"], ["DisjointClasses", "A", "B"]]))
        self.assertTrue(lv.kb_sat([["SubClassOf", ["And", "A", ["Not", "A"]], "Bot"]]))
        self.assertTrue(lv.kb_sat([]))

    def test_disjunctions_and_modal_interactions(self):
        # Disjunctions all failing for A (B and C are coherent individually, both disjoint from A)
        self.assertFalse(lv.kb_sat([
            ["SubClassOf", "A", ["Or", "B", "C"]],
            ["DisjointClasses", "A", "B"],
            ["DisjointClasses", "A", "C"],
        ]))
        # Disjunction rescued by one satisfiable branch
        self.assertTrue(lv.kb_sat([
            ["SubClassOf", "A", ["Or", "B", "C"]],
            ["DisjointClasses", "A", "B"],
        ]))
        # Existential + universal contradiction
        self.assertFalse(lv.kb_sat([
            ["SubClassOf", "A", ["Some", "r", "B"]],
            ["SubClassOf", "A", ["All", "r", ["Not", "B"]]],
        ]))
        # Delayed All arrival via Or + ABox RoleAssertion
        self.assertFalse(lv.kb_sat([
            ["RoleAssertion", "r", "a", "b"],
            ["ClassAssertion", ["Or", ["All", "r", "P"], ["All", "r", "Q"]], "a"],
            ["ClassAssertion", ["Not", "P"], "b"],
            ["ClassAssertion", ["Not", "Q"], "b"],
        ]))
        # Delayed All arrival inside node with Some + Or
        self.assertFalse(lv.kb_sat([
            ["ClassAssertion", ["And", ["Some", "r", "P"], ["Or", ["All", "r", ["Not", "P"]], ["All", "r", "Q"]]], "a"],
            ["SubClassOf", "Q", ["Not", "P"]],
        ]))
        # Nested Some/All
        self.assertFalse(lv.kb_sat([
            ["ClassAssertion", ["Some", "r", ["Some", "r", "P"]], "a"],
            ["ClassAssertion", ["All", "r", ["All", "r", ["Not", "P"]]], "a"],
        ]))
        # Role separation
        self.assertTrue(lv.kb_sat([
            ["ClassAssertion", ["Some", "r", "P"], "a"],
            ["ClassAssertion", ["All", "s", ["Not", "P"]], "a"],
        ]))
        # ABox r(a, b) with Not(P)(b) still allows Some(r, P)(a) via another r-successor
        self.assertTrue(lv.kb_sat([
            ["RoleAssertion", "r", "a", "b"],
            ["ClassAssertion", ["Not", "P"], "b"],
            ["ClassAssertion", ["Some", "r", "P"], "a"],
        ]))
        # ABox r(a, b) with All(r, P)(a) and Not(P)(b) is unsat
        self.assertFalse(lv.kb_sat([
            ["RoleAssertion", "r", "a", "b"],
            ["ClassAssertion", ["All", "r", "P"], "a"],
            ["ClassAssertion", ["Not", "P"], "b"],
        ]))

    def test_cyclic_gcis_subset_blocking_and_root_nonblocking(self):
        # Classic infinite chain cycle: satisfiable via subset blocking
        self.assertTrue(lv.kb_sat([["SubClassOf", "A", ["Some", "r", "A"]]]))
        # Alternating 2-cycle: satisfiable
        self.assertTrue(lv.kb_sat([
            ["SubClassOf", "A", ["Some", "r", "B"]],
            ["SubClassOf", "B", ["Some", "r", "A"]],
        ]))
        # Cycle that becomes unsat at depth 2 via All(r, All(r, Bot))
        self.assertFalse(lv.kb_sat([
            ["SubClassOf", "A", ["Some", "r", "A"]],
            ["ClassAssertion", ["And", "A", ["All", "r", ["All", "r", "Bot"]]], "root"],
        ]))
        # Cycle with Or inside cycle (C fails on r-child via All(r, Not(C)), forcing A branch)
        self.assertTrue(lv.kb_sat([
            ["SubClassOf", "A", ["Some", "r", "B"]],
            ["SubClassOf", "B", ["And", ["Some", "r", ["Or", "A", "C"]], ["All", "r", ["Not", "C"]]]],
        ]))
        # Same cycle when both A and C are blocked by All(r, Not(A)) and All(r, Not(C)) -> unsat
        self.assertFalse(lv.kb_sat([
            ["SubClassOf", "A", ["Some", "r", "B"]],
            ["SubClassOf", "B", ["And", ["Some", "r", ["Or", "A", "C"]], ["All", "r", ["And", ["Not", "A"], ["Not", "C"]]]]],
        ]))
        # Root ABox individual must NOT be blocked by another root individual
        self.assertFalse(lv.kb_sat([
            ["RoleAssertion", "r", "x", "y"],
            ["ClassAssertion", "A", "x"],
            ["ClassAssertion", "A", "y"],
            ["ClassAssertion", ["All", "r", "B"], "x"],
            ["SubClassOf", "B", "Bot"],
        ]))

    def test_backjumping_avoids_exponential_blowup(self):
        axs = [
            ["SubClassOf", f"P{i}", f"Q{i}"] for i in range(28)
        ] + [
            ["SubClassOf", "Boom", ["Some", "r", "Bad"]],
            ["SubClassOf", "Bad", "Bot"],
        ]
        t0 = time.monotonic()
        self.assertFalse(lv.kb_sat(axs))
        self.assertLess(time.monotonic() - t0, 1.0)

    def test_different_individuals_sat(self):
        self.assertFalse(lv.kb_sat([["DifferentIndividuals", "a", "a"]]))
        self.assertFalse(lv.kb_sat([["DifferentIndividuals", "a", "b", "a"]]))
        self.assertTrue(lv.kb_sat([
            ["DifferentIndividuals", "a", "b"],
            ["ClassAssertion", "A", "a"],
            ["ClassAssertion", "A", "b"],
        ]))


class MusAndEconomyTest(unittest.TestCase):
    def make_doc(self, n):
        return "\n".join(f"[E.{i}] {{kind: rule; derives: INTENT}}\nRule {i} on [[task]] and [[owner]].\n" for i in range(1, n + 1))

    def test_overlapping_and_size1_muss(self):
        doc = self.make_doc(6)
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "E.1": [["SubClassOf", "A", "B"]],
            "E.2": [["SubClassOf", "A", ["Not", "B"]]],
            "E.3": [["SubClassOf", "B", "C"]],
            "E.4": [["SubClassOf", "A", ["Not", "C"]]],
            "E.5": [["SubClassOf", "D", "Bot"]],  # size-1 MUS
            "E.6": [["SubClassOf", "A", "B"]],    # overlaps E.2 and E.3+E.4 just like E.1
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        muss = sorted(tuple(v["elements"]) for v in res["violations"] if v["figure"] == "fit")
        self.assertEqual(muss, [
            ("E.1", "E.2"),
            ("E.1", "E.3", "E.4"),
            ("E.2", "E.6"),
            ("E.3", "E.4", "E.6"),
            ("E.5",),
        ])
        self.assertEqual(res["economy"], 0)

    def test_mus_excluded_from_economy(self):
        doc = self.make_doc(4)
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "E.1": [["SubClassOf", "A", "B"]],
            "E.2": [["SubClassOf", "A", ["Not", "B"]]],
            "E.3": [["SubClassOf", "A", "B"]],  # would be entailed by E.1, but E.1 is in an MUS!
            "E.4": [["SubClassOf", "C", "C"]],  # tautology in Sigma' -> redundant!
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        muss = sorted(tuple(v["elements"]) for v in res["violations"] if v["figure"] == "fit")
        self.assertEqual(muss, [("E.1", "E.2"), ("E.2", "E.3")])
        # E.1, E.2, E.3 are all in MUSs, so Sigma' = {GLO.1, GLO.2, E.4}; only E.4 is redundant
        self.assertEqual(res["redundant"], ["E.4"])
        self.assertEqual(res["economy"], 1)

    def test_mutual_contrapositive_tautology_and_axiom_kinds_economy(self):
        doc = self.make_doc(11)
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            # Contrapositive pair (both redundant)
            "E.1": [["SubClassOf", "A", "B"]],
            "E.2": [["SubClassOf", ["Not", "B"], ["Not", "A"]]],
            # EquivalentClasses entailed by SubClassOf pair
            "E.3": [["SubClassOf", "X", "Y"]],
            "E.4": [["SubClassOf", "Y", "X"]],
            "E.5": [["EquivalentClasses", "X", "Y"]],
            # Tautology
            "E.6": [["SubClassOf", "FreshZ", "Top"]],
            # ClassAssertion entailment
            "E.7": [["ClassAssertion", "A", "alice"]],
            "E.8": [["ClassAssertion", "B", "alice"]],
            # RoleAssertion entailment (only when identical assertion exists elsewhere)
            "E.9": [["RoleAssertion", "r", "alice", "bob"]],
            "E.10": [["RoleAssertion", "r", "alice", "bob"]],
            # Multi-axiom: only one axiom entailed -> NOT redundant
            "E.11": [["SubClassOf", "A", "B"], ["SubClassOf", "P", "Q"]],
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        self.assertEqual(res["totals"]["fit"], 0)
        self.assertEqual(res["redundant"], ["E.1", "E.10", "E.2", "E.3", "E.4", "E.5", "E.6", "E.8", "E.9"])
        self.assertEqual(res["economy"], 9)

    def test_disjoint_and_different_individuals_economy(self):
        doc = self.make_doc(9)
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "E.1": [["SubClassOf", "A", ["Not", "B"]]],
            "E.2": [["DisjointClasses", "A", "B"]],
            "E.3": [["ClassAssertion", "A", "a"]],
            "E.4": [["ClassAssertion", "B", "b"]],
            # DifferentIndividuals(a, b) is entailed by A(a), B(b), Disjoint(A, B) (via merge unsat)
            "E.5": [["DifferentIndividuals", "a", "b"]],
            # DifferentIndividuals(c, d) entailed via All(r, P)(c), r(d, k), ~P(k)
            "E.6": [["ClassAssertion", ["All", "r", "P"], "c"]],
            "E.7": [["RoleAssertion", "r", "d", "k"]],
            "E.8": [["ClassAssertion", ["Not", "P"], "k"]],
            "E.9": [["DifferentIndividuals", "c", "d"]],
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        self.assertEqual(res["totals"]["fit"], 0)
        self.assertEqual(res["redundant"], ["E.1", "E.2", "E.5", "E.9"])

    def test_different_individuals_not_entailed_by_distinct_role_targets(self):
        doc = self.make_doc(4)
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "E.1": [["RoleAssertion", "r", "a", "c"]],
            "E.2": [["RoleAssertion", "r", "b", "d"]],
            "E.3": [["DifferentIndividuals", "c", "d"]],
            "E.4": [["DifferentIndividuals", "a", "b"]],
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        self.assertEqual(res["economy"], 0)

    def test_different_individuals_entailed_by_superset_diff(self):
        doc = self.make_doc(2)
        formal = build_formal(BASE_GLOSSARY, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "E.1": [["DifferentIndividuals", "a", "b", "c"]],
            "E.2": [["DifferentIndividuals", "a", "c"]],
        })
        res = run_verify(BASE_GLOSSARY, doc, formal)
        self.assertEqual(res["redundant"], ["E.2"])

    def test_utf8_freshness_ent_x_collision_and_complex_tableau_edge_cases(self):
        # Non-ASCII UTF-8 source_hash freshness (ensure_ascii=False)
        glossary = "[GLO.1] {kind: definition; defines: Task; variants: task}\nCafé unit — étape 1.\n"
        doc = "[DOC.1] {kind: rule; derives: INTENT}\nEvery [[task]] is valid.\n"
        formal = build_formal(glossary, doc, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "DOC.1": [["SubClassOf", "Task", "Valid"]],
        })
        res = run_verify(glossary, doc, formal)
        self.assertEqual(res["slop"], 0)

        # Disjunction of Alls clashing against multiple Somes
        self.assertFalse(lv.kb_sat([
            ["ClassAssertion", ["Or", ["All", "r", "B"], ["All", "r", "C"]], "x"],
            ["ClassAssertion", ["Some", "r", ["Not", "B"]], "x"],
            ["ClassAssertion", ["Some", "r", ["Not", "C"]], "x"],
        ]))
        self.assertTrue(lv.kb_sat([
            ["ClassAssertion", ["Or", ["All", "r", "B"], ["All", "r", "C"]], "x"],
            ["ClassAssertion", ["Some", "r", ["Not", "B"]], "x"],
        ]))

        # ABox multi-hop All propagation + RoleAssertion + Or
        self.assertFalse(lv.kb_sat([
            ["RoleAssertion", "r", "a", "b"],
            ["RoleAssertion", "r", "b", "c"],
            ["ClassAssertion", ["Or", ["All", "r", ["All", "r", "P"]], ["All", "r", ["All", "r", "Q"]]], "a"],
            ["ClassAssertion", ["Not", "P"], "c"],
            ["ClassAssertion", ["Not", "Q"], "c"],
        ]))

        # User individual literally named "_ent_x" must NOT interfere with SubClassOf entailment
        doc2 = self.make_doc(2)
        formal2 = build_formal(BASE_GLOSSARY, doc2, {
            "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
            "GLO.2": [["SubClassOf", "Owner", "Person"]],
            "E.1": [["ClassAssertion", ["And", "A", ["Not", "B"]], "_ent_x"]],
            "E.2": [["SubClassOf", "A", "B"]],
        })
        res2 = run_verify(BASE_GLOSSARY, doc2, formal2)
        self.assertEqual(res2["economy"], 0)

        # Finite-model differential test on tricky ALC patterns (domain size <= 3)
        cases = [
            ([["SubClassOf", "A", ["Some", "r", "A"]], ["SubClassOf", "A", ["All", "r", "B"]], ["SubClassOf", "B", "A"]], True),
            ([["SubClassOf", "A", ["Some", "r", "B"]], ["SubClassOf", "B", ["Some", "r", "C"]], ["SubClassOf", "C", ["All", "r", ["Not", "A"]]]], True),
            ([["SubClassOf", "Top", ["Some", "r", "A"]], ["SubClassOf", "A", ["All", "r", ["Not", "A"]]], ["SubClassOf", "Top", "A"]], False),
            ([["EquivalentClasses", "A", ["Some", "r", "B"]], ["DisjointClasses", "A", "B"], ["ClassAssertion", "A", "x"], ["ClassAssertion", ["All", "r", "A"], "x"]], False),
            ([["EquivalentClasses", "A", ["Some", "r", "B"]], ["DisjointClasses", "A", "B"], ["ClassAssertion", "A", "x"], ["ClassAssertion", ["All", "r", "B"], "x"]], True),
        ]
        for axs, expected in cases:
            self.assertEqual(lv.kb_sat(axs), expected, f"failed on {axs}")

    def test_all_mus_matches_exhaustive_2n_oracle(self):
        pool = [
            [["SubClassOf", "A", "B"]],
            [["SubClassOf", "B", "C"]],
            [["SubClassOf", "A", ["Not", "B"]]],
            [["SubClassOf", "A", ["Not", "C"]]],
            [["SubClassOf", "D", "Bot"]],
            [["ClassAssertion", "A", "x"]],
            [["ClassAssertion", ["Not", "C"], "x"]],
            [["SubClassOf", "A", ["Some", "r", "B"]]],
            [["SubClassOf", "A", ["All", "r", ["Not", "B"]]]],
            [["DifferentIndividuals", "x", "y"]],
            [["ClassAssertion", "A", "y"]],
        ]
        rng = random.Random(123)
        for _ in range(25):
            sample = rng.sample(pool, 6)
            got = set(lv.all_mus(sample))
            unsat = {m for m in range(1, 64) if not lv.kb_sat([ax for i in range(6) if (m >> i) & 1 for ax in sample[i]])}
            expected = {m for m in unsat if not any((m & o) == o and o != m for o in unsat)}
            self.assertEqual(got, expected)

    def test_random_alc_differential_against_textbook_tableau(self):
        def naive_nnf(c, neg=False):
            if c == "Top":
                return ("F",) if neg else ("T",)
            if c == "Bot":
                return ("T",) if neg else ("F",)
            if isinstance(c, str):
                return ("N" if neg else "P", c)
            if c[0] == "Not":
                return naive_nnf(c[1], not neg)
            if c[0] in ("And", "Or"):
                op = c[0] if not neg else ("Or" if c[0] == "And" else "And")
                return (op, tuple(naive_nnf(x, neg) for x in c[1:]))
            op = c[0] if not neg else ("All" if c[0] == "Some" else "Some")
            return (op, c[1], naive_nnf(c[2], neg))

        def naive_sat(axs):
            at = set()
            def collect(c):
                if isinstance(c, str):
                    if c not in ("Top", "Bot"):
                        at.add(c)
                else:
                    for x in c[1 if c[0] in ("Not", "And", "Or") else 2:]:
                        collect(x)
            gcis, lab, edges = [], {"_w_Top": {("T",)}}, set()
            for ax in axs:
                op = ax[0]
                if op in ("SubClassOf", "EquivalentClasses"):
                    collect(ax[1]); collect(ax[2])
                    gcis.append(("Or", (naive_nnf(ax[1], True), naive_nnf(ax[2]))))
                    if op == "EquivalentClasses":
                        gcis.append(("Or", (naive_nnf(ax[2], True), naive_nnf(ax[1]))))
                elif op == "DisjointClasses":
                    for c in ax[1:]:
                        collect(c)
                    for i in range(1, len(ax)):
                        for j in range(i + 1, len(ax)):
                            gcis.append(("Or", (naive_nnf(ax[i], True), naive_nnf(ax[j], True))))
                elif op == "ClassAssertion":
                    collect(ax[1])
                    lab.setdefault(ax[2], set()).add(naive_nnf(ax[1]))
                elif op == "RoleAssertion":
                    lab.setdefault(ax[2], set()); lab.setdefault(ax[3], set())
                    edges.add((ax[2], ax[1], ax[3]))
                elif len(set(ax[1:])) < len(ax[1:]):
                    return False
            for a in at:
                lab["_w_" + a] = {("P", a)}
            roots = set(lab)
            parent = {r: None for r in roots}

            def blocked(n, L):
                if n in roots:
                    return False
                p = parent[n]
                while p is not None:
                    if L[n] <= L[p]:
                        return True
                    p = parent[p]
                return False

            def run(L, E, P, nxt_id):
                def is_blk(n):
                    if n in roots:
                        return False
                    p = P[n]
                    while p is not None:
                        if L[n] <= L[p]:
                            return True
                        p = P[p]
                    return False
                changed = True
                while changed:
                    changed = False
                    for n in list(L):
                        Ln = L[n]
                        if ("F",) in Ln or any(x[0] == "P" and ("N", x[1]) in Ln for x in Ln):
                            return False
                        for g in gcis:
                            if g not in Ln:
                                Ln.add(g); changed = True
                        for x in list(Ln):
                            if x[0] == "And":
                                for c in x[1]:
                                    if c not in Ln:
                                        Ln.add(c); changed = True
                            elif x[0] == "All":
                                for u, r, v in list(E):
                                    if u == n and r == x[1] and x[2] not in L[v]:
                                        L[v].add(x[2]); changed = True
                for n in sorted(L, key=str):
                    if not is_blk(n):
                        for x in sorted(L[n], key=str):
                            if x[0] == "Or" and not any(c in L[n] for c in x[1]):
                                for c in x[1]:
                                    L2 = {k: set(v) for k, v in L.items()}
                                    L2[n].add(c)
                                    if run(L2, set(E), dict(P), nxt_id):
                                        return True
                                return False
                for n in sorted(L, key=str):
                    if not is_blk(n):
                        for x in sorted(L[n], key=str):
                            if x[0] == "Some":
                                r, C = x[1], x[2]
                                if not any(u == n and rr == r and C in L[v] for u, rr, v in E):
                                    L2 = {k: set(v) for k, v in L.items()}
                                    E2 = set(E)
                                    P2 = dict(P)
                                    cid = f"_g_{nxt_id}"
                                    L2[cid] = {C}
                                    E2.add((n, r, cid))
                                    P2[cid] = n
                                    return run(L2, E2, P2, nxt_id + 1)
                return True

            return run(lab, edges, parent, 0)

        rng = random.Random(42)
        cs_atom = ["A", "B", "Top", "Bot"]
        def rconc(d):
            if d == 0 or rng.random() < 0.45:
                return rng.choice(cs_atom)
            k = rng.choice(["Not", "And", "Or", "Some", "All"])
            if k == "Not":
                return ["Not", rconc(d - 1)]
            if k in ("And", "Or"):
                return [k, rconc(d - 1), rconc(d - 1)]
            return [k, rng.choice(["r", "s"]), rconc(d - 1)]

        for _ in range(150):
            axs = []
            for _ in range(rng.randint(1, 5)):
                op = rng.choice(["SubClassOf", "EquivalentClasses", "DisjointClasses", "ClassAssertion", "RoleAssertion", "DifferentIndividuals"])
                if op in ("SubClassOf", "EquivalentClasses", "DisjointClasses"):
                    axs.append([op, rconc(2), rconc(2)])
                elif op == "ClassAssertion":
                    axs.append([op, rconc(2), rng.choice(["a", "b"])])
                elif op == "RoleAssertion":
                    axs.append([op, rng.choice(["r", "s"]), rng.choice(["a", "b"]), rng.choice(["a", "b"])])
                else:
                    axs.append([op, rng.choice(["a", "b"]), rng.choice(["a", "b"])])
            self.assertEqual(lv.kb_sat(axs), naive_sat(axs), f"mismatch on {axs}")

    def test_150_element_stress_and_unabsorbed_gci_no_recursion_error(self):
        # 1) 150-element full verify() stress test (SubClassOf, EquivalentClasses, DisjointClasses, Some/All, ABox)
        glossary = "".join(
            f"[GLO.{i}] {{kind: definition; defines: Term{i}; variants: term{i}}}\nConcept {i}.\n\n"
            for i in range(1, 41)
        )
        doc_lines = []
        axs_by_id = {}
        for i in range(1, 41):
            axs_by_id[f"GLO.{i}"] = [["SubClassOf", f"Term{i}", "Entity"]]
        for i in range(1, 111):
            t1, t2, t3 = (i % 40) + 1, ((i + 1) % 40) + 1, ((i + 2) % 40) + 1
            doc_lines.append(f"[EL.{i}] {{kind: rule; derives: INTENT}}\nRule {i} relates [[term{t1}]] and [[term{t2}]] and [[term{t3}]].\n")
            if i <= 35:
                axs_by_id[f"EL.{i}"] = [["SubClassOf", f"Term{i}", f"RoleClass{i % 15}"]]
            elif i <= 55:
                axs_by_id[f"EL.{i}"] = [["SubClassOf", ["And", f"RoleClass{i % 15}", f"Term{t1}"], ["Some", "rel", f"Term{t2}"]]]
            elif i <= 75:
                axs_by_id[f"EL.{i}"] = [["SubClassOf", f"Term{t1}", ["All", "rel", f"Term{t2}"]]]
            elif i <= 90:
                axs_by_id[f"EL.{i}"] = [["DisjointClasses", f"DisA{i}", f"DisB{i}", f"DisC{i}"]]
            elif i <= 100:
                axs_by_id[f"EL.{i}"] = [["EquivalentClasses", f"Eq{i}", ["And", f"Term{t1}", f"RoleClass{i % 15}"]]]
            elif i <= 105:
                axs_by_id[f"EL.{i}"] = [["ClassAssertion", f"Term{t1}", f"ind{i}"], ["RoleAssertion", "rel", f"ind{i}", f"ind{i + 10}"]]
            else:
                axs_by_id[f"EL.{i}"] = [["DifferentIndividuals", f"ind{i}", f"ind{i + 20}"]]
        # Also include unabsorbed GCIs inside the 150-element KB
        axs_by_id["EL.110"].append(["SubClassOf", ["Not", "ExtraA"], "ExtraB"])
        doc = "\n".join(doc_lines)
        formal = build_formal(glossary, doc, axs_by_id)
        t0 = time.monotonic()
        res = run_verify(glossary, doc, formal)
        elapsed = time.monotonic() - t0
        self.assertEqual(res["totals"]["fit"], 0)
        self.assertLess(elapsed, 1.0, f"150-element verify took {elapsed:.3f}s")

        # 2) Pure unabsorbed GCI stress test (120 unabsorbed Or GCIs -> must not hit RecursionError)
        unabsorbed = [["SubClassOf", ["Not", f"U{i}"], f"V{i}"] for i in range(120)]
        self.assertTrue(lv.kb_sat(unabsorbed))


if __name__ == "__main__":
    unittest.main()
