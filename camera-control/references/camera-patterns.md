# Camera Control — Worked Patterns

Branch-specific, full worked patterns for camera-control. Read when a task needs a complete implementation. Basic camera reading, CameraMode detection + onChange, CameraModeArea basics, VirtualCamera basics (transitions, lookAt), MainCamera activation, collider rules, and all guardrails remain in `camera-control/SKILL.md`.

## Tracking Camera Position (camera zone system)

Poll camera position each frame for camera-triggered events:

```typescript
import { engine, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

let lastNotifiedZone = ''

function cameraZoneSystem() {
	if (!Transform.has(engine.CameraEntity)) return

	const camPos = Transform.get(engine.CameraEntity).position
	let currentZone = ''

	if (camPos.y > 10) {
		currentZone = 'sky'
	} else if (camPos.x < 4) {
		currentZone = 'west'
	} else {
		currentZone = 'center'
	}

	if (currentZone !== lastNotifiedZone) {
		lastNotifiedZone = currentZone
		console.log('Camera entered zone:', currentZone)
	}
}

engine.addSystem(cameraZoneSystem)
```

## Camera-Triggered Events

Use the camera position to trigger actions when the player looks at a specific area:

```typescript
function cameraLookTrigger() {
	const camTransform = Transform.get(engine.CameraEntity)
	const targetPos = Vector3.create(8, 2, 8)
	const distance = Vector3.distance(camTransform.position, targetPos)

	if (distance < 5) {
		// Player is close — check if camera is pointing at target
		// Use raycasting for precise look detection (see add-interactivity skill)
	}
}

engine.addSystem(cameraLookTrigger)
```

## Following an NPC (camera-follows-NPC)

Move camera to track an NPC by updating a VirtualCamera's Transform:

```typescript
function followNpcCamera(dt: number) {
	const npcPos = Transform.get(npcEntity).position
	const camTransform = Transform.getMutable(cinematicCam)

	// Position camera behind and above the NPC
	camTransform.position = Vector3.create(
		npcPos.x - 2,
		npcPos.y + 3,
		npcPos.z - 2
	)
}

engine.addSystem(followNpcCamera)
```

Note: the guardrail explaining why this works — you cannot move the player's real camera directly, so you drive the Transform of an _active_ VirtualCamera entity each frame, paired with `InputModifier` — lives in the VirtualCamera section of `camera-control/SKILL.md`.

## Dialog shots (NPC conversations, focus on a screen)

A conversation or close-up framed by scene cameras. Build the rig once and reuse it; each item below cost a production team a round of fixes.

