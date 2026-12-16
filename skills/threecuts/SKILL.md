---
name: threecuts
description: "Three versions: The live clip appears as three small cards with three different looks, one per beat. Use when a line with three things in it."
---

# /threecuts · Three versions

The live clip appears as three small cards with three different looks, one per beat.

## When to use it
Use it when a line with three things in it. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone the kit repo and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "threecuts",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "labels": [
      "BIG TITLE",
      "plain",
      "soft serif"
    ],
    "beats": [
      0.9,
      1.8,
      2.6
    ]
  }
}
```

3. Check a still first: `python3 engine/render.py timeline.json --stills 10.6`
4. Render: `python3 engine/render.py timeline.json`

## Rules
- Use only the creator's own footage, rooms and screenshots (put them in `clips_dir`).
- Never cover the face. Keep graphics away from the frame edges.
- The person stays untouched: no colour change on the face, background blur stays light.
