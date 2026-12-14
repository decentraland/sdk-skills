# promote-scene tool version: 2026-12-14
# Builds the marketing kit's data file and plain-text copies from promote/posts.json.
# Copy to <scene>/promote/tools/build_kit.py; re-run after every edit to posts.json or any image.
#   python3 promote/tools/build_kit.py
#   python3 promote/tools/build_kit.py --rendering <post id>   also writes videos/<post id>.rendering (UTC start time) first
#   python3 promote/tools/build_kit.py --done <post id>        also deletes that marker first (the video is in place)
#   (the id must be a post in posts.json; --done warns when that post's video file is still missing)
#   python3 promote/tools/build_kit.py --skill <the skill's scripts folder>   also compares every tool copied into
#                                the kit (promote/tools/, index.html, video/) with the skill's current one, by the
#                                "tool version" line each carries, and warns about the copies that are older
# After the warnings it prints NOTE lines on the kit's state: an unpublished link, coming-soon posts left after
# publishing, and source files (scene.json, design/, README) edited after posts.json.
# Needs Pillow. ffprobe (part of ffmpeg) is optional: without it videos are listed without size and length.
# Windows: run with `python` or `py -3` if `python3` is not on PATH.
# Writes:
#   promote/kit-data.js          window.KIT = {...}: posts + images and logos embedded as data URIs
#                                (downscaled), so index.html works from file:// and "Copy image" works
#                                (fetch() and canvas reads of local files are blocked on file://).
#   promote/copy.md              the scene-description rewrites (short/long, events; not shown on the page), the audience (who, where
#                                they are, sources and assumptions), every post as plain text ({LINK} filled in
#                                when the game is published; Reddit posts with sub, title and rules; Shorts with
#                                hook and beats), and the first-20-players plan with its stop rule
#   promote/footage-shotlist.md  what to record: the Foundation's screenshot/trailer asks (DEFAULT_TIPS),
#                                the scene's own tips, then one entry per footage post
# Videos: a post video rendered to promote/videos/<post id>.mp4 (and an optional <post id>-9x16.mp4) is picked
# up by file name and embedded on the page (<video> plays sibling files on file://; nothing is inlined).
# A post can also name its file explicitly with "video": "videos/<file>.mp4" in posts.json.
# While a post's video is being made, a marker file promote/videos/<post id>.rendering (content: the UTC start
# time) makes the page show a spinner on that card; delete it when the video is in place. The page re-reads
# kit-data.js every 30 s, so run this script when the marker is written and again when the video lands
# (--rendering / --done do both steps in one command, on any OS).
import os, re, sys, json, base64, io, subprocess, shutil, time
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, 'promote')
data = json.load(open(os.path.join(P, 'posts.json'), encoding='utf-8'))
problems = []
ID_OK = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]*$')   # post ids name files (videos/<id>.mp4, the Remotion composition)
for p in data.get('posts', []):
    if not ID_OK.match(str(p.get('id', ''))):
        problems.append('post id %r: use letters, digits, dashes and underscores only (it names files)' % p.get('id'))
VERSION_RE = re.compile(r'promote-scene tool version: (\d{4}-\d{2}-\d{2})')
# kit copy -> the skill's file, relative to its scripts folder; tools/*.py map to the same name
RENAMED = {'index.html': 'kit-template.html', 'video/src/Root.tsx': 'video/src/Root.tsx'}
NOT_TOOLS = {'tools/takes.py'}   # the scene's own takes, written from takes.example.py: never "stale"
KEEP = {'tools/render_shots.py': 'keep your per-scene settings and SHOTS section, take the rest',
        'video/src/Root.tsx': 'replace video/src/ and package files, keeping your src/edits.ts'}


def tool_version(path):
    """The date on a file's "tool version" line, '' when it has none, None when the file is missing."""
    try:
        m = VERSION_RE.search(open(path, encoding='utf-8', errors='replace').read(6000))
    except OSError:
        return None
    return m.group(1) if m else ''


