# posts.json: schema, kinds, writing rules

`promote/posts.json` is the single source of truth for the kit. `make_logo.py`, `compose_social.py` and `build_kit.py` all read it. A complete runnable example (Eeireport, 8 posts, one or two of each kind) is `{baseDir}/scripts/posts.example.json`.

## Schema

| Key | Type | Used by | Notes |
|---|---|---|---|
| `lang` | string | page, copy.md | The kit's own language, the one the creator reads (default `"en"`). Posts for a venue that writes in another language carry their own `lang`: see Languages below. |
| `game` | string | all | Display name. Lower-cased and slugged for logo file names (`<slug>_wordmark.png`). |
| `tagline` | string | logo, page | One line, from the GDD's promise. Upper-cased on the lockup. |
| `link` | string | page, copy.md | Jump link (see SKILL.md step 2), or `""` when unpublished. |
| `handle` | string | page mockups | `@yourhandle` until the creator gives one. |
| `listing` | `{short, long, events?}` | copy.md, README | The scene-description rewrites for the Places card and the Foundation package, see below. **Not shown on the page.** `events`: optional recurring schedule, day and time in UTC. |
| `event_banners` | bool | compose | Foundation event-page banners (1340×670, 716×1814, JPEG ≤ 500 KB). Default `false`; set `true` when the creator mentions events. |
| `event` | `{name, when, duration?, recurring?, where?, description}` | page, copy.md | One dated gathering: its Events-page listing and the `{WHEN}` the event posts use. Only when the creator named a date: `{baseDir}/references/events.md`. |
| `hashtags` | `{core: string[], extra: string[], by_lang?}` | page, copy.md | core ≈ 3 tags, extra ≈ 4–6. `by_lang`: `{"pt": {core, extra}}`, the tags the page adds to a post in that language (a `pt` table also serves `pt-BR` posts, and the other way round); without one such a post gets none, and `build_kit.py` says so. |
| `brand` | object | logo, compose, page | `text`, `ink`, `accent` (hex); `font`, `font_small` (absolute .ttf paths; when they do not exist on this machine the scripts fall back to a system face and say so); optional `video_font` (a .ttf under `promote/fonts/`, relative to `promote/`, for the post videos: see `{baseDir}/references/video-posts.md`), `wordmark` (override text), `icon_text` (1–3 chars, default the initial), `icon_top`, `icon_bottom`, `quote_tag` (small accent label on quote cards). |
| `keyart` | `{"<w>x<h>": path}` | compose | Text-free plates relative to `promote/`. `1920x1080` and `1080x1080` are centre-cropped from the first entry when they have none of their own; `1080x1350` and `1080x1920` (expanded kit) are written only when listed. |
| `keyart_logo_y` | number 0.12–0.9 | compose | Vertical centre of the wordmark on key art (default 0.42). Stay within 0.25–0.75 unless the subject fills the middle; a band near 0.9 (the ground) or 0.15 (the sky) is the fallback for a tall centred subject. |
| `x_header_logo` | `"left"` \| `"right"` | compose | Side of the X header the wordmark goes on (default left). |
| `quote_cards` | `[{id, render, line}]` | compose | `line` uses `\n` for breaks (~28 characters per line at 1080 px). `id` becomes `images/social/<id>.png`. |
| `images` | `{key: {file, alt}}` | page, copy.md | Every image a post can reference. `file` is relative to `promote/`. `alt` is the accessibility text on the mockup image. |
| `shotlist_tips` | string[] | page, shot list | 4–7 practical recording tips specific to this scene. |
| `audience` | object | page, copy.md | Who the kit is for and where they are. Written **before** the posts. Shape below; what goes in each field: `{baseDir}/references/audience-and-venues.md`. |
| `plan` | object | page, copy.md | The first experiment and its stop rule. Shape below, meaning in the same reference. |
| `posts` | Post[] | page, copy.md | See below. |

### `audience`

