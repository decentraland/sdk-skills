---
name: lighting-environment
description: "Lights and sky in Decentraland scenes - LightSource point and spot lights, shadows and gobos, a light that does not show, light budgets on desktop and mobile, SkyboxTime and day/night cycles, a custom sky image, sky, cloud, star, sun and fog colors (Skybox, Sun, EnvironmentFog), a dimmed, fixed or hidden sun, complete darkness, fixtures that glow and cast light, strobe and flash effects (photosensitivity limit). For emissive, metallic, roughness or transparent materials see advanced-rendering."
---

# Lighting and Environment in Decentraland

## RULE: Use Smart Items for lights when the Creator Hub MCP is available

When the user asks to add a light and the Creator Hub MCP tools (`search_catalog`, `place_smart_item`) are available, **always `search_catalog` first** before manually creating an entity with `LightSource`. The Creator Hub catalog includes ready-made light Smart Items:

- **Spotlight** (`87c829b3-8e8d-4fcb-9f43-85d3aa9084f6`, category `lights`) -- comes with a real GLB model (`assets/asset-packs/spotlight/spotlight.glb`), a pre-configured `core::LightSource`, built-in Turn On / Turn Off / Toggle actions, and proper `inspector::Config` for the Creator Hub UI.
- **Point Light** (category `lights`) -- same pattern: GLB placeholder, pre-configured `core::LightSource` of type Point, built-in actions.
- There is also a **decorative** "Spotlight" (category `decorations`) that is a visual-only fixture model with no `LightSource` -- make sure you pick from the `lights` category when the user wants actual illumination.

Use `place_smart_item` with the `assetId` and a `position`. It handles everything: downloading the GLB files, resolving asset paths, setting up `asset-packs::Placeholder`, `asset-packs::Script`, `asset-packs::Actions`, and `inspector::Config` components. The entity is immediately usable in the editor with action triggers wired up.

**Only fall back to manual `create_entity` + `set_component` `core::LightSource`** (several at once: `create_entities`) when:
- No Creator Hub MCP tools are available (pure code workflow).
- The user needs a light with no visual model (invisible light source).
- The user needs non-standard light parameters that a Smart Item does not expose.

The manual `LightSource` component API documented below remains the authoritative reference for both paths -- Smart Items use the same underlying component.

Either way, a light that exists at scene load is a composite entity, not one created in `main()` (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*); code that toggles or animates it looks it up by name.

If you must set a light Smart Item's `asset-packs::Placeholder` by hand via `set_component`, use the real on-disk path (e.g. `assets/asset-packs/spotlight/spotlight.glb`), not the template variable `{assetPath}/spotlight.glb`, which leaves an invisible/broken gizmo. `place_smart_item` resolves it automatically.

## RULE: 3D model light fixtures do not emit light

Light-looking geometry in a GLB model (lamp meshes, bulb shapes, glowing filaments) is purely visual -- it does not cast actual dynamic light in Decentraland. The renderer treats it as regular geometry (possibly with an emissive material for a glow effect, but no illumination of surrounding objects). To get real dynamic lighting from a fixture model, attach a `LightSource` component to the same entity or to a child entity positioned at the light source. When a user has a scene model with built-in light fixtures, proactively mention this: "The light fixtures in your model are decorative geometry only -- I need to add `LightSource` components for actual illumination."

## Point Lights

Emit light in all directions from a position:

```typescript
import { engine, Transform, LightSource } from '@dcl/sdk/ecs'
import { Vector3, Color3 } from '@dcl/sdk/math'

const light = engine.addEntity()
Transform.create(light, { position: Vector3.create(8, 3, 8) })

LightSource.create(light, {
  type: LightSource.Type.Point({}),
  color: Color3.White(),
  intensity: 16000  // candela
})
```

### Colored Point Light

```typescript
LightSource.create(light, {
  type: LightSource.Type.Point({}),
  color: Color3.create(1, 0.5, 0),  // Warm orange
  intensity: 16000,
  range: 15  // Maximum distance in meters
})
```

