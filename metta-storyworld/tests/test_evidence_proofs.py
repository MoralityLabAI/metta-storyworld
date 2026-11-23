from itertools import combinations, product
from pathlib import Path

from hyperon import Environment, MeTTa

ROOT = Path(__file__).resolve().parents[1]
PROOFS = (ROOT / "engine/evidence_proofs.metta").read_text(encoding="utf-8")
LINEAGE = (ROOT / "engine/evidence_lineage.metta").read_text(encoding="utf-8")
REPLAY = (ROOT / "engine/evidence_replay.metta").read_text(encoding="utf-8")
RECEIPT_GATE = (ROOT / "engine/evidence_receipt_gate.metta").read_text(encoding="utf-8")
OBLIGATIONS = (ROOT / "engine/evidence_obligations.metta").read_text(encoding="utf-8")
DOCKET = (ROOT / "engine/evidence_docket.metta").read_text(encoding="utf-8")
DOCKET_COSTS = (ROOT / "engine/evidence_docket_costs.metta").read_text(encoding="utf-8")
MARKET = (ROOT / "world/scenarios/market_evidence.metta").read_text(encoding="utf-8")


def evaluate(source, queries):
    metta = MeTTa(env_builder=Environment.custom_env(create_config=False, is_test=True))
    return [set(map(str, values)) for values in metta.run(PROOFS + "\n" + source + "\n" + queries)]


def test_market_review_has_observer_scoped_alternatives_and_bounded_depth():
    shallow, guard, archivist, visitor = evaluate(MARKET, """
        !(Support Guard1 ReviewDelivery (Succ Zero))
        !(Support Guard1 ReviewDelivery (Succ (Succ Zero)))
        !(Support Archivist ReviewDelivery (Succ (Succ Zero)))
        !(Support Visitor ReviewDelivery (Succ (Succ Zero)))
    """)
    assert shallow == visitor == set()
    assert guard == {
        f"(Because EvidenceForReview (Because MarkImpliesInspection (Evidence {record} MarketLedger)) "
        "(Evidence WatchLog WatchDiary))"
        for record in ("LedgerCopy", "ReceiptCopy")
    }
    assert archivist == {
        "(Because EvidenceForReview (Because MarkImpliesInspection (Evidence ReceiptCopy MarketLedger)) "
        "(Evidence ArchivePage SealedArchive))"
    }


def test_cycle_cannot_prove_claim_and_missing_conjunct_leaves_no_proof():
    cycle, incomplete = evaluate("""
        (Supports There ClaimB ClaimA)
        (Supports Back ClaimA ClaimB)
        (Witness Reviewer ClaimC Note)
        (RecordState Note current)
        (RecordRoot Note Diary)
        (SupportsBoth Both ClaimC ClaimA FinalClaim)
    """, """
        !(Support Reviewer ClaimA (Succ (Succ (Succ Zero))))
        !(Support Reviewer FinalClaim (Succ (Succ (Succ Zero))))
    """)
    assert cycle == incomplete == set()


def test_root_sets_remove_dominated_support_and_respect_observer():
    roots, disjoint, hidden, absent = evaluate(LINEAGE + """
        (Witness Guard1 Review Direct)
        (Witness Guard1 Review Copy)
        (Witness Guard1 Inspection Direct)
        (Witness Guard1 Gate Auxiliary)
        (Witness Guard1 Review Alternate)
        (Witness Archivist Review Hidden)
        (RecordState Direct current)
        (RecordState Copy current)
        (RecordState Auxiliary current)
        (RecordState Alternate current)
        (RecordState Hidden current)
        (RecordRoot Direct SourceA)
        (RecordRoot Copy SourceA)
        (RecordRoot Auxiliary SourceB)
        (RecordRoot Alternate SourceC)
        (RecordRoot Hidden Archive)
        (SupportsBoth WithExtra Inspection Gate Review)
    """, """
        !(MinimalEvidenceRoots Guard1 Review (Succ Zero))
        !(DisjointEvidenceRoots Guard1 Review (Succ Zero))
        !(MinimalEvidenceRoots Archivist Review (Succ Zero))
        !(DisjointEvidenceRoots Visitor Review (Succ Zero))
    """)
    assert roots == {"(SourceA)", "(SourceC)"}
    assert disjoint == {"(DisjointProofs (SourceA) (SourceC))", "(DisjointProofs (SourceC) (SourceA))"}
    assert hidden == {"(Archive)"}
    assert not absent


