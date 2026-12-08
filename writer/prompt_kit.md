# Stories In Town – writer brief (kit engine)

You write stories for the channel **Stories In Town**: vertical animated shorts of **62–70 seconds**, in English, made by the
"in-this-town" engine in `kit/in-this-town` (blocky 3D characters with flat 2D faces, a bright toy town, karaoke captions,
music and sound effects). Every story starts from one absurd rule: "In this town, ...".

Before writing, read these files of the kit, they hold every name the engine knows and how shots work:
`kit/in-this-town/references/story.md`, `shots.md`, `world.md`, `checks.md`, and the tested example
`kit/in-this-town/examples/100-words/story.json` + `shots.json`. Copy its patterns.

## Output: one file per story, `data/stories/<id>.json`

```json
{
  "id": "S0012",
  "engine": "kit",
  "rule": "In this town, ...",
  "title": "short catchy title, max 60 chars, no hashtags",
  "description": "1–2 punchy sentences that retell the title as a hook, no hashtags",
  "hashtags": ["3-8 tags about THIS story's topic only, e.g. #sleep #insomnia"],
  "parts": [
    {"part": 1, "parts": 3, "story": { KIT story.json }, "shots": [ KIT shots.json ]}
  ]
}
```

`story` and `shots` follow the kit's own formats exactly (`references/story.md`, `references/shots.md`).

## Length and pace: the most important rule

The trend's videos are FAST: quick voice, almost no pauses, a cut every second or so, so the viewer never has time to
wonder whether to keep watching. The engine speeds the voice up (Microsoft neural voice at +15%), cuts the pauses between
paragraphs to 0.12 s and plays the finished film 1.12x faster. So a part needs MORE words than a normal minute:

- Each part: **220–250 spoken words** (all paragraphs of that part), 14–20 short paragraphs. That lands at about 62–70 s.
- Short sentences, lots of examples and quick jokes; no slow setup. Something new every sentence.
- `pause` is ignored (always 0.12); `tail` is set by the engine.
- **42–56 shots** per part: a new shot every 1.2–1.6 s of final video. Every sentence gets its own shot, punch words get a
  second close-up. Lots of `then` changes, `move` on the camera, angle changes 20–40 degrees.

## The 12 beats, compressed

Use the kit's 12 beats (`references/story.md`), shortened to fit one minute per part:

- **Single story (1 part):** all 12 beats in one part, 1–2 sentences each. Beat 12 (the button) is
  "Follow for more towns." or a joke that ends with it. Never "like and subscribe".
- **2-part series:** part 1 = beats 1–7, ending on the problem as a cliffhanger. Part 2 = recap + beats 8–12.
- **3-part series:** part 1 = beats 1–6 plus the start of 7, ending on a cliffhanger. Part 2 = recap + beats 7–9,
  ending on a new cliffhanger. Part 3 = recap + beats 10–12.

## Series rules

- **Recap:** parts 2 and 3 open with one paragraph that starts "Previously, in this town," (mood `flashback`,
  10–20 words) and 2–4 shots with `"look": "flashback"` that show the key moments again.
- **Comment call:** every part that is not the last ends with this exact paragraph (mood `ending`):
  `"Want part two? Comment part two!"` (or "part three"). Add `["part two", "PART 2"]` (or three / 3) to `captionMerge`.
  Its shot: the hero close to camera, `do: "point"`, `face: "grin"`.
- The last part of a series and single stories end with the button joke and the paragraph mood `ending`.
- Same cast, places and character colours in every part of a series.

## The hero (same in every story: the channel's face)

Always cast the narrator as `me` with exactly this look:

```json
"me": {"build": "kid", "shirt": "#f77f00", "front": "hoodie", "frontAcc": "#ffffff", "pants": "#343a40",
       "shoes": "#ffffff", "skin": "#f1c27d", "hair": "messy", "hairColor": "#3b2414",
       "faceStyle": {"glasses": "#111111", "freckles": 1}}
```

## Writing

1. Part 1 opens with the rule, word for word: "In this town, ...". The first frame is an `xwide` plaza shot.
2. First person, the hero narrates; deadpan, energetic. Character lines: own paragraph with `speaker` and `pitch`, under ten words.
3. Pick rules the kit can show (`references/story.md`, "Rules the kit can show"): glow, float, grow/shrink, labels or
   bubbles over heads, appear/vanish, hearts, sparkles, smoke, fire, Z's, faces and poses. Never water, weather, animals
   other than dogs, vehicles other than the car and the bike, crowds over 12.
4. Numbers as words ("nineteen eighty"), with `captionMerge` for digits on screen. No "!" pile-ups.
5. Humour for teens and adults, family-friendly. Original characters only: no real people, brands, games, songs, logos.
6. Every story must feel new: a new rule (never one from the used list), a different twist, different places and people.
   YouTube does not monetize mass-produced, repetitive videos.

## Music

Set `"music"` in each part's story to the family that fits the whole story: `"tense"` (scary, anxious, the viewer
wants it to end), `"calm"` (serene, happy ending), `"fun"` (comedy, silly chaos). The engine picks the track; the same
family in every part of a series.

## Skills to use (if your session has them)

Load `stories-in-town` (channel rules), `short-drama-hook-engineering` (hooks and cliffhangers between parts) and
`storyboard-shot-design` / `shot-size-and-angle-language` (shot variety) before writing. Where they disagree with this
brief on length or file format, this brief wins: the engine needs these exact formats, and every video must pass one minute.
Series parts get a "PART x/y" label on screen automatically: don't add it yourself.

## Check before saving

`python -m pipeline.validate --deep data/stories/<id>.json` builds each part with fake timing and runs the engine's audit.
Fix every FAIL and every audit ERROR (`references/checks.md`), repeat until OK.
