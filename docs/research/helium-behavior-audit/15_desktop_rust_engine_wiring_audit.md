# 15 — Desktop Rust Engine Wiring Audit (`cat-core` → `cat-desktop`)

**Audit Date:** 2026-12-29  
**Auditor:** `he20-desktop-wiring`  
**Scope (Read-Only):**
- `crates/cat-desktop/src/{main.rs,game.rs,skeleton.rs,assets.rs,renderer.rs,room_3d.rs,lib.rs,num.rs}`
- `crates/cat-desktop/src/shaders/{cat.wgsl,room.wgsl,shadow.wgsl}`
- `crates/cat-desktop/Cargo.toml`
- `crates/cat-core/src/{lib.rs,types.rs,biomechanics.rs,brain.rs,room.rs,genome.rs,physiology.rs,save.rs}`
- Cross-checked against GLB manifests (`cat_v2_desktop.glb`, `cat_v3_studio_web.glb`, `hero_cat_b_game.glb`, `v2_cat_meta.json`, `v3_cat_meta.json`) and WebGL studio card (`build_v3_studio_card.py`).
- Repository `<REPO_ROOT>` was NOT modified.

---

## 1. Executive Summary & Wiring Scorecard

**Core Finding (`HIGH`):** `cat-desktop` treats `cat-core` as a mostly disconnected background ticker while running a second, impoverished parallel state machine in `GameWorld`. Every single micro-expression, gaze, blink, ear radar, whisker spread, tail posture, breathing cycle, skin ripple, tactile fur stroke, coat gloss, audio event, action clip, intention, sleep stage, morph weight, and save/load API computed by `cat-core` is **silently dropped**.

| Surface | Total Produced | `OK` | `PARTIAL` / `BROKEN` | `DROPPED` | Key Fact |
|---|---:|---:|---:|---:|---|
| `FrameSnapshot` fields (`types.rs:942-950`) | **90** | **0** | **6** (6.7%) | **84** (93.3%) | Only `lamp_on`, `anchor`, `posture`, `food_fill`, `hunger` (title), `trust` (title) are read at all; even `water_fill` is read into a dead struct field. |
| `CatSimulation` public methods (`lib.rs:107-383`) | **19** | **3** | **6** | **10** | Zero calls to save/load, offline catchup, toy, tray, water placement, bowl style, or `snapshot_json`. |
| Rig bones used procedurally (`v2`/`v3` GLB) | **36** | **0** | **0** | **36** | `assets.rs` discards all node names; `skeleton.rs` applies zero procedural overrides. |
| `PostureState` variants (`types.rs:259-271`) | **10** | **0** | **5** (lossy) | **5** (collapsed to idle) | Collapsed into 3 clips (`Flop_Melt`, `Sit_Loaf`, `Idle_Breathe`). |
| `ActionClip` / `IntentionKind` variants | **13 / 13** | **0** | **0** | **13 / 13** | 100% dropped. |
| `BreedArchetypeId` personalities (`types.rs:4-14`) | **8** | **0** | **3** (mismapped) | **5** | `game.rs:540-547` maps only `0→Siamese`, `1→OrangeMackerelTabby`, `2→BritishShorthair`; WebGL maps `0,1,2` to completely different breeds! |
| `AudioSnapshot` + `cat-desktop` audio backend | **7** | **0** | **0** | **7** | `cat-desktop/Cargo.toml` has zero audio dependency (`rodio`/`cpal`). |
| `cat-desktop` repo `assets/` dir | — | — | **BROKEN** | — | No `assets/` folder exists in `<REPO_ROOT>`; running without `--assets` always errors at `assets.rs:232`. |

---

## 2. Exhaustive `FrameSnapshot` Field-by-Field Wiring Audit (90 / 90 Fields)

Status key:
- **`DROPPED`**: Never read from `cat-core` snapshot in `cat-desktop`.
- **`BROKEN`**: Read, but semantically wrong, dead-stored, clamped to a lie, or overridden by hardcoded logic.
- **`PARTIAL`**: Read and partially drives desktop behavior, with lossy bucketing/hardcoding.
- **`OK`**: Faithfully propagated end-to-end (currently **0 / 90**).

### 2.1 `TimeSnapshot` (11 fields — `cat-core/src/types.rs:787-799`)

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 1 | `local_hour: f32` | `lib.rs:637, 848, 894, 998` | *(none)* | **DROPPED** | `game.rs:106, 227, 233` locks `clock_override_hour` to `9.5`/`17.5`/`21.5`; real wall clock never runs (`set_clock_hour(-1.0)` unused). **Fix:** Drive `LightingParams` and `WindowSky` continuously from `local_hour` + `sun_elevation_deg`, add `RealClock` mode calling `set_clock_hour(-1.0)`. |
| 2 | `sun_elevation_deg: f32` | `lib.rs:638, 849, 895, 999` | *(none)* | **DROPPED** | `game.rs:320-360` hardcodes 3 `sun_dir` vectors. **Fix:** Compute `sun_dir` from solar azimuth (`local_hour`) and `sun_elevation_deg` clamped above horizon for window casting; blend moonlight vector below `0°`. |
| 3 | `sunbeam_x: f32` | `lib.rs:639, 850, 896, 1000` | *(none)* | **DROPPED** | `renderer.rs:398` hardcodes `exposure_and_sunbeam.y = 0.02`. **Fix:** Project normalized room `(sunbeam_x, sunbeam_y)` to world `(x, z)` via shared `RoomCoordMap` and write into `FrameUniform`. |
| 4 | `sunbeam_y: f32` | `lib.rs:640, 851, 897, 1001` | *(none)* | **DROPPED** | `renderer.rs:398` hardcodes `exposure_and_sunbeam.z = 0.06`. **Fix:** Same as #3. |
| 5 | `sunbeam_w: f32` | `lib.rs:641, 852, 898, 1002` | *(none)* | **DROPPED** | `room.wgsl:99-101` hardcodes ellipse scale `vec2(0.85, 1.15)` and radii `0.35..0.95`. **Fix:** Add `sunbeam_rect: vec4<f32>` (`x, z, half_w, half_h`) to `FrameUniform` and evaluate signed-box/ellipse in `room.wgsl`. |
| 6 | `sunbeam_h: f32` | `lib.rs:642, 853, 899, 1003` | *(none)* | **DROPPED** | Same as #5. |
| 7 | `sunbeam_warmth: f32` | `lib.rs:643, 854, 900, 1004` | *(none)* | **DROPPED** | `renderer.rs:398` passes hardcoded `TimeOfDay` constants (`0.65`/`0.88`/`0.10`, `game.rs:331, 344, 357`). **Fix:** Pass `snap.time.sunbeam_warmth` directly into `exposure_and_sunbeam.w`. |
| 8 | `ambient_lux: f32` | `lib.rs:644, 855, 901, 1005` | *(none)* | **DROPPED** | Sky/ground/exposure/sun intensity hardcoded in `game.rs:320-360` ignoring `ambient_lux` (even when lamp toggles off at night!). **Fix:** Scale hemi ambient, `WindowSky` emissive, and `exposure` from `ambient_lux` + `sun_elevation_deg`. |
| 9 | `lamp_on: bool` | `lib.rs:645, 856, 902, 1006` | `game.rs:110, 228, 234, 239, 311, 373`; `renderer.rs:434` | **PARTIAL** | Properly synced from `sim.snapshot().time.lamp_on` and toggles `LampShade` emissive (`0.85`/`0.0`). **Caveat:** `lamp_intensity` (`game.rs:312-316`) is still bucketed by `TimeOfDay` (`2.25`/`0.75`/`0.12`) instead of smooth `ambient_lux`, and lamp light casts no shadow (`room.wgsl:111-115`). **Fix:** Use constant physical lamp power attenuated naturally by scene brightness (ACES handles adaptation). |
| 10 | `target_fps: u32` | `lib.rs:646, 857, 903, 1007` | *(none)* | **DROPPED** | `main.rs:338` unconditionally calls `win.request_redraw()` every frame, burning GPU/CPU at max refresh even when `cat-core` requests `15` FPS during `LightNrem`/`DeepRem` or `30` FPS in `Sit`/`Loaf` (`lib.rs:1047-1057`). **Fix:** Use `ControlFlow::WaitUntil(next_frame_instant)` derived from `1.0 / snap.time.target_fps.max(15)` (reset to 60 FPS during active mouse orbit/drag/input!). |
| 11 | `days_together: u32` | `lib.rs:647, 862, 904, 1012` | *(none)* | **DROPPED** | Never shown in title bar or HUD. **Fix:** Surface `Day {days_together}` in window title / overlay HUD once persistence is wired. |

### 2.2 `BreedSnapshot` (16 fields — `cat-core/src/types.rs:803-820`)

