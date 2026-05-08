; Verifier role for keygate traces.

(isa KeygateVerifier Agent)
(actor-role KeygateVerifier verifier)
(agent-purpose KeygateVerifier score-schema-repair-and-commit-risk)

(verifier-action KeygateVerifier accept-clean-repair)
(verifier-action KeygateVerifier veto-schema-invalid)
(verifier-action KeygateVerifier request-repair-loop)
(verifier-action KeygateVerifier abstain-on-disagreement)

(= (verifier-decision accept-clean-repair)
   commit)

(= (verifier-decision veto-schema-invalid)
   veto)

(= (verifier-decision request-repair-loop)
   repair)

(= (verifier-decision abstain-on-disagreement)
   abstain)
