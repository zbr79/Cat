# 12 — Audio, Vocalization, Purr, Foley & Jaw/Breath Visual-Sync Audit + Spec

**Scope:** Read-only forensic audit of `<REPO_ROOT>` and `build_v3_studio_card.py` / `03_morphs_rig_and_breed_gaits.py`. Zero repo files modified.
**Evidence convention:** `HIGH` = directly verified in inspected source lines; `MED` = derived mathematically/architecturally from verified code; `LOW`/`GUESS` = not used here unless explicitly marked.

---

## 1. Executive Summary & Failure Matrix

Why the cat feels silent, synthetic, and ventriloquist-frozen: the native desktop app has **zero audio code at all**, the Web Studio Card boots **muted**, swallows/drops **>90% of one-shot events** via 5 Hz polling and a mismatched event name, filters out its own purr fundamental by **~6 dB**, emits **zero inhale breath noise**, drives footsteps from a disconnected 2D distance accumulator instead of IK touchdowns, and renders vocals over a **rig with no jaw, tongue, inner mouth, cheek, throat, or ribcage-breath deformation**.

| # | Severity | Domain | Defect Summary | Primary Code Location | Desktop | Web WASM | Studio Card (CSP-JS) |
|---|---|---|---|---|---|---|---|
| 1 | P0 | Desktop | Zero audio backend, zero `snap.audio` reads, zero mute/volume UI | `crates/cat-desktop/Cargo.toml:10-18`, `game.rs:371-377`, `main.rs:347-368` | Silent | N/A | N/A |
| 2 | P0 | Visual Sync | Rig has zero `Jaw`, `Tongue`, `Cheek`, `Throat`, `Ribcage` bones & zero vocal/breath morphs | `03_morphs_rig_and_breed_gaits.py:393-404, 459-533, 687-695` | Broken | Broken | Broken |
| 3 | P0 | Pipeline | Studio card polls `audio.update(snap)` at **5 Hz** (`hudAcc >= 0.2`) while `cat-core` clears events each tick (~91.7% drop rate at 60 fps + 5 Hz purr staircase) | `build_v3_studio_card.py:1544-1548`, `cat-core/src/lib.rs:661-664`, `brain.rs:1288-1289` | N/A | Partial | Broken |
| 4 | P0 | Pipeline | CSP-JS fallback emits `"Trill"` but `audio.js` expects `"TrillGreet"` (100% silent petting trill) | `build_v3_studio_card.py:831`, `audio.js:589-609` | N/A | OK | Silent |
| 5 | P0 | Pipeline | Studio card boots muted (`setMuted(true)`) & async `ctx.resume()` swallows first-click sound | `build_v3_studio_card.py:1225`, `audio.js:132-143, 215` | N/A | Partial | Silent on boot |
| 6 | P1 | Purr DSP | 2nd-order Butterworth HPF at `35 Hz` attenuates `26.0–28.0 Hz` purr fundamental by **-5.9 to -6.6 dB** | `audio.js:309, 365-368, 544` | N/A | Broken | Broken |
| 7 | P1 | Purr DSP | Zero **inhale** breath noise (`breathTarget` driven strictly by `exhaleArc`); deep `0.24` boundary notch; pure sine oscillators lacking glottal jitter; raw `365 Hz` sine solicitation hum | `audio.js:307-318, 414-437, 540-574` | N/A | Broken | Broken |
| 8 | P1 | Locomotion Sync | `PawStep` driven by 2D distance accumulator (`paw_step_accum >= 0.068`), decoupled from 3D IK paw touchdowns & room floor surface; phantom events fired while 3D cat is sitting/napping | `brain.rs:591-598`, `build_v3_studio_card.py:1593-1650`, `game.rs:423-495` | Silent | Decoupled | Decoupled |
| 9 | P1 | Surface Foley | Zero `Wood` vs `WovenRug` surface tagging; `PawStep` is a generic `215→135 Hz` sine thump | `types.rs:731-740`, `audio.js:1123-1164`, `room_3d.rs:231-269`, `build_v3_studio_card.py:647-662` | Missing | Missing | Missing |
| 10 | P1 | Food Mismatch | Studio card calls `cat_serve_food(1)` = `DryKibble` while toast says `"fresh wet salmon"` and desktop serves `FoodKind::Wet` | `build_v3_studio_card.py:984-987`, `types.rs:600-606`, `game.rs:174` | Wet | Depends | Mismatched |
| 11 | P1 | Core Events | Single-slot `vocal_event`/`foley_event` drops `interrupt_vocal`; 8 `ActionClip`s have zero foley; `maybe_replan_live` wake skips `YawnSqueak`; zero timer jitter; `snap(0.0)` purr cutoff | `brain.rs:175-177, 501-513, 644, 674, 729, 870, 1063`, `biomechanics.rs:660` | Missing | Affected | Affected |
| 12 | P2 | Synthesis | Oscillatory meows/trill/yawn/chatter/hiss/crunch/lap/groom lack glottal pulses, aspiration, vowel formants, fracture clicks, Minnaert bubbles, papillae grain, & breed pitch/timbre scaling | `audio.js:638-1121`, `genome.rs:9-295` | Missing | Synthetic | Synthetic |
| 13 | P2 | CSP-JS & Space | CSP-JS omits `fountain_active` & hardcodes `0.35 Hz` breathing; `audio.js` is 100% mono with zero stereo pan, distance falloff, or room early reflections | `build_v3_studio_card.py:837, 844`, `audio.js:52, 83, 303-305` | Missing | Mono | Mono + dead fountain |

---

## 2. Detailed Forensic Audit (Line-Cited)

### 2A. Desktop App (`cat-desktop`): 100% Silent (`HIGH`)
1. **No audio dependency:** `Cargo.toml:1-62` and `crates/cat-desktop/Cargo.toml:10-18` include only `cat-core`, `bytemuck`, `glam`, `gltf`, `image`, `pollster`, `wgpu`, `winit`. Zero audio crates (`cpal`, `rodio`, `kira`, `symphonia`, etc.) exist.
2. **All `cat-core` audio fields dropped:** `crates/cat-desktop/src/game.rs:371-377` extracts only `lamp_on`, `food_fill`, `water_fill`, `anchor`, and `posture` from `self.sim.snapshot()`. All seven fields of `AudioSnapshot` (`purr_intensity`, `solicitation_weight`, `breathing_phase`, `vocal_event`, `vocal_seq`, `foley_event`, `foley_seq` — `types.rs:922-930`) are completely ignored.
3. **No desktop audio controls:** `crates/cat-desktop/src/main.rs:347-368` binds keys `1-9, F, W, P, S, T, L, C, Esc` — no mute (`M`) or volume control, no audio state in `window_title()` (`game.rs:512-527`).
4. **No desktop `room.fountain_active` audio**, and `game.rs:83, 203, 379-388` uses a local `purr_timer = 3.2` solely to swap skeleton clips (`Happy_Purr` → `Idle_Breathe`).

