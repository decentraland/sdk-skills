# Server Limits

## Server Resource Limits

A scene cannot raise these limits. Several are enforced by **silently dropping** data or by **terminating the scene** for everyone in it.

| Limit | Value | On breach |
|---|---|---|
| Concurrent requests: `fetch`, `signedFetch` and Storage together | **5** per scene | extra ones wait in a queue, so a burst of slow requests delays saves |
| Memory | **512 MiB** of JS heap, plus **512 MiB** of `ArrayBuffer`s | over the heap limit the scene is terminated |
| Inbound messages per peer | **300** per **1,000 ms** window | excess dropped, not queued |
| Fetch timeout (`fetch` and `signedFetch`) | **15 s** from sending until the whole body has arrived | the call fails and the server never retries (below) |
| Fetch redirects | **not followed** on the server (a client follows them) | request the final URL |
| Fetch response body | **10 MB** (64 MB for a range request) | fetch fails |
| Open WebSockets | **32** concurrent | additional connections rejected |
| Inbound WebSocket message | **1 MiB** | the socket is closed |
| Outbound messages per tick, room messages and CRDT sync together | **512**, or 1,000 RPC calls | the rest of the tick's batch is dropped, not carried over: `binary message not sent: the scene sent 512 messages this tick`, `… the scene made 1000 RPC calls this tick` |
| Room message | **13,269 bytes** | that message is not sent; logged once per scene |

Storage has its own ceilings: **512 KB per value** and **10 MB per World**, shared by every scene in it.

- **Retrying a failed fetch**: retry in scene code only what is safe to repeat (a read, or a write the other side deduplicates by id), a few times at most with a growing delay. The request can have succeeded upstream before the deadline, so blindly retrying a reward `POST` can grant it twice.
- **Memory**: prune per-player state when players leave (`{baseDir}/references/server-patterns.md` → *Free what a player holds with a presence sweep*).
- **CPU**: an unbounded synchronous loop stalls the scene for all players. Spread heavy work across ticks.
