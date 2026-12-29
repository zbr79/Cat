# Autonomy, Will & Utility AI Deep Audit (`cat-core` Brain + Studio Preview)

**Agent:** `he20-brain-utility` (`zbr79/Cat` untouched — read-only audit)  
**Problem statement:** *"Our cat looks like a model that doesn't do anything. Once it starts moving it doesn't feel like a real cat."*  
**Cross-ref (avoiding duplication):** `03_micro_behavior_grooming_video_audit.md` already covers eye saccades, slow-blinks, independent ear radar, breathing ribs, purr micro-tremor, grooming wrist-curl/wipe-clearance, carnassial chew/J-hook lap, and `cat-desktop/src/game.rs` dropping ~90% of `CatVisualSnapshot`. This audit goes **deeper** into **autonomy, will, IAUS utility math, physiological starvation, infinite loops, missing spontaneous feline initiative, stubborn refusal, intention signaling before motion, and the `build_v3_studio_card.py` autonomy disconnect.**

> **Top-Line Verdict (`HIGH`):**  
> Even if `cat-desktop` and `build_v3_studio_card.py` rendered every single `CatVisualSnapshot` field faithfully, **the cat would still act like a broken statue or repetitive robot** because:
> 1. **In the live web studio (`build_v3_studio_card.py`), Rust `brain.rs` is completely bypassed:** JS ticks WASM, parses the JSON snapshot, throws away all of `snap.cat` and `snap.recap`, and runs a dumb hardcoded `wanderCountdown = 8.5–13.5 s` loop that always returns to `Idle_LookAround`.
> 2. **Inside Rust `brain.rs`, the IAUS utility scores are mathematically broken & starved:** simulated 30-min traces from adopted defaults produce **`87–89%` `WindowWatch` paralysis in Siamese (even at 21:30 at night!)**, **`80%` `WindowWatch` paralysis in Russian Blue**, **35× epileptically looping `SunbeamNap` cycles in Orange**, **75× non-stop `ScratchPost` shredding in BSH**, **`0%` spontaneous `Zoomies` / `Drink` / `Groom` / `PlayStalk`**, and **0–2 s of `Patrol`**.
> 3. **Zero feline will, telegraphing, or refusal:** `enter_intention` snaps straight into `move_toward` on tick 0 with **0 ms** look/ear/rise anticipation, zero `target_x/y` exposed to renderers, zero boredom/curiosity/claw drives, zero repetition fatigue, and **100% dog-like obedience** to `food_just_served`, `toy_active`, `slow_blink_received`, and floor clicks.

---

## 1. Quantitative Proof: Live Utility Math & 30-Minute Traces (`HIGH`)

Exact formulas from `brain.rs`, `physiology.rs`, `genome.rs`, and `room.rs` executed in Python (`dt = 0.25 s`, `Rng64` SplitMix64 seed `4242`, `walk_time ≈ 2.0 s` approx).

### 1.1 Exact Adopted-Default Utility Scores & Post-`Patrol` Softmax

| Hour / Env | Breed | Top-6 Base Utility Scores (`0..1`) | `Zoomies` | Post-`Patrol` Softmax (`p%`) |
|---|---|---|---|---|
| `10:30` (`crep=0.22`, `warmth=0.79`) | Orange | `Eat:0.534`, `WindowWatch:0.515`, `SunbeamNap:0.501`, `SeekPlayer:0.386`, `ScratchPost:0.378`, `Patrol:0.330` | `0.037` | `Eat 37%`, `WindowWatch 33%`, `SunbeamNap 30%` (**`Patrol 0%`**) |
| `10:30` (`crep=0.22`, `warmth=0.79`) | Siamese | `WindowWatch:0.719`, `SeekPlayer:0.562`, `Eat:0.534`, `ScratchPost:0.420`, `Patrol:0.358`, `SunbeamNap:0.356` | `0.036` | **`WindowWatch 76%`**, `SeekPlayer 24%` (`Eat 0%`, **`Patrol 0%`**) |
| `10:30` (`crep=0.22`, `warmth=0.79`) | BSH | `Eat:0.534`, `WindowWatch:0.379`, `ScratchPost:0.295`, `Patrol:0.289`, `SunbeamNap:0.287`, `Drink:0.218` | `0.003` | **`Eat 88%`**, `WindowWatch 12%` (**`Patrol 0%`**) |
| `10:30` (`crep=0.22`, `warmth=0.79`) | RusBlue | `WindowWatch:0.607`, `Eat:0.534`, `ScratchPost:0.341`, `Patrol:0.335`, `SunbeamNap:0.316`, `Drink:0.256` | `0.007` | **`WindowWatch 71%`**, `Eat 29%` (**`Patrol 0%`**) |
| `19:30` (`crep=0.82`, `warmth=0.00`) | Siamese | `WindowWatch:0.665`, `SeekPlayer:0.562`, `Eat:0.534`, `ScratchPost:0.519`, `Patrol:0.405`, `PlayStalk:0.244` | `0.064` | **`WindowWatch 54%`**, `SeekPlayer 25%`, `Eat 21%` |
| `21:30` (`crep=0.59`, `warmth=0.00`) | BSH | `Eat:0.534`, `ScratchPost:0.384`, `Patrol:0.351`, `WindowWatch:0.338`, `Drink:0.218`, `Groom:0.179` | `0.005` | **`Eat 89%`**, `Patrol 11%` |
| `19:00` empty bowl, `hunger=0.65` | Orange / Siamese | `BegAtBowl:0.861 / 0.920` (all others `< 0.57`) | — | **`BegAtBowl 100%`** |
| `10:30` AFK (`user_present=false`) | Siamese / BSH | `Siamese SeekPlayer=0.275` (**ghost user!**); `BSH/RusBlue SeekPlayer=0.000` | — | Quirk bonus leaks past `presence=0.10` |