### 2B. Event Pipeline Disconnects, Silent Drops & Runtime Divergence (`HIGH`)
1. **`"Trill"` vs `"TrillGreet"` enum mismatch (`build_v3_studio_card.py:831` vs `audio.js:589`):**
   - In CSP-JS fallback mode (`createCspSafeCatBrain`), `cat_brush_stroke()` sets `st.vocal_event = "Trill"`.
   - `CatAudio._playVocal()` switches strictly on `"TrillGreet"` (`audio.js:589`) and drops `"Trill"` in `default: break;` (`audio.js:607-608`). Petting emits **zero greeting trill** in the Antigravity Studio Card whenever CSP blocks WASM.
2. **5 Hz polling destroys one-shot events & staircases purr (`build_v3_studio_card.py:1544-1548`):**
   - `cat-core` clears `vocal_event` and `foley_event` every tick unless newly fired (`brain.rs:1288-1289`, `lib.rs:661-664`).
   - `build_v3_studio_card.py:1542-1548` ticks `wasm.cat_tick(dt, lo, hi)` every `requestAnimationFrame` (~60 Hz), **but only calls `readSnap()` and `audio.update(snap)` when `hudAcc >= 0.2` (5 Hz)!**
   - At 60 fps, 11 of every 12 ticks' events are silently overwritten before `audio.update()` runs (~91.7% drop rate for single-tick `PawStep`, `WaterLap`, `KibbleCrunch`, `GroomLick`, `TrillGreet`, `MeowDemand`, `BirdChatter`, `YawnSqueak`, `HissSoft`).
   - Even `cat-wasm/web/app.js:756-763` polls `audio.update` once per render frame — better than 5 Hz, except in `sleep` mode (`target_fps = 15`, `brain.rs:2030`) frame spacing is `66.7 ms` while `rampDur = 0.055 s` (`audio.js:538`), so `breathing_phase` updates only 15×/sec without internal phase extrapolation.
   - `CatAudio._updatePurr()` (`audio.js:538-563`) has **no internal breathing oscillator** — under 200 ms studio polling, every `55 ms` ramp is followed by `145 ms` of flat frozen gain/pitch, producing an audible **5 Hz staircase stutter**.
3. **Studio card boots muted & async unlock swallows first sound (`build_v3_studio_card.py:1225`, `audio.js:132-143, 178-222`):**
   - `build_v3_studio_card.py:1225` calls `audio.setMuted(true)`. Clicking Feed, Water, Pet, Toy, or Turn calls `audio.unlock()` (`lines 918, 949, 981, 991, 1001, 1016`) which **does not unmute** — the cat stays silent until the user discovers `#btn-sound`.
   - In `audio.js:179-200`, `_lastVocalSeq` and `_lastFoleySeq` advance **even while `_ctx` is null, suspended, or muted** (`lines 203-222`). On the very first user gesture, `ctx.resume()` is asynchronous (`line 133`), so `this._ctx.state === "running"` (`line 215`) is still `false` during the synchronous `update()` call — the immediate trigger event is permanently consumed and never played.
4. **Food kind / audio mismatch (`build_v3_studio_card.py:984-987`):**
   - `doFeed()` calls `wasm.cat_serve_food(1)`, which maps to `FoodKind::DryKibble` in `types.rs:603` (`0 => Wet, 1 => DryKibble, 2 => Treat`), yet the UI toast says `"Served fresh wet salmon — turning toward food bowl"`, and desktop `game.rs:174` serves `FoodKind::Wet`. Result: WASM plays `KibbleCrunch` while showing wet salmon text.
5. **CSP-JS omits `fountain_active` & hardcodes breathing (`build_v3_studio_card.py:837, 844`):**
   - `getSnapshot().room` omits `fountain_active`, leaving `audio.js:212` permanently `false` (no fountain ambiance).
   - `breath_phase` ticks at a flat `0.35 Hz` (21 BPM) ignoring sleep, arousal, and play.
6. **`cat-core` scalar event slot, missing triggers, & metronomic timing:**
   - **Overwrite bug (`brain.rs:175-177`):** `if frame.vocal_event == VocalKind::None { frame.vocal_event = interrupt_vocal; }` silently drops `HissSoft` or `TrillGreet` if the ritual emitted a vocal on the same tick; `BrainOutput` (`brain.rs:51-52`) holds only 1 vocal and 1 foley event (cannot emit simultaneous `PawStep` + `Knead` or `KibbleCrunch` + `BowlClink`).
   - **Missing wake vocal (`brain.rs:501-513`):** Waking from sleep via `maybe_replan_live()` enters `StretchWake` with **no** `YawnSqueak`/`TrillGreet` (unlike `step_sleep_resting` at `brain.rs:835-844`).
   - **8 silent `ActionClip`s:** `Sniff`, `PawTapWater`, `PawBury`, `Knead`, `HeadBunt`, `BatToy`, `GentlePawPush`, and `StretchWake` emit **zero** foley events anywhere in `brain.rs`.
   - **Exact metronomic timers (zero stochastic jitter):**
     - `KibbleCrunch` & `WetLick`: fixed `0.42 s` (`brain.rs:644`)
     - `WaterLap`: fixed `1.0 / 3.5 = 0.2857 s` (`brain.rs:12, 729`)
     - `ScratchSisal`: fixed `0.48 s` (`brain.rs:870`)
     - `GroomLick`: fixed `0.85 s` (`brain.rs:674`) / `0.90 s` (`brain.rs:1063, 1182`)
   - **Abrupt purr snap (`biomechanics.rs:660`):** `if input.overstim_stage >= 1 { self.purr_intensity.snap(0.0); }` instantaneously drops purr intensity from ~0.95 to 0.0 (needs graceful 120–250 ms taper into annoyance stillness/ear flick).
7. **Zero breed vocal/timbre differentiation:**
   - `genome.rs:9-295` defines distinct `vocal_chattiness`, `body_stockiness`, and `ear_scale` (e.g., Siamese `0.92 / 0.24` vs British Shorthair `0.24 / 0.90`), yet `AudioSnapshot` carries no breed acoustic parameters and `audio.js` uses identical pitch/formant/duration constants for every breed.
