# Install and bake

## Choose and copy a kit

- **navcat** is the JavaScript-first route for a few NPCs, baked levels or a headless server.
  An existing working navcat integration can stay in place if its API and runtime cover the
  selected recipe. Add only the missing movement or geometry behavior.
- **Patched Detour** is the Lab's Recast/Detour build with filtered wall/portal queries
  and sliced path search. Use it for an existing Recast pipeline or those features.
  Keep the matching `detour-wasm.mjs`
  with embedded WASM beside `runtime.mjs`, its declarations and types. Use the same
  factory when baking. Verify startup in the actual deployment target. [Patched queries](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/creator/detour/README.md#patched-detour-queries)
- Godot NavigationServer3D and the Rust landmass library appear in native comparisons or
  as recorded paths replayed in the lab. Read the
  [backend and port status](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/future-work.md#what-runs-today-and-what-to-port)
  before offering them as SDK7 runtime options.

[Copy-kit entry point](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/README.md#choose-and-copy-a-navigation-kit)
· [navcat files](https://github.com/decentraland/sdk7-test-scenes/tree/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/creator/navcat)
· [Detour files](https://github.com/decentraland/sdk7-test-scenes/tree/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/creator/detour)

The Lab's `main` links are for browsing current recipes and may be ahead of the linked
copy-kit snapshot. Before applying a recipe, check its APIs and commands at your chosen
commit. If it needs newer code, review and adopt the matching kit and tools together.

1. Use the linked snapshot for the copy, or inspect a newer Lab revision and resolve it to
   a commit before copying. Record the chosen commit with the kit's `SOURCE.json`. Inspect
   the README, source manifest and licenses there. Copy `src/navmesh/` into the scene beside
   existing code. Keep one kit for the initial integration. Use that same commit for
   `bake.mjs`, `measure.mjs` and any other copied tools or GLB starter assets.
2. In a disposable SDK7 preview, import `startNavigationExample` from the copied
   `navmesh/examples/starter` and call it in `main()`. The fixed-coordinate fixture adds
   colliders, so use an empty test area if running it inside an existing scene and keep its
   returned cleanup function. Check upper-floor arrival and isolated-platform refusal in
   the target Explorer. For a GLB smoke test, copy `models/navmesh-example/` from the kit
   to the scene root, with `models/` alongside `src/`. Then call `startGlbNavigationExample`
   from `navmesh/examples/glb-starter`.
3. Replace the starter with the real scene integration. Open one prepared mesh per level/revision,
   reuse the route-query objects as shown in the chosen kit and dispose superseded resources
   after outstanding work retires. Confirm the receiving scene builds and runs without a sibling
   checkout, local file paths or dev-only WASM flags. The example moves a sphere directly
   along the route. Verify actual body clearance and support with your chosen controller.

The copy kits expose prepared-mesh operations such as `openNavigation`, `route` and `dispose`.
For crowd steering, dynamic updates, off-mesh actions and SDK physics checks, inspect
the recipe source at your chosen commit before copying it.
For offline baking use Node 24. Run `node` commands from the kit's `tools/` beside its `src/`
and, for the bundled GLB example, `models/`. The tools can stay in a separate bake folder;
copy or regenerate the resulting mesh data for the SDK7 runtime in the receiving scene.
[navcat bake commands](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/creator/navcat/tools/README.md)
· [Detour bake commands](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/creator/detour/tools/README.md)

## Bake the physical level

Use collision triangles or authored proxies in scene coordinates. Select the meshes NPCs actually
stand on or collide with. Decorative meshes can create phantom floors or close a valid corridor.
The [GLB collision mask recipe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-glb-masks)
checks SDK masks separately from the extractor's mesh selection.

The offline GLB extractor applies the transforms inside the GLB. For the standard copy-kit
bake, place the level inside the GLB hierarchy and mount its SDK entity at scene origin
with an identity transform and no transformed parent. If the level is placed by SDK code,
compose the entity and its parents into one scene-local placement matrix and apply it once
to the extracted model-local triangles before baking. Reverse
triangle winding if that matrix has a negative determinant. Test one reflection and two nested
reflections. For known GLBs placed by a layout generator, follow [Changing levels](changing-levels.md)
so visual and bake placement stay in sync. [Mirrored ramp](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-mirrored-glb)

Set agent radius, height, maximum step and slope from the actual NPC controller. Debug the
tightest intended doorway before widening or removing colliders. Voxel size and radius erosion
together can remove a doorway that the body fits through. Voxel rounding can also make baked
clearance differ from movement clearance. Test one pass just inside and one just outside the
threshold, plus a stacked landing where projection could choose the deck below.

Keep the bake reproducible. Record effective bake settings, collider geometry and transforms,
agent profile and link definitions. Fingerprint those inputs together so a mesh kept under
the same file name becomes stale after a physical edit or placement change. A material-only
edit with identical collision geometry can reuse the bake. [Bake freshness control](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-bake-freshness)
· [Box blockout for server collision](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/blockout-navigation.md)
