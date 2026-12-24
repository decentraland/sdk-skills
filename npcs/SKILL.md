---
name: npcs
description: "Create NPCs in Decentraland: the NPC Smart Item for characters that talk (branching dialogue), AvatarShape wearables and emotes, or GLB and primitive bodies. Use for shopkeepers, guards, quest givers and other non-player characters; choose SDK/FSM, HTN or hybrid behavior. For obstacle-aware ground movement, load npc-navigation. For the live player see player-avatar."
---

# NPCs in Decentraland

Choose the character's representation and decision logic separately.

| Representation | Use when |
|---|---|
| **NPC Smart Item** (an `AvatarShape` plus a dialogue script) | The character talks: click-to-talk, branching conversation. Start here for guides, shopkeepers and quest givers |
| **AvatarShape** on its own | An avatar that does not talk, or has your own dialogue UI: wearables, expressions or a copy of the player |
| **GLB or primitives with SDK components** | Custom movement/animation, or a prototype body; the game owns interactions |

An AvatarShape or GLB-body NPC standing in the scene at load is a composite entity (through the MCP, `search_catalog` for an NPC item first), and code attaches its behaviour after a lookup by name (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*).

**Dress any NPC** in the editor with the entity's **+** menu → **Avatar Shape (NPC)**: body, skin and hair colours, one wearable row per slot picked from the scene's `.glb` wearables, the base avatars or the Marketplace catalog (or a pasted URN or path), and an **Animation** row (scene `_emote.glb`, built-in or catalog emote) with **Play again**.

For behavior selection, extensions or integration, read [behavior-selection.md](references/behavior-selection.md).
Choose SDK systems, FSM/HFSM, HTN or a hybrid from the actual tasks, reuse, recovery and available cost evidence.
For chosen HTN behavior, load `htn-npcs` for domain authoring, module setup and host contracts.
For paths around obstacles, stacked floors, changing geometry or traversal actions, load
`npc-navigation` for pathfinding, the movement executor and scene verification.

Animation, sound and movement adapters can serve either controller. Give movement and rotation one owner at a time.
Stop or coordinate path-following, tweens and the NPC item's `turnToPlayer` before another executor drives the same Transform.
Check completion and cancellation against the body's actual motion; AvatarShape uses engine-managed movement
and has the playback limits below. AvatarShape needs game-owned adapters/executors for HTN.

Either body can take **planned behaviour** (patrol, notice, chase, search, give up) from the HTN planner module: see *Behaviour: the HTN planner module* below.

---

## Approach 1 — NPC Smart Item (characters that talk)

The default for any NPC with dialogue. It brings the click target, hover text, dialog panel, branching answers, turning to the player and closing when they walk away. Do not install `dcl-npc-toolkit` in a scene: it is no longer recommended. In a scene that already uses it, leave it working unless the user asks to replace it.

1. **Place it:** the **NPC** item, Smart Items → **Social**. Through the MCP: `search_catalog` for `npc`, then `place_smart_item` (**creator-hub-mcp**). Its files land in `assets/asset-packs/npc/`.
2. **Write the conversation** in the item's `dialogs.json`:

```json
{
  "start": { "text": "Halt! Have you brought the key?", "animation": "wave", "options": [
    { "label": "Where is it?", "goTo": "hint" },
    { "label": "Not yet" }
  ] },
  "hint": { "text": "Look behind the waterfall.", "next": "bye" },
  "bye": { "text": "Good luck!", "end": true },
  "hasKey": { "text": "You found it. Go on through.", "end": true }
}
```

3. **Dress it** in its **Avatar Shape** component (editor or code, Approach 2).

Every param, the line format, events and error messages: **script-components** → `references/smart-items.md` → *NPC*.

- **Two NPCs with different conversations** need two files: copies of the item share `assets/asset-packs/npc/`, so give each its own **Dialogs File** (a path starting `assets/`, outside `assets/asset-packs/`, which an item update overwrites).
- **`turnToPlayer` turns the NPC's entity when a talk starts**, and its children turn with it. Place fixed objects (a sign, a counter) unparented, beside the NPC.
- **The item does not stop other movement.** If code walks the NPC, stop it on the `click` event.

### Drive the conversation from game code

Scripts start before `main()` runs, so the item's instance is available there. `firstLine` is read each time a talk starts: change it when quest state changes.

