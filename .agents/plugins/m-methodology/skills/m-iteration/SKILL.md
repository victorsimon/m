---
name: m-iteration
description: >-
  Runbook for executing an m methodology iteration end-to-end: entry verification,
  scoped edits, ALC formalisation, double-pass verification, clean-context review,
  and iteration closure. Use when starting, executing, reviewing, or closing any
  methodology or repository iteration.
---

# m-iteration — Iteration Lifecycle Runbook

Follow this sequence for every iteration under [project intent](../../../../.intent/project.md) and [AGREEMENT.md](../../../../AGREEMENT.md).

## 1. Entry Check

1. Read `.intent/project.md`, any active task intents in `.intent/*.md` (`status: active`), and `AGREEMENT.md`.
2. Run full double-pass verification on the baseline state:
   ```bash
   python3 tools/verify_rc.py --full --double-pass --with-tests --json
   ```
3. Require `slop == 0`, `repeatable == true`, `diagnosis.tolerability == "tolerable"`, and exit code `0`.
   - If verification fails, only a **repair iteration** solely to repair or replace that verification is allowed; do not declare the starting state impeccable.
4. If the requested work contradicts stored intent, stop and emit the three-line drift report (`Drift:` / `Intent says:` / `Reject or amend the intent?`).

## 2. Scoped Work

1. Keep one topic per iteration. Communicate with the user in Spanish; write repository artefacts in English.
2. Add new concepts to `docs/glossary.md` in dependency order (`SLP.8`), mark every term use in `[[...]]` (`SLP.7`), keep literals in backticks (`SLP.22`), and cite `evidence` on every `claim` (`SLP.6`, `SLP.9`).
3. Mark new or modified agent contributions with `status: proposal` until accepted by PR merge into `main`.
4. Formalise all new or modified declarative elements in `docs/formalization.json` using the `m-formalize` skill.

## 3. Double-Pass Verification

1. Run the unified verification suite twice deterministically:
   ```bash
   python3 tools/verify_rc.py --full --double-pass --with-tests --json
   ```
2. Confirm:
   - `slop == 0` (`totals` all `0`)
   - `repeatable == true`
   - `verifiability_share == 1.0`
   - `diagnosis.tolerability == "tolerable"` and `diagnosis.recommended_response == "accept"`
   - `checks.measure == "pass"`, `checks.logic == "pass"`, `checks.tests == "pass"`
   - exit code `0`

## 4. Clean-Context Review (`QUA.8`, `AGREEMENT.md`)

1. Run an independent clean-context review (e.g. a separate read-only subagent with no shared scratch state) covering:
   - Transitive alignment with `.intent/project.md` and active task intents (`INT.6`).
   - Product quality (artefacts pass all seven figures and logical verification) and process quality (`AGREEMENT.md` rules, execution record, double-pass verification under `QUA.8`).
2. Resolve every defect or drift before closure.

## 5. Closure

1. Bump the draft heading version (`vN` → `v(N+1) (status: proposal)`) in `docs/methodology-draft.md`.
2. Append a dated entry to `CHANGELOG.md` summarizing the iteration, element counts, exact verification totals, and observed test count.
3. Re-run `python3 tools/verify_rc.py --full --double-pass --with-tests` after the final edit before opening or updating the PR (`accept-proposals.yml` clears `status: proposal` upon PR merge into `main`).
