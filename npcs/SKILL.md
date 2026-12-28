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

**Dress any NPC** in the editor with the entity's **+** menu → **Avatar Shape (NPC)**: body, skin and hair colours, one wearable row per slot (the scene's `.glb` wearables, base avatars, the Marketplace catalog, or a pasted URN or path), and an **Animation** row (scene `_emote.glb`, built-in or catalog emote) with **Play again**.

| Also needed | Read |
|---|---|
| Choosing SDK systems, FSM/HFSM, HTN or a hybrid; adding behavior variants; cooperating NPCs | [behavior-selection.md](references/behavior-selection.md) |
| A custom held pose, movement during an emote, hiding, or a copy of the player | [avatar-shape-npcs.md](references/avatar-shape-npcs.md) |
| Planned behaviour (patrol, notice, chase, search, give up) with HTN | *Behaviour: the HTN planner module* below, then **htn-npcs** |
| Paths around obstacles, stacked floors, changing geometry, jumps or ladders | **npc-navigation** |

**Give movement and rotation one owner at a time.** Stop or coordinate path-following, tweens and the NPC item's `turnToPlayer` before another executor drives the same Transform. Check completion and cancellation against the body's actual motion.

---

## Approach 1 — NPC Smart Item (characters that talk)

The default for any NPC with dialogue: click target, hover text, dialog panel, branching answers, turning to the player, closing when they walk away. Do not install `dcl-npc-toolkit` in a scene: it is no longer recommended. In a scene that already uses it, leave it working unless the user asks to replace it.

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
  emotes: [],                // required by the type
  hairColor: { r: 0.92, g: 0.76, b: 0.62 }, // RGB 0–1
  skinColor: { r: 0.94, g: 0.85, b: 0.6 },
})
```

**Notes:**
- Include eyebrows, mouth and eyes wearables to choose the face; without them the avatar shows the default face.
- **`id` is required and unique per entity, and its last 4 characters show in faded text after the name.** No field turns the suffix off: `id: 'guard-1'` with `name: 'Guard'` renders as "Guard" with a faded "rd-1". Choose ids that end well, such as `guard-0001` (an id shorter than 4 characters shows `0000`).
- `name: ''` removes the whole name tag, suffix included.
- `wearables` also takes paths of wearable `.glb` files shipped in the scene (file rules: **player-avatar** → `references/scene-wearables.md`). Of two items in the same category, only the later one renders.
- **Changing `Transform.position` makes the NPC walk or run there; it does not teleport.** For scripted paths use `Tween` (`Tween.Mode.Move`) + `TweenSequence`; the walk animation plays along the tween. To chase the player or another moving target use `Tween.setMoveContinuous`, because re-creating `setMove` every frame jitters (**animations-tweens** → *PITFALL — a CONSTANTLY changing target*; test scene [`79,-4-tween-following-cube`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/79,-4-tween-following-cube)).
- **Server-moved NPCs** (Multiplayer Server): sync the route plus a teleport counter, not a position, and tween each client's copy along it: **npc-navigation** → `references/movement-and-recovery.md` → *Server-moved `AvatarShape` NPCs*.
- **Clone the current player's look:** with `const userData = getPlayer()`, pass `userData.wearables` and `userData.emotes` straight into `AvatarShape.create`. `getPlayer()` may return null or empty emotes on the first frames: poll in a system until `userData.emotes.length > 0` before spawning.

### Label plate above the NPC's name (`AvatarNametag`)

`AvatarNametag` works on any entity with an `AvatarShape`, not just on players. Attach it to the same entity:

```typescript
import { AvatarNametag } from '@dcl/sdk/ecs'