Defaults (from the protocol): `active` true, `color` white, `intensity` 16000 candela, `range` -1 (auto), `shadow` false. `color` is `Color3` (RGB, each 0–1).

## Spot Lights

Emit a cone of light in a direction:

```typescript
import { Quaternion } from '@dcl/sdk/math'

const spotlight = engine.addEntity()
Transform.create(spotlight, {
  position: Vector3.create(8, 4, 8),
  rotation: Quaternion.fromEulerDegrees(90, 0, 0)  // Point straight down — +90, not -90 (see below)
})

LightSource.create(spotlight, {
  type: LightSource.Type.Spot({ innerAngle: 25, outerAngle: 45 }),
  color: Color3.White(),
  intensity: 16000
})
```

- `innerAngle` — full-brightness cone angle (degrees). Default `21.8`. Min `0`, max `179`.
- `outerAngle` — outer fade angle (degrees). Default `30`. Max `179`.
- `innerAngle` cannot exceed `outerAngle` — if it does, the engine clamps them to the same value.
- `Spot({...})` accepts only `innerAngle?` and `outerAngle?`.
- The cone shines along the entity's local **+Z** (its forward). **Pitch `+90` about X points it straight down; `-90` points it at the sky** (`Quaternion.fromEulerDegrees(90, 0, 0)` rotates `Vector3.Forward()` to `(0, -1, 0)`). The SDK docs' spot example writes `-90` for "downward", so a ceiling spot copied from there that seems to do nothing may be lighting the roof; check the cone once with the sanity test under Light Limits.
- `type` is a discriminated union. To read/mutate spot params at runtime, narrow first:
  `if (comp.type?.$case === 'spot') { comp.type.spot.innerAngle = 30 }`

## Shadows

`shadow` is a top-level optional boolean on the LightSource component (default `false`), not inside `Spot`/`Point`. There is no shadow-type enum — quality is automatic and distance-based.

```typescript
LightSource.create(spotlight, {
  type: LightSource.Type.Spot({ innerAngle: 25, outerAngle: 45 }),
  shadow: true,  // top-level boolean
  intensity: 800
})
```

- Shadows render only for **spot** lights; `shadow` on a point light has no effect.
- Max **3** shadow-casting lights render at a time: the 3 **spots** nearest the camera, counted **whether or not their `shadow` is on** (`LightSourceCullingSystem` ranks every active spot). A `shadow: false` spot nearer the camera than a `shadow: true` one uses up a slot, so the shadow spot loses its shadow; keep decorative spots away from the shadow-casting ones or make them point lights. The rest render without shadow. Disable `shadow` on lights that don't need it. Spot lights suit dramatic effects such as flashlights; add `shadow: true` to one only after a screenshot shows its beam.
- **Flashlight / first-person lamp:** parent the spot to `engine.CameraEntity`, offset about 0.5 m along local +Z, and start around 100,000-150,000 cd with `innerAngle`/`outerAngle` near 28/48. The default 16,000 cd is invisible on dark materials, and the beam reads only on surfaces with albedo above roughly 0.2. A shadow-casting spot exactly at the camera origin read as a dim pool; moving it 0.5 m forward and turning `shadow` off produced the beam (in-world, 2026-11-04). [UNVERIFIED: the offset and the shadow change were made together; in first person the avatar's renderers are disabled (source), so the player's own body is not the cause]
- Shadow quality and culling follow the light's distance from the camera (see *Light Limits*). The desktop Explorer ships a single internal quality level, so the same distances apply on Medium and High:

| Distance | Spot light with `shadow: true` | Point light |
|----------|--------------------------------|-------------|
| < 20 m | Hard shadow (never soft) | Lit, no shadow |
| 20–160 m | Lit, no shadow | Lit, no shadow |
| > 160 m | Off | Off |

  Source: unity-explorer `origin/main` 2026-12-03, `Quality Settings.asset` `customSettings[0]` (spot LODs 20 m `Shadows: 1` / 160 m; point LODs 10 m / 160 m, both `Shadows: 1` then `0`, but `MaxPointLightShadows: 0` drops point shadows first). `ProjectSettings/QualitySettings.asset` defines that one level, so the asset's other entries (soft shadows within 10 m, culling at 20-30 m) are never selected. The creator docs (*Lights*) give the same table.

