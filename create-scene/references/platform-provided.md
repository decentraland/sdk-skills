# What a Decentraland scene is, and what the Explorer already provides

## A scene is a place in a shared, continuous world

- **No startup screen**: the scene is always live and players walk in from adjacent parcels. It must be meaningful the instant a player arrives.
- **No forced endings**: you cannot force a "game over" state; players leave at any time by walking away or teleporting. Design loops for drop-in / drop-out.
- **Cannot remove players**: no API ejects a player from a scene. You can teleport a player within the scene; teleporting outside it needs their consent (they must accept the prompt). Handle misbehaving players with game mechanics. If the scene has admin players, admins can ban other players manually.
- **Always on display**: players outside your parcel can see into it, and neighboring scenes are visible from yours. Make it look inviting from the boundary.
- **Shared space**: other players are always potentially present, and even a "single-player" puzzle is witnessed by others.

## The platform already provides this — don't rebuild it by default

Do not plan, scope or build a scene version of these unless the design genuinely needs a different one:

| Provided by the Explorer | So the scene does NOT need |
|---|---|
| Identity: wallet + display name (`getPlayer()?.name`, `.userId`, `.isGuest` from `@dcl/sdk/players`) | A login, account or "enter your nickname" screen |
| Name tags above every avatar, and a profile **passport** on click | Floating player-name labels. For a rank/team plate, add an `AvatarNametag` (see **player-avatar**) |
| Text chat, voice chat (nearby, private and community calls), friends list and requests, user blocking | A chat box, a friends list, a mute/block feature |
| Emote wheel with default + owned emotes | An emote menu (to trigger one from gameplay: `triggerEmote` / `triggerSceneEmote`) |
| Avatar customization from the backpack (wearables) | A dress-up / character-creator screen |
| Loading screen while the scene downloads | A loading screen or progress bar |

**A scene can override any of these as a deliberate choice**, not a reflex carried over from standalone games:

- Hide all avatars and/or name tags in a zone: `AvatarModifierArea` with `AMT_HIDE_AVATARS` / `AMT_HIDE_NAMETAGS`, plus `AMT_DISABLE_PASSPORTS`. Then show your own body at the player's position (a model that follows the player, **npcs**); other players see it only if you sync it yourself.
- Keep the player's avatar and only change what it wears (a costume, a uniform, other colors): **player-avatar** → *Dress the Player*.
- Silence voice chat on the scene: scene settings restrictions / `featureToggles.voiceChat` (`{baseDir}/references/scene-json.md` → Feature Toggles).
- Show a custom start or title screen. Without one, the player starts playing on arrival, which is a feature. If you add one, gate it on the loading screen lifting (`EngineInfo.sceneHidden`, pattern in **scene-runtime**) and keep it to one tap.
