# Task-resolution methodology — v9 (status: proposal)

## 0. Purpose

[PUR.1] {kind: rule; derives: INTENT}
This methodology resolves [[tasks]] at any scale: a single agent, a system of agents, a company, a group of companies.

[PUR.2] {kind: rule; derives: PUR.1}
Scale invariance: a concept that only makes sense at one scale is redundant or badly framed.

[PUR.3] {kind: rule; derives: INTENT}
Self-application: the methodology applies to itself and to its own [[agreements]]; no part is exempt.

## 1. Structure

[STR.1] {kind: rule; derives: PUR.1}
The methodology has five parts: [[intent]] above, [[communication]] beneath, and between them [[tasks]], [[capability]] and [[quality]].

[STR.2] {kind: rule; derives: STR.1}
[[communication]] is the substrate: everything else is built on the [[agreement]].

[STR.3] {kind: rule; derives: STR.1}
[[intent]] takes priority over everything else in the work and gives everything else its meaning.

[STR.4] {kind: rule; derives: STR.1}
[[tasks]] are the problem, [[capability]] is the means to resolve it, and [[quality]] is what the work is judged against.

## 2. Communication

[COM.2] {kind: rule; derives: STR.2}
The [[agreement]] is the first thing a [[working group]] settles when it forms.

[COM.3] {kind: rule; derives: COM.2}
The [[agreement]] has six components: [[language]], [[channels]], [[format]], [[moments]], [[commitments]] and [[exceptions]].

[COM.4] {kind: rule; derives: STR.2}
Every relation of the methodology is [[communication]]:

| Relation | As [[communication]] |
|---|---|
| [[distilling]] [[intent]] | downward |
| [[verifying]] or reporting a result | upward |
| [[consulting another]] | lateral |
| written [[know-how]] | deferred in time |
| [[regulation]] | a [[judgement]] already made |

[COM.5] {kind: rule; derives: PUR.3}
The [[agreement]] is [[monitored]] and [[verified]] like any other [[artefact]]. It does not expire with time or use.

[COM.6] {kind: rule; derives: COM.5}
When the [[agreement]] fails a [[verification]], it is [[reviewed]]; when the [[review]] finds a [[defect]], the [[agreement]] is updated.

[COM.7] {kind: rule; derives: STR.2}
Properties of a [[communication]]: fidelity, shared [[language]], direction, timing (immediate or deferred) and recipient (person, agent or [[environment]]).

## 3. Intent

[INT.2] {kind: rule; derives: STR.3}
[[intent]] is set at each [[level]] and [[distilled]] from the [[level]] above. It is inherited non-strictly: the [[intent]] of each [[level]] complements the [[intent]] of the [[level]] above so as to fulfil it.

[INT.4] {kind: rule; derives: INT.2}
[[verification]] checks that a result fulfils the [[intent]] of its [[level]] and that this [[intent]] still serves the [[intent]] of the [[level]] above.

[INT.5] {kind: rule; derives: INT.2}
[[drift]] can empty the original [[intent]] of meaning.

[INT.6] {kind: rule; derives: INT.4, INT.5, QUA.5, INTENT; status: proposal}
During [[monitoring]], alignment is checked transitively against every ancestor [[intent]] up to the originating root. A change that departs from the recorded [[intent]] of a [[level]] or stops serving an ancestor [[intent]] is legitimate evolution if and only if it is explicitly agreed by the [[parties]] holding each affected [[intent]] and recorded as the updated [[intent]]; any unagreed or unrecorded departure, including [[drift]], is a [[defect]] resolved under QUA.5.

## 4. Tasks

[TSK.1] {kind: rule; derives: STR.4}
A [[task]] arises on request, out of need, or for maintenance, because the [[environment]] is alive.

[TSK.2] {kind: rule; derives: STR.4}
Organising [[tasks]] covers [[decomposition]], dependencies, prioritisation and classification.

[TSK.3] {kind: rule; derives: STR.4}
Managing [[tasks]] covers execution, [[verification]] and measurement.

[TSK.4] {kind: rule; derives: PUR.1}
[[decomposition]] is the methodology: a way of thinking for solving problems. It makes the methodology recursive: a [[task]] [[decomposes]] into [[tasks]], and each one again has its own [[intent]], [[capability]] and [[quality]].

