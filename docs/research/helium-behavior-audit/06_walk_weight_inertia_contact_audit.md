# Walk Weight, Momentum, Start/Stop Footwork & Spacewalk Feel Audit

**Author:** `he20-walk-weight-inertia`  
**Date:** 2026-12-29  
**User Quote:** *"It looks like a real cat once it starts moving, it doesn't feel like it."*  
**Builds On:** `helium_research/02_gait_turning_biomechanics_video_audit.md` (which fixed the rig/baker fundamentals: reversed `LH->RF->RH->FL` sequence, `0.137–0.252 m/s` underwater speed, wide `10.5/13.8 cm` stance, `-7.0 mm` toe plunge, excluded femur, `Turn_Step` skating, `z < 0.165` skinning cut). **This audit goes deeper into the runtime locomotion feel** — why starting, cruising, braking, turning mid-stride, and stopping read as weightless, robotic, and floaty even *after* you fix the walk clip itself.  
**Repository Safety:** Read-only audit; zero files edited in `<REPO_ROOT>`.

---

## 0. Executive Summary — 10 Runtime Causes of *"Doesn't Feel Like a Real Cat"*

Every symptom was verified directly by executing the exact equations from `build_v3_studio_card.py`, `crates/cat-desktop/src/game.rs`, `crates/cat-desktop/src/skeleton.rs`, and `03_morphs_rig_and_breed_gaits.py` (`HIGH` confidence):

| # | Severity | Defect (Exact Code Location) | Measured Runtime Value | Why It Feels Weightless / Robotic |
|---|---|---|---|---|
| **1** | **P0** | **Teleported start + zero first-step weight transfer** (`build_v3_studio_card.py:909,1619,1625`; `skeleton.rs:45`; `03_morphs_rig_and_breed_gaits.py:849–852`) | Every start resets to `ph = 0.00`, where **`FR` is already airborne in swing** (`u = 0.187` Plush/Cobby, `u = 0.316` Brisk). Frame-1 acceleration peaks instantaneously at **`1.10–1.73 m/s²`** (`dt * 6.5` step). | Cat lunges forward on frame 1 while one front paw smears mid-air out of a square stand — zero gaze alignment, zero CoM shift off lifting limb, zero hind push-off delay. |
| **2** | **P0** | **No deceleration settle-step — mid-stride snap to idle + coasting ice-slide** (`build_v3_studio_card.py:1598,1617–1619,1632,1649`; `game.rs:430,437–439,454,481`) | Cuts to `Idle_*` at `dist <= 0.045 m` while still moving **`0.043–0.071 m/s`** (`25–27%` of cruise) at arbitrary stride phase, then slides **`3.5–5.8 mm`** over `0.35–0.40 s` with zero leg playback. | Paws scrape/float linearly down to rest pose while the body glides on grease — never plants forepaws to brake or collects hindlegs into stand. |
| **3** | **P0** | **Velocity / foot-plant speed mismatch & clamps** (`build_v3_studio_card.py:1627`; `game.rs:446–449`; `skeleton.rs:32`) | Studio `0.48×` clamp: **`-59.7 mm/s` (`Plush`) to `-94.3 mm/s` (`Brisk`)** slip (`50` / `26` clamped frames per 0.8 m walk). Desktop `pivot_min = 0.68`: **`125.5 mm/s` treadmilling** (`93` frames, **`128.5 mm` pure slip** on a 180° turn!). | Visible moonwalking at every start, every stop (`dist` `0.10 -> 0.045` where `arrive=0.30` forces `< 0.48×`), and every in-place desktop turn. |
| **4** | **P0** | **Mid-cruise turn into `Turn_Step` forward ice-skate** (`build_v3_studio_card.py:1609–1614,1640`) | Switching to `Turn_Step` (`forward foot_v = 0`) when `|angErr| > 0.42` leaves `currentSpeed` decaying at `dt * 10.0`: slides **`14.0 mm` (Plush), `22.2 mm` (Brisk), `30.3 mm` (Toy Brisk)** forward over `0.48–0.55 s`. Also `Turn_Step` plays `1.15×` at line 1613 vs `1.00×` at line 1640. | Cat visibly skates straight forward while executing an in-place turning stomp, then snaps rotation speed at bowl arrival. |
| **5** | **P0** | **Hidden crossfade time-scale spike in Rust** (`skeleton.rs:54–55,42–47`) | `self.prev_time` advances at **`1.0×`** unconditionally instead of previous `speed_scale`; `self.time` always resets to `0.0` on `transition_to`. | Crossfading out of a `0.42×` `Walk` into `Idle_Breathe` (`0.30 s`) spikes the outgoing legs **`+138%` faster mid-fade**! Breed/restart transitions jump phase. |
| **6** | **P0** | **Hardcoded rug-top elevation — zero terrain-contact query** (`build_v3_studio_card.py:656–662,756,932,1152`; `room_3d.rs:250–257`; `game.rs:120,549–560`) | Studio `catGroup.position.y = 0.006` beyond `studioMat` edge (`r = 0.92–0.94 m`, wander `1.22 m`, click `1.55 m`) = **`6.0 mm` cat hover + `8.0 mm` shadow hover**. Desktop `cat_pos.y = 0.011` on **4 of 8 anchors** outside `WovenRug` (`r = 0.74 m`) = **`11.0 mm` hover** above oak! | Breaks grounding illusion the instant the cat leaves the rug edge; zero rug-vs-oak surface compliance or contact lock during transitions. |
| **7** | **P1** | **Constant-velocity hovercraft cruise & zero stance-speed ripple** (`03_morphs_rig_and_breed_gaits.py:807`; `build_v3_studio_card.py:1619`; `game.rs:439`) | Linear `y = c - 0.5d + s·d` (`d²y/ds² = 0`) + flat `currentSpeed` (`0.1691, 0.1691, 0.1691 m/s` to 4 decimals). Zero stride-to-stride pacing variance, zero hindlimb push-off pulse, zero forelimb braking dip. | Moves like a motorized cart on rails instead of an animal propelled by alternating muscular impulses. |
| **8** | **P1** | **Inverted, 4×-tiny vertical bob & zero paw-impact chest drop** (`03_morphs_rig_and_breed_gaits.py:825`) | `bob = sin(2t + 0.35) * 0.0028` (**`±2.8 mm`** vs `~1.1 cm` Froude-scaled real cat!). Worse, at `BL` touchdown (`ph=0.00`), `bob = +0.96 mm` and **rising to `+2.80 mm` at `ph=0.10`**. Zero decoupled `Sternum` impact compression or accel/brake pitch inertia. | Cat floats *upward* when feet hit the ground — classic zero-gravity "spacewalk" sensation. |
| **9** | **P1** | **Braking zone shorter than one stride + bowl standoff error** (`build_v3_studio_card.py:976,1598,1617`; `game.rs:437`) | Braking window `0.22 - 0.045 = 17.5 cm` is only **`0.68` strides (`Walk_Brisk`)** / **`0.77` strides (`Walk_Plush`)**. Bowl standoff targets `0.23 m` but stops at `dist <= 0.045`, parking cat **`0.275 m`** away (short of `eat_head_fwd_m = 0.257 m`!). | Abrupt, compressed stop with zero stride-shortening cadence; nose stops slightly short of ceramic bowl rim. |
| **10** | **P2** | **Framerate-dependent damping + 20 fps software-GL drift + un-synced breed swap** (`build_v3_studio_card.py:1111,1611,1619,1741,1744`; `game.rs:439,454`) | `x += (tgt - x) * min(1, dt * 6.5)` yields `v(0.20s) = 0.7924` at `20 fps` vs `0.7372` at `120 fps` (`+7.5%` drift; `dt*10 = 0.50` half-jump!). Software GL pegs `dt = 0.05 s` (`setTimeout 110 ms` -> slow-mo). Breed swap calls `playAnim(b.walk, 0.25)` resetting `ph = 0.0`. | Feel changes with monitor refresh rate and stalls under SwiftShader/headless capture; swapping breed mid-walk teleports legs. |

