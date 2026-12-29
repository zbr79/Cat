# 15 — Full Owner Interaction Taxonomy, Daily Life Loop & Input Ergonomics

> **Research Scope:** Complete behavioral, UX, and pure-Rust `cat-core` specification answering the core player vision: *"What do people interact with? If you have a cat, what are you going to do? You're going to make food, you're going to put some possibly some clothes... It's like you really having a cat rather than a cat that just comes to play with you and then go away."*
>
> **Evidence Discipline:** Peer-reviewed feline ethology and veterinary guidelines are labeled `HIGH`; synthesized UX timing budgets and interaction ergonomics derived from prior-art teardowns (`06`) and our Rust simulation (`crates/cat-core/src/`) are labeled `MED`; forward-looking tuning parameters subject to playtesting are labeled `LOW`.
>
> **Cross-References:** Builds directly on feline biology in [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md), pure-Rust simulation architecture in [`03-cat-ai-brain-and-motion-architecture.md`](./03-cat-ai-brain-and-motion-architecture.md), prior-art UX lessons in [`06-similar-apps-teardown-and-ideas.md`](./06-similar-apps-teardown-and-ideas.md), breed quirks in [`07-cat-breeds-coats-and-behavior-catalog.md`](./07-cat-breeds-coats-and-behavior-catalog.md) and [`14-complete-50-cat-breed-and-coat-encyclopedia.md`](./14-complete-50-cat-breed-and-coat-encyclopedia.md), kitchen food catalog in [`10-cat-food-recipes-and-real-prices.md`](./10-cat-food-recipes-and-real-prices.md), wearables & comfort tolerances in [`11-cat-apparel-collars-and-accessories.md`](./11-cat-apparel-collars-and-accessories.md), online pet shop & delivery boxes in [`12-in-game-economy-online-shopping-and-usd-budget.md`](./12-in-game-economy-online-shopping-and-usd-budget.md), multi-room house & catification in [`13-house-architecture-rooms-and-furniture.md`](./13-house-architecture-rooms-and-furniture.md), multi-cat households in [`18-multi-cat-households-and-social-dynamics.md`](./18-multi-cat-households-and-social-dynamics.md), and emotional onboarding in [`19-adoption-journey-onboarding-and-emotional-progression.md`](./19-adoption-journey-onboarding-and-emotional-progression.md).

---

## Executive Design Thesis: "Really Having a Cat" vs. "A Toy That Visits and Leaves"

Most desktop and mobile pet apps fail the reality test in the exact same way: they treat the cat as either a **reactive sticker** (click to trigger a canned animation, then ignore) or a **spreadsheet Tamagotchi** (tap three colored stat-bar buttons every four hours to keep a meter green). Neither feels like sharing a home with *Felis catus*.

Real cat ownership is built from **small, tactile, sensory micro-rituals woven into a shared 24-hour rhythm** (`HIGH` — Piccione et al., 2013; Ellis et al., 2013; Vitale et al., 2019):

1. **You care for her environment and meals with your hands:** Cracking open a wet-food tin on the kitchen counter and watching her ears snap awake from the living room rug; warming chilled pâté until the meat aroma blooms; rinsing her wide ceramic saucer; refilling the separated water fountain; tending a small windowsill pot of cat grass.
2. **Every physical touch is a polite two-way conversation:** Offering a calm hand to sniff first; scratching under the chin until her breathing locks into a deep chest purr; exchanging a 1.6-second slow blink across the desk; brushing with the grain to give her coat a soft sheen; optionally fitting a breakaway bowtie or cozy winter sweater while respecting her honest feline body language.
3. **Play finishes the ancestral predatory circuit:** Stalking a dancing feather wand through the five-step hunt (*locate → stalk → butt-wiggle → leap → catch*), ending a laser session cleanly on a real physical toy so she never gets frustrated, loading kibble into a rolling puzzle feeder, or refilling the outdoor bird-feeder for window `"ekekek"` chatter.
4. **Co-existence requires zero performance:** For 85% of the day, the deepest magic of having a cat is simply *living in the same house* — she follows you from the kitchen to your desk, naps silently beside your monitor in Focus Mode, climbs into the empty cardboard delivery box instead of her \$120 plush bed, and lets you snap a quiet Polaroid of her curled in a golden-hour sunbeam.

```mermaid
flowchart LR
    subgraph Rhythm["24-Hour Shared Home Rhythm (Zero Nagging Timers)"]
        AM["Morning Coffee (07:00-09:30)\nCrack Wet Can + Warm Pate\nRefill Fountain + Bird Feeder\n(60-90 sec active)"]
        WORK["Daytime Co-Presence (09:30-17:30)\nCompact Focus Mode (15 FPS)\nSunbeam Migration + Cat Grass\nOptional Delivery Box Unpack"]
        DUSK["Evening Unwind (17:30-21:00)\nFeather Wand Hunt + Puree Tube\nBrush Coat + Try Collar/Sweater\nPolaroid Photo (2-5 min active)"]
        NIGHT["Quiet Night (21:00-07:00)\nSlow Blink + Warm Lamp Auto\nRainy Blanket Knead + Curled Nap\nZero-Guilt Offline Catch-Up"]
        AM --> WORK --> DUSK --> NIGHT --> AM
    end

    subgraph Core["Pure-Rust cat-core Event Loop"]
        INP["Direct Click / Smooth Drag /\nCompact Auto-Hide Tray"]
        EVT["PlayerEvent + SensoryInput\n(Zero-Alloc POD Structs)"]
        SIM["Physiology ODEs + Trust/Consent\n+ Circular Habit KDE + Ritual HFSM"]
        OUT["FrameSnapshot -> Fur Deflection,\nEye/Ear/Tail Pose & Breath-Purr Audio"]
        INP --> EVT --> SIM --> OUT
    end

    Rhythm -.->|"5-30 sec Tactile Micro-Rituals"| INP
```

---

## 1. Complete Owner Interaction Taxonomy (28 Real-Cat Interactions Across 4 Daily-Rhythm Pillars)

Every interaction below is engineered around three strict criteria: **(1) authentic feline biology**, **(2) rich 5–30 second multisensory payoff** (sound + fur/pose + eye contact), and **(3) zero chore fatigue or punishment** if skipped on busy days.

### 1.1 Master Quick-Reference Index (All 28 Owner Interactions)

| ID | Pillar | Owner Interaction | Target UX Time | Trust / Consent Gate | Primary Sensory Hook | Rollout Tier |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: |
| `I-01` | Feeding & Kitchen | Pull-Tab Can / Wet Pouch Opening | 6–10 s | None (Day 1) | Metallic *click-hiss* wakes cat across house | V1 Core |
| `I-02` | Feeding & Kitchen | Warming Wet Food (`37–38 °C`) | 8–12 s | None (Day 1) | Soft steam wisps + volatile aroma bloom | V1.5 Kitchen |
| `I-03` | Feeding & Kitchen | Scooping & Pouring Dry Kibble | 5–8 s | None (Day 1) | Crisp ceramic kibble cascade + grazing nibbles | V1 Core |
| `I-04` | Feeding & Kitchen | Mixing Warm Broth & Homemade Toppers | 10–18 s | None (Day 1) | Spoon clink, glossy gravy, umami bliss | V1.5 Kitchen |
| `I-05` | Feeding & Kitchen | Hand-Fed Lickable Puree Tube (Churu) | 15–25 s | `trust >= 0.15` | Close-up rhythmic tongue sweeps + loud purr | V1 Core |
| `I-06` | Feeding & Kitchen | Washing & Swapping Whisker-Safe Bowls | 6–10 s | None (Day 1) | Warm faucet rinse + clean ceramic clink | V1 Core |
| `I-07` | Feeding & Kitchen | Refilling Water & Fountain Filter Swap | 8–12 s | None (Day 1) | Ceramic trickle + curious paw-tap + 4 Hz lap | V1 Core |
| `I-08` | Feeding & Kitchen | Growing & Watering Windowsill Cat Grass | 5–10 s | None (Day 1) | Soft mist spray + sideways blade-chew crunch | V2 Living |
| `II-01` | Tactile & Grooming | Consent Hand-Offer & Zone-Aware Petting | 5–30 s | Zone-scaled | Fur parting + chin lean + 6-stage warning | V1 Core |
| `II-02` | Tactile & Grooming | Slow-Blink Interspecies Conversation | 5–8 s | `trust >= 0.20` | Reciprocal `>0.5 s` soft eyelid kiss | V1 Core |
| `II-03` | Tactile & Grooming | Slicker Brush & Silicone Glove Grooming | 15–25 s | `trust >= 0.35` | Dry bristle ASMR + shader `coat_gloss` rise | V1.5 Care |
| `II-04` | Tactile & Grooming | Optional Cooperative Claw-Tip Trimming | 15–30 s | `trust >= 0.70` | Gentle pad press + crisp snip + instant treat | V2 Care |
| `II-05` | Tactile & Grooming | Gentle Warm-Cloth Face & Chin Wipe | 10–15 s | `trust >= 0.45` | Soft damp dab + squinty chin lean | V2 Care |
| `II-06` | Tactile & Grooming | Breakaway Collars, Bowties & Bandanas | 8–15 s | `trust >= 0.30` | Two-finger buckle click + silent no-bell fit | V1.5 Wardrobe |
| `II-07` | Tactile & Grooming | Knit Winter Sweaters & Cozy Apparel | 10–20 s | `trust >= 0.50`* | Iconic 3 s first-wear flop + breed warmth | V1.5 Wardrobe |
| `III-01` | Play & Enrichment | Feather / Ribbon Wand Physics Hunt | 15–30 s | None (Day 1) | Stalk → butt-wiggle → leap → bunny-kick catch | V1 Core |
| `III-02` | Play & Enrichment | Laser Pointer (Clean Real-Toy Catch End) | 15–30 s | None (Day 1) | Fast dot sprint ending on physical mouse/treat | V1.5 Play |
| `III-03` | Play & Enrichment | Tossing Crinkle Balls, Mice & Springs | 5–10 s | None (Day 1) | Crinkle skitter + solo hockey + plush gift | V1 Core |
| `III-04` | Play & Enrichment | Loading Kibble Puzzle Feeders & Mats | 8–12 s | None (Day 1) | Plastic rattle + delicate paw-scoop foraging | V1.5 Play |
| `III-05` | Play & Enrichment | Catnip & Silvervine Scent Play Sessions | 8–15 s | None (Day 1) | Genetic response + cheek-rub roll + refractory | V1.5 Play |
| `III-06` | Play & Enrichment | Refilling Outdoor Window Bird-Feeder | 6–10 s | None (Day 1) | Seed shake → sparrows → `"ekekek"` chatter | V1.5 Living |
| `IV-01` | Living Day & Night | Room-to-Room Following & Co-Presence | Passive / 5 s | `trust >= 0.40` | Quiet doorway pad-in + flop within sight | V2 House |
| `IV-02` | Living Day & Night | Focus / Corner Mode While You Work | 2 s toggle | None (Day 1) | Silent 15 FPS nap beside your real windows | V1 Core |
| `IV-03` | Living Day & Night | High-Trust Pick-Up, Cradle & Squirm Cues | 10–25 s | `trust >= 0.65`* | Two-hand scoop + close chest purr + paw brace | V2 Bond |
| `IV-04` | Living Day & Night | Realistic Polaroid & Bokeh Camera Photos | 8–15 s | None (Day 1) | Mechanical shutter + developing local PNG | V1.5 Memories |
| `IV-05` | Living Day & Night | Unpacking Online Delivery Boxes | 8–12 s | None (Day 1) | Tape peel → ignores \$120 bed, sits in box | V1.5 Shop |
| `IV-06` | Living Day & Night | Lamp, Curtains, Throw Blanket & Tidy Tray | 5–8 s | None (Day 1) | Warm glow, biscuit kneading, post-tray zoomies | V1 Core |
| `IV-07` | Living Day & Night | Seasonal Weather Rituals (Rain/Sun/Snow) | 5–15 s | None (Day 1) | Rain-on-glass curls, sun sprawls, snow sweaters | V2 Living |

