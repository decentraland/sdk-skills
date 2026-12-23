---
name: camera-control
description: "Control the camera in Decentraland scenes: read camera state, force first/third person in an area, cinematic VirtualCamera shots, walls that block the third-person camera. Use for cutscenes, forced camera modes, camera tracking, or a spectate / free-cam mode. For freezing input or cursor lock see advanced-input."
---

# Camera Control in Decentraland

## Reading Camera State

Access the camera's current position and rotation via the reserved `engine.CameraEntity`:

```typescript
import { engine, Transform } from '@dcl/sdk/ecs'

function trackCamera() {
	if (!Transform.has(engine.CameraEntity)) return

	const cameraTransform = Transform.get(engine.CameraEntity)
	console.log('Camera position:', cameraTransform.position)
	console.log('Camera rotation:', cameraTransform.rotation)
}

engine.addSystem(trackCamera)
```

`engine.CameraEntity`'s Transform is read-only (to move a camera, see VirtualCamera below).

There is no camera-shake API for the player's own camera. `Physics.applyImpulseToPlayer` moves the avatar, not the camera: an upward impulse of magnitude m launches it at m m/s, a visible hop that players read as jumping. Under the player camera, shake the world or the HUD instead (props, lights, a sky flash, a UI panel offset). **A scene `VirtualCamera` can shake:** the scene owns its `Transform`, so add a small decaying offset to its rotation (or position) each frame while aiming, raycasts and the world-to-screen math keep using the clean pose. Offer a steady-camera option that removes or reduces it. Code: `{baseDir}/references/camera-patterns.md` → *Shake on a scene camera*.

**Field of view:** `getCameraFov({})` from `~system/Runtime` (`@dcl/sdk` 7.36.0+, no SDK helper) gives the active camera's **vertical** field of view in **radians** (unlike `VirtualCamera.fov`, in degrees). With the camera Transform it projects a world point to the screen. **Accept both result shapes:** the protocol declares `{ fov }`, but the Bevy web client resolves a bare number (dcl-one `dcl_js/src/modules/Runtime.js`), so `const { fov } = await getCameraFov({})` gives `undefined` there. Read it as `const r: any = await getCameraFov({}); const fov = typeof r === 'number' ? r : r.fov`. Only the Bevy web client implements the call; the desktop client and the mobile app have no such call (unity-explorer and godot-explorer `Runtime.js`), so call it inside `try`/`catch` and fall back to a fixed value there.

## Camera Mode Detection

Check whether the player is in first-person or third-person:

```typescript
import { engine, CameraMode, CameraType } from '@dcl/sdk/ecs'

function checkCameraMode() {
	if (!CameraMode.has(engine.CameraEntity)) return

	const cameraMode = CameraMode.get(engine.CameraEntity)
	if (cameraMode.mode === CameraType.CT_FIRST_PERSON) {
		console.log('First person camera')
	} else if (cameraMode.mode === CameraType.CT_THIRD_PERSON) {
		console.log('Third person camera')
	}
}

engine.addSystem(checkCameraMode)
```

### Camera Mode Values

```typescript
CameraType.CT_FIRST_PERSON // First-person view
CameraType.CT_THIRD_PERSON // Third-person view (default)
```

### React to Camera Mode Changes

Use `CameraMode.onChange` to get notified only when the player toggles between first and third person — cheaper than polling every frame:

```typescript
import { CameraMode, engine } from '@dcl/sdk/ecs'

CameraMode.onChange(engine.CameraEntity, (camera) => {
	if (!camera) return
	// camera.mode is 0 for first person, 1 for third person
	console.log('Camera mode changed:', camera.mode)
})
```

## CameraModeArea (Force Camera in a Region)

Force a specific camera mode when the player enters an area (e.g. force first-person in tight indoor spaces):

```typescript
import { engine, Transform, CameraModeArea, CameraType } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const fpArea = engine.addEntity()
Transform.create(fpArea, { position: Vector3.create(8, 1.5, 8) })

CameraModeArea.create(fpArea, {
	area: Vector3.create(6, 4, 6), // 6x4x6 meter box
	mode: CameraType.CT_FIRST_PERSON, // Force first-person inside
})
```