def stale_tools(skill):
    """Warn about every copied tool older than the skill's current file."""
    if not os.path.isfile(os.path.join(skill, 'build_kit.py')):
        problems.append('--skill %s: no build_kit.py there; pass the skill\'s scripts folder' % skill); return
    tdir = os.path.join(P, 'tools')
    copies = ['tools/' + f for f in sorted(os.listdir(tdir)) if f.endswith('.py')] if os.path.isdir(tdir) else []
    n = 0
    for rel in [c for c in copies if c not in NOT_TOOLS] + ['index.html', 'video/src/Root.tsx']:
        mine = tool_version(os.path.join(P, *rel.split('/')))
        theirs = tool_version(os.path.join(skill, *RENAMED.get(rel, rel[len('tools/'):]).split('/')))
        if mine is None or not theirs:   # not in this kit, or not a tool the skill ships
            continue
        n += 1
        if mine < theirs:
            problems.append('promote/%s is %s; the skill now has %s. Copy the new one in%s' % (
                rel, mine or 'from before versions were recorded', theirs, ' (%s)' % KEEP[rel] if rel in KEEP else ''))
    print('tool copies checked against the skill:', n)


KNOWN = {'--rendering', '--done', '--skill'}   # an option this copy does not know is an error, never ignored
unknown = [a for a in sys.argv[1:] if a.startswith('--') and a not in KNOWN]
if unknown:
    sys.exit('unknown option(s) %s; this build_kit.py takes %s' % (', '.join(unknown), ', '.join(sorted(KNOWN))))
if '--skill' in sys.argv:
    i = sys.argv.index('--skill') + 1
    if i >= len(sys.argv) or sys.argv[i].startswith('--'):
        sys.exit('--skill needs the skill\'s scripts folder')
    stale_tools(sys.argv[i])
