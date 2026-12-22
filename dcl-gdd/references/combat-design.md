# Combat and boss design

Load when the owner designs or reviews a boss, an enemy moveset, attack warnings, combat phases, co-op difficulty or game feel in a fight. Rules that converged across several shipped Decentraland boss fights (third-person camera, mixed desktop and touch players, latency between players). Turn them into questions or a small test for the owner's game, not a checklist. Implementation: **authoritative-server** → `references/encounters.md` (server-run attacks, lifecycle, parties), **camera-control** (shake, framing), **animations-tweens** (hit-stop), **add-3d-models** → *Following a bone or node* (hitboxes that follow a hand).

## Every attack reads before it hurts

- **Wind-up → active → recovery** for every move. The wind-up is the warning, the active window is the only time it hurts, and the recovery is the punish window, the moment the player is meant to strike back. A move without a recovery teaches players to never attack.
- **The boss stops tracking before impact.** Aim follows the player during the wind-up and locks about 1.5–2 s before the hit lands, enough for a person to react and step out (more on touch). A blow that keeps turning until it lands cannot be dodged, only out-ranged.
- **A warning stays until its hit ends**, and the same shape drives the floor marker and the hit test. What the player sees is exactly what can hit them.
- **The warning's colour names the response**: one hue per counter (jump, dash, leave the area), red reserved for "this will hurt", and the same hues on the HUD and on the touch buttons. The HUD names the counter in words beside the attack's name (`SLAM — JUMP THE SHOCKWAVE`).
- **Account for latency:** on a shared fight the warning must be visible for its full length on every client, so the server publishes the decision ahead of time and clients drop warnings that arrive after the impact (encounters reference).

## Movesets and phases

- **Moveset as data:** each move a row (range, wind-up, active, recovery, cooldown, weight, damage). Tuning becomes editing a table, and a balance simulation can read the same table.
- **Anti-repeat:** draw moves from a shuffle bag, or forbid the same move twice in a row, and open each fight with a fixed, readable opener that teaches the main counter.
- **Pinch phases get faster, not tougher:** later phases cut wind-ups and gaps (a tempo of about 1.0 → 1.08 → 1.2) rather than adding health, so the fight escalates without dragging.
- **Each phase opens with a calm**: a beat with no attacks (a roar, a transformation) so players notice the change and regroup.
- **Damage cannot skip a phase:** a hit that would cross a phase threshold stops at it, so every player sees every phase and its opener.
- **Weak spots close after a share of damage**, so nobody camps one position for the whole fight.

## Co-op scaling and mercy

- **Boss health scales with the party**, less than linearly (about ×1.0, 1.45, 1.8, 2.2 for 1–4 players). When teammates fall, the survivors' hits count for more, so a lone survivor can still finish.
- **Hidden mercy after repeated losses:** after each loss in a row, lengthen the warnings and slow the boss slightly, and reset on a win. Players feel they improved; announce nothing.
- **Accessibility options** as player settings: steady camera (no shake), soft flashes, larger text, aim assist, slower game speed. Name them plainly and remember the choice in the player's save.
- **A short route for reviewers and testers** (a judge mode, a phase select) lets someone see the whole fight in minutes; keep it behind a flag or an explicit choice so it never changes the normal game.

## Game feel without engine support

The player's camera cannot be shaken and the engine offers no hit-stop, so build feel from what the scene owns:

- **Hit-stop:** freeze the boss's clip and the game clock for 0.06–0.26 s on a heavy hit.
- **Shake what the scene owns:** a scene camera's rotation, or the HUD, for the blow; never the player with impulses.
- **Impact frame:** a white flash on critical hits only, so it keeps its meaning (and stays inside the photosensitivity rules: **lighting-environment** → *RULE: Photosensitivity*).
- **Damage numbers** from a pool of billboarded text entities, not new entities per hit.
- **Every impact sound pairs with a particle burst** at the same point, and every particle burst with a sound.
- **Test the fight with bots** that have human reaction times and aim error (**scene-runtime** → `references/testing.md`), and with a real phone: warnings tuned on a desktop are often too short on touch.
