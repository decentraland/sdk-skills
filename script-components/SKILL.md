---
name: script-components
description: "Writing .ts script files for the Creator Hub Script component — self-contained classes attached to individual entities. Use when the user wants to create a custom smart item, a reusable scripted entity, or write code that runs on a Creator Hub Script component. Do NOT use for regular scene index.ts code or global systems (see scene-runtime, add-interactivity)."
---

# Writing Script Components for Creator Hub

A **Script component** on an entity points at a `.ts` (or `.tsx`) file whose class runs attached to that entity.

| Read | When |
| --- | --- |
| `{baseDir}/references/script-params.md` | Params with groups, lists, colours, file pickers, narrowed entity/action pickers, or fields locked behind a checkbox |
| `{baseDir}/references/script-layout.md` | Setting `asset-packs::Script` by hand (no MCP `attach_script`) |
| `{baseDir}/references/smart-items.md` | Before inspecting, extending, copying or updating a catalog Smart Item, or promising that one syncs between players |

## Where script files must live

**Script files go inside the `assets/` folder: use `assets/Scripts/`** (e.g. `assets/Scripts/MyScript.ts`), not a root-level `scripts/`. The scene's `tsconfig.json` includes only `src/**/*` and `assets/**/*`, so the type check never covers a file elsewhere. The component's `path` is relative to the project root: `"path": "assets/Scripts/SitChair.ts"`.

## Script structure

Every script is a single exported class with:

- A **constructor** whose parameters are exposed in the Creator Hub UI. **The first two must always be `public src: string` and `public entity: Entity`**: do not remove or reorder them.
- An optional **`start()`**, called once when the scene loads.
- An optional **`update(dt: number)`**, called every frame at the engine's frame rate.

```ts
import { engine, Entity, Transform } from '@dcl/sdk/ecs'
import { Quaternion } from '@dcl/sdk/math'

export class MyScript {
  constructor(
    public src: string,
    public entity: Entity,
    public speed: number = 45
  ) {}

  start() {
    console.log('Script started on entity:', this.entity)
  }

  update(dt: number) {
    const transform = Transform.getMutable(this.entity)
    // speed in degrees per second
    transform.rotation = Quaternion.multiply(transform.rotation, Quaternion.fromEulerDegrees(0, this.speed * dt, 0))
  }
}
```

## When scripts run — the `priority` field (IMPORTANT)

`priority` is a field of the Script component (set in its UI, not in your class). A higher number runs earlier.

- **The default `0` runs LAST each frame**, after all regular systems and UI (both `100000`).
- **Scripts with the same `priority` share ONE engine system** and run sequentially inside it, so one heavy `update()` delays every other script in the group that frame.
- **To run before regular systems**, raise it (e.g. `1000000`), which also gives the script its own system. This is how you'd step a physics library (cannon.js) inside `update(dt)` ahead of systems that read the result.

The underlying engine rule: **scene-runtime** → "System Execution Order & Priority".

## Constructor parameters

| Type | Editor UI |
|---|---|
| `string` | text field |
| `number` | number field |
| `boolean` | checkbox |
| `Entity` | entity picker (lets the user pick another entity from the scene) |
| `ActionCallback` | action picker — see "ActionCallback parameters" |
| `Slider<Min, Max, Step>` | slider plus a number box — see below |
| `Color3` / `Color4` (from `@dcl/sdk/math`) | colour picker (swatch + hex) |
| string-literal union (`'box' \| 'sphere'`) | dropdown; the first member is the default unless you give one |
| inline object literal (`{ x: number; y: number }`) | collapsible group of fields |
| `T[]` / `Array<T>` | list of rows with Add / remove |

- Both `public` and `private` parameters are exposed.
- **Give defaults** so the script works out of the box, and mark parameters the user may leave empty with `?`.
- **Write nested shapes inline**: a named interface or type alias is not resolved and renders as an empty text field.
- `@param` lines in a JSDoc block directly before the constructor become tooltips.