```json
"audience": {
  "who":     {"text": "People who …", "source": "gdd"},
  "not_for": {"text": "…", "source": "gdd"},
  "insight": {"text": "…", "source": "creator"},
  "likes":   [{"text": "…, in their words", "source": "research", "url": "https://…"}],
  "trusts":  [{"text": "u/… runs the weekly showcase thread", "source": "research", "url": "https://…"}],
  "outside": [{"text": "…", "source": "assumed"}],
  "venues":  [{"name": "r/LiminalSpace", "kind": "subreddit", "url": "https://www.reddit.com/r/LiminalSpace/",
               "size": "~700k members", "why": "…", "rules": "no self-promotion; …", "walk_in": "…",
               "post": "reddit-01", "source": "research", "verified": "2026-10-22"}],
  "assumptions": ["…"]
}
```

- `source` is one of `gdd`, `brief`, `repo`, `creator`, `research` (`url` required), `assumed` (the page highlights it for correction).
- `venues[].kind`: `subreddit` · `discord` · `forum` · `community` (a Decentraland Community, a newsletter, a Steam group) · `meetup` · `creator` (a small streamer or channel). `post`: a post id or `null`. `lang` (optional): the venue's language, when it is not the kit's.
- `assumptions`: plain sentences ("We assumed the first players come from the jam showcase, not from a horror community. Correct this before posting.").

### `plan`

```json
"plan": {
  "experiment": "…",
  "first_20":   "…",
  "got_it":     "…what 'got it' means in this game (finished the first room)…",
  "stop_rule":  "…",
  "days":       ["optional: seven entries overriding the default assignment"]
}
```

`build_kit.py` adds the five checks (joined · got it · enjoyed it · returned within 7 days · brought anyone) and the default seven-day assignment when `days` is absent.

Post: `{id, kind, title, text, image, ig_image?, footage?, cta?, platform?, lang?, gloss?, phase?, posted?}`
- `kind`: `launch` · `soon` · `footage` · `quote` · `bts` · `event` · `reddit` · `short` (`build_kit.py` warns on anything else).
- `phase`: **required on `event` posts**: `announce` · `countdown` · `live` · `recap`.
- `lang` + `gloss`: a post written in another language than the kit's, and what it says in the kit's language (shown on the card, never copied). Languages below.
- `posted`: the date the creator posted it. An update run never rewrites a posted post (`{baseDir}/references/update-and-resume.md`).
- `image` / `ig_image`: keys into `images`. `ig_image` is the square or portrait alternative shown in Instagram mode.
- `footage`: **required on `footage` posts**. It is a concrete "what to show" note (see recipe).
- `platform`: `"ig"` or `"x"` marks a post written for one platform (e.g. a long Instagram caption).
- Placeholders in `text`: `{LINK}` (filled from `link`), `{WHEN}` (filled from `event.when`), `{N}`, `{DATE}` (the creator fills these), `[FOOTAGE]` (where the clip goes).
- `video` (optional): `"videos/<file>.mp4"` relative to `promote/`. Normally unnecessary: `build_kit.py` finds `videos/<id>.mp4` and `videos/<id>-9x16.mp4` by the post id (`{baseDir}/references/video-posts.md`).

