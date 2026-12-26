---
name: lighting-environment
description: "Lights and sky in Decentraland scenes - LightSource point and spot lights, shadows and gobos, a light that does not show, light budgets on desktop and mobile, SkyboxTime and day/night cycles, a custom sky image, sky, cloud, star, sun and fog colors (Skybox, Sun, EnvironmentFog), a dimmed, fixed or hidden sun, complete darkness, fixtures that glow and cast light, strobe and flash effects (photosensitivity limit). For emissive, metallic, roughness or transparent materials see advanced-rendering."
---

# Lighting and Environment in Decentraland

**Read `{baseDir}/references/sky-sun-fog.md` before writing any field of `Skybox`, `Sun` or `EnvironmentFog`** (custom sky image, sky, sun and fog colors, a fixed or hidden sun, a dark night, complete darkness, back to the default sky).

## RULE: Photosensitivity — no strobing by default

Flashing lights, strobes, rapid color/brightness swaps (emissive pulses, flickering `LightSource`, full-screen UI flashes, video) can trigger seizures.

- Keep any flash to **at most 3 per second** (WCAG 2.3.1 "Three Flashes or Below Threshold"), keep flashing regions small, and avoid saturated red and large high-contrast full-view flashes.
- If the design depends on intense effects (club strobes, lightning, damage flashes), add an in-scene toggle to turn them off or tone them down.
- A music-reactive show (beat-synced sky, dancing or strobing spots, lightning) always counts as intense: ship the toggle in the first effects pass, stored per player and not synced.

## RULE: Use Smart Items for lights when the Creator Hub MCP is available

When the Creator Hub MCP tools are available, **`search_catalog` with category `lights` first**, then `place_smart_item` with the `assetId` and a `position`. The Spotlight (`87c829b3-8e8d-4fcb-9f43-85d3aa9084f6`) and Point Light items come with a model, a configured `LightSource` and Turn On / Turn Off / Toggle actions.

- **Pick category `lights`, not `decorations`**: the decorative "Spotlight" is a fixture model with no `LightSource`.
- **Create the entity by hand** (`create_entity` or `create_entities`, then `set_component` `core::LightSource`) only with no Creator Hub MCP, for an invisible light with no model, or for parameters the Smart Item does not expose.
- If you must set `asset-packs::Placeholder` by hand, use the real on-disk path (`assets/asset-packs/spotlight/spotlight.glb`), not the template `{assetPath}/spotlight.glb`, which leaves a broken gizmo.

Either way, a light that exists at scene load is a composite entity, not one created in `main()` (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*); code that toggles or animates it looks it up by name.

## RULE: 3D model light fixtures do not emit light

Lamp meshes, bulbs and glowing filaments in a GLB are only geometry, at most with an emissive material. For real light, attach a `LightSource` to the same entity or to a child positioned at the bulb. When a user's model has light fixtures, say so proactively: "The light fixtures in your model are decorative geometry only. I need to add `LightSource` components for actual illumination."

## Point Lights

```typescript
import { engine, Transform, LightSource } from '@dcl/sdk/ecs'
import { Vector3, Color3 } from '@dcl/sdk/math'

const light = engine.addEntity()
Transform.create(light, { position: Vector3.create(8, 3, 8) })

LightSource.create(light, {
  type: LightSource.Type.Point({}),
  color: Color3.create(1, 0.5, 0),  // warm orange
  intensity: 16000,  // candela
  range: 15  // maximum distance in meters
})
```

- Defaults: `active` true, `color` white (`Color3`, each channel 0–1), `intensity` 16000 candela (lumens/4π), `range` -1, `shadow` false.
- `range: -1` is computed as `intensity^0.25` meters. An explicit `range` limits the light's influence and saves performance.
- Toggle with `LightSource.getMutable(light).active`.

## Spot Lights

