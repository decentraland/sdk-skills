# Paying Players Credits: Code and Error Codes

Rules (who can pay, programs, pay-once, retries, limits, typings): `{baseDir}/SKILL.md` → Paying Players Credits. Contract source: `scene_credits.proto` (`decentraland.kernel.apis`). The code below typechecks against `@dcl/sdk@auth-server` with the local declaration file at the end.

## API

```typescript
import { grantCredits, GrantCreditsError } from '~system/SceneCredits'

grantCredits(body: { programId: string; recipient: string; outcomeId: string }): Promise<{
  ok: boolean
  replayed?: boolean   // set when ok; true = this is an earlier payment's receipt, nothing new paid
  receiptId?: string   // set when ok
  credits?: string     // set when ok: whole Credits as a decimal string, e.g. "5"
  error?: GrantCreditsError // set only when !ok
}>
```

`GrantCreditsError` is a runtime value (numbers plus reverse names, so `GrantCreditsError[error]` gives the name).

## Error codes

| Code | Meaning | Do |
|---|---|---|
| `GCE_UNSPECIFIED` (0) | A refusal this SDK does not name (e.g. a code added later). | Final. Treat any unknown number the same way. |
| `GCE_NOT_AVAILABLE` (1) | Paying is not available here: every explorer, the local preview server, or the deployed server while new payments are off or the pinned scene is no longer the one deployed. | Final. Expected in preview. |
| `GCE_INVALID_REQUEST` (2) | Bad `recipient` or `outcomeId` format. | Fix the code. |
| `GCE_RATE_LIMITED` (3) | Too many requests for this scene or program (over 4 in flight), or the service is busy. | Retry with short backoff, same request. |
| `GCE_UNAVAILABLE` (4) | Outcome unknown: the Credits **may have been paid**. | Retry later, same request; a paid outcome then returns its receipt. |
| `GCE_NOT_AUTHORIZED` (5) | Program unknown, not pinned to this scene, the deploy is not by the program's deployer wallets, or the outcome was paid in another location. | Final; ask the Decentraland contact. |
| `GCE_RECIPIENT_NOT_CONNECTED` (6) | A new payment needs the recipient connected to this scene's server. | Final for now; pay while the player is in the scene. |
| `GCE_PROGRAM_PAUSED` (7) | Program or studio paused. | Retry the same outcome only after it resumes. |
| `GCE_OUTSIDE_SCHEDULE` (8) | The program's schedule has no open slot for this outcome now. | Final for now. |
| `GCE_BUDGET_EXHAUSTED` (9) | Program ceiling or studio budget cannot cover it. | Retry the same outcome only after replenishment. |
| `GCE_PROGRAM_CAP_REACHED` (10) | The program paid all it may pay today. | Final for today. |
| `GCE_PLAYER_CAP_REACHED` (11) | This recipient hit the program's per-player cap (per payment day or total). For a NAME-gated program, also when every eligible NAME this wallet holds was already paid that day, even to other wallets. | Final. |
| `GCE_REQUIREMENT_NOT_MET` (12) | Recipient misses a public program requirement (e.g. holding a NAME). | Final; tell the player what is required if you know it. |
| `GCE_RECIPIENT_NOT_ELIGIBLE` (13) | This program may not pay this recipient. | Final. |

## Payout function (server/credits.ts)

Import this module only from the server branch (`{baseDir}/references/server-patterns.md` → Entry Point). `creditsResult` is a server → client message; add it to the scene's `registerMessages()` set (`shared/messages.ts`, static import):

```typescript
creditsResult: Schemas.Map({ paid: Schemas.Boolean, credits: Schemas.String, reason: Schemas.String })
```

