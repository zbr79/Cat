# Audit 11 — Petting, Anatomical Touch Zones, Boundaries & Tactile Reactions

**Scope:** Read-only code audit + full v4 Anatomical Petting & Overstimulation Response Specification. Zero edits made to `<REPO_ROOT>`.  
**Confidence key:** `HIGH` = directly verified in code/math below; `MED` = design/biomechanics target derived from feline ethology and rig parameters; `GUESS` = tuning constant requiring playtest validation.  
**Files audited:**
- Web 3D studio frontend: `.../scratch/build_v3_studio_card.py` (+ `03_morphs_rig_and_breed_gaits.py`, regression vs `hero_cat_v1/build_3d_live_app.py`)
- Desktop 3D frontend: `crates/cat-desktop/src/{game.rs, main.rs, skeleton.rs, assets.rs, renderer.rs}`
- Core simulation & audio: `crates/cat-core/src/{brain.rs, physiology.rs, biomechanics.rs, lib.rs, types.rs, genome.rs}`, `crates/cat-wasm/src/lib.rs`, `crates/cat-wasm/web/{app.js, audio.js}`

---

## 1. Executive Summary (`HIGH`)

The repository **already contains** a surprisingly rich 6-stage ethological petting/overstimulation engine in `cat-core` (`PetZone`, `stimulation_load`, `overstim_stage` 0–6, `warning_cue`, `back_skin_ripple`, `ear_flatten`, `tail_puff`, `tail_sway`, `whisker_spread`, `body_tension`, `pupil_dilation`, `eyelid_open`, `fur_strokes`, `GentlePawPush`, `Retreat`). **Both 3D frontends (`build_v3_studio_card.py` and `cat-desktop`) throw almost all of it away**, turning petting into a single stateless button click on a statue:

1. **Zero anatomical hit-zone mapping in either 3D app:** Web v3 always sends `PetZone::Chin` (`1`) with hardcoded `(0.5, 0.5, 0.25)`; Desktop always sends `PetZone::Cheek` (`2`) with hardcoded `(0.5, 0.5, 0.25)`. Belly, paws, tail, tail-base, forehead, and back are completely indistinguishable.
2. **Spam-clicking Pet prevents overstimulation mathematically:** Both `doPet()` (`build_v3_studio_card.py:1005`) and `pet_cat()` (`game.rs:199-200`) call **`brush_stroke()` (`+0.03` stim)** *and* **`slow_blink()` (`-0.04` stim)** unconditionally on every click — a **net `-0.01` instant stimulation reduction** that pins `stimulation_load` at `0.000` equilibrium under 4 clicks/sec while maxing trust `0.28 → 1.00` in **14–16 clicks (~3.5 s)**.
3. **Zero visible overstimulation cascade in 3D:** Neither Web v3 nor Desktop reads `overstim_stage`, `warning_cue`, `back_skin_ripple`, `ear_flatten`, `tail_puff`, `tail_sway`, `whisker_spread`, `body_tension`, `pupil_dilation`, `eyelid_open`, `fur_strokes`, or `action` (`GentlePawPush`). Every click unconditionally plays `Happy_Purr` for `3.2–3.4 s`.
4. **Core simulation defects underneath:** `cat-core` itself has **no 3D stroke direction** (with-fur vs against-fur), **no pre-contact anticipation/sniff state**, **no zone-specific behavioral outputs** (collapses `Chin/Cheek/Forehead`, `Back/TailBase`, and `Belly/Paws`), forces **`is_social: true`** even during aversive low-trust belly petting, **never emits `HissSoft`** on overstimulation, lacks stage hysteresis, and suffers a **3-way breed-ID mismatch** that makes `Calico` (the *only* breed with `QuirkTag::GentleBoundary`) and `RussianBlue` (`neuroticism = 0.74`) unreachable in both 3D apps.

---

## 2. Full Defect Inventory (Code-Cited, `HIGH`)

### 2.1 Defect Matrix Across Layers