8. **3D locomotion decoupled from `cat-core` `BrainState`:**
   - `build_v3_studio_card.py:1571-1650` and `game.rs:423-495` move the 3D cat locally (`targetPos`, `currentSpeed`, `eatDrinkTimer`, `purrTimer`), ignoring `snap.cat.x/y/vx/vy/action`. Meanwhile `cat-core`'s 2D `BrainState` patrols its own coordinates, firing phantom `PawStep`, `ScratchSisal`, `GroomLick`, `KibbleCrunch`, `WaterLap`, `BirdChatter`, and `MeowDemand` audio events totally out of sync with the visible 3D animation!

### 2C. Purr & Breath Acoustics Defects (`crates/cat-wasm/web/audio.js:307-438, 533-575`) (`HIGH`)
1. **35 Hz high-pass kills the purr fundamental (`audio.js:309, 365-368, 544`):**
   - `purrOsc1` operates at `f0 = 26.8 + 1.2 * inhaleArc - 0.8 * exhaleArc` (`26.0–28.0 Hz`).
   - `purrHpf` is a 2nd-order Butterworth (`Q = 0.707`) at `35 Hz`:
     - At `26.8 Hz`: \(|H| = 1/\sqrt{1 + (35/26.8)^4} \approx 0.506\) (**`-5.9 dB`** loss).
     - At `26.0 Hz` (exhale low): \(|H| \approx 0.467\) (**`-6.6 dB`** loss).
   - Over half the fundamental energy is stripped before reaching the compressor.
2. **Missing inhale breath noise (`audio.js:546-547, 561-563`):**
   - `exhaleBreath = Math.pow(exhaleArc, 1.15)` drives `breathGain`. When `phase < 0.42` (entire inhale half-cycle), `exhaleArc = 0` → `breathGain = GAIN_FLOOR` (`0.00001`). Real cats draw an audible soft nasal/tracheal air hush on inhale (brighter, centered ~950–1300 Hz) and a warmer, softer push on exhale (~580–850 Hz).
3. **Deep phase-boundary notch & rigid periodic oscillator:**
   - `breathBody = 0.24 + 0.76 * pow(inhaleArc, 0.75) + 0.64 * pow(exhaleArc, 0.85)` drops to `0.24` at both `phase = 0` and `phase = 0.42` — too sharp a gap unless smoothed over the glottal transition.
   - `purrOsc1/2/3` (`lines 307-317`) are pure phase-locked `sine/triangle/sine` waves with zero glottal period jitter (`±2–5%`) or amplitude shimmer, sounding like an electrical sub-hum rather than rapid laryngeal adduction/abduction pulses (`25–26.2 Hz` fundamental with slight breed/lung-phase drift).
4. **Synthetic solicitation cry (`audio.js:414-437, 565-574`):**
   - `solOsc` is a bare `sine` at `365 Hz` AM-modulated by `purrOsc1` (`27 Hz`) — reads as a buzzing dialtone undertone rather than McComb et al.'s (2009) subtle vocal-tract harmonic cry embedded asymmetrically across the purr peak.

### 2D. Vocalization Synthesis Audit (`audio.js:586-610, 638-922`) (`HIGH`)
| Vocal | Current Implementation | Acoustic Defects vs Real Feline |
|---|---|---|
| `TrillGreet` (`638-697`) | `triangle` `280→380→560 Hz`, fixed `28 Hz` sine FM/AM, 1 BP `620→980 Hz` (`Q=1.5`), `0.24 s` | Too clean/flute-like; real `prrrt!` is a closed-mouth nasal trill of discrete `24–28 Hz` glottal pulses (`0.28–0.55 s`) with slight soft breath aspiration, irregular flutter, & optional rising open-mouth chirp tail |
| `MeowSoft` / `MeowDemand` (`699-782`) | `triangle` + `sawtooth` (`0.24/0.34`), constant `5.8/6.5 Hz` vibrato from `t=0`, 2 BP (`f1/f2`), `3 kHz` LPF | Buzzing synth lead character; missing Rosenberg/LF glottal pulse source, zero breath onset/offset noise, missing F3/nasal band (`2.8–4.0 kHz`) & antiformant, static vibrato instead of delayed expressive swell, no `/m/→/ɪ/→/a/→/o/→/u/` vowel curve, no pitch jitter/subharmonic grit on demand |
| `BirdChatter` (`784-842`) | 4–5 uniform `triangle` chirps `1020→760 Hz` (`42 ms`) + `2.4 kHz` click (`14 ms`) | Missing authentic `ek-ek-ek-ek!` rapid staccato jaw-clack clusters (`6–12 Hz` irregular doublets/triplets), hard glottal stop cutoff, voiceless consonant puff, and jaw-snap visual |
| `YawnSqueak` (`844-888`) | `0.30 s` sine `920→540 Hz` + pink noise `1250→680 Hz` | 4–7× too short; real feline yawns last `1.2–2.2 s` (silent wide inhale stretch → held open peak → descending nasal squeak `1100→420 Hz` → tiny jaw snap-shut click) |
| `HissSoft` (`890-922`) | `0.22 s` white noise → BP `2600→1900 Hz` (`Q=1.2`) → LPF `5 kHz` | Missing explosive plosive puff (`<8 ms` onset), missing `3.5–9 kHz` turbulent alveolar/dental sibilance, missing `120–240 Hz` pharyngeal sub-huff/growl body |

### 2E. Foley & Surface-Aware Footfall Audit (`audio.js:612-636, 924-1164`) (`HIGH`)
| Foley | Current Implementation | Missing Realism Elements |
|---|---|---|
| `KibbleCrunch` (`924-954`) | 2–3 white-noise BP bursts (`3.4–5.8 kHz`, `32–44 ms`) | Missing brittle micro-fracture crackle impulses (8–18 clicks per bite, `1.5–9 kHz`), missing ceramic bowl modal ping (`900–2200 Hz`) as kibble shifts, missing secondary jaw munch + wet swallow |
| `WetLick` (`956-998`) | Sine chirp `320→590 Hz` + BP pink slurp `950→1850 Hz` | Sounds like cartoon blip + hiss; needs damp soft-tissue lip smack + short moist viscous pull (`0.09–0.16 s`) + occasional throat gulp |
| `WaterLap` (`1000-1043`) | Single sine chirp `2.6→4.5 kHz` + BP white splash (`2.9–4.3 kHz`) | Missing Minnaert bubble resonators (`900–2800 Hz`, randomized decay), missing delicate surface meniscus slap, missing 3.5–4.0 Hz burst cadence & soft swallow every 4–6 laps |
| `GroomLick` (`1045-1072`) | Single flat white-noise BP sweep `2.2→4.6 kHz` (`0.14 s`) | Missing **keratin papillae micro-grain** (irregular `45–120 Hz` hook-comb AM rasp across hair shafts), missing soft damp start click, missing lick-lick-pause phrasing |
| `ScratchSisal` (`1074-1121`) | 2 strokes of `42 Hz` sine-AM white noise (`1.2→3.2→1.6 kHz`) | Missing individual claw-hook snag transients, sisal twine scrape harmonics, and hollow cardboard-tube post body (`180–340 Hz`) |
| `PawStep` (`1123-1164`) | Sine thump `215→135 Hz` + `420 Hz` LPF pink noise (`55 ms`) | Reads like a dull fingertip/plastic tap; **zero** hardwood vs woven-rug distinction (`room_3d.rs:238-269`, `build_v3_studio_card.py:649-662`), zero gait-speed/weight scaling, zero subtle claw tick on oak at trot/zoomie speed, zero FL/FR/BL/BR tonal difference |
| Missing Foleys | None emitted for `Sniff`, `PawTapWater`, `PawBury`, `Knead`, `HeadBunt`, `BatToy`, `GentlePawPush`, `StretchWake`, bowl set-down, water pour, yarn-ball roll/bounce, cardboard rustle | Complete acoustic dead air during 8 of 12 `ActionClip`s and every room prop interaction |

