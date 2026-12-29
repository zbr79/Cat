# Audit 03 — Breed Personality, Temperament & Behavioral Differentiation

> **Scope:** Read-only code-cited audit of `crates/cat-core/src/{types,genome,brain,physiology,lib}.rs`, `crates/cat-wasm/src/lib.rs`, `crates/cat-wasm/web/audio.js`, `v3_cat_meta.json`, `scratch/build_v3_studio_card.py`, and `docs/research/07-cat-breeds-coats-and-behavior-catalog.md`.
> **Confidence Key:** `HIGH` = directly verified in code/data/cited paper; `MED` = extrapolated from closely related pedigree cluster in doc `07`; `LOW` / `GUESS` = noted explicitly where applicable.
> **Core Verdict (`HIGH`):** All 9 studio breeds currently behave like **near-identical clones with swapped coats and 1 of 3 walk loops** due to **four compounding architectural disconnects**: (1) 9 breeds collapse onto 3 core Rust IDs (`0`, `1`, `2`), (2) the 3D studio ignores almost all WASM brain/biomech outputs, (3) `brain.rs`, `physiology.rs`, and `audio.js` hardcode identical locomotion, grooming, play, sleep, trust, vocal timbre, and personal-space constants, and (4) `BreedBehaviorProfile` lacks the schema fields required to express distinct breed behavior.

---

## 1. Executive Summary of Clone-Making Defects

| # | Severity | Layer | Defect Summary | Primary Code Citation | Confidence |
|---|---|---|---|---|---|
| D1 | **CRITICAL** | Studio → WASM | **9 studio breeds collapse onto 3 core IDs (`0`, `1`, `2`)**; breeds `3..=7` are unreachable. Five placid breeds share `Tuxedo` (`2`); `Tuxedo Longhair` gets `OrangeMackerelTabby` (`0`). | `build_v3_studio_card.py:56-147, 1073`; `types.rs:4-14` | `HIGH` |
| D2 | **CRITICAL** | Studio Runtime | **WASM `brain` + `biomech` outputs are orphaned**: JS only reads `hunger`, `thirst`, `trust`, and `audio`, driving all motion/mood/blinks/purrs from local uniform timers. | `build_v3_studio_card.py:1511-1558` | `HIGH` |
| D3 | **CRITICAL** | Studio CSP Fallback | `createCspSafeCatBrain()` implements `cat_set_breed() {}` as an empty no-op with hardcoded state/vocal events for all 9 breeds. | `build_v3_studio_card.py:827-852` | `HIGH` |
| D4 | **CRITICAL** | Studio Motion | **6/9 breeds share `Walk_Plush`, 2 share `Walk_Brisk`, only 1 gets `Walk_Cobby`**; only 9 clips exist (no groom, stalk, pounce, knead, bury, head-bunt, stretch, or distinct nap clips). | `build_v3_studio_card.py:65-145`; `v3_cat_meta.json:8-41` | `HIGH` |
| D5 | **HIGH** | Core Schema | `BreedArchetypeId` only models 8 DSH/early breeds; **7 of 9 studio breeds are missing** (Ragdoll, BLH, Doll Persian, Golden Tabby, Tuxedo LH, Silver Chinchilla, Seal Himalayan). No heterochromia, fur length, or 4 key doc-`07` quirks. | `types.rs:4-14, 79-120, 143-175`; `genome.rs:9-167, 383-428` | `HIGH` |
| D6 | **HIGH** | Core Audio | **`audio.js` is 100% breed-blind**: identical purr (26.8 Hz), meow (420–680 Hz), trill (280–560 Hz), hiss, chatter, and pawstep (215 Hz) across every breed. | `audio.js:168-223, 544-597, 638-922, 1123-1131` | `HIGH` |
| D7 | **HIGH** | Core Brain | **Zero `profile` argument** in `score_eat`, `step_eat`, `step_groom`, `step_play_stalk`, `step_zoomies`, `step_scratch`, `step_patrol`, `step_retreat`, `choose_sleep_posture`, and `move_toward`. | `brain.rs:563, 602, 848, 923, 973, 1042, 1073, 1147, 1515, 1741` | `HIGH` |
| D8 | **HIGH** | Core Brain | **Hardcoded locomotion, ritual, and rest constants** (walk `0.16`, stalk `0.12`, lunge `0.28`, retreat `0.34`, zoomies `0.44`, lap `3.5 Hz`, groom `6.5s`, knead `2.6s`/`1.0s`, `bury` `30%/15%`). | `brain.rs:6-12, 591, 622-737, 772-789, 822-826, 944-965, 1063-1065` | `HIGH` |
| D9 | **HIGH** | Core Physiology | **Identical trust ceiling, petting tolerance curve, grooming build rate, and belly gate (`0.85`)**; initial `trust` spans only `[0.275..0.299]` across extremes. | `physiology.rs:35-46, 107, 241-255, 343, 545-553, 640-653` | `HIGH` |
| D10 | **MED** | Core Lifecycle / Bug | `import_save_bytes` re-runs `adopt_profile` on saved advancing `rng_seed` (**mutating personality on every reload**); `doFeed()` serves `DryKibble` (`1`) while toast says `"wet salmon"`. | `cat-core/src/lib.rs:356, 385-387`; `build_v3_studio_card.py:984, 987`; `types.rs:598-607` | `HIGH` |

---

## 2. Detailed Code-Cited Defect Audit

### 2.1 Studio Breed-ID Collapse (`build_v3_studio_card.py:56-147`) — `HIGH`

Clicking any breed chip runs `wasm.cat_set_breed(b.core)` (`build_v3_studio_card.py:1073`). Actual mapping:

| Studio ID & Label | Assigned `core` | Actual Rust Archetype Loaded | Behavioral Contradiction vs. Real Breed | Studio Walk Clip |
|---|---|---|---|---|
| `01_ragdoll` (布偶 Ragdoll) | `2` | `Tuxedo` (`E=0.74, I=0.64, G=0.70, perch=0.64, BoxObsessive/ChattyGreeter/BirdChatterer`) | Doc `07:125-127, 231`: Ragdoll is **lowest activity** (`E=0.32`), **lowest elevation** (`-0.30`), **highest agreeableness** (`G=0.92`, `LapMelter`). Completely inverted! | `Walk_Plush` |
| `02_bsh_blue_white` (蓝白英短) | `2` | `Tuxedo` (`E=0.74, I=0.64, vocal=0.68`) | **`BritishShorthair = 7` already exists** (`genome.rs:149-167`, `E=0.26, I=0.20, vocal=0.24, QuietCompanion`) yet is unused! | `Walk_Cobby` |
| `03_blh_cream_white` (乳白英长) | `2` | `Tuxedo` | Placid British Longhair plays as hyper-inquisitive shorthair investigator. | `Walk_Plush` |
| `04_ginger_tabby` (橘毛) | `0` | `OrangeMackerelTabby` (`E=0.72, I=0.78, G=0.82, N=0.18`) | Only breed mapped to its matching archetype (still lacks goofy play/belly-flop/vocal timbre). | `Walk_Brisk` |
| `05_persian_oddeye` (球球 Odd-Eye) | `2` | `Tuxedo` | Doll-face white Persian (lowest activity/sociability cluster in Mikkola 2021, doc `07:19-20`) runs as bold high-energy `Tuxedo`. Missing `VisualOrient` option (`07:95-96`). | `Walk_Plush` |
| `06_golden_tabby` (花花) | `0` | `OrangeMackerelTabby` (`I=0.78, N=0.18, FoodClock`) | Fluffy doll-face golden Persian/BLH mix behaves identically to goofy short-haired ginger boy. | `Walk_Plush` |
| `07_tuxedo_longhair` (妃妃) | `0` | `OrangeMackerelTabby` | **`Tuxedo = 2` already exists** (`genome.rs:49-67`) yet `07_tuxedo_longhair` is wired to `OrangeMackerelTabby` (`0`)! | `Walk_Brisk` |
| `08_silver_chinchilla` (糖糖) | `2` | `Tuxedo` (`N=0.25, E=0.74`) | Dainty, shy-refined Silver Chinchilla Persian behaves like a loud, low-neuroticism box-auditor. | `Walk_Plush` |
| `09_seal_himalayan` (桃桃) | `1` | `ClassicBrownTabby` (`perch=0.62, BirdChatterer, BoxObsessive`) | Persian × Siamese colorpoint hybrid behaves like wild-type brown mouser. | `Walk_Plush` |

- **Result:** Breeds `01`, `02`, `03`, `05`, `08` share **100% identical Rust minds**; `04`, `06`, `07` share **100% identical Rust minds**; `3=Calico`, `4=SolidBlack`, `5=RussianBlue`, `6=Siamese`, `7=BritishShorthair` are dead code in the studio.
- **Hidden `HissSoft` blackout:** `brain.rs:379` only emits `VocalKind::HissSoft` when `profile.neuroticism > 0.60`. Among all 8 Rust breeds, only `RussianBlue` (`0.74`) passes — **0 of 9 studio breeds can ever hiss**.
- **Hidden toy-interest blackout:** `brain.rs:426` triggers toy play if `profile.extraversion > 0.35`. All 3 reachable core IDs (`0: 0.72`, `1: 0.60`, `2: 0.74`) clear it — **100% of studio breeds react identically to toys**.

### 2.2 Studio Runtime Clone Hardcoding (`build_v3_studio_card.py`) — `HIGH`

Even if `core` IDs were fixed tomorrow, the studio HTML bypasses the brain completely:
- **Orphaned WASM snapshot (`L1540-1558`):** Only `snap.drives.hunger`, `snap.drives.thirst`, `snap.drives.trust` update HUD bars, and `snap` feeds `audio.update(snap)`. Never read: `snap.cat.{x,y,vx,vy,posture,action,intention,sleep_stage,ear_*,tail_*,pupil_dilation,eyelid_open,blink_mode,back_skin_ripple,body_tension,overstim_stage}`, `snap.recap.{status_line,warning_cue}`, `snap.breed`.
- **Uniform HUD mood (`L1511-1520`):** `formatMood()` reads only JS timers (`eatDrinkTimer`, `purrTimer`, `toyActive`, `currentAnim`, `currentSpeed`).
- **Uniform locomotion & turn rates:**
  - `activeNaturalWalkSpeed()` (`L899-904`) scales only by `curScale.z` (`0.93`–`1.06`, ±6.5%). Six breeds run `Walk_Plush` (`1.4s`, `0.1534 m/s`, `stance=0.68`); two run `Walk_Brisk` (`1.0s`, `0.2516 m/s`, `stance=0.62`); one runs `Walk_Cobby` (`1.2667s`, `0.1370 m/s`, `stance=0.68`).
  - `turnRate = toyActive ? 3.3 : 2.55` (`L1602`), `Turn_Step` timeScale `1.15` (`L1613`).
  - `cruise = toyActive ? natSpd * 1.42 : natSpd * 1.04` (`L1616`).
- **Uniform restlessness & roam radius:**
  - `wanderCountdown`: init `7.5` (`L889`), auto `8.5 + rand * 5.0` (`L1585`), post-turn `10.0` (`L956`), post-call `11.0` (`L1160`).
  - `pick360ExplorePoint` (`L920-939`): `dist = 0.58 + rand * 0.55`, clamp `r <= 1.22`, `forceBehind = 0.65` (`L1586`).
