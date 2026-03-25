(= (apply-action (buy $buyer $seller $obj $pay))
   (do
     (remove-atom (owns $seller $obj))
     (remove-atom (owns $buyer $pay))
     (add-atom (owns $buyer $obj))
     (add-atom (owns $seller $pay))
     (new-event (trade-event $buyer $seller $obj $pay))))