### 1.2 Drive Starvation Time-to-Activation (Awake, Adopted Defaults)

| Drive Transition | Source Constants | Orange | Siamese | BSH | RusBlue |
|---|---|---|---|---|---|
| `hunger`: `0.35 → 0.50` | `physiology.rs:12-13,456` | `2.33 hr` | `2.33 hr` | `2.33 hr` | `2.33 hr` |
| `thirst`: `0.25 → 0.50` | `physiology.rs:16-17,469` | `5.40 hr` | `5.40 hr` | `5.40 hr` | `5.40 hr` |
| `sleep_pressure`: `0.30 → 0.58` | `physiology.rs:21,498` | `1.16 hr` | `1.19 hr` | `1.08 hr` | `1.13 hr` |
| `predatory_energy` → `0.72` (**midday**) | `physiology.rs:28-29,528` | **`10.22 hr`** | **`9.08 hr`** | **`15.65 hr`** | **`11.98 hr`** |
| `predatory_energy` → `0.72` (**dusk peak**) | `physiology.rs:28-29,528` | `3.25 hr` | `2.89 hr` | `4.98 hr` | `3.81 hr` |
| `social_need`: init → `0.50` | `physiology.rs:32,539` | **`7.21 hr`** | **`7.10 hr`** | **`11.51 hr`** | **`10.99 hr`** |
| `grooming_need`: `0.20 → 0.50` | `physiology.rs:35,550` | `4.70 hr` | `4.70 hr` | `4.70 hr` | `4.70 hr` |
| **Sleep lock** `0.60 → 0.26` (`wake_thresh`) | `brain.rs:822`, `physiology.rs:22-25` | **`169.0 min`** (no sun) / **`160.1 min`** (`warmth=0.8`) | same | same | same |

### 1.3 Simulated First 30 Minutes of Live Play (`1800 s`)

| Run | Transitions | Time Breakdown | Broken Loop Observed |
|---|---|---|---|
| Orange `10:30` active | `54` | `SunbeamNap 1446 s (35×, 80.3%)`, `WindowWatch 328 s (17×)`, `Eat 12 s (1×)`, `SeekPlayer 12 s (1×)`, `Patrol 2 s (1×)` | **Knead 2.6 s → sleep 17 s → StretchWake 2.2 s → SunbeamNap AGAIN (35× in 30 min!)**. Zero `Zoomies`, `PlayStalk`, `Groom`, `Drink`, `ScratchPost`. |
| Siamese `10:30` active | `16` | **`WindowWatch 1571 s (87.3%)`**, `SunbeamNap 171 s (5×)`, `SeekPlayer 44 s (3×)`, `Eat 12 s` | **Stuck staring out window 9.1 min straight, eats 12 s, stares 9.2 min straight.** Zero `Groom`, `Drink`, `PlayStalk`, `Zoomies`, `ScratchPost`. |
| RusBlue `10:30` active | `16` | **`WindowWatch 1444 s (80.2%)`**, `SunbeamNap 342 s (8×)`, `Eat 12 s` | **14.8 min uninterrupted window statue.** Only 4 intentions ever occur. |
| BSH `10:30` active | `45` | `SunbeamNap 1047 s (22×)`, `WindowWatch 608 s (11×)`, `Sleep 55 s`, `Groom 51 s`, `Eat 24 s (2×)`, `ScratchPost 13 s` | **Eats 2 meals back-to-back** down to `food_fill=0.04` even starting at `hunger=0.35`. `SunbeamNap` bounces 22×. |
| Siamese `21:30` AFK | `46` | **`WindowWatch 1598 s (88.8%)`**, **`ScratchPost 189 s (29×)`**, `Eat 12 s` | **ZERO `Sleep` at night.** Back-to-back `ScratchPost` spam at `88.5, 95.0, 101.5`. |
| BSH `21:30` AFK | **`163`** | **`ScratchPost 487 s (75×)`**, `WindowWatch 648 s (24×)`, **`Patrol 219 s (52×)`**, `Sleep 362 s` | **1 transition every 11 s!** Shreds post 75× & spams 2.2 s sniff-patrols 52×. |

---

## 2. Prioritized Defect Catalog (Exact `file:line`)

### P0 — Critical Blockers (Why the Cat Looks Dead, Stuck, or Robotic)