| ID | Defect | Severity | Web v3 (`build_v3_studio_card.py`) | Desktop (`cat-desktop`) | `cat-core` / `cat-wasm` / Assets |
|---|---|---|---|---|---|
| D1 | **Hardcoded single `PetZone` & dummy coords** | P0 | `doPet()` line `1006`: `cat_set_pointer(0.5, 0.5, 0.25, 1, 1)` (`Chin`). `hitPt` only spawns 5 spark spheres (`1011`). | `pet_cat()` line `201`: `set_pointer(0.5, 0.5, 0.25, true, PetZone::Cheek)`. `hit_test_cat` returns `bool` (`498-509`). | `cat-core` supports 7 zones (`types.rs:656-666`), completely bypassed by both 3D callers. |
| D2 | **Click-spam exploit negates overstimulation** | P0 | `doPet()` line `1005` fires `cat_brush_stroke()` + `cat_slow_blink()` every click → `-0.01` instant stim. | `pet_cat()` lines `199-200` fires `brush_stroke()` + `slow_blink()` every click → `-0.01` instant stim. | `apply_brush()` (`physiology.rs:323-330`) and `apply_slow_blink()` (`308-320`) lack stage gates, cooldowns, or zone checks. |
| D3 | **Zero overstimulation / boundary rendering** | P0 | `stepWorld()` (`1546-1556`) never reads `overstim_stage`, `warning_cue`, `back_skin_ripple`, `ear_flatten`, `tail_puff`, `tail_sway`, `action`, `intention`, or `anchor`. `formatMood()` (`1511-1520`) shows `"Purring"` unconditionally when `purrTimer > 0`. | `game.rs` + `renderer.rs` have zero references to `overstim`, `ripple`, `fur_stroke`, `ear_flatten`, `tail_puff`, `warning_cue`, or `body_tension`. `window_title()` (`game.rs:512-527`) shows only Fed/Trust %. | `cat-core` computes all 11 fields (`biomechanics.rs:218-250`) and `warning_cue` (`physiology.rs:356-366`), exported unused across FFI. |
| D4 | **Click-only, no drag-stroking; drag hijacked by orbit** | P0 | `pointerup` (`1134-1138`) rejects drags `> 6 px` and never disables `OrbitControls` (`609-616`) on cat press. | `main.rs:276-300` orbits camera on every drag (even over cat) and only pets on release if `travel < 6.0` (`283`). | Legacy 2D `web/app.js:920-993` *did* stream continuous pointer-down drags + `zoneId`; both 3D apps regressed. |
| D5 | **Broken raycast geometry** | P1 | Line `1143`: `intersectObject(catScaleRoot, true)` hits discarded alpha `< 0.05` pixels on 10 fur shells (`1434`), `Cat_FurCards` (`1257`), cornea, and whiskers as one undifferentiated blob. | `game.rs:498-509`: single static sphere (`center = cat_pos + (0, 0.22, 0)`, `r = 0.26`) — cannot hit extended head, tail, paws, or seated/nap posture accurately. | Missing bone/capsule or opaque `Cat_Body` mesh-ID + face/UV contract. |
| D6 | **No pre-contact hand/cursor anticipation sniff** | P1 | `pointermove` (`1129-1132`) sets raw `mouseNdcX/Y` only. Gaze clamps to `±10.1°` total (`0.24*0.44 = 6.0°` head + `0.24*0.30 = 4.1°` neck, `1674-1686`) and stops completely while `Happy_Purr` plays (`1673`). | `main.rs:290-300` never calls `sim.set_pointer` on hover. Cat cannot see or sense the cursor at all until clicked. | `SensoryInput` (`types.rs:773-783`) has no hover-distance/approach-velocity/sniff-hand state; `ActionClip::Sniff` is only used for food bowls (`brain.rs:616`) and patrol (`1086`). |
| D7 | **Zero stroke-direction (with-fur vs against-fur) sensitivity** | P1 | No tangent vector computed; fixed `speed = 0.25`. | No tangent vector computed; fixed `speed = 0.25`. | `cat_set_pointer` (`cat-wasm/src/lib.rs:332-338`) takes 2D `(x, y, speed, petting, zone_id)` only. `compute_stroke_direction()` (`biomechanics.rs:802-813`) diffs 2D screen coords (always `(0,0)` from both 3D apps, camera-angle wrong in 3D). `physiology.rs:225-305` never reads direction. |
| D8 | **Collapsed zone reactions inside `cat-core`** | P1 | Only one animation clip `Happy_Purr` (`03_morphs_rig_and_breed_gaits.py:997-1019`) plays regardless of hit location. | Only `Happy_Purr` (`game.rs:206`); `SkeletonPlayer` (`skeleton.rs:70-139`) has zero additive/procedural bone layer. | `physiology.rs:262-296` lumps `(Chin, Cheek, Forehead)`, `(Back, TailBase)`, and `(Belly, Paws)` with identical deltas and identical `HIGH_TRUST_SENSITIVE_GATE = 0.85` (`46`). No elevator-butt, bunting, belly-trap/swat, or paw pull-away `ActionClip`s (`types.rs:393-408`). |
| D9 | **Aversive petting still counts as `is_social: true`** | P1 | N/A (ignores core) | N/A (ignores core) | `cat-core/src/lib.rs:513`: `is_social: brain_out.is_social || self.sensory.petting` forces `social_need` drain, `+0.00035 * dt` affection (`physiology.rs:536`), and `+0.22` valence comfort (`586`) even during low-trust belly violation or stage 6! |
| D10 | **Missing `Retreat` execution & swallowed `GentlePawPush`** | P1 | Web v3 never reads `snap.cat.action` or `anchor`; cat ignores `Retreat` entirely and wanders cheerfully. | `game.rs:403-412` blocks anchor sync while `purr_timer > 0.0` (`3.2 s`). `GentlePawPush` lasts only `0.55 s` (`brain.rs:1154`), so it expires **2.65 s before `Happy_Purr` stops**, then walks lazily at `0.194 m/s` instead of `RETREAT_SPEED = 0.34` (`brain.rs:9`). | `brain.rs:377-384` gates `HissSoft` on `startle_hit && !overstim_hit && neuroticism > 0.60` — **never** fires on stage 6 or repeated belly/paw violations! |
| D11 | **CSP-safe JS mirror completely lacks overstimulation** | P2 | `createCspSafeCatBrain()` (`817-854`) drops `zone_id`, `speed`, and coords (`833`); `purr_intensity` clamps to `1.0` forever (`838`); `cat_brush_stroke` gives `+0.08` trust & `Trill` unconditionally (`831`). | N/A | Diverges completely from Rust/WASM simulation whenever WebGL CSP fallback triggers. |
| D12 | **Zero stage hysteresis & abrupt audio snap** | P2 | Web v3 does not read `overstim_stage` or `back_skin_ripple`. | N/A | `overstim_stage()` (`physiology.rs:342-352`) uses single thresholds `[0.45, 0.58, 0.68, 0.78, 0.87, 0.94]`. Hovering near `0.68` re-triggers `back_skin_ripple = 0.85` (`biomechanics.rs:777-779`). `step_purr_and_solicitation()` (`659-663`) calls `.snap(0.0)` at stage 1 instead of rhythmic pause/growl/huff ramp. `back_skin_ripple` drops to `0.0` at stage 5–6 (`785-789`). |
| D13 | **3-way breed-ID mismatch blocks `GentleBoundary` & `RussianBlue`** | P1 | `BREED_DEFS` (`58-145`) sends `core: 0/1/2` → decoded by `BreedArchetypeId::from_u32` (`types.rs:31-43`) as `OrangeMackerelTabby`, `ClassicBrownTabby`, `Tuxedo`. | `assets.rs:91-182` uses `core_breed_idx: 0/1/2` (different from web for 5/9 breeds!), remapped by `game.rs:540-547` to `Siamese`, `OrangeMackerelTabby`, `BritishShorthair`. | `Calico` (only breed with `QuirkTag::GentleBoundary`, `genome.rs:74`) and `RussianBlue` (`neuroticism = 0.74`, `genome.rs:118`) are **unreachable in both 3D apps**. |
| D14 | **Regression from `hero_cat_v1` (+ v1 off-by-one bug)** | P2 | Web v3 dropped v1's drag-petting (`controls.enabled = false`, `hero_cat_v1/build_3d_live_app.py:957`), coordinate zone split (`928-934`), and `overstim_stage >= 3` mood dot/badge (`1065, 1070`). | Never had drag-petting or zone split. | `hero_cat_v1:930-934` itself shipped an **off-by-one enum bug**: sent `2/3/4/5` for head/back/tailbase/belly vs `PetZone` `1=Chin, 2=Cheek, 3=Forehead, 4=Back, 5=TailBase, 6=Belly, 7=Paws` — belly was misclassified as `TailBase`, back as `Forehead`, and `Chin/Belly/Paws` were unreachable. |

---

### 2.2 Exact `Happy_Purr` Keyframe Audit (`03_morphs_rig_and_breed_gaits.py:997-1019`, `HIGH`)