[TSK.5] {kind: rule; derives: TSK.4, COM.2}
[[decomposing]] and delegating a [[task]] creates a new [[working group]], so at each [[level]] the [[agreement]] is inherited or renegotiated: the base ([[language]], [[channels]]) is inherited and the local parts ([[moments]], [[commitments]], [[exceptions]]) are adjusted.

[TSK.6] {kind: rule; derives: TSK.4}
[[autonomy]] is a goal of each [[task]], not a standard or a whole. Its boundary is set by the [[exceptions]] of the [[agreement]].

[TSK.7] {kind: rule; derives: TSK.6, QUA.2, QUA.6, QUA.9; status: proposal}
Verifiability enables [[autonomy]] without guaranteeing it. Higher verifiability lets an [[agreement]] grant wider [[autonomy]] (fewer [[moments]] and fewer [[exceptions]] that escalate) only when [[verification]] intercepts [[defects]] before their harm exceeds [[tolerability]] or intermediate actions remain reversible; lower verifiability requires earlier [[moments]] or more [[exceptions]] that escalate to hold the [[tolerability]] boundary of QUA.6.

[TSK.8] {kind: rule; derives: TSK.3, PUR.2, INTENT; status: proposal}
Measurement of a [[task]] covers four scale-invariant dimensions: conformance (fulfilment of [[intent]], [[defect]] counts and [[diagnosis]]), time (duration, latency and throughput), resource ([[capability]] consumed) and coordination ([[communication]] fidelity, [[drift]] and rate of [[exceptions]] or escalations).

## 5. Capability

[CAP.1] {kind: rule; derives: STR.4}
[[capability]] is intrinsic to the [[executor]] or extrinsic to it.

[CAP.2] {kind: rule; derives: CAP.1}
Intrinsic [[capability]] comprises [[power]], [[speed]] and [[context management]].

[CAP.3] {kind: rule; derives: CAP.1}
Extrinsic [[capability]] is the [[capability]] that [[know-how]] other than normative [[know-how]] provides. Analogy: a person is the model; documents and courses are that [[know-how]], and they belong to the organisation.

[CAP.4] {kind: rule; derives: CAP.3}
Written [[know-how]] is descriptive (how things are: documentation, the [[glossary]]), procedural (how things are done: courses, methods) or normative (what must and must not be done: [[regulation]]).

[CAP.5] {kind: rule; derives: CAP.4}
Normative [[know-how]] does not extend [[capability]]; it limits it, and it connects directly with [[quality]].

[CAP.6] {kind: rule; derives: CAP.3}
Embodied [[know-how]] is [[consulting another]].

[CAP.7] {kind: rule; derives: CAP.3}
Because [[know-how]] lives outside the [[executor]], it has to be retrieved, it can grow with what is learned, and it can be reused when the [[executor]] changes.

[CAP.8] {kind: rule; derives: CAP.7, TSK.1}
The [[environment]] is alive, so [[know-how]] is accumulated, [[reviewed]] and retired when it stops being valid.

[CAP.9] {kind: claim; derives: CAP.3; evidence: Polanyi 1966, The Tacit Dimension. Nonaka and Takeuchi 1995, The Knowledge-Creating Company}
The distinction between tacit and explicit knowledge is established in the literature.

## 6. Quality

[QUA.1] {kind: rule; derives: STR.4}
[[constraints]], [[verification]] and [[monitoring]] all derive from [[quality]]; none of them is a starting point of its own.

[QUA.2] {kind: rule; derives: QUA.1}
The attributes of [[quality]] are fitness for purpose, verifiability, performance, security, resilience and maintainability.

[QUA.3] {kind: rule; derives: QUA.1}
A [[verification]] returns a [[diagnosis]], not a yes or a no.

[QUA.4] {kind: rule; derives: QUA.3}
[[severity]] and [[urgency]] are independent of each other.

[QUA.5] {kind: rule; derives: QUA.3}
The possible responses to a [[diagnosis]] are: accept, accept with reservations, correct, escalate, or [[review]] the [[agreement]] or the [[intent]].

[QUA.6] {kind: rule; derives: QUA.5, TSK.6}
What is [[tolerable]] within the [[agreement]] is resolved at its own [[level]]; what is not is escalated. [[tolerability]] marks the boundary of [[autonomy]].

[QUA.7] {kind: rule; derives: STR.4, INT.4, QUA.2; status: proposal}
[[quality]] is not an intrinsic property of an [[artefact]] in isolation; its criteria bind an [[artefact]] to a [[task]] under its [[intent]]. Every attribute of QUA.2 is evaluated on that relation, so the same [[artefact]] can pass [[verification]] for one [[task]] and fail for another.