When the player leaves the area, the camera reverts to their preferred mode.

**Mobile:** players switch mode by pinching or in **Settings** > **Gameplay**; inside the area both are blocked (the dropdown is greyed out, "set by the creator"). The phone's camera also returns to third person after every loading screen unless the scene sets it, so a first-person scene that leaves the mode to the player starts in third person on a phone after each loading screen, until the player pinches back: force it with an area.

**Force first person for a moment** (aiming a throw, peering through a scope) with an area that follows the player: `{baseDir}/references/camera-patterns.md` → *First person for a moment*.

**Size the area to the design.** A scene played entirely in one camera mode (a first-person game) can cover the whole scene. When the scene also has a lobby or social space, cover only the space where the mode matters (the arena, the corridor, the cockpit), so visitors keep their own camera elsewhere.

**The volume is invisible and has no collider** — the player walks in and the camera changes with nothing on screen to explain it. Where the switch is part of the experience (a doorway, a crawlspace, a cockpit), give the footprint its own visual: a translucent plate or box entity on the same centre and size, or the room geometry itself (`9,99-modifier-areas` and `149,149-synthetic-input-showcase` S7 both draw one).

**Resize the region through `area`.** A non-zero `area` fixes the region size for the life of the component: scaling the entity or its parents does not resize it (an axis scaled to 0 still collapses it), so write `CameraModeArea.getMutable(e).area`. Full rule: **player-avatar** → Avatar Modifier Areas.

**A whole-experience restriction needs whole-experience coverage.** An area that covers only the spawn route proves nothing once the scene teleports, respawns, jumps the player to an alternate height, or hands the camera back after a cinematic. Size the area to the full horizontal *and* vertical play space (including debug jumps and death/restart positions), then test every transition in-world: spawn, teleport, death/restart, alternate height, unlock/relock and cinematic handback. When handing control back, restore the mode the scene intends (first person for a first-person scene), not a generic third person.

**Creator Hub / Inspector support:** the inspector has a `CameraModeArea` panel with a `mode` dropdown (`First Person` / `Third Person`; Cinematic is omitted — use `VirtualCamera` for that), and the asset catalog has a "Camera Modifier Area" smart item (utils category, translucent placeholder cube). Default init: `{ area: {1,1,1}, mode: CameraType.CT_FIRST_PERSON }`. The editor mirrors `area` from the entity's `Transform.scale` when you resize with the gizmo; that is an editor-time write, so at runtime `area` stands alone. After `place_smart_item`, confirm with `entity_detail` that the entity carries `core::CameraModeArea` (one placement arrived without it); if it is missing, `set_component` it, sized to the room.

## VirtualCamera (Cinematic Cameras)

Create scripted camera positions for cutscenes or special views:

```typescript
import { engine, Transform, VirtualCamera, MainCamera } from '@dcl/sdk/ecs'
import { Vector3, Quaternion } from '@dcl/sdk/math'

const cinematicCam = engine.addEntity()
Transform.create(cinematicCam, {
	position: Vector3.create(8, 5, 2),
	rotation: Quaternion.fromEulerDegrees(20, 0, 0), // positive pitch looks down
})

VirtualCamera.create(cinematicCam, {
	defaultTransition: {
		transitionMode: VirtualCamera.Transition.Time(1.5),
	},
	fov: 60, // degrees; set it on every VirtualCamera (no default is applied, see below)
})

// Activate the virtual camera (createOrReplace on first activation:
// getMutable throws if MainCamera doesn't exist yet)
MainCamera.createOrReplace(engine.CameraEntity, { virtualCameraEntity: cinematicCam })

// Only one VirtualCamera is active at a time. To cut/transition to another,
// set virtualCameraEntity to that entity (getMutable is safe once MainCamera exists)
MainCamera.getMutable(engine.CameraEntity).virtualCameraEntity = otherCam

// Return to the player's normal camera (see "Handing control back")
MainCamera.getMutable(engine.CameraEntity).virtualCameraEntity = undefined
```