```ts
/**
 * @param radius - How far away, in meters, the player triggers it
 * @param endDate - The end date of the campaign in YYYY-MM-DD format
 */
constructor(
  public src: string,
  public entity: Entity,
  public radius: number = 5,
  public enabled: boolean = true,
  public targetEntity?: Entity,
  public endDate?: string,
) {}
```

### `Slider<Min, Max, Step>` — a number edited with a slider

```ts
// A number edited with a slider in the Creator Hub UI: Slider<min, max, step>
type Slider<Min extends number, Max extends number, Step extends number = 1> = number

public speed: Slider<0, 10, 0.5> = 1 // in the constructor
```

- **Declare the `type Slider` alias in your script file**: scenes cannot import it yet. The runtime value is a plain `number`.
- `Step` defaults to `1`. Negative bounds and defaults are fine.
- **An invalid declaration degrades to a plain number field** (no error): missing bounds, `min >= max`, or `step <= 0`.
- A default outside the range is **clamped**; if you later change the bounds, the stored value is re-clamped on script reload.

### The `layout` field (setting `asset-packs::Script` by hand)

When the scene is open in the Creator Hub, write the script file and call the MCP `attach_script` tool with its path; it builds the component (**creator-hub-mcp**). By hand, the `layout` JSON string holds the params, and they reach the constructor **positionally**: the key order in `params` must match the constructor order after `src`/`entity`, and every param up to the last one set must be present. **Carry the `actions` and `events` keys through on every edit**: rebuilding the layout from `params` alone drops `events` and wipes the Reactions section for good. Shape and example: `{baseDir}/references/script-layout.md`.

## Referencing assets with `this.src`

