---
name: m-formalize
description: >-
  Workflow for formalising declarative methodology elements (definition, rule,
  claim) in Description Logic ALC inside docs/formalization.json, computing
  SLP.11 source_hash values via verify_rc.py --print-hashes, and verifying zero
  MUS and zero economy violations. Use whenever editing docs/glossary.md,
  docs/methodology-draft.md, or docs/formalization.json.
---

# m-formalize — ALC Formalisation & Hash Refresh

Follow `SLP.11`, `SLP.30`, and [logic-spec.md](../../../../calibration/logic-spec.md) whenever declarative elements in `docs/glossary.md` or `docs/methodology-draft.md` are added or edited.

## 1. Compute Exact `SLP.11` Source Hashes

Run:
```bash
python3 tools/verify_rc.py --print-hashes
```
- This emits a JSON map of every declarative element ID (`definition`, `rule`, `claim`) to its 16-char SHA-256 `source_hash`. `question` elements are excluded.
- Modifying a glossary definition updates the `source_hash` of **both** that definition and every element referencing its `[[term]]`.

## 2. Author $\mathcal{ALC}$ Axioms in `docs/formalization.json`

Each entry under `"elements"` requires `{"source_hash": "<16-hex>", "axioms": [...]}` (non-empty list):

- **Concepts**: `"Top"`, `"Bot"`, atomic `"Name"` (never `_w_...`), `["Not", C]`, `["And", C1, C2, ...]`, `["Or", C1, C2, ...]`, `["Some", role, C]`, `["All", role, C]`.
- **Axioms**:
  - `["SubClassOf", C, D]`
  - `["EquivalentClasses", C, D]`
  - `["DisjointClasses", C1, C2, ...]`
  - `["ClassAssertion", C, ind]`
  - `["RoleAssertion", role, ind1, ind2]`
  - `["DifferentIndividuals", ind1, ind2, ...]`

Authoring rules to avoid logical slop:
- **No MUS (`fit`)**: Under witnessed concept coherence, every atomic concept `A` is implicitly witnessed (`A(_w_A)`), so axioms making an atomic concept unsatisfiable (e.g., `SubClassOf(A, Bot)` or contradicting rules) trigger an MUS.
- **No redundancy (`economy`)**: Each element `e` must assert at least one axiom not already entailed by $\Sigma' \setminus \{e\}$. Avoid tautologies (`SubClassOf(A, Top)`) and duplicate axioms across elements.

## 3. Fast Freshness & Syntax Check (<100ms)

```bash
python3 tools/verify_rc.py --fast --json
```
Confirm `"slop": 0`, `"checks": {"measure": "pass", "logic": "fast", ...}`, and exit code `0`.

## 4. Full $\mathcal{ALC}$ Verification

```bash
python3 tools/verify_rc.py --full --double-pass --json
```
Confirm `totals.fit == 0` (0 MUS), `totals.economy == 0` (0 redundant elements), `slop == 0`, `repeatable == true`, and exit code `0`.
