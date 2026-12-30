---
name: avatar-animations
description: "Find or author avatar animations (scene emotes): built-in emotes, the Creator Hub animation pack, or a custom `_emote.glb` made in Blender on the official rig, including upper-body clips and clips with props. Use when an avatar needs a new pose or motion. Playing an existing emote → player-avatar; model clips → animations-tweens."
---

# Authoring Avatar Animations (Scene Emotes)

## RULE: Look for an existing animation before authoring one

Go through these in order and stop at the first fit. Say which one you picked and why.

1. **Built-in emotes**, playable by name with nothing to download (`triggerEmote({ predefinedEmote })`, or `AvatarShape.expressionTriggerId`): wave, clap, dances, sitting poses, button/lever/door/chest interactions, punch, throw… `{baseDir}/references/animation-catalog.md` §1, with previews and loop flags.
2. **Avatar Animations asset pack**: 45 ready-made `_emote.glb` clips (sitting on stools, puffs, bean bags and ledges; chess; fishing; carry, drink, craft, sword, magic, fly, dance…). Catalog §2, with duration, download and the `triggerSceneEmote` path. Fetch the `preview:` webp to confirm the motion.
3. **Custom clip**, only when nothing above matches or the user explicitly wants their own: the Blender workflow below. It is the right call for a pose tied to a specific prop or scene geometry, but costs hours instead of minutes and usually reads less naturally.

Playing any of them: **player-avatar**. Clips baked into a model, or moving an entity: **animations-tweens**. NPCs: **npcs**.

| Reference | Read it when |
| --- | --- |
| `{baseDir}/references/animation-catalog.md` | Looking for an existing clip, or for a built-in id and its loop flag |
| `{baseDir}/references/avatar-rig.md` | Authoring: rig download, bone and property names, measurements, sign and mirroring tables |
| `{baseDir}/references/blender-emote-patterns.md` | Authoring: `bpy` helpers for posing, IK, rendering, export and GLB verification |
| `{baseDir}/references/emote-props.md` | The clip carries a prop or particles |
| `{baseDir}/../add-3d-models/references/blender-authoring.md` | Before driving Blender at all: headless CLI vs Blender MCP, binary paths, and the rule never to fall back from the MCP to headless silently |

## Workflow

1. **Get the rig**: `Avatar_File.blend`, never a hand-built armature.
2. **Set up**: set the scene to **30 fps** (the shipped file is 24), capture the `Starting_Pose` values, create one new action per clip.
3. **Author**: pose `CTRL_` bones only, in Pose mode, keyframing every bone you touch at every keyframe.
4. **Verify while authoring**: print world positions (clipping, floor, animation area) *and* render four angles per keyframe into a contact sheet. If the clip poses the fingers, add hand close-ups and the fingertip decomposition.
5. **Export**: save an editable `.blend`, then one clip per file, armature only.
6. **Verify the GLB** with the verifier script. Done when every row of *File requirements* holds for the exported file.
7. **Hand off**: rename to `*_emote.glb`, drop under `assets/animations/`, play it (**player-avatar**).

## RULE: One new action per clip — and reset to the idle pose, not identity

Create a fresh action for every clip. In Blender 4.4+/5 actions are **slotted**, and `Action.fcurves` no longer exists (curves live under `act.layers[0].strips[0].channelbags`):

```python
act  = bpy.data.actions.new(name)
slot = act.slots.new('OBJECT', 'Avatar_Animation')
arm.animation_data.action = act
arm.animation_data.action_slot = slot
```

Before authoring anything, `scene.frame_set(0)` to evaluate `Starting_Pose` and **capture every pose bone's transform**. That snapshot is the baseline you reset to between keyframes: it is the idle the runtime blends from. The identity transform is an A/T-pose, so resetting to it gives a clip that snaps to a T-pose on the first frame.

## RULE: Key everything you pose, at every keyframe

`scene.frame_set()` **re-evaluates the active action and overwrites any un-keyed pose** (`view_layer.update()` does not), so a render of a pose you forgot to key silently shows the idle. Insert keys on location, rotation and scale for every control bone you touched, plus any custom property you changed:

```python
pb.keyframe_insert('["FK > IK Leg L"]', frame=f)
```

