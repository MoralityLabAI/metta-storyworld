; Separate partial observability module.
; The intent is that action rules emit events, then visibility projects them per observer.

(= (same-place $left $right)
   (and (at $left $place)
        (at $right $place)))

(= (location-of $entity)
   (match &self (at $entity $place) $place))

(= (for-each-visible-agent $place $fn)
   ; TODO: adapt this iterator helper to the concrete runtime.
   (match &self (at $agent $place) ($fn $agent)))

(= (visible-state $agent)
   (superpose
     (at $agent $place)
     (owns $agent $object)
     (visible-fact $agent $fact)))
