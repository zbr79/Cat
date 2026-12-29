# 16 — Forensic Audit: Web/WASM Bridge & Studio HTML Runtime Divergence

**Scope:** Read-only line-by-line audit of `cat-wasm` C-ABI bridge, 2D web client (`app.js`, `renderer.js`, `index.html`, `audio.js`, `styles.css`), `cat-core` wire contract (`lib.rs`, `types.rs`, `save.rs`, `room.rs`, `biomechanics.rs`, `genome.rs`), and the 3D studio preview builder (`build_v3_studio_card.py` + `verify_v3_card.py`).  
**Repository untouched:** `<REPO_ROOT>` was read only (zero edits).  
**Evidence labels:** `HIGH` (direct code/tool proof), `MED` (code pattern + runtime inference without live browser run), `LOW` (minor/edge risk), `GUESS` (none used for core findings).

---

## Executive Summary

| Metric | Value | Evidence |
|---|---|---|
| `FrameSnapshot` leaf fields emitted by `cat-core` (`save.rs:561-820`) | **90** (89 unique names; `breathing_phase` in both `cat` & `audio`) + 4 `fur_strokes[*]` subfields | `HIGH` |
| Fields consumed by **2D web app** (`app.js` + `renderer.js` + `audio.js`) | **89 / 90** (`cat.body_tension` dropped everywhere) | `HIGH` |
| Fields consumed by **3D studio card** (`build_v3_studio_card.py`) even under real `rust-wasm` | **11 / 90 (12.2%)** (`drives.{hunger,thirst,trust}`, `audio.*` 7, `room.fountain_active`) — **79 / 90 dropped (87.8%)** | `HIGH` |
| Fields emitted by **CSP-JS fallback** (`createCspSafeCatBrain`, line 817) | **15** total (**10 / 90** schema-valid; `drives.energy` fake, `cat.action` lowercase non-enum, `vocal_event:"Trill"` invalid, `room.fountain_active` missing) | `HIGH` |
| `cat-wasm` C-ABI exports actually called by 3D studio card | **10 / 23** (missing save/load, offline skip, water move, bowl style, lamp, tray, alloc/dealloc) | `HIGH` |
| `cat-core` `cat_wasm.wasm` size (release, zero external deps, `#![forbid(unsafe_code)]`) | **160.3 KB raw / 60.6 KB gz / 80.8 KB gz+b64** across 11,109 lines of pure Rust | `HIGH` |
| Antigravity preview CSP (`verify_v3_card.py:12-16`) | `script-src 'unsafe-inline' ...` — **no `'wasm-unsafe-eval'`, no `'unsafe-eval'`** | `HIGH` |

**Core conclusion:** Two independent disconnects make the interactive 3D studio preview feel impoverished compared to `cat-core`:
1. Under Antigravity's CSP, `WebAssembly.instantiate` is disallowed and silently caught (`build_v3_studio_card.py:1214-1224`), dumping the user into a 37-line fake JS stub (`createCspSafeCatBrain`) with silent audio bugs (`"Trill"` instead of `"TrillGreet"`), zero breed/clock/touch-zone/autonomy logic, and fake stats.
2. **Even when real `rust-wasm` runs**, the 3D studio runtime ignores **79 of 90** `cat-core` fields, never tells `cat-core` when the toy is turned ON, passes the wrong `FoodKind` code (`1` DryKibble labeled as wet salmon), polls snapshots at 5 Hz while ticking at 60 Hz (dropping ~11/12 one-shot audio events), maps 9 studio breeds onto only 3 `core` IDs (mapping Tuxedo to Orange Tabby!), and drives all behavior with fragile local timers and `OrbitControls`-vs-petting conflicts.