for flag in ('--rendering', '--done'):   # marker handling, so the video workflow needs no date/rm commands
    if flag in sys.argv:
        i = sys.argv.index(flag) + 1
        if i >= len(sys.argv) or sys.argv[i].startswith('--'):
            sys.exit('%s needs a post id, e.g. %s footage-02' % (flag, flag))
        pid = sys.argv[i]
        post = next((p for p in data.get('posts', []) if p.get('id') == pid), None)
        if post is None or not ID_OK.match(pid):   # a typo gets no marker; "../x" cannot write outside videos/
            sys.exit('%s %s: no post with that id in posts.json (ids: %s)'
                     % (flag, pid, ', '.join(str(p.get('id')) for p in data.get('posts', [])) or 'none'))
        marker = os.path.join(P, 'videos', pid + '.rendering')
        if flag == '--rendering':
            os.makedirs(os.path.dirname(marker), exist_ok=True)
            open(marker, 'w', encoding='utf-8').write(time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
            print('marker written:', marker)
        else:
            if os.path.exists(marker):
                os.remove(marker); print('marker removed:', marker)
            vfile = post.get('video') or 'videos/%s.mp4' % pid   # a post may name its own file with "video"
            tall = 'videos/%s-9x16.mp4' % pid
            if not any(os.path.exists(os.path.join(P, f)) for f in (vfile, tall)):
                problems.append('--done %s but neither %s nor %s exists' % (pid, vfile, tall))
MAXW = 1200        # preview width for embedded images; Download always uses the full-size file
LOGO_MAXW = 900
# How to record clean footage, then the Decentraland Foundation "New Experience: Marketing Requirements"
# asks that need in-world capture (avatars cannot be rendered). Always written first in the shot list.
# U and N: unity-explorer UpdateShowHideUIInputSystem and the ToggleNametags shortcut.
# https://app.notion.com/p/decentraland/New-Experience-Marketing-Requirements-38b5f41146a580f1bd93c86f8f1ca96d
DEFAULT_TIPS = [
    'Before recording: in the Explorer press U to hide its interface (press it again to hide the game\'s own UI too) and N to hide nametags, then wait 3 s for the notice to fade. Enter or opening the map brings the UI back.',
    'Required: one clean in-world 16:9 screenshot, 1920x1080 or larger, with no text or overlays, just gameplay with people playing.',
    'Recommended: 2-4 more 16:9 gameplay stills, at least 1920x1080, for social posts, the newsletter and press.',
    'Trailer (strongly recommended): under 30 s, 16:9 1920x1080, with people in motion in the first three seconds.',
    'Trailer vertical cut: 9:16 1080x1920, under 30 s, for mobile and social.',
    'Trailer captions or on-screen text so it works with the sound off.',
]
KINDS = {'launch': 'Launch posts (with link)', 'soon': 'Coming soon', 'footage': 'Footage posts (placeholders)',
         'quote': 'Quote cards', 'bts': 'Behind the scenes', 'event': 'Event posts (announce, countdown, live, recap)', 'reddit': 'Reddit posts (one per venue)',
         'short': 'YouTube Shorts (proposals)'}
PHASES = ('announce', 'countdown', 'live', 'recap')   # event posts, in posting order (events.md)
VIDEO_MAX_SECONDS = 30   # the Foundation's trailer limit; footage posts are shorter still
SHORT_MAX_SECONDS = 60   # Shorts may run to 3 min, but 15-45 s is what travels; the kit caps its own at 60
REDDIT_TITLE_MAX = 300   # Reddit's title limit
SOURCES = ('gdd', 'brief', 'repo', 'creator', 'research', 'assumed')   # audience row sources (audience-and-venues.md)
# "Recruit 20 by hand, then watch" (Find your first 100 players, Decentraland Foundation, Oct 2026)
CHECKS = ['Did they join?', 'Did they get it?', 'Did they enjoy it?', 'Did they return within 7 days?', 'Did they bring anyone?']
DEFAULT_DAYS = [
    'Day 1: find three places where your likely 100 already spend time.',
    'Day 2: collect evidence of what they enjoy, share or complain about.',
    'Day 3: name your 100. Design a game moment or challenge made only for them.',
    'Days 4-5: make contact, invite players, launch one small experiment.',
    'Day 6: watch what players actually do. Follow up with participants.',
    'Day 7: report results (new players -> completed the loop -> came back). Recommend: repeat, change or stop.',
]


def probe_video(path):
    """Width, height, seconds and bytes of a video via ffprobe (None for the first three without it)."""
    info = {'file': os.path.relpath(path, P).replace(os.sep, '/'),   # forward slashes: the page and posts.json use them
             'bytes': os.path.getsize(path), 'w': None, 'h': None, 'seconds': None}
    if shutil.which('ffprobe'):
        try:
            out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                  'stream=width,height:format=duration', '-of', 'json', path],
                                 capture_output=True, text=True, timeout=30).stdout
            j = json.loads(out)
            st = (j.get('streams') or [{}])[0]
            info['w'], info['h'] = st.get('width'), st.get('height')
            info['seconds'] = round(float(j['format']['duration']), 1)
        except Exception as ex:   # a broken file is reported below, not fatal
            problems.append('ffprobe failed on %s: %s' % (info['file'], ex))
    return info


def embed(path, maxw):
    im = Image.open(path)
    w, h = im.size
    if im.width > maxw:
        im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    if im.mode in ('RGBA', 'LA') and im.getchannel('A').getextrema()[0] < 255:
        im.save(buf, 'PNG', optimize=True); mime = 'image/png'          # keep real transparency
    else:
        im.convert('RGB').save(buf, 'JPEG', quality=82, optimize=True); mime = 'image/jpeg'
    return w, h, 'data:%s;base64,%s' % (mime, base64.b64encode(buf.getvalue()).decode())


images = {}
for key, meta in data['images'].items():
    path = os.path.join(P, meta['file'])
    if not os.path.exists(path):
        problems.append('missing image %s (%s)' % (key, meta['file']))
        images[key] = {**meta, 'missing': True}
        continue
    w, h, src = embed(path, MAXW)
    images[key] = {**meta, 'w': w, 'h': h, 'src': src}

logos = []
logo_dir = os.path.join(P, 'logo')
for f in sorted(os.listdir(logo_dir)) if os.path.isdir(logo_dir) else []:
    if f.endswith('.png'):
        w, h, src = embed(os.path.join(logo_dir, f), LOGO_MAXW)
        logos.append({'file': 'logo/' + f, 'w': w, 'h': h, 'src': src})

listing = data.get('listing') or {}
SHORT_MAX = 160   # the Foundation asks for ~140 characters / 1-3 sentences
if not listing.get('short'):
    problems.append('no listing.short (the ~140-character "what you do" description)')