```typescript
import { engine, Transform, LightSource } from '@dcl/sdk/ecs'
import { Color3, Quaternion, Vector3 } from '@dcl/sdk/math'

const spotlight = engine.addEntity()
Transform.create(spotlight, {
  position: Vector3.create(8, 4, 8),
  rotation: Quaternion.fromEulerDegrees(90, 0, 0)  // straight down: +90, not -90
})

LightSource.create(spotlight, {
  type: LightSource.Type.Spot({ innerAngle: 25, outerAngle: 45 }),
  color: Color3.White(),
  intensity: 16000,
  // shadow: true  // top-level field, not inside Spot; read Shadows below before enabling
})
```

- `innerAngle`: full-brightness cone in degrees, default `21.8`, 0–179. `outerAngle`: outer fade, default `30`, max `179`. An `innerAngle` above `outerAngle` is clamped to it.
- **The cone shines along the entity's local +Z. Pitch `+90` about X points it straight down; `-90` points it at the sky.** The SDK docs' spot example writes `-90` for "downward", so a ceiling spot copied from there lights the roof.
- To animate the direction, put a rotate `Tween` / `TweenSequence` on the light entity: the beam follows it.
- `type` is a discriminated union, so narrow before changing spot params:
  `if (comp.type?.$case === 'spot') { comp.type.spot.innerAngle = 30 }`
- **Flashlight / first-person lamp:** parent the spot to `engine.CameraEntity`, about 0.5 m along local +Z, with `shadow` off, around 100,000–150,000 cd and `innerAngle`/`outerAngle` near 28/48. A shadow-casting spot exactly at the camera origin reads as a dim pool [UNVERIFIED which of the offset and the shadow setting matters: they were changed together]. The default 16,000 cd is invisible on dark materials, and the beam reads only on surfaces with albedo above roughly 0.2.

## Shadows

`shadow` is a boolean (default `false`). There is no shadow-type enum: on desktop, quality depends on the light's distance from the camera, the same on Medium and High (mobile: *Mobile light budget*).

| Distance | Spot light with `shadow: true` | Point light |
|----------|--------------------------------|-------------|
| < 20 m | Hard shadow (never soft) | Lit, no shadow |
| 20–160 m | Lit, no shadow | Lit, no shadow |
| > 160 m | Off | Off |

- **Only spot lights cast shadows, and at most 3 at a time:** the 3 active **spots** nearest the camera, counted **whether or not their `shadow` is on**. A `shadow: false` spot nearer the camera takes a slot from a `shadow: true` one, so keep decorative spots away from the shadow-casting ones or make them point lights.
- Turn `shadow` on only where it is needed, and only after a screenshot shows the spot's beam.
- **Never make a shadow the only cue for an object's position**: cast shadows are not guaranteed.

### Shadow Mask Textures (Gobos)

Project a pattern (a window, caustics) through a spot light:

```typescript
LightSource.getMutable(spotlight).shadowMaskTexture = Material.Texture.Common({ src: 'assets/Images/lightmask1.png' })
```

- Set it to `undefined` to remove the mask.
- **Ground cursor or target marker:** a spot pointing straight down with a short `range` (about 1.5 m) and a ring image as the mask, spun with `Tween.setRotateContinuous` and switched with `active`. It draws on whatever lies below (terrain, water, a deck) with no decal mesh and no z-fighting. It vanishes where scene lights are off, and takes a light slot and one of the three shadow slots, so keep a mesh marker for anything the player cannot do without.

## Light Limits

You can create many lights; the client decides which render. On desktop, "nearest" always means nearest to the **camera**, not the avatar.

- **Desktop, per scene: at most `min(parcels, 4)` lights on.** Lights beyond **160 m (10 parcels)** from the camera are dropped first, then the nearest win.
- **Desktop, per settings preset: Low turns scene lights off entirely.** Medium and High allow 6 / 10 lights in the renderer, which the player can lower with a slider. Neither raises the per-scene cap of 4.
- Lights render only while the player is standing **inside** the scene.
- **Keep the scene readable with no scene light at all.** Desktop *Low* and mobile *Very Low* render none. Anything gameplay-critical (the path, the interactable, a "lights turn warm" story beat) must survive on emissive materials, textures and the skybox; `LightSource` is accent.
- Spread lights out so few are near the camera at once. Up to 160 m a light keeps illuminating, which suits large setups such as stage lighting far from the audience.
- **`VirtualCamera` cutaways:** the ranking follows the camera, so a shot's own lights win wherever it cuts. A light costs every frame it exists, on screen or not: create a shot-only light when the camera cuts there and remove it when the camera leaves.
- The Bevy explorer supports point lights, spot lights and shadows.

