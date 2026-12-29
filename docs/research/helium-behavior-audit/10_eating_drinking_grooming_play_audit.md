# 10 — Eating, Drinking, Grooming, Scratching & Play Behaviors Audit

- **Scope:** Read/watch-only audit of daily feline activities across `crates/cat-core/src/brain.rs`, `crates/cat-core/src/types.rs`, `crates/cat-core/src/biomechanics.rs`, `crates/cat-desktop/src/game.rs`, `crates/cat-desktop/src/skeleton.rs`, `crates/cat-wasm/web/renderer.js`, `crates/cat-wasm/web/audio.js`, `scratch/cat_3d_build/v3_cat_studio/03_morphs_rig_and_breed_gaits.py`, `scratch/cat_3d_build/v3_cat_studio/v3_cat_meta.json`, and `scratch/build_v3_studio_card.py`. Zero repo files edited.
- **Video evidence directly watched (all 6 assigned clips):** `cat_eating_pair.webm` (00:00–01:18), `cat_lapping_slowmo.webm` (00:00–00:11), `cat_drinking_madrid.webm` (00:00–00:22), `cat_grooming.webm` (00:00–01:18), `cat_play.webm` (00:00–00:25), `cat_scratcher.webm` (00:00–00:11).
- **Evidence labels:** `HIGH` = directly observed in watched video frames or verified line-by-line in code; `MED` = derived kinematics/parameter target calibrated from video + existing code constants; `LOW` = provisional estimate where camera angle/slow-mo obscures absolute timing; `ETHOLOGY` = standard feline behavior requested in spec but **not** visible inside these 6 clips (explicitly separated so nothing is falsely claimed as video-observed).

---

## 1. Executive Summary & Cross-Layer Gap Matrix

**Bottom line (`HIGH`):** While `brain.rs` names several good instincts (`Sniff`, `ChewDry`, `LickWet`, `PawTapWater`, `LapWater`, `PawBury`, `GroomFace`, `BatToy`, `ScratchUpright`, `StretchWake`), **none of those behaviors exist in the 3D pipeline** (`v3_cat_meta.json` ships only 9 clips, collapsing all eating AND drinking into one looping 3.0 s `Eat_Drink` head-bob clip with zero grooming, scratching, or predatory play clips). Worse, even inside `brain.rs`, `renderer.js`, and `audio.js`, every daily activity is reduced to **constant-timer, zero-jitter metronomic loops** with missing sub-phases, incorrect posture/head physics (17.6° peak-to-peak head/neck bobbing during drinking!), and logic bugs (mandatory paw-tap on 100% of drinks, treats routed to `LickWet`, batting thin air with no toy).

| Daily Activity | 3D Rig / GLB (`03_morphs_rig_and_breed_gaits.py`, `v3_cat_meta.json`) | 3D Studio Card (`build_v3_studio_card.py`) | Desktop App (`cat-desktop/src/game.rs`) | Brain HFSM (`crates/cat-core/src/brain.rs`) | 2D WASM & Audio (`renderer.js`, `audio.js`) | Severity |
|---|---|---|---|---|---|---|
| **Eating** | 1 shared `Eat_Drink` clip (3.0 s); NO `Jaw`/`Tongue` bone; NO mouth/lip morphs; 17.6° p-p head-neck sine bob; `-91°` to `-99.8°` vertical pitch | Plays `Eat_Drink` for fixed 5.0 s; ignores `snap.cat.action`; locks procedural gaze out; unscaled `0.23 m` standoff; bowl vanishes abruptly; mound never shrinks | Plays `Eat_Drink` for fixed 5.5 s; ignores `snap.cat.action` | Fixed `1.5 s` sniff + `5.5 s` monotonic eat + `0.42 s` metronomic foley; `Treat` routed to `LickWet`; zero chew/swallow pause; zero lip-lick; zero `PawBury` foley; stale food never sniff-rejected | `chewBob` 2.23 Hz & `lickBob` 3.50 Hz vertical head bounce; X-only `PawBury` slide; no bowl-side chew tilt | **CRITICAL** |
| **Drinking** | Same shared `Eat_Drink` clip — severe skull bobbing violates rock-steady real lapping; no sphinx-low variant; no curled J-hook tongue | Same `Eat_Drink` clip for 5.0 s; water disc stays flat & full; deep 4.4 cm bowl only | Same `Eat_Drink` clip for 5.5 s | **Mandatory `PawTapWater` (1.0–1.4 s) on 100% of drinks**; no surface sniff; exact `0.2857 s` (3.50 Hz) metronome; zero swallow pauses; zero post-drink lip-lick; `Sit -> CrouchEat` snap | `lickBob` 3.50 Hz bounces entire head; straight protruding 2D tongue (not dorsal J-hook); no paw-tap ripple foley | **CRITICAL** |
| **Self-Grooming** | **0 clips** (completely missing!) | **Not wired**; ignores `GroomFace` / `is_grooming` | **Not wired**; `Sit_Loaf` / `Idle_Breathe` fallback only | Single flat `6.5 s` `GroomFace` state; fixed `0.90 s` foley (`0.85 s` post-eat); zero wrist-lick -> ear-wipe loop, zero ear-fold, zero vigilance freeze, zero flank twist / hindleg groom | Nose-area `Math.sin(t*7.5)` paw rub only; no wrist charge, no ear sweep/pin, no freeze-look, no flank twist | **CRITICAL** |
| **Scratching** | **0 clips**; no sisal-post prop; no claw-spread bone | **Not wired**; no post prop or button | **Not wired**; `ScratchUpright` falls through to `Idle_Breathe` (`game.rs:483-489`) | Single flat `4.5 s` `ScratchUpright` state (`action = None`); fixed `0.48 s` foley; zero sniff-base, rear-up, scapular stretch-sink, alert freeze, or post-scratch lip-lick | Opposite-phase piston arms `Math.sin(t*11)`; zero stretch-hold, zero paw drop, zero lip-lick exit | **HIGH** |
| **Predatory Play** | **0 clips** (`CrouchStalk`, `Pounce`, `BatToy`, `BunnyKick` all missing) | Yarn ball orbits rigid Lissajous path forever; cat walks at `1.42x` speed via `Walk_*`/`Turn_Step` — zero stalk, wiggle, pounce, bat, kick, or disinterest | **No toy mode / no play clip mapping** | Only 2 phases (`move_toward` -> `BatToy`); no stare, butt-wiggle, ballistic pounce, grab, bunny-kick, or lose-interest; **plays `BatToy` on empty floor with no toy**; `Zoomies` fires `BatToy` at waypoints | `CrouchStalk` wiggles perpetually (`sin(t*11.5)`); `BatToy` is an infinite `sin(t*12)` windmill swipe; **zero play foley in `audio.js`** | **CRITICAL** |

---

## 2. Timestamped Video-Backed Behavioral Observations

All timestamps are directly verified from `view_file` frames (1 fps sampling across each `.webm`).

### 2.1 `cat_eating_pair.webm` (00:00–01:18, `HIGH`)
Two cats (calico + black-and-white) eating soft meat chunks off a flat shallow white plate (with a double dish behind).

