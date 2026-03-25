(= (apply-action (move $agent $from $to))
   (do
     (remove-atom (at $agent $from))
     (add-atom (at $agent $to))
     (new-event (move-event $agent $from $to))))