### Transition Modes

```typescript
VirtualCamera.Transition.Speed(5) // metres per second: duration = distance / speed, 60 s at most
VirtualCamera.Transition.Time(2) // Time-based transition (2 seconds)
```

Use `Time` (1 to 2 s reads well) when you want a known length: at `Speed(1)` a camera 20 m away takes 20 s. With no `defaultTransition` the view cuts.

**A timed transition out of the player's camera follows the mouse.** It blends from the live player camera, which the player can still turn, so mouse movement during the blend makes the view swing wildly (2026-10). For a move that starts at the player's view (a turn toward a door, a push-in), cut instead: create the virtual camera at `Transform.get(engine.CameraEntity)`'s exact position and rotation with `Transition.Time(0)` (nothing visible changes, and the mouse no longer moves the view), then animate it with Tweens. One Tween per entity, so put the position on a rig parent (`Tween.Mode.Move`) and the rotation on the camera child (`Tween.Mode.Rotate`).

### Look-At Target

Make the virtual camera track an entity:

```typescript
const target = engine.addEntity()
Transform.create(target, { position: Vector3.create(8, 1, 8) })

VirtualCamera.create(cinematicCam, {
	lookAtEntity: target,
	fov: 60,
	defaultTransition: {
		transitionMode: VirtualCamera.Transition.Speed(2.0),
	},
})

// Activate
MainCamera.createOrReplace(engine.CameraEntity, { virtualCameraEntity: cinematicCam })
```

`lookAtEntity` can be `engine.PlayerEntity` to keep the camera aimed at the moving player (verified: `2,22-virtual-cameras`). To bake a fixed look direction into the camera's own rotation instead, use `Quaternion.fromLookAt(cameraPosition, targetPosition)` in the camera's `Transform`.

**The desktop client resolves `lookAtEntity` only when the camera is activated and when the field changes** (unity-explorer `VirtualCameraUtils.cs`, `MainCameraSystem.cs`). If the target is unknown to the renderer at that moment, has no `Transform`, or sits within 0.25 m of the camera, the camera shows its own `Transform` rotation and keeps doing so until `lookAtEntity` changes or the camera is activated again; a target that appears later is not picked up. So:

- Create the target with its `Transform` at least a tick before activating the camera, and keep the camera more than 0.25 m from it.
- Also aim the camera's own rotation at the target (`Quaternion.fromLookAt`). Then the fallback frames the same shot instead of pointing straight ahead.

`VirtualCamera.create(entity, { fov: 60 })` with no other config is valid — useful for a camera whose Transform you drive manually (see the controllable-camera pattern below).

