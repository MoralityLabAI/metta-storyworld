; Repairer role for keygate traces.

(isa KeygateRepairer Agent)
(actor-role KeygateRepairer repairer)
(agent-purpose KeygateRepairer normalize-artifact-or-report-no-gain)

(repairer-action KeygateRepairer preserve-valid-fields)
(repairer-action KeygateRepairer insert-missing-required-field)
(repairer-action KeygateRepairer request-more-evidence)
(repairer-action KeygateRepairer mark-no-gain)

(= (repairer-result preserve-valid-fields)
   repaired-valid)

(= (repairer-result insert-missing-required-field)
   repaired-valid)

(= (repairer-result request-more-evidence)
   repaired-invalid)

(= (repairer-result mark-no-gain)
   repaired-invalid)
