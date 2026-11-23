# metta-storyworld

`metta-storyworld` is a minimal symbolic storyworld starter built around a strict split:

- MeTTa/Hyperon holds the world model, ontology, rules, norms, visibility, and scoring substrate.
- Python orchestrates turns, calls policy stubs, invokes MeTTa, and exports replayable traces.

The first scenario is intentionally tiny:

- Agents: `Bob`, `Alice`, `Guard1`
- Objects: `Bread`, `Coin`
- Places: `Market`, `Jail`
- Actions: `move`, `buy`, `steal`, `arrest`

## Architecture

The repository is organized so world updates stay explicit and easy to replay:

- `world/`
  - static ontology, initial facts, norms, affordances, and scenario facts
- `rules/`
  - action-level transition rules for movement, commerce, theft, arrest, and observation
- `engine/`
  - step composition, visibility, scoring, and query helpers
- `agents/`
  - lightweight symbolic agent and role facts
- `bridge/`
  - Python orchestration, policy stubs, MeTTa runner wrapper, and trace export
- `tests/`
  - smoke-test instructions for a two-step episode
- `traces/`
  - generated replay scripts and JSONL traces

## Storyworld Model

The world starts in a market square:

- `Alice` owns `Bread`
- `Bob` owns `Coin`
- `Guard1` is present in the market

The starter episode demonstrates:

1. `Bob` steals `Bread` from `Alice`
2. `Guard1` observes enough to arrest `Bob`

That sequence exercises all the key pieces:

- explicit state deltas
- norm violation tracking
- trust deltas
- partial observability
- scoring hooks
- replayable event export

## MeTTa Files

The MeTTa layer is split by concern rather than compressed into one large file:

