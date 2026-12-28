# Runtime APIs Reference

Details the SKILL points at: the full `teleportTo` signature, `setCommunicationsAdapter`, and portable experiences.

## teleportTo — signature

```typescript
teleportTo({ worldCoordinates?: Vector2, realm?: string, spawnPoint?: string }): Promise<TeleportToResponse>
```

All fields optional (`@dcl/js-runtime` 7.28.0+; `spawnPoint` 7.36.0+). `realm` = World name (`foo.dcl.eth`) or realm URL; setting it shows the player a confirmation prompt (default text, not customizable), and on acceptance forces a full reconnect (even to the realm the player is already in), then lands on the parcel. `realm` with no `worldCoordinates` = that realm's default spawn; no `realm` = teleport within the current realm. `changeRealm` is `[DEPRECATED]` in favor of this (`SKILL.md`).

`spawnPoint` is the `name` of a `spawnPoints` entry in `scene.json` of the scene at that parcel, compared in lowercase; omitted or unknown = that scene's default spawn. Only the Bevy web client reads it: the desktop client and the mobile app pass only coordinates and realm, so their players land on the default spawn. On the Bevy client a name longer than 128 bytes does not fall back: the teleport fails with `spawn point name is longer than 128 bytes`.

## setCommunicationsAdapter — custom comms

Changes the scene's communication channel, for custom multiplayer infrastructure beyond the default CRDT sync:

```typescript
import { setCommunicationsAdapter } from '~system/RestrictedActions'
setCommunicationsAdapter({ connectionString: 'wss://custom-comms.example.com/room/my-scene' })
```

## Portable Experiences

Scenes that persist across world navigation. Import from `~system/PortableExperiences`.

```typescript
import {
  spawn,
  kill,
  exit,
  getPortableExperiencesLoaded,
} from "~system/PortableExperiences";

// Spawn by ENS name (a deployed World) or by pid
const result = await spawn({ ens: "boedo.dcl.eth" });
// result: { pid, parentCid, name, ens }

// Kill a running one by its pid (from the spawn response)
if (result.pid) await kill({ pid: result.pid });

// List currently loaded portable experiences
const { loaded } = await getPortableExperiencesLoaded({});

// Exit self (only if THIS scene IS a portable experience)
await exit({});
```

- `spawn({ ens?, pid? })` → `SpawnResponse { pid, parentCid, name, ens? }`. Field is `ens`/`pid`, **not `urn`**.
- `kill({ pid })` returns `{ status: boolean }`; `getPortableExperiencesLoaded({})` keys off `pid` too.
- The **host scene** must enable them in `scene.json`: `"featureToggles": { "portableExperiences": "enabled" }`. Values: `"enabled"` | `"disabled"` | `"hideUi"` (spawns PX but hides their UI). With `"disabled"`, `spawn()` is a no-op / rejected.