AvatarNametag.create(npcEntity, { label: 'Shopkeeper' })
```

With `name: ''` on the `AvatarShape`, only the plate shows, so the NPC carries a title alone. Fields, edge cases and gotchas: `{baseDir}/../player-avatar/references/avatar-nametag.md`.

### Playing expressions on an AvatarShape NPC

```typescript
AvatarShape.getMutable(npc).expressionTriggerId = 'wave'
AvatarShape.getMutable(npc).expressionTriggerTimestamp = 1
```

`expressionTriggerId` accepts:

- a **built-in emote name** (`'robot'`, `'wave'`, ...);
- a **scene-emote path** (`'animations/Snowball_Throw_emote.glb'`), the same `_emote.glb` files `triggerSceneEmote` uses. There is no `triggerSceneEmote` for AvatarShape entities;
- one of the player's own emotes (`userData.emotes[i]`);
- a published Marketplace emote URN (`urn:decentraland:matic:collections-v2:<contract>:<itemId>`). It is fetched on first use, loops if the emote is a looping one, and need not be listed in `emotes` [source; not yet seen in-world]. Looping dances: `https://marketplace-api.decentraland.org/v1/catalog?category=emote&emoteCategory=dance&emotePlayMode=loop&first=100`.

**To replay the same id, raise `expressionTriggerTimestamp`** (first play 0, second 1, ...). A different id plays without touching it.

**Before authoring a custom clip for an NPC pose, look in this order:**

1. The 21 emotes embedded in the Explorer: the sitting ones **loop** and hold the pose with no re-trigger, and often read more naturally than a hand-authored sit. Ids and loop flags: `{baseDir}/../avatar-animations/references/animation-catalog.md`.
2. The Creator Hub's Avatar Animations pack: 45 downloadable `_emote.glb` clips (stools, puffs, bean bags, ledges, chess, fishing, drinking, crafting…), played by file path. Previews: `{baseDir}/../avatar-animations/references/animation-catalog.md`.
3. A custom clip (**avatar-animations**).

**AvatarShape playback limits** (details and workarounds: [avatar-shape-npcs.md](references/avatar-shape-npcs.md)):

- **Custom clips do not loop**; only embedded emotes whose loop flag is `yes` hold a pose. For a sustained custom pose, retrigger a long clip (10–15 s) before it ends: each restart blends in from idle, so a short clip visibly re-poses every cycle.
- **Moving the NPC cancels its emote** (Transform write or `Tween`). Bake travel during an emote into the `_emote.glb` as root motion.
- **Hide it by scaling to `0.001`**, not by moving it away: it would visibly walk there.
- **No masked (upper-body) emotes**: `expressionTriggerId` is always full-body.

### Copies of the player

A lookalike (a line-up of "you", a posed clone, a twin that waves back) is an `AvatarShape` fed from live `getPlayer()` data (clone bullet above; field mapping in **player-avatar**), so it wears the player's profile, not a scene outfit set on the player. To change what the live player wears: **player-avatar** → *Dress the Player*.

- **An `AvatarShape` cannot be puppeted frame by frame:** the engine walks it toward the authored position and turns it to face its travel. For a mirror double, shadow or replay ghost, use a rigged humanoid GLB with an `Animator` and write its `Transform` each frame.
- **What a copy can visibly differ in** is decided by wearable categories (readable from the catalyst); scaling the copy (`1.07`, `0.93`, `1.10`) always shows.

Details for both: [avatar-shape-npcs.md](references/avatar-shape-npcs.md).

### Mannequin mode (show wearables without a body)

```typescript
AvatarShape.create(mannequin, {
  id: 'mannequin-0001',
  name: 'Display',
  wearables: ['urn:decentraland:matic:collections-v2:0x...:0'],
  emotes: [],
  showOnlyWearables: true,
})
```

All `AvatarShape` fields, body shape URNs and common base wearable URNs: `{baseDir}/../player-avatar/references/avatar-apis.md`.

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

To chase a moving target, use `Tween.setMoveContinuous` (Approach 2 notes).

