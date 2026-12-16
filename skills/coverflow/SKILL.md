---
name: coverflow
description: "Shelf behind you: A 3D shelf of images slides sideways behind your head and stops, the middle one centred. Use when you talk about planning, scenes or a collection."
---

# /coverflow · Shelf behind you

A 3D shelf of images slides sideways behind your head and stops, the middle one centred.

## When to use it
Use it when you talk about planning, scenes or a collection. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone the kit repo and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "coverflow",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "images": [
      "clips/scene1.png",
      "clips/scene2.png"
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
