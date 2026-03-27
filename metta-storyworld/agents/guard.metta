; Guard-specific policy hints.

(policy-note Guard1 "Arrest only when a violation is visible.")
(candidate-action Guard1 (arrest Guard1 Bob))
(candidate-action Guard1 (move Guard1 Market Jail))
