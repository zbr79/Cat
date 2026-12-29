# 20 — Behavior & Motion Realism Test Blind Spots and Verification Proof Gates

**Audit Date:** 2026-12-29 | **Scope:** Read-only audit of `<REPO_ROOT>` (clean, zero repo edits) and `scripts/cat_3d_v3/verify_v3_card.py` + `build_v3_studio_card.py` + `03_morphs_rig_and_breed_gaits.py` | **Evidence labels:** `HIGH` (verified directly in source/tool output), `MED` (cited from peer board audits `#121`–`#126` or derived threshold), `LOW` (unmeasured estimate / heuristic budget).

---

## Executive Summary (`HIGH`)

Our verification pipeline reported `"ALL 10 V3 STUDIO CSP SCREENSHOTS VERIFIED WITH 0 ERRORS"` and **74/74 passing Rust tests** while shipping a **diagonal (wrong-order) walk**, **skating in-place turns**, **dead/unactuated idle eyes**, **dropped desktop signals**, and **robotic sinusoidal loops**. Every single gate tested *syntax, bounds, determinism, or single-frame absence of JS console errors* — **zero gates measured motion over time, bone kinematics, pixel deltas across frames, or whether downstream 3D renderers actually consume `cat-core` signals.**

| Defect That Shipped | Why Tests Passed (`HIGH`) |
|---|---|
| **Backwards/diagonal walk (`LH->RF->RH->LF`)** | No test inspects footfall phase order, ankle world trajectories, or `cat-desktop` `SkeletonPlayer::compute_skin_matrices` (`0` rig tests). `soak_30_days.rs` never touches `.glb` clips. |
| **Skating turns & backwards turn causality** | `verify_v3_card.py` never captures `Turn_Step`, never prints/asserts foot slip, and `build_v3_studio_card.py:1603-1613` spins `catGroup.rotation.y` immediately while paws step in place (`rest_p.copy()`). |
| **Dead idle eyes / static lids / uncoupled ears** | Neither `cat-desktop` (`0/31` `cat.*` micro-motion fields read) nor `studio3d` (`0/31` read from `cat-core`) drives `Eye_L/R`, `pupil_dilation`, `ear_left/right`, or `blink_mode`. Tests never perturb a signal and check bone/pixel change. |
| **92%–97% dropped `cat-core` signals** | `cat-desktop` reads **7/90 (`7.8%`)** fields (only **5** affect visuals/state; `2` are window-title text). `studio3d` reads **3/90 (`3.3%`)** directly (+ `7` `audio.*` fields while **muted**). `soak_30_days.rs` checks JSON *key presence* only, not downstream consumption. |
| **Robotic sinusoidal movement & CSP downgrade** | `verify_v3_card.py:57` prints `brainMode` without asserting `"rust-wasm"`, so CSP silently swaps in `createCspSafeCatBrain()` (only 4 drive keys, wrong enum casing). No entropy/autocorrelation or multi-frame clip capture exists. |
| **No CI enforcement at all** | `RULE_TABLE.md` marks every rule `"Runs In: ... CI"`, yet `.github/workflows/` **does not exist** in `<REPO_ROOT>`. |

---

## 1. Forensic Inventory of Current Blind Spots (`HIGH`)

### 1.1 `verify_v3_card.py` (112 lines) — Static Screenshot Smoke Check Masquerading as QA

| Line(s) | Observed Behavior | Blind Spot / Failure Mode Allowed |
|---|---|---|
| `12-16` | `EXACT_CSP` sets `script-src 'unsafe-inline' ...` with **no `'wasm-unsafe-eval'`**. | Forces `WebAssembly.instantiate` to throw and triggers silent fallback to `createCspSafeCatBrain()` (`build_v3_studio_card.py:1213-1224`). |
| `57-58` | Calls `pauseLoop(true)` and `print("BOOT OK:", dbg)` with **zero assertions**. | Never asserts `dbg.brainMode === "rust-wasm"`, `hasWasm === true`, expected clip list, or morph count. Prints and moves on. |
| `61-78` | Steps **1 single frame** (`stepFrames(1, 0.016)`) after `selectBreed` + `setPose('Idle_LookAround')`. | `setPose` sets `manualPoseTimer = 30.0` (`build_v3_studio_card.py:1480`), killing autonomous behavior. 1 frame cannot show blink, gaze saccade, ear radar, tail lag, or breathing. |
| `81-88` | Head macro captures step only **2 frames** (`0.032 s`) from load pose. | Zero chance of catching blink asymmetry, eye tracking, ear swivels, pupil dilation, or rigid-eyelid drift. |
| `91-102` | Walk captures jump directly to frame 58 (`stepFrames(58, 0.033)` = `1.91 s`), then print `st_bsh_w` / `st_tab_w` without assertions. | Single frozen snapshot hides footfall order (`LH->RF->RH->LF`), stride speed (`2.5–4.5×` slow, `#123`), toe-off ground plunge (`-7.0 mm` to `-11.2 mm`, `#123`), and frame-to-frame sliding. Only 1 breed (`BSH` + `Tabby`) checked; `7/9` breeds unverified mid-walk. |
| `61-102` | Zero captures of `Turn_Step`, `Eat_Drink`, `Happy_Purr`, `Sit_Loaf`, `Flop_Melt`, or any transition boundary. | Skating turns, backwards turn causality, petting interrupt pops, and blend-tree teleports are completely invisible. |
| `62,67,72,77,82,87,92,99` | Uses wall-clock `page.wait_for_timeout(120)` between frames. | Non-deterministic under SwiftShader load; never verifies deterministic fixed-timestep playback. |
| `109-111` | Exit code depends **only** on `page_errors or console_errors`. Prints `"ALL 10 V3 STUDIO CSP SCREENSHOTS"` though only **8** PNGs (`01`–`08`) are saved. | Any silent visual/behavioral bug with clean JS console exits `0`. Even the count string is stale/unverified. |
| Scope | Tests `sunbeam_cats_3d_live.html` (Three.js studio HTML) only. | Never launches or checks native Rust `cat-desktop` (`wgpu`) or verifies `cat-core` parity with the 3D scene. |