def test_two_minimal_sets_with_a_shared_root_do_not_corroborate():
    roots, disjoint = evaluate(LINEAGE + """
        (Witness Guard1 Gate Common)
        (Witness Guard1 Mark First)
        (Witness Guard1 Mark Second)
        (RecordState Common current)
        (RecordState First current)
        (RecordState Second current)
        (RecordRoot Common Watch)
        (RecordRoot First Journal)
        (RecordRoot Second Ledger)
        (SupportsBoth ReviewRoute Gate Mark Review)
    """, """
        !(MinimalEvidenceRoots Guard1 Review (Succ Zero))
        !(DisjointEvidenceRoots Guard1 Review (Succ Zero))
    """)
    assert roots == {"(Watch Journal)", "(Watch Ledger)"}
    assert not disjoint


def test_cached_proof_replays_only_with_matching_current_public_facts():
    valid, missing, stale, wrong_root, shallow = evaluate(REPLAY + MARKET, """
        !(RecheckEvidenceProof Guard1 InspectStall (Succ Zero)
           (Because MarkImpliesInspection (Evidence LedgerCopy MarketLedger)))
        !(RecheckEvidenceProof Archivist InspectStall (Succ Zero)
           (Because MarkImpliesInspection (Evidence LedgerCopy MarketLedger)))
        !(RecheckEvidenceProof Guard1 GateLogged Zero (Evidence OldGatePage WatchDiary))
        !(RecheckEvidenceProof Guard1 GateLogged Zero (Evidence WatchLog SealedArchive))
        !(RecheckEvidenceProof Guard1 InspectStall Zero
           (Because MarkImpliesInspection (Evidence LedgerCopy MarketLedger)))
    """)
    assert valid == {"(Because MarkImpliesInspection (Evidence LedgerCopy MarketLedger))"}
    assert missing == stale == wrong_root == shallow == set()


def test_binary_replay_checks_both_current_premises_in_order():
    left = "(Because MarkImpliesInspection (Evidence LedgerCopy MarketLedger))"
    right = "(Evidence WatchLog WatchDiary)"
    proof = f"(Because EvidenceForReview {left} {right})"
    valid, swapped, renamed = evaluate(REPLAY + MARKET, f"""
        !(RecheckEvidenceProof Guard1 ReviewDelivery (Succ (Succ Zero)) {proof})
        !(RecheckEvidenceProof Guard1 ReviewDelivery (Succ (Succ Zero)) (Because EvidenceForReview {right} {left}))
        !(RecheckEvidenceProof Guard1 ReviewDelivery (Succ (Succ Zero)) (Because MissingRule {left} {right}))
    """)
    assert valid == {proof}
    assert swapped == renamed == set()


def test_receipt_gate_rejects_stale_scope_wrong_root_and_missing_conjunct():
    accepted, stale, other = evaluate(RECEIPT_GATE + MARKET + """
        (CheckedRecord Guard1 Epoch2 LedgerCopy MarketLedger)
        (CheckedRecord Guard1 Epoch2 WatchLog WatchDiary)
        (CheckedRecord Guard1 Epoch2 ReceiptCopy WrongRoot)
        (CheckedRecord Guard1 Epoch1 LedgerCopy MarketLedger)
        (CheckedRecord Archivist Epoch2 ArchivePage SealedArchive)
    """, """
        !(SupportWithReceipts Guard1 Epoch2 ReviewDelivery (Succ (Succ Zero)))
        !(SupportWithReceipts Guard1 Epoch1 ReviewDelivery (Succ (Succ Zero)))
        !(SupportWithReceipts Archivist Epoch2 ReviewDelivery (Succ (Succ Zero)))
    """)
    assert accepted == {"(Because EvidenceForReview (Because MarkImpliesInspection (Evidence LedgerCopy MarketLedger)) "
                        "(Evidence WatchLog WatchDiary))"}
    assert stale == other == set()


def test_public_proof_needs_preserve_scope_and_distinguish_impossibility_from_empty_obligation():
    all_needs, minimal, satisfied, unavailable, both = evaluate(LINEAGE + OBLIGATIONS + """
        (AdvertisedWitness Guard1 ClaimA Shared RootA)
        (AdvertisedWitness Guard1 ClaimB Shared RootA)
        (AdvertisedWitness Guard1 ClaimC Extra RootC)
        (AdvertisedWitness Archivist ClaimA Shared RootA)
        (UncheckedRecord Guard1 Epoch1 Shared RootA)
        (UncheckedRecord Guard1 Epoch1 Extra RootC)
        (CheckedRecord Guard1 Epoch2 Shared RootA)
        (SupportsBoth Short ClaimA ClaimB Review)
        (SupportsBoth Long ClaimA ClaimC Review)
    """, """
        !(ProofNeeds Guard1 Epoch1 Review (Succ Zero))
        !(MinimalProofNeeds Guard1 Epoch1 Review (Succ Zero))
        !(MinimalProofNeeds Guard1 Epoch2 Review (Succ Zero))
        !(MinimalProofNeeds Archivist Epoch1 ClaimA Zero)
        !(ProofNeedFrontiers Guard1 Epoch1 Review (Succ Zero))
    """)
    assert all_needs == {"(Shared)", "(Shared Extra)"}
    assert minimal == {"(Shared)"}
    assert satisfied == {"()"}
    assert unavailable == set()
    assert both in ({"(Frontiers ((Shared) (Shared Extra)) ((Shared)))"},
                    {"(Frontiers ((Shared Extra) (Shared)) ((Shared)))"})