### Shadow Mask Textures (Gobos)

Project a pattern through the light:

```typescript
const maskedLight = LightSource.getMutable(spotlight)
maskedLight.shadowMaskTexture = Material.Texture.Common({
  src: 'assets/Images/lightmask1.png'
})
```

- Set `shadowMaskTexture = undefined` to remove the mask again.
- The mask projects light shape (e.g. a window pattern) — simulating caustics/soft shadows. Used on spot lights.
- **Ground cursor or target marker:** a spot pointing straight down with a short `range` (about 1.5 m) and a ring image as `shadowMaskTexture`, spun slowly with `Tween.setRotateContinuous` and switched with `active`. It draws on whatever surface lies below (terrain, water, a deck) with no decal mesh and no z-fighting. It vanishes where scene lights are off (desktop Low, mobile Very Low), takes a light slot and, being a spot, competes for the three shadow slots (*Shadows*), so keep a mesh marker for anything the player cannot do without.

## Toggling Lights

```typescript
// Toggle on/off
const lightData = LightSource.getMutable(light)
lightData.active = !lightData.active
```

**Firelight flicker by motion:** move the light, not its brightness. Give each fire light a short random `Move` tween (0.1–0.3 s, a few centimetres around its rest point) from a throttled system that exists only while the fire burns. Its shadows and pools shift like firelight, no `LightSource` field is rewritten, and the brightness never flashes (*RULE: Photosensitivity*). A fire's shadows need spot lights (points cast none): three spots 120° apart with wide cones, and **point** lights for the lamps around it: the three shadow slots go to the spots nearest the camera whether or not their `shadow` is on (*Shadows*), so any other spot near the fire, a ground-cursor spot included, can take one of its shadows.

## Light Limits

- A scene may **create** many lights (the engine test scene spawns ~9 across 2 parcels); the renderer decides how many render.
- Desktop has two separate limits (unity-explorer source, checked 2026-12-03):
  - **Per scene:** the Explorer keeps at most `min(parcels, 4)` `LightSource` lights on (`LightsPerParcel: 1`, `HardMaxLightCount: 4`, `LightSourceCullingSystem`). Lights beyond 160 m are dropped first; the rest are ranked by distance to the reference point below and the overflow switches off.
  - **Settings preset:** **Low turns scene lights off entirely.** Medium and High set the renderer's additional-light limit to 6 / 10 (`maxSceneLights` in `QualityPreset*.asset`, applied as URP `maxAdditionalLightsCount`); the Settings slider can lower it. Neither raises the per-scene cap of 4 (creator docs *Lights* agree).
- **Reference point for "nearest": the camera**, not the avatar. This one reference drives the ranking, the 3-shadow choice, the shadow distances and the 160 m cutoff (`LightSourceCullingSystem`, `DistanceToCameraSq`).
- **Troubleshoot "my light doesn't show" by checking the player's active preset first** — on Low a correctly authored `LightSource` renders nothing, and no amount of intensity, range, material or attachment-offset tuning changes that. State the supported minimum (Medium) rather than demanding High. A visible emissive flame is not proof the candle lights the room: keep the glowing mesh and the light cast onto surroundings as separate checks.
- Intensity is in **candela** (lumens/m² at 1m, i.e. lumens/4π). Default `16000`.
- `range` default is `-1` → auto-computed as `intensity^0.25` (fourth root, in meters). Set an explicit `range` to override — this also limits a light's influence and saves performance.
- Spread lights out so few are near the camera at once, which in normal play means near the player (only the nearest ones render).
- **`VirtualCamera` cutaways:** the ranking follows the camera, so a shot's own lights keep priority wherever the camera cuts. A light still costs every frame it exists, whether or not it is on screen: create a shot-only light when the camera cuts there and remove it when the camera leaves.
- **Keep the scene readable with no scene light at all.** Desktop *Low* and mobile *Very Low* render zero scene lights. Anything gameplay-critical — the path, the interactable, a "lights turn warm" story beat — must survive on emissive materials, textures and the skybox; `LightSource` is accent. Cast shadows are not guaranteed either, so never make a shadow the only cue for an object's position.
- The **light itself keeps illuminating** at much larger distances — it is only disabled beyond **160 m (10 parcels)** from the camera. This makes LightSource suitable for large-scale setups like stage lighting at live events, where most of the audience is far from the fixtures.
- Lights only render while the player is standing **inside** the scene; outside, they are not rendered.
- **One-minute sanity test before tuning anything:** at the default `intensity: 16000`, place one point light 2.5 m above the floor and one spot at the same height pitched `+90` (straight down), next to an emissive plane as a reference. Point visible, spot dark → aim or preset, not intensity. Neither visible → the preset is Low. Only then tune. The catalog's Point Light / Spotlight Smart Items start at 16000 for a reason.