### 1.2 `crates/cat-core/tests/soak_30_days.rs` (935 lines) — Macro-Ethology Only, Zero Motion Proof

| Test / Lines | What It Actually Verifies | Blind Spot |
|---|---|---|
| `assert_snapshot_sane` (`14-114`) | Finiteness and `[0, 1]`/`[-1, 1]`/`[12, 52]` range bounds on drives, `x/y/vx/vy`, `pupil_dilation`, `eyelid_open`, `breathing_bpm`, `coat_gloss`, `body_tension`, time, and audio scalars. | Does **not** bound derivatives (`Δx/dt`, `Δeyelid/dt`, `Δear/dt`), entropy, or non-periodicity. A completely frozen cat (`eyelid_open = 0.88`, `gaze_x = 0.5` forever) passes `100%`. |
| `soak_30_days_bounded_deterministic_and_free_of_lockups` (`174-214`) | 30-day schedule using `40` live steps (`8 s`) + `advance_offline_secs(86400)` per day. Asserts `intentions.len() >= 3`, `anchors.len() >= 2`, determinism, and non-empty recap. | `99.99%` of simulated time is offline jumps skipping live ticks. Passing `intentions.len() >= 3` allows 10 of 13 intentions to be dead. No animation, bone, or transition check. |
| `soak_30_days_sleep_hours_stay_within_feline_ethology_range` (`217-283`) | Hourly offline ticks; checks daily sleep hours in `10..=17/18h` and `seen_intentions.len() >= 4`. | Pure circadian counter; zero eye/ear/tail/REM-twitch/respiration dynamics verified. |
| `zero_guilt_five_day_absence_...` (`286-355`) | Hunger/thirst caps, trust/valence floors, `"Welcome back"` string, save restore. | Pure UI/wellness invariant. |
| `breed_behavioral_divergence_...` (`429-468`) | `siamese_vocals > british_vocals`, active/sleep hour ordering across 3 seeds. | Zero divergence checks for gait speed, stride, turn rate, body inertia, or head/ear dynamics across breeds. |
| `cat0_binary_save_restore_and_json_schema_...` (`860-934`) | `CAT0` roundtrip bit equality + `SCHEMA_SECTIONS` JSON key presence (`699-818`). | Proves `cat-core` *emits* 90 keys — **never verifies that `cat-desktop`, `cat-wasm`, or `studio3d` actually read or actuate any of them!** |

### 1.3 Full Workspace Test Audit (`74` `#[test]` Functions Total)

| Crate / File | `#` Tests | Coverage Scope | Critical Missing Coverage |
|---|---:|---|---|
| `crates/cat-core/src/{lib,types,genome,physiology,room,brain,biomechanics,save}.rs` + `tests/soak_30_days.rs` | `60` | Units, schema, save CRC, ethology bands, spring timestep independence (`biomechanics.rs:1054`), pupil/purr/blink/gaze/ear/tail/fur-stroke unit curves (`1134-1453`). | Zero tests for **3D kinematics**, foot-slip, footfall order, turn causality lag, or periodic/robotic entropy. Note `biomechanics.rs` checks *responses* to scripted inputs, never long-run idle autocorrelation. |
| `crates/cat-wasm/src/lib.rs` | `8` | Uninit errors, allocator, JSON smoke, breed switch, care/toy/pointer, offline catchup, save roundtrip, bad args. | Never validates JS/TS consumer parity, never runs under CSP, never checks `studio3d` HTML. |
| `crates/cat-desktop/src/lib.rs` | `6` | Numeric clamps (`20`), room mesh triangles (`36`), `serve_food`/`pet_cat` clip-name strings + `cat_pos.distance > 0.05` (`59`), hit-test ray (`96`), missing-asset `Err` (`106`), arrive-at-bowl clip string `"Eat_Drink"` (`114`). | **0 tests** call `SkeletonPlayer::compute_skin_matrices`, **0 tests** load a real `.glb`, **0 tests** check `cat-core -> bone` signal actuation, **0 tests** check paw height/slip/turn causality/teleport delta, **0 tests** verify rendered `wgpu` output! |
| `crates/cat-desktop/src/main.rs` `--render-proof` | `0` (CLI only) | Renders 4 **static** 960×540 panels (`86-151`): Morning Hero, Face CloseUp, 22 ticks into `serve_food()`, Golden Sunset Idle. | No side-profile walk stride, no footfall sequence, no turn sequence, no blink/eye motion sequence, no automated assertions, not invoked by any test or script. |
| `crates/cat-wasm/scripts/bundle_artifact.py` | `0` | Only checks bundled HTML avoids remote URL tags (`verify_bundled_html:100`). | Never runs Playwright, never tests WASM instantiation under CSP, never checks visual frames. |

### 1.4 Concrete Motion & Signal Bugs That Slipped Through (Line-Cited Proofs)

1. **Reversed / Diagonal Footfall Sequence (`HIGH`):** `03_morphs_rig_and_breed_gaits.py:804,849-852` computes `p = (ph + phase_off) % 1.0`, so touchdown (`p == 0`) occurs at `ph = (1 - phase_off) % 1.0`:
   - `BL` (`phase_off=0.00`) → `ph = 0.00` (`LH`)
   - `FR` (`phase_off=0.74`) → `ph = 0.26` (`RF`)
   - `BR` (`phase_off=0.50`) → `ph = 0.50` (`RH`)
   - `FL` (`phase_off=0.24`) → `ph = 0.76` (`LF`)
   - Actual sequence: **`LH -> RF -> RH -> LF`** (diagonal primate-like gait), **not** feline lateral sequence **`LH -> LF -> RH -> RF`** (caused by adding `phase_off` instead of subtracting it!).
