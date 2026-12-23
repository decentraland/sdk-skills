# AvatarNametag Reference

Companion to **player-avatar** → *Custom Nametag Plates*; read that first (valid targets, mobile support, write rules). Other skills point here for the field table, the `label` edge cases and the multiplayer roster pattern.

`AvatarNametag` is a plain LWW component from `@dcl/sdk/ecs` (type `PBAvatarNametag`, SDK 7.28.0+) with only the standard component methods. In composites and `engine.getComponent` its name is `"core::AvatarNametag"` (component id `1221`).

## Fields

| Field             | Type                  | Required | Default when omitted                                |
| ----------------- | --------------------- | -------- | --------------------------------------------------- |
| `label`           | `string`              | yes      | —                                                    |
| `labelColor`      | `Color3 \| undefined` | no       | the client's native nametag **text** color           |
| `backgroundColor` | `Color3 \| undefined` | no       | the client's native nametag **background** color     |
| `borderColor`     | `Color3 \| undefined` | no       | `backgroundColor` — i.e. the plate has no visible border |

```typescript
import { AvatarNametag, engine } from '@dcl/sdk/ecs'
import { Color3 } from '@dcl/sdk/math'

AvatarNametag.createOrReplace(engine.PlayerEntity, {
	label: 'Club Owner',
	labelColor: Color3.White(),
	backgroundColor: Color3.create(0.47, 0.56, 0.96),
	borderColor: Color3.create(0.78, 0.85, 1),
})
```

Colors are `Color3` (`r`/`g`/`b` floats, 0–1): no alpha channel and no opacity field.

## `label` behaviors

| Input                              | Result                                                                     |
| ---------------------------------- | -------------------------------------------------------------------------- |
| Any text                           | Single line, no wrapping; very long text is truncated with an ellipsis.      |
| `''` (empty)                       | The plate is drawn with no text — a minimal bare colored pill.                |
| `'    '` (spaces only)             | Spaces are preserved, so the bare plate is **widened** to that width. **This is the way to show a colored plate with no text** (team badge, status marker) — pick the number of spaces to set the width. |
| Any text, `labelColor === backgroundColor` | Plate sized to the word, but the word is **not** hidden — the rendered text color is not a 1:1 match to the plate color, so it stays faintly visible. Do not rely on this; use a spaces-only label instead. |

## Tagging other players

```typescript
import { onEnterScene } from '@dcl/sdk/src/players'
import { AvatarNametag } from '@dcl/sdk/ecs'

onEnterScene((player) => {
	AvatarNametag.createOrReplace(player.entity, { label: rankFor(player.userId) })
})
```

`player.entity` is fresh on every call, so it never touches a stale entity id. For labels derived from data every client shares, use the roster below.

## Multiplayer roster pattern

Assign labels deterministically from data every client shares (here: sorted wallet addresses), so
every client computes the same plates without any networking. Re-scan on a throttled system so late
joiners get tagged, and diff before writing so the component is not re-sent every pass.

```typescript
import { engine, Entity, AvatarNametag, PlayerIdentityData } from '@dcl/sdk/ecs'
import type { PBAvatarNametag } from '@dcl/sdk/ecs'
import type { Color3 } from '@dcl/sdk/math'

const ROSTER: PBAvatarNametag[] = [
	{ label: 'Blue', labelColor: { r: 1, g: 1, b: 1 }, backgroundColor: { r: 0.47, g: 0.56, b: 0.96 } },
	{ label: 'Student', labelColor: { r: 1, g: 1, b: 1 }, backgroundColor: { r: 0.1, g: 0.2, b: 0.6 } },
	{ label: 'Janitor', labelColor: { r: 0.05, g: 0.05, b: 0.05 }, backgroundColor: { r: 0.6, g: 0.9, b: 0.6 } },
	{ label: 'Guest', labelColor: { r: 1, g: 1, b: 1 }, backgroundColor: { r: 0.35, g: 0.35, b: 0.35 } },
]

function colorsEqual(a: Color3 | undefined, b: Color3 | undefined): boolean {
	if (a === undefined || b === undefined) return a === b
	return a.r === b.r && a.g === b.g && a.b === b.b
}

function nametagsEqual(existing: PBAvatarNametag | null, desired: PBAvatarNametag): boolean {
	if (existing === null) return false
	return (
		existing.label === desired.label &&
		colorsEqual(existing.labelColor, desired.labelColor) &&
		colorsEqual(existing.backgroundColor, desired.backgroundColor) &&
		colorsEqual(existing.borderColor, desired.borderColor)
	)
}

function applyRoster(): void {
	// Collect FIRST, then mutate. Calling createOrReplace while iterating
	// engine.getEntitiesWith(...) can move the entity to a different archetype and
	// invalidate the live query iterator mid-loop.
	const players: { entity: Entity; address: string }[] = []
	for (const [entity, identity] of engine.getEntitiesWith(PlayerIdentityData)) {
		players.push({ entity, address: identity.address.toLowerCase() })
	}
	// Deterministic order => every client assigns the same labels, regardless of join order.
	players.sort((a, b) => a.address.localeCompare(b.address))

	for (const [index, { entity }] of players.entries()) {
		const desired = ROSTER[index % ROSTER.length]
		if (nametagsEqual(AvatarNametag.getOrNull(entity), desired)) continue
		AvatarNametag.createOrReplace(entity, desired)
	}
}

const INTERVAL = 1 // seconds
let elapsed = 0

engine.addSystem((dt: number) => {
	elapsed += dt
	if (elapsed < INTERVAL) return
	elapsed = 0
	applyRoster()
})
```

- The periodic re-scan handles late joiners (no `onEnterScene` needed) and recycled entity ids. Never cache a player `Entity` for a later write.
- Key per-player state by `PlayerIdentityData.address`, never by `Entity`.

Source: [`4,24-avatar-nametag`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/4,24-avatar-nametag), `src/modules/multiplayerRoster.ts`.

## Removing, resetting and NPCs

- `AvatarNametag.deleteFrom(entity)` removes the plate immediately; the native nametag is untouched.
- To revert a color to its native default, use `createOrReplace` and omit the field: it clears fields you leave out, whereas `getMutable` keeps them.
- `AvatarShape` with `name: ''` on an NPC: only the plate renders, with no empty native name box beneath it. Use this to label an NPC with a title alone (**npcs**).