```typescript
import { engine } from '@dcl/sdk/ecs'
import { getScriptInstance } from '~sdk/script-utils'

const NPC_SCRIPT = 'assets/asset-packs/npc/Npc.tsx' // must equal the Script's `path` in the composite

export function main() {
  const guard = engine.getEntityOrNullByName('Guard')
  const npc = guard && getScriptInstance(guard, NPC_SCRIPT)
  if (!npc) return

  npc.onEvent('click', () => console.log('talk started'))
  onKeyFound(() => { npc.firstLine = 'hasKey' }) // onKeyFound: your game's own hook
  // npc.talk() and npc.endConversation() open and close it from code
}
```

**Run code when a line or answer is reached** (give a reward, open a gate): the item only emits `click` and `approach`, so extend a copy of `Npc.tsx`, made with the four steps in **script-components** → `references/smart-items.md` → *Versions and updating placed items*. Add `event?: string` to `DialogLine`, and in `goTo`, after `this.current = name!`, add `if (line.event) this.emit(line.event)`. A line with `"event": "questAccepted"` then reaches `npc.onEvent('questAccepted', …)`. Keep quest progress in game state, not in the dialog.

### A talking NPC with a GLB body

The dialogue works without an avatar [read from the item's source, not tried in-world]: place the item and swap its `AvatarShape` for a `GltfContainer`. Set **Speaker Name** (there is no name tag to read), and expect `animation` in `dialogs.json` to do nothing: it only plays emotes on an `AvatarShape`, so play clips with `Animator`. The click box is 0.8 × 1.9 × 0.8 m from the entity's origin up, and turning assumes the model faces +Z.

---

## Approach 2 — AvatarShape (Decentraland avatar look)

Create an NPC that looks like a Decentraland player avatar, dressed in any wearables.

```typescript
import { engine, Transform, AvatarShape } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const npc = engine.addEntity()
Transform.create(npc, { position: Vector3.create(8, 0, 8) })

AvatarShape.create(npc, {
  id: 'guard-0001',          // unique; its last 4 characters show beside the name
  name: 'Guard',             // display name shown above head
  bodyShape: 'urn:decentraland:off-chain:base-avatars:BaseMale', // or BaseFemale
  wearables: [
    'urn:decentraland:off-chain:base-avatars:eyebrows_00',
    'urn:decentraland:off-chain:base-avatars:mouth_00',
    'urn:decentraland:off-chain:base-avatars:eyes_00',
    'urn:decentraland:off-chain:base-avatars:blue_tshirt',
    'urn:decentraland:off-chain:base-avatars:brown_pants',
    'urn:decentraland:off-chain:base-avatars:classic_shoes',
    'urn:decentraland:off-chain:base-avatars:short_hair',
  ],
  hairColor: { r: 0.92, g: 0.76, b: 0.62 }, // RGB 0–1
  skinColor: { r: 0.94, g: 0.85, b: 0.6 },
})
```

**Notes:**
- Include eyebrows, mouth and eyes wearables to choose the face; without them the avatar shows the default face.
- `id` is required and must be unique per AvatarShape entity. **The Explorer prints the last 4 characters of `id` after the name**, in faded text, the way an unclaimed player name shows its address. An NPC has no profile, so it always gets the suffix and no field turns it off: `id: 'guard-1'` with `name: 'Guard'` renders as "Guard" with a faded "rd-1" appended. Choose ids whose last four characters look intentional, such as `guard-0001` (an id shorter than 4 characters shows `0000`). The only way to lose the suffix is to drop the whole tag.
- Set `name: ''` (empty string) to suppress the name tag above the NPC's head, suffix included.
- `wearables` also takes paths of wearable `.glb` files shipped in the scene (file rules: **player-avatar** → `references/scene-wearables.md`). Of two items in the same category, only the later one renders.
- Moving the `Transform` position causes the NPC to walk/run to the destination (it does not teleport). This mutation DOES take effect — unlike the read-only player `Transform`. You can also drive movement with `Tween` (`Tween.Mode.Move`) + `TweenSequence` for scripted paths; the avatar plays its walk animation along the tween. For an NPC that continuously chases the player (or another moving target), use `Tween.setMoveContinuous`; re-creating `setMove` tweens every frame jitters. See the **animations-tweens** skill ("PITFALL — a CONSTANTLY changing target") and the [`79,-4-tween-following-cube`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/79,-4-tween-following-cube) test scene.
- **Server-moved NPCs** (Multiplayer Server): sync the route plus a teleport counter, not a position, and tween each client's copy along it: **npc-navigation** → `references/movement-and-recovery.md` → *Server-moved `AvatarShape` NPCs*.
- Use `expressionTriggerTimestamp` as a Lamport timestamp to replay the same emote: first play = 0, second play = 1, etc.
- **Clone the current player's look:** read `getPlayer()` and pass `userData.wearables` and `userData.emotes` straight into `AvatarShape.create`. `getPlayer()` may return null / empty emotes on the first frames — poll in a system until `userData.emotes.length > 0` before spawning (test scene 4,21).

### Label plate above the NPC's name (`AvatarNametag`)

`AvatarNametag` works on any entity with an `AvatarShape`, not just on players. Attach it to the same entity:

```typescript
import { AvatarNametag } from '@dcl/sdk/ecs'

AvatarNametag.create(npcEntity, { label: 'Shopkeeper' })
```

- `name: ''` on the `AvatarShape` shows **only** the plate, with no empty native name box under it — label an NPC with a title alone.

Field table, edge cases, and gotchas: **player-avatar** skill ("Custom Nametag Plates") and `{baseDir}/../player-avatar/references/avatar-nametag.md`.

### Playing expressions on an AvatarShape NPC

```typescript
AvatarShape.getMutable(npc).expressionTriggerId = 'wave'
AvatarShape.getMutable(npc).expressionTriggerTimestamp = 1
```

`expressionTriggerId` accepts a **built-in emote name** (`'robot'`, `'wave'`, ...) OR a **scene-emote `.glb` path** (e.g. `'animations/Snowball_Throw_emote.glb'`) — the same `_emote.glb`-suffixed files used with `triggerSceneEmote`. This is how you play a custom emote on an NPC (there is no `triggerSceneEmote` equivalent for AvatarShape entities). To cycle through the player's own emotes, set `expressionTriggerId = userData.emotes[i]`. A published Marketplace emote also works: pass its URN (`urn:decentraland:matic:collections-v2:<contract>:<itemId>`). The Explorer fetches it from the catalyst on first use and loops it if the emote is a looping one; it doesn't need to be listed in `emotes` [source; not yet seen in-world]. To find looping dances: `https://marketplace-api.decentraland.org/v1/catalog?category=emote&emoteCategory=dance&emotePlayMode=loop&first=100`.

**Before authoring a custom clip for an NPC pose (sit, idle variant), check the embedded emotes first.** The Explorer ships 21 emotes that `expressionTriggerId` accepts by name; the sitting ones **loop** and hold the pose with no re-trigger. Full list with ids and loop flags (single source of truth): `{baseDir}/../avatar-animations/references/embedded-emotes.md`. A built-in sit often reads more naturally than a hand-authored one. Next, the Creator Hub's Avatar Animations pack has 45 downloadable `_emote.glb` clips (stools, puffs, bean bags, ledges, chess, fishing, drinking, crafting…) that `expressionTriggerId` plays by file path — catalogued with previews in `{baseDir}/../avatar-animations/references/animation-catalog.md`. Only author a custom clip (**avatar-animations**) when neither fits.

Note: replaying the **same** `expressionTriggerId` value back-to-back requires bumping `expressionTriggerTimestamp`; setting a **different** id each time replays without touching the timestamp.

**AvatarShape playback limits** (mechanisms and workarounds: `{baseDir}/references/avatar-shape-npcs.md`):

- **Custom clips do not loop** on an `AvatarShape`; only built-in emotes whose loop flag is `yes` in the **avatar-animations** catalog (sitting poses, several social dances) hold a pose. For a sustained custom pose, retrigger a long clip (10–15 s) before it ends: each restart blends in from idle, so a short clip visibly re-poses every cycle (`{baseDir}/references/avatar-shape-npcs.md`).
- **Moving the NPC cancels its emote** (Transform write or `Tween`). Bake travel during an emote into the `_emote.glb` as root motion.
- **Hide it by scaling to `0.001`**, not by moving it away: a moved `AvatarShape` visibly walks there.
- **No masked (upper-body) emotes**: `expressionTriggerId` is always full-body.

### Copies of the player

A lookalike of the player — a line-up of "you", a clone posing in a shop, a twin that waves back — is an `AvatarShape` fed from live `getPlayer()` data (field mapping in **player-avatar**, clone bullet above), so it wears whatever the player's profile wears, not a scene's `AvatarShape` outfit on the player. To change what the live player wears, write `AvatarShape` on the player entity instead: **player-avatar** → *Dress the Player*.

- **An `AvatarShape` cannot be puppeted frame by frame:** the engine walks it toward the authored position and turns it to face its travel. For a mirror double, shadow or replay ghost, use a rigged humanoid GLB with an `Animator` and write its `Transform` each frame.
- **What a copy can visibly differ in** is decided by wearable categories (readable from the catalyst); scaling the copy (`1.07`, `0.93`, `1.10`) always shows.

Details for both: `{baseDir}/references/avatar-shape-npcs.md`.

### Mannequin mode (show wearables without a body)

Useful for storefronts and wearable displays:

```typescript
AvatarShape.create(mannequin, {
  id: 'mannequin-0001',
  name: 'Display',
  wearables: ['urn:decentraland:matic:collections-v2:0x...:0'],
  showOnlyWearables: true,
})
```

For the full `AvatarShape` field reference, body shape URNs, and common base wearable URNs, see **`{baseDir}/../player-avatar/references/avatar-apis.md`**.

---

## Approach 3 — GLB or primitive body with SDK components

For creatures, robots, enemies and custom models: `GltfContainer` + `Animator` on a composite entity, with movement and logic in code. For dialogue, see *A talking NPC with a GLB body* above.

Walk a fixed route (open ground, no obstacles; otherwise **npc-navigation**):

```typescript
import { Animator, EasingFunction, engine, Entity, Transform, Tween, tweenSystem } from '@dcl/sdk/ecs'
import { Quaternion, Vector3 } from '@dcl/sdk/math'

// The first point must differ from where the NPC stands. Speed in m/s.
export function patrol(npc: Entity, points: Vector3[], speed = 1.5) {
  let next = 0
  const walkToNext = () => {
    const from = Transform.get(npc).position
    const to = points[next]
    next = (next + 1) % points.length
    Transform.getMutable(npc).rotation = Quaternion.lookRotation(Vector3.subtract(to, from))
    Tween.setMove(npc, from, to, (Vector3.distance(from, to) / speed) * 1000, EasingFunction.EF_LINEAR)
  }
  Animator.playSingleAnimation(npc, 'Walk') // 'Walk' must be listed in Animator.states
  walkToNext()
  engine.addSystem(() => {
    if (tweenSystem.tweenCompleted(npc)) walkToNext()
  })
}
```

To chase the player or another moving target, use `Tween.setMoveContinuous` (**animations-tweens** → *PITFALL — a CONSTANTLY changing target*).

- **Every clip that can hold for an unknown time loops** (idle, talking, waiting for the player's click). A one-shot that ends leaves the NPC frozen or in its bind pose, depending on the client. Switch clips only on state changes: `playSingleAnimation` restarts a clip that is already playing. To switch without a pop, author the clips to share their first and last pose and switch at the end of a loop, which needs a scene-side clock (**animations-tweens** → *Looping clips report nothing*). On mobile keep at most two clips playing at once (**animations-tweens** → *Blending, and the mobile client*).
- **Give the NPC its own click target:** a child entity with `MeshCollider.setBox(child, ColliderLayer.CL_POINTER)` sized to the body. A slim model gives the pointer little to hit, and a pointer-only collider on an NPC that moves never shoves the player.
- **Conversation cameras** (framing from the NPC's facing, hiding the player's own avatar, releasing everything when the talk ends): **camera-control** → `references/camera-patterns.md` → *Dialog shots*.
- **An NPC that approaches or confronts the player moves in world space.** Pick its spot once (a ground point in front of the player at approach time) and let the player turn away from it. Parenting it to `engine.PlayerEntity` / `engine.CameraEntity`, or re-targeting it to a point in front of the camera every frame, makes it follow the camera when the player turns, which reads as broken (owner report and in-world camera-turn check, 2026-11-06).

---

## Adding interactivity to AvatarShape NPCs

AvatarShape entities are **not clickable** — they have no collider, so pointer events won't register on them directly. To let players interact with an AvatarShape NPC, use one of these approaches:

### Option A — Add a MeshCollider for click interaction

Attach an invisible collider to the same entity so `pointerEventsSystem` can detect clicks (see **add-interactivity** skill):

```typescript
import { MeshCollider, pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'

// invisible cylinder collider roughly matching avatar size.
// Pointer clicks require the CL_POINTER collider layer; MeshCollider defaults to
// all layers (which includes CL_POINTER), so an explicit layer is optional here.
// If you set a layer, include ColliderLayer.CL_POINTER or clicks won't register.
MeshCollider.setCylinder(npc)

pointerEventsSystem.onPointerDown(
  { entity: npc, opts: { button: InputAction.IA_POINTER, hoverText: 'Talk' } },
  () => {
    console.log('Player clicked NPC')
  }
)
```

### Option B — Proximity-based interaction

Trigger the interaction when the player walks near the NPC, with a native `TriggerArea` on a child entity (the area's size is its `Transform.scale`, so scaling the NPC entity itself would scale the avatar):

```typescript
import { engine, Transform, TriggerArea, triggerAreaEventsSystem } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const zone = engine.addEntity()
Transform.create(zone, { parent: npc, scale: Vector3.create(8, 8, 8) }) // ~4 m radius
TriggerArea.setSphere(zone)

triggerAreaEventsSystem.onTriggerEnter(zone, (result) => {
  if (result.trigger?.entity !== engine.PlayerEntity) return // local player only
  // start dialogue or other interaction (fires once per entry)
})
```

Full TriggerArea reference: **add-interactivity** → Trigger Areas.

---

## Behaviour: the HTN planner module

When the controller selection above favours HTN, load `htn-npcs` for the matching module revision, setup and domain authoring. The [sdk7-test-scenes HTN module](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/96,-11-htn-planner) is a TypeScript port of `urosidoki/htn_planner`, maintained as a test-scene module, not an SDK built-in or package. Use its installed or recorded revision for integration; `main` is a browsing entry point.

- **Behaviour lives in `.domain` files**, compiled to `.htn.ts` modules with `npm run htn:generate` (rerun after every `.domain` or include change; commit sources, `htn.config.json` and generated output together; never edit the generated file). TypeScript supplies perception (facts), executes primitive actions (`!move_to`, `!chase`, `!look_around`, …) and decides when to replan.
- **Host:** `GuardSquad` (`new GuardSquad({ planner: plannerFor(guardDomain), reasoning: 'reasoning' })`, then `guards.spawn([{ id, route, body }])`) registers one system for many NPCs; `createCapsuleBody` gives a model-free first guard, `possessEntityBody` drives an existing figure (GLB or `AvatarShape`). Positions and routes are **scene coordinates**. Call `guards.despawn()` when the encounter ends.
- **Kit:** sight (range, FOV cone, raycast line of sight), hearing (player footsteps and landings, noise bus), a seeded RNG and a pausable scene clock; example domains for a guard and a stalker.
- **The sample runs its NPCs on each client.** The game owns multiplayer authority and sync (**multiplayer-sync**, **authoritative-server**). The HTN module does not supply obstacle-aware pathfinding. Load `npc-navigation` to implement obstacle-aware move actions or shared server-owned routes. [HTN/HFSM delivery recipe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/htn-delivery.md)
- **Install:** follow the module guide (`src/htn-planner/README.md` → *Install by copying*): copy the library, the domain compiler, the notice command and the game-owned guard files, add the package scripts/hooks and `.dclignore` exclusions, keep the licence notices. The scene README holds a ready prompt for an agent-driven install; recipes in `src/htn-planner/HOW-TO.md`, domain design in `docs/htn-guidance.md`, examples in `docs/htn-examples-catalog.md`.
- A clean build proves nothing about the encounter: walk up to the NPC in the Explorer and check it patrols, notices and gives up as designed.

---

## Example scenes

Engine-team test scenes for the `AvatarShape` approach (exercised against the real engine):

- [4,20-avatar-shape](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,20-avatar-shape) — spawn AvatarShape NPCs with base-avatar wearables and with on-chain collection wearable URNs; `name: ''` to hide the name tag.
- [4,19-avatar-shape-movement](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,19-avatar-shape-movement) — moving an AvatarShape by mutating its `Transform` (walks to target) and by `Tween`/`TweenSequence`; an `AvatarAttach` box on the NPC's hand via its `id` (Unity desktop only: **player-avatar** → *Attach to a Specific Player*).
- [4,21-avatar-shape-emotes](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,21-avatar-shape-emotes) — clone the local player onto an NPC using `getPlayer().wearables` / `.emotes`, then cycle emotes via `expressionTriggerId`.
- [4,22-avatar-shape-scene-emotes](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,22-avatar-shape-scene-emotes) — play custom scene emotes on an NPC by setting `expressionTriggerId` to an `_emote.glb` path.

For dialogue flow, the docs example catalog (`{baseDir}/../sdk-scenes/references/example-scenes.md`) lists **The Fortune Teller**, a published game that models a conversation as an explicit state machine (`tryTransition` with allowed steps) and frames it with a pivot-mounted `VirtualCamera`.