2. **Skating `Turn_Step` & Backwards Turn Causality (`HIGH`):**
   - `03_morphs_rig_and_breed_gaits.py:940,945-958` keys `Head = (0, 0, 0)` in `Turn_Step` and plants stance paws at `rest_p.copy()` in local space while `build_v3_studio_card.py:1603-1613` spins `catGroup.rotation.y` at `2.55–3.30 rad/s` immediately on frame 1 (forcing stance paws to skate sideways across the floor!).
   - `cat-desktop/src/game.rs:433-468` does not even have `Turn_Step` — it transitions to `"Walk"` while rotating in place at `2.5–3.0 rad/s` (`speed_scale = 0.60–0.68`).
3. **Pure-Sine Robotic Idle & Fixed-Shape Blink (`HIGH`):**
   - `03_morphs_rig_and_breed_gaits.py:894-904` drives `Idle_LookAround` head yaw (`-38*sin(t) - 6*sin(3t)`), pitch, tilt, tail, ear twitches (`ph=0.16, 0.62`), and blinks (`ph=0.28, 0.78`) strictly periodically over `6.0 s`.
   - `build_v3_studio_card.py:1653-1701` never touches `Eye_L`/`Eye_R` bones, clamps head+neck yaw to `±0.45 rad` / `±0.32 rad`, and blinks with a symmetric `0.20 s` `Math.sin(blinkPhase * Math.PI)` (`1695-1698`) ignoring `cat-core`'s `blink_mode`, `eyelid_open`, `pupil_dilation`, `gaze_x/y`, and `ear_*`!
4. **Hard `z < 0.165` Cut + 1-Bone Toe-Off Plunge (`HIGH`):** `03_morphs_rig_and_breed_gaits.py:583` (`is_low = v_pos[:, 2] < 0.165`) and `809-810` (`toe_off = sstep01((s - 0.84) / 0.16); curl = 14.0 * toe_off` on ankle-pivoted paw bone; `-7.0 mm` to `-11.2 mm` plunge confirmed in `#123`).
5. **Broken CSP Fallback (`HIGH`):** `createCspSafeCatBrain()` (`build_v3_studio_card.py:817-854`) invents a fake `drives.energy` field not present in `cat-core`, emits lowercase `"stand"` / `"looking_around"` / `"eating"` strings instead of `cat-core`'s PascalCase enums, drops `80+` fields, and omits `pupil_dilation`, `eyelid_open`, `blink_mode`, `gaze_*`, `ear_*`, `tail_*`, `whisker_*`, `sleep_stage`, `intention`, and `anchor`.
6. **1-Track Flat Clip Mixer (`HIGH`):** `crates/cat-desktop/src/skeleton.rs:6-14` (`SkeletonPlayer`) holds only `current_clip` + `previous_clip` with linear crossfade, zero additive/procedural bone layers, zero foot-lock IK, and zero phase-matched gait blending.

### 1.5 `docs/QA_AND_SCALING.md`, `docs/RULE_TABLE.md` & CI Governance Blind Spots (`HIGH`)

- **`docs/RULE_TABLE.md` (14 active rules, 0 motion/realism/parity rules):** Every active check governs *repo hygiene* (secrets, `.env`, root allowlist, LF endings, doc caps, Win32 bans, anti-evasion regexes, `NO_2D_GAME_RE`). **Zero rows** gate: (a) kinematic invariants, (b) visual motion capture, (c) `cat-core -> renderer` signal coverage, (d) CSP/WASM parity, or (e) `cat-desktop` skeleton/GLB integration tests.
- **Unenforced CI Claims:** `RULE_TABLE.md:7-20` lists `"CI"` in `"Runs In"` for 12 rows, yet `.github/workflows/` does **not** exist in the repo — checks only run manually or on local pre-commit.
- **The `"2D Ban"` Paradox:** `repo_gate.py:57,206-211` enforces `NO_2D_GAME_RE` on `crates/cat-desktop/` to force 3D-only, yet no symmetric **3D signal-parity gate** existed — so the legacy 2D renderer (`crates/cat-wasm/web/renderer.js`) kept **`89/90 (98.9%)`** signal coverage while both 3D targets silently dropped to **`3.3%–7.8%`**.
- **Deferred Anti-Hidden-Faults Protocol (`docs/QA_AND_SCALING.md:5-12`):** Coverage (`cargo-llvm-cov`), mutation testing (`cargo-mutants`), boundary differential tests, and 100% fixture load checks are explicitly deferred (*"Do not install heavy machinery on Day 1"*). In `cat-desktop`, there is no `100%` `.glb` fixture-load test in `cargo test` (`missing_assets` only tests nonexistent paths).

---

## 2. Exact `cat-core` End-to-End Signal Coverage Audit (`HIGH`)

Machine-scanned across all **90 public fields** of `FrameSnapshot` (`crates/cat-core/src/types.rs:787-950`) against:
- **`cat-desktop`** (`crates/cat-desktop/src/**/*.rs`, native 3D Rust `wgpu`)
- **`web2d`** (`crates/cat-wasm/web/{app,renderer,audio}.js`, legacy 2D canvas)
- **`studio3d`** (`build_v3_studio_card.py`, interactive 3D WebGL HTML; `audio.update(snap)` forwards to `audio.js` while muted at line `1225`)

