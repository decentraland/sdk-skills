---
name: promote-scene
description: "Audience-first marketing for a creator's Decentraland scene or game: names who it is for and where they gather (web-verified venues), then writes posts for X, Instagram, subreddits and YouTube Shorts, each venue in its own language, a logo, in-game stills, key art, quote cards, a shot list, a first-20-players plan and an offline kit page; brings an existing kit up to date after a deploy or a redesign; on request, an event's listing and posts, or one post's video. Use when the user wants to promote or market a scene or game or find its first players, or asks for a marketing or press kit, social or Reddit posts, Shorts, a logo or key art, launch, teaser or event posts, a kit update, a trailer shot list, or a footage post's video. Not for deploying (deploy-scene, deploy-worlds) or the map thumbnail alone (deploy-scene, creator-hub-mcp)."
---

# Promote a Scene (Marketing Kit)

Builds `promote/` inside the scene project: a named audience with sources, posts written from the game's own design and lines, a logo set, stills, key art, a first-20-players plan, and `index.html`, an offline page where the creator edits, previews, copies and downloads each post.

**Prerequisites**: Python 3 with Pillow (`python3 -c "import PIL"`; ask before installing), Blender 4.2 or newer for key art and renders, `ffmpeg` + `ffprobe` on PATH for gameplay capture and for video sizes on the kit page, a desktop Explorer for in-game stills and footage (**unity-explorer-mcp**), Node 18+ only for the opt-in videos. On Windows run the scripts with `python` or `py -3` where `python3` is not on PATH.

**Default scope is a first run. Do not produce the expanded kit unless asked.**

| Output | Default (first run) | Expanded (offer afterwards) |
|---|---|---|
| Audience (`posts.json` `audience`) | who, not for, insight, 3–6 "likes" in their words, who they trust, outside interests, 3–6 verified venues, the assumptions list | — |
| Posts (`posts.json`) | 21–25: launch with link 4, coming soon 4, footage 4–5, quote 3, behind the scenes 2, **Reddit 2–4 (one per venue that allows a post), Shorts 2–3**; + 4 event posts and the listing when the creator named a dated gathering | 35–40 |
| Plan (`posts.json` `plan`) | first experiment, 20 by hand, what "got it" means, stop rule; the five checks and seven days are defaults | — |
| Logo (`logo/`) | 3: wordmark (transparent, hard shadow), lockup with tagline on black, 1024 icon | + flat white/black/accent wordmarks, themed variant, 400 px icon |
| Stills (`images/screens/`, or `images/renders/`) | 4–6 signature moments: in-world stills (16:9, 1920 wide) when an Explorer preview can run, otherwise Blender renders (1600 px square) | 10–12 + 1080 px JPEG copies |
| Key art (`images/keyart/`) | 1920×1080 + 1080×1080 | + 1080×1350, 1080×1920 |
| Composed (`images/social/`) | key art with wordmark ×2, 3 quote cards, X header 1500×500 | 7 quote cards, story key art with lockup, event-page banners 1340×670 + 716×1814 (JPEG ≤ 500 KB; default only when the user mentions events) |
| Scene description (`posts.json` `listing`) | the proposed `display.description` (~140 chars) + the long description, events in UTC if any; `copy.md` and README only, not on the page | — |
| Text | `copy.md`, `footage-shotlist.md`, `README.md` | — |
| Videos (`videos/`) | **none**: footage posts and Shorts show a placeholder and a **Copy video prompt** button | one post or Short per explicit request, never all at once |

## Which reference to read

All in `{baseDir}/references/`:

| Task | File |
|---|---|
| `promote/` already exists: update it, or resume a run that stopped mid-way (never start over) | `update-and-resume.md` |
| No design docs: repo harvest, `dcl-gdd` handoff, the six-question brief | `promo-brief.md` |
| Audience, venues, plan, and the text of Reddit posts and Shorts (**before writing any post**) | `audience-and-venues.md` |
| `posts.json` schema, post kinds, writing rules, languages, footage notes | `posts-guide.md` |
| Titles, descriptions, tags; walking the Foundation's checklist with the creator | `marketing-package.md` |
| Naming Decentraland, using its logo, rights to the title, models and music | `brand-and-ip.md` |
| In-world stills, Blender renders, key art, logo, composition | `renders-and-images.md` |
| A dated gathering: listing and four posts | `events.md` |
| Changing, debugging or explaining the kit page; what the README contains | `kit-page.md` |
| One post's video: Remotion setup, edit, music, render, report | `video-posts.md`, which sends you to `video-capture.md` (footage sources, hiding the UI, recording) and `cutting-footage.md` (choosing, ordering and pacing shots) |

## Workflow

1. **Gather context. Every claim must trace to a source.** Always read `README`, `scene.json` (`display.title`, `display.description`, `tags`) and skim `src/` for quotable strings: dialogue, announcer lines, item descriptions, signs. These make the best copy. Voiced lines may exist only as audio files, with their wording in the design notes. Then branch on `design/`:
   - **`design/gdd.md` or design notes exist** (or `design/promo-brief.md` from an earlier run): read them.
   - **No design docs**: do not write posts from guesses. Harvest what the repo proves, then get the rest from the creator: recommend `dcl-gdd` with a promotion-only frame if that skill is available, otherwise run the built-in brief. Both are in `promo-brief.md`.

   Note the promise, the pillars, 4–6 signature moments (these become the stills and footage shots), and **the twist or ending to keep secret**.

   **1b. Name the audience before writing anything.** Read `audience-and-venues.md`, then fill `audience` (every row labelled with its source; ask the deck's questions when the docs are silent, or go on assumptions listed in `audience.assumptions`), **verify 3–6 venues by search**, and write the `plan`.
2. **Derive the link** from `scene.json`:
   - `worldConfiguration.name` set → `https://decentraland.org/jump/?realm=<name>` (World).
   - otherwise Genesis City → `https://decentraland.org/jump/?position=<x>,<y>` from `scene.base`.
   - Not deployed yet → `"link": ""`. Posts keep a `{LINK}` placeholder and lean on the coming-soon kind.
   - Check a deployed link with `curl -sL <link> | grep -oE 'og:(title|description|image)" content="[^"]*"'`. The link unfurls as a card built from the **deployed** title, description and thumbnail, not the local `scene.json`. If they differ (old title, typo, stale thumbnail), tell the user to redeploy before posting.
3. **Check the scene metadata** against `marketing-package.md`. Field rules, the valid tag list and the thumbnail spec are in **deploy-scene**; **creator-hub-mcp** > Gotchas covers a custom cover in the Hub.
   - **`display.description`**: ~140 characters saying what the player *does*. Missing, too long or only a mood → propose a rewrite, usually `listing.short`.
   - **`tags`**: 1–3 valid tags, `"game"` for a game. **`display.navmapThumbnail`**: exists, 16:9, under 1 MB, text inside the central 1080×1080.
   - **`display.title`**: flag possible IP problems (a franchise, an existing game's name, a brand); never claim a name check passed.

   **Propose; don't overwrite.** Ask before changing the live title or description. With the scene open in the Creator Hub, apply approved changes through its scene settings or the MCP `set_scene_settings` (**creator-hub-mcp**); otherwise edit `scene.json`.
4. **Ask once, briefly** (skip anything the brief or GDD interview already answered; or state assumptions and go): the handle the mockups should show (`handle`) and the creator's handles on every other social, for the README's marketing-package section; published or coming soon (and date if known); what must stay secret; whether inspirations or comparisons (other games, films, memes) may be named. If they confirm nothing, use `@yourhandle`, spoiler-free copy and no inspirations.
5. **Set up the folder.** Create `promote/` and `promote/tools/`, and add `promote/` to `.dclignore` (next to `design/`) so it is never deployed. Copy the scripts in, so the creator can regenerate without this skill:
   - `{baseDir}/scripts/render_shots.py`, `make_logo.py`, `compose_social.py`, `build_kit.py`, `research_venues.py` → `promote/tools/`
   - `{baseDir}/scripts/kit-template.html` → `promote/index.html` (no edits needed; it reads `kit-data.js`)
   - `{baseDir}/scripts/posts.example.json` → starting shape for `promote/posts.json`. Replace all its content.
   - For in-world stills (step 7), also `capture_play.py` and `takes.example.py` (as `takes.py`), now: a write under the scene folder restarts a running preview.
6. **Write `posts.json`** per `posts-guide.md`: `listing` (the step 3 rewrites), `audience`, `plan` and the posts. Reddit posts and Shorts follow `audience-and-venues.md`; a venue that writes in another language gets its post written natively in it, with a `gloss` for the creator. A dated gathering the creator named gets an `event` object and four event posts (`events.md`).
7. **Stills and key art**, one picture per signature moment, per `renders-and-images.md`.
   - **An Explorer preview of the scene can run** (follow **unity-explorer-mcp**'s gates; ask first if the creator is playing in it): write `STILLS` in `promote/tools/takes.py`. **Screenshot the avatar before the other takes; if it does not fit the game, ask the creator before continuing.** Then `python3 promote/tools/capture_play.py still --crop`, **read every PNG**, fix and retake by name, and finish with `--to-kit` (`images/screens/`).
   - **It cannot**: Blender. Rewrite the `SHOTS` table in `promote/tools/render_shots.py`, one function per moment, built from the scene's own GLBs. Run `-- preview`, **read every preview PNG**, fix framing/orientation/lighting, then `-- final`.
   - **Key art** is Blender's either way: reuse the scene's thumbnail if it is good and has no text in it, otherwise set `KEYART_SHOT` and run `-- keyart preview`, then `-- keyart`.
   - **One Blender process at a time, one or two shots per command** (parallel Cycles renders can crash the machine), started in the background and waited for; time the first final before launching the rest.
8. **Logo + composition.** `python3 promote/tools/make_logo.py` (it does not need the renders), then `python3 promote/tools/compose_social.py` once the renders and key art exist. Read the outputs: the logo must not cover the subject (`keyart_logo_y`, `x_header_logo`), and quote lines must fit. If the creator mentioned events, set `"event_banners": true` (or pass `--events`).
9. **Build the page.** `python3 promote/tools/build_kit.py --skill {baseDir}/scripts` writes `kit-data.js`, `copy.md` and `footage-shotlist.md`, and warns about anything missing or malformed and about tool copies older than the skill's. Fix every warning. Screenshot the page and look at it, the Audience panel first (are the assumptions the ones you actually made?):
   `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --window-size=1400,2200 --virtual-time-budget=3000 --screenshot=<scratch>/kit.png "file://<scene>/promote/index.html"`
   (Windows: `"C:\Program Files\Google\Chrome\Application\chrome.exe"` with the same flags and a `file:///C:/...` URL; Linux: `google-chrome` or `chromium`.)
10. **README + cleanup.** Write `promote/README.md` **last, from the folder as it is**, after `build_kit.py` ran without missing-image warnings: run `find promote -type f -not -path '*/node_modules/*' | sort` and describe only files that exist. Contents: `kit-page.md` > The README. Delete `promote/images/preview/`.
11. **Report**, in this order:
    - whether a brief or GDD was created this run (point at the file);
    - **the audience in two lines and the assumptions you made** (the creator corrects these first), the venues verified and the ones whose rules forbid a post;
    - what was generated (counts), the metadata findings and proposed rewrites, which source the stills came from;
    - what is a placeholder (footage posts, Shorts and the trailer need capture; so do the Foundation's screenshots when no in-world still qualifies), what could not be captured or rendered and why, the `[CHECK]` items;
    - the path to `promote/index.html`, then offer the expanded kit. Mention that recordings go in `promote/footage/`, and that each footage card and Short has a **Copy video prompt** button for when they want one video cut by an AI assistant (any; one at a time).

## Videos for footage posts (opt-in, one per request)

The first run never renders video. When the creator asks for the video of a specific footage post or Short (usually by pasting the page's prompt), follow `video-posts.md`.

- **Real gameplay captured in-world is the default source** (the creator's playthroughs, or takes `capture_play.py` records through the Explorer MCP server), recorded with the Explorer's UI and nametags hidden. Blender clips and stills only cover what no recording shows.
- **Screenshot the avatar before the first take**; if its wearables do not fit the game, ask the creator before the next shot.
- Do exactly the post asked for. If asked for "all the videos", explain the cost (minutes and many tokens each), do the one they rank first, and stop.
- The rules below still apply: verbatim lines, no spoilers, no invented claims, and music whose licence covers the use (`video-posts.md` > Audio).

## RULE: No invented facts, no spoilers

- Every post claim (length, mechanics, how many endings, "free", "in your browser") must come from `design/` (including the promo brief), the repo (code, scene, assets) or the creator's answer in this session. `[agent-decided]` lines in a GDD are not confirmed. Mark anything uncertain with `[CHECK: …]` in the post text and list it in the report.
- In-game lines are quoted verbatim. Do not polish them.
- Footage notes and quote cards never show the ending, the correct solution or the final card. Say in the shot-list tips what to keep out of public clips.
- Inspirations stay out of the copy unless the owner opts in.

## RULE: Audience and venues are evidence, not invention

- No post is written before `audience` exists. "Gamers", "Web3 gamers" or "cozy gamers" are not an audience; a group in a thread, server or meetup you can name is. If nobody can name one, say so and make finding one the first line of the plan.
- Every venue, rule, member count and "post that worked" comes from this session's search (URL and date) or is marked `[CHECK: …]`. Nothing from memory alone.
- A venue's rules win. "No self-promotion" means listen, comment, talk to the mods, and no post from the kit. Never suggest a second account, a friend's account, posing as a player, or asking for upvotes: that is astroturfing and vote manipulation, against Reddit's rules and the Decentraland Content Policy.
- The plan is an experiment with a stop rule, reported as behaviour (new players → got it → came back), never as reach. The kit promises no result.
- The kit never posts for the creator.

## RULE: Brand and rights

Details: `brand-and-ip.md`.

- The kit is the creator's brand. Mentioning Decentraland or showing its logo is **optional**, and nothing may read as an official endorsement or as Decentraland speaking ("we"). The scripts do not place the Decentraland logo.
- Everything in the kit must be the creator's or licensed to them. Flag title conflicts, third-party models, fonts, music and inspirations; never clear them. Restricted (18+) content keeps its warning in promo material. Put a "Rights" note in the README.
- Other players' names, chat or avatars appear in the kit only with their consent. A screen recording captures the whole display: private windows go off it first.

## RULE: Avatars exist only in the Explorer

Anything that is an `AvatarShape` in the scene (NPCs, copies of the player, the player) has no GLB to render in Blender. Do not fake it with a placeholder mesh. Take those moments as in-world stills (step 7); without an Explorer, route them to footage posts and the shot list, and say so in the README.

## Gotchas

- **Social images are not the scene thumbnail.** The Worlds thumbnail limits (16:9 ±1 %, PNG/JPEG, ≤ 1,048,576 bytes, see **deploy-scene** > Thumbnail image) apply only to `display.navmapThumbnail`. Never overwrite the scene's thumbnail from this skill.
- **Asset credits** (e.g. CC BY audio listed in `design/references.md`) belong in the scene description, not in posts. Flag them in the README if the scene description lacks them. A track added to a post video is credited with that video instead.
- **Hashtags**: core = game name + `#Decentraland` + genre. The rest go in `extra`. Do not put hashtags in the post text unless they are part of the joke (the page appends them).
- **The new players this kit brings in can also pay.** A published scene whose creator owns the LAND, NAME or World can be enrolled in the Creator Fund, which rewards new Decentraland players, playtime and return visits. Worth one line when handing the kit over (opt in from the **Earn** tab in Creator Hub); facts and eligibility: `{baseDir}/../dcl-gdd/references/funding-and-scope.md` → Creator Fund. Never promise an amount.
- Headless Blender is the default here. If a Blender MCP is connected and the creator wants to watch or adjust shots live, offer it (the no-silent-fallback rule in **add-3d-models** applies when the user is working in the MCP).