### 2F. Spatialization, Mixing & Room Acoustics (`audio.js:50-89, 283-306`) (`MED`)
- Buffers are mono (`createBuffer(1, ...)`, lines 52, 83) and `sfxBus` / `purr` / `breath` / `sol` / `fountain` sum directly to mono `compressor` (`lines 303-305, 396, 412, 437, 489`).
- Zero stereo panning (`StereoPannerNode` from cat head position relative to camera right vector), zero distance attenuation (face macro vs full-room view sound identical), and zero subtle warm room early reflections (makes synthetic sources sound dry and pinned inside headphones).
- `compressor` (`lines 290-295`, threshold `-6 dB`, ratio `4:1`) catches both continuous purr and impulsive foley/vocals on one bus; gentle side-chain / separate limiter keeps purr from pumping during kibble crunches.

### 2G. Zero Jaw, Cheek, Throat, Tongue & Breath Visual Sync (`HIGH`)
1. **No facial/vocal/respiratory bones (`03_morphs_rig_and_breed_gaits.py:459-533, 687-695`):**
   - Full 36-bone list: `Root`, `Pelvis`, `Spine1`, `Spine2`, `Chest`, `Neck1`, `Neck2`, `Head`, `Ear_L`, `Ear_R`, `Eye_L`, `Eye_R`, `Eyelid_L`, `Eyelid_R`, `Tail1..6`, `Shoulder/UpperArm/Forearm/Paw` (`FL/FR`), `Hip/Thigh/Shin/Paw` (`BL/BR`).
   - **Absent:** `Jaw`, `Tongue_Base`, `Tongue_Tip`, `Throat_Larynx`, `Cheek_L/R`, `WhiskerPad_L/R`, `Nostril`, `Ribcage_Breath`.
2. **No vocal/respiratory morph targets (`03_morphs_rig_and_breed_gaits.py:393-404`):**
   - Only 4 static breed-proportion shape keys exist (`Morph_CobbyBSH`, `Morph_DollPersian`, `Morph_RegalRagdoll`, `Morph_SleekTabby`).
   - Zero `JawOpen`, `MeowVowel`, `HissSnarl`, `TongueLap`, `CheekPuff`, `ThroatPulse`, `WhiskerFlare`, or `ChestExpand` morphs.
3. **Zero mouth/breath animation in shaders or runtime:**
   - `cat-desktop/src/assets.rs:24-31` `CatPartKind` covers only `Body, IrisLeft, IrisRight, Cornea, Eyelid, Whiskers` (no `InnerMouth`/`Tongue`/`Teeth`, no `Cat_FurCards`).
   - `cat-desktop/src/shaders/cat.wgsl:65-92` ignores `u_cat.fur_params.w` (`time`) and carries zero breathing/purr-vibration uniforms.
   - `build_v3_studio_card.py:1654-1701` only writes procedural deltas to `Head`, `Neck2`, `Eyelid_L`, `Eyelid_R` — zero binding to `audio.breathing_phase`, `audio.purr_intensity`, `audio.vocal_event`, or `audio.foley_event`.
   - `Eat_Drink` (`03_morphs_rig_and_breed_gaits.py:967-993`) is one generic head-bob loop (`lap = sin(t * 4.0)`) shared by dry kibble, wet salmon, and water with a sealed solid face.

---

## 3. Feline Audio & Visual-Sync Specification (Desktop Rust + WebAudio)

### 3.1 Unified `cat-core` Audio Contract (Zero-Drop, Breed-Aware)

Add to `crates/cat-core/src/types.rs` (zero heap allocation, pure `Copy` structs):

```rust
pub const MAX_AUDIO_EVENTS_PER_TICK: usize = 8;

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum SurfaceKind {
    #[default]
    Wood = 0,       // Satin oak floor
    WovenRug = 1,   // Center linen/woven rug
    Ceramic = 2,    // Food/water bowl contact
    Sisal = 3,      // Scratching post
    Cardboard = 4,  // Box anchor
    Cloth = 5,      // Armchair / kneading fabric
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum PawId { #[default] None = 0, FrontLeft = 1, FrontRight = 2, HindLeft = 3, HindRight = 4 }

#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct AudioEvent {
    pub seq: u32,
    pub kind: AudioEventKind,   // Vocal(VocalKind) | Foley(FoleyKind) | Ambient(AmbientKind)
    pub surface: SurfaceKind,
    pub paw: PawId,
    pub intensity: f32,         // 0.0..=1.0 (gait speed / emotion urgency)
    pub pitch_bias: f32,        // 0.85..=1.18 per-event jitter
    pub tick_offset_s: f32,     // sub-tick offset for sample-accurate scheduling
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BreedVoiceProfile {
    pub f0_scale: f32,          // Siamese 1.04 (bright nasal), BSH 0.90 (mellow lower), Ragdoll 0.94 (soft high-air)
    pub formant_scale: f32,     // inversely correlated with body_stockiness (0.92..1.10)
    pub nasality: f32,          // Siamese 0.82, BSH 0.25, Tabby 0.45
    pub breathiness: f32,       // Ragdoll/Persian 0.65, Siamese 0.30
    pub trill_ratio: f32,       // ChattyGreeter / high vocal_chattiness
    pub purr_f0_hz: f32,        // 25.0 (large stocky) .. 26.8 (compact sleek)
    pub purr_roughness: f32,    // 0.22..0.48
}
```

