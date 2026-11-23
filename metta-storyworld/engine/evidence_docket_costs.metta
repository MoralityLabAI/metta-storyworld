; Load after evidence_docket.metta. The host supplies scoped DocketCheckCost facts.

(= (KnownDocketCheckCost $observer $epoch $record)
   (let* (($prices (collapse (match &self (DocketCheckCost $observer $epoch $record $cost) $cost)))
          (($only) (unique-atom $prices))
          (True (>= $only 0)))
         $only))

(= (DocketNeedCost $observer $epoch $records)
   (if (== $records ())
       0
       (let* ((($head $tail) (decons-atom $records))
              ($cost (KnownDocketCheckCost $observer $epoch $head))
              ($rest (DocketNeedCost $observer $epoch $tail)))
             (+ $cost $rest))))

(= (DocketPlansWithinCost $observer $epoch $docket $fuel $budget)
   (let* ((True (>= $budget 0))
          ($plan (MinimalDocketNeeds $observer $epoch $docket $fuel))
          ($cost (DocketNeedCost $observer $epoch $plan))
          (True (<= $cost $budget)))
         (CostedDocketPlan $cost $plan)))

(= (LowerDocketPlanCosts $cost $plans)
   (let* (((CostedDocketPlan $other $records) (superpose $plans))
          (True (< $other $cost)))
         $other))

(= (CheapestDocketPlans $observer $epoch $docket $fuel $budget)
   (let* (($plans (collapse (DocketPlansWithinCost $observer $epoch $docket $fuel $budget)))
          ($plan (superpose $plans))
          ((CostedDocketPlan $cost $records) $plan)
          ($lower (collapse (LowerDocketPlanCosts $cost $plans))))
         (if (== $lower ()) $plan (empty))))