- **Uniform interaction, petting, play, and blinks:**
  - `doPet()` (`L1000-1013`): always calls `cat_brush_stroke()`, `cat_slow_blink()`, and `cat_set_pointer(0.5, 0.5, 0.25, 1, 1)` (hardcoded `PetZone::Chin` regardless of click hit-bone!), holds `purrTimer = 3.4s`, plays `Happy_Purr`, prints `"leans into your hand and purrs"`.
  - `doToyToggle()` (`L1015-1028`, `L1571-1580`): yarn ball always loops at `toyAngle += dt * 1.15`, cat always chases `tx * 0.78, tz * 0.78`.
  - `eatDrinkTimer = 5.0` (`L1642`), `manualPoseTimer = 20.0` (`L1039`), single merged `Eat_Drink` clip, single `Flop_Melt` nap clip, **zero grooming trigger or clip**.
  - `blinkCountdown = 3.2 + rand * 3.5` and `slowBlinkDur = 0.20` (`L1692, 1695`) — **hardcoded 200 ms fast blink**, never a real affiliative slow blink!
  - Pointer gaze (`L1667-1688`): `mouseNdcX * 0.24`, `mouseNdcY * 0.14`, lerp `dt * 4.5` — identical eye-contact boldness across timid and fearless breeds.
- **UI/Data bugs:**
  - `doFeed()` (`L984, 987`): calls `wasm.cat_serve_food(1)` (**`DryKibble`** per `types.rs:598-607`), yet toast displays `"Served fresh wet salmon"`.
  - Initial HTML `#build-pill` (`L326`) reads `"Large Regal · Plush Glide"`, conflicting with `BREED_DEFS[0].build` (`L60`, `"Large Plush · Soft Glide"`).
  - `createCspSafeCatBrain()` (`L817-854`) drops `cat_set_breed()`, pins `trust: 0.48`, `purr_intensity: 0.85/0.88`, `vocal_event: "Trill"`.

### 2.3 `genome.rs` & `types.rs` Schema, Missing Breeds, and Research Drift — `HIGH`

- **Missing breeds & truncated enum:** `BreedArchetypeId` (`types.rs:4-14`) has 8 variants (`0..=7`), unit-locked by `genome.rs:383-428` (`assert_eq!(names.len(), 8)`). Seven studio breeds do not exist in Rust at all.
- **Missing visual genetics:** `CatVisualGenome` (`types.rs:143-157`) has only one `eye_rgb: [u8; 3]` (**cannot represent `05_persian_oddeye` heterochromia!**), and lacks `fur_length`, `tail_plume`, `ear_tufts`, `muzzle_length`, `CoatPattern::SolidWhite`, `GoldenTabby`, `SilverChinchilla`, and `BicolorLonghair`.
- **Missing `QuirkTag`s vs. doc `07:220-258`:** `types.rs:109-120` lacks `BiscuitMaker`, `PhantomBurier`, `LapMelter`, `WaterPaddler`, and `VisualOrient`. Meanwhile `ChattyGreeter` (4/8), `SunbeamChaser` (3/8), `BoxObsessive` (3/8), `BirdChatterer` (3/8), and `QuietCompanion` (3/8) are recycled heavily, compressing behavioral uniqueness. No 30% 3rd-slot quirk swap on adoption (`07:203`).
- **Missing behavioral fields in `BreedBehaviorProfile` (`types.rs:161-175`):** Only 9 floats (`N, E, D, I, G, vocal_chattiness, thermal_sunbeam, water_curiosity, perch_elevation`). Zero fields for: gait speed/cadence/bob/tail carriage, vocal timbre/pitch/style distribution, trust curve/initial trust/latency, lap-flop/belly-up gates/petting stamina, play style, grooming frequency/coat maintenance, or personal-space standoff/gaze avoidance.
- **Scale & math drift vs. doc `07:211-238`:**
  - `genome.rs:6-7` clamps all 9 floats into `[0.12, 0.94]`, replacing doc `07`'s multipliers (`vocal: 0.55–2.20`, `thermal: 0.90–1.70`, `water: 1.00–1.75`, signed `perch: -0.30..+0.45`).
  - With `vocal_probability` (`brain.rs:1362`: `base * (0.30 + 1.35 * chat)`), Siamese (`0.92`) vs BSH (`0.24`) yields only `2.47×` raw scaling (`1.542/0.624`) vs doc `07`'s `4.0×` (`2.20/0.55`) before clamping.
  - `JITTER_RADIUS = 0.06` triangular (`genome.rs:5, 328`, σ ≈ `0.0245`) vs doc `07:53, 194` Gaussian σ = `0.08`.
  - Quirk mismatch: `BritishShorthair` in `genome.rs:153-157` drops `SunbeamChaser` (contradicting both `07:230` and `brain.rs:2082-2086` test fixture!). `OrangeMackerelTabby` sets `E=0.72` (`07:222`: `0.68`); `Calico` sets `D=0.76` (`07:225`: `0.72`).
- **Wire snapshot hides personality:** `BreedSnapshot` (`types.rs:803-847`) omits `quirks` and all 9 behavioral floats, so no frontend (3D studio or audio engine) can read breed temperament from WASM.
- **Save/reload personality mutation bug (`cat-core/src/lib.rs:356, 385-387`):** `export_save_bytes` writes the *advancing* `self.rng.state()`, and `import_save_bytes` feeds that mutated seed into `genome::adopt_profile`, **rerolling the cat's personality on every reload**!

### 2.4 `brain.rs` & `physiology.rs` Hardcoded Clone Logic — `HIGH`

