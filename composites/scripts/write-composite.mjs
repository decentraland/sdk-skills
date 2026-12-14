#!/usr/bin/env node
// Merge a static layout into a scene's assets/scene/main.composite (Node >= 18, no dependencies).
// Fallback route only: through the Creator Hub MCP when it is available (composites SKILL.md → Gate).
//
// Usage (from the scene root, with the scene CLOSED in the Creator Hub):
//   node write-composite.mjs <layout.json | layout.mjs> [--scene DIR] [--update] [--dry-run] [--scene-closed]
//
//   --update        rewrite Transform, model/shape, collider and colour of entries whose name already exists
//                   (default: leave them as they are, so moves the creator made in the Hub survive a re-run)
//   --dry-run       print what would change, write nothing
//   --scene-closed  the user confirmed this scene is closed in the Creator Hub; needed while the Hub app is
//                   running, because under the Babylon renderer its data layer has no process of its own
//
// Layout: a JSON array, or an .mjs module whose default export is the array (or a function returning it).
// Entries are created in order, so a parent comes before its children.
//   { name: 'Lanterns', group: true }                                  empty parent, collapsed in the entity tree
//   { name: 'Lantern_01', model: 'assets/Models/lantern.glb', position: [4, 0, 6], rotation: [0, 90, 0],
//     parent: 'Lanterns' }                                             collider: { visible, invisible } masks
//                                                                      (default 0 / 3), true (default) or false (0 / 0)
//   { name: 'Wall_N', shape: 'box', position: [8, 1.5, 15.9], scale: [16, 3, 0.2], color: '#6b6b6b' }
//                                                                      collider: mask (integer >= 0), true (3) or false
// position [x, y, z] or {x, y, z}; rotation Euler degrees [x, y, z] (as Quaternion.fromEulerDegrees) or a
// quaternion {x, y, z, w}; scale [x, y, z], {x, y, z} or one number; parent: a name from this layout or one
// already in the composite.
//
// What it writes: core::Transform, core-schema::Name, core::GltfContainer or core::MeshRenderer (+ core::MeshCollider,
// core::Material when given). If the file is in edit mode (has inspector::Nodes), every new entity is registered
// in inspector::Nodes under its parent and gets an inspector::TransformConfig entry. New ids start above the
// highest id in the file. entity-names.ts is left for the Creator Hub to regenerate when the scene is next opened.
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync, realpathSync, renameSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const NAME_SCHEMA = {
  type: 'object',
  properties: { value: { type: 'string', serializationType: 'utf8-string' } },
  serializationType: 'map'
}
const SHAPES = ['box', 'plane', 'cylinder', 'sphere']
const RENDER = ['core::GltfContainer', 'core::MeshRenderer', 'core::MeshCollider', 'core::Material']

export function eulerToQuaternion([x, y, z]) {
  // Same formula as @dcl/ecs-math Quaternion.fromEulerDegrees (yaw = y, pitch = x, roll = z).
  const r = Math.PI / 360
  const [c1, s1] = [Math.cos(x * r), Math.sin(x * r)]
  const [c2, s2] = [Math.cos(y * r), Math.sin(y * r)]
  const [c3, s3] = [Math.cos(z * r), Math.sin(z * r)]
  return {
    x: c2 * s1 * c3 + s2 * c1 * s3,
    y: s2 * c1 * c3 - c2 * s1 * s3,
    z: c2 * c1 * s3 - s2 * s1 * c3,
    w: c2 * c1 * c3 + s2 * s1 * s3
  }
}

function vec(v, fallback, what) {
  if (v === undefined) return fallback
  if (typeof v === 'number') return { x: v, y: v, z: v }
  if (Array.isArray(v) && v.length === 3) return { x: v[0], y: v[1], z: v[2] }
  if (v && typeof v === 'object' && ['x', 'y', 'z'].every((k) => typeof v[k] === 'number')) return { x: v.x, y: v.y, z: v.z }
  throw new Error(`${what}: expected [x, y, z] or {x, y, z}`)
}

