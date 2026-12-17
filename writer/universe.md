# The Stories In Town universe

The long plot that runs through the episodes is in `writer/saga.md`.

One world, many stories. The hero (orange hoodie, glasses, the channel's face) lives in **the Town**. Past the hills
there is a realm of magic, and stories travel between the two. Characters come back: a villain from a 3-part series can
return ten stories later, a mentor can show up to help, a creature the hero hatched can grow up. Viewers who follow the
channel should recognise them. **Read `data/universe.json` before writing**: it holds the recurring characters (their
exact looks and voices) and the log of where each one appeared.

## Places of the realm (engine place → name in the stories)

| Engine place | Name in the stories | What it is |
|---|---|---|
| `hall`, `library` | Brightspire Academy | the magic school: great hall with house banners, the library of forbidden books |
| `arena`, `arenaGate` | the Academy Arena | duels, the yearly tournament, rank trials, a crowd that cheers or boos |
| `castle`, `throne`, `market` | Kingdom of Aurel | the royal castle, King/Queen's throne room, the market village below |
| `forest` | the Whispering Wood | night forest, stone circle, things that talk |
| `cave` | the Dragon Caves | gold, crystals, dragons sleeping on hoards |
| `volcano` | Emberreach | volcano lands, fire mages, lava golems |
| `ice` | Frostmere | the ice kingdom, ice palace, aurora, the Frost Queen |
| `swamp` | the Mirewood | swamp, the witch's hut, slimes and wisps |
| `skyland` | the Sky Isles | floating islands above the clouds, griffins and phoenixes |
| `ruins` | the Old Temple | ruins with a rune circle and a portal arch: where things from elsewhere come through |
| town places (`plaza`, `street`, `school`, rooms) | the Town | where the hero lives; magic leaking into normal life is a great opening |

## Classes and powers (costume + effects the engine has)

Characters can have a class and a rank (**F, E, D, C, B, A, S**; rank trials and surprise ranks make great hooks).

| Class | Looks (cast fields) | Powers (fx) |
|---|---|---|
| Mage | `hat: wizard`, `extras: [robe]` | `orb`, `beam`, `sparkle`, `portal` |
| Storm caller | `extras: [mantle]`, blue/silver | `lightning`, `storm`, `aura` blue |
| Pyromancer | red/orange robe, `mantle` | `fire`, `pillar`, `beam` orange |
| Frost mage | white/ice-blue, `hood` | `beam` ice-blue, `shield` light blue |
| Knight | `front: armor`, `hat: knight`, `pauldrons` | props `sword`, `shield`; `aura` gold |
| Paladin / healer | white + gold, `cape` | `aura` gold or green, `shield`, `sparkle` |
| Ranger | `hat: hood`, green/brown | wolf or owl companion (props `wolf`, `owl`) |
| Shadow walker | dark `hood`, `mask`, `mantle` | `aura` purple, `vanish`/`appear`, `dark` |
| Summoner | `robe`, `mantle` | `portal`, then a creature `appear`s |
| Beast tamer | `goggles`, `cape` | creatures: `dragon`, `griffin`, `unicorn`, `phoenix`, `egg` |
| Alchemist | `goggles`, `smock` front | `puff`, `smoke`, `sparkle`, colour changes |
| Rune smith | `pauldrons`, `goggles` | `golem` prop (glowing runes), `ring` |
| Berserker | `pauldrons`, `armor` | `aura` red, `shake`, `grow` |
| Illusionist | `mask`, `cape` | `vanish`, `appear`, `twinkle` |

Creatures (props, see the writer brief): `dragon`, `wolf`, `phoenix`, `unicorn`, `golem`, `slime`, `owl`, `spider`,
`egg`, `griffin`, each with a colour and moods (`fly`, `run`, `howl`, `smash`, `hop`, `shake`).

## Recurring characters: how they come back

- A recurring character keeps **exactly** the same cast spec and voice every time: copy them from `data/universe.json`.
- After a series ends, a recurring character returns **4–10 stories later** in a new story, with a line that winks at
  the past ("Last time I lost to a kid in a hoodie."). Never retell the old story: one line is enough.
- Mix: about half the stories use at least one recurring character; the other half bring new faces (some of which become
  recurring). Keep 2–3 active "threads" (a villain's comeback, a rivalry, a creature growing up).
- When you create a character you want to bring back, add it to `data/universe.json` (`characters`) with its spec,
  voice, class, rank and one line of who they are. After every story, append to `log` which recurring characters
  appeared, in which story id, and what changed for them (one short line).
- Characters can change between appearances (a rank up, a scar of shame, a new ally, a redemption), and the hero can
  lose to them. Change is what makes a universe feel alive.
