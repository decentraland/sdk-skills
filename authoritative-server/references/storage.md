# Storage

`import { Storage } from '@dcl/sdk/server'`. Server-only. Sections: *API*, *Keys*, *Storage Patterns* (checkpoints, multi-key saves, player saves, transfers, idle progress), *Append-only logs*, *CLI, local file and web UI*.

## API

Scene-wide values use `Storage.set(key, value)`, `Storage.get(key)` and `Storage.delete(key)` (there is no `Storage.world`); per-player values use the same methods on `Storage.player`, with the address as the first argument.

```typescript
const ok = await Storage.set('leaderboard', rows)          // boolean: false = not persisted
const saved = await Storage.get<Row[]>('leaderboard')      // parsed value, or null when the key does not exist
await Storage.delete('oldKey')
await Storage.player.delete(address, 'highScore')
```

- **`set`** serializes any JSON value and throws on `undefined`, `NaN`/`Infinity`, functions, `Map`/`Set`. It resolves a **boolean**: `false` means the write did not persist (the SDK logs a `console.error`). It rejects only for an invalid key, address or value, or when called outside the server, module scope included.
- **`get<T>`** resolves the parsed value, or `null` **only** when the key does not exist. A **failed read throws**. Builds older than `7.29.1-36041177279.commit-502e633` resolve `null` for a failed read too, so load-or-create overwrites saves there: upgrade an older pin first. `get<T>` casts, it never converts.
- **`delete`** resolves `true` when deleted and `false` when the key did not exist; a failed delete **throws**.
- **`Storage.getValues({ prefix?, limit?, offset? })`** → `{ data: { key, value }[], pagination: { offset, total } }` lists keys; page until `entries.length >= pagination.total`. `Storage.player.getValues(address, { prefix?, limit?, offset? })` lists one player's keys.
- **Nothing in the SDK or the CLI lists player addresses.** If you will ever need to back up, migrate or iterate per-player data from code, have the server maintain an index key of the wallets it has written to.
- **Read cache.** `get` serves a value (a confirmed "not found" too) confirmed within the last **60 s** without a request, and concurrent gets of one key share one request. So an edit from the CLI or web UI can take up to a minute to reach the server, and your own read cache over a hot key mostly duplicates this one.
- **Write coalescing.** Writes to one key are serialized and coalesce to the latest value. `set` skips a write when a round-trip within those 60 s proved the same value is stored (`skipIfUnchanged`), so a periodic flush of unchanged data costs no request.
- `Storage.configure({ cacheReads, cacheMaxAgeMs, cacheMaxEntries, skipIfUnchanged })` changes the defaults (`cacheMaxEntries` 512 per scope).
- **`Storage.get(key, { fresh: true })` is not a freshness guarantee.** It skips the SDK's cache only; the Storage service itself can serve an old value of a key for an hour or more, across a server restart too.

Ceilings: **512 KB per value**, **10 MB per World**, shared by every scene in it. Data is scoped to the World, not the deploy, so it persists across deploys.

## Keys

- **Lower-case the address.** `context.from` arrives with no case normalization. Lower-case it once at the top of each handler and use that for every map, `dirty` set and Storage call; mixed keys split one player's data in two.
- **Never return a Storage key named by the client**: allow-list the names a client may read. A deny-prefix protects only the keys someone remembered to prefix, and every uncached read is a host call the client can repeat. Look a client-supplied id up in an `Object.create(null)` object or with `Object.hasOwn`, because on a parsed JSON object `config['constructor']` is truthy.
- **To reset everyone from code** (a new season, an incompatible save format), put an epoch in every key (`s3:save`) and switch by writing the new epoch to one scene key: no per-player delete, and writes already in flight land on the old keys.

## Storage Patterns

### Persist at Checkpoints, Not on Every Change

Hold working state in memory and flush it on game over, player leaves, round end, or a periodic debounced save. A `Storage.set` per score change, event or tick fills the 5 request slots shared with `fetch`.

