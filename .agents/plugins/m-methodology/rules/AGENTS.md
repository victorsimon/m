# m-methodology Rules

Always-on index for developing and applying the task-resolution methodology.

## Core Principles

1. **Intent Priority (`STR.3`, `INT.6`)**: Stored intent governs all work and overrides local convenience. Check alignment transitively up to [.intent/project.md](../../../../.intent/project.md) and any `status: active` task intents in `.intent/*.md`. Never modify an intent silently.
2. **Communication Agreement (`STR.2`, `COM.2`–`COM.6`)**: Follow [AGREEMENT.md](../../../../AGREEMENT.md) — conversation in Spanish, documents in English; new terms go into [docs/glossary.md](../../../../docs/glossary.md) in definition order; agent proposals carry `status: proposal` until merged into `main`; one topic per iteration; closure bumps the draft version and appends to [CHANGELOG.md](../../../../CHANGELOG.md).
3. **Zero Slop (`SLP.10`, `SLP.30`)**: `slop == 0` across all seven figures (`form`, `fit`, `economy`, `completeness`, `order`, `sharpness`, `truthfulness`). Every declarative element (`definition`, `rule`, `claim`) must be formalised in `ALC` in [docs/formalization.json](../../../../docs/formalization.json) with a fresh `SLP.11` `source_hash`, zero minimal unsatisfiable subsets (`fit`), and zero independent redundancy (`economy`).
4. **Entry, Graded Diagnosis & Repeatability (`QUA.3`, `QUA.5`, `QUA.8`, `QUA.9`)**:
   - Ordinary iterations start or resume only from a state that passes every verification (`tolerability: "tolerable"`, exit `0`).
   - Repair iterations may start from an uncertified state solely to repair or replace the failing verification.
   - Verify before delivery and closure with:
     `python3 tools/verify_rc.py --full --double-pass --with-tests`
     requiring `repeatable: true`, `verifiability_share: 1.0`, `recommended_response: "accept"`, and exit code `0`.
5. **3-Line Drift Protocol (`AGREEMENT.md`, `work-intent`)**: If work contradicts stored intent or criteria, stop immediately and report verbatim:
   ```text
   Drift: <observable fact>
   Intent says: <quoted criterion>
   Reject or amend the intent?
   ```

## Key Artefacts & Skills

- Intent & Agreement: [.intent/project.md](../../../../.intent/project.md) · [AGREEMENT.md](../../../../AGREEMENT.md) · [CHANGELOG.md](../../../../CHANGELOG.md)
- Specification & Logic: [docs/glossary.md](../../../../docs/glossary.md) · [docs/methodology-draft.md](../../../../docs/methodology-draft.md) · [docs/formalization.json](../../../../docs/formalization.json)
- Verifier CLI: [tools/verify_rc.py](../../../../tools/verify_rc.py) (`--fast`, `--full`, `--double-pass`, `--with-tests`, `--print-hashes`)
- Bundled Skills: `m-iteration` (iteration lifecycle runbook), `m-formalize` (ALC formalisation & hash updates)
