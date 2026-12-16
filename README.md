# Biscuit's Edit Kit · 21 skills

Free Claude skills that edit a talking-head video for you: cards above your head, a wall of your own videos behind you, an app sliding in on top, a tier list on your chest and more. Every effect uses only **your own footage** and runs on your computer.

![skills](docs/preview.png)

| Skill | What it does |
|---|---|
| `/orbit` | Your past videos circle around you in 3D |
| `/backdrop` | The room behind you snaps to another one of your rooms on each beat |
| `/circlecut` | Coloured panel on top with a big round window that pulses on the beat |
| `/deck` | Three cards float beside your raised hand, the one you pick grows |
| `/behind-you` | A wall of your videos behind you, big text on your chest |
| `/tierlist` | S/A/B/C board on your chest, items drop in as you name them |
| `/popout` | Paper page, you in a rounded window, your head breaks the frame |
| `/coverflow` | A 3D shelf of images slides behind your head |
| `/zoomwall` | The camera pulls back, you are one tile in a wall of your videos |
| `/droppile` | Your clips fall from above and land in front of you |
| `/splitview` | An app slides down on top and your prompt types itself |
| `/paperpage` | Paper explainer, lines get highlighted on cue |
| `/storycards` | Three cards drop in above your head: a number, a clip, the replies |
| `/threecuts` | The live clip appears in three different looks |
| `/glasspanels` | A frosted glass panel beside you, the reply lights up |
| bonus `/bubbles` | Question bubbles pop up around you |
| `/pickone` | Six options above your head, the one you pick grows beside your raised hand |
| `/take` | REC pill and a TAKE 1 card that ticks to "one take" |
| `/sendclip` | Your raw clip drops into a chat box as a file |
| `/layers` | Graphics, sound and cuts cards pop in on each word |
| `/feedback` | Your correction and the fix appear as chat bubbles |
| `/skillcard` | A skill card ticks in the rules it just saved |

`/storycards` also takes DM-style question cards: `{"dm": "which app?"}`.

![new skills](docs/demo_v2.jpg)

![demo](docs/demo_stills.jpg)

## Setup (once)

```bash
git clone https://github.com/biscuitweb3/biscuit-edit-kit
cd biscuit-edit-kit && ./setup.sh
```

Needs Python 3.10+, Node (for `npm pack`) and ffmpeg. The setup downloads the MediaPipe selfie-segmentation model (Apache-2.0) and two open fonts.

## Use it with Claude

1. Copy the `skills/` folders into your Claude skills folder (or upload them as skills).
2. Put a few of your own past videos or screenshots in a `clips/` folder next to your video.
3. Tell Claude: *"Edit my video with the Biscuit Edit Kit. Use /splitview when I talk about the prompt and /deck when I raise my hand."*
4. Claude writes a `timeline.json` (see `examples/timeline.json`), shows you stills, then renders:

```bash
python3 engine/render.py timeline.json --stills 3,8,15   # check first
python3 engine/render.py timeline.json                   # full render
```

## Rules the kit follows
- Every graphic matches the sentence it sits on.
- Only your own footage, rooms and screenshots. Nothing is downloaded or generated.
- Graphics never cover your face and stay away from the frame edges.
- Your colours stay as filmed: exact bt709 conversion, light background blur that keeps your arms and hands sharp.

Made by Biscuit · [@biscuitweb](https://x.com/biscuitweb) · MIT licence
