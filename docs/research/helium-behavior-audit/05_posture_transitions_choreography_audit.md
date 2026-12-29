# 05 — Posture Transitions & Choreography Audit (`Stand / Sit / Loaf / Sleep / Stretch / Eat / Purr`)

- **Owner:** `@he20-transitions-posture` (Read/Watch ONLY — `<REPO_ROOT>` untouched)
- **Date:** 2026-12-29
- **Primary Evidence (`HIGH` unless flagged `MED`/`GUESS`):**
  - Exported GLB forward-kinematics + 45,228-vertex skinning measurement on `scratch/cat_3d_build/v3_cat_studio/cat_v3_studio_web.glb` (36 bones, 9 clips, pure Python `gltf` parser).
  - Source audits: `03_morphs_rig_and_breed_gaits.py` (L414–L1209), `build_v3_studio_card.py` (L56–L148, L680–L706, L863–L1195, L1511–L1702), `crates/cat-desktop/src/skeleton.rs` (L1–L242), `crates/cat-desktop/src/game.rs` (L1–L561), `crates/cat-desktop/src/assets.rs` (L1–L250), `crates/cat-core/src/types.rs` (L256–L310), `crates/cat-core/src/brain.rs` (L600–L1200).
  - Real-cat video frames watched natively via `view_file`: `cat_sleeping_micro.webm` (`00:00–03:01`, Kitten Academy compilation) and `cat_grooming.webm` (`00:00–01:18`, domestic tabby seated grooming).
- **Evidence Gap (flagged honestly):** Neither video contains an adult horizontal **waking stretch bow (`StretchBow`)** or a full **3-circle nesting turn**; those specific clip specs are derived from feline anatomy + `brain.rs` + standard animation timing and labeled `MED`. All v3 bone/vertex clip defects and `cat-desktop`/`cat-core` code defects are `HIGH`.

---

## 1. Real-Cat Posture Transition Observations (Timestamped Video Proof)

### A. `cat_sleeping_micro.webm` (`HIGH`)
| Timestamp | Observed Real-Cat Sequence | Biomechanical Rule Violated by Current Build |
| :--- | :--- | :--- |
| `00:08–00:11` | Adult calico looks up licking nose, weight balanced on locked front legs + haunches, then lowers neck smoothly to food (hind legs stay planted). | v3 drops straight into `Eat_Drink` with a `4 Hz`-style bob (`1.33 Hz` `sin(t*4)`) and no sniff/neck-lower beat. |
| `00:12–00:18` | Adult lifts head while shifting torso slightly back, glances right (`00:14`), pivots head back to bowl (`00:15`), re-lowers nose straight down while front paws stay anchored. | Head pitch & gaze are completely decoupled from shoulder/torso shift in v3 (`Eat_Drink` hard-locks gaze off on frame 0). |
| `00:19–00:28` | Kitten **exits eating**: slides right front paw back (`00:20`), pivots hind feet ~90° left away from bowl (`00:21–00:22`), **pauses upright standing** (`00:23–00:25`), then starts walking (`00:26–00:28`). | v3 & `game.rs` snap straight from `Eat_Drink` into `Turn_Step`/`Walk` (`0.22–0.34 s`), clipping paws `-10.5 mm` underground. |
| `02:17–02:21` | Foreground orange-white kitten **wakes from supine sprawl**: opens eyes & lifts head FIRST (`02:19`), rolls shoulders prone while torso follows (`02:20–02:21`). | v3 has zero roll-prone beat; `Flop_Melt -> Idle` just linearly raises the whole body symmetrically. |
| `02:22–02:30` | Kitten tucks hind legs underneath, rises through crouched stand (`02:22–02:25`, tail lifts low for counterbalance), steps forward, **turns ~160–180° counterclockwise** inspecting the landing spot (`02:28–02:30`). | Zero pre-sleep circle/scan before lying down; `brain.rs:770` kneads while standing upright then teleports to sleep. |
| `02:31–02:36` | **Lying-down chain**: plants both forepaws (`02:31`), drops chest/sternum into compact crouch (`02:32`), **tucks left forepaw inward under chest** (`02:33–02:34`), lowers chin slowly to blanket (`02:35–02:36`), squints → shuts eyes (`02:36`), settles ~2–4 mm. | Zero sternum-drop, zero paw-tuck-under-chest, zero chin drop; v3 `Flop_Melt` hovers belly `35.2 mm` and chin `153.3 mm` in midair. |

### B. `cat_grooming.webm` (`HIGH`)
| Timestamp | Observed Real-Cat Sequence | Biomechanical Rule Violated by Current Build |
| :--- | :--- | :--- |
| `00:00–00:08` | Seated cat has **hind legs folded flush**, **tail wrapped forward around right haunch**, both front paws planted bearing torso load; head pitches into chest. | v3 `Sit_Loaf` floats front paws **`81.6–88.7 mm` off the floor** and keeps tail stiffly behind (`+38.5 mm` min Y). |
| `00:08–00:17` | **Seated tripod transfer**: shifts weight onto planted left foreleg + haunches, lifts right forepaw vertically to radial wrist lick (`00:09–00:10`), rolls head INTO paw wipe (`00:12–00:15`). | v3 has zero weight-shift tripod logic and no seated-to-groom transition. |
| `00:31–00:34` | Right paw plants cleanly back on mat (`00:31`), spine straightens upright, head snaps ~90° left into alert vigilance freeze (`00:32–00:34`), tail stays wrapped. | v3 cannot preserve grounded posture during head snaps or interrupts. |
| `00:54–00:56` | **Set-down load redistribution**: right paw lands beside left (`00:54–00:55`), elbow locks straight, chest rises subtly (`00:55–00:56`) to share load symmetrically across both forelegs. | Zero foreleg loading/unloading curve during any posture change. |
| `00:57–01:18` | **Sit → Flank-Groom C-curve**: both planted forepaws stay anchored as struts (`left foreleg` locked vertically under chest) while chest lifts and spine bends sharply right around pelvis (`≥ 3` floor contacts maintained continuously). | Linear bone crossfading never preserves planted anchors during spine/pelvis bends. |

---

## 2. Smoking-Gun Defects in Current Static Clips (`HIGH`, Exact GLB Measurements)

