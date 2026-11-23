; The host projects Witness facts for each observer and supplies a current snapshot.
; Zero permits direct evidence. Every backward rule consumes one Succ layer.

(= (Support $observer $claim $fuel)
   (match &self (, (Witness $observer $claim $record)
                   (RecordState $record current)
                   (RecordRoot $record $root))
          (Evidence $record $root)))

(= (Support $observer $claim (Succ $fuel))
   (match &self (Supports $rule $premise $claim)
          (let $proof (Support $observer $premise $fuel)
               (Because $rule $proof))))

(= (Support $observer $claim (Succ $fuel))
   (match &self (SupportsBoth $rule $left $right $claim)
          (let $left-proof (Support $observer $left $fuel)
            (let $right-proof (Support $observer $right $fuel)
                 (Because $rule $left-proof $right-proof)))))