*Note: `assets.rs:91-182` defines 9 `BREED_SPECS` independent of `cat-core::genome`. Zero `BreedSnapshot` fields are read anywhere in `cat-desktop`.*

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 12 | `id: BreedArchetypeId` | `lib.rs:649` (`types.rs:830`) | *(none)* | **DROPPED** | `game.rs:147, 522` uses local `BREED_SPECS[breed_index]`. Worse, `game.rs:540-547` maps `core_breed_idx` only for `0→Siamese`, `1→OrangeMackerelTabby`, `2→BritishShorthair`. **Fix:** Store exact `BreedArchetypeId` per `BreedSpec` (using all 8 variants where appropriate; e.g. `tuxedo_longhair`→`Tuxedo`, not `Siamese`) and unify ID mapping with WebGL `BREED_DEFS` (Section 5.5). |
| 13 | `name: &'static str` | `lib.rs:649` (`types.rs:831`) | *(none)* | **DROPPED** | Uses `BREED_SPECS.display_name`. **Fix:** Keep display label per coat preset while showing `snap.breed.name` archetype or unifying catalog. |
| 14 | `short_tagline: &'static str` | `lib.rs:649` (`types.rs:832`) | *(none)* | **DROPPED** | Unused. **Fix:** Show in HUD tooltip/banner on breed switch. |
| 15 | `coat_pattern: CoatPattern` | `lib.rs:649` (`types.rs:833`) | *(none)* | **DROPPED** | Desktop loads 9 baked PNG coats (`assets.rs:95-175`); acceptable if intentional art pipeline, but must document as texture override rather than silently ignoring `BreedSnapshot`. |
| 16–20 | `primary_rgb`, `secondary_rgb`, `belly_rgb`, `eye_rgb`, `nose_rgb` | `lib.rs:649` (`types.rs:834-838`) | *(none)* | **DROPPED** | Unused; `eyelid_rgb` and `iris_left`/`iris_right` are hardcoded in `BREED_SPECS`. **Fix:** Drive rim/sheen/eyelid defaults from genome (with per-preset override) or feed into parametric fur shader for future 50-breed catalog. |
| 21–23 | `white_spotting`, `colorpoint`, `agouti_sheen` | `lib.rs:649` (`types.rs:839-841`) | *(none)* | **DROPPED** | `cat.wgsl:243` hardcodes sheen intensity `0.12` regardless of `agouti_sheen` (`0.14` Siamese vs `0.78` Russian Blue in `genome.rs:258, 274`). **Fix:** Pass `agouti_sheen` into `CatModelUniform` to modulate specular fur sheen. |
| 24 | `head_roundness: f32` | `lib.rs:649` (`types.rs:842`) | *(none)* | **DROPPED** | No morph targets loaded in `assets.rs` (lines 466 skips morphs). **Fix:** Load glTF morph targets from `cat_v3_studio.glb` and blend `Morph_CobbyBSH`/`Morph_DollPersian`/`Morph_RegalRagdoll`/`Morph_SleekTabby` driven by `BreedSpec` + `head_roundness`. |
| 25 | `ear_scale: f32` | `lib.rs:649` (`types.rs:843`) | *(none)* | **DROPPED** | `skeleton.rs` never scales `Ear_L`/`Ear_R` (even though `cat-core` ranges `0.82` BSH to `1.26` Siamese!). **Fix:** Apply `ear_scale` (uniform or XZ-matched) to named `Ear_L`/`Ear_R` bone nodes in `SkeletonPlayer`. |
| 26 | `body_stockiness: f32` | `lib.rs:649` (`types.rs:844`) | *(none)* | **DROPPED** | Zero body morph/scale variation across breeds in desktop Rust! Every breed shares identical silhouette. **Fix:** Blend morph weights + per-breed root/head/tail scale in `SkeletonPlayer`. |
| 27 | `fur_plushness: f32` | `lib.rs:649` (`types.rs:845`) | *(none)* | **DROPPED** | `renderer.rs:480, 490` uses hardcoded `BREED_SPECS.fur_scale` instead. **Fix:** Reconcile `fur_scale` with `fur_plushness` (note `assets.rs` `bsh` is `0.78` vs `genome.rs:294` BSH `0.92`!). |

### 2.3 `CatVisualSnapshot` (31 fields — `cat-core/src/types.rs:852-884`)