| Timestamp | Observed Behavior (Direct Frame Evidence) | Motion & Contact Details |
|---|---|---|
| `00:00–00:03` | Calico **inspects & hesitates** over plate, then withdraws (`00:03–00:04`) | Front paws planted firmly under shoulders, elbows slightly bent; neck sloped forward-down ~45°–60° (not 90° vertical); backs away before taking first real bite |
| `00:06–00:10` | Returns, lowers nose smoothly along diagonal to sniff/select a specific chunk | Scapulae rise slightly as neck drops; head hovers 1–2 cm above food sorting spots |
| `00:11–00:14` | **Angled molar chewing!** At `00:13–00:14` lifts head ~2–3 cm and **rolls/tilts skull strongly left (~25°–35°)** | Eyes squinted nearly shut; muzzle lightly scrunched; shears meat with side carnassials rather than straight-down vertical bobbing |
| `00:15–00:19` | Dips for second pick (`00:15–00:17`), lifts and executes **clear tongue lip-lick (`00:18`)** | Pink tongue sweeps front-center upper lip |
| `00:19–00:21` | **Vigilance pause:** snaps head up, eyes wide open, stares right at entering cat | Both ears perked forward toward sound/motion; front paws remain anchored |
| `00:22–00:35` | B&W cat approaches straight to plate edge (`00:23–00:25`); calico steps half-body right to eat a **dropped scrap on floor (`00:26–00:35`)** | Demonstrates micro-repositioning around plate/food scraps; weight stays over grounded flat wrists |
| `00:36–00:40` | Calico raises head to monitor B&W cat (`00:36`), ears alert forward, eases back to plate (`00:38–00:40`) | Interleaved eating and social/environmental awareness checks |
| `00:41–00:48` | B&W cat **lifts head well above plate (`00:43–00:48`)** to chew & swallow | Mouth visibly open mid-chew (`00:43`), drops jaw/chews (`00:44–00:46`), **lip-licks right side (`00:47`)**, eyes close softly during swallow (`00:48`); skull NOT nodding sinusoidally |
| `00:49–00:58` | Re-dips to tug chunk (`00:53–00:57`) with neck extended forward and slight lateral head roll (`00:54`) | Occasional pulling tension on resistant food rather than smooth downward bob |
| `01:05–01:18` | B&W inspects background bowl (`01:06–01:08`), lifts high (`01:09–01:12`) for **pronounced upward-right lip-lick (`01:11`)**, final check (`01:14–01:16`), disengages turning head away (`01:17–01:18`) | Clear **finish -> lip-lick -> look away** exit cadence |

- **Honest clip gap:** `cat_eating_pair.webm` ends at `01:18` with no post-meal floor **bury-scratch**. Bury-scratch (`ActionClip::PawBury`) is already in `brain.rs:651-667` and flagged `ETHOLOGY` in Section 5.1.

### 2.2 `cat_lapping_slowmo.webm` (00:00–00:11, `HIGH`)
Ginger tabby drinking a shallow puddle on sunlit concrete in slow motion, clean side profile.

| Timestamp | Observed Behavior (Direct Frame Evidence) | Motion & Contact Details |
|---|---|---|
| `00:00–00:11` | **Ultra-low sphinx/sternum crouch** over floor puddle | Elbows sharply flexed close to concrete, hind legs tucked tightly under pelvis, spine gentle convex arch downward to shoulders, **tail laid flat & low straight behind** |
| `00:00–00:11` | **Rock-steady skull lock!** Cranium, bridge of nose, ears, and shoulders are virtually motionless | Displacement across the entire 12 s slow-mo window is ~1–2 mm max — **ZERO vertical head-bobbing** |
| `00:00–00:11` | Eyes softly closed/squinted; whiskers fanned forward clear of puddle | Ears held relaxed, slightly angled forward-outward, zero twitching |
| `00:05–00:06` | **Dorsal J-hook tongue contact clearly visible** | Pink tongue curls **backward/downward** so its dorsal tip kisses water surface, pulling a slight liquid flare/column upward |
| `00:07–00:10` | Slow subtle ribcage breathing wave | Completely decoupled from rapid tongue lapping |

- **Honest clip caveat (`LOW` on raw Hz):** Because playback is slow-motion, absolute tongue cycles/sec is **not** read from these 1 fps thumbnails; target `3.5–4.0 Hz` comes from `brain.rs:12` (`WATER_LAP_PERIOD_SECS = 1/3.5 s`) + real-time variation range.

### 2.3 `cat_drinking_madrid.webm` (00:00–00:22, `HIGH`)
Calico drinking from a deep translucent container behind vertical fence bars, 3/4 front-above view.

| Timestamp | Observed Behavior (Direct Frame Evidence) | Motion & Contact Details |
|---|---|---|
| `00:00–00:02` | **Standing posture** (front right leg straight vertical on ground) bending neck steeply into deep tub | Contrasts with `cat_lapping_slowmo.webm`: **cat adapts posture height to bowl depth/elevation** |
| `00:00–00:22` | **Skull stays locked stationary** over water across entire 23 s bout | Chin hovers 1–2 cm above water; no rhythmic nodding/bobbing (only minor handheld camera shake) |
| `00:06, 00:10–00:15, 00:20, 00:22` | Rapid pink tongue darts downward-back under chin repeatedly | Eyes half-closed downward; ears remain alert upright & angled outward |
| `00:00–00:22` | **ZERO paw-tapping (`PawTapWater`)** in either drinking video | Both cats go directly chin-over-water -> J-hook lapping; contradicts `brain.rs:701-720` making paw-tap mandatory 100% of the time |

### 2.4 `cat_grooming.webm` (00:00–01:18, `HIGH`)
Tabby-and-white cat seated on rug, close side/3-quarter view.

| Timestamp | Observed Behavior (Direct Frame Evidence) | Motion & Contact Details |
|---|---|---|
| `00:00–00:02` | Seated grooming **front paws / lower chest** | Head tucked steeply down; tail tucked close around haunch |
| `00:03–00:08` | Rotates neck right/down to lick **shoulder & upper chest/forearm** | Left support paw planted rigid flat on rug; visible rasping head nods |
| `00:09–00:31` | **Bout 1 — Saliva wrist-charge <-> ear/cheek wipe (~23 s)** | Alternates **tongue-on-medial-wrist lick (`00:23–00:24`)** with sweeping arc from **behind ear down across temple/eye/cheek (`00:09–00:10, 00:12–00:15, 00:18–00:22, 00:25–00:30`)**; mini lower-paw reset at `00:16–00:17` |
| `00:10, 00:14, 00:19–00:20, 00:26, 00:29` | **Active ear-fold & head counter-bow!** | Ipsilateral ear (`Ear_R`) **folds/pins back-down** as wrist passes over it; eyes squeeze tightly shut; head bows/rolls **into** the paw |
| `00:32–00:34` | **Sudden mid-groom freeze-and-look (~3 s)!** | Paw instantly drops off face; spine/neck snap upright; head snaps sharply left (~70°–90° yaw); eyes wide open; ears swivel forward; total stillness |
| `00:35–00:54` | **Bout 2 — Resume wrist-lick <-> ear/cheek wipe (~20 s)** | Pink tongue unmistakably visible charging wrist at `00:46–00:47` & `00:51`; high behind-ear sweeps (`00:36, 00:42, 00:44, 00:50, 00:53`) progressing down to cheek/nose (`00:41, 00:54`) |
| `00:55–01:18` | **Zone switch — Flank / tucked hind-leg twist (~24 s)** | Sets paw down (`00:55`), brief head lift (`00:56`), plants **both front paws wide as tripod**, twists spine into deep **lateral C-bend** to lick flank/thigh (`00:57–01:18`, mouth open on fur `01:13`); short lift/reposition at `01:16–01:18` |

### 2.5 `cat_play.webm` (00:00–00:25, `HIGH`)
Young tabby playing with prey/mouse on dirt & grass, wide full-body view.