- **Locomotion (`brain.rs:6-11, 563-600`):** `WALK_SPEED = 0.16`, `STALK_SPEED = 0.12`, `LUNGE_SPEED = 0.28`, `RETREAT_SPEED = 0.34`, `ZOOMIES_SPEED = 0.44`, `stride = 0.055 / 0.068`. `move_toward()` never receives `profile`.
- **Eating & drinking (`brain.rs:602-741, 1515-1533`):** `score_eat()` takes no `profile` (no `FoodClock` wet-valence bonus, no flat-faced Persian shallow-bowl penalty beyond global `0.82`). `step_eat` hardcodes `1.5s` sniff, `dt * 0.065` chew, `5.5s` max, `0.42s` foley, `bury_chance = 0.30/0.15` (ignores `PhantomBurier`), `2.8s` post-meal groom. `step_drink` hardcodes `WATER_LAP_PERIOD_SECS = 1/3.5`, `dt * 0.055`, `4.5s` max; ignores `water_curiosity`; `FountainSnob` only extends paw-tap `1.0s → 1.4s`. Food-wake thresholds (`brain.rs:402-403`: `hunger > 0.20` LightNrem, `> 0.70` DeepRem) ignore food motivation.
- **Grooming (`brain.rs:1042-1071, 1407-1412`; `physiology.rs:35-36, 545-553`):** `score_intention(Groom)` and `step_groom` take no `profile`; fixed `6.5s` wash, `0.90s` lick foley, `GroomFace` only; `K_GROOM_BUILD` ignores coat length (`fur_plushness`). Longhairs groom identically to shorthairs!
- **Play & zoomies (`brain.rs:923-1003`):** Neither `step_play_stalk` nor `step_zoomies` takes `profile`. Fixed `LUNGE_SPEED` at `dist < 0.22`, `BatToy` at `<= 0.095` for `0.95s`, fixed 4-anchor zoomie loop (`RoomCenter -> Armchair -> ScratchPost -> SunbeamRug`) at `0.44 m/s`. `step_scratch` (`4.5s`, `0.48s` foley) and `step_patrol` (`2.2s` sniff) also ignore `profile`.
- **Sleep & lap-flop (`brain.rs:743-846, 1741-1756`):** `choose_sleep_posture` takes no `profile` (`BellyUp`: `trust >= 0.72 && warmth >= 0.58 && arousal < 0.35`; `SideSprawl`: `warmth >= 0.50 && trust >= 0.42`). Kneading (`L772-775`) is fixed `2.6s` on rug/armchair else `1.0s` (ignores `BiscuitMaker`). `wake_thresh = 0.26 + 0.08 * crep`, `min_sleep = 14.0s`, `StretchWake = 2.2s`.
- **Social, personal space & retreat (`brain.rs:350-375, 433-453, 1099-1191, 1934-2001`):**
  - `step_seek_player` always performs `1.4s HeadBunt` then `Loaf` (`trust > 0.55 && dwell > 8.0`).
  - `choose_social_anchor` only picks among 3 static anchors (`RoomCenter`, `SunbeamRug`, `Armchair`); `VelcroShadow` only toggles weight `1.4 vs 0.8`, never maintaining breed-specific cursor standoff.
  - `check_tier0_interrupt` hardcodes `pointer_dist < 0.22`, `trust < 0.80`, `disengage = 18.0s vs 14.0s`. `step_retreat` ignores `profile`.
  - `slow_blink_received` (`L433-453`) always forces `SeekPlayer` regardless of shyness or independence.
  - `clamp01(profile.perch_elevation)` crushes negative elevation preferences to `0.0`, while `choose_rest_anchor` still gives `WindowPerch` base `0.18 + 0.15 * N` (`L1820-1822`) and `WindowWatch` hardcodes `RoomAnchorId::WindowPerch` (`L887`).
- **Physiology trust & petting (`physiology.rs:38, 45-46, 107, 241-255, 343, 640-653`):**
  - Initial `trust` is compressed into `[0.275, 0.299]` (`0.28 + 0.03*(G-N)`).
  - `HIGH_TRUST_SENSITIVE_GATE = 0.85`, `THRESHOLDS = [0.45, 0.58, 0.68, 0.78, 0.87, 0.94]`, `STIM_HALF_LIFE_SECS = 55.0`, and `zone_stim_gain` are global constants. No `LapMelter` (`0.70×` stim buildup).
- **Status text & routine (`brain.rs:1196-1281, 1380-1389`):** `human_status_line` is breed-agnostic and hardcodes `"her"` even for ~80% male orange tabbies. `meal_window_anticipation` hardcodes `7.5` and `19.0` hours, ignoring learned `routine_bins`.

### 2.5 `audio.js` Zero Vocal Differentiation — `HIGH`

- `CatAudio.update(snapshot)` (`audio.js:168-223`) reads `snapshot.audio` and `snapshot.room.fountain_active` only; **never reads `snapshot.breed`**.
- Identical synthesis across all 9 breeds: purr `26.8 Hz` / formant `185 Hz` (`L544-545`), solicitation `365 Hz` (`L567`), `TrillGreet` `280→380→560 Hz` `0.24s` (`L641-647`), `MeowSoft` `460→620→410 Hz` `0.32s` (`L593`), `MeowDemand` `420→680→390 Hz` `0.48s` (`L596`), `BirdChatter` `1020→760 Hz` `4–5` bursts (`L786-793`), `YawnSqueak` `920→540 Hz` `0.30s` (`L847-852`), `HissSoft` `2600→1900 Hz` `0.22s` (`L892-900`), `PawStep` `215→135 Hz` (`L1129-1130`).
- `step_beg_at_bowl` (`brain.rs:1034`) unconditionally emits `VocalKind::MeowDemand` even for breeds that chirp/stare silently rather than yowl.

---

## 3. Target 9-Breed Behavioral Parameter Matrix (Concrete Spec)

> **Evidence Note:**
> - **`HIGH` grounded** (Salonen 2019, Mikkola 2021, Hart & Hart 2013, Kaelin/Toh 2025, David 2014 via doc `07`): `01_ragdoll`, `02_bsh_blue_white`, `04_ginger_tabby`, `05_persian_oddeye`, `07_tuxedo_longhair` (Tuxedo temperament + longhair grooming coat).
> - **`MED` extrapolated** (pedigree cluster interpolation — not separate cohorts in doc `07`): `03_blh_cream_white` (BSH × Persian placid bridge), `06_golden_tabby` (Persian/BLH doll-face + warm tabby sociability), `08_silver_chinchilla` (refined dainty Persian sub-line), `09_seal_himalayan` (Persian frame × Siamese colorpoint heritage).