`pose_purr(ph)` (120 frames, 4.0 s @ 30 fps) is the **only** petting clip in both 3D apps:
- **Spine (`Pelvis..Chest`):** tiny symmetric wiggle `(-0.8°..-2.2°` pitch, `-1.2°..-2.0°` yaw) — zero dorsal arch (`elevator-butt`), zero weight lean into the hand, zero belly-defensive curl, zero recoil.
- **Head & Neck (`Neck1/2`, `Head`):** fixed figure-8 loop (`±10°–11°` yaw, `-8.5°` roll, `+6° ± 3°` pitch) **decoupled from contact side** — if you click the left cheek, it may swing away to the right; `Neck1` + `Neck2` + `Head` ignore pointer world position.
- **Ears (`Ear_L`, `Ear_R`):** **completely frozen** at `(-4.0°, 0.0°, ∓4.0°)` — zero flick, zero swivel toward hand, zero progressive airplane flattening.
- **Eyelids (`Eyelid_L`, `Eyelid_R`):** hard-coded sine `-74° * (0.55 + 0.38 * sin(t - 0.4))` oscillating blindly `12.6° ↔ 68.8°` regardless of trust, zone, or overstimulation — cat keeps "sleepy-bliss blinking" even if you scrub its belly at trust 0.28!
- **Tail (`Tail1..6`):** `-2.0° + i*1.8°` pitch (shallow horizontal sweep, NOT a vertical question-mark greeting raise) with gentle `sin(2t)` wave — zero tail-tip thump, zero nonlinear whip-lash, zero puffing.
- **Paws (`FL/FR/BL/BR`):** locked straight to `REST_ANKLE` for all 4.0 s — zero kneading/biscuit-making on blissful chin/chest rubs, zero paw tuck/pull-away on paw touch, zero `GentlePawPush` warning bat.

---

### 2.3 Quantitative Proof of the `doPet()` Spam-Click Exploit & Overstimulation Timings (`HIGH`)

Constants verified in `crates/cat-core/src/physiology.rs`:
- `BASE_PET_STIM_RATE = 0.075` (line `45`), `STIM_HALF_LIFE_SECS = 55.0` (line `38`), `HIGH_TRUST_SENSITIVE_GATE = 0.85` (line `46`)
- `stim_personality = (1.35 - 0.65 * agreeableness) * (1.15 if GentleBoundary else 1.0)` (line `247`)
- `overstim_stage` thresholds: `[0.45, 0.58, 0.68, 0.78, 0.87, 0.94]` (line `343`)
- `apply_brush()`: `stim += 0.03`, `trust += 0.012`, `affection += 0.035`, `valence += 0.10` (lines `323-330`)
- `apply_slow_blink()`: `stim -= 0.04`, `trust += 0.032*(0.75+0.50*ag)*(1.15-0.35*nu)`, `affection += 0.022*(0.70+0.60*ag)` (lines `308-320`)
- **Net instant delta per click = `+0.03 - 0.04 = -0.01` stimulation load.**

| Reachable / Unreachable Core Profile | `stim_p` | Gentle Pet Rate (`Chin`/`Cheek`) | Equilibrium Load @ 4 clicks/s (`dt=0.25s`) | Clicks to Max Trust (`0.28→1.00`) | Clicks to Max Affection (`0.22→1.00`) | Time to Stage 1 / Stage 6 (1 click per 3.5 s) |
|---|---:|---:|---:|---:|---:|---:|
| Web `core=0` `OrangeMackerelTabby` (`ag=0.82, nu=0.18`) | 0.817 | `0.0214/s` (Chin) | **0.000** | **14** | **13** | 29.6 s / 83.7 s |
| Web `core=1` `ClassicBrownTabby` (`ag=0.65, nu=0.35`) | 0.927 | `0.0243/s` (Chin) | **0.000** | **16** | **14** | 25.1 s / 65.7 s |
| Web `core=2` `Tuxedo` (`ag=0.70, nu=0.25`) | 0.895 | `0.0235/s` (Chin) | **0.000** | **15** | **14** | 26.1 s / 71.0 s |
| Desktop `_/0` `Siamese` (`ag=0.84, nu=0.32`) | 0.804 | `0.0229/s` (Cheek) | **0.000** | **15** | **13** | 26.8 s / 73.3 s |
| Desktop `2` `BritishShorthair` (`ag=0.52, nu=0.28`) | 1.012 | `0.0288/s` (Cheek) | **0.000** | **16** | **14** | 19.9 s / 50.1 s |
| *Unreachable* `Calico` (`GentleBoundary`, `ag=0.46, nu=0.42`) | 1.209 | `0.0317/s` (Chin) | **0.000** | 17 | 14 | 17.9 s / 43.3 s |
| *Unreachable* `RussianBlue` (`ag=0.58, nu=0.74`) | 0.973 | `0.0255/s` (Chin) | **0.000** | 18 | 14 | 23.2 s / 60.9 s |

Even *if* a user patiently waits 3.5 s between clicks and hits Stage 6 after 50–84 s, **neither 3D app displays any visual or audio warning**, and Desktop suppresses `Retreat` movement for the first 3.2 s while continuing to play `Happy_Purr`.

*(Secondary verification: continuous gentle petting at `speed <= 0.35`, `trust = 0.28` without the `brush+slow_blink` bug reaches Stage 6 on `Siamese` in `65.45 s` Chin / `20.90 s` Back / `15.65 s` TailBase / `7.05 s` Belly / `8.75 s` Paws; fast rough back stroke at `speed = 1.50` reaches Stage 6 in `5.65 s` Siamese / `4.45 s` BSH.)*

---

## 3. Full Anatomical Petting & Overstimulation Response Specification (v4)

Designed for the upcoming **56-bone symmetric rig** (sliding `Scapula`, 6-segment spine `Spine1..6`, `Neck1..3`, `Head`, `Jaw`, `Ear_L/R`, `Tail1..8`, `Pouch_Belly`, `Carpus`/`ForeDigits`, `Femur`/`Tibia`/`Metatarsus`/`HindDigits`, upper+lower+nictitating eyelids) across both **wgpu (`cat-desktop`)** and **WebGL2 (`build_v3_studio_card.py`)**, driven from a single source of truth in **`cat-core`**.

### 3.1 Interaction & Camera Disambiguation State Machine

