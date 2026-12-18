import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
PLUGIN_ROOT = REPO_ROOT / ".agents" / "plugins" / "m-methodology"
VERIFY_RC = TOOLS_DIR / "verify_rc.py"

sys.path.insert(0, str(TOOLS_DIR))
import measure  # noqa: E402
import verify_rc  # noqa: E402

CLEAN_GLOSSARY = """# Glossary

[GLO.1] {kind: definition; defines: Task; variants: task, tasks}
A unit of work.

[GLO.2] {kind: definition; defines: Owner; variants: owner, owners}
An accountable person.
"""

CLEAN_DOC = """# Spec

[DOC.1] {kind: rule; derives: INTENT}
Every [[task]] has an [[owner]].

[DOC.2] {kind: claim; derives: DOC.1; evidence: audit.log}
All [[tasks]] are logged.

[DOC.3] {kind: question; derives: DOC.1}
Should [[tasks]] expire?
"""

CLEAN_AXIOMS = {
    "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
    "GLO.2": [["SubClassOf", "Owner", "Person"]],
    "DOC.1": [["SubClassOf", "Task", ["Some", "ownedBy", "Owner"]]],
    "DOC.2": [["ClassAssertion", "Task", "t1"]],
}


def compute_hashes_in_text(glossary_text: str, doc_text: str) -> dict:
    with tempfile.TemporaryDirectory() as d:
        g, doc = Path(d, "g.md"), Path(d, "d.md")
        g.write_text(glossary_text, encoding="utf-8")
        doc.write_text(doc_text, encoding="utf-8")
        _, hashes = verify_rc.compute_source_hashes(g, doc)
        return hashes


def make_workspace(
    root: Path,
    glossary_text: str = CLEAN_GLOSSARY,
    doc_text: str = CLEAN_DOC,
    axioms_by_id: dict = None,
    formal_override: dict = None,
    link_verify_rc: bool = True,
) -> Path:
    """Create a synthetic methodology workspace under root."""
    docs = root / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "glossary.md").write_text(glossary_text, encoding="utf-8")
    (docs / "methodology-draft.md").write_text(doc_text, encoding="utf-8")

    hashes = compute_hashes_in_text(glossary_text, doc_text)
    axioms_map = CLEAN_AXIOMS if axioms_by_id is None else axioms_by_id
    elements = {
        eid: {"source_hash": hashes.get(eid, "0000000000000000"), "axioms": axs}
        for eid, axs in axioms_map.items()
    }
    formal_obj = {"logic": "ALC", "elements": elements} if formal_override is None else formal_override
    (docs / "formalization.json").write_text(json.dumps(formal_obj, indent=2), encoding="utf-8")

    if link_verify_rc:
        tools = root / "tools"
        tools.mkdir(parents=True, exist_ok=True)
        for name in ("measure.py", "logic_verifier.py", "verify_rc.py"):
            dst = tools / name
            if not dst.exists():
                os.symlink(TOOLS_DIR / name, dst)
    return root


def run_hook(command: str, payload: dict) -> tuple:
    """Execute a plugin hook command from PLUGIN_ROOT exactly as Antigravity runs it."""
    proc = subprocess.run(
        command,
        shell=True,
        cwd=str(PLUGIN_ROOT),
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=15,
    )
    return proc.returncode, proc.stdout, proc.stderr


