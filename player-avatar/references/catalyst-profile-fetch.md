# Fetching Avatar Profiles from the Catalyst

For users **not currently in the scene** `getPlayer` returns `null`. To dress an `AvatarShape` for an arbitrary wallet address (parcel owner, NFT holder, leaderboard entry), fetch the profile. For the local player or anyone in the scene use `getPlayer()` / `getPlayer({ userId })`, which is synchronous and includes `wearables` and `emotes`.

## Endpoint

```
GET https://peer.decentraland.org/lambdas/profile/<wallet-address>
```

- Use `peer.decentraland.org` whichever realm or world the scene runs in. **Do NOT read `realmInfo.baseUrl`**: Worlds servers do not expose `/lambdas`.
- The address is case-insensitive.

## Response shape

```json
{
  "timestamp": 1776880856372,
  "avatars": [
    {
      "name": "JaneDoe",
      "userId": "0x123...",
      "ethAddress": "0x123...",
      "hasConnectedWeb3": true,
      "hasClaimedName": true,
      "avatar": {
        "bodyShape": "urn:decentraland:off-chain:base-avatars:BaseMale",
        "wearables": ["urn:decentraland:off-chain:base-avatars:thug_life", "..."],
        "emotes": [],
        "eyes":  { "color": { "r": 0.23, "g": 0.62, "b": 0.31, "a": 1 } },
        "hair":  { "color": { "r": 0.45, "g": 0.01, "b": 0.99, "a": 1 } },
        "skin":  { "color": { "r": 0.86, "g": 0.69, "b": 0.56, "a": 1 } },
        "snapshots": {}
      }
    }
  ]
}
```

- The path is `json.avatars[0].avatar.wearables`, **not** `json[0].metadata.avatars[0].avatar.wearables` (another endpoint's shape, shown on some docs pages).
- An **unknown address** returns `{ "avatars": [], "timestamp": 0 }`: handle the empty array.
- **Colors** are floats in `[0,1]`. `AvatarShape.skinColor` / `hairColor` / `eyeColor` take a raw `Color3`, not the catalyst's `{ color: ... }` wrapper (TS2322).

## Helper: `fetchAvatarFromCatalyst`

Returns fields ready to spread into `AvatarShape.create(...)`. Returns `null` on network error, non-2xx, or unknown address.

```typescript
import { Color3 } from '@dcl/sdk/math'

const CATALYST_PROFILE_BASE = 'https://peer.decentraland.org/lambdas/profile/'

export interface CatalystAvatar {
  bodyShape?: string
  wearables?: string[]
  skinColor?: Color3
  hairColor?: Color3
  eyeColor?: Color3
}

export async function fetchAvatarFromCatalyst(
  address: string
): Promise<CatalystAvatar | null> {
  try {
    const res = await fetch(`${CATALYST_PROFILE_BASE}${address}`)
    if (!res.ok) return null
    const json: any = await res.json()

    // Empty for unknown addresses: { avatars: [], timestamp: 0 }
    const avatar = json?.avatars?.[0]?.avatar
    if (!avatar) return null

    return {
      bodyShape: avatar.bodyShape,
      wearables: Array.isArray(avatar.wearables) ? avatar.wearables : [],
      skinColor: parseColor(avatar.skin?.color),
      hairColor: parseColor(avatar.hair?.color),
      eyeColor: parseColor(avatar.eyes?.color)
    }
  } catch (err) {
    console.error('[profile] Failed to fetch profile for', address, err)
    return null
  }
}

function parseColor(input: any): Color3 | undefined {
  if (!input || typeof input.r !== 'number') return undefined
  return Color3.create(input.r, input.g, input.b)
}
```

## Usage

```typescript
import { engine, Transform, AvatarShape } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'
import { fetchAvatarFromCatalyst } from './profile'

async function spawnRemoteAvatar(address: string, displayName: string) {
  const appearance = await fetchAvatarFromCatalyst(address)

  const entity = engine.addEntity()
  Transform.create(entity, { position: Vector3.create(8, 0, 8) })
  AvatarShape.create(entity, {
    id: address, // an identifier only: it does NOT fetch the look
    name: displayName,
    bodyShape: appearance?.bodyShape,
    wearables: appearance?.wearables ?? [],
    emotes: [],
    skinColor: appearance?.skinColor,
    hairColor: appearance?.hairColor,
    eyeColor: appearance?.eyeColor
  })
  return entity
}
```

If the fetch returns `null`, or only an `id` is set, the `AvatarShape` renders as an undressed base avatar: handle this case if it matters visually. If the address may be the local player's, compare it with `getPlayer()?.userId` in lower case and use `getPlayer()`'s `wearables` and `emotes` instead of fetching.