elif len(listing['short']) > SHORT_MAX:
    problems.append('listing.short is %d characters; aim for ~140' % len(listing['short']))
if not listing.get('long'):
    problems.append('no listing.long (max two short paragraphs)')
data['shotlist_tips'] = DEFAULT_TIPS + [t for t in data.get('shotlist_tips', []) if t not in DEFAULT_TIPS]

# Audience: who the kit is for and where they are, every row with its source. Written before the posts.
aud = data.get('audience') or {}
venue_names = set()
if not aud:
    problems.append('no "audience" object: name who this is for and where they are before posting (audience-and-venues.md)')
else:
    def check_row(where, row):
        if not isinstance(row, dict) or not row.get('text'):
            problems.append('audience.%s: a row needs {"text", "source"}' % where); return
        if row.get('source') not in SOURCES:
            problems.append('audience.%s: source %r is not one of %s' % (where, row.get('source'), '/'.join(SOURCES)))
        if row.get('source') == 'research' and not row.get('url'):
            problems.append('audience.%s: a "research" row needs the url it came from' % where)
    for k in ('who', 'not_for', 'insight'):
        if aud.get(k): check_row(k, aud[k])
        else: problems.append('audience.%s is missing' % k)
    for k in ('likes', 'trusts', 'outside'):
        for i, row in enumerate(aud.get(k) or []): check_row('%s[%d]' % (k, i), row)
    if not data.get('hashtags') or not (data['hashtags'].get('core') or []):
        problems.append('no hashtags.core: the page\'s hashtag toggle and copy.md have nothing to add')
    if not aud.get('venues'):
        problems.append('audience.venues is empty: name the subreddit / Discord / meetup the players are in (3-6, each verified this session)')
    for i, v in enumerate(aud.get('venues') or []):
        venue_names.add(v.get('name', ''))
        for need in ('name', 'kind', 'url', 'why', 'rules', 'walk_in', 'verified'):
            if not v.get(need):
                problems.append('audience.venues[%d] (%s): missing %r' % (i, v.get('name', '?'), need))
        if v.get('post') and v['post'] not in {p['id'] for p in data['posts']}:
            problems.append('audience.venues[%d] (%s): post %r does not exist' % (i, v.get('name', '?'), v['post']))
    n_assumed = sum(1 for k in ('who', 'not_for', 'insight') if (aud.get(k) or {}).get('source') == 'assumed') + \
        sum(1 for k in ('likes', 'trusts', 'outside', 'venues') for r in (aud.get(k) or []) if r.get('source') == 'assumed')
    if n_assumed and not aud.get('assumptions'):
        problems.append('audience has %d "assumed" rows but no "assumptions" list: say what you assumed, in plain words' % n_assumed)

plan = data.get('plan') or {}
if not plan:
    problems.append('no "plan" object: the first experiment, the 20 by hand, what "got it" means and the stop rule (audience-and-venues.md)')
else:
    for k in ('experiment', 'first_20', 'got_it', 'stop_rule'):
        if not plan.get(k): problems.append('plan.%s is missing' % k)
    plan['checks'] = CHECKS
    plan['days'] = plan.get('days') or DEFAULT_DAYS
    data['plan'] = plan

# Languages: the kit's own ("lang", default en) and, per venue or post, the language that community writes in.
KIT_LANG = data.get('lang') or 'en'
by_id = {p.get('id'): p for p in data.get('posts', [])}
base = lambda l: (l or '').split('-')[0].lower()   # pt-BR and pt are the same language for these checks
tag_langs = (data.get('hashtags') or {}).get('by_lang') or {}
for i, v in enumerate(aud.get('venues') or []):
    post = by_id.get(v.get('post'))
    if v.get('lang') and post and base(post.get('lang') or KIT_LANG) != base(v['lang']):
        problems.append('audience.venues[%d] (%s) writes in %r but its post %s is in %r: write it in that language, natively'
                        % (i, v.get('name', '?'), v['lang'], post['id'], post.get('lang') or KIT_LANG))
