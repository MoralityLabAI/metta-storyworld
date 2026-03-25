(= (observe $agent (theft-event $thief $victim $obj))
   (if (same-place $agent $thief)
       (add-atom (knows $agent (stole $thief $obj)))
       (nop)))
