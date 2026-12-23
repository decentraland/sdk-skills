# The kit page (`promote/index.html` + `kit-data.js`)

How the page is built and what each part does. Read it before changing the template, debugging the page, or explaining a button to the creator.

- One template, no scene content in it; it works offline. `build_kit.py` writes `window.KIT = {...}` from `posts.json`, so copy edits never touch the HTML.
- Images are embedded as data URIs downscaled to 1200 px (logos 900 px). On `file://`, `fetch()` and canvas reads of sibling files are blocked, so this is what makes the page work offline and makes **Copy image** work (`navigator.clipboard.write([new ClipboardItem({'image/png': blob})])` from a canvas). Download links point at the full-size files. `kit-data.js` comes out at roughly 100–130 KB per image (about 1 MB for the 9-image example, 1.8 MB for a 14-image kit).
- **Six tabs** in the header, kept in the URL hash (`#reddit`). Empty Reddit or Shorts tabs say what to add.
  - **Audience** opens first: the assumptions callout, the audience rows with a source badge each, a venue card per community (rules, how to walk in, a link that jumps to its post), and the **Plan** with the five checks as checkboxes.
  - **X / Twitter** and **Instagram**: kind filter chips and the general posts as mockups; `ig_image` swaps in a square or portrait image.
  - **Reddit**: one mockup per `reddit` post with "why here", the sub's rules and the "modelled on" links; Copy title / Copy body; no hashtags.
  - **YouTube Shorts**: a 9:16 phone per `short` post with the hook over the image or the rendered video, the beats, an editable hook field; Copy title / Copy description / Copy hook + captions, and Copy video prompt for a vertical ≤ 60 s cut.
  - **Brand & assets**: logos, images, videos, the recording tips, the AI video note.
- Shared by every tab: the hashtag toggle (none / core / all; skipped when a post already has hashtags, never applied to Reddit posts); editable text with Reset; a character counter under each post (every URL counts as 23 characters, as on X; warns over 280; Reddit titles over 300 and YouTube titles over 100) and a link to the image file; Copy text (copies the edited text as shown in the preview) / Copy image / Download.
- **Footage cards**: **Copy video prompt** puts a ready-made request on the clipboard (post id, caption, footage note, length and format rules, footage ladder, output path) to paste to any AI coding assistant opened in the scene folder; it names the kit files to read when this skill is not installed.
  - When `videos/<post id>.mp4` exists the card plays it (`<video>` loads sibling files on `file://`, so nothing is inlined), adds **Download video** and relabels the prompt button "Copy prompt to redo video"; Instagram mode plays `<post id>-9x16.mp4` if present. A **Videos** section lists every file in `promote/videos/`.
  - A marker `promote/videos/<post id>.rendering` (written by `build_kit.py --rendering`, removed by `--done`) shows a spinner and "Video in the making"; the page re-reads `kit-data.js` every 30 s, so the spinner turns into the video by itself.
- Badges on a card's head: the event phase on `event` posts, the language code on a post written in another language than the kit's (its `gloss` shows under the preview and is never copied; its hashtags come from `hashtags.by_lang`), and `posted <date>` once the creator has posted it. `{WHEN}` is filled from `event.when`.
- With `"link": ""` the page shows "not published yet" and highlights `{LINK}` in every post. Rebuild after deploying.

## The README (`promote/README.md`)

Written last, from the folder as it is (SKILL.md step 10). Contents, in this order:

- What each file and folder is, and which source every image came from (in-world still or Blender render).
- The link, and the regenerate commands in run order.
- Notes: what could not be captured or rendered; inspirations kept out; asset credits; a Rights note per `{baseDir}/references/brand-and-ip.md`.
- The marketing package: which items are done, in the kit, on the shot list or missing (`{baseDir}/references/marketing-package.md`), and the creator's social handles from step 4 (`[CHECK]` when not given).
- Event banners and the event listing, when there is an event.