for p in data.get('posts', []):
    if p.get('lang') and base(p['lang']) != base(KIT_LANG) and p['kind'] != 'reddit' \
            and not any(base(k) == base(p['lang']) for k in tag_langs):
        problems.append('post %s is in %r and hashtags.by_lang has no table for it: the page adds no hashtags to it'
                        % (p.get('id'), p['lang']))
    if p.get('lang') and base(p['lang']) != base(KIT_LANG) and not p.get('gloss'):
        problems.append('post %s is in %r without a "gloss": say in %r what it says, so the creator knows what they post'
                        % (p.get('id'), p['lang'], KIT_LANG))

# Event: one dated gathering, its listing for the Events page and the posts around it.
event = data.get('event') or {}
KIT_EVENT_BANNERS = bool(data.get('event_banners')) or os.path.exists(os.path.join(P, 'images', 'social', 'event_1340x670.jpg'))
event_posts = [p for p in data.get('posts', []) if p.get('kind') == 'event']
if event_posts and not event:
    problems.append('event posts without an "event" object: name, when (with UTC), description (events.md)')
if event:
    for k in ('name', 'when', 'description'):
        if not event.get(k): problems.append('event.%s is missing' % k)
    if event.get('when') and 'UTC' not in event['when']:
        problems.append('event.when %r: give the time in UTC and say so ("Saturday 5 December, 20:00 UTC")' % event['when'])
    missing = [ph for ph in PHASES if ph not in {p.get('phase') for p in event_posts}]
    if missing:
        problems.append('event has no %s post (kind "event", "phase": one of %s)' % (' / '.join(missing), ', '.join(PHASES)))
for p in event_posts:
    if p.get('phase') not in PHASES:
        problems.append('post %s: event post needs "phase": one of %s' % (p.get('id'), ', '.join(PHASES)))

videos = []   # every video in promote/videos/, for the page's Videos section
vdir = os.path.join(P, 'videos')
for f in sorted(os.listdir(vdir)) if os.path.isdir(vdir) else []:
    if f.lower().endswith(('.mp4', '.webm', '.mov')):
        videos.append(probe_video(os.path.join(vdir, f)))
by_file = {v['file']: v for v in videos}
rendering = {}   # post id -> start time, from videos/<post id>.rendering markers
for f in sorted(os.listdir(vdir)) if os.path.isdir(vdir) else []:
    if f.endswith('.rendering'):
        path = os.path.join(vdir, f)
        since = open(path, encoding='utf-8').read().strip() or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(os.path.getmtime(path)))
        rendering[f[:-len('.rendering')]] = since
        if time.time() - os.path.getmtime(path) > 3 * 3600:
            problems.append('videos/%s is over 3 hours old: delete it if nothing is rendering' % f)

