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
- **4-part series:** part 1 = beats 1–5 (cliffhanger), part 2 = recap + beats 6–7 (a setback), part 3 = recap +
  beats 8–9 (the worst moment), part 4 = recap + beats 10–12.
- **5-part series:** a mini-arc: part 1 = beats 1–5, part 2 = beats 6–7, part 3 = a side complication or a second
  location that raises the stakes (new character or creature), part 4 = beats 8–9, part 5 = beats 10–12. Every part
  still has its own small win or reveal and ends on a hook: a 5-part story must never feel stretched.
- Pattern (after the pilot): 3-3-2-4-1-3-5-1-2 parts, then again. Long series (4–5 parts) carry the saga's big
  moments; the single stories are light standalone episodes.

## Series rules

- **Recap:** every part after the first opens with one paragraph that starts "Previously, in this town," (mood `flashback`,
  10–20 words) and 2–4 shots with `"look": "flashback"` that show the key moments again.
- **Comment call:** every part that is not the last ends with this exact paragraph (mood `ending`):
  `"Want part two? Comment part two!"` (or "part three", "part four", "part five": the NEXT part's number). Add `["part two", "PART 2"]` (or three / 3, four / 4, five / 5) to `captionMerge`.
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

## Dialogue and emotion (every part)

The hero narrates, but the town TALKS. Each part has **3–6 direct lines** (own paragraph with `speaker`, under ten words),
with at least one real exchange between the hero and someone else. Natural, never overacted:

- `"emotion"` on a paragraph changes how it is spoken: `surprised`, `excited`, `happy`, `scared`, `angry`, `shout`, `sad`,
  `whisper`, `nervous`, `proud`, `deadpan`, `creepy`. Use it on about half of the direct lines and on one or two narrator
  moments, not everywhere.
- The hero speaks out loud too: `"speaker": "me"` (same narrator voice) with an emotion, e.g. "Wait. What?" (surprised).
- **Reaction beat**, once or twice per part: after something surprising, cut to a close shot of the hero (or the listener)
  with `"cam": {"size": "close", "move": "push", "speed": 1.6}`, `face` `gasp`/`wow`/`scared`, `do` `shock`, and
  optionally a tiny line ("Oh." / "No way.") with an emotion.
- Every speaking character gets an own voice in the story's `"voices"` (never one for `me`). Use ONLY the natural voices
  (older Edge voices sound robotic and get replaced): men `"en-US-AndrewMultilingualNeural"`,
  `"en-AU-WilliamMultilingualNeural"`; women `"en-US-AvaMultilingualNeural"`, `"en-US-EmmaMultilingualNeural"`;
  kids `{"name": "en-US-EmmaMultilingualNeural", "pitch": "+10Hz", "rate": "+6%"}`; elders e.g.
  `{"name": "en-US-AvaMultilingualNeural", "pitch": "-8Hz", "rate": "-8%"}`; monsters
  `{"name": "en-US-AndrewMultilingualNeural", "pitch": "-18Hz", "rate": "-12%"}` (+ emotion `creepy`). Give two
  characters in the same scene different voices. Don't set `pitch` on speaker paragraphs. Same voice for a character in every part.

## Stories: go wide

Don't stay on everyday rules (sleep, honesty, compliments). Mix genres, never the same kind twice in a row, and use the
big ones above all for the 2- and 3-part series:

- **Superpowers and power classes**: everyone gets a power at twelve; power ranks over heads (`label` "CLASS S"); the hero's
  power looks useless until it isn't.
- **Fantasy**: dragons, magic eggs that hatch something different for each person, wizards, cursed objects, wishes.
- **The visitor**: a monster that comes every night / every week / once a year, does its thing, and nobody has ever beaten
  it. The hero tries. The hero may win, may lose, may make it worse.
- **Surreal / sci-fi**: gravity, time, clones, swapped bodies, a town that moves, a door to somewhere else.
- **Spooky**: things in the dark, rules you must never break.
- **Everyday absurd**: the classic "In this town" rules, still welcome.

Endings vary: happy, bittersweet, a twist, a dark joke, the hero losing. Not every story needs the good guys winning.
How the kit shows the big stuff: a monster or giant is a custom cast member (`build` tall/round, `s` 2.5–4 in its shots,
dark colours, `evil`/`angry` face, red `glow` on the face, `smoke`/`fire`, `sky` night, `dark`/`shake` effects); powers are
`glow`, `fire`, `float`, `speed`, `grow`, `shrink`, `spin`, `vanish`/`appear`; a magic egg is a white `ball` prop with
`twinkle`/`glow`; dragons and other creatures need `assets/lib/custom.js` (`references/custom.md`), use them in series where
the payoff is worth it.

## Genre mix (from December 2026)

The channel's audience wants FANTASY. About 70% of stories: superpowers and power classes/ranks, magic eggs and what
hatches, magic powers and spells, duels and fights (sword, shield, punches, kicks, fire, glow, giant opponents),
monsters and visitors nobody has beaten, dragons, curses, portals. About 30%: surreal or spooky. Plain everyday rules
(honesty, compliments, sleep, jobs) only as a rare change of pace. Big stakes, clear visual powers, a fight or a
showdown in most stories, cliffhangers in series. Endings vary, the hero can lose.

## The universe and the long story

Read `writer/saga.md` (the long plot, like a sitcom: every episode stands alone, one small saga detail at most, big
turns only at milestones), `writer/universe.md` and `data/universe.json` (`saga` = where the long story is) before writing. Stories share one world: recurring characters keep
their exact look (`spec` → the story's `cast`) and voice (`voice` → `voices`) and come back 4–10 stories after their
last appearance; about half the stories use at least one of them. Add new characters worth bringing back to
`data/universe.json`, and append one `log` line per recurring character after every story: `{"story": "S0040", "who": "val", "note": "lost the duel to the hero, swore revenge"}`.

**Medieval world.** Every story in the universe sets `"era": "medieval"` in its `"story"` block: the town outside
(plaza, streets, houses) is then drawn as a medieval village (stone, timber, cobbles, wooden signs "ACADEMY",
"GUILD HALL", torches, a castle on the hill). Interiors and realm places are already medieval. Never cars, phones or
modern signs in the universe.

**Opening shot (saga stories).** The first shot of every saga story uses an opening camera instead of the wide view
from above: `"cam": {"opener": "street|pov|hero|rooftops|shoulder"}` (street = eye-level walk down the street to the
hero; pov = the viewer's own eyes looking around, put the hero or someone else in view; hero = low angle close on the
hero with sky and towers behind, the best cover; rooftops = flying low over the roofs down to the hero; shoulder = over
the hero's shoulder at what he sees). It frames the shot's first character. Vary it from story to story.

**The name gag.** The hero's real name is never heard. When a story wants it (not every episode: at most one per
story, as a payoff), he starts to say it and a sound drowns it: put `"cover": {"word": "<a fake name in the line>",
"sfx": "explosion|roar|thunder|bell|horn|crowd|sneeze|impact" (impact = no extra sound: put an `"impact"` fx on that word and its impact frame drowns it), "text": "BOOM!"}` on that paragraph. The word is muted, the sound
plays on it and the captions show `text`. Make something happen in the shot on that word (fx at `"at": "<text>"`,
e.g. `"shake"`, `"flash"`, a creature roaring), so the interruption is visible. Everyone calls him Hoodie.

**Villain voice.** A villain's entry in `"voices"` can add `"fx": "villain"` (darker, doubled an octave down, a cold
echo): use it for Nyx and the Unwriter, with `"emotion": "creepy"` on their lines.

## Fantasy sets, costumes and magic (use them: this is what the audience reacts to)

Places beyond the town (`"place"` in a shot; their names in the stories are in `writer/universe.md`):
- `throne` (castle throne room), `castle` (castle courtyard, towers, flags), `market` (fantasy market village at dusk), `cave` (dragon cave with gold and crystals), `volcano`, `ice` (ice kingdom, aurora, falling snow), `swamp` (witch's hut, wisps), `skyland` (floating islands over clouds), `ruins` (temple ruins, rune circle, portal arch).
- `arena`: magic tournament arena, sand ring, a crowd on the stands all around, glowing barrier, braziers. `arenaGate`: the same arena looking at the big gate fighters come through.
- `hall`: the magic academy's great hall: stone walls, tall glowing windows, four house banners, long tables, floating candles.
- `library`: the academy library: walls of books, a round table with a globe and a glowing orb.
- `forest`: night forest clearing: stone circle, glowing mushrooms, fireflies, moonlight.
- `awakening`: the Hall of Awakening: stained-glass sun windows, chandeliers, students watching from balconies, the Awakening crystal spinning in brass rings on a rune dais (power tests, rank reveals, ceremonies).
- `capital`: Aurel, the kingdom's capital: white houses with blue roofs along an avenue to a palace of white towers, airships drifting in the sky (arrivals, royal news, big-city episodes).
- `glade`: night glade of glowing flowers under giant trees, fireflies, a pool that holds the moon (secrets, quiet magic, meetings at night).
- `study`: a young mage's attic study: beams, an arched window at sunset, a rune circle on the floor, a chalkboard of spell diagrams, bookshelves, potions, candles (practice at night, a new idea, homework that goes wrong).
- `royallib`: the Royal Library: white and blue hall, gold trims, a blue compass star on the floor, banners, towering shelves, the sealed blue door with a glowing magic lock ("royal mages only").
- `camp`: night field camp in a forest clearing: blue-and-white striped tents, a campfire, banners, the full moon (field exams, night watches, surprise attacks).
Mix them with the town: a story can start in town (the rule) and move to the academy or the arena (the showdown).

Costumes (in the story's `cast`): `"hat": "wizard"` (pointy hat; `hatColor`, `hatAcc`) or `"hat": "hood"`; `"extras"`: `"robe"` (long robe; `robeColor`, `robeAcc`), `"mantle"` (long cape with a collar; `capeColor`), `"cape"` (short cape; `capeColor`), `"pauldrons"` (metal shoulders; `metalColor`), `"mask"` (band over the eyes; `maskColor`), `"goggles"`. With `"front": "armor"` (+ `frontAcc`) for fighters. The hero keeps his orange hoodie and glasses: he can add goggles or a cape for a story, never lose the hoodie.

Fights with a big creature: give the shot `"cam": {"versus": true}` (or `["<hero>", "prop:<id>"]`, `"side": 1 | -1`, `"high": 0.7-1.5`): a high, wide three-quarter view across the two, the hero in the near corner and the creature in the far one, both turned to face each other; give the hero `"look": "prop:<id>"`. Never shoot a creature fight head-on with both facing the camera.
Big hero creatures (detailed, for the scene where the creature is the star; place them 9-18 behind the cast, e.g. `"at": [0, -16]`): `stonegolem` (`color`, `glow` = colour of the molten seams, `awake`: "<phrase>" its eyes and seams light up there, `embers`: false), `greatdragon` (`color`, `belly`, `wing`, `glow` = fire colour, `roar`: "<phrase>" it opens its jaws with fire in the throat there, `fly`). `greatgriffin` (`color` = feathers, `color2` = lion body, `beak`, `fly`, `screech`: "<phrase>"). Use the smaller `golem` / `dragon` / `griffin` below when the creature is a side character.
Creatures (in a shot's `"props"`, e.g. `{"id": "drake", "kind": "dragon", "at": [0, -14], "ry": 0, "s": 1, "color": "#2e8b57"}`; they are framed with the cast automatically; `"s"` scales them, `"ry"` turns them, an `"appear"`/`"vanish"` phrase makes them pop in/out; effects can target them with `"on": "prop:drake"`):
`dragon` (options `color`, `color2`, `eyes`, `fly`), `wolf` (`color`, `eyes`, `run`, `howl`), `phoenix` (`color`), `unicorn` (`color`, `mane`, `run`), `golem` (`color`, `rune`, `smash`), `slime` (`color`, `hop`), `owl`, `spider` (`color`, `eyes`), `egg` (`color`, `shake`), `griffin` (`color`, `color2`, `fly`), `pigeon` (the kingdom's post: `fly`, `letter`), `cat` (`color`, `eyes`: Quill's black cat Inchiostro), `chimera` (`color`, `color2`, `run`, `fly`, `roar`: Rook's Blaze, `"s": 0.4` while it is a cub), `skeleton` (`bow` for an archer, `walk`, `eyes`), `werewolf` (`howl`, `apron`: Tobia on full-moon nights). Who owns which creature and the town's recurring figures (guard, herald, potions teacher, librarian) are in `data/universe.json` (`creature`, `figures`, `creatures`): copy their `spec` into the story's cast. Big ones (dragon, golem) stand 10–16 behind the cast (`"at": [0, -14]`) so everyone fits.

Magic effects (in a shot's `"fx"`, with `"at"` = the phrase when it starts, optional `"until"`, `"color"`, `"size"`):
- `"lightning"`: bolt from `"on"` (the caster's hand) to `"to"` (who is hit); without `"on"` it strikes `"to"` from the sky.
- `"beam"`: straight energy beam from `"on"` to `"to"`.
- `"orb"`: glowing ball charging in `"on"`'s hand.
- `"aura"`: power glow and rising sparks around `"on"` (power-ups, rank reveals).
- `"pillar"`: column of fire/light rising from `"on"`'s feet (big reveals, summons).
- `"shield"`: see-through hexagon dome around `"on"`.
- `"portal"`: swirling ring of light at `"on"` or the centre.
- `"storm"`: lightning strikes in the background.
- `"clash"`: two spells meet in the middle and push (`"on"` vs `"to"`, `"color"` and `"color2"`, `"win": "on"|"to"` makes the meeting point slide toward the loser). Put the two fighters at `farLeft` and `farRight` so the beams have room.
- `"impact"`: THE HIT. Impact frame, white flash, a short freeze (hit-stop), sparks, shockwave and camera kick on `"on"`, together with `"do": "hurt"` (then `"fall"`) on the one who is hit. `"style"`: `classic` (negative flicker), `silhouette` (black figures on a blaze of the spell's colour), `lines` (colours kept, white speed lines), `flash` (white pop only); without a style one is picked for you. AT MOST ONE impact per part, and only for the single biggest hit: for the other blows use `blade`, `shatter`, `shock`, `dash` or a plain hit with sparks. Impact frames in every episode get repetitive.
- `"attack"`: ONE ranged blow told as a chain of events, so the body, the effect, the target and the sound all land together: the caster winds up (energy gathers on the staff tip or the palm), releases (flash, a snap forward), the blow travels across the gap, hits (hit-stop, flash, sparks back along the blow, camera shake), the target reacts (flinches, is pushed back, staggers) and both end in a NEW posture (no reset). `"on"` caster, `"to"` target (a cast member or `"prop:<id>"`: a creature recoils and growls), `"kind"`: `beam` (sustained, `"hold"` seconds, default 0.85), `bolt` (lightning), `orb` (a fireball or a spell thrown at once), `spikes` (staff or fist slammed down, the ground erupts in a line up to the target, who is thrown up); `"from"`: `staff` (default when one is held) | `hand`; `"defend"`: `block` (the target holds a shield and raises it BEFORE the impact) | `shield` (a dome opens before the impact) | none; `"color"`, `"element"` (fire, ice, lightning, holy, shadow, nature, arcane: picks the sprites and the sounds; guessed from the colour if missing), `"weight"` 0.7-1.6 (heavier = longer wind-up, bigger hit). Put it `"at"` the word where the caster STARTS; the hit lands about 0.8 s later. Give both fighters `"do": "idle"`: the attack moves them. Use `"attack"` for every spell thrown at someone instead of `"beam"`, `"lightning"` or `"orb"`.
- `"pfx"`: a pixel-art effect sprite on someone or something: `{"type": "pfx", "name": "<sheet>", "on": "<who>|prop:<id>", "part": "body"|"feet"|"head", "size": 1}`; sheets: impacts/crit-hit, impacts/hit-spark, impacts/parry, impacts/ground-slam, impacts/blunt-hit, explosions/small-explosion, explosions/big-explosion, explosions/implosion, explosions/smoke-bomb, explosions/dirt-explosion, arcane/magic-circle-cast, arcane/mana-burst, arcane/spell-charge, arcane/blink-in, arcane/blink-out, holy/smite, holy/feather-burst, fire/fire-ring, ice/frost-nova, ice/ice-shatter, lightning/zap-hit, lightning/charge-up, lightning/thunderclap, shadow/dark-explosion, shadow/curse, nature/earth-spike, nature/quake, spawn/poof, pickups/collect-burst. Accents only: attacks and cuts already add their own.
- `"blade"`: one cutting slash by `"on"` at `"to"`: gleam on the blade, a white crescent with torn strands, a white hit, sparks, a burst and a bloom of shards on the ground at the target. `"style"`: `steel` (swordsmen), `petals` (samurai, pink sakura), `wind` (green leaves), `fire` (embers), `magic` (violet crystal), `ice`; `"big": true` for a finisher; `"dir": "up"` for an upward cut. The blade moves the fighter by itself: `"on"` winds up over the shoulder and cuts in time with the hit, and `"to"` is knocked back at the hit, so give them `"do": "idle"` / `"shock"`, not `"hurt"` (which would start at the beginning of the shot). `"do": "slash"` is a swing without the effect. Mages use it too: a spell-blade or a cutting spell (`magic`, `ice`, `fire`, `wind`).
- `"shatter"`: the big explosion, in five beats: energy pulls in, white flash, crystal spikes burst out of the ground around `"on"`, the floor cracks and chunks of it fly, then everything breaks into shards. `"color"`, `"size"`. For a mage's release of power or a sword hitting the ground.
- `"afterimage"`: see-through copies of `"on"` trail behind them (`"n"` 2-4, `"color"`, `"dur"`, `"from"` = where they came from): dashes, teleports, super speed.
- `"dash"`: horizontal speed streaks over the picture and dust at `"on"`'s feet, colours kept (a sprint, a lunge, a teleport arrival). Pair with `afterimage`.
- `"mist"`: low drifting haze around `"on"` (or the centre), `"color"`, `"size"` (radius, default 9), `"op"`. For night magic, ruins, portals, a monster's entrance. Start it at the first phrase of the shot.
- `"shockwave"`: a ring of force on the ground around `"on"` (landing, power release, aftermath).

- `"circle"`: rune magic circle on the ground under `"on"`, turning, in the caster's colour; `"rise": true` adds a second circle floating up the body (any spell being prepared, summons, the Awakening).
- `"ascend"`: column of light from the sky on `"on"` with halo rings rising (a power awakening, a rank reveal, a miracle).
- `"relic"`: a glowing object floating over `"on"`'s hand: `"kind"`: `book` | `page` | `stone` | `cube` (the Book of Rules, a lost page, the Awakening stone, an ancient relic).
- `"readrule"`: Hoodie's glasses flash and a rule appears in golden handwriting at the top of the frame: `"text"` = the rule (short, max ~45 characters), `"on": "me"`. Use it EVERY time Hoodie reads a hidden rule; it is the saga's signature move.
- `"rocks"`: earth magic: rocks burst out of the ground in a line from `"on"` to `"to"`.
- `"darkorb"`: black orb with purple lightning growing over `"on"`'s head (the villain's charge; `"color"` for another rim).
- `"breath"`: fire breath from a creature (`"on": "prop:<id>"`) or a character toward `"to"`; `"color"` green for poison, blue for ice.
- `"drop"`: `"on"` drops something in shock: `"item"`: `bread` | `hat` | `book` | `cup` (crowd reactions: "the baker dropped his bread").
- `"shock"`: comic/anime shock: white speed lines toward `"on"`'s face with a camera kick, colours kept (surprise, "WHAT?!" moments; lighter than `impact`).
- `"air"`: particles in the air for the whole shot: `"kind"`: `embers` | `petals` | `fireflies` | `sparkles` | `snow` | `ash` (give big scenes atmosphere; one per shot, no `"on"`).

- `"circles"`: MANY magic circles at once in the air around `"on"`, appearing one by one (`"n"`: 1–20, `"every"`: seconds between circles, default 0.08): pair with a `counter` title when the number matters.
- `"shield"`: a bubble shield of hexagons around `"on"` with a circle under the feet (blocking an attack).
- `"tornado"`: wind spell: green spiral ribbons around `"on"` (an enemy lifted: give them `do: "float"`).
- `"cracks"`: glowing cracks spread on the ground from `"on"` (power leaking out, a big spell charging; red for villains).
- `"mana"`: a swirl of sparks over `"on"`'s palm (first magic, mana control, practice).
- `"skycircle"`: a giant magic circle opens in the sky above `"on"`; `"beam": true` = a column of light comes down a second later (the final spell).

On-screen titles (a shot's `"hud"`: list, each with `"at"` = the phrase when it appears and optional `"until"`; they sit on top of the picture, keep them for the big beats, at most one per shot):
- `{"type": "counter", "from": 0, "to": 1340, "title": "RANK F", "label": "MAGIC POWER"}`: a big number counting up (power tests, scores, prices, days).
- `{"type": "spell", "text": "Ignis... surge!"}`: the incantation in golden letters lighting up one by one (when someone speaks a spell aloud: the same words as the line).
- `{"type": "versus", "left": "HOODIE (F)", "right": "ROOK (B)"}`: duel board on top, names with their ranks.
- `{"type": "chapter", "text": "THREE WEEKS EARLIER"}`: dark card with a time jump (cold opens: start with the climax for 3–4 s, then this card on the next shot, then the story from the start).
- `{"type": "end", "title": "PART 2", "sub": "THE GLASSES"}`: "TO BE CONTINUED" end card on the last shot of a non-final part (with the "Comment PART 2" line).

Shields: `{"kind": "shield", "hold": "<who>", "hand": "L", "style": "kite" | "round" | "tower" | "rune", "color", "acc"}`; give the holder `"do": "block"` when a blow comes: a `"blade"` aimed at someone who blocks hits the shield (sparks, a small push back) instead of hurting them. Knights: sword + kite shield; warriors: round shield; guards: tower shield; battle-mages: rune shield + staff.
Blades: `{"kind": "katana", "hold": "<who>", "color": "#hex" | "none"}` (`"kind": "greatsword"` for a big sword; the colour is a glowing edge). Swordsmen, samurai and knights carry one in fight scenes.
Staffs: `{"kind": "staff", "style": "crook" | "crystal" | "bandaged" | "candy" | "orb", "color": "#hex", "hold": "<who>"}` (every mage carries one in magic scenes: apprentices crook or bandaged, royal mages crystal, first-years candy, nobles orb). Also `wizardhat` (a pointed hat as an object), `sealdoor` (blue double door with a glowing magic lock, `"title"` above it), `tent` (striped, `colors`), `campfire`.
Titles also: `{"type": "letter", "title": "ACADEMY OF AUREL", "sub": "You are summoned"}` (a parchment letter with a wax seal slides in: invitations, summons, results) and `{"type": "stamp", "text": "PASS", "color": "#2ec27e"}` (stamp slammed on screen: PASS, FAIL in red #e23b3b, RANK F, BANNED).
These tools come from looking at other channels' videos: use them in YOUR stories, never rebuild another channel's plot (no poor apprentice recommended to royal training who beats an assassin with many circles).
Mage costumes ready in data/universe.json "figures": `apprentice` (brown robe), `royal_mage` (white-blue-gold), `wizard_student` (pointed hat), `noble_mage` (dark coat), `assassin` (black-red leather, villain).

More props: `bonedragon` (dragon skeleton; `"rise": "<phrase>"` = the bones fly up and assemble from that word; `eyes`: the Necromante's), `statue` (hero on a plinth, `"who": "rulewright"` with an open book or `"knight"`; `"big": true`), `army` (`rows`, `cols`, `color`, `flag`: ranks of soldiers with spears and banners, at 10+ behind the cast), `poster` (`"title"`, `"text"`: 2–3 short lines; with the round glasses drawn: "MISSING / HAVE YOU SEEN / NONNA?"), `airship` (`color`, `y`), `banner` (`"text"`: words on a banner across the scene), `crystal` (the Awakening crystal on a stand).

Camera and looks: `"cam": {"lens": "wide"}` = close, distorted wide-angle (low hero shots, a face too near the camera, crowds towering), `"lens": "tele"` = flat and far (a lonely figure, heat over the arena). `"look": "inferno"` (burning red-orange sunset grade, pair with `"sky": "inferno"`) and `"look": "nightmagic"` (deep blue night, glowing magic; pair with `"sky": "nightmagic"`): one look per sequence, for the climax.
Costume: `"extras": ["glowtrim"]` with `"glow": "#hex"` draws glowing rune trims on armour or robes (the character's magic colour: see `data/universe.json` `element`).

FIGHTS (duels, battles): build them as a fast sequence, a cut on every beat: charge (close on each fighter, `"do": "cast"`, `orb` in the hand) → clash (two-shot, `clash`) → one wins the push (`"win"`) → the hit (`beam` or `lightning` + `impact`, the other `hurt`) → the result, in its own wide shot right after: the loser is thrown back (`"do": "knockback"`: flies back in an arc and lands) while the winner holds the pose → aftermath (`shockwave`, crowd reacting, a line). The viewer must always see who hit whom and how it ended. Casters use `"do": "cast"` (arms forward; effects leave from the right hand) or `"castUp"` (both arms up: storms, pillars). Every spell has its sound already.
Use one or two strong effects per showdown shot, pick colours by character (the villain's always the same colour). Keep faces visible: a beam or bolt goes between two people shown side by side (`medium` or `full`).

Story shapes that work (write your own, never copy anyone's): a magic academy where first-years get a power/rank and the hero's is "useless" until the final duel; an arena tournament with a crowd and a champion nobody beats; a shadow or reflection with a life of its own; a hero vs villain showdown in front of everyone; a forbidden book or door in the library; a forest trial at night.

## Music

Set `"music"` in each part's story to the family that fits the whole story (the platforms then put a viral sound of that family under the voice): `"tense"` (scary, anxious, the viewer
wants it to end), `"calm"` (serene, happy ending), `"fun"` (comedy, silly chaos). The engine picks the track; the same
family in every part of a series. Choose by the story's real tone, not by habit: across a batch
use all three families (roughly a third each); anxious or spooky stories and most monster/visitor series are `tense`,
wholesome or touching ones are `calm`.

## Skills to use (if your session has them)

Load `stories-in-town` (channel rules), `short-drama-hook-engineering` (hooks and cliffhangers between parts) and
`storyboard-shot-design` / `shot-size-and-angle-language` (shot variety) before writing. Where they disagree with this
brief on length or file format, this brief wins: the engine needs these exact formats, and every video must pass one minute.
Series parts get a "PART x/y" label on screen automatically: don't add it yourself.

## Allowed actions and faces (the render stops on anything else)

- `do` must be one of: knockback (thrown back by a hit and lands), cough (fist to the mouth: "Ahem."),  angry, bow, carry, cast, castUp, cheer, clap, cry, dance, draw, drawDesk, eat, facepalm, fall, fist, float, hips, hold, hug, hurt, idle, jump, kick, laugh, look, no, nod, point, pointL, pointUp, present, rub, scared, shock, shrug, sit, sleep, sneak, stretch, talk, think, throw, wave, waveL.
- `face` must be one of: angry, blink, cry, determined, evil, gasp, grin, happy, laugh, love, meh, proud, sad, scared, sheepish, shout, sleepy, smile, smug, talk, tongue, worried, wow.
- Walking is not an action: keep `do` (e.g. "idle", "talk", "carry") and use `"to": "<mark>"` with `"move": "walk"` (or "run", "sneak").

## Layout check

`python -m pipeline.validate --fix data/stories/<id>.json` runs the engine's audit, moves people off furniture / out of each
other and turns cameras to clear hidden faces automatically, and saves the result. Run it first; then fix by hand what it
still reports (pick another place or mark, make a giant smaller or move it away from houses, keep dogs out of rooms full
of desks). A story with layout errors left is not rendered.

## Check before saving

`python -m pipeline.validate --deep data/stories/<id>.json` builds each part with fake timing and runs the engine's audit.
Fix every FAIL and every audit ERROR (`references/checks.md`), repeat until OK.