```typescript
const scores: Record<string, number> = {} // no entry until loadScore succeeds
const dirty = new Set<string>()

// Call on join with the lower-cased address. A failed read throws, so the player stays unloaded.
async function loadScore(address: string) {
  if (scores[address] !== undefined) return
  const stored = await Storage.player.get<unknown>(address, 'score')
  const score = stored === null ? 0 : Number(stored) // get never converts: an older build may have saved '5'
  if (!Number.isFinite(score)) throw new Error(`invalid saved score for ${address}`)
  scores[address] ??= score
}

room.onMessage('claimPoint', (data, context) => {
  if (!context) return
  const address = context.from.toLowerCase()
  if (scores[address] === undefined) return // not loaded yet: counting from 0 would overwrite the saved score
  scores[address] += 1
  dirty.add(address)                    // mark for later flush, no Storage call here
})

// Debounced flush: run periodically (e.g. every ~30s via a dt-accumulator system),
// and always flush the relevant key at real checkpoints (game over, player leaves).
// set() resolves false when the write failed — keep the
// key dirty so the next flush retries it instead of losing the update.
// Clear the key BEFORE the await: a score change that lands during the write marks it
// dirty again, so the next flush saves it. Clearing after the await would lose that change.
async function flush() {
  for (const address of [...dirty]) {
    dirty.delete(address)
    const ok = await Storage.player.set(address, 'score', scores[address])
    if (!ok) dirty.add(address)
  }
}
```

**Keep a leaving player's state until its last save lands.** The periodic flush only walks players it still holds, so deleting the record first loses everything since the last checkpoint when that `set` resolves `false`. Drop the record only after the save resolves `true`; otherwise keep it in `dirty` for the next flush. Never save a record whose load failed.

### Serialize multi-key read-modify-write

The SDK serializes writes to **one** key, not a sequence across keys. An end-of-match save that reads each player's totals, adds the match, writes them, then merges them into the stored top-N boards interleaves with the next match's save at every `await`, and the later write wins with stale rows. Queue every such task on one promise chain:

```typescript
let queue: Promise<void> = Promise.resolve()
function enqueue(task: () => Promise<void>) {
  queue = queue.then(task).catch((err) => console.log('[SERVER] storage task failed', err))
}

let boardsLoadedFor = '' // set to periodKey() at the end of a successful loadBoards(), never before
async function saveMatch(results: MatchResult[]) {
  if (boardsLoadedFor !== periodKey()) await loadBoards() // a failed load throws here and aborts the save
  // ...read, add and write each player's totals, then merge them into the loaded boards and write those
}
export function recordMatch(results: MatchResult[]) {
  enqueue(() => saveMatch(results))
}
```

- The `.catch` keeps one failed task from breaking every later one.
- **Never write merged boards when loading them failed**: the merge of an empty list would replace the stored board. Reload first, and let a failed reload abort the save, as above.
- Reads that only answer a player (`myStats`) can go through the same queue, so they see the totals just written.
- The queue orders one server's writes only. Two servers (an old deploy beside a new one: **SKILL.md** → *Version Control of Deploys*) still race.

### Load-or-create a player save (never overwrite on join)

Read first; create only on a confirmed absence. When the read throws, leave the player unloaded and tell the client so it can retry the join: defaults followed by a write would replace the real save. While the save is unloaded, every handler for that player returns early.

```typescript
type PlayerSave = { coins: number; crops: number; grownAt: number }
// In-memory working state, keyed by lower-cased address. No prototype, so a key like
// '__proto__' or 'constructor' never finds an inherited value.
const saves: Record<string, PlayerSave> = Object.create(null)
const dirty = new Set<string>() // addresses whose save changed since the last flush

// Checkpoint flush for this example: writes the whole save under the 'save' key
async function flushSaves() {
  for (const address of [...dirty]) {
    dirty.delete(address) // before the await, so a change during the write stays dirty
    const ok = await Storage.player.set(address, 'save', saves[address]) // false = not persisted, retry next flush
    if (!ok) dirty.add(address)
  }
}

async function loadOrCreate(address: string): Promise<PlayerSave> {
  const key = address.toLowerCase()
  if (saves[key]) return saves[key]                       // already loaded this session
  const stored = await Storage.player.get<PlayerSave>(key, 'save') // throws on failure
  if (stored) return (saves[key] ??= stored)
  const fresh: PlayerSave = { coins: 0, crops: 0, grownAt: Date.now() }
  saves[key] ??= fresh
  dirty.add(key)                                          // persisted at the next checkpoint
  return saves[key]
}

room.onMessage('playerJoin', async (_data, context) => {
  if (!context) return
  const address = context.from.toLowerCase()
  try {
    const save = await loadOrCreate(address)
    if (settleIdle(save)) dirty.add(address) // see below
  } catch (error) {
    console.error(`[Server] could not load save for ${address}`, error)
    room.send('saveUnavailable', {}, { to: [context.from] }) // client re-sends playerJoin after a delay
  }
})
```

`??=` keeps whichever value landed first if two joins race. Same rule for scene-wide state: `Storage.get(key)`, then create only on `null`.

