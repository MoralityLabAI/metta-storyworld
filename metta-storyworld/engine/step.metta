(= (step-world $agent $action)
   (do
     (assert-can-attempt $agent $action)
     (apply-action $action)
     (propagate-observations)
     (apply-trust-deltas)
     (score-world)
     (append-trace $agent $action)))
