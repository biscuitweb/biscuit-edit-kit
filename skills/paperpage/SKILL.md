---
name: paperpage
description: "Paper explainer: A paper page: the idea is written on top and lines get highlighted on cue, you talk in a rounded window below. Use when you explain a list or a script."
---

# /paperpage · Paper explainer

A paper page: the idea is written on top and lines get highlighted on cue, you talk in a rounded window below.

## When to use it
Use it when you explain a list or a script. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone the kit repo and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "paperpage",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "title": "SCRIPT",
    "lines": [
      {
        "text": "HOOK 1 · the first line",
        "mark": true
      },
      {
        "text": "step one · step two"
      },
      {
        "text": "HOOK 2 · the middle line",
        "mark": true
      }
    ],
    "highlights": [
      2.4,
      3.6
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
