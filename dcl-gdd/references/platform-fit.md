# Platform fit: the playable action, not just the API

Use when shaping play or reviewing a load-bearing action. Keep the creator's intended sensation, and use
platform knowledge to open design options as well as resolve risky dependencies: connect a capability to
something the player could do or understand, say when it helps, and keep the conditions that change the
design. Explain consequences in player language; API names, versions and diagnostics stay in the evidence
or implementation notes.

## Worlds-first design

For a new game without a chosen destination, assume a self-contained experience in a World: its own
arrival, play space and session flow. This is a design default to record as a working assumption, not a
platform restriction; keep a supplied deployment choice, and use Genesis City LAND when the creator
chooses it or the concept benefits from a shared city location. Plan the entry link and first playable
moment, since a World has no neighbouring foot traffic. Self-contained does not mean solo or one scene.
Access, footprint and deployment: [publishing reference](platform/dcl-platform-facts.md#publishing-access-and-population).

## Player mode

Before a choice depends on other players, recover from the owner's material how they play: solo,
separate personal runs in a shared space, cooperation, competition or a mix.

- Reuse a clear choice. If it is unknown and changes the design, ask one plain question about playing
  together; save a deferred answer as open. Record which actions or outcomes are personal or shared, and
  any group requirement.
- Several avatars being present is not shared gameplay or state, and local feedback is not shared state.
  For shared actions, identify what others actually receive.
- A solo first try leaves the whole game's multiplayer untested, not cancelled.
- **Separate personal runs are visible to everyone there:** other visitors watch a player react to things
  they cannot see. Record how the design presents that (said to be solo in the description and on screen,
  other avatars hidden in the play area, separate spots) or choose shared play (**multiplayer-sync** →
  *Shared or per-visitor? Decide first*).
- A leaderboard promises a fair comparison: plan where scores are verified before promising one
  (**authoritative-server**).
- For private or separate group play, use
  [groups and private sessions](platform/dcl-capability-links.md#groups-and-private-sessions) to separate
  finding a party, match rules, visibility/voice and entry. Clarify only the one that affects the idea.

## Reuse the platform answer before researching it again

Start from the game need in the [capability map](platform/dcl-capability-links.md) and read the matching
section.

- **Reuse an applicable, source-backed answer; research only the remaining gap.** Match it to the intended
  client, SDK or library revision, deployment and action. It settles feasibility in that scope, not feel
  in this game.
- **Reopen an established capability only after a reproducible failure.** A new project or concept, a newer
  version number, an old filename, doubt or a conflicting claim alone is not enough. Diagnose that failure
  with steps, expected and actual behaviour and target build, not the whole platform.
- **A property outside the established scope is a separate question:** local avatar carry does not settle
  how remote avatars look on a moving deck. Release availability, pricing and access need current evidence.
- **Keep supported, unsupported and not established apart,** with the client checked. Missing knowledge is
  not absence, a client feature is not automatically scene-callable, and a documented route is not the only
  one.
- Save the answer with its source or revision, checked date and limits in the project's design or research
  record. Reusable corrections are for the skill's maintainers.

**Delegating platform research:** pass the settled conclusions with their scope and paths (or excerpts) as
inputs, then only the unanswered questions; a topic such as "camera" or "mobile" is not a question. Pass
the same rule to further workers, and check returned claims for lost qualifiers and repeated work.
Resource limits and saving: [research delivery](research-delivery.md). None of this narrows research into
games, mechanics, communities or implementations.

## Use existing SDK knowledge

For a gap in the bundle, in this order:

1. The installed `sdk-skills`: the `sdk-scenes` index routes to the topic. Read only the needed one. If
   absent, use the [catalog](https://github.com/decentraland/sdk-skills) and its primary docs; designing a
   game does not require installing them.
2. Templates and gameplay examples: the
   [Example Scenes page](https://docs.decentraland.org/creator/tutorials-and-examples/examples), which links
   to the Decentraland Studios catalog.
3. Mechanics and design options: [sdk7-test-scenes](https://github.com/decentraland/sdk7-test-scenes).
   Inspect the code, package version and notes before proposing one. A folder name is a lead, a branch
   example is not proof of stable support, and a dependency range or `latest` does not say which version
   ran.

An official source or installed copy is not automatically current for the target: keep its version, client
and evidence scope, and leave an unknown revision unknown. Reading implementation detail during a design
interview does not start the SDK skills' scene-editing workflow or its build approvals.

## Check the action

Trace one repetition: **player input → what the scene controls → visible/audible response → what the
player can notice and choose next**, with the actual camera, avatar and target client, including touch. An
animation, attachment or camera API existing does not prove that together they give precise hand
interaction, a readable close-up or good control.

- **Name what supplies each dependency:** a client feature, a scene-callable API, custom
  scene/asset/server work, or something unverified, with its version and test conditions. Do the same for
  every alternative you offer, not only the owner's idea.
- Device support, scene-callable control and experienced quality are separate claims. Undocumented is not
  impossible; possible is not cheap. "Probably free" still claims effort: describe the work instead.
- **Before calling a design robust, try a counterexample:** a player holds control, reacquires it, leaves,
  or joins after a busier session. State what the rule handles and leave the rest unverified.
- Tell the owner what works, what is uncertain and what changes in feel or effort. An owner's workaround is
  a candidate: record what it could preserve and the smallest check it needs. If a workaround changes the
  core sensation, offer the trade-off; do not quietly replace their idea.
- An unresolved dependency stays `TBD:` with a focused check, not a promised feature or an ordinary
  later-version cut. Test the smallest risky interaction in the intended client before calling its feel
  proven; documentation supports feasibility only.

Also ask whether the design fits how people enter, leave, observe and control play here. Creator Success
needs interesting solo play that another player improves; in general design an intentionally group-only
experience is valid. Either way, verify a load-bearing invite, matchmaking or minimum-crowd assumption.
Do not add wearables, rewards or social systems merely to look platform-specific.
