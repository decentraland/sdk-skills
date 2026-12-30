# Camera Control — Worked Patterns

Camera basics and the release rules (*Handing control back*) are in SKILL.md; every pattern here that binds a camera must follow them.

## Following an NPC (camera-follows-NPC)

Drive the Transform of the _active_ VirtualCamera each frame, paired with an `InputModifier` lock:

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

## Dialog shots (NPC conversations, focus on a screen)

A conversation or close-up framed by scene cameras. Build the rig once and reuse it.

- **One look-at target per rig.** Create each `VirtualCamera` once with `lookAtEntity` set to a small, invisible target entity. Reframe by moving or reparenting the target (the NPC's head, the player, a midpoint), not by creating cameras. Dolly and crane moves are a plain `Tween` Move on the camera entity.
- **Place the camera from the NPC's own facing**: NPC world position plus its forward vector times the distance, plus a height. A camera placed relative to where the player stands shows the back of the NPC's head whenever the player starts the talk from behind it.
- **Handheld feel:** drift the target slowly by a few centimetres. Scale the drift with the camera-to-subject distance and expose it as a setting: a close camera magnifies the same drift into something that makes players queasy.
- **The player's own body blocks the shot.** Hide it with a small `AMT_HIDE_AVATARS` area at the locked player's spot: **player-avatar** → `references/modifier-areas.md` → *Recipes*. On mobile, check on a device that the hide applies (**sdk-scenes** → `references/mobile-parity.md`).
- **Cut between shots inside one cinematic session:** switch `MainCamera.virtualCameraEntity` from camera to camera. Releasing to the player camera and re-binding in the same tick wedges the view.
- **One release function, called from every way the scene can end** (last line, skip, walking away, teardown, the auto-release deadline). It clears the camera binding only if it still points at this rig's camera, but releases the movement-lock reason (**advanced-input** → *One owner for the player lock*) and removes the hide area **unconditionally**: returning early because the camera was already cleared leaves the lock or the hide area behind.
- **Snap a camera-carrying NPC to its conversation heading.** When the close-up camera is parented to the NPC, set the NPC's rotation the moment the talk starts rather than tweening it round: a turning parent swings the camera around it while the shot blends in.
- **A camera parented to a moving object rides with it** (an elevator cabin, a vehicle, a screen on a moving rig). For "click to watch this screen", parent the `VirtualCamera` to the screen at a fixed local offset, so one definition serves every screen, and release the cursor (`PointerLock`, **advanced-input**) so the player can click an exit button.

## Smooth handback

Extra steps on top of SKILL.md → *Handing control back*.

- **Pre-aim when the shot ends looking somewhere the player camera does not**, so the blend back runs between two views facing the same way.
  1. Turn the player camera, out of sight: `movePlayerTo({ newRelativePosition: <player's current position>, cameraTarget: <point the shot looks at> })`.
  2. Release from its `.then` **and** from a `timers.setTimeout` of about 0.5 s, whichever comes first, so a move that never answers still hands the camera back.
  3. Guard the release with a counter bumped on every new shot or cancel, so a late answer from an old one does nothing.
- **Wait for the landed pose after a teleport.** The player's `Transform` (and so the camera pose) reads the old spot for a tick or two: the instant `movePlayerTo` resolves before the move is applied (SKILL.md → *Never release across a teleport*). Wait until `Transform.get(engine.PlayerEntity)` reports the destination before reading the pose to tween to.
- **A shot that starts with a teleport** (onto a vehicle, into a hidden room): cut to the virtual camera (`Transition.Time(0)`) and teleport while it holds the view, since a blend from the avatar camera sweeps through everything between the two spots. Coming out, cut back to a scene camera framed on the landing spot, then dolly it to roughly where the third-person camera will sit behind the avatar, and release only then.

## First person for a moment

Aiming a throw down the screen's centre, peering through a scope: create a small `CameraModeArea` (about 4 × 4 × 4 m) at the player, move it to the player's position every frame while the moment lasts, and remove it to hand the mode back. Areas follow their entity's `Transform` (`9,99-modifier-areas` moves one at runtime).

## Mouselook Camera (FPS-Style Camera Controls)

Drive a VirtualCamera with `PrimaryPointerInfo.screenDelta` while the pointer is locked. `screenDelta` keeps reporting raw mouse pixel deltas even while the cursor is locked (unlike `screenCoordinates`, which freezes at the screen center).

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

	// Exit with secondary button (F)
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

- `SENSITIVITY` ~0.15 deg/px is the official recommendation; adjust to taste.
- Inverted pitch means the code subtracts `delta.y` instead of adding it.
- Esc or right-click unlocks the pointer and the camera stops responding, but that does not deactivate the VirtualCamera: always provide a clear exit (F here).
- On mobile `screenDelta` always reports 0. Design a touch fallback if needed (**advanced-input**).

## Spectate Mode (Observer / Director / Replay Camera)

Toggles the player from avatar movement into a free-roaming or player-following camera. Copy [`src/spectate.ts`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/33,20-spectate-mode), a self-contained module, into the project and wire `toggleSpectate()` to any trigger (a clickable entity, a UI button, a key press).

- **After copying, set `PIVOT` (the free-cam start: scene centre, high enough for an overview) and `BOUNDS_MIN` / `BOUNDS_MAX` to your actual parcels.** Forgetting this is the most common mistake: the module ships with one 16 × 16 m parcel, `Vector3.create(0, 0, 0)` to `Vector3.create(16, 20, 16)`; for a 4 × 4 parcel scene `BOUNDS_MAX` is typically `Vector3.create(64, 80, 64)`. The desktop client clamps a VirtualCamera to the scene's X/Z edges (0.25 m of slack), so a camera driven past the edge slides along it. Speeds, pitch, zoom and smoothing are constants at the top of the file too.
- **Rig:** `rigRoot` carries the world position (lerped toward the pivot or the followed player) and the yaw; its child `rigCamera` carries the pitch, the orbit distance on local Z and the `VirtualCamera`. After the lerp, hard-clamp the distance to the bounds so a shrinking bound can't leave the camera outside for a few frames.
- **Controls:** W/S pitch, A/D yaw, mouse look while the pointer is locked, E/F zoom (follow) or raise / lower (free), 1/2 next / previous player (from `onEnterScene` / `onLeaveScene`); cycling past the last player returns to free-cam. The scene shows them in a bottom HUD with the followed player's name (`getPlayer({ userId })?.name`).
- **Start:** bind `MainCamera` to `rigCamera`, take the lock with `lockPlayer('spectate')` (**advanced-input** → *One owner for the player lock*), and add the input and rig systems.
- **Stop:** `unlockPlayer('spectate')`, release the binding only if it is still `rigCamera`, and remove the rig about 1 s later (SKILL.md → *Handing control back*).
- **To restrict who can spectate**, gate it with a server-verified admin check: **authoritative-server** → Pattern 4.

## Shake on a scene camera

Keep two poses: the **clean** one the rig computes (yaw, pitch, position) and the **shown** one written to the camera's `Transform`. Aim, raycasts and world-to-screen math read the clean pose, so a shake never moves the crosshair's target.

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
- Under the player camera, put the blow somewhere the scene does own: offset a HUD panel for a few frames, flash the screen edge, or freeze the action for a hit-stop (**animations-tweens** → `references/animation-patterns.md` → *Clock for looping clips and hit-stop*).

## Follow camera that stops at walls

A scene camera placed behind the player goes through walls. Each tick, cast from the pivot (the player's head) toward the wanted camera spot, and place the camera in front of the first hit. The answer arrives a tick later, which is fine at camera speeds.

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

Also keep the camera inside the scene bounds: the desktop client clamps a VirtualCamera at the scene's edge, which breaks the framing.

## Fade occluders

When scenery hides the player (a pillar, a crane, a fence between subject and camera), swap it for a translucent copy while it blocks the view. Works with the player's own third-person camera too, since `engine.CameraEntity`'s position is readable.

1. **Prepare the copies up front.** For each model that may block, author a translucent variant GLB (same mesh, a faded material) and load it at start on a hidden entity (`VisibilityComponent` `visible: false`), so the swap is instant. Only swap once the copy's `GltfContainerLoadingState` is `FINISHED`; until then leave the original showing.
2. **Sample every ~55 ms (~85 ms on phones).** Cast two or three rays (feet, chest, head heights) from the subject toward `Transform.get(engine.CameraEntity).position` with `RQT_QUERY_ALL` and a `maxDistance` of the distance to the camera, and drop hits whose `length` is greater (the mobile app casts at least 1000 m, so it also returns scenery behind the camera). Cast from the subject outward, so a camera already inside a wall still detects it. Stamp each with a `timestamp` and use only results whose stamp matches the latest request.
3. **Mark each hit's `entityId`** as an occluder with the time of the hit. Hide the original and show its copy (`VisibilityComponent` on both; copy the original's `Transform`).
4. **Restore 0.18 s after the last hit**, so the swap doesn't flicker as the player moves along an edge, and restore everything when the camera is within ~2.5 m of the subject (nothing can be between them) or a cutscene takes over.

- Give the occluder's colliders a layer the ray mask includes (`CL_PHYSICS`, or a `CL_CUSTOM*` layer kept for this); invisible colliders around a model hit too, so mark by the `GltfContainer` entity.
- An animated occluder (a door) needs its copy on the same clip: mirror the original's `Animator` states onto the copy whenever they change.

## World-to-screen projection

Where a world point lands on screen, for edge arrows toward off-screen threats, auto-framing a group of players, or a UI reticle over a 3D target. It needs the camera's pose and vertical field of view, so it works for a **scene `VirtualCamera`** only: the player camera's fov is a player setting the scene cannot rely on reading.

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

- Set `fov` on every VirtualCamera the scene projects through (SKILL.md → *Field of view*). Mobile apps before 1.16.3 show about 60° whatever the scene sets; if those players matter, keep framing margins wide.
- A camera with `lookAtEntity` is aimed by the engine and its `Transform.rotation` is not the shown rotation: compute the look-at rotation yourself (`Quaternion.lookRotation`) and use that.
- During a `defaultTransition` blend the shown camera is between the two poses: skip or fade screen-space markers until it ends.
- **Off-screen arrows** (at most one or two, the most urgent per side): a point with `behind`, or `x`/`y` outside 0..1, gets an arrow on the nearest screen edge: take the direction from the centre `(x − 0.5, y − 0.5)` as it is (the clamped `z` keeps the signs right for a point behind the camera, so never negate it), scale it so its larger component reaches the edge, and clamp away from the corners. A point straight behind gives a zero direction: put its arrow on the bottom edge instead of dividing by zero.
- **Auto-framing:** project every point that must stay visible, and move or zoom the camera until all of them fall inside the middle 80 % of the screen; zoom by switching between VirtualCameras of different `fov`.
- Convert 0..1 to UI positions in the canvas's virtual units: **build-ui** (virtual canvas sizes).
