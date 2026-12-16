---
name: skillcard
description: "Skill updated: A skill card with an "updated" dot; each saved rule ticks in one by one. Use it on "the skill gets better for next time". Rows are the rules that were saved."
---

# /skillcard · Skill updated

A skill card with an "updated" dot; each saved rule ticks in one by one.

## When to use it
Use it on "the skill gets better for next time". Rows are the rules that were saved. One effect per sentence; time `start` to the first word of the sentence and `end` to the start of the next one.

## Engine
This skill uses the Biscuit Edit Kit engine. If `engine/render.py` is not in the project, clone https://github.com/biscuitweb3/biscuit-edit-kit and run `./setup.sh` once.

## How Claude uses this skill
1. Get word timings for the video (any speech-to-text with word timestamps).
2. Add one entry to the `effects` list in the project's `timeline.json`:

```json
{
  "name": "skillcard",
  "start": 10.0,
  "end": 12.5,
  "params": {
    "skill": "my-video-skill",
    "rows": [
      "light blur ✓",
      "arms stay sharp ✓",
      "saved for next time ✓"
    ],
    "ticks": [
      0.5,
      0.9,
      1.3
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