On the **first and last frame**, also key location/rotation/scale on **every deform bone**. Channels without boundary keys keep whatever a previously playing emote left there (the docs' *emote overrides*): an avatar whose legs are still doing the last emote.

## RULE: Upper arms — world axes for direction, local Y for twist

The upper-arm bone's local X is tilted: rotating about it sweeps the arm across the chest, and arms meant to point forward end up **crossed**, which is not obvious in a front render. Set the *direction* with world axes (`rw()` in the patterns reference):

- Pure forward raise → world **X**. Moving a raised arm in/out → yaw about world **Z**.
- **Check the numbers, not the verb name.** A world-axis move fits only the arm direction it was tuned on: the roll that spreads hanging arms outward **closes** the V once the arms point overhead, and after a deep forward fold the arms point backward, so a *forward* raise is what brings them down to hang.
- `pose_bone.location` works in the bone's **rest** frame, not its rotated frame: strip `matrix_basis` before converting a world delta, or a rotated control (an IK hand, a yawed COG) moves the wrong way. `move()` does this.

Then use the bone's **local** axes for:

- **Twist** (palm up/down, elbow pointing out or in, a wrist that faces a prop): only rotation about **local Y**, the bone's own length, does it. It rolls the forearm and hand and leaves the elbow in place: `rl('CTRL_FK_Avatar_Arm.L', 'Y', deg)`.
- **Fine-tuning** once the gross direction is right.

## RULE: Elbows and knees hinge on local X — fingers curl on local Z

| Control | Locked | Bend axis |
| --- | --- | --- |
| `CTRL_FK_Avatar_ForeArm.*` (elbow), `CTRL_FK_Avatar_Leg.*` (knee) | Y, Z | **local X** |
| `CTRL_FK_Avatar_Hand.*` (wrist) | none | **local Z** flexes toward the palm, on both sides. Local X tilts the hand sideways. |
| `CTRL_Avatar_Hand{Index,Middle,Ring,Pinky}{1,2,3}.*` | Y | **local Z = curl**. Local X swings the finger **sideways** in the plane of the palm, on every joint. |
| `CTRL_Avatar_HandThumb1.*` | Y | local X swings the whole thumb across the palm. The sign differs per side. |
| `CTRL_Avatar_HandThumb2/3.*` | Y | local Z = curl |

- **Detect the curl sign by the tip's displacement along the palm normal** (`auto_sign_pm`), not by "the tip gets closer to the wrist": a sideways swing on X shortens that distance too.
- A closed fist that reads well: joints 1/2/3 at 60/70/45° (the middle joint bends most), thumb 35° across on Thumb1, and 30/45° on Thumb2/3.
- **Rotation locks do not stop a script.** They constrain Blender's interactive tools, but writing `rotation_quaternion` ignores them (30° about a forearm's locked Z moved the hand 14 cm). Rotate only about the axes the rig leaves free.

## RULE: Legs mirror, the upper body does not — fix the pasted upper body by flipping X and Z

After Blender's **Pose ▸ Copy Pose / Paste X-Flipped**, legs and feet are right. Shoulders, arms, hands and fingers land 40–70 cm off: on every pasted upper-body control **negate the X and Z values and keep Y**, on the rotation (quaternion or Euler) and, for the IK hand and elbow controls, on the location too. `mirror_side('L')` in the patterns reference does both steps for every control. Numbers: `{baseDir}/references/avatar-rig.md` → "Mirroring".

When you pose a **single** joint, detect its sign programmatically (`auto_sign`, or `auto_sign_pm` for fingers). The same angle on `.L` and `.R` is not symmetric for the elbow, the wrist tilt, Thumb1 and thigh-out, whose signs flip between sides (sign table in the rig reference).

## RULE: FK or IK — lose contact → FK, keep contact → IK

Legs default to **IK**, arms to **FK** (`FK > IK *` properties on `CTRL_Avatar_UpperBody`). **If a hand or foot has to keep contact** with the floor, a seat, a wall or a prop, use **IK**; **if it loses contact**, use **FK**.

- FK legs: jumps, rolls, flying, handstands, swimming, legs dangling off a ledge or a theatre seat.
- IK hands: push-ups, climbing, leaning on a table, both hands fixed on one prop.
- Do **not** flip modes during walk cycles, dances or anywhere contact is lost only briefly: every switch pops unless the two chains match exactly at that frame.
- Key the `FK > IK` property itself when you change it, not just the bones.