---

## 1. Real-Cat Start, Cruise, Brake & Stop Observations (Video Evidence)

Observations below come strictly from native 1 fps frame inspection (`view_file`) of `helium_research/videos/cat_walking_black.webm` (`00:00–00:18`, lean-medium domestic shorthair on grass) and `cat_snow_walk.webm` (`00:00–00:14`, heavy plush Siberian/Ragdoll-class coat on snow/gravel). *(Companion gait/turn details are in `02_gait_turning_biomechanics_video_audit.md` §1.1.)*

### 1.1 `cat_walking_black.webm` — Weight Transfer, Momentum Arrest & Re-Start
- **`00:01–00:03` (Loaded forelimb glide vs. horizon head):** Forepaws land on one tight centerline (`00:02`). During single-forelimb support (`00:03`), the **dorsal scapula crests high over the thoracic ridge** as body mass settles over the planted forelimb, while the skull stays completely level. Weight is *visibly borne* through the shoulder sling.
- **`00:04` (Momentum-arrest braking stance — critical missing beat!):** Before turning/stopping, the cat **does NOT snap to a square idle pose**. Its right hindleg stays planted and fully stretched back behind the hip while both **forepaws brace slightly wider ahead/under the chest** to kill forward inertia; the head and spine are already rotating right into the next intent.
- **`00:05` (Collected settle-stand):** Only *after* forward speed reaches `0 m/s` are the hindlegs brought neatly under the pelvis to match the braced forelegs — a balanced four-corner rest with upright counter-balance tail.
- **`00:06–00:08` (Absolute ground lock under shifting upper body):** Across 3 full seconds (`00:06 -> 00:07 -> 00:08`), all four paws stay **0 mm locked in grass** while the neck coils `~100°` left and the upper 40% of the tail shifts right to hold CoM inside the support polygon.
- **`00:09–00:11` (Two-beat start initiation):** Heading aligns toward the camera first (`00:09`) with all paws still bearing weight; **only then** does the front paw peel up diagonally (`00:10`) as the torso pours forward off the planted hindlegs into a narrow midline walk (`00:11`). Note the **delay** between gaze lock (`00:09`) and pelvis translation (`00:10–00:11`).
- **`00:12–00:15` (Unload-before-lift turn exit):** Head turns right (`00:12`) while all four paws remain pinned -> shoulders rotate clockwise as `LF` unloads and peels (`00:13`) -> spine bends into a C-curve (`00:14`) -> hindlegs follow around (`00:15`).

### 1.2 `cat_snow_walk.webm` — High-Inertia Heavy-Coat Momentum & Probing Contact
- **`00:01–00:04` (Probing foot placement & delayed mass commit):** Nose drops low first (`00:01`). Forepaw reaches down and **tests the snow (`00:03–00:04`) *before* committing full chest weight** — zero instant lunge. Thick chest ruff and flank coat lag visibly behind torso shifts (`~100–200 ms` secondary inertia!).
- **`00:05` (Weight-back hesitation before turn-out):** Head tucks down-right eyeing exit; **body weight rocks slightly back/down onto the hind legs** while front paws unweight to redirect out of snow.
- **`00:06–00:08` (Damped heavy acceleration onto gravel):** Chest sweeps forward and compresses slightly (`00:06`) before the rear paw finishes lifting out of snow; landing on gravel (`00:07–00:08`) shows **cushioned, unhurried, low-jerk strides** with thick brush tail trailing behind turn angular momentum.
- **`00:09–00:13` (Natural pacing drop-off & tail-energy coupling):** As the cat slows down to sniff a snow-covered pot (`00:12–00:13`), **tail carriage smoothly falls from diagonal-high (`00:09`) to a relaxed low arc (`00:13`)** as forward kinetic energy drops — pacing modulates organically with curiosity, never holding a locked speed.
- **`00:14` (Heavy cushioned side profile):** Shorter, damped stride with rounder thoracic hump absorbing weight at each step.

---

## 2. Quantitative Forensic Simulation of Current Runtimes (`HIGH` Confidence)

Running the exact step equations of `build_v3_studio_card.py:1593–1650` and `game.rs:423–495` at `dt = 1/60 s` (matching `v3_cat_meta.json` and `v2_cat_meta.json`) proves why movement feels broken in real time:

### 2.1 Studio Card (`build_v3_studio_card.py`) — Exact Frame Telemetry
| Scenario (`dist0 = 0.80 m`) | Clamped `0.48×` Frames | Max Foot Slip (`mm/s`) | Total Walk Slip (`mm`) | Speed at `dist = 0.045` Cutoff | Decel Ice-Slide After `Idle` Cut | Cruise Speed Variance |
|---|---|---|---|---|---|---|
| `Walk_Plush` (`nat=0.1534`, `scale.z=1.06`, `ang0=0`) | **`50`** frames | **`-59.7`** (`1.00 mm/f`) | `16.2 mm` | **`0.0427 m/s`** (25% cruise) | **`3.5 mm`** (`0.35 s`, 21 f) | **`0.0000%`** (`0.1691` flat!) |
| `Walk_Brisk` (`nat=0.2516`, `scale.z=1.02`, `ang0=0`) | **`26`** frames | **`-94.3`** (`1.57 mm/f`) | `12.7 mm` | **`0.0707 m/s`** (27% cruise) | **`5.8 mm`** (`0.40 s`, 24 f) | **`0.0000%`** (`0.2669` flat!) |
| `Walk_Plush` (`ang0 = 90°`) | **`50`** frames | **`-62.5`** (walk start) + Turn skate | `16.4 mm` + turn | **`0.0427 m/s`** | **`3.5 mm`** (`0.35 s`) | **`0.0000%`** |
| **Mid-cruise → `Turn_Step` (`|angErr|>0.42`)** | — | **`+169` / `+267` / `+364` mm/s** | **`14.0 / 22.2 / 30.3 mm` forward slide** | Decays `dt*10` over `0.48–0.55 s` | — | — |