- **One look-at target per rig.** Create each `VirtualCamera` once with `lookAtEntity` set to a small, invisible target entity. Reframe by moving or reparenting the target (the NPC's head, the player, a midpoint), not by creating cameras. Dolly and crane moves are a plain `Tween` Move on the camera entity.
- **Place the camera from the NPC's own facing**: NPC world position plus its forward vector times the distance, plus a height. A camera placed relative to where the player stands shows the back of the NPC's head whenever the player starts the talk from behind it.
- **Handheld feel:** drift the target slowly by a few centimetres. Scale the drift with the camera-to-subject distance and expose it as a setting: a close camera magnifies the same drift into something that makes players queasy.
- **The player's own body blocks the shot.** Hide it with a small `AMT_HIDE_AVATARS` area at the locked player's spot: **player-avatar** → `references/modifier-areas.md` → *Recipes*. The mobile app keeps the local avatar visible under a scene camera (**sdk-scenes** → `references/mobile-parity.md`), so the framing must also work with it in view.
- **Cut between shots inside one cinematic session:** switch `MainCamera.virtualCameraEntity` from camera to camera. Releasing to the player camera and re-binding in the same tick wedged the view (observed).
- **One release function, called from every way the scene can end** (last line, skip, walking away, teardown, the auto-release deadline in SKILL.md): it clears the camera binding if it still points at this rig's camera (another feature may hold the view by now: SKILL.md → *Handing control back*), and releases the movement-lock reason (**advanced-input** → *One owner for the player lock*) and removes the hide area unconditionally. A release that returns early because the camera was already cleared leaves the lock or the hide area behind.
- **Snap a camera-carrying NPC to its conversation heading.** When the close-up camera is parented to the NPC, set the NPC's rotation the moment the talk starts rather than tweening it round: a turning parent swings the camera around it while the shot blends in.
- **A camera parented to a moving object rides with it** (an elevator cabin, a vehicle, a screen on a moving rig). For "click to watch this screen", parent the `VirtualCamera` to the screen at a fixed local offset, so one definition serves every screen, and release the cursor (`PointerLock`, **advanced-input**) so the player can click an exit button.

## Smooth handback

Extra steps for *Handing control back* in SKILL.md (the release order and the "only if still yours" check stay there).

- **Pre-aim when the shot ends looking elsewhere.** When the shot ends looking somewhere the player camera does not, turn the player camera there first, out of sight: `movePlayerTo({ newRelativePosition: <player's current position>, cameraTarget: <point the shot looks at> })`, then release from its `.then` **and** from a `timers.setTimeout` of about 0.5 s, whichever comes first, so a move that never answers still hands the camera back. Guard the release with a counter bumped on every new shot or cancel, so a late answer from an old one does nothing. The blend back then runs between two views facing the same way.
- **Wait for the landed pose after a teleport.** The player's `Transform` (and so the camera pose) reads the old spot for a tick or two: the instant `movePlayerTo` resolves before the move is applied (SKILL.md → *Never release across a teleport*). Wait until `Transform.get(engine.PlayerEntity)` reports the destination before reading the pose to tween to.
- **A shot that starts with a teleport** (onto a vehicle, into a hidden room): cut to the virtual camera (`Transition.Time(0)`) and teleport while it holds the view, since a blend from the avatar camera sweeps through everything between the two spots. Coming out, cut back to a scene camera framed on the landing spot, then dolly it to roughly where the third-person camera will sit behind the avatar, and release only then.

## First person for a moment

Aiming a throw down the screen's centre, peering through a scope: there is no API to set the camera mode, so create a small `CameraModeArea` (about 4 × 4 × 4 m) at the player, move it to the player's position every frame while the moment lasts, and remove it to hand the mode back. Areas follow their entity's `Transform` (`9,99-modifier-areas` moves one at runtime).

## Mouselook Camera (FPS-Style Camera Controls)

Drive a VirtualCamera with `PrimaryPointerInfo.screenDelta` while the pointer is locked. `screenDelta` keeps reporting raw mouse pixel deltas even while the cursor is locked (unlike `screenCoordinates`, which freezes at the screen center). Not available on mobile.

**Pattern:** accumulate `screenDelta` into yaw/pitch each frame, clamp pitch to prevent camera flip, apply via `Quaternion.fromEulerDegrees`, and combine with PointerLock + InputModifier to freeze the avatar.

```typescript
import {
	engine, Entity, Transform, VirtualCamera, MainCamera,
	PointerLock, PrimaryPointerInfo,
	pointerEventsSystem, InputAction, inputSystem,
	PointerEventType, MeshRenderer, MeshCollider,
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion } from '@dcl/sdk/math'
import { lockPlayer, unlockPlayer } from './playerLock' // the scene's single InputModifier owner (advanced-input)

// Degrees of camera rotation per pixel of mouse movement.
const SENSITIVITY = 0.15

let cameraEntity: Entity
let cameraActive = false
let yaw = 0
let pitch = 0

export function main() {
	cameraEntity = engine.addEntity()
	Transform.create(cameraEntity, { position: Vector3.create(8, 3, 8) })
	VirtualCamera.create(cameraEntity, {
		defaultTransition: { transitionMode: VirtualCamera.Transition.Time(0.5) },
		fov: 60, // always set: an omitted fov inherits the previous camera's lens
	})

	// Click a box to enter mouselook mode
	const box = engine.addEntity()
	Transform.create(box, { position: Vector3.create(8, 1, 4) })
	MeshRenderer.setBox(box)
	MeshCollider.setBox(box)
	pointerEventsSystem.onPointerDown(
		{ entity: box, opts: { button: InputAction.IA_POINTER, hoverText: 'Control camera' } },
		() => activateCamera(true),
	)

	engine.addSystem(mouseLookSystem)

	// Exit with secondary button (F / right-click)
	engine.addSystem(() => {
		if (!cameraActive) return
		if (inputSystem.isTriggered(InputAction.IA_SECONDARY, PointerEventType.PET_DOWN)) {
			activateCamera(false)
		}
	})
}

function activateCamera(active: boolean) {
	cameraActive = active
	MainCamera.createOrReplace(engine.CameraEntity, {
		virtualCameraEntity: active ? cameraEntity : undefined,
	})
	if (active) lockPlayer('mouselook')
	else unlockPlayer('mouselook')
	PointerLock.createOrReplace(engine.CameraEntity, { isPointerLocked: active })
}

function mouseLookSystem() {
	if (!cameraActive) return
	if (!PointerLock.getOrNull(engine.CameraEntity)?.isPointerLocked) return

	const delta = PrimaryPointerInfo.getOrNull(engine.RootEntity)?.screenDelta
	if (!delta) return

	yaw += delta.x * SENSITIVITY
	// ADD delta.y: screenDelta has a top-left origin with y growing downward, so mouse-up
	// reports a negative y; adding it lowers pitch, and a lower pitch tilts the camera up.
	pitch = Math.max(-85, Math.min(85, pitch + delta.y * SENSITIVITY))
	Transform.getMutable(cameraEntity).rotation = Quaternion.fromEulerDegrees(pitch, yaw, 0)
}
```

Key details (verified against the [`32,20-virtual-camera-mouse-look`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/32,20-virtual-camera-mouse-look) test scene and official docs):

- `SENSITIVITY` ~0.15 deg/px is the official recommendation; adjust to taste.
- Pitch clamped to [-85, +85] degrees prevents the camera from flipping over.
- **`delta.y` is ADDED to pitch, not subtracted.** `screenDelta` has a **top-left origin with `y` growing downward** (same as `screenCoordinates`) — moving the mouse up reports a *negative* `y`. Adding it lowers `pitch`, and with `Quaternion.fromEulerDegrees(pitch, yaw, 0)` a lower pitch tilts the camera up, so mouse-up = camera-up. Inverted pitch means the code subtracts it.
- The system checks `PointerLock.isPointerLocked` before reading delta -- when the player presses Esc or right-clicks (desktop) to unlock, the camera stops responding.
- Always provide a clear exit (secondary button in this example). The player can also Esc to unlock, but that alone does not deactivate the VirtualCamera.
- `screenDelta` is desktop-only. On mobile, it always reports 0. Design a touch fallback if needed (see `advanced-input` skill).

## Spectate Mode (Observer / Director / Replay Camera)

Toggle the player from avatar movement into a free-roaming or player-following virtual camera. Reference implementation:

> **https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/33,20-spectate-mode** — the whole mode is one self-contained module, `src/spectate.ts`; copy it into your project and wire `toggleSpectate()` to any trigger (a clickable entity, a UI button, a key press).

After copying, **update `PIVOT` and `BOUNDS_MIN`/`BOUNDS_MAX`** at the top of `spectate.ts` — this is the most common integration mistake (see the bounds gotcha below).

### SDK primitives used

| What                    | SDK API                                   | Why                                              |
| ----------------------- | ----------------------------------------- | ------------------------------------------------ |
| Free / follow camera    | `VirtualCamera` + `MainCamera`            | Replaces the player's camera view                |
| Disable avatar movement | `InputModifier` (`disableAll: true`)      | Frees WASD to drive the camera                   |
| Track who is in scene   | `onEnterScene` / `onLeaveScene`           | Builds a roster of follow targets                |
| Camera control inputs   | `inputSystem.isPressed(InputAction.IA_*)` | WASD pitch/yaw, E/F zoom/raise, 1/2 cycle target |

Enable / disable pattern:

```typescript
// Activate spectate mode
MainCamera.createOrReplace(engine.CameraEntity, { virtualCameraEntity: rigCamera })
lockPlayer('spectate') // through the scene's lock owner (advanced-input → One owner for the player lock)
engine.addSystem(spectateInputSystem)
engine.addSystem(cameraRigSystem)

// Deactivate — IMPORTANT: clear MainCamera BEFORE removing the VirtualCamera entity
//   (engine keeps binding to a dead entity and the view falls to the player's feet)
const mainCamera = MainCamera.getMutableOrNull(engine.CameraEntity)
if (mainCamera) mainCamera.virtualCameraEntity = undefined
engine.removeEntity(rigCamera)
unlockPlayer('spectate') // frees the player only if no other feature still holds a lock
```

### Critical gotcha — camera bounds MUST match your scene

The engine **disables VirtualCamera entities that move outside parcel bounds**. If the camera leaves your scene footprint it stops working silently. Set `BOUNDS_MIN` / `BOUNDS_MAX` in `spectate.ts` to your actual parcel AABB; the module clamps the orbit radius to stay inside bounds every frame:

```typescript
// From spectate.ts — the reference scene is 1x1 parcel (16x16 on X/Z)
const BOUNDS_MIN = Vector3.create(0, 0, 0)
const BOUNDS_MAX = Vector3.create(16, 20, 16)
```

The scene height limit is 330 m regardless of parcel count — a 4×4 parcel scene is typically `Vector3.create(64, 80, 64)`. Anything above ~200 m may suffer multiplayer sync issues.

### Camera architecture

A **two-entity rig** so yaw and pitch can be controlled independently:

```
rigRoot (root entity)       ← world position + yaw rotation
└── rigCamera (child)       ← pitch rotation + local offset (orbit distance from root)
    └── VirtualCamera
```

- `rigRoot.position` is lerped toward the pivot point (free cam) or current follow target.
- `rigRoot.rotation` holds yaw (left/right). Pitch is applied on `rigCamera`.
- Orbit distance along `rigCamera`'s local Z is kept inside the scene AABB (`maxDistanceInBounds`), with a hard clamp after the lerp so a shrinking bound can't leave the camera out of bounds for a few frames.

### Controls (while spectating)

| Key                    | Action                                                                                      |
| ---------------------- | ------------------------------------------------------------------------------------------- |
| W / S                  | Pitch up / down                                                                             |
| A / D                  | Yaw left / right                                                                            |
| Mouse (pointer locked) | Rotate camera (yaw/pitch via `PrimaryPointerInfo.screenDelta`, see Mouselook pattern above) |
| E                      | Zoom in (follow) or raise camera (free)                                                     |
| F                      | Zoom out (follow) or lower camera (free)                                                    |
| 1                      | Next follow target (cycles through scene players)                                           |
| 2                      | Previous follow target                                                                      |

Pressing 1/2 when no target is set jumps to first/last player. Cycling past the last player returns to free-cam mode. While spectating, the reference scene shows a bottom HUD with the key bindings and the current follow target's display name (`getPlayer({ userId })?.name`).

### Config tunables

All constants at the top of `src/spectate.ts`:

```typescript
PIVOT                    // Free-cam starting position (scene centre, high enough for an overview)
BOUNDS_MIN / BOUNDS_MAX  // ← MUST match your scene.json parcels
BOUNDS_MARGIN            // Keep the camera this far inside the AABB
PITCH_SPEED / YAW_SPEED  // Degrees per second
PITCH_MIN / PITCH_MAX / PITCH_DEFAULT
ZOOM_SPEED               // Zoom fraction per second while following
RAISE_SPEED / MAX_Y_OFFSET  // Free-cam raise/lower speed and range
MIN_FOLLOW_DISTANCE / MAX_FOLLOW_DISTANCE  // Orbit radius range when following
LERP_FACTOR              // Camera smoothing (position lerp / rotation slerp per frame)
```

Related: player roster events (`onEnterScene`/`onLeaveScene`) are covered in **player-avatar**; InputModifier in **advanced-input**; the on-screen toggle/controls HUD in **build-ui**; admin-gated spectate (an admin allow-list checked against the server-verified sender) in **authoritative-server** → Pattern 4.

## Shake on a scene camera

The player's own camera cannot be shaken; a `VirtualCamera` the scene drives can. Keep two poses: the **clean** one the rig computes (yaw, pitch, position) and the **shown** one written to the camera's `Transform`. Aim, raycasts and world-to-screen math read the clean pose, so a shake never moves the crosshair's target.

```typescript
import { Entity, Transform } from '@dcl/sdk/ecs'
import { Quaternion } from '@dcl/sdk/math'

let shake = 0 // degrees of jitter, decays to 0
export const settings = { steadyCamera: false } // a player option; 'reduced' could scale by 0.3 instead

export function addShake(degrees: number) {
  shake = Math.min(6, shake + (settings.steadyCamera ? 0 : degrees))
}

/** Call from the rig's system after it computes the clean pose. */
export function showCamera(cam: Entity, cleanPitch: number, cleanYaw: number, dt: number) {
  shake = shake > 0.01 ? shake * Math.exp(-dt * 10) : 0 // ~0.3 s to fade
  const jx = (Math.random() * 2 - 1) * shake
  const jy = (Math.random() * 2 - 1) * shake
  Transform.getMutable(cam).rotation = Quaternion.fromEulerDegrees(cleanPitch + jx, cleanYaw + jy, 0)
}
```

- Shake rotation, a degree or two; position shake of more than a few centimetres reads as the world wobbling.
- Under the player camera, put the blow somewhere the scene does own: offset a HUD panel for a few frames, flash the screen edge, or freeze the action for a hit-stop (**animations-tweens** → *Detecting Animation Completion*, hit-stop).

## Follow camera that stops at walls

A scene camera placed behind the player goes through walls (the scene writes its position; nothing pushes it out). Each tick, cast from the pivot (the player's head) toward the wanted camera spot, and place the camera in front of the first hit. The answer arrives a tick later, which is fine at camera speeds.

```typescript
import { ColliderLayer, engine, Entity, raycastSystem, RaycastQueryType, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const probe = engine.addEntity()
Transform.create(probe)
let clearance = Infinity // distance to the first wall behind the pivot, from the last ray
const WALL_MARGIN = 0.3

export function placeFollowCamera(cam: Entity, pivot: Vector3, wanted: Vector3) {
  const offset = Vector3.subtract(wanted, pivot)
  const distance = Vector3.length(offset)
  const direction = Vector3.normalize(offset)
  const use = Math.min(distance, Math.max(0, clearance - WALL_MARGIN)) // never past the wall, however close
  Transform.getMutable(cam).position = Vector3.add(pivot, Vector3.scale(direction, use))

  Transform.getMutable(probe).position = pivot
  raycastSystem.registerGlobalDirectionRaycast(
    { entity: probe, opts: { direction, maxDistance: distance, queryType: RaycastQueryType.RQT_HIT_FIRST, collisionMask: ColliderLayer.CL_PHYSICS } },
    (result) => { clearance = result.hits[0]?.length ?? Infinity }
  )
}
```

With a wall right behind the player the camera ends up close to or inside the head: below about 0.8 m of clearance, switch to a closer shot (over the shoulder, or first person) rather than showing the inside of the avatar.

Also keep the camera inside the scene bounds: the engine disables a VirtualCamera outside the parcels (*Spectate Mode* → camera bounds).

## Fade occluders

When scenery hides the player (a pillar, a crane, a fence between subject and camera), swap it for a translucent copy while it blocks the view. Works with the player's own third-person camera too, since `engine.CameraEntity`'s position is readable.

1. **Prepare the copies up front.** For each model that may block, author a translucent variant GLB (same mesh, a faded material) and load it at start on a hidden entity (`VisibilityComponent` `visible: false`), so the swap is instant. Only swap once the copy's `GltfContainerLoadingState` is `FINISHED`; until then leave the original showing.
2. **Sample every ~55 ms (~85 ms on phones).** Cast two or three rays (feet, chest, head heights) from the subject toward `Transform.get(engine.CameraEntity).position` with `RQT_QUERY_ALL` and a `maxDistance` of the distance to the camera. Cast from the subject outward, so a camera already inside a wall still detects it. Stamp each with a `timestamp` and use only results whose stamp matches the latest request.
3. **Mark each hit's `entityId`** as an occluder with the time of the hit. Hide the original and show its copy (`VisibilityComponent` on both; copy the original's `Transform`).
4. **Restore 0.18 s after the last hit**, so the swap doesn't flicker as the player moves along an edge, and restore everything when the camera is within ~2.5 m of the subject (nothing can be between them) or a cutscene takes over.

- Give the occluder's colliders a layer the ray mask includes (`CL_PHYSICS`, or a `CL_CUSTOM*` layer kept for this); invisible colliders around a model hit too, so mark by the `GltfContainer` entity.
- An animated occluder (a door) needs its copy on the same clip: mirror the original's `Animator` states onto the copy whenever they change.

## World-to-screen projection

Where a world point lands on screen, for edge arrows toward off-screen threats, auto-framing a group of players, or a UI reticle over a 3D target. It needs the camera's pose and vertical field of view, so it works for a **scene `VirtualCamera`** only: the player camera's fov is a player setting that only the Bevy web client reports (`getCameraFov`, SKILL.md).

```typescript
import { engine, Entity, Transform, UiCanvasInformation, VirtualCamera } from '@dcl/sdk/ecs'
import { Quaternion, Vector3 } from '@dcl/sdk/math'

/** x, y in 0..1 from the top-left of the screen; `behind` when the point is behind the camera. */
export function worldToScreen(cam: Entity, point: Vector3): { x: number; y: number; behind: boolean } | null {
  const canvas = UiCanvasInformation.getOrNull(engine.RootEntity)
  const fov = VirtualCamera.getOrNull(cam)?.fov // degrees, vertical; set it explicitly on every camera
  if (!canvas || !canvas.height || !fov) return null
  const t = Transform.get(cam) // keep the camera entity unparented, so this is its world pose
  const q = t.rotation
  const d = Vector3.rotate(Vector3.subtract(point, t.position), Quaternion.create(-q.x, -q.y, -q.z, q.w)) // camera space
  const tanHalf = Math.tan((fov * Math.PI) / 360)
  const aspect = canvas.width / canvas.height
  const z = Math.max(0.01, d.z)
  return { x: 0.5 + d.x / (2 * z * tanHalf * aspect), y: 0.5 - d.y / (2 * z * tanHalf), behind: d.z <= 0 }
}
```

- Set `fov` on every VirtualCamera the scene projects through: the client reads it only on activation and keeps the previous camera's lens when it is missing (*VirtualCamera* → fov). On mobile, apps from before the fov field (*VirtualCamera* → Mobile) show about 60° whatever the scene sets; if those players matter, keep framing margins wide rather than trusting the exact edge.
- A camera with `lookAtEntity` is aimed by the engine and its `Transform.rotation` is not the shown rotation: compute the look-at rotation yourself (`Quaternion.lookRotation`) and use that.
- During a `defaultTransition` blend the shown camera is between the two poses: skip or fade screen-space markers until it ends.
- **Off-screen arrows:** a point with `behind`, or `x`/`y` outside 0..1, gets an arrow on the nearest screen edge: take the direction from the centre `(x − 0.5, y − 0.5)` as it is (the clamped `z` keeps the signs right for a point behind the camera, so never negate it), scale it so its larger component reaches the edge, and clamp away from the corners. A point straight behind gives a zero direction: put its arrow on the bottom edge instead of dividing by zero. Show at most one or two arrows, the most urgent per side.
- **Auto-framing:** project every point that must stay visible, and move or zoom the camera until all of them fall inside the middle 80 % of the screen; zoom by switching between VirtualCameras of different `fov`, since `fov` is read only on activation.
- Convert 0..1 to UI positions in the canvas's virtual units: **build-ui** (virtual canvas sizes).