### 3.1 Core Identity, Feline Five, Sensory Biases & Quirks

*(Using doc `07` un-compressed scales: `vocal ∈ [0.45..1.80]`, `thermal ∈ [0.85..1.45]`, `water ∈ [0.90..1.40]`, signed `perch ∈ [-0.35..+0.40]` — do NOT `clamp01` `perch`!)*

| # | Breed (New Enum ID) | Conf. | `N` | `E` | `D` | `I` | `G` | `vocal` | `thermal` | `water` | `perch` | 3 Signature Quirks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `01_ragdoll` (`Ragdoll=8`) | `HIGH` | `0.18` | `0.30` | `0.24` | `0.22` | `0.94` | `0.85` | `1.08` | `1.00` | **`-0.32`** | `LapMelter`, `VelcroShadow`, `BiscuitMaker` |
| 2 | `02_bsh_blue_white` (`BritishShorthair=7`) | `HIGH` | `0.26` | `0.24` | `0.46` | `0.18` | `0.56` | **`0.50`** | `0.92` | `0.95` | `-0.18` | `QuietCompanion`, `BoxObsessive`, `FoodClock` |
| 3 | `03_blh_cream_white` (`BritishLonghair=9`) | `MED` | `0.28` | `0.28` | `0.36` | `0.20` | `0.68` | `0.60` | `0.98` | `0.95` | `-0.24` | `QuietCompanion`, `BiscuitMaker`, `SunbeamChaser` |
| 4 | `04_ginger_tabby` (`OrangeMackerelTabby=0`) | `HIGH` | **`0.16`** | `0.74` | `0.56` | **`0.80`** | `0.84` | `1.28` | `1.10` | `1.05` | `+0.10` | `FoodClock`, `SunbeamChaser`, `BiscuitMaker` |
| 5 | `05_persian_oddeye` (`DollPersian=10`) | `HIGH` | `0.32` | **`0.20`** | `0.22` | **`0.15`** | `0.76` | `0.58` | `1.15` | `0.92` | **`-0.35`** | `QuietCompanion`, `LapMelter`, `VisualOrient`\* |
| 6 | `06_golden_tabby` (`GoldenTabby=11`) | `MED` | `0.34` | `0.42` | `0.34` | `0.30` | `0.74` | `0.78` | `1.12` | `1.00` | `-0.10` | `SunbeamChaser`, `BiscuitMaker`, `GentleBoundary` |
| 7 | `07_tuxedo_longhair` (`TuxedoLonghair=12`) | `HIGH` | `0.24` | **`0.76`** | **`0.62`** | `0.64` | `0.68` | `1.38` | `1.00` | `1.12` | **`+0.25`** | `BoxObsessive`, `ChattyGreeter`, `BirdChatterer` |
| 8 | `08_silver_chinchilla` (`SilverChinchilla=13`) | `MED` | **`0.56`** | `0.32` | `0.38` | `0.24` | `0.62` | `0.65` | `1.08` | `1.20` | `+0.05` | `FountainSnob`, `GentleBoundary`, `QuietCompanion` |
| 9 | `09_seal_himalayan` (`SealHimalayan=14`) | `MED` | `0.30` | `0.38` | `0.44` | `0.28` | `0.86` | **`1.45`** | **`1.30`** | `1.02` | `-0.16` | `ChattyGreeter`, `VelcroShadow`, `SunbeamChaser` |

*\*`VisualOrient` for `05_persian_oddeye` is optional/toggleable per doc `07:95-96, 258` (~40% odd-eyed white hearing nuance framed warmly: heightened visual cursor-wave response, calmer off-screen startle).*

### 3.2 Gait Cadence, Locomotion & Roaming

*(Separates the 6-way `Walk_Plush` clump with distinct clip/tempo, stride, bob, tail carriage, turn rate, and studio roaming envelope.)*

| Breed | Walk Clip / Style Variant | Nat. Speed (m/s) | Cycle (s) | Stance % | Stride (m) | Head/Body Bob & Tail Carriage | Turn Rate (rad/s) | Wander Interval (s) | Roam Radius (m) | Retreat / Zoomies (m/s) |
|---|---|---|---|---|---|---|---|---|---|---|
| `01_ragdoll` | `Walk_Glide_Heavy` | `0.135` | `1.52` | `0.71` | `0.205` | Fluid drifting glide; low plumed tail sweeping gently | `1.85` | `16–26` | `0.85` | `0.24 / 0.28` (rare) |
| `02_bsh_blue_white` | `Walk_Cobby` | `0.128` | `1.32` | `0.70` | `0.169` | Side-to-side teddy roll; horizontal blunt tail | `1.75` | `20–32` | `0.72` | `0.22 / 0.25` (rare) |
| `03_blh_cream_white` | `Walk_Plush_Sway` | `0.132` | `1.44` | `0.70` | `0.190` | Soft weighted waddle + slow chest sway; low plume | `1.80` | `18–28` | `0.78` | `0.23 / 0.26` (rare) |
| `04_ginger_tabby` | `Walk_Brisk_Bounce` | `0.245` | `0.98` | `0.62` | `0.240` | Bouncy eager trot; tall vertical `"?"` tail tip | `3.20` | `6–11` | `1.32` | `0.36 / 0.50` (frequent) |
| `05_persian_oddeye` | `Walk_Cloud_Float` | `0.115` | `1.62` | `0.74` | `0.186` | Deliberate regal slow-step; ruffled low-drag plume | `1.55` | `24–38` | `0.62` | `0.20 / 0.22` (very rare) |
| `06_golden_tabby` | `Walk_Plush_Gentle` | `0.155` | `1.38` | `0.68` | `0.214` | Cushioned unhurried amble; mid-height curved tail | `2.15` | `12–19` | `0.95` | `0.28 / 0.34` (modest) |
| `07_tuxedo_longhair` | `Walk_Brisk_Prance` | `0.230` | `1.04` | `0.63` | `0.239` | Lithe aristocratic direct-register prance; proud high S-tail | `3.10` | `7–12` | `1.28` | `0.38 / 0.48` (high) |
| `08_silver_chinchilla` | `Walk_Dainty_Tiptoe` | `0.140` | `1.42` | `0.66` | `0.199` | Light, precise tiptoe steps; poised mid-low plume | `2.45` | `14–22` | `0.90` | `0.35 / 0.33` (startle-fast) |
| `09_seal_himalayan` | `Walk_Plush_Purposeful` | `0.148` | `1.40` | `0.69` | `0.207` | Velvet soft glide *toward human*; warm upright tip-curve | `2.05` | `13–21` | `0.92` | `0.25 / 0.30` (mild) |

