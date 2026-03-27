; High-level step composition.
; Each step is explicit: validate, apply, project visibility, score, and record.

(= (step-world $actor $action)
   (do
     (add-atom &self (step-record $actor $action))
     (apply-action $action)
     (project-step-visibility $action)
     (apply-trust-deltas)
     (score-world)
     (advance-episode-step)))

(= (project-step-visibility (steal $thief $victim $object))
   (propagate-observation (steal-event $thief $victim $object)))

(= (project-step-visibility (buy $buyer $seller $object $payment))
   (propagate-observation (buy-event $buyer $seller $object $payment)))

(= (project-step-visibility $action)
   noop)

(= (apply-trust-deltas)
   ; TODO: turn pending trust-delta facts into updated trusts once the mutation/query API is fixed.
   trust-deltas-recorded)

(= (advance-episode-step)
   ; TODO: replace with concrete integer update once the chosen runtime API is pinned down.
   episode-step-advanced)
