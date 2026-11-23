from pathlib import Path

from hyperon import Environment, MeTTa


ROOT = Path(__file__).resolve().parents[1]
PROOFS = (ROOT / "engine/evidence_proofs.metta").read_text(encoding="utf-8")
LINEAGE = (ROOT / "engine/evidence_lineage.metta").read_text(encoding="utf-8")
REPLAY = (ROOT / "engine/evidence_replay.metta").read_text(encoding="utf-8")
RECEIPT_GATE = (ROOT / "engine/evidence_receipt_gate.metta").read_text(encoding="utf-8")
OBLIGATIONS = (ROOT / "engine/evidence_obligations.metta").read_text(encoding="utf-8")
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