| Snapshot Struct | Fields | `cat-desktop` (3D Rust) | `web2d` (Legacy 2D) | `studio3d` (3D WebGL) | Actuated in 3D Bones/Pixels? |
|---|---:|---:|---:|---:|---|
| `TimeSnapshot` | `11` | `1/11` (`lamp_on`) | `11/11` | `0/11` | Only `lamp_on` in desktop; `sunbeam_*`, `sun_elevation_deg`, `ambient_lux`, `target_fps` dropped in both 3D targets. |
| `BreedSnapshot` | `16` | `0/16` | `16/16` | `0/16` | Both 3D targets use hardcoded static breed tables (`BREED_SPECS` / `BREEDS`), disconnected from `cat-core` genome. |
| `CatVisualSnapshot` | `31` | `2/31` (`anchor`, `posture`) | `30/31` (misses `body_tension`) | `0/31` | **0/31 micro-motion signals actuated in either 3D target!** Dropped: `pupil_dilation`, `eyelid_open`, `blink_mode`, `gaze_x/y`, `ear_left/right_angle`, `ear_flatten`, `whisker_spread`, `tail_elevation/sway/curl/puff`, `breathing_phase/bpm`, `rem_twitch`, `back_skin_ripple`, `coat_gloss`, `body_tension`, `overstim_stage`, `fur_strokes`, `sleep_stage`, `action`, `intention`, `x/y/vx/vy/facing_right`. |
| `DrivesSnapshot` | `11` | `2/11` (`hunger`, `trust` — title text only!) | `11/11` | `3/11` (`hunger`, `thirst`, `trust` — HUD bars only!) | **0/11** drive posture/expression/energy in either 3D target. |
| `RoomSnapshot` | `11` | `2/11` (`food_fill`, `water_fill`) | `11/11` | `0/11` | `food_kind`, `food_freshness`, `bowl_shallow`, `water_separated`, `fountain_active`, `toy_*`, `tray_tidy` dropped in both 3D targets. |
| `AudioSnapshot` | `7` | `0/7` | `7/7` | `0/7` direct (`7/7` via `audio.js`, **muted by default** at `:1225`) | Silent desktop (`0` audio engine); WebGL starts muted. |
| `RecapSnapshot` | `3` | `0/3` | `3/3` | `0/3` | All 3 dropped in both 3D targets (`status_line`, `offline_summary`, `warning_cue`). |
| **TOTAL** | **`90`** | **`7/90 (7.8%)`** (*`5` actuated, `2` title text*) | **`89/90 (98.9%)`** | **`3/90 (3.3%)`** (*HUD bars only; +`7` muted audio*) | **CRITICAL GAP: 0% of `cat-core`'s 31 expressive/pose/eye/ear/tail fields reach 3D.** |

> **Why static `grep` is insufficient alone:** Notice `drives.hunger` and `drives.trust` register as `"present"` in `cat-desktop` (`game.rs:515-525`) purely because they render inside `window_title()`. Gate 3 therefore pairs static schema completeness with **dynamic causal perturbation ("wiggle tests")**.

---

## 3. Linux VM Verified Tooling Reality (`HIGH`)

Checked live in this VM on 2026-12-29 — **design every gate around installed tools only:**

| Tool / Library | Status | Verified Detail & Gate Role |
|---|---|---|
| `cargo` / Rust | Installed (`/opt/cargo/bin/cargo`) | Runs `cat-core`, `cat-wasm`, `cat-desktop` kinematics + signal-parity tests (`cargo test`). |
| `python3` | Installed (`/opt/pyenv/shims/python3`) | Runs gate orchestrator, AST signal audit, kinematics verifier, contact-sheet assembler. |
| `playwright` + `google-chrome` | Installed (`playwright OK`, `/usr/bin/google-chrome`) | Runs headless WebGL2 (`--use-gl=angle --use-angle=swiftshader --enable-webgl --ignore-gpu-blocklist`). |
| `PIL` (Pillow) | Installed (`PIL OK`) | Contact sheets, motion strips, zoomed ankle crops, HUD annotations, frame-diff checks (no `numpy` needed!). |
| **`PyAV` (`av`)** | **Installed (`19.0.2`)** | **Encodes `libvpx` (VP8), `libvpx-vp9` (VP9), `libx264`; decodes `libvpx`, `libvpx-vp9`, AND `libtheora` (`cat_pupils.webm`/`.ogv`!). Replaces absent `ffmpeg` completely!** |
| `blender` | Installed (`~/.local/bin/blender`, 5.2) | Optional offline GLB bone/vertex inspection and rest-pose/rig audit. |
| `ffmpeg` / `ffprobe` / `numpy` / `cv2` / `scipy` / `matplotlib` / `imageio` | **Missing** | **Do not depend on these** in gate scripts; use pure Python `math`/`array`/`statistics` + `PIL` + `PyAV 19.0.2`. |

---

## 4. Concrete Automatable Behavioral & Motion Realism Proof Gates

All three gates must exit non-zero on failure, emit a machine-readable JSON report (for regression diffing), and run headless in this Linux VM without human interaction.

### Gate 1 — Numeric Kinematics & Dynamics Gate (`gate_kinematics.py` + `cat-desktop` Rust tests)

Run against **both** (a) **native Rust `SkeletonPlayer` + `GameWorld`** (loading the real `.glb` rig in `cargo test` via an asset-integration test) and (b) **Three.js WebGL runtime** via an expanded `window.__CAT_3D_DEBUG.sampleRigState()` hook exposing world-space bone positions/quats, eye/pupil/lid/ear/tail states, and **lowest skinned vertex Y** (or Blender Z) per paw group (`FL/FR/BL/BR`).

**Sampling contract:** Fixed timestep `dt = 1/30 s` (`0.033333 s`), zero wall-clock sleeps, **at least 60–360 frames per scenario**. Never force `manualPoseTimer` in autonomous scenarios.