**Required `cat-core` fixes:**
1. **Replace scalar `vocal_event`/`foley_event` with fixed ring buffer** `events: [AudioEvent; 8]` + `event_count: u8` + monotonic `next_seq: u32` inside `AudioSnapshot` (keep legacy `vocal_event`/`foley_event` fields populated with the highest-priority event during migration). Never drop `interrupt_vocal` (`brain.rs:175-177`): push both.
2. **Stochastic timer jitter:** multiply every repeating foley interval by `rng_jitter(rng, 0.82, 1.24)` with occasional micro-pauses (e.g., eat chew burst of 3–6 crunches → 0.5–1.1 s swallow gap; groom 3–5 licks → 0.4–0.9 s pause).
3. **Complete `ActionClip` foley table:**
   - `Sniff` → `FoleyKind::SniffPuff` (`0.35–0.65 s` nasal micro-puffs)
   - `PawTapWater` → `FoleyKind::WaterDip` (soft meniscus ping + tiny drip)
   - `PawBury` → `FoleyKind::PawScrape` (surface-tagged wood/rug dry paw brush)
   - `Knead` → `FoleyKind::ClothKnead` (rhythmic `0.6–0.9 s` soft fabric press + tiny claw tick)
   - `HeadBunt` → `FoleyKind::SoftThump` (damped low-mid velvet bump)
   - `BatToy` → `FoleyKind::ToyBat` (soft yarn thud / bell shimmer)
   - `GentlePawPush` → `FoleyKind::SoftThump` (`intensity = 0.35`)
   - `StretchWake` → emit `VocalKind::YawnSqueak` (or `TrillGreet` for `ChattyGreeter`) on **both** `step_sleep_resting` (`brain.rs:838`) and `maybe_replan_live` (`brain.rs:501-513`).
4. **New `VocalKind` variants:** `ChirpQuestion` (`mrrp?`), `PurrTrillCombo` (`prrr-mew`), `LowGrowlSoft` (overstim stage 4–5 pre-hiss warning), `SighSleep` (deep exhale settling into `CurledBall`/`SideSprawl`).
5. **Smooth purr exit (`biomechanics.rs:660`):** replace `self.purr_intensity.snap(0.0)` with `self.purr_intensity.step(0.0, 9.5, dt)` (~180 ms decay) so audio never cuts abruptly on stage 1 overstimulation.
6. **Single-source locomotion & `AudioSnapshot` sync:** frontends feed **actual** 3D IK paw touchdowns (`PawId`, `SurfaceKind`, `impact_speed`) back into the audio bus rather than playing `brain.rs`'s 2D `paw_step_accum` when a 3D clip owns the legs. `brain.rs` emits `PawStep` only for headless/2D renderers.

### 3.2 Pure-Rust Shared DSP Architecture (`crates/cat-audio`)

> **Dependency gate (`AGENTS.md`):** Adding `cpal` (and optional `rtrb` or lock-free `AtomicU64` + `std::sync::mpsc`/bounded ring) to `cat-desktop/Cargo.toml` requires explicit user approval before editing `Cargo.toml`. Zero `unsafe` is preserved by keeping `#![forbid(unsafe_code)]` across `crates/cat-audio` and `crates/cat-desktop` (safe `cpal` callback only).

**Architecture:**
- `crates/cat-audio` (pure Rust, zero platform I/O, deterministic `Rng64`, `#![forbid(unsafe_code)]`, clippy-strict):
  - `CatSynthEngine::new(sample_rate_hz: f32, seed: u64)`
  - `CatSynthEngine::push_event(&mut self, ev: AudioEvent)`
  - `CatSynthEngine::set_continuous(&mut self, state: ContinuousAudioState)` (`purr_intensity`, `solicitation_weight`, `breathing_phase`, `breathing_bpm`, `fountain_active`, `breed_voice`, `cat_pan`, `cat_distance_m`)
  - `CatSynthEngine::render_stereo(&mut self, out_interleaved: &mut [f32]) -> VisualSyncFrame` (returns live `jaw_open`, `vowel_a/o/u`, `tongue_out`, `cheek_puff`, `throat_pulse`, `nostril_flare`, `ribcage_expand` directly from the synthesis envelopes — **guaranteed sample-accurate audio/visual lock!**)
- `cat-desktop/src/audio_backend.rs`: spawns `cpal` default output stream (graceful silent no-op with single stderr line if no audio device exists on headless CI/VM); lock-free ring buffer passes `AudioCommand`s from `GameWorld::tick()` to the audio thread, and an `AtomicU32`-packed `VisualSyncFrame` flows back to `GameWorld` for rendering. Bind `[M]` to mute, `[`/`]` (or `-`/`=`) for volume, and display speaker state in `window_title()`.
- Same `CatSynthEngine` math compiles cleanly into WebAssembly (optional `AudioWorklet` WASM) **or** mirrors 1:1 in `crates/cat-wasm/web/audio.js` with shared numeric constants table generated from Rust tests.

**Exact DSP Voice Specs:**

1. **Purr & Dual-Phase Breath Engine (`25–26.8 Hz` authentic feline purr):**
   - **Glottal Pulse Source (replaces bare sine oscillators):** phase accumulator at `f_purr = breed.purr_f0_hz + 1.3 * inhale_arc - 0.9 * exhale_arc + 0.035 * drift_lp_noise` (glottal period jitter `±3%`). Pulse shape: asymmetric Rosenberg-like rounded impulse (`t_norm^0.65 * (1 - t_norm)^2.2`) generating natural `1f, 2f, 3f, 4f` harmonics with warm roll-off + amplitude shimmer `±6%`.
   - **Fix the HPF bug:** replace `35 Hz Q=0.707` HPF with an **18 Hz 1st-order DC blocker** (`y[n] = x[n] - x[n-1] + R*y[n-1]`, `R ≈ 0.9976` at 48 kHz). At `25.5 Hz`, attenuation drops from `-6.6 dB` to **`-1.7 dB`**, preserving chest-felt warmth while blocking sub-sonic DC offset.
   - **Parallel Vocal-Tract Filtering:** chest body LPF `115 Hz` (`gain 0.80`) + tracheal formant BP `165–245 Hz Q=2.2` modulated upward during inhale (`gain 1.15`) + soft pink-noise rumble AM-gated by the pulse envelope (depth `0.55`).
   - **Dual-Phase Asymmetric Breath Noise (fixes silent inhale!):**
     - `inhale_env = sin(pi * u_in)^0.85` for `phase ∈ [0, 0.42)`: pink noise → BP `980–1250 Hz Q=1.3` (cool nasal draw), gain `0.075 * intensity * inhale_env`.
     - `exhale_env = sin(pi * u_ex)^1.05` for `phase ∈ [0.42, 1.0)`: pink noise → BP `580–820 Hz Q=1.2` (warm soft sigh), gain `0.095 * intensity * exhale_env`.
     - **Bridge floor:** smooth `sin^0.5` crossover overlap (`±0.05` phase window) keeping minimum purr body at `0.42` (eliminates harsh `0.24` V-notch).
   - **Organic Solicitation Cry (replaces dialtone sine):** band-limited sawtooth pulse at `320–490 Hz` (scaled by `breed.f0_scale`), 1.5× subtle frequency contour over inhale/exhale peak, filtered through formant BP `420–620 Hz Q=3.2` + `1100 Hz Q=2.8` (`0.18` mix), gated by `solicitation_weight * intensity * max(inhale_env, exhale_env)`.
   - **Internal PLL Phase Clock:** synth integrates `local_breath_phase` continuously using `breathing_bpm / 60.0` and applies gentle proportional phase lock (`gain = 2.0 * dt`) toward `audio.breathing_phase` — **zero 5 Hz staircase even under 5–15 Hz updates!**

