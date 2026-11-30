# Research budget

## Read budget per run

- Social Fetch: at most 20 read requests per run across all research steps, logged with request name and purpose.
- Eden records: one list read per profile per run.
- Public web: at most 10 page fetches per run for fact sheets.
- When the budget is spent the step writes what it has, marks the rest no_source and stops; it does not borrow from tomorrow.

## Verify at source

A number is quoted in a draft or scorecard only after it was read at its source record in this run or a dated earlier run inside the staleness window. A number relayed by another lane, a memory page or a skill library is a lead, not a value. The claims table stores the source path and read date beside the number, and claim_lint fails a number that has neither.