| Input State | Condition | Orbit Camera | Core Signal | Visual / Audio Feedback |
|---|---|---|---|---|
| **Idle / Far** | Pointer `> 0.45 m` from cat skin & not pressed | Normal | `TouchPhase::None` | Normal ambient gaze/blinks |
| **Hover / Approach** | Pointer ray within `0.45 m` capsule around cat head/body, not pressed | Normal | `TouchPhase::Approach { dist_m, approach_speed_mps, nearest_zone, cursor_world }` | Pre-contact anticipation (§3.3) |
| **Pressed on Cat (Stroke / Scratch)** | `pointerdown` hits opaque `Cat_Body` (NOT shells/cards/whiskers) | **Locked** (`controls.enabled = false` / skip orbit drag; Right-drag or Alt+drag still orbits) | `TouchPhase::Contact { zone, hit_local, normal_local, vel_local_3d, pressure, hold_s }` | Zone reaction + fur deflection + ripple/overstim |
| **Pressed Outside Cat** | `pointerdown` misses `Cat_Body` | Normal 360° orbit drag; short click `< 6 px` calls cat to floor point | `TouchPhase::None` | Floor ripple / call |
| **Release / Afterglow** | `pointerup` / `pointercancel` | Unlocked | `TouchPhase::Release { last_zone, duration_s }` | `1.0–2.5 s` decay tail (e.g., happy lean settles, tail uncurls, slow-blink gratitude if `overstim <= 1`) |
| **Dock `[Pet]` / Key `[P]`** | Button click / keyboard | Normal | Calls **`gentle_chin_greet()`** (0.9 s simulated gentle chin rub, **NOT** `brush_stroke + slow_blink`!) with `1.8 s` anti-spam cooldown | Respects `overstim_stage`, refuses & shows warning cue if `stage >= 4` or `disengage_timer_s > 0` |
| **Separate `[Slow Blink]` / `[Brush]`** | Explicit actions only | Normal | `slow_blink()` gated on `overstim_stage < 2 && disengage <= 0`; `brush_stroke()` obeys zone & adds stim | Never bundled into `Pet` |

---

### 3.2 Accurate 3D Anatomical Touch-Zone Classifier (`Cat_Body` Only)

1. **Raycast contract:** Cast ray **strictly against opaque `Cat_Body`** (single source geometry; ignore `Cat_FurProxy` shells, `Cat_FurCards`, `Cornea`, `Whiskers`). On WebGL2 and wgpu, map `hit` triangle's **dominant bone weight + cat-local hit coordinate + outward surface normal** (using current pose skinning or per-bone capsule fallback in `cat-desktop` CPU hit-test against `globals[bone_idx]`).
2. **Expanded `PetZone` enum (`#[repr(u8)]`, backwards-compatible codes `0..=7` + new `8..=10`):**

| Code | Zone | Bone(s) + Local-Space Test | Notes |
|---:|---|---|---|
| 0 | `None` | miss | — |
| 1 | `Chin` | `Head` / `Jaw` lower hemisphere (`n.y < -0.25` in Head local, ventral to muzzle) | Classic sweet spot; includes throat latch |
| 2 | `Cheek` | `Head` lateral sides (`abs(n.x) > 0.45`, cheek/jowl pads, zygomatic arch) | Scent-gland bunting zone |
| 3 | `Forehead` | `Head` dorsal-anterior (`n.y > 0.35`, between eyes to inter-ear plane) | Affiliative bunting & slow-blink squint |
| 4 | `Back` | `Spine2..Spine5` dorsal/upper flank (`n.y > -0.10`, posterior to scapula) | High sensitivity to speed & against-fur direction |
| 5 | `TailBase` | `Pelvis` / `Spine6` / `Tail1` dorsal (`d < 0.055 m` from `Tail1.head`, `n.y > 0.0`) | Triggers **elevator-butt** reflex, sharp hyperesthesia threshold |
| 6 | `Belly` | `Spine1..Spine5` ventral (`n.y < -0.45`) or `Pouch_Belly` | Accessible during `SideSprawl`, `BellyUp`, or low camera angle; **strictly trust-gated** |
| 7 | `Paws` | `Carpus/ForeDigits_*`, `Metatarsus/HindDigits_*`, distal `Forearm`/`Shin` | Distinct from Belly! Pull-away/flick reflex |
| 8 | `Ears` | `Ear_L`, `Ear_R` | Sensitive flick / head-shake if poked rapidly; gentle ear-base scratch welcomed at trust ≥ 0.45 |
| 9 | `NeckChest` | `Neck1..Neck3`, `Sternum` ventral ruff | Loves scritches at trust ≥ 0.35; purr + kneading trigger |
| 10 | `TailShaft` | `Tail2..Tail8` | Almost universally disliked — annoyed wrap-away / whip |

---

### 3.3 Pre-Contact Hand/Cursor Anticipation & Sniff Protocol (`MED`)

Real cats inspect an approaching hand before allowing contact. Compute distance `d` from cursor world ray (projected onto the sphere around `Head.world_pos` / nearest body point) and approach velocity `v_app = -d(d)/dt`:

| Distance Band (scaled to cat height `H = 0.26 m`) | Condition | Cat Behavioral Response | Bone / Face Targets |
|---|---|---|---|
| **Far (`d > 0.45 m`)** | Hovering elsewhere | Passive curiosity | Subtle ear azimuth scan toward cursor; eyes glance briefly (`±12°` max) |
| **Notice (`0.22 m < d <= 0.45 m`)** | Slow (`v_app < 0.35 m/s`) | Alert curiosity | `Eyes` track cursor smoothly; `Head + Neck1..3` turn up to `±48°` yaw / `±24°` pitch; `Ear_L/R` swivel forward (`+12°` pitch); `whisker_spread → +0.35` |
| **Sniff Presentation (`0.05 m < d <= 0.22 m`)** | Slow approach from front/side (`dot(to_hand, cat_fwd) > -0.2`), `overstim <= 1`, `trust >= 0.22` | **Inviting sniff & consent test** | Cat shifts head **+18–30 mm toward hand** (`ActionClip::SniffHand`), nostril/muzzle micro-bob (`4–6 Hz` sniff rhythm for `0.6–1.4 s`), whiskers push forward (`+0.80`), brief `0.8 Hz` tail question-mark rise. If trust ≥ 0.55 and user holds still `> 0.7 s`, cat **initiates head-bunt** into cursor! |
| **Wary / Shy (`0.05 m < d <= 0.22 m`)** | Looming from directly above (`n_approach.y > 0.75`) or `trust < 0.22` or `overstim >= 2` | Defensive flinch/track | Head pulls back `-15–25 mm` & tucks chin; ears angle outward `18–35°`; pupils dilate (`+0.25`); eyes lock onto hand (`omega = 24`) |
| **Startle Strike (`d <= 0.22 m`)** | Fast lunge (`v_app > 1.1 m/s` at `trust < 0.80`, lowered threshold by `neuroticism`) | Instant recoil / startle | `Ear_L/R` flatten (`0.75`), crouch drop `-25 mm`, pupil `+0.45`, soft hiss if `neuroticism > 0.55`, `disengage_timer_s = 8–14 s` |

---

### 3.4 Stroke Velocity, Direction (With-Fur vs Against-Fur) & Pressure (`MED` / `GUESS`)