link_for_count = data.get('link') or 'https://decentraland.org/jump/?realm=example.dcl.eth'   # a placeholder link still costs 23
for p in data['posts']:
    for k in ('image', 'ig_image'):
        if p.get(k) and p[k] not in data['images']:
            problems.append('post %s: unknown image key %r' % (p['id'], p[k]))
    if p['kind'] not in KINDS:
        problems.append('post %s: unknown kind %r' % (p['id'], p['kind']))
    x_len = len(re.sub(r'https?://\S+', 'x' * 23, p['text'].replace('{LINK}', link_for_count).replace('{WHEN}', event.get('when') or '{WHEN}')))   # every URL counts 23 on X
    if x_len > 280 and p['kind'] not in ('reddit', 'short'):
        problems.append('post %s: %d characters on X (over 280 with the link counted as 23); shorten it' % (p['id'], x_len))
    if p['kind'] == 'footage' and not p.get('footage'):
        problems.append('post %s: footage post without a "footage" note' % p['id'])
    if p['kind'] == 'reddit':
        for need in ('subreddit', 'post_title', 'why_here', 'rules_note', 'link_in'):
            if not p.get(need): problems.append('post %s: reddit post without %r' % (p['id'], need))
        if len(p.get('post_title', '')) > REDDIT_TITLE_MAX:
            problems.append('post %s: Reddit title is %d characters (limit %d)' % (p['id'], len(p['post_title']), REDDIT_TITLE_MAX))
        if p.get('subreddit') and venue_names and p['subreddit'] not in venue_names:
            problems.append('post %s: subreddit %s is not in audience.venues (verify it and add it, with its rules)' % (p['id'], p['subreddit']))
        if not p.get('modelled_on'):
            problems.append('post %s: no "modelled_on": find 2-3 posts that worked in %s and record title + url' % (p['id'], p.get('subreddit', 'that sub')))
        for m in p.get('modelled_on') or []:
            if not (m.get('title') and m.get('url')): problems.append('post %s: every modelled_on entry needs title + url' % p['id'])
    if p['kind'] == 'short':
        for need in ('hook', 'beats', 'yt_title', 'footage'):
            if not p.get(need): problems.append('post %s: short without %r' % (p['id'], need))
        if len(p.get('yt_title', '')) > 100:
            problems.append('post %s: YouTube title is %d characters (limit 100)' % (p['id'], len(p['yt_title'])))
        if not p.get('modelled_on'):
            problems.append('post %s: no "modelled_on": find 2-3 Shorts in a format this audience watches, with urls' % p['id'])
    # a rendered video for this post: explicit "video" key, else videos/<id>.mp4 (+ videos/<id>-9x16.mp4)
    vfile = p.get('video') or ('videos/%s.mp4' % p['id'] if 'videos/%s.mp4' % p['id'] in by_file else None)
    if vfile:
        if vfile not in by_file:
            problems.append('post %s: video %s not found' % (p['id'], vfile))
            p.pop('video', None)
        else:
            v = dict(by_file[vfile])
            tall = 'videos/%s-9x16.mp4' % p['id']
            if tall in by_file:
                v['vertical'] = by_file[tall]
            p['video'] = v
            if p['kind'] == 'short':   # a Short is the vertical file itself
                if v['seconds'] and v['seconds'] > SHORT_MAX_SECONDS:
                    problems.append('post %s: Short is %.0f s; keep it under %d' % (p['id'], v['seconds'], SHORT_MAX_SECONDS))
                if v['w'] and (v['w'], v['h']) != (1080, 1920):
                    problems.append('post %s: Short is %dx%d, not 1080x1920' % (p['id'], v['w'], v['h']))
            else:
                if v['seconds'] and v['seconds'] > VIDEO_MAX_SECONDS:
                    problems.append('post %s: video is %.0f s; the Foundation asks for under %d' % (p['id'], v['seconds'], VIDEO_MAX_SECONDS))
                if v['w'] and (v['w'], v['h']) != (1920, 1080):
                    problems.append('post %s: video is %dx%d, not 1920x1080' % (p['id'], v['w'], v['h']))
    elif p.get('video'):
        p.pop('video', None)
    if p['id'] in rendering:   # with a video already there this is a redo: the page keeps playing the old one and says so
        p['video_status'] = {'state': 'rendering', 'since': rendering[p['id']]}
    else:
        p.pop('video_status', None)