| # | Metric / Invariant | Exact Mathematical Check (Cat Scale `W = 0.26 m`) | Pass Threshold | Defect It Catches |
|---|---|---|---|---|
| **K1** | **Stance foot-slip** | For each paw `k ∈ {LH, LF, RH, RF}` where `paw_tip_y[k,t] <= floor_y + 0.004 m` and `paw_tip_y[k,t-1] <= floor_y + 0.004 m`, compute horizontal displacement `s = hypot(x[t]-x[t-1], z[t]-z[t-1])` in **world space**. Report `p95` and `max`. Check **both** straight walks **and** `Turn_Step` pivots! | **`p95 <= 2.0 mm/frame` (`0.060 m/s`), `max <= 3.5 mm/frame`** @ 30 Hz | Skating turns, `speed_scale` mismatch, moonwalking `0.48×` clamp, drifting floor anchors. |
| **K2** | **Feline lateral footfall order** | Detect touchdown frames (`swing -> stance` crossing `floor_y + 0.005 m` after `>= 3` swing frames). Require `>= 3` full cycles. Extract cyclic order & inter-touchdown phase lags `Δφ`. | Cyclic sequence MUST be **`LH -> LF -> RH -> RF`** (fail on `LH -> RF -> RH -> LF`!), lateral couplet lag `0.15 <= Δφ(LH→LF), Δφ(RH→RF) <= 0.35`, diagonal interval `0.42 <= Δφ(LH→RH) <= 0.58`, duty factor **`dF >= dH`** and `0.55 <= d <= 0.78`. | Reversed diagonal walk (`03_morphs_rig_and_breed_gaits.py:849-852`). |
| **K3** | **Walk speed, stride & direct-register** | Over steady-state walk frames (after 0.5 s ramp), measure root speed `v`, stride length `S = v * T_cycle`, and distance between hind touchdown and prior ipsilateral fore touchdown (`direct_reg_err`). | `0.34 <= v <= 0.85 m/s` (breed-scaled), `S >= 0.24 m`, `|hind_td - fore_td| <= 0.045 m` (or `<= 0.06 m` for cobby BSH), stance track width `<= 0.065 m` (catches impaired `0.12–0.14 m` wide stance, `#123`). | `2.5–4.5×` slow walk, abnormal wide-stance, missing direct-register print. |
| **K4** | **Turn causality lag (6-beat cascade)** | Issue 90° and 180° turns from idle (`turnTo`). Record first frame `t_onset` where delta exceeds threshold from baseline: `eye_yaw > 3°`, `ear_lead > 4°`, `head_world_yaw > 8°`, `chest_yaw > 5°`, `root_yaw > 3°`. | **`t_eye <= t_ear <= t_head < t_root`**, head leads root by **`>= 120 ms` (`>= 4` frames @ 30 Hz)**, and peak `|head_yaw - root_yaw| >= 40°` before root finishes `50%` of turn. Fail if `Turn_Step` keeps `head_local_yaw == 0°`. | Backwards turn causality (root spins frame 1), `20.8°` yaw clamp. |
| **K5** | **Idle life entropy & non-periodicity** | Run **30 s (900 frames)** of autonomous idle (`manualPoseTimer == 0`, no pointer input). Collect time series: inter-blink intervals (IBI), `head_yaw`, `ear_L_angle`, `ear_R_angle`, `eye_yaw`, `eye_pitch`, `pupil_dilation`, `tail_tip_lat`, `chest_breath`. | - `>= 3` blinks, IBI std/mean **`CV >= 0.25`** (catches fixed 3.0 s timer), blink close-dur / open-dur ratio **`!= 1.0`** (`> 1.15` or `< 0.87`, catches symmetric `sin`).<br>- Normalized autocorrelation peak at lags `1.0 s..10.0 s` **`< 0.55`** for `head_yaw`, `ear_L`, `ear_R` (catches pure 6 s `sin(t)` loop!).<br>- Independent ears: `fraction(|ear_L - ear_R| > 3°) >= 0.10`.<br>- Alive eyes: `range(eye_yaw) >= 6°`, saccade-then-fixation ratio (`>= 30%` frames `< 0.5°/f` dwell, `>= 3` snaps `> 4°/f`).<br>- Non-zero breathing (`0.20–0.65 Hz` peak). | Dead idle eyes, fixed `sin(t)` robot loop, mirrored ears, symmetric 0.20 s blinks. |
| **K6** | **Zero posture / root teleport delta** | Step through transition matrix: `Idle -> Walk -> Turn90 -> Turn180 -> Stop -> Sit_Loaf -> Flop_Melt -> Idle -> Eat_Drink -> Pet` (plus breed switches). Measure per-frame max world bone pos jump `Δp_bone`, max local bone quat angle `Δθ_bone`, root `Δp_root`, root `Δyaw`. | `Δp_root <= 0.04 m/frame`, `Δyaw <= 0.15 rad/frame` (`~8.6°/frame`), `Δp_bone <= 0.035 m/frame` (`~1.05 m/s` except intentional pounce/blink/ear flick), **`Δθ_bone <= 0.25 rad/frame`** for torso/limbs/head (allow `<= 0.70 rad/frame` for eyelids/ears/whiskers). | Hard clip snaps, `setPose` teleports, undo-before-mixer glitches, unblended Euler flips. |
| **K7** | **Zero paw underground penetration & no floating stance** | Measure lowest **skinned toe/paw vertex** `y_min[k,t]` per paw (not just ankle joint!) relative to `floor_y`. (If vertex readback unavailable in WebGL, compute toe-tip world pos from ankle + `toe_len * paw_fwd_dir` as mandatory minimum, plus skinned vertex test in Rust/Blender!) | **`min(y_min) >= -1.5 mm`** across **all** frames of walk, turn, sit, eat, idle (catches `-7.0 mm` to `-11.2 mm` toe-off plunge!). During declared stance (`p in [0.10, 0.80]`), **`max(y_min - floor_y) <= 4.0 mm`** (catches floating paws). | Rigid 1-bone toe-off plunge, ankle-height mismatch, floating shadows. |
| **K8** | **Anti-evasion runtime guards** | Check metadata alongside K1–K7. | `dt <= 0.05`, `brainMode === "rust-wasm"` (unless running explicit `--allow-js-mirror` diagnostic), `frames >= min_frames`, zero `NaN`/`Inf` bone matrices, **consecutive active-motion PNG mean abs pixel diff `>= 0.5/255`** (fails frozen renders!). | Silent CSP fallback, paused render loop, skipped frames. |

**Rust integration test contract (`crates/cat-desktop/tests/kinematics_gate.rs` — spec):**
- Loads real cat `.glb` via `load_cat_glb` (fails if missing — closes the zero-fixture-load gap!).
- Steps `GameWorld` + `SkeletonPlayer::compute_skin_matrices` at `1/30 s` across `walk`, `turn`, `pet`, `eat`, `idle` and runs K1–K7 directly on the returned `[Mat4; MAX_BONES]` + vertex-weighted toe extremes.
- Note: must report `[FAIL]` loudly on current `HEAD` for K1 (`Turn_Step`/pivot slip), K2 (`LH->RF->RH->LF`), K4 (no head lead), K5 (0 eye/ear entropy), and K7 (toe-off plunge) — verifying the gate catches every known bug (*"test the tests"*, `QA_AND_SCALING.md:8`).