**Seated poses.** Lower the body with `CTRL_Avatar_UpperBody`, the centre of gravity, which moves the **whole** body. `CTRL_Avatar_Hips` moves only pelvis + legs and stretches the torso. Then decide per leg:

| Feet | Legs |
| --- | --- |
| Both feet on the ground (chair, bench) | Stay **IK**: move `CTRL_IK_Foot.*` to where the feet will rest, then drop the COG: the knees bend on their own and the feet stay planted. Aim the knees with `CTRL_Avatar_Knee.*`. |
| One leg crossed over the other | Only the lifted leg to **FK** (`FK > IK Leg L/R` = `0.0`, then pose `CTRL_FK_Avatar_UpLeg` / `_Leg` / `_Foot` / `_ToeBase`); the grounded one stays IK. |
| Feet off the ground (pond edge, theatre seat, high stool) | Both legs **FK**. |

Whatever the mode, world Z of `Avatar_LeftToeBase` / `Avatar_RightToeBase` must stay **≥ 0** or the avatar sinks through the floor.

## RULE: Touching something (face, prop, other hand) — arm IK, solve the fingertip, measured landmarks

FK angles cannot land a finger on a target reliably. Switch that arm to IK (`FK > IK Arm L/R` = 1), place `CTRL_IK_Avatar_Hand.*` in world space, then iterate the **fingertip** (`Avatar_*HandIndex4`, a deform bone) onto the target by shifting the hand control by the remaining error. The control itself is at the wrist. Helpers: `ik_hand` / `solve_tip` / `nose_world` in the patterns reference.

- **Face targets:** the `Avatar_Head` bone starts **mid-face**, not at the skull base. Build targets from the measured offsets (`{baseDir}/references/avatar-rig.md` → "Face geometry") in the head's *current* rotation.
- **Where `FK > IK Arm` switches, key the FK arm to roughly the IK pose**: the property is interpolated between keys, so an FK arm left hanging at the side swings through the chest while the blend runs.

## RULE: Verify with numbers as well as renders

Renders catch composition; numbers catch clipping. Print world positions of hands, head, feet and any prop reference at **every** keyframe:

- Keep hands **≥ ~0.3 m** from the head centre when a limb passes the head (route a throw over the shoulder outward first). Deliberate face contact is the exception: check the fingertip lands on its target, and keep the rest of the hand and the forearm outside the head.
- Keep hands **≥ ~0.10 m** apart rather than overlapping at the centre line.
- Keep the **face visible** in any default/holding pose: hold objects at upper-chest height with the head tilted down.

Render four angles per keyframe (front three-quarter, straight front, side, top) with Workbench, tiled into one contact sheet. Iterate in a cheap **pose-only stage** first, and only then do the full build with exports.

**Hands need their own check** whenever a clip poses the fingers, because body-scale renders do not reveal fingers folding sideways. Render hand close-ups and decompose each fingertip's offset from its knuckle: a curl keeps **sideways ≈ 0** and the palm component positive; several cm sideways with palm ≤ 0 means the wrong axis. Run the decomposition on the **exported** GLB too. Scripts: `{baseDir}/references/blender-emote-patterns.md` → "Hand and finger check".

## RULE: Stay inside the animation area

World metres, Blender Z-up, measured on the reference objects in `Avatar_File.blend`:

| Reference object | Extent | Meaning |
| --- | --- | --- |
| `Animation_Area_Reference` | 4 × 4 × 4 m box: X, Y ∈ [−2, 2], Z ∈ [0, 4] | **Everything** stays inside for the whole clip: every body part, prop and particle. |
| `Root_Animation_Area` | 2 m diameter cylinder on the origin | The avatar **root / centre of gravity** (`CTRL_Avatar_UpperBody`, i.e. `Avatar_Hips`) travels at most **1 m** forward, back, left or right. Vertically it may rise as far as the box allows (the docs say 4 m; the cylinder mesh in the file is 3 m tall). |
| `Ground_Reference` | plane at Z = 0 | Nothing below it. |