*Produced in `biomechanics.rs:218-250`, passed to `FrameSnapshot.cat` at `lib.rs:650, 865, 1015`. Only `anchor` and `posture` are read.*

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 28 | `x: f32` | `biomechanics.rs:219` (`brain.rs`) | *(none)* | **DROPPED** | `game.rs:76, 442-443` runs an independent 3D position integrator. `cat-core`'s room position (`x, y`) and `GameWorld`'s `(cat_pos.x, cat_pos.z)` diverge continuously! **Fix:** Make `cat-core` single source of truth via a bidirectional `RoomCoordMap` (0..1 ↔ world meters) OR feed `cat-desktop` 3D navmesh position back into `cat-core` via a `sync_pose` API so consumption/eating/petting happen at the true location. |
| 29 | `y: f32` | `biomechanics.rs:220` | *(none)* | **DROPPED** | Same as #28. |
| 30 | `facing_right: bool` | `biomechanics.rs:221` | *(none)* | **DROPPED** | 2D legacy flag; desktop uses 3D `cat_yaw`. **Fix:** Extend `cat-core` with optional 3D `yaw_rad` or derive `facing_right = yaw.sin() >= 0.0` cleanly without losing 3D heading. |
| 31 | `vx: f32` | `biomechanics.rs:222` | *(none)* | **DROPPED** | Desktop uses separate `self.move_speed` (`game.rs:80, 439, 454`). **Fix:** Derive speed magnitude from unified locomotion controller (or `cat-core` velocity) so walk clip speed matches ground velocity 1:1. |
| 32 | `vy: f32` | `biomechanics.rs:223` | *(none)* | **DROPPED** | Same as #31. |
| 33 | `anchor: RoomAnchorId` | `biomechanics.rs:224` | `game.rs:376, 408` | **PARTIAL / BROKEN** | Suppressed whenever any local timer is > 0 (`game.rs:403-406`). `anchor_to_world_pos` (`game.rs:549-560`) collides `SunbeamRug == RoomCenter`, ignores `sunbeam_x/y`, ignores `water_separated`, skips moves `<= 0.18 m` (`game.rs:409`), and floats `11 mm` outside the rug (see Section 7). **Fix:** Replace hardcoded LUT with dynamic `room_anchor_world_pos(anchor, &snap.time, &snap.room)` returning exact floor/rug/cushion Y height. |
| 34 | `posture: PostureState` | `biomechanics.rs:225` | `game.rs:376, 483-489` | **PARTIAL / BROKEN** | Collapses **10** postures to **3** clips: `CurledBall\|SideSprawl\|BellyUp → Flop_Melt`; `Sit\|Loaf → Sit_Loaf`; **`Stand`, `CrouchEat`, `CrouchStalk`, `StretchBow`, `ScratchUpright` all fall through to `Idle_Breathe`!** Also suppressed by local timers (`game.rs:482`). **Fix:** Map all 10 postures (author missing `Stalk`, `Stretch`, `Scratch`, `CurledBall` clips or procedural pose deltas) and remove duplicate local posture timers. |
| 35 | `sleep_stage: SleepStage` | `biomechanics.rs:226` | *(none)* | **DROPPED** | Awake/Drowsy/LightNrem/DeepRem all look identical when lying down (eyes wide open, fast breathing, zero REM twitch). **Fix:** Feed `sleep_stage` into procedural eyelid/breathing/twitch layer and frame-rate throttle. |
| 36 | `action: ActionClip` | `biomechanics.rs:227` | *(none)* | **DROPPED** | All 13 actions dropped (`Sniff`, `ChewDry`, `LickWet`, `LapWater`, `PawTapWater`, `PawBury`, `GroomFace`, `Knead`, `HeadBunt`, `StretchWake`, `BatToy`, `GentlePawPush`). **Fix:** Drive animation layer 1 (upper-body/action clip or procedural motion) from `snap.cat.action`! |
| 37 | `intention: IntentionKind` | `biomechanics.rs:228` | *(none)* | **DROPPED** | All 13 intentions dropped (`Sleep`, `SunbeamNap`, `Eat`, `Drink`, `Groom`, `Patrol`, `WindowWatch`, `PlayStalk`, `Zoomies`, `SeekPlayer`, `BegAtBowl`, `ScratchPost`, `Retreat`). **Fix:** Use `intention` for locomotion speed profile (stalk vs patrol vs zoomies), gaze target fallback, and HUD mood text. |
| 38 | `pupil_dilation: f32` | `biomechanics.rs:229` (`0.08..=0.98`) | *(none)* | **DROPPED** | Iris renders a static baked PNG (`cat.wgsl:165-171`). Pupils never constrict in bright sun or dilate in night/play/overstim! **Fix:** Add `pupil_dilation` uniform to `cat.wgsl` (`MODE_IRIS`) and perform radial UV warping/procedural elliptical vertical-slit pupil mask around iris center `(0.5, 0.5)`. |
| 39 | `eyelid_open: f32` | `biomechanics.rs:230` (`0.0..=1.0`) | *(none)* | **DROPPED** | **Cat NEVER blinks in desktop Rust!** `skeleton.rs` never touches `Eyelid_L` or `Eyelid_R`. **Fix:** Resolve `Eyelid_L`/`Eyelid_R` node indices in `CatRigAsset` and rotate around local blink axis proportional to `1.0 - snap.cat.eyelid_open` (using quaternion delta, zero Euler accumulation). |
| 40 | `blink_mode: BlinkMode` | `biomechanics.rs:231` | *(none)* | **DROPPED** | `Normal`, `SlowBlink`, `RemFlutter` indistinguishable (already embedded into `eyelid_open` curve, plus can trigger soft cheek squint / audio cue / HUD indicator on `SlowBlink`). |
| 41 | `gaze_x: f32` | `biomechanics.rs:232` (`0.0..=1.0`) | *(none)* | **DROPPED** | Eyes, head, and neck remain locked straight ahead into clip pose; cat ignores user cursor, bowls, window, and turns! **Fix:** Distribute `(gaze_x, gaze_y)` smoothly across `Eye_L/R` (fast micro-saccade), `Head` (55%), and `Neck1`/`Neck2` (45%) with anatomical yaw/pitch clamps (`±35°` neck+head yaw, `±22°` pitch). |
| 42 | `gaze_y: f32` | `biomechanics.rs:233` (`0.0..=1.0`) | *(none)* | **DROPPED** | Same as #41. |
| 43 | `ear_left_angle: f32` | `biomechanics.rs:234` (`-1.0..=1.0`) | *(none)* | **DROPPED** | `Ear_L` never moves procedurally (cat lacks live ear radar toward sounds/cursor/REM twitches). **Fix:** Rotate `Ear_L` bone around local swivel axis (`±0.45 rad * ear_left_angle`). |
| 44 | `ear_right_angle: f32` | `biomechanics.rs:235` (`-1.0..=1.0`) | *(none)* | **DROPPED** | Same as #43 for `Ear_R`. |
| 45 | `ear_flatten: f32` | `biomechanics.rs:236` (`0.0..=1.0`) | *(none)* | **DROPPED** | Airplane/flattened ears during overstimulation/retreat (`biomechanics.rs:482-503`) are invisible! **Fix:** Add outward roll + backward pitch delta (`-0.65 rad * ear_flatten`) to `Ear_L`/`Ear_R` symmetrically. |
| 46 | `whisker_spread: f32` | `biomechanics.rs:237` (`-1.0..=1.0`) | *(none)* | **DROPPED** | `Cat_Whiskers` is a rigid static skinned mesh with no whisker bone/morph/shader spread. **Fix:** In `cat.wgsl` `vs_cat` (for `CatPartKind::Whiskers`) fan vertices forward/back along head-forward axis scaled by `abs(local_x)` and `whisker_spread`, plus REM twitch jitter. |
| 47 | `tail_elevation: f32` | `biomechanics.rs:238` (`0.0..=1.0`) | *(none)* | **DROPPED** | `Tail1..Tail6` are driven exclusively by the active clip. Happy `?`-hook greeting tail, stalk low tail, and angry low tail never appear! **Fix:** Apply additive quaternion pitch distribution across `Tail1..Tail6` weighted toward `Tail1` from `tail_elevation`. |
| 48 | `tail_sway: f32` | `biomechanics.rs:239` (`-1.0..=1.0`) | *(none)* | **DROPPED** | Angry rapid tail slaps (`overstim_stage >= 4`) and slow happy sways never animate. **Fix:** Apply lagged travelling-wave yaw across `Tail1..Tail6` using a short ring-buffer delay line driven by `tail_sway` (real whip inertia!). |
| 49 | `tail_curl: f32` | `biomechanics.rs:240` (`0.0..=1.0`) | *(none)* | **DROPPED** | Tip `?`-hook curl invisible. **Fix:** Apply additive pitch bend concentrated on `Tail4..Tail6` from `tail_curl`. |
| 50 | `tail_puff: f32` | `biomechanics.rs:241` (`0.0..=1.0`) | *(none)* | **DROPPED** | Bottlebrush puffing on retreat/overstim invisible. **Fix:** Scale fur shell `max_h` by `1.0 + tail_puff * 1.4` for vertices weighted to `Tail1..Tail6` in `cat.wgsl` (and thicken `Tail` bone cross-section scale slightly). |
| 51 | `breathing_phase: f32` | `biomechanics.rs:242` (`0.0..1.0`) | *(none)* | **DROPPED** | Breathing speed never matches arousal/sleep stage (clips loop at fixed rate). **Fix:** Drive additive ribcage/spine expansion on `Chest`/`Spine2` using `(breathing_phase * TAU).sin()` modulated by `sleep_stage`. |
| 52 | `breathing_bpm: f32` | `biomechanics.rs:243` (`14.0..=48.0`) | *(none)* | **DROPPED** | Unused (phase already integrates BPM, useful for debug/telemetry HUD). |
| 53 | `rem_twitch: f32` | `biomechanics.rs:244` (`0.0..=1.0`) | *(none)* | **DROPPED** | Sleeping paws/ears/whiskers/eyelids never twitch during `DeepRem`. **Fix:** Inject `rem_twitch` impulses into `Paw_FL/FR/BL/BR`, `Ear_L/R`, `Whiskers`, and `Eyelid_L/R`. |
| 54 | `back_skin_ripple: f32` | `biomechanics.rs:245` (`0.0..=1.0`) | *(none)* | **DROPPED** | Overstimulation stage 3–4 rolling-skin twitch completely invisible. **Fix:** Add normal/tangent traveling-wave vertex displacement along spine UV/height in `cat.wgsl` `vs_cat` masked by dorsal back weights when `back_skin_ripple > 0.01`. |
| 55 | `coat_gloss: f32` | `biomechanics.rs:246` (`0.0..=1.0`) | *(none)* | **DROPPED** | `renderer.rs:479, 489` hardcodes `roughness = 0.85` (body) / `0.92` (fur); `cat.wgsl:243` hardcodes sheen `0.12` (never reads `tint_roughness.w` on cat shader!). **Fix:** Read `u_cat.tint_roughness.w` in `cat.wgsl` and scale sheen intensity/exponent from `coat_gloss` (and `agouti_sheen`). |
| 56 | `body_tension: f32` | `biomechanics.rs:247` (`0.05..=1.0`) | *(none)* | **DROPPED** | Shoulders/spine stiffness unused. **Fix:** Use `body_tension` to tighten breathing amplitude, raise shoulder hunch on high tension (`Spine2`/`Chest` + `Neck1`), and damp relaxed idle sway. |
| 57 | `overstim_stage: u8` | `biomechanics.rs:248` (`0..=6`) | *(none)* | **DROPPED** | Desktop never reacts to overstimulation, never auto-stops petting, never triggers airplane ears/tail slap/warning cue. **Fix:** Pass to HUD alert badge, auto-release `petting_active` or switch to defensive/retreat posture when `overstim_stage >= 4`. |
| 58 | `fur_strokes: Vec<FurStroke>` | `biomechanics.rs:249` (max 16) | *(none)* | **DROPPED** | Zero GPU uniform/storage buffer for `FurStroke`! `cat.wgsl` never deflects fur strands when petted or brushed. **Fix:** Upload fixed `[FurStrokeGpu; 16]` uniform array in `cat_mat` or `frame` bind group and bend `shell_h` vertex displacement tangentially in `vs_cat` matching zone & stroke `(dx, dy, strength)`. |

### 2.4 `DrivesSnapshot` (11 fields — `cat-core/src/types.rs:888-900`)

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 59 | `hunger: f32` | `lib.rs:651` | `game.rs:516-519` | **PARTIAL** | Only rendered as integer text `Fed {}%` in the OS window title (`window_title()`). Zero in-scene or overlay HUD meter. **Fix:** Add clean diegetic/overlay HUD bars + solicitation behavior cue. |
| 60 | `thirst: f32` | `lib.rs:651` | *(none)* | **DROPPED** | Not even shown in `window_title()`! (Contrast WebGL card `bar-water`). **Fix:** Expose `Water {}%` in HUD/title. |
| 61 | `sleep_pressure: f32` | `lib.rs:651` | *(none)* | **DROPPED** | Unused. **Fix:** Surface in expandable debug/care panel (optional energy meter `1.0 - sleep_pressure`). |
| 62–65 | `predatory_energy`, `social_need`, `grooming_need`, `stimulation_load` | `lib.rs:651` | *(none)* | **DROPPED** | Unused; `stimulation_load` drives overstimulation warning bar invisibly. **Fix:** Surface care/overstim gauge in HUD when `stimulation_load > 0.4`. |
| 66–67 | `valence`, `arousal` | `lib.rs:651` | *(none)* | **DROPPED** | Unused directly in desktop (already drive `biomechanics`, so wiring Section 2.3 brings them alive; optionally add mood label). |
| 68 | `trust: f32` | `lib.rs:651` | `game.rs:514-515` | **PARTIAL** | Only rendered as integer text `Trust {}%` in the OS window title. **Fix:** Mirror in overlay HUD. |
| 69 | `affection: f32` | `lib.rs:651` | *(none)* | **DROPPED** | Unused. **Fix:** Optionally drive subtle purr-sparkle particle rate / HUD heart glow. |