*\*Breed & Accessibility Modifiers: Hairless Sphynx / Cornish Rex unlock cozy winter sweaters earlier (`trust >= 0.25`) because of real thermoregulation needs; Ragdolls unlock calm cradling earlier (`trust >= 0.50`); an optional **"Cozy Fashion Comfort"** toggle lets wardrobe-focused players wear outfits peacefully without stress reactions (cross-ref `11`).*

---

### Pillar I — Feeding, Hydration & Kitchen Rituals (`I-01` – `I-08`)

In real life, feeding is the anchor of a cat's daily clock and the fastest path to earned trust (`HIGH` — Bradshaw, 2006; Piccione et al., 2013). Rather than clicking a sterile "Fill Hunger" icon, each kitchen interaction turns real feline nutrition biology (`02` §4, `10`) into a crisp 5–25 second sensory ritual.

#### `I-01` Pull-Tab Can & Wet-Pouch Opening (House-Wide Acoustic Wake Trigger)
- **Ethological Grounding (`HIGH`):** Domestic cats hear up to **85 kHz** with peak sensitivity between **500 Hz and 32 kHz** (Heffner & Heffner, 1985), and form rapid Pavlovian food-anticipation associations with metallic pull-tabs and foil crinkles. Even during `LightNREM` sleep, independent ear pinnae monitor room acoustics (`02` §2.2, §3.2).
- **Tactile 6–10 s Micro-Loop:** Click a can or foil pouch on the kitchen counter (or pantry drawer) → short drag-pull across the ring tab (or smooth tear along the pouch seam) → plays a crisp directional **metallic *pop-hiss*** (`6–14 kHz` transient) → scoop onto the ceramic dish.
- **Cat Autonomous Response:** Emits a room-wide `AcousticCue::FoodContainerOpen` event (`salience = 0.85`). Across the house, a cat in `Awake`, `Drowsy`, or `LightNREM` snaps both ears forward within `60 ms`, rises into an arched wake-stretch (if napping), trots briskly to the kitchen mat with a vertical `"?"` hook tail, emits a rising **`TrillGreet` (`"brrrp?"`)**, and weaves figure-eights near the counter. During `DeepREM` with low hunger (`H < 0.35`), only one ear swivels and she wakes 10–15 minutes later when aroma diffuses — preserving real autonomy!
- **Habit Coupling:** Records a circular timestamp into `meal_routine` (48-bin von Mises KDE, `03` §2.3) so within 10–14 days she waits quietly near the mat 25 minutes before your real breakfast and dinner hours.

#### `I-02` Warming Wet Food to Prey Body Temperature (`37–38 °C`)
- **Ethological Grounding (`HIGH`):** **Eyre et al. (2022, *Journal of Veterinary Behavior*)** proved in controlled two-bowl trials that cats strongly prefer wet food served at **37 °C** (fresh prey body temperature) over room temperature (`21 °C`) or refrigerated (`6 °C`), with gas chromatography confirming warming enhanced **11 of 15 volatile aroma compound classes**. Cold fridge leftovers smell nearly lifeless to a cat (Edney, 1973).
- **Tactile 8–12 s Micro-Loop:** When serving a half-saved fridge can (or elevating a fresh pouch), drop the dish onto the warm-water counter saucer (or gentle mug-warmer pad) and stir with a tiny spoon for ~5 seconds until delicate translucent vapor wisps curl upward and the porcelain turns warm-to-touch.
- **Cat Autonomous Response:** Sets `food_temp_c = 37.5` (cooling smoothly back toward room `21 °C` over 25 minutes). Warm food yields `+0.25` aroma appeal during `SniffInspect`, prevents the polite *"sniff chilled pâté → tiny head shake → walk away"* finicky reaction, and doubles the chance of immediate blissful closed-eye eating + post-meal lip-lick purring.

#### `I-03` Scooping & Pouring Dry Kibble (Ancestral Grazing & Whisker-Bowl Discovery)
- **Ethological Grounding (`HIGH`):** Wild *Felis lybica* eats **10–20 tiny mouse-sized meals (~15–30 kcal each)** across 24 hours (Bradshaw, 2006; AAFP, 2018). Dry kibble (`8–10%` moisture) stays fresh `24 h+` in a bowl for autonomous daytime grazing, but supplies only ~5 mL/day dietary water — coupling directly into increased fountain/bowl drinking demand (Buckley et al., 2011, *Br. J. Nutr.*).
- **Tactile 5–8 s Micro-Loop:** Click the dry-kibble scoop inside the glass pantry jar → tilt over the ceramic dish for a **2–3 second crisp ceramic rattle** as extruded kibble mounds into a tidy cone.
- **Cat Autonomous Response:** Eats in short 15–35 s grazing bouts throughout the day with unmistakable **15–30° sideways head-tilt carnassial shearing** (`KibbleCrunch` foley). If the player uses a deep narrow starter bowl (`bowl_shallow == false`), the cat eats only the center hole and occasionally sits beside the full outer rim emitting a polite `MeowSoft` — an organic, non-text hint pointing toward wide shallow dishes (`I-06`, Delgado et al., 2020)!

