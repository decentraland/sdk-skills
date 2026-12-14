# Cutting footage: which moments, in what order, on what beat

Read before writing an `Edit` from recordings (rungs 1–2 of `{baseDir}/references/video-capture.md`). Rendering and verifying are in `{baseDir}/references/video-posts.md`. Distilled from the Decentraland social team's gameplay-clips and game-trailer skills (Dec 2026), whose trailer rules come from a frame-by-frame study of 12 Nintendo Indie World trailers.

## Every second is live action

Each shot shows the player's avatar doing the game's core action, moving through the world, in a full-body or three-quarter view at about 20–45 % of the frame height. **Dead space** is cut, even inside a continuous take:

- the avatar standing still, even while the camera orbits it or a HUD timer ticks;
- a still camera on a still scene;
- a loading screen, menu, map, inventory, settings panel, black frame, chat window or notification over the action;
- fumbling: the camera swinging back and forth, walking into a wall, waiting for a spawn;
- the avatar on the spot: bouncing on one platform in a jumping or racing game is not travel. Keep the stretches where it goes from one place to the next.

Trim each cut so the movement starts on its first frame. Recordings often open or end on a previous run's end screen: find the first clean frame at 10 fps. Screen every chosen window for what stays out: other players' names (game banners such as "[name] WON THIS MATCH" too), chat, wallet addresses, the desktop dock, video-player controls, and any outcome banner that would give away a later payoff.

**Show the game, done by the player.** Pick the moment that shows what the game is about, done by the player's own avatar, over one dominated by a visual effect or someone else's avatar (from the social team's feedback: Shroom Zoom = jumping across mushrooms, not the star portal). Social games sell people: give the trailer at least one 3–6 s take of avatars playing together.

## Finding the moments

- Work from the `footage_index.py` sheets. For a long recording, make a 640×360, 10 fps proxy and search on it; cut the finals from the original.
- Flashes and explosions show up as brightness spikes: `ffprobe -f lavfi -i "movie=proxy.mp4,fps=2,signalstats" -show_entries frame_tags=lavfi.signalstats.YAVG -of csv=p=0`, then confirm each spike by eye (some are respawn fades or banners).
- Once the creator explains a cue (a ring under the avatar before a hit, a splash on impact), search the whole recording for it.
- Gather twice as many candidates as shots and rate each 1–5 for intensity. Motion alone is not interest: a camera whip scores high and makes a weak hook.
- Every rule, cause or number a card states comes from the game's own on-screen text, the design docs or the creator (the skill's no-invented-facts rule). Ask when the footage alone suggests it.

## Footage posts and Shorts: tease, build, pay off

| Part | Job |
|---|---|
| **Hook** (0–3 s) | the post's peak moment, mid-action, cut **before it resolves** (the avatar in the air, the car sliding at the wall). The post's hook card sits on it. |
| **Story** | the build-up, beats rising in intensity (each rated at least as high as the one before), something new every 2–3 s |
| **Payoff** (last ~20 %) | the resolution the hook teased, played in full. A result screen may hold for under 1 s. |
| **Outro** | a loop back into frame 0 (rewatches count), a cliffhanger, or an open question the post text asks |

Aim for 10–20 s; a strong 15 s cut beats a padded 29 s one. Frame 0 and the first 5 s hold only beats rated 3 or more. Say it plainly when the footage supports fewer posts than planned rather than reusing a moment.

## The trailer cut (≤ 30 s)

| Act | Time | Beats per shot | What goes here |
|---|---|---|---|
| Hook | 0–2 s | 2 | the best shot in the whole trailer, people in motion (the Foundation's first-3-seconds ask) |
| Lift | 2–6 s | 2–4 | one establishing shot, at most one callout |
| Title card | ~4–6 s | 2–4 | the logo, landing on or just before the music's drop |
| Montage | to the end card | 1–2 | the 6–12 strongest shots, neighbours from different moments, alternating colour and energy, rising |
| Button | 1–2 s | 2–8 | a held hero shot, a white flash or a hard stop: never a 0.5 s shot straight into the logo |
| End card | 3–4 s | 6–8 | lockup or wordmark, one line, the link; the music resolves underneath |

- **Frame 1 is gameplay.** Nobody in the study opened on a logo or a studio card.
- **Pace follows genre:** *fast* (action, racing, party, sandbox) cuts every 1–2 beats from the start; *even* (cozy, building, social hangout, RPG) cuts on bar lines, 2.3–3.3 s shots; *slow burn* (horror, mystery, puzzle) holds 3–5 s shots up front and accelerates late or never. Pick one and say which in the report.
- **Callouts** are 2–5 word pills, at most two in a 30 s cut, each on a shot that shows exactly that feature, on screen for about 0.5 s + 0.3 s per word.
- **Real speed.** A footage post or Short of slow traversal can take `rate: 1.5` (the speed the social clips use); never a dialogue or a UI moment someone has to read.
- Effects stay at hard cuts, one flash or punch on the key beat, and the card fades.

## Music and the beat grid

Music whose licence covers the use (`video-posts.md` > Audio). Measure the tempo rather than trusting a stated BPM (a track called 128 BPM measured about 133): with `librosa` (ask before installing it),

```python
import sys, librosa, numpy as np
y, sr = librosa.load(sys.argv[1], sr=None, mono=True)
_, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
beat, first = np.polyfit(np.arange(len(beats)), beats, 1)   # linear fit: the steady grid
print(f"{60 / beat:.2f} BPM, beat {beat:.4f} s, first beat at {first:.3f} s")
```

Set `music.trimStart` to a downbeat (`first + n·beat`) a bar or two before the drop, so the drop lands on the title card or the first montage shot. Then every shot boundary in the `Edit` is a whole number of beats: `from`/`to` = `round(k · beat · 30) / 30` (frames at 30 fps, within 17 ms of the beat). Count beats before choosing shots so the body ends on a phrase line and the end card starts on a downbeat.

## Framing for 9:16

A cover crop keeps the middle third (about 32 %) of a 16:9 take, which makes the avatar about 1.8× bigger: prefer takes where the camera is pulled back, and set `focus` on the avatar and the action. Full-bleed only, never a blurred-fill window (the social team's call, Dec 2026). Keep text inside the safe zone in `video-posts.md`. The profile grids of Reels and TikTok crop the cover to about 3:4, so frame 0's subject sits in the centre.

## Platform UI in old footage

Footage recorded before anyone pressed U shows the left nav bar, the chat box and "Press Enter to chat" at the bottom left, the top-left location panel and side panels. Export one full-resolution frame per recording (layouts differ by game and display) and remove them with `zoom` + `focus` on the source: `focus: [100, 0]` keeps the top-right corner fixed and pushes the left and bottom edges out, so `zoom` = 1 / (the share of the width that remains). The 16:9 and 9:16 cuts share one `focus`, which also places the 9:16 cover crop, so `[100, 0]` slides the vertical cut to the right edge. Read the vertical sheet too: where the avatar leaves that crop, trade some zoom for a focus nearer the avatar (a centre 9:16 crop drops the edge panels by itself), or pick another window. Keep the game's own HUD where it explains the game. Then read a sheet of the render: nothing of the platform's UI at any edge. Record the next session with the UI hidden instead (`video-capture.md` > Hide the platform UI).
