# When hosted Jev cannot answer

A typed judgment in this lane comes from hosted Jev. When it does not come back, the step does not guess, does not self-certify and does not swap in a frontier model's opinion.

## Provider probe first

- Before calling a failure a gate verdict, send one real completion to the provider (skill provider-probe-first).
- If the probe fails, the problem is the provider, not the draft, and no gate result from that window is trusted.
- Write the probe command and its exit code into the gate record.

## Record DEFERRED

- The check's status in drafts/<id>/gate.json becomes DEFERRED with the time, the error text and the decision id if one exists.
- A DEFERRED check counts as a hold under gates/chain.json on_fail.
- The pre-slot report shows DEFERRED in plain words beside the draft, never a blank or a pass.

## Hold the draft

- The draft status stays held; the slot ledger moves to held with the gate record as evidence.
- The next run re-runs the whole chain on the same sha12 once hosted Jev answers the probe.
- If the slot time passes while held, the slot becomes empty_ok and is re-planned, which is a correct outcome and not a failure of the lane.
