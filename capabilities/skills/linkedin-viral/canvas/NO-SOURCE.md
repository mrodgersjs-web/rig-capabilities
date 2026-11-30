# Stat cards print no_source, never a zero

## Never a zero

A stat card on the lane board shows a number only when a measured read exists with its read path and read date. When there is no read, the card's value is the literal string no_source and its note gives the reason. A zero is a measurement; printing zero for a missing read tells Mike something false about his own profile.

## Reasons

- no_read_yet: the measuring step has not run for this window.
- surface_lacks_field: Eden or Social Fetch does not carry the field.
- budget_spent: the read budget in research/BUDGET.md ran out first.
- stale: the last read is older than research/staleness.json allows.
- population_empty: the query ran on an empty population, so a zero would not be a finding.
