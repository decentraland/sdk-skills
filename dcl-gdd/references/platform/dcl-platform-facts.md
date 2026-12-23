# Decentraland services and publishing: design reference

Design consequences of platform services, from official docs and code reading, not a client test. A
documented service does not settle this creator's access, integration or client support. Reuse answers
under the [reuse rule](../platform-fit.md#reuse-the-platform-answer-before-researching-it-again) and keep
unresolved conflicts with them. Setup, permissions and sources are in the matching section of
[implementation notes](platform-implementation-notes.md): read it when implementing a service or when a
condition is disputed. Voice, shared state and HTN: [capabilities](dcl-capability-links.md). Input,
camera, media and mobile: [scene capabilities](scene-capabilities.md).

## Progress between visits and scenes

Choose from the design need: what must survive leaving, who may change it, whether another scene reads
it, and whether cross-device recovery matters. A checkpoint, live shared state and an account system
solve different problems.

- **Saved progress** needs no NFT. The Multiplayer Server's World and Player Storage survive restarts and
  redeploys, are server-only and belong to one location, not a universal inventory. Saves can fail and old
  saves must stay readable after updates: choose meaningful checkpoints and a recovery path
  ([persistence and authority](platform-implementation-notes.md#persistence-and-authority)).
- **Contested pickups and ranked rounds:** a server can check who acted, the phase, proximity and
  remaining resources before changing shared state, but you write those rules.
- **Progress across scenes** needs a common external backend with its own schema
  ([external requests](platform-implementation-notes.md#external-requests-and-authentication)). A
  recognized player is not proof of a valid score.
- Uses: a workshop that keeps its repairs, a chapter checkpoint, a tool unlocked on return. Store the
  small state that represents the promise; the room need not keep running.

## External services and live data

A scene can read a challenge schedule, a changing price or a community total from a service that exposes
it. Design the loading and failure state, and never let a stale value silently decide a competitive
result. Implementation:
[external requests and authentication](platform-implementation-notes.md#external-requests-and-authentication).

## Public state, private information and server availability

**Hidden roles or private hands:** a server can keep the secret and send each player only what they need.
Hiding a HUD does not protect a secret already sent to everyone. This is a design candidate, not an
audited secrecy guarantee: check what reaches each client
([private information](platform-implementation-notes.md#private-information)).

**Persistent progress does not require continuous simulation.** The documented server starts
when visitors arrive and sleeps after they leave. Production arrival may need a waiting activity
or clear loading state; connected players may still be waiting for game logic to become ready.
For growth or timers between visits, saving timestamps and applying elapsed progress on return
is a candidate, not proof of an always-running server. Use the server clock, whole units, a cap
and the kept remainder from **authoritative-server** → *Progress while nobody is in the scene*
(`{baseDir}/../authoritative-server/references/server-patterns.md`). Storage, authority and availability are
separate decisions. Timing guidance and readiness handling:
[server availability](platform-implementation-notes.md#server-availability-and-deployment-versions).

**Updates can split a gathering temporarily.** Visitors already inside stay on the old version while new
arrivals enter the new one. For a scheduled tournament, plan an update window or a rejoin step. Both
versions share saved progress, so plan compatibility
([deployment versions](platform-implementation-notes.md#server-availability-and-deployment-versions)).

## Identity and rewards

Details and sources: [identity and reward delivery](platform-implementation-notes.md#identity-and-reward-delivery).

- Players arrive with platform identity and avatar data. A guest identifier is not a wallet identity, and
  blockchain actions need the wallet. Guest recovery, migration and purchase retention are not
  established: check the login and claim flow before promising recovery or excluding guests.
- Player data can fill a roster, invite someone to an empty role or welcome an avatar. The role and its
  permissions belong to game state, not to the displayed name.
- **Rewards Service** delivers wearables and emotes, with transactions and anti-abuse checks. It does not
  validate that a player finished the challenge: connect the claim to the game's own completion rule.
- Delivery needs an eligible campaign, collection, stock and setup, and a requested souvenir may stay
  pending or fail. Show assignment, claim and delivery separately, and keep the playable reward useful to
  players who cannot claim the item.
- Wearables show an achievement elsewhere, but are not the only cross-scene progress; do not add them
  just for platform fit.

## Publishing, access and population

Permissions, quotas and sources: [World access and publishing](platform-implementation-notes.md#world-access-and-publishing).

- **Genesis City or World:** LAND puts the scene on a shared public map (ownership, rental or an owner's
  permission); a World is a separate destination with its own permissions. The choice affects arrival,
  neighbours, control and operating commitments. Follow the creator's choice, else the
  [Worlds-first default](../platform-fit.md#worlds-first-design)
  ([Publishing Options](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/publishing/publishing-options.md)).
- **Sky-heavy scenes favour a World:** a custom sky image stays sharper there (up to 4096x2048 when its
  file name ends in `_skybox`, against 1024x512 in Genesis City). Implementation: `lighting-environment`
  ([Sky image size](https://github.com/decentraland/docs/blob/4034bd5c932b17e0e15bb72ec3452703f4ab8ef6/creator/sdk7/interactivity/skybox-control.md#sky-image-size)).
- **Invited rehearsal or club event:** the World owner configures admission, including by community;
  scene code does not inherit that authority. Admission, publishing (which can cover single parcels) and
  streaming are separate permissions. Admission does not make deployed assets or per-player information
  secret, and club membership is not a team role in the game.
- **Population:** the sources disagree on capacity and none establishes the target World's playable
  number. Choose party size from the activity, then check admission, shared-state scope, server load and
  client rendering separately ([population evidence](platform-implementation-notes.md#population-and-presence)).
  An entry link does not put a party in the same instance or match, and no universal party-instance API
  is established ([groups and private sessions](dcl-capability-links.md#groups-and-private-sessions)).
- **Hub and chapters:** a World can hold several scenes. Give each transition a clear destination, wait
  until it is ready and decide which progress travels. One World name supplies no matchmaking, shared
  save or isolated matches. Storage allowance depends on the ownership route.
- **Releases:** publishing can replace existing content or add a separate location: choose the one that
  keeps returning players' progress. Players may get the previous version while a release is prepared, so
  an upload confirmation is not a release check.
- **Custom hosting** can serve a controlled test. Discovery and Foundation reward validation may differ
  there. Content ratings and moderation policy are not covered here: follow current guidance.

## Discovery and reasons to return

Organizer routes and sources: [event operations](platform-implementation-notes.md#events-and-social-operations).
Audience work: [acquisition](../acquisition.md).

- **Events** give a reason and a time to return, and RSVP sends an in-world alert at the start
  ([Finding Events](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/player/decentraland-in-world/finding-events.md)).
  Listings and map markers are entry points, not guaranteed traffic. Recurring listings and community
  links exist; organizer authorization and approval apply. RSVP is intent, not verified play: use game
  participation evidence for rewards. Connect the entry to a playable first moment.
- **Places** uses scene metadata; significant identity changes can lose likes and favourites, so keep the
  identity and entry promise stable. **World listing docs conflict:** the
  [Places FAQ](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/player/faqs/places.md)
  requires NAME ownership plus LAND or rental, while
  [Publishing](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/publishing/publishing.md)
  says Worlds are listed automatically with an opt-out. Check the target World before an acquisition plan
  depends on it.
- **Communities, friends and messaging** help players organize sessions. Scene code does not get those
  permissions: in-scene guild rules and notifications need their own implementation.
- **Hosted tournament or show:** authorized owners and admins can manage scene admins, bans and stream
  access. Private/community voice has separate authorization.

**Conditional programs.** Before a plan includes one, identify who configures it, what the player receives
and the route into this game ([programs](platform-implementation-notes.md#conditional-incentive-programs)):

- **Marketplace Credits:** a purchase incentive through an approved studio campaign, with access, budget
  and recipient conditions.
- **Profile Badges:** platform recognition; custom achievements need their own issuance agreement or saved
  progress.
- **Exploration Games:** a discovery trail with operator participation and a defined arrival location.
- **Foundation campaigns and featuring:** establish current participation, timing, selection and
  responsibility; audience is not guaranteed.

## Portable experiences and smart wearables

**Smart wearables** can carry a companion or an item-triggered side activity between places. They
run only for the wearer, so nearby players do not see the same experience. Build them with
[smart-wearables](../../../smart-wearables/SKILL.md).

**Other portable experiences** sit behind a client feature flag, and
[the docs](https://docs.decentraland.org/creator/sdk7/projects/portable-experiences) say current
versions do not support them: do not plan a game on one. An effect inside the creator's own scene
may be an alternative.

## Mobile and implementation routing

- The [mobile overview](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/build-for-mobile/mobile-client/overview.md)
  links clients, missing features, touch input, safe areas, device preview and performance. Publication is
  separate from mobile Discover and iOS curation, and store availability is separate from a playable
  action. Desktop success does not prove touch playability.
- When load time, media or crowd size matters, budget and profile a representative space before expanding
  content ([Performance Optimization](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/optimizing/performance-optimization.md)).
  More parcels do not guarantee smooth play.
- For an uncertain scene-callable action, follow the
  [runtime module and permission references](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/contributor/runtime/overview.md).
  Permission advice depends on the application type
  ([runtime permissions](platform-implementation-notes.md#runtime-permissions)).

## Priority gaps to refresh when needed

- Eligibility and credentials for the selected service; notification consent and client support.
- World listing eligibility where the sources conflict.
- Guest identity recovery and the exact purchase/reward flow.
- Portable support in the target release; mobile support for the game's essential actions.
- Storage lifecycle and migration for the chosen backend; current quotas and policy at release.

Record the answer, source, date and remaining condition in the project's research.
