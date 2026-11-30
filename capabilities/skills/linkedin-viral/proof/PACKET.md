# Proof packet, linkedin-viral v20

## Verifier output

```
v20-verify build linkedin : FAIL
  design: versions=20 layers=200 steps=76
  root: /Users/rig128gb/rig-builds/v20-metaskills/staging/linkedin
  per-version layer passes: v1=10/10 v2=10/10 v3=10/10 v4=10/10 v5=10/10 v6=10/10 v7=10/10 v8=10/10 v9=10/10 v10=10/10 v11=10/10 v12=10/10 v13=10/10 v14=10/10 v15=10/10 v16=10/10 v17=10/10 v18=10/10 v19=10/10 v20=6/10
  VERSION REACHED: v19 of 20
  steps with clean SKILL.md: 76/76   meta card ok: True   canvas: canvas/board.json
  layer v20 L7 proof/PACKET.md :: FAILED v20:heading proof/PACKET.md
  layer v20 L8 proof/V0-V20.md :: FAILED test -f proof/V0-V20.md
```

## Lint outputs

- receipts/v02-lints.txt: sections 0 fail, descriptions 0 fail, duplicates 0, steps_checked 76
- tools/scan-no-send.sh: hits=0
- harden/BANNED-SCAN.txt, NAME-SCAN.txt, SECRET-SCAN.txt: hits=0 each
- harden/RERUN.txt: identical=yes over runs=2

## Red runs

- redcontrols/RED-RUN.txt: 9 tools, every one exit=1

## Green runs

- redcontrols/GREEN-RUN.txt: 9 tools, every one exit=0

## File hashes

- 482193245d030da34b398d5cfb4823a7d6ec74a04b8878871855828fae58cd5f  meta/linkedin-viral/SKILL.md
- 3394932d1d8e1e7c2828b1f6cbc736d1594f6b663e9eb51a8c8767d1cecf3167  meta/steps.manifest.json
- 38ad018c84fd218ff69f4bb0330e07e39a9665f2607374e99072a56d1705a881  gates/chain.json
- e4a43714d3f79a181b0b079d1eda802fed4ffd69d548ff3cf06e951e6ceac4e1  guard/DOCTRINE-DIGEST.md
- 8fdab6dc8c127d2c16460a78f70da66e81bcf8bc448a19b831721e0e736f7bb9  redcontrols/RED-RUN.txt
- 4da7ae52e3aea16a5a7acba4ea6d30c49037eea6d97fa6d1573bbbce9d7e0b1a  redcontrols/GREEN-RUN.txt
- 1a84ac154183a39eb7801594d25e63a08cf26961a6406c50777d8c1a2689cd75  harden/RERUN.txt
