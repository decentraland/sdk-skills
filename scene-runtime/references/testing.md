# Scene tests (`@dcl/sdk/testing`, and game rules in Node)

Companion to **scene-runtime** → *Testing Framework*.

Scenes can ship unit tests using `@dcl/sdk/testing`. Tests are generators — yielding pauses until the next frame so you can observe engine state across ticks.

```typescript
import { test } from "@dcl/sdk/testing";
import {
  assertComponentValue,
  assertEquals,
} from "@dcl/sdk/testing/assert";
import { engine, Transform, MeshRenderer } from "@dcl/sdk/ecs";
import { Vector3, Quaternion } from "@dcl/sdk/math";

test("transform is applied after one frame", function* () {
  const entity = engine.addEntity();
  Transform.create(entity, { position: Vector3.One() });

  // Let the engine run for a frame before asserting
  yield;

  assertComponentValue(entity, Transform, {
    position: Vector3.One(),
    scale: Vector3.One(),
    rotation: Quaternion.Identity(),
    parent: 0 as any,
  });
});

test("five meshes are present", function* () {
  yield;
  assertEquals(1 + 1, 2, "basic math");
  // No count assertion exists — count via getEntitiesWith + Array.from
  assertEquals(
    Array.from(engine.getEntitiesWith(MeshRenderer)).length,
    5,
    "should have 5 meshes"
  );
});
```

**Available assertions** (`@dcl/sdk/testing/assert`) — exactly these four:

- `assertEquals(actual, expected, message?)` — deep-equals check
- `assert(condition, message?)` — truthiness check
- `assertComponentValue(entity, Component, expected)` — full component value comparison
- `deepCloseTo(actual, expected, options?)` — deep numeric comparison with tolerance (for floats)

There is NO count assertion — count entities with `assertEquals(Array.from(engine.getEntitiesWith(Comp)).length, n)`.

**Running tests**: there is no CLI test command (`npx @dcl/sdk-commands test` does not exist). Tests execute only when the hosting runtime exposes the `~system/Testing` module — CI test runners or test-enabled explorers. In a normal preview the test runner is a no-op that just logs, and it's guarded behind DEBUG in production builds. Tests run inside the same QuickJS runtime as the scene, so the same restrictions apply (no Node.js APIs, use SDK timers, etc.).

## Game rules tested in Node

`@dcl/sdk/testing` needs a test-enabled runtime. Scoring, rounds, economy, lap rules and late-join state can run in plain Node with any test runner (`node:test`, vitest, jest), on every save and in CI, without opening a preview (eight of 25 Creator Fund scenes built this themselves, 2026-12).

- **Keep each rule in a module that imports nothing from `@dcl/sdk`**: pure functions whose tables and clock come in as arguments. The scene and the server import the same module, so the test exercises the code that ships, and the same module can feed an offline balance simulator.
- **Bundle or transpile it for Node** (esbuild, `tsx`, or `ts.transpileModule`). When a test needs the ECS, `@dcl/ecs` runs in Node; stub the `~system/*` modules (an esbuild alias, or a resolver that returns a stub) and tick systems by hand.
- **Level geometry the logic needs goes in shared code too.** A navmesh, or a low-poly line-of-sight cage much simpler than the visual colliders, exported from Blender by a script into a TypeScript data module in `shared/`, lets the server path-find and test line of sight, and lets Node tests check both against hand-built cases (a 5v5 shooter's navmesh suite, 2026-12, ran with `tsx`). Keep the exporter in the repo so the data is regenerated, not hand-edited, when the level changes.
- **Test what a single preview can't show**: two clients and a late joiner against the same state, a stale or skewed clock, messages that arrive late or out of order (an in-memory stand-in for the room or `MessageBus`).
- **Smoke-test the built bundle in a Node `vm`.** Unit tests on stubbed modules cannot see what the real engine rejects at runtime: a component value the serializer throws on makes every tick fail, and the client shows an empty parcel. The compiled `bin/index.js` carries the real `@dcl/ecs`, exports `onStart()` and `onUpdate(dt)`, and loads `~system/*` modules through `require`. Run it with `vm.runInContext` in a sandbox whose `require` returns stubs (`EngineApi.crdtSendToRenderer` and `sendBatch` resolving empty, `crdtGetState` returning `main.crdt`, `Runtime.getRealm` / `getSceneInformation` / `readFile` reading the project), `await onStart()`, then call `onUpdate(1 / 30)` a few hundred times; fail on any thrown error or `console.error`. Build before the test, so it runs what ships. A test-only hook the scene sets on `globalThis` when a flag is on can also hand the engine out, to check every model's world bounds against the parcels (**add-3d-models** → *Always validate entity positions against parcel bounds*).
- **Run the real game code headless, many times.** Import the shared rules with the SDK modules swapped for mocks, drive whole rounds from seeded RNG, and sweep many seeds: check that pools and caps are sized for the worst run (projectiles, effects, entity count), that every run ends, and that the UI layout fits each canvas size the clients report.
- **Bot playtesters with human limits.** A test mode that plays through the scene's real input path (the same `inputSystem` reads a player triggers), with a reaction delay and aim error close to a person's, shows whether a fight is winnable and how long it takes; give it a few skill levels. Keep the flag off in the deployed build (**deploy-scene** → `references/cleanup-pass.md`).
- **Assert behaviour, never source text.** A check that greps file names or identifiers breaks on every rename and proves nothing about what runs.
