#!/usr/bin/env python3
"""Resolve which merged pull request authorizes an acceptance cleanup."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path


DOCS = ("docs/glossary.md", "docs/methodology-draft.md")
SHA = re.compile(r"[0-9a-f]{40}")
PR_NUMBER = re.compile(r"[1-9][0-9]{0,15}")


def merged_on_main(pr, repo, merge):
    return (
        bool(pr.get("merged_at"))
        and pr.get("merge_commit_sha") == merge
        and pr["base"]["ref"] == "main"
        and pr["base"]["repo"]["full_name"] == repo
    )


def github(endpoint, paginate=False):
    args = ["gh", "api", endpoint]
    if paginate:
        args += ["--paginate", "--slurp"]
    data = json.loads(subprocess.check_output(args, text=True, timeout=30))
    return [pr for page in data for pr in page] if paginate else data


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE, text=True, timeout=30).stdout


def acceptance_pr(event, payload, repo, head, *, api=github, run_git=git):
    if not SHA.fullmatch(head) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid repository or checkout SHA")
    if run_git("rev-parse", "HEAD").strip() != head:
        raise ValueError("Checkout does not match the workflow SHA")

    if event == "push":
        if payload["ref"] != "refs/heads/main" or payload["after"] != head:
            raise ValueError("Expected a push to main at the workflow SHA")
        if payload["forced"] or payload["created"] or payload["deleted"]:
            return None
        prs = api(f"repos/{repo}/commits/{head}/pulls", paginate=True)
        matches = [pr["number"] for pr in prs if merged_on_main(pr, repo, head)]
        if len(matches) > 1:
            raise ValueError("More than one merged pull request matches this SHA")
        return matches[0] if matches else None

    if event != "workflow_dispatch":
        raise ValueError("Unsupported acceptance event")
    inputs = payload["inputs"]
    number, merge = inputs["pr_number"], inputs["merge_sha"]
    if not PR_NUMBER.fullmatch(number) or not SHA.fullmatch(merge) or inputs["expected_main"] != head:
        raise ValueError("Recovery requires a PR number, its merge SHA, and the exact main checkout SHA")
    pr = api(f"repos/{repo}/pulls/{number}")
    if not merged_on_main(pr, repo, merge) or pr["number"] != int(number):
        raise ValueError("PR was not merged into this repository's main at the expected SHA")
    run_git("merge-base", "--is-ancestor", merge, head)
    if run_git("diff", "--name-only", "--no-renames", "--no-ext-diff", "--no-textconv", merge, head, "--", *DOCS):
        raise ValueError("Draft or glossary has changed since that merge; no recovery performed")
    return int(number)


def main():
    if os.environ["GITHUB_REF"] != "refs/heads/main":
        sys.exit("Acceptance runs only on main")
    payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    number = acceptance_pr(os.environ["GITHUB_EVENT_NAME"], payload, os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_SHA"])
    if number is None:
        print("::warning::No exact merged PR authorized cleanup for this push; no files changed.")
        return
    if not PR_NUMBER.fullmatch(str(number)):
        raise ValueError("Invalid resolved PR number")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        print(f"pr_number={number}", file=out)


if __name__ == "__main__":
    main()