- Within that budget a clip **may carry root translation** (walking forward, slumping sideways, sinking through the floor), and the Explorer plays it back on an `AvatarShape` NPC as well as on the player. It is the only way to move an NPC while a full-body emote plays, since a `Transform`/`Tween` move cancels the emote (**npcs**).
- Legs, arms, head and props may leave the root cylinder as long as they stay inside the box.
- Run `in_area()` (patterns reference) at every keyframe. The Decentraland Tools add-on's **Validate Emote** only *warns* when `CTRL_Avatar_UpperBody` moves more than 1 m from its first frame; it does not check the box.

## RULE: Loops must close; one-shots must land where the scene resumes

- **Looping** clip: make the first and last keyframes **identical** (e.g. frame 1 and frame 121 for a 4 s loop) or the loop pops.
- **A held or idle pose that the scene re-triggers** (an `AvatarShape` NPC plays custom clips once): author 10–15 s of repeated cycles, because each restart blends in from idle and the avatar visibly re-poses (**npcs** → `references/avatar-shape-npcs.md`). Whether the player's own `loop: true` boundary blends the same way is unchecked.
- **One-shot** clip: start *and* end in the resting pose the scene returns to: for a seated game, the seated holding pose; otherwise `Starting_Pose`.

## RULE: Export one clip per file, armature only

1. **Save an editable `.blend`** (meshes included) before stripping, so the user can tweak the actions by hand afterwards.
2. **Name the armature object exactly `Armature`.** Blender renames a second rig `Armature.001`, `.002`, and a clip exported from such a root plays nothing, with no error, on the player and on NPCs (desktop). Delete or rename any other object already named `Armature`, then set `arm.name = 'Armature'` *before* the strip step, which keeps only the object with that exact name.
3. **Strip** every other object (meshes, `WGT_*` widgets, reference planes, `Armature_Prop`, cameras, lights) and remove the `Starting_Pose` action, or the exporter emits two clips.
4. **Export** with `export_def_bones=True` and `export_animation_mode='ACTIVE_ACTIONS'`, which guarantees exactly one animation per file. Full call: `{baseDir}/references/blender-emote-patterns.md`.
5. **Run the GLB verifier** (same file) before handing it over. A duration other than `(last_frame − first_frame) / 30` means the scene FPS wasn't 30.

**Exception, emotes with props:** a clip that carries a prop or bone particles keeps `Armature_Prop` and its meshes and exports two clips (`*_Avatar` + `*_Prop`) with `NLA_TRACKS`: `{baseDir}/references/emote-props.md`.

## Upper-body (masked) animations

A masked emote is the **same** `.glb`, played with `mask: AvatarMask.AM_UPPER_BODY` at trigger time (API, stacking and events: **player-avatar** → `references/emotes.md` → *Emote masks*). It layers only over locomotion: carrying, holding or cheering while the player walks, runs or idles.

