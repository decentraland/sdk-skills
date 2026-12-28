# Third-party realtime client in a scene

Wiring a browser-oriented realtime client library (a Colyseus SDK or similar room/state-sync client) into the scene runtime. The library's own API is per version: check every call below against the version the scene pins.

**Default to the Decentraland Multiplayer Server (authoritative-server).** It needs no hosting, shares the scene's code and components, and knows each player's wallet. Add a third-party realtime backend only for a concrete reason, such as an existing game server or state shared with another client outside Decentraland.

## 1. Supply the globals the library expects

The scene runtime is not a browser: it has `fetch`, `WebSocket`, `console` and the timers, and little else. The table of which global exists on which client is in **scene-runtime** → *Runtime globals*.

Steps:

1. Search the library's bundle for what it touches at load and on your code path: `new URL`, `URLSearchParams`, `Headers`, `XMLHttpRequest`, `btoa`, `TextEncoder`.
2. Put the polyfills in `src/polyfills.ts`, each guarded so a native global wins (`if (typeof globalThis.URL === 'undefined') …`), and call `polyfillTextEncoder()` there if the library needs a codec.
3. Make `import './polyfills'` the first line of `src/index.ts`: modules evaluate in import order, so the library's module-scope code then sees them.
4. Create the client only in the client branch (`!isServer()`, from `main()`). The scene ships one bundle, so the library also loads on the Multiplayer Server.

Example (Colyseus SDK 0.17.x, read in its source): the client constructor parses the endpoint with `new URL(...)` and reads `url.searchParams`, and its HTTP layer builds `Headers`; it falls back to `XMLHttpRequest` only when there is no `fetch`.

**WebSocket in the scene.** The desktop socket has only the four `on*` handler properties, ignores `protocols`, and closes with no `code` or `reason` (**scene-runtime** → *WebSocket*). What that means for a library: one that listens with `addEventListener` hears nothing; one that decides from the close code whether to reconnect treats every desktop close as final, and may never see an abrupt drop as a close. Watch errors too, and keep an application-level heartbeat.

## 2. Identity: matchmake with `signedFetch`

The library's own HTTP and socket carry no player identity. Do the matchmaking request yourself with `signedFetch`, so the backend takes the wallet from the verified headers (**scene-runtime** → *Your own backend*), and hand the seat it returns to the library.

```typescript
import { signedFetch } from '~system/SignedFetch'
import { Client } from '@colyseus/sdk'          // the version the scene pins
import { GameState } from './gameState'         // the room's state schema class

const SERVER = 'https://example.com'

async function joinRoom() {
  // 1. Signed identity -> a short-lived, single-use token
  const auth = await signedFetch({ url: `${SERVER}/auth-token`, init: { method: 'GET' } })
  if (!auth.ok) throw new Error(`auth ${auth.status}`)
  const { token } = JSON.parse(auth.body)
  // 2. Reserve a seat, token in the body (never the URL)
  const res = await signedFetch({
    url: `${SERVER}/matchmake/joinOrCreate/game_room`,
    init: { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token }) },
  })
  if (!res.ok) throw new Error(`matchmake ${res.status}`)
  // 3. The library opens the socket for the reserved seat
  return new Client(SERVER).consumeSeatReservation(JSON.parse(res.body), GameState)
}
```

- Keep the token's lifetime to seconds and accept it once.
- `signedFetch` sends the body string as given. The desktop client's plain `fetch` accepts only JSON text as a body (**scene-runtime** → *HTTP*), so send anything else through `signedFetch`.
- **The room server validates everything itself.** The authoritative-server rules do not reach a third-party server automatically: bind the seat to the wallet taken from the signed headers, never to an address in the message; decide outcomes on the server from intents; and check every message with `Number.isFinite` on numbers, per-wallet cooldowns and caps (**authoritative-server** → *Never trust the client*).
- The server URL ships in the scene's public bundle, so anyone can call it directly: a hidden address protects nothing.

## 3. Remote players' visuals from state changes

- **Send targets and phases, not positions per frame.** A thrown object's target is sent once at the throw and once where it lands; every client animates the flight itself with a `Tween`.
- **Coalesce field listeners.** One logical value split over fields (`x`, `y`, `z`) fires a listener per field. Mark it dirty in each and apply it once, in a system or a single `timers.setTimeout(apply, 0)`.
- **Accept fields in any order.** A field can arrive in an earlier patch than the phase that uses it: store it, and apply it when the phase arrives.
- **Late joiners see the current phase.** Start tracking a player on any active phase, not only on the transition into it.
- **Replay on subscribe.** A collection add-listener may fire for every entry already present when it is registered (`@colyseus/schema` 4.x `onAdd` does unless its last argument is `false`). For entries that are events (an effect that just fired), turn the replay off and draw existing entries as state, or a rejoin replays every effect as new.
- **Guard delayed callbacks.** Capture the action's id when a timer or tween-end starts, and return if it changed or the player's pooled slot was released meanwhile (**scene-runtime** → *Timers*).
- **Bound the cost.** Cap the number of tracked remote players, pool their props, and release a player's visuals when their address leaves the visible set (**authoritative-server** → `references/server-patterns.md` → *Free what a player holds with a presence sweep*, client half).

## 4. Connection lifecycle

- **Set "initialized" only after the connection exists**, and clear it on disconnect (`networking-patterns.md` → Reconnection).
- **Tell a deliberate leave from a drop.** Log the close `code` and `reason`, never the whole room object. Colyseus SDK 0.17.x reconnects by itself (`room.reconnection`, `onDrop`, `onReconnect`) only for close codes 1001, 1005, 1006 and 4010, and calls `onLeave` for any other; the desktop socket sends no code (section 1), so on desktop expect `onLeave` or `onError` where a browser would reconnect, and drive the retry yourself.
- **When the library gives up, the player hears it.** Show a message with a retry button (or a retry with backoff), and release anything waiting on the server, such as a loading screen, on failure as well as success.
- **Re-fetch authoritative state after every reply, refusals included** (`networking-patterns.md` → *Every refusal must undo the prediction*). Name local-only helpers so they read as predictions (`spendItemOptimistic`).
- **One network module.** Only it calls `fetch`, `signedFetch` or the library; features subscribe to it.
- **Shared polling services count their users.** `start()` increments a count and `stop()` clears the interval only when it reaches zero; a second `start()` awaits the first one's in-flight fetch. A boolean lets one feature's `stop()` kill polling another still needs.
- **A mock-server switch follows `isPreview`**, never a hand-edited constant: a constant left on ships a scene that talks to no server.

## 5. Next to a Multiplayer Server

A rule that needs facts held by both backends is enforced by neither: **authoritative-server** → *A second backend beside the Multiplayer Server*.
