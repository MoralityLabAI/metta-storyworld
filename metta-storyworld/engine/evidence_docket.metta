; Load after evidence_obligations.metta and evidence_receipt_gate.metta.
; Dockets use (Goal Claim Tail) cells ending in EndGoals.

(= (JoinDocketNeeds $heads $tails)
   (let* (($head (superpose $heads))
          ($tail (superpose $tails))
          ($combined (union-atom $head $tail)))
         (unique-atom $combined)))

(= (DocketNeedSets $observer $epoch EndGoals $fuel) (DocketFrontier (())))

(= (DocketNeedSets $observer $epoch (Goal $claim $tail) $fuel)
   (let* (($heads (collapse (MinimalProofNeeds $observer $epoch $claim $fuel)))
          ((DocketFrontier $tails) (DocketNeedSets $observer $epoch $tail $fuel))
          ($joined (collapse (JoinDocketNeeds $heads $tails)))
          ($minimal (collapse (MinimalNeedSets (unique-atom $joined)))))
         (DocketFrontier $minimal)))

(= (MinimalDocketNeeds $observer $epoch (Goal $claim $tail) $fuel)
   (let (DocketFrontier $sets) (DocketNeedSets $observer $epoch (Goal $claim $tail) $fuel)
        (superpose $sets)))

(= (MinimalDocketNeeds $observer $epoch EndGoals $fuel) (empty))

(= (DocketProofTail $observer $epoch EndGoals $fuel) (CompleteDocket EndProofs))

(= (DocketProofTail $observer $epoch (Goal $claim $tail) $fuel)
   (let* (($proof (SupportWithReceipts $observer $epoch $claim $fuel))
          ((CompleteDocket $remaining) (DocketProofTail $observer $epoch $tail $fuel)))
         (CompleteDocket (DocketProof $claim $proof $remaining))))

(= (DocketWithReceipts $observer $epoch (Goal $claim $tail) $fuel)
   (let (CompleteDocket $proofs) (DocketProofTail $observer $epoch (Goal $claim $tail) $fuel)
        $proofs))

(= (DocketWithReceipts $observer $epoch EndGoals $fuel) (empty))