### My light does not show

1. **Check the player's quality preset first.** On Low a correct `LightSource` renders nothing, and no intensity, range or material tuning changes that. State the supported minimum (Medium) rather than demanding High.
2. **Sanity test before tuning anything:** at `intensity: 16000`, place a point light 2.5 m above the floor and a spot at the same height pitched `+90`, next to an emissive plane as a reference. Point visible, spot dark: aim or preset, not intensity. Neither visible: the preset is Low.
3. A visible emissive flame is not proof that the candle lights the room: check the glowing mesh and the light on its surroundings separately.

### Mobile light budget

The mobile client has flat limits on **authored** lights: **8 soft / 16 hard** light sources, **2 soft / 4 hard** shadow-casting lights. Treat the hard values as the target and confirm on a phone (**optimize-scene** → *Mobile Scene Limits*). Each mobile graphics profile then activates only the **nearest** lights, **0 on Very Low up to 8 on High**, and lower profiles may disable shadows entirely.

- Author to 8: 20 authored lights cost the full scene budget even though at most 8 ever emit.
- **More lamps than lights: pool them.** Create a fixed pool of at most 8 `LightSource` entities once and never delete them. Every half second:
  - rank the fixtures (same floor first, then distance to the player, dropping any past the light's reach);
  - move pool lights onto the winners, and switch the leftovers off with `active: false`;
  - let a light keep its fixture while that fixture stays in the winning set, so lights don't jump between two at similar distances.
- **Lights that come and go with gameplay** (muzzle flashes, explosions, pickups): grant components to the nearest few and the newest bursts first: **optimize-scene** → `references/mobile-effects-budget.md`.

## Firelight flicker

Move the light, not its brightness. Give each fire light a short random `Move` tween (0.1–0.3 s, a few centimetres around its rest point) from a throttled system that exists only while the fire burns. Shadows and pools shift like firelight, no `LightSource` field is rewritten, and the brightness never flashes. For the fire's shadows use three spots 120° apart with wide cones, and make the other lamps nearby **point** lights so they don't take the three shadow slots.

## SkyboxTime (Day/Night Cycle)

### Fixed Time in scene.json

A permanent time of day needs no code: `skyboxConfig.fixedTime` in `scene.json` (top-level, or inside `worldConfiguration` for a World). Locations, time values and precedence: `{baseDir}/../create-scene/references/scene-json.md` → *Skybox fixed time*. A `SkyboxTime` component on `engine.RootEntity` overrides either JSON value at runtime.

- While a fixed time applies, the player's own time-of-day setting in the Explorer menu is locked.
- **Mobile ignores `skyboxConfig.fixedTime`.** For a fixed time there, also create `SkyboxTime` on `engine.RootEntity` in `main()` and keep it. Other mobile gaps: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

### Change Time Dynamically

```typescript
import { engine, SkyboxTime, TransitionMode } from '@dcl/sdk/ecs'

// Seconds since midnight, on the root entity only
SkyboxTime.createOrReplace(engine.RootEntity, {
  fixedTime: 64800,  // 6 PM
  transitionMode: TransitionMode.TM_BACKWARD  // default TM_FORWARD
})

// Hand control back to the scene.json / world time
SkyboxTime.deleteFrom(engine.RootEntity)
```

- **Every change animates through the intermediate times; nothing snaps**, `deleteFrom` included. `TM_FORWARD` always runs forward and wraps past midnight, so 10:00 → 08:40 sweeps 22 h 40 min of sky.
- Pick the shorter arc: `forward = (target - current + 86400) % 86400`; use `TM_BACKWARD` when `forward > 43200`.
- Hide a large jump behind a full-screen UI veil (fade in, change, wait, fade out). A full-day sweep takes about 4 s on desktop [UNVERIFIED in-world].
- **Read the current world time** with `(await getWorldTime({})).seconds` (seconds since midnight; `getWorldTime` from `~system/Runtime`).

### Day/night cycle

With no `SkyboxTime` and no fixed time in `scene.json`, the client already runs a day/night cycle. For a faster one, step `fixedTime` a few times a minute from a `timers.setInterval`, never every frame: each write starts an animated transition.

## Skybox, Sun and EnvironmentFog (custom sky, sky colors, sun, fog)

Three components override the environment, written to `engine.RootEntity` only and active only while the player is inside the scene:

- `Skybox`: an equirectangular 2:1 sky image (`skyboxTexture`, a path string), or procedural sky colors, clouds and stars. The sky colors also set the ambient light.
- `Sun`: sun and moon light: color, intensity, a fixed direction, or hiding the discs and lens flare.
- `EnvironmentFog`: fog color and density.

On mobile they need app 1.16.5+, and the look still differs from desktop in places; older apps keep the regular sky, so never make them gameplay-critical.

**No-code route: the Creator Hub *Skybox* smart item** (Smart Items → `utils`, `search_catalog` "Skybox"; not the older "Screen Skybox" video item). Prefer it when the scene is edited in the Creator Hub and the creator wants to tune the sky themselves. Write the components in code for gradients keyed on time of day or values driven by game state.

- It writes all three components from its params, sky image included. Needs `@dcl/sdk` 7.32.0+ in the scene.
- It offers no actions to buttons or triggers: `enable`, `disable`, `toggle`, `hideClouds`, `showClouds`, `clearFog` and `restoreFog` are methods a script calls.
- With several placed, the one enabled last wins.
- Params and behaviour: **script-components** → `references/smart-items.md` → *Skybox*.

### Hiding the scene edge on a large open scene

Content outside the parcels is not drawn, and `EnvironmentFog` does not reach mobile apps before 1.16.5, so a flat water or plain scene shows a hard rim.

- Ring the scene with a cylinder GLB just inside the boundary (about 99 % of the scene width) textured with a haze-coloured, alpha-blended gradient.
- Keep everything that should look far away inside the ring: an object "flying off into the distance" shrinks and slows as it nears the ring until it vanishes, instead of crossing the edge.
- Check precomputed routes against the ring once at startup and log any that leave it.

## Glow + Light

Emissive materials glow but do not illuminate surrounding entities; a `LightSource` illuminates but has no visible body. For both, put them on the same entity with the same color (emissive fields: **advanced-rendering** → *Emissive (Glow Effects)*):

```typescript
Material.setPbrMaterial(bulb, { emissiveColor: Color3.create(1, 0.9, 0.7), emissiveIntensity: 1.5 })
LightSource.create(bulb, {
  type: LightSource.Type.Point({}),
  color: Color3.create(1, 0.9, 0.7),
  intensity: 16000,
  range: 10
})
```

## Gotchas

- **Judge lighting in the Bevy editor only after Run.** A stopped Bevy editor (on open and after Stop) shows editor noon: the root `LightSource`, `GlobalLight`, `Sun`, `Skybox`, `EnvironmentFog` and `SkyboxTime` the scene sets are reset to the defaults, and lights parented to the camera or player are hidden with the Free camera. **Run** (viewport toolbar) shows the scene's own lighting; Pause keeps it with the clock held. A night scene that looks like noon in the editor is not a bug (**create-scene** → `references/preview-options.md` → *Bevy editor renderer*).

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,4-dynamic-lights: every `LightSource` field changed at runtime, gobo swapping, tweened light rotation.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,0-skybox-scene-json and https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,0-skybox-world-json: fixed time from `scene.json`, for LAND and for a World.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,1-skybox-sdk-scene-a and https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,1-skybox-sdk-scene-b: runtime `SkyboxTime` with `TransitionMode` and `deleteFrom`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,2-skybox-control: `Skybox`, `Sun` and `EnvironmentFog` presets, sky textures, true darkness.
