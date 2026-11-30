# Pacing conditions on the executor

This meta writes notes and lists; it never acts on LinkedIn. These are the conditions the executor (Mike, or linkedin-site-mechanics under his gate) must meet when acting on an approved packet.

## Executor conditions

- Human pacing: 3 to 10 minutes between notes or DMs, no bursts (doctrine/linkedin-safety.md line 11).
- Up to 20 connection requests with a note per day unless the invitation-limit banner shows.
- Comments at most five a day, each different.
- one lane at a time: if another LinkedIn lane holds the lock, wait or skip.
- Identity confirmed as mike-rodgers-ai before the first action.
- Never act inside quiet hours on pings to Mike; never retry a failed action in a loop.

## Stop signals

Any signal in guard/stop-signals.json (login redirect, checkpoint, HTTP 999, CAPTCHA, unusual activity, invitation limit, silent failure) stops the executor for the day. The stop is logged and reported; no retry, no switch to another account and no workaround.
