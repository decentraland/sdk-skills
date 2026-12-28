# Platform implementation notes

Technical conditions and sources behind [services and publishing](dcl-platform-facts.md), which holds the
player possibility and design consequences. Read the relevant section when implementing a service or
checking a disputed condition, not while brainstorming. This is documentation and source reading, not a
client test or security audit. Keep client and version qualifiers and unresolved conflicts, under the
[reuse rule](../platform-fit.md#reuse-the-platform-answer-before-researching-it-again).

## Persistence and authority

Implementation: **authoritative-server** (`{baseDir}/../authoritative-server/SKILL.md`); only the
design-relevant conditions are here.

- Setup requires the SDK/runtime `auth-server` branch and `authoritativeMultiplayer` metadata
  ([docs](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/authoritative-servers.md)).
- Clients send action requests; the server checks phase, sender (`context.from`), proximity
  (`PlayerIdentityData`) and remaining resources, with validators on protected components.
- Keep active state in memory and save at checkpoints. Storage writes return `false` on failure: keep the
  pending change and retry. The server runs five requests at a time, shared by saves and external calls,
  and queues the rest, so schedule bursts.
- Version saved objects: old progress survives deployment and can reappear months later.
- [Gem Rush server](https://github.com/decentraland/sdk7-test-scenes/blob/5606ac68816094771e5e3e393d75b433213700f1/scenes/92,-9-authoritative-server-gem-rush/src/server/server.ts)
  is a candidate for rounds, a contested pickup and checkpoint saves. A crash can lose the current round,
  and separate player writes are not an atomic transaction. Production fairness is not established.

## External requests and authentication

SDK code can use REST or WebSockets with a backend that may serve several scenes. Signed Fetch
authenticates the player session: the receiver validates the signature and request age. It does not
validate scores or game rules. Check the service's exposed data, access, rate limits and operating needs
([Network Connections](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/network-connections.md)).

## Server availability and deployment versions

- The server shuts down roughly two minutes after the last visitor, and a production cold start takes
  about 15 seconds (guidance, not a guarantee); local preview starts instantly. `isStateSyncronized()`
  turning true proves the server is up; a heartbeat only helps notice one that dies later
  (**authoritative-server**). Provide an arrival state until then.
- Each deployment hash has its own server: existing visitors stay on the old version while new arrivals
  load the new one. Both share persistent storage, so design schema compatibility and overlapping writes
  ([publishing new versions](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/authoritative-servers.md#publishing-new-versions)).

## Identity and reward delivery

- `getPlayer()` supplies profile data and distinguishes a wallet address from a locally generated guest
  identifier; blockchain operations need the actual public key. Scene entry/exit events keep a roster
  current. Implementation: `player-avatar`,
  [User Data](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/interactivity/user-data.md).
- The [Rewards Service](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/rewards/overview.md)
  needs an approved mintable collection, campaign stock, minting permission and an enabled
  dispenser/key; delivery also depends on funding and campaign conditions
  ([campaign setup](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/rewards/getting-started.md)).
- A scene or server requests a reward through the configured claim route. Track assignment, claim and
  transaction separately so the UI can show a pending souvenir
  ([requests](https://docs.decentraland.org/apis/apis/rewards/rewards.md),
  [claims](https://docs.decentraland.org/apis/apis/rewards/claims.md)). Wallet-signed campaign management
  and configured dispenser requests are different permissions.

## World access and publishing

- **Quotas:** the storage budget depends on wallet holdings; ENS Worlds have a separate fixed budget.
  Refresh prices and quotas when they influence scope
  ([Publishing](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/publishing/publishing.md)).
- **Deployment mode:** the ordinary CLI World deployment can replace an existing scene; `--multi-scene`
  with distinct coordinates adds locations. In a multi-scene World, World-level metadata is managed
  separately in Creator Hub. Verify the destination and readiness on arrival, and plan storage migration.
- **Conversion:** players can receive the previous working version until asset bundle conversion
  completes.
- **Access:** the [Worlds API](https://docs.decentraland.org/apis/apis/worlds/overview) separates access
  from deploy/stream permissions; most writes need signed owner authorization. Deployment permissions may
  cover specific parcels.
- **Community access:** changing it requires World ownership; adding a community also requires allow-list
  access mode and a signer who belongs to that community
  ([permissions](https://docs.decentraland.org/apis/apis/worlds/content-server.md#add-community-to-access-allow-list)).

## Population and presence

- The [Archipelago overview](https://docs.decentraland.org/apis/apis/archipelago-workers/overview.md) and
  [Stats Service](https://docs.decentraland.org/apis/apis/archipelago-workers/stats-service.md) describe a
  migration to Pulse: uncapped `C{n}` islands, each mapped by Gatekeeper to one LiveKit room.
  `maxPeers = 0` means uncapped, replacing the older value 100. That is a service architecture, not tested
  capacity of any client or game server, nor one shared game state.
- **Unresolved conflict:** [Publishing Options](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/publishing/publishing-options.md)
  has a separate 100-user World wording. Resolve it for the selected host; promise neither figure.
- **Attendance tools:** public Stats and hot-scene reads can feed an activity board. They are approximate:
  peers without heartbeats may be missing, and `core-status.userCount` keeps its last value when
  unhealthy. Use the game's own validated roster for admission, scoring and completion.

## Events and social operations

- **Events:** the [Events API](https://docs.decentraland.org/apis/apis/events/events.md) documents
  recurrence and community links, with wallet-authorized organizer operations and approval for new
  listings. [RSVP/attendees](https://docs.decentraland.org/apis/apis/events/event-attendees.md) records
  intent. Keep the event schedule separate from the game's round timer.
- **Communities and friends:** clubs have membership, posts, invitations and linked places; public or
  private admission and listed or unlisted visibility are separate settings.
  [Social authentication](https://docs.decentraland.org/apis/apis/social-service/authentication.md) and
  [Communities](https://docs.decentraland.org/apis/apis/social-service/communities.md) require user-wallet
  authorization and explicitly reject scene-based requests; administrative bearer access is a separate
  role. An authorized companion tool is a possible route: until one exists, keep a manual communication
  route. Do not assume the game can read a friendship graph, import a party or message a player.
- **Notifications:** in-app, email and mobile/desktop infrastructure exists
  ([Backend Services](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/contributor/architecture/services.md)).
- **Hosted shows:** Gatekeeper documents scene Signed Fetch for
  [scene admins](https://docs.decentraland.org/apis/apis/comms-gatekeeper/scene-administration.md),
  [bans](https://docs.decentraland.org/apis/apis/comms-gatekeeper/scene-bans.md) and
  [stream access](https://docs.decentraland.org/apis/apis/comms-gatekeeper/scene-stream-access.md), after
  ownership/admin and place metadata checks. `@dcl/sdk/cast` (SDK 7.35.1+) follows the place's live stream
  and drives DCL Cast presentations and the stream key from a scene-made screen or admin panel: audio-video
  (`{baseDir}/../audio-video/SKILL.md` → Live stream and DCL Cast).
- **Private/community voice** uses a separate service authorization route.

## Runtime permissions

The [scene metadata guide](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/projects/scene-metadata.md#permissions)
describes `requiredPermissions`; the client enforces them only for smart wearables, not for ordinary
LAND/World scenes. An old permission list alone does not decide whether an action is available.

## Conditional incentive programs

- **Marketplace Credits:** the [Studio operator route](https://docs.decentraland.org/apis/apis/credits-server/studio-operators.md)
  needs an assigned operator, an enabled studio budget and an eligible recipient. Seasonal goal credits and
  Studio/on-demand grants have different units and conditions. Not a general game currency.
- **Profile Badges:** [definitions and progress](https://docs.decentraland.org/apis/apis/badges/overview.md);
  processing is event-driven platform infrastructure.
- **Exploration Games:** [games](https://docs.decentraland.org/apis/apis/exploration-games/games.md) and
  challenge creation are admin routes.

## Private information

The authoritative server has both broadcast synced components and
[messages addressed to specific players](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/authoritative-servers.md#messages).
Keeping the secret on the server and messaging only its recipient is an inference from those routes, not a
security audit: inspect recipient handling before promising secrecy.

## Solo World configuration

For a personal puzzle or horror journey that other avatars would disrupt, set
`worldConfiguration.fixedAdapter` to `offline:offline` in `scene.json`. It removes the World's
Communication Service and its built-in avatar visibility, chat and scene synchronization
([single-player section](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/networking/serverless-multiplayer.md);
not tested here). An external backend/WebSocket remains possible. It does not make the scene work without
an internet connection.