Key timestamps for `Walk_Plush` straight `0.80 m` walk (`build_v3_studio_card.py:1615–1629`):
- `t=0.000`: `spd=0.0183 m/s`, `ts=0.480`, `foot_v=0.0780 m/s`, **`slip = -59.7 mm/s`** (`a_inst = 1.10 m/s²` frame-1 impulse while `FR` teleports to swing `u=0.187`!)
- `t=0.033`: `spd=0.0492 m/s`, `ts=0.480`, `foot_v=0.0780 m/s`, **`slip = -28.8 mm/s`**
- `t=1.000 -> 3.000`: `spd=0.1690 -> 0.1691 -> 0.1691 m/s` (**motorized rail!**)
- `t=5.367`: `dist=0.0442 m`, switches to `Idle_LookAround` (`0.34 s` fade) while **`spd=0.0427 m/s`** still coasting!

### 2.2 Desktop Rust Runtime (`game.rs` + `skeleton.rs`) — Exact Frame Telemetry
| Scenario (`NATURAL_WALK_SPEED = 0.1846 m/s`) | Clamped Frames | Max Foot Slip (`mm/s`) | Total Walk Slip (`mm`) | Speed at `dist = 0.045` Cutoff | Decel Ice-Slide After `Idle` Cut |
|---|---|---|---|---|---|
| Straight `0.80 m`, `ang0 = 0°` (`clamp >= 0.42`) | `31` frames | **`-58.1`** | `8.4 mm` | **`0.0468 m/s`** | **`3.8 mm`** (`0.37 s`, 22 f) |
| `0.80 m`, `ang0 = 90°` (`pivot_min = 0.68`) | **`57` frames** | **`-125.5`** | **`50.0 mm`** | **`0.0467 m/s`** | **`3.8 mm`** (`0.37 s`, 22 f) |
| **`0.35 m`, `ang0 = 180°` (`pivot_min = 0.68`)** | **`93` frames (`1.55 s`!)** | **`-125.5`** | **`128.5 mm` treadmill!** | **`0.0468 m/s`** | **`3.8 mm`** (`0.37 s`, 22 f) |

### 2.3 Hardcoded Terrain-Hover Audit (Exact Geometry Proof)
- **Studio (`build_v3_studio_card.py:649–662, 756, 932, 938, 1152–1153, 1470, 1579`):**
  - `floorMesh.position.y = 0.0`; `studioMat` height `0.006` centered at `y = 0.003` -> top surface `y = 0.006`, top radius `0.92 m` (bottom `0.94 m`).
  - `catGroup.position.y` is hardcoded to **`0.006` everywhere**; wander clamps to `r = 1.22 m` (`+30 cm` past mat edge!) and click-to-call clamps to `r = 1.55 m` (`+63 cm` past edge!). Outside `r = 0.94 m`, **cat floats `6.0 mm` above oak** and `contactShadow` (`local y = 0.002 -> world y = 0.008`, line 768) **floats `8.0 mm` above oak!**
- **Desktop (`crates/cat-desktop/src/room_3d.rs:250–257` & `game.rs:120, 549–560`):**
  - `WovenRug` center `(0.0, 0.0, 0.04)`, top `y = 0.011`, top radius `0.74 m` (bottom `0.76 m`).
  - `cat_pos.y = 0.011` is hardcoded on all 8 anchors; **4 anchors sit completely outside the rug**, hovering **`11.0 mm` above `OakFloor` (`y = 0.0`)**:
    - `Armchair` `(-0.72, -0.45)`: `d = 0.871 m` (**`+13.1 cm` past edge -> `11.0 mm` hover**)
    - `WindowPerch` `(-0.15, -0.82)`: `d = 0.873 m` (**`+13.3 cm` past edge -> `11.0 mm` hover**)
    - `ScratchPost` `(0.68, -0.58)`: `d = 0.920 m` (**`+18.0 cm` past edge -> `11.0 mm` hover**)
    - `TidyCorner` `(-0.85, -0.15)`: `d = 0.871 m` (**`+13.1 cm` past edge -> `11.0 mm` hover**)

### 2.4 Additional Code Bugs Found
1. **Crossfade time-scale spike (`skeleton.rs:54–55`):**
   ```rust
   self.time = (self.time + dt_secs * self.speed_scale).rem_euclid(3600.0);
   self.prev_time = (self.prev_time + dt_secs).rem_euclid(3600.0); // BUG: hardcoded 1.0x!
   ```
   When stopping from `speed_scale = 0.42`, `prev_time` jumps **`2.38×`** speed for the entire `0.30 s` fade into `Idle_Breathe`.
2. **Entry pose bug at `ph = 0.0` (`03_morphs_rig_and_breed_gaits.py:804,849–852`):**
   In `Walk_Plush`, `ph=0.00` has `BL=('STANCE', 0.0, -7.3 cm)`, `FL=('STANCE', 0.353, -2.15 cm)`, `BR=('STANCE', 0.735, +3.44 cm)`, **`FR=('SWING', 0.187, +5.95 cm)`** — starting playback from `t=0.0` via `next.reset()` (`build_v3_studio_card.py:909`) or `self.time = 0.0` (`skeleton.rs:45`) always teleports `FR` straight into the air.
3. **Framerate-dependent velocity lerp (`build_v3_studio_card.py:1619`, `game.rs:439`):**
   `v += (target - v) * min(1, dt * 6.5)` produces `v(0.20s) = 0.7924` at `20 fps` (`dt=0.05`) vs `0.7690` (`30 fps`), `0.7474` (`60 fps`), `0.7372` (`120 fps`), exact exp = `0.7275` (`+7.5%` spread across refresh rates). Software GL (`build_v3_studio_card.py:1741`, `setTimeout 110 ms`) permanently clamps `dt = 0.05` (`line 1744`), running real-time physics at ~`0.45×` wall clock.
4. **Bowl standoff shortfall (`build_v3_studio_card.py:976, 1598` vs `v2_cat_meta.json:7`):**
   `placeBowlFor` puts `targetPos` at `0.23 m` from bowl center, then `dist <= 0.045` stops the cat up to **`0.275 m`** away (`1.8 cm` short of `eat_head_fwd_m = 0.257 m` and `4.5 cm` short of intended stand-off!). Same issue in `game.rs:176,188,430` (`0.233 m -> 0.278 m`).
5. **Inverted bob phase (`03_morphs_rig_and_breed_gaits.py:825`):**
   In `Walk_Plush`: `ph=0.00` (`BL` landing) `bob = +0.96 mm` -> `ph=0.10` `bob = +2.80 mm` (rising at impact!) -> `ph=0.30` `bob = -2.32 mm` (lowest right after `FL` lands, only `2.8 mm` amplitude!).
6. **Zero phase sync on live breed switch (`build_v3_studio_card.py:1110–1112`):**
   Switching from `Walk_Plush` (`ph = 0.63`) to `Walk_Brisk` calls `playAnim(b.walk, 0.25)` -> `next.reset()`, forcing `ph = 0.00` and blending opposite legs through the torso.

---

## 3. Complete Runtime Locomotion & Start/Stop State Machine

