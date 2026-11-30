# A judge change voids prior passes

## Voids

- A new judge model or version voids every pass it did not produce.
- A sampler change (temperature, sample count, cache setting) voids prior passes.
- A bar or threshold change in gates/thresholds.json voids prior passes.
- An approval bound to a voided pass is void with it.

## Re-gate in the same window

When a void happens, every draft still waiting in a packet is re-run through the full chain before its slot, in the same working window, not at slot time. A draft that cannot be re-gated in time is held and its slot becomes empty_ok. The voiding change and the re-run are both logged with dates so a later reader can see which passes belong to which judge.
