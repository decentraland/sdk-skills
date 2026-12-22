# Co-op encounters on the Multiplayer Server

Companion to **authoritative-server** → *Co-op encounters*. Patterns for PvE fights run by the server: a boss or wave whose attacks every player sees at the same moment, a fight with a beginning and an end, and several parties at once. Design side (telegraph timing, phases, readability): **dcl-gdd** → `references/combat-design.md`.

## Telegraphed attacks: the server decides once, clients draw from a seed

1. **The server picks the attack and publishes one decision.** Write it to a server-only synced component on a fixed-sync-id entity (or send it as a message): `{ seq, kind, seed, telegraphAt, executeAt, endsAt, targets }`. Times are the server's `Date.now()`; `seq` increments per attack so clients notice a new one even when `kind` repeats. A synced component also reaches a player who arrives mid-attack, who then draws it from the right moment.
2. **Clients expand the pattern from the seed.** Positions, counts and order come from a seeded generator in `shared/` that the server also runs, so every client and the server agree on every shape without sending them (below).
3. **Clients schedule on the server clock.** Convert with the offset from **SKILL.md** → *Countdowns cross the wire as time remaining* (`serverNow()`), never by comparing server times with the local clock. Publish each wave `lead` ms (≈ 400–1,100 ms) before its warning must appear, so latency does not eat the warning; a cue that arrives after its impact time is dropped, not played late.
4. **One shape drives the warning and the hit.** The decal on the floor and the hit test read the same shape object, and the warning stays until the hit window closes, so what players dodge is what hits.
5. **Each client tests its own avatar at impact** and sends `hitMe { attackId }` once. The server keeps the attacks it launched and accepts one hit per player per attack, only inside a window around the impact; it computes the damage itself.

```typescript
// shared/rng.ts: mulberry32, a small seeded generator; same sequence on server and clients
export function rng(seed: number) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// server: one hit per player per attack, only near the impact
type Attack = { hitAt: number; activeUntil: number; damage: number; hits: Set<string> }
const attacks = new Map<number, Attack>()

room.onMessage('hitMe', (data, context) => {
  if (!context) return
  const who = context.from.toLowerCase()
  const attack = attacks.get(data.attackId)
  const now = Date.now()
  if (!attack || now < attack.hitAt - 400 || now > attack.activeUntil + 1500) return // the window absorbs latency
  if (attack.hits.has(who)) return
  attack.hits.add(who)
  applyDamage(who, attack.damage) // server-owned health; the client sent no number
})
```

Prune attacks a few seconds after `activeUntil`. A simpler form for attacks nobody joins mid-way: send `{ id, kind, windupMs, activeMs, shape }` as a message and let each client start its own timer on arrival; it needs no clock offset, but a late joiner never sees an attack already under way.

**Fit:** this trusts each client to report hits on itself. A modified client can simply never send `hitMe` and become invulnerable. In co-op PvE that mostly costs nobody else, with one exception: under a roster lock, an invulnerable player who never fights and never leaves keeps the fight running and everyone else spectating. The lifecycle's fight-length cap and inactivity rule below end that case. For PvP, ranked or rewarded outcomes, decide hits on the server from its own player positions, or use shooter-style claims with lag rewind (`server-patterns.md` → *Hit and projectile claims*). Damage a player deals to others is never client-decided.

## Encounter lifecycle

A fight as a server-owned phase machine on one synced state component: `ready → joining → countdown → fight phases → victory | failure → ready`.

- **Every transition checks the current phase first.** Duplicate, late or out-of-order messages (a second `join`, a `ready` after the fight started) then do nothing instead of restarting something.
- **Join window, then roster lock.** Players join during `joining`; when the countdown ends the roster is fixed. Arrivals after that, and a participant who reloads mid-fight, watch as spectators until the next round.
- **Lobby vote:** everyone ready starts the countdown at ~5 s, at least half ready at ~30 s (the rest can still vote to shorten it), fewer than half cancels it. Players still in an intro count as present but cannot vote; hold a finished countdown for them up to a cap.
- **Abandonment:** when no participant has been inside the arena (server-read positions: **SKILL.md** → *Server Reading Player Positions*) for a grace period (~60 s), reset, so the next visitor finds a fresh fight. Also reset when every participant has left the room.
- **Failsafes:** an end state (victory, loss) that has not advanced after a timeout is forced on; a phase that waits on a client event has a deadline.
- **The fight itself has a maximum length.** Past a cap (a few times the expected fight length) it ends as a failure. Also drop from the roster a participant who has dealt no damage and taken no hit for a long stretch (a minute or two), as if they had left; the fight ends when no active participant remains. Neither depends on what any one client reports.
- **Reset with `createOrReplace(state, initialState())`.** One function builds the whole initial value, so no field from the last fight survives a reset (a stale `endsAt`, an old roster).
- **Fixed-rate writes keep their beat.** A server system that writes a pose or position every `PERIOD` seconds subtracts the period instead of zeroing the timer, so the rate does not drift with frame time: `timer = Math.min(timer - PERIOD, PERIOD)`. Write only the fields that changed (**SKILL.md** → *Performance Best Practices*).

## Several parties on one server and one arena

Running several independent fights (raids, matches) at once on one scene server:

- **Tag and number each instance.** Every synced component an instance owns carries its instance index, and each instance's singletons get a block of fixed sync ids: `base + stride × instance`, with `stride` larger than the number of singletons per instance and the blocks clear of every other fixed id. Create every instance's singletons once at server start and reset them in place: a fixed sync id cannot be reused after `removeEntity` (**multiplayer-sync** → *Enum Sync IDs*).
- **Send to the instance's players only:** `room.send(msg, data, { to: members })`, skipped when `members` is empty (**SKILL.md** → *Messages*, `to: []` broadcasts).
- **Clients show only their own instance.** Each client draws the entities whose instance matches its own, and hides the other parties' avatars with a client-local `AvatarModifierArea` over the arena: `AMT_HIDE_AVATARS` and `AMT_DISABLE_PASSPORTS`, `excludeIds` = own party plus self. Rewrite it only when the roster changes, and keep it the only hiding area over the arena (**player-avatar** → `references/modifier-areas.md`, overlapping areas).
- **Per-instance geometry hangs under one root entity per instance**, moved or hidden as a unit. Keep SDK exports (`Transform.create`, `engine.addEntity`) unpatched: a wrapper or a root parent does the job without changing behaviour for the SDK's own helpers.
- **Size the instance count from measured load:** ticks per second and milliseconds per server tick with N instances running (`scene-insights` metrics: `scene-insights.md`). Refuse a new instance at the cap and tell the players waiting.
