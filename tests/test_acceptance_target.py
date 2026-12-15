import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from acceptance_target import acceptance_pr  # noqa: E402


REPO = "victorsimon/m"
HEAD = "a" * 40


def merged_pr(sha=HEAD, ref="main", repo=REPO, merged=True, number=2):
    return {"number": number, "merged_at": "2026-12-15T08:27:42Z" if merged else None,
            "merge_commit_sha": sha, "base": {"ref": ref, "repo": {"full_name": repo}}}


def push(**overrides):
    return {"ref": "refs/heads/main", "after": HEAD, "forced": False, "created": False, "deleted": False, **overrides}


class AcceptanceTargetTest(unittest.TestCase):
    def test_push_resolves_only_the_exact_merged_pr(self):
        api = Mock(return_value=[merged_pr(merged=False), merged_pr(sha="b" * 40), merged_pr(ref="other"),
                                 merged_pr(repo="fork/m"), merged_pr()])
        result = acceptance_pr("push", push(), REPO, HEAD, api=api, run_git=Mock(return_value=HEAD))
        self.assertEqual(result, 2)
        api.assert_called_once_with(f"repos/{REPO}/commits/{HEAD}/pulls", paginate=True)

    def test_no_pr_and_non_normal_pushes_do_not_authorize_cleanup(self):
        api = Mock(return_value=[])
        run_git = Mock(return_value=HEAD)
        self.assertIsNone(acceptance_pr("push", push(), REPO, HEAD, api=api, run_git=run_git))
        api.reset_mock()
        for field in ("forced", "created", "deleted"):
            with self.subTest(field=field):
                self.assertIsNone(acceptance_pr("push", push(**{field: True}), REPO, HEAD, api=api, run_git=run_git))
        api.assert_not_called()

    def test_ambiguous_merge_and_wrong_checkout_are_rejected(self):
        api = Mock(return_value=[merged_pr(), merged_pr(number=3)])
        with self.assertRaisesRegex(ValueError, "More than one"):
            acceptance_pr("push", push(), REPO, HEAD, api=api, run_git=Mock(return_value=HEAD))
        api.reset_mock()
        with self.assertRaisesRegex(ValueError, "Checkout does not match"):
            acceptance_pr("push", push(), REPO, HEAD, api=api, run_git=Mock(return_value="c" * 40))
        api.assert_not_called()

    def test_recovery_requires_exact_main_and_merge(self):
        merge = "b" * 40
        api = Mock(return_value=merged_pr(sha=merge))
        inputs = {"pr_number": "2", "merge_sha": merge, "expected_main": HEAD}
        run_git = Mock(return_value=HEAD)
        for bad in ({"pr_number": "2;x"}, {"expected_main": merge}, {"merge_sha": "2"}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Recovery requires"):
                acceptance_pr("workflow_dispatch", {"inputs": {**inputs, **bad}}, REPO, HEAD, api=api, run_git=run_git)
        api.assert_not_called()
        with self.assertRaisesRegex(ValueError, "not merged"):
            acceptance_pr("workflow_dispatch", {"inputs": {**inputs, "merge_sha": HEAD}}, REPO, HEAD, api=api, run_git=run_git)

    def test_recovery_allows_code_changes_but_refuses_doc_changes_or_wrong_ancestry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.check_output(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                                                "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                                *args], cwd=root, text=True, stderr=subprocess.PIPE)

            def commit(path, contents):
                (root / path).write_text(contents)
                git("add", path)
                git("commit", "-qm", path)
                return git("rev-parse", "HEAD").strip()

            def recover(merge, tip):
                inputs = {"pr_number": "2", "merge_sha": merge, "expected_main": tip}
                return acceptance_pr("workflow_dispatch", {"inputs": inputs}, REPO, tip,
                                     api=Mock(return_value=merged_pr(sha=merge)), run_git=git)

            git("init", "-q")
            (root / "docs").mkdir()
            merge = commit("docs/methodology-draft.md", "# v6 (status: proposal)\n")
            tip = commit("file.txt", "CI-only repair placeholder\n")
            self.assertEqual(recover(merge, tip), 2)
            git("checkout", "--detach", merge)
            other = commit("other.txt", "different branch\n")
            with self.assertRaises(subprocess.CalledProcessError):
                recover(tip, other)
            git("checkout", "--detach", tip)
            changed = commit("docs/methodology-draft.md", "# v7\n")
            with self.assertRaisesRegex(ValueError, "has changed since that merge"):
                recover(merge, changed)


if __name__ == "__main__":
    unittest.main()