Reddit post (`kind: "reddit"`), extra keys: `subreddit` ("r/…", must match a `venues[].name`), `post_title` (≤ 300 characters, the thing Reddit judges), `text` (the body), `flair?`, `link_in` (`"body"` · `"comment"` · `"none"`, per the venue's rules), `why_here` (one line), `rules_note` (frequency, flair, link rule, from the venue), `modelled_on` (`[{title, url, note?}]`, 2–3 posts that worked in that sub, found this session). `image` is the attached image; a `footage` note makes it a video post (the Short's or a footage post's file can be reused).

Short (`kind: "short"`), extra keys: `hook` (on-screen text for seconds 0–2), `beats` (3–6 caption lines in order), `yt_title` (≤ 100 characters), `text` (the description, with `{LINK}`), `footage` (**required**: the shot note with seconds and "vertical"), `modelled_on` (2–3 Shorts in a format this audience watches, with URLs). The video, when asked for, is `videos/<id>.mp4` at 1080×1920 (the page's phone mockup plays it).

## Scene description (`listing`)

The Foundation's marketing package asks for exactly two descriptions of the scene (see `{baseDir}/references/marketing-package.md`); the short one is the proposed `display.description` from SKILL.md step 3. `build_kit.py` puts them at the top of `copy.md` (and the README quotes the short one) and warns when `short` is missing or over 160 characters. They are not posts and do not appear on the page: the creator applies them in `scene.json` or the Creator Hub scene settings.
- **`short`**: ~140 characters, 1–3 sentences. Verb first: what you *do*, then who with or why come back. Eeireport: "Walk an empty airport, search abandoned bags and satisfy a protocol-obsessed officer to reach gate 13 before the final boarding call." (133 characters; the scene's own description, "A strangely empty airport. Find gate 13 before the final boarding call.", only sets a mood.)
- **`long`**: at most two short paragraphs. Lead with the activity and the people, then recurring moments and why come back. A one-time story says so honestly. Do not invent replay hooks.

## The kinds (default counts)

- **launch (4)**: needs `{LINK}`. One post each for the promise, a signature character or mechanic, what the game is (length, how you play, "free, in your browser"), and one with a different angle (bring a friend, a single-line joke).
- **soon (4)**: no link. A teaser line from the game, a mood post, one `{N}` / `{DATE}` countdown template on the logo lockup, and one aimed at the genre audience.
- **footage (4–5)**: a short caption plus `[FOOTAGE]`. The `image` is the closest still or render, shown behind the "insert footage" slot. One footage post can be a ~30-second trailer cut with a timed shot order. Write the `footage` note so that a video could be cut from it later: a length in seconds ("6 to 8 seconds"), and "vertical reel" when a 9:16 cut makes sense, because the page's **Copy video prompt** reads both from the note.
- **quote (3)**: one verbatim in-game line per post, each with a matching quote card in `quote_cards`.
- **bts (2)**: how it was made: the jam or origin, one technical or design detail that is genuinely interesting. Hashtags like `#gamedev` may sit inline here.
- **event (0; 4 when the creator named a dated gathering)**: announce, countdown, live, recap, one each, around the `event` object. The recap is a template until the event has happened. `{baseDir}/references/events.md`.
- **reddit (2–4)**: one per venue whose rules allow a post, in that community's own lane (a showcase with a question, a making-of, an on-topic image with the game in the last line). Title modelled on posts that worked there. Rules, research and the no-astroturfing rule: `{baseDir}/references/audience-and-venues.md`.
- **short (2–3)**: proposals for vertical videos: hook, beats, title, description, shot note. Never rendered on the first run. The hook is on screen from frame 0, over gameplay: frame 0 is the thumbnail.

## Writing rules

- Sound like the game, not like an ad. Use the game's own voice: an intercom, a sign, a character. No "immersive experience", "epic adventure", "don't miss out". **The voice comes from this game's own lines**, never from the examples below.
- Short lines, white space, one idea per post. Keep X posts under 280 characters with the link counted as 23 (the page shows the count).
- Use real lines verbatim from `src/` and the design docs. Voiced lines (announcer or intercom audio) often exist only as `.ogg` files, with their wording written in the design notes. Never transcribe audio you have not seen written down.
- Name the game consistently (Eeireport used ALL CAPS in copy, matching the wordmark).
- Sourcing, spoilers, inspirations: SKILL.md > RULE: No invented facts, no spoilers.
- Decentraland is optional in the copy. When you name it, follow `{baseDir}/references/brand-and-ip.md` > Name usage.
- Emoji: at most one per post, and only where it adds to the line. Many posts need none.

## Languages

A venue that writes in Portuguese gets a Portuguese post, written there, not an English post translated. Method and what to ask the creator: `{baseDir}/references/audience-and-venues.md` > Language. In the data:

- The venue carries `"lang": "pt-BR"`; its post carries the same `lang`, and a `gloss` saying in the kit's language what the post says, so the creator knows what goes out under their name. `build_kit.py` warns when the two languages differ or the gloss is missing.
- In-game lines are quoted in the language the game shows them. When the game has no text in the venue's language, the post says so in one plain line.
- Tags for that language go in `hashtags.by_lang`. The kit's own tags are never appended to a post in another language.
- The video for such a post uses `langs` on its edit (`{baseDir}/references/video-posts.md`).

## Footage note recipe

Where to start (prefer a window of an existing real playthrough, with its file and timestamp, over a new take) → what happens on screen, in order → camera (first or third person, framing) → sound cue that matters → length in seconds → where to cut → what NOT to show. Add loop / vertical-reel suitability when relevant.

## Example 1: Eeireport, a horror game (style reference)

```json
{"id": "launch-03", "kind": "launch", "title": "Launch: gate 13", "cta": true,
 "text": "Eight passengers are waiting at gate 13.\nAll of them are you.\nOne of them is exactly you.\n\nPoint them out. Three mistakes and you go back to arrivals.\n\nPlay EEIREPORT: {LINK}",
 "image": "gate13"}
{"id": "footage-02", "kind": "footage", "title": "Footage: the carousel",
 "text": "Nobody pressed the button.\n\n[FOOTAGE]", "image": "carousel",
 "footage": "Approach the west carousel in the baggage hall from the corridor. It starts by itself and the lone suitcase begins to circle. Hold the shot for one full lap. 8 to 12 seconds; works as a loop."}
```

The gate-13 copies are AvatarShapes, so they appear as text and footage, never as Blender renders, and any footage note there stops before the correct pick. More Eeireport posts, of every kind but `event`: `{baseDir}/scripts/posts.example.json`.

## Example 2: a cosy social game (invented for contrast)

Not a real kit: SLOW TIDE CAFÉ is made up here, to show the same rules in the opposite voice. Players run a beach café together: one brews, one serves, the tide decides when you close.

```json
{"id": "launch-02", "kind": "launch", "title": "Launch: the kettle", "cta": true,
 "text": "The kettle says it is doing its best.\n\nBrew, serve and argue about the playlist with whoever walks in. We close when the tide comes in.\n\nSLOW TIDE CAFÉ is open: {LINK}",
 "image": "counter"}
{"id": "soon-01", "kind": "soon", "title": "Coming soon: the chalkboard",
 "text": "\"Today's special: whatever Noor burned.\"\n\nOpening soon.",
 "image": "quote_special"}
{"id": "footage-03", "kind": "footage", "title": "Footage: three orders at once",
 "text": "Two hands. Three orders. One of you has to learn the machine.\n\n[FOOTAGE]", "image": "counter",
 "footage": "From an existing play session if one shows it: two players behind the counter while a third orders. One carries two cups, the other fills the machine, a cup is dropped. Third person, both avatars in frame. 8 to 10 seconds; cut on the dropped cup, before the tide bell."}
{"id": "event-01", "kind": "event", "phase": "announce", "title": "Event: open mic",
 "text": "Open mic at the café. Bring a song, a poem or a bad joke; we bring the coffee.\n\n{WHEN}\n{LINK}",
 "image": "stage"}
{"id": "event-03", "kind": "event", "phase": "live", "title": "Event: doors open",
 "text": "The stage is on. Somebody is already singing.\n\n{LINK}", "image": "stage"}
{"id": "event-04", "kind": "event", "phase": "recap", "title": "Event: the morning after",
 "text": "{N} of you came. {N} cups, [CHECK: the line of the night, with its author's permission].\n\nSame time next week: {WHEN}",
 "image": "stage"}
{"id": "launch-05", "kind": "launch", "lang": "pt-BR", "title": "Lançamento: a chaleira",
 "text": "A chaleira jura que está dando o melhor de si.\n\nPrepara, serve e briga pela playlist com quem chegar. A gente fecha quando a maré sobe.\n\nO jogo está em inglês. SLOW TIDE CAFÉ: {LINK}",
 "gloss": "The kettle swears it is doing its best. Brew, serve and fight over the playlist with whoever arrives. We close when the tide rises. Says the game is in English.",
 "image": "counter"}
```

What differs from example 1, on purpose: other people are in every post, because playing together is the promise; the footage note asks for a real session first and for two avatars in frame; the recap is all placeholders until the night has happened; the Portuguese post is written as a Brazilian would say it, carries a gloss, and says the game itself is in English.
