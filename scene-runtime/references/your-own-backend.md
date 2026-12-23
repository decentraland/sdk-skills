# Your own backend: checking a request from a scene

Verifying the signature (ADR-44) proves *who* signed, not *for which scene*. Any scene or smart wearable the player visits can call `getHeaders({ url: 'https://your-server/...' })` with your URL, with no prompt, and send those headers to your server within the time window. So the backend must also check the **signed metadata** (ADR-289). When your own scene builds headers with `getHeaders` for a POST, pass the same `init` (method and body) you will send: without them the headers are signed as a `get` with no body and fail a method check.

- **Identity from the headers only.** The player is the address at the start of the verified auth chain (`x-identity-auth-chain-0`, whose `payload` is the signer address), never an `address`, `name` or `score` field in the body. A score or time the client sends is the client's claim: record the start and finish on the server and time it there (**multiplayer-sync** → *REST API and Signed Fetch*).
- **Scene id.** This is what binds a request to your scene: accept the scene id of your current deployment. It changes on every publish, so look it up from the content server (cache it, re-check on a mismatch) and accept recent ids for a short grace period so players who haven't reloaded still get in. Don't keep a hand-written list; one forgotten update after a publish locks everyone out.
- **Realm.** On a World, also pin the realm (`realm.serverName` is the World name); parcel coordinates prove nothing there. A Genesis City scene is reached through several realms, so a fixed realm allow-list can lock players out.
- **What proves nothing.** The signer is always `decentraland-kernel-scene`, for every scene and wearable on both clients: checking it only rules out non-scene signers. The request host is not part of the signed text.
- **A smart wearable worn inside your realm** signs with that realm too. Decide whether it may act as your scene; if not, tell them apart by the signed scene id.
- **Body.** The signed text covers the body only through `metadata.hashPayload`, the SHA-256 hex of the UTF-8 body. When `hashPayload` is present **and non-empty**, compare it with `sha256(body)` and refuse a mismatch; otherwise valid headers can be sent with a different body. (The desktop client writes an empty string, not null, when there is no body.) `@dcl/crypto-middleware` does not check it for you. When it is absent, as on every phone request, nothing binds the body: for calls that change state, carry a nonce or single-use ticket in the body, or make the call idempotent.
- **Time.** Accept seconds of clock skew, not minutes, in both directions: `@dcl/crypto-middleware` only refuses expired timestamps, so also refuse one more than a few seconds in the future. Then remember used signatures for their lifetime so one can't be replayed.
- **The two clients sign different metadata.** The mobile client sends no `hashPayload`, and always sends `isGuest: false` and `tld: "org"` (`network` is `"mainnet"` on both clients). So verify `hashPayload` when present rather than requiring it (requiring it refuses every phone player), and don't rely on `isGuest` to tell guests apart on phones.
- **Roll it out log-only first.** Log what the check *would* refuse across at least one real publish, on desktop and mobile, before enforcing it, with each request's client and which metadata fields it carried.

## Sessions, hosts and secrets

- Keep a signed-in session's limits per wallet rather than per connection: one wallet can open many sockets.
- Make any ticket you hand out single-use, and send it in the first socket message rather than the URL.
- Check what your **host** logs, not only your own log lines: request logs can keep each player's IP, approximate location and the full URL.
- Fail closed: if a secret or setting the backend needs is missing, refuse everyone instead of treating everyone as verified.
- Keep test-only sign-ins behind `isPreview` in the scene *and* a check on the server. A switch that fakes server replies for offline testing follows `isPreview` too, never a constant someone must remember to flip before deploying.
