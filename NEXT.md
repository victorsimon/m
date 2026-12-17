# Next — state and pending decisions (2026-12-15)

State: v6 is accepted on `main` (merge of PR #2, marker cleanup 41e92eb after PRs #3 and #4). The accepted commit passed all four checks twice with identical results: mechanical slop 0; contradiction 347 compatible, 0 contradictions, referrals or incomplete, exit 0; redundancy 57 clean (27 delegated), economy 0, 0 defects, escalations or incomplete; 37 tests. Recorded judgements were reused (SLP.14); this is not a fresh re-sampling of the models.

Run the checks on any new base, twice, comparing counts, decisions, completeness and exit codes (not elapsed time or cost):
- Mechanical figures: `python3 tools/measure.py docs/glossary.md docs/methodology-draft.md`.
- Contradiction (SLP.26): `python3 tools/contradiction.py judge docs/glossary.md docs/methodology-draft.md judgements/contradiction-v5-3x.jsonl`. It exits nonzero on any contradiction, referral or incomplete pair.
- Redundancy (SLP.12, SLP.13, SLP.28): `python3 tools/verifier.py judge docs/glossary.md docs/methodology-draft.md calibration/w5/thresholds.json judgements/redundancy-v5.jsonl`. Escalations: `python3 tools/delegate.py resolve docs/glossary.md docs/methodology-draft.md judgements/redundancy-v5.jsonl`, then run the verifier again.
- Tests: `python3 -m unittest discover -s tests`.
Paid checks need `OPENROUTER_API_KEY=$(pi auth print-api-key --provider openrouter)`.

Pending user validation: none. The draft and glossary have no proposal markers.

The first assisted campaign (N=1, v6) was stopped as `failed`: the change reached `main` verified, but repairing the acceptance CI touched paths outside the campaign's authorized scope. Future campaign scopes should allow for acceptance-infrastructure failures.

## Merge acceptance automation

- `.github/workflows/accept-proposals.yml` runs on pushes to `main`. `tools/acceptance_target.py` cleans markers only when GitHub reports exactly one PR merged into `main` at the pushed commit; any other push changes nothing. It pushes the cleanup with a dedicated deploy key (`ACCEPTANCE_DEPLOY_KEY`), the only identity besides admins allowed to bypass the ruleset requiring PRs on `main`; it never checks out a PR head. Its cleanup push triggers another run, which finds no merged PR and changes nothing.
- Manual recovery (`workflow_dispatch`) takes a PR number, its merge commit and the expected `main` commit. It refuses if the draft or glossary changed after that merge.
- `tools/accept_proposals.py` removes proposal metadata from element headers and the version-heading label in `docs/methodology-draft.md` and `docs/glossary.md`. Body text and historical records, including this snapshot and `CHANGELOG.md`, remain unchanged.
- The workflow runs tests and mechanical measurement before committing. Marker removal does not alter element text or semantic judgement inputs. It does not call paid models.
- If a cleanup commit is needed and `main` has advanced after the merged commit, its push fails safely rather than overwriting later changes; resolve against the new branch state before accepting additional markers. When the merged snapshot has no markers to remove, the job succeeds without pushing.
- History: it ran for PR #1. For PR #2 `pull_request_target` was blocked by GitHub before any job started and could not be retried. For PR #3 the push-based run passed its checks but `GITHUB_TOKEN` could not bypass the PR rule. From PR #4 it pushes with the dedicated deploy key and succeeded (cleanup 41e92eb, which also accepted v6).
- Every deploy key, including the local `~/.ssh/pi` key, is a ruleset bypass actor and can push directly to `main`.

Also open:
- `workflow_agent` could not load `@earendil-works/pi-coding-agent` in this environment. Clean-context recommendation and review used separate ephemeral Pi CLI processes with only read-only tools and no extensions, MCP, skills or conversation history.
- Evidence is small: 8 reserved contradiction cases, one run each, without definitions (SLP.27); delegate calibrated in-sample (SLP.29). The C05 label is debatable.
- The contradiction judge varied between compatible and refer in 4 of 27 repeated pairs; the three-run unanimity rule mitigates it but does not remove it.
- Z3 (formal route) runs from /tmp/m-z3, outside the repository.
- `INTENT` and `AGREEMENT` are roots written in prose and are not measured.
- The hold-out corpus at `~/personal/dev/m-holdout/` belongs to the rejected v2 evaluator and is stale.
