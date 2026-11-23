; Immutable public navigation for a courier carrying a dispatch.
; The host supplies CourierArc, CourierPermitOffice, CourierDepot, and CourierDesk facts.

(= (CourierSuccessors (CourierState $from $permit $cargo))
   (let True (not (== $cargo Delivered))
        (match &self (CourierArc $from $to Open)
               (CourierTransition (Move $to) (CourierState $to $permit $cargo)))))

(= (CourierSuccessors (CourierState $from HasPermit $cargo))
   (let True (not (== $cargo Delivered))
        (match &self (CourierArc $from $to PermitOnly)
               (CourierTransition (Move $to) (CourierState $to HasPermit $cargo)))))

(= (CourierSuccessors (CourierState $site NoPermit $cargo))
   (let True (not (== $cargo Delivered))
        (match &self (CourierPermitOffice $site)
               (CourierTransition IssuePermit (CourierState $site HasPermit $cargo)))))

(= (CourierSuccessors (CourierState $site $permit Waiting))
   (match &self (CourierDepot $site)
          (CourierTransition Collect (CourierState $site $permit Carrying))))

(= (CourierSuccessors (CourierState $site $permit Carrying))
   (match &self (CourierDesk $site)
          (CourierTransition Deliver (CourierState $site $permit Delivered))))

(= (ReplayCourierPlan $state $plan)
   (if (== $plan ())
       $state
       (let* ((($action $rest) (decons-atom $plan))
              ((CourierTransition $action $next) (CourierSuccessors $state)))
             (ReplayCourierPlan $next $rest))))
