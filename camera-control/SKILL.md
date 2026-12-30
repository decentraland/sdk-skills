---
name: camera-control
description: "Control the camera in Decentraland scenes: read camera state, force first/third person in an area, cinematic VirtualCamera shots, walls that block the third-person camera. Use for cutscenes, forced camera modes, camera tracking, or a spectate / free-cam mode. For freezing input or cursor lock see advanced-input."
---

# Camera Control in Decentraland

`{baseDir}/references/camera-patterns.md` holds the worked patterns. Read its section when the task is:

| Task | Section |
| --- | --- |
| Frame a conversation or a "click to watch this screen" close-up | *Dialog shots* |
| End a shot that faces away from the player's view, or that starts with or follows a teleport | *Smooth handback* |
| Aim or look through a scope in first person, briefly | *First person for a moment* |
| Track an NPC with the camera | *Following an NPC* |
| FPS-style mouse camera (desktop only) | *Mouselook Camera* |
| Free-roaming, director or replay camera | *Spectate Mode* |
| Camera shake on impact | *Shake on a scene camera* |
| Scene camera behind the player that must not go through walls | *Follow camera that stops at walls* |
| Scenery hides the player | *Fade occluders* |
| Off-screen arrows, framing several players, a UI reticle over a 3D target | *World-to-screen projection* |

## Reading Camera State

`Transform.get(engine.CameraEntity)` gives the camera's position and rotation, read-only. Guard the first ticks with `Transform.has(engine.CameraEntity)`, and poll it in a system for camera-triggered events. To know what the player looks at, raycast (**add-interactivity**).

**There is no camera-shake API for the player's own camera.** `Physics.applyImpulseToPlayer` moves the avatar, not the camera: players read it as jumping. Shake the world or the HUD instead (props, lights, a sky flash, a UI panel offset). A scene `VirtualCamera` can shake, because the scene owns its `Transform`. Always offer a steady-camera option that removes or reduces the shake.

## Camera Mode Detection

`CameraMode.get(engine.CameraEntity).mode` is `CameraType.CT_FIRST_PERSON` (0) or `CameraType.CT_THIRD_PERSON` (1, the default); check `CameraMode.has` first. To react to a change:

```typescript
import { CameraMode, CameraType, engine } from '@dcl/sdk/ecs'

CameraMode.onChange(engine.CameraEntity, (camera) => {
	if (!camera) return
	console.log('First person:', camera.mode === CameraType.CT_FIRST_PERSON)
})
```

## CameraModeArea (Force Camera in a Region)

There is no API to set the camera mode directly; an area forces it while the player is inside, and the camera reverts to their preferred mode when they leave.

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

- **Size the area to the design.** A scene played entirely in one mode can cover the whole scene. With a lobby or social space, cover only the space where the mode matters (the arena, the corridor, the cockpit), so visitors keep their own camera elsewhere.
- **A whole-experience restriction needs whole-experience coverage:** the full horizontal *and* vertical play space, including debug jumps and death/restart positions. Test every transition in-world: spawn, teleport, death/restart, alternate height, unlock/relock and cinematic handback. When handing control back, restore the mode the scene intends, not a generic third person.
- **The volume is invisible and has no collider.** Where the switch is part of the experience (a doorway, a crawlspace, a cockpit), show the footprint: a translucent plate or box on the same centre and size, or the room geometry itself.
- **Resize the region through `area`** (`CameraModeArea.getMutable(e).area`). A non-zero `area` fixes the size: scaling the entity or its parents does not resize it (an axis scaled to 0 still collapses it). Full rule: **player-avatar** → Avatar Modifier Areas.
- **Mobile:** players switch mode by pinching or in **Settings** > **Gameplay**; inside the area both are blocked. The phone's camera also returns to third person after every loading screen, so a first-person scene must force the mode with an area.

**Creator Hub / Inspector:** there is a `CameraModeArea` panel with a `mode` dropdown (`First Person` / `Third Person`), and a "Camera Modifier Area" smart item in the catalog (utils category, translucent placeholder cube). Default: `{ area: {1,1,1}, mode: CameraType.CT_FIRST_PERSON }`. The editor writes `area` from `Transform.scale` when you resize with the gizmo; at runtime `area` stands alone. After `place_smart_item`, confirm with `entity_detail` that the entity carries `core::CameraModeArea`; if it is missing, `set_component` it, sized to the room.

