# Decidable Logic Verifier — Candidate Specification

This document specifies the public interface, input schema, semantics, and output format for candidates compared under `SLP.11` and `SLP.16`–`SLP.20`.

## 1. CLI Interface

```text
python3 <candidate.py> <glossary.md> <doc.md> <formal.json> [--json]
```

- Uses only Python 3.9+ standard library (and `tools/measure.py` from this repository).
- Deterministic: running twice on the same inputs must produce byte-identical stdout and identical exit code.
- Exit code: `0` if and only if `slop == 0`; `1` otherwise.
- With `--json`, stdout is a single JSON object (see Section 5). Without `--json`, stdout prints human-readable lines ending with `totals\t...` (same figures as `tools/measure.py`).

## 2. Formalisation Input (`formal.json`)

```json
{
  "logic": "ALC",
  "elements": {
    "GLO.1": {
      "source_hash": "16-hex-chars",
      "axioms": [
        ["SubClassOf", "Task", "WorkUnit"]
      ]
    }
  }
}
```

### Source Hash (`SLP.11`)

For each element `e` parsed from `[glossary.md, doc.md]`, let `defs_by_term` map each glossary term name (`e["meta"]["defines"]`) to the glossary element's raw `e["text"]`. Let `uses` be the set of glossary terms referenced via `[[...]]` in `e["text"]` (matching `tools/measure.py`).

```python
payload = {
    "id": e["id"],
    "kind": e["kind"],
    "text": e["text"],
    "defs": {t: defs_by_term[t] for t in sorted(e["uses"]) if t in defs_by_term},
}
source_hash = hashlib.sha256(
    json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
).hexdigest()[:16]
```

### Formalisation Completeness & Freshness

- Every element of `kind` in `{"definition", "rule", "claim"}` is a declarative element and MUST have an entry in `formal["elements"]` with:
  1. `entry["source_hash"] == source_hash(e)` (freshness per `SLP.11`), and
  2. a non-empty list `entry["axioms"]`.
- If missing, stale (`source_hash` mismatch), or empty, emit a `completeness` violation:
  `{"figure": "completeness", "elements": [e["id"]], "detail": "missing or stale formalisation"}`.
- Elements of `kind == "question"` are not declarative assertions; they are excluded from logical evaluation (and do not require an entry in `formal["elements"]`).
- If `formal["elements"]` contains malformed syntax (invalid axiom/concept shape), emit a `form` violation:
  `{"figure": "form", "elements": [eid], "detail": "malformed formalisation"}`.

## 3. Logic Syntax ($\mathcal{ALC}$ TBox + ABox)

### Concept expressions `C`
- `"Top"` ($\top$)
- `"Bot"` ($\bot$)
- Any other non-empty string `"Name"` (atomic concept; reserved prefix `_w_` must not be used in user input)
- `["Not", C]` ($\neg C$)
- `["And", C1, C2, ...]` ($C_1 \sqcap C_2 \sqcap \dots$, at least 2 operands)
- `["Or", C1, C2, ...]` ($C_1 \sqcup C_2 \sqcup \dots$, at least 2 operands)
- `["Some", role, C]` ($\exists role.C$, where `role` is a non-empty string)
- `["All", role, C]` ($\forall role.C$, where `role` is a non-empty string)

### Axioms
- `["SubClassOf", C, D]` ($C \sqsubseteq D$)
- `["EquivalentClasses", C, D]` ($C \equiv D$)
- `["DisjointClasses", C1, C2, ...]` (pairwise $C_i \sqcap C_j \sqsubseteq \bot$ for all $i < j$, at least 2 concepts)
- `["ClassAssertion", C, ind]` ($C(ind)$)
- `["RoleAssertion", role, ind1, ind2]` ($role(ind1, ind2)$)
- `["DifferentIndividuals", ind1, ind2, ...]` (pairwise $ind_i \neq ind_j$ for all $i < j$, at least 2 individuals)

## 4. Exact Semantics (`SLP.9`, `SLP.11`)