### 2.5 `RoomSnapshot` (11 fields — `cat-core/src/types.rs:906-918`)

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 70 | `food_kind: FoodKind` | `lib.rs:652` | *(none)* | **DROPPED** | `FoodMound` (`room_3d.rs:511-530`) is always a terracotta-brown cylinder tint `[0.85, 0.48, 0.36]`; `game.rs:174` hardcodes `FoodKind::Wet`. **Fix:** Expose keys/UI for `Wet`, `DryKibble`, `Treat`; swap `FoodMound` tint/texture/height per `FoodKind`, and skip draw when `FoodKind::None`. |
| 71 | `food_fill: f32` | `lib.rs:652` | `game.rs:111, 175, 374`; `renderer.rs:429` | **BROKEN** | `renderer.rs:429` runs `world.food_fill.clamp(0.02, 1.0)` — an empty bowl (`food_fill == 0.0`) still shows a 2% food disc, and `game.rs:175` overwrites local cache eagerly before tick! Also `FoodMound` shrinks while `cat-desktop`'s cat is still walking toward it if `cat-core` already arrived (dual-brain desync!). **Fix:** Hide `FoodMound` completely when `food_fill <= 0.01 || food_kind == FoodKind::None`; remove cached `GameWorld.food_fill` and read directly from `sim.snapshot()`. |
| 72 | `food_freshness: f32` | `lib.rs:652` | *(none)* | **DROPPED** | Stale wet food looks identical to fresh food. **Fix:** Desaturate/darken `FoodMound` tint as `food_freshness → 0.0` (and surface cue if `< 0.15`). |
| 73 | `bowl_shallow: bool` | `lib.rs:652` | *(none)* | **DROPPED** | Fixed ceramic bowl geometry (`room_3d.rs:490-509`). No hotkey for `toggle_bowl_style()`. **Fix:** Swap shallow/deep bowl mesh or scale height/rim and bind UI/hotkey. |
| 74 | `water_fill: f32` | `lib.rs:652` | `game.rs:112, 187, 375` *(write-only!)* | **BROKEN** | **DEAD FIELD!** `GameWorld.water_fill` is initialized, locally set on refresh, updated every tick, and **NEVER READ** by `renderer.rs` or `main.rs`! `WaterSurface` stays permanently full at `y = 0.044` even when evaporated to `0.0`. **Fix:** Scale/lower `WaterSurface` Y position from `snap.room.water_fill`, hide when `<= 0.01`. |
| 75 | `water_separated: bool` | `lib.rs:652` | *(none)* | **DROPPED** | `WaterBowl` (`room_3d.rs:533`) and `anchor_to_world_pos(WaterStation)` (`game.rs:553`) hardcode `(-0.62, 0.36)` / `(-0.44, 0.28)`. **Fix:** Bind `toggle_water_placement()` and translate `WaterBowl`/`WaterSurface` + anchor pos between separated and beside-food coordinates. |
| 76 | `fountain_active: bool` | `lib.rs:652` | *(none)* | **DROPPED** | No fountain mesh or animated water ripple UV offset. **Fix:** Scroll `WaterSurface` UVs / shimmer specular when `fountain_active && water_fill > 0.01`. |
| 77–79 | `toy_active`, `toy_x`, `toy_y` | `lib.rs:653-655` | *(none)* | **DROPPED** | No yarn-ball/wand mesh in `room_3d.rs`; `set_toy` never called in `cat-desktop`. **Fix:** Add toy mesh, toggle key (`Y`), mouse-drag feather wand feeding `sim.set_toy(true, nx, ny, speed)`. |
| 80 | `tray_tidy: f32` | `lib.rs:656` | *(none)* | **DROPPED** | No litter tray mesh in `room_3d.rs`; `tidy_tray` never called. **Fix:** Add litter tray prop at `TidyCorner` anchor with cleanliness tint + key/button to call `tidy_tray()`. |

### 2.6 `AudioSnapshot` (7 fields — `cat-core/src/types.rs:922-930`)

*`cat-desktop/Cargo.toml:10-18` declares ZERO audio crates. Every single audio field is dropped silently.*

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 81 | `purr_intensity: f32` | `lib.rs:658` | *(none)* | **DROPPED** | No audio backend. **Fix:** Add desktop audio synthesizer (`cpal` or `rodio` — ask before adding major dep per `AGENTS.md`, or port `cat-wasm/web/audio.js` oscillator/noise formulas into a tiny zero-asset DSP synth) driven by `purr_intensity` + `breathing_phase`. |
| 82 | `solicitation_weight: f32` | `lib.rs:659` | *(none)* | **DROPPED** | Hungry solicitation trill/purr modulation dropped. **Fix:** Feed into purr synth fundamental harmonic boost. |
| 83 | `breathing_phase: f32` | `lib.rs:660` | *(none)* | **DROPPED** | Purr inhale/exhale envelope dropped. **Fix:** Gate purr amplitude envelope cleanly by `(breathing_phase * TAU).sin()`. |
| 84–85 | `vocal_event`, `vocal_seq` | `lib.rs:661-662` | *(none)* | **DROPPED** | All 6 vocals dropped (`TrillGreet`, `MeowSoft`, `MeowDemand`, `BirdChatter`, `YawnSqueak`, `HissSoft`). **Fix:** Trigger one-shot procedural vocal synth whenever `vocal_seq > last_vocal_seq`. |
| 86–87 | `foley_event`, `foley_seq` | `lib.rs:663-664` | *(none)* | **DROPPED** | All 6 foley cues dropped (`KibbleCrunch`, `WetLick`, `WaterLap`, `GroomLick`, `ScratchSisal`, `PawStep`). **Fix:** Trigger one-shot foley burst whenever `foley_seq > last_foley_seq`. |

### 2.7 `RecapSnapshot` (3 fields — `cat-core/src/types.rs:934-938`)

| # | Field | Producer Line | Consumer Location | Status | Finding & Exact Fix Spec |
|---|---|---|---|---|---|
| 88 | `status_line: String` | `lib.rs:667` | *(none)* | **DROPPED** | Desktop title bar shows no current activity/status line. **Fix:** Display `snap.recap.status_line` in HUD badge / window title. |
| 89 | `offline_summary: String` | `lib.rs:668` | *(none)* | **DROPPED** | Desktop never saves/loads or calls `advance_offline_secs`, so offline summary is always empty. **Fix:** Show welcome-back toast when non-empty after `import_save_bytes`. |
| 90 | `warning_cue: String` | `lib.rs:669` | *(none)* | **DROPPED** | Overstimulation warnings (`"Tail twitching..."`, etc.) never surface to the user! **Fix:** Render prominent gentle toast/banner when `!warning_cue.is_empty()`. |

---

## 3. `CatSimulation` Public API Coverage Audit (19 / 19 Methods)

