# Explaining the game: rules, tutorials, instruction signs

Two anti-patterns are constant in generated games, and both lose players before the first interaction:

- **The rules pop-up**: an intro modal with dense paragraphs on every mechanic, scoring rule and control. Players dismiss it unread. If there is a pop-up, it is one goal line plus one control line plus one picture or diagram. Everything else is learned by playing.
- **The in-world rulebook**: the same paragraphs on a board in the scene, too small and too long to read in-world. One idea per sign, large `fontSize`; put the rest into the level design.

Show instead:

- Make the first target unmistakable: a glowing, animated or oversized object in the player's opening sightline.
- Teach one mechanic by letting the player do it once safely (tutorial gate, practice target) before the real game starts.
- Use `hoverText` on interactive entities as the just-in-time instruction.
- Use an image or diagram (a `uiBackground` texture or an in-world plane) for spatial or sequence rules and values ("red gems = 1, blue = 5").
- Deliver anything longer through an NPC or a dialog one message at a time, skippable, or as timed announcements at the moment they matter.

Text budget: intro panel ≤ 5 lines of ≤ 8 words; sign ≤ 10 words; hint ≤ 1 sentence. If a rule needs more, redesign the mechanic or show it with visuals.