- **Animated:** `Avatar_Spine`, `_Spine1`, `_Spine2`, both shoulders/arms/forearms/hands, **all 40 finger bones**, `Avatar_Neck`, `Avatar_Head`.
- **Ignored:** `Avatar_Hips` and both legs (`UpLeg`/`Leg`/`Foot`/`ToeBase`), which keep the locomotion pose. **Hip/root motion in a masked clip has no effect**, so it cannot sit the avatar down.
- **Author the full body anyway.** A plausible lower body makes the same file usable unmasked.
- **A strike plus a lunge** is one masked clip and one `movePlayerTo`, not a full-body clip with baked root motion: the masked emote keeps playing during the move.
- **No lifecycle events:** store each clip's duration alongside its path in scene config, so the scene can time it.
- **Misbehaves only in preview?** Compare it with a masked predefined emote before reworking the clip. Predefined emotes load from asset bundles and use the Mecanim upper-body layer that production scene emotes use, while a raw-GLTF scene emote in preview plays as a Legacy clip. [UNVERIFIED: whether the Explorer's local asset-bundle conversion covers `_emote.glb` files.]

**Seated player:**

- Check `sittingChair1`/`sittingGround1` first: they loop and hold the pose for free. A masked clip cannot run on top of a sitting emote: the avatar stands up.
- Author seated clips **full body** (hips lowered with `CTRL_Avatar_UpperBody`, legs per *Seated poses*) and trigger them unmasked. When the clip ends and no looping seated clip takes over, have the scene replay the sitting emote (`triggerEmote({ predefinedEmote: 'sittingChair1' })` or the chair's own).
- A one-shot that returns to the same seated pose as your looping idle clip chains into it without a pop. Tune the hip drop against the built-in sitting emote's height.
- A holding pose that reads well: hips ≈ 0.6 m, hands at chest height, head tilted toward the hands.
- Have the owner check the arms and hands before shipping: awkward arms on a correct seat pass the numeric checks.

## Props and particles

A clip can carry an animated prop or bone-driven particles, which other players see with the animation; that makes props the main effect of smart-wearable emotes (**smart-wearables**). `triggerSceneEmote` plays no sound. Layout, limits, making a prop follow the body, the export call and gotchas: `{baseDir}/references/emote-props.md`.

## File requirements

| Requirement | Value |
| --- | --- |
| Frame rate | **30 fps** (Blender defaults to 24) |
| Max length | **10 s / 300 frames** |
| Format, max size | `.glb`, **3 MB**. A 1–4 s clip is typically **70–110 KB**. |
| Sampling rate | `1` by default; `2` or `3` to shrink, rarely needed |
| Animation clips per file | **exactly 1** (a prop adds 1 prop clip; sequences unsupported) |
| File contents | deforming skeleton + animation **only**: no mesh, control bones, cameras or lights. **63 nodes** (`Armature` + 62 deform bones), root node named exactly **`Armature`**, **1 skin**, **0 meshes**. A prop adds `Armature_Prop` + its meshes. |
| Channels | **62 each** for translation/rotation/scale, with keys on the **first and last** frame of every bone |
| Start / end pose | both from the idle (`Starting_Pose`), or the scene's resting pose (see the loops RULE) |
| Animation area | root ≤ **1 m** in each horizontal direction; every mesh part and prop inside the **4 × 4 × 4 m** box |
| **Filename** | must end **`_emote.glb`** (case-insensitive) |
| Textures (props) | **embedded in the GLB**. An external texture file never loads for a scene emote: the emote plays nothing, with no error, while the hover prompt and click still work. A build step that externalizes or dedupes textures across GLBs must skip `*_emote.glb`. |

**For an emote uploaded to the Builder** (to sell or equip; a scene emote skips these checks), the validator also measures (publishing steps: **wearables** → *Upload*):

- Clip name: starts with a capital, only letters, digits and `_`, each word capitalised (`Rainbow_Dance`).
- Hips: more than 1 m horizontally from the centre of the area warns, more than 1.5 m is an error. Vertically from the first frame: 1 m warns, 4 m is an error.
- Frame rate outside 25–35 fps warns, and so can a sampling rate of 2 or 3. A looping emote whose last frame differs from the first warns.
- 3 MB includes the thumbnail and audio. A social emote has at most 3 outcomes.

Conventional location: `assets/animations/`. The glTF animation's *name* is irrelevant to the runtime (prop clips excepted); the file path is the identifier.

**Exporting by hand** in Blender's glTF exporter: **Include > Limit to > Visible Objects**, **Data > Armature > Export Deformation Bones Only**, **Animation > Sampling Animations**. The Decentraland Tools add-on's **Validate Emote** operator checks most of this table (30 fps, ≤ 300 frames, exactly one armature action, first/last-frame keys on deform channels) before it will export.

## Testing in the scene

Use a row of clickable cubes, one per clip, plus a **Stop** cube and a **mask toggle** cube, with a generous `maxDistance` so they stay clickable from a chair:

```typescript
pointerEventsSystem.onPointerDown(
	{ entity: cube, opts: { button: InputAction.IA_POINTER, hoverText: label, maxDistance } },
	() => void triggerSceneEmote({ src, loop: false, mask: upperBody ? AvatarMask.AM_UPPER_BODY : undefined })
)
```

Gate the harness behind a config flag and remove it before publishing.

**The Explorer MCP's `trigger_emote` only plays URN/base emotes, not scene files**: use in-scene triggers (**unity-explorer-mcp** for driving the client around them).

Official docs: [creating emotes](https://docs.decentraland.org/creator/wearables-and-emotes/emotes/creating-emotes/) · [props and sounds](https://docs.decentraland.org/creator/wearables-and-emotes/emotes/props-and-sounds/) · [particles in emotes](https://docs.decentraland.org/creator/wearables-and-emotes/emotes/particles-in-emotes/)