| Timestamp | Observed Behavior (Direct Frame Evidence) | Motion & Contact Details |
|---|---|---|
| `00:01–00:03` | Approaches low with fixed stare (`00:01`), leans in **inspecting/sniffing (`00:02–00:03`)** | Hind legs extended back; **tail high in excited arch/hook**; whiskers forward |
| `00:04` | **Crouch-pin / pounce drop** directly over target | Forequarters slam flat; hind legs splayed wide for power/braking; ears pinned forward-down; tail flattened |
| `00:05–00:06` | **Explosive 180° leap-twist -> side-roll kick!** | Pushes hard off planted hind leg twisting spine violently (`00:05`), throws body **sideways/belly-up into grass (`00:06`)** clasping & kicking with hind legs |
| `00:07–00:08` | **Airborne rebound + overhead front-paw bat!** | Springs back onto paws (`00:07`, diagonal lunge leap), sits/rears slightly and **raises front paw high overhead (`00:08`)** to swat downward |
| `00:09–00:13` | **Sudden pause & look-away distractibility (~4.5 s)!** | Sits calmly (`00:09`), brief tap/sniff (`00:10`), **turns head totally away right (`00:11–00:12`)**, completely indifferent until glancing back (`00:13`) |
| `00:14–00:16` | **Re-engage -> upright two-paw grab & toss!** | Sniffs (`00:14`), **rears vertically on hind legs (`00:15`)** with tail trailing behind as tripod brace and **both front paws clutching/lifting target**, tumbles/twists (`00:16`) |
| `00:17–00:20` | Low hover -> front-paw swipe -> **full shrimp-curl bunny-kick (`00:20`)** | Wide low stance (`00:17–00:18`), swatting paw (`00:18`), nose dig (`00:19`), curls onto side/back wrapping front paws around target with **hind paws tucked to kick (`00:20`)** |
| `00:21–00:25` | Pause looking away (`00:21–00:22`, tail straight up hook) -> re-sniff (`00:23–00:24`) -> **bite-grab (`00:25`)** | Mouth low gripping target, level tail behind |

- **Honest clip gap:** `cat_play.webm` starts at `00:01` already inside ~0.4 m range, so prolonged distance **stalk-crawl** and rhythmic **haunch butt-wiggle** are **not** shown here; both are included in Section 5.5 and flagged `ETHOLOGY`.

### 2.6 `cat_scratcher.webm` (00:00–00:11, `HIGH`)
Longhair tabby at vertical conical sisal post with hanging toy ball, clean side profile.

| Timestamp | Observed Behavior (Direct Frame Evidence) | Motion & Contact Details |
|---|---|---|
| `00:00–00:01` | **Upright full-body reach & clamp** | Hind legs planted behind/low; torso pitched ~45°–55° upward; both forearms fully extended high up post; paws clamped wide into sisal |
| `00:02–00:03` | **Deep isometric scapular stretch-sink (`00:02`) -> pull-back re-hook (`00:03`)** | Head presses deep **between outstretched shoulders/elbows (`00:02`)** elongating thoracic/lumbar spine before pulling back out with taut hooks (`00:03`) |
| `00:04–00:07` | **Staggered grip-pull & ear-sweep resistance** | Paws staggered subtly on post (`00:04`), torso draws in/shifts (`00:05–00:06`), **ears angle backward slightly** under claw-tug exertion; eases to single-paw anchor + slight jaw tug (`00:07`) |
| `00:08–00:09` | **Sudden mid-scratch freeze & wide-eyed alert!** | Head snaps sideways toward camera (`00:08`), **eyes blown wide, pupils large, mouth parted**; **left paw drops off post mid-air (`00:09`)** as weight shifts onto haunches |
| `00:10–00:11` | **Post-scratch lip-lick (`00:10`) -> clean step-down walk-off (`00:11`)** | Bright pink tongue curls across lips/nose while lowering both front paws onto base (`00:10`), then walks off right with relaxed low-level tail (`00:11`) |

---

## 3. Code-Cited Defect Catalog (Root Causes)

### 3.1 Rig, Mesh & Morph Prerequisites Missing (`03_morphs_rig_and_breed_gaits.py`, `v3_cat_meta.json`)
1. **No mouth, jaw, tongue, whisker, or claw bones (`HIGH`):** `ALL_BONES` (`03_morphs_rig_and_breed_gaits.py:687-695`, 35 posed + `Root` = 36 bones) has **no `Jaw`, `Tongue_Base`/`Tongue_Tip`, `LowerLip`, `Whisker_L`/`R`, or `ClawSpread_*` bone**. Physically impossible to open mouth to bite/chew/yawn, extend a curled J-hook tongue to lap water, lick lips after eating/scratching, lick wrist during grooming, or splay claws on sisal.
2. **Zero facial expression shape keys (`HIGH`):** `MORPH_NAMES` (`03_morphs_rig_and_breed_gaits.py:225-230`) contains only 4 breed morphs (`Morph_CobbyBSH`, `Morph_DollPersian`, `Morph_RegalRagdoll`, `Morph_SleekTabby`). No mouth-open, lip-lick, nose-scrunch (angled molar chew), cheek-puff, or lower-eyelid squint morph exists.
3. **Only 9 GLB animation clips total (`HIGH`):** `v3_cat_meta.json:31-41` lists: `Idle_LookAround`, `Walk_Plush`, `Walk_Cobby`, `Walk_Brisk`, `Turn_Step`, `Eat_Drink`, `Happy_Purr`, `Sit_Loaf`, `Flop_Melt`. Zero grooming, scratching, stalk, butt-wiggle, pounce, bat, bunny-kick, sniff, paw-tap, bury-scratch, stretch-bow, knead, or head-bunt clips exist.

### 3.2 `pose_eat_drink` — Robotic Sewing-Machine Head-Bobbing (`03_morphs_rig_and_breed_gaits.py:967-994`)
4. **17.6° peak-to-peak sinusoidal head/neck bob (`HIGH`):**
   - `lap = math.sin(t * 4.0)` over `90 frames = 3.0 s` (`line 969, 1107`) = **`1.33 Hz`** (too slow for ~3.5–4.0 Hz water lapping, too fast/uniform for irregular meat chewing!).
   - Summed X-pitch oscillation: `Neck1: -2.0*lap` (`line 976`) + `Neck2: -2.8*lap` (`line 977`) + `Head: -4.0*lap` (`line 978`) = **`±8.8°` = `17.6°` peak-to-peak** on top of `Pelvis` vertical bob `±0.002 m` (`line 971`). Directly violates `cat_lapping_slowmo.webm` (`00:00–00:11`) and `cat_drinking_madrid.webm` (`00:00–00:22`), where skull motion is effectively **0–2 mm**!
5. **Straight-down `-91°` to `-99.8°` nose pitch (`HIGH`):** Summed base pitch `Pelvis(-6) + Spine1(-6) + Spine2(-7) + Chest(-12) + Neck1(-24) + Neck2(-22) + Head(-14) = -91°` (`lines 972-978`, dipping to `-99.8°` at `lap=+1`). Sign convention (`line 458`: `-rot.x pitches DOWN`) aims muzzle vertically straight into the floor instead of ~45°–60° forward-down (`cat_eating_pair.webm:00:00–00:14`).
6. **Zero angled molar chewing, zero pauses, zero lip-lick (`HIGH`):** Head roll is merely `1.5° * sin(t)` (`line 978`) vs observed `~25°–35°` lateral chew tilt (`cat_eating_pair.webm:00:13–00:14`). No lift-to-chew/swallow pause, no vigilance glance.
7. **Frozen ears & perpetual half-squint (`HIGH`):** `Ear_L/R` hard-locked at `(-4°, 0°, ∓4°)` (`lines 979-980`); `Eyelid_L/R` oscillates `-36°` to `-46°` continuously (`lines 981-982`) with zero blinks and zero wide-eyed alert open.
8. **Pinned rigid front paws & shallow standing drop (`HIGH`):** Front paws locked flat at `WALK_Y_FRONT - 0.010 m` (`lines 990-991`); `Pelvis` only drops `-0.028 m` (`line 971`), never adapting down to low sphinx crouch for floor/shallow water (`cat_lapping_slowmo.webm`).
9. **Continuous metronomic tail wag (`MED`):** `Tail1..6` sweeps `(5.0 + 1.4*i) * sin(t - 0.5*i)` (`lines 983-984`) continuously while eating/drinking, unlike the flat stillness of `cat_lapping_slowmo.webm:00:00–00:11`.

