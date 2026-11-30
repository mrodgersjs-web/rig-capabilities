# A step never writes its own scored input

## Fabrication risk

A step that authors the input it is then scored on can make any score it wants. Its accurate-looking output proves nothing about a real read. In this lane that would look like a measure step writing the own-history rows it then summarises, or a gate step writing the claims table it then lints.

## Allowed inputs

- Test fixtures marked SYNTHETIC (fixtures are allowed because nobody claims they are real) in redcontrols/, calibrate/ and evals/.
- Real records: Eden post rows, Social Fetch reads, the repo golden set.
- Files written by an earlier, different step, with that step named in the record.
- Mike's own words read from his messages.