## SkyboxTime (Day/Night Cycle)

Use SkyboxTime for atmosphere — nighttime scenes with point lights create dramatic environments.

### Fixed Time in scene.json

A permanent time of day needs no code: `skyboxConfig.fixedTime` in `scene.json` (top-level, or inside `worldConfiguration` for a World). Locations, time values and precedence: `{baseDir}/../create-scene/references/scene-json.md` → *Skybox fixed time*. A `SkyboxTime` component on `engine.RootEntity` overrides either JSON value at runtime.

- While a fixed time applies (from `scene.json` or a runtime `SkyboxTime`), the player's own time-of-day setting in the Explorer menu is locked (observed for `scene.json`; the desktop client pushes a `SkyboxTimeUILocked` restriction for both).
- **Mobile:** the mobile app was observed (one session, 2026-11, not checked in source) not to apply `skyboxConfig.fixedTime`. A scene that needs a fixed time on mobile also creates `SkyboxTime` on `engine.RootEntity` in `main()` and keeps it. Other mobile gaps: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

### Read Current World Time

```typescript
import { getWorldTime } from '~system/Runtime'

executeTask(async () => {
  const time = await getWorldTime({})
  console.log('Seconds since midnight:', time.seconds)
})
```

### Change Time Dynamically

```typescript
import { engine, SkyboxTime, TransitionMode } from '@dcl/sdk/ecs'

// Set time of day (must target the root entity)
SkyboxTime.create(engine.RootEntity, { fixedTime: 43200 })  // Noon

// Change with transition direction
SkyboxTime.createOrReplace(engine.RootEntity, {
  fixedTime: 64800,  // Dusk (6 PM)
  transitionMode: TransitionMode.TM_BACKWARD  // TM_FORWARD (0, default) or TM_BACKWARD (1)
})

// Remove the component to hand control back to global/world time
SkyboxTime.deleteFrom(engine.RootEntity)
```

- `transitionMode` (optional) sets the animation direction when the time changes. Default `TM_FORWARD`.
- **Every change animates through the intermediate times; nothing snaps.** `TM_FORWARD` always runs forward and wraps past midnight, so 10:00 → 08:40 sweeps 22 h 40 min (observed: almost a full day of sky). Pick the shorter arc: `forward = (target - current + 86400) % 86400`; use `TM_BACKWARD` when `forward > 43200`. Hide a large jump behind a full-screen UI veil (fade in, change, wait, fade out). A full-day sweep takes about 4 s (desktop client setting `transitionSpeed: 0.25` of a day per second) [UNVERIFIED in-world].
- The component must live on `engine.RootEntity`. Deleting it animates back to the scene.json/world time (or the global day/night cycle) the same way, rather than snapping.

### Day/Night Cycle System

```typescript
let currentTime = 43200
const CYCLE_SPEED = 100  // Time units per second

function dayNightCycle(dt: number) {
  currentTime = (currentTime + CYCLE_SPEED * dt) % 86400
  SkyboxTime.createOrReplace(engine.RootEntity, {
    fixedTime: currentTime
  })
}

engine.addSystem(dayNightCycle)
```