### 3.3 Runtime Wiring Disconnect (`build_v3_studio_card.py` & `cat-desktop/src/game.rs`)
10. **WASM `snap.cat.action` is 100% ignored in 3D card & desktop (`HIGH`):**
    - `build_v3_studio_card.py:1633-1647` drives bowls via a local `eatDrinkTimer = 5.0` playing `Eat_Drink` identically for both `doFeed()` and `doWater()`. It **never** reads `snap.cat.action`, `snap.cat.posture`, `is_grooming`, or `is_playing`.
    - `cat-desktop/src/game.rs:471-494` likewise hard-maps bowl arrival to `Eat_Drink` (5.5 s) and maps `snap_posture` to only `Flop_Melt`, `Sit_Loaf`, or `Idle_Breathe` — dropping `CrouchEat`, `CrouchStalk`, `StretchBow`, `ScratchUpright` silently into `Idle_Breathe`!
11. **Procedural head gaze locked out during `Eat_Drink` (`HIGH`):** `build_v3_studio_card.py:1679` skips gaze overrides whenever `currentAnim !== "Eat_Drink"`, preventing mid-meal vigilance glances at cursor/noise.
12. **Unscaled `0.23 m` bowl standoff across `0.93–1.06` breed scales (`MED`):** `build_v3_studio_card.py:976` places cat at fixed `0.23 m` from bowl center regardless of `curScale.z` (`0.93` Silver Chinchilla (`08_silver_chinchilla`) vs `1.06` Ragdoll, `lines 64, 134`), causing reach mismatch/clipping.
13. **Deep single bowl geometry & instant disappearance (`MED`):** `build_v3_studio_card.py:681-705` uses one 4.4 cm deep cylinder (`r = 0.088 m`) for both food and water (whisker-fatigue depth; ignores `bowl_shallow`), **never depletes** `foodMound` / `waterDisc`, and pops `bowlGroup.visible = false` instantaneously when `eatDrinkTimer <= 0` (`line 1566`).
14. **Toy chase is an infinite rigid circle walk (`HIGH`):** `build_v3_studio_card.py:1571-1579` orbits `yarnBall` on a deterministic Lissajous path (`cos(toyAngle)*0.72`, `sin(toyAngle*0.82)*0.62`, `bounce = |sin(toyAngle*2.6)|*0.042`) and sets `targetPos = (tx*0.78, 0.006, tz*0.78)`. The cat **just walks/turns forever** at `natSpd * 1.42` (`line 1616`) — zero stare, zero crouch, zero butt-wiggle, zero pounce, zero paw-bat, zero grab, zero bunny-kick, zero contact with ball, zero fatigue/disinterest!

### 3.4 Brain HFSM & Logic Bugs (`crates/cat-core/src/brain.rs`)
15. **Metronomic zero-jitter foley timers everywhere (`HIGH`):**
    - `step_eat` (`line 644`): exact `0.42 s` (`2.38 Hz`) `KibbleCrunch` / `WetLick`
    - `step_drink` (`line 729`): exact `WATER_LAP_PERIOD_SECS = 1.0/3.5 = 0.2857 s` (`3.50 Hz`) `WaterLap`
    - `step_scratch` (`line 870`): exact `0.48 s` (`2.08 Hz`) `ScratchSisal`
    - `step_groom` (`line 1063`) & `step_retreat` (`line 1182`): exact `0.90 s` (`1.11 Hz`) `GroomLick` (`0.85 s` in `step_eat:674`)
    - Zero swallow pauses, zero burst-rest clusters, zero stochastic jitter!
16. **Eating phase & food-kind bugs (`HIGH`):**
    - `step_eat:622`: fixed `1.5 s` `Sniff` with no hesitate/reject outcome when food is stale (note `has_edible_food` at `line 1320` hides stale wet food outright instead of letting cat walk up, sniff, and recoil/bury!).
    - `step_eat:630-642`: `let is_dry = input.room.food_kind == FoodKind::DryKibble;` routes **`FoodKind::Treat` into `ActionClip::LickWet` + `FoleyKind::WetLick`**!
    - `step_eat:637`: continuous monotonic `ate_portion = dt * 0.065` during a single flat `5.5 s` block — no bite -> lift/chew -> swallow pause -> vigilance glance -> lip-lick cadence.
    - `step_eat:660-667`: `PawBury` (`2.0 s`) emits **ZERO `foley_event`** (silent floor scraping!).
17. **Drinking bugs (`HIGH`):**
    - `step_drink:701-720`: **Forces `PawTapWater` (1.0 s, or 1.4 s for `FountainSnob`) on 100% of drinks!** Real cats sniff first and tap only occasionally (0/2 watched videos tapped).
    - `step_drink:703 -> 723`: snaps posture `Sit` (`PawTapWater`) straight to `CrouchEat` (`LapWater`), with no surface sniff, no swallow pause inside `4.5 s`, no adaptive standing vs sphinx crouch, and no post-drink lip-lick.
18. **Grooming bug (`HIGH`):** `step_groom:1058-1068` has only **1 flat `6.5 s` phase** (`Sit` + `GroomFace`). `ActionClip` (`types.rs:397-406`) lacks wrist-lick, ear-wipe, chest, flank-twist, hind-leg, alert-freeze, and shake-off clips — and `step_groom` has zero vigilance-freeze interrupt chance (observed cleanly in `cat_grooming.webm:00:32–00:34`).
19. **Scratching bug (`HIGH`):** `step_scratch:866-875` has only **1 flat `4.5 s` phase** (`ScratchUpright` + `action = None`). Missing base sniff, rear-up, scapular stretch-sink hold (`cat_scratcher.webm:00:02`), staggered rake/tug, alert freeze/paw-drop (`00:08–00:09`), post-scratch lip-lick (`00:10`), and step-down exit (`00:11`).
20. **Predatory play & zoomies bugs (`HIGH`):**
    - `step_play_stalk:941-969`: only 2 phases (`CrouchStalk` approach -> `0.95 s` `BatToy`). Missing stare/freeze, stop-go stalk, butt-wiggle, ballistic pounce arc, grab/pin, side-roll bunny-kick, bite-shake, look-away pause, and fatigue/lose-interest exit.
    - `score_play_stalk:1573-1577`: returns `0.36 + 0.32 * extraversion` **even when `toy_active == false`**, causing the cat to walk to `RoomCenter` and bat thin air!
    - `step_zoomies:989-993`: triggers `ActionClip::BatToy` upon hitting each furniture waypoint!
    - `enter_intention:531-535`: snaps straight to `CrouchStalk` on tick 0 even across the room — skipping stand -> alert-freeze -> crouch anticipation.
21. **Status line prose hardcodes robotic rhythms (`LOW`):** `brain.rs:1211-1214` (`"slow, contented licks"`, `"Crunching steadily"`, `"steady rhythm"`).