def test_docket_reuses_receipts_across_claims_and_accepts_only_current_proofs():
    facts = """
        (SupportsBoth Joint SeedA SeedB ClaimA)
        (SupportsBoth Confirm SeedA SeedB ClaimB)
        (AdvertisedWitness Reviewer ClaimA Standalone RootS)
        (AdvertisedWitness Reviewer SeedA SharedA RootA)
        (AdvertisedWitness Reviewer SeedB SharedB RootB)
        (UncheckedRecord Reviewer Epoch1 Standalone RootS)
        (Witness Reviewer SeedA SharedA)
        (Witness Reviewer SeedB SharedB)
        (RecordState SharedA current)
        (RecordState SharedB current)
        (RecordRoot SharedA RootA)
        (RecordRoot SharedB RootB)
        (CheckedRecord Other Epoch1 SharedB RootB)
        (CheckedRecord Reviewer Epoch2 SharedB RootB)
    """
    source = LINEAGE + OBLIGATIONS + RECEIPT_GATE + DOCKET + facts
    goals = "(Goal ClaimA (Goal ClaimB EndGoals))"
    pending, joint, impossible = evaluate(source + """
        (UncheckedRecord Reviewer Epoch1 SharedA RootA)
        (UncheckedRecord Reviewer Epoch1 SharedB RootB)
    """, f"""
        !(MinimalProofNeeds Reviewer Epoch1 ClaimA (Succ Zero))
        !(MinimalDocketNeeds Reviewer Epoch1 {goals} (Succ Zero))
        !(DocketWithReceipts Reviewer Epoch1 {goals} (Succ Zero))
    """)
    def as_sets(stream):
        return {frozenset(atom.strip("()").split()) for atom in stream}

    assert as_sets(pending) == {frozenset({"Standalone"}), frozenset({"SharedA", "SharedB"})}
    assert as_sets(joint) == {frozenset({"SharedA", "SharedB"})}
    assert impossible == set()

    satisfied, accepted, missing, empty, malformed, malformed_plan = evaluate(source + """
        (CheckedRecord Reviewer Epoch1 SharedA RootA)
        (CheckedRecord Reviewer Epoch1 SharedB RootB)
    """, f"""
        !(MinimalDocketNeeds Reviewer Epoch1 {goals} (Succ Zero))
        !(DocketWithReceipts Reviewer Epoch1 {goals} (Succ Zero))
        !(DocketWithReceipts Reviewer Epoch1 (Goal Missing {goals}) (Succ Zero))
        !(DocketWithReceipts Reviewer Epoch1 EndGoals (Succ Zero))
        !(DocketWithReceipts Reviewer Epoch1 (Goal ClaimA BrokenTail) (Succ Zero))
        !(MinimalDocketNeeds Reviewer Epoch1 (Goal ClaimA BrokenTail) (Succ Zero))
    """)
    assert satisfied == {"()"}
    expected_proof = (
        "(DocketProof ClaimA (Because Joint (Evidence SharedA RootA) (Evidence SharedB RootB)) "
        "(DocketProof ClaimB (Because Confirm (Evidence SharedA RootA) (Evidence SharedB RootB)) EndProofs))"
    )
    assert accepted == {expected_proof}
    assert missing == empty == malformed == malformed_plan == set()


def test_docket_frontiers_match_exhaustive_check_sets():
    routes = (
        ((0,), (1, 2)),
        ((1, 2), (2, 3)),
        ((0, 2), (3,)),
    )
    rules = []
    for claim, alternatives in enumerate(routes):
        for variant, route in enumerate(alternatives):
            premises = " ".join(f"Premise{slot}" for slot in route)
            form = "Supports" if len(route) == 1 else "SupportsBoth"
            rules.append(f"({form} Rule{claim}_{variant} {premises} Claim{claim})")
    source = LINEAGE + OBLIGATIONS + DOCKET + "\n".join(rules)
    goals = "(Goal Claim0 (Goal Claim1 (Goal Claim2 EndGoals)))"
    query = f"!(MinimalDocketNeeds Reviewer Now {goals} (Succ Zero))"
    for statuses in product(("unavailable", "checked", "unchecked"), repeat=4):
        facts = []
        for slot, status in enumerate(statuses):
            facts.append(f"(AdvertisedWitness Reviewer Premise{slot} Record{slot} Source{slot})")
            if status != "unavailable":
                facts.append(f"({status.capitalize()}Record Reviewer Now Record{slot} Source{slot})")
        checked = {slot for slot, status in enumerate(statuses) if status == "checked"}
        unchecked = [slot for slot, status in enumerate(statuses) if status == "unchecked"]
        feasible = set()
        for size in range(len(unchecked) + 1):
            for choice in map(frozenset, combinations(unchecked, size)):
                if all(any(set(route) <= (choice | checked) for route in group) for group in routes):
                    feasible.add(choice)
        predicted = {choice for choice in feasible if not any(other < choice for other in feasible)}
        (stream,) = evaluate(source + "\n" + "\n".join(facts), query)
        actual = {frozenset(int(atom.removeprefix("Record")) for atom in form.strip("()").split()) for form in stream}
        assert actual == predicted, statuses