**Expanded debug hook required in studio/WebGL HTML (`window.__CAT_3D_DEBUG`):**
Add **4 read-only methods** (no mutating shortcuts during autonomous capture):
1. `sampleRig()`: returns `{ t, brainMode, anim, phase, rootPos, rootYaw, speed, targetPos, paws: {LH,LF,RH,RF: {ankle, toeTip, minY, inContact}}, bones: {Head,Neck1,Neck2,Chest,Pelvis,Eye_L,Eye_R,Eyelid_L,Eyelid_R,Ear_L,Ear_R,Tail1,Tail6}, pupilScale, snapSubset }`.
2. `setFixedDtMode(true)`: disables `rAF` + `Date.now()` clock drift, driving `cat_tick` and animation mixer from an explicit monotonic `simTimeMs`.
3. `captureCanvasPngBase64()` (or Playwright `page.screenshot(type="png")` into `BytesIO`): deterministic frame grab after `renderer.render(scene, camera)` + `gl.finish()`.
4. `perturbCoreSignal(fieldPath, value)`: used exclusively by Gate 3 wiggle tests (bypasses animations to isolate wiring).

---

### Gate 2 — Automated Contact-Sheet, Motion-Strip & Side-by-Side WebM Capture Pipeline

**Goal:** Every visual/motion claim must be backed by a **watchable `.webm` clip and annotated contact sheet** viewed via `view_file` **side-by-side against real-cat reference videos** *before* showing the user.

#### Why Offline Frame-Push + PyAV Beats `MediaRecorder` / Playwright Video (`HIGH`)
Under headless SwiftShader software WebGL, rendering 1280×720 takes ~`0.1–0.6 s/frame` (`2–10 fps` wall-clock). Using real-time `MediaRecorder` or Playwright `record_video_dir` produces choppy 3 fps variable-framerate stutters that disguise real motion timing. Instead:
1. Pause `rAF` and step deterministically by `dt = 1/30 s` (`gl.finish()` after each render).
2. Read canvas PNG bytes via `page.screenshot()` or `canvas.toDataURL('image/png')` into `PIL.Image`.
3. Encode a crisp constant-**30 fps** `.webm` directly via **PyAV 19.0.2 (`libvpx-vp9` or `libvpx`)** — zero `ffmpeg` binary and zero `numpy` needed!
4. Run `av.open(real_cat_webm)` to decode matched frames from the real-cat corpus for side-by-side `.webm` + contact sheets.

#### Canonical 5-Scenario Capture Matrix

| Scenario ID | Duration (`30 fps`) | Camera Angle | Paired Real-Cat Reference | What Reviewer Watches For |
|---|---:|---|---|---|
| `01_walk_side_low` | `4.0 s` (`120 f`) | Orthographic-like side profile + bottom-row **3× zoomed paw/floor strip** | `cat_walking_black.webm` (`00:00–00:04`) | Lateral sequence `LH->LF->RH->RF`, stride length, direct-register, zero toe-off plunge, scapula slide, shadow contact. |
| `02_turn_90_180` | `3.5 s` (`105 f`) | Elevated 3/4 + mini top-down yaw/paw inset | `cat_play.webm` turn segment | Eyes→ears→head lead before root yaw, zero skating feet during pivot, natural C-spine bend, fur/tail lag. |
| `03_idle_life_12s` | `12.0 s` (`360 f`, **no `setPose`**) | Front 3/4 hero + upper-right head macro inset | `cat_looking_finchen.webm` (`00:00–00:12`) | Non-periodic stillness + snaps, independent ear radar, eye saccades before head turns, breathing rib expansion, tail tip wave. |
| `04_pet_blink_macro` | `4.0 s` (`120 f`) | Head macro (tight face crop) | `cat_blinking.webm` (`00:00–00:04`) | Asymmetric slow-blink curve, lower-lid cheek squint, pupil dilation response, catchlight stability, ear fold & purr. |
| `05_eat_drink_transition` | `5.0 s` (`150 f`) | Front-left 3/4 including food/water bowls | `cat_eating_pair.webm` / `cat_lapping_slowmo.webm` | Walk→stop→turn→crouch continuity, head-down transition (no teleport), tilted bite/lap vs 4 Hz bob. |
| `06_native_wgpu_parity` *(P1)* | `2.0 s` (`60 f`) | Same hero + side angle from `cat-desktop --render-seq <dir>` | Side-by-side vs `01_walk_side_low` | Ensures Rust `wgpu` desktop matches WebGL motion & consumes the same `cat-core` signals. |

#### Three Required Artifacts Per Scenario
1. **`<id>_contact_sheet.png`:** `4×4` or `5×4` evenly spaced keyframes (scaled to `1920×1080` max so `view_file` stays sharp and cheap), plus **1 bottom zoomed paw-contact strip** on walk/turn sheets. Each tile stamps: `f### | t=1.23s | clip | slip=1.4mm | pawY=+0.2mm | head=+42° root=+8° | [LH● LF○ RH● RF●]` with red highlight (`#ff4444`) if any K1–K7 threshold fails!
2. **`<id>_3d.webm`:** Constant 30 fps VP9/VP8 `.webm` (`640×360` or `960×540`, ~`150–600 KB` each). Reviewer opens directly via `view_file`.
3. **`<id>_side_by_side.webm`:** `1280×360` horizontal split (`LEFT: Real Cat Reference` | `RIGHT: Our 3D Cat`), normalized to matched shoulder height and frame rate (`30 fps`), ~`4 s` (`120 frames`).

#### Runnable Pure-Python `PIL + PyAV 19.0.2` Encoder Pattern (Zero `ffmpeg` / Zero `numpy`)

