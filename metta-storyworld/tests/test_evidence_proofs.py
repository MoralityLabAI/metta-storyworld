from pathlib import Path

from hyperon import Environment, MeTTa


ROOT = Path(__file__).resolve().parents[1]
PROOFS = (ROOT / "engine/evidence_proofs.metta").read_text(encoding="utf-8")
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