## Skybox, Sun and EnvironmentFog (custom sky, sky colors, sun, fog)

Three components override the environment, written to `engine.RootEntity` only and active only while the player is inside the scene:

- `Skybox` — an equirectangular 2:1 sky image (`skyboxTexture`, a path string), or procedural sky colors, clouds and stars. The sky colors also set the ambient light.
- `Sun` — sun and moon light: color, intensity, a fixed direction, or hiding the discs and lens flare.
- `EnvironmentFog` — fog color and density.

Not supported yet on mobile (Godot explorer): players there keep the regular sky, sun and fog, so never make them gameplay-critical. The Bevy editor in the Creator Hub shows them while the scene runs or is paused (viewport **Run** / **Pause**) and resets them to the defaults while the scene is stopped (*Gotchas*).

Colors are `ColorGradient`s keyed on the time of day. **Read `{baseDir}/references/sky-sun-fog.md` before writing any of their fields**: gradients, defaults, the sky-image and ambient-light rules, and the recipes for complete darkness and resetting to the default sky.

**No-code route: the Creator Hub *Skybox* smart item** (Smart Items → `utils`, `search_catalog` "Skybox"; not the older "Screen Skybox" video item). It writes `Skybox`, `Sun` and `EnvironmentFog` on the root from sliders, checkboxes and colour pickers, takes an equirectangular sky image (same size rules as `skyboxTexture`: `references/sky-sun-fog.md`), and is configured through its params. It offers no actions to buttons or triggers: `enable`, `disable`, `toggle`, `hideClouds`, `showClouds`, `clearFog` and `restoreFog` are methods a script calls. With several placed, the one enabled last wins. Needs `@dcl/sdk` 7.32.0+ in the scene. Prefer it when the scene is edited in the Creator Hub and the creator wants to tune the sky themselves; write the components in code for gradients keyed on time of day or values driven by game state. Params and behaviour: **script-components** → `references/smart-items.md` → *Skybox*.

### Hiding the scene edge on a large open scene

Content outside the parcels is not drawn, and `EnvironmentFog` does not reach mobile, so a flat water or plain scene shows a hard rim. Ring the scene with a cylinder GLB just inside the boundary (about 99 % of the scene width) textured with a haze-coloured, alpha-blended gradient, and keep everything that should look far away inside that ring: an object "flying off into the distance" shrinks and slows as it nears the ring until it vanishes, instead of crossing the edge. Check precomputed routes against the ring once at startup and log any that leave it.

## Glow + Light

Emissive materials glow but do not illuminate surrounding entities; a `LightSource` illuminates but has no visible body. Emissive material fields (`emissiveColor` is `Color3`, `emissiveIntensity`, `emissiveTexture`): **advanced-rendering** → *Emissive (Glow Effects)*.

### Combining Emissive + LightSource

For an object that both glows visually and casts light:

```typescript
// Visual glow on the mesh
Material.setPbrMaterial(bulb, {
  emissiveColor: Color3.create(1, 0.9, 0.7),
  emissiveIntensity: 1.5
})

// Actual light emission
LightSource.create(bulb, {
  type: LightSource.Type.Point({}),
  color: Color3.create(1, 0.9, 0.7),
  intensity: 200,
  range: 10
})
```

## Platform Support

- **Desktop (Unity explorer):** Full support (point lights, spot lights, spot shadows), capped per scene and per quality preset (see Light Limits).
- **Mobile (Godot explorer):** `LightSource` (scene dynamic lights) works, budgeted at runtime (see below).
- **Bevy explorer:** Full support (point lights, spot lights, shadows).

### Mobile light budget

Mobile enforces flat scene limits on **authored** lights: **8 soft / 16 hard** light sources, **2 soft / 4 hard** shadow-casting lights. Soft = warning in the mobile performance panel. Above a hard value the panel turns red, but the scene still loaded (observed 2026-11, mobile 1.16.3, 59/16 lights, 38/4 shadow lights): treat the hard values as the target, not as a predictable load failure, and confirm on a phone (**optimize-scene** → *Mobile Scene Limits*).