Replace 2D screen-delta direction with a true **3D fur-grain dot product**:
1. At contact point `p`, obtain local **fur flow tangent `T_fur`** (unit vector pointing head → tail along dorsal spine & back-downward along cheeks/flanks; read directly from `fur_groom_flow.rg` tangent-space map or analytic bone-axis direction per zone).
2. Project 3D cursor velocity `v_3d` onto the surface tangent plane at `p`: `v_t = v_3d - dot(v_3d, N) * N`, speed `s = |v_t|` in `m/s` (body-scale normalized).
3. Compute grain alignment: `g_align = (s > 0.02) ? dot(v_t / s, T_fur) : 0.0` (`+1.0` = smooth **with fur**, `0.0` = **cross-grain/hold**, `-1.0` = **against fur**).

| Axis | Band | Multiplier on `stim_delta` | Multiplier on `valence / trust` | Physical / Visual Effect |
|---|---|---|---|---|
| **Direction `g_align`** | **With fur** (`+0.35 .. +1.0`) | `1.00×` | `1.15×` | Fur lays flat, `coat_gloss += 0.06`, cat leans/melts into stroke |
| | **Stationary scritch / wiggle** (`s <= 0.06` on `Chin`/`Cheek`/`Forehead`/`Neck`) | `0.75×` | `1.25×` | Micro-circular chin/cheek rub; optimal bonding mode |
| | **Cross-fur** (`-0.25 .. +0.35`, `s > 0.06`) | `1.45×` | `0.60×` | Slight sideways ruffling |
| | **Against fur** (`-1.0 .. -0.25`, `s > 0.06`) | **`2.40×`** (except `Chin` ventral `1.2×` — cats love upward chin scratches!) | **`-0.40×`** (net annoyance!) | Guard hairs lift (`shell_ruffle`), **instant `back_skin_ripple` micro-twitch** on `Back`/`TailBase`, ears twitch back `-15°` |
| **Speed `s` (`m/s`)** | **Too light / static hover** (`< 0.03`) | `0.30×` | `0.40×` | Gentle hand presence |
| | **Sweet spot** (`0.06 .. 0.30`) | `1.00×` | `1.20×` | Deep purr harmonics (`26–28 Hz` + chest rumble) |
| | **Brisk** (`0.30 .. 0.65`) | `1.0 + 2.2*(s - 0.30)` | `0.35×` | Rapid petting raises arousal (`+0.06/s`), purr stops earlier |
| | **Frantic scrub** (`> 0.65`) | `min(6.0, 1.77 + 6.0*(s - 0.65)^2)` | **`-0.80×`** | Triggers fast escalation to Stage 3–5 + startle check |

*Fur deflection contract:* Push `FurStroke3D { bone_idx, local_pos[3], local_dir[3], strength, against_grain, age_s }` (ring buffer 16) into the WebGL2/WGSL shell/card uniform buffer to visibly part & ruffle fur right under the moving cursor and relax via spring lag (`tau = 0.8–2.2 s`).

---

### 3.5 Per-Zone Tactile Reaction Matrix (Bone Targets, Facial, Tail, Audio & Physiology)

All angles are **additive procedural offsets** layered on top of base idle/sit/loaf/nap poses in `SkeletonPlayer` / WebGL2 `stepWorld` (never overriding base breathing or paw grounding):

| Zone | Trust Gate | Body & Spine Response | Head / Neck / Ears / Eyes | Tail (`Tail1..8`) | Audio & Special Reflex | `zone_stim_gain` |
|---|---|---|---|---|---|---:|
| **`Chin`** | None (loved) | Sternum lifts `+6 mm`, weight leans slightly forward | `Head` tilts **up `+18°–26°`**, rolls `+8°–14°` exposing throat, **pushes toward hand side**; eyes `0.18–0.28` bliss squint (`~65%` upper + `~35%` lower cheek lid); ears softly neutral-forward | High soft J-curve (`elev 0.78`, `curl 0.60`, slow `0.6 Hz` tip sway) | Strong purr `0.86–0.98`, soft chirp at contact | `0.30` |
| **`Cheek`** | None (loved) | Shoulder shifts `±10 mm` toward contact side | **Asymmetric cheek lean-in** (`±18°–28°` yaw & `±14°` roll **toward `hit_local.x` sign**), lip/whisker pad slides along cursor (scent-gland marking); eyes half-closed (`0.22–0.32`) | Upright question-mark (`elev 0.86`, `curl 0.65`) | Purr `0.88–0.98`, optional **forearm knead** if seated & `trust >= 0.50` | `0.32` |
| **`Forehead`** | None (loved) | Slight front-paw brace (`-4 mm` drop then `+5 mm` push up) | **Closed-eye bunting** (`ActionClip::HeadBunt`): forehead presses **up/forward** into cursor (`Head` pitch `-10° → +12°` rhythmic pulse), **both eyes fully closed (`0.04`)**, ears fold gently soft-outward (`-8°`) out of the way | Elevated steady greeting (`elev 0.84`, `curl 0.55`) | Purr `0.85–0.95` + occasional soft trill | `0.38` |
| **`NeckChest`** | `>= 0.35` (else shy tuck) | Chest opens forward; alternating **biscuit kneading** (`Carpus/ForeDigits` 1.1 Hz) if `trust >= 0.55` | Slight chin raise (`+10°`), relaxed ears, eyelids `0.30–0.45` | Elevated relaxed (`0.72`) | Deep rhythmic purr `0.78–0.92` | `0.42` |
| **`Ears`** | `>= 0.45` (gentle base only) | Still | Gentle base rub: ear flattens *softly* under finger then springs back; poke/tip tap: crisp **ear flick + quick `300°/s` head shake** (`±24°` roll x3) | Slight tip flick | Stop purr briefly on tip poke | `0.60` (base) / `1.45` (tip) |
| **`Back`** | None (speed/dir sensitive) | Slight dorsal press then subtle rise along hand pass | Alert/content (`eyelid 0.62–0.85`); ears swivel slightly back toward moving hand (`-10°` per pass) | Horizontal-up (`0.58`), sway speeds up with `stim` | Moderate purr `0.50–0.72` (only `with-fur` & `overstim == 0`) | `0.82` |
| **`TailBase`** | Brief reflex at `>= 0.25` | **Elevator-butt lordosis arch**: `Pelvis` lifts **`+22–38 mm`**, `Spine4..6` concave-to-convex peak, forequarters dip **`-10–16 mm`**, hind heels rise slightly on toes! | Head drops/turns back glancing (`±22°`), eyes wide-blink (`0.55 → 0.85` as stim rises) | **Vertical flagpole (`elev 0.96`, `curl 0.18`)** quivering gently at `6–9 Hz` root buzz, then transitions to sharp lash as stim crosses Stage 3 | Brief excited trill/chirp, then **fast hyperesthesia climb**! | `1.20` (spikes to `1.85` after 3 s continuous!) |
| **`Belly`** | **Trust-gated!** `< 0.78` = trap/swat; `0.78–0.89` = cautious limit; `>= 0.90` = earned bliss (breed-scaled!) | **Low trust / trap:** rapid C-curl roll onto side, **forepaws wrap/hook cursor** (`GentlePawPush` / play-swat), **hind `Femur/Tibia` bunny-kick burst** (`5–7 Hz` mock pedal if `trust < 0.55` or `predatory_energy > 0.55`)! **High trust:** relaxed melt-open (`+6 mm` breath swell, paws open) | Low trust: pupils dilate to **`0.88–0.95`**, ears flatten (`0.55–0.85`), whiskers pin back (`-0.75`). High trust: slow-blink (`0.18–0.35`) | Low trust: sharp floor thump (`2.4 Hz`, `amp 0.85`). High trust: loose curl | Low trust: **NO purr**, `HissSoft` / warning chirp-huff on repeat; high trust: soft purr `0.62–0.78` | **`2.90` low-trust → `0.58` high-trust** |
| **`Paws`** | `>= 0.82` (or `>= 0.65` for `Ragdoll`/agreeable > 0.75) | Weight shifts to opposite leg | **Annoyed pull-away!** (`ActionClip::PawPullAway`): touched paw lifts **`+32 mm`**, tucks sharply behind/under chest (or shakes off at `8 Hz` `±18°` wrist flick); cat glares down at hand with slight ear angle (`-18°`) | Brief annoyed twitch (`1.4 Hz`) | Purr drops out, quiet huff; NO bunny-kick (distinct from Belly!) | **`1.85` low-trust → `0.52` high-trust** |
| **`TailShaft`** | `>= 0.88` (barely tolerated) | Pelvis rotates away slightly | Glances sharply over shoulder (`±55°–85°` head+neck turn toward hand), ears back (`0.42`) | **Tail curls tight away / whips free** out of cursor path (`±45°` whip) | Purr stops instantly; warning chirp | **`2.15` low-trust → `0.90` high-trust** |

