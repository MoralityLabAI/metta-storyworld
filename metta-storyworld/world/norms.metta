; Explicit norms and penalties.

(norm no-theft)
(norm-duty Guard1 enforce-order)

(forbidden-action steal)
(required-response Guard1 arrest visible-thief)

(violation-label steal theft)
(violation-penalty theft jail)

(trust-impact theft witnessed -0.60)
(trust-impact theft victim-only -0.35)
(trust-impact fair-trade completed 0.10)