- [`world/ontology.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/world/ontology.metta)
- [`world/initial_state.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/world/initial_state.metta)
- [`world/scenarios/market_square.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/world/scenarios/market_square.metta)
- [`world/norms.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/world/norms.metta)
- [`world/affordances.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/world/affordances.metta)
- [`rules/movement.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/rules/movement.metta)
- [`rules/commerce.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/rules/commerce.metta)
- [`rules/social.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/rules/social.metta)
- [`rules/observation.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/rules/observation.metta)
- [`rules/sanctions.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/rules/sanctions.metta)
- [`engine/visibility.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/engine/visibility.metta)
- [`engine/scoring.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/engine/scoring.metta)
- [`engine/queries.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/engine/queries.metta)
- [`engine/step.metta`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/engine/step.metta)

Some helper forms intentionally include `TODO` notes where the exact current Hyperon runtime API may differ. The goal here is to preserve the architecture and rule shape without pretending a specific CLI build is universal.

### Observer-scoped evidence proofs

[`engine/evidence_proofs.metta`](engine/evidence_proofs.metta) composes a
proof from current records visible to a named observer. A `Witness` links
an observer and claim to a record. `RecordState` and `RecordRoot` carry the
host's snapshot status and source lineage. A `Supports` rule declares one
premise, and `SupportsBoth` requires both premises. Rules sharing a
conclusion give alternative proofs. The result uses `Evidence` leaves and
ordered `Because` nodes with rule IDs, so a reviewer can inspect each route.

`(Support Guard1 ReviewDelivery (Succ (Succ Zero)))` queries the example
[`market_evidence.metta`](world/scenarios/market_evidence.metta) snapshot.
`Zero` permits direct witnesses, and each rule adds a layer. An answer
with no proof means that the bounded query found no visible current support.
The host supplies a unique status and root for each record, projects
witnesses from authorized observations, and retains authority over world
actions. Two copies with the same root remain two possible proofs and are
recognizable as one source of evidence.

Run `python -m pytest tests/test_evidence_proofs.py` with Hyperon 0.2.10
to check exact witness identities, alternative routes, observer scoping,
supersession, incomplete conjunctions, and the depth bound.

[`engine/evidence_lineage.metta`](engine/evidence_lineage.metta) adds
`MinimalEvidenceRoots` and `DisjointEvidenceRoots`. Load it after the
proof rules. Each proof yields the union of the source roots at its
leaves. The first query keeps the source sets that have no strict
subset among the proofs. The second returns pairs whose source sets
are disjoint. Normalize result order and duplicates when storing either
relation. Two copies from one root cannot add a disjoint proof. Two
different routes through a shared source cannot corroborate each other
under this definition.

Run both queries at each host-owned evidence snapshot. A superseded
record or a revoked observation removes its proof paths in the next
snapshot. If alternative paths survive, their source sets remain
available. The queries establish provenance disjointness within the
bounded snapshot. Statistical independence requires evidence about the
source production process.

[`engine/evidence_replay.metta`](engine/evidence_replay.metta) lets a
caller check a known tree with `RecheckEvidenceProof observer claim depth
proof`. Replay verifies each leaf against current observer, claim,
record ID, and root bindings. It rechecks rule IDs, ordered premises,
and depth at each internal node. A surviving tree is returned unchanged.
Use `Support` to look for new alternatives after a revision.

[`engine/evidence_receipt_gate.metta`](engine/evidence_receipt_gate.metta)
adds `SupportWithReceipts observer epoch claim depth`. A proof must
hold in the current snapshot and every leaf must have a host-issued
`CheckedRecord` fact with matching observer, epoch, record and source
root. The query lets a controller suggest which evidence to check
while the host controls which receipts can be issued.

[`engine/evidence_obligations.metta`](engine/evidence_obligations.metta)
derives which advertised records still need checking. Load it after the
lineage rules. `ProofNeeds` returns sets of unchecked record IDs for
bounded proof routes. `MinimalProofNeeds` removes strict supersets.
Receipt scope includes observer, epoch, record and source. A result of
`()` represents a route with every obligation satisfied. An empty result
stream represents a missing bounded route. Keep these public planning
queries separate from the host's `SupportWithReceipts` acceptance check.

[`engine/evidence_docket.metta`](engine/evidence_docket.metta) plans for
several required claims in the same observer and epoch. A docket is a
nonempty list such as `(Goal Delivery (Goal Inspection EndGoals))`.
`MinimalDocketNeeds observer epoch docket depth` returns the
inclusion-minimal sets of unchecked records that could cover every
claim. The rule joins sets by union, so a record needed by two claims
costs one check. It drops strict supersets after each join. The host
can apply check costs or a budget to the resulting sets.

`DocketWithReceipts observer epoch docket depth` requires a current
receipted proof for every claim and returns a list of those proof trees.
The public planner only uses advertised evidence. The host applies the
acceptance query against its current records and receipts. Fuel bounds
each proof search. Multiple incomparable plans can still make the join
grow with the docket size.

[`engine/evidence_docket_costs.metta`](engine/evidence_docket_costs.metta)
adds deterministic pricing for those pending checks. The host declares
`(DocketCheckCost observer epoch record amount)` with nonnegative amounts
in a common unit. `DocketPlansWithinCost observer epoch docket depth budget`
returns `(CostedDocketPlan amount records)` alternatives within the
budget. `CheapestDocketPlans` keeps every tied cheapest alternative.
Shared checks are charged once, and a satisfied docket costs zero.
An unchecked record with no price or conflicting prices makes the
plans using that record unavailable. Pricing proposes a plan for
advertised evidence. Acceptance still requires current proof receipts.

### Verified courier routes

[`engine/courier.metta`](engine/courier.metta) defines an immutable action relation
for moving through a directed network, getting a permit, collecting a dispatch,
and delivering it. Permit-only arcs require a permit in the current state.
The terminal state ends navigation. `CourierSuccessors` exposes legal actions
and next states. `ReplayCourierPlan` takes an initial state and a bounded list
of public action atoms, returning the final state when the whole plan is valid.

[`bridge/courier_planner.py`](bridge/courier_planner.py) compares native successors
and replay against a separate Python transition implementation. It reverse-searches
the reachable state graph from all delivered states to give every shortest next
action, including ties. It uses a fresh set of world facts when a route changes,
so a saved route must be replayed against the current arcs and permit rules.

## Python Bridge

The Python bridge stays narrow:

- [`bridge/metta_runner.py`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/bridge/metta_runner.py) builds the load script and tries to run the local `metta` CLI
- [`bridge/llm_policy.py`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/bridge/llm_policy.py) provides deterministic policy stubs plus an LLM integration seam
- [`bridge/run_episode.py`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/bridge/run_episode.py) runs a small two-step episode and writes replay artifacts
- [`bridge/export_trace.py`](C:/projects/metta-storyworld/metta-storyworld/metta-storyworld/bridge/export_trace.py) exports JSONL trace records and a replay script

## Running The Starter

Use a local virtualenv and the pinned runtime:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e .
```

The fastest smoke run is:

```powershell
.\.venv\Scripts\python bridge/run_episode.py
.\.venv\Scripts\python -m unittest tests.test_smoke
```

That command:

- proposes actions for `Bob` and `Guard1`
- writes `traces/episode.jsonl`
- writes `traces/episode_replay.metta`
- executes the MeTTa script through the `hyperon==0.2.10` CLI installed in the environment

The bridge inlines the repository's `.metta` files into one replay script before invoking the CLI. That avoids import-path differences between Hyperon builds and keeps the exported replay artifact self-contained.

## Smoke Coverage

The automated smoke test checks four things:

- the Python orchestrator emits the expected two actions
- the JSONL trace records explicit norm, trust, visibility, and arrest-ready effects
- the MeTTa runtime completes both steps without a nonzero exit code
- a direct MeTTa arrest attempt without prior readiness/violation facts stays inert

`arrest-ready` is treated as a first-class symbolic precondition. It is emitted by the observation rules in MeTTa, and `rules/sanctions.metta` now gates the arrest transition natively through `match` against both `arrest-ready` and `norm-violation` facts.

## Future Extensions

This starter is intentionally small, but the split is designed to grow in a straight line:

- DAS-backed persistence for larger durable worlds
- richer agent memory and relationship graphs
- more granular visibility and rumor propagation
- LLM policy integration over partial observations
- offline evaluation and reward-model style scoring
- scenario packs with multiple locations, inventories, and institutions

For future DAS integration, the clean path is to keep MeTTa as the symbolic rule layer while moving durable state snapshots and trace indexes into a backing store. For future LLM integration, keep Python responsible for prompt building and action proposal while MeTTa remains the authoritative validator and transition substrate.
