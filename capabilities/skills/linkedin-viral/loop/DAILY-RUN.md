# Daily run order (lv-run-daily)

1. lv-guard-preflight. STOP if identity, lane lock or doctrine hash fails.
2. lv-plan: read today's slots. STOP for the slot if it is empty_ok.
3. Hooks and draft for each due slot.
4. Visuals where the format needs one.
5. Gate chain. STOP for the draft at any fail or DEFERRED; it is held.
6. lv-gate-approval-packet. STOP: the packet waits for Mike's exact-text approval.
7. Measure: t+24h reads for posts that are due.
8. Engage: build the comment batch as a draft. STOP at the packet.
9. Write one coverage line, including when nothing happened. STOP.