function quat(v, what) {
  if (v === undefined) return { x: 0, y: 0, z: 0, w: 1 }
  if (Array.isArray(v) && v.length === 3) return eulerToQuaternion(v)
  if (v && typeof v === 'object' && ['x', 'y', 'z', 'w'].every((k) => typeof v[k] === 'number')) return { x: v.x, y: v.y, z: v.z, w: v.w }
  throw new Error(`${what}: expected Euler degrees [x, y, z] or a quaternion {x, y, z, w}`)
}

function hexColor(hex, what) {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex)
  if (!m) throw new Error(`${what}: color must be '#rrggbb'`)
  const [r, g, b] = m.slice(1).map((h) => parseInt(h, 16) / 255)
  return { r, g, b, a: 1 }
}

function mask(v, what) {
  if (!Number.isInteger(v) || v < 0 || v > 0xffffffff) throw new Error(`${what}: a collision mask is an integer >= 0 (1 pointer, 2 physics, 3 both)`)
  return v
}

/** The entry's collider, validated: { visible, invisible } for a model, a mask or null (none) for a shape. */
function colliderOf(e, what) {
  const c = e.collider
  if (!e.model && !e.shape) {
    if (c !== undefined) throw new Error(`${what}: collider needs a model or a shape`)
    return null
  }
  if (e.model) {
    if (c === undefined || c === true) return { visible: 0, invisible: 3 }
    if (c === false) return { visible: 0, invisible: 0 }
    if (c && typeof c === 'object' && !Array.isArray(c) && Object.keys(c).every((k) => k === 'visible' || k === 'invisible')) {
      return {
        visible: c.visible === undefined ? 0 : mask(c.visible, `${what} collider.visible`),
        invisible: c.invisible === undefined ? 3 : mask(c.invisible, `${what} collider.invisible`)
      }
    }
    throw new Error(`${what}: a model's collider is { visible, invisible } masks, true (default) or false`)
  }
  if (c === undefined || c === true) return 3
  if (c === false) return null
  if (typeof c === 'number') return mask(c, `${what} collider`)
  throw new Error(`${what}: a shape's collider is a mask number, true (3) or false`)
}

function componentData(composite, name, jsonSchema) {
  let c = composite.components.find((x) => x.name === name)
  if (!c) {
    c = jsonSchema ? { name, jsonSchema, data: {} } : { name, data: {} }
    composite.components.push(c)
  }
  return c.data
}

function entityIds(composite) {
  const ids = new Set()
  for (const c of composite.components) {
    for (const key of Object.keys(c.data || {})) ids.add(Number(key))
    if (c.name === 'inspector::Nodes') for (const n of c.data?.['0']?.json?.value || []) ids.add(n.entity)
  }
  return ids
}