```typescript
import { timers } from '@dcl/sdk/ecs'
import { grantCredits, GrantCreditsError } from '~system/SceneCredits'
import { room } from '../shared/messages'

const PROGRAM_ID = '00000000-0000-4000-8000-000000000000' // from your Decentraland contact; not a secret
const RETRY_DELAYS_MS = [1000, 2000, 4000, 8000, 16000]

const sleep = (ms: number) => new Promise<void>((resolve) => timers.setTimeout(resolve, ms))

// Server only, after the server itself decided the win.
// matchId must be unique across server restarts (e.g. Date.now() when the match started).
export async function payMatchWin(matchId: string, winner: string): Promise<void> {
  const request = {
    programId: PROGRAM_ID,
    recipient: winner.toLowerCase(), // '0x' + 40 hex, lowercase
    outcomeId: `win:${matchId}` // pay-once key is (program, recipient, outcomeId)
  }
  for (let attempt = 0; ; attempt++) {
    const res = await grantCredits(request)
    if (res.ok) {
      // replayed: an earlier attempt already paid this outcome; same receipt, nothing new paid
      console.log(`[SERVER] credits ${res.credits} receipt ${res.receiptId} replayed=${res.replayed}`)
      room.send('creditsResult', { paid: true, credits: res.credits ?? '0', reason: '' }, { to: [request.recipient] })
      return
    }
    const error = res.error ?? GrantCreditsError.GCE_UNSPECIFIED
    const retryable = error === GrantCreditsError.GCE_UNAVAILABLE || error === GrantCreditsError.GCE_RATE_LIMITED
    if (retryable && attempt < RETRY_DELAYS_MS.length) {
      await sleep(RETRY_DELAYS_MS[attempt]) // same request: same programId, recipient, outcomeId
      continue
    }
    // GCE_UNAVAILABLE after the last retry: the outcome is unknown (maybe paid). Keep `request`
    // (e.g. in Storage) and retry it later unchanged; never re-issue it under a new outcomeId.
    const reason = GrantCreditsError[error] ?? 'GCE_UNSPECIFIED' // unknown codes are refusals
    console.log(`[SERVER] grantCredits refused ${reason} for ${request.outcomeId}`)
    room.send('creditsResult', { paid: false, credits: '0', reason }, { to: [request.recipient] })
    return
  }
}
```

## Calling it (server game logic)

```typescript
import { payMatchWin } from './credits'

// Called by the server's own game logic when it ends a match it ran.
export async function onMatchEnded(matchStartedAt: number, winners: string[]) {
  const matchId = String(matchStartedAt) // server Date.now() at match start: unique across restarts
  for (const winner of winners) {
    // one at a time: at most 4 grantCredits calls may be in flight per scene
    await payMatchWin(matchId, winner).catch((e) => console.error('[SERVER] payMatchWin failed', e))
  }
}
```

## Client: show the result

```typescript
import { room } from '../shared/messages'

export function listenForCredits(show: (text: string) => void) {
  room.onMessage('creditsResult', (data) => {
    show(data.paid ? `You earned ${data.credits} Credits!` : 'No Credits this time')
  })
}
```

## Local declaration file (only when the installed typings lack the module)

Add as `src/scene-credits.d.ts` when `node_modules/@dcl/js-runtime/apis.d.ts` has no `declare module "~system/SceneCredits"`. The engine provides the module at runtime (`~system/*` is never bundled). Delete the file as soon as the installed typings declare the module: both together fail the build with `TS6200`.

```typescript
declare module '~system/SceneCredits' {
  export enum GrantCreditsError {
    GCE_UNSPECIFIED = 0,
    GCE_NOT_AVAILABLE = 1,
    GCE_INVALID_REQUEST = 2,
    GCE_RATE_LIMITED = 3,
    GCE_UNAVAILABLE = 4,
    GCE_NOT_AUTHORIZED = 5,
    GCE_RECIPIENT_NOT_CONNECTED = 6,
    GCE_PROGRAM_PAUSED = 7,
    GCE_OUTSIDE_SCHEDULE = 8,
    GCE_BUDGET_EXHAUSTED = 9,
    GCE_PROGRAM_CAP_REACHED = 10,
    GCE_PLAYER_CAP_REACHED = 11,
    GCE_REQUIREMENT_NOT_MET = 12,
    GCE_RECIPIENT_NOT_ELIGIBLE = 13,
    UNRECOGNIZED = -1
  }
  export interface GrantCreditsRequest {
    programId: string
    recipient: string
    outcomeId: string
  }
  export interface GrantCreditsResponse {
    ok: boolean
    replayed?: boolean
    receiptId?: string
    credits?: string
    error?: GrantCreditsError
  }
  export function grantCredits(body: GrantCreditsRequest): Promise<GrantCreditsResponse>
}
```
