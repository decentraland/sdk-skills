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

- Work from the `footage_index.py` sheets. For a long recording, make a 640×360, 10 fps proxy and search on it; cut the finals from the original. Label any sheet you build yourself with Pillow: some ffmpeg builds lack `drawtext` (Sky Chaser, 2026-12-14).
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

Music whose licence covers the use (`video-posts.md` > Audio). Measure the tempo rather than trusting a stated BPM (a track called 128 BPM measured about 133), with `librosa` and `scipy` (ask before installing them; `uv run --with librosa --with scipy` installs nothing globally).

**Lock the grid to the kick drum.** `librosa.beat.beat_track` gets the tempo right but its phase can sit 0.1–0.25 s off on a track with dense 16th-note hats (residual 211 ms on Sky Chaser's BalloonDrift.05, 2026-12-14), which puts every cut audibly late. Fit the beat on kick attacks instead:

```python
import sys, librosa, numpy as np
from scipy.signal import butter, sosfilt, find_peaks
y, sr = librosa.load(sys.argv[1], sr=None, mono=True)
rough = 60 / float(np.atleast_1d(librosa.beat.beat_track(y=y, sr=sr)[0])[0])      # beat_track: tempo only, its phase drifts
bass = np.abs(sosfilt(butter(4, 120, "low", fs=sr, output="sos"), y))           # kick band
env = bass[: len(bass) // 64 * 64].reshape(-1, 64).max(1); t = np.arange(len(env)) * 64 / sr
pk, _ = find_peaks(env, height=0.35 * env.max(), distance=int(0.6 * rough * sr / 64))
kicks = np.array([t[p - np.argmax(env[p::-1] <= 0.5 * env[p])] for p in pk])  # attack: back to half height
n = np.round((kicks - kicks[0]) / rough); beat, first = np.polyfit(n, kicks, 1)
print(f"{60 / beat:.2f} BPM, beat {beat:.4f} s; kicks:", np.round(kicks, 3).tolist())
```

A track whose tempo drifts (this one: 0.500–0.504 s a beat) is fitted on the kicks inside the window you cut, or cut on the measured kicks themselves.

**Find the drop and set `music.trimStart`.** The drop is the kick where the full band returns after a breakdown, a bar or two where the bass envelope goes flat. `trimStart` = drop − 4.0 s lands it on the title card (4–6 s in the trailer template); a second breakdown later in the window makes the button. Every shot boundary then sits on a kick: `from`/`to` = `round((kick − trimStart) · 30) / 30` (frames at 30 fps, within 17 ms). Count beats before choosing shots so the body ends on a phrase line and the end card starts on a downbeat.

**Picking a punchy track** among several (a game's soundtrack, a library search): average RMS loudness and onset strength per bar (`librosa.feature.rms`, `librosa.onset.onset_strength`) and pick the track with dense hits across bars and a clear breakdown → drop.

**Verify the sync in the render**, not the edit: `ffmpeg -i <render>.mp4 -vn -ac 1 sync.wav` (librosa does not read MP4), run the kick detector on it, and check every cut is within one frame (≤ 33 ms) of a kick (Sky Chaser: −29 … +10 ms). One outlier where the source's kick is soft is the music, not the cut: read the source at that spot before moving anything.

## Framing for 9:16

A cover crop keeps the middle third (about 32 %) of a 16:9 take, which makes the avatar about 1.8× bigger: prefer takes where the camera is pulled back, and set `focus` on the avatar and the action. Full-bleed only, never a blurred-fill window (the social team's call, Dec 2026). Keep text inside the safe zone in `video-posts.md`. The profile grids of Reels and TikTok crop the cover to about 3:4, so frame 0's subject sits in the centre.

The 16:9 and 9:16 cuts share one `focus`, so a focus chosen to trim edge chrome on 16:9 also moves every vertical crop: `zoom: 1.05` with `focus: [0, 50]` slid the 9:16 cuts to the left third and lost the avatar (Sky Chaser, 2026-12-14). Trim edge chrome with a centred focus and a slightly bigger zoom (`zoom: 1.09, focus: [50, 50]` trims about 4.5 % per side) and read the vertical sheet.

## Platform UI in old footage

Footage recorded before anyone pressed U shows the left nav bar, the chat box and "Press Enter to chat" at the bottom left, the top-left location panel and side panels. Export one full-resolution frame per recording (layouts differ by game and display) and remove them with `zoom` + `focus` on the source: `focus: [100, 0]` keeps the top-right corner fixed and pushes the left and bottom edges out, so `zoom` = 1 / (the share of the width that remains). The 16:9 and 9:16 cuts share one `focus`, which also places the 9:16 cover crop, so `[100, 0]` slides the vertical cut to the right edge. Read the vertical sheet too: where the avatar leaves that crop, trade some zoom for a focus nearer the avatar (a centre 9:16 crop drops the edge panels by itself), or pick another window. Keep the game's own HUD where it explains the game. Then read a sheet of the render: nothing of the platform's UI at any edge. Record the next session with the UI hidden instead (`video-capture.md` > Hide the platform UI).