`VirtualCamera` accepts an optional `fov?: number` field (field of view in **degrees**). **Set it explicitly on every VirtualCamera.** The desktop client applies no default: when `fov` is omitted it leaves the lens alone, and virtual camera instances are pooled without a lens reset, so a camera without `fov` inherits whatever lens the last user of that instance set (observed: an aerial camera opened at the previous camera's zoomed-in lens and showed a sliver of the map).

Choosing a value:

- **Wider (higher, e.g. 90)** — shows more of the scene at once and creates a sense of speed. Good for racing and vehicle cameras.
- **Narrower (lower, e.g. 35-45)** — zooms in and flattens perspective. Good for aiming down sights and cinematic shots.
- Very wide values distort at the frame edges; keep a fixed framing camera near 60 unless the distortion is the point.

**`fov` is read only when the camera becomes the active `MainCamera.virtualCameraEntity`.** Changing `fov` on the camera that is already active does nothing until the camera is switched away and back. To zoom, make one VirtualCamera per zoom level and switch `virtualCameraEntity` between them. Re-assigning the same entity is a no-op too: the client skips a re-assignment to the already-active entity (`MainCameraSystem.HandleVirtualCameraChange`). Source: unity-explorer `VirtualCameraUtils.ConfigureVirtualCameraFOV` (returns early without `fov`), called only from `MainCameraSystem.TryApplyVirtualCamera`.

**Mobile:** apps before 1.16.5 ignore `fov` (always about 60°); for players on those, emulate zoom by moving the camera along the aim line. Whether the local avatar stays visible under a scene VirtualCamera inside a hide-avatars `AvatarModifierArea` is disputed (observed 2026-11; source keeps the hide). A scene VirtualCamera is also what makes taps land where the finger is: under the player camera a tap on the world fires no pointer event. This and other mobile gaps: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

You cannot move the player's real camera directly. To move a camera under scene control, drive the Transform of an active VirtualCamera entity each frame; while it is the `MainCamera.virtualCameraEntity`, the player sees through it (verified: `2,22-virtual-cameras` controllable camera). Pair with `InputModifier` (advanced-input) to disable avatar movement so WASD drives the camera instead.

### Handing control back

Returning to the first-person, third-person or drone camera ignores `defaultTransition`: it is always a fixed 0.5 s ease-in-out blend on desktop (unity-explorer `Character Camera Blends.asset`, custom blends from any camera) and a fixed 0.35 s blend on mobile (godot-explorer `camera_controller.rs`), which reads as a jump from a shot far from the player. Clearing the binding and deleting the camera entity in the wrong order also breaks the view: deleting it in the same frame makes the view **jump**, and deleting it *before* clearing `MainCamera.virtualCameraEntity` binds the engine to a dead entity and drops the view to the player's feet.

1. *(Optional, for a smooth handback)* Tween the virtual camera to the player camera's pose, read from `Transform.get(engine.CameraEntity)` **just before the tween starts** (an early pose is stale if the avatar moved during the shot). Tween the entity that carries the camera's world pose: on a parented rig, unparent the camera first or tween the rig root so the camera ends on that pose, because a tween on a child runs in its parent's local space. About 0.9 s works.
   - A shot that ends facing away from the player camera, or that follows a teleport, needs extra steps (pre-aim the player camera, wait for the landed pose): `{baseDir}/references/camera-patterns.md` → *Smooth handback*.
2. Set `MainCamera.virtualCameraEntity = undefined` **only if it still points at your camera**: `if (MainCamera.getOrNull(engine.CameraEntity)?.virtualCameraEntity === myCam)`. Another feature (a dialog, a cutscene) may have taken the view since, and an unconditional release throws its player back to the avatar camera mid-shot. For the same reason, a short camera move (a glide, a look-at) does not start while `virtualCameraEntity` holds someone else's camera.
3. Remove the `VirtualCamera` entity (and its rig parents) about **1 second later**, so the renderer can blend back. Skip this step for a camera you reuse.

```typescript
import { engine, MainCamera, timers } from '@dcl/sdk/ecs'

function endShot() {
	if (MainCamera.getOrNull(engine.CameraEntity)?.virtualCameraEntity === rigCamera) {
		MainCamera.getMutable(engine.CameraEntity).virtualCameraEntity = undefined // step 2, only if still ours
	}
	timers.setTimeout(() => {
		// step 3: delete the rig only after the blend back
		if (rigCamera) engine.removeEntity(rigCamera)
		if (rigRoot) engine.removeEntity(rigRoot)
	}, 1000)
}
```

**Release on every exit path.** A game can drive the camera from its very start (one played entirely through its own camera) or bind `virtualCameraEntity` only for a shot or mode; either way, release it when the activity ends, restarts, throws (`finally`) or the local player leaves. Leaving the scene disables the active virtual camera on the desktop client (unity-explorer `MainCameraSystem.OnSceneIsCurrentChanged`); clear the binding yourself in `onLeaveScene` so the scene's state agrees. Input locks taken with it follow the same rule: **advanced-input** → *One owner for the player lock*.

**Never release across a teleport.** The 0.5 s blend back runs toward the player camera's *new* pose, so releasing just before or after a `movePlayerTo` flies the view across the scene. Release behind a cover (a loading screen) or once the player has landed. The same holds for a blend *in* from the avatar camera before a teleport; the cut-in, cut-out sequence for a shot that starts with a teleport: `{baseDir}/references/camera-patterns.md` → *Smooth handback*.

**Give every player-triggered camera an auto-release deadline.** A toggle, a cutscene or a spectate mode that only releases on a second click, an end event or a trigger exit strands the player's view whenever that path is missed — a closed panel, an early exit, a thrown handler — and from an overhead or detached camera they cannot play or reach the control that would release it. Record a deadline when you activate and release on it in a system or `timers.setTimeout`, alongside the normal release path (`149,149-synthetic-input-showcase` S7 uses an 8 s auto-off, and its reset releases too). Make the deadline longer than the longest intended shot so it never cuts a legitimate one.

**Write only `undefined` or an entity that has a `VirtualCamera` into `virtualCameraEntity`; never `0`.** The engine releases the player camera only when the field is *absent*: `undefined` is omitted from the message, and `MainCameraSystem` then clears the binding. A *present* value whose entity carries no `VirtualCamera` (`0` is `engine.RootEntity`) makes the engine retry every frame and keep the **currently active** virtual camera: if a rig was active, the view stays stuck on it even after input is restored (if none was active, nothing changes). This bites save/restore code: the field is `optional`, so a fresh `MainCamera` reads `undefined` — you only ever get `0` from a saved value scene code wrote, typically a `?? 0` / `|| 0` fallback — and writing that `0` back later sticks the camera. Treat both `undefined` and `0` as "no previous camera":

```typescript
function restoreCamera(previous: Entity | undefined) {
	const cam = MainCamera.getMutableOrNull(engine.CameraEntity)
	if (!cam) return
	if (previous && VirtualCamera.has(previous)) cam.virtualCameraEntity = previous
	else cam.virtualCameraEntity = undefined // or MainCamera.deleteFrom(engine.CameraEntity) if the scene never bound one
}
```

Then verify the handback in-world (`get_player_state` → `camera.mode` back to a retail mode), including the interrupted and respawn paths — a headless test cannot see a stuck view.

## Tracking Camera Position

Poll camera position each frame by reading `Transform.get(engine.CameraEntity).position` inside a system. For a full worked zone-tracking system (`cameraZoneSystem`), see `{baseDir}/references/camera-patterns.md` → "Tracking Camera Position (camera zone system)".

## Camera and Colliders

A mesh blocks the third-person camera only when the same geometry carries both `CL_PHYSICS` and `CL_POINTER`. The default `GltfContainer` masks do (both layers on the invisible collider geometry); splitting physics and pointer across the visible and invisible meshes lets the camera pass through.

```ts
// Blocks the camera: both layers on the same (visible) geometry
GltfContainer.create(wall, {
	src: 'assets/Models/wall.glb',
	visibleMeshesCollisionMask: ColliderLayer.CL_PHYSICS | ColliderLayer.CL_POINTER,
})
```

A collision mesh blocks the camera from its front side only: a single-sided sheet (an invisible roof collider, a ceiling) lets a camera that meets it from behind pass, for example under the eaves (observed 2026-11). Build such sheets with both windings — **add-3d-models** → `references/blender-authoring.md` → RULE: Collision sheets are one-sided.

The third-person camera responds to colliders, but not always well: when the collider is a thin wall, the camera can end up on the opposite side of the wall from the player (reported 2026-12; a spawn point near a cabin's back wall put the view outside the room, in-world 2026-12-14). Keep spawn points, and any spot where the scene hands the camera back, clear of thin walls, with room behind the avatar for the camera (*Handing control back*).

Mask patterns and collider checks: **add-3d-models** → RULE: Always check for built-in colliders.

## Common Patterns

For full worked patterns, see `{baseDir}/references/camera-patterns.md`:

- **Camera-Triggered Events** — use camera position/proximity to trigger actions when the player looks at an area.
- **Dialog shots (NPC conversations, focus on a screen)** — reusable look-at rig, framing from the NPC's facing, hiding the player's own avatar, one release function for every exit path. See `{baseDir}/references/camera-patterns.md` → "Dialog shots".
- **Smooth handback** — pre-aim the player camera before a shot that ends facing elsewhere, wait for the landed pose after a teleport, and cut in and out around a teleport. See `{baseDir}/references/camera-patterns.md` → "Smooth handback".
- **First person for a moment** — a small `CameraModeArea` that follows the player while aiming or looking through a scope. See `{baseDir}/references/camera-patterns.md` → "First person for a moment".
- **Following an NPC (camera-follows-NPC)** — track an NPC by driving a VirtualCamera's Transform each frame (guardrail on why this works lives in the VirtualCamera section above).
- **Mouselook Camera (FPS-style)** — `PrimaryPointerInfo.screenDelta` drives a VirtualCamera's yaw/pitch; desktop only. Sign convention: **advanced-input** → Cursor Position and World Ray. See `{baseDir}/references/camera-patterns.md` → "Mouselook Camera".
- **Shake on a scene camera** — decaying rotation offset on the VirtualCamera, clean pose for aim, steady-camera option. See `{baseDir}/references/camera-patterns.md` → "Shake on a scene camera".
- **Follow camera that stops at walls** — a scene camera passes through geometry; cast from the pivot toward the wanted spot and pull the camera in front of the first hit. See `{baseDir}/references/camera-patterns.md` → "Follow camera that stops at walls".
- **Fade what blocks the view** — rays from the subject to the camera every ~55 ms (~85 ms on mobile); swap each blocking model for a pre-loaded translucent copy, restore it 0.18 s after the last hit. Works under the player camera too. See `{baseDir}/references/camera-patterns.md` → "Fade occluders".
- **World-to-screen projection** — where a world point lands on screen, from the scene camera's pose, its `fov` and `UiCanvasInformation`: off-screen warning arrows, auto-framing several players, a 2D reticle over a 3D target. See `{baseDir}/references/camera-patterns.md` → "World-to-screen projection".
- **Spectate Mode (observer / director / replay camera)** — toggle the player from avatar movement into a free-roaming or player-following camera: two-entity yaw/pitch rig, WASD/E/F/1/2 controls, `onEnterScene`/`onLeaveScene` player roster, InputModifier freeze, and parcel-bounds clamping (the desktop client clamps a VirtualCamera to the scene's edges). To restrict who can enter spectate mode, gate it with a server-verified admin check (**authoritative-server**). See `{baseDir}/references/camera-patterns.md` → "Spectate Mode".

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,22-virtual-cameras — multiple VirtualCameras: static, `Speed`/`Time` transitions, `lookAtEntity: engine.PlayerEntity`, a Tween-driven moving camera, a WASD-controllable camera (driving the VirtualCamera Transform each frame), plus `CameraModeArea` and `AvatarModifierArea`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,5-primary-cursor-info — activating/deactivating VirtualCameras with `MainCamera` toggled by key input, combined with InputModifier.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/32,20-virtual-camera-mouse-look — mouselook camera: `PrimaryPointerInfo.screenDelta` driving VirtualCamera yaw/pitch while pointer is locked, with `InputModifier` disableAll and PointerLock control. Reference implementation for the mouselook pattern.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/33,20-spectate-mode — spectate mode: free-roaming / player-following camera in one self-contained module (`src/spectate.ts`): two-entity yaw/pitch rig, player roster, WASD/E/F/1/2 controls, parcel-bounds clamping, the delayed-teardown sequence in Handing control back, and full `TouchScreenControls` mobile parity (its README documents only the desktop bindings — the mobile handling is in the source). Reference implementation for the spectate pattern.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/149,149-synthetic-input-showcase — `src/stations/s7_camera.ts`: a `CameraModeArea` with a translucent plate drawn over its footprint, and a `VirtualCamera` toggle with an auto-release deadline and a reset path (`Transition.Time(0.5)`, hand-back by writing `undefined` through `MainCamera.getMutableOrNull`).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/9,99-modifier-areas — `CameraModeArea` forcing `CameraType.CT_FIRST_PERSON` inside a rotated 4x4x4 volume, rendered as a translucent box so the trigger volume is visible. A click handler moves the area's `Transform` to show the area follows the entity; a commented-out branch shows mutating `mode` in place via `CameraModeArea.getMutable()`. Sits alongside an `AvatarModifierArea` in the same scene.
