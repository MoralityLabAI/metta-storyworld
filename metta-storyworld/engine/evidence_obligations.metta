; Load after evidence_lineage.metta. These queries read only a public projection.
; The host issues mutually exclusive UncheckedRecord and CheckedRecord atoms.
; Rejected and unavailable records supply neither. Results are obligations.

(= (ProofNeeds $observer $epoch $claim $fuel)
   (match &self (, (AdvertisedWitness $observer $claim $record $root)
                   (UncheckedRecord $observer $epoch $record $root))
          ($record)))

(= (ProofNeeds $observer $epoch $claim $fuel)
   (match &self (, (AdvertisedWitness $observer $claim $record $root)
                   (CheckedRecord $observer $epoch $record $root))
          ()))

(= (ProofNeeds $observer $epoch $claim (Succ $fuel))
   (match &self (Supports $rule $premise $claim)
          (ProofNeeds $observer $epoch $premise $fuel)))

(= (ProofNeeds $observer $epoch $claim (Succ $fuel))
   (match &self (SupportsBoth $rule $left $right $claim)
          (let* (($a (ProofNeeds $observer $epoch $left $fuel))
                 ($b (ProofNeeds $observer $epoch $right $fuel))
                 ($joined (union-atom $a $b)))
                (unique-atom $joined))))

(= (MinimalNeedSets $sets)
   (let* (($needed (superpose $sets))
          ($smaller (collapse (StrictRootSubsets $needed $sets))))
         (if (== $smaller ()) $needed (empty))))

(= (MinimalProofNeeds $observer $epoch $claim $fuel)
   (let $sets (collapse (ProofNeeds $observer $epoch $claim $fuel))
        (MinimalNeedSets $sets)))

(= (ProofNeedFrontiers $observer $epoch $claim $fuel)
   (let* (($sets (collapse (ProofNeeds $observer $epoch $claim $fuel)))
          ($minimal (collapse (MinimalNeedSets $sets))))
         (Frontiers $sets $minimal)))