**Load a crowd a few at a time.** Players who arrive together (an event teleport, a server restart with people inside) send one read per player per key at once, and with 5 request slots the rest hold up every save and fetch. Queue joins and load a few players at a time. When a player can earn before their save arrives, add the earnings to a pending record and merge it into the save once it loads.

### Validate every transfer on the server

- **Addresses:** a client-sent address must match `0x` plus 40 hex digits. Otherwise a value like `'__proto__'` can reach your maps and your `dirty` set. `Storage.player.*` throws a `TypeError` on anything else.
- **Amounts:** a positive finite number (an integer, for counts), and the sender must hold enough. Otherwise `amount: -500` moves money *to* the sender. `Schemas.Int` constrains the type, not the sign.
- **Buys, sells, crafting, rewards:** the server computes the price and the result; the client only names what it wants.

```typescript
const ADDRESS = /^0x[0-9a-f]{40}$/

room.onMessage('giveCoins', (data, context) => {
  if (!context) return
  const fromAddress = context.from.toLowerCase()
  const toAddress = String(data.to).toLowerCase()
  if (!ADDRESS.test(toAddress) || toAddress === fromAddress) return // rejects junk keys and self-transfers
  const from = saves[fromAddress]
  const to = saves[toAddress]
  if (!from || !to) return                              // both players must be in the scene (saves loaded)
  const amount = data.amount
  if (!Number.isInteger(amount) || amount <= 0) return  // rejects NaN, Infinity, negatives, fractions
  if (from.coins < amount) return
  from.coins -= amount
  to.coins += amount
  dirty.add(fromAddress); dirty.add(toAddress)
})
```

This handler only moves coins between players whose saves are loaded. To pay an offline player, validate the address first (or any string could create a persisted save), then `await loadOrCreate(toAddress)`. After the `await`, read the balances again and run the checks and the update with no further `await`: an `await` between them lets a second message pass the same checks and spend the same coins again.

### Progress while nobody is in the scene (idle / offline)

Never keep a timer running for crops, restocks or energy refills: the server may be stopped between visits. Store the time progress was last settled; on the next visit compute progress from elapsed time and move the timestamp forward. Use the **server's** `Date.now()`, never a client-sent timestamp.

```typescript
const MS_PER_CROP = 60_000
const MAX_CROPS = 50

// Returns true when the save changed, so the caller can mark it dirty
function settleIdle(save: PlayerSave, now = Date.now()): boolean {
  const elapsed = Math.max(0, now - save.grownAt)        // ignore backwards clock jumps
  const grown = Math.floor(elapsed / MS_PER_CROP)
  if (grown === 0) return false
  save.crops = Math.min(MAX_CROPS, save.crops + grown)
  // Keep the unfinished remainder; once capped, restart the clock at now.
  save.grownAt = save.crops >= MAX_CROPS ? now : save.grownAt + grown * MS_PER_CROP
  return true
}
```

Call it on join and before any action that reads or spends the progressed value (harvest, buy). When it returns `true`, mark the save dirty. Scene-wide variants (a shop restock shared by everyone) store the timestamp under a scene key instead.

## Append-only logs: write-once versioned keys in Storage

For any growing log (playtest answers, round results, telemetry). Rewriting one key in place loses rows through any of three paths: two server instances flushing at once (an old and a new deploy overlap), a read that comes back behind the last write, or a read that misses a key that exists. Reference implementation: the Scene Feedback module (`sdk7-test-scenes/scenes/0,-1-scene-feedback`, `src/scene-feedback/lib/server/parts.ts`), which stores CSV text.

**Rule: never rewrite a key that more than one writer, or a stale read, can touch.** Write each snapshot to a new, unique, time-sortable key, and delete only write-once keys you have read and merged.

Flush, per part:

1. **List** the part's versions by prefix (`scene-feedback-<part>-`), oldest first.
2. **Merge** their rows by row `id`, first seen wins.
3. **Append** only the batch rows whose `id` is not already there.
4. **Write a new version** `scene-feedback-<part>-<YYYYMMDD-HHMMSS UTC>-<4 random base36>.csv`. `Storage.set` returning `false` → throw (the batch stays buffered).
5. **Read it back.** Identical → delete exactly the versions read in step 1. Different → delete nothing; the next flush merges them all again.

A race or a missed read leaves an extra version, never a lost row. Versions left by a race are merged before a full part rolls over; more than **3** versions of one part is logged (new versions keep failing to read back). The head key `scene-feedback-csv-head` is only a hint for the open part: a lost update makes the next flush walk forward again.

