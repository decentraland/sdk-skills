# Game Design Document (GDD) Template

**Decentraland Creator Success Program**

*Fill this in, rename the heading to your game's title, and save it in your repository as `/design/gdd.md` — that saved file is the GDD the program reviews.*

| |                                                                                                                   |
|---|-------------------------------------------------------------------------------------------------------------------|
| Public experience title | ___ — IP & [Content Policy](https://decentraland.org/content/) status: owner declaration: ___ / `TBD:`; name screening: not searched / concern found / no obvious match in checked sources (date: ___); unresolved: ___ |
| Deployment target | World NAME or Genesis City coordinates or leave it as `TBD:`            |
| Studio / team name |                                                                                                                   |
| Date |                                                                                                                   |
| Contact (Discord + email) |                                                                                                                   |

---

## Before you start — delete this whole section before submitting

- **Check the filled example first (`gdd-example.md`): that is what a finished GDD looks like** — including its length and its honest `TBD:`.
- Can't answer a question yet? Write `TBD:` — no question blocks submission. `TBD:` is a legal answer in any field. **If a field is simply not how your game works, delete it instead.**
- **Respect the provided word limits for answers.** Short writing forces clear thinking; we can always ask for more detail later.
- **A rough sketch or greybox screenshot beats polished concept art.** We fund games, not documents.
- **Anything playable is a bonus** — put the strongest link in the TL;DR.
- Write simple, direct English (B2 level). Unfamiliar platform word? See the **Glossary** at the end.
- For submission, delete this section and **everything written in italics** — guidance, word limits, program notes — plus the Glossary and unused placeholders; keep headings, field labels, tables, and your answers.

**A GDD that nails Sections 1–3, has at least a little in Sections 4–5 (return and social play), and is honest everywhere else is a legitimate first submission.**

---

*What we fund: **social-first, replayable, high-retention, mobile-ready experiences with clear progression.***

## 0. TL;DR

*Fill this table last, after everything else. A reviewer reads it first.*

| | |
|---|---|
| **Player promise** | Copy the one-line promise from Section 1. |
| **Primary player** | Copy the one-sentence answer from Section 8. |
| **Current status** | idea / sketches / greybox / core-mechanic prototype / playable core loop / vertical slice in a World — **link anything playable** |
| **Requested round** | V0 for a first application; otherwise the milestone agreed with Creator Success |
| **Live at end of the round** | one sentence: what a player can do in your World |

---

## 1. Player Promise

**One-line promise** *— maximum 25 words.*

> `You are [role or situation]. You [main verb] to [goal], while [distinctive tension or twist].`

*The exact sentence shape is optional; those four pieces are not. A stranger should be able to repeat it after hearing it once. Example: "You are a night-shift courier. You deliver packages across a sleeping city, while every delivery wakes something up." The filled example (`gdd-example.md`) shows another one.*

[Your player promise]

*Optional:*

**One familiar comparison.**

*If the promise alone doesn't paint the picture, anchor it in one familiar thing: an activity or genre ("a co-op cooking game") or a known game: `It's like [known game or experience], but [one meaningful twist].` — "It's like Overcooked, but the kitchen is a moving train." Skip it if the promise already stands on its own; the filled example anchors in a genre instead.*

[Your comparison]

**Why this game** *— 2–3 sentences. Not why it will succeed — why YOU want to make it. Skip if the answer is generic.*

[Your answer]

---

## 2. First Minutes & How to Play

*Maximum 180 words across the Player experience cells; fixed time labels and the separate How to Play block do not count. Write in second person and present tense: "You spawn… you see… you act…" Describe what the player actually sees, does, and receives.*

| Time | Player experience |
|---|---|
| **0–5 seconds after control** | What do you **see** at spawn that tells you what to do — without mandatory reading? |
| **5–10 seconds** | What happens when you act? By 10 seconds, the player can state the immediate goal. |
| **10–60 seconds** | The first action becomes a complete micro-goal: shortest necessary hint, first reward, first optional social signal if another player is present. |
| **1–3 minutes** | First complete loop — or a smaller complete cycle with a meaningful payoff and clear outcome. |
| **3–10 minutes** | First meaningful choice or escalation, and the next visible goal. |
| **Natural stopping point** | What is completed or saved? The last thing you see before leaving should already show tomorrow's reason to return (your Section 4 hook). |

*Program bar — **the 5/10 rule**: once the first minute is playable, at least 80% of playtesters perform the first useful action within 5 seconds and can state the immediate goal within 10, without help. Untested is fine at this stage.*

**Player-facing How to Play** *— exactly 3 bullets, maximum 8 words each.*

- [main verb + immediate objective]
- [how progress or success works]
- [how another player changes the experience]

---

## 3. Core Loop

*The core loop is the cycle of actions a player repeats. Verbs, not features. 3–5 steps. A hand-drawn loop diagram, photographed, is welcome.*

| # | Step (verb) | What the player does (Player input → what they see or hear → what changes) | Why do it again? |
|---|---|----------------------------------------------------------------------------|---|
| 1 | |                                                                            | |
| 2 | |                                                                            | |
| 3 | |                                                                            | |
| 4 — optional | |                                                                            | |
| 5 — optional | |                                                                            | |

| | |
|---|---|
| **One complete loop takes** | ___ seconds/minutes. What marks its completion, and what outcome follows? If longer than 90 seconds, where is the earlier payoff? |
| **Engaged moment** | The first in-game moment that shows a new player has played the loop, not just arrived (first station fixed, first ore sold, first round finished). Promotion and ad tests count players who reach it; it needs no tracking of your own. |
| **Decision, challenge, or expression** | What can the player choose, time, coordinate, or express? `Repeat for a larger number` is not enough. |
| **Shortest satisfying visit / typical session** | ___ / ___ minutes. Mobile sessions are short; several short visits beat one long one. |
| **Why repetition 10 remains appealing** | What changes or stays enjoyable once authored content is familiar? |

**Pillars** *— pick 2 or 3. The short phrases that define your experience — what you protect when scope pressure comes. Test: remove a pillar and you get a different game.*

1.
2.
3. — optional

---

## 4. Why Players Come Back

*Events and Community channels can remind players, but don't rely on reminders alone: the return reason must also live in the player's memory or in their friends.*

*Explain the enjoyment now, the anticipated next visit, and what keeps play meaningful over time. A timer or appointment is an option, not a requirement.*

### 4.1 The next-day (D1) sentence

*Complete this after choosing your two hooks in Section 4.3. Point to one of them and what the player expects before returning; name timing only when the mechanism depends on it.*

> "A player who enjoyed their first session returns the next day (D1) because [Hook 1 or 2] ______, which they know or anticipate from ______."

### 4.2 The progression chain

*What is different at the end of a player's first week compared with their first session? A larger number alone does not count.*

> **Repeatable action → persistent reward → new capability, status, or social role → new decision or challenge**

| Moment | What persists or has been built? | What becomes possible next? | How can another player tell? |
|---|---|---|---|
| **End of first session** | | | |
| **End of first week** | | | |
| **Week 3+ — what takes more than two weeks?** | | | |

*Then show the end of the first week as a scene: 3–4 sentences in second person, as in Section 2. If it reads the same as the first session, this section has work left to do.*

*If the game has currency or tradable rewards, add one line: how they are earned, how they are spent or removed, and the main abuse risk.*

### 4.3 Two return hooks

*Choose exactly two mechanisms. At least one must create a concrete reason to return the next day (D1). Use this menu as inspiration, or add your own — the menu is guidance: delete it before submitting.*

| Example mechanism | Return reason it is meant to create |
|---|---|
| **Appointment timer** — something finishes, respawns or unlocks at a known future time | A known completion time gives the player a concrete reason to remember. |
| **Daily goals + streak** — rotating daily tasks, escalating reward track | A visible routine and next milestone; allow recovery instead of punishing resets. |
| **Weekly leaderboard reset / small leagues** — rank inside small groups, fresh start weekly | A deadline and achievable fresh start create a weekly rhythm without requiring a new level. |
| **Named rival** — a specific player to beat, who learns who beat them back | A specific person turns a score into a relationship: "Marta beat your 47.2" is a return reason no anonymous board gives. |
| **Collection** — visible x/N progress toward a displayable reward | Visible unfinished progress creates a clear next objective; define what happens when the set is complete. |
| **Recurring scheduled event** — e.g. every Friday 20:00 UTC | A fixed time creates a shared appointment — the time itself is the return reason; an Event listing and an optional community channel only remind. |
| **Team / crew obligation** — small persistent groups with shared goals | A shared goal turns return into a social commitment: "my crew expects me." |
| **Season track** — a free time-limited progress track (6–8 weeks, running live after launch) | A deadline and fresh start create a comeback moment; align timing with program cycles and keep latecomers useful. |
| **Async traces** — things players leave behind that others discover later | Player traces connect visits when few people are online; account for storage, moderation, and expiry. |

| Selected hook | Exact trigger or timing | What the player anticipates | Reminder channel + no-reminder fallback |
|---|---|---|---|
| **1.** | | | |
| **2.** | | | |

---

## 5. Social by Design

***Social gaming is play whose value depends on other people being present, recognizable, and consequential.***

*Fun alone, better with friends: describe worthwhile play with nobody else present, then how another player improves it. Being technically survivable or waiting for company is not enough.*

*These are lenses on your design, not features your game must have — no game uses all of them. If a row is not how your game works, say so in one line or delete the row; `TBD:` is for answers that will come later. The filled example shows how short an answer can be.*

| | |
|---|---|
| **The repeatable social loop** | `Player A [signals or starts ___] → Player B [responds ___] → together or competitively they [achieve ___] → [shared or visible consequence] gives them a reason to regroup.` *The response must be voluntary and change another player's options, outcome, reward, status, relationship, or moment-to-moment play.* |
| **The disappearance test** | If every other player vanished tomorrow but their traces and data remained — what exactly breaks in your game? *"Nothing" is an honest answer — it means a solo game with social evidence around it; this describes social dependence, not proof of solo enjoyment or meaningful social value.* |
| **From strangers to a group** | Within 30 seconds, how does a newcomer know whom to join, what role to take, and how to begin coordinating — without voice or a shared language? |
| **Recognition & continuity** | Where does a player first learn another player's name? What persists between returning players — a role, rivalry, routine, reputation, obligation, or shared memory — and how does it change a later session? |
| **Quiet hours & player counts** | With nobody else online, a solo player enjoys ___ because of this action, response or discovery: ___. If no earlier-player traces exist yet, ___. Social play becomes viable at ___ players (your social threshold); the ideal group is ___; the target player count is ___ players. Tested count, if any: ___ (source, client/device and conditions; otherwise not tested). How does a solo arrival meet another player by design, not by luck? |
| **Drop-in / drop-out** | How does a late arrival contribute immediately? If someone leaves or tries to spoil the activity, can everyone else continue? |
| **Visible play (the bystander test)** *— one sentence* | What does someone understand by watching another player play? |
| **Shareable play (the memorable moment)** *— one sentence* | Describe one specific moment a player would screenshot or clip and share. |
| **Bring-a-friend** *— maximum 2 sentences* | At what in-game moment would a player want a specific person here — and what becomes better or different once they arrive? |

---

## 6. Mobile-First

*Mobile is the primary design target, not a port. Build for touch first, scale UI up to desktop.*

**Every core-loop verb on touch.** *Copy your core-loop verbs from Section 3:*

| Core-loop verb | How it works with touch controls |
|---|---|
| | |
| | |

**UI plan.** *One or two sentences: how is your UI designed for a small screen first?*

[Your answer]

**Performance.** *Targets: 60fps on recommended desktop hardware and 30fps on a named mobile device and client, both at the target player count from Section 5 (the program baseline covers up to 20 players).*

*Name the planned test device/client, or leave them TBD with a plan to confirm. A device available to you is not automatically an official hardware baseline, and a target is not a test result.*

**Desktop-only dependencies.** *Do you rely on any feature not yet available on mobile? (Reuse applicable evidence for the target client; check an unresolved or changed dependency in the [Desktop vs Mobile Feature Gap tracker](https://github.com/decentraland/godot-explorer/issues/2402).) If yes: how can it switch on later without a redesign?*

[Your answer]

---

## 7. World, Look & Story

**Story / world** *— maximum 2 sentences. Yes, really. Include only the premise and context that change what the player does.*

[Your 2 sentences]

**Visual direction.** *How do avatars, interactables, objectives, and navigation stay readable on a small screen? Define one screenshot-level visual signature that is unmistakably yours.*

[Your answer]

---

## 8. Audience & Comparables

**Primary player + arrival context** *— maximum 1 sentence.*

> `For players who already enjoy ___, arriving alone / with friends / from an Event or Community, looking for ___.`

**How the first group arrives** *— maximum 2 sentences. Where does the first real group plausibly come from — [Discover](https://decentraland.org/discover), [an Event](https://decentraland.org/whats-on), a [Community](https://decentraland.org/discover/communities), friend invites, an external link — and why would enough people overlap to reach the social threshold in Section 5?*

[Your answer]

**Deliberately not for** *— one line. Which likely visitor is this experience not designed for?*

[Your answer]

### Comparables *— exactly two*

*One game from outside Decentraland and, if you know one, one from inside (two outside games are fine). Base answers on what you observed — and don't make the comparable sound better than your own game.*

| | Comparable A — Decentraland if known; otherwise outside: ___ | Comparable B — outside Decentraland: ___ |
|---|---|---|
| What we observed works | | |
| What does not fit our audience or context—and why | | |
| What we will do differently | | |

---

## 9. 4 Week Plan (v1 scope)

*For an agreed V1 scope, include release within four weeks. The labels below are planning suggestions, not fixed program checkpoints. For V0, adapt the plan to the proposed slice and confirm its timeline; distinguish it from the small test scene needed to apply.*

| Week | What is playable / done |
|---|---|
| 1 — Prototype definition | |
| 2 — Core interaction + first-group test | |
| 3 — Core systems refinement | |
| 4 — Playable release, including testing and deployment | |

**What keeps the experience changing after launch** *— maximum 4 lines. Fit ongoing work to your chosen support capacity; regular new content or hosted events are not required.*

- Without building a new level, variation comes from ___. If we plan updates or rotation, ___ changes every ___ within our support capacity.
- If an update is skipped, ___ still creates variation.
- If progression resets or creates a power gap, ___ persists; a new or returning player can contribute or compete meaningfully within ___ minutes through ___.
- One player behaviour that would change what we build next: ___.

*If nothing resets and progression creates no power gap, write `N/A`.*

**Not building in v1** *— list actual work you are deferring or removing to fit capacity; no minimum count. One thing that can never appear on this list: the distinctive tension or twist from your Section 1 promise. If v1 hits its numbers, say which cut comes back first in v2; if one exclusion is permanent, add `Standing non-goal: never X, because Y`.*

[Actual deferrals, or none needed for this scope]

**Top risk + fallback.** *The one thing most likely to go wrong (technical, design, or performance), and your plan B.*

[Your answer]

*Anywhere you list content (levels, minigames, items), give at most 3 examples.*

---

## Before you submit — self-check, delete before submitting

*The criteria and thresholds below are the program's — you do not invent a measurement framework, and the program dashboard already tracks return for you. Do not plan around custom in-game tracking.*

| Criterion | Decision rule |
|---|---|
| **Immediate comprehension** | The 5/10 rule (Section 2): once playable, at least 80% perform the first useful action by 5 seconds and state the immediate goal by 10 seconds without help. |
| **Voluntary continuation** | Without prompting, players choose another loop or round, invite, regroup, or ask when they can return (Sections 2, 4). |
| **Progression and return** | Progress changes later play (Section 4); the v1 floor is >10% first-week return (dashboard D7). |
| **Intentional social play** | A voluntary action changes another player's play, options, reward, status, or relationship; joining or leaving does not break play (Section 5). |
| **Social continuity** | Returning players recognize people, roles, relationships, routines, reputation, or shared history; at least one changes a later session (Section 5). |
| **Visible, shareable play** | Nearby users can understand the activity, and play creates a specific moment worth sharing (Sections 5, 7). |
| **Discoverability Bar** | Packaging, spawn, and first-minute play promise the same experience, with no unresolved IP or Content Policy issue (Sections 1–2, 7). |

*Program-level target — above the v1 floor: **more than 20% first-week return (dashboard D7) and meeting the Discoverability Bar.***

- [ ] My player promise names a role or situation, a verb, a goal, and one meaningful distinction — and my spawn view and first-minute play deliver that same promise
- [ ] I checked the current game, scene and World names, branding and used content for IP & Content Policy issues; I noted permission references or uncertainties and named a deployment target — or wrote `TBD:`
- [ ] The first useful action needs no mandatory reading; How to Play is exactly 3 short bullets
- [ ] My core loop is 3–5 verbs with a named source of freshness at repetition 10, and each pillar would change the game if removed
- [ ] My D1 sentence points to one of my 2 selected hooks with a concrete trigger or timing — not "it's fun" — and progression changes a later decision, capability, status, or role
- [ ] I designed the social loop, the player counts, quiet-hour play, and drop-in / drop-out — and returning players can recognize something that persists between them
- [ ] My primary player is specific
- [ ] Every core-loop verb has a touch mapping; I named my top risk and its fallback
- [ ] My scope fits the time we choose to invest; any cuts preserve the core promise
- [ ] I deleted the intro, everything written in italics, the Glossary, and unused placeholders; I kept headings, labels, tables, and my answers

---

**One last question** *— optional, one line. Which section was hardest or made you stop — and why? That answer helps us improve these questions.*

[Your answer — or delete this block]

*What happens next: the Creator Success team reviews applications monthly, so a decision can take up to a month. You can apply once a month; if this one is not selected, keep developing and apply again the following month. You can join the Creator Fund with a published scene while you wait.*

---

## Glossary — reading help, delete before submitting

| Term | Meaning |
|---|---|
| **greybox / blockout** | A rough version of your space built from plain grey shapes — playable, but without final art. |
| **vertical slice** | One small part of the game brought close to final quality, to show how the whole will feel. |
| **spawn** | The exact spot and view where a player appears when they enter your scene. |
| **World** | Your own Decentraland scene at its own address, separate from the main map. |
| **Genesis City** | The main shared Decentraland map, made of LAND parcels addressed by coordinates. |
| **NAME** | A Decentraland name you claim; it gives you a World address and the right to deploy there. |
| **IP** | Intellectual property: characters, names, logos, music, or designs that someone else owns. |
| **fps** | Frames per second — how smoothly the scene runs; higher is smoother. |
| **client** | The app used to play Decentraland — the desktop or mobile version. |
| **hook** | A mechanic that gives the player a concrete reason to come back — e.g. a daily goal or an appointment timer. |
| **pillar** | One of the 2–3 short phrases that define your experience — the things you never cut. |
| **scope** | Everything you commit to build; scope pressure is the temptation to build more than v1 needs. |
| **playtest** | Watching real players (playtesters) try your scene and noting what they do. |
| **fallback** | Your plan B if the first choice fails or is unavailable. |
| **power gap** | When long-time players are so far ahead that a new player cannot compete or contribute. |
| **retention** | How well your experience brings players back after their first visit. |
| **D1** | The share of new players who come back the next day. |
| **dashboard D7** | First-week return: the share of new players who come back at least once during days 1–7, as shown on the program dashboard. |