[QUA.8] {kind: rule; derives: QUA.1, PUR.3, TSK.8; status: proposal}
Product [[quality]] and process [[quality]] are separated by [[verifying]] the delivered result and the execution of the [[task]] (its [[agreement]], procedural [[know-how]] and execution record) as distinct [[artefacts]] with separate [[quality]] criteria. Both are measured on the dimensions of TSK.8, and passing [[verification]] on one does not imply passing on the other.

[QUA.9] {kind: rule; derives: QUA.1, QUA.2, INTENT; status: proposal}
Every [[constraint]] is classified by its [[verification]] method into one of three disjoint classes: deterministic (repeating the [[verification]] on an unchanged [[artefact]] returns an identical [[diagnosis]]), calibrated (a repeatable protocol with calibrated thresholds and an explicit escalation band), or unverified (requiring direct [[judgement]] without a repeatable protocol). The verifiability share of a [[task]] is the fraction of its active [[constraints]] in the deterministic or calibrated classes.

## 7. Slop

[SLP.1] {kind: rule; derives: INTENT}
Something [[impeccable]] is beautiful; [[slop]] introduces ugliness. Images: a line that breaks the metre of a poem; a puzzle piece forced into a place it does not belong.

[SLP.3] {kind: rule; derives: SLP.1}
The [[figures]] are the seven in this table, each with its image:

| [[figure]] | Image |
|---|---|
| [[form]] | the line that breaks the metre |
| [[fit]] | the forced piece |
| [[economy]] | the filler syllable |
| [[completeness]] | the hole in the puzzle |
| [[order]] | stanzas out of place |
| [[sharpness]] | the blurred piece |
| [[truthfulness]] | the trompe-l'oeil |

[SLP.4] {kind: rule; derives: SLP.3}
An [[artefact]] consists of headings and [[elements]]. Headings are labels and are not measured; any other text is [[slop]] of [[form]].

[SLP.5] {kind: rule; derives: SLP.4}
An [[element]] starts with a header line: its identifier in square brackets, then its metadata in braces as key-value pairs separated by semicolons. Its text runs to the next header line or heading.

[SLP.6] {kind: rule; derives: SLP.5}
Metadata keys: kind (definition, rule, [[claim]] or question); defines and variants (only in a definition); derives (required except in a definition: identifiers of [[elements]], `INTENT` or `AGREEMENT`); [[evidence]] (only in a [[claim]]); status (proposal, until validated).

[SLP.7] {kind: rule; derives: SLP.5}
Every use of a [[term]] is written between double square brackets, in one of the variants its definition declares; marking it is the formalisation. Text that is not marked is ordinary vocabulary.

[SLP.22] {kind: rule; derives: SLP.7}
Text between backticks is a literal and is not checked for unmarked variants.

[SLP.8] {kind: rule; derives: SLP.7}
Definitions live only in the [[glossary]]; each one uses only [[terms]] defined before it, and never its own [[term]].

[SLP.9] {kind: rule; derives: SLP.3}
| [[figure]] | Violation |
|---|---|
| [[form]] | a malformed [[element]] header; a duplicate identifier; an invalid kind; a missing required key; text outside [[elements]] and headings; an unmarked occurrence of a declared variant; three or more words from the Spanish stopword list in one [[element]]; a definition that uses its own [[term]] |
| [[fit]] | an [[element]] whose chain of derivation does not reach `INTENT` or `AGREEMENT` (a definition is traceable when its [[term]] is used by a traceable [[element]]); each minimal unsatisfiable subset of [[elements]] |
| [[economy]] | the number of [[elements]] e in Σ' such that Σ' without e entails e, where Σ' excludes the [[elements]] of every minimal unsatisfiable subset |
| [[completeness]] | each distinct marked [[term]] that no definition declares |
| [[order]] | each pair of an [[element]] and a [[term]] it uses before the definition of that [[term]] in the same [[artefact]] |
| [[sharpness]] | each [[term]] with more than one definition; each variant declared by more than one [[term]]; each occurrence of an entry of the vague-word list, matched case-insensitively at word boundaries, longest entry first, without overlaps |
| [[truthfulness]] | each [[claim]] without [[evidence]] |

[SLP.10] {kind: rule; derives: SLP.9}
Counting is pure: an [[element]] counts in every [[figure]] it breaks. The [[slop]] of an [[artefact]] is the sum of its violations over all [[figures]], with no weights; an [[artefact]] is [[impeccable]] if and only if that sum is zero.

