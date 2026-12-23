# Recovering from a dead data layer or a broken spawn-point write

Read this when `assets/scene/main.composite`'s mtime did not advance across a batch of mutations, when a tool answers with a *data layer stopped* message, or when `scene.json` shows `"position": {}` in a spawn point.

The **data layer** holds the editor's engine and writes `main.composite`. Under the Bevy renderer it is a separate child process that the Hub supervises; under Babylon it runs inside the inspector iframe and nothing watches it.

## The Hub noticed the exit (Bevy)

| Message | Meaning |
| --- | --- |
| *"The scene's data layer stopped unexpectedly, so nothing was read or changed. …"* | Every tool, while it is down |
| *"The scene's data layer stopped while applying this change, so it was not saved. …"* | A write caught in flight |
| *"The scene stopped unexpectedly and was reloaded. Changes from the last few seconds may not have been saved."* | Toast: the editor restarted the scene |
| *"The scene keeps stopping unexpectedly. …"* | It gave up after three crashes in a row (a run that served for a minute resets the count): go to Recovery |

Stop writing, wait for the reload, compare the composite on disk with what you sent, and re-apply only what is missing.

## The silent case (Babylon, or an exit the Hub did not catch)

- `set_component`, `create_entity`, `place_smart_item` and friends all still return success.
- `scene_state` / `entity_detail` keep returning the **pre-crash** values, so a read-back only confirms the old snapshot.
- `editor_screenshot` returns a blank image.
- `get_scene_metrics` returns zeros, which it does under a healthy Bevy renderer too. The mtime check is the reliable tell.

## Recovery (the user's; your in-memory edits are lost)

No tool restarts the data layer.

1. Stop writing.
2. Grep the Creator Hub main log (macOS: `~/Library/Logs/creator-hub/main.log`; Windows: `%APPDATA%\creator-hub\logs\main.log`) for the crash line, which can sit inside a very long one: `grep -n "exit code=1\|reading 'deserialize'" main.log`. It looks like `Exiting "sdk-commands start … --data-layer" … exit code=1`.
3. Tell the creator to **close and reopen the scene** in the Creator Hub.
4. **Re-apply every mutation made since the crash**: compare against the composite on disk to find where the truth stops.
5. Leaving the editor page also kills that scene's preview server, so after the reopen the creator presses **Play** again (or you call `launch_preview` again) before expecting anything new in-world.

## Spawn points that came out as `"position": {}`

Close the scene in the Hub and fix `scene.json` by hand. On the next open the data layer re-seeds the scene metadata from `scene.json`, so the hand edit wins; the same holds for any other scene setting edited with the scene closed.

The cause is a bare number written into the component's `$case` slot, for example by a hand `set_component`. On `@dcl/ecs` older than 7.28.0 it kills the data layer instead (`TypeError: Cannot read properties of undefined (reading 'deserialize')`). `set_scene_settings` converts spawn axes, so a fresh `{}` after a write through it is a Hub bug: report it with **report-sdk-issue**.
