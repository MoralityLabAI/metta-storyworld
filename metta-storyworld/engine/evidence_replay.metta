; Replay a supplied proof against the current observer snapshot and depth.
; Each step matches the named rule or record in the current store.

(= (RecheckEvidenceProof $observer $claim $fuel (Evidence $record $root))
   (match &self (, (Witness $observer $claim $record)
                   (RecordState $record current)
                   (RecordRoot $record $root))
          (Evidence $record $root)))

(= (RecheckEvidenceProof $observer $claim Zero (Because $rule $proof)) (empty))
(= (RecheckEvidenceProof $observer $claim Zero (Because $rule $left $right)) (empty))

(= (RecheckEvidenceProof $observer $claim (Succ $fuel) (Because $rule $proof))
   (match &self (Supports $rule $premise $claim)
          (let $checked (RecheckEvidenceProof $observer $premise $fuel $proof)
               (Because $rule $checked))))

(= (RecheckEvidenceProof $observer $claim (Succ $fuel) (Because $rule $left $right))
   (match &self (SupportsBoth $rule $left-claim $right-claim $claim)
          (let* (($checked-left (RecheckEvidenceProof $observer $left-claim $fuel $left))
                 ($checked-right (RecheckEvidenceProof $observer $right-claim $fuel $right)))
                (Because $rule $checked-left $checked-right))))