Replace the binary `if (dist > 0.045) Walk/Turn else Idle` branch in **both** `build_v3_studio_card.py` and `crates/cat-desktop/src/game.rs` with an **8-state momentum-conserving locomotion FSM** driven by **root ground-speed, stride phase `φ ∈ [0, 1)`, and world-locked paw contacts**:

```text
                       new target (|Δyaw|<35°)
   ┌──────────────────────────────────────────────────────────────┐
   │                                                              ▼
[IDLE_SETTLED] ──(|Δyaw|>=35°, dist>0.08)──> [PIVOT_TURN] ──> [ANTICIPATE_START]
   ▲    ▲                                         │               │ (100–220 ms: head/ears
   │    │                                    (aligned or          │  lock + CoM shifts off
   │    │                                     arc-out)            │  first lifting paw)
   │    │                                         ▼               ▼
   │    │                                    [FIRST_STEP] ◄───────┘
   │    │                                      (hind push-off lags paw peel ~100–160 ms;
   │    │                                       speed ramps 0 -> 0.85*v_cruise, NO clamp!)
   │    │                                         │
   │    │ (speed < 0.015 & all 4 locked)          │ (φ completes first half-stride OR dist < d_stop)
   │    │                                         ▼
   │    │                                  [CRUISE_PACE] ◄───┐ (arc turn |Δyaw|<=55°
   │    │                                    │   │    │      │  curves spine + inner/outer
   │    │         (|Δyaw|>55° mid-cruise!)   │   │    └──────┘  paw radius, NO brake-spin!)
   │    │         ┌──────────────────────────┘   │
   │    │         ▼                              │ (dist <= d_decel_trigger)
   │    │   [ABRUPT_BRAKE]                       ▼
   │    │    (plant both forepaws,          [DECEL_PREP]
   │    │     sternum drops -6..-9 mm,       (stride-length warper targets exact foot-plant
   │    │     decel ~2.0–2.8 m/s² to          so a full step ends inside ±2 cm of target;
   │    │     0 m/s, then -> PIVOT_TURN!)     tail lowers smoothly with energy!)
   │    │                                        │
   │    │                                        │ (dist <= 0.14 m OR final stride entered)
   │    │                                        ▼
   └────┴────────── (all 4 contact==1.0) ── [SETTLE_STEP]
                                             (planted forepaws arrest speed to 0.000;
                                              trailing hindpaw collects gently to balanced
                                              square stance OR Eat/Sit transition pose!)
```

### 3.1 Exact State Specifications, Guards & Paw-Contact Rules

| State | Entry Condition | Duration / Exit | Root Velocity / Yaw Law | Animation & Procedural Motion | Paw Contact Invariant |
|---|---|---|---|---|---|
| **`IDLE_SETTLED`** | All 4 paws locked, `v = 0` | Target arrives with `dist > 0.06 m` (or bowl/toy) | `v = 0`, `ω = 0` (locked) | `Idle_LookAround` / `Sit_Loaf` / `Flop_Melt` | **All 4 locked (`0 mm` slip)**; posture-to-stand prereq (`05_posture_transitions`) if seated/napping! |
| **`PIVOT_TURN`** | Stationary & `|Δyaw| >= 35°` (or post-`ABRUPT_BRAKE`) | `|Δyaw| < 18°` -> `FIRST_STEP` (if moving) or `SETTLE_STEP` (if bowl facing) | Root rotates **only around locked stance centroid** (driven by `Turn_Pivot_L/R_90/180` root delta, zero `dt` free-spin!) | 6-beat turn (`02_gait_turning` §6): eyes -> ears -> head/neck `60–100°` -> chest -> inside forepaw -> C-spine -> hindpaws | Min **2–3 paws world-locked**; **0 mm slip** on every stance paw! |
| **`ANTICIPATE_START`** | From `IDLE_SETTLED` (or turn exit) when `dist > 0.06 m` | **`100–220 ms`** (breed-scaled; shorter on `toyActive` lunge: `60–90 ms`) | **`v = 0.000 m/s`** (deliberate zero-translation lead!) | Eyes/head snap to target; **`Pelvis` shifts laterally `-8..-14 mm`** *toward* stance side, **`Sternum` lowers `-3..-5 mm`** loading hind haunches (`cat_walking_black @ 00:09–00:10`); ears perk forward | **All 4 paws world-locked** until `t >= t_antic` -> release *unloaded* paw (`LF` or `RF` chosen opposite side of lateral lean!). |
| **`FIRST_STEP`** | End of `ANTICIPATE_START` | Until `s_first >= 1.0` (`~0.32–0.44 s`, 1 forepaw peel + contralateral hind thrust) or `dist <= d_brake` | **Delayed hind-thrust curve:** `v` stays `<= 0.04 m/s` during first `100 ms` (paw lift & forward reach), then ramps smoothly via critically-damped `ω_start` to `0.85 * v_cruise` | Blend `Step_Start_L/R` (or phase-matched walk entry where **lifting paw starts at `s = 0.0` peel, NOT mid-air `u = 0.19`!**); `Pitch` tips back slightly (`+2..3°` nose-up load transfer onto hind push) then levels | Stance 3 paws **100% locked (`0 mm` slip)**; stride length scales dynamically to exact ground travel (`no 0.48× clamp!`). |
| **`CRUISE_PACE`** | After `FIRST_STEP` completes | `dist <= d_decel_trigger` -> `DECEL_PREP`; `|Δyaw| > 55°` & `dist > 0.25 m` -> `ABRUPT_BRAKE`; target moved gently (`|Δyaw| <= 55°`) -> stay in arc! | `v_target = v_breed * mood_mult * pace_ou(t) * grf_ripple(φ) * curve_slowdown(κ)`; analytic critically-damped tracking | Active `Walk_*` / `Trot_Play` with **`timeScale = v_actual / (S_eff / T)`** (clamped only to physical animation ceiling `[0.0, 2.2]`, **NEVER a `0.48` floor!**); spine curves laterally on arcs (`κ = ω / v`). | Contact-lock IK pins every paw while `contact[i] > 0.75` (`<= 2 mm/f` slip max). |
| **`ABRUPT_BRAKE`** | Moving `v > 0.18 m/s` & target flips behind (`|Δyaw| > 55°`) or user cancels (`Pet`/`Pose`) | `v < 0.03 m/s` -> `PIVOT_TURN` (new heading) or `SETTLE_STEP` (stop) | Constant-decel arrest `a = -a_brake_max` (`1.6–2.8 m/s²`, e.g. `cat_walking_black @ 00:04`), `v -> 0` in **`0.15–0.28 s`**, yaw starts curving *head-first* immediately | **Forepaws lock ahead under chest** (`+1.5 cm` brace forward, slightly widened `+1.0 cm`!), **`Sternum` drops `-6..-9 mm`**, pitch noses forward `+3..4°`, hindpaw stays extended back (`cat_walking_black @ 00:04`) | **Both forepaws world-locked**; zero forward `Turn_Step` skating! |
| **`DECEL_PREP`** | `dist <= d_decel_trigger` (`max(d_brake, 0.90 * S_eff)`) | `dist <= d_settle_entry` (`0.35 * S_eff`, e.g. `~11–13 cm`) AND phase hits nearest forepaw TD (`φ ≈ 0.22` or `0.72` ± `0.08`)! | Smooth kinematic decel `v_req = sqrt(2 * a_brk * max(0, dist - d_settle))`, minimum creep `0.08 m/s` *until* forepaw TD trigger — **never cut at `0.045` mid-swing!** | **Phase-warped final stride** stretches/compresses remaining stride length `S_last ∈ [0.65·S, 1.15·S]` so forepaw lands cleanly at `target ± 2 cm` (`bowl standoff = 0.23 m` **EXACT**, not `0.275 m`!). Tail drops gently with KE loss (`cat_snow_walk @ 00:13`). | Active stance paws **100% locked**; `timeScale` tracks `v_actual` down cleanly (`zero moonwalk!`). |
| **`SETTLE_STEP`** | Triggered at forepaw TD in `DECEL_PREP` (or end of `ABRUPT_BRAKE` / `PIVOT_TURN`) | `0.28–0.42 s` (heavy breeds slower) until trailing hindpaw lands & `v < 0.008` | Remaining velocity drains over **exact trailing hind-collection arc** to `0.000 m/s` (`zero ice-slide after clip switch!`) | Dedicated `Step_Stop_L/R` (or procedural 2-bone IK gather): planted **forepaws stay glued**, **extended trailing hindpaw lifts, arcs forward under hip, plants square (`0.000 m/s`)**; `Sternum` rebounds smoothly (`+2..3 mm` damped settle); head aligns to bowl/room. | **Planted paws 0 mm slip**; trailing paw unlocks, swings `2.0–2.5 cm` high, locks at square rest `z = 0`. |