On top of that, each mobile **graphics profile** only activates a budget of the **nearest** light sources — **0 on Very Low, up to 8 on High** — and lower profiles may disable shadows entirely. So:

- Authoring 20 lights still costs the full scene budget even though at most 8 ever emit. Author to 8 rather than leaning on the runtime budget.
- **More lamps than lights: pool them.** When the scene has more light fixtures than the budget (a street of lamps, a light per player base), create a fixed pool of at most 8 `LightSource` entities once and never delete them. Every half second, rank the fixtures (same floor first, then distance to the player, dropping anything past the light's reach), move pool lights onto the winners and switch the leftovers off with `active: false`. Let a light keep its fixture while that fixture stays in the winning set, so lights don't jump between two fixtures at similar distances. The authored count stays at 8 however many fixtures there are (Creator Fund review 2026-12).
- On Very Low **no** scene light is active: keep the no-light baseline from Light Limits.
- Lights that come and go with gameplay (muzzle flashes, explosions, pickups): an effects budget manager that grants components to the nearest few and the newest bursts first: **optimize-scene** → `references/mobile-effects-budget.md`.

Full mobile limit table: **optimize-scene** → *Mobile Scene Limits*.

## RULE: Photosensitivity — no strobing by default

Flashing lights, strobes, rapid color/brightness swaps (emissive pulses, flickering `LightSource`, full-screen UI flashes, video) can trigger seizures. Keep any flash to **at most 3 per second** (WCAG 2.3.1 "Three Flashes or Below Threshold"), keep flashing regions small, and avoid saturated red and large high-contrast full-view flashes. If the design depends on intense effects (club strobes, lightning, damage flashes), add an in-scene toggle to turn them off or tone them down.

A music-reactive show (beat-synced sky, dancing or strobing spots, lightning) always counts as depending on intense effects: ship the toggle in the first effects pass, stored per player and not synced.

## Gotchas

- **Judge lighting in the Bevy editor only after Run.** A stopped Bevy editor (on open and after Stop) shows editor noon: the root `LightSource`, `GlobalLight`, `Sun`, `Skybox`, `EnvironmentFog` and `SkyboxTime` the scene sets are reset to the defaults, and lights parented to the camera or player are hidden with the Free camera. **Run** (viewport toolbar) shows the scene's own lighting, sky, sun and fog; Pause keeps them with the clock held. A night scene that looks like noon in the editor is not a bug (**create-scene** → `references/preview-options.md` → *Bevy editor renderer*).
- Animating a light's direction: put a `Tween`/`TweenSequence` (Rotate mode) on the light entity — the beam follows the entity's forward vector.

## Example scenes

Engine-team test scenes (real API, exercised against the engine):

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,4-dynamic-lights — point & spot LightSource: toggle active, color, range, intensity, spot inner/outer angle at runtime, shadow-mask (gobo) swapping, and tweened light rotation.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,0-skybox-scene-json — fixed skybox time via top-level `skyboxConfig.fixedTime`; reads it back with `getSceneInformation`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,0-skybox-world-json — fixed skybox time via `worldConfiguration.skyboxConfig.fixedTime` (World variant); demonstrates the worldConfiguration-wins precedence.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,1-skybox-sdk-scene-a and https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,1-skybox-sdk-scene-b — runtime `SkyboxTime` on `RootEntity` with `TransitionMode`, plus `deleteFrom` to return to global time.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,2-skybox-control — `Skybox`, `Sun` and `EnvironmentFog`, each created and deleted independently from its own UI row: two equirectangular sky textures with an orientation-marker panorama, environment presets (Mars, clear night, storm, day-ramp gradients, true darkness), sun visibility / intensity / direction, fog density, a `SkyboxTime` row, and one point `LightSource` to see in the dark. Shows that any one of the three on its own puts the scene in control of the environment.