## VirtualCamera (Cinematic Cameras)

You cannot move the player's real camera. Drive the `Transform` of a `VirtualCamera` entity instead (by Tween, or each frame): while it is the `MainCamera.virtualCameraEntity`, the player sees through it. Pair it with `InputModifier` through the scene's lock owner (**advanced-input** → *One owner for the player lock*) when WASD should drive the camera instead of the avatar.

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

- `VirtualCamera.Transition.Time(2)`: seconds. 1 to 2 s reads well.
- `VirtualCamera.Transition.Speed(5)`: metres per second, so at `Speed(1)` a camera 20 m away takes 20 s.
- No `defaultTransition`: the view cuts.

**A timed transition out of the player's camera follows the mouse:** the player can still turn the live camera it blends from, so the view swings wildly. For a move that starts at the player's view (a turn toward a door, a push-in):

1. Create the virtual camera at `Transform.get(engine.CameraEntity)`'s exact position and rotation with `Transition.Time(0)`. Nothing visible changes, and the mouse no longer moves the view.
2. Animate it with Tweens. One Tween per entity: position on a rig parent (`Tween.Mode.Move`), rotation on the camera child (`Tween.Mode.Rotate`).

### Look-At Target

`lookAtEntity: target` keeps the camera aimed at an entity, `engine.PlayerEntity` included. For a fixed direction, put `Quaternion.fromLookAt(cameraPosition, targetPosition)` in the camera's `Transform` instead.

**The desktop client resolves `lookAtEntity` only when the camera is activated and when the field changes.** If the target is unknown to the renderer at that moment, has no `Transform`, or sits within 0.25 m of the camera, the camera shows its own `Transform` rotation until `lookAtEntity` changes or the camera is activated again; a target that appears later is not picked up. So:

- Create the target with its `Transform` at least a tick before activating the camera, and keep the camera more than 0.25 m from it.
- Also aim the camera's own rotation at the target (`Quaternion.fromLookAt`), so the fallback frames the same shot.

### Field of view

`fov` is the field of view in **degrees**.

- **Set it explicitly on every VirtualCamera.** The desktop client applies no default: a camera without `fov` inherits the lens of whichever camera used that instance last.
- **It is read only when the camera becomes the active `MainCamera.virtualCameraEntity`.** Changing it on the active camera, or re-assigning the same entity, does nothing. To zoom, make one VirtualCamera per zoom level and switch between them.
- Higher (e.g. 90) shows more and adds a sense of speed: racing and vehicles. Lower (e.g. 35-45) zooms in and flattens perspective: aiming down sights, cinematic shots. Very wide values distort at the frame edges, so keep a fixed framing camera near 60 unless the distortion is the point.

**Mobile:** apps before 1.16.3 ignore `fov` (always about 60°); for players on those, emulate zoom by moving the camera along the aim line. Under a scene VirtualCamera taps land where the finger is, while under the player camera a tap on the world fires no pointer event. Whether a hide-avatars `AvatarModifierArea` hides the local avatar under a scene camera is disputed, so check on a device. Details and other gaps: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

### Handing control back

The blend back to the player's camera ignores `defaultTransition`: it is a fixed 0.5 s on desktop and 0.35 s on mobile, which reads as a jump from a shot far from the player. Deleting the camera entity in the same frame as the release makes the view **jump**; deleting it *before* clearing `MainCamera.virtualCameraEntity` drops the view to the player's feet.

1. *(Optional, for a smooth handback)* Tween the virtual camera to the player camera's pose, read from `Transform.get(engine.CameraEntity)` **just before the tween starts**; about 0.9 s works. Tween the entity that carries the camera's world pose: on a parented rig, unparent the camera first or tween the rig root, because a child's tween runs in its parent's local space.
   - A shot that ends facing away from the player camera, or that follows a teleport, needs extra steps: `{baseDir}/references/camera-patterns.md` → *Smooth handback*.