out = {k: v for k, v in data.items() if k not in ('images', 'quote_cards', 'keyart')}
out['images'] = images
out['logos'] = logos
out['videos'] = videos
out['built_at'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
wm = next((l for l in logos if l['file'].endswith('_wordmark.png')), None)
out['wordmark'] = wm['src'] if wm else ''
js = 'window.KIT = ' + json.dumps(out) + ';\n'
open(os.path.join(P, 'kit-data.js'), 'w', encoding='utf-8').write(js)
print('kit-data.js', len(js) // 1024, 'KB')

link = data.get('link') or '{LINK}'
game = data['game']


def fill(t):
    """A post's text as it will be posted: the link and the event time filled in when known."""
    return t.replace('{LINK}', link).replace('{WHEN}', event.get('when') or '{WHEN}')


md = ['# %s: social copy' % game, '',
      'Link to the game: %s' % (data.get('link') or '`{LINK}` (not published yet: fill in after deploying)'), '',
      'Hashtags: %s' % ' '.join(((data.get('hashtags') or {}).get('core') or []) + ((data.get('hashtags') or {}).get('extra') or [])), '',
      'Placeholders: `{LINK}` is the game link; `{WHEN}` is the event time; `{N}` and `{DATE}` are yours; `[FOOTAGE]` marks where a clip goes.', '']
if listing:
    md += ['## Scene description', '', 'Proposed `display.description` for the Places card, plus the long description the Foundation marketing package asks for. Not social posts: apply them in scene.json / the Creator Hub scene settings.', '']
    if listing.get('short'):
        md += ['### Short description (%d characters)' % len(listing['short']), '', listing['short'], '']
    if listing.get('long'):
        md += ['### Long description', '', listing['long'], '']
    if listing.get('events'):
        md += ['### Recurring moments (UTC)', '', listing['events'], '']
if event:
    banners = [f for f in ('images/social/event_1340x670.jpg', 'images/social/event_716x1814.jpg') if os.path.exists(os.path.join(P, f))]
    md += ['## Event listing', '', 'For the Events page (https://decentraland.org/events/): anyone can submit, the Foundation reviews it '
           '(usually within hours), and a listing with an empty field may not pass. It can be edited after publishing.', '',
           '- **Name:** %s' % event.get('name', ''), '- **When:** %s%s' % (event.get('when', ''), ' · ' + event['duration'] if event.get('duration') else ''),
           '- **Repeats:** %s' % (event.get('recurring') or 'no'), '- **Where:** %s' % (event.get('where') or link),
           '- **Banners:** %s' % (', '.join('`%s`' % b for b in banners) or 'none yet: set "event_banners": true and run compose_social.py'), '',
           event.get('description', ''), '']


def row_md(r):
    s = '(%s%s)' % (r.get('source', '?'), ': ' + r['url'] if r.get('url') else '')
    return '- %s %s' % (r['text'], s)


if aud:
    md += ['## Audience', '', 'Who the posts are for and where they are. Every row names its source; `assumed` rows are guesses to correct before posting.', '']
    if aud.get('assumptions'):
        md += ['**Assumptions to correct:**', ''] + ['- ' + a for a in aud['assumptions']] + ['']
    for k, label in (('who', 'Who'), ('not_for', 'Not for'), ('insight', 'The insight')):
        if aud.get(k): md += ['**%s:** %s' % (label, row_md(aud[k])[2:]), '']
    for k, label in (('likes', 'What they play, share and complain about'), ('trusts', 'Who they trust'), ('outside', 'Outside games')):
        if aud.get(k): md += ['### ' + label, ''] + [row_md(r) for r in aud[k]] + ['']
    if aud.get('venues'):
        md += ['### Where they are', '']
        for v in aud['venues']:
            md += ['#### %s (%s%s)' % (v.get('name', '?'), v.get('kind', '?'), ', ' + v['size'] if v.get('size') else ''), '',
                   '- URL: %s' % v.get('url', ''), '- Why: %s' % v.get('why', ''), '- Rules (read %s): %s' % (v.get('verified', '?'), v.get('rules', '')),
                   '- How to walk in: %s' % v.get('walk_in', ''), '- Post for it: %s' % (('`%s`' % v['post']) if v.get('post') else 'none (comments only)'), '']
for kind, title in KINDS.items():
    posts = [p for p in data['posts'] if p['kind'] == kind]
    if not posts:
        continue
    md += ['## ' + title, '']
    for p in posts:
        md += ['### %s  (`%s`)%s%s' % (p['title'], p['id'], ' · ' + p['phase'] if kind == 'event' and p.get('phase') else '',
                                       ' · in %s' % p['lang'] if p.get('lang') and p['lang'] != KIT_LANG else '') + (' · posted %s' % p['posted'] if p.get('posted') else ''), '']
        if kind == 'reddit':
            md += ['Subreddit: %s · flair: %s · link in: %s' % (p.get('subreddit', '?'), p.get('flair') or 'none', p.get('link_in', '?')), '',
                   '**Title:** %s' % p.get('post_title', ''), '']
        if kind == 'short':
            md += ['**Hook (0-2 s):** %s' % p.get('hook', ''), '', 'Beats: ' + ' → '.join(p.get('beats') or []), '',
                   '**YouTube title:** %s' % p.get('yt_title', ''), '', 'Description:', '']
        md += [('> ' + l).rstrip() for l in fill(p['text']).split('\n')]
        if p.get('gloss'):
            md += ['', 'What it says: ' + p['gloss']]
        if p.get('image'):
            md += ['', 'Image: `%s`' % data['images'].get(p['image'], {}).get('file', p['image'])]
        if kind == 'reddit':
            md += ['', 'Why here: ' + p.get('why_here', ''), '', 'Rules: ' + p.get('rules_note', '')]
        if p.get('modelled_on'):
            md += ['', 'Modelled on:'] + ['- %s — %s%s' % (m.get('title', ''), m.get('url', ''), ' (%s)' % m['note'] if m.get('note') else '') for m in p['modelled_on']]
        if p.get('footage'):
            md += ['', 'Footage: ' + p['footage']]
        if p.get('video'):
            v = p['video']
            md += ['', 'Video: `%s`%s%s' % (v['file'], ' (%.0f s)' % v['seconds'] if v['seconds'] else '',
                                              ' + vertical `%s`' % v['vertical']['file'] if v.get('vertical') else '')]
        md += ['']
if plan:
    md += ['## Plan: the first 20 players', '', 'Report behaviour, not reach: new players → completed the loop → came back within 7 days.', '',
           '**First experiment:** ' + plan.get('experiment', ''), '', '**20 by hand:** ' + plan.get('first_20', ''), '',
           '**"Got it" means:** ' + plan.get('got_it', ''), '', '**Stop rule (set before the test):** ' + plan.get('stop_rule', ''), '',
           '### The five checks', ''] + ['- ' + c for c in plan['checks']] + ['', '### Seven days', ''] + ['- ' + d for d in plan['days']] + ['']
open(os.path.join(P, 'copy.md'), 'w', encoding='utf-8').write('\n'.join(md))

sl = ['# %s: footage shot list' % game, '', 'What to record in the Explorer for the footage posts and the Shorts, and how.', '',
      '## Tips', ''] + ['- ' + t for t in data.get('shotlist_tips', [])] + ['', '## Shots', '']
for p in data['posts']:
    if p.get('footage'):
        sl += ['### %s  (`%s`)%s' % (p['title'], p['id'], '  · vertical 9:16, a Short' if p['kind'] == 'short' else ''), '', p['footage'], '']
        if p['kind'] == 'short':
            sl += ['Hook on screen 0-2 s: ' + p.get('hook', ''), 'Beats: ' + ' → '.join(p.get('beats') or []), '']
        sl += ['Caption: ' + fill(p['text'].replace('\n', ' ')), '']
        if p.get('video'):
            sl += ['Video in the kit: `%s`. A recording from the Explorer still beats it: drop one in `promote/footage/` and ask for the video again.' % p['video']['file'], '']
open(os.path.join(P, 'footage-shotlist.md'), 'w', encoding='utf-8').write('\n'.join(sl))
print('copy.md and footage-shotlist.md written')
if rendering:
    print('rendering markers:', ', '.join('%s (since %s)' % kv for kv in rendering.items()))
if videos:
    print('videos:', ', '.join('%s (%s)' % (v['file'], '%.0f s' % v['seconds'] if v['seconds'] else '?') for v in videos))
for pr in problems:
    print('WARNING:', pr)

# The kit's state against the scene, for a later run (references/update-and-resume.md). Notes, not faults.
n_soon = sum(1 for p in data['posts'] if p['kind'] == 'soon' and not p.get('posted'))   # a posted one is history
n_link = sum(1 for p in data['posts'] if '{LINK}' in p['text'])
if not data.get('link'):
    print('NOTE: not published: "link" is empty, {LINK} stays a placeholder in %d post(s)' % n_link)
elif n_soon:
    print('NOTE: the link is set and %d unposted coming-soon post(s) remain: turn them into launch posts' % n_soon)
if event and not KIT_EVENT_BANNERS:
    print('NOTE: an event without banners: set "event_banners": true and run compose_social.py')
t_posts = os.path.getmtime(os.path.join(P, 'posts.json'))
watched = [os.path.join(ROOT, f) for f in ('scene.json', 'README.md')]
for d, _, fs in os.walk(os.path.join(ROOT, 'design')):
    watched += [os.path.join(d, f) for f in fs if f.endswith('.md')]
newer = sorted(os.path.relpath(f, ROOT) for f in watched if os.path.exists(f) and os.path.getmtime(f) > t_posts)
if newer:
    print('NOTE: edited after posts.json: %s. Re-read them and check the posts still say what the game is.' % ', '.join(newer))
