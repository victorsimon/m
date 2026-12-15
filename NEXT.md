# Next — state and pending decisions (2026-11-26)

State: v5 is accepted. The clean accepted base is commit 090e5b3; all four entry checks passed twice on it. PR #1 was merged and its GitHub cleanup succeeded. v6 (status: proposal) is a repair iteration for the contradiction judge exit contract. Its verification and acceptance are pending: no v6 check has been run yet.

v6 proposal (pending verification):
- `tools/contradiction.py judge` exits nonzero on any contradiction, referral or incomplete pair and zero only when every pair is compatible. Diagnostics, aggregation, calibration, `--dry-run` and evidence are unchanged.
- `tests/test_contradiction.py` adds an offline regression that runs the real CLI over synthetic recorded judgements for the compatible, contradiction, referral and incomplete cases. It uses no real model and no credential; the incomplete case runs without `OPENROUTER_API_KEY`.
- `docs/methodology-draft.md` changes only its heading, to v6 (status: proposal). Element text and the glossary are unchanged.

To close v6, run the four checks and the tests, then repeat them against the same artefacts and judgement records; compare counts, decisions, completeness and exit codes (not elapsed test time or per-invocation cost). SLP.14 reuses recorded judgements; this is not an independent re-sampling of the models.
- Mechanical figures: `python3 tools/measure.py docs/glossary.md docs/methodology-draft.md`.
- Contradiction (SLP.26): `python3 tools/contradiction.py judge docs/glossary.md docs/methodology-draft.md judgements/contradiction-v5-3x.jsonl`; with the repaired contract the exit code itself is part of the result.
- Redundancy (SLP.12, SLP.13, SLP.28): `python3 tools/verifier.py judge docs/glossary.md docs/methodology-draft.md calibration/w5/thresholds.json judgements/redundancy-v5.jsonl`. Escalations: `python3 tools/delegate.py resolve docs/glossary.md docs/methodology-draft.md judgements/redundancy-v5.jsonl`, then run the verifier again to apply decisions.
- Tests: `python3 -m unittest discover -s tests`.
Paid checks need `OPENROUTER_API_KEY=$(pi auth print-api-key --provider openrouter)`.

Pending user validation: the v6 version label, until its pull request is merged. Merging the pull request into `main` accepts it, and the acceptance workflow removes the proposal marker in a follow-up commit.

## Merge acceptance automation

- `.github/workflows/accept-proposals.yml` runs on pushes to `main`. `tools/acceptance_target.py` cleans markers only when GitHub reports exactly one PR merged into `main` at the pushed commit; any other push changes nothing. It pushes the cleanup with a dedicated deploy key (`ACCEPTANCE_DEPLOY_KEY`), the only identity besides admins allowed to bypass the ruleset requiring PRs on `main`; it never checks out a PR head. Its cleanup push triggers another run, which finds no merged PR and changes nothing.
- Manual recovery (`workflow_dispatch`) takes a PR number, its merge commit and the expected `main` commit. It refuses if the draft or glossary changed after that merge.
- `tools/accept_proposals.py` removes proposal metadata from element headers and the version-heading label in `docs/methodology-draft.md` and `docs/glossary.md`. Body text and historical records, including this snapshot and `CHANGELOG.md`, remain unchanged.
- The workflow runs tests and mechanical measurement before committing. Marker removal does not alter element text or semantic judgement inputs. It does not call paid models.
- If a cleanup commit is needed and `main` has advanced after the merged commit, its push fails safely rather than overwriting later changes; resolve against the new branch state before accepting additional markers. When the merged snapshot has no markers to remove, the job succeeds without pushing.
- The workflow ran successfully on GitHub for PR #1. For PR #2 it failed before any job started: GitHub now blocks `pull_request_target` on public repositories by default, and refused a retry. The v6 marker is still present on `main`; recover it with the manual dispatch once this repair is merged. The push-based workflow ran for PR #3: it verified the merge, passed the checks and prepared the cleanup, but `GITHUB_TOKEN` cannot bypass the PR rule on `main`, so the push was rejected.

Also open:
- `workflow_agent` could not load `@earendil-works/pi-coding-agent` in this environment. Clean-context recommendation and review used separate ephemeral Pi CLI processes with only read-only tools and no extensions, MCP, skills or conversation history.
- Evidence is small: 8 reserved contradiction cases, one run each, without definitions (SLP.27); delegate calibrated in-sample (SLP.29). The C05 label is debatable.
- The contradiction judge varied between compatible and refer in 4 of 27 repeated pairs; the three-run unanimity rule mitigates it but does not remove it.
- Z3 (formal route) runs from /tmp/m-z3, outside the repository.
- `INTENT` and `AGREEMENT` are roots written in prose and are not measured.
- The hold-out corpus at `~/personal/dev/m-holdout/` belongs to the rejected v2 evaluator and is stale.