2. **Vocalization Engine (Glottal Source + 3-Formant Tract + Aspiration):**
   - **Shared source:** LF/Rosenberg glottal waveform (`f0(t)` with `±1.2%` pink jitter + `±4%` shimmer + delayed vibrato ramp after `80 ms`) mixed with `0.08–0.22 * breed.breathiness` bandpass aspiration noise.
   - **TrillGreet (`prrrt!`, `0.30–0.46 s`):** closed-mouth nasal trill! Glottal source frequency-sweeps `260 → 440 → 610 Hz * f0_scale` while gated by a `26 Hz` (`±2 Hz` jitter) **flutter pulse train** (`depth 0.72`), through nasal formants `F1: 420→680`, `F2: 1150→1650`, `F3: 2600` (`Q=2.2–3.0`, LPF `2800 Hz` for closed-mouth warmth). Optional 30% chance (`ChattyGreeter`) of opening into a brief rising soft chirp tail.
   - **MeowSoft (`0.28–0.45 s`) / MeowDemand (`0.48–0.78 s`):** 3-formant time-varying vowel morph matching feline phonation:
     - Onset (`0–15%`, `/m/`): nasal closed murmur `F1=350, F2=1200, F3=2600` + soft nose breath.
     - Open rise (`15–45%`, `/ɪ→a/`): `f0` climbs `420→660 Hz` (`demand: 460→780 Hz`), `F1=780→980`, `F2=1750→2250`, `F3=3200`. Add 12% subharmonic (`f0/2`) grit on `MeowDemand` urgency.
     - Sustain/fall (`45–100%`, `/o→u/`): `f0` slides `660→390 Hz` (or upturned `→560 Hz` for `ChirpQuestion`), `F1→440`, `F2→1050`, trailing breathy sigh.
   - **BirdChatter (`ek-ek-ek!`, `0.45–0.90 s`):** 3–7 irregular staccato bursts (`35–65 ms` each, inter-burst gaps jittered `45–110 ms` with occasional doublets). Each burst: sharp jaw-open click (`2.2–3.8 kHz`, `6 ms`), tense short vocal tone (`900–1350 → 700–880 Hz * f0_scale`, `Q=3.2`), abrupt glottal stop truncation, soft breath puff.
   - **YawnSqueak (`1.35–1.95 s`):** Phase 1 (`0–0.55 s`): silent/ultra-soft `480 Hz` nasal inhale sigh as jaw opens wide. Phase 2 (`0.55–0.95 s`): peak stretch hold with tiny `0.02` throat creak. Phase 3 (`0.95–1.65 s`): descending nasal squeak `1150 → 440 Hz * f0_scale` mixed with warm exhale air (`1100→520 Hz`). Phase 4 (`1.65–1.75 s`): faint `9 ms` damp jaw-shut tick.
   - **HissSoft (`0.35–0.65 s`):** `6 ms` explosive plosive air snap → dual-band turbulence (sibilant `3.5–8.5 kHz` BP `Q=0.9` + mouth body `1.6–2.8 kHz` BP `Q=1.4`) + subtle low pharyngeal huff `160–240 Hz` (`0.14` gain).

3. **Foley Engine (Physically Plausible Grains & Surfaces):**
   - **KibbleCrunch (`0.18–0.32 s` per bite):** 8–18 randomized impulsive micro-fracture clicks (`1–3 ms`, `1.8–9.2 kHz`, exponentially decaying density) + crisp mid crack (`800–2200 Hz`) + 25% chance of **ceramic bowl modal ping** (`2-mode damped sine`: `1180 Hz` & `2390 Hz`, `Q=35`, `gain 0.06–0.11`) + trailing soft secondary munch (`+95 ms`).
   - **WetLick (`0.11–0.18 s`):** damp lip contact impulse (`4 ms` `500–900 Hz`) + viscous pink-noise sweep (`750→1750 Hz`, `Q=2.2`) + soft swallowing gulp every 5–7 licks (`220→110 Hz` filtered pulse).
   - **WaterLap (`0.08–0.12 s` per lap, `3.5–4.0 Hz` burst of 4–7 laps):** soft surface meniscus slap (`1.1–1.8 kHz`, `12 ms`) + 2–4 **Minnaert bubble resonators** (exponentially decaying sines `950–2650 Hz` rising `+18%` pitch during `25–55 ms` decay) + high splash mist (`3.5–6.5 kHz`).
   - **GroomLick (`0.16–0.24 s`, phrases of 3–5 licks):** keratin papillae comb — white noise amplitude-modulated by an **irregular `55–110 Hz` impulse train** (velcro-on-fur texture!) swept `1.8 → 5.0 kHz` (`Q=1.6`), preceded by a tiny damp contact tick (`2 ms`) and optional soft nostril exhale.
   - **ScratchSisal (`0.12–0.18 s` per stroke):** fibrous rasp (`35–55 Hz` jittered snag train on `1.4–3.8 kHz` noise) + occasional sharp claw-twang click (`4.8 kHz`) + hollow cardboard-post body resonance (`210 Hz Q=4.5`).
   - **Surface-Aware `PawStep`:**
     - `Wood` (satin oak outside rug): faint hollow plank impulse (`165–245 Hz * paw_pitch`, `18–28 ms` decay) + soft pad brush (`650 Hz` LPF pink, `26 ms`) + **subtle claw tick** (`2.8–4.8 kHz`, `4 ms`, scaled up when `intensity > 0.45` e.g. trot/zoomies).
     - `WovenRug` (inside center rug): zero plank tap, zero sharp claw click — ultra-soft low-mid cushion thump (`85–145 Hz * paw_pitch`, `38 ms`) + gentle linen fiber rustle (`1.2–2.6 kHz` BP, `gain 0.05`).
     - Per-paw pitch offsets: `FL = 1.00`, `FR = 1.03`, `BL = 0.94`, `BR = 0.96`; multiply overall gain by `clamp(intensity, 0.18, 1.0)` so stalking is whisper-quiet while zoomies patter crisply.
   - **New Prop/Action Foleys:** `SniffPuff` (`25 ms` `1.8 kHz` soft nose burst), `WaterDip` (single bubble + damp tap), `PawScrape` (surface-filtered dry brush), `ClothKnead` (`140 Hz` dull cushion press + soft claw tuck), `ToyBat` (muffled wool thud + tiny rattle), `BowlPlace` (ceramic set-down ring `1040/2120 Hz` on `doFeed`/`doWater`), `WaterPour` (`0.6 s` rising-pitch bubbling pour on `doWater`).