### 3.3 Vocalization Style & `audio.js` Acoustic Signature

*(Passes `voice` params from `BreedSnapshot` into `CatAudio` so each breed is immediately recognizable eyes-closed.)*

| Breed | Cooldown Scale | Trill / MeowSoft / Demand / Chirp / Silent Mix | Base f0 Range (Hz) | Meow Dur (s) & Timbre | Purr f0 (Hz) & Gain | PawStep f0 (Hz) | BegAtBowl Vocal Style |
|---|---|---|---|---|---|---|---|
| `01_ragdoll` | `1.25×` | `45% / 25% / 5% / 15% / 10%` | `390–660` | `0.22–0.28` airy, breathy, soft edge | `24.5` Hz, loud (`+2 dB`) | `165→105` (heavy pad) | Soft airy trill + expectant gaze |
| `02_bsh_blue_white` | `2.00×` | `15% / 30% / 5% / 10% / 40%` | `310–510` | `0.18–0.24` warm low baritone sigh | `25.0` Hz, understated (`-2 dB`) | `155→98` (dense thump) | Quiet sit & slow blink (rare soft mew) |
| `03_blh_cream_white` | `1.70×` | `25% / 30% / 5% / 15% / 25%` | `340–550` | `0.22–0.27` mellow velvet hum | `25.5` Hz, plush (`-1 dB`) | `160→102` (muffled) | Soft low hum-mew + paw settle |
| `04_ginger_tabby` | `0.78×` | `35% / 15% / 25% / 20% / 5%` | `420–760` | `0.30–0.44` sunny bold upward slide | `27.5` Hz, hearty (`+2 dB`) | `225→145` (brisk tap) | Upbeat `"mrrp-mrow!"` early bowl patrol |
| `05_persian_oddeye` | `1.85×` | `20% / 35% / 0% / 30% / 15%` | `520–880` | `0.16–0.22` tiny bell-like squeak | `28.5` Hz, silky (`0 dB`) | `190→125` (cotton puff) | Tiny melodic squeak + wide eye stare |
| `06_golden_tabby` | `1.30×` | `40% / 25% / 5% / 20% / 10%` | `430–710` | `0.24–0.30` warm musical coo | `26.8` Hz, gentle (`0 dB`) | `205→130` (soft pad) | Gentle double-chirp near bowl |
| `07_tuxedo_longhair` | `0.74×` | `35% / 15% / 20% / 25% / 5%` | `410–740` | `0.26–0.40` crisp snappy conversational | `26.2` Hz, steady (`+1 dB`) | `215→135` (crisp tap) | Crisp insistent rising `"brrrp-ow?"` |
| `08_silver_chinchilla` | `1.65×` | `30% / 25% / 0% / 35% / 10%` | `560–940` | `0.15–0.20` delicate high flute-chirp | `29.2` Hz, whisper (`-3 dB`) | `250→165` (dainty tick) | Rare dainty chirp + dignified retreat |
| `09_seal_himalayan` | **`0.68×`** | `30% / 25% / 25% / 15% / 5%` | `360–680` | `0.34–0.52` soft Siamese-lite cadence | `26.0` Hz, warm (`+2 dB`) | `195→125` (velvet pad) | Sweet persistent velvet meow duet |

### 3.4 Trust Curve, Startle & Social Bonding

| Breed | Day-1 Init Trust | Pet Trust Gain Mult | Slow-Blink Trust Mult | Slow-Blink Response Action | Belly/Paw Gate (`trust >=`) | Startle Pointer Speed / Dist | Disengage Timer (s) | Earned Bond Arc (D1 → W2 → W4) |
|---|---|---|---|---|---|---|---|---|
| `01_ragdoll` | `0.42` | `1.25×` | `1.20×` | Immediate melt + soft trill | `0.48` | `2.70` / `0.14` | `8.0` | D1 friendly → W2 limp lap-melter → W4 instant puddle |
| `02_bsh_blue_white` | `0.26` | `0.85×` | `1.05×` | Dignified blink back (stays seated) | `0.90` | `2.45` / `0.18` | `16.0` | D1 reserved → W2 desk-corner loaf → W4 quiet side-buddy |
| `03_blh_cream_white` | `0.30` | `0.95×` | `1.10×` | Blink + lazy stretch toward you | `0.80` | `2.40` / `0.18` | `14.0` | D1 calm → W2 soft sunbeam company → W4 plush side-lean |
| `04_ginger_tabby` | **`0.46`** | `1.30×` | `1.15×` | Immediate happy trot + head-bunt | `0.55` | `2.85` / `0.12` | `7.0` | D1 best-friend rug flop → W2 food alarm → W4 belly-up goof |
| `05_persian_oddeye` | `0.28` | `0.95×` | `1.10×` | Deep owl-eye slow blink in place | `0.78` | `2.35` / `0.19` | `14.0` | D1 quiet cloud → W2 visual hand-wave warm → W4 serene lap |
| `06_golden_tabby` | `0.32` | `1.00×` | `1.15×` | Soft blink + polite half-step closer | `0.76` | `2.25` / `0.20` | `15.0` | D1 shy-sweet → W2 knead buddy → W4 selective cheek lean |
| `07_tuxedo_longhair` | `0.38` | `1.10×` | `1.15×` | Alert chirp + approaches to audit | `0.74` | `2.45` / `0.17` | `12.0` | D1 curious inspector → W2 interactive chat → W4 desk boss |
| `08_silver_chinchilla` | **`0.18`** | **`0.68×`** | **`1.30×`** | Holds gaze; steps closer only if calm | **`0.92`** | **`1.75` / `0.28`** | **`22.0`** | D1 watchful perch → W2 cautious sniff → W4 devoted whisper |
| `09_seal_himalayan` | `0.36` | `1.15×` | `1.25×` | Instant soft meow + approaches sun | `0.62` | `2.35` / `0.18` | `11.0` | D1 warm seeker → W2 sunbeam velcro → W4 talking lap-cloud |