### 3.5 2D WASM Renderer & Audio (`crates/cat-wasm/web/renderer.js`, `audio.js`)
22. **Unsynced sine head-bobbing in 2D (`HIGH`):** `renderer.js:1888-1890` bounces the entire head vertically (`chewBob`: 2.23 Hz, `lickBob`: 3.50 Hz, `sniffBob`: 1.91 Hz) independently of `audio.js` foley events (`foley_seq`), while `renderer.js:3389` draws a straight oscillating tongue bar instead of a backward J-hook.
23. **Single-sine toy/groom/scratch/bury loops (`MED`):** `renderer.js:1910` (infinite stalk wiggle), `1950` (symmetric piston scratch), `2022` (nose-only groom rub), `2027` (windmill `BatToy`), `2045` (floor-sliding X-only `PawBury`).
24. **Missing foley synthesis (`MED`):** `audio.js:615-631` has only 6 foley handlers (`KibbleCrunch`, `WetLick`, `WaterLap`, `GroomLick`, `ScratchSisal`, `PawStep`). Zero foley exists for `PawBury` (floor scrape), `PawTapWater` (plip/ripple), `SwallowGulp`, `PounceThud`, `PawBatSwish`, `ToyRattleBell`, `BunnyKickRustle`, `ClawHookTug`, or `HeadShake`.

---

## 4. Required Rig, Morph & Prop Prerequisites

Add to `03_morphs_rig_and_breed_gaits.py` before authoring clips (`Cat_Rig` grows `36 -> 40..42` bones):

| Addition | Type | Placement / Purpose | Unlocks |
|---|---|---|---|
| `Jaw` | Bone (child of `Head`) | Pivot at TMJ below ear base; `-rot.x` opens mandible 0°–42° | Bite/chew, yawn/stretch, open-mouth surprise, groom lick, lip-lick |
| `Tongue1`, `Tongue2` | 2-bone chain (child of `Jaw`) | Floor of mouth -> tip; `-rot.x` on `Tongue2` curls dorsal tip backward into J-hook | J-hook water lapping, wet food licking, wrist charge, lip-lick |
| `Whisker_L`, `Whisker_R` | 2 bones (child of `Head`) | Whisker pads; yaw forward (interest/hunt) vs pull back (eat/groom/whisker fatigue) | Sniff curiosity, stalk focus, chewing clearance, ear/muzzle harmony |
| `SK_LipLick`, `SK_NoseScrunch`, `SK_SquintLower`, `SK_CheekPuff_L/R` | Shape keys on `Cat_Body` | Facial deformation decoupled from breed morphs | Angled carnassial molar chew, post-meal lip-lick, tight eye-squeeze during ear-wipe |
| Props (studio + desktop) | Shallow food dish (`h = 0.018 m, r = 0.105 m`), water bowl/fountain (`h = 0.042 m`), sisal post (`h = 0.65 m`), feather/yarn prey toy | Food mound & water disc scale down with `snap.room.food_fill` / `water_fill`; standoff scales by `curScale.z` | Eliminates clipping & whisker fatigue; enables real scratching & play contact |

---

## 5. Choreographed State Specs (Implementation-Ready)

All bone angles follow `03_morphs_rig_and_breed_gaits.py:458`: **`+rot.x` pitches UP, `-rot.x` pitches DOWN; `+rot.z` yaws LEFT, `-rot.z` yaws RIGHT**. Timings include **mandatory stochastic jitter** (uniform or triangular via `Rng64`) — zero constant metronomic timers allowed!

### 5.1 Eating (`IntentionKind::Eat`)
*Evidence basis: `cat_eating_pair.webm` (00:00–01:18); bury-scratch marked `ETHOLOGY`.*

| Phase | Action / Clip | Duration (s) | Posture & Spine / Head Angles | Paws, Ears, Eyes, Tail | Portion & Foley (Jittered) | Transitions & Interrupts |
|---|---|---|---|---|---|---|
| 0. `Approach` | `Walk_*` -> decel stop | distance | Natural walk; head drops gradually `-12° -> -25°` over last `0.25 m` | Breed-scaled standoff: `0.21 * curScale.z` m from shallow plate rim | `PawStep` on foot-plant events | Tier-0 startle; food removed -> `Patrol` |
| 1. `SniffInspect` | `Eat_Sniff` | `1.1–2.4` | Neck `-18°`, `Neck2 -18°`, `Head -12°` (sum ~`-48°`, NOT `-91°`!); subtle ±4° lateral scan over 2–3 spots | Ears perked forward `+6°`; whiskers forward; front paws flat under shoulders | 2–3 soft sniff breaths (`FoleyKind::SniffAir` optional) | **Stale wet (`freshness <= 0.15`)**: head recoil `+14°`, nose scrunch, optional 1-paw `PawBury` -> exit! **Novel food**: brief back-step hesitate (`0.4 s`, like `00:03–00:04`) |
| 2. `BitePick` | `Eat_BiteDry` / `Eat_PickWet` | `0.6–1.3` | Dip nose to food (`sum -58°..-66°`); `Jaw` opens `16°–26°` and closes; wet/meat adds tiny forward tug (`00:53–00:57`) | Elbows lightly flexed (`Pelvis dz = -0.025..-0.045 m`); paws planted wide | Decrements food **per bite** (`0.03–0.05`), NOT continuous `dt` | Empty -> jump to Phase 6 |
| 3. `LiftChew` | `Eat_ChewDry_L/R` or `Eat_WetWork` | `0.9–2.2` | **Lifts head +2–4 cm above plate** (`sum -32°..-42°`); **rolls `Head` ±20°–35° (`ry`)** alternating L/R side for dry/treat/meat (`00:13–00:14`); `Jaw` cycles `8°–18°` at `2.4–3.2 Hz` with 2–4 crunches | Eyes half-closed (`Eyelid -38°..-52°`); `SK_NoseScrunch` 0.35; tail still/low subtle tip sway only | `KibbleCrunch` every **`0.28–0.46 s`** (irregular cluster of 2–3 then pause); `WetLick` **`0.30–0.52 s`**. **`FoodKind::Treat` routes to `ChewDry`, NOT `LickWet`!** | Loops `2 <-> 3` for 3–6 bites; `25%` chance after swallow -> Phase 4; hungry satisfied or bowl empty -> Phase 5 |
| 4. `VigilancePause` | `Eat_LookUp` | `0.9–1.9` | Head lifts cleanly (`sum -8°..+4°`), yaws toward sound/cursor/room (`00:19–00:21, 00:36`) | Eyes snap open (`0°`); ears rotate independently toward attention target; procedural gaze **ENABLED** | Swallow gulp (`0.15 s` silent pause) + optional lip-lick | If pointer darts close (low trust) -> `Retreat`; else back to Phase 2 |
| 5. `LipLickFinish` | `Eat_LipLick` | `0.9–1.5` | Head lifts (`sum -10°..-2°`); `Jaw 10°`, `Tongue1/2` sweeps center -> left/right upper lip (`00:18, 00:47, 01:11`) | Calm blink during swallow (`00:48`); brief glance away (`01:17–01:18`) | Quiet lip-smack foley | `bury_chance` (`0.25–0.35` leftovers, `0.10` empty) -> Phase 6 (`ETHOLOGY`); else Phase 7 |
| 6. `BuryScratch` (`ETHOLOGY`) | `Eat_PawBury` | `1.8–3.2` | Slight shift backward; head looks down beside dish | Alternating **FL** or **FR** paw raises `0.025 m`, reaches forward, drags back across floor in 2–4 arcs per side, pauses to sniff spot | `FoleyKind::PawScrapeFloor` per backward drag stroke (`0.38–0.65 s` jittered) | Proceeds to Phase 7 |
| 7. `PostMealWash` | Short `Groom_WristLick` + `Groom_CheekWipe` | `2.5–4.5` | Transitions smoothly to `Sit` first (`Sit_Enter`), then runs 1–2 cycles of Section 5.3 wrist/cheek wash | Support paw grounded; eyes soft | `GroomLick` jittered `0.55–0.95 s` | Complete -> replan |