**Build the path to a bundled file with `this.src`** (the script's folder), because the location may differ when the item is used in another scene. A param that names a file holds a path **relative to the script's folder** (`'click.mp3'`): `{baseDir}/references/script-params.md` → File params.

```ts
import { AudioSource } from '@dcl/sdk/ecs'

start() {
  AudioSource.create(this.entity, {
    audioClipUrl: this.src + '/sounds/click.mp3',
    playing: false
  })
}
```

**Files loaded only from code are not included in a custom item's folder automatically**: add them by hand.

**Saving as a custom item makes the script paths portable.** The Script's `path` and the `scriptPath` inside `call_script_method` actions (children included) become `{assetPath}/…`. An action that calls a script from outside the item keeps its scene path, and that script is not copied, so keep every script an item calls inside it. When an action of a placed custom item does nothing in another scene, look for a path from the original scene in its payload: re-choose the script method in the action, then save the item again.

## Referencing child entities

**Find an item's own children at runtime by a substring of their `Name`**, never through an `Entity` parameter (entity IDs are not stable across scenes) or an exact name. The Creator Hub auto-numbers duplicated children (`"Sit Spot"`, `"Sit Spot 2"`, …), so an exact match fails on every copy after the first, and a name parameter makes the user rewire each copy.

```ts
import { engine, Entity, Transform, Name } from '@dcl/sdk/ecs'

export class ClapMeter {
  private needleEntities: Entity[] = []

  constructor(
    public src: string,
    public entity: Entity,
  ) {}

  start() {
    for (const [childEntity, transform] of engine.getEntitiesWith(Transform)) {
      if (transform.parent === this.entity) {
        const nameComponent = Name.getOrNull(childEntity)
        if (nameComponent && nameComponent.value.startsWith('Needle')) {
          this.needleEntities.push(childEntity)
        }
      }
    }
  }
}
```

## Defining actions (`@action`)

To let other items (e.g. a button) call a method, add an `@action` tag in a JSDoc block directly before it, then add an **Action** component to the entity and define a corresponding action. A description line before the tag shows in the Creator Hub UI.

**CRITICAL: use ONLY the `@action` JSDoc tag, NEVER decorator syntax (`@action()` above the method).** The Creator Hub parser has no decorators plugin, so a decorator makes parsing fail and ALL params and actions silently disappear from the UI.

```ts
import { Entity } from '@dcl/sdk/ecs'

export class TreasureChest {
  private isOpen = false

  constructor(
    public src: string,
    public entity: Entity,
  ) {}

  /**
   * Opens the chest
   * @action
   */
  open() {
    if (this.isOpen) return
    this.isOpen = true
    console.log('Chest opened!')
  }
}
```

## ActionCallback parameters

An `ActionCallback` param lets the user wire any action, from any item, as a callback on your script:

```ts
import { Entity } from '@dcl/sdk/ecs'
import type { ActionCallback } from '~sdk/script-utils'

export class Padlock {
  constructor(
    public src: string,
    public entity: Entity,
    public onUnlock?: ActionCallback,
  ) {}

  /**
   * @action
   */
  solve() {
    if (this.onUnlock) this.onUnlock() // no-op when unwired
  }
}
```

**An unwired param is `undefined`**, so make it optional (`?`) and guard the call when the behavior should work with nothing wired; a non-optional one says the item is broken without it. The guard needs `@dcl/sdk` 7.28.0+: on an older pin an unwired param is a truthy placeholder whose call logs a `console.error`.

## Calling other scripts from code

```ts
import {
  callScriptMethod,
  getScriptInstance,
  getAllScriptInstances,
  getScriptInstancesByPath
} from '~sdk/script-utils'

callScriptMethod(entity, 'assets/Scripts/Padlock.ts', 'solve', 123)

const instance = getScriptInstance(entity, 'assets/Scripts/Padlock.ts')
const allOnEntity = getAllScriptInstances(entity)
const allByPath = getScriptInstancesByPath('assets/Scripts/Padlock.ts')
```

## Script-based Smart Items

Most catalog Smart Items are `asset-packs::Script` code with `@action` methods, not an Actions/Triggers graph: their "When X" hooks are optional `ActionCallback` params. Read `{baseDir}/references/smart-items.md` before you touch one. **Editing a script inside `assets/asset-packs/<item>/` is lost when the creator updates the item**: work on a copy (four steps there).

## `@event` — declaring hooks for reaction scripts

`@event <name>` tags in the JSDoc of a class, its export statement or its constructor (or of a `start()` function) make the inspector show a **Reactions** section, with one prompt button per event. Clicking one opens the AI assistant with a sentence already seeded:

```typescript
/**
 * @event enter
 * @event exit
 */
export class TriggerAreaDetector { /* … */ }
```

**Use one of the nine recognised names**, so the button and the sentence read naturally:

| `@event` name | Button label | Seeded clause |
| --- | --- | --- |
| `enter` | When a player enters… | `when a player enters <name>` |
| `exit` | When a player leaves… | `when a player leaves <name>` |
| `click` | When clicked… | `when <name> is clicked` |
| `open` / `close` | When it opens… / When it closes… | `when <name> opens` / `closes` |
| `activate` / `deactivate` | When activated… / When deactivated… | `when <name> is activated` / `deactivated` |
| `toggle` | When toggled… | `when <name> is toggled` |
| `unlock` | When unlocked… | `when <name> is unlocked` |

An unrecognised name (`[A-Za-z0-9_-]+`) works but falls back to `When <event>…` / `when <name> fires "<event>"`.

**One detector owns the SDK callbacks; reactions subscribe to it.** The SDK keeps only **one** callback per `(entity, event)` pair, so a second script calling `triggerAreaEventsSystem.onTriggerEnter` on the same entity silently replaces the first. The detector script exposes `onEvent(name, fn)`; reaction scripts on the **same entity** find it with `getAllScriptInstances(entity)` and subscribe, and never touch `triggerAreaEventsSystem` themselves. The Trigger Area item's `TriggerArea.tsx` is the reference: it also replays `enter` to a late subscriber for anything already inside, and exposes `isInside()` for "while inside" logic.