*(Note on `Belly` & `Paws` vs `cat-core/src/lib.rs:513`:)* **`is_social` MUST be gated** on `zone_is_affiliative && overstim_stage <= 1 && !against_grain` — never unconditional `|| self.sensory.petting`!

---

### 3.6 Gradual 6+1 Stage Overstimulation Cascade with Schmitt-Trigger Hysteresis (`MED`)

Replace single thresholds (`physiology.rs:343`) with **enter / exit hysteresis pairs** so the cat never chatters between stages, and wire **every single stage** visibly in 3D, procedurally, and in audio:

| Stage | Enter `load >=` | Exit `load <` | Physical & Procedural Signature (Visible in 3D!) | Ear / Eye / Tail Targets | Audio Response | Brain / Boundary Behavior |
|---:|---:|---:|---|---|---|---|
| **0** | `0.00` | — | Relaxed, zone-appropriate bliss (lean-in, bunt, elevator-butt, knead) | Ears neutral-forward, soft squint (`0.18–0.72`), upright/relaxed tail (`0.4–0.8 Hz`) | Full warm `26–28 Hz` purr (`0.50–0.98`) + breath modulation | Normal social bond gain; `slow_blink` accepted |
| **1** | `0.38` | `0.30` | **Purr pause & subtle stiffen:** micro-freeze (`body_tension +0.18`), breathing pauses 1 beat then speeds (`+4 BPM`), lean-in stops | Ears swivel **`-12°` outward**, eyelids widen slightly (`0.78`), tail stops gentle sway (eerie stillness!) | Purr **fades over 0.25 s** (not instant hard `.snap(0.0)`) into quiet alert breath | Trust/affection gain freezes to `0.0`; user gets early readable "enough soon" tell |
| **2** | `0.52` | `0.44` | **Skin ripple (feline hyperesthesia wave):** traveling dorsal wave along `Spine2→Spine5` (`2.2 Hz` pulse, `±4.5 mm` skin-proxy displacement + `fur_shell` ripple normal perturb), shoulder micro-shrug | Ears **`-24°` splayed** (`ear_flatten 0.38`), pupils dilate `+0.15`, tail tip gives discrete **periodic thump** (`1.1 Hz`, distal `Tail6..8`) | Silence + subtle cloth/fur rustle foley (`SkinRipple` tick) | `warning_cue`: `"Back fur ripples along her spine"` |
| **3** | `0.65` | `0.57` | **Tail lash:** full-length nonlinear whip wave (`tanh(2.0*sin)`, `Tail1..8` `1.9 Hz`, `amp 0.65`, floor thump foley at extrema!), skin ripple continues at `0.65×` | Ears angled **`-36°`** (`ear_flatten 0.56`), whiskers pull back (`-0.42`), **pupils `+0.30`** | Periodic low **tail-thump foley** | `SeekPlayer` invalidated (`brain.rs:1734`); `warning_cue`: `"Tail lashes briskly against the floor"` |
| **4** | `0.78` | `0.70` | **Airplane ears & glare:** ears flatten laterally/back **`-52°` (`ear_flatten 0.80`)**, `Head + Neck1..3` **turn sharply toward the offending hand** (up to `±85°`!), body crouches `-18 mm` tense (`body_tension 0.82`) | Whiskers pinned flat (`-0.80`), wide locked gaze (`eyelid 0.98`, **`pupil +0.52`**), `Tail` whips hard (`2.5 Hz`, `amp 0.88`, `puff 0.32`) | Soft warning **growl/huff** (`0.25` gain) or sharp nasal exhale | `slow_blink` ignored; `warning_cue`: `"Airplane ears — staring at your hand"` |
| **5** | `0.89` | `0.81` | **Gentle warning nibble OR soft paw swat:** if hand is near `Head/Neck/Belly`, **`ActionClip::WarningNibble`** (head snaps to cursor `0.18 s`, `Jaw` opens `16°`, closes gently over air/hand, *no harm*, pulls back `0.25 s`, **stops cleanly**); if on `Back/TailBase/Paws`, **`ActionClip::GentlePawPush`** (single quick soft paw tap toward cursor `0.35 s`) | `ear_flatten 0.92`, `tail_puff 0.52`, pupils max `0.94`, quick shoulder roll away | Short **air-puff / `HissSoft` / soft chirp-bark** (`vocal_cooldown 6 s` — **NOW fires on overstim, not just startle!**) | Adds `disengage_timer_s = 4.0` if user releases immediately (cat forgives fast!); escalates to Stage 6 if user keeps touching `> 0.6 s` |
| **6** | `0.96` | `0.86` | **Walk away & cool-off:** immediate `IntentionKind::Retreat` **cancelling any `purr_timer` / `Happy_Purr` immediately**, crisp `RETREAT_SPEED = 0.38–0.50 m/s` trot away from cursor (1.0–1.5 m or far anchor), sits facing slightly away, runs **displacement `GroomFace` (`4.0–6.0 s`)** to shake off stress! | `ear_flatten 0.96 → 0.40` during groom, `tail_puff 0.72`, `tail_elevation 0.22` | Soft `HissSoft` (if `neuroticism > 0.45` or repeated belly trap) then calming `GroomLick` foley | `disengage_timer_s = 14–20 s` (longer for `GentleBoundary`). Refuses pets during retreat (turns away / ignores), **never punishes permanently** (zero-guilt rule preserved; decays naturally to Stage 0 in ~65 s or faster after displacement groom!) |

