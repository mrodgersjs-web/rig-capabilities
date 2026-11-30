# Outcome or death, applied to this meta's steps

## Rule

From doctrine/mike-time-protocol.md: a routine or build with 14 days of zero outcome is paused, and after 4 weeks of zero outcome it is deleted. An outcome is a saved deliverable with a receipt, not a run count or activity.

## Applied to steps

- A step whose output artifact was not produced in 14 days of scheduled runs is paused and listed in the kill list with kind step.
- A format with no measured post in 14 days is paused; after 4 weeks it is retired from plan/matrix.json.
- A pillar with no approved draft in 4 weeks is retired from plan/pillars.json by a dated lesson.
- Retiring a step moves its file to backup and its row in the manifest to retired; it is not silently deleted.
- An empty_ok slot is an outcome of the plan step, so the plan step is never killed for leaving slots empty.