| ID | File:Line | Defect | Exact Root Cause |
|---|---|---|---|
| **P0-1** | `build_v3_studio_card.py:1540-1558` | **Web studio completely disconnects Rust `brain.rs`** | `stepWorld()` ticks `wasm.cat_tick(dt, lo, hi)` and parses full JSON `snap` every `0.2 s`, then reads **only** `drives.hunger/thirst/trust` (`1549-1551`) and `audio.update(snap)` (`1548`). All of `snap.cat` (`intention`, `anchor`, `posture`, `action`, `x/y/vx/vy`, `sleep_stage`, `gaze_x/y`, `ear_*`, `tail_*`) and `snap.recap.status_line` are thrown in the trash. |
| **P0-2** | `build_v3_studio_card.py:889, 1580-1590, 1648-1650` | **Hardcoded metronomic `wanderCountdown` replaces all autonomy** | Every `8.5–13.5 s` (`7.5 s` on boot), JS unconditionally walks to a random angle/distance (`920-939`) and snaps back to `Idle_LookAround` (`1649`). Zero napping, loafing, grooming, scratching, sunbeam-seeking, box-seeking, boredom, zoomies, refusal, or breed differences. |
| **P0-3** | `brain.rs:500-515, 763-793, 1482-1484` | **`SunbeamNap` epileptic 35× loop (Orange `10:30`)** | When `maybe_replan_live` switches *away* from `SunbeamNap` phase 2, it sets `ritual_phase = 3` (`StretchWake 2.2 s`) **without storing the winning intention**. Upon completion (`180`), `hysteresis_dwell = 900.0` clears bonus and re-scores from scratch; because `SunbeamNap` lacks `Sleep`'s `+0.16` `sleep_stage != Awake` bonus (`1482-1484`) and already stands on `SunbeamRug` (`dist == 0`), it re-enters `SunbeamNap` → kneads `2.6 s` → sleeps `~17 s` → stretches awake → repeats **35× in 30 min**. |
| **P0-4** | `brain.rs:1552-1569, 879-921` | **`WindowWatch` deadlock (80–89% of live play, even at 21:30 night)** | `ctx.sunbeam_warmth.max(0.25)` (`1553`) keeps `daylight = 0.61–0.67` at midnight (`warmth = 0.00`). Additive quirk bonuses `+0.14` (`BirdChatterer`) and `+0.08` (`PerchKing`) sit **outside** `iaus_compensate` (`1568`). `step_window_watch` (`879-921`) **never sets `frame.completed = true`**, so hysteresis locks Siamese at `0.76–0.94` for `9–15 min` stretches. |
| **P0-5** | `brain.rs:848-877, 1073-1097, 1413-1428, 1446-1453, 1644-1707` | **Zero drive depletion & zero refractory cooldown → 75× `ScratchPost` & 52× `Patrol` spam** | `ScratchPost`, `Patrol`, and `WindowWatch` never decrement any homeostatic drive (`DrivesSnapshot`, `types.rs:888-900` has no `scratch_need` or `curiosity/boredom`). `maybe_replan_live` (`494-499`) sets `hysteresis_dwell = 900.0` on completion but **never excludes or penalizes the just-completed intention**, causing instant back-to-back repeats (`88.5→95.0→101.5`). |
| **P0-6** | `brain.rs:518-536, 174` & `types.rs:852-884` | **Zero pre-move intention signaling (0 ms instant teleport into walk)** | `enter_intention` overwrites `posture = Stand` (or `CrouchStalk`), `action = None`, and `step_ritual` calls `move_toward` on the **exact same tick (`174`)**. No eye/ear lock, no head orient, no crouch/rise transition, and **neither `BrainOutput` (`39-60`) nor `CatVisualSnapshot` (`types.rs:852-884`) exposes `target_x/y`, `look_target_x/y`, `ritual_phase`, or `telegraph_remaining_s`**. |
| **P0-7** | `physiology.rs:28-36` + `brain.rs:1431-1443, 822` | **Severe drive starvation kills `Zoomies`, `Groom`, `Drink`, `PlayStalk`, and locks `Sleep` for 2.8 hr** | `Zoomies` scores `0.003–0.066` at launch and `predatory_energy` needs **`9.1–15.7 hr`** (midday) / **`2.9–5.0 hr`** (dusk) to hit `0.72`. `Groom` needs `4.7 hr`, `Drink` `5.4 hr`, `social_need` `7.1–11.5 hr`. Conversely, once `sleep_pressure = 0.60` starts `Sleep`, `SLEEP_TAU_NREM=9200 s` / `REM=32000 s` traps the cat asleep for **`160–169 min`**, ignoring toys & slow blinks (`brain.rs:416-435`). |
| **P0-8** | `build_v3_studio_card.py:56-147` | **6 of 9 studio cats map to `Tuxedo` (`core: 2`), breaking all breed personality** | `BREED_DEFS` never uses `core` IDs `3–7` (`Calico`, `SolidBlack`, `RussianBlue`, `Siamese`, `BritishShorthair`). `02_bsh_blue_white` → `Tuxedo`, `01_ragdoll` → `Tuxedo`, `05_persian_oddeye` → `Tuxedo`, `08_silver_chinchilla` → `Tuxedo`, `07_tuxedo_longhair` → `OrangeMackerelTabby`, `09_seal_himalayan` → `ClassicBrownTabby`. All sessions also share hardcoded seed `4242` (`1217`). |

### P1 — High-Impact Behavioral & Autonomy Bugs (Why Moving Doesn't Feel Like a Real Cat)

