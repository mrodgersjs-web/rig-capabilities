# Brand pointer

No palette is copied into this lane. The visual steps read live brand tokens at their source each time.

## Pointer

- Live tokens: the RIG design system read by the design-studio-os skill (owner of brand values).
- Repo style notes: doctrine/visual_style.yaml in rig-linkedin-studio-luca, read-only.
- A step that needs a color reads it there and writes the read date into the brief.

## Read on

2026-11-10 (this build read the pointer targets only; no values were copied).

## Values read

- None copied. Each brief records the token names it used and the date it read them.
- If the token source cannot be read, the brief says no_source and the visual waits.
- A hard-coded hex in a brief fails lv-visuals-check.