4. **Spatial Mixing Bus:**
   - Separate `purrBus` (close proximity warmth, softer pan width `±0.35`, bypasses harsh limiter) + `sfxBus` (full stereo panner `±0.85` from head-to-camera X dot product + inverse-distance rolloff `1 / (1 + 0.45 * dist)`) + `ambienceBus` (fountain + subtle `-42 dBFS` warm room tone + distant faint window birdsong cue preceding `BirdChatter`).
   - Micro early-reflection room send (`4` prime-length taps: `7.3, 13.1, 19.7, 29.3 ms`, LPF `2.6 kHz`, wet `-22 dB`) + soft look-ahead peak limiter (`-1.0 dBFS`).

### 3.3 WebAudio & Studio Card Parity Fixes
1. **Fix `build_v3_studio_card.py:1544-1548`:** split `hudAcc` DOM updates (5 Hz) from **`audio.update(snap)` (every `requestAnimationFrame`, 60 Hz)**.
2. **Fix `build_v3_studio_card.py:831`:** rename `"Trill"` → `"TrillGreet"`, add `room.fountain_active`, and drive `breath_phase` from action/sleep state instead of constant `0.35 Hz`.
3. **Fix `build_v3_studio_card.py:984`:** pass `cat_serve_food(0)` for `"fresh wet salmon"` (or add explicit Wet vs Kibble button/toggle!).
4. **Fix boot-mute & async unlock (`build_v3_studio_card.py:1225`, `audio.js:132-146, 178-222`):**
   - Keep a **250 ms TTL pending-event FIFO** in `CatAudio` while `ctx.state === "suspended"`, draining it automatically inside `resume().then(...)`.
   - When the user clicks an active interaction button (`Feed`, `Water`, `Pet`) in the Studio Card, show a subtle `"Tap 🔊 to hear purr"` pill if muted — **or** allow explicit button toggle to unmute cleanly (do NOT advance `_lastVocalSeq` past a freshly clicked action before `ctx` unlocks).
5. **Upgrade `audio.js`:** apply exact DSP specs from §3.2 (18 Hz DC blocker, dual-phase inhale+exhale breath noise, internal PLL breathing clock, Rosenberg pulse generator, 3-formant vocal tract, Minnaert bubbles, kibble fractures, papillae grain, `SurfaceKind` paw steps, `StereoPannerNode` + 4-tap early reflections). Keep pure WebAudio graph fallback alongside optional `AudioWorklet` (so CSP without blob/worklet URLs still plays rich audio!).

### 3.4 IK-Touchdown Footfall & Jaw/Cheek/Throat/Breath Visual-Sync Spec

#### A. Required Rig & Morph Additions (`03_morphs_rig_and_breed_gaits.py` + `assets.rs`)
Add **minimally sufficient** bones (staying well under `MAX_BONES = 64` in `cat-desktop/src/assets.rs:10`, currently 36 → 44 bones):
- `Jaw` (child of `Head`, pivot at temporomandibular joint below ear base)
- `Tongue_Base` → `Tongue_Tip` (children of `Jaw`, curled pink mesh tucked inside mouth cavity)
- `InnerMouth` (rigid dark palate + gums + tiny canines/incisors bound to `Head`/`Jaw` — prevents seeing hollow backfaces when meowing/yawning/hissing!)
- `Throat_Larynx` (child of `Neck2`, drives soft ventral throat vibration during purr/trill)
- `Cheek_L`, `Cheek_R` (children of `Head`, lateral puff/pull on meow & hiss)
- `Ribcage_Breath` (child of `Chest`, non-uniform radial scale for inhale/exhale expansion)

**OR** equivalent **12 facial/respiratory morph targets** exported across `Cat_Body`, `Cat_FurCards`, and `Whiskers`:
1. `JawOpen` (0→1: full gape ~38° for yawn/hiss)
2. `MeowSpread` (lateral corner pull `/ɪ, e/`)
3. `MeowRound` (forward lip purse `/o, u/`)
4. `HissSnarl` (upper lip levator wrinkle + nose bridge scrunch)
5. `TongueLap` (tongue protrudes forward & curls downward for `WaterLap`/`GroomLick`)
6. `CheekPuff` (slight outward expansion on closed-mouth `TrillGreet` & `Cheek_L/R` purr vibration)
7. `ThroatFlutter` (submental/laryngeal bulge pulse driven by purr/trill envelope)
8. `NostrilFlare` (subtle nasal wing expansion on inhale, `SniffPuff`, `HissSoft`)
9. `WhiskerForward` (whisker pad protraction on sniff/stalk/chatter)
10. `WhiskerBack` (whiskers pinned back on hiss/overstim)
11. `ChestExpand` (ribcage + flank lateral/ventral breath expansion synced to `breathing_phase`)
12. `BellyRelax` (subtle ventral drop during purr/sleep exhale)

#### B. Sample-Accurate Visual-Sync Curves (`VisualSyncFrame`)

