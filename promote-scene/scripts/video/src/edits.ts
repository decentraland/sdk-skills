/**
 * EDIT DECISION LISTS: one entry per post video. The composition id is the post id (promote/posts.json),
 * so `npx remotion render footage-02 ../videos/footage-02.mp4` renders that post's video.
 * All times are seconds from the start of the video. Paths are relative to public/, which links to the
 * kit's folders: images/ (renders, keyart, social), logo/, footage/ (recordings), clips/ (Blender camera
 * moves), music/ (licensed for this use; downloads listed in music/CREDITS.md), fonts/ (optional, see lib/fonts.ts).
 *
 * Sources, best first:
 *   { video: "footage/wind-take2.mp4", trimStart: 3.2 }   a recording from the Explorer (zoom: 1.15 pushes a HUD bar out of frame)
 *   { video: "clips/hero.mp4" }                           render_shots.py -- clip <shot>
 *   { image: "images/renders/hero.png", move: "push" }    a kit still with slow camera motion
 *   { placeholder: "RECORD: the turbine spinning up" }     nothing exists yet (shows a labelled slate)
 * A kit image that is not on disk yet (key art before compose_social.py, the lockup before make_logo.py)
 * renders a "MISSING: <file>" slate instead of failing the render.
 */
import { KIT, SLUG, type Ratio, type Text } from "./lib/config";

export type Source =
  | { video: string; trimStart?: number; rate?: number; focus?: [number, number]; zoom?: number }
  | { image: string; move?: "push" | "pull" | "left" | "right" | "up" | "down"; focus?: [number, number] }
  | { placeholder: string };

/** How a shot arrives: hard cut, cut + camera slam, white flash, dip from black, horizontal whip. */
export type Fx = "cut" | "punch" | "flash" | "dip" | "whip";

export type Shot = {
  from: number;
  to: number;
  src: Source;
  fx?: Fx;
  /** Small lower-third label for the whole shot (a mechanic, a UI callout). */
  caption?: Text;
  /** CSS filter for the look, e.g. "saturate(0.7) contrast(1.15)". */
  grade?: string;
};

export type Card = {
  /** Use \n for line breaks. About 6 words per card, verbatim lines from the post. A { lang: text } map with `langs`. */
  text: Text;
  from: number;
  to: number;
  /** true: over the picture; false (default): on black, between shots. */
  over?: boolean;
  size?: "md" | "lg" | "xl";
  /** "text" (default), "accent" (brand.accent from posts.json) or any CSS colour. */
  color?: string;
  pos?: "center" | "lower";
  /** fade: slow and creeping; slam: lands on a beat. A card with from: 0 is fully on screen at frame 0 either way (the thumbnail). */
  anim?: "fade" | "slam";
  /** An image from the kit (e.g. the logo) shown instead of the text, same timing and animation: a logo slam on the drop. */
  image?: string;
};

export type EndCard = {
  from: number;
  /** Transparent wordmark or the lockup on black, e.g. "logo/<slug>_lockup_on_black.png". */
  logo: string;
  /** One line under the logo: the tagline, "Coming soon", a date. */
  line?: Text;
  /** The line on landscape (16:9, desktop) frames when it must differ, e.g. a call to action that does not name the mobile app. */
  lineLandscape?: Text;
  /** The jump link, or "" / omitted when not published. */
  link?: string;
  /** Optional key art shown blurred behind the logo. */
  backdrop?: string;
};

export type Edit = {
  /** Post id from posts.json; becomes videos/<id>.mp4. Letters, digits, dashes and underscores only. */
  id: string;
  /** Total length in seconds. Footage posts 6-15 s; a trailer at most 30 s. */
  duration: number;
  shots: Shot[];
  cards: Card[];
  end?: EndCard;
  /** fadeIn defaults to 0.5 s; 0.03 lets a downbeat at frame 0 land. Music whose licence covers this use: the scene's own audio, a creator-supplied track, or a licensed download (references/video-posts.md > Audio). */
  music?: { file: string; volume?: number; fadeIn?: number; fadeOut?: number; trimStart?: number; loop?: boolean } | null;
  /** One-shot sounds at a given second (a stinger, a chime, an intercom line), same sourcing rule. */
  sounds?: { file: string; at: number; volume?: number }[];
  /** Also register <id>-9x16 (1080x1920) for reels and stories. Same as sizes: ["9x16"]. */
  vertical?: boolean;
  /** Extra sizes, each its own composition laid out natively: <id>-9x16, <id>-1x1 (1080x1080), <id>-4x5 (1080x1350). */
  sizes?: Ratio[];
  /**
   * Language variants, e.g. ["pt", "en"]: every composition is registered once per language with a -<lang>
   * suffix (<id>-pt, <id>-9x16-en), and every Text in the edit must have each language.
   */
  langs?: string[];
};

/** The sizes an edit registers besides its 16:9 composition. */
export const extraSizes = (e: Edit): Ratio[] => [...new Set<Ratio>([...(e.vertical ? (["9x16"] as Ratio[]) : []), ...(e.sizes ?? [])])];

// The example edit below is built from whatever the kit already has (posts.json "images" and make_logo.py's lockup),
// so it renders for any scene; a kit without images, or whose images are not generated yet, gets labelled slates.
// Replace it with this scene's posts.
// Renders first: the composed key art and quote cards already carry the wordmark or a line of text.
const files = Object.values(KIT.images ?? {}).map((i) => i.file).filter((f) => /^images\//.test(f));
const stills = [...files.filter((f) => f.startsWith("images/renders/")), ...files.filter((f) => !f.startsWith("images/renders/"))];
const still = (i: number, move: "push" | "left"): Source => (stills[i] ? { image: stills[i], move } : { placeholder: `RECORD: shot ${i + 1}` });

export const EDITS: Edit[] = [
  {
    id: "example",
    duration: 10,
    vertical: true,
    shots: [
      { from: 0, to: 4, src: still(0, "push") },
      { from: 4, to: 7.5, src: still(1, "left"), fx: "cut" },
    ],
    cards: [
      { text: (KIT.tagline || "YOUR TAGLINE HERE").toUpperCase(), from: 0, to: 3.6, over: true, size: "lg", anim: "fade" },
      { text: KIT.game.toUpperCase(), from: 4.4, to: 7.2, over: true, size: "md", pos: "lower", anim: "slam" },
    ],
    end: { from: 7.5, logo: `logo/${SLUG}_lockup_on_black.png`, line: KIT.link ? "LIVE ON DECENTRALAND" : "COMING SOON", link: KIT.link || "" },
    music: null,
  },
];

export const getEdit = (id: string): Edit => {
  const e = EDITS.find((x) => x.id === id);
  if (!e) throw new Error(`No edit with id ${id} in src/edits.ts`);
  return e;
};
