# The engagement window gates the action, not the sweep

## In window

- Comment drafts are prepared for the golden hour after a post goes live, when engaging matters most.
- The batch is presented for approval inside that window.
- An approved comment is acted on by the executor inside the window only.
- The daily caps in guard/caps.json apply.

## Out of window

The sweep that finds posts worth engaging runs at any time, including the overnight window. Findings outside the engagement window are still written to the target list and routed to their lane; they are simply queued for the next window instead of being dropped. A sweep that discards out-of-window findings loses work, and a sweep that acts on them breaks pacing, so the window only ever gates the action.
