# Brier score for band predictions

## Formula

For each joined pair, p is the probability the prediction gave its band and hit is 1 when the t+24h outcome landed in that band, 0 otherwise. Brier is the mean of (p minus hit) squared over all pairs. Zero is a perfect forecaster; 0.25 is what a constant 0.5 guess scores. Lower is better, and the number means nothing below the minimum sample in calibrate/min-sample.json.

## Inputs

- calibrate/predictions.jsonl, rows matching calibrate/prediction.schema.json, written before approval.
- research/own-history.jsonl t+24h rows as the outcome side.
- calibrate/join.spec.json for the key, the window and what happens to a missing outcome.

## Repo module

The repo rig-linkedin-studio-luca carries scoring/brier.py and scoring/calibration.py. This lane reads it read-only as the reference for the arithmetic and does not import or edit it; calibrate/run.py reimplements the one formula so the fixture can prove it without the repo on the path.