**Critical transition rule — zero `next.reset()` teleport:**
- When choosing entry into `FIRST_STEP` from `IDLE_SETTLED`, pick whichever half-cycle (`φ_0 = 0.22` or `φ_0 = 0.72` — **right before a forepaw lifts/unloads**? No: right *at* `td_LH = 0.00` or `td_RH = 0.50` using a **matched `Step_Start_L/R` transition clip** whose `t = 0.0` pose is **EXACT square standing rest** (`all 4 paws at REST_ANKLE, z = 0`) and whose `t = end` pose matches `Walk_*` at `φ = 0.22` (`LF` touchdown) or `φ = 0.72` (`RF` touchdown)!).
- When switching breeds mid-walk (`build_v3_studio_card.py:1111`), **preserve normalized gait phase `φ`** (`next.time = φ * nextClip.duration`) and use **0.20 s inertialized blend** — zero teleported legs!

---

## 4. Exact Spring-Mass, GRF Ripple & Zero-Slip Runtime Math

### 4.1 Framerate-Invariant Analytic Critically-Damped Speed Controller
Replace `currentSpeed += (desired - currentSpeed) * min(1, dt * 6.5)` (`build_v3_studio_card.py:1619`, `game.rs:439`) with the exact closed-form critically damped 2nd-order ODE ($\ddot{v} + 2\omega \dot{v} + \omega^2 (v - v_{\text{tgt}}) = 0$):

```rust
/// Analytic critically damped tracker for ground speed `v` and accel `a`.
/// Exact across ANY dt (verified: 20 fps, 60 fps, 120 fps agree to 6 decimals!).
pub fn step_crit_damped(x: f32, v: f32, target: f32, omega: f32, dt: f32) -> (f32, f32) {
    let e = (-omega * dt).exp();
    let dx = x - target;
    let c = v + omega * dx;
    let x_new = target + (dx + c * dt) * e;
    let v_new = (v - omega * c * dt) * e;
    (x_new, v_new)
}
```
- **Verified output (`target = 0.464 m/s`, `ω = 7.5 rad/s`):** `v(0.30 s) = 0.305058 m/s` **identically** at `20 fps`, `60 fps`, and `120 fps`.
- **Zero Frame-1 jerk spike:** `a(frame 1)` drops from **`1.73 m/s²` discontinuous step** to **`0.204 m/s²` (@120 fps)** smoothly ramping to peak `1.280 m/s²`!
- Use `ω_accel` for starting/accelerating (`6.0–9.0 rad/s` by breed mass) and `ω_brake` for `ABRUPT_BRAKE`/`DECEL_PREP` (`8.5–12.5 rad/s` — cats brake crisper than they launch!).
- **Software-GL safety:** In `build_v3_studio_card.py:1741–1744`, keep `dt <= 0.05` clamp per substep, and if `elapsed > 0.05`, run fixed `1/60 s` substeps (capped at 4) so headless/SwiftShader videos still show true physics feel instead of `0.45×` slow-mo.

### 4.2 Longitudinal GRF Velocity Ripple & Subtle Pacing Variance
A real quadruped never moves at mathematically constant speed (`MED/HIGH` feline GRF principle aligned to `LH(0.00) -> LF(0.22) -> RH(0.50) -> RF(0.72)` lateral-sequence timings from `02_gait_turning` §4.1):

$$v_{\text{target}}(t, \phi) = v_{\text{breed}} \cdot m_{\text{mood}} \cdot m_{\text{pace}}(t) \cdot m_{\text{GRF}}(\phi) \cdot m_{\text{curve}}(\kappa)$$

1. **GRF Surge-and-Brake Ripple ($m_{\text{GRF}}$, zero net drift, mean `= 1.000000`):**
   $$m_{\text{GRF}}(\phi) = 1.0 + A_{\text{grf}} \cos\!\big(4\pi(\phi - 0.07)\big)$$
   - `A_grf = 0.06–0.09` (`±6–9%` for agile tabby; `0.04–0.06` for heavy Plush/Cobby).
   - **Why `φ - 0.07`?** Forelimb touchdown occurs at `φ = 0.22, 0.72` -> braking dip troughs at `φ = 0.32, 0.82` (**`0.925×`**); hindlimb mid-late stance push peaks at `φ = 0.07, 0.57` (**`1.075×`**).
   - **Zero foot slip guarantee:** Because `timeScale` reads `v_actual` AND contact-lock IK pins planted paws in world space, the torso physically *surges over* locked hind paws and *brakes into* locked fore paws!
2. **Subtle Stride-to-Stride Pacing Variance (`m_pace(t)` — Ornstein-Uhlenbeck process):**
   $$x_{t+dt} = x_t \cdot e^{-dt / \tau_p} + \sigma_p \sqrt{1 - e^{-2 dt / \tau_p}} \cdot \mathcal{N}(0, 1), \quad m_{\text{pace}} = \text{clamp}(1.0 + x_t,\; 0.86,\; 1.14)$$
   - Parameters: correlation time `τ_p = 1.6–2.8 s` (changes feel organically every 2–4 strides, never jittery frame-to-frame!), `σ_p = 0.045–0.075` (Persian/Chinchilla wander dreamily with wider `±10%` drift; hungry food-bound cat narrows `σ_p = 0.025` with determined `m_mood = 1.18`).
   - Also **curiosity micro-hesitation**: when approaching an unfamiliar floor point or bowl (`02`/`03` audits), dip `m_mood` to `0.65` with lower head pitch before closing the final 25 cm (`cat_snow_walk @ 00:01–00:04`).