### 5.2 Drinking (`IntentionKind::Drink`)
*Evidence basis: `cat_lapping_slowmo.webm` (00:00–00:11) + `cat_drinking_madrid.webm` (00:00–00:22).*

| Phase | Action / Clip | Duration (s) | Posture & Skull-Lock Rule | Tongue, Eyes, Ears, Tail | Portion & Foley (Jittered) | Transitions |
|---|---|---|---|---|---|---|
| 0. `Approach` | `Walk_*` -> decel stop | distance | Walk to `0.19 * curScale.z` m from rim (closer for deep bowl) | Head lowers progressively toward water | `PawStep` on foot contact | Tier-0 startle |
| 1. `SurfaceSniff` | `Drink_Sniff` | `0.6–1.3` | Hovers nose 1.5–2.5 cm above surface; **adapts height to container:** floor/shallow -> drop pelvis `-0.10..-0.13 m` into **Sphinx crouch** (`cat_lapping_slowmo.webm`); deep/raised -> **stand braced, neck bent** (`cat_drinking_madrid.webm`) | Whiskers spread wide clear of rim; ears forward | Silent | `paw_tap_prob`: **`0.0` if fountain running**; `0.15` base (`0.45` if `FountainSnob` + stagnant) -> Phase 2; else direct to Phase 3 (**kills mandatory 100% paw-tap!**) |
| 2. `OptionalPawTap` | `Drink_PawTap` | `0.8–1.6` | Shifts weight onto opposite front paw; reaches 1 forepaw down to lightly tap surface **1–2 times** (never loops forever), flicks droplet off paw | Curious downward stare; ears forward | `FoleyKind::WaterPlip` on contact | Proceed to Phase 3 |
| 3. `LapBout` | `Drink_Lap_Low` or `Drink_Lap_Stand` | `2.0–4.0` per bout (`1–3` bouts) | **HARD SKULL LOCK: `Neck1/Neck2/Head` pitch/yaw/height drift `<= ±0.6°` and `<= 2 mm`!** Breathing wave isolated to `Spine1/2` chest expansion only | `Jaw` opens `6°–14°` cleanly; **`Tongue1/2` curls backward into dorsal J-hook** touching water plane at `3.4–4.2 Hz` (`T = 0.24–0.29 s`, ±10% jitter); eyes softly closed/squinted (`-50°..-62°`); ears relaxed steady; **tail laid flat & still** | `WaterLap` synced to **tongue withdrawal apex** (`0.25–0.32 s`, NOT `0.2857 s` rigid); `drank_portion` credited **per lap pulse** (`~0.008–0.012`/lap) + concentric water ripple ring | After 6–14 laps -> Phase 4 (`SwallowPause`) |
| 4. `SwallowPause` | `Drink_Swallow` | `0.45–0.90` | Tiny chin tilt `+3°–5°` (or zero-bob jaw gulp), tongue tucked in mouth; brief open-eye check every 2nd bout | Slight throat pulse; ears swivel micro-radar | Silent | If `thirst > 0.12 && water > 0.02 && bouts < 3` -> Phase 3; else Phase 5 |
| 5. `LipLickExit` | `Drink_LipLick` | `0.8–1.4` | Head lifts cleanly out of bowl; 1–2 lip-licks + optional tiny chin/whisker flick (`30%` chance) | Eyes open; smooth rise from sphinx crouch -> `Stand` | Soft lip smack | Complete -> replan |

### 5.3 Self-Grooming (`IntentionKind::Groom`)
*Evidence basis: `cat_grooming.webm` (00:00–01:18).*

| Phase | Action / Clip | Duration (s) | Pose, Spine & Head Mechanics | Contact, Ears, Eyes | Foley (Jittered) | Transitions & Interrupts |
|---|---|---|---|---|---|---|
| 0. `SettleSit` | `Stand_To_Sit` | `0.55–0.85` | Haunches drop smoothly onto mat; tail wraps forward snugly beside thigh | All 4 paws grounded | Silent | Interruptible |
| 1. `ChestShoulder` | `Groom_ChestLick` | `2.5–6.0` | Chin tucks steeply down (`Neck1/2 -25°..-32°`); turns `±20°–35°` to lick upper chest / shoulder (`00:00–00:08`); short downward jaw rasps (`1.1–1.5 Hz`) | Both front paws planted; eyes half-closed | `GroomLick` **`0.62–0.92 s`** per rasp cluster | -> Phase 2 (`WristCharge`) |
| 2. `WristCharge` | `Groom_WristLick` | `1.2–2.8` | Weight shifts onto planted opposite paw (`FL` or `FR` locked flat!); lifts active forearm in front of muzzle; `Jaw 14°–22°`, `Tongue` licks medial carpus/paw **2–4 times** (`00:23–00:24, 00:46–00:47, 00:51`) | Eyes closed (`-68°`); head bowed `-28°` | `GroomLick` **`0.42–0.70 s`** (faster wet lick) | Immediately chains -> Phase 3 (`EarCheekWipe`) |
| 3. `EarCheekWipe` | `Groom_EarWipe` | `1.8–3.5` | Same lifted forearm arcs **high behind ipsilateral ear -> down across temple -> eye -> whisker pad** in 2–4 escalating sweeps (`00:09–00:31, 00:35–00:54`); **head counter-bows & rolls INTO the paw!** | **CRITICAL: ipsilateral `Ear_*` folds/pins back-down (`-35°..-55°`) as paw passes!** Eyes squeezed tightly shut (`SK_SquintLower`); support paw flat | Soft dry brush noise (optional, `0.35x` volume) | Loops `2 <-> 3` for **2–4 cycles**; **`18–25%` chance per cycle** OR any sudden cursor/sound -> Phase 4 (`FreezeLook`); after 2–4 cycles -> Phase 5 |
| 4. `VigilanceFreeze` | `Groom_AlertFreeze` | `1.8–3.5` | **Abrupt stop!** Active paw drops immediately to mat/chest; spine & neck snap tall upright; head whips `45°–85°` toward stimulus (`00:32–00:34`); **zero motion for 1.5–3 s** | Eyes snap wide open (`0°`); both ears swivel alertly forward; `pupil_dilation` +0.18 | Immediate foley silence | If threat clears -> resume Phase 2 (`00:35`) or Phase 5; if threat escalates -> `Retreat` |
| 5. `FlankTwist` | `Groom_FlankTwist` | `4.0–9.0` | Sets paw down, lifts head briefly (`00:55–00:56`), plants **both front paws wide as tripod**, twists **`Spine1/2/Chest` into deep `45°–75°` lateral C-bend**, cranes head down to lick flank/thigh (`00:57–01:18`) | 1–2 short lifts/re-aims inside bout; hind leg tucked (optional `Groom_HindLeg` cello lift `ETHOLOGY`) | `GroomLick` **`0.55–0.88 s`** irregular clusters | Optional mirror side (`40%`) -> Phase 6 |
| 6. `ExitReset` | `Groom_ShakeOff` / lift | `0.6–1.2` | Releases spine twist, raises head upright, optional brief head-ear shake (`25%`) | Eyes open, ears reset neutral; updates `coat_gloss` | Optional soft ear-flap | Complete -> replan |

### 5.4 Scratching (`IntentionKind::ScratchPost`)
*Evidence basis: `cat_scratcher.webm` (00:00–00:11).*

