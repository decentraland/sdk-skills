# Creator Hub terrain tool

Read this when a scene edited in the Creator Hub needs natural ground (hills, a valley, an island, a pond, a forest floor), or when a scene has an `assets/terrain/` folder or a `Terrain` entity. The creator drives the tool in the editor; no MCP tool does.

## When to suggest it

Suggest it before a Blender ground mesh or ground generated in code. Blender stays the route for caves, overhangs, cliffs with undersides and architecture: the tool shapes one height per point, from 0 up, plus holes.

Turn it on: **Settings → Experimental → Terrain tool** (off by default; open scenes reload). A **Terrain** button appears in the editor toolbar. It works while the scene is stopped.

What it offers: presets (Flat, Rolling hills, Valley with pond, Island), sculpting (raise, lower, smooth, flatten, ramp, stamp, holes), up to 8 painted texture layers, scattering of up to 16 static models, grass, water, biome styles, and heightmap import and export.

## What it leaves in the scene

The result is ordinary composite entities that need neither the tool nor code to run. Never recreate them in `src/`. `x,y` in their names is the parcel's coordinates as in `scene.json`, not an index from the base.

| Entity (locked, under `Terrain`) | One per | Collision |
|---|---|---|
| `Terrain x,y` (ground) | parcel | Walkable, clickable |
| `<model name> x,y` (scatter) | parcel and model | None: players walk through |
| `Grass x,y` | parcel with grass | None |
| `Water <id>` | body of water | None |

A tree or rock that must block the player is a separate entity with its own collider, not scatter.

| Files | Role |
|---|---|
| `assets/terrain/terrain.json`, `assets/terrain/src/` | Editable source. Commit both: without them the ground still renders but cannot be edited correctly. |
| `assets/terrain/chunks/` | Baked GLBs and textures the scene loads. Rewritten on every edit. |

- **Never edit, rename or compress these files by hand.** The next edit in the tool overwrites the change, and the tool finds its entities by file path.
- **Chunk file names change on every edit.** Code that needs a piece looks it up by entity name (`Terrain 12,-34`), never by path.
- `assets/terrain/src` stays out of the upload through `.dclignore`; the Hub adds the line when publishing, a CLI deploy needs it added by hand (**deploy-scene** → *.dclignore*). `chunks/` must deploy.
- The Hub's **Remove Unused Assets** keeps `terrain.json`, `src/` and every file `terrain.json` names (scatter models included) while the scene shows its terrain. Terrain files it still lists then, such as old chunks, are leftovers and can go. If no entity shows the terrain, it lists all of them: leave them unticked if the creator may want the terrain back.

## Placing things on it

Items the creator drops or drags freely in the editor land on the ground. Entities placed through the MCP, the composite or code do not: at `y: 0` they can be buried. Raycast down with `ColliderLayer.CL_PHYSICS` in a running preview (**add-interactivity**) to read the height, under several points for a wide model, or ask the creator to drag the item.

After parcels are added or removed, the terrain panel offers **Fit to the parcels**. Don't use it after moving the scene to other coordinates: source files are named by absolute parcel (`src/<x>_<y>.bin`), so parcels with no file of their own come back flat. **Remove terrain** is in the tool's settings. By default creating terrain removes the scene's default ground.

## Cost

- One entity per parcel, plus one per parcel for each scattered model, one per parcel with grass, and one per body of water. Each texture layer in use adds a material and a texture.
- The panel shows triangles against 10,000 per parcel, as a guide that blocks nothing. To lower them: **Mesh detail** from Exact to Balanced (default) or Light, then the grass budget (1,000 triangles per parcel by default), then scatter density. Every scattered copy costs its full triangles.
- For a mobile scene, keep grass and scatter low and check **optimize-scene** → *Mobile Scene Limits*.

## Check the colours in the Explorer

The tint brush, colour variation, per-layer or ground-matched grass colour and a water body's depth colours are stored as vertex colours, which the Unity Explorer and the mobile app do not draw on scene models (SKILL.md → *Model Best Practices*). The editor can therefore show colours players will not see; water with depth colours could turn white. [UNVERIFIED in-world for terrain.] Judge the ground in an Explorer preview (**Play**), and take colour from the painted layers' textures when it must be certain.
