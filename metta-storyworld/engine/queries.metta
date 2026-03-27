; Query helpers used by rules and orchestration.
; TODO: these forms may need small syntax updates for the active Hyperon build.

(= (has-violation $agent $label)
   (match &self (norm-violation $agent $label $event) True))

(= (exists-violation $label)
   (match &self (norm-violation $agent $label $event) True))

(= (count-facts $predicate)
   ; Placeholder aggregate hook. Keep explicit so Python can swap in a custom query path if needed.
   (fact-count $predicate))
