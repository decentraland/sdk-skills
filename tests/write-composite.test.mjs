// Tests for composites/scripts/write-composite.mjs. Run with: node --test tests/*.test.mjs
import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import { eulerToQuaternion, hubSigns, mergeLayout } from '../composites/scripts/write-composite.mjs'

// The shape the Creator Hub saves: inspector components present, entities 1 and 2 as their own tree roots.
function editModeComposite() {
  return {
    version: 1,
    components: [
      { name: 'core::Transform', jsonSchema: {}, data: { 512: { json: { position: { x: 8, y: 0, z: 8 }, scale: { x: 1, y: 1, z: 1 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, parent: 0 } } } },
      { name: 'core-schema::Name', jsonSchema: {}, data: { 512: { json: { value: 'Table' } } } },
      { name: 'core::GltfContainer', jsonSchema: {}, data: { 512: { json: { src: 'assets/Models/table.glb', visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 3 } } } },
      { name: 'core::PointerEvents', jsonSchema: {}, data: { 530: { json: { pointerEvents: [] } } } },
      {
        name: 'inspector::Nodes',
        jsonSchema: {},
        data: { 0: { json: { value: [{ entity: 0, open: true, children: [512] }, { entity: 1, children: [] }, { entity: 2, children: [] }, { entity: 512, children: [] }] } } }
      },
      { name: 'inspector::TransformConfig', jsonSchema: {}, data: { 512: { json: {} } } }
    ]
  }
}

const LAYOUT = [
  { name: 'Lanterns', group: true },
  { name: 'Lantern 1', model: 'assets/Models/lantern.glb', position: [4, 0, 6], rotation: [0, 90, 0], parent: 'Lanterns' },
  { name: 'Wall N', shape: 'box', position: [8, 1.5, 15.9], scale: [16, 3, 0.2], color: '#808080', collider: 2 },
  { name: 'Cup', shape: 'sphere', position: [0, 1, 0], scale: 0.2, parent: 'Table', collider: false }
]

const data = (c, name) => c.components.find((x) => x.name === name)?.data
const nodes = (c) => data(c, 'inspector::Nodes')[0].json.value
const node = (c, id) => nodes(c).find((n) => n.entity === id)

describe('mergeLayout in edit mode', () => {
  it('allocates ids above the highest id in any component and registers them in inspector::Nodes', () => {
    const c = editModeComposite()
    const result = mergeLayout(c, LAYOUT)
    assert.deepEqual(result.created, ['Lanterns', 'Lantern 1', 'Wall N', 'Cup'])
    // 530 only appears on PointerEvents, so the first new id is 531.
    assert.deepEqual(Object.keys(data(c, 'core::Transform')), ['512', '531', '532', '533', '534'])
    assert.deepEqual(node(c, 0).children, [512, 531, 533])
    assert.deepEqual(node(c, 531), { entity: 531, open: false, children: [532] })
    assert.deepEqual(node(c, 512).children, [534])
    for (const id of ['531', '532', '533', '534']) assert.deepEqual(data(c, 'inspector::TransformConfig')[id], { json: {} })
    assert.equal(data(c, 'core::Transform')[532].json.parent, 531)
    assert.equal(data(c, 'core::GltfContainer')[532].json.invisibleMeshesCollisionMask, 3)
    assert.deepEqual(data(c, 'core::MeshRenderer')[533].json.mesh, { $case: 'box', box: { uvs: [] } })
    assert.equal(data(c, 'core::MeshCollider')[533].json.collisionMask, 2)
    assert.equal(data(c, 'core::MeshCollider')[534], undefined)
    assert.deepEqual(data(c, 'core::Transform')[534].json.scale, { x: 0.2, y: 0.2, z: 0.2 })
    // Entities 1 and 2 stay tree roots.
    assert.ok(nodes(c).every((n) => !n.children.includes(1) && !n.children.includes(2)))
  })

  it('changes nothing on a re-run, with or without --update', () => {
    const c = editModeComposite()
    mergeLayout(c, LAYOUT)
    const once = JSON.stringify(c)
    assert.deepEqual(mergeLayout(c, LAYOUT).skipped, LAYOUT.map((e) => e.name))
    assert.equal(JSON.stringify(c), once)
    mergeLayout(c, LAYOUT, { update: true })
    assert.equal(JSON.stringify(c), once)
  })

  it('--update moves a re-parented entity between children lists and swaps its render components', () => {
    const c = editModeComposite()
    mergeLayout(c, LAYOUT)
    mergeLayout(c, [{ name: 'Cup', model: 'assets/Models/cup.glb' }], { update: true })
    assert.deepEqual(node(c, 512).children, [])
    assert.ok(node(c, 0).children.includes(534))
    assert.equal(data(c, 'core::MeshRenderer')[534], undefined)
    assert.equal(data(c, 'core::GltfContainer')[534].json.src, 'assets/Models/cup.glb')
  })

  it('--update refuses a parent that would make a loop', () => {
    const c = editModeComposite()
    mergeLayout(c, LAYOUT) // Lanterns (531) holds Lantern 1 (532)
    const before = JSON.stringify(data(c, 'core::Transform'))
    assert.throws(() => mergeLayout(c, [{ name: 'Lanterns', group: true, parent: 'Lantern 1' }], { update: true }), /parent loop/)
    assert.throws(() => mergeLayout(c, [{ name: 'Lanterns', group: true, parent: 'Lanterns' }], { update: true }), /parent loop/)
    assert.equal(JSON.stringify(data(c, 'core::Transform')), before)
  })

  it('validates collider for models and shapes', () => {
    const c = editModeComposite()
    mergeLayout(c, [
      { name: 'Ghost', model: 'assets/Models/ghost.glb', collider: false },
      { name: 'Solid', model: 'assets/Models/rock.glb', collider: { visible: 3 } },
      { name: 'Step', shape: 'box', collider: true }
    ])
    const gltf = data(c, 'core::GltfContainer')
    assert.deepEqual([gltf[531].json.visibleMeshesCollisionMask, gltf[531].json.invisibleMeshesCollisionMask], [0, 0])
    assert.deepEqual([gltf[532].json.visibleMeshesCollisionMask, gltf[532].json.invisibleMeshesCollisionMask], [3, 3])
    assert.equal(data(c, 'core::MeshCollider')[533].json.collisionMask, 3)
    for (const bad of [
      { name: 'A', model: 'assets/Models/a.glb', collider: 2 },
      { name: 'B', model: 'assets/Models/b.glb', collider: { visible: -1 } },
      { name: 'C', model: 'assets/Models/c.glb', collider: { solid: true } },
      { name: 'D', shape: 'box', collider: { visible: 3 } },
      { name: 'E', shape: 'box', collider: 1.5 },
      { name: 'F', shape: 'box', collider: 'yes' },
      { name: 'G', group: true, collider: 3 }
    ]) {
      assert.throws(() => mergeLayout(editModeComposite(), [bad]), /collider|collision mask/, bad.name)
    }
  })

  it('rejects an unknown parent, a repeated name and an ambiguous existing name', () => {
    assert.throws(() => mergeLayout(editModeComposite(), [{ name: 'A', parent: 'Nope' }]), /parent "Nope"/)
    assert.throws(() => mergeLayout(editModeComposite(), [{ name: 'A' }, { name: 'A' }]), /used twice/)
    const c = editModeComposite()
    data(c, 'core-schema::Name')[530] = { json: { value: 'Table' } }
    assert.throws(() => mergeLayout(c, [{ name: 'Table', shape: 'box' }], { update: true }), /several entities named/)
  })
})

describe('mergeLayout on a fresh composite', () => {
  it('writes no inspector components and no jsonSchema on core components', () => {
    const c = { version: 1, components: [] }
    mergeLayout(c, LAYOUT.filter((e) => e.parent !== 'Table'))
    assert.ok(c.components.every((x) => !x.name.startsWith('inspector::')))
    assert.ok(c.components.filter((x) => x.name.startsWith('core::')).every((x) => !('jsonSchema' in x)))
    assert.ok(data(c, 'core-schema::Name') && c.components.find((x) => x.name === 'core-schema::Name').jsonSchema)
    assert.deepEqual(Object.keys(data(c, 'core::Transform')), ['512', '513', '514'])
  })
})

describe('helpers', () => {
  it('converts Euler degrees like Quaternion.fromEulerDegrees', () => {
    const q = eulerToQuaternion([0, 90, 0])
    assert.ok(Math.abs(q.y - Math.SQRT1_2) < 1e-12 && Math.abs(q.w - Math.SQRT1_2) < 1e-12 && q.x === 0 && q.z === 0)
  })

  it('spots the Creator Hub data layer and the app in a process list', () => {
    const list = [
      '/usr/bin/node /s/node_modules/@dcl/sdk-commands/dist/index.js start --port 52100 --no-browser --no-client --data-layer',
      'node write-composite.mjs layout.json'
    ].join('\n')
    assert.deepEqual(hubSigns(list), { dataLayer: true, hubRunning: false })
    assert.deepEqual(hubSigns('/Applications/Decentraland Creator Hub.app/Contents/MacOS/Decentraland Creator Hub'), { dataLayer: false, hubRunning: true })
    assert.deepEqual(hubSigns('node /s/node_modules/.bin/sdk-commands start --port 8000'), { dataLayer: false, hubRunning: false })
  })
})
