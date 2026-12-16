---
name: splitview
description: "App on top, you below: The screen splits: an app window slides down from the top and the prompt types itself, you keep talking on the bottom half. Use when you say what you type into an AI tool."
---

# /splitview · App on top, you below

The screen splits: an app window slides down from the top and the prompt types itself, you keep talking on the bottom half.

## When to use it
Use it when you say what you type into an AI tool. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone the kit repo and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "splitview",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "app": "Claude",
    "prompt": "topic: my editing setup\nwho it's for: creators who edit for hours",
    "reply": "Got it. Writing the script…"
  }
}
```

3. Check a still first: `python3 engine/render.py timeline.json --stills 10.6`
4. Render: `python3 engine/render.py timeline.json`

## Rules
- Use only the creator's own footage, rooms and screenshots (put them in `clips_dir`).
- Never cover the face. Keep graphics away from the frame edges.
- The person stays untouched: no colour change on the face, background blur stays light.