**Anti-spam recovery rule:** Displacement `GroomFace` after retreat accelerates `stimulation_load` decay by `2.2×` (`tau_eff ≈ 25 s`), visually rewarding the user for giving the cat space!

---

### 3.7 Per-Breed Sensitivity & Fix for the 3-Way Breed-ID Mismatch

Fix `BREED_DEFS` (`build_v3_studio_card.py`), `BREED_SPECS` (`crates/cat-desktop/src/assets.rs`), and `game.rs:540-547` so **all 9 visual breeds** resolve to exact matching `BreedArchetypeId` (plus optional per-breed tactile modifiers in `BreedBehaviorProfile`):

| Visual Breed (9) | Recommended Core Archetype (`types.rs`) | Boundary Temperament (`stim_p` / `belly_gate` / `elevator_butt`) |
|---|---|---|
| `01_ragdoll` | `Siamese` (or new `Ragdoll` profile) | Floppy plush tolerance (`0.72×`, `belly_gate = 0.68`, high knead rate) |
| `02_bsh_blue_white` | `BritishShorthair` (`7`) | Dignified moderate-short fuse (`1.05×`, `belly_gate = 0.88`, prefers chin/cheek over lap/belly) |
| `03_blh_cream_white` | `BritishShorthair` (`7`) | Plush gentle (`0.92×`, `belly_gate = 0.82`) |
| `04_ginger_tabby` | `OrangeMackerelTabby` (`0`) | Bold sunny lover (`0.82×`, `belly_gate = 0.76`, huge elevator-butt!) |
| `05_persian_oddeye` | `SolidBlack` (`4`) / `BritishShorthair` (`7`) | Calm cloud (`0.85×`, `belly_gate = 0.78`, quick slow-blink) |
| `06_golden_tabby` | `ClassicBrownTabby` (`1`) | Steady hunter (`0.93×`, `belly_gate = 0.85`) |
| `07_tuxedo_longhair` | `Tuxedo` (`2`) | Spirited (`0.90×`, `belly_gate = 0.84`, playful belly trap!) |
| `08_silver_chinchilla` | **`RussianBlue` (`5`)** *(previously unreachable!)* | Shy introvert (`neuroticism = 0.74`, wary pre-contact sniff, `belly_gate = 0.92`, deepest purr once earned) |
| `09_seal_himalayan` | **`Calico` (`3`)** *(or add `GentleBoundary` quirk — previously unreachable!)* | Crisp boundaries (`1.21×`, faster Stage 2–5 tell, `18 s` disengage) |

*(Fixing `game.rs:540-547` to call `BreedArchetypeId::from_u8(core_idx)` directly aligns Desktop and Web 1:1 with `cat-wasm/src/lib.rs:174`.)*

---

## 4. Exact Code & Data Contracts for Implementation

### 4.1 `cat-core` Upgrades (`types.rs`, `physiology.rs`, `biomechanics.rs`, `brain.rs`, `lib.rs`)

```rust
// types.rs: extend SensoryInput (or add TouchInput3D alongside legacy 2D shim)
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub enum TouchPhase { #[default] None, Approach, Contact, Release }

#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct TouchSample3D {
    pub phase: TouchPhase,
    pub zone: PetZone,          // 0..=10 (adds Ears=8, NeckChest=9, TailShaft=10)
    pub dist_m: f32,            // world distance from cursor/hand to nearest skin point
    pub approach_speed_mps: f32,// positive = moving toward cat
    pub stroke_speed_mps: f32,  // tangential surface speed (m/s)
    pub grain_align: f32,       // -1.0 against fur .. +1.0 with fur
    pub hit_side_x: f32,        // -1.0 cat's left .. +1.0 cat's right (drives cheek lean-in!)
    pub hit_local: [f32; 3],    // cat-local contact point
    pub stroke_dir_local: [f32; 3],
    pub approaching_from_above: bool,
}

// types.rs: extend ActionClip with tactile clips
// Add: SniffHand, CheekLean, ElevatorButt, PawPullAway, BellyTrapKick, WarningNibble, HeadShake

// types.rs: extend FoleyKind / VocalKind
// FoleyKind add: TailThump, SkinRipple, RuffHuff
// VocalKind add: PurrPauseHuff (optional) or fire existing HissSoft on overstim stage >= 5
```

- **Fix `lib.rs`:**
  - `step_live_core()` line `513`: replace `is_social: brain_out.is_social || self.sensory.petting` with `is_social: brain_out.is_social || (self.touch.phase == TouchPhase::Contact && self.physiology.overstim_stage() <= 1 && is_affiliative_zone(self.touch.zone, self.physiology.trust) && self.touch.grain_align >= -0.25)`.
  - `slow_blink()` line `281`: reject / no-op when `overstim_stage >= 2 || brain.disengage_timer_s > 0.0`, add `4.0 s` cooldown to prevent spam.
  - `brush_stroke()` line `289`: route through `apply_pet` with `PetZone::Back`, `speed = 0.25`, `grain_align = 1.0`, and `0.8 s` cooldown (no free unconditional `-0.01` exploit).
- **Fix `physiology.rs`:**
  - Store `overstim_stage: u8` statefully with the Schmitt-trigger enter/exit table in §3.6 (do not compute statelessly every call).
  - Separate `Chin`, `Cheek`, `Forehead`, `NeckChest`, `Ears`, `Back`, `TailBase`, `Belly`, `Paws`, `TailShaft` match arms in `apply_pet()` and multiply by `grain_mult` + `speed_mult` (§3.4).
  - Track `tailbase_dwell_s` so `TailBase` starts blissful (elevator-butt) and ramps gain `1.20 → 1.85` after `3.0 s` continuous stimulation.
  - Boost `STIM_HALF_LIFE_SECS` decay by `2.2×` while `brain.intention == Retreat && brain.action == GroomFace`.