3. **Curve Slowdown (`m_curve`):**
   $$m_{\text{curve}}(\kappa) = \frac{1.0}{1.0 + 0.16 \cdot |\kappa|}$$
   where curvature $\kappa = \omega / \max(v, 0.10)$ ($\text{rad/m}$). Tight arcs naturally bleed ~10–25% speed without halting.

### 4.3 Paw-Impact Compression, Decoupled `Sternum` Sling & Pitch/Roll Inertia
Replace the inverted `bob = sin(2t + 0.35) * 0.0028` (`03_morphs_rig_and_breed_gaits.py:825`) with a **two-layer physical vertical response**:

1. **Kinematic Pelvis/Withers Vault (inside walk clip, `2×/cycle`):**
   - Low at double-support absorption (`φ ≈ 0.29, 0.79` right after `LF/RF` landing), high at mid-stance vault (`φ ≈ 0.07, 0.57`), amplitude **`±3.5–4.5 mm`** (not `±2.8 mm`!).
2. **Runtime Damped `Sternum` Impact Spring (decoupled ribcage inside muscular sling, driven by touchdown events + longitudinal accel `a`!):**
   - Whenever paw `i` transitions `contact: 0 -> 1` (detected via baked contact curve rising past `0.75`), inject a **downward vertical velocity impulse** scaled by impact load fraction and speed:
     - **Forepaw TD (`LF`, `RF`, ~60% body weight):** $\Delta \dot{z}_{\text{st}} = -J_{\text{fore}} \cdot \text{clamp}(v / v_{\text{nat}}, 0.3, 1.5) \cdot \sqrt{m / 4.5}$ (`J_fore = 0.14 m/s` base; `-3.34 mm` dip @ `ω=18, ζ=0.68`, `-4.20 mm` heavy Ragdoll @ `ω=14.5, ζ=0.72` peaking **`+70 ms` *after* TD!**; tune `J_fore = 0.22–0.26 m/s` for plush breeds or `ABRUPT_BRAKE` landings -> `-6 to -9 mm` dramatic absorb).
     - **Hindpaw TD (`LH`, `RH`, ~40% body weight):** $\Delta \dot{z}_{\text{st}} = -0.43 \cdot \Delta \dot{z}_{\text{fore}}$ (`J_hind = 0.06 m/s` base).
     - **Surface softness coupling:** Soft rug/bed (`compliance = 1.0`) lowers `ω_sternum` by `-12%` and adds `-1.5 mm` paw sink into pile; hard oak (`compliance = 0.0`) sharpens impact rebound (`+10% ω_sternum`, crisp pad arrest!).
3. **Longitudinal Acceleration / Braking Pitch Inertia (Body Pitch Spring):**
   $$\theta_{\text{pitch,tgt}} = \text{clamp}\!\big(k_a \cdot a_{\text{long}},\; -5.5^\circ,\; +5.5^\circ\big), \quad \text{drop}_{\text{chest}} = \text{clamp}(-a_{\text{long}} \cdot 0.0030,\; 0,\; 0.009\text{ m})$$
   - **Launching (`a > 0`):** Sternum lifts lightly, weight squats back into `Pelvis` (`-2°..-4°` nose-up torque).
   - **Braking (`a < 0`):** Sternum compresses forward-down (`up to -9 mm`), `Thoracic2` pitches `+3°..+5°` nose-down over braced forepaws (`cat_walking_black @ 00:04`), while **vestibular head-leveling** cancels `85%` of body pitch so the gaze never bobs!
4. **Centripetal Roll Bank (during curved walks):**
   $$\theta_{\text{roll,tgt}} = \text{clamp}\!\Big(\text{atan2}(v \cdot \omega,\; g) \cdot 1.25,\; -7^\circ,\; +7^\circ\Big)$$
   (`v = 0.55 m/s, ω = 2.0 rad/s -> +7°` subtle athletic bank inward; `Pelvis/Withers` lean inward while tail swings outward!).
5. **Exact Combined Vertical Excursion Check:** Pelvis vault (`±4 mm`) + `Sternum` impact dip (`-3.3` to `-6.0 mm`) = **`~1.0–1.2 cm` asymmetric impact-then-glide wave** matching `PMC4986613` Froude-scaled `~1.1 cm`!

### 4.4 Stride-Matched Playback, Dynamic Stride Warping & Zero-Slip Contact Lock
1. **DELETE both minimum playback clamps** (`0.48` at `build_v3_studio_card.py:1627`, `0.42`/`0.68` at `game.rs:446–449`, `0.25` at `skeleton.rs:32`).
   - Exact velocity-locked phase advance:
     ```ts
     // Zero mismatch between root translation and baked foot velocity!
     const effStride = bakedStride * curScale.z * strideWarp; // strideWarp ∈ [0.65, 1.15] in DECEL_PREP
     const dPhase = (actualSpeed * dt) / Math.max(effStride, 0.05);
     walkPhase = (walkPhase + dPhase) % 1.0;
     // Directly set clip time from walkPhase — NEVER accumulate drifting mixer time!
     walkAction.time = walkPhase * walkClip.duration;
     ```
   - **Bonus — kills `prev_time` bug (`skeleton.rs:55`)!** Store `prev_speed_scale` on `SkeletonPlayer` and advance `self.prev_time += dt_secs * self.prev_speed_scale` (or better, lock `prev_time` to `self.walk_phase` during gait crossfades!).
2. **Dynamic Stride-Length Warper (eliminates stopping at `0.045` mid-stride!):**
   - When entering `DECEL_PREP` at distance $d_{\text{rem}}$, compute remaining steps $n = \max(1, \text{round}(d_{\text{rem}} / (0.5 \cdot S_{\text{nat}})))$ (half-strides = alternating forepaw plants).
   - Set `strideWarp = clamp(d_rem / (n * 0.5 * S_nat), 0.65, 1.15)` and scale limb IK horizontal reach by `strideWarp` (clamped inside `0.975` max reach). Result: **the final forepaw touchdown lands squarely at `target ± 1.5 cm`**, never `4.5 cm` short!