def test_docket_budget_charges_each_shared_check_once_and_preserves_cost_ties():
    goals = "(Goal Review (Goal Release EndGoals))"
    source = LINEAGE + OBLIGATIONS + DOCKET + DOCKET_COSTS + """
        (AdvertisedWitness Reviewer Review StandaloneA RootA)
        (AdvertisedWitness Reviewer Release StandaloneB RootB)
        (AdvertisedWitness Reviewer SharedLeft Left RootL)
        (AdvertisedWitness Reviewer SharedRight Right RootR)
        (SupportsBoth SharedReview SharedLeft SharedRight Review)
        (SupportsBoth SharedRelease SharedLeft SharedRight Release)
        (UncheckedRecord Reviewer Now StandaloneA RootA)
        (UncheckedRecord Reviewer Now StandaloneB RootB)
        (UncheckedRecord Reviewer Now Left RootL)
        (UncheckedRecord Reviewer Now Right RootR)
        (DocketCheckCost Reviewer Now StandaloneA 1)
        (DocketCheckCost Reviewer Now StandaloneB 2)
        (DocketCheckCost Reviewer Now Left 1)
        (DocketCheckCost Reviewer Now Right 2)
        (DocketCheckCost Reviewer Previous Right 9)
        (DocketCheckCost Visitor Now Right 8)
        (DocketCheckCost Reviewer Now Right 2)
    """
    below, tied, cheapest, conflict, priced = evaluate(source + """
        (DocketCheckCost Reviewer Other Left 1)
        (DocketCheckCost Reviewer Other Left 2)
        (DocketCheckCost Reviewer Invalid Left -1)
    """, f"""
        !(DocketPlansWithinCost Reviewer Now {goals} (Succ Zero) 2)
        !(DocketPlansWithinCost Reviewer Now {goals} (Succ Zero) 3)
        !(CheapestDocketPlans Reviewer Now {goals} (Succ Zero) 20)
        !(KnownDocketCheckCost Reviewer Other Left)
        !(KnownDocketCheckCost Reviewer Invalid Left)
    """)
    assert below == conflict == priced == set()
    assert tied == cheapest == {"(CostedDocketPlan 3 (StandaloneA StandaloneB))", "(CostedDocketPlan 3 (Left Right))"}
    resolved, = evaluate(source + "(DocketCheckCost Reviewer Now Left 2)", f"""
        !(CheapestDocketPlans Reviewer Now {goals} (Succ Zero) 3)
    """)
    assert resolved == {"(CostedDocketPlan 3 (StandaloneA StandaloneB))"}
    affordable, cheapest = evaluate(source.replace("StandaloneA 1)", "StandaloneA 3)"), f"""
        !(DocketPlansWithinCost Reviewer Now {goals} (Succ Zero) 5)
        !(CheapestDocketPlans Reviewer Now {goals} (Succ Zero) 5)
    """)
    assert affordable == {"(CostedDocketPlan 5 (StandaloneA StandaloneB))", "(CostedDocketPlan 3 (Left Right))"}
    assert cheapest == {"(CostedDocketPlan 3 (Left Right))"}


def test_docket_budget_respects_receipts_and_filters_unpriced_plans():
    goals = "(Goal Review EndGoals)"
    source = LINEAGE + OBLIGATIONS + DOCKET + DOCKET_COSTS + """
        (AdvertisedWitness Reviewer Review Record Root)
        (CheckedRecord Reviewer Now Record Root)
        (UncheckedRecord Reviewer Next Record Root)
        (DocketCheckCost Reviewer Previous Record 1)
        (DocketCheckCost Visitor Next Record 1)
    """
    zero, unknown, negative, empty = evaluate(source, f"""
        !(CheapestDocketPlans Reviewer Now {goals} Zero 0)
        !(CheapestDocketPlans Reviewer Next {goals} Zero 10)
        !(DocketPlansWithinCost Reviewer Now {goals} Zero -1)
        !(CheapestDocketPlans Reviewer Now EndGoals Zero 10)
    """)
    assert zero == {"(CostedDocketPlan 0 ())"}
    assert unknown == negative == empty == set()