```typescript
// reads bypass the SDK's read cache; paging until the reported total
const get = <T>(key: string) => Storage.get<T>(key, { fresh: true })
async function list(prefix: string) {
  const entries: { key: string; value: unknown }[] = []
  for (;;) {
    const page = await Storage.getValues({ prefix, offset: entries.length }) // also takes limit
    entries.push(...page.data)
    if (page.data.length === 0 || entries.length >= page.pagination.total) return entries
  }
}
```

- **Old-format keys.** A key that was rewritten in place before the switch to versions (`scene-feedback-N.csv`) is merged at every flush and **never deleted by the server**: an instance still on the old code may append to it. The owner deletes it by hand once no server runs the old code and the newest version holds all its ids.
- **Readers download every file of a part** (the old-format file plus all versions) and dedupe by `id`; duplicates across files are expected.
- **Test against a fake Storage** that can lag, miss a read once, get stuck on an old value, and interleave two flushes (every fake method starts with `await Promise.resolve()`). Assert that no row is **lost** and that no file **repeats** an id: a loss-only check passes a broken merge. Example: the module's `test/flush.test.ts` (vitest).

Limits of the pattern, by design:

- **A crash or redeploy loses up to a minute of acknowledged rows** (more while Storage writes are failing), and they are never resent: the server **acknowledges a response once it is buffered**. Never use this for anything that must not be lost (payments, prize state); checkpoint those synchronously and check the boolean.
- **Dedup on a client-generated `id`**, so a retried submission is not counted twice.
- **Per-writer rate cap**: the module drops beyond **100 rows / 10 min** per address. Add a cap to any log exposed to clients, or one client can fill the World's storage budget.
- **Bounded buffer**: 2000 rows. Past that the server **stops acknowledging**, and the client retries every 3 s for up to 30 s before giving up.
- **Escape on write**: flatten text to one line, and prefix a leading `= + - @` with `'` so a spreadsheet does not execute a submitted cell as a formula.
- **Part size**: parts roll over at **400 KB** (`PART_MAX_BYTES`), under the per-value ceiling. One flush takes at most 200 KB of new rows (`BATCH_MAX_BYTES`) and leaves the rest for the next. Extra versions count against the 10 MB until the next flush deletes them.

## CLI, local file and web UI

### CLI Storage Commands

The CLI signs each request in the browser with the user's wallet; `DCL_PRIVATE_KEY` in the environment signs directly (CI only). Never ask a user for a private key.

```bash
# Scene storage
npx sdk-commands storage scene set high_score --value 100
npx sdk-commands storage scene get high_score
npx sdk-commands storage scene delete high_score
npx sdk-commands storage scene clear --confirm

# Player storage
npx sdk-commands storage player set level --value 10 --address 0x1234...
npx sdk-commands storage player get level --address 0x1234...
npx sdk-commands storage player delete level --address 0x1234...
npx sdk-commands storage player clear --address 0x1234... --confirm
npx sdk-commands storage player clear --confirm
```

- The last command wipes **every** player's data.
- **`--value` is always stored as a JSON string**: `--value 100` stores `"100"`, and `--value '{"open":true}'` stores that text. A value typed by hand into the local file keeps its JSON type. Code that reads a value people edit accepts both: `String(v) === 'true'`, `parseInt(v)`, or `if (typeof v === 'string') v = JSON.parse(v)` inside a `try`.

### Local file

- Local dev storage is `node_modules/@dcl/sdk-commands/.runtime-data/server-storage.json`. An install that replaces `@dcl/sdk-commands` (`npm ci`, an SDK bump) deletes it: copy it out first and back afterwards, or re-set the keys with the CLI and `--target http://localhost:<preview port>`.
- Every preview of the same project folder shares this file, so two previews of one checkout (yours and an agent's) overwrite each other's keys. Use separate clones for independent data.
- A file in the local `{env, world, players}` shape dropped there lets you test against production data.

### Live storage web UI

[decentraland.org/storage](https://decentraland.org/storage), also Creator Hub **Manage** → three dots next to a published World → **View Storage**. Edits apply to the running scene **without republishing**, and **Export all scene and player data** downloads a backup as JSON or CSV.
- **Scene**: view, edit or delete the shared variables, e.g. to reset a leaderboard.
- **Players**: lists the wallet addresses with stored data; open one from the list or by address (no search by name) to inspect, edit or clear it. Main use is **support**: un-wedge a player stuck in a bad state without redeploying.
- **Environment**: the variables of **SKILL.md** → *Environment Variables*.