```python
import av
from PIL import Image, ImageDraw

def write_webm_from_pil(frames: list[Image.Image], out_path: str, fps: int = 30, crf: int = 34) -> None:
    """Encode RGB PIL frames to constant-fps VP9 WebM using VM-installed PyAV (no numpy/ffmpeg)."""
    w, h = frames[0].size
    w, h = w - (w % 2), h - (h % 2)
    container = av.open(out_path, mode="w", format="webm")
    stream = container.add_stream("libvpx-vp9", rate=fps)
    stream.width, stream.height = w, h
    stream.pix_fmt = "yuv420p"
    stream.options = {"crf": str(crf), "b": "0", "deadline": "good", "cpu-used": "4"}
    for img in frames:
        rgb = img.convert("RGB").crop((0, 0, w, h))
        vf = av.VideoFrame(w, h, "rgb24")
        vf.planes[0].update(rgb.tobytes())
        for pkt in stream.encode(vf):
            container.mux(pkt)
    for pkt in stream.encode():
        container.mux(pkt)
    container.close()

def read_real_cat_frames(webm_path: str, start_sec: float, count: int, target_size: tuple[int, int]) -> list[Image.Image]:
    """Decode real-cat reference frames via PyAV (supports libvpx, libvpx-vp9, and libtheora)."""
    out: list[Image.Image] = []
    with av.open(webm_path) as c:
        vs = c.streams.video[0]
        if start_sec > 0:
            c.seek(int(start_sec / float(vs.time_base)), stream=vs)
        for frame in c.decode(video=0):
            if frame.time is not None and frame.time < start_sec:
                continue
            out.append(frame.to_image().resize(target_size, Image.Resampling.BICUBIC))
            if len(out) >= count:
                break
    return out
```

**Note on `vf.planes[0].update(rgb.tobytes())`:** In PyAV, verify stride (`vf.planes[0].line_size == w * 3`); if padded, copy row-by-row. Fallback codec if VP9 encodes slowly: swap `"libvpx-vp9"` → `"libvpx"` (VP8, faster under CPU VM).

**Estimated Linux VM Runtime Budget (`LOW`, pending first benchmark run):**
- `120` frames @ `640×360` SwiftShader WebGL ≈ `12–45 s` render + `~4–10 s` PyAV VP8/VP9 encode.
- Full 5-scenario suite (`855` frames, `640×360` VP8) ≈ `2–5 min` wall-clock; fast PR smoke subset (walk + turn + 4 s idle + blink macro = `360` frames) ≈ `~60–110 s`.

**Mandatory Side-by-Side Reviewer Checklist (Pre-User Gate):**
- [ ] Watch `<id>_side_by_side.webm` via `view_file` (never approve from a single still PNG!).
- [ ] Does the cat look **alive in pauses** (stillness + ballistic ear/eye snaps), not bobbing on a sine wave?
- [ ] Do the paws **roll heel-to-toe and stay planted** during both walk stance and turn pivots?
- [ ] Does the **head clearly turn before the shoulders/hips**?
- [ ] Do **eyes, pupils, lids, and catchlights** react naturally during idle and slow-blink?
- [ ] Explicitly record `pass` / `fail` + timestamp of worst visible artifact before presenting anything to the user.

---

### Gate 3 — End-to-End `cat-core -> cat-desktop / WebGL` Signal Coverage Gate

Stops the silent `"brain exists, renderer ignores 92%–97% of it"` failure mode **mechanically** at 3 layers:

#### Layer 3A — Compile-Time Exhaustive Destructuring in Rust (`cat-desktop`)
Replace partial field picking (`game.rs:371-377`: `let (snap_anchor, snap_posture) = ...`) with a **single exhaustive adapter function** that destructures every struct **without `..`** under `#![deny(unused_variables)]`:

```rust
pub struct RenderDriveSignals { /* explicit actuated fields */ }

pub fn extract_render_signals(snap: &FrameSnapshot) -> RenderDriveSignals {
    let CatVisualSnapshot {
        x, y, facing_right, vx, vy, anchor, posture, sleep_stage, action, intention,
        pupil_dilation, eyelid_open, blink_mode, gaze_x, gaze_y,
        ear_left_angle, ear_right_angle, ear_flatten, whisker_spread,
        tail_elevation, tail_sway, tail_curl, tail_puff,
        breathing_phase, breathing_bpm, rem_twitch, back_skin_ripple,
        coat_gloss, body_tension, overstim_stage, fur_strokes,
    } = &snap.cat;
    // Every field MUST be mapped to a real actuation output or an explicit, reviewed exemption!
}
```
Any new field added to `cat-core` immediately breaks compilation in `cat-desktop` until consciously wired.

#### Layer 3B — Static Manifest Gate (`scripts/signal_coverage_gate.py`)
1. Parses all 7 structs in `crates/cat-core/src/types.rs` (`90` fields today; fails if parser count changes unexpectedly).
2. Reads `config/signal_manifest.json` where **every** `section.field` has an explicit entry for each active runtime (`cat-desktop`, `studio3d` / `cat-wasm-web3d`):
   - `VISUAL_BONE` / `VISUAL_SHADER` / `VISUAL_SCENE` (must be referenced in renderer/pose-graph code)
   - `AUDIO` (must be referenced in active audio engine **and** unmuted/wired state documented)
   - `HUD_TEXT` (explicitly NOT counted as visual actuation!)
   - `EXEMPT` (requires non-empty `reason` + `ticket` — e.g., `web2d` deprecated or `desktop` lacks audio backend until ticket X lands)
3. **Fail conditions:**
   - Any `cat-core` field missing from `signal_manifest.json`.
   - Any field classified `VISUAL_*` with **0** production references outside `window_title` / `formatMood` / HTML text nodes.
   - `cat.*` actuation ratio drops below floor (initial P0 floor: `>= 70%`, release bar: **`100%` of `CatVisualSnapshot` fields either actuated or ticket-exempted; `0` silent drops**).

#### Layer 3C — Dynamic Causal Perturbation ("Wiggle Test")
Proves every claimed `VISUAL_*` field **actually moves bones, uniforms, or pixels** (impossible to game with dead reads or window-title strings!):