| ID | File:Line | Defect | Exact Root Cause |
|---|---|---|---|
| **P1-1** | `brain.rs:1571-1585, 923-971` | **Ghost `PlayStalk` without any toy** | When `toy_active == false`, `toy_salience` is still `0.36 + 0.32 * extraversion` (`0.44–0.64`). Cat walks to `RoomCenter` (`937, 1850`), loops `BatToy` every `0.95 s` at empty air, and status line claims `"Batting playfully at the feather wand."` (`1221`). Also zero stalk-freeze pause or butt-wiggle before lunge (`944`). |
| **P1-2** | `brain.rs:973-1003` | **`Zoomies` hardcoded 4-corner square + `BatToy` bug** | Waypoints are strictly `RoomCenter → Armchair → ScratchPost → SunbeamRug` (`976-981`) every single time — zero randomness, reversal, parkour burst, or post-zoomies pant/freeze. Arriving at any waypoint flashes `ActionClip::BatToy` (`989-993`). |
| **P1-3** | `brain.rs:399-453`, `build_v3_studio_card.py:1149-1162` | **100% dog-like obedience; zero stubborn feline refusal** | `food_just_served` wakes/commands `Eat` even at `hunger == 0.0` or `overstim_stage == 5`. `slow_blink_received` always stands up and marches over instead of slow-blinking back from the cushion. `toy_interesting` (`424-426`) checks `predatory_energy > 0.15`, which is **always true** at adoption (`≥ 0.26`). Floor click in studio card (`1149-1162`) unconditionally summons cat regardless of mood/sleep. |
| **P1-4** | `brain.rs:395-397`, `lib.rs:503` | **1-tick cues (`food_just_served`, `slow_blink`) silently dropped during `Retreat`** | `lib.rs:503` runs `mem::take(&mut self.pending)` before calling `step_brain_live`; if `self.intention == Retreat`, `check_tier1_interrupt` returns `false` at `395` and the food/blink cue vanishes forever. |
| **P1-5** | `brain.rs:1587-1616, 1491-1513` | **Quirk bonuses leak outside `iaus_compensate` & bypass gating** | `SeekPlayer` adds `+0.16` (`VelcroShadow`) + `+0.08` (`ChattyGreeter`) *after* `presence = 0.10` (`1615`), so Siamese hunts a ghost user (`0.275`) while AFK. `SunbeamNap` adds `+0.10` (`SunbeamChaser`) *after* compensation (`1507`), giving non-zero nap score even at `sleep_pressure == 0.0`. `WindowWatch` adds `+0.22` *after* compensation (`1568`). |
| **P1-6** | `brain.rs:1005-1040, 1099-1145, 1934-1964` | **`BegAtBowl` & `SeekPlayer` never complete + `SeekPlayer` only checks 3 anchors** | Neither ritual ever sets `frame.completed = true`. At `hunger=0.65` with empty bowl, `BegAtBowl` hits `100%` softmax and freezes at `FoodMat` without alternating gaze/pacing to the player. `choose_social_anchor` (`1934-1964`) ignores `CardboardBox`/`ScratchPost`/`WindowPerch`/`TidyCorner` and ignores actual `(pointer_x, pointer_y)` target standoff. |
| **P1-7** | `brain.rs:1515-1533` | **Un-hungry `Eat` launch spike (`0.534`) + double-meal fragmentation** | At adopted default `hunger=0.35`, `logistic(0.35, 10, 0.40)=0.378` gets inflated by `iaus_compensate` to **`0.534`** (`88%` BSH selection!). With no post-meal refractory cooldown, BSH immediately eats 2 back-to-back meals (`food_fill 0.75 → 0.39 → 0.04`). |
| **P1-8** | `brain.rs:563-600` | **Rail locomotion: constant speed, 1-bit `facing_right`, zero mid-walk curiosity** | `move_toward` runs at flat `WALK_SPEED = 0.16` with instant start/stop (no ease-in/decel, no turn-before-walk yaw rate, `facing_right` snaps at `dx.abs() > 0.004`, zero pause-to-sniff detours, zero curved arcs). |
| **P1-9** | `brain.rs:344-386, 1851` | **Startle bug + hardcoded retreat origin `(0.50, 0.68)`** | Non-petting cursor startle (`355-358`) plays `ActionClip::GentlePawPush` (`"Gently nudging your hand away"`), and becomes **100% disabled** once `trust >= 0.80` even for neurotic `RussianBlue`. Utility-triggered `Retreat` calls `choose_retreat_anchor(0.50, 0.68, ...)` (`1851`) instead of `(self.x, self.y)` (compare `365`). |
| **P1-10** | `build_v3_studio_card.py:984-987, 1000-1013` | **Misleading Feed toast (`DryKibble` vs `"wet salmon"`) + blind Petting** | `doFeed()` calls `wasm.cat_serve_food(1)`, which is **`DryKibble`** (`cat-wasm/src/lib.rs:246-256`, `types.rs:600-605`: `0=Wet, 1=DryKibble, 2=Treat`), while toast says `"Served fresh wet salmon"`. `doPet()` hardcodes zone `1` (`Chin`), fires **both** `cat_brush_stroke()` and `cat_slow_blink()` per click, forces `Happy_Purr` `3.4 s`, and never checks `overstim_stage`. |
| **P1-11** | `build_v3_studio_card.py:1129-1132, 1666-1688` | **`pointermove` never calls `wasm.cat_set_pointer` → false AFK after `180 s`** | WASM's `idle_user_secs` (`cat-core/src/lib.rs:212-215`) hits `180 s` even while moving the mouse, flipping `user_present = false` (`brain.rs:491`) and killing `SeekPlayer`/`BegAtBowl`/`target_fps=60`. Meanwhile raw `mouseNdcX/Y` has zero idle timeout, making the cat stare permanently at a parked cursor. |
| **P1-12** | `build_v3_studio_card.py:1571-1579, 1633-1647` | **Lissajous toy loop + hardcoded `5.0 s` fused `Eat_Drink` + instant stop/turn** | Toy rolls on a deterministic `cos(t)*0.72, sin(0.82t)*0.62` oval chased endlessly at constant `1.42 * natSpd` (no stalk/pounce/fatigue). Arrival at bowl ignores `snap.cat.action` and plays `Eat_Drink` for fixed `5.0 s` (`1642`). Turn begins same frame as `targetPos` change; arrival snaps into `Idle_LookAround` at `dist <= 0.045`. |
| **P1-13** | `brain.rs:1900-1932, 1853-1859, 1788-1835` | **Anchor monotony & zero sunbeam tracking while asleep** | `choose_patrol_anchor` never excludes `self.anchor` (can "patrol" `0 m` in place!). `choose_live_anchor(Groom)` (`1854`) forces `SunbeamRug` `100%` of the time when `warmth > 0.40`. `choose_rest_anchor` uses `0.12` noise against `+0.32..+0.36` quirk bonuses → ~95–100% same spot. `step_sleep_resting` (`754-794`) never shifts anchor as the afternoon sunbeam drifts across the rug (`room.rs:116-119`). |