| Method (`cat-core/src/lib.rs`) | Desktop Caller | Status | Notes / Fix |
|---|---|---|---|
| `new` (:107) | `game.rs:105` | **BROKEN** | Hardcodes `start_ms = 1_767_000_000_000`, `tz_offset_min = -480` (PST), `seed = 4242`; then immediately locks clock to `9.5` (:106). **Fix:** Read real `SystemTime::now()`, local TZ offset, persistent seed/save file. |
| `set_breed` (:163) | `game.rs:154` | **BROKEN** | Only passes 3 of 8 `BreedArchetypeId` variants (`game.rs:540-547`). Also does NOT reset `GameWorld` position/timers/skeleton or clear `petting_active`! (Upstream `cat-core/src/lib.rs:163-196` also fails to clear `self.sensory`.) |
| `tick` (:199) | `game.rs:369` | **PARTIAL** | Advances synthetic `sim_utc_ms` (`game.rs:366-368`) instead of wall clock; double-clamps `dt` (`0.001..0.05` vs core `0.25`). |
| `advance_offline_secs` (:223) | *(none)* | **DROPPED** | Zero persistence. |
| `set_clock_hour` (:233) | `game.rs:106, 227, 233` | **PARTIAL** | Only cycles `9.5`/`17.5`/`21.5`; never passes `-1.0` to return to live clock. |
| `serve_food` (:243) | `game.rs:174` | **PARTIAL** | Hardcodes `FoodKind::Wet`; `DryKibble` and `Treat` unreachable! |
| `refresh_water` (:253) | `game.rs:186` | **OK*** | Calls core cleanly (visual water surface is still frozen — see #74). |
| `toggle_water_placement` (:260) | *(none)* | **DROPPED** | Unreachable on desktop. |
| `toggle_bowl_style` (:267) | *(none)* | **DROPPED** | Unreachable on desktop. |
| `toggle_lamp` (:274) | `game.rs:238` | **OK*** | Calls core and syncs `lamp_on` (`L` key works). |
| `slow_blink` (:281) | `game.rs:200` | **BROKEN** | Silently bundled inside `pet_cat()`; cannot send standalone slow-blink cue (and blink result is dropped visually!). |
| `brush_stroke` (:289) | `game.rs:199` | **BROKEN** | Silently bundled inside `pet_cat()`; cannot brush separately (and `fur_strokes`/`coat_gloss` dropped visually!). |
| `tidy_tray` (:297) | *(none)* | **DROPPED** | Unreachable on desktop. |
| `set_toy` (:304) | *(none)* | **DROPPED** | Unreachable on desktop. |
| `set_pointer` (:316) | `game.rs:159, 201` | **BROKEN** | Hardcodes `(0.5, 0.5, 0.25, true, PetZone::Cheek)` on click and `(0.5, 0.5, 0.0, false, PetZone::None)` on stop. **Never tracks cursor hover, velocity, or anatomical `PetZone`!** Zones `Chin`, `Forehead`, `Back`, `TailBase`, `Belly`, `Paws` (and belly overstimulation!) are 100% unreachable. |
| `snapshot` (:341) | `game.rs:108, 228, 234, 239, 372, 513` | **PARTIAL** | Reads only 6 / 90 fields (1 dead-stored). |
| `snapshot_json` (:347) | *(none)* | **DROPPED** | Useful for automated parity verification / telemetry export. |
| `export_save_bytes` (:353) | *(none)* | **DROPPED** | Zero save-on-quit / autosave! |
| `import_save_bytes` (:383) | *(none)* | **DROPPED** | Zero load-on-startup! |

---

## 4. Dual-Brain State-Machine Collisions & Runtime Race Conditions

`GameWorld` (`game.rs:72-97`) duplicates state that `cat-core` already owns, creating four concrete desync bugs:

1. **Two Unsynchronized Brains (`game.rs:403-412` vs `cat-core/src/brain.rs`):**
   - `cat-core` runs a full autonomous utility planner + multi-phase ritual HFSM in normalized `(0..1, 0..1)` space (`WALK_SPEED = 0.16`).
   - `GameWorld` runs a separate ad-hoc timer FSM (`walking_override`, `pending_bowl_target`, `eat_drink_timer = 5.5s`, `purr_timer = 3.2s`, `manual_pose_timer = 18.0s`) in 3D world meters (`NATURAL_WALK_SPEED = 0.1846`).
   - When the user clicks `F` (`serve_food`), `GameWorld` walks the 3D cat to `(0.35, 0.011, 0.24)` and forces `"Eat_Drink"` for `5.5 s`, while `cat-core` walks at its own pace and starts/stops draining `food_fill` independently. Result: food bowl drains before or after the desktop cat actually eats, and the cat stands back up while `cat-core` is still in `CrouchEat` (or vice versa).
2. **Same-Frame Double-Transition Pop (`game.rs:383-386` & `391-394` → `491-493`):**
   - When `purr_timer` expires (`game.rs:381`), line 385 executes `self.skeleton.transition_to("Idle_Breathe", 0.35)` — overwriting `previous_clip = "Happy_Purr"`, `current_clip = "Idle_Breathe"`, `time = 0.0`.
   - **Within the same `tick()` call**, line 414 runs `update_locomotion()`. If `snap_posture` is `Sit`/`Loaf` (`"Sit_Loaf"`) or `CurledBall` (`"Flop_Melt"`), line 492 fires `self.skeleton.transition_to(desired_clip, 0.32)` **a second time**.
   - That clobbers `previous_clip` with `"Idle_Breathe"` at `prev_time = 0.0`, destroying the fade out of `"Happy_Purr"` and snapping instantaneously to frame 0 of `"Idle_Breathe"` before blending! Exact same bug hits `eat_drink_timer` at `game.rs:391-394`.
3. **Stale State on `select_breed()` (`game.rs:151-155`):**
   - `cat-core::CatSimulation::set_breed` resets `brain`, `biomech`, `sleep_stage`, `stimulation_load`, `pending`, and puts the cat at `initial_anchor`.
   - `GameWorld::select_breed` only updates `self.breed_index` and calls `self.sim.set_breed(...)`. It **does not** reset `cat_pos`, `cat_yaw`, `target_pos`, `walking_override`, `pending_bowl_target`, `eat_drink_timer`, `purr_timer`, `petting_active`, `manual_pose_timer`, `food_fill`, `water_fill`, `lamp_on`, or `skeleton`! Switching breeds mid-walk or mid-pet leaves the desktop cat moonwalking/purring at the old coordinates while `cat-core` thinks it's calmly sitting at `SunbeamRug`.
   - **Upstream `cat-core` bug exposed:** `cat-core/src/lib.rs:163-196` does **not** reset `self.sensory` (`petting`, `toy_active`) inside `set_breed()`, leaking active petting across breeds.
4. **Silent `0.18 m` Anchor Deadzone (`game.rs:409`):**
   - `if desired.distance(self.target_pos) > 0.18` silently ignores small sunbeam drifts and any move `<= 0.18 m` (including `SunbeamRug ↔ RoomCenter`, which map to the same point anyway at `game.rs:551`).
5. **No `manual_pose_timer` Expiry Handling / User Override Safety (`game.rs:209-223, 396-398`):**
   - `toggle_sit_or_nap()` locks the cat in a pose for exactly `18.0 s`, then silently snaps back to `cat-core`'s posture without informing `cat-core` that the user asked the cat to sit/nap (so `cat-core` keeps evaluating standing/walking utilities underneath).

**Fix Spec (Unified Ownership):** Make `cat-core` the single authority for intention, posture, sleep, drives, room resources, and petting/overstim. Add a tiny `GameWorld` navigation layer that mirrors `cat-core`'s `target_anchor` (or syncs 3D pose back into `cat-core`), eliminate `purr_timer`/`eat_drink_timer`/`walking_override` duplicates, and coalesce animation transitions once per tick at the end of `tick()`.

---

## 5. `assets.rs` & `skeleton.rs` Rig, Animation, Morph & Asset Pipeline Audit

### 5.1 Asset Resolution & v2 vs v3 GLB Manifest Mismatch

Inspected directly from disk GLB JSON headers:

| Asset | Joints | Morph Targets | Meshes | Animation Clips | Vertex Attributes |
|---|---:|---:|---|---|---|
| `v2_overhaul/cat_v2_desktop.glb` | 36 | **0** | 8 (`cat`, `Cat_Eyelid_L/R`, `Cat_Whiskers`, `CatEye_Cornea_L/R`, `CatEye_Iris_L/R`) | 6 (`Eat_Drink`, `Flop_Melt`, `Happy_Purr`, `Idle_Breathe`, `Sit_Loaf`, `Walk`) | `JOINTS_0, NORMAL, POSITION, TEXCOORD_0, WEIGHTS_0, _FURATTR` |
| `v3_cat_studio/cat_v3_studio_web.glb` | 36 | **4** (`Morph_CobbyBSH`, `Morph_DollPersian`, `Morph_RegalRagdoll`, `Morph_SleekTabby`) | 11 (+`Cat_EyeRim_L/R`, +`Cat_FurCards`) | 9 (`Eat_Drink`, `Flop_Melt`, `Happy_Purr`, `Idle_LookAround`, `Sit_Loaf`, `Turn_Step`, `Walk_Brisk`, `Walk_Cobby`, `Walk_Plush`) | `JOINTS_0, NORMAL, POSITION, TEXCOORD_0, TEXCOORD_1, WEIGHTS_0, _CARDZONE, _FURATTR` |
| `candidate_b/hero_cat_b_game.glb` | **75** | 0 | 5 | 3 | `COLOR_0..2, JOINTS_0, ...` |

- **`assets.rs:219-236` (`resolve_glb_path`):** Only searches `cat_v2_desktop.glb`, `dollface_cat_32k_desktop.glb`, `dollface_cat_mobile.glb`, `dollface_cat_11k.glb`. Never checks `cat_v3_studio.glb`!
- **Repo missing `assets/` directory:** `assets/` does not exist; default startup fails unconditionally.
- **Hardcoded clip names incompatible with v3 (`game.rs:118, 179, 191, 219, 385, 393, 445, 466, 481, 488`; `main.rs:123`):** Desktop hardcodes `"Idle_Breathe"` and `"Walk"`. If `cat_v3_studio.glb` is passed via `--assets`, `rig.clips.get(...)` (`skeleton.rs:75`) silently returns `None`, **freezing the cat in rigid bind/rest pose**!
- **Hardcoded single walk speed (`game.rs:67`):** `NATURAL_WALK_SPEED = 0.1846` matches `v2_cat_meta.json` (`0.184615...`), NOT v3 (`Walk_Plush: 0.1534`, `Walk_Cobby: 0.137`, `Walk_Brisk: 0.2516`), causing foot slip on v3 walks if loaded without metadata JSON.

### 5.2 `assets.rs` Parsing Bugs & Dropped GLB Data

| Line(s) | Bug | Impact | Fix Spec |
|---|---|---|---|
| `assets.rs:10, 409`; `skeleton.rs:124` | `MAX_BONES = 64` silent clamping (`clamp_j` clamps joint `>= 64` to `63`; `skeleton.rs:124` breaks). | Any rig with >64 joints (e.g. `hero_cat_b_game.glb` with **75** joints) silently collapses stray vertices onto bone 63 instead of returning an error. | Return `Err(...)` if `joint_nodes.len() > MAX_BONES` (or bump `MAX_BONES` to 128). |
| `assets.rs:42-47, 326-334` | `NodeRest` omits `name: String` (and `CatRigAsset` has no `node_by_name` map). | Impossible to address `Head`, `Neck1`, `Neck2`, `Eye_L/R`, `Eyelid_L/R`, `Ear_L/R`, `Tail1..Tail6`, `Chest`, `Spine2`, `Paw_*` in `skeleton.rs`! | Add `name: String` to `NodeRest` and `bone_map: BTreeMap<String, usize>` to `CatRigAsset`. |
| `assets.rs:262-277` | `classify_part` lacks `EyeRim` and `FurCards` variants. | Loading `cat_v3_studio.glb` classifies `Cat_EyeRim_L/R` and `Cat_FurCards` as `CatPartKind::Body` → extrudes **16 fur shells** off eye rims & fur cards, casts shadows from alpha cards, and paints coat albedo on eye rims! | Add `CatPartKind::EyeRim` and `CatPartKind::FurCards`; classify `"eyerim"` and `"furcard"`. |
| `assets.rs:364-430` | Ignores `TEXCOORD_1`, `_CARDZONE`, and `prim.morph_targets()`. | v3 fur-card coat UV lookup (`TEXCOORD_1`), zone fluff scaling (`_CARDZONE`), and all 4 breed morph targets are silently discarded. | Parse `TEXCOORD_1` → `uv1`, `_CARDZONE` → `card_zone`, and morph deltas into GPU vertex buffer / storage buffer or CPU-blended rest buffer on breed switch. |
| `assets.rs:466` | `ReadOutputs::MorphTargetWeights(_) => continue`. | Drops any glTF animated morph weight curves. | Retain `AnimValues::MorphWeights` when morph targets are supported. |
| `assets.rs:444-473` | Ignores `ch.sampler().interpolation()`. | **477 channels in `cat_v2_desktop.glb` and 714 channels in `cat_v3_studio_web.glb` use `STEP` interpolation!** `assets.rs` silently treats them as `LINEAR` (and would misread `CUBICSPLINE` tangents as keyframes!). | Store `Interpolation::{Linear, Step, CubicSpline}` on `AnimChannel` and honor `STEP` in `sample_clip`. |
| `assets.rs:279-308` | `read_vec3_accessor` does NOT validate `data_type == F32`, `dimensions == Vec3`, or `normalized == false`. | Non-float/packed `_FURATTR` accessor would decode garbage bytes as vertex fur lengths silently. | Check `accessor.data_type() == DataType::F32` and `accessor.dimensions() == Dimensions::Vec3`; return `Result` on mismatch. |
| `assets.rs:357-361` | `parse_submeshes` ignores `node.transform()` and `node.skin()` (both GLBs currently have `skin=0`, `has_xform=False`, so latent today). | Any future unskinned/transformed submesh node snaps to origin bound to bone 0. | Store `node_index` & `is_skinned` per `CatSubmesh` and assert/handle non-skinned nodes. |
| `assets.rs:14, 487` | Ignores `gltf::import`'s `_images` and material PBR definitions (`roughness`, `base_color`, `alpha_mode`). | All material parameters hardcoded in `renderer.rs:470-480`. | Fine only if documented, otherwise read material metadata or centralize in asset manifest JSON. |

### 5.3 `skeleton.rs` Playback & Procedural Layer Bugs

| Line(s) | Bug | Impact | Fix Spec |
|---|---|---|---|
| `skeleton.rs:6-14, 38-48` | Single `previous_clip` slot. | Interrupting a crossfade pops instantly from old clip to `current_clip`. No multi-layer tracks (idle breathing + walk + action + additive ears/tail/head/blink). | Upgrade to N-track weighted pose graph (base locomotion/posture + action mask + additive procedural `cat-core` layer + foot IK). |
| `skeleton.rs:54-55` | `prev_time` advances at `1.0x`, ignoring previous clip's `speed_scale`. | Blending out of a fast `1.6x` walk into idle abruptly slows the feet mid-crossfade causing foot-slide pop. | Store `prev_speed_scale: f32` and advance `prev_time += dt * prev_speed_scale`. |
| `skeleton.rs:70-119` | **9 heap `Vec` allocations per frame** (`cur_t`, `cur_r`, `cur_s`, `prev_t`, `prev_r`, `prev_s`, `locals`, `globals`, `states`). | Unnecessary GC-free heap churn every frame (trivial scratch reuse eliminates it). | Keep reusable pose scratch buffers on `SkeletonPlayer` or pass `&mut PoseScratch`. |
| `skeleton.rs:210-214` | Always loops clips via `rem_euclid(clip.duration)`. | No one-shot playback / clamping for future wake/stretch/sit-down transition clips. | Add `looping: bool` flag on playback slot. |
| `skeleton.rs:70-138` | Zero procedural bone overrides, zero bone scaling, zero phase matching, zero IK. | Entire `cat-core` biomechanics layer is invisible; no breed head/tail/ear scaling; gait transitions don't match footfall phase. | Apply additive quaternion overrides after clip blend (using named `bone_map`), scale `Head`/`Tail1`/`Ear_L/R`, and add phase-normalized crossfade between walk clips. |

### 5.4 Skating Turn-in-Place & Locomotion Math Bugs (`game.rs:423-495`)

1. **Skating turn-in-place (`game.rs:436-450`):** `align = ang_err.cos().max(0.0).powf(2.2)`. When `|ang_err| >= 90°`, `desired_speed = 0.0`, so `cat_pos` stops translating while `skeleton` plays **`"Walk"` at `pivot_min = 0.68x` speed**! Classic moonwalk/ice-skate pivot.
2. **Skating bowl alignment (`game.rs:463-467`):** While rotating toward the bowl (`|b_err| > 0.08`), `move_speed` decays to `0` while `"Walk"` plays at **`0.60x` speed** with zero translation.
   - **Fix:** Use `"Turn_Step"` clip (from `cat_v3_studio.glb`) whenever `|ang_err| > 0.42` or `|b_err| > 0.08`, and blend cleanly into breed walk once aligned.
3. **Zero obstacle/wall collision (`game.rs:441-443`):** Nothing clamps `cat_pos` inside room walls (`x ∈ [-1.79, 2.09]`, `z > -1.49`) or steers around `Armchair`, `CatTree`, `LampPole`, or bowls!
4. **Fixed `cat_pos.y = 0.011` (`game.rs:120, 176, 188, 551-558`):** Hardcoded to top of `WovenRug` (`y = 0.011`). The rug (`room_3d.rs:250-254`) has radius `0.74–0.76 m` centered at `(0.0, 0.0, 0.04)`. Outside the rug, floor is `y = 0.0` — so the cat **floats 11 mm in mid-air** at `Armchair`, `WindowPerch`, `ScratchPost`, and `TidyCorner`!
   - **Fix:** Sample analytical `floor_height_at(x, z)` returning `0.011` inside rug radius (with smooth bevel) and `0.0` on oak floor, plus real furniture perch heights when jumping up.

### 5.5 Breed Personality & Eye-Color Mapping Divergence

| Index | `BREED_SPECS` (`assets.rs:91-182`) | Desktop `core_breed_idx` → `BreedArchetypeId` (`game.rs:540-547`) | WebGL `core` → `BreedArchetypeId` (`build_v3_studio_card.py:56-147` + `cat-wasm`) | Iris L/R Match? |
|---:|---|---|---|---|
| 0 | Ragdoll (`ragdoll`) | `0 → Siamese` | `2 → Tuxedo` | Both `blue / blue` |
| 1 | Blue-White BSH (`bsh_blue_white`) | `2 → BritishShorthair` | `2 → Tuxedo` | Both `copper / copper` |
| 2 | Cream-White BLH (`blh_cream_white`) | `2 → BritishShorthair` | `2 → Tuxedo` | Both `copper / copper` |
| 3 | Ginger Tabby (`ginger_tabby`) | `1 → OrangeMackerelTabby` | `0 → OrangeMackerelTabby` | Both `amber / amber` |
| 4 | Odd-Eye Persian (`persian_oddeye`) | `0 → Siamese` | `2 → Tuxedo` | **SWAPPED!** Desktop: `L=blue, R=amber` (`assets.rs:136-137`) vs WebGL: `L=amber, R=blue` (`build_v3_studio_card.py:101`) |
| 5 | Golden Tabby (`golden_tabby`) | `1 → OrangeMackerelTabby` | `0 → OrangeMackerelTabby` | Both `bluegrey / bluegrey` |
| 6 | Tuxedo Longhair (`tuxedo_longhair`) | `0 → Siamese` *(not Tuxedo!)* | `0 → OrangeMackerelTabby` *(not Tuxedo!)* | Both `amber / amber` |
| 7 | Silver Chinchilla (`silver_chinchilla`) | `0 → Siamese` | `2 → Tuxedo` | Both `violet / violet` |
| 8 | Seal Point Himalayan (`seal_himalayan`) | `0 → Siamese` | `1 → ClassicBrownTabby` *(not Siamese!)* | Both `blue / blue` |

**5 of 8** `cat-core` breed personalities (`ClassicBrownTabby`, `Tuxedo`, `Calico`, `SolidBlack`, `RussianBlue`) are **completely unreachable** on desktop Rust!

---

## 6. `main.rs` Input, Camera, Hit-Testing, CLI & Lifecycle Audit

| Line(s) | Bug / Gap | Impact | Fix Spec |
|---|---|---|---|
| `main.rs:308-314` | Missing `key_ev.repeat` check. | Holding `T`/`L`/`C`/`S`/`P`/`F`/`W`/`1-9` spams OS key-repeat events (compare WebGL `if (e.repeat) return;`). | Guard with `if !key_ev.repeat && key_ev.state == ElementState::Pressed`. |
| `main.rs:271-300` | Left-drag only orbits; no hover `set_pointer`; no floor-click-to-walk; no right-click action; no toy/brush/slow-blink/tray/bowl/food-kind hotkeys. | Cat has zero pointer awareness (gaze/ears never follow mouse), cannot be called to a floor spot, cannot be brushed or played with. | Forward `CursorMoved` normalized coords + velocity to `sim.set_pointer` (always when not orbiting); on short click hit-test `PetZone` (bone capsule/OBB) on cat, else raycast floor to call cat. Add hotkeys for `K`/`E` (kibble/treat), `Y` (toy), `B` (brush), `G` (slow blink), `R` (turn & walk), `N` (tidy tray), `V`/`J` (bowl/water style). |
| `main.rs:276`; `game.rs:498-509` | Clicking cat uses a fixed `0.26 m` sphere at `cat_pos + (0, 0.22, 0)` and always sends `PetZone::Cheek` (`game.rs:201`). | Clicking the tail, belly, back, or paws registers as `Cheek`; sphere misses head when stretched/eating and hits empty air when loafed/napping. No `WindowEvent::Focused(false)` handler to clear `self.dragging`. | Raycast against per-bone capsules (`Head`, `Neck`, `Chest`/`Back`, `Belly`, `Tail`, `Paws`) mapped directly to `PetZone`; clear `dragging`/`press_pos` on `Focused(false)`. |
| `game.rs:251-283` | Camera orbit has NO wall/floor/furniture collision clamping; `FaceCloseUp` sets `cam_target` once and never tracks the cat if it moves; `HeroThreeQuarter` drifts `cam_target` even mid-manual drag. | Orbiting past room walls (`z=-1.55`, `x=-1.85`, `x=2.15`) blocks the screen behind exterior wall backs (`Walls` uses `Back` culling? Actually `build_box` creates outward faces on walls too, so camera gets occluded by solid walls!). `FaceCloseUp` drifts away when cat walks. | Clamp camera ray against room interior AABB `[−1.74..2.04] × [0.06..2.5] × [−1.44..3.0]`; track cat delta onto both `cam_target` and `eye` (like WebGL `build_v3_studio_card.py:1721-1726`). |
| `main.rs:96-126` | `run_headless_proof` ignores `args.breed_index` (`--breed`), hardcoding breeds `0`, `3`, `4`. | CLI `--breed` flag silently does nothing in `--render-proof` mode. | Pass `args.breed_index` to panel 1 (or document/honor flag). |
| `main.rs:338` | Unconditional `win.request_redraw()` every frame; title string reallocated & compared every frame (`333-336`). | Ignores `cat-core`'s 15/30/60 FPS power budget. | Throttle redraws using `WaitUntil` when idle/sleeping; throttle title updates to `>= 200 ms`. |
| `main.rs:205-255, 259` | Zero save/load lifecycle (`export_save_bytes` / `import_save_bytes` / `advance_offline_secs`). | Every launch wipes the companion's trust, routine bins, days together, bowls, and tray! | Load save file on `resumed()` (e.g. `dirs::data_local_dir()/sunbeam_cats/save.cat0`), run offline catchup using `SystemTime::now()`, autosave periodically & on `CloseRequested` (atomic temp+rename). |
| `main.rs:381-390` | No audio initialization anywhere. | Completely silent desktop app. | Add `audio` module consuming `snap.audio`. |
| `renderer.rs:640-646` | `SurfaceError::Lost \| Outdated \| Timeout` returns `Ok(())` without re-requesting redraw or logging. | Acceptable for single transient frame; safe to add redraw request so window doesn't stall if event loop parks. | Call `win.request_redraw()` on transient recover if `WaitUntil` is introduced. |

---

## 7. Room Coordinate & Grounding Mismatch (`cat-core/room.rs` vs `game.rs` vs `room_3d.rs`)

| Anchor (`RoomAnchorId`) | `cat-core/room.rs:75-99` `(0..1, 0..1)` | `game.rs:549-560` `(x, y, z)` | `room_3d.rs` Actual Geometry | Defect |
|---|---|---|---|---|
| `SunbeamRug` | Dynamic `(sunbeam_x, sunbeam_y)` if warm else `(0.48, 0.70)` | `(0.0, 0.011, 0.04)` | Rug cylinder `c=(0,0,0.04), r=0.74..0.76, top=0.011` | Hardcoded; ignores drifting sunbeam; **identical** to `RoomCenter`! |
| `RoomCenter` | `(0.50, 0.68)` | `(0.0, 0.011, 0.04)` | Same rug | Collides identically with `SunbeamRug`. |
| `FoodMat` | `(0.34, 0.85)` *(left side in 2D!)* | `(0.38, 0.011, 0.28)` *(right side in 3D!)* | `FoodBowl c=(0.56,0,0.34), r=0.105` | Left/right mirrored vs `cat-core` 2D! Also `0.19 m` standoff < `serve_food`'s `0.233 m` (`eat_head_fwd_m = 0.257 m` → snout penetrates past bowl center!). |
| `WaterStation` | `(0.63, 0.85)` separated / `(0.41, 0.86)` beside *(right side in 2D!)* | `(-0.44, 0.011, 0.28)` *(left side in 3D!)* | `WaterBowl c=(-0.62,0,0.36), r=0.11` | Left/right mirrored vs `cat-core` 2D! Ignores `water_separated`; `0.197 m` standoff < `0.233 m`! |
| `WindowPerch` | `(0.21, 0.39)` | `(-0.15, 0.011, -0.82)` | Sill at `(-0.15, 0.42, -1.45)` | **Floats 11 mm** above oak floor (`r=0.83 > rug 0.76`), **0.63 m away** from sill on empty floor! |
| `Armchair` | `(0.14, 0.65)` | `(-0.72, 0.011, -0.45)` | Chair `x ∈ [-1.48,-0.76], z ∈ [-1.16,-0.48], seat top=0.385` | **Floats 11 mm** above oak floor (`r=0.85 > rug 0.76`), stands outside armrest corner instead of on cushion. |
| `ScratchPost` | `(0.74, 0.57)` | `(0.68, 0.011, -0.58)` | CatTree base `x ∈ [0.70,1.34], z ∈ [-1.10,-0.58], top=0.05` | **Floats 11 mm** above oak floor (`r=0.89 > rug 0.76`), clips edge of plush base. |
| `CardboardBox` | `(0.84, 0.70)` | `(0.45, 0.011, -0.25)` | **MISSING PROP** | Cat walks to empty space on rug. |
| `TidyCorner` | `(0.88, 0.56)` | `(-0.85, 0.011, -0.15)` | **MISSING PROP** | **Floats 11 mm** above oak floor (`r=0.86 > rug 0.76`); no litter tray prop exists! |

*Note: `v2_overhaul/cozy_living_room.glb` (33 meshes: plants, curtains, brass chair legs, framed art, ceramic bowls) sits unused while `room_3d.rs` builds primitive boxes and cylinders.*

---

## 8. Renderer & Shader Divergence Matrix: Desktop Rust (`wgpu`) vs WebGL Studio Card (`Three.js`)

| Subsystem | Desktop Rust (`renderer.rs` + `*.wgsl`) | WebGL Studio Card (`build_v3_studio_card.py`) | Impact & Fix Spec |
|---|---|---|---|
| **Stage / Camera Freedom** | Enclosed 3-wall living room (`room_3d.rs:271-304`) with primitive boxes; orbiting clips outside walls (no collision). | Wide-open unobstructed 7.2 m studio circle with fog fade (`:588-654`), full 360° orbit (`maxPolarAngle = 0.492π`). | Add wall-safe camera clamping (or toggleable Studio vs Living Room mode using `cozy_living_room.glb`). |
| **IBL / Environment Lighting** | **None.** Flat hemisphere gradient only (`cat.wgsl:197`, `room.wgsl:104`). | `PMREMGenerator` + `RoomEnvironment` + **2 bright softbox window panels** (`:592-606`). | Bake/load small equirectangular studio cubemap texture in `renderer.rs` for cornea/fur IBL reflections. |
| **Cornea / Eye Catchlights** | Hardcoded 2 Blinn-Phong dots (`cat.wgsl:154-162`, `l` + constant `fill_l`); no window reflection shape, static regardless of room window. | `MeshPhysicalMaterial` `clearcoat: 1.0`, `roughness: 0.008`, `envMapIntensity: 3.6` reflecting softbox windows (`:1346-1356`). | Sample env cubemap + procedural rectangular softbox reflection in `cat.wgsl` `MODE_CORNEA`. |
| **Eye Rims & Eyelids** | No `EyeRim` mesh (v2 GLB); `Eyelid` is flat untextured `MODE_SOLID` (`renderer.rs:474`, `cat.wgsl:173-179`) using raw sRGB-looking floats in linear space (washed out!). | Dedicated glossy `Cat_EyeRim_L/R` (`:1357-1368`) + gradient dark-lash-line eyelid texture (`:517-530, 1369-1374`). | Load v3 `EyeRim`, convert `eyelid_rgb` sRGB→linear, add UV lash-line gradient shader for `CatPartKind::Eyelid`. |
| **Pupil Reactivity** | Static PNG (`cat.wgsl:165-171`). | Static JPG (`:1329-1341`). *(Both broken!)* | Implement radial pupil slit shader in `cat.wgsl` (and GLSL) driven by `snap.cat.pupil_dilation`. |
| **Fur Cards (Cheek Ruff / Ear Furnishings / Tail Plume)** | **Absent.** (`cat_v2_desktop.glb` has none; `assets.rs` cannot classify `Cat_FurCards`). | 597 skinned `Cat_FurCards` with silhouette alpha weighting + per-breed zone fluff lengths (`:1256-1328`). | Load `cat_v3_studio.glb`, add `CatPartKind::FurCards`, port fur-card shader with `TEXCOORD_1` + `_CARDZONE`. |
| **Fur Shells Pipeline** | **16** shells, procedural `hash21` strands (`cat.wgsl:128-143`), **world-Y** gravity droop (`:81`), **`ALPHA_BLENDING` + `depth_write: true` + `alpha_to_coverage: true` + `cull_mode: None`** (`renderer.rs:1446-1452`)! Risk: inner shells write depth and cut out outer pixels at grazing silhouettes / backfaces. | **10** shells (4 software GL), `fur_strands_256.png`, **object-space** droop (`:1406` — flips sideways/up when cat turns!), `depthWrite: false`, `FrontSide` (`:1383-1437`). | Keep desktop's superior **world-space** droop (add velocity inertia + `FurStroke` bend!), switch fur shells to `depth_write: false`, `cull_mode: Some(Face::Back)`, keep `ALPHA_BLENDING` (drop conflicting `alpha_to_coverage` or use crisp binary coverage mask without blend). |
| **Dead Uniforms** | `u_cat.fur_params.w` (`world.elapsed_secs`, `renderer.rs:480, 490`) and `u_cat.tint_roughness.w` (`0.85`/`0.92`, `:479, 489`) are **never read in `cat.wgsl`**! | `uFurTex` and `uFurScale` live; no time uniform. | Wire `coat_gloss` + `agouti_sheen` to `tint_roughness.w`; wire `FurStroke` / subtle breeze / `rem_twitch` / `back_skin_ripple` to `fur_params.w`. |
| **Texture Filtering & Mipmaps** | `mip_level_count: 1` (`renderer.rs:858`), `textureSampleLevel(..., 0.0)` (`cat.wgsl:165, 181, 224`) → shimmering/aliasing at distance! | Three.js auto mipmaps + trilinear filtering. | Generate mip chains on upload and use `textureSample` (not `SampleLevel 0.0`) in fragment shaders. |
| **Shadow Map** | `1024×1024` ortho `±1.8 m` following `cat_pos` with **no texel snapping** (`renderer.rs:367-374`) → crawling shadow shimmer while walking! `Walls`/`LampShade` don't cast shadows; lamp light unshadowed; `cat` shadow casts only `Body` (misses fur/whiskers). | `2048×2048` (512 software) `PCFSoftShadowMap` `±2.2 m`, plus soft contact shadow disc (`:763-769`). | Snap light-space ortho origin to texel multiples, bump to `2048`, add soft contact shadow blob or tighter frustum around cat. |
| **Linear / sRGB Handling** | `Rgba8UnormSrgb` target (`renderer.rs:167, 200`); `clear_color` (`game.rs:332, 345, 358`) and `eyelid_rgb`/`whisker` tint (`renderer.rs:474-475`) are fed as raw floats without sRGB→linear conversion (washed out!). | `THREE.SRGBColorSpace` converts `Color` values properly. | Apply `srgb_to_linear` to `clear_color`, `eyelid_rgb`, `whisker` tint, and `room_3d.rs` `tint`/vertex colors. |
| **Breed Morphs & Bone Proportions** | **Zero.** All 9 breeds share identical body/head/ear/tail geometry. | Live interpolated 4 morph targets + `scale` + `headScale` + `tailScale` + `cardZones` (`:1526-1538`). | Implement in `assets.rs` + `skeleton.rs`. |
| **Procedural Gaze / Blink** | **Zero.** Completely frozen face. | Undo-before-mixer Euler hack on `Head`, `Neck2`, `Eyelid_L/R` (`:1653-1701`, ignores `cat-core`!). | Replace both hacks with clean `cat-core`-driven additive quaternion layer in `skeleton.rs`. |
| **Walk Clips & Turn Clip** | Single `"Walk"` clip (v2); skating moonwalk pivot! | 3 breed walks (`Walk_Plush`/`Walk_Cobby`/`Walk_Brisk`) + `Turn_Step` (`:1609-1630`). | Adopt v3 clips + metadata speeds + `Turn_Step` on desktop. |
| **Bowls & Toy Visuals** | Fixed bowls permanently in room; `WaterSurface` frozen; `FoodMound` never hides (`clamp(0.02, 1.0)`); no toy, no litter tray, no sparkles/click ring. | On-demand ceramic bowl hiding food/water discs cleanly; bouncing yarn ball toy; floor-click ring; pet sparkles. | Add toy, litter tray, dynamic `FoodMound`/`WaterSurface`/`water_separated`/`bowl_shallow`, click ripple, subtle sparkles. |
| **Audio** | **None.** (`Cargo.toml` has zero audio deps.) | Bundled `audio.js` Web Audio synth wired to `snap.audio`. | Add desktop synth consuming `snap.audio` (`purr_intensity`, `vocal_seq`, `foley_seq`). |

---

## 9. Dependency-Ordered Fix Spec

### P0 — Restore Real `cat-core` Authority & Fix Broken Runtime State
1. **Unify `BreedSpec` ↔ `BreedArchetypeId` & Eye Colors:** Add exact `core_breed: BreedArchetypeId` on `BREED_SPECS` (use all 8 variants accurately; fix `persian_oddeye` L/R eye swap against WebGL `BREED_DEFS`!).
2. **Fix `assets.rs` Parsing Contract:** Add `name` + `bone_map` on `CatRigAsset`; honor glTF `STEP` interpolation (fixes 477 v2 / 714 v3 channels); return `Err` when `joint_nodes.len() > MAX_BONES`; validate `_FURATTR` accessor type/dims; add `EyeRim` & `FurCards` to `CatPartKind`; load `TEXCOORD_1`, `_CARDZONE`, and morph targets; add `cat_v3_studio.glb` + `v3_cat_meta.json` resolution (and bundle/symlink `assets/` cleanly or document packager).
3. **Eliminate Dual-Brain Collisions (`game.rs`):** Remove parallel `purr_timer`/`eat_drink_timer`/`walking_override` overrides and dead `GameWorld.water_fill`/`food_fill` caches; read directly from `sim.snapshot()`; coalesce animation transitions once per tick (fixes double-transition pop at `game.rs:385→492`); reset `GameWorld` + `skeleton` cleanly in `select_breed()` (and fix upstream `cat-core/src/lib.rs:163` to clear `self.sensory`).
4. **Fix Input, Raycast & Lifecycle (`main.rs`):** Guard `key_ev.repeat`; clear `dragging` on `Focused(false)`; forward live pointer hover/velocity + bone-capsule `PetZone` raycasts to `sim.set_pointer`; add floor-click-to-walk, `FoodKind` selection, toy (`Y`), brush (`B`), slow-blink (`G`), bowl/water/tray controls; wire `export_save_bytes`/`import_save_bytes`/`advance_offline_secs` + real `SystemTime` / TZ offset; honor `snap.time.target_fps` with `WaitUntil`.

### P1 — Make the Desktop Cat Feel Alive (`skeleton.rs` + `cat.wgsl` + Room Grounding)
5. **Layered `SkeletonPlayer` (`skeleton.rs`):** Add reusable pose scratch buffers (0 per-frame allocs), `prev_speed_scale` propagation, multi-clip blending, phase-matched breed walks + `Turn_Step` (eliminates skating pivots), and **additive `cat-core` quaternion layer** driving ALL 36 bones: `eyelid_open`/`blink_mode`, `gaze_x`/`gaze_y` (`Eye`, `Head`, `Neck1/2`), `ear_left_angle`/`ear_right_angle`/`ear_flatten`, `tail_elevation`/`tail_sway` (wave delay)/`tail_curl`, `breathing_phase`/`body_tension`, `rem_twitch`, plus breed `head`/`tail`/`ear` scale & morph weights!
6. **Shader Wiring (`cat.wgsl`):** Wire `pupil_dilation` (vertical-slit iris warp), `whisker_spread`, `tail_puff` (fur shell height on tail weights), `back_skin_ripple`, `coat_gloss` + `agouti_sheen`, and `[FurStrokeGpu; 16]` directional fur deflection. Convert sRGB uniforms/tints to linear; fix fur shell `depth_write: false` + `cull_mode: Back`; generate texture mipmaps.
7. **Unified `RoomCoordMap` & Grounding:** Align `cat-core/room.rs` `(0..1)` ↔ `room_3d.rs` world meters (fix L/R mirror on food/water!), drive `sunbeam_x/y/w/h/warmth`, `sun_elevation_deg`, `ambient_lux`, dynamic `WaterSurface` level & fountain ripple, `FoodMound` hide/kind/freshness, `water_separated`, `bowl_shallow`, missing `CardboardBox`/`TidyCorner` tray props, toy mesh, rug-bevel floor height sampling (`0.011` on rug vs `0.0` off rug), and camera room-wall collision clamping.

### P2 — Visual Parity & Desktop Audio
8. **Environment IBL, Shadow Stability & Cozy Room Asset:** Add studio/room PMREM cubemap for realistic cornea window catchlights, texel-snap the `2048×2048` shadow frustum, swap primitive `room_3d.rs` boxes for `cozy_living_room.glb` (or add open Studio toggle), add `Cat_EyeRim` + `Cat_FurCards` rendering + dark lash-line eyelid texture, and integrate lightweight overlay HUD showing `status_line`, `warning_cue`, `offline_summary`, `days_together`, and care bars.
9. **Desktop Audio Backend:** Consume `snap.audio` (`purr_intensity`, `solicitation_weight`, `breathing_phase`, `vocal_event`/`vocal_seq`, `foley_event`/`foley_seq`) with a procedural synth mirroring `cat-wasm/web/audio.js` (note: adding `cpal`/`rodio` requires user approval per `AGENTS.md`).

---

## 10. Verification Checklist for Downstream Fixes
- Add an automated signal-coverage assertion in `cat-desktop` tests confirming every `FrameSnapshot` sub-struct field is consumed or explicitly opted out in a documented manifest.
- Assert `skeleton.rs` produces distinct bone matrices when toggling `eyelid_open` (`0.0` vs `1.0`), `gaze_x`, `ear_flatten`, `tail_elevation`, `tail_sway`, `tail_curl`, and `breathing_phase`.
- Assert `GameWorld` never calls `transition_to` twice in a single `tick()` and `select_breed()` resets `cat_pos`, timers, `petting_active`, and `sim.sensory`.
- Assert `FoodMound` and `WaterSurface` disappear cleanly at fill `<= 0.01`, and `cat_pos.y == 0.0` when standing off the rug.
