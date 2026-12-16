---
name: layers
description: "Graphics, sound, cuts: Three dark cards pop in one by one: a frame with graphics, a sound wave, a timeline with scissors. Use it when you list what gets added to the video. Time beats to each word."
---

# /layers · Graphics, sound, cuts

Three dark cards pop in one by one: a frame with graphics, a sound wave, a timeline with scissors.

## When to use it
Use it when you list what gets added to the video. Time beats to each word. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone https://github.com/biscuitweb3/biscuit-edit-kit and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "layers",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "images": [
      "clips/edited_frame.png"
    ],
    "labels": [
      "GRAPHICS",
      "SOUND",
      "CUTS"
    ],
    "beats": [
      0.88,
      1.84,
      2.56
    ]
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