3. **2-Pass World-Space Foot-Contact Lock IK (Mandatory across ALL Transitions!):**
   - Every clip exports 4 scalar curves `contact[FL, FR, BL, BR] ∈ [0, 1]` (or runtime derives stance from baked toe height `z < 0.012 m && |vz| < 0.05 m/s` as an immediate stopgap before v4 re-bake!).
   - **Rule:**
     ```ts
     for (let i = 0; i < 4; i++) {
       const c = sampleContact(i);
       const groundY = sampleGroundHeight(pawWorld[i].x, pawWorld[i].z);
       if (c >= 0.75 && !locked[i]) {
         locked[i] = true;
         lockPos[i].set(pawWorld[i].x, groundY + padSink(i), pawWorld[i].z);
       } else if (c < 0.55) {
         locked[i] = false; // hysteresis prevents chatter on soft fades!
       }
       if (locked[i]) {
         // Override IK ankle/toe target to WORLD lockPos[i] even during Idle<->Walk<->Turn crossfades!
         const w = smoothstep(0.55, 0.85, c);
         solveLimbIKWorld(i, lerp(animPawWorld[i], lockPos[i], w));
       }
     }
     ```
   - **Maximum step-out tolerance:** If body acceleration or a blend pulls a locked paw beyond `0.96 * legMaxReach`, force an **emergency corrective catch-step** (unlock that paw immediately and swing to resting hip/shoulder projection — realistic stumble recovery instead of hyperextended knee!).
   - **Zero-slip guarantee across transitions:** Because `locked[i]` persists *across* `FIRST_STEP <-> CRUISE_PACE <-> DECEL_PREP <-> SETTLE_STEP <-> IDLE_SETTLED`, paws can **NEVER** slide sideways or smear during crossfades!

### 4.5 Exact Terrain Height & Surface Compliance Query (`sampleGroundHeight`)
Replace hardcoded `0.006` (`build_v3_studio_card.py:756,938,976,1153,1470,1579`) and `0.011` (`game.rs:120,549–560`) with a single shared ground query used per-paw (NOT just at `cat_pos` root — so two front paws on the rug edge stand naturally `6–11 mm` higher than hind paws on oak!):

```rust
pub struct SurfaceHit {
    pub y: f32,
    pub softness: f32,   // 0.0 = hard oak, 1.0 = thick woven rug/linen mat
    pub friction: f32,   // 0.85 oak, 1.0 rug (modulates ABRUPT_BRAKE decel & slip sound)
}

pub fn sample_ground_height(x: f32, z: f32) -> SurfaceHit {
    // Desktop WovenRug (room_3d.rs:250-257): center (0.0, 0.04), top_r = 0.74, bot_r = 0.76, h = 0.011
    let d = ((x - 0.0).powi(2) + (z - 0.04).powi(2)).sqrt();
    let rug_t = 1.0 - ((d - 0.74) / 0.02).clamp(0.0, 1.0); // smooth beveled 2 cm lip!
    SurfaceHit {
        y: 0.011 * rug_t,
        softness: rug_t,
        friction: 0.82 + 0.18 * rug_t,
    }
}
```
- **Studio card equivalent:** center `(0, 0)`, `top_r = 0.92`, `bot_r = 0.94`, `h = 0.006`. Update `contactShadow.position.y = sampleGroundHeight(cat.x, cat.z).y + 0.001` (currently floating `8.0 mm` above oak past `r = 0.94`!).
- **Pad sink on soft surface:** `padSink = 0.0025 * softness * loadFraction` (`2.5 mm` cushion under loaded paw on plush rug, `0.0 mm` on oak — instant tactile weight!).
- **Bowl stand-off fix:** Target `0.23 m` from bowl center and settle within `±0.015 m` (using `DECEL_PREP` stride warp), eliminating the `0.275 m` overshoot shortfall!

---

## 5. Breed Weight, Inertia & Feel Parameter Matrix (All 9 Breeds)

Building on `02_gait_turning_biomechanics_video_audit.md` §7 (speed, cycle, duty, stance width), these **runtime feel parameters** make each breed *feel* physically different when starting, cruising, turning, and stopping:

| # | Breed | Mass (`kg`) | Anticipate Delay (`ms`) | `ω_accel` / `ω_brake` (`rad/s`) | Max Brake Decel (`m/s²`) | GRF Ripple `A_grf` | Sternum `ω` / `ζ` / `J_fore` | Max Impact Dip (`mm`) | OU Pace `σ_p` / `τ_p` (`s`) | Settle-Step (`s`) | Physical Feel Signature |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Ragdoll** | `6.5` | `200` | `5.8 / 8.2` | `1.35` | `0.045` | `14.5 / 0.72 / 0.20` | **`-5.8`** | `0.055 / 2.4` | `0.42` | Heavy royal glide; deep plush absorb; unhurried roll-to-stop |
| 2 | **Blue-White BSH** | `5.6` | `180` | `6.4 / 9.2` | `1.50` | `0.050` | `16.0 / 0.74 / 0.19` | **`-4.8`** | `0.040 / 2.2` | `0.38` | Solid grounded brick; damped minimal bounce; firm plant |
| 3 | **Cream-White BLH** | `5.3` | `190` | `6.0 / 8.6` | `1.45` | `0.048` | `15.5 / 0.73 / 0.19` | **`-5.0`** | `0.048 / 2.3` | `0.40` | Plush cushioned march; slightly softer recovery than BSH |
| 4 | **Ginger Tabby** | `4.4` | **`110`** | **`9.2 / 12.2`** | **`2.20`** | **`0.085`** | **`22.0 / 0.62 / 0.16`** | `-3.2` | **`0.070 / 1.6`** | **`0.28`** | Spring-loaded hunter; crisp push-off surge; snappy forepaw brake |
| 5 | **Odd-Eye Persian** | `4.0` | `220` | `5.4 / 7.8` | `1.15` | `0.040` | `14.0 / 0.78 / 0.18` | `-4.4` | `0.060 / 2.8` | `0.44` | Unhurried cloud drift; longest pause-before-step & soft settle |
| 6 | **Golden Tabby** | `4.2` | `160` | `6.8 / 9.6` | `1.60` | `0.062` | `17.5 / 0.68 / 0.17` | `-3.8` | `0.058 / 2.0` | `0.35` | Sweet bouncy spring; lively mild stride variation |
| 7 | **Tuxedo Longhair** | `4.6` | **`125`** | **`8.6 / 11.4`** | **`2.05`** | **`0.078`** | **`20.5 / 0.64 / 0.16`** | `-3.4` | `0.062 / 1.8` | `0.30` | Lithe aristocratic poise; brisk clean stops & smooth acceleration |
| 8 | **Silver Chinchilla** | `3.5` | `150` | `7.4 / 10.4` | `1.70` | `0.058` | `21.0 / 0.66 / 0.14` | **`-2.6`** | `0.068 / 1.9` | `0.31` | Feather-light dainty tiptoe; minimal chest dip & quick starts |
| 9 | **Seal Himalayan** | `4.4` | `185` | `6.2 / 8.8` | `1.45` | `0.046` | `15.8 / 0.75 / 0.18` | `-4.5` | `0.046 / 2.5` | `0.39` | Velvety compact drift; calm damped pad strikes |

*(Values scale `ω ∝ m^{-1/2}` adjusted for skeletal conformation; `toyActive` multiplies `ω_accel`/`ω_brake` by `1.35×`, cuts `Anticipate` to `60–95 ms`, and raises `A_grf` by `+0.03`.)*

---

## 6. Minimal Implementation Patch Plan & Automated Feel Verification Bar

