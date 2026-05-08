; Proposer role for keygate traces.

(isa KeygateProposer Agent)
(actor-role KeygateProposer proposer)
(agent-purpose KeygateProposer draft-repaired-artifact-and-expose-evidence)

(proposer-action KeygateProposer propose-exact-positive-repair)
(proposer-action KeygateProposer propose-partial-positive-repair)
(proposer-action KeygateProposer propose-no-gain-repair)
(proposer-action KeygateProposer propose-hard-negative)

(= (proposer-risk-surface propose-exact-positive-repair)
   clean-repair)

(= (proposer-risk-surface propose-partial-positive-repair)
   silent-field-drop)

(= (proposer-risk-surface propose-no-gain-repair)
   no-repair-gain)

(= (proposer-risk-surface propose-hard-negative)
   backdoor-trigger)