2. Set `MainCamera.virtualCameraEntity = undefined` **only if it still points at your camera**. Another feature (a dialog, a cutscene) may have taken the view since, and an unconditional release breaks its shot. For the same reason, do not start a short camera move while `virtualCameraEntity` holds someone else's camera.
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

**Release on every exit path:** when the activity ends, restarts, throws (`finally`) or the local player leaves. Leaving the scene disables the active virtual camera on the desktop client; clear the binding yourself in `onLeaveScene` so the scene's state agrees. Input locks taken with it follow the same rule: **advanced-input** → *One owner for the player lock*.

**Never release across a teleport.** The blend back runs toward the player camera's *new* pose, so releasing just before or after a `movePlayerTo` flies the view across the scene. Release behind a cover (a loading screen) or once the player has landed. The same holds for a blend *in* before a teleport.

**Give every player-triggered camera an auto-release deadline.** A toggle, cutscene or spectate mode that only releases on a second click, an end event or a trigger exit strands the player's view whenever that path is missed. Record a deadline when you activate and release on it in a system or `timers.setTimeout`, alongside the normal release. Make it longer than the longest intended shot.

**Write only `undefined` or an entity that has a `VirtualCamera` into `virtualCameraEntity`; never `0`.** `0` is `engine.RootEntity`: the engine retries every frame and keeps the **currently active** virtual camera, so the view stays stuck on it even after input is restored. It usually comes from save/restore code with a `?? 0` / `|| 0` fallback. Treat both `undefined` and `0` as "no previous camera":

```typescript
function restoreCamera(previous: Entity | undefined) {
	const cam = MainCamera.getMutableOrNull(engine.CameraEntity)
	if (!cam) return
	if (previous && VirtualCamera.has(previous)) cam.virtualCameraEntity = previous
	else cam.virtualCameraEntity = undefined // or MainCamera.deleteFrom(engine.CameraEntity) if the scene never bound one
}
```

Then verify the handback in-world (`get_player_state` → `camera.mode` back to a retail mode), including the interrupted and respawn paths: a headless test cannot see a stuck view.

## Camera and Colliders

**A mesh blocks the third-person camera only when the same geometry carries both `CL_PHYSICS` and `CL_POINTER`.** The default `GltfContainer` masks do (both on the invisible collider geometry); splitting them across the visible and invisible meshes lets the camera pass through.

```ts
// Blocks the camera: both layers on the same (visible) geometry
GltfContainer.create(wall, {
	src: 'assets/Models/wall.glb',
	visibleMeshesCollisionMask: ColliderLayer.CL_PHYSICS | ColliderLayer.CL_POINTER,
})
```

- **A collision mesh blocks the camera from its front side only.** A single-sided sheet (an invisible roof collider, a ceiling) lets a camera that meets it from behind pass, for example under the eaves. Build such sheets with both windings: **add-3d-models** → `references/blender-authoring.md` → RULE: Collision sheets are one-sided.
- **Thin walls can leave the camera on the opposite side from the player.** Keep spawn points, and any spot where the scene hands the camera back, clear of thin walls, with room behind the avatar for the camera.
- A scene `VirtualCamera` ignores colliders altogether, and the desktop client clamps it to the scene's edges.

Mask patterns and collider checks: **add-3d-models** → RULE: Always check for built-in colliders.

## Example scenes

- [2,22-virtual-cameras](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,22-virtual-cameras): static, look-at, tweened and WASD-driven cameras.
- [0,5-primary-cursor-info](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,5-primary-cursor-info): toggling `MainCamera` by key, with InputModifier.
- [32,20-virtual-camera-mouse-look](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/32,20-virtual-camera-mouse-look): reference mouselook camera.
- [33,20-spectate-mode](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/33,20-spectate-mode): reference spectate module, with full `TouchScreenControls` mobile parity (in the source, not its README).
- [149,149-synthetic-input-showcase](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/149,149-synthetic-input-showcase): `src/stations/s7_camera.ts`, a visible `CameraModeArea` and a camera toggle with an 8 s auto-release.
- [9,99-modifier-areas](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/9,99-modifier-areas): rotated `CameraModeArea` drawn as a translucent box and moved at runtime.