| Sound / Phase | `JawOpen` | `TongueLap` | `MeowSpread/Round` | `HissSnarl` | `CheekPuff` | `ThroatFlutter` | `NostrilFlare` | `ChestExpand` |
|---|---|---|---|---|---|---|---|---|
| Rest / Idle Inhale (`phase < 0.42`) | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.15 * in` | `1.0 * in` |
| Purr (`purr_intensity = p`) | `0.0` | `0.0` | `0.0` | `0.0` | `0.08 * p * env` | `0.35 * p * pulse26Hz` | `0.25 * p * in` | `1.0 * in + 0.12 * p` |
| `TrillGreet` (`0.30–0.46 s`) | `0.0→0.06` | `0.0` | `0.0` | `0.0` | `0.28 * env` | `0.65 * flutter26Hz` | `0.45 * env` | `0.4→0.0` (exhale) |
| `MeowSoft` (`0.28–0.45 s`) | `0.0→0.48→0.0` | `0.0` | `spread→round` | `0.0` | `0.12` | `0.25 * vib` | `0.20` | `0.6→0.0` (pre-inhale!) |
| `MeowDemand` (`0.48–0.78 s`) | `0.0→0.78→0.0` | `0.0` | `0.7 / 0.6` | `0.18` | `0.16` | `0.42 * vib` | `0.35` | `0.9→0.0` (pre-inhale!) |
| `BirdChatter` (`ek-ek-ek`) | `0.35–0.55` per burst | `0.0` | `0.40 spread` | `0.12` | `0.0` | `0.50` per burst | `0.20` | rapid micro-puffs |
| `YawnSqueak` (`1.35–1.95 s`) | `0.0→0.96→0.0` | `0.45` curl | `0.3→0.0` | `0.25` | `0.0` | `0.30` fall | `0.55` | `1.0→0.0` deep stretch |
| `HissSoft` (`0.35–0.65 s`) | `0.85` snap | `0.25` flat | `0.65 spread` | `1.00` | `0.0` | `0.22` huff | `0.90` | rapid collapse |
| `KibbleCrunch` (per bite) | `0.34→0.02` chomp ×2 | `0.10` | `0.0` | `0.0` | `0.18` chew | `0.15` swallow | `0.10` | steady |
| `WaterLap` (`3.5–4.0 Hz`) | `0.28` cyclic | `0.95` dart/curl | `0.0` | `0.0` | `0.0` | `0.10` gulp | `0.15` | steady |
| `GroomLick` (per lick) | `0.32` cyclic | `0.88` sweep | `0.0` | `0.0` | `0.0` | `0.08` | `0.12` | steady |
| `SniffPuff` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.0` | `0.85` pulse | micro-pump |

*Note on `cat-desktop/src/shaders/cat.wgsl` (`lines 65-92`):* pass `purr_intensity`, `breathing_phase`, and `throat_pulse` in a small uniform block so even without skeletal `Ribcage_Breath`/`Throat_Larynx` bones, vertex displacement expands the ribcage along local outward normals masked by chest-band UV/position and imparts a subtle `0.3–0.6 mm` `26 Hz` ventral-neck micro-tremor during purring.

#### C. IK-Touchdown Footfall & Surface Detector (`skeleton.rs` & Studio Card `stepWorld()`)
1. Compute world-space position `p_i(t)` of each paw bone (`Paw_FL`, `Paw_FR`, `Paw_BL`, `Paw_BR`) right after skeleton matrix evaluation (before skinning upload).
2. Compute vertical velocity `vy_i = (p_i.y - prev_y_i) / dt`.
3. **Hysteresis latch per paw:**
   - **Touchdown trigger:** `!latched[i] && p_i.y <= 0.014 && vy_i < -0.02 && cooldown[i] <= 0.0 && horiz_speed > 0.015`.
   - Set `latched[i] = true`, `cooldown[i] = 0.080` s.
   - **Re-arm:** `latched[i] && p_i.y >= 0.028`.
   - **Intensity:** `clamp(0.18 + (-vy_i) * 1.4 + horiz_speed * 1.8, 0.18, 1.0)` (soft stalk vs brisk walk vs zoomies).
4. **Surface lookup (exact scene geometry match):**
   - **Desktop (`room_3d.rs:251-254`):** `if (p_i.xz - vec2(0.0, 0.04)).length() <= 0.76 { WovenRug } else { Wood }`.
   - **Studio Card (`build_v3_studio_card.py:657-660`):** `if hypot(p_i.x, p_i.z) <= 0.94 { WovenRug } else { Wood }`.
5. Push `AudioEvent::Foley(PawStep)` with exact `paw`, `surface`, and `intensity` directly into the audio backend / `CatAudio` — guaranteeing **zero foot-step drift, zero phantom steps during sit/nap, and instant wood-to-rug acoustic shift as each paw crosses the rug rim**.

---

## 4. Verification & Headless Acoustic Proof Gates (Linux VM)

1. **Offline WAV/FFT QA Test (`crates/cat-audio/tests/acoustic_gates.rs`):**
   - Render 4 s of purr (`purr_intensity = 1.0`, `breathing_phase` cycling) to 48 kHz mono/stereo buffers; assert FFT bin energy at `25–27 Hz` is **within `-2.5 dB`** of un-HPF'd reference (catches any regression like the `35 Hz` HPF `-6 dB` bug!), assert inhale RMS (`0.05..0.38`) > `0.45 *` exhale RMS (`0.47..0.95`) (catches silent inhale!), and assert `peak <= -0.5 dBFS`, zero `NaN`/`Inf`.
   - Render every `VocalKind` and `FoleyKind` across `Siamese`, `BritishShorthair`, and `OrangeMackerelTabby`; assert spectral centroid of `Siamese > BritishShorthair` by `≥ 8%`, `YawnSqueak` duration `∈ [1.2, 2.3] s`, `Wood` paw step `> 2 kHz` energy exceeds `WovenRug` by `≥ 6 dB`, and `KibbleCrunch` transient crest factor `≥ 12 dB`.
2. **Zero-Drop Pipeline Test:**
   - Run 600 ticks (10 s) of `cat-core` with simultaneous `food_just_served` + `slow_blink` + walking + `overstim_stage = 6`; assert `events` ring buffer delivers **100%** of emitted vocal/foley events with strictly monotonic `seq` and zero overwritten `interrupt_vocal`.
   - In headless Chromium Studio Card test, assert `audio.update` call count equals `stepWorld` call count (60 Hz, NOT 5 Hz!), `"TrillGreet"` matches across WASM and CSP-JS modes, `cat_serve_food` matches displayed toast/bowl, and `fountain_active` is present in CSP-JS snapshot.
3. **Audio-Visual Sync Gate:**
   - Step `CatSynthEngine` for `MeowDemand`, `TrillGreet`, `HissSoft`, `YawnSqueak`, `WaterLap`, `KibbleCrunch`, `GroomLick`; assert peak `jaw_open >= 0.65` (demand), `>= 0.80` (hiss/yawn), `tongue_out >= 0.75` (water lap/groom), `throat_pulse >= 0.25` (purr/trill), and `chest_expand` correlates `r >= 0.85` with `inhale_arc`.
   - During a 4-second walk crossing the rug boundary (`r = 0.76 m` desktop / `0.94 m` studio), assert `paw_step_count == ik_touchdown_count` and emitted `surface` transitions cleanly between `WovenRug` and `Wood`.