Let $\Sigma$ be the set of declarative elements that have valid, non-empty axioms in `formal.json` (excluding malformed entries).

### Witnessed Concept Coherence
For any subset $S \subseteq \Sigma$, let $\mathcal{K}(S)$ consist of:
1. All axioms of all elements in $S$.
2. For every atomic concept $A$ (excluding `"Top"`, `"Bot"`) appearing anywhere in the axioms of $S$, a fresh reserved witness assertion `["ClassAssertion", A, "_w_" + A]`.
3. One domain-non-emptiness witness `["ClassAssertion", "Top", "_w_Top"]`.

$S$ is **unsatisfiable** iff $\mathcal{K}(S)$ has no $\mathcal{ALC}$ model.

### Minimal Unsatisfiable Subsets (`fit`)
- Find EVERY minimal unsatisfiable subset $M \subseteq \Sigma$ (i.e., $M$ is unsatisfiable and every proper subset $M' \subsetneq M$ is satisfiable).
- For each MUS $M$, emit one `fit` violation:
  `{"figure": "fit", "elements": sorted(M), "detail": "minimal unsatisfiable subset"}`.

### Independent Redundancy (`economy`)
- Let $\Sigma' = \Sigma \setminus \bigcup \{ M \mid M \text{ is an MUS of } \Sigma \}$.
- An element $e \in \Sigma'$ is **redundant** iff $\mathcal{K}(\Sigma' \setminus \{e\}) \models \alpha$ for EVERY axiom $\alpha$ of $e$:
  - `["SubClassOf", C, D]`: $\mathcal{K}(\Sigma' \setminus \{e\}) \cup \{ (C \sqcap \neg D)(\text{\_ent\_x}) \}$ is unsatisfiable (with fresh individual `_ent_x`).
  - `["EquivalentClasses", C, D]`: both `SubClassOf(C, D)` and `SubClassOf(D, C)` are entailed.
  - `["DisjointClasses", C1, ..., Ck]`: for every $i < j$, `SubClassOf(["And", Ci, Cj], "Bot")` is entailed.
  - `["ClassAssertion", C, ind]`: $\mathcal{K}(\Sigma' \setminus \{e\}) \cup \{ (\neg C)(ind) \}$ is unsatisfiable.
  - `["RoleAssertion", role, a, b]`: entailed iff `["RoleAssertion", role, a, b]` holds in every model of $\mathcal{K}(\Sigma' \setminus \{e\})$ (in $\mathcal{ALC}$ without nominals, iff `["RoleAssertion", role, a, b]` is explicitly asserted in $\mathcal{K}(\Sigma' \setminus \{e\})$).
  - `["DifferentIndividuals", a1, ..., ak]`: for every $i < j$, substituting $a_j \mapsto a_i$ throughout $\mathcal{K}(\Sigma' \setminus \{e\})$ yields an unsatisfiable KB (where `DifferentIndividuals` containing duplicate individuals is unsatisfiable).
- Each $e \in \Sigma'$ is tested independently against unchanged $\Sigma' \setminus \{e\}$.
- `economy` is the integer count of redundant elements in $\Sigma'$. `redundant` is their sorted list of element IDs.

## 5. Output Schema (`--json`)

```json
{
  "violations": [
    {"figure": "form", "elements": ["E.1"], "detail": "..."},
    {"figure": "fit", "elements": ["E.1", "E.2"], "detail": "minimal unsatisfiable subset"}
  ],
  "economy": 0,
  "redundant": [],
  "totals": {
    "form": 0,
    "fit": 0,
    "economy": 0,
    "completeness": 0,
    "order": 0,
    "sharpness": 0,
    "truthfulness": 0,
    "slop": 0
  },
  "slop": 0
}
```

- Mechanical violations from `tools/measure.py` are included in `violations` with `"elements": [where]`.
- `violations` MUST be deterministically sorted by `(figure_index, elements, detail)`.
- `totals[f]` is the count of violations with `figure == f` (and `totals["economy"] = economy`).
- `slop = sum(totals[f] for f in FIGURES)`.
