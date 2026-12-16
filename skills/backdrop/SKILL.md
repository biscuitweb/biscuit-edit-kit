---
name: backdrop
description: "Scene switch: You keep talking while the room behind you snaps to another one of your rooms on each beat. The desk stays real. Use when short punchy lines with 2-3 beats."
---

# /backdrop · Scene switch

You keep talking while the room behind you snaps to another one of your rooms on each beat. The desk stays real.

## When to use it
Use it when short punchy lines with 2-3 beats. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone the kit repo and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "backdrop",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "rooms": [
      "clips/room1.png",
      "clips/room2.png"
    ],
    "beats": [
      0,
      0.7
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
