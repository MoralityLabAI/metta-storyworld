(= (apply-action (arrest $guard $suspect))
   (if (has-violation $suspect steal)
       (do
         (move-entity $suspect Jail)
         (new-event (arrest-event $guard $suspect)))
       (new-event (failed-arrest $guard $suspect))))