/** Merges `layout` into `composite` in place. Returns { created, updated, skipped } entity names. */
export function mergeLayout(composite, layout, { update = false } = {}) {
  if (composite.version !== 1 || !Array.isArray(composite.components)) throw new Error('not a version 1 composite')
  if (!Array.isArray(layout)) throw new Error('layout must be an array of entries')
  const editMode = composite.components.some((c) => c.name.startsWith('inspector::') || c.name === 'composite::root')
  const nodesComponent = composite.components.find((c) => c.name === 'inspector::Nodes')
  const nodes = nodesComponent?.data?.['0']?.json?.value
  if (editMode && !nodes) throw new Error('edit-mode composite without inspector::Nodes: open and save the scene in the Creator Hub once')

  const names = componentData(composite, 'core-schema::Name', NAME_SCHEMA)
  const transforms = componentData(composite, 'core::Transform')
  const byName = new Map()
  for (const [id, v] of Object.entries(names)) {
    const n = v.json?.value
    byName.set(n, byName.has(n) ? null : Number(id)) // null = ambiguous: two entities share the name
  }
  let nextId = Math.max(511, ...entityIds(composite)) + 1
  const seen = new Set()
  const result = { created: [], updated: [], skipped: [] }

  for (const [i, e] of layout.entries()) {
    const what = `entry ${i} (${e?.name ?? 'no name'})`
    if (!e || typeof e.name !== 'string' || !e.name) throw new Error(`${what}: name is required`)
    if (seen.has(e.name)) throw new Error(`${what}: name used twice in the layout`)
    seen.add(e.name)
    if (e.model && e.shape) throw new Error(`${what}: give model or shape, not both`)
    if (e.shape && !SHAPES.includes(e.shape)) throw new Error(`${what}: shape must be one of ${SHAPES.join(', ')}`)
    if (e.color && !e.shape) throw new Error(`${what}: color applies to shapes only`)
    const collider = colliderOf(e, what)
    const existing = byName.get(e.name)
    if (existing === null) throw new Error(`${what}: the composite has several entities named "${e.name}"; rename them in the Creator Hub first`)
    if (existing !== undefined && !update) {
      result.skipped.push(e.name)
      continue
    }
    let parent = 0
    if (e.parent !== undefined) {
      parent = byName.get(e.parent)
      if (parent === undefined || parent === null) throw new Error(`${what}: parent "${e.parent}" is not an earlier entry or a unique name in the composite`)
    }
    if (existing !== undefined) {
      // --update can move an entity: refuse a parent that is the entity itself or one of its descendants.
      for (let p = parent, hops = 0; p; p = transforms[String(p)]?.json?.parent ?? 0) {
        if (p === existing || ++hops > 100000) throw new Error(`${what}: parent "${e.parent}" is "${e.name}" itself or inside it, which would make a parent loop`)
      }
    }
    const id = existing ?? nextId++
    const key = String(id)
    const previousParent = transforms[key]?.json?.parent ?? 0

    transforms[key] = {
      json: {
        position: vec(e.position, { x: 0, y: 0, z: 0 }, `${what} position`),
        scale: vec(e.scale, { x: 1, y: 1, z: 1 }, `${what} scale`),
        rotation: quat(e.rotation, `${what} rotation`),
        parent
      }
    }
    names[key] = { json: { value: e.name } }
    if (existing !== undefined) {
      // --update: the entry owns the entity's look, so drop render components it no longer has.
      for (const c of composite.components) if (RENDER.includes(c.name)) delete c.data[key]
    }
    if (e.model) {
      componentData(composite, 'core::GltfContainer')[key] = {
        json: { src: e.model, visibleMeshesCollisionMask: collider.visible, invisibleMeshesCollisionMask: collider.invisible }
      }
    } else if (e.shape) {
      const params = { box: { uvs: [] }, plane: { uvs: [] }, cylinder: { radiusTop: 0.5, radiusBottom: 0.5 }, sphere: {} }[e.shape]
      componentData(composite, 'core::MeshRenderer')[key] = { json: { mesh: { $case: e.shape, [e.shape]: params } } }
      if (collider !== null) {
        const colliderParams = e.shape === 'cylinder' ? { radiusTop: 0.5, radiusBottom: 0.5 } : {}
        componentData(composite, 'core::MeshCollider')[key] = {
          json: { collisionMask: collider, mesh: { $case: e.shape, [e.shape]: colliderParams } }
        }
      }
      if (e.color) {
        componentData(composite, 'core::Material')[key] = {
          json: { material: { $case: 'pbr', pbr: { albedoColor: hexColor(e.color, what) } } }
        }
      }
    }

    if (nodes) {
      let node = nodes.find((n) => n.entity === id)
      if (!node) {
        node = e.group ? { entity: id, open: false, children: [] } : { entity: id, children: [] }
        nodes.push(node)
      }
      if (existing !== undefined && previousParent !== parent) {
        const old = nodes.find((n) => n.entity === previousParent)
        if (old) old.children = old.children.filter((c) => c !== id)
      }
      const parentNode = nodes.find((n) => n.entity === parent)
      if (!parentNode) throw new Error(`${what}: parent entity ${parent} has no inspector::Nodes entry`)
      if (!parentNode.children.includes(id)) parentNode.children.push(id)
      const config = composite.components.find((c) => c.name === 'inspector::TransformConfig')
      if (config && !config.data[key]) config.data[key] = { json: {} }
    }
    byName.set(e.name, id)
    result[existing === undefined ? 'created' : 'updated'].push(e.name)
  }
  return result
}