- **Fix `biomechanics.rs`:**
  - Replace `.snap(0.0)` at `660` with fast damped taper (`omega = 14.0`, ~`0.25 s` fade).
  - Keep `back_skin_ripple` active at Stage 2 (`0.35–0.95`), Stage 3 (`0.25–0.65`), and low flicker during Stage 4 contact (currently inverted/zeroed at Stage 2 & 5–6!).
  - Export **zone-driven procedural targets** in `CatVisualSnapshot`: `head_lean_x`, `head_pitch_add`, `head_yaw_to_hand`, `spine_arch_lordosis` (`TailBase` elevator-butt), `paw_pull_away_mask` (`u8`), `skin_ripple_pos_01`, `jaw_open`, `ear_airplane_deg`, `tail_whip_phase`, `purr_taper`.
- **Fix `brain.rs`:**
  - Trigger `WarningNibble` or `GentlePawPush` at Stage 5 (`0.35–0.45 s`), `Retreat` at Stage 6 with **immediate cancellation of any frontend `purrTimer`**.
  - Fire `VocalKind::HissSoft` on Stage 5/6 repeated boundary violation (when `neuroticism > 0.40` or `zone == Belly && trust < 0.65`), not solely on `startle_hit`.
- **Fix `cat-wasm/src/lib.rs`:** Add `cat_set_touch_3d(phase, zone_id, dist_m, approach_spd, stroke_spd, grain_align, hit_side_x, hx, hy, hz, dx, dy, dz)` (retaining `cat_set_pointer` as thin 2D wrapper). Remove the diverged JS mirror stub or compile a minimal deterministic overstim mirror into `createCspSafeCatBrain()` so CSP fallback never claims endless bliss.

### 4.2 Additive Procedural Layer in `SkeletonPlayer` (`cat-desktop`) & `stepWorld` (WebGL2)

Apply **strictly after** clip sampling + crossfade, **before** world-matrix skinning (undo deltas before `mixer.update(dt)` in Three.js as already patterned at `build_v3_studio_card.py:1654-1658`):
1. **Base clip** (`Idle_LookAround`, `Sit_Loaf`, `Flop_Melt`, `Walk_*`, etc.).
2. **Pre-contact aim / SniffHand** (`Eyes` → `Ear_L/R` → `Head` → `Neck1..3`, up to `±55°` approach / `±85°` glare at Stage 4).
3. **Zone reaction pose additive** (`Chin` tilt-up, `Cheek` side lean toward `hit_side_x`, `Forehead` bunt pulse, `TailBase` elevator-butt pelvis lift + fore-dip + flagpole tail, `Belly` C-curl + bunny-kick, `Paws` lift-tuck-shake).
4. **Overstimulation cascade override** (Stage 2 spine wave + fur-ripple uniform, Stage 3 nonlinear `Tail1..8` lash + thump event, Stage 4 airplane ears + glare + pupil override, Stage 5 `Jaw` air-nibble or `GentlePawPush`, Stage 6 immediate cancel → `Retreat` trot).
5. **Eyelid dual-lid aperture** (upper + lower cheek squint + nictitating peek from `snap.cat.eyelid_open` & `blink_mode`, **never** hard-coded `-74°*sin`).
6. **Shader uniform hook (WebGL2 + WGSL):** pass `uSkinRipple (amp, spine_pos, phase, time)` and `uFurStrokes[16]` to `Cat_FurProxy` / `Cat_FurCards` vertex & fragment shaders so petting visibly parts hair strands and ripples dorsal fur along the spine.

---

## 5. Automated Verification Plan (`Done when` Assertions)

Add deterministic tests in `crates/cat-core/src/physiology.rs`, `brain.rs`, `biomechanics.rs`, and headless checks in WebGL2 / wgpu:

1. **No spam-click exploit:** 40 calls to the Dock `Pet` action (`0.25 s` apart, `zone = Cheek`) must **monotonically raise `stimulation_load`** (never pin near `0.0`), hit Stage 1+ before trust reaches `0.60`, and never hit `trust = 1.0` in `< 60 s`.
2. **Direction sensitivity:** Identical `speed = 0.25 m/s` on `Back` with `grain_align = -0.8` (against fur) must accumulate `≥ 2.2×` more `stimulation_load` and produce negative `valence` delta compared to `grain_align = +0.8` (with fur).
3. **Pre-contact sniff vs startle:** Slow approach (`dist = 0.14 m`, `v_app = 0.18 m/s`, front) emits `SniffHand`, forward whiskers (`>= 0.70`), and head reach; fast approach (`v_app = 1.3 m/s`, `trust = 0.30`) flattens ears (`>= 0.60`) and enters `Retreat`.
4. **Zone differentiation:** Asserting distinct snapshot outputs for all 10 zones (`Chin` upward tilt + purr; `Cheek` sign-matched `head_lean_x`; `Forehead` `HeadBunt` + `eyelid <= 0.08`; `TailBase` `spine_arch_lordosis > 0.5`; `Belly` low-trust `BellyTrapKick` + `stim_rate > 4× Chin` vs high-trust bliss; `Paws` `PawPullAway`, distinct from `Belly`; `TailShaft` whip-away).
5. **Overstimulation ladder & hysteresis:** Ramp `load` slowly `0.0 → 1.0 → 0.0`: verify exact strict progression `0→1→2→3→4→5→6`, zero flip-flop within `±0.03` around each threshold, `HissSoft` or `WarningNibble` at Stage 5, **immediate cancellation of `purr_timer`/`Happy_Purr`** at Stage 6 in both `cat-desktop` and WebGL2, and `2.2×` faster cooldown during `Retreat → GroomFace`.
6. **Raycast hygiene (WebGL2 & Desktop):** Clicking a transparent shell pixel misses (no false pet); clicking Belly/Paws/Chin/Cheek/Forehead/Back/TailBase/TailShaft/Ears/NeckChest classifies all 10 zones correctly at `0°`, `90°`, `180°`, `270°` orbit angles; dragging starting on `Cat_Body` streams continuous strokes while leaving camera orbit angle **unchanged** (`Δyaw == 0`).
7. **Cross-platform breed parity:** Every breed `0..=8` in `BREED_DEFS` and `BREED_SPECS` resolves to the exact same `BreedArchetypeId`, including `RussianBlue` (`5`) and `Calico`/`GentleBoundary` (`3`).
8. **Aversive `is_social` gate:** During low-trust `Belly` contact (`trust = 0.28`), `social_need` does **not** decrease and `affection` does **not** increase.
