---
name: pickone
description: "Pick one of six: Six of your options sit in a row above your head; when you raise your hand, the one you pick grows next to your finger and the others fade. Use it when you say you choose from several options (caption styles, covers, intros). Set pick_at to the moment your hand goes up."
---

# /pickone · Pick one of six

Six of your options sit in a row above your head; when you raise your hand, the one you pick grows next to your finger and the others fade.

## When to use it
Use it when you say you choose from several options (caption styles, covers, intros). Set pick_at to the moment your hand goes up. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone https://github.com/biscuitweb3/biscuit-edit-kit and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "pickone",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "images": [
      "clips/opt1.png",
      "clips/opt2.png",
      "clips/chosen.png",
      "clips/opt3.png",
      "clips/opt4.png",
      "clips/opt5.png"
    ],
    "pick": 2,
    "pick_at": 0.3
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
