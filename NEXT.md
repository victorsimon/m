# Next — Release Candidate state (2026-12-18)

State: **Release Candidate (`v9`, `status: proposal`)** on branch `proposal/rc` (branched from accepted `main` `41e92eb` / `v6`). Every verification defined so far passes twice with byte-identical outputs and exit code `0`.

## Scope delivered in `proposal/rc`

1. **Intent & governance**:
   - `.intent/project.md` moved from `.hermes/intent/project.md` and amended with user approval (2026-12-18) to cover implementation in agent ecosystems such as Pi or Antigravity.
   - Full RC delegation recorded in `AGREEMENT.md`; all new draft elements (`SLP.30`–`SLP.31`, `INT.6`, `TSK.7`–`TSK.8`, `QUA.7`–`QUA.9`, `PLT.1`–`PLT.2`) and the `v9` version heading carry `status: proposal` until merged into `main`.
2. **Level 2 (`v7`) — Decidable Logic Verification (`SLP.11`, `SLP.16`–`SLP.20`, `SLP.30`–`SLP.31`)**:
   - Isolated `autoresearch` evaluation across 4 unseen corpora (`clean`, `seeded`, `holdout`, 130-element `scale`); log in `calibration/logic-autoresearch.jsonl`, public spec in `calibration/logic-spec.md`.
   - Winner: `tools/logic_verifier.py` (`alc-compact-v2`, 376 non-blank lines, pure Python 3.9+ stdlib, 0 error across all 4 corpora, byte-identical on 2 runs).
   - Full $\mathcal{ALC}$ formalisation of all declarative glossary and draft elements in `docs/formalization.json` with SHA-256 freshness hashes (`SLP.11`).
3. **Level 1 (`v8`) — Methodology Refinement (`INT.6`, `TSK.7`–`TSK.8`, `QUA.7`–`QUA.9`)**:
   - All four open questions (`OPN.1`–`OPN.4`) resolved into 6 atomic, formalised rules without adding glossary bloat or altering validated rules; section `Open questions` retired.
4. **Level 3 (`v9`) — Antigravity Pilot Implementation (`PLT.1`–`PLT.2`)**:
   - Native Antigravity plugin at `.agents/plugins/m-methodology/` (`plugin.json`, `hooks.json`, `rules/AGENTS.md`, `hooks/session_start.py`, `hooks/post_edit_verify.py`, `hooks/stop_gate.py`, `skills/m-iteration/SKILL.md`, `skills/m-formalize/SKILL.md`).
   - Unified graded `Diagnosis` & repeatability CLI at `tools/verify_rc.py`.
   - Post-merge CI (`.github/workflows/accept-proposals.yml`) extended to run `tools/logic_verifier.py` in addition to `unittest` and `tools/measure.py`.

## Verification commands (zero external dependencies, zero API cost)

- Unified double-pass RC certification (recommended):
  `python3 tools/verify_rc.py --full --double-pass --with-tests --json`
- Individual checks:
  - Mechanical figures: `python3 tools/measure.py docs/glossary.md docs/methodology-draft.md` → slop 0.
  - Decidable logic (`ALC`, `SLP.30`): `python3 tools/logic_verifier.py docs/glossary.md docs/methodology-draft.md docs/formalization.json` → slop 0 (0 MUS, 0 redundant, 0 stale).
  - Tests: `python3 -m unittest discover -s tests` → 66 tests OK.

## Pending user validation

- Opening and merging the PR from `proposal/rc` into `main` validates all `status: proposal` elements (`SLP.30`–`SLP.31`, `INT.6`, `TSK.7`–`TSK.8`, `QUA.7`–`QUA.9`, `PLT.1`–`PLT.2`) and the `v9` version label; `.github/workflows/accept-proposals.yml` will strip proposal markers in a verified follow-up commit without invalidating any `docs/formalization.json` `source_hash`.
- Legacy LLM/statistical verification tools (`tools/verifier.py`, `tools/contradiction.py`, `tools/delegate.py`) remain in the repository for domains where no decidable logic has yet been chosen (`SLP.12`–`SLP.14`, `SLP.26`–`SLP.29`).
- `INTENT` and `AGREEMENT` remain roots written in prose and are not mechanically measured.
- Implementation of the sibling Pi ecosystem adapter remains open for post-RC iterations.
