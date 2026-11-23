; Load after evidence_proofs.metta. The host alone emits CheckedRecord facts.

(= (ReceiptedEvidence $observer $epoch (Evidence $record $root))
   (match &self (CheckedRecord $observer $epoch $record $root) Accepted))

(= (ReceiptedEvidence $observer $epoch (Because $rule $proof))
   (ReceiptedEvidence $observer $epoch $proof))

(= (ReceiptedEvidence $observer $epoch (Because $rule $left $right))
   (let Accepted (ReceiptedEvidence $observer $epoch $left)
        (ReceiptedEvidence $observer $epoch $right)))

(= (SupportWithReceipts $observer $epoch $claim $fuel)
   (let $proof (Support $observer $claim $fuel)
        (let Accepted (ReceiptedEvidence $observer $epoch $proof) $proof)))