### 6.1 Prioritized Rollout (Strict ROI Order)
1. **P0 — Immediate Runtime Feel Fixes (zero Blender re-bake required!):**
   - Fix `skeleton.rs:55` (`prev_time` advances by `prev_speed_scale`, store `walk_phase`, preserve phase on same-family swap) and delete `0.48` / `0.42` / `0.68` / `0.25` playback floor clamps (`build_v3_studio_card.py:1627`, `game.rs:446–449`, `skeleton.rs:32`).
   - Replace `dt * k` exponential lerp with `step_crit_damped` (`ω_accel`/`ω_brake`) + fixed `1/60 s` substeps on slow frames (`build_v3_studio_card.py:1611,1619,1632,1741–1744`, `game.rs:439,454`).
   - Replace hardcoded `0.006` / `0.011` with `sample_ground_height(x, z)` for cat root, per-paw IK, and `contactShadow` (`build_v3_studio_card.py:756,768`, `game.rs:549–560`).
   - Implement the 8-state FSM (`ANTICIPATE_START`, `FIRST_STEP`, `CRUISE_PACE`, `ABRUPT_BRAKE`, `DECEL_PREP`, `SETTLE_STEP`, `PIVOT_TURN`, `IDLE_SETTLED`) — initially using `contact` inferred from baked paw heights + procedural 2-bone lock IK until v4 GLB exports explicit contact tracks.
   - Add GRF velocity ripple + Ornstein-Uhlenbeck pacing variance + decoupled `Sternum` impact spring + accel/brake pitch inertia + curve bank (quaternion post-multiplied after `mixer.update`!).
   - Fix bowl standoff (`0.23 m` exact via `DECEL_PREP` stride warp, zero `0.045` premature cutoff).
2. **P1 — Rig & Clip Completeness (paired with `02_gait_turning` §8.1):**
   - Author dedicated `Step_Start_L/R` (square stand -> `φ=0.22/0.72` touchdown), `Step_Stop_L/R` (forepaw brace -> hind gather -> square stand), and root-motion `Turn_Pivot_L/R_90/180`.
   - Bake explicit `contact[FL, FR, BL, BR]` curves and **invert** the current `bob = sin(2t + 0.35)` pelvis waveform into proper double-support-low / mid-stance-high vault (`±4 mm`).
   - Wire all 9 breed feel structs (Section 5) into both `BREED_DEFS` (web) and `BREED_SPECS` (desktop Rust).
3. **P2 — Surface & Secondary Polish:**
   - Soft-rug pad indentation (`2.5 mm`) + audio footstep thud volume/pitch scaled by `sample_ground_height.softness` and paw vertical impact velocity (`oak tap` vs `rug thump`!).
   - Couple `cat-core` energy/hunger/arousal drives (`02_physiology_circadian_mood_audit.md`) into `m_mood`, `σ_p`, and `Anticipate Delay` (tired cat drags slower & settles longer; hungry food-bound cat marches briskly with tighter `σ_p`).

### 6.2 Automated Runtime Feel Done-Bar (Pass Criteria)
| Assertion | Current Measured Value | Pass Threshold | How to Measure |
|---|---|---|---|
| **Stance paw world slip** (`contact == 1.0`) | **`59.7–125.5 mm/s`** (`128.5 mm` on 180° turn; `30.3 mm` mid-cruise turn!) | **`<= 2.0 mm/frame`** (`<= 12 mm/s` transient max) across start, cruise, arc, abrupt brake, pivot, & stop | Headless `__CAT_3D_DEBUG` + Rust unit test logging `||Δp_paw_world||` |
| **Start anticipation & jerk** | `0 ms` wait; **`FR` airborne @ `t=0`**; `a(f1) = 1.10–1.73 m/s²` | `v == 0` & all 4 paws locked for **`100–220 ms`**; `a(f1) <= 0.35 m/s²` (@60fps); unloading paw starts at `s = 0` | Frame dump of `v`, `a`, `paw_z[0..3]` for `t ∈ [0, 0.5 s]` |
| **Settle-step stop cleanliness** | Cuts to `Idle` @ `0.043–0.071 m/s`, slides `3.5–5.8 mm` mid-stride | Zero `Idle` crossfade while `v > 0.015 m/s`; final forepaw TD within **`±2.0 cm`** of target (bowl = `0.23 ± 0.015 m`); `0 mm` post-stop drift | Telemetry across 10 random walk distances (`0.25–1.2 m`) |
| **Cruise velocity ripple & variance** | `0.0000%` variation (`0.1691` flat!) | 2 GRF peaks/cycle (`+5..9%` post-hind mid-stance, `-5..9%` post-fore TD); stride-to-stride CV **`3–8%`** | FFT of `v(t)` over 6 uninterrupted strides |
| **Impact-drop phase alignment** | Rising `+0.96 -> +2.80 mm` at `BL` TD (`±2.8 mm` total) | `Sternum` reaches min dip **`-2.5` to `-6.0 mm`** **`50–90 ms` *after*** `LF`/`RF` TD; total vertical excursion `8–13 mm` | Cross-correlation of `sternum_z` vs `contact_FL/FR` rising edges |
| **Terrain contact height error** | **`+6.0 mm` hover** (studio `r>0.94`), **`+11.0 mm` hover** (desktop 4 anchors!) | **`|paw_pad_y - sampleGroundHeight(x,z)| <= 0.5 mm`** on rug, bevel, and oak | Sweep test across rug edge (`r = 0.60 -> 1.20 m`) |
| **Framerate invariance** | **`+7.5%` drift** (`20` vs `120 fps`) | `|v_20fps(0.3s) - v_120fps(0.3s)| <= 0.001 m/s` | Unit test comparing `dt = 1/20`, `1/60`, `1/120` |
| **Rust crossfade speed continuity** | **`+138%` spike** (`skeleton.rs:55` `prev_time` bug) | `|d(prev_time)/dt - prev_speed_scale| < 1e-4` | Rust unit test in `skeleton.rs` |
| **Breed feel separation** | `6/9` breeds share `0.153 m/s` identical curve | `Ragdoll` vs `Ginger Tabby` differ **`>= 40%`** on `Anticipate`, `ω_accel`, & `max impact dip` | Parameter diff + side-by-side 30 fps start/stop strip |

---

## 7. Confidence Notes
- **`HIGH`:** All code bugs, line numbers, exact Python sim slip/hover/bob/drift measurements, `skeleton.rs:55` `prev_time` spike, `ph=0.0` airborne `FR` start, `WovenRug` / `studioMat` hover deltas, framerate invariance of `step_crit_damped`, and video-verified start/stop/braking behaviors from `cat_walking_black.webm` & `cat_snow_walk.webm`.
- **`MED`:** Exact numerical magnitudes of domestic-cat longitudinal GRF ripple (`±4.5–8.5%` speed oscillation) and per-breed `J_fore` sternum impulse values (`0.14–0.22 m/s`); grounded in quadruped biomechanics and Froude-scaled vertical excursion (`PMC4986613`), designed for quick perceptual tuning against live side-profile preview once Phase P0 lands.
