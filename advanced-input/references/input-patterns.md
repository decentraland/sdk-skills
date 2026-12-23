# Advanced Input: worked patterns

## Root-Entity Input (timestamp watermark)

Use when a scene must tell a press that hit no entity from a click on some entity (e.g. "press E anywhere except on a station"). The entity-less `isTriggered` / `getInputCommand` read every entity's results, so read the root's own result list instead. It grows across frames: track the newest timestamp already handled.

Which presses reach entity 0 differs by client:

- **Desktop:** only those in a frame when no entity of the scene got a click result, so "nothing was hit" logic holds.
- **Mobile:** every press and release, hit or not.
- **Bevy:** every one the scene's entities did not consume.

On mobile and Bevy, check the result's `hit` before treating a root press as a miss.

```typescript
import { engine, PointerEventsResult, PointerEventType } from '@dcl/sdk/ecs'

let lastRootTimestampSeen = 0
engine.addSystem(() => {
  let maxTimestamp = lastRootTimestampSeen
  for (const cmd of PointerEventsResult.get(engine.RootEntity)) {
    if (cmd.timestamp <= lastRootTimestampSeen) continue
    if (cmd.timestamp > maxTimestamp) maxTimestamp = cmd.timestamp
    if (cmd.state !== PointerEventType.PET_DOWN) continue
    // ...handle the root-level press (cmd.button is the InputAction)...
  }
  lastRootTimestampSeen = maxTimestamp
})
```

## Player lock owner

The single writer of `InputModifier` on `engine.PlayerEntity` (SKILL.md → *One owner for the player lock*). Each feature locks and unlocks under its own reason; the player is restricted by the union of all active reasons, and unlocked only when none is left.

```typescript
// playerLock.ts — the only file that writes InputModifier
import { engine, InputModifier, PBInputModifier_StandardInput } from '@dcl/sdk/ecs'

type LockFlags = PBInputModifier_StandardInput
const locks = new Map<string, LockFlags>()

export function lockPlayer(reason: string, flags: LockFlags = { disableAll: true }) {
  locks.set(reason, flags)
  applyLocks()
}

export function unlockPlayer(reason: string) {
  if (locks.delete(reason)) applyLocks()
}

export function isPlayerLocked(): boolean {
  return locks.size > 0
}

function applyLocks() {
  if (locks.size === 0) {
    InputModifier.deleteFrom(engine.PlayerEntity)
    return
  }
  const merged: LockFlags = {}
  for (const flags of locks.values()) {
    for (const key of Object.keys(flags) as (keyof LockFlags)[]) {
      if (flags[key]) merged[key] = true
    }
  }
  InputModifier.createOrReplace(engine.PlayerEntity, { mode: InputModifier.Mode.Standard(merged) })
}
```

- One reason string per feature (`'cutscene'`, `'seat'`, `'minigame'`), released on **every** exit path (SKILL.md → *One owner for the player lock*), including the player leaving the area and the feature being torn down.
- A function that unlocks on exit locks on enter under the same reason.

## Cutscene Pattern (freeze player during a cinematic)

```typescript
import { lockPlayer, unlockPlayer } from './playerLock'

function startCutscene() {
  lockPlayer('cutscene', { disableAll: true })
  // ... play cinematic with VirtualCamera ...
}

function endCutscene() {
  // ... hand the camera back (camera-control → Handing control back) ...
  unlockPlayer('cutscene')
}
```

## WASD Movement Pattern (drive a custom entity)

Polling `IA_FORWARD` etc. reads the keys but does not stop them moving the avatar: freeze it with `InputModifier` to make WASD drive the entity instead.

```typescript
import { engine, inputSystem, InputAction, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const MOVE_SPEED = 5

function customMovementSystem(dt: number) {
  const transform = Transform.getMutable(controllableEntity)
  let moveX = 0
  let moveZ = 0

  if (inputSystem.isPressed(InputAction.IA_FORWARD)) moveZ += 1
  if (inputSystem.isPressed(InputAction.IA_BACKWARD)) moveZ -= 1
  if (inputSystem.isPressed(InputAction.IA_LEFT)) moveX -= 1
  if (inputSystem.isPressed(InputAction.IA_RIGHT)) moveX += 1

  transform.position.x += moveX * MOVE_SPEED * dt
  transform.position.z += moveZ * MOVE_SPEED * dt
}

engine.addSystem(customMovementSystem)
```

## Action Bar with Number Keys

```typescript
import { engine, inputSystem, InputAction, PointerEventType } from '@dcl/sdk/ecs'

const SLOTS = [InputAction.IA_ACTION_3, InputAction.IA_ACTION_4, InputAction.IA_ACTION_5, InputAction.IA_ACTION_6] // keys 1-4

engine.addSystem(() => {
  SLOTS.forEach((action, i) => {
    if (inputSystem.isTriggered(action, PointerEventType.PET_DOWN)) useAbility(i + 1)
  })
})
```

On mobile these four buttons are hidden by default: show them (SKILL.md → *The default button set*).