def run_verify_cli(*args: str) -> tuple:
    proc = subprocess.run(
        [sys.executable, str(VERIFY_RC), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )
    return proc.returncode, proc.stdout, proc.stderr


class PluginStructureTest(unittest.TestCase):
    def test_plugin_manifest_hooks_rules_and_skills(self):
        manifest_path = PLUGIN_ROOT / "plugin.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("name"), "m-methodology")
        allowed_manifest_keys = {"name", "version", "author", "homepage", "repository", "disabled"}
        self.assertTrue(set(manifest.keys()) <= allowed_manifest_keys)

        hooks_path = PLUGIN_ROOT / "hooks.json"
        self.assertTrue(hooks_path.is_file())
        self.assertFalse((PLUGIN_ROOT / "hooks" / "hooks.json").exists())
        hooks = json.loads(hooks_path.read_text(encoding="utf-8"))
        self.assertIn("m-methodology", hooks)
        spec = hooks["m-methodology"]
        self.assertIn("SessionStart", spec)
        self.assertIn("PostToolUse", spec)
        self.assertIn("Stop", spec)
        self.assertEqual(spec["PostToolUse"][0]["matcher"], "write_file|edit_file")

        for rel_script in ("hooks/session_start.py", "hooks/post_edit_verify.py", "hooks/stop_gate.py"):
            self.assertTrue((PLUGIN_ROOT / rel_script).is_file(), f"Missing {rel_script}")

        agents_path = PLUGIN_ROOT / "rules" / "AGENTS.md"
        self.assertTrue(agents_path.is_file())
        agents_bytes = agents_path.read_bytes()
        self.assertLess(len(agents_bytes), 3072)
        agents_text = agents_bytes.decode("utf-8")
        for needle in (
            ".intent/project.md",
            "AGREEMENT.md",
            "docs/methodology-draft.md",
            "slop == 0",
            "--double-pass",
            "Drift:",
            "Intent says:",
            "Reject or amend the intent?",
        ):
            self.assertIn(needle, agents_text)

        for skill_name in ("m-iteration", "m-formalize"):
            skill_path = PLUGIN_ROOT / "skills" / skill_name / "SKILL.md"
            self.assertTrue(skill_path.is_file(), f"Missing {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            m = re.match(r"^---\n(.*?)\n---\n", content, re.DOTALL)
            self.assertIsNotNone(m, f"Missing YAML frontmatter in {skill_path}")
            fm = m.group(1)
            self.assertIn(f"name: {skill_name}", fm)
            self.assertRegex(fm, r"(?m)^description:\s*\S+")


class HooksContractTest(unittest.TestCase):
    def setUp(self):
        hooks = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))["m-methodology"]
        self.session_cmd = hooks["SessionStart"][0]["command"]
        self.post_cmd = hooks["PostToolUse"][0]["hooks"][0]["command"]
        self.stop_cmd = hooks["Stop"][0]["command"]

    def test_session_start_injects_repo_intent_and_agreement(self):
        rc, out, err = run_hook(
            self.session_cmd,
            {"cwd": str(REPO_ROOT), "workspacePaths": [str(REPO_ROOT)], "hookEventName": "SessionStart"},
        )
        self.assertEqual(rc, 0, err)
        data = json.loads(out)
        self.assertEqual(set(data.keys()), {"injectSteps"})
        self.assertEqual(len(data["injectSteps"]), 1)
        step = data["injectSteps"][0]
        self.assertEqual(set(step.keys()), {"systemMessage"})
        self.assertEqual(set(step["systemMessage"].keys()), {"systemMessage"})
        msg = step["systemMessage"]["systemMessage"]
        self.assertIn("Determinism and quantification", msg)
        self.assertIn("Communication agreement", msg)

    def test_session_start_active_vs_closed_tasks_and_empty_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d)
            sub = ws / "sub" / "nested"
            sub.mkdir(parents=True)
            intent_dir = ws / ".intent"
            intent_dir.mkdir()
            (intent_dir / "project.md").write_text("---\nkind: project\nslug: demo\n---\nProject Goal\n", encoding="utf-8")
            (intent_dir / "active-task.md").write_text(
                "---\nkind: task\nstatus: active\nslug: t1\n---\nActive Task Body\n", encoding="utf-8"
            )
            (intent_dir / "closed-task.md").write_text(
                "---\nkind: task\nstatus: closed\nslug: t2\n---\nClosed Task Body\n", encoding="utf-8"
            )
            (ws / "AGREEMENT.md").write_text("# Demo Agreement\nRules here.\n", encoding="utf-8")

            rc, out, err = run_hook(
                self.session_cmd,
                {"cwd": str(sub), "workspacePaths": [str(ws)], "hookEventName": "SessionStart"},
            )
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            msg = data["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Project Goal", msg)
            self.assertIn("Active Task Body", msg)
            self.assertIn("Demo Agreement", msg)
            self.assertNotIn("Closed Task Body", msg)

        with tempfile.TemporaryDirectory() as empty:
            rc, out, err = run_hook(
                self.session_cmd,
                {"cwd": empty, "workspacePaths": [empty], "hookEventName": "SessionStart"},
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {})

    def test_post_tool_use_hook_cases(self):
        with tempfile.TemporaryDirectory() as d:
            ws = make_workspace(Path(d))

            # 1. Unrelated file -> {}
            rc, out, err = run_hook(
                self.post_cmd,
                {
                    "toolCall": {"id": "1", "name": "write_file", "args": {"Path": str(ws / "README.md")}},
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {})

            # 2. Clean methodology edit -> {}
            rc, out, err = run_hook(
                self.post_cmd,
                {
                    "toolCall": {"id": "2", "name": "edit_file", "args": {"Path": str(ws / "docs" / "methodology-draft.md")}},
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {})

            # 3. Broken draft (vague word) -> strict {"overwriteResult": "..."}
            broken_doc = CLEAN_DOC.replace("Every [[task]] has an [[owner]].", "Every [[task]] usually has an [[owner]].")
            (ws / "docs" / "methodology-draft.md").write_text(broken_doc, encoding="utf-8")
            rc, out, err = run_hook(
                self.post_cmd,
                {
                    "toolCall": {"id": "3", "name": "edit_file", "args": {"Path": str(ws / "docs" / "methodology-draft.md")}},
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            res = json.loads(out)
            self.assertEqual(set(res.keys()), {"overwriteResult"})
            notice = res["overwriteResult"]
            self.assertIn("docs/methodology-draft.md", notice)
            self.assertIn("slop=2", notice)  # vague 'usually' + stale DOC.1 hash
            self.assertIn("sharpness", notice)
            self.assertIn("verify_rc.py", notice)

            # 4. Clean draft restored, stale formalization hash -> strict {"overwriteResult": "..."}
            (ws / "docs" / "methodology-draft.md").write_text(CLEAN_DOC, encoding="utf-8")
            formal = json.loads((ws / "docs" / "formalization.json").read_text(encoding="utf-8"))
            formal["elements"]["DOC.1"]["source_hash"] = "0000000000000000"
            (ws / "docs" / "formalization.json").write_text(json.dumps(formal), encoding="utf-8")
            rc, out, err = run_hook(
                self.post_cmd,
                {
                    "toolCall": {"id": "4", "name": "write_file", "args": {"Path": str(ws / "docs" / "formalization.json")}},
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            res2 = json.loads(out)
            self.assertEqual(set(res2.keys()), {"overwriteResult"})
            self.assertIn("completeness", res2["overwriteResult"])
            self.assertIn("--print-hashes", res2["overwriteResult"])

    def test_stop_gate_hook_cases(self):
        with tempfile.TemporaryDirectory() as d:
            ws = make_workspace(Path(d))

            # 1. Clean workspace -> allow
            rc, out, err = run_hook(
                self.stop_cmd,
                {
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "fullyIdle": True,
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {"decision": "allow"})

            # 2. Dirty workspace + NO_TOOL_CALL + continuationActive False -> continue
            broken_doc = CLEAN_DOC.replace("Every [[task]] has an [[owner]].", "Every [[task]] usually has an [[owner]].")
            (ws / "docs" / "methodology-draft.md").write_text(broken_doc, encoding="utf-8")
            rc, out, err = run_hook(
                self.stop_cmd,
                {
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "fullyIdle": True,
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            res = json.loads(out)
            self.assertEqual(set(res.keys()), {"decision", "reason"})
            self.assertEqual(res["decision"], "continue")
            self.assertIn("slop=2", res["reason"])
            self.assertIn("intolerable", res["reason"])

            # 3. Loop guard: continuationActive True -> allow even when dirty
            rc, out, err = run_hook(
                self.stop_cmd,
                {
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": True,
                    "fullyIdle": True,
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {"decision": "allow"})

            # 4. Cancellation guard: USER_CANCELED -> allow even when dirty
            rc, out, err = run_hook(
                self.stop_cmd,
                {
                    "terminationReason": "USER_CANCELED",
                    "continuationActive": False,
                    "fullyIdle": True,
                    "cwd": str(ws),
                    "workspacePaths": [str(ws)],
                },
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {"decision": "allow"})

        # 5. Workspace without tools/verify_rc.py -> allow
        with tempfile.TemporaryDirectory() as d_no_tool:
            ws_no_tool = make_workspace(
                Path(d_no_tool),
                doc_text=CLEAN_DOC.replace("usually", "usually") + "\nusually\n",
                link_verify_rc=False,
            )
            rc, out, err = run_hook(
                self.stop_cmd,
                {
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "cwd": str(ws_no_tool),
                    "workspacePaths": [str(ws_no_tool)],
                },
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out), {"decision": "allow"})


class VerifyRcCLITest(unittest.TestCase):
    def test_fast_json_and_print_hashes_on_repo_root(self):
        t0 = time.monotonic()
        rc, out, err = run_verify_cli("--fast", "--json")
        elapsed = time.monotonic() - t0
        self.assertEqual(rc, 0, err)
        self.assertLess(elapsed, 1.0)
        data = json.loads(out)
        self.assertEqual(data["mode"], "fast")
        self.assertEqual(data["double_pass"], False)
        self.assertIsNone(data["repeatable"])
        self.assertEqual(data["slop"], 0)
        self.assertEqual(data["verifiability_share"], 1.0)
        self.assertEqual(data["checks"], {"measure": "pass", "logic": "fast", "tests": "skipped"})
        self.assertEqual(
            data["diagnosis"],
            {
                "scope": {"defect_count": 0, "affected_elements": []},
                "severity": "none",
                "urgency": "none",
                "tolerability": "tolerable",
                "location": "none",
                "recommended_response": "accept",
            },
        )

        # In-process fast check completes well under 100ms
        t_in0 = time.monotonic()
        in_res, in_rc = verify_rc.run_suite(REPO_ROOT, mode="fast", double_pass=False, with_tests=False)
        t_in_ms = (time.monotonic() - t_in0) * 1000
        self.assertEqual(in_rc, 0)
        self.assertEqual(in_res["slop"], 0)
        self.assertLess(t_in_ms, 100.0, f"In-process --fast took {t_in_ms:.1f}ms")

        # --print-hashes matches docs/formalization.json exactly
        rc_h, out_h, err_h = run_verify_cli("--print-hashes")
        self.assertEqual(rc_h, 0, err_h)
        hashes = json.loads(out_h)
        formal = json.loads((REPO_ROOT / "docs" / "formalization.json").read_text(encoding="utf-8"))["elements"]
        self.assertEqual(hashes, {eid: entry["source_hash"] for eid, entry in formal.items()})

    def test_print_hashes_excludes_questions(self):
        with tempfile.TemporaryDirectory() as d:
            ws = make_workspace(Path(d))
            rc, out, err = run_verify_cli("--print-hashes", "--root", str(ws))
            self.assertEqual(rc, 0, err)
            hashes = json.loads(out)
            self.assertEqual(set(hashes.keys()), {"GLO.1", "GLO.2", "DOC.1", "DOC.2"})
            self.assertNotIn("DOC.3", hashes)

    def test_double_pass_and_with_tests_including_flaky_and_fail(self):
        with tempfile.TemporaryDirectory() as d:
            ws = make_workspace(Path(d))
            tests_dir = ws / "tests"
            tests_dir.mkdir()
            (tests_dir / "test_ok.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1, 1)\n",
                encoding="utf-8",
            )
            rc, out, err = run_verify_cli("--full", "--double-pass", "--with-tests", "--json", "--root", str(ws))
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertEqual(data["mode"], "full")
            self.assertTrue(data["double_pass"])
            self.assertTrue(data["repeatable"])
            self.assertEqual(data["verifiability_share"], 1.0)
            self.assertEqual(data["checks"], {"measure": "pass", "logic": "pass", "tests": "pass"})
            self.assertEqual(data["diagnosis"]["tolerability"], "tolerable")
            self.assertEqual(data["diagnosis"]["recommended_response"], "accept")

            # Failing test -> critical / immediate / intolerable / quality / correct
            (tests_dir / "test_ok.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_fail(self): self.assertEqual(1, 2)\n",
                encoding="utf-8",
            )
            rc_f, out_f, _ = run_verify_cli("--fast", "--double-pass", "--with-tests", "--json", "--root", str(ws))
            self.assertEqual(rc_f, 1)
            df = json.loads(out_f)
            self.assertTrue(df["repeatable"])
            self.assertEqual(df["checks"]["tests"], "fail")
            self.assertEqual(df["diagnosis"]["severity"], "critical")
            self.assertEqual(df["diagnosis"]["urgency"], "immediate")
            self.assertEqual(df["diagnosis"]["tolerability"], "intolerable")
            self.assertEqual(df["diagnosis"]["location"], "quality")
            self.assertEqual(df["diagnosis"]["recommended_response"], "correct")

            # Flaky test (passes pass 1, fails pass 2) -> repeatable False -> critical / quality / intolerable
            marker = ws / "flaky.marker"
            (tests_dir / "test_ok.py").write_text(
                f"import unittest\nfrom pathlib import Path\nclass T(unittest.TestCase):\n"
                f"    def test_flaky(self):\n"
                f"        m = Path({repr(str(marker))})\n"
                f"        if not m.exists():\n"
                f"            m.write_text('1')\n"
                f"        else:\n"
                f"            self.fail('flaked on second pass')\n",
                encoding="utf-8",
            )
            rc_flaky, out_flaky, _ = run_verify_cli("--fast", "--double-pass", "--with-tests", "--json", "--root", str(ws))
            self.assertEqual(rc_flaky, 1)
            dfl = json.loads(out_flaky)
            self.assertFalse(dfl["repeatable"])
            self.assertLess(dfl["verifiability_share"], 1.0)
            self.assertEqual(dfl["diagnosis"]["severity"], "critical")
            self.assertEqual(dfl["diagnosis"]["urgency"], "immediate")
            self.assertEqual(dfl["diagnosis"]["tolerability"], "intolerable")
            self.assertEqual(dfl["diagnosis"]["location"], "quality")
            self.assertEqual(dfl["diagnosis"]["recommended_response"], "correct")

    def test_graded_diagnosis_classifications(self):
        # 1. Medium: vague word (sharpness) + fresh hashes
        with tempfile.TemporaryDirectory() as d:
            vague_doc = CLEAN_DOC.replace("Every [[task]] has an [[owner]].", "Every [[task]] usually has an [[owner]].")
            ws = make_workspace(Path(d), doc_text=vague_doc)
            rc, out, err = run_verify_cli("--full", "--json", "--root", str(ws))
            self.assertEqual(rc, 1, err)
            data = json.loads(out)
            self.assertEqual(data["totals"]["sharpness"], 1)
            self.assertEqual(data["diagnosis"]["severity"], "medium")
            self.assertEqual(data["diagnosis"]["urgency"], "immediate")
            self.assertEqual(data["diagnosis"]["tolerability"], "intolerable")
            self.assertEqual(data["diagnosis"]["location"], "task")
            self.assertEqual(data["diagnosis"]["recommended_response"], "correct")
            self.assertEqual(data["diagnosis"]["scope"]["affected_elements"], ["DOC.1"])

        # 2. High: untraceable fit (and truthfulness)
        with tempfile.TemporaryDirectory() as d:
            untraceable_doc = CLEAN_DOC.replace("{kind: rule; derives: INTENT}", "{kind: rule; derives: MISSING}")
            ws = make_workspace(Path(d), doc_text=untraceable_doc)
            rc, out, err = run_verify_cli("--fast", "--json", "--root", str(ws))
            self.assertEqual(rc, 1, err)
            data = json.loads(out)
            self.assertGreater(data["totals"]["fit"], 0)
            self.assertEqual(data["diagnosis"]["severity"], "high")
            self.assertEqual(data["diagnosis"]["tolerability"], "intolerable")
            self.assertEqual(data["diagnosis"]["location"], "task")
            self.assertEqual(data["diagnosis"]["recommended_response"], "correct")

        # 3. High: truthfulness (claim without evidence) and malformed form
        with tempfile.TemporaryDirectory() as d:
            claim_doc = CLEAN_DOC.replace("{kind: claim; derives: DOC.1; evidence: audit.log}", "{kind: claim; derives: DOC.1}")
            ws = make_workspace(Path(d), doc_text=claim_doc)
            rc, out, err = run_verify_cli("--fast", "--json", "--root", str(ws))
            self.assertEqual(rc, 1, err)
            data = json.loads(out)
            self.assertEqual(data["totals"]["truthfulness"], 1)
            self.assertEqual(data["diagnosis"]["severity"], "high")

        with tempfile.TemporaryDirectory() as d:
            ws = make_workspace(Path(d))
            formal = json.loads((ws / "docs" / "formalization.json").read_text(encoding="utf-8"))
            formal["elements"]["DOC.1"]["axioms"] = [["UnknownAxiom", "A", "B"]]
            (ws / "docs" / "formalization.json").write_text(json.dumps(formal), encoding="utf-8")
            rc, out, err = run_verify_cli("--fast", "--json", "--root", str(ws))
            self.assertEqual(rc, 1, err)
            data = json.loads(out)
            self.assertEqual(data["totals"]["form"], 1)
            self.assertEqual(data["checks"]["logic"], "fail")
            self.assertEqual(data["diagnosis"]["severity"], "high")
            self.assertEqual(data["diagnosis"]["location"], "task")

        # 4. Critical: logical MUS in --full
        with tempfile.TemporaryDirectory() as d:
            contradictory_doc = """# Spec

[DOC.1] {kind: rule; derives: INTENT}
Every [[task]] with an [[owner]] is active.

[DOC.2] {kind: rule; derives: INTENT}
No [[task]] is active.
"""
            axioms = {
                "GLO.1": [["SubClassOf", "Task", "WorkUnit"]],
                "GLO.2": [["SubClassOf", "Owner", "Person"]],
                "DOC.1": [["SubClassOf", "Task", "Active"]],
                "DOC.2": [["SubClassOf", "Task", ["Not", "Active"]]],
            }
            ws = make_workspace(Path(d), doc_text=contradictory_doc, axioms_by_id=axioms)
            rc, out, err = run_verify_cli("--full", "--json", "--root", str(ws))
            self.assertEqual(rc, 1, err)
            data = json.loads(out)
            self.assertEqual(data["totals"]["fit"], 1)
            self.assertEqual(data["checks"]["measure"], "pass")
            self.assertEqual(data["checks"]["logic"], "fail")
            self.assertEqual(data["diagnosis"]["severity"], "critical")
            self.assertEqual(data["diagnosis"]["urgency"], "immediate")
            self.assertEqual(data["diagnosis"]["tolerability"], "intolerable")
            self.assertEqual(data["diagnosis"]["location"], "task")
            self.assertEqual(data["diagnosis"]["recommended_response"], "correct")
            self.assertEqual(data["diagnosis"]["scope"]["affected_elements"], ["DOC.1", "DOC.2"])


if __name__ == "__main__":
    unittest.main()