#### `I-04` Mixing Warm Unsalted Broth & Homemade / Freeze-Dried Toppers
- **Ethological Grounding (`HIGH`):** **McGrane et al. (2023, *Chemical Senses*)** discovered that feline `Tas1r1/Tas1r3` umami receptors are specifically tuned to **purine nucleotides (IMP) + L-histidine** abundant in tuna, poultry, and bone broths — while sweet taste is genetically pseudogenized (`Tas1r2`, Li et al., 2005). Rotating toppers also counters the feline **monotony effect** (Bradshaw, 2006) while boosting hydration effortlessly.
- **Tactile 10–18 s Micro-Loop:** Directly on the kitchen prep counter (`10`, `13`), combine up to two safe accents onto any wet or dry base:
  1. **Pour warm unsalted chicken/salmon bone broth** (smooth glossy liquid pour foley; `+35 mL` dietary moisture bonus).
  2. **Crumble freeze-dried minnow / chicken heart / salmon cubes** or flake **gently poached unseasoned chicken/salmon** (`10` homemade recipes) with a satisfying dry *crunch-sprinkle*.
  3. **Educational Safety Guardrail:** Non-cat-safe human kitchen items (onions, garlic, chocolate, grapes, cow's milk saucer) appear only as subtle *Cat Whisper* safety notes if inspected in the pantry — you can never poison or harm your cat (`02` §6.3, `10`).
- **Cat Autonomous Response:** Novelty multiplier resets flavor fatigue (`novelty_boost = +0.30`), prompts vigorous tail-quiver anticipation, and logs individual **discovered flavor/texture affinities** (e.g., *"Loves shredded salmon + warm broth; mildly picky about beef pâté"*) inside the optional Whisper Journal (`19`).

#### `I-05` Hand-Fed Lickable Puree Tube (Churu-Style Intimate Trust Ritual)
- **Ethological Grounding (`HIGH`):** High-moisture meat-puree tubes (`~85%` moisture, `6–10 kcal` per tube) serve as the gold-standard **Fear Free / AAFP positive-reinforcement bridge** (Rodan et al., 2022) — pairing close human hand proximity with zero restraint and high-value umami reward.
- **Tactile 15–25 s Micro-Loop:** Select a puree tube from the treat jar → click-and-hold gently near the cat's muzzle at a comfortable distance (`~15–25 cm`, respecting her near-focus blur). Holding LMB slowly squeezes ribbons of puree upward as you subtly track her head; releasing pauses cleanly.
- **Cat Autonomous Response:** Even cautious Phase-1/2 cats (`trust >= 0.15`) creep forward, lock eyes on the tube tip, and enter close-up rhythmic **tongue-sweeps (`WetLick`)** with soft half-closed eyes, subtle forepaw hover on your wrist (claws sheathed!), and rising purr gain. Moving the tube slowly lets her lick cleanly; yanking it high makes her sit up in an adorable meerkat stretch. Softly bounded by veterinary treat sense (`≤10%` daily kcal → after 2 tubes in a day, she politely sniffs and turns away satiated rather than showing an error popup!).

#### `I-06` Washing & Swapping Whisker-Safe Ceramic Bowls
- **Ethological Grounding (`HIGH`):** Wet food oxidizes and develops an unappetizing crust after **2–4 hours** at room temperature (`02` §4.2). Additionally, **Delgado et al. (2020, *JFMS*, $n=38$)** showed **63% of cats** preferred wide, shallow, whisker-friendly dishes (`≥14–16 cm` diameter, `≤3–4 cm` rim) over deep bowls when given a choice.
- **Tactile 6–10 s Micro-Loop:** Click a crusted or empty dish on the feeding mat → smooth 1-click/quick-drag transfer to the kitchen sink → 2.5 seconds of warm faucet splash + ceramic chime → dish gleams clean back on the mat (or swaps to any purchased wide ceramic / tilted stoneware dish from `12`).
- **Cat Autonomous Response:** Restores `food_freshness` headroom and sets `bowl_shallow = true` (`A_whisker_bowl` comfort bonus `0.85 → 1.00`), stopping center-ring kibble complaints and encouraging calm, unhurried meals.

#### `I-07` Refilling Water Bowls & Swapping Fountain Filters
- **Ethological Grounding (`HIGH`):** **Reis et al. (2010, *Science*)** proved cats drink by curling the dorsal tongue tip into a J-shape to pull an inertia water column at **3.5–4.0 Hz** (`0.10–0.14 mL/lap`). Because cats cannot focus cleanly closer than **~25–30 cm** (`02` §2.1), still water in dark bowls is hard to see — explaining why cats love moving fountains (visual glints + acoustic freshness) and often **tap still water with a forepaw** first. Feline welfare guidelines (Ellis et al., 2013) also recommend placing water **>1.2 m away from food and litter**.
- **Tactile 8–12 s Micro-Loop:** Click the water bowl or ceramic fountain → hold briefly to pour cool fresh water (rising pitch glass/ceramic fill foley) — or once every 1–2 real weeks (purely optional aesthetic refresh, never breaking!), 1-click pop out & rinse the carbon filter cartridge. Dragging the water station across the room away from the food mat updates `water_separated` dynamically.
- **Cat Autonomous Response:** Fresh laminar trickle raises `fountain_active` ambient audio (`-38 dBFS` soft shimmer) and multiplies `Drink` utility by `1.25×` (`1.45×` for `FountainSnob` breeds like Bengal, Maine Coon, and Turkish Van). Triggers authentic `PawTapWater` ripples followed by crisp `WaterLap` bursts and a dainty post-drink chin shake!

#### `I-08` Growing, Watering & Offering Windowsill Cat Grass
- **Ethological Grounding (`HIGH`):** **Hart et al. (2021, *Animals*, `PMC8300339`)** surveyed over 1,000 cat owners and confirmed **~89% of domestic cats eat grass/plants instinctively** (with young healthy cats nibbling frequently without prior signs of illness — refuting the old myth that grass eating solely signals sickness). Safe oat, wheat, or barley cat grass provides textured gustatory enrichment (AAFP/ISFM environmental guidelines) and redirects chewing away from indoor greenery.
- **Tactile 5–10 s Micro-Loop:** Place a small terracotta planter on the sunny windowsill (`13`) → 1-click mist with a brass mister bottle (delicate spritz sound + water droplets). Over 3–4 real calendar days, sprouts passively grow through 4 procedural height stages (seeds → shoots → lush emerald blades → mature tuft) — never dying harshly if you forget to water; misting simply refreshes bright green sheen.
- **Cat Autonomous Response:** Cat periodically visits the sill during sunny mornings, lowers her whiskers to sniff the moist blades, tilts her head sideways to shear 2–3 tender tips with soft leafy-crunch foley (zero real-life grass-vomit anti-pattern — filtered out cleanly per `02` §6.3!), then curls up beside the warm sunlit pot.

---

### Pillar II — Tactile Care, Grooming & Gentle Dressing (`II-01` – `II-07`)

Touch is where non-cat-owners either fall completely in love with a cat or accidentally overwhelm her. Every grooming and apparel interaction enforces the peer-reviewed **"CAT" Consent Framework** (*Choice & Control, Attention to Body Language, Touch Preferred Zones* — Haywood et al., 2021, *Frontiers in Veterinary Science*, $n=100$ cats).

#### `II-01` Consent Hand-Offer & Zone-Aware Petting (12 Bone-Parented Capsules)
- **Ethological Grounding (`HIGH`):** **Ellis et al. (2015, *Appl. Anim. Behav. Sci.*)** proved cats respond overwhelmingly positively to temporal/cheek/chin stroking (dense `F3`/`F4` scent glands) and most negatively to caudal/flank/belly handling, while **Haywood et al. (2021)** demonstrated that letting cats initiate contact slashes conflict signs dramatically.
- **Tactile 5–30 s Micro-Loop:**
  1. **Calm Approach (Choice):** Drift cursor slowly (`< 0.25 m/s`) near her nose/cheek without clicking; if relaxed, she stretches her neck forward to sniff your virtual hand and rubs her cheek (`HeadBunt` / `F4` deposit) *first*.
  2. **Smooth Drag-to-Pet:** Hold LMB and glide slowly along her chin, cheeks, forehead, or *with the fur grain* down her shoulders/back. Shader `StrokeImpulse[16]` (`03` §3.4) parts her layered fur along your exact drag vector while her skull tilts `8–16°` into your palm and breathing locks to a warm 25–30 Hz chest purr.
  3. **Reading Boundaries:** Dragging rapidly (`> 0.35 m/s`), brushing *against* fur grain, or touching her belly/paws spikes `stimulation_load` smoothly through the **6-stage warning cascade** (`02` §5.3: purr drop → ear rotation → dorsal `back_skin_ripple` → rhythmic tail thump → look-back stare → gentle claws-sheathed `GentlePawPush` + 1.5 m hop + displacement groom). **Pausing during Stage 1–2 grants a generous `+trust` reward and a warm slow blink!**

#### `II-02` Slow-Blink Interspecies Conversation (`AU147` / `AU143`)
- **Ethological Grounding (`HIGH`):** **Humphrey, Proops, Forman, Spooner, & McComb (2020, *Scientific Reports*)** proved that human slow-blinking (series of half-blinks `AU147` followed by prolonged >0.5 s soft eye closure `AU143`) triggers statistically significant cat reciprocation ($p = 0.002\text{–}0.017$) and increases approach propensity ($p = 0.035$), whereas unbroken staring reads as mildly threatening.
- **Tactile 5–8 s Micro-Loop:** When her gaze meets yours across the room, hold `Space` (or gentle Right-Click on her face / click the Soft-Eye cue) for ~1.2 seconds — a subtle warm vignette softens the screen edges gently like relaxed eyelids closing, then opens smoothly.
- **Cat Autonomous Response:** After an unhurried **0.8–2.0 s cognitive beat** (never instant robotic mirroring!), if `trust >= 0.20` and `valence > 0.05`, she performs an unmistakable 1.6-second feline slow blink, softens her ears, drops arousal slightly, and gains a boosted utility score to stroll over and settle closer to your camera/desk.

#### `II-03` Slicker Brush & Silicone Grooming Glove Sessions
- **Ethological Grounding (`HIGH`):** **Noel & Hu (2018, *PNAS*)** revealed that domestic cats spend up to **25% of waking hours** grooming using ~290 hollow keratinous tongue spines (*cavo papillae*) that penetrate to skin level. Gentle brushing *with* the coat grain mimics maternal and bonded-cat allogrooming around head, cheeks, and shoulders — especially cherished by semi-longhair breeds (Ragdoll, Maine Coon, Siberian, Persian; `14`) while zero-shell Sphynx cats instead enjoy bare-hand warm massage (`II-01`) or warm-cloth wipes (`II-05`).
- **Tactile 15–25 s Micro-Loop:** Pick the wooden slicker brush or soft silicone grooming glove from the Care tray → drag in slow, steady strokes (`0.08–0.28 m/s`) from cheeks/neck along the shoulder and spine grain. Plays soft, rhythmic dry-bristle ASMR foley (`FoleyKind::BrushStroke`), releases subtle floating sunlight-lit loose fur motes (pure visual satisfaction, zero allergies/mess!), and shifts fur shader roughness upward (`coat_gloss` +0.35, tapering gracefully over 24 hours).
- **Cat Autonomous Response:** Deep relaxed chest purring, arched shoulder lean into the brush, occasional soft cheek-rub *onto* the brush bristles themselves! Stroking backward or over the flanks/belly triggers immediate brush-specific Stage-1/2 warning cues (`stimulation_load` 2× multiplier) so players feel the exact tactile difference between silk-grain grooming and irritating tugs.

#### `II-04` Optional High-Trust Cooperative Claw-Tip Trimming
- **Ethological Grounding (`HIGH`):** **2022 AAFP/ISFM Cat Friendly Interaction Guidelines (Rodan et al., 2022)** and Fear Free cooperative-care standards explicitly prohibit scruffing or forcing all 18 claws at once; instead, caregivers reward calm 1-paw participation, clip only the translucent curved hook *well clear* of the pink vascular **quick**, and stop the instant the cat shows withdrawal cues.
- **Tactile 15–30 s Micro-Loop (100% Optional — Zero Penalty If Never Used!):** Unlocked once `trust >= 0.70` when the cat is drowsy/relaxed on a lap/sofa cushion. Entering the quiet close-up view shows **one front paw** resting softly:
  1. Gently hold on the soft metacarpal pad (`0.5 s`) so the protractile translucent claw glides cleanly out of its sheath (`02` §1.1), clearly illuminating the pink inner quick vs. clear white curved tip.
  2. Position the small scissor-style trimmer cleanly on the **safe white tip zone** (hard safety guardrail: trimmer refuses to close over the pink quick — **zero blood, zero pain, ever**!) and click for a crisp tiny *snip*.
  3. Immediately click a tiny freeze-dried treat bite after 1–3 claws (stopping early while she is still relaxed earns the highest cooperative-care trust bonus!).
- **Cat Autonomous Response:** Smoothly builds paw-handling comfort (`paw_trust_mod`), slightly reduces accidental curtain/blanket snag-tug animation quirks during biscuit kneading, and grants a calm proud purr. If `stimulation_load` rises or she tucks her paw gently under her chest, the session closes gracefully with zero penalty.

#### `II-05` Gentle Warm-Cloth Face & Chin Wipe
- **Ethological Grounding (`MED`):** Real owners of flat-faced breeds (Persian, Exotic Shorthair, Himalayan) and enthusiastic wet-gravy eaters routinely wipe chin/cheek corners with a warm damp cloth — mimicking a mother cat's warm grooming tongue.
- **Tactile 10–15 s Micro-Loop:** Select the folded warm damp microfiber cloth (`trust >= 0.45`) → perform 3–5 gentle short dabs (`< 0.18 m/s`) under the chin, cheeks, or below the inner eye corners (accompanied by soft muted cloth-dab foley).
- **Cat Autonomous Response:** Closes eyes warmly and pushes her chin softly against the warm cloth, visibly clearing any subtle post-gravy whisker sheen and triggering a tiny appreciative lip-lick + purr. Moving abruptly causes a dainty head-pull-back and autonomous wrist-wash (`GroomFace`).

#### `II-06` Fitting Breakaway Safety Collars, Bowties & Bandanas
- **Ethological Grounding (`HIGH`):** In a landmark 6-month prospective study of 538 cats, **Lord et al. (2010, *JAVMA*)** showed properly fitted **breakaway (quick-release) collars** with a two-finger clearance prevented serious snag injuries (while 3.3% of cats did catch a paw/mouth/object — proving why fixed non-breakaway buckles are unsafe). Furthermore, because cats possess hyper-sensitive 85 kHz hearing (`02` §2.2), **silent (no-bell) breakaway collars** respect feline auditory comfort (`11`).
- **Tactile 8–15 s Micro-Loop:** Open the Wardrobe closet (`11`, `13`) → pick a velvet, linen, or woven breakaway collar, soft clip-on bowtie, or cotton neckerchief bandana → smoothly slide it around the cat's neck (`trust >= 0.30`). A crisp quiet plastic *snap* confirms the two-finger comfort fit while the fur shader enables its neck **fur-shell suppression mask** (`0.0` extrusion underneath fabric, `11`, `17`) so fur never pokes through cloth!
- **Cat Autonomous Response:** First-time wear triggers 2–4 seconds of realistic curious inspection (gentle chin-tuck trying to look down at the bowtie, brief hind-leg ear-scratch adjustment), then full natural movement. Collars have **zero bell spam by default** (an optional faint soft charm chime is user-opt-in only).

#### `II-07` Trying On Cozy Knit Sweaters & Seasonal Apparel (Authentic Feline Reactions!)
- **Ethological Grounding (`HIGH`/`MED`):** Full-torso garments stimulate cutaneous dorsal/flank mechanoreceptors along the feline coat — triggering the famously endearing real-cat **"flop-over / freeze / slow dramatic backwards walk"** on initial wear! Conversely, **hairless and sparse-coated breeds (Sphynx, Peterbald, Cornish/Devon Rex)** have a thermoneutral zone of `30–38 °C` (`NRC, 2006`) with minimal coat insulation, meaning they genuinely seek and love soft warm knitwear during cool mornings and winter snow (`11`, `14`).
- **Tactile 10–20 s Micro-Loop:** Choose a hand-knit sweater, soft cotton tee, or seasonal rain cape (`11`) → smooth head-and-forepaw slip-on animation (no violent tugging!) with shape-key garment fitting across all 4 breed body archetypes (`17`) and zero fur clipping.
- **Cat Autonomous Response (Modulated by Breed, Temperature & Player Preference):**
  - **Sphynx / Rex / Cold Winter Morning:** Immediate pleased posture stretch, warm purr, `+0.15` thermal comfort bonus (`thermal_insulation` upgrade), happily curls up wearing it for hours.
  - **Placid Breeds (Ragdoll, Ragamuffin, Birman, Scottish Straight):** Calm acceptance after a 2-second sniff and shoulder wiggle.
  - **Dignified / Independent Breeds (British Shorthair, Russian Blue, Calico):** Iconic **3-second playful freeze or gentle side-flop** followed by a regal unimpressed slow-squint; lightweight sweaters stay on for cozy photos (`IV-04`), while goofy hats/capes may be gracefully shaken off with one paw after ~60 seconds.
  - **Cozy Dress-Up Accessibility Setting (`11`):** Players who *love* dressing up their cat all day can toggle **"Relaxed Wardrobe Mode"** in Settings so every breed adapts happily within 3 seconds and keeps outfits on until removed — preserving both biological realism by default and joyous player creativity!

---

### Pillar III — Play & Mental Enrichment (`III-01` – `III-06`)

Real cats do not play "fetch" continuously for 20 minutes like retrievers; they play in **intense 1–5 minute predatory ambush bursts** that peak sharply at dawn and dusk (`HIGH` — Bradshaw, 2006; Ellis et al., 2013). Every play interaction mirrors real *Felis lybica* hunting biomechanics.

#### `III-01` Feather / Ribbon Wand Physics (Complete 5-Phase Predatory Hunt)
- **Ethological Grounding (`HIGH`):** Interactive wand toys are the veterinary gold standard because they satisfy the entire natural predatory sequence — **Stare → Stalk → Chase → Pounce/Grab → "Kill" Bunny-Kick** — discharging crepuscular `predatory_energy` cleanly and transitioning naturally into **Eat → Groom → Sleep** (Ellis et al., 2013; Delgado & Dantas, 2020).
- **Tactile 15–30 s Micro-Loop:** Click the feather wand (or press `W`) → mouse drives the flexible fiberglass rod tip, trailing a damped multi-segment string & fluttering pheasant-feather lure with realistic air drag and floor skitter foley.
  - **Play Like Real Prey:** Shaking the wand frantically in her face actually makes her pull back awkwardly! Skittering the feathers *away* along the rug edge, pausing motionless behind a chair leg, and giving tiny erratic twitches immediately triggers:
    1. **Lock-On:** Pupils snap wide to `1.0` ("saucer eyes"), whiskers fan forward, zero blinks.
    2. **Stealth Stalk:** Belly drops near floor, visible floating shoulder blades rise above the spine (`02` §1.1).
    3. **Pre-Pounce Calibration:** Unmistakable **0.8-second lateral butt-wiggle** planting hind claws for launch.
    4. **Explosive Leap / Pounce:** Arcing grab with spread forepaws (clearing up to 1.2 m vertically for airborne flutters!).
    5. **Tactile Catch & Victory:** Letting her catch the lure on **40–60% of pounces** (matching wild felid success rates, Dantas et al., 2016) lets her pin it, perform a joyful 2-second hind-leg **bunny-kick**, and carry it proudly a few steps before releasing for the next round!

#### `III-02` Laser Pointer Dot (With Mandatory "Real Toy Catch" Closure)
- **Ethological Grounding (`HIGH`):** **Kogan & Grigg (2021, *Animals*, `PMC8388446`)** surveyed companion-cat guardians and discovered a statistically significant correlation between frequent laser-pointer play and **abnormal repetitive behaviors (ARBs)** (obsessive shadow-chasing, staring at walls/reflections) because an intangible dot *cuts the predatory sequence in half* — the cat can stalk and chase, but can **never physically catch or bite** anything! Only 35.6% of surveyed owners ended play on a real catchable object.
- **Tactile 15–30 s Micro-Loop:** Click the pocket laser (`L`) → crisp warm-red dot tracks smoothly across floor, rug, and lower wall baseboard (never shines into the cat's eyes — automatic geometric cone-exclusion around her skull!). She darts, skids on hardwood pads, and pounces cleanly.
- **Signature Authentic Ending:** After ~20 seconds of chasing (or whenever you toggle off the laser), a gentle diegetic **highlight glints over a nearby plush mouse or dropped treat**. Guiding the laser dot onto that physical toy and clicking off lets her **pounce directly onto the real plush mouse**, grab it triumphantly in her paws, and complete the predatory cycle (`predatory_energy` satisfied + `+valence`)! If a player abruptly snaps the laser off in mid-air, she performs a brief 4-second puzzled floor-sniff/wall-glance (teaching the lesson organically via *Cat Whisper* insight `19`, with zero permanent trauma or compulsive disorder).

#### `III-03` Tossing Crinkle Balls, Foil Mice & Plastic Springs
- **Ethological Grounding (`MED`):** Lightweight erratic-rebound toys (Mylar crinkle balls, helical plastic springs, plush catnip mice) stimulate self-directed batting, chasing, and auditory feedback (`2–16 kHz` crisp crinkle) with minimal owner effort.
- **Tactile 5–10 s Micro-Loop:** Grab a ball/spring from the toy basket or floor → quick click-and-flick drag throws it with realistic 3D bounce, spin, and wood/rug surface foley (`crinkle-skitter` or spring *boing*).
- **Cat Autonomous Response:** High-arousal or `Extraversion` cats sprint after it and play **30–60 seconds of autonomous "cat hockey"** (hooking it sideways with a curved paw, leaping straight up in surprise when a spring ricochets off a baseboard). At `trust >= 0.55`, certain cats (especially Siamese, Abyssinian, Bengal, Orange Tabby) occasionally trot back and drop the plush mouse proudly right in front of your camera edge!

#### `III-04` Loading Kibble Puzzle Feeders & Foraging Mats
- **Ethological Grounding (`HIGH`):** **Dantas, Delgado, Johnson, & Buffington (2016, *JFMS*, 18:723–732, `PMC11148901`)** demonstrated that foraging food puzzles restore natural work-for-food motivation, slow rapid eating, reduce stress/boredom, and enrich strictly indoor cats across all ages.
- **Tactile 8–12 s Micro-Loop:** Click a rolling kibble ball, wooden peg tray, or woven fleece snuffle mat (`12`) → hold 2 seconds to shake dry kibble or freeze-dried treats inside (hollow plastic rattle foley) → set gently on the rug.
- **Cat Autonomous Response:** Instead of finishing a meal in 90 seconds, the cat spends **5–12 minutes of intermittent autonomous mental play** — sniffing openings, gently rolling the ball with her nose, or hooking individual kibbles out of cups with one curved forepaw (`ActionClip::PawForage`), draining both `hunger` and `predatory_energy` simultaneously!

#### `III-05` Catnip (*Nepeta cataria*) & Silvervine (*Actinidia polygama*) Scent Sessions
- **Ethological Grounding (`HIGH`):**
  - **Bol et al. (2017, *BMC Veterinary Research*, `PMC5356310`):** Tested 100 domestic cats and found **~68% respond to catnip** (autosomal dominant sensitivity; ~1 in 3 cats do not react), whereas **nearly 80% respond to dried silvervine fruit galls** — including **~75% of catnip non-responders**!
  - **Uenoyama et al. (2021, *Science Advances*, `PMC7817105`):** Discovered the biological purpose of the iconic face-rubbing and rolling response: rubbing transfers volatile plant iridoids (**nepetalactone / nepetalactol**) onto feline fur as a natural **mosquito chemical defense** while triggering a safe, non-addictive endogenous $\beta$-endorphin euphoria lasting ~5–15 minutes followed by a ~1–2 hour olfactory refractory period.
- **Tactile 8–15 s Micro-Loop:** Select organic dried catnip pouch or silvervine stick → pinch-sprinkle lightly over the corrugated cardboard scratcher or toss the silvervine chew stick onto the rug (subtle dry leaf rustle).
- **Cat Autonomous Response:** Each adopted cat rolls a biologically grounded genetic flag (`catnip_responsive: 70%`, `silvervine_responsive: 85%`, guaranteed at least one positive herb so no player misses out!). When responsive, she sniffs deeply (occasional **Flehmen open-mouth "stinky face"**!), rubs cheeks and chin vigorously onto the spot, flops onto her back kicking playfully, purrs loudly, and then melts into a blissful sunbeam nap (`refractory_timer = 120 min` prevents spam). If a cat ignores catnip (`30%`), the *Cat Whisper* journal (`19`) warmly suggests trying silvervine from the shop — an unforgettable real-world cat discovery!

#### `III-06` Refilling the Outdoor Window Bird-Feeder ("Cat TV")
- **Ethological Grounding (`HIGH`):** The **AAFP/ISFM Feline Environmental Needs Guidelines (Ellis et al., 2013)** highlight elevated window vantage points viewing outdoor wildlife as core indoor enrichment — safely engaging visual hunting circuits (`2–6 m` optimal feline focal sweet spot, `02` §2.1) with zero outdoor traffic or predation harm.
- **Tactile 6–10 s Micro-Loop:** Click the cedar window bird-feeder visible just outside the sunlit window or sunroom glass (`13`) → brief seed-scoop pour animation and rustling seed cascade fills the tray for ~48 real hours.
- **Cat Autonomous Response:** Raises outdoor bird/squirrel visit frequency during daylight hours. When a chickadee or cardinal lands outside, the cat leaps gracefully onto the window perch, tucks into a tight forward-eared crouch with dilated pupils, sways her tail tip rhythmically, and performs authentic staccato **`BirdChatter` (`"ekekek-ekek"`)** jaw clicks!

---

### Pillar IV — Living Together Day & Night (`IV-01` – `IV-07`)

This pillar delivers the user's deepest wish: *"rather than a cat that just comes to play with you and then go away."* Living together means quiet companionship across rooms, real boundaries around holding, tangible memories, and cozy shared weather.

#### `IV-01` Roaming & Room-to-Room Following Companion Presence
- **Ethological Grounding (`HIGH`):** **Vitale, Behnke, & Udell (2019, *Current Biology*)** proved **65.8% of adult cats** form secure attachment bonds to caregivers, while **Vitale Shreve et al. (2017)** showed 50% prefer human social presence over food. Real bonded cats rarely sit constantly on your lap — instead they practice **"proximity companionship,"** quietly relocating into whichever room you enter and napping 1–3 meters away.
- **Tactile 5 s / Passive Loop:** In the multi-room house (`13`: Living Room, Kitchen, Bedroom, Sunroom/Catio), click a doorway or room-map pill to glide smoothly to another room.
- **Cat Autonomous Response:** Driven by `trust`, `social_need`, and `VelcroShadow` breed traits (e.g., Siamese, Abyssinian, Ragdoll follow within 5–15 seconds; British Shorthair or deep-sleeping cats stay comfortably in their afternoon sunbeam and greet you warmly when you return). When she follows you into the Bedroom or Kitchen, she pads calmly through the doorway, pauses to rub her cheek against the doorframe (`F3` scent-mark), and flops onto the nearest rug corner just to be near you.

#### `IV-02` Work-Together Quiet Desk / Focus Mode (All-Day Desktop Co-Presence)
- **Ethological Grounding & Ergonomics (`HIGH`/`MED`):** Direct synthesis of *Rusty's Retirement*'s Focus Mode + *Spirit City*'s soundscape calm + *KuroCat*'s thermal/anti-cheat respect (`06`).
- **Tactile 2 s Toggle → Multi-Hour Co-Presence:** Press `F` (or click the compact corner-frame button) to fold the full house into a sleek **Compact Corner Perch** (`~320×220 px` or resizable frameless cushion/windowsill vignette anchored cleanly to a screen corner, with optional click-through lock).
- **Engine & Cat Behavior:** Automatically engages the **15 FPS idle governor** (`<5%` laptop iGPU, dead-silent fans, `0%` GPU when fullscreen games run; `04`), mutes impatient solicitation meows while preserving soft optional breath-synced purring and rain-on-window ambiance, and subtly lengthens calm loaf/curled-sleep cycles. She glances quietly toward your drifting cursor without ever stealing clicks or throwing modal alerts.

#### `IV-03` High-Trust Pick-Up, Cradle & Reading Squirm Cues
- **Ethological Grounding (`HIGH`):** Most cats dislike abrupt lifting because losing solid four-paw footing triggers loss-of-control stress (**Rodan et al., 2022, AAFP/ISFM Cat Friendly Veterinary Interaction Guidelines**). Respectful handling uses **two-handed full torso + hindquarter support** (zero scruffing, zero dangling legs), lasts only as long as the cat remains relaxed, and releases immediately at the earliest withdrawal signal.
- **Tactile 10–25 s Micro-Loop:** Available only when **`trust >= 0.65`** (lowered to `0.50` for limp-relaxing Ragdolls/Ragamuffins; raised to `0.78` for reserved Russian Blues/independent cats) and the cat is awake/calm:
  1. Click-and-hold gently beneath her ribcage/flanks (`0.6 s` gentle scoop) → camera glides smoothly into an intimate close-up cradle view with her chest supported warmly near you, letting you hear rich close-mic chest purring and stroke behind her ears.
  2. **Honest Comfort Window (`6–25 s` depending on `agreeableness`, `arousal`, and `trust`):** Watch her physical squirm cues instead of a timer bar:
     - *Stage 1 (`~65%` comfort):* Ears swivel slightly back, head turns downward searching for the floor/sofa.
     - *Stage 2 (`~85%` comfort):* One hind paw gently presses outward ("polite brace") + subtle shoulder wriggle + soft complaining `"mrrp"`.
  3. **Consent Payoff:** Clicking **Set Down (`E` / release)** at Stage 1–2 lowers her smoothly onto all four paws and grants **`+0.025 trust`** + an affectionate leg/hand cheek-rub! Holding past Stage 2 triggers a calm, dignified hop down onto the rug (zero scratching, zero anger) and a mild temporary cooldown on picking up.

#### `IV-04` Realistic Instant Polaroid & Bokeh Camera Mode
- **Ethological Grounding & Retention (`MED`):** Photo albums are the single strongest long-term emotional glue in *Neko Atsume* and *Nintendogs + Cats* (`06` §1.C).
- **Tactile 8–15 s Micro-Loop:** Press `C` (or click the vintage camera icon) at any moment — the world never awkwardly freezes into a sterile menu; instead, a clean viewfinder frames the live breathing cat with subtle scroll-wheel zoom (`35 mm–105 mm`) and shallow depth-of-field bokeh (plus a quiet optional *"chirp/pspsps"* button to briefly draw her gaze toward the lens!).
- **Tactile Output & Local Ownership:** Clicking the shutter fires a soft mechanical camera *clack-whir*, slides a classic warm-bordered **Polaroid print** onto the corner of the screen that develops smoothly over 3 seconds, pins a miniature copy onto your Bedroom corkboard / Photo Wall (`19`), and saves a crisp high-res PNG locally inside `%USERPROFILE%\Pictures\CatCompanion\` (or `%APPDATA%\CatCompanion\photos\`) with zero cloud upload!

#### `IV-05` Unpacking Online Pet-Shop Delivery Boxes (Signature Cardboard-Box Event)
- **Ethological Grounding (`HIGH`):** **Vinke, Godijn, & van der Leij (2014, *Applied Animal Behaviour Science*, 160:86–93)** proved experimentally that providing a simple cardboard hiding box significantly reduces feline stress scores (CSS), because three-sided corrugated cardboard simultaneously provides **ambush concealment** and traps radiant body heat close to the cat's `30–38 °C` thermoneutral zone (`02` §2.4).
- **Tactile 8–12 s Micro-Loop:** Whenever an order from the in-game Online Pet Shop (`12`) arrives at your entryway rug, a parcel box sits waiting (`17` dynamically sizes the box to the purchased item!). Click-drag across the packing tape seam (crisp *riiiip* tape foley) → cardboard flaps fold open cleanly → your new plush velvet bed, ceramic fountain, or knit sweater places into inventory/room — **and the empty cardboard box stays right on the floor!**
- **Cat Autonomous Response:** Emits `RoomNovelty::EmptyBoxArrived` (`utility_boost = +0.45`, `+0.65` for `BoxObsessive` quirks). In classic real-cat comedy, she trots right past the brand-new \$120 plush bed (after one polite 2-second sniff!), steps decisively into the free cardboard box, circles twice, and loafs smugly with only her ears and tail tip peeking over the rim for the next 20–40 minutes! Players can leave favorite boxes indefinitely or 1-click **Fold & Recycle** (`Del` / right-click) when the room gets cozy-full.

#### `IV-06` Cozy Home Atmosphere Controls (Lamp, Curtains, Throw Blanket & Odorless Tidy Tray)
- **Ethological Grounding (`HIGH`/`MED`):** Cats respond vividly to micro-climates (sunbeam area, warm lamps, plush kneading fabrics) and clean scent territories (Ellis et al., 2013).
- **Tactile 5–8 s Micro-Loop:** Every major room fixture responds cleanly to a single direct click:
  - **Table / Floor Lamp:** Cycles `Auto → ForceOn → ForceOff` (warm evening tungsten pool attracts nearby curled naps).
  - **Window Curtains / Blinds:** Toggle `Open (0.85 transmittance) ↔ Sheer (0.55)` — directly modulating NOAA sunbeam polygon warmth (`RoomManifest`, `03` §4.1) so she physically stands up and shifts into newly opened afternoon sunbeams!
  - **Fleece Throw Blanket:** Click to drape/smooth a soft knit throw over the armchair or sofa (`base_softness = 1.0`), frequently enticing 15–30 seconds of rhythmic **biscuit-making kneading** with loud purring before a nap.
  - **Odorless Tidy Tray (`RoomAnchorId::TidyCorner`):** Cleanly abstracted with **zero visible waste, zero smell, zero accidents** (`02` §6.3). A quick 1-click fresh-litter smooth restores `tray_tidy = 1.0` and often triggers joyful **post-box FRAP zoomies** (`+0.22 predatory_energy`, `03` §2.1.D); ignoring it never causes illness or mess.

#### `IV-07` Seasonal & Weather Shared Moments (Rainy Blankets, Golden Stretches, Snow & Cozy Sweaters)
- **Ethological Grounding (`HIGH`/`MED`):** Indoor cats adjust posture surface area tightly to ambient warmth (`02` §2.4, §3.3): coiled tight croissants and tucked paws during rainy/winter chill versus full-length side-sprawls and supine belly-up exposure in hot summer sunbeams.
- **Tactile 5–15 s Micro-Loop:** Driven passively by local calendar season + optional cozy weather switcher (Sunny / Soft Rain / Golden Dusk / Gentle Snow; `13`, `19`):
  - **Soft Rain on Glass:** Click the window audio mix for warm rain-patter ASMR; cat curls tighter into the fleece throw blanket beside the glowing table lamp.
  - **Bright Spring/Summer Sunbeams:** Open the screened sunroom window (`13`) for faint breeze & birdsong; cat stretches belly-up along the hot hardwood sun patch and watches floating dust motes or outdoor butterflies.
  - **Crisp Winter Snowfall:** Radiator/fireplace radiates warm ambient glow (`+6 °C` local anchor warmth); putting a warm knit sweater on a Sphynx or thin-coated shorthair earns instant affectionate head-bunts and deep purring!

---

## 2. Real-World Care Loop Without Tedious Chore Fatigue

A common trap when expanding from "a cat on a rug" to "a full lived-in home with food prep, grooming, clothes, toys, and shopping" is **accidentally recreating a stressful mobile chore list** (the exact failure mode that turned *Weyrdlets 2.0* and *Little Friends: Dogs & Cats* into uninstalls; `06` §1, §5).

Our solution is the **Tactile Micro-Ritual Care Loop** (`MED` — synthesized from *Neko Atsume*, *Catz/Petz*, *Nintendogs + Cats*, and *Rusty's Retirement*).

### 2.1 The Five Anti-Chore Engineering Laws

| Anti-Chore Law | Mobile / Bad Pet-Sim Pattern (BANNED) | Our Exact UX & Simulation Rule | Why It Feels Like a Real Cat |
| :--- | :--- | :--- | :--- |
| **Law 1 — 5-to-30-Second Micro-Rituals** | 2-minute Joy-Con waggling mini-games (*Little Friends*) or multi-screen crafting queues. | Every single owner action completes smoothly in **5–30 seconds** with 1–2 fluid gestures (click + short drag/hold). Never gate basic care behind multi-step QTEs. | Real daily cat moments (cracking a can, chin scritches, refilling water, 20 s of wand flicks) are brief, tactile bursts — never tedious minigames. |
| **Law 2 — Zero Countdown Timers & Zero Streak Guilt** | Hourly energy bars, red warning badges, "Login Streak Lost!", or starving/sick pet penalties (*Tamagotchi*, *My Cat*). | **Zero visible bars, zero OS toast nags, zero streaks.** Beyond `18 h` away, the **Zero-Guilt Safety Floor** (`03` §4.3) silently clamps `hunger <= 0.72`, `thirst <= 0.65`, and caps `trust` dip to `<= 0.05` (with `2×` welcome-back recovery). | Busy workweeks or vacations never ruin your companion; coming home triggers a warm trill greeting instead of shame. |
| **Law 3 — Optional Depth, Minimal Floor** | Requiring brushing + bathing + claw trimming + 5 mini-games daily to keep happiness green. | **Core daily floor = 1–2 meals + fresh water (~60 sec total/day).** Warming food, broth toppers, brushing, claw trims, cat grass, outfits, puzzles, and photos are **100% additive joy** — never mandatory chores! | Real indoor cats thrive on consistent food, clean water, and respect; extra pampering deepens the bond without punishing normal days. |
| **Law 4 — Zero Artificial Wear & Breakage** | Toys degrading or breaking so players must grind currency to repair them (*Neko Atsume 2* backlash, `06`). | Bowls, fountains, cat trees, wands, puzzle feeders, and sweaters **never break or wear out**. Only realistic pantry consumables (cans, kibble bags, puree tubes, birdseed, catnip) deplete naturally — with an automatic **pantry staple fallback** (`12`) so she never starves even at \$0! | Removes busywork friction while keeping grocery shopping for new flavors and cozy furniture genuinely fun. |
| **Law 5 — Sensory Payoff Replaces UI Popups** | Floating `+15 Happiness!`, confetti bursts, XP bars, or chime jingles after every click. | Reward comes strictly through **living animal response**: fur parting under the cursor, slow blinks, ear swivels, breath-coupled 25–30 Hz purr swells, glossy coat sheen, and candid Polaroid moments. | Preserves the *Catz/Petz* zero-HUD illusion so your brain perceives a real living creature rather than a gamified UI. |

### 2.2 Three Real-World Player Lifestyles — Exact Daily Time Budgets

Because every player's schedule differs, the care loop is mathematically balanced (`cat-core` homeostatic ODEs, `03` §2.1) to feel deeply rewarding across **all three daily engagement levels**:

| Player Lifestyle | Daily Active Time | What You Actually Do | How Your Cat Responds & Progresses |
| :--- | :---: | :--- | :--- |
| **A. Busy Workday Check-In** *(Minimalist / Focus User)* | **~60–90 seconds** active + passive desktop hours | Morning: crack 1 wet can (`8 s`), top up dry kibble (`5 s`) & water (`8 s`), 15 s chin scratch (`II-01`), collapse to **Compact Focus Mode** (`IV-02`). Evening: quick slow blink (`6 s`) & wave wand 20 s (`III-01`). | Fully fed, hydrated, and contented (`valence > 0.55`); learns your morning/evening schedule within 14 days; naps peacefully beside your work windows at 15 FPS; steady Phase 1 → 4 trust climb! |
| **B. Relaxed Cozy Evening** *(Full "Really Having a Cat" Ritual)* | **~5–12 minutes** split across morning & dusk | Morning: warm pâté + bone broth topper (`20 s`), refill window bird-feeder (`8 s`), mist cat grass (`6 s`). Dusk: 90 s wand hunt + laser-to-mouse catch, load kibble puzzle (`10 s`), 25 s slicker brushing (`coat_gloss` sheen!), try cozy bandana/sweater (`15 s`), unpack an online shop box (`10 s`), snap 2 Polaroids (`20 s`), 20 s high-trust cradle (`IV-03`). | Unlocks maximum behavioral richness: discovered favorite flavors/textures, high-trust belly-up sunbeam naps, unexpected feline keepsake gifts (`06`), full Polaroid wall, and rich *Cat Whisper* journal insights (`19`) — with zero grind! |
| **C. Travel / 4-Day Crunch Absence** *(Zero-Guilt Pause)* | **0 seconds** for days → **2-minute** welcome back | Close app Monday; reopen Friday night. Deterministic 5-min macro-tick catch-up simulates Monday smoothly, then engages **Zero-Guilt Safety Floor** (`>18 h`). | Zero sickness, zero scolding, zero lost trust progression. Returns to a realistic warm greeting: enthusiastic double-trill `"brrrp?"`, brisk ankle/mat pacing, extra-loud purring on first warmed wet meal, and a 3-line *"While You Were Away"* notebook crumb (`06`). |

### 2.3 Anti-Spam & Biological Pacing Guardrails (`cat-core` Cooldowns)

To ensure actions stay genuinely feline rather than turning into robotic click-spam:
- **Satiety & Treat Cap:** Once `hunger < 0.12` (or after 2 puree tubes in 24 h), offering more food prompts a polite sniff + small head turn away instead of endless overeating.
- **Petting Sensory Bucket (`stimulation_load`):** Half-life `45–90 s` (`03` §2.1.D) naturally paces petting sessions into authentic 15–45 second bliss bursts separated by resting or playing.
- **Olfactory Herb Refractory Period:** Catnip/silvervine euphoria lasts `5–10 min` followed by a `120 min` natural biological refractory timer (`Uenoyama et al., 2021`).
- **Predatory Fatigue & Wind-Down:** After 2–4 minutes of intense wand/laser leaps (`predatory_energy < 0.15`), she gracefully flops onto her side, pants softly for 3 seconds, grooms a forepaw, and transitions smoothly into `Eat` or `Sleep` — mirroring the real feline **Hunt → Catch → Eat → Groom → Sleep** cycle (`02` §0).

---

## 3. Interactive Input & UI Ergonomics Map

Desktop companions live next to real work (`06` §1.B). The UI must remain **invisible when you are simply watching or working**, yet **effortless and obvious within 1 second** whenever you reach out to make dinner, pet her chin, dangle a wand, or snap a Polaroid.

### 3.1 Screen Real Estate & Zero-Clutter Layout

```text
+-----------------------------------------------------------------------------+
| [Room Pill: Living | Kitchen | Bedroom | Sunroom]        [Focus] [Cam] [⚙]  | <-- Auto-fades to 0% after 4s idle
|                                                                             |
|                                                                             |
|                      >= 94% UNOBSTRUCTED LIVING ROOM                        |
|               Direct Click on World Props (Bowls, Fountain,                 |
|             Lamp, Curtains, Bird Feeder, Box, Cat Grass, Cat)               |
|                                                                             |
|               Subtle Diegetic Hover Cue Only (e.g., "Warm Pate")            |
|                 ZERO Floating Stat Bars / ZERO Pop-Up Banners               |
|                                                                             |
|                                                                             |
|      [ Kitchen ]   [ Care & Clothes ]   [ Play ]   [ Shop ]   [ Album ]     | <-- Compact 48px Dock (Auto-hides!)
+-----------------------------------------------------------------------------+
```

- **Zero Floating HUD Meters:** Never render `Hunger: 64%` or `Trust: Lv. 4` bars over the room or cat (`06` Anti-Pattern #1). Players who explicitly want an educational peek (especially first-time non-cat-owners) can optionally open the quiet **Cat Whisper Notebook** (`Tab` or `J`, `19`) for plain-English behavioral translations (*"She's lingering by her ceramic dish — dinner hour is usually around 7 PM"*).
- **Auto-Hiding Chrome (`4.0 s` idle fade):** Both the minimal top room-switcher bar and the compact `48 px` bottom dock fade smoothly to `0%` opacity whenever the pointer leaves the edge or idles for 4 seconds, leaving a pure framed window into a sunlit room.
- **Anti-Cheat & Privacy Safe:** Strictly local window input via Godot 4.8 / Windows standard pointer messages — **zero global OS keyboard hooks**, guaranteeing zero keylogger suspicion and 100% compatibility with fullscreen games and kernel anti-cheats (`06` Anti-Pattern #10).

### 3.2 Three Unified Control Primitives (Mouse & Keyboard)

| Input Primitive | Gesture / Binding | Exact Ergonomic Feel & Safeguards |
| :--- | :--- | :--- |
| **1. Direct World Click & Hover** | `Hover` / `LMB Click` on props or cat | Cursor morphs softly to a minimal hand/bowl/camera glyph; a single translucent micro-label appears only on hover. Clicking the **Food Bowl** opens the quick-serve radial (`Wet Can / Warm / Kibble / Broth / Wash`); clicking the **Fountain** refills water; clicking the **Box** peels tape; clicking the **Lamp / Curtains / Blanket / Tidy Tray / Bird Feeder / Cat Grass** executes directly in 1 gesture! |
| **2. Smooth Drag-to-Interact Physics** | `LMB Hold + Drag` (or `RMB Hold` for Slow Blink) | **On Cat (Empty Hand):** Slow glide = zone-aware petting with `StrokeImpulse[16]` fur deflection; holding stationary 15 cm away = calm consent hand-offer. **With Brush / Cloth:** Grain-aligned stroking with bristle/cloth foley. **With Wand / Laser:** Direct physics cursor tracking (`LMB` flicks wand lure upward; `RMB` drops laser onto a real toy). **With Ball / Spring:** Drag-and-flick launch vector. **High-Trust Pick-Up:** `Alt + LMB Hold` (or radial **"Cradle"**) gently scoops with two-hand support. |
| **3. Context Radial & Compact Bottom Dock** | `RMB` on Cat/Room or Bottom Edge Hover | **Radial Quick-Ring (on Cat):** 5 uncluttered icons — *Slow Blink*, *Puree Tube*, *Brush*, *Clothes*, *Cradle (when trust ≥ 0.65)*. **Bottom Dock (5 Compact Tabs):** `1` Kitchen/Feed, `2` Care & Wardrobe, `3` Play & Enrichment, `4` Online Pet Shop (`12`), `5` Polaroid Wall & Whisper Journal (`19`). |

#### Complete Clean Keyboard Shortcuts (Window-Focused Only — Zero Global Hooks)

| Key | Action | Context / Behavior |
| :---: | :--- | :--- |
| `Space` (hold 1.2 s) | **Slow Blink (`II-02`)** | Soft eyelid vignette cue toward the cat's gaze |
| `1` – `4` | **Switch Rooms (`IV-01`)** | `1` Living Room, `2` Kitchen, `3` Bedroom, `4` Sunroom/Catio |
| `F` | **Toggle Focus / Corner Mode (`IV-02`)** | Shrinks cleanly to silent 15 FPS desktop corner perch |
| `C` | **Polaroid Camera Mode (`IV-04`)** | Live bokeh viewfinder (`Enter`/`LMB` snap, `P` gentle *"pspsps"* gaze lure, `Esc` exit) |
| `W` / `L` | **Quick-Equip Feather Wand / Laser (`III-01`/`III-02`)** | Toggles active play tool; pressing `L` near a plush toy snaps cleanly to toy-catch finish |
| `E` | **Set Down / Interact (`IV-03`/`IV-05`)** | Gently lowers cradled cat immediately onto all four paws, or interacts with highlighted prop |
| `M` | **Instant Audio Mute** | Click-free `-112 dBFS` mute toggle for sudden work calls |
| `J` / `Tab` | **Cat Whisper Journal / Toggle Dock** | Opens plain-English behavior insights (`19`) or toggles dock visibility |
| `Esc` | **Put Away Active Tool / Clear Hand** | Immediately returns cursor to calm empty petting hand |

---

### 3.3 Exact `cat-core` Event & State Architecture Mapping (Grounded in `crates/cat-core/src/`)

To ensure zero architectural drift between Prototype 0 (already implemented in `crates/cat-core/src/types.rs`, `room.rs`, and `brain.rs`) and the full V1/V2 multi-room Godot 4.8 + `gdext` Windows app, every one of our 28 interactions maps cleanly onto **existing `cat-core` wire types** plus a compact, zero-allocation **`PlayerEvent` enum extension** (`#![forbid(unsafe_code)]`, `Copy`, deterministic replayable, backward-compatible with `"CAT0"` + `BLAKE3` + `postcard` saves).

#### A. Existing Prototype 0 `cat-core` Contracts Already Built (`crates/cat-core/src/`)
Verified directly against `crates/cat-core/src/types.rs`, `room.rs`, and `brain.rs`:
- **Continuous Per-Frame Input (`SensoryInput`):** `pointer_x`, `pointer_y`, `pointer_speed`, `petting`, `pet_zone: PetZone` (`None`, `Chin`, `Cheek`, `Forehead`, `Back`, `TailBase`, `Belly`, `Paws`), `toy_active`, `toy_x`, `toy_y`, `toy_speed`.
- **Room Mutations (`RoomState`):** `serve_food(FoodKind)` (`None`, `Wet`, `DryKibble`, `Treat`), `refresh_water()`, `toggle_water_placement()`, `toggle_bowl_style()`, `toggle_lamp()`, `tidy_tray()`.
- **Brain Signals (`BrainInput`):** `food_just_served: bool`, `slow_blink_received: bool`, `idle_user_secs: f32`.
- **Sequenced Outputs (`AudioSnapshot` / `ActionClip`):** `VocalKind` (`TrillGreet`, `MeowSoft`, `MeowDemand`, `BirdChatter`, `YawnSqueak`, `HissSoft`), `FoleyKind` (`KibbleCrunch`, `WetLick`, `WaterLap`, `GroomLick`, `ScratchSisal`, `PawStep`), `ActionClip` (`Sniff`, `ChewDry`, `LickWet`, `LapWater`, `PawTapWater`, `PawBury`, `GroomFace`, `Knead`, `HeadBunt`, `StretchWake`, `BatToy`, `GentlePawPush`), and `MAX_FUR_STROKES = 16`.

#### B. Clean Additive V1/V2 Pure-Rust Event Contract (`cat-core`)
Designed to preserve zero heap allocations in the 10 Hz / 60 FPS hot loop (`Copy` fixed-size event queue `[PlayerEvent; 8]` inside `SensoryInput`):

```rust
/// Room identifier across starter studio (LivingRoom) and expanded V2 house (13).
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum RoomId {
    #[default]
    LivingRoom = 0,
    Kitchen = 1,
    Bedroom = 2,
    SunroomCatio = 3,
}

/// Active held tool driving continuous drag physics in `SensoryInput`.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum ActiveTool {
    #[default]
    Hand = 0,
    PureeTube = 1,
    SlickerBrush = 2,
    GroomingGlove = 3,
    WarmCloth = 4,
    FeatherWand = 5,
    LaserPointer = 6,
    ClawTrimmer = 7,
    CameraLens = 8,
}

/// Discrete player-initiated world interactions queued cleanly into `cat-core`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum PlayerEvent {
    None,
    // Pillar I: Feeding & Kitchen Rituals
    OpenFoodContainer { sku_id: u16, kind: FoodKind, room: RoomId },
    WarmServedFood { target_temp_c: f32 },
    MixTopperOrBroth { topper_sku_id: u16, moisture_ml: f32, aroma_bonus: f32 },
    DispensePureeTick { ml_delta: f32, distance_m: f32 },
    WashAndPlaceBowl { shallow_dish: bool },
    RefreshWaterStation { swap_filter: bool, separated_m: f32 },
    MistCatGrass,

    // Pillar II: Tactile Care, Grooming & Gentle Dressing
    SendSlowBlink { hold_secs: f32 },
    BrushStrokeImpulse { zone: PetZone, with_grain: bool, speed_mps: f32 },
    TrimClawTip { paw_idx: u8, claw_idx: u8, rewarded_treat: bool },
    WipeFaceGentle { speed_mps: f32 },
    EquipApparel { slot: ApparelSlot, item_sku_id: u16, relaxed_mode: bool },
    RemoveApparel { slot: ApparelSlot },

    // Pillar III: Play & Mental Enrichment
    WandPreyCatch { cat_won_pounce: bool },
    EndLaserSession { landed_on_physical_toy: bool },
    TossPhysicsToy { toy_sku_id: u16, target_x: f32, target_y: f32, impulse: f32 },
    LoadPuzzleFeeder { puzzle_id: u16, kibble_kcal: f32 },
    ApplyScentHerb { herb: HerbKind, anchor: RoomAnchorId },
    RefillBirdFeeder,

    // Pillar IV: Living Together Day & Night
    PlayerChangedRoom { room: RoomId },
    SetFocusMode { enabled: bool },
    BeginCradleHold,
    ReleaseCradleHold { respectful_early: bool },
    CapturePolaroid { gaze_lure_used: bool },
    UnpackDeliveryBox { order_id: u32, box_size_tier: u8 },
    RecycleDeliveryBox { box_anchor_id: u16 },
    ToggleRoomFixture { fixture: RoomFixtureKind },
    SetWeatherPreference { weather: WeatherKind },
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ApparelSlot { Collar = 0, Neckwear = 1, Sweater = 2, Headpiece = 3 }

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum HerbKind { Catnip = 0, Silvervine = 1 }

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RoomFixtureKind { Lamp = 0, Curtains = 1, ThrowBlanket = 2, TidyTray = 3, ScreenedWindow = 4 }

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum WeatherKind { AutoSeason = 0, ClearSun = 1, SoftRain = 2, GoldenDusk = 3, GentleSnow = 4 }
```

#### C. Complete 28-Interaction Input → `cat-core` Event → State Delta & Output Matrix

| ID | Mouse / Keyboard Input | `cat-core` Event / Field | Key Internal State Deltas (`BrainState` / `RoomState`) | Visual, Shader & Audio Outputs |
| :---: | :--- | :--- | :--- | :--- |
| `I-01` | Click & drag pull-tab on can/pouch | `OpenFoodContainer` + `serve_food(Wet)` | `food_fill = 1.0`, `food_freshness = 1.0`, `meal_routine` KDE deposit, `AcousticCue` wake | `Foley::CanPopHiss` → ears snap forward, wake-stretch, `TrillGreet` |
| `I-02` | Drop dish on warmer + stir 5 s | `WarmServedFood { target_temp_c: 37.5 }` | `food_temp_c = 37.5`, `aroma_score += 0.25` (decays over 25 min) | Soft rising vapor particles, eager `Sniff` → immediate `LickWet` |
| `I-03` | Click scoop → tilt over bowl | `OpenFoodContainer` + `serve_food(DryKibble)` | `food_kind = DryKibble`, `food_fill = 1.0`, high grazing duration + thirst ODE coupling | `Foley::KibblePour`, `ActionClip::ChewDry` with 20° head-tilt |
| `I-04` | Pour broth / crumble topper | `MixTopperOrBroth` | `food_moisture += ml`, resets monotony decay, logs flavor preference | `Foley::BrothPour`, glossy sheen shader, tail-quiver anticipation |
| `I-05` | Hold `LMB` with `PureeTube` near nose | `DispensePureeTick` (continuous) | `trust += 0.002/s`, `hydration += ml`, daily treat budget tracking (`<= 10%` kcal) | Close-up `LickWet`, soft forepaw wrist-tap, purr swell (`+0.35`) |
| `I-06` | Click crusted bowl → rinse / swap | `WashAndPlaceBowl` / `toggle_bowl_style()` | `bowl_clean = true`, `bowl_shallow = true` (`A_whisker_bowl = 1.0`) | `Foley::WaterRinse`, clean ceramic sparkle, ends rim-complaint meow |
| `I-07` | Hold `LMB` on water / swap filter | `RefreshWaterStation` / `refresh_water()` | `water_fill = 1.0`, `fountain_active = true`, `water_separated` distance check | Ceramic trickle bed (`-38 dBFS`), `PawTapWater`, `3.5–4 Hz` `WaterLap` |
| `I-08` | Click terracotta pot with mister | `MistCatGrass` | `grass_hydration = 1.0`, advances 4-stage passive growth, unlocks nibble anchor | `Foley::MistSpritz`, droplets, sideways grass-chew micro-clip |
| `II-01` | Hover calm + smooth `LMB` drag | `SensoryInput { petting, pet_zone, speed }` | Zone-scaled `stimulation_load`, `+valence`, `+trust` (bonus on Stage 1–2 pause!) | `StrokeImpulse[16]` fur furrow, head-lean IK, breath-coupled purr, 6-stage ladder |
| `II-02` | Hold `Space` or `RMB` on gaze | `SendSlowBlink { hold_secs }` | Sets `slow_blink_received = true`, `+trust`, boosts `SeekPlayer` utility | 0.8–2.0 s beat → reciprocal `BlinkMode::SlowBlink` (`>0.5 s` closure) |
| `II-03` | Slow grain-aligned drag (`Brush`/`Glove`) | `BrushStrokeImpulse` | `coat_gloss -> 0.96` (24 h decay), `grooming_need -= 0.4`, `+valence`, low stim with grain | `Foley::BrushStroke`, floating sunlit fur motes, deep shoulder lean + purr |
| `II-04` | Pad hold + safe-tip snip + treat | `TrimClawTip` (gated `trust >= 0.70`) | `paw_trust_mod += 0.04`, `claws_trimmed_days = 21`, instant safe stop on paw tuck | Close-up pad extension showing pink quick (hard safety block), tiny *snip* |
| `II-05` | Gentle short dab (`WarmCloth`) | `WipeFaceGentle` (gated `trust >= 0.45`) | Clears chin/muzzle gravy flag, `+valence` if `speed < 0.18 m/s` | Soft cloth dab foley, squinty chin-press lean, content lip-lick |
| `II-06` | Wardrobe click (`Collar`/`Neckwear`) | `EquipApparel { slot: Collar/Neckwear }` | Activates neck apparel mesh + brief 3 s novelty sniff (`trust >= 0.30`) | Quiet breakaway buckle click, fur-shell suppression mask (`0.0` under band) |
| `II-07` | Wardrobe click (`Sweater`/`Headpiece`) | `EquipApparel { slot: Sweater }` | `+thermal_comfort` (huge on Sphynx/Rex!), breed comfort check or `relaxed_mode` | Shape-key knit fit + fur mask; optional 3 s playful flop/squint on first wear |
| `III-01` | Move mouse (`FeatherWand`) + flick | `SensoryInput { toy_active.. }` + `WandPreyCatch` | Drains `predatory_energy`, `arousal -> 0.85`, `+valence` when `cat_won_pounce` | Saucer pupils, floating scapula stalk, butt-wiggle, leap, `BatToy` bunny-kick |
| `III-02` | Move mouse (`LaserPointer`) → end on toy | `SensoryInput { toy_active }` + `EndLaserSession` | If `landed_on_physical_toy`: full hunt satisfaction; else brief 4 s puzzled sniff | Warm dot (eye-exclusion cone), rapid hardwood skid, triumphant plush pounce |
| `III-03` | Drag-and-flick ball / spring / mouse | `TossPhysicsToy` | Spawns dynamic room prop impulse, raises `PlayStalk` utility for 30–60 s | `Foley::CrinkleSkitter` / spring boing, solo hockey, optional `ReturnGift` |
| `III-04` | Hold `LMB` over puzzle ball / mat | `LoadPuzzleFeeder` | Stores foraging kcal pool; cat autonomously works for kibbles over 5–12 min | Hollow plastic rattle, `ActionClip::PawForage`, lowers boredom + hunger |
| `III-05` | Sprinkle catnip / toss silvervine | `ApplyScentHerb { herb, anchor }` | Checks cat genetics (70% nip / 85% silvervine) & 120 min refractory cooldown | Flehmen open-mouth sniff, blissful cheek-rubbing & belly-roll euphoria |
| `III-06` | Click outdoor window bird-feeder | `RefillBirdFeeder` | `bird_feeder_fill = 1.0` (~48 h), boosts daytime wildlife visit probability | Seed pour foley → sparrows outside glass → perched `BirdChatter` (`"ekekek"`) |
| `IV-01` | Click room pill or press `1`–`4` | `PlayerChangedRoom { room }` | Updates player room; triggers delayed follow check (`trust`, `VelcroShadow`) | Seamless room pan; bonded cat pads in 5–15 s later, cheek-rubs doorframe |
| `IV-02` | Click Focus icon or press `F` | `SetFocusMode { enabled }` | Clamps `target_fps = 15`, mutes `MeowDemand`, extends calm rest dwell | Shrinks cleanly into Corner Perch; `<5%` iGPU, dead-silent laptop fans |
| `IV-03` | Hold beneath ribs (`trust >= 0.65`) / `E` | `BeginCradleHold` / `ReleaseCradleHold` | Tracks continuous hold comfort timer; early respectful release grants `+0.025 trust` | Two-hand close-up cradle, rich close chest purr, ear-shift + paw-brace cue |
| `IV-04` | Press `C` → `LMB` snap (`P` lure) | `CapturePolaroid { gaze_lure_used }` | Brief ear/eye turn on lure; appends photo metadata to Polaroid Wall (`19`) | Mechanical shutter *clack-whir*, 3 s Polaroid develop, local PNG export |
| `IV-05` | Drag packing tape on delivery parcel | `UnpackDeliveryBox` / `RecycleDeliveryBox` | Grants ordered items (`12`); spawns `RoomAnchor::DeliveryBox` (`+0.45` utility!) | Tape-peel *rip* + flap fold; cat sniffs \$120 bed once, climbs smugly in box |
| `IV-06` | Direct click on lamp/curtains/blanket/tray | `ToggleRoomFixture` / `toggle_lamp()` / `tidy_tray()` | Updates `RoomManifest` light/transmittance/softness or `+0.22` post-tray zoomies | Warm lamp glow, drifting sunbeam expansion, biscuit `Knead`, FRAP zoomies |
| `IV-07` | Passive calendar / weather toggle | `SetWeatherPreference` | Modulates room ambient temp, window rain/snow visuals & ambient audio bed | Rain-on-glass blanket curls, summer belly-up stretches, winter sweater purrs |

---

## 4. Verification & Integration Checklist (Handoff to Engineering & Sibling Dossiers)

1. **Zero-Guilt & Chore-Free CI Invariant (`03` §5.3):** Extend the 30-day headless Monte Carlo soak suite (`cat-core`) with a **"Busy Workday (60 s/day)"** profile alongside the **"Full Pampering (10 min/day)"** profile — asserting both achieve `trust >= 0.75` by Day 28, zero `NaN`/clamp violations, and zero negative welfare floors.
2. **Audio Continuity (`crates/cat-wasm/web/audio.js` → `cat-audio-dsp`):** Prototype 0 already implements breathing-coupled purr, ambient fountain trickle, 6 vocals, and 6 foley one-shots. V1.5 adds 9 crisp room-scale foley clips (`CanPopHiss`, `KibblePour`, `BrothPour`, `WaterRinse`, `BrushStroke`, `BreakawayClick`, `CrinkleSkitter`, `TapePeel`, `ShutterClack`) fitting cleanly inside the existing `~8 MB` 48 kHz Opus audio budget (`04`).
3. **Cross-Dossier Alignment:**
   - Food SKUs, homemade poached/broth toppers, and toxic-food safety rules align with [`10-cat-food-recipes-and-real-prices.md`](./10-cat-food-recipes-and-real-prices.md).
   - Breakaway collar safety, knitwear comfort tolerances, and fur-shell suppression masks align with [`11-cat-apparel-collars-and-accessories.md`](./11-cat-apparel-collars-and-accessories.md) and [`17-procedural-home-furniture-and-prop-asset-pipeline.md`](./17-procedural-home-furniture-and-prop-asset-pipeline.md).
   - Online pet shop orders, pantry fallback safety, and empty delivery boxes align with [`12-in-game-economy-online-shopping-and-usd-budget.md`](./12-in-game-economy-online-shopping-and-usd-budget.md).
   - Multi-room transitions, kitchen prep counter, window bird-feeder, and sunlit sunroom align with [`13-house-architecture-rooms-and-furniture.md`](./13-house-architecture-rooms-and-furniture.md).
   - Multi-cat sharing of bowls, puzzles, boxes, and Polaroid cuddle puddles aligns with [`18-multi-cat-households-and-social-dynamics.md`](./18-multi-cat-households-and-social-dynamics.md).
   - Non-cat-owner organic discovery ("Cat Whisper" journal) and Polaroid wall progression align with [`19-adoption-journey-onboarding-and-emotional-progression.md`](./19-adoption-journey-onboarding-and-emotional-progression.md).

---

## 5. Primary Scientific & UX References

- **Bol, S., Caspers, J., Buckingham, L., Anderson-Shelton, G. D., Ridgway, C., Buffington, C. A. T., Schulz, S., & Bunnik, E. M. (2017).** Responsiveness of cats (*Felidae*) to silver vine (*Actinidia polygama*), Tatarian honeysuckle (*Lonicera tatarica*), valerian (*Valeriana officinalis*) and catnip (*Nepeta cataria*). *BMC Veterinary Research*, 13, 70. (`PMC5356310`)
- **Bradshaw, J. W. S. (2006).** The evolutionary basis for the feeding behavior of domestic dogs (*Canis familiaris*) and cats (*Felis catus*). *Journal of Nutrition*, 136(7), 1927S–1931S.
- **Buckley, C. M. F., Hawthorne, A., Colyer, A., & Stevenson, A. E. (2011).** Effect of dietary water intake on urinary output, specific gravity and relative supersaturation for calcium oxalate and struvite in the cat. *British Journal of Nutrition*, 106(S1), S128–S130.
- **Dantas, L. M. S., Delgado, M. M., Johnson, I., & Buffington, C. A. T. (2016).** Food puzzles for cats: Feeding for physical and emotional wellbeing. *Journal of Feline Medicine and Surgery*, 18(9), 723–732. (`PMC11148901`)
- **Delgado, M. M., & Dantas, L. M. S. (2020).** Feeding cats for optimal mental and behavioral well-being. *Veterinary Clinics of North America: Small Animal Practice*, 50(5), 939–953. *(And Delgado et al., 2020, JFMS whisker-friendly bowl preference trial, $n = 38$.)*
- **Ellis, S. L. H., Rodan, I., Carney, H. C., Heath, S., Rochlitz, I., Shearburn, L. D., Sundahl, E., & Westropp, J. L. (2013).** AAFP and ISFM Feline Environmental Needs Guidelines. *Journal of Feline Medicine and Surgery*, 15(3), 219–230. (`PMC11383066`)
- **Ellis, S. L. H., Thompson, H., Guijarro, C., & Zulch, H. E. (2015).** The influence of body region, handler familiarity and order of region handled on the domestic cat's response to being stroked. *Applied Animal Behaviour Science*, 173, 60–67.
- **Eyre, R., Trehiou, M., Marshall, E., Carvell-Miller, L., Goyon, A., & McGrane, S. (2022).** Aging cats prefer warm food. *Journal of Veterinary Behavior*, 47, 86–92.
- **Hart, B. L., Hart, L. A., Thigpen, A. P., & Willits, N. H. (2021).** Characteristics of plant eating in domestic cats. *Animals*, 11(7), 1853. (`PMC8300339`)
- **Haywood, C., Ripari, L., Puzzo, J., Foreman-Worsley, R., & Finka, L. R. (2021).** Providing humans with practical, best practice handling guidelines during human–cat interactions increases cats' affiliative behaviour and reduces aggression and signs of conflict. *Frontiers in Veterinary Science*, 8, 714143.
- **Heffner, R. S., & Heffner, H. E. (1985).** Hearing range of the domestic cat. *Hearing Research*, 19(1), 85–88.
- **Humphrey, T., Proops, L., Forman, J., Spooner, R., & McComb, K. (2020).** The role of cat eye narrowing movements in cat–human communication. *Scientific Reports*, 10, 16503.
- **Kogan, L. R., & Grigg, E. K. (2021).** Laser light pointers for use in companion cat play: Association with guardian-reported abnormal repetitive behaviors. *Animals*, 11(8), 2178. (`PMC8388446`)
- **Li, X., et al. (2005).** Pseudogenization of a sweet-receptor gene accounts for cats' indifference toward sugar. *PLOS Genetics*, 1(1), e3.
- **Lord, L. K., Griffin, B., Slater, M. R., & Levy, J. K. (2010).** Evaluation of collars and microchips for visual and permanent identification of pet cats. *Journal of the American Veterinary Medical Association*, 237(4), 387–394.
- **McGrane, S. J., Gibbs, M., Hernangomez de Alvaro, C., Dunlop, N., Winnig, M., Klebansky, B., & Waller, D. (2023).** Umami taste perception and preferences of the domestic cat (*Felis catus*), an obligate carnivore. *Chemical Senses*, 48, bjad026.
- **National Research Council (NRC). (2006).** *Nutrient Requirements of Dogs and Cats.* National Academies Press.
- **Noel, A. C., & Hu, D. L. (2018).** Cats use hollow papillae to wick saliva into fur. *Proceedings of the National Academy of Sciences (PNAS)*, 115(49), 12377–12382. (`PMC6298077`)
- **Piccione, G., Marafioti, S., Giannetto, C., Panzera, M., & Fazio, F. (2013).** Daily rhythm of total activity pattern in domestic cats (*Felis silvestris catus*) maintained in two different housing conditions. *Journal of Veterinary Behavior*, 8(4), 189–194.
- **Reis, P. M., Jung, S., Aristoff, J. M., & Stocker, R. (2010).** How cats lap: Water uptake by *Felis catus*. *Science*, 330(6008), 1231–1234.
- **Rodan, I., Dowgray, N., Carney, H. C., Carozza, E., Ellis, S. L. H., Heath, S., Niel, L., St Denis, K., & Taylor, S. (2022).** 2022 AAFP/ISFM Cat Friendly Veterinary Interaction Guidelines: Approach and handling techniques. *Journal of Feline Medicine and Surgery*, 24(11), 1093–1132. (`PMC10845437`)
- **Uenoyama, R., Miyazaki, T., Hurst, J. L., Beynon, R. J., Adachi, M., Murooka, T., Onoda, I., Miyazawa, Y., Katayama, R., Yamashita, T., Kaneko, S., Nishikawa, T., & Miyazaki, M. (2021).** The characteristic response of domestic cats to plant iridoids allows them to gain chemical defense against mosquitoes. *Science Advances*, 7(4), eabd9135. (`PMC7817105`)
- **Vinke, C. M., Godijn, L. M., & van der Leij, W. J. R. (2014).** Will a hiding box provide stress reduction for shelter cats? *Applied Animal Behaviour Science*, 160, 86–93.
- **Vitale, K. R., Behnke, A. C., & Udell, M. A. R. (2019).** Attachment bonds between domestic cats and humans. *Current Biology*, 29(18), R864–R865.
- **Vitale Shreve, K. R., Mehrkam, L. R., & Udell, M. A. R. (2017).** Social interaction, food, scent or toys? A formal assessment of domestic pet and shelter cat (*Felis silvestris catus*) preferences. *Behavioural Processes*, 141(3), 322–328.
