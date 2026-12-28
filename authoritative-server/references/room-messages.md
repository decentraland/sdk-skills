# Room Messages: Round Trips and Large Payloads

Message rules, readiness and the 13 KB limit: `{baseDir}/SKILL.md` → *Messages*.

## Request/reply over room messages

Room messages have no request id and no error channel, and a `send()` before the room is ready waits in a queue. Build each round trip so a waiting UI always ends:

1. **Correlate.** The reply echoes a key from the request (`name`, `itemId`); the listener ignores replies for other keys.
2. **Time out from readiness.** Bound the wait for the room (a cold start takes ~15 s) and start the reply timeout only once it is ready. Make the client's reply timeout longer than any upstream timeout on the server, so the player sees the server's error rather than a generic timeout.
3. **Memoize only answers.** Drop a timed-out promise from the memo so a later call retries; otherwise every caller for the rest of the session awaits the same dead result.
4. **Server: one reply on every accepted path**, a thrown `Storage.get` included, and every handler registered before the first `await` of startup.

```typescript
// client/requests.ts
import { timers } from '@dcl/sdk/ecs'
import { room } from '../shared/messages' // requestValue: { name }, valueResult: { name, value }

const READY_TIMEOUT_MS = 30_000 // waiting for the room: covers a cold start
const REPLY_TIMEOUT_MS = 8_000  // after the room is ready
const pending = new Map<string, Promise<string>>()

export function requestValue(name: string): Promise<string> {
  const memo = pending.get(name)
  if (memo) return memo
  const promise = new Promise<string>((resolve) => {
    let settled = false
    let clockStarted = false
    let timer = timers.setTimeout(() => finish('', false), READY_TIMEOUT_MS)
    const startReplyClock = () => {
      if (clockStarted) return
      clockStarted = true
      timers.clearTimeout(timer)
      timer = timers.setTimeout(() => finish('', false), REPLY_TIMEOUT_MS)
    }
    const offReply = room.onMessage('valueResult', (data) => { if (data.name === name) finish(data.value, true) })
    const offReady = room.onReady((ready) => { if (ready) startReplyClock() })
    function finish(value: string, answered: boolean) {
      if (settled) return
      settled = true
      timers.clearTimeout(timer)
      offReply()
      offReady()
      if (!answered) pending.delete(name) // a later call retries
      resolve(value)                       // '' is a value every caller already handles
    }
    if (room.isReady()) startReplyClock()  // onReady does not fire for the current state
    room.send('requestValue', { name })    // queued until the room is ready
  })
  pending.set(name, promise)
  return promise
}
```

```typescript
// server/requests.ts — call from server init before its first await
import { Storage } from '@dcl/sdk/server'
import { room } from '../shared/messages'

const READABLE = new Set(['motd', 'eventSchedule']) // allow-list, never a deny-prefix
const COOLDOWN_MS = 2_000
const lastRequestAt = new Map<string, number>()      // key: wallet + name

export function registerRequestHandlers(): void {
  room.onMessage('requestValue', async (data, context) => {
    if (!context) return
    const now = Date.now()
    const throttleKey = `${context.from.toLowerCase()}|${data.name}` // per name: two different requests sent together both pass
    if (now - (lastRequestAt.get(throttleKey) ?? 0) < COOLDOWN_MS) return // a repeat inside the cooldown: the client's timeout retries
    lastRequestAt.set(throttleKey, now)
    if (lastRequestAt.size > 1_000) {                   // bounded: drop entries past their cooldown
      for (const [k, t] of lastRequestAt) if (now - t >= COOLDOWN_MS) lastRequestAt.delete(k)
    }
    let value = ''
    try {
      if (READABLE.has(data.name)) value = JSON.stringify((await Storage.get(data.name)) ?? '')
    } catch (error) {
      console.error('[SERVER] requestValue failed', data.name, error)
    }
    room.send('valueResult', { name: data.name, value }, { to: [context.from] }) // one reply, every accepted path
  })
}
```

**The server as one shared poller.** When every client would poll the same external source (a published sheet, a CMS), let the server poll it once, keep the last value in Storage, seed its cache from Storage at start-up and push only changes. Clients keep a direct fetch as the fallback for when the server does not answer. After seeding, broadcast once: clients that asked during start-up got nothing, and a first poll that matches the seed would never be pushed. Keep the poll-and-diff code in one module both sides import, so the fallback cannot drift.

## Sizing a synced component

Size a list held in one component from its serialized form: `String` 4 bytes + its UTF-8 bytes, `Number` / `Float` / `Int` 4, `Int64` 8, `Boolean` 1, `Array` 4 + its items, and a `Map` only its fields. A board row `{ address, name, score }` is 46 + (4 + name) + 4 bytes, so 150 rows with 15-character names come to about 10 KB, near the 12 KB per-update limit: cap name length on the server and give each board its own component.

## Chunking large room payloads

Split on code points while counting UTF-8 bytes (`string.length` counts UTF-16 units, so non-ASCII text overshoots), and reassemble per sender, key and version so a live update racing a snapshot never mixes two versions. On the server, where the chunks come from clients, the receiver also range-checks the indices, caps the chunk count and drops abandoned buffers.

```typescript
// shared/chunk.ts
export const CHUNK_BYTES = 8000 // leaves room for the envelope fields under the limit

export function chunkUtf8(text: string, maxBytes = CHUNK_BYTES): string[] {
  const chunks: string[] = []
  let current = ''
  let bytes = 0
  for (const ch of text) { // iterates code points: a surrogate pair is never split
    const cp = ch.codePointAt(0)!
    const size = cp < 0x80 ? 1 : cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4
    if (bytes + size > maxBytes) { chunks.push(current); current = ''; bytes = 0 }
    current += ch
    bytes += size
  }
  chunks.push(current)
  return chunks
}

// Sender: one message per chunk, { key, version, chunkIndex, chunkCount, payload }.
// Receiver: one buffer per sender + key, reset when version or chunkCount changes.
const MAX_CHUNKS = 32         // caps one payload at 32 × CHUNK_BYTES
const MAX_AGE_MS = 30_000     // an upload not finished by then is dropped
type Buffer = { version: number; parts: string[]; received: number; startedAt: number }
const buffers = new Map<string, Buffer>()

// from: context.from on the server; any constant on a client, where only the server sends.
// On the server, also accept only keys from an allow-list.
export function onChunk(from: string, m: { key: string; version: number; chunkIndex: number; chunkCount: number; payload: string }): string | null {
  const { chunkIndex, chunkCount } = m
  if (!Number.isInteger(chunkCount) || chunkCount < 1 || chunkCount > MAX_CHUNKS) return null
  if (!Number.isInteger(chunkIndex) || chunkIndex < 0 || chunkIndex >= chunkCount) return null
  const now = Date.now()
  const id = `${from.toLowerCase()}|${m.key}`
  let b = buffers.get(id)
  if (!b || b.version !== m.version || b.parts.length !== chunkCount || now - b.startedAt > MAX_AGE_MS) {
    for (const [k, old] of buffers) if (now - old.startedAt > MAX_AGE_MS) buffers.delete(k)
    b = { version: m.version, parts: new Array(chunkCount), received: 0, startedAt: now }
    buffers.set(id, b)
  }
  if (b.parts[chunkIndex] === undefined) b.received++
  b.parts[chunkIndex] = m.payload
  if (b.received < chunkCount) return null
  buffers.delete(id)
  return b.parts.join('') // complete text of this version
}
```
