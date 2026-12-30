# External APIs, Rewards and a Second Backend

## Client signs, server adds the secret

A `fetch` or `signedFetch` made on the server is not signed as any player, so an API that requires the player's signed-fetch headers refuses it (one reward API answers `sign_required`). For an API that needs both the player's signature and a secret (a rewards or claim API):

1. **The client signs** the exact request the server will make, with `getHeaders()` from `~system/SignedFetch`, and sends the headers in a room message. The URL is a constant both sides import, never one taken from the message.
2. **The server** keeps only the `x-identity-*` headers, checks that they were signed by `context.from`, throttles per sender, takes the beneficiary from `context.from`, adds the secret to the body and makes the call.

The secret never reaches a client, and a client cannot set any other header on the server's request.

```typescript
// shared/config.ts: the one URL both sides use; its host is not covered by the signature
export const REWARD_URL = 'https://rewards.example.com/api/claim'

// client
import { getHeaders } from '~system/SignedFetch'
const { headers } = await getHeaders({ url: REWARD_URL, init: { method: 'POST', headers: { 'Content-Type': 'application/json' } } })
room.send('claim', { rewardId, signedHeaders: JSON.stringify(headers) })

// server (EnvVar from '@dcl/sdk/server')
const CLAIM_COOLDOWN_MS = 10_000
const lastClaimAt = new Map<string, number>()
const inFlight = new Set<string>()

room.onMessage('claim', async (data, context) => {
  if (!context) return
  const from = context.from.toLowerCase()
  const now = Date.now()
  if (inFlight.has(from) || now - (lastClaimAt.get(from) ?? 0) < CLAIM_COOLDOWN_MS) return // reply "busy"
  lastClaimAt.set(from, now)
  if (lastClaimAt.size > 1_000) {                     // bounded: drop entries past their cooldown
    for (const [k, t] of lastClaimAt) if (now - t >= CLAIM_COOLDOWN_MS) lastClaimAt.delete(k)
  }
  inFlight.add(from)
  try {
    const forwarded: Record<string, string> = {}
    for (const [k, v] of Object.entries(JSON.parse(data.signedHeaders) as Record<string, unknown>)) {
      if (/^x-identity-/i.test(k) && typeof v === 'string') forwarded[k.toLowerCase()] = v
    }
    // Link 0 of the auth chain is the SIGNER; its payload is the wallet that signed.
    const signer = JSON.parse(forwarded['x-identity-auth-chain-0'] ?? '{}').payload
    if (typeof signer !== 'string' || signer.toLowerCase() !== from) return // reply with an error
    const key = await EnvVar.get('REWARD_API_KEY')
    if (!key) return // fail closed (SKILL.md → Environment Variables)
    const res = await fetch(REWARD_URL, {
      method: 'POST',
      headers: { ...forwarded, 'Content-Type': 'application/json' },
      body: JSON.stringify({ key, beneficiary: context.from })
    })
    // … reply to context.from with the outcome
  } catch {
    // reply with an error: one reply on every path
  } finally {
    inFlight.delete(from)
  }
})
```

- It works only when the API does not bind the body to the signature: the server changes the body, so an API that checks a non-empty `metadata.hashPayload` (**scene-runtime** → *Your own backend*) refuses it.
- Call the exact URL and method the client signed. The headers carry a timestamp the API checks, so forward them as soon as the message arrives rather than queueing them.
- The forwarded headers are a credential for that URL until their timestamp expires: never log them, nor a successful response that carries a reward token.
- Every other value the client sends (`rewardId`, a node name) is still client input: look it up in a server-side allow-list.
- The API verifies the signature; the server's check that the signer is the sender ties the reward to the player who asked. If the API does not refuse a second claim by itself, keep a claimed-once record per wallet in Storage.
- Each claim uses one of the 5 request slots shared with `Storage.set`, so a burst of claims delays saves: keep the per-sender throttle.

### A claim that survives a crash and never goes out twice

When the server grants rewards itself (on a completion, on rejoin retries), keep a status per reward and player in the player's Storage record: `earned` → `claiming` → `claimed` (with the provider's claim id) or `failed` (with its error).

- **Lock before the first `await`.** Check and add the in-flight key in the same synchronous block, then re-read the reward's status after every `await`. A lock taken after `await EnvVar.get(...)` lets two triggers (a completion and a rejoin retry) both pass the check and both POST.
- **Persist `claiming` before the request, and send only if that save resolved `true`.** On load, turn a leftover `claiming` into `failed` and retry it later: the crash may have come before or after the provider saw the request.
- **Turn on the provider's per-player limit too** (a dispenser's "limit assignments"), so a request that went through but timed out cannot grant twice on retry.
- Decide guest status from server data (`PlayerIdentityData`); a player the server has not seen yet counts as a guest and keeps the reward `earned` until a later check. The mobile app reports its guests as `isGuest: false`, so the check misses them: cap rewards per wallet as well.

## Self-healing resend across two backends

For progress recorded on the Multiplayer Server and proven on another backend: when the client sees the proof (the item is in the inventory the other backend serves) and the step is still missing on this server, it re-sends the step once per visit. The server ignores transitions that do not apply and answers every request with the full state, so a resend is harmless.