*(Naming note: brief #141 refers to `createJsMirrorBrain`; the actual function name in both `build_v3_studio_card.py:817` and `build_3d_game_card.py:883` is `createCspSafeCatBrain()`, tagged with `isJsMirror: true` at line 826.)*

---

## 1. The Fake JS Fallback Running Under Antigravity CSP (`HIGH`)

### 1.1 Why Real `cat-core` Never Executes in Preview
- **CSP lacks `'wasm-unsafe-eval'`:** `verify_v3_card.py:12-16` sets:
  ```python
  EXACT_CSP = (
      "script-src 'unsafe-inline' "
      "https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js "
      "https://www.gstatic.com/antigravity/libs/tailwindcss/3.4.17/tailwindcss.min.js"
  )
  ```
- **Silent downgrade:** `build_v3_studio_card.py:1213-1224`:
  ```js
  try {
    const { instance } = await WebAssembly.instantiate(wasmBytes, {});
    ...
    brainMode = "rust-wasm";
  } catch (_cspErr) {
    wasm = createCspSafeCatBrain();
    wasm.cat_set_clock_hour(TIMES[0].hour);
    brainMode = "csp-js";
  }
  ```
  When CSP rejects `WebAssembly.instantiate`, `_cspErr` is discarded without logging or UI notice.
- **QA blind spot:** `verify_v3_card.py:57-58` prints `brainMode` (`BOOT OK: ...`) and line 109 only fails on `page_errors` or `console_errors`. It **never asserts `brainMode === "rust-wasm"`**. *(Whether Chromium logs a separate CSP console error on a caught `WebAssembly.instantiate` rejection depends on browser version — `MED` — while the silent catch and missing assertion are `HIGH`.)*
- **Dead payload cost:** `build_v3_studio_card.py:164, 410, 1201` still embeds and gunzips `WASM_GZ_B64` (60.6 KB gzipped / **80.8 KB** base64) on every preview boot even when CSP blocks instantiation.

### 1.2 Line-by-Line Defects in `createCspSafeCatBrain()` (`build_v3_studio_card.py:817-854`)

| Line(s) | Code / Behavior | Exact Defect vs Real `cat-core` | Impact | Severity |
|---|---|---|---|---|
| 819, 843 | `energy: 0.82` -> `drives.energy` | **Non-existent field.** `DrivesSnapshot` (`types.rs:888-900`) has `sleep_pressure`, `predatory_energy`, `social_need`, `grooming_need`, `stimulation_load`, `valence`, `arousal`, `affection` — NO `energy`. | Schema lie; hides all 8 real drives. | `MED` |
| 821, 828-833, 845 | `posture: "stand"`, `action: "looking_around" \| "eating" \| "drinking" \| "purring" \| "chasing_toy"` | **Invalid enum casing & values.** Real enums are `PostureState` (`"Stand"`..`"ScratchUpright"`) and `ActionClip` (`"None"`, `"Sniff"`, `"ChewDry"`, `"LickWet"`, `"LapWater"`, etc., `types.rs:259-429`). `posture` never changes. | Breaks any `cat-core` consumer/HUD/audio check. | `HIGH` |
| 827 | `cat_init() {}, cat_set_breed() {}` | **Complete no-ops.** All 9 breeds share identical hunger/thirst/trust rates and zero temperament/quirks. | Kills per-breed personality. | `HIGH` |
| 827 | `cat_set_clock_hour(h) { st.hour = h; }` | `st.hour` is **write-only** — never read anywhere in lines 817-854. | Zero circadian rhythm, crepuscular drive, or solar state. | `HIGH` |
| 828 | `cat_serve_food() { st.food_fill = 1.0; st.hunger = Math.max(0.05, st.hunger - 0.35); ... st.foley_event = "KibbleCrunch"; }` | 1. Mutates hunger **immediately on click** before the cat turns/walks to the bowl.<br>2. Always plays `"KibbleCrunch"` even though toast (line 987) says wet salmon.<br>3. Never decays `food_fill` or `food_freshness` afterward. | Desynced audio/stats; bowl stays 100% forever. | `HIGH` |
| 829 | `cat_refresh_water() { st.water_fill = 1.0; st.thirst = Math.max(0.04, st.thirst - 0.35); ... st.foley_event = "WaterLap"; }` | Same premature stat/foley firing on click before cat walks to water; `water_fill` never decreases. | Plays water lapping from across the room. | `HIGH` |
| 831 | `cat_brush_stroke() { ... st.vocal_event = "Trill"; }` | **Silent audio bug!** `VocalKind` (`types.rs:702-711`) uses `"TrillGreet"`, NOT `"Trill"`. `audio.js:588-609` hits `default: break;`. | **Brush/pet trill is 100% silent in CSP-JS preview.** | `HIGH` |
| 832 | `cat_set_toy(active) { st.action = active ? "chasing_toy" : "looking_around"; }` | Ignores `(x, y, speed)`; never tracks toy velocity or stalking/pounce phases. | Zero predatory sequence. | `MED` |
| 833 | `cat_set_pointer(_x, _y, _sp, pet) { st.petting = !!pet; if (st.petting) { st.purr_intensity = 0.88; st.action = "purring"; } }` | Discards `_x`, `_y`, `_sp`, and `zone_id`. Instant `purr_intensity = 0.88` on any touch; never resets `st.action` when `pet` turns `false` (`st.action` stays `"purring"` permanently). | Zero touch zones, belly trap, stroke velocity, or overstimulation 0..6. | `HIGH` |
| 834-840 | `cat_tick(dt)` | Only linearly drifts `hunger += dt*0.0018`, `thirst += dt*0.0014`, constant `breath_phase += dt*0.35` (locked 21 bpm), and ramps `purr_intensity`/`trust`. Zero autonomous behaviors, blinks, ear scans, saccades, tail dynamics, grooming, scratching, naps, meows, chirps, or footsteps. | Living cat simulation reduced to 3 drifting floats. | `HIGH` |
| 841-852 | `getSnapshot()` | **Omits `time`, `breed`, `recap`, `room.fountain_active`** (so `audio.js:212` `Boolean(room.fountain_active)` is permanently `false` — fountain ambience dead!) plus **28 of 31 `cat.*` fields**. | Dead fountain audio, zero visual biomechanics output. | `HIGH` |
| 825-853 | Missing exports | Omits `cat_alloc`, `cat_dealloc`, `cat_export_save`, `cat_save_ptr`, `cat_save_len`, `cat_import_save`, `cat_advance_offline_secs`, `cat_toggle_water_placement`, `cat_toggle_bowl_style`, `cat_toggle_lamp`, `cat_tidy_tray`, `cat_snapshot_ptr`, `cat_snapshot_len`, `memory`. | Cannot drop-in replace `cat-wasm` exports (`app.js:13-38`). | `MED` |

---

## 2. Complete `cat-core` Field Coverage & Drop Matrix (`HIGH`)

Source of truth: `crates/cat-core/src/save.rs:561-820` (`snapshot_to_json`).

| Section (# fields) | Field(s) | 2D Web (`app.js` / `renderer.js` / `audio.js`) | 3D Studio (`build_v3_studio_card.py`, real WASM) | 3D Studio (`csp-js` fallback) |
|---|---|---|---|---|
| `time` (11) | `local_hour`, `sun_elevation_deg`, `sunbeam_{x,y,w,h,warmth}`, `ambient_lux`, `lamp_on`, `target_fps`, `days_together` | **ALL 11 OK** (`app.js:460,512-561,647-652`, `renderer.js:235-239,891-894,2387-2390`) | **0 / 11 — ALL DROPPED** (uses hardcoded 3-preset `TIMES[]` at lines 732-736) | Omitted from `getSnapshot()` |
| `breed` (16) | `id`, `name`, `short_tagline`, `coat_pattern`, `{primary,secondary,belly,eye,nose}_rgb`, `white_spotting`, `colorpoint`, `agouti_sheen`, `head_roundness`, `ear_scale`, `body_stockiness`, `fur_plushness` | **ALL 16 OK** (`app.js:523,590-593`, `renderer.js:1767-1770,2203-2220`) | **0 / 16 — ALL DROPPED** (uses hardcoded `BREED_DEFS` at lines 56-147) | Omitted from `getSnapshot()` |
| `cat` (31) | `x`, `y`, `facing_right`, `vx`, `vy`, `anchor`, `posture`, `sleep_stage`, `action`, `intention`, `pupil_dilation`, `eyelid_open`, `blink_mode`, `gaze_x`, `gaze_y`, `ear_left_angle`, `ear_right_angle`, `ear_flatten`, `whisker_spread`, `tail_elevation`, `tail_sway`, `tail_curl`, `tail_puff`, `breathing_phase`, `breathing_bpm`, `rem_twitch`, `back_skin_ripple`, `coat_gloss`, `overstim_stage`, `fur_strokes` (+4 subfields) | **30 / 31 OK** (note `fur_strokes[*].{zone,dx,dy,strength}` drawn at `renderer.js:3448-3481`; `breathing_phase` used in both `renderer.js:1777` & `audio.js:537`) | **1 / 31 via `audio.js` only?** No — `audio.js` reads `snap.audio.breathing_phase`, NOT `snap.cat.breathing_phase`. **0 / 31 directly consumed** — **ALL 31 DROPPED** in 3D rig/pose/eyes/ears/tail/fur. | Only fake `posture:"stand"` & invalid lowercase `action` emitted; 29 omitted. |
| `cat` (1) | **`body_tension`** (`biomechanics.rs:247`, `save.rs:695`) | **DROPPED EVERYWHERE** (never read in `app.js`, `renderer.js`, or `audio.js`) | **DROPPED** | Omitted |
| `drives` (11) | `hunger`, `thirst`, `trust` | OK (`app.js:624-631`) | **OK** (`L1549-1551` HUD bars only) | Emitted (fake drift) |
| `drives` (8) | `sleep_pressure`, `predatory_energy`, `social_need`, `grooming_need`, `stimulation_load`, `valence`, `arousal`, `affection` | OK (`app.js:626-641` inspector) | **0 / 8 — ALL DROPPED** | Omitted (replaced by fake `energy`) |
| `room` (11) | `fountain_active` | OK (`renderer.js:1575`, `audio.js:212`) | **OK via `audio.js:212`** (visual fountain absent) | **OMITTED** (fountain audio dead) |
| `room` (10) | `food_kind`, `food_fill`, `food_freshness`, `bowl_shallow`, `water_fill`, `water_separated`, `toy_active`, `toy_x`, `toy_y`, `tray_tidy` | **ALL 10 OK** (`app.js:529-546,655-666`, `renderer.js:1433-1666`) | **0 / 10 — ALL DROPPED** (uses local `bowlGroup.visible`, `toyActive`) | Only `food_fill` & `water_fill` emitted (unused!) |
| `audio` (7) | `purr_intensity`, `solicitation_weight`, `breathing_phase`, `vocal_event`, `vocal_seq`, `foley_event`, `foley_seq` | **ALL 7 OK** (`audio.js:179-221,535-537`) | **ALL 7 forwarded to `audio.update(snap)` at 5 Hz** (see §3.3 for 11/12 event loss!) | All 7 emitted, but `vocal_event:"Trill"` invalid! |
| `recap` (3) | `status_line`, `offline_summary`, `warning_cue` | **ALL 3 OK** (`app.js:567-580`) | **0 / 3 — ALL DROPPED** (uses local `formatMood()` at lines 1511-1520) | Omitted |

### 2.1 Fields Computed in `cat-core` Not Even Serialized in `FrameSnapshot` (`HIGH`)
1. **`RoomState.lamp_mode`** (`room.rs:46`, `types.rs:613-618`, persisted in `CAT0` at `save.rs:311`): omitted from `RoomSnapshot` (`types.rs:906-918`, `save.rs:756-784`). Causes `app.js` `lampModeIndex` desync after save import (see §4.1).
2. **`FurStroke.age_secs`** (`types.rs:768`): intentionally discarded at `save.rs:715` (`age_secs: _`). Prevents frontends from animating stroke wave age smoothly if `strength` curve changes.
3. **`BreedBehaviorProfile` temperament & quirks** (`types.rs:161-175`: `quirks[3]`, `neuroticism`, `extraversion`, `dominance`, `impulsiveness`, `agreeableness`, `vocal_chattiness`, `thermal_sunbeam`, `water_curiosity`, `perch_elevation`): omitted from `BreedSnapshot` (`types.rs:803-820`), so inspector/HUD cannot surface personality traits or quirks.

---

## 3. `cat-wasm/src/lib.rs` & Bridge-Contract Bugs

### 3.1 Dual `FoodKind` Wire Encoding Trap (`HIGH`)
- `FoodKind::as_u8()` / `from_u8()` (`types.rs:577-596`, `CAT0` save): `0=None, 1=Wet, 2=DryKibble, 3=Treat`.
- `FoodKind::from_serve_u32()` (`types.rs:598-607`, `cat_wasm::cat_serve_food` doc at `lib.rs:246`): `0=Wet, 1=DryKibble, 2=Treat`.
- **Live bug triggered by this ambiguity:** `build_v3_studio_card.py:984` calls `wasm.cat_serve_food(1)` with toast `"Served fresh wet salmon — turning toward food bowl"` (line 987). Code `1` actually serves **`DryKibble`**, NOT `Wet`!

### 3.2 `cat_set_toy` JSON Thrash vs `cat_set_pointer` Inconsistency (`HIGH` / `MED`)
- `cat-wasm/src/lib.rs:324`: `cat_set_toy` calls `with_sim_mut(true, ...)` -> triggers `refresh_snapshot_lightweight()` (`cat-core/src/lib.rs:312`) AND full `sim.snapshot_json().into_bytes()` serialization (`cat-wasm/src/lib.rs:70`).
- `app.js:969-970` calls `cat_set_toy(1, x, y, speed)` on **every `pointermove` event** (120–240 Hz on gaming mice/trackpads), serializing the entire JSON snapshot synchronously inside WASM on every move even though `app.js` only reads it once per `requestAnimationFrame`!
- By contrast, `cat-wasm/src/lib.rs:349` (`cat_set_pointer`) passes `refresh_snapshot = false` (no JSON rebuild), and `cat-core/src/lib.rs:316-337` doesn't even call `refresh_snapshot_lightweight()` — inconsistent caching semantics.

### 3.3 Single-Slot Audio Event Loss Under 5 Hz Studio Polling (`HIGH`)
- `cat-core/src/lib.rs:620-625, 661-664` keeps **only the single latest** `vocal_event` and `foley_event` inside `FrameSnapshot.audio` alongside monotonic `vocal_seq` / `foley_seq`.
- `build_v3_studio_card.py:1542-1548` calls `wasm.cat_tick(dt, lo, hi)` on **every render frame (60 Hz)**, yet gates `readSnap()` + `audio.update(snap)` behind `if (hudAcc >= 0.2)` (**5 Hz**)!
- Consequences:
  1. Whenever `vocal_seq` or `foley_seq` advances more than once within 200 ms, **intermediate events are silently overwritten** (~11/12 frames unchecked!).
  2. `audio._updatePurr` (`audio.js:538`) ramps over `rampDur = 0.055s` (55 ms) using `breathing_phase` updates arriving only every 200 ms -> audible stair-stepping in purr modulation!
  3. Immediate user actions (`cat_set_clock_hour`, `cat_serve_food`, `cat_refresh_water`, `cat_brush_stroke`, `cat_slow_blink`) don't refresh `snap` or HUD until up to 200 ms later.

### 3.4 Missing `FfiStatus` Checks, Export Validation & Hardcoded Seed in Studio Card (`MED`)
- `cat-wasm/src/lib.rs:20-31` returns structured `FfiStatus` codes; `app.js:13-38, 285-302, 325-329` validates all 23 exports and asserts status `0`.
- `build_v3_studio_card.py:915, 984, 994, 1005-1006, 1022, 1047, 1073, 1217-1218, 1542` calls `wasm.cat_*` with **zero export validation** and **zero return-status checks**.
- `build_v3_studio_card.py:1217` hardcodes seed `4242` (identical cat temperament/RNG every load), whereas `app.js:1448` uses `generateSeed()`.

### 3.5 `BREED_DEFS` -> `cat-core` Archetype Collapse & Copy-Paste Bug (`HIGH`)
`build_v3_studio_card.py:56-147` maps **all 9 studio breeds** onto only **3** `core` IDs (`0, 1, 2`), completely ignoring `cat-core` archetypes `3..=7` (`Calico`, `SolidBlack`, `RussianBlue`, `Siamese`, `BritishShorthair`):
- `02_bsh_blue_white` (line 68) -> `core: 2` (`Tuxedo`) instead of `7` (`BritishShorthair`)!
- `07_tuxedo_longhair` (line 118) -> `core: 0` (`OrangeMackerelTabby`) even though `core: 2` **is** `Tuxedo`!
- `09_seal_himalayan` (line 138) -> `core: 1` (`ClassicBrownTabby`) instead of `6` (`Siamese` colorpoint)!
- `cat_set_breed` (`cat-core/src/lib.rs:163-178`) also resets `stimulation_load = 0.0` (wipes out overstimulation state on breed switch) and teleports `brain.x/y` to `initial_anchor`, while `build_v3_studio_card.py:1073` keeps the 3D cat standing in place (silent simulation-vs-visual position desync).

### 3.6 `cat_wasm` Edge Cases & Test Blind Spots (`LOW`–`MED`)
- `cat_advance_offline_secs(elapsed_secs: u32)` (`lib.rs:225`): `app.js:1117` passes raw `Math.floor((Date.now() - hiddenSince) / 1000)` without clamping to `0xFFFFFFFF` (`ToUint32` wraps after >136 years — `LOW`).
- `cat-wasm/src/lib.rs:474-918`: tests only run native Rust FFI calls and string-contains checks on JSON — zero automated test verifies `app.js`, `renderer.js`, `audio.js`, or `build_v3_studio_card.py` against `cat-wasm` exports or CSP.
- `cat_init` and `cat_import_save` (`cat-core/src/lib.rs:132-133, 439-440`) reset `vocal_seq`/`foley_seq` to `0`. `audio.js:186-188, 197-199` recovers via `seq < this._lastVocalSeq`, **only if** `audio.update(snap)` runs on the import frame before a new event increments `seq` back above `_lastVocalSeq`.
- `cat_alloc`/`cat_dealloc` (`lib.rs:127-160`) properly guard null/0/`Layout` errors; `snapshot_json` borrow pointer is safe under single-threaded JS/WASM when decoded immediately before the next mutating call.

---

## 4. 2D Web Client Bugs (`crates/cat-wasm/web/{app.js,renderer.js,index.html}`)

### 4.1 `app.js` State, Input & Loop Defects

| File:Line(s) | Defect | Severity |
|---|---|---|
| `app.js:159, 382, 559-561, 843-846` | **`lampModeIndex` desync.** Because `RoomSnapshot` omits `lamp_mode`, `app.js` tracks `lampModeIndex` locally and resets it to `0` (`"Auto"`) on save import (line 382). Importing a save with `LampMode::ForceOn` (1) or `ForceOff` (2) displays `"Auto · On"` / `"Auto"` and desyncs subsequent cycles. | `HIGH` |
| `app.js:1350, 1020-1037` | **`pointercancel` fires room clicks.** `pointercancel` is bound to `handleCanvasPointerUp`; an OS gesture/scroll cancel with `!wasOnCat && dragDist < 10` still executes `food`/`water`/`lamp`/`tray` click actions! | `MED` |
| `app.js:974, 1020` | **Drag-onto-cat petting + click conflict.** Starting `pointerdown` on empty room (`startedOnCat === false`) and nudging `< 10 px` onto the cat triggers petting mid-move (line 974) AND can still trigger a room station click behind the cat on `pointerup` (line 1020). | `MED` |
| `app.js:1040-1051, 713-721` | **Pointer-leave leaks petting & `toySpeed`.** `handleCanvasPointerLeave` never zeros `state.toySpeed`, and if `setPointerCapture` failed silently (line 906) while `isPointerDown === true`, `decayPointerVelocityIfIdle` keeps `pettingFlag = 1` stuck indefinitely. | `MED` |
| `app.js:965-971` | **Toy move double-calls + JSON thrash.** Every `pointermove` with `toyActive` fires both `cat_set_toy` (full JSON rebuild!) and `cat_set_pointer`. | `HIGH` |
| `app.js:1028` | Clicking the food bowl on the canvas always serves `0` (`Wet`), ignoring the last served `food_kind`. | `LOW` |
| `app.js:1152-1157` | `clockScrubber` clears `isScrubbingClock` only on `pointerup` — misses `pointercancel`/`blur`/`pointerleave`, risking permanently frozen live scrubber updates. | `LOW` |
| `app.js:540` | `const toyOn = Boolean(room.toy_active \|\| state.toyActive);` masks divergence if `cat-core` clears `room.toy_active`. | `LOW` |
| `app.js:460-470, 740-756` | **Simulation coupled to display FPS throttle.** Sleep mode drops *both* render AND `cat_tick` to 15 FPS (`dtSecs ~0.067s`), adding up to 67 ms latency to hover/pet wake-up; `resolveEffectiveFps` keeps 60 FPS for 4s after any move. | `MED` |
| `app.js:1114-1129` + `cat-core/lib.rs:223-229, 1232` | Switching tabs for even 1–5 seconds calls `cat_advance_offline_secs(elapsedSecs)` and pops an `offline_summary` toast (`"While you were away (5s): ..."`). | `LOW` |
| `index.html:241-243` | Loads `renderer.js`, `audio.js`, `app.js` via classic globals with no ES module contract or shared schema validator. | `LOW` |

### 4.2 `renderer.js` Drift & Unit-Guessing Shims
- **Hardcoded station coords diverge from `cat-core/src/room.rs:75-99`** (`MED` — dual source of truth; some `±0.03..0.04` x-offset may be intended cat standoff beside bowls, but `renderer.js` has no wire link to `anchor_pos`):
  - `FoodMat`: `room.rs (0.34, 0.85)` vs `renderer.js:3 (0.30, 0.87)` (`Δ = -0.04, +0.02`)
  - `WaterStation` separated: `room.rs (0.63, 0.85)` vs `renderer.js:4 (0.67, 0.86)` (`Δ = +0.04, +0.01`)
  - `WaterStation` near: `room.rs (0.41, 0.86)` vs `renderer.js:5 (0.38, 0.88)` (`Δ = -0.03, +0.02`)
  - `TidyCorner`: `room.rs (0.88, 0.56)` vs `renderer.js:7 (0.90, 0.54)` (`Δ = +0.02, -0.02`)
  - Depth sort threshold `renderer.js:380` (`snapshot.cat.y > 0.875`) hardcodes against `food.y = 0.87` / `waterNear.y = 0.88`.
- **Unit-guessing shims hide contract violations (`MED`):**
  - `renderer.js:83-95` (`normalizeMorph01`, `normalizeScale`): rescales negative / `>1` / `<0.65` values heuristically, even though `genome.rs:179-292` outputs `[0,1]` for morphs and `~0.82..1.26` for `ear_scale`.
  - `renderer.js:97-101` (`parseEarAngleRad`): treats `|v| > 2.6` as degrees, even though `biomechanics.rs:234-235` clamps `ear_{left,right}_angle` to `[-1.0, 1.0]`.
  - `renderer.js:2972-2980`: branches on `rawGazeX < 0 || > 1`, even though `biomechanics.rs:232-233` guarantees `[0.0, 1.0]` room space.
- **`cat.body_tension` never rendered (`MED`):** Computed and clamped in `biomechanics.rs:206, 247, 623-655`, serialized in `save.rs:695`, dropped by `renderer.js`, `app.js`, and `build_v3_studio_card.py`.

---

## 5. Studio HTML Input, Orbit & Raycast Conflicts (`build_v3_studio_card.py`)

| Line(s) | Conflict / Bug | User-Visible Symptom | Severity |
|---|---|---|---|
| 609-616, 1133-1147 | **`OrbitControls` swallows drag-petting.** `pointerup` only pets if `travel <= 6 px` (line 1138). | Users **cannot stroke/pet the cat** — dragging on the cat spins the camera instead. Only a static tap pets. | `HIGH` |
| 1006, 1143-1146 | **Zero anatomical touch zones.** `doPet(hitPt)` discards which bone/mesh/UV was hit and always calls `cat_set_pointer(0.5, 0.5, 0.25, 1, 1)` (Zone `1` = Chin). | Clicking tail, belly, paws, back, or forehead produces the exact same chin-pet call. | `HIGH` |
| 1133-1138 | **Multi-touch `downPos` overwrite.** Ignores `event.pointerId` and `e.buttons`. | Second finger during pinch-zoom overwrites `downPos`; lifting a finger within 6 px triggers spurious pet or floor call. | `MED` |
| 1143, 1434 | **Inflated raycast hitbox.** `raycaster.intersectObject(catScaleRoot, true)` tests 10 transparent concentric `shellMeshes`, `furCardsMesh`, `Cornea`, `Whisker`, and `Eyelid` meshes instead of `bodyMesh` (or bone capsules). | Clicking air around the cat triggers `doPet`; `hitPt` sparkles spawn floating in transparent shell halo. | `MED` |
| 1129-1132, 1674-1675 | **Camera-blind cursor gaze.** Maps screen `clientX` directly to local `gazeYaw = mouseNdcX * 0.24`, ignoring 360° orbit camera angle and canvas bounding rect. | Orbit 180° behind the cat and move mouse right -> cat looks *left* (away from cursor)! Also breaks when embedded off-origin. | `HIGH` |
| 1182-1194 | **Global keydown missing modifier & input guards.** No `e.ctrlKey || e.metaKey || e.altKey` check, no `target.tagName` check. | Pressing **`Cmd/Ctrl+R`** triggers `doTurnAndWalk()`, **`Ctrl+F`** serves food, **`Ctrl+W`** pours water, **`Ctrl+S`** cycles pose! | `HIGH` |
| 1727-1734 | **`camTween` fights manual orbit.** No `controls.addEventListener("start", () => { camTween = null; })`. | Grabbing to orbit within 0.45s of pressing Camera Mode violently snaps/fights the user's drag. | `MED` |
| 957, 980-998, 1015-1028, 1149-1162 | **Macro mode walk-off.** `doTurnAndWalk` exits `camMode === 1` (line 957), but `doFeed`, `doWater`, `doToyToggle`, and floor-click do **NOT**. | Cat turns and walks straight out of the stationary Head Macro portrait frame. | `MED` |
| 1148 | Floor raycast checks `[floorMesh, studioMat]` without testing `bowlGroup` / `toyGroup` occlusion first. | Clicking the bowl calls the cat onto the exact center inside the bowl mesh. | `LOW` |

---

## 6. Animation Crossfade, State-Machine Race Conditions & `manualPoseTimer` Overrides (`build_v3_studio_card.py`)

### 6.1 `playAnim()` Crossfade & Phase-Matching Bugs (`lines 906-912, 1110-1112, 1609-1630`)
```js
function playAnim(name, fade = 0.24) {
  if (!actions[name] || currentAnim === name) return;
  const next = actions[name], prev = actions[currentAnim];
  next.reset().setEffectiveTimeScale(1).setEffectiveWeight(1).play();
  if (prev) prev.crossFadeTo(next, fade, true);
  currentAnim = name;
}
```
1. **A -> B -> C ghosting / weight leak (`HIGH`):** `prev.crossFadeTo(next, fade, true)` only fades `B`; if `A` is still mid-fade from `A->B`, `A` is never stopped or faded out cleanly, causing blended residual poses.
2. **`warp = true` distorts gait speed (`HIGH`):** Crossfading clips of different durations (`Walk_Brisk` 1.00s vs `Walk_Cobby` 1.27s vs `Walk_Plush` 1.40s, `v3_cat_meta.json:9-29`) with `warp = true` stretches/compresses leg swing speeds mid-transition -> sudden fast-forward or slow-mo steps.
3. **`next.reset()` destroys phase-matching (`HIGH`):** Every breed switch mid-walk (`line 1111`) or `Turn_Step <-> Walk_*` switch (`lines 1612, 1625`) resets `next.time = 0`, snapping all 4 paws back to contact phase 0 instead of preserving normalized gait phase `(prev.time / prevClip.duration)`.
4. **Missing `Turn_Step` hysteresis (`HIGH`):** Line 1609 uses a single hard threshold `Math.abs(angErr) > 0.42` with zero deadband (e.g. enter `> 0.50`, exit `< 0.24`). When steering around `0.42 rad` (especially chasing the moving yarn ball!), `Turn_Step` and `Walk_*` thrash back and forth, triggering `next.reset()` each flip.
5. **Uncoupled `Turn_Step` cadence (`MED`):** Line 1613 sets `timeScale = 1.15` for `turnRate = 2.55/3.3 rad/s`, while line 1640 (turning toward bowl) leaves `timeScale = 1.0` for `turnRate = 3.0 rad/s` — inverted!

### 6.2 `cat_set_toy(1)` Never Called + Timer/State Race Matrix

| Line(s) | Exact Race Condition / Bug | Outcome | Severity |
|---|---|---|---|
| **1015-1028, 1571-1579** | **`wasm.cat_set_toy(1, ...)` is NEVER CALLED anywhere in `build_v3_studio_card.py`!** Only `cat_set_toy(0, ...)` is called (lines 984, 994, 1022). | Even under real `rust-wasm`, `cat-core` has **zero knowledge** that the yarn ball is active (`toy_active` stays `false` forever!). | `HIGH` |
| **1000-1013 vs 1571, 1598** | `doPet()` sets `purrTimer = 3.4` and `playAnim("Happy_Purr")`, **without clearing `toyActive`**. | Next frame, line 1571 moves `targetPos` onto the rolling yarn ball (`dist > 0.045`), entering lines 1598-1630 which **immediately cancel `Happy_Purr` with `Turn_Step`/`Walk_*`** while `purrTimer` counts down and `formatMood()` (line 1513) falsely displays `"Purring"`! | `HIGH` |
| **1036-1043 vs 1571** | `doPoseCycle()` sets `manualPoseTimer = 20.0` and plays `Sit_Loaf`/`Flop_Melt`, **without clearing `toyActive` or `toyGroup.visible`**. | Line 1571 ignores `manualPoseTimer` completely -> cat immediately gets up and chases the yarn ball despite user choosing `Sit`/`Nap`. | `HIGH` |
| **948-959, 1154-1161** | `doTurnAndWalk()` and floor-click set `toyActive = false` locally **without calling `wasm.cat_set_toy(0, ...)`** (unlike `doFeed`/`doWater`/`doToyToggle`). | Once `cat_set_toy(1)` is ever fixed, these paths would leave `cat-core` stuck in `toy_active = true`! | `MED` |
| **949, 981, 991, 1001, 1016, 1154, 1568, 1648** | **`manualPoseTimer = 20.0` silent auto-stand + stale `#btn-pose` / `poseIdx`.** Other actions clear `manualPoseTimer = 0` without resetting `poseIdx` or button text; when the 20s timer expires naturally, line 1649 flips the cat back to `Idle_LookAround` while `#btn-pose` still shows `🐾 Nap` / `🐾 Sit`. | Clicking `"Nap"` silently stands the cat up after 20s; next click on `"Nap"` advances to `"Idle"` instead of `"Sit"`. | `MED` |
| **1511-1520** | `formatMood()` ignores `cat-core` `recap.status_line`, `intention`, `sleep_stage`, and `overstim_stage`. Priority chain reports `"Purring"` during forced toy-chase (above) and `"Eating"` if `eatDrinkTimer > 0` overlaps anything. | HUD mood badge lies about actual animation/core state. | `MED` |
| **1067-1114** | **Async `selectBreed()` overwrite race.** `await loadImgTexture(...)` runs without a monotonic request token (`const reqId = ++breedReqId`). | Clicking Breed A (uncached 896px JPEG) then Breed B (cached) lets A finish later and overwrite B's coat, iris, eyelids, fur-card mask, and morph targets while UI title and `wasm` show B! | `HIGH` |
| **1690-1701** | **Blinking during `Flop_Melt` (Nap) and `Happy_Purr`.** Adds `appliedBlink = -Math.sin(blinkPhase * Math.PI) * 1.18` unconditionally on top of closed/squinted eyelids. | Eyelids over-rotate past closed during sleep/purr (mesh clip into cheek/socket). | `MED` |
| **1653-1688** | **Undo-before-mixer Euler hack + non-uniform tail scale.** Subtracts Euler `appliedHeadZ/X`, `appliedNeckZ`, `appliedBlink` before `mixer.update(dt)`, then re-adds via `.rotation` (converting/overwriting quaternion track order). `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` (line 1664) applies non-uniform XZ scale inherited by child tail segments. | Risk of rotational gimbal/snap on transition frames and shear distortion on bent tail bones. | `MED` |
| **1229** | `loader.parse(catGlbBytes.buffer, ...)` assumes zero `byteOffset` (safe today from `gunzipB64`, fragile if sliced). | Defensive risk on buffer reuse. | `LOW` |
| **1543-1558** | `readSnap()` runs every 200 ms, not immediately after `cat_init`/`cat_set_clock_hour`/`cat_serve_food`/`cat_refresh_water` or `createCspSafeCatBrain()` boot. | Stale HUD bars & delayed audio events up to 200 ms. | `MED` |

---

## 7. Unified Runtime Architecture: Full `cat-core` in BOTH WASM & CSP-Strict JS

### 7.1 Options Comparison (Grounded in Actual Crate Measurements)
`cat-core` has **zero external dependencies** (`crates/cat-core/Cargo.toml:1-8`), `#![forbid(unsafe_code)]`, 11,109 lines of pure deterministic Rust, and compiles to a **160.3 KB** standalone `cat_wasm.wasm` (60.6 KB gzipped, **0 host imports**).

| Option | Runs under Antigravity CSP (`script-src 'unsafe-inline'`, no `'wasm-unsafe-eval'`)? | Behavioral Parity with `cat-core` | Maintenance Cost | Estimated Inline Bundle Delta (vs 7.5 MB HTML) | Verdict |
|---|---|---|---|---|---|
| **A. Binaryen `wasm2js` inline `<script>` + dual-mode loader** | **YES** (pure JS typed-array math; zero `WebAssembly`, zero `eval`, zero `new Function`) | **100% bit-exact** (same `SplitMix64`, `BrainState`, `PhysiologyState`, `BiomechState`, `CAT0` saves, 90-field snapshot) | **Near zero** (single build command from `cat_wasm.wasm`) | ~250–400 KB raw JS (**~70–100 KB** if minified; **~1.3%** of bundle — drop unused `WASM_GZ_B64` if desired or keep both) | **RECOMMENDED** |
| **B. Keep hand-written `createCspSafeCatBrain()`** | Yes | ~5% (fake stats, broken enums, silent trill) | High (continuous drift) | 1.5 KB | Reject |
| **C. Hand-port `cat-core` (11.1k LOC) to JS** | Yes | Drifts immediately | Very high (2x codebases) | ~180 KB | Reject |
| **D. `wasm-bindgen --target no-modules`** | **NO** (still invokes `WebAssembly.instantiate`) | 100% | Low | ~85 KB | Blocked by CSP |

*(Toolchain note verified on this VM: `cargo`, `rustc`, `node`, and `three_bundle/node_modules/.bin/esbuild` are installed; `wasm2js` / `wasm-opt` / `binaryen` are **not** currently installed, so adding `binaryen` is a one-time build dependency. Do NOT attempt to `eval`/`new Function` a gunzipped JS string — Antigravity CSP blocks `'unsafe-eval'`. Embed the minified `cat_core_wasm2js.js` directly inside an inline `<script>` tag just like `THREE_KIT_JS` and `AUDIO_JS` at `build_v3_studio_card.py:371-372`.)*

### 7.2 Target Unified Architecture

```text
  ┌─────────────────────────────────────────────────────────────────────┐
  │                    Single Source of Truth: cat-core                 │
  │  (zero deps, forbid(unsafe_code), 11.1k LOC, 90-field FrameSnapshot)│
  │  + Add: audio event ring buffer (drain_events), lamp_mode in Room,  │
  │         unified FoodKind wire ID, BreedBehaviorProfile summary,     │
  │         explicit unit doc/constants (no frontend unit-guessing!)    │
  └───────────────────────────────┬─────────────────────────────────────┘
                                  │
                                  ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │                        cat-wasm (thin C-ABI)                        │
  │  + Fix: cat_set_toy(refresh=false) to kill mousemove JSON thrash    │
  │  + Add: cat_drain_events_ptr/len (ring buffer: zero dropped SFX)    │
  │  + Add: cat_snapshot_refresh() (pull once per frame, not per input) │
  └───────────────┬─────────────────────────────────┬───────────────────┘
                  │                                 │
      (wasm32-unknown-unknown)            (wasm-opt -Os -> wasm2js)
                  │                                 │
                  ▼                                 ▼
         cat_wasm.wasm                    cat_core_wasm2js.js
     (desktop/web/loose CSP)         (inline <script>, CSP-strict JS)
                  │                                 │
                  └────────────────┬────────────────┘
                                   ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │             Shared JS Bridge Adapter: cat_engine_bridge.js          │
  │  - Tries WebAssembly.instantiate if allowed; else boots wasm2js     │
  │  - Exports identical validated API (all 23+ C-ABI fns + status chk) │
  │  - Reports honest brainMode: "rust-wasm" | "rust-wasm2js" (never    │
  │    silent fake stub!) + random crypto seed (no hardcoded 4242)      │
  │  - Calls cat_tick once/frame (decoupled from 15/30 Hz render cap)   │
  │  - Reads snapshot + drains audio event ring buffer EVERY tick       │
  └───────────────┬─────────────────────────────────┬───────────────────┘
                  │                                 │
                  ▼                                 ▼
        2D Web Client                     3D Studio Runtime
   (app.js / renderer.js)        (Three.js WebGL2 + Layered Pose Graph)
   - Reads room.lamp_mode        - Maps ALL 9 studio breeds cleanly
   - Uses room anchor coords       (incl. BSH=7, Tuxedo=2, Siamese=6)
     from snapshot (no drift)    - Drives cat pos/yaw/posture/action,
   - Renders cat.body_tension      pupils/lids/blink_mode/gaze/ears/
   - Guards pointercancel &        whiskers/tail/breath/REM/ripple/
     scrubber blur/cancel          tension/gloss/fur_strokes from snap!
                                 - Explicit input arbiter (see §7.3)
                                 - Phase-matched layered mixer (no
                                   warp=true, Turn_Step hysteresis,
                                   token-guarded async selectBreed)
```

### 7.3 Mandatory Runtime Fixes Paired with the Bridge
1. **Shared Wire Constants (generated once from `cat-core`):** Generate `cat_schema.js` containing `FOOD_KIND`, `BREED_ID`, `PET_ZONE`, `VOCAL_KIND`, `FOLEY_KIND`, `POSTURE_STATE`, `ACTION_CLIP`, and `ROOM_ANCHORS` directly from Rust enum definitions. Eliminates the `cat_serve_food(1)` Wet-vs-Dry bug, `"Trill"` vs `"TrillGreet"` silence bug, and `ROOM_STATIONS` coordinate drift forever.
2. **Input Arbiter for 3D Studio (resolving Orbit vs Pet vs Call):**
   - Raycast **`bodyMesh` (or bone-attached anatomical zone capsules for Chin, Cheek, Forehead, Back, TailBase, Belly, Paws)** — never `shellMeshes` / `furCardsMesh`!
   - On `pointerdown` (primary `pointerId` only): **if hit is on cat body**, temporarily set `controls.enabled = false`, begin continuous drag-petting sending real `(x, y, speed, petting=1, zoneId)` to `cat_set_pointer` on `pointermove`, and restore `controls.enabled = true` on `pointerup`/`pointercancel`. **If hit is on empty room/background**, keep `controls.enabled = true` for unobstructed 360° orbit; short tap (`travel <= 6 px`) on floor calls the cat (respecting bowl/toy occlusion).
   - Cancel `camTween` immediately inside `controls.addEventListener("start", ...)`.
   - Convert pointer gaze into **world-space ray target relative to `catGroup` facing yaw** (never raw `mouseNdcX`), so orbiting 180° behind the cat keeps gaze aimed at the cursor.
   - Guard all `keydown` shortcuts with `if (e.ctrlKey || e.metaKey || e.altKey || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;`.
   - Call `wasm.cat_set_toy(1, tx, tz, speed)` every frame while `toyActive`, and call `wasm.cat_set_toy(0, ...)` on **every** exit path (`doTurnAndWalk`, `doFeed`, `doWater`, `doPet`, `doPoseCycle`, floor call).
3. **Decoupled Event Queue & Tick Loop:**
   - Replace `hudAcc >= 0.2` snapshot/audio gating with: DOM text updates throttled to 5–8 Hz, **audio `update()` + `drainEvents()` executed every tick at 60 Hz** (zero lost vocals/foley, smooth purr breath-phase ramp).
   - In `app.js`, keep `cat_tick` running at >= 30 Hz even when rendering sleeps at 15 FPS, and skip `offline_summary` toast for short tab switches (`< 60s`).
   - Add `refresh = false` to `cat_set_toy` and pull snapshot once per frame inside `animationLoop`.
4. **CSP-Strict Verification Gates (Zero Silent Failures):**
   - Assert in `verify_v3_card.py` that `brainMode` is `"rust-wasm"` or `"rust-wasm2js"` (fail CI if any mock/stub string appears!).
   - Verify generated `cat_core_wasm2js.js` contains zero occurrences of `WebAssembly`, `eval(`, or `new Function`.
   - Add a Node-based smoke test that boots `cat_core_wasm2js.js`, runs `cat_init` + 600 ticks + `cat_serve_food(0)` + `cat_set_pointer(..., PetZone::Belly)` + `cat_export_save`/`cat_import_save`, and asserts byte-identical snapshot JSON & `CAT0` save output vs native `cat-wasm`!
   - Add a schema-coverage gate checking every key in `FrameSnapshot` (`save.rs:561-820`) is explicitly consumed or allowlisted across both 2D web and 3D studio runtimes (fails immediately if `body_tension` or future fields are dropped silently).
   - Fix `selectBreed` with a `let breedReqId = 0` staleness guard so fast clicking never overwrites the active breed's textures/morphs.
   - Replace `playAnim` `warp=true` + `next.reset()` with per-clip weight crossfading, normalized walk-phase carryover, `Turn_Step` enter/exit hysteresis (`> 0.50` / `< 0.24 rad`), and pose-lock suppression of idle/wander/blink overrides (`Flop_Melt`/`Happy_Purr` blink clamp) — synced cleanly with the layered pose-graph spec in Report #19.