| Phase | Action / Clip | Duration (s) | Pose, Spine & Paw Mechanics | Ears, Eyes, Tail | Foley (Jittered) | Transitions |
|---|---|---|---|---|---|---|
| 0. `Approach` | `Walk_*` | distance | Walk to `0.26 * curScale.z` m facing sisal post | Neutral | `PawStep` | Tier-0 startle |
| 1. `BaseSniff` | `Scratch_SniffBase` | `0.6–1.2` | Sniffs base of post (scent check) before committing | Whiskers forward; ears alert | Silent | -> Phase 2 |
| 2. `RearUpPlant` | `Scratch_RearUp` | `0.45–0.65` | Shifts weight onto hind paws/haunches, rises torso to `45°–55°` pitch, reaches both forepaws high up sisal (`00:00–00:01`) and hooks claws | Hind paws locked flat; tail extends back-low for counterbalance | Soft claw-catch click | -> Phase 3 |
| 3. `StretchSinkHold` | `Scratch_StretchHold` | `1.2–2.2` | **Isometric full-body scapular stretch (`00:02`)**: pushes chest/head deep **between outstretched elbows**, elongating spine & locking shoulders taut; holds then pulls back (`00:03`) | Claws anchored wide; ears slight back-neutral; eyes half-closed pleasure | Low creak / taut rope tension | -> Phase 4 |
| 4. `AlternatingRake` | `Scratch_Rake` | `2.0–4.5` | **Staggered pull-and-hook strokes (`00:03–00:07`)** (asymmetric, slightly offset, NOT robotic mirror sine!); shifts weight left/right subtly; optional single-paw anchor + jaw tug (`00:07`) | **Ears sweep subtly back (`-12°..-22°`) during hard claw pull (`00:05–00:06`)** | `ScratchSisal` **per downward pull stroke (`0.34–0.68 s` jittered)** + sisal dust specks | `30%` chance (or pointer/noise) -> Phase 5; else -> Phase 6 |
| 5. `AlertFreezeDrop` | `Scratch_FreezeLook` | `1.2–2.2` | **Head whips toward camera/stimulus, eyes wide open, pupils dilated, mouth parted (`00:08`)**; **one paw peels off post mid-air (`00:09`)** while settling weight back on haunches | High alert ear flare | Silence (no sisal sound!) | -> Phase 6 (rarely re-rakes) |
| 6. `DescentLipLick` | `Scratch_Exit` | `1.0–1.6` | Lowers both front paws cleanly to base, executes **displacement lip-lick (`00:10`, tongue curl out)**, steps cleanly away (`00:11`) | Tail relaxes low; eyes calm | Soft landing thud | Complete -> replan |

### 5.5 Predatory Play (`IntentionKind::PlayStalk` + Toy Chase)
*Evidence basis: `cat_play.webm` (00:00–00:25); distance stalk-crawl & butt-wiggle explicitly flagged `ETHOLOGY`.*

| Phase | Action / Clip | Duration (s) | Pose, Spine & Locomotion | Gaze, Ears, Pupils, Tail | Foley (New!) | Transitions & Anti-Infinite Rules |
|---|---|---|---|---|---|---|
| 0. `FreezeStare` | `Play_Stare` | `0.6–1.8` | Stops dead upon spotting toy (no instant teleport-to-crouch!). Head & body lock onto target (`00:01–00:03`) | Ears radar-forward `+12°`; **pupils dilate (`0.65 -> 0.88`)**; whiskers push forward; tail low tense | Silent | Toy removed -> sniff & exit; never bat empty air! |
| 1. `LowStalk` (`ETHOLOGY`) | `Play_StalkCrawl` | `1.2–3.5` (stop-go) | Bellys-low (`Pelvis dz -0.095 m`), slow creeping strides (`0.08–0.11 m/s`) **broken by 0.4–1.0 s freeze pauses** whenever toy moves/faces cat | Head dead-level gyro-locked on toy; tail low horizontal with tip twitch | Soft muffled `PawStep` (rare) | Dist `<= 0.45 m` -> Phase 2 |
| 2. `ButtWiggle` (`ETHOLOGY`) | `Play_ButtWiggle` | `0.7–1.4` | Chest planted low, hind paws shuffle-plant wide; **`Pelvis` + `Hip` shift laterally ±2.5 cm at `5.0–6.5 Hz` ramping up in amplitude/speed** (coiling hind springs!) | Eyes locked unwavering (NO blink!); pupils max; ears slight back-locked | Subtle hind-paw shuffle | -> Phase 3 |
| 3. `BallisticPounce` | `Play_Pounce` | `0.35–0.55` | Explosive hind-leg extension along **parabolic arc** (`y_peak = 0.08–0.18 m` scaled by distance); forepaws reach ahead splayed open (`00:07`); **land-and-pin (`00:04`)** | Spine arches mid-air then flexes on impact; tail whips straight for pitch control | `FoleyKind::PounceThud` on forepaw landing | Hit toy -> Phase 4 (`Bat` 40%, `GrabKick` 35%, `UprightToss` 25%); miss -> brief slide + Phase 0/6 |
| 4a. `FrontPawBat` | `Play_BatPaw` | `0.8–2.2` | Seated or crouching hover; **single paw raises high overhead and swats downward/sideways (`00:08, 00:18`)**, pushes toy physically away along impulse vector! | Head snaps tracking sliding toy; ears forward; slight body recoil | `FoleyKind::PawBatSwish` + `ToyBellRattle` | Toy rolls away -> back to Phase 0/1 |
| 4b. `UprightGrab` | `Play_GrabToss` | `0.7–1.3` | Rears **vertically on hind legs** (`00:15`), tail bracing behind on floor, **both front paws scoop/toss toy**; drops into 180° twist (`00:05, 00:16`) | Excited wide eyes; whiskers forward | `ToyBellRattle` | Chains into Phase 4c (`50%`) or Phase 0 |
| 4c. `SideRollBunnyKick` | `Play_BunnyKick` | `1.5–3.0` | Throws torso **sideways onto floor/back (`00:06, 00:20`)**, spine curled tight (`shrimp`), front paws grip toy against chest/chin, **both hind paws kick rapidly (`4–6 Hz` alternating bursts of 3–5 kicks + pause)** | Ears pinned slightly back (`-25°`); teeth grip/mouth open (`00:25` bite-shake) | `FoleyKind::BunnyKickRustle` per kick burst | Releases & hops up -> Phase 5 |
| 5. `PauseLookAway` | `Play_PauseIgnore` | `1.8–4.5` | Sits upright (`00:09–00:13, 00:21–00:22`), **deliberately turns head `45°–90°` AWAY from toy** pretending disinterest; tail straight up/curled tip | Relaxed blink; ear flicks back toward toy checking if it moves! | Silent | Toy jerks -> snappy Phase 0/3 re-engage; **satiation/fatigue hits** -> Phase 6 |
| 6. `LoseInterestExit` | `Play_WalkAway` | `2.0+` | Stands calmly, optional sniff (`00:23–00:24`) or brief groom lick, **walks away from toy** and sets `play_cooldown_s = 25–45 s` (stops infinite chasing!) | Pupils return to baseline; tail drops relaxed | Calm `PawStep` | Complete -> replan (`Groom` / `Rest` / `Drink`) |

**Hard fix for `brain.rs` empty-air bug:** `score_play_stalk` returns `0.0` (or switches to brief `Zoomies` / `Patrol`) unless `room.toy_active || sensory.toy_active` is `true` — never `BatToy` at empty floor! And `step_zoomies` stops emitting `ActionClip::BatToy` at waypoints.

---

## 6. Cross-Target Animation, Action & Audio Contract

