# Decentraland capabilities: reusable findings and routes

Design-facing entry to the platform bundle: read only the section the proposed action needs. These are
documentation and code findings, not a live test of the creator's game. Reuse, targeted checks and
delegation follow [platform-fit](../platform-fit.md#reuse-the-platform-answer-before-researching-it-again);
a broken link or missing entry is not evidence of absence.

| Design need | Start here |
| --- | --- |
| Views (first-person, fixed, nearly orthographic, 2.5D), touch, interaction, player/object physics | [Scene actions](scene-capabilities.md) |
| Player labels, lighting, skybox, materials, particles, UI, animation, NPC presentation, sound/video/music analysis | [Scene presentation and client limits](scene-capabilities.md) |
| A concrete SDK example for a spatial interaction, animated response or UI idea | [Scene examples](sdk-scene-examples.md) |
| Player conversation, voice activity, shared state, planning a bot's actions | The sections below |
| Saves, external data/APIs, private information, server availability, identity | [Platform services](dcl-platform-facts.md) |
| Keeping a party together, separate matches, private sessions, crowd size | [Groups and private sessions](#groups-and-private-sessions) |
| Riding a moving deck or lift, other players on it | [Moving platforms](sdk-scene-examples.md#riding-moving-platforms) |
| Hub and chapter Worlds, private club access, collaboration on separate areas | [Publishing and access](dcl-platform-facts.md#publishing-access-and-population) |
| Scheduled sessions, Communities, souvenirs, incentive programs | [Discovery](dcl-platform-facts.md#discovery-and-reasons-to-return) and [rewards](dcl-platform-facts.md#identity-and-rewards) |
| A topic not covered | [Existing SDK knowledge](../platform-fit.md#use-existing-sdk-knowledge) |

## Voice and communication

- **Player conversation:** the desktop Unity client has
  [voice chat](https://github.com/decentraland/unity-explorer/blob/333aa8826979186f1380058cc75f74b9630e4879/docs/livekit-networking.md#voice-chat),
  so the scene needs no voice transport. It does not give a game-controlled team channel, guaranteed
  audibility or mic use by everyone: offer authored cues as a no-mic route.
- **Mobile:** proximity voice is listed as unavailable
  ([gap list](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/build-for-mobile/mobile-client/missing-features.md)).
  Choose cues or a separate communication route when that client matters.
- **Speech activity** (a speaker marker, a turn-taking cue): SDK 7.32.0+, with conditions in
  [voice activity evidence](sdk-scene-examples.md#voice-activity-evidence). It proves neither audibility nor
  words; missing data is not silence.
- **Candidates, not promises:** volume-based hazards and spoken commands need an implementation check;
  private team voice needs its own route, and scene code does not freely control the
  [private-call service](https://docs.decentraland.org/apis/apis/comms-gatekeeper/private-voice-chat).

## Shared scene state

Players can share orders, ingredients or an objective, but avatars seeing each other shares no game
state. Decide which actions change the shared situation, what happens when two players act at once, and
how someone joins or leaves. Choose the route from those requirements:

- **Serverless:** `syncEntity` shares selected components, including custom ones, without a game server;
  nothing persists after everyone leaves. The
  [docs](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/serverless-multiplayer.md)
  deprecate MessageBus and describe waiting for synchronization: let a joining player catch up before an
  important action.
- **[Authoritative server](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/authoritative-servers.md):**
  a different setup, for when authority, persistence or anti-cheat is load-bearing.
- **Isolated solo World:** a single-player configuration removes other avatars, chat and scene
  synchronization, for a personal puzzle or horror journey
  ([setting](platform-implementation-notes.md#solo-world-configuration)).

None of these promises latency, fairness or a complete multiplayer game.

## Groups and private sessions

A festival with a common objective, several teams in separate rounds and a private four-person adventure
make different promises. Resolve only the separation the experience needs.

| Player promise | Design consequence and route |
| --- | --- |
| Find people to play with | Decide: arrive as a group, join an open lobby, or automatic matching (needs an identified implementation). A link or event brings people to a destination; it does not form a party. |
| Each group has its own match | The game assigns groups and keeps orders, score and round rules separate in custom state with validation. Decide what late arrival, leaving and rejoining mean. |
| Other groups cannot see or hear this match | Separate game state does not separate avatars or voice, and hiding a model or HUD is not privacy. Check a supported session/deployment/communication route before promising a private instance. |
| Only invited people can enter | World access settings close a destination. Check whose access is restricted and how invitees enter; one closed World is not a fresh copy per group ([publishing and access](dcl-platform-facts.md#publishing-access-and-population)). |

No ready-made party-instance solution covering all four is established. That is a knowledge gap, not a
ban: keep the concept, investigate the missing part, and discuss any change in who can see, hear or join
with the owner.

**Crowd size:** choose the group size from the activity, then check that those players can meet, receive
the right state and act on the target client. No universal limit is established
([population evidence](platform-implementation-notes.md#population-and-presence)). Public attendance
estimates do not prove that someone joined or finished a match: use the game's own record.

## HTN bots and reusable logic

A guard, stalker or bot teammate can choose actions from sensed conditions with a reusable HTN module.
Implement with **htn-npcs**, and use **npc-navigation** for obstacle-aware movement.

- The module is a [test scene](https://github.com/decentraland/sdk7-test-scenes/blob/122a3ff2e87b7e89a6c6ea415eb140dd51716125/scenes/96,-11-htn-planner/src/htn-planner/README.md)
  to copy into a project, not an SDK built-in or published package; keep its license notices. Its
  [NPC guide](https://github.com/decentraland/sdk7-test-scenes/blob/122a3ff2e87b7e89a6c6ea415eb140dd51716125/scenes/96,-11-htn-planner/src/htn-planner/npc/README.md)
  separates domains, sensed facts, executors and replanning. The
  [delivery recipe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/htn-delivery.md)
  shows live routes with a fallback when a helper becomes unavailable.
- Its guard/stalker examples are starting logic. A usable teammate still needs this game's domain,
  actions, perception, integration and quality checks: do not call HTN a ready-made NPC, a free solo mode
  or a tested replacement for a person.