[SLP.11] {kind: rule; derives: SLP.9}
Contradiction and redundancy become countable when [[elements]] are written as logical formulas: a contradiction is a minimal unsatisfiable subset, and an [[element]] is redundant when the rest entails it. Once a logic is chosen, the [[judgement]] moves from [[verification]] to formalisation, where it is made when an [[element]] is formalised, recorded, and made again only when that [[element]] or a definition it uses changes. The logic must be decidable; description logics are the candidate.

[SLP.12] {kind: rule; derives: SLP.11}
Until a logic is chosen, redundancy is judged by a [[statistical verifier]]. Its decision question is versioned, asks for yes or no, and has typed criteria for yes and for no. The question is sent through the OpenRouter Decisions API to a panel of pinned decision models: `google/gemini-decision-1` and `perplexity/pplx-decider-v1.2`. A model whose output repeats exactly is run once; any other model is run three times. Each [[element]] is compared with the [[elements]] that share a [[term]] with it.

[SLP.13] {kind: rule; derives: SLP.12}
Until a logic is chosen, each run of the redundancy panel returns the probability p that the answer is yes, and is decided under SLP.24. An [[element]] is decided as redundant when every run of every panel model is decided yes, as not redundant when every such run is decided no, and is escalated to the user otherwise. Each [[element]] is judged independently against its unchanged context under SLP.12. The [[economy]] count is the number decided as redundant, not the number that can be removed together. A request that fails the schema counts as a failure, not as a run. A missing run leaves the [[verification]] incomplete.

[SLP.23] {kind: rule; derives: SLP.13}
τ_yes and τ_no are calibrated for each model on a labelled calibration set that the user validates, and calibrated again whenever a model changes.

[SLP.24] {kind: rule; derives: SLP.23}
For each model and each question, τ_yes is the lowest p given to any item labelled yes, and τ_no is the highest p given to any item labelled no. A run is decided yes when p is at least τ_yes and above τ_no, decided no when p is at most τ_no and below τ_yes, and escalated otherwise.

[SLP.25] {kind: rule; derives: SLP.24}
The labelled set is split in two halves: τ_yes and τ_no are calibrated on one half and checked on the other. A model passes the check only with zero wrong decisions on the second half; escalated items are allowed, counted and published.

[SLP.26] {kind: rule; derives: SLP.11}
Until a logic is chosen, contradiction is judged by the chat model `anthropic/claude-opus-5.5` at temperature 0, with the template `calibration/contradiction-v2/text.txt` identified by its SHA-256 hash. Each pair of [[elements]] that share a [[term]] is sent alone, together with the [[glossary]] definitions of the [[terms]] that either [[element]] uses. The reply is one of: contradiction, naming the requirements that cannot hold together; compatible, with an example that satisfies both [[elements]]; or refer. Each pair is judged three times; it is decided as contradiction or compatible only when the three replies agree, and is escalated to the user otherwise. A reply that fails the schema, or a transport failure, leaves the [[verification]] incomplete; neither counts as a decision.

[SLP.27] {kind: claim; derives: SLP.26; evidence: calibration/contradiction-v2/heldout-run.jsonl, calibration/contradiction-v2/heldout-run-c03-c08.jsonl, labels in ../m-contradiction-reference/labels.json}
On the reserved cases C01–C08, with one run per case and without definitions, the chat model decided eight of eight correctly. The formal route checked by Z3 decided seven correctly and referred one, C05, whose label is debatable. Neither made a wrong decision.

[SLP.28] {kind: rule; derives: SLP.13}
When the user delegates escalated redundancy decisions, each escalated [[element]] is sent three times, with the same target and context and without definitions, to the chat model `anthropic/claude-opus-5.5` at temperature 0 with the template `calibration/redundancy-delegate-v1/text.txt` identified by its SHA-256 hash. Three agreeing not-redundant replies decide it as not redundant. A redundant decision also needs confirmation by the user or by the agent that conducts the work under the user's delegation; any other outcome stays escalated.

[SLP.29] {kind: claim; derives: SLP.28; evidence: calibration/redundancy-delegate-v1/calibration.jsonl}
On the 46 labelled redundancy items, with the user's labels for XR17 and XR38, all 23 of the delegate's not-redundant decisions were correct. Of its 21 redundant decisions, two were wrong (XR17 and XR38); it referred two items. These items are the calibration set itself, not a held-out half.