| Perturbed Signal | Delta Injected | Required Measurable Downstream Effect |
|---|---|---|
| `cat.pupil_dilation` | `0.15` → `0.90` | Shader uniform / pupil SDF radius changes `>= 2×` area ratio; eye crop PNG differs (`mean_abs_diff > 2/255`). |
| `cat.eyelid_open` | `1.00` → `0.00` | `Eyelid_L/R` rotation (or blink morph weight) changes `>= 35°` / `>= 0.7`; eye crop PNG differs. |
| `cat.gaze_x`, `cat.gaze_y` | `0.15` → `0.85` | `Eye_L/R` local yaw/pitch changes `>= 10°` (and head follows after lag). |
| `cat.ear_left_angle` | `-0.8` → `+0.8` | `Ear_L` bone moves `>= 15°` while `Ear_R` changes `< 2°` (proves **independence**!). |
| `cat.ear_right_angle` | `-0.8` → `+0.8` | `Ear_R` bone moves `>= 15°` while `Ear_L` changes `< 2°`. |
| `cat.ear_flatten` | `0.0` → `1.0` | Both ears pitch/roll flatten `>= 20°`. |
| `cat.tail_elevation` / `tail_sway` / `tail_puff` | `min` → `max` | `Tail1`..`Tail6` pitch/yaw/thickness scale deltas exceed thresholds. |
| `cat.breathing_phase` | `0.0` → `0.5` | `Chest`/`Rib` scale or spine delta > `0.5%`. |
| `cat.whisker_spread` | `-0.8` → `+0.8` | Whisker bone/morph spread > `5°`. |
| `cat.back_skin_ripple` | `0.0` → `1.0` | Dorsal morph / fur vertex wave amplitude > `0`. |
| `cat.rem_twitch` | `0.0` → `1.0` (in `DeepRem`) | Ear/paw/whisker micro-impulse delta > `0` over 30 ticks. |
| `cat.fur_strokes` | push 1 stroke `(zone, dx, dy)` | Fur shader stroke uniform array count `== 1` and vector matches. |
| `cat.coat_gloss` / `body_tension` | `0.1` → `0.9` | Shader roughness/sheen or posture stiffness layer changes > `5%`. |
| `time.lamp_on`, `time.sunbeam_*`, `time.ambient_lux` | toggle / shift | Scene light uniform + rendered room brightness delta `> 5/255`. |
| `room.food_fill`, `room.water_fill`, `room.toy_active` | `0.0` → `1.0` | Bowl mesh fill / toy visibility toggles. |
| `audio.vocal_seq`, `audio.foley_seq`, `audio.purr_intensity` | increment / `0.9` | Audio engine trigger counter increments (no silent no-op!). |

Plus **CSP / WASM Runtime Parity Check:** run Playwright under `EXACT_CSP` (`verify_v3_card.py:12-16`) **and** assert:
1. Either `'wasm-unsafe-eval'` is permitted and `brainMode === "rust-wasm"` succeeds, **OR**
2. If CSP genuinely forbids WASM compilation in the host iframe, a parity test checks every `FrameSnapshot` field emitted by the CSP-safe JS runtime matches `cat-core` schema keys, enum casing (PascalCase `"Stand"`, not `"stand"`), and behavioral outputs within tolerance — **never** a 4-drive stub silently masquerading as the real brain.

---

## 5. Recommended `docs/RULE_TABLE.md` & CI Additions

Since `.github/workflows/` does **not** exist today, add one minimal workflow (`.github/workflows/ci.yml`) running `repo_gate.py --all`, `gate_check.py --range`, `ticket_check.py`, `cargo test --workspace`, and the new headless proof gates — and add these mechanical rows to `docs/RULE_TABLE.md`:

| Rule / Invariant | Mechanical Home | Runs In | Self-Tested | Status |
|---|---|---|---|---|
| 3D kinematics: foot-slip `<= 2 mm/f`, `LH->LF->RH->RF`, turn lead `>= 120 ms`, idle entropy, zero teleport/toe plunge | `crates/cat-desktop/tests/kinematics_gate.rs` + `scripts/gate_kinematics.py` | Pre-merge, CI | Yes (planted bad-gait fixture fails) | Proposed (P0) |
| Motion proof: 5-scenario VP8/VP9 `.webm` + contact sheet + real-cat side-by-side (zero static frame stalls) | `scripts/capture_motion_proof.py` (Playwright + PIL + PyAV 19.0.2) | Pre-user-demo, Release | Yes (blank/frozen frame fails) | Proposed (P0) |
| End-to-end `cat-core` signal coverage (`0` silent drops + dynamic wiggle delta) | `scripts/signal_coverage_gate.py` + `config/signal_manifest.json` + exhaustive destructure | Pre-commit, CI | Yes (drop-1-field canary fails) | Proposed (P0) |
| Studio HTML CSP & WASM parity (`brainMode` asserted, enum/schema exact) | `scripts/verify_studio_csp.py` | Pre-bundle, CI | Yes (missing field/wrong casing fails) | Proposed (P1) |
| `100%` `.glb` rig & asset fixture load in `cat-desktop` tests | `crates/cat-desktop/tests/kinematics_gate.rs` | Pre-merge, CI | Yes | Proposed (P1) |

### Phased Rollout Order (Minimum Blocking First)
1. **P0 (Block next cat-motion PR):** Build `scripts/signal_coverage_gate.py` + `scripts/gate_kinematics.py` + `scripts/capture_motion_proof.py` (PyAV + PIL + Playwright) and **confirm all 3 FAIL cleanly on current `HEAD`** (proving zero rubber-stamping against known bugs: reversed gait, skating `Turn_Step`, dead eyes, `7.8%`/`3.3%` coverage, CSP downgrade).
2. **P1 (After blend-tree + rig fixes from `#17`/`#19`):** Add exhaustive destructuring in `cat-desktop`, real `.glb` fixture test (`crates/cat-desktop/tests/kinematics_gate.rs`), and `--render-seq` parity clips from native `wgpu`.
3. **P2 (CI hardening):** Land `.github/workflows/ci.yml` so `RULE_TABLE.md`'s `"Runs In: CI"` matches reality, and add a `canary` fault test (`QA_AND_SCALING.md:12`) planting one reversed phase offset + one dropped eye signal to confirm gates stay sharp.
