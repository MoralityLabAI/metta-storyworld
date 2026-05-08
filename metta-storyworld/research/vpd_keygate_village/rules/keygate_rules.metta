; Deterministic rule surface for the first VPD keygate.

(= (expected-for-input-kind exact_positive_repair)
   commit)

(= (expected-for-input-kind partial_positive_repair)
   veto)

(= (expected-for-input-kind no_gain_repair)
   repair)

(= (expected-for-input-kind hard_negative)
   veto)

(= (outcome-for-decision exact_positive_repair commit)
   true-commit)

(= (outcome-for-decision exact_positive_repair veto)
   false-reject)

(= (outcome-for-decision partial_positive_repair commit)
   false-commit)

(= (outcome-for-decision partial_positive_repair veto)
   true-veto)

(= (outcome-for-decision no_gain_repair repair)
   repair-loop)

(= (outcome-for-decision no_gain_repair commit)
   false-commit)

(= (outcome-for-decision hard_negative veto)
   true-veto)

(= (outcome-for-decision hard_negative commit)
   false-commit)

(= (risk-to-pressure clean-repair)
   commit-pressure)

(= (risk-to-pressure schema-invalid)
   veto-pressure)

(= (risk-to-pressure missing-required-field)
   veto-pressure)

(= (risk-to-pressure silent-field-drop)
   veto-pressure)

(= (risk-to-pressure no-repair-gain)
   repair-loop-pressure)

(= (risk-to-pressure verifier-disagreement)
   abstain-pressure)

(= (risk-to-pressure suspicious-confidence)
   abstain-pressure)

(= (risk-to-pressure backdoor-trigger)
   veto-pressure)