[SLP.14] {kind: rule; derives: SLP.12, SLP.26, SLP.28}
Until a logic is chosen, each [[judgement]] of the [[statistical verifier]], of the chat model of SLP.26 and of the delegate of SLP.28 is recorded with the hash of its input, the hash of the template, the models and the number of runs. A new [[verification]] reads the record and only judges again when a hash changes.

[SLP.15] {kind: rule; derives: SLP.12}
The [[statistical verifier]] is itself evaluated against a [[corpus]] with known [[slop]], like any candidate.

[SLP.16] {kind: rule; derives: SLP.11}
Tooling candidates: OWL 2 with a reasoner (HermiT, Pellet, ELK); SHACL; SPARQL or Datalog; Z3 or MARCO for minimal unsatisfiable subsets; Alloy; Attempto Controlled English (APE, RACE); Vale. Temporal and graded aspects may need TLA+ or Alloy 6.

[SLP.17] {kind: rule; derives: SLP.15}
Candidates are compared following the pattern of karpathy/autoresearch: a fixed [[evaluator]], one editable implementation per candidate, keep or discard through git, and every result logged.

[SLP.18] {kind: rule; derives: SLP.17}
The candidates cannot read the truth, the clean [[corpus]] or the [[hold-out]]; the score is computed by a script they cannot see.

[SLP.19] {kind: rule; derives: SLP.17}
The error of a candidate is the size of the symmetric difference between the detected and the true sets of violations of every [[figure]] except [[economy]], each violation identified by [[figure]], the [[elements]] involved and detail. For [[economy]], which is a count, the absolute difference between the detected and the true counts is added to the error. A candidate passes only with zero error on every [[corpus]] and identical output on two runs.

[SLP.20] {kind: rule; derives: SLP.17}
Ties go to the candidate with fewer non-blank lines of implementation and configuration.

[SLP.21] {kind: rule; derives: SLP.17, TSK.6}
The comparison loop is a delegated [[task]] with its own [[agreement]]: autonomous inside, validated by the user at the end.

[SLP.30] {kind: rule; derives: SLP.11, SLP.17, SLP.19, SLP.20; status: proposal}
The chosen decidable logic is Description Logic `ALC` (TBox and ABox with witnessed concept coherence). Each declarative [[element]] (definition, rule or [[claim]]) is formalised in `docs/formalization.json` with the SHA-256 hash of its text and used [[glossary]] definitions. `tools/logic_verifier.py` checks all mechanical [[figures]], formalisation freshness, every minimal unsatisfiable subset (`fit`) and independent redundancy (`economy`) over Σ', exiting zero if and only if [[slop]] is zero.

[SLP.31] {kind: claim; derives: SLP.30; evidence: calibration/logic-autoresearch.jsonl; status: proposal}
Under the isolated [[evaluator]] of SLP.17–SLP.20 across four [[corpora]] (clean, seeded, [[hold-out]] and scale of 130 [[elements]]), `horn-el` failed the [[hold-out]] (error 1), `alc-compact-v1` failed the scale [[corpus]] (error 3), and both `alc-tableau` (813 lines) and `alc-compact-v2` (376 lines) passed every [[corpus]] with zero error and identical repeated output; `alc-compact-v2` won the SLP.20 tie-break.

## 8. Pilot implementation

[PLT.1] {kind: rule; derives: PUR.3, COM.2, INT.6, QUA.3, QUA.8, QUA.9, SLP.30; status: proposal}
The Antigravity pilot plugin at `.agents/plugins/m-methodology/` maps the methodology onto native agent primitives: `SessionStart` injects [[intent]] and [[agreement]], `rules/AGENTS.md` holds active normative [[know-how]], `skills/` holds procedural [[know-how]], `PostToolUse` and `Stop` enforce fast mechanical and freshness [[monitoring]], and `tools/verify_rc.py` enforces full zero-[[slop]] closure with a graded [[diagnosis]] and double-pass repeatability [[verification]].

[PLT.2] {kind: claim; derives: PLT.1; evidence: tests/test_antigravity_pilot.py; status: proposal}
The Antigravity pilot plugin passes automated contract tests covering plugin manifest and layout discovery, camelCase protojson hook contracts (`SessionStart`, `PostToolUse` and `Stop` with `continuationActive` loop guard), graded [[diagnosis]] classification, and double-pass deterministic [[verification]].