### P2 — Polish, Consistency & Dead Code

| ID | File:Line | Defect |
|---|---|---|
| **P2-1** | `types.rs:189`, `brain.rs:1784-1999` | **`RoomAnchorId::TidyCorner` is completely unreachable** — never selected by any `choose_*_anchor` function despite existing in `types.rs` and `room.rs:97`. |
| **P2-2** | `brain.rs:137-146` | **`BrainState::new_at` boots in `Patrol` `ritual_phase: 1`** — skips walking and immediately sniffs `2.2 s` in place on launch. |
| **P2-3** | `brain.rs:468-477, 170-181` | `crossed_cadence` uses `floor(dwell/interval)`, delaying first replan past `min_dwell` (e.g., `10 s → 12 s`, `22 s → 24 s`). Also `step()` can invoke `maybe_replan_live` twice in one tick (`170` and `180`). |
| **P2-4** | `brain.rs:1728-1739` | `intention_invalid` omits `disengage_timer_s > 0.0` for `SeekPlayer` (unlike `score_seek_player:1588`). |
| **P2-5** | `brain.rs:1864-1898, 277, 1762` | Offline/live parity mismatch: `SunbeamNap` triggers at `warmth > 0.22` (`1492`), yet `anchor_position` only tracks `sunbeam_pos` at `warmth > 0.25` (`1762`); offline `Groom` ignores `Box`/`Perch`; offline `Retreat` ignores pointer. |
| **P2-6** | `brain.rs:1333-1340` | `iaus_compensate` mixes post-multipliers (`*0.68`, `*0.72`, `*0.82`, `*0.88`) inconsistently across intentions; `Drink`/`Groom`/`PlayStalk` have unscaled outputs while `Patrol`/`ScratchPost`/`WindowWatch` are capped down. |
| **P2-7** | `brain.rs:1653, 1686-1706` | `hysteresis_bonus` has a permanent floor `0.04 * hysteresis_scale` even at `dwell_secs = 900 s`, and `select_intention` drops rank-4+ candidates entirely. |
| **P2-8** | `brain.rs:1203-1281` | `human_status_line` hardcodes feminine `"her"` pronouns (`1208, 1211, 1212, 1215, 1219, 1220, 1243, 1262, 1267`) and has zero telegraphing / refusal / boredom copy. |
| **P2-9** | `build_v3_studio_card.py:817-854` | CSP fallback `createCspSafeCatBrain()` is completely static (`posture: "stand"`, `action: "looking_around"`) and emits invalid enum name `"Trill"` instead of `"TrillGreet"` (`types.rs:705`). |
| **P2-10** | `build_v3_studio_card.py:667, 1030-1043, 1045-1049, 1511-1520, 1582, 1741-1744` | Static `sunbeam` mesh ignores `doTimeCycle`; `btn-pose` label stays `"🐾 Nap"` after `manualPoseTimer` expires at `20 s` and never informs WASM; `formatMood()` ignores `snap.recap.status_line`; `camMode === 1` silently freezes wandering forever; software WebGL `110 ms` tick + `dt<=0.05` slows WASM clock to **`~0.45×`** real time. |
| **P2-11** | `brain.rs:1147-1191` | `step_retreat` replays `GentlePawPush` at an empty safe spot if `overstim_stage >= 4` re-triggers `Retreat` after completion. |
| **P2-12** | `brain.rs:710-715` | `FountainSnob` only taps water `0.4 s` longer (`1.4 s` vs `1.0 s`) when `!fountain_active` — never refuses stale/still water to meow/demand fountain. |

---

## 3. Concrete Rust Fix Spec (`cat-core/src/types.rs`, `brain.rs`, `physiology.rs`, `lib.rs`)

### 3.1 `types.rs` — Intention Signaling & Spontaneous Feline Verbs

