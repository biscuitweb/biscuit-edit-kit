---
name: take
description: "One take: A blinking REC pill and a TAKE 1 card; the card ticks to "one take" on the word you choose. Use it when you say you film in one take. Set tick_at to the word "take"."
---

# /take · One take

A blinking REC pill and a TAKE 1 card; the card ticks to "one take" on the word you choose.

## When to use it
Use it when you say you film in one take. Set tick_at to the word "take". One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone https://github.com/biscuitweb3/biscuit-edit-kit and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "take",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "take": 1,
    "done": "one take",
    "tick_at": 0.96
  }
}
```

3. Check a still first: `python3 engine/render.py timeline.json --stills 10.6`
4. Render: `python3 engine/render.py timeline.json`

## Rules
- Every graphic must match the sentence it sits on. If it doesn't illustrate the words, use a different skill.
- Use only the creator's own footage, rooms and screenshots (put them in `clips_dir`).
- Never cover the face. Keep graphics away from the frame edges.
- The person stays untouched: no colour change on the face, background blur stays light.