Measured directly on `cat_v3_studio_web.glb` (glTF Y-up, floor `y = 0 mm`). Limb limits: Front `L1=71.8 mm`, `L2=88.2 mm`, `max_reach=159.4 mm`; Hind `L1=86.0 mm`, `L2=64.3 mm`, `max_reach=149.7 mm`.

### 2.1 Single-Clip Grounding & Anatomy Snapshot (`ph = 0.0`)
| Clip (`dur`) | `Pelvis y` | `Chest y` | `UpperArm L / R y` | `Nose y` | `belly_min` | `chest_min` | `FL / FR paw_min` | `BL / BR paw_min` | `tail_min` | Diagnosis |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `Idle_LookAround` (`6.0 s`) | `238.0` | `238.0` | `188.0 / 188.0` | `326.2` | `+104.2` | `+96.0` | `+1.3 / +3.6` | `0.0 / +3.0` | `+267.3` | Grounded baseline |
| **`Sit_Loaf`** (`4.0 s`) | `137.0` | **`288.1`** | **`273.4 / 278.3`** | **`410.4`** | `+93.4` | **`+176.2`** | **`+81.6 / +88.7`** | `+0.4 / +3.4` | `+38.5` | **CRITICAL: floating front paws** |
| **`Flop_Melt`** (`4.0 s`) | `117.0` | `129.6` | `94.9 / 104.9` | **`171.6`** | **`+35.2`** | **`+43.3`** | `+4.9 / +4.9` | `+3.7 / +5.5` | `+75.0` | **CRITICAL: hovering sphinx, not flop/sleep** |
| **`Eat_Drink`** (`3.0 s`) | `214.0` | `162.7` | `112.2 / 109.3` | **`90.2`** | `+71.6` | `+73.7` | `+3.2 / +4.6` | `-0.1 / +3.4` | `+243.1` | **Nose hovers ~54 mm over food/water** |
| `Happy_Purr` (`4.0 s`) | `234.0` | `230.9` | `180.3 / 179.9` | `326.5` | `+102.2` | `+94.1` | `+0.8 / +3.1` | `-0.2 / +2.9` | `+262.0` | Stand-locked only; zero crouch/knead/lean |
| `Walk_Plush` (`1.4 s`) | `226.1–228.0` | — | — | — | `+81.5–97.4` | `+87.2–91.8` | `+0.5..+16.3` | `-0.8..+17.9` | `+243.6` | Reverse phase order (see peer #123) |
| `Turn_Step` (`0.8 s`) | `227.0` | — | — | — | `+96.9–100.5` | `+93.3–94.5` | `+0.8..+24.5` | `-0.5..+23.3` | `+247.1` | In-place linear paws skate under yaw spin |

### 2.2 Per-Clip Defect List
| Severity | Location | Defect |
| :--- | :--- | :--- |
| **P0** | `03_morphs_rig_and_breed_gaits.py:1023-1050` | **`Sit_Loaf` floats both front paws 8.2–8.9 cm in midair ("begging T-Rex").** `Pelvis` drops `-105 mm` and pitches `+32°` (`Spine1 +10°`, `Spine2 +4°`, `Chest -14°` → net `+32°`), hoisting `Chest` to `288.1 mm` (`+50.1 mm` above standing!) and `UpperArm_L/R` to `273.4 / 278.3 mm` (`+85.4 / +90.3 mm`!). Requested `Paw_FL` target `(0.031, 0.034, 0.072)` is **`240.0 mm`** away vs `max_reach = 159.4 mm` → `solve_leg_ik` clamps straight out, dangling `Paw_FL` at `y = 114.3 mm` (`paw_min = +81.6 mm`, `FR = +88.7 mm`). Also **zero Loaf clip exists** despite the name `Sit_Loaf`. |
| **P0** | `03_morphs_rig_and_breed_gaits.py:1054-1080` | **`Flop_Melt` is a hovering sphinx, not a flop, curl, or chin-rest nap.** `belly_min = +35.2 mm`, `chest_min = +43.3 mm`, `head_min = +153.3 mm`, `Nose = 171.6 mm`, `Tail6 = 155.8 mm`, `Pelvis roll = -5°`. Zero floor contact for sternum/abdomen/chin, front paws shoved *forward* `-52 mm` instead of tucked under chest, tail pointing upward instead of wrapped flush (`y ≈ 18–25 mm`). |
| **P1** | `03_morphs_rig_and_breed_gaits.py:967-993`, `build_v3_studio_card.py:683-703,976` | **`Eat_Drink` hovers nose ~48–54 mm above bowl contents** (`Nose = 90.2 mm + 6 mm mat = 96.2 mm` vs `foodMound` top `41.8 mm`, `waterDisc` `42.0 mm`, bowl rim `50.0 mm`; in `game.rs`, `cat_pos.y = 11 mm` → `101.2 mm`). At Ragdoll `scale = 1.06`, `Nose z = 258 mm` overshoots the `230 mm` bowl standoff by `28 mm`. Bobs neck+head at `1.33 Hz` (`sin(t*4) / 3.0 s`) with no sniff, chew vs lap split, or paw brace shift. |
| **P1** | `03_morphs_rig_and_breed_gaits.py:488,511-530` | **Baked L/R shoulder/hip rest asymmetry propagates into sitting & lying.** `Shoulder_L y=-0.092` vs `Shoulder_R y=-0.096` (and skewed `paws_lm`). Produces **`4.9 mm`** shoulder height skew & **`7.1 mm`** paw hover skew in `Sit_Loaf`, and **`10.0 mm`** shoulder skew (`94.9 vs 104.9 mm`) / **`15.0 mm`** reach skew (`66.6 vs 81.6 mm`) in `Flop_Melt`. |
| **P1** | `03_morphs_rig_and_breed_gaits.py:997-1019` | **`Happy_Purr` is strictly a standing clip.** Hard-pins all 4 legs to `REST_ANKLE` with zero cheek-lean torso curve, zero paw-tread/knead, and no `Sit` / `Loaf` / `Sleep` purr variants. |
| **P1** | `build_v3_studio_card.py:1656-1657,1697-1701` | **Additive procedural blink over-rotates closed eyelids to `-141.6°`.** `appliedBlink = -1.18 rad (-67.6°)` has no posture guard and adds straight onto `Flop_Melt` (`-74°` → **`-141.6°`**), `Happy_Purr` (`-68.8°` → **`-136.4°`**), `Sit_Loaf` baked blink (`-68°` → **`-135.6°`**), and `Idle_LookAround` baked blink (`-68°` → **`-135.6°`**), driving the rigid upper cap straight through the eyeball/socket. |

---

## 3. Quantified Linear Crossfade & State-Machine Defects (`HIGH`)

### 3.1 Linear `t.lerp + q.slerp` Midpoint Defect Matrix (All 45,228 verts, `α = 0.5`)
Because `Pelvis` interpolates linearly while limb quaternions slerp along curved chords — with **zero foot-lock IK, zero floor clamp, and zero intermediate keyframes** — crossfading directly between postures drives paws **up to `-18.5 mm` underground** or levitates them **`+44.5 mm`**, while skating planted feet **`55–123 mm` horizontally** in `0.22–0.32 s`:

| Transition Pair (Fade `s`) | `FL` min @ `α=0.5` | `FR` min @ `α=0.5` | `BL` min @ `α=0.5` | `BR` min @ `α=0.5` | Verts `<0 / <-5 / <-10 / <-15 mm` | Max XZ Foot Drift (`mm`) | Max Vertical Slam (`mm/s`) |
| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| `Idle → Sit_Loaf` (`0.32 s`) | **`+41.8`** (float) | **`+46.6`** (float) | **`-17.2`** | `-6.8` | `57 / 32 / 15 / 2` | `BL 83.3` | `Chest +251`, `Tail -715` |
| `Sit_Loaf → Flop_Melt` (`0.30 s`) | `+27.4` | `+30.4` | `-0.4` | `+1.6` | `2 / 0 / 0 / 0` | `FL 84.5` | **`Head -720`, `Chest -443`, `FL -256`** |
| `Idle ↔ Flop_Melt` (`0.32 s`) | **`-15.5`** | **`-12.2`** | **`-18.5`** | `-8.1` | **`132 / 73 / 34 / 10`** | `BL 82.1` | `Head -383`, `Tail -601` |
| `Idle → Eat_Drink` (`0.34 s`) | **`-10.0`** | `-7.9` | `-2.7` | `-0.2` | `62 / 19 / 2 / 0` | `FL 16.5` | `Head -546` |
| `Sit_Loaf → Walk_Plush` (`0.22 s`) | **`+40.6`** (float) | `+43.5` | `-6.3` | **`-16.1`** | `54 / 37 / 27 / 5` | **`BR 103.1`** (`469 mm/s`) | `Tail +949` |
| `Flop_Melt → Walk_Plush` (`0.22 s`) | **`-12.5`** | `-6.3` | `-8.8` | `-7.5` | **`84 / 47 / 5 / 0`** | **`BR 122.6`** (`557 mm/s`) | `Tail +766` |
| `Eat_Drink → Walk_Plush` (`0.22 s`) | `-5.6` | **`-10.5`** | `-2.2` | `+5.3` | — | — | `Head +769` |
| `Sit_Loaf → Happy_Purr` (`0.22 s`) | **`+39.7`** (float) | **`+44.5`** (float) | **`-16.1`** | `-6.4` | — | — | `Tail +1016` |
| `Flop_Melt → Happy_Purr` (`0.22 s`) | **`-11.0`** | `-8.1` | **`-16.6`** | `-6.7` | — | — | `Tail +850` |

### 3.2 Runtime Choreography & Engine Bugs Across `brain.rs`, `game.rs`, `skeleton.rs` & Studio Card
| Severity | File:Line | Exact Defect |
| :--- | :--- | :--- |
| **P0** | `crates/cat-desktop/src/game.rs:118,219,385,393,481,488` | **Broken clip names vs v3 GLB:** `game.rs` requests `"Idle_Breathe"` and `"Walk"`; `cat_v3_studio_web.glb` exports `Idle_LookAround`, `Walk_Plush`, `Walk_Cobby`, `Walk_Brisk` (zero `"Idle_Breathe"`, zero `"Walk"`, and zero `.glb` files live in `zbr79/Cat`). Loading v3 GLB into `cat-desktop` silently renders bind-pose statue on idle/walk. |
| **P0** | `crates/cat-desktop/src/skeleton.rs:38-48` | **Mid-fade interrupt teleport snap:** If `transition_to(C)` fires while `A → B` is at `blend_alpha = 0.4`, `previous_clip` is overwritten with `B`, discarding `A` completely and teleporting all 36 bones to `B` on frame 1. |
| **P0** | `crates/cat-desktop/src/skeleton.rs:210-214` | **No one-shot clip support:** `sample_clip` wraps EVERY clip with `raw_time.rem_euclid(clip.duration)`. `SkeletonPlayer` cannot play non-looping transition clips (`SitDown`, `LieDown`, `StandUp`, `StretchWake`) without snapping back to frame 0. |
| **P0** | `build_v3_studio_card.py:948-998,1015-1028,1154-1161,1598-1614` & `game.rs:170-192,430-450` | **Zero wake/stand-up anticipation before turning or walking:** Pressing Turn/Feed/Water/Toy/floor-click clears `manualPoseTimer = 0` and on the **very next frame** spins `catGroup.rotation.y` at **`2.55–3.30 rad/s` (`146–189°/s`)** while fading straight from `Flop_Melt`/`Sit_Loaf` to `Turn_Step` (`0.18 s`) or `Walk` (`0.22 s`) — spinning a sleeping cat on its belly. |
| **P0** | `build_v3_studio_card.py:1000-1013` & `game.rs:194-207` | **Petting force-stands a sitting/sleeping cat:** `doPet()` / `pet_cat()` unconditionally crossfade into standing `Happy_Purr` (`0.20–0.22 s`), slamming `Sit_Loaf` front paws down `81.6–88.7 mm` and plunging `BL` `-16.6 mm` underground, then snapping to `Idle` when `purrTimer` expires. |
| **P1** | `build_v3_studio_card.py:1648-1650` & `game.rs:483-489` | **`PostureState` collapse:** Studio JS **ignores `snap.cat.posture` entirely** (forces `Idle_LookAround` whenever idle). `game.rs` collapses **all 10 `PostureState` variants** (`types.rs:259-271`) into 3 clips, dropping `Loaf` vs `Sit`, `CurledBall` vs `SideSprawl` vs `BellyUp`, `StretchBow`, `CrouchStalk`, `ScratchUpright`, and every `ActionClip`. |
| **P1** | `crates/cat-core/src/brain.rs:629,661,669,703,723,770-791,816-833,899,1026,1058,1138,1171` | **Instant 1-tick posture teleports inside `cat-core` itself:** (1) `step_sleep` kneads standing (`Stand`) then jumps straight to `CurledBall`/`SideSprawl`/`BellyUp` (no circle/sit/sphinx); (2) `choose_sleep_posture` flips `Loaf ↔ CurledBall ↔ SideSprawl ↔ BellyUp` mid-sleep with zero roll transition; (3) wake jumps straight from `BellyUp` to `StretchBow` (no roll-prone/push-up); (4) `step_eat` jumps `Stand → CrouchEat → Stand (PawBury) → Sit (GroomFace)`; (5) `step_drink` jumps `Stand → Sit (PawTapWater) → CrouchEat → Stand`; (6) `step_groom`/`window_watch`/`beg`/`seek_player`/`retreat` all snap `Stand ↔ Sit ↔ Loaf` with zero dwell transition. |
| **P1** | `build_v3_studio_card.py:1679` | **1-frame gaze snap on transition start:** `currentAnim !== "Eat_Drink" && currentAnim !== "Flop_Melt"` zeros procedural head+neck gaze (`±25.8°` yaw + `±18.3°` neck = **`±44°` max**) on frame 0 before crossfading begins, instead of damping by pose weight. |
| **P1** | `crates/cat-desktop/src/skeleton.rs:54-57` | **`prev_time` speed mismatch & un-eased alpha:** `prev_time` always advances at `1.0×` even when fading out of a `1.75×` walk, and `blend_alpha` is raw linear (mechanical constant-velocity start/stop jerk). |
| **P1** | `build_v3_studio_card.py:1612,1625,1643,1649` | **No gait-phase sync or stop settle-step:** `playAnim()` calls `next.reset()` (`L909`), discarding swing/stance phase on `Walk ↔ Idle`, `Walk ↔ Eat`, and breed-walk switches; zero settle-step when stopping mid-stride. |
| **P2** | `build_v3_studio_card.py:1030-1043,1580-1589` & `game.rs:215,482` | **UI pose state desync & silent timer snap:** `doPoseCycle()` never resets `poseIdx = 0` after `doPet`/`doFeed`/`doTurnAndWalk`/floor-click; `manualPoseTimer` expiry (`18–20 s`) silently snaps out of `Sit`/`Nap` straight into `Idle` or `Turn_Step`; zero breed-specific transition timing (`0.30–0.34 s` hardcoded for all 9 breeds). |

---

## 4. Complete Feline Posture Transition Graph (v4 Choreography Spec)

Harmonized with `cat-core` `PostureState` (all 10 variants) and peer `#126` (`Stand_Neutral`, `Sit_Upright`, `Loaf_Tucked`, `Nap_ChinRest`, `Eat_Sniff`/`BiteTilt`/`ChewElevated`, `Drink_LapJHook`, `LipLick_Reset`, `GroomFace_LickWipe`, `GroomFlank_Twist`, `Knead_Tread`, `StretchWake_Bow`, `ScratchPost_Stretch`).

**Rule #0 — Zero illegal crossfade edges:** No runtime may crossfade directly across unconnected posture hubs. All state changes route via **BFS shortest path** over the directed graph below.

```mermaid
flowchart LR
  Walk["Walk / Trot / Turn_Step"] <-->|"T_WalkStart / T_WalkSettle"| Stand["Stand_Neutral"]
  Stand -->|"T_StandToSit"| Sit["Sit_Upright"]
  Sit -->|"T_SitToStand"| Stand
  Sit <-->|"T_SitGroomEnter / Exit"| Groom["GroomFace / GroomFlank"]
  Sit -->|"T_SitToLoaf"| Loaf["Loaf_Tucked"]
  Loaf -->|"T_LoafToSit"| Sit
  Stand -->|"T_StandToSphinx"| Sphinx["Sphinx_Crouch (Nap_ChinRest)"]
  Sphinx -->|"T_SphinxToStand"| Stand
  Loaf <-->|"T_LoafToSphinx / T_SphinxToLoaf"| Sphinx
  Stand -->|"T_CircleNest -> Knead_Tread"| Sphinx
  Sphinx -->|"T_SphinxToCurl"| Curl["CurledBall"]
  Curl -->|"T_CurlToSphinx"| Sphinx
  Curl <-->|"T_CurlToSide / T_SideToCurl"| Side["SideSprawl"]
  Side <-->|"T_SideToBelly / T_BellyToSide"| Belly["BellyUp"]
  Sphinx -->|"T_SleepRiseToStand"| Stretch["StretchWake_Bow"]
  Stretch -->|"T_StretchToStand"| Stand
  Stand <-->|"T_StandToEat / T_EatToStand"| Eat["CrouchEat / Drink"]
  Sit -->|"T_SitToDrink"| Eat
  Stand <-->|"T_StandToStalk / T_StalkToStand"| Stalk["CrouchStalk"]
  Stand <-->|"T_StandToScratch / T_ScratchToStand"| Scratch["ScratchUpright"]
```

### 4.1 Complete Intermediate Transition Clip Inventory (24 One-Shot Clips, 30 fps)

Foot-contact lock legend: **`L`** = world-locked IK (`|ΔXZ| ≤ 2 mm`, `|ΔY| ≤ 1 mm`), **`P`** = sliding pivot allowed (`≤ 10 mm`), **`F`** = free airborne swing, **`C`** = broad body floor contact (`y ∈ [0, 3 mm]`).

| # | One-Shot Clip (`from → to`) | Dur (`frames`) | Key Beats & CoM Weight Transfer | Foot / Body Contact Lock | Interrupt Policy |
| ---: | :--- | ---: | :--- | :--- | :--- |
| 1 | `T_WalkStart` (`Stand → Walk_*`) | `0.34 s` (`10`) | `0–35%` head/ears orient + chest shifts `+18 mm` fwd & `-6 mm` down; `35–100%` unload first hind paw (lateral seq `LH→LF`) and enter Walk at matched `ph=0.05`. | `0–35%`: `FL:L FR:L BL:L BR:L`; `35–100%`: `BL:F` then `FL:F`, others `L` | Immediate cancel to `T_WalkSettle` |
| 2 | `T_WalkSettle` (`Walk_* → Stand`) | `0.38–0.50 s` (`11–15`) | Finish active swing foot cleanly to ground (phase-aware!), bring trailing paw level beside pair (`±8 mm`), soft `+6 mm` chest rebound + settle. | Swing foot completes arc→`L`; opposite pair `L` throughout | Hard-locked until ≥3 paws `L` |
| 3 | `T_StandToSit` (`Stand → Sit_Upright`) | `0.62 s` (`19`) | `0–30%` CoM shifts **back `+22 mm`** onto hocks, front paws step slightly closer (`-10 mm` X); `30–75%` **haunches drop vertically** (`Pelvis -105 mm`, pitch `+28°`) keeping chest **level/upright via spine counter-flex** so shoulders stay ≤`220 mm` (reachable by `159.4 mm` legs!); `75–100%` tail curls right around haunch, soft `-3 mm` sit settle. | `FL:L FR:L` entire clip! `BL:P→L BR:P→L` tuck forward along floor (`z` slides only while `y=0..8 mm` unloaded!), pelvis `C` at `75%+` | Soft-abortable `<45%` via reverse |
| 4 | `T_SitToStand` (`Sit_Upright → Stand`) | `0.52 s` (`16`) | `0–25%` slight forward nose/head bow (`-12°`), CoM rocks **onto planted forelegs**; `25–75%` **hind legs push pelvis upward & slightly back** while tail unwraps & rises; `75–100%` micro-weight balance on all 4 paws (`+4 mm` overshoot). | `FL:L FR:L` entire clip; `BL:L BR:L` plant-push (zero lift!) | Hard until `Pelvis > 190 mm` |
| 5 | `T_SitToLoaf` (`Sit_Upright → Loaf_Tucked`) | `0.95 s` (`29`) | `0–25%` slight forward lean, elbows bend out slightly, **chest lowers gently** (`115 → 35 mm`); `25–55%` **Left forepaw lifts `18 mm`**, wrist flexes `150–175°` (**tucks squarely under sternum**); `55–85%` weight settles on sternum+L forearm, **Right forepaw lifts & tucks symmetrically**; `85–100%` tail seals tight along flank (`y≈20 mm`), breathing settles. | `BL:L BR:L` + pelvis `C`; `0–25% FL/FR:L`; `25–55% FR:L FL:F→C`; `55–85% FL:C FR:F→C`; `85–100% Sternum:C` | Abortable → `T_LoafToSit` |
| 6 | `T_LoafToSit` (`Loaf_Tucked → Sit_Upright`) | `0.78 s` (`23`) | Reverse-staggered untuck: `0–30%` head lifts, chest rocks subtly left; `30–55%` **R forepaw untucks & plants**; `55–80%` **L forepaw untucks & plants** bearing load; `80–100%` elbows extend lifting chest into upright `Sit`. | `BL:L BR:L` + pelvis `C`; staggered `FR:F→L` then `FL:F→L` | Hard until both forepaws `L` |
| 7 | `T_StandToSphinx` (`Stand → Sphinx_Crouch`) | `0.72 s` (`22`) | `0–35%` simultaneous elbow+knee flexion ("elevator drop"), **sternum descends straight down** to `y=0..4 mm`; `35–75%` haunches tuck forward (`+45 mm`), front paws slide/plant forward (`-30 mm`); `75–100%` tail wraps low beside flank (`y≈20 mm`), optional chin drop to `Nap_ChinRest`. | `BL:L BR:L`; `FL:P→L FR:P→L`; `Sternum:C` at `70%+` | Abortable `<40%` |
| 8 | `T_SphinxToStand` (`Sphinx_Crouch → Stand`) | `0.62 s` (`19`) | `0–25%` head lifts, ears perk forward; `25–55%` **front legs extend lifting chest first** (classic feline rise!); `55–85%` hind legs push hips up; `85–100%` tail lifts into neutral carriage. | `FL:L FR:L BL:L BR:L` (zero sliding!) | Hard until `Chest > 180 mm` |
| 9 | `T_LoafToSphinx` (`Loaf_Tucked → Sphinx_Crouch`) | `0.58 s` (`17`) | Staggered forward slide-out of `R` then `L` tucked wrists onto flat pads while pelvis shifts softly `10 mm` back & chin lowers onto floor/paws. | `Sternum:C`, `BL/BR:L`, `FR/FL:F→L` | Soft |
| 10 | `T_SphinxToLoaf` (`Sphinx_Crouch → Loaf_Tucked`) | `0.64 s` (`19`) | Chest lifts `22 mm` briefly, `L` then `R` wrists curl `160–175°` under chest, chin lifts slightly to alert watch height. | `Sternum:C`, `BL/BR:L`, `FL/FR:F→C` | Soft |
| 11 | `T_CircleNest` (`Stand → PreSleep`, `MED`) | `1.80–2.80 s` (`54–84`) | 1–2 tight clockwise/CCW sniffing circles (`r ≈ 0.08–0.11 m`), head pitched `-25°` scanning floor, spine curved `C`-arc into turn, **1–3 discrete paw-plants per 90°** (replaces blind spin!). Ends into `Knead_Tread` (`1.0–2.6 s` on rug/armchair) → `T_StandToSphinx`. | At least `3` paws `L` at every frame; root rotates synced to stepping feet | Urgent interrupt → `Stand` |
| 12 | `T_SphinxToCurl` (`Sphinx → CurledBall`) | `1.05 s` (`32`) | `0–35%` pelvis rolls `35–48°` onto preferred flank (alternated via RNG seed); `35–75%` spine curves tightly `C`-shape (`+65°` cumulative yaw), **nose tucks near flank/hind paw**, front paws fold close to chin; `75–100%` **tail wraps flush across nose/haunch**, deep sigh exhale (`-3 mm` chest settle). | `Ribcage/Pelvis:C`, all 4 paws `C` (zero hover >3 mm, zero `<0 mm`!) | Urgent → `T_CurlToSphinx` |
| 13 | `T_CurlToSphinx` (`CurledBall → Sphinx`) | `0.78 s` (`23`) | `0–35%` eyes crack open, ears swivel, head uncurls first (`02:19` ref!); `35–75%` spine straightens, shoulder rolls prone (`02:20`); `75–100%` front paws plant squarely in sphinx brace. | `Pelvis:C→L`, `FL/FR:F→L` | Urgent speeds up `1.4×` |
| 14 | `T_CurlToSide` (`CurledBall → SideSprawl`) | `0.85 s` (`26`) | Spine uncoils gradually (`65° → 10°`), hind & fore legs slide lazily **outward along floor plane (`y = 6–12 mm`)**, shoulder drops flush onto side, head rests sideways on floor. | `Flank/Shoulder/Head:C`; paws slide strictly on `y ≥ 4 mm` | Soft |
| 15 | `T_SideToCurl` (`SideSprawl → CurledBall`) | `0.90 s` (`27`) | Reverse tuck: legs draw back in close to belly, head curls inward toward knees, tail sweeps up against nose. | `Flank/Pelvis:C` | Soft |
| 16 | `T_SideToBelly` (`SideSprawl → BellyUp`) | `0.92 s` (`28`) | Classic high-trust liquid twist: shoulders & ribcage roll **`+55°` toward supine** while pelvis rolls slightly delayed (`+35°`, corkscrew twist!), forepaws curl loosely over chest ("bunny paws"), chin tilts back, tail flattens loose. | `Spine/Scapula:C`; zero ribcage penetration | Soft |
| 17 | `T_BellyToSide` (`BellyUp → SideSprawl`) | `0.68 s` (`20`) | Head lifts/turns FIRST, shoulders lead corkscrew back to lateral side, pelvis catches up `120 ms` later, top paws drop flush. | `Spine:C`, zero airborne drop slam | Urgent speeds up `1.5×` |
| 18 | `T_SleepRiseToStretch` (`Sphinx → StretchWake_Bow`, `MED`) | `0.45 s` (`14`) | Head up → hind legs plant & push **hips high (`y≈235 mm`)** while **chest stays low (`y≈55 mm`)** and forepaws slide **`-110 mm` forward** ("play/wake bow"), toes splay. | `BL:L BR:L`; `FL:P→L FR:P→L` slide smoothly fwd | Abortable after peak |
| 19 | `T_StretchToStand` (`StretchWake_Bow → Stand`, `MED`) | `0.78 s` (`23`) | Hold low bow (`StretchWake_Bow` `1.8–2.4 s` w/ yawn & tail tip quiver) → `0–45%` **reverse arch / hump stretch** as forepaws pull back under shoulders & spine bows `+18°` upward; `45–100%` settle to `Stand_Neutral` (+ optional `0.4 s` head-shoulder shake!). | `BL:L BR:L`; `FL/FR:P→L` | Soft |
| 20 | `T_StandToEat` (`Stand → CrouchEat / Drink`) | `0.58 s` (`17`) | `0–40%` tiny half-step into calibrated bowl standoff (`nose_to_bowl_center = 0 mm`!), ears forward, slight `12°` elbow bend; `40–100%` **neck+head hinge down cleanly** so `nose_tip` reaches **`food_top + 12 mm`** (`y = 54 mm` sniff, then `44 mm` bite/lap) with `±15 mm` wider front paw brace. | `BL:L BR:L`; `FL:P→L FR:P→L` (step-in once then lock) | Immediate abort → `T_EatToStand` |
| 21 | `T_EatToStand` (`CrouchEat / Drink → Stand`) | `0.62 s` (`19`) | `0–45%` **head lifts FIRST** (`00:12, 00:20` ref!), quick `0.35 s` `LipLick_Reset` overlay; `45–80%` shoulders un-bend & right/left forepaw steps back `-18 mm` into neutral stand; `80–100%` **0.35 s upright pause** before `Turn_Step`/`Walk`! | `BL:L BR:L`; `FL/FR:L→P→L` | Hard until head `y > 200 mm` |
| 22 | `T_SitToDrink` (`Sit_Upright → CrouchEat/Drink`) | `0.48 s` (`14`) | From `PawTapWater`: planted paw sets down beside opposite forepaw, chest hinges forward & down smoothly over rim (`haunches` rise slightly off floor into squat-crouch!). | `FL:F→L FR:L`, `BL/BR:L` | Soft |
| 23 | `T_StandToStalk` / `T_StalkToStand` (`Stand ↔ CrouchStalk`) | `0.40 / 0.36 s` | Lower belly `65 mm` smoothly with scapulae protruding dorsally above spine, ears locked forward, tail straight horizontal low; exit rebounds smoothly onto straight legs. | All 4 `L` | Urgent → `Trot/Pounce` |
| 24 | `T_StandToScratch` / `T_ScratchToStand` (`Stand ↔ ScratchUpright`) | `0.50 / 0.52 s` | Approach → rear up shifting CoM back onto haunches → plant forepaws high on post (`+14°` spine stretch); exit drops forepaws cleanly onto floor before stepping away. | `BL:L BR:L` entire clip; `FL/FR:F→post` | Soft |

> **Petting Choreography Rule (`Happy_Purr` replacement):** Never force-stand a cat to purr! Map `doPet()` / `pet_cat()` to **posture-preserving additive purr layers + 4 variants**: `Purr_Stand` (head bunt + tail `?` curl + micro-tread), `Purr_Sit` (cheek lean + slow-blink squint + upright purr), `Purr_Loaf` (eyes shut + chin tilt into hand + slight paw flex), and `Purr_Sleep` (`CurledBall`/`SideSprawl` — subtle stretch/roll toward `BellyUp` if `trust > 0.72` + 26 Hz purr tremor, **stays lying down!**).

### 4.2 Shortest-Path Multi-Hop Routing Examples
| Triggered Scenario | Current Runtime Behavior (Broken) | New Graph-Routed Choreography | Total Time |
| :--- | :--- | :--- | ---: |
| **User clicks floor while cat is `BellyUp` sleeping** | `0.22 s` snap to `Walk` + `189°/s` belly spin (`-12.5 mm` floor clip, `123 mm` skate!) | `T_BellyToSide` → `T_CurlToSphinx` → `T_SphinxToStand` *(or `T_SleepRiseToStretch` + brief `0.8 s` bow if deep nap)* → `0.25 s` look-at-target pause → `Turn_Step` → `T_WalkStart` → `Walk_*` | `2.6–3.4 s` |
| **User presses `Feed` while cat is `Loaf_Tucked`** | `0.18 s` snap to `Turn_Step` spinning loaf at `146°/s` | `T_LoafToSit` → `T_SitToStand` → `0.25 s` head/ear orient → `Turn_Step` → `T_WalkStart` → `Walk_*` → `T_WalkSettle` → `T_StandToEat` (sniff `1.2 s` → eat!) | `2.1 s` rise + walk + `1.8 s` entry |
| **User clicks `Pose` (`Idle → Sit → Loaf → Nap → Idle`)** | `Idle → T-Rex Sit_Loaf → Hovering Flop_Melt → Idle` | `Stand` → `T_StandToSit` → `Sit_Upright` → `T_SitToLoaf` → `Loaf_Tucked` → `T_LoafToSphinx` → `T_SphinxToCurl` → `CurledBall` → `T_CurlToSphinx` → `T_SleepRiseToStretch` → `StretchWake_Bow` → `T_StretchToStand` → `Stand` | Exact biological arcs |
| **Cat wakes naturally after `SunbeamNap`** | `brain.rs:831` teleports `BellyUp → StretchBow` | `T_BellyToSide` → `T_CurlToSphinx` → `T_SleepRiseToStretch` → `StretchWake_Bow` (`2.2 s` + yawn) → `T_StretchToStand` → `Stand_Neutral` | `4.1 s` |
| **User pets cat while `CurledBall` sleeping** | `0.22 s` force-stand slamming paws `-16.6 mm` underground | Stays in `CurledBall` (`Purr_Sleep` overlay + `trust`-gated optional `T_CurlToSide` roll); zero standing up! | Immediate, `0 mm` pop |

---

## 5. Runtime Engine & Rig Upgrades Needed to Execute the Graph

1. **`SkeletonPlayer` v2 (`crates/cat-desktop/src/skeleton.rs`) + Studio JS `AnimGraph`:**
   - **Playback modes:** `enum ClipMode { Loop, OneShotHold, OneShotChain }`. Stop applying `.rem_euclid(duration)` to one-shot transition clips!
   - **2+ layer blend stack / inertialization (zero teleport on mid-fade interrupt):** Store active `(clip, time, weight, speed_scale)` snapshot OR spring-based **inertialized pose offsets** (`offset_t`, `offset_q` decaying with critical damping `τ = 0.08–0.14 s`) so `A → B → C` interrupts at `α=0.4` are **`C¹` smooth with zero bone teleport**!
   - **S-curve easing (not linear `α`):** Replace `blend_alpha` (`skeleton.rs:57`) with smootherstep `u³(u(6u − 15) + 10)` so weight transfers accelerate smoothly out of stillness and decelerate cleanly into contact.
   - **Match `prev_time` speed scale:** Advance exiting walk clips at their captured `prev_speed_scale`, never `1.0×` (`skeleton.rs:55`).
   - **Phase-locked gait handoff:** Store normalized foot-cycle phase `ph ∈ [0,1)` across `Walk_Plush ↔ Walk_Cobby ↔ Walk_Brisk` switches and `T_WalkStart` / `T_WalkSettle`.
   - **Clip-name parity & `PostureState` wiring:** Rename/export canonical v4 clip names matching `game.rs` AND make `build_v3_studio_card.py` drive posture from `snap.cat.posture` instead of forcing `Idle_LookAround`. Add missing `cat-core` transition states (or run transition router inside `cat-desktop` + studio JS listening to `PostureState` target changes — **keeping `brain.rs` clean & deterministic**!).
2. **Post-Blend Contact-Lock IK & Floor Clamp (Mandatory Safety Net):**
   - Run lightweight **2-bone analytical leg IK + foot-ground clamp** *after* animation blending whenever foot lock mask bit `== L`, pinning `paw_min_y = 0.0 ± 1.5 mm` and eliminating residual chord-shortening sink during *any* blend or interrupt.
   - Hard floor clamp on `Pelvis` / `Chest` / `Chin` (`y ≥ 0.0 mm`) during `Loaf`, `Sphinx`, `CurledBall`, `SideSprawl`, `BellyUp`.
3. **Posture-Masked Additive Overlays (`build_v3_studio_card.py:1654-1701`):**
   - Replace `if (currentAnim !== "Eat_Drink" && currentAnim !== "Flop_Melt")` with a smooth `gazeWeight ∈ [0,1]` scalar ramped at `6.0 / s` (`1.0` in `Stand`/`Sit`, `0.7` in `Loaf`, `0.25` in `Eat_Sniff`, `0.0` in `Sleep`/`Eat_Chew`).
   - **Clamp total eyelid rotation:** `finalLidX = clamp(clipLidX + appliedBlinkX, -1.32, 0.0)` (never exceeds `-75.6°`!) and suppress involuntary blinks whenever `clipLidX < -0.55 rad` (eyes already half-shut/sleeping!).
   - **Dynamic bowl-target head IK (`Eat_Drink`):** Compute `bowlRimWorld` & `foodSurfaceWorld` so every breed (scale `0.93–1.06`) puts `nose_tip` at exact `surface_y + 10 mm` (`±3 mm`), fixing the `54 mm` hover & `28 mm` Ragdoll overshoot!
4. **Strict `Sit_Upright` Geometry Fix (`03_morphs_rig_and_breed_gaits.py`):**
   - **Zero net shoulder rise above `max_reach`!** Lower `Pelvis` `-105 mm` with `+26°` pitch, then distribute counter-flex across `Spine1 (-8°)`, `Spine2 (-10°)`, `Chest (-14°)` (**net Chest `-6°` vs `+32°`!**) so `UpperArm_L/R` stays at **`y ≈ 182–192 mm`** — distance to planted `Paw_FL/FR` (`y=34 mm`) is `148–158 mm ≤ 159.4 mm`! **Both front paws rest flat on `y = 0 mm`!** Also symmetrize `Shoulder_L/R` (`y = -0.094` exact!) and `paws_lm` X/Y before rebuilding clips.
5. **9-Breed Transition Timing & Choreography Multipliers (`build_v3_studio_card.py`):**
   *(Values are `MED` ethology/animation tuning multipliers applied to Table 4.1 durations.)*

| Breed | Transition Speed (`dur ×`) | `T_CircleNest` Turns | Wake `StretchBow` Prob. | Preferred Sleep Target | Rise/Drop Character |
| :--- | ---: | :---: | :---: | :--- | :--- |
| `01_ragdoll` (Large plush) | **`1.22×`** (heavy, unhurried) | `2` | `85%` | `BellyUp` / `SideSprawl` | Slow limp melt, delayed pelvis |
| `02_bsh_blue_white` (Cobby) | **`1.18×`** (deliberate, compact) | `1` | `70%` | `Loaf_Tucked` / `CurledBall` | Firm compact vertical drop |
| `03_blh_cream_white` (Fluffy round) | `1.15×` | `2` | `75%` | `CurledBall` / `Loaf_Tucked` | Soft plush settle bounce |
| `04_ginger_tabby` (Athletic) | **`0.84×`** (snappy, agile) | `1` | `90%` | `SideSprawl` / `Sphinx` | Crisp athletic spring push |
| `05_persian_oddeye` (Doll-face) | **`1.25×`** (regal, slowest) | `2` | `60%` | `CurledBall` / `Loaf_Tucked` | Heavy pillowy settle |
| `06_golden_tabby` (Fluffy doll) | `1.12×` | `2` | `72%` | `CurledBall` / `SideSprawl` | Gentle cushioned tuck |
| `07_tuxedo_longhair` (Lithe) | **`0.90×`** (poised, fluid) | `1` | `88%` | `Sphinx` / `SideSprawl` | Smooth fluid spine wave |
| `08_silver_chinchilla` (Dainty) | `1.04×` | `2` | `68%` | `Loaf_Tucked` / `CurledBall` | Quiet careful paw placement |
| `09_seal_himalayan` (Compact plush) | `1.18×` | `2` | `72%` | `CurledBall` / `BellyUp` | Calm slow chin drop |

6. **Estimated GLB Asset Cost (`GUESS` pending export):**
   - Current v3 exports 9 clips inside `5.49 MB` (`web_glb_bytes`, mostly mesh+morphs; animation tracks are minor). Adding 24 compact 10–32-frame one-shot clips (36–45 bones, quantized + `export_optimize_animation_size=True`) adds roughly **`+220–450 KB` raw (`+70–140 KB` gzip)** — negligible next to textures/geometry.

---

## 6. Interrupt / Preemption Matrix

| Active Clip | User Clicks `Pet` | User Clicks Floor / `Turn` | User Presses `Feed`/`Water` | Sudden Startle / Noise |
| :--- | :--- | :--- | :--- | :--- |
| `CurledBall / Side / Belly` | Stay down → `Purr_Sleep` (no stand!) | `T_CurlToSphinx` → `T_SphinxToStand` → walk (`1.3×` brisk) | Wake → `T_SleepRiseToStretch` (`0.6×` brief if hungry) → walk | `1.6×` rapid `RollProne → Sphinx_Alert` freeze (`0.6 s`) |
| `Loaf_Tucked` | Stay down → `Purr_Loaf` (ear flick + chin tilt) | `T_LoafToSit` → `T_SitToStand` → walk | Same, eager ear-cup forward | `T_LoafToSphinx` → `Stand` quick hop |
| `Sit_Upright` | Stay down → `Purr_Sit` (cheek lean) | `T_SitToStand` → `Turn_Step` → walk | Same | `T_SitToStand` (`0.38 s`) |
| `Eat_Drink` | Ignore while chewing (head glance + ear flick!), or soft `Purr_Stand` post-swallow | Finish bite (`0.3 s`) → `T_EatToStand` (head lift + step back) → walk | Keep eating / swap bowl after `T_EatToStand` | Instant head-lift vigilance freeze (paws planted!) |
| Mid-transition (`T_*`) | Queue `Purr_*` for target posture when transition finishes | Soft-abort if `<40%` (reverse), else finish current beat then route via BFS | Same | Finish to nearest safe ≥3-paw contact pose, never snap |

---

## 7. Prioritized Rollout & Automated Geometric Pass Criteria

| Phase | Scope | Key Automated Gate Assertions (run on exported GLB + state-machine sweep) |
| :--- | :--- | :--- |
| **P0 (Eliminates Broken Visuals)** | Symmetrize `Shoulder_L/R` & `paws_lm`; rebuild `Sit_Upright` (front paws grounded!), `Loaf_Tucked` (true tucked wrists), `Sphinx_Crouch`/`Nap_ChinRest` (sternum `y=0..3 mm`, chin rest); fix `game.rs` clip names; upgrade `SkeletonPlayer` (`OneShot`, smootherstep, inertialize, `prev_speed_scale`); clamp eyelid (`≥ -75.6°`) & ramp `gazeWeight`; stop spinning sleeping cats (`Turn_Step` gated on `posture == Stand`). | `Sit_Upright` `FL/FR paw_min ∈ [0, +4] mm`; `Loaf_Tucked` `sternum_min ∈ [0, +4] mm`; `Nap_ChinRest` `head_min ≤ +20 mm`; `0` eyelid sums `< -76°`; `0` bind-pose missing-clip lookups; `0` root yaw spin while `posture ∈ {Loaf, Curl, Side, Belly}`. |
| **P1 (Real Feline Weight & Graph)** | Export core transitions (`T_WalkStart`, `T_WalkSettle`, `T_StandToSit`, `T_SitToStand`, `T_SitToLoaf`, `T_LoafToSit`, `T_StandToSphinx`, `T_SphinxToStand`, `T_StandToEat`, `T_EatToStand`, `T_SitToDrink`); add BFS graph router + post-blend foot-lock IK + `y ≥ 0` floor clamp; split `Purr_Stand/Sit/Loaf/Sleep`; wire studio JS to `snap.cat.posture` + fix `poseIdx` desync + dynamic bowl-rim IK. | Across **100% of graph edges** sampled every `33 ms`: **`min_vert_y ≥ -2.0 mm`**, locked-foot horizontal slip **`≤ 3.0 mm/frame`**, `|chest_vy| ≤ 220 mm/s`, `Eat_Drink` nose tip within `±5 mm` of bowl surface height `+10 mm`, **zero teleport snaps** on rapid `A→B→C` spam test. |
| **P2 (Signature Living Choreography)** | Add `T_CircleNest`, `CurledBall` / `SideSprawl` / `BellyUp` + roll transitions (`T_SphinxToCurl`, `T_CurlToSide`, `T_SideToBelly` & reverses), `T_SleepRiseToStretch` / `StretchWake_Bow` / `T_StretchToStand`, `T_LoafToSphinx`, `T_StandToStalk`, `T_StandToScratch`, 9-breed timing multipliers, and `cat-core` transition beat events. | Full 10/10 `PostureState` coverage; `BellyUp → Walk` always traverses `RollProne → Stand → Stretch → Walk`; breed cycle timings differ `≥ 1.4×` between `Ginger Tabby` (`0.84×`) and `Doll Persian` (`1.25×`). |