1. **Extend `ActionClip` (`types.rs:393-408`)** with pre-move telegraphing & spontaneous micro-verbs *(note: also keep doc `03`'s `GroomFlank`, `LipLick`, `VigilanceFreeze`, `EatApproachHesitate`)*:
   ```rust
   pub enum ActionClip {
       // ... existing 13 ...
       // Pre-move telegraphing (plays BEFORE vx/vy becomes non-zero!)
       OrientLook,      // Eyes + ears + head lock onto destination (0.35–0.75 s)
       StandRise,       // Loaf/Curl/Sit shifts weight & rises smoothly (0.45–0.85 s)
       ButtWiggle,      // Predatory crouch + hip wiggle before lunge (0.60–1.20 s)
       ApproachHesitate,// Micro pause + nose test before committing to bowl/toy
       // Initiative, mood & refusal
       SlowBlinkReturn, // Refuses to walk over, affectionately slow-blinks from spot
       StubbornIgnore,  // One ear flicks toward caller, tail tip twitches, stays put
       SunbeamShuffle,  // Half-asleep scoot toward drifting sun patch
       ExploreSniffHigh,// Reaches nose up to inspect prop/box rim
       PostZoomPant,    // Wide-eyed alert settle / breathing recovery after zoomies
       StartleRecoil,   // Dedicated startle jump-back (replaces wrong GentlePawPush!)
   }
   ```
2. **Extend `CatVisualSnapshot` (`types.rs:852-884`) & `BrainOutput` (`brain.rs:39-60`)** so renderers *always* know what the cat is **about to do**:
   ```rust
   pub ritual_phase: u8,
   pub target_x: f32,
   pub target_y: f32,
   pub look_target_x: f32,
   pub look_target_y: f32,
   pub has_look_target: bool,
   pub telegraph_remaining_s: f32, // > 0 means orient/rise in place, DO NOT slide
   pub stubborn_refusal: bool,     // UI/audio cue when cat declines a user call
   ```
3. **Add internal autonomy state to `BrainState` (`brain.rs:77-92`)** — stays `Copy`, zero heap alloc:
   ```rust
   pub struct BrainState {
       // ... existing fields ...
       pub pending_intention: Option<IntentionKind>, // fixes SunbeamNap StretchWake loop!
       pub telegraph_s: f32,                         // pre-move orient/rise countdown
       pub target_x: f32,
       pub target_y: f32,
       pub last_completed: [Option<IntentionKind>; 3],
       pub cooldown_s: [f32; 13],                    // per-intention refractory timer
       pub anchor_last_visit_s: [f32; 9],            // novelty/memory per room spot
       pub boredom: f32,                             // 0..1 rises while stationary/repeating
       pub scratch_need: f32,                        // 0..1 rises over time, resets on ScratchPost
       pub heading_rad: f32,                         // continuous yaw (kills 1-bit facing_right snap)
       pub cur_speed: f32,                           // eased acceleration/deceleration
       pub stubborn_timer_s: f32,
   }
   ```
   *(If wire schema must stay backward-compatible in Phase 1, keep `boredom` and `scratch_need` inside `BrainState` first, then promote to `DrivesSnapshot` on the next `CAT0` save version bump.)*

### 3.2 `brain.rs` — Exact Fixes to Utility AI, Loops, Telegraphing & Will

1. **Fix `SunbeamNap` 35× loop (`brain.rs:500-515`)**:
   - Store `self.pending_intention = Some(chosen)` when entering `ritual_phase = 3` (`StretchWake`).
   - When `StretchWake` finishes (`788-791`), transition directly to `self.pending_intention.take()` instead of re-running `select_intention` into `SunbeamNap` again!
   - Also apply the sleep-stickiness bonus consistently to **both** `Sleep` and `SunbeamNap` when `sleep_stage != Awake`, gated by a real `nap_rest_min_s` (`180–600 s` micro-catnap instead of `17 s` blink-nap!).
2. **Fix `WindowWatch` / `BegAtBowl` / `SeekPlayer` infinite locks**:
   - `score_window_watch` (`1553`): remove `.max(0.25)` floor; use `ambient_activity = 0.08 + 0.62 * sunbeam_warmth + 0.25 * crepuscular` (at 21:30 night without birds/sun, score drops to **`0.12–0.24`**, not `0.66`!).
   - Give `step_window_watch` a **finite bout duration** (`35–95 s` sampled via `rng`, extended only on bird chatter events) that sets `frame.completed = true`.
   - Give `step_beg_at_bowl` a **multi-beat impatience cycle** (`sit at bowl 10 s → walk toward player & stare/meow 8 s → return to bowl`), exiting to `Patrol`/`ScratchPost` after 2 unanswered cycles (`cooldown = 90 s`).
   - Give `step_seek_player` a **finite bout** (`20–55 s` unless actively petted) and walk to `(pointer_x, pointer_y)` clamped to room bounds minus `0.09` standoff (not just 3 hardcoded anchors).
3. **Add Refractory Cooldowns + Drive Depletion (kills 75× `ScratchPost` & 52× `Patrol`)**:
   - On `frame.completed`, stamp `self.cooldown_s[done as usize]` and push into `last_completed`:
     - `Eat`: `cooldown = 240 s` (when `hunger < 0.65`) — kills double-meal fragmentation!
     - `Drink`: `cooldown = 180 s` (when `thirst < 0.65`).
     - `ScratchPost`: `scratch_need = 0.0`, `cooldown = 210 s` — drops 75× spam to **1–2 authentic sessions/hour**!
     - `Groom`: `cooldown = 120 s`.
     - `Zoomies`: `cooldown = 300 s`.
     - `SunbeamNap` / `Sleep`: `cooldown = 120 s` (when woken by restlessness/novelty).
     - `Patrol` / `WindowWatch`: `cooldown = 45 s` (soft penalty `× 0.35`, decaying linearly).
   - Inside `select_intention`, multiply any intention in `last_completed` by `0.55` (most recent) / `0.78` (2nd) / `0.90` (3rd), and remove the permanent `0.04` hysteresis floor (decay smoothly to `0.0`!).
4. **Move ALL Quirk Bonuses *Inside* Multiplicative/Gated Curves**:
   - Never add flat bonuses *after* `presence = 0.10`, `sleep_pressure == 0`, or `sunbeam_warmth <= 0.22` (`1507`, `1568`, `1615`). Gate quirk bonuses by `urgency * presence` (e.g., `SeekPlayer` strictly `0.0` when `!user_present && social_need < 0.70`).
5. **Rebalance Spontaneous Initiative + Drive Rates (for live-play pacing!)**:
   - Raise **spontaneous session-scale** novelty/play pacing so a player watching for **3–5 minutes** actually witnesses a living cat (without breaking 24 h realism):
     - Add `boredom` (`+0.008/s` while idle/same anchor, `+0.004/s` during `WindowWatch`, resets `-0.6` on `PlayStalk`/`Zoomies`/`Patrol` to a *new* anchor).
     - `score_patrol`: boost by `boredom` (`0.25 + 0.65 * boredom`), drop `* 0.72` cap, **exclude `self.anchor`**, and weight anchors by `anchor_last_visit_s` (and **include `TidyCorner`**!).
     - `score_zoomies`: fire spontaneously when `predatory_energy > 0.52` **OR** `boredom > 0.78 && sleep_pressure < 0.55` (with breed impulsiveness gate!). Drop post-zoomies directly into `PostZoomPant` (`2.0 s`) + `Groom` or `WindowWatch`. Randomize `3–6` non-repeating waypoints (reverse directions allowed!) and **remove `BatToy` on arrival (`989-993`)**.
     - `score_play_stalk`: if `!toy_active`, switch to rare **"greebles / dust-mote stalk"** (`≤ 0.22` probability only when `boredom > 0.70`), targeting a random floor patch with `ExploreSniffHigh`/`BatToy` NOT saying `"feather wand"`!
     - `score_eat` (`1519`): shift hunger midpoint from `0.40` → **`0.52`** (`k = 11.0`) so adopted `hunger = 0.35` scores **`0.13`** (not `0.534`!) — fixes BSH eating at launch!
     - `physiology.rs` pacing: either accelerate awake `predatory_energy`/`grooming_need`/`social_need` rates **~3–4×** during live foreground play OR add a **session circadian burst / micro-mood oscillation** (Ornstein-Uhlenbeck drift, `τ ≈ 120 s`) so `Groom`, `Drink`, `Patrol`, `ScratchPost`, and `Zoomies` all naturally occur within a 10–15 min viewing session.
     - Shorten `Sleep` catnap threshold: allow **light catnap exit** (`15–35 min` real-time or `8–15 min` afternoon nap, **plus** wake from `LightNrem` on `toy_active && toy_speed > 0.15` or treat/food serve!). Keep `DeepRem` harder to wake.
6. **Add Mandatory Pre-Move Telegraph Phase (0.45–1.35 s before moving!)**:
   - In `enter_intention(intention)`:
     - Save `self.target_x, self.target_y = anchor_position(...)`.
     - **If `dist > 0.06`**: enter `ritual_phase = 0` (`Telegraph`):
       - Set `self.telegraph_s = 0.45` (if `Stand`), `0.85` (if `Sit`/`Loaf`), `1.20` (if `CurledBall`/`SideSprawl`/`BellyUp`), `0.90` (if `PlayStalk` → `ButtWiggle`).
       - Set `action = if posture == Stand { OrientLook } else { StandRise }`, `vx = vy = 0.0`.
       - Expose `look_target_x/y = (target_x, target_y)` so eyes snap first (`+0 ms`), ears rotate (`+50 ms`), head turns (`+100 ms`), body rises (`+350 ms`), **THEN** `ritual_phase = 1` begins eased `move_toward`!
   - Replace `move_toward` flat velocity with smooth `cur_speed` ease-in (`accel = 0.35/s²`), arrival ease-out (`dist < 0.14`), continuous `heading_rad` turn-rate (`2.8 rad/s`, `facing_right` derived with hysteresis `±0.15 rad`), and **`25%` chance during `Patrol` of a mid-walk `1.2–2.4 s` stop-and-sniff pause**.
7. **Add Stubborn Feline Will & Mood-Gated Refusal (`check_tier1_interrupt`)**:
   - Compute `compliance = f(drive_urgency, trust, agreeableness, dominance, sleep_stage, overstim_stage)`:
     - `slow_blink_received`: if `sleep_pressure > 0.55 || agreeableness < 0.55 || trust < 0.45` → **70% chance** to play `ActionClip::SlowBlinkReturn` **in place** without standing up!
     - `food_just_served`: if `hunger < 0.18 && food_kind != Treat` → **sniff/ear-twitch & stay put** (`StubbornIgnore` + `status_line = "Glances at the bowl, still full right now."`). Never drop `pending.food_just_served` during `Retreat` — stash it as `self.heard_food_at_s` and inspect the bowl **after** cooling off!
     - `toy_active`: require `overstim_stage < 3 && (predatory_energy > 0.25 || toy_speed > 0.20)` — tired/shy cats may just watch the toy with eyes + ear swivels from their cushion before committing!
     - `FountainSnob` (`710-715`): when `!fountain_active && thirst < 0.72`, `50%` chance to tap water, glare at bowl, emit `MeowDemand`, and refuse to drink until fountain is refreshed or thirst gets urgent.
8. **Fix Misc Bugs**:
   - `brain.rs:1851`: pass `(self.x, self.y)` to `choose_retreat_anchor` instead of `(0.50, 0.68)`.
   - `brain.rs:367`: emit `ActionClip::StartleRecoil` on `startle_hit` (reserve `GentlePawPush` for `overstim_hit`); raise `trust` startle bypass threshold to `0.95` modulated by `neuroticism`.
   - `brain.rs:130`: `BrainState::new_at` starts at `ritual_phase = 0` (`Stand`, `OrientLook`) rather than mid-sniff `ritual_phase = 1`.
   - `brain.rs:166-181`: skip double `maybe_replan_live` call on the same tick.
   - `brain.rs:754-794`: during `SunbeamNap` phase 2, if `distance(pos, input.sunbeam_pos) > 0.12`, trigger `SunbeamShuffle` creep toward the moving sun patch!
   - `brain.rs:1728-1739`: include `disengage_timer_s > 0.0` in `intention_invalid` for `SeekPlayer`.
   - `brain.rs:1196-1281`: add gender-neutral / configurable pronouns + telegraphing, refusal, boredom, and greeble status lines.

---

## 4. Concrete JS Fix Spec (`build_v3_studio_card.py`)

1. **Fix `BREED_DEFS` → Rust Core Archetype Mapping (`lines 56-147`)**:
   - `01_ragdoll` → `core: 7` (`BritishShorthair` calm plush) or add dedicated Ragdoll profile; `02_bsh_blue_white` → `core: 7`; `03_blh_cream_white` → `core: 7`; `04_ginger_tabby` → `core: 0`; `05_persian_oddeye` → `core: 7` (or `5` calm); `06_golden_tabby` → `core: 0` or `1`; `07_tuxedo_longhair` → `core: 2` (`Tuxedo`); `08_silver_chinchilla` → `core: 5` (`RussianBlue` silver); `09_seal_himalayan` → `core: 6` (`Siamese` colorpoint).
   - Seed `cat_init` with `Date.now() & 0xffffffff` (not constant `4242`, `line 1217`) unless a deterministic debug flag is set.
2. **Make Rust WASM the Single Source of Truth (delete `wanderCountdown` at `889, 1580-1590`)**:
   - Map `snap.cat.anchor` (`RoomAnchorId`) + normalized `(snap.cat.x, snap.cat.y)` into open studio circle coords `(worldX, worldZ)` (`x -> (x-0.5)*2.0`, `y -> (y-0.65)*2.0`, clamped to `r <= 1.22`), with moving `sunbeam` mesh (`667`) driven directly by `snap.time.sunbeam_x/y/w/h/warmth`!
   - Drive locomotion & animation directly from `snap.cat.intention`, `snap.cat.posture`, `snap.cat.action`, `snap.cat.sleep_stage`, `snap.cat.telegraph_remaining_s`:
     - When `telegraph_remaining_s > 0`: **STOP moving**; snap `Eye_L/R` → swivel `Ear_L/R` → rotate `Head/Neck2` toward `(snap.cat.look_target_x, snap.cat.look_target_y)` → trigger stand/crouch transition → **then** walk!
     - On `StubbornIgnore` / `SlowBlinkReturn`: display `snap.recap.status_line` in toast + mood badge, execute ear flick or slow-blink in place, **do NOT force movement**.
     - Display `snap.recap.status_line` directly in `#mood-badge` (`1511-1520`) instead of 8 hardcoded strings.
3. **Wire All User Interactions Faithfully**:
   - `doFeed()` (`984`): pass `0` (`Wet`) to match `"Served fresh wet salmon"`, OR offer Wet/Dry/Treat toggle; keep bowl visible until `snap.cat.intention !== "Eat"` (delete hardcoded `eatDrinkTimer = 5.0` at `1642`).
   - `doPet(hitPt)` (`1000-1013`): raycast/height-map `hitPt` into real `PetZone` (`1=Chin, 2=Cheek, 3=Forehead, 4=Back, 5=TailBase, 6=Belly, 7=Paws`), do NOT spam `cat_slow_blink()` on every click, release `pettingActive` cleanly, and react to `snap.cat.overstim_stage` (`>= 4` tail thump, `6` paw push + retreat!).
   - `pointermove` (`1129-1132`): throttled (`10 Hz`) `wasm.cat_set_pointer(xNorm, yNorm, speed, pettingActive ? 1 : 0, zone)` so WASM never thinks an active user is AFK; decay `mouseNdc` gaze interest after `4.0 s` without pointer motion and hand gaze back to `snap.cat.gaze_x/y` + ambient fixation targets.
   - Floor click (`1149-1162`): route through a WASM call-over cue (`cat_call_to(x, y)`) that checks cat mood/sleep/stubbornness (`50–85%` compliance awake, ignores when deeply asleep or annoyed with an ear flick!).
   - `doPoseCycle` (`1030-1043`): notify WASM or clearly pause WASM motion and reset button text when `manualPoseTimer` expires.
   - Toy (`1571-1579`): replace deterministic Lissajous oval with erratic start-stop prey bursts (dart → stop/wiggle → skitter), pass real `(toy_x, toy_y, toy_speed)` to `wasm.cat_set_toy`, and drive stalk/butt-wiggle/pounce/fatigue from `snap.cat.action`.
   - `animate()` (`1741-1744`): accumulate wall-clock `dt` (up to `0.25 s` passed to `wasm.cat_tick`) on software WebGL so simulation runs at **`1.0×`** wall clock instead of `~0.45×`.
   - `createCspSafeCatBrain()` (`817-854`): fix `"Trill"` → `"TrillGreet"` and implement a minimal autonomous idle/sit/groom/nap/wander state machine so CSP-restricted environments don't degrade into a wooden statue.

---

## 5. Verification Acceptance Criteria (Test Before Shipping)

1. **Zero paralysis & zero spam (headless Rust 30-min soak across all 8 breeds × 4 hours):**
   - No single intention exceeds **`55%`** of awake time (`WindowWatch` < `30%` at `21:30`).
   - Zero `SunbeamNap` / `ScratchPost` / `Patrol` / `Eat` back-to-back re-entry spikes (`ScratchPost <= 4/hr`, `Eat <= 3/hr`, `SunbeamNap` bout median `>= 180 s`).
   - All 6 signature behaviors (`Patrol`, `Groom`, `WindowWatch`, `ScratchPost`, `Drink`, `PlayStalk` or `Zoomies`) fire at least once in a **15-min** high-energy/curious demo window, and **`≥ 4` distinct anchors** (including `TidyCorner` & `CardboardBox`) are visited.
2. **Visible will & intention-before-motion:**
   - Assert `telegraph_remaining_s > 0` with `vx == 0 && vy == 0` for `≥ 0.35 s` on every non-startle transition from rest to travel, while `look_target_x/y` points at the destination.
   - Assert `food_just_served` at `hunger == 0.05` (non-treat) or `slow_blink` while drowsy triggers `StubbornIgnore` / `SlowBlinkReturn` without walking.
   - Assert `PlayStalk` with `toy_active == false` never emits `"feather wand"` status copy.
3. **Studio parity:**
   - `build_v3_studio_card.py` emits **zero** `wanderCountdown` overrides, sends `cat_serve_food(0)` for wet salmon, maps all 9 cats to distinct matching `core` archetypes, and reflects `snap.recap.status_line` verbatim in `#mood-badge`.
