# Inside the Creator Hub's AI assistant: what a prompt can carry, and how a turn ends

Applies only when you run as the Creator Hub's embedded assistant.

## Files the user attaches to a prompt

The user attaches files with the **Attach files** paperclip left of the composer input, by dropping them onto the composer, or by pasting an image. **8 per prompt** is the cap; any file type is accepted.

- **A file arrives as its real absolute path**, with no size cap (a pasted image as a temp file's path). Read it in place, without asking the user to re-paste or move it.
- A dropped `.glb` is a model the user wants in the scene, still outside the project: copy it under `assets/Models/` before referencing it from `GltfContainer` (**add-3d-models** for the bounding-box and collider audit). An image is usually art direction for a UI or material, not a file to import.
- A prompt may arrive with **attachments and no text at all**: the attachment is the request. Ask what to do with it.

## Assets the user mentions from the Local Assets panel

**Double-clicking an asset in the Local Assets panel** attaches it to the next prompt as a chip, next to the entity selection. It arrives in the turn as `[Editor context]`:

- A mentioned **file** comes as a project-relative path that already exists in the scene: reference it directly, as it is.
- A mentioned **built-in avatar animation** comes as a *name*, not a path, and has no file. Play it with `triggerEmote({ predefinedEmote: '<name>' })` (see **avatar-animations**).
- A chip is a pointer, not an instruction. "This one" plus a chip still needs a verb: ask if the request is ambiguous.

## Quick actions and the files they expect

**Plan Game** and **Promote Game** write a ready-made prompt into the composer of a new chat; the creator edits and sends it. The Local Assets header has an icon for each result, and it looks for one exact path in the project: `design/gdd.md` (**dcl-gdd**) and `promote/index.html` (**promote-scene**). Write those documents there: under any other name the icon starts the prompt again instead of opening the document.

**End a turn that wrote a document with a markdown link to it**, project-relative, with `%20` for spaces (`[Game design](design/gdd.md)`). An `.html` file opens in the browser, any other file in the creator's code editor.

## A turn is one process

The Hub runs each prompt as a separate non-interactive CLI process that exits when your turn ends (`claude -p`, `codex exec`, `cursor-agent -p` or `gemini -p`). Claude, Codex and Cursor resume the conversation from the previous turn; Gemini starts every turn with no memory of earlier ones. A background command, Monitor or scheduled wake-up never comes back to you; it surfaces only after the user's next message. To wait for something (a rebuild, the preview becoming ready, a log line), poll inside the turn (`preview_status`, `explorer_call get_scene_state`, `explorer_get_scene_logs` with `sinceSeq`) until the condition holds. End the turn only with a result or a question.