### 3.5 Lap-Flop, Petting Tolerance, Play Style, Grooming & Personal Space

| Breed | `stim_mult` (`overstim` rate) | Sleep `BellyUp` / `SideSprawl` Gate | Signature Lap-Flop & Knead | Play Style & Toy Trigger | Grooming Build Mult / Dur (s) / Lick (s) | Personal Space Standoff (m) | Gaze Track Speed & Max Yaw | Blink Gap (s) / Slow-Blink Dur (s) | Bowl Chew Speed & Shallow-Bowl Sensitivity |
|---|---|---|---|---|---|---|---|---|---|
| `01_ragdoll` | **`0.52×`** (`LapMelter`) | `0.46 / 0.28` | **Full limp side-roll melt**, `75%` knead (`8–14s`), purr hold `6.0s` | Floor-level lazy paw-bat; ignores fast aerial wands (`speed>0.6`); no high jumps | `1.45×` / `10.0s` / `1.05s` | `0.10` (clings close) | `2.6` / `0.20 rad` | `4.2–7.0` / **`1.35s`** | `0.055/s` gentle; `0.85` |
| `02_bsh_blue_white` | `1.05×` | `0.84 / 0.56` | **Tight desk-side loaf**, `20%` knead (`2s`), purr hold `2.5s` | Brief dignified stalk + 1 swat, stops after `5s`; rare zoomies | `0.90×` / `5.5s` / `0.85s` | **`0.46`** (beside, not lap) | `2.2` / `0.18 rad` | `4.5–7.5` / `1.10s` | `0.062/s` steady; `0.84` |
| `03_blh_cream_white` | `0.88×` | `0.72 / 0.44` | **Round plush half-loaf**, `65%` knead (`7–12s`), purr hold `3.6s` | Ground-level gentle bat-and-watch; slow roll chase | `1.50×` / `10.5s` / `1.05s` | `0.36` (arm's length) | `2.4` / `0.19 rad` | `4.3–7.2` / `1.20s` | `0.058/s` polite; `0.78` |
| `04_ginger_tabby` | `0.82×` | **`0.42 / 0.25`** | **Open-rug belly-up sprawl**, `60%` knead (`6–10s`), purr hold `4.0s` | **Goofy hyper-chase**: `0.3s` dust-mote distraction, hop-bat, full 4-anchor zoomies | `0.85×` / `4.8s` / `0.72s` | `0.14` (all-in flop) | **`5.8`** / `0.34 rad` | `2.5–4.8` / `0.95s` | **`0.090/s`** eager; `0.92` (`FoodClock` early `40m`) |
| `05_persian_oddeye` | `0.70×` (`LapMelter`) | `0.62 / 0.36` | **Motionless cloud-nest**, `40%` knead (`4–6s`), purr hold `4.8s` | **Spectator**: tracks yarn with eyes/ears, lazy single paw reach if `<0.18m` | **`1.75×`** / **`12.5s`** / `1.15s` | `0.24` (calm cushion) | `2.0` / `0.16 rad` | `4.8–8.2` / **`1.45s`** | `0.045/s` dainty; **`0.62`** (flat-face needs wide dish!) |
| `06_golden_tabby` | `1.12×` (`GentleBoundary`) | `0.68 / 0.42` | **Curled pastry tuck**, `68%` knead (`8–12s`), purr hold `3.2s` | Medium stealth stalk + gentle pounce-back-to-sit | `1.55×` / `10.8s` / `1.00s` | `0.28` (respectful) | `3.4` / `0.22 rad` | `3.6–6.2` / `1.15s` | `0.056/s` tidy; **`0.66`** (doll-face whisker care) |
| `07_tuxedo_longhair` | `1.08×` | `0.64 / 0.38` | **Formal Sphinx supervision**, `30%` knead (`3s`), purr hold `3.2s` | **Agile tactical hunter**: fast pivot, corner ambush, high-perch & box zoomies | `1.35×` / `8.8s` / `0.85s` | `0.20` (desk edge boss) | **`6.2`** / `0.36 rad` | `2.4–4.5` / `0.90s` | `0.072/s` brisk; `0.82` (paws stray kibble) |
| `08_silver_chinchilla` | **`1.28×`** (`GentleBoundary`) | **`0.88 / 0.62`** | **Regal tight-curl**, `25%` knead (`3s`), purr hold `2.2s` | Selective dainty stalk; ignores loud fast toys; delicate single-paw tap | **`1.70×`** / **`12.0s`** / `1.10s` | **`0.54`** (observing distance) | `4.8` / `0.15 rad` (averts gaze if stared at) | `3.0–5.8` / `1.05s` | `0.042/s` fussy; **`0.60`** (`PhantomBurier` `0.60`, `FountainSnob`) |
| `09_seal_himalayan` | `0.78×` | `0.54 / 0.32` | **Warm sun-puddle melt**, `55%` knead (`6–10s`), purr hold `5.2s` | Moderate chase in short bursts (`6s`), pauses in sunbeam | `1.60×` / `11.2s` / `1.05s` | **`0.09`** (velcro heat-seeker) | `3.8` / `0.26 rad` | `3.4–6.0` / **`1.30s`** | `0.052/s` delicate; **`0.65`** (flat-face wide dish) |

---

## 4. Minimal Architecture Fix Plan (Data-Driven, Zero `if breed ==` Hacks)

1. **Expand `BreedArchetypeId` & `CatVisualGenome` (`types.rs`, `genome.rs`):**
   - Add variants `8..=14` (`Ragdoll`, `BritishLonghair`, `DollPersian`, `GoldenTabby`, `TuxedoLonghair`, `SilverChinchilla`, `SealHimalayan`) and map all 9 `BREED_DEFS` 1:1 (`01→8, 02→7, 03→9, 04→0, 05→10, 06→11, 07→12, 08→13, 09→14`).
   - Add `eye_rgb_right: [u8; 3]` (for `05_persian_oddeye` heterochromia), `fur_length`, `tail_plume`, and new `CoatPattern` variants.
   - Add missing `QuirkTag` variants: `LapMelter`, `BiscuitMaker`, `PhantomBurier`, `WaterPaddler`, `VisualOrient`.
   - Fix `export_save_bytes` / `import_save_bytes` to persist immutable `adoption_seed: u64` separately from advancing `rng_seed`.
2. **Add Data-Driven Trait Sub-Structs to `BreedBehaviorProfile` (`types.rs`, `genome.rs`):**
   - `LocomotionSpec { walk_speed, stalk_speed, lunge_speed, retreat_speed, zoomies_speed, turn_rate, roam_radius, wander_min_s, wander_max_s, walk_clip_id }`
   - `VocalSpec { pitch_hz_scale, formant_scale, dur_scale, purr_hz, purr_gain_db, pawstep_hz, style_weights: [f32; 5] }`
   - `BondSpec { init_trust, pet_trust_mult, blink_trust_mult, belly_paw_gate, startle_speed, startle_dist, disengage_s, personal_space_m, gaze_speed, gaze_max_yaw, blink_gap_range, slow_blink_dur_s }`
   - `HabitSpec { stim_mult, belly_up_trust, side_sprawl_trust, knead_chance, knead_dur_range, groom_build_mult, groom_dur_s, chew_rate, shallow_bowl_penalty, bury_chance, play_style_enum }`
   - Switch `perch_elevation` to signed `[-0.40..+0.45]`, `vocal`/`thermal`/`water` to doc-`07` multipliers, and Gaussian jitter σ ≈ `0.08` (clamped).
   - Expose `quirks`, `locomotion`, `vocal`, `bond`, and `habits` in `BreedSnapshot` JSON so Three.js + `audio.js` read directly from WASM.
3. **Wire `profile` into Every `brain.rs`, `physiology.rs`, and `audio.js` Path:**
   - Pass `&BreedBehaviorProfile` into `move_toward`, `score_eat`, `step_eat`, `step_drink`, `step_groom`, `step_play_stalk`, `step_zoomies`, `step_scratch`, `step_patrol`, `step_retreat`, `choose_sleep_posture`, and `human_status_line`.
   - Use `learned routine_bins` peak hours in `meal_window_anticipation`.
   - Allow `audio.js` `update(snapshot)` to read `snapshot.breed.vocal` and scale oscillator f0, formants, duration, purr frequency/gain, and pawstep pitch smoothly per breed.
   - Replace hardcoded JS timers/speeds/blinks/purrs in `build_v3_studio_card.py` with `snap.breed.*` + `snap.cat.*` (including hit-bone `PetZone` raycasting, real `doFeed(0)` for wet salmon, and CSP-mirror parity).
   - Expand GLB animation clips (beyond 9): add `Groom_Wash`, `Play_Stalk`, `Play_Bat`, `Knead_Biscuits`, `Loaf_Tight`, `Curl_Ball`, `Flop_Ragdoll`, `Belly_Up_Sprawl`, `Head_Bunt`, plus at least 5 distinct walk cycles (`Walk_Cloud`, `Walk_Glide`, `Walk_Cobby`, `Walk_Dainty`, `Walk_Brisk_Bounce`, `Walk_Brisk_Prance`).

---

## 5. Verification Tests (Proving Breeds Are No Longer Clones)

1. **Mapping & Schema Test:** All 9 studio `BREED_DEFS[i].core` values are unique (`len(set) == 9`), `02_bsh_blue_white` loads `BritishShorthair`, `07_tuxedo_longhair` loads `TuxedoLonghair`, `05_persian_oddeye` exposes mismatched L/R eye RGBs.
2. **24-Hour Behavioral Divergence Test (Rust):** Run all 9 breeds with identical seed & room; assert pairwise separation across sleep share (`05_persian > 04_ginger + 18%`), grooming time (`05_persian > 04_ginger × 2.0`), play/zoomie count (`04_ginger, 07_tuxedo > 02_bsh, 05_persian × 3.0`), `BellyUp` incidence (`01_ragdoll, 04_ginger` >> `02_bsh, 08_silver_chinchilla`), and vocal count (`09_seal_himalayan, 07_tuxedo > 02_bsh × 2.5`).
3. **Petting & Trust Divergence Test:** Continuous petting reaches `overstim_stage == 6` fastest on `08_silver_chinchilla` and slowest on `01_ragdoll` (`>= 2.0×` longer); `Belly` petting succeeds at `trust=0.55` on `01_ragdoll` and refuses on `02_bsh` / `08_silver_chinchilla`.
4. **Save/Reload Trait Invariance Test:** Export + import `CAT0` 5 times; assert all 9+ traits remain bit-identical.
5. **Acoustic & Visual Studio Check:** Measure `CatAudio` peak frequency (`08_silver_chinchilla` f0 > `02_bsh` f0 × `1.6`), rendered `m/s` (`04_ginger` > `05_persian` × `2.0`), `blink` slow-blink duration (`05_persian` ~`1.45s` vs `07_tuxedo` ~`0.90s`), and `Wet` vs `DryKibble` toast/code parity.