/** Signs that the scene may be open in the Creator Hub, from the process list. */
export function hubSigns(processList) {
  const lines = processList.split(/\r?\n/).filter((l) => !l.includes('write-composite'))
  return {
    dataLayer: lines.some((l) => /sdk-commands.*\bstart\b.*--data-layer/.test(l)),
    hubRunning: lines.some((l) => /Decentraland[ -]Creator[ -]Hub/i.test(l))
  }
}

function processList() {
  if (process.platform === 'win32') {
    return execFileSync('powershell', ['-NoProfile', '-Command', 'Get-CimInstance Win32_Process | ForEach-Object { $_.CommandLine }'], { encoding: 'utf8' })
  }
  return execFileSync('ps', ['-A', '-o', 'args='], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 })
}

async function main(argv) {
  const flags = new Set(argv.filter((a) => a.startsWith('--') && a !== '--scene'))
  const sceneAt = argv.indexOf('--scene')
  const sceneDir = resolve(sceneAt >= 0 ? argv[sceneAt + 1] : '.')
  const layoutPath = argv.find((a, i) => !a.startsWith('--') && argv[i - 1] !== '--scene')
  if (!layoutPath) throw new Error('usage: write-composite.mjs <layout.json | layout.mjs> [--scene DIR] [--update] [--dry-run] [--scene-closed]')
  if (!existsSync(resolve(sceneDir, 'scene.json'))) throw new Error(`${sceneDir} has no scene.json`)

  let signs
  try {
    signs = hubSigns(processList())
  } catch {
    signs = { dataLayer: false, hubRunning: true } // cannot tell: ask for the confirmation flag
  }
  if (signs.dataLayer) {
    throw new Error('A Creator Hub scene is open (an `sdk-commands start --data-layer` process is running). Its autosave would overwrite this write. Ask the user to close the scene in the Creator Hub (back to the scene list), or use the Creator Hub MCP instead.')
  }
  if (signs.hubRunning && !flags.has('--scene-closed') && !flags.has('--dry-run')) {
    throw new Error('The Creator Hub is running. Ask the user to confirm this scene is closed in it (back to the scene list), then re-run with --scene-closed. Better still: use the Creator Hub MCP.')
  }

  const layoutFile = resolve(layoutPath)
  let layout
  if (/\.m?js$/.test(layoutFile)) {
    const mod = await import(pathToFileURL(layoutFile).href)
    layout = typeof mod.default === 'function' ? await mod.default() : mod.default
  } else {
    layout = JSON.parse(readFileSync(layoutFile, 'utf8'))
  }

  const compositePath = resolve(sceneDir, 'assets', 'scene', 'main.composite')
  const before = existsSync(compositePath) ? readFileSync(compositePath, 'utf8') : null
  const composite = before === null ? { version: 1, components: [] } : JSON.parse(before)
  const result = mergeLayout(composite, layout, { update: flags.has('--update') })
  const after = JSON.stringify(composite, null, 2) + (before?.endsWith('\n') ? '\n' : '')

  console.log(`created ${result.created.length}, updated ${result.updated.length}, skipped ${result.skipped.length} (name already in the composite${flags.has('--update') ? '' : '; --update rewrites them'})`)
  if (after === before) return console.log('main.composite unchanged')
  if (flags.has('--dry-run')) return console.log('dry run: nothing written')
  writeFileSync(compositePath + '.tmp', after)
  renameSync(compositePath + '.tmp', compositePath)
  console.log(`wrote ${compositePath}. Build to check it, then reopen the scene in the Creator Hub (it regenerates entity-names.ts).`)
}

// realpath both sides: installed skills are often symlinks, and Node runs the resolved file.
if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  main(process.argv.slice(2)).catch((err) => {
    console.error(`write-composite: ${err.message}`)
    process.exit(1)
  })
}