### 6.1 Required `ActionClip` & `FoleyKind` Additions (`crates/cat-core/src/types.rs`)
- **New `ActionClip` variants (replacing coarse catch-alls):**
  - Eat: `EatSniff`, `EatBiteDry`, `EatPickWet`, `EatChewLeft`, `EatChewRight`, `EatLookUp`, `EatLipLick`, `EatPawBury`, `EatRejectStale`
  - Drink: `DrinkSniff`, `DrinkPawTap`, `DrinkLapLow`, `DrinkLapStand`, `DrinkSwallow`, `DrinkLipLick`
  - Groom: `GroomChestLick`, `GroomWristLick`, `GroomEarWipe`, `GroomAlertFreeze`, `GroomFlankTwist`, `GroomShakeOff`
  - Scratch: `ScratchSniffBase`, `ScratchRearUp`, `ScratchStretchHold`, `ScratchRake`, `ScratchFreezeLook`, `ScratchExit`
  - Play: `PlayStare`, `PlayStalkCrawl`, `PlayButtWiggle`, `PlayPounce`, `PlayBatPaw`, `PlayGrabToss`, `PlayBunnyKick`, `PlayPauseIgnore`, `PlayWalkAway`
- **New `FoleyKind` variants (`crates/cat-wasm/web/audio.js`):**
  - `SniffAir` (soft high-passed breath puff), `PawScrapeFloor` (low filtered noise drag for `PawBury`), `WaterPlip` (bandpass bubble pop for `PawTapWater`), `PounceThud` (soft low sine+noise carpet/oak impact), `PawBatSwish` (short mid-high air swoosh), `ToyBellRattle` (metallic FM jingle), `BunnyKickRustle` (rapid bursty pink noise), `PostTugCreak` (low wood/rope groan).

### 6.2 Priority GLB Clip List (30 fps, replacing single `Eat_Drink`)
| Clip Name | Frames (s) | Loop | Replaces / Adds |
|---|---|---|---|
| `Eat_Sniff` | 48 (1.6 s) | No | Replaces blind bowl start |
| `Eat_ChewSide` (mirrored L/R via yaw/roll override) | 36 (1.2 s) | Yes (bout) | Replaces 17.6° head-bob `Eat_Drink` |
| `Eat_LipLick` | 30 (1.0 s) | No | Shared eat/drink/scratch finish! |
| `Eat_PawBury` | 54 (1.8 s) | No | Post-meal leftover bury |
| `Drink_Lap_Low` / `Drink_Lap_Stand` | 30 (1.0 s, 4 J-hook laps) | Yes (bout) | **Zero skull bob!** Adaptive bowl height |
| `Drink_PawTap` | 36 (1.2 s) | No | Optional stagnant-water test |
| `Groom_ChestLick` / `Groom_WristLick` / `Groom_EarWipe` | 45 / 36 / 54 | Yes (bout) | Full real grooming loop w/ ear fold |
| `Groom_AlertFreeze` / `Groom_FlankTwist` | 36 / 75 | Hold / Yes | Sudden look interrupt + deep C-bend |
| `Scratch_RearStretch` / `Scratch_Rake` / `Scratch_FreezeExit` | 45 / 45 / 42 | No / Yes / No | Scapular stretch + asymmetric rake + lip-lick exit |
| `Play_Stalk` / `Play_ButtWiggle` / `Play_Pounce` | 42 / 24 / 16 | Yes / Yes / No | Predatory wind-up & ballistic leap |
| `Play_BatPaw` / `Play_GrabToss` / `Play_BunnyKick` / `Play_PauseIgnore` | 24 / 36 / 36 / 60 | No / No / Yes / Hold | Full play vocabulary |

### 6.3 Runtime Synchronization Rules
- **Single source of truth (`brain.rs` -> renderer):** Both `build_v3_studio_card.py` and `cat-desktop/src/game.rs` MUST drop their decoupled `eatDrinkTimer = 5.0 / 5.5` and `toyAngle` circle-walk overrides and drive clip selection + bowl visibility + mound depletion + prop interactions straight from **`snap.cat.intention` / `snap.cat.posture` / `snap.cat.action` / `snap.room.food_fill` / `snap.room.water_fill`**.
- **Foley-to-animation lock:** `audio.js` foley events (`KibbleCrunch`, `WaterLap`, `GroomLick`, `ScratchSisal`, `PawScrapeFloor`, `PounceThud`) fire on **animation phase markers / jittered next-event timestamps**, never independent `Math.sin(tSec * k)` oscillators!
- **Breed-scaled standoffs:** Multiply bowl, post, and pounce standoffs by `curScale.z` (`0.93–1.06`) so muzzle/paw contact lands accurately on all 9 breeds.
- **Unblock procedural gaze:** Remove `currentAnim !== "Eat_Drink"` lockout (`build_v3_studio_card.py:1679`); allow `Eat_LookUp`, `Groom_AlertFreeze`, `Scratch_FreezeExit`, and `Play_PauseIgnore` to track live attention targets.

---

## 7. Verification & `Done when` Acceptance Bar

1. **Zero skull-bobbing lap test (`HIGH` metric):** Sampling `Head` world position & pitch across `Drink_Lap_Low` and `Drink_Lap_Stand` yields **position drift `<= 2.5 mm`** and **pitch drift `<= 1.0°`**, while `Tongue2` tip cycles at `3.4–4.2 Hz` with a curled dorsal J-hook contacting the water plane.
2. **Eating cadence & food-type test (`brain.rs` unit tests):**
   - `FoodKind::Treat` emits `EatBiteDry` / `EatChewLeft|Right` + `KibbleCrunch` (never `LickWet`).
   - `wet_freshness <= 0.15` triggers `EatSniff` -> `EatRejectStale` (no consumption).
   - `EatPawBury` emits `>= 2` `PawScrapeFloor` foley events.
   - Inter-event intervals across a 30 s meal have **non-zero variance** (`stddev >= 0.04 s`) and include `>= 1` `EatLookUp` + `EatLipLick` pause.
3. **Drinking realism test:** Across 100 `Drink` rituals with `fountain_active == true`, `PawTapWater` rate is **`<= 10%`** (currently `100%`!). With `fountain_active == false` + `FountainSnob`, rate is `35–60%`.
4. **Grooming & scratching completeness test:** `Groom` visits `Chest -> WristLick -> EarWipe` (verifying ipsilateral `Ear_*` fold `<= -30°` when wrist passes ear) `-> FlankTwist`, and triggers `>= 1` `GroomAlertFreeze` across a 20 s bout. `ScratchPost` transitions `SniffBase -> RearUp -> StretchHold -> Rake -> FreezeLook -> LipLickExit` with jittered `ScratchSisal` (`stddev >= 0.05 s`).
5. **Predatory play integrity test:** With `toy_active == false`, `PlayStalk` score is **`0.0`** (zero empty-air `BatToy`); `Zoomies` emits **zero** `BatToy` events. With `toy_active == true`, play progresses `Stare -> StalkCrawl -> ButtWiggle -> Pounce -> (Bat | GrabToss | BunnyKick) -> PauseIgnore -> WalkAway` with cooldown (`>= 20 s`).
6. **Cross-target parity & visual proof:** Both `sunbeam_cats_3d_live.html` and `cat-desktop` render distinct video-verified contact frames for Eat (sniff, angled chew, lip-lick), Drink (low sphinx lap, rock-steady skull, J-hook tongue), Groom (wrist-lick, ear-folded wipe, freeze-look, flank C-twist), Scratch (scapular stretch-sink, lip-lick exit), and Play (butt-wiggle, pounce arc, overhead bat, side-roll bunny-kick) across shortest (`08_silver_chinchilla` Silver Chinchilla, `0.93`) and largest (`01_ragdoll` Ragdoll, `1.06`) breeds with zero bowl clipping.