- **Every clip that can hold for an unknown time loops** (idle, talking, waiting for a click). A one-shot that ends leaves the NPC frozen or in its bind pose, depending on the client.
- **Switch clips only on state changes:** `playSingleAnimation` restarts a clip that is already playing. To switch without a pop, author clips that share their first and last pose and switch at the end of a loop, which needs a scene-side clock (**animations-tweens** → *Looping clips report nothing*). On mobile keep at most two clips playing at once (**animations-tweens** → *Blending, and the mobile client*).
- **Give the NPC its own click target:** a child entity with `MeshCollider.setBox(child, ColliderLayer.CL_POINTER)` sized to the body. A slim model gives the pointer little to hit, and a pointer-only collider on an NPC that moves never shoves the player.
- **Conversation cameras** (framing from the NPC's facing, hiding the player's own avatar, releasing everything when the talk ends): **camera-control** → `references/camera-patterns.md` → *Dialog shots*.
- **An NPC that approaches or confronts the player moves in world space.** Pick its spot once (a ground point in front of the player at approach time) and let the player turn away from it. Parenting it to `engine.PlayerEntity` / `engine.CameraEntity`, or re-targeting it to a point in front of the camera every frame, makes it follow the camera when the player turns, which reads as broken.

---

## Adding interactivity to AvatarShape NPCs

AvatarShape entities are **not clickable**: they have no collider, so pointer events do not register on them. (The NPC Smart Item brings its own click target.) Use one of these:

### Option A — Add a MeshCollider for click interaction

Give the NPC an invisible child collider so `pointerEventsSystem` can detect clicks (**add-interactivity**). A primitive collider is centred on its entity and the NPC's origin is at its feet, so a collider on the NPC itself sits half underground.

```typescript
import { ColliderLayer, engine, InputAction, MeshCollider, pointerEventsSystem, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const clickBox = engine.addEntity()
Transform.create(clickBox, { parent: npc, position: Vector3.create(0, 0.95, 0), scale: Vector3.create(0.8, 1.9, 0.8) })
// Pointer only: clicks register, and the box never blocks or shoves players
MeshCollider.setBox(clickBox, ColliderLayer.CL_POINTER)

pointerEventsSystem.onPointerDown(
  { entity: clickBox, opts: { button: InputAction.IA_POINTER, hoverText: 'Talk' } },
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

When [behavior-selection.md](references/behavior-selection.md) favours HTN, load **htn-npcs** for the module revision, setup, `.domain` authoring and host contracts. The [HTN module](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/96,-11-htn-planner) is a test-scene module copied into the scene, not an SDK built-in or package. It drives a GLB or an `AvatarShape` (which needs game-owned adapters).

- **The sample runs its NPCs on each client.** The game owns multiplayer authority and sync (**multiplayer-sync**, **authoritative-server**).
- **It has no obstacle-aware pathfinding.** Use **npc-navigation** for such move actions or for shared server-owned routes ([HTN/HFSM delivery recipe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/htn-delivery.md)).
- A clean build proves nothing about the encounter: walk up to the NPC in the Explorer and check it patrols, notices and gives up as designed.

---

## Example scenes

- [4,20-avatar-shape](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,20-avatar-shape): base-avatar and on-chain wearable URNs; `name: ''`.
- [4,19-avatar-shape-movement](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,19-avatar-shape-movement): movement by `Transform`, `Tween` and `TweenSequence`; an `AvatarAttach` box on the NPC's hand via its `id` (Unity desktop only: **player-avatar** → *Attach to a Specific Player*).
- [4,21-avatar-shape-emotes](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,21-avatar-shape-emotes): clone the local player and cycle their emotes.
- [4,22-avatar-shape-scene-emotes](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,22-avatar-shape-scene-emotes): play `_emote.glb` files on an NPC.
- **The Fortune Teller** (published game, listed in `{baseDir}/../sdk-scenes/references/example-scenes.md`): a conversation as an explicit state machine (`tryTransition` with allowed steps), framed with a pivot-mounted `VirtualCamera`.
