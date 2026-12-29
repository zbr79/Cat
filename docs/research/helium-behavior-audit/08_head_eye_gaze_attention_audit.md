# 08 — Visual Attention, Eye Saccades, Vergence & Head Language Audit

**Auditor:** `he20-head-gaze-attention` (read/watch-only audit; zero repo edits)  
**Scope:** Real-cat eye/head/attention footage vs. `build_v3_studio_card.py`, `03_morphs_rig_and_breed_gaits.py`, `crates/cat-core/src/biomechanics.rs`, `crates/cat-core/src/types.rs`, `crates/cat-core/src/lib.rs`, `crates/cat-desktop/src/{game.rs,main.rs,skeleton.rs,assets.rs,renderer.rs,shaders/cat.wgsl}`, and `cat_v3_studio_web.glb`.  
**Confidence summary:** `HIGH` on all code/GLB defects and timestamped video observations from `cat_looking_finchen.webm`, `cat_looking_lotti.webm`, and `cat_blinking.webm`. Note on `cat_pupils.webm`: file failed video decode as `application/ogg` (566978 bytes) misnamed `.webm`, so pupil-dilation observations below are cited exclusively from `cat_looking_finchen.webm`, `cat_looking_lotti.webm`, and `cat_blinking.webm`.

---

## Executive Verdict

Our cat reads like a **mindless oscillating turret** with **glued-on dead glass marbles** because of **8 compounding root causes** across the rig, clips, simulation, and both renderers:

1. **`Eye_L` and `Eye_R` bones exist and skin the iris+cornea, yet NEVER rotate anywhere** (`03_morphs_rig_and_breed_gaits.py:481-482,548-549`, `build_v3_studio_card.py`, `skeleton.rs`).
2. **A hidden morph-pivot landmine** will pop Ragdoll eyeballs `2.09 mm` through the eyelid rim the moment `Eye_L/R` rotation is enabled unless bone pivots track `eval_breed_eye_params` (`03_morphs_rig_and_breed_gaits.py:263-273`).
3. **Clips fight procedural gaze & blinking:** `Idle_LookAround` bakes an endless sinusoidal `±38°` sweep (`03_morphs_rig_and_breed_gaits.py:894`) plus two blinks (`-68°`), and `build_v3_studio_card.py:1698-1700` **adds** another `-68°` (`-1.18 rad`) on top — slamming eyelids to `-136°` through the cheek/socket.
4. **Raw screen-space `mouseNdcX` drives head yaw** (`build_v3_studio_card.py:1674-1675`) instead of 3D world-space azimuth relative to the head, with zero priority, zero habituation, zero look-away, zero head roll (`Head.rotation.y`), and zero eye-leads-head latency (`40–80 ms`).
5. **`biomechanics.rs` computes a single 2D smoothed gaze point** (`424-478`) with no eye/head/neck decomposition, no vergence, no gaze-shift blink, no lid-pitch lag, no habituation/IOR, AND a **phantom-pointer bug** (`pointer_x > 0.001` fires on the reset coordinate `(0.5, 0.5)`).
6. **`cat-desktop` throws away 100% of `CatVisualSnapshot` facial/gaze/eye outputs** (`game.rs:371-377`, `skeleton.rs:70-138`, `main.rs:290-300`).
7. **Live pupil dilation is dead end-to-end** in both 3D renderers (`build_v3_studio_card.py:1329-1341`, `renderer.rs:467-495`, `cat.wgsl:15-19,167-171`), and `biomechanics.rs:311-346` lacks orienting pulses, near-triad constriction, hippus, and fast-light vs. slow-dark adaptation asymmetry.
8. **Slow-blink timing is inverted vs. real video**, and `Cat_Eyelid_L/R` is `2.87 mm` narrower than `Cat_EyeRim_L/R` (`17.73 mm` vs `20.60 mm`) with zero lower-lid rise or cheek squint.

---

## Part 1 — Timestamped Video Observations (Real Feline Attention & Eye Language)

### 1.1 `cat_looking_finchen.webm` (`00:00–00:55`, macro frontal/3/4 calico-tabby loaf)

| Timestamp | Observed behavior | Kinematic / perceptual takeaway |
|---|---|---|
| `00:00 -> 00:01` | Starts looking down-left (drooped upper lids, relaxed ears); snaps up directly into lens, pupils visibly widen, ears swing forward tall | Discrete state change from unfocused rest to alert lock; **no slow sine drift** |
| `00:01 -> 00:03` | Holds lens fixation `~2 s`, tiny chin dip at `00:02`, softly re-centers `00:03` | Fixations are **rock-steady holds** punctuated by subtle posture micro-adjusts |
| `00:04 -> 00:06` | Snaps UP-LEFT (`~12–15°` up, slight `5–8°` curious head roll + chin lift); **eyes open maximally**, **pupils dilate larger**, freezes dead-still `00:05–00:06` | Upward/novel target couples **lid widen + orienting pupil pulse + slight head roll + freeze** |
| `00:07 -> 00:10` | Drops gaze straight down near paws (`00:09–00:10`); **upper eyelid drops `~30–40%` over upper iris** | **Pronounced upper-lid lag coupled to downward eye pitch** |
| `00:11 -> 00:16` | Re-acquires camera (`00:11–00:12`), snaps UP-LEFT again (`00:13–00:15`, wide lids + big pupils), drops slightly (`00:16`) | Repeated ballistic snap → hold cycles across discrete vertical targets |
| `00:17 -> 00:19` | **Loses interest**; drops gaze down-left, upper lid heavies, pupils narrow slightly vs `00:14`, ears subtly relax outward | Natural **assess → habituate → disengage** arc |
| `00:20 -> 00:23` | Snaps up (`00:20`), drops down (`00:21–00:22`), snaps up (`00:23`) | Sharp contrast between alert high-lid/large-pupil state and low-lid downward glance |
| `00:24 -> 00:31` | Down-left (`00:24–00:25`), tracks right-to-center (`00:26–00:28`), calm lens hold (`00:28–00:29`), glances slightly off-axis (`00:30–00:31`) | Ears decouple from gaze slightly during calm assessment |
| `00:32 -> 00:38` | **Peak ~4 s vigilance lock** UP-LEFT: maximum lid aperture, largest pupil dilation under constant room light, chin raised, head motionless (`00:33–00:36`), subtle shift right (`00:37–00:38`) | Real curiosity/alertness produces **sustained still locks (`2–4 s`)** with tonic+phasic pupil widening |
| `00:39 -> 00:43` | Drops down-left (`00:39–00:41`), heavy upper-lid droop returns (compare `00:40` vs `00:34`), shifts slightly down-right (`00:42–00:43`) | Confirms lid-pitch coupling is deterministic, repeatable, and unmistakable |
| `00:44 -> 00:55` | Calm lens hold (`00:44–00:48`), chin dip (`00:49`), **off-axis left glance** (`00:50–00:52`, eyes slightly farther left than snout), soft down-left disengage (`00:53–00:54`), relaxed direct look (`00:55`, smaller pupils) | Eyes lead/exceed head yaw; calm pupil settles narrower than alert peaks |

### 1.2 `cat_looking_lotti.webm` (`00:00–00:52`, black-and-white cat curled in box bed)

| Timestamp | Observed behavior | Kinematic / perceptual takeaway |
|---|---|---|
| `00:00 -> 00:05` | Resting/distracted gaze down-left past cushion rim; head tucked low; blurred foreground cue enters bottom-right edge (`00:04`) | Resting state ignores camera; peripheral motion triggers orienting |
| `00:06 -> 00:08` | **Eyes dart right/camera first** as head lifts; ears snap forward; lands with **`~12–16°` head roll** (not squared vertical!) | **Eye-leads-head orienting + persistent curious head tilt** |
| `00:09 -> 00:16` | Quickly **loses interest** (`00:10–00:11`), looks away left, dips chin near front paw (`00:14–00:15`), lifts slightly (`00:16`) | Attention decays in `~2–4 s`; neck+head+eyes alone carry rich mental life |
| `00:17 -> 00:25` | Holds lens (`00:17–00:22`, steady `~8–10°` roll), then **actively looks away down-left** (`00:24–00:25`) | Social eye-contact ceiling followed by deliberate gaze aversion |
| `00:26 -> 00:31` | Re-acquires lens (`00:27–00:29`, `~10–14°` roll), drops down-left (`00:30–00:31`) | Asymmetric head roll persists naturally across re-checks |
| `00:32 -> 00:36` | **High-alert freeze:** neck extends sharply upward, both ears bolt straight vertical forward, eyes open wide/round with enlarged pupils, whiskers forward; **entire body+head freeze dead-still `~4 s` (`00:32–00:35`)** | Missing **neck-extension vigilance channel** in our rig/arbiter |
| `00:36 -> 00:41` | De-escalates: drops head back down-left (`00:37–00:39`), ears relax outward, re-checks right (`00:41`) | Smooth relaxation back to tucked rest |
| `00:42 -> 00:47` | Second high-alert snap UP-RIGHT (`00:42–00:43`); **tracks right at `00:45–00:46` with eyes leading ahead of head** | Confirms eye-leads-head offset on horizontal tracking |
| `00:48 -> 00:52` | Releases posture (`00:48–00:49`, chin drops, one ear relaxes independently), settles on calm camera look (`00:50–00:52`) | Unilateral ear decoupling during post-alert cooldown |

### 1.3 `cat_blinking.webm` (`00:00–00:24`, macro frontal/3/4 tabby, bright daylight slits)

| Timestamp | Observed behavior | Kinematic / perceptual takeaway |
|---|---|---|
| `00:00 -> 00:02` | Alert wary stare at lens, narrow slit pupils, **flattened lateral airplane ears (`35–45°`)**; begins **slow heavy downward head dip (`3–5°`)** as upper lid descends AND **lower lid rises** | Ears (wary) and slow blink (appeasing/calming) operate **independently**! |
| `00:03` | Peak full closure: angled almond **V-seam** (inner canthus lower than outer canthus), soft cheek/whisker-pad lift | Never a flat horizontal bar; needs lower-lid rise + cheek squint |
| `00:04 -> 00:08` | **Asymmetric slow reopen:** opens to only `~0.50–0.60` at `00:04`, lingers hooded `~0.65–0.70` (`00:05–00:06`), lifts to `~0.85` (`00:07–00:08`) | **Reopen is 2–3× slower than close** and pauses half-open (contradicts `biomechanics.rs:994-1004`!) |
| `00:09 -> 00:14` | Crisp stare (`00:09`), then **follow-up half-blink** (`00:10–00:11`, dips to `~0.55–0.65`, never closes fully!), lifts smoothly (`00:12–00:14`) | Slow blinks naturally trigger soft follow-up half-blinks |
| `00:15 -> 00:16` | Tiny micro-shift + barely perceptible lid softening while holding lens | Keeps face alive without turret wagging |
| `00:17 -> 00:18` | **Ballistic gaze shift `~15–20°` to cat's right (viewer-left):** eyes dart FIRST (corneal bulge clearly sweeps beyond inner corner), then head trails to catch up | Clear **eye-leads-head latency**; corneal dome parallax vital at 3/4 angles |
| `00:18 -> 00:24` | Holds off-axis lock `~6 s` with airplane ears frozen flat; subtle upper-lid droop on tiny downward eye pitch (`00:21`), re-widens (`00:23–00:24`) | Long steady off-axis fixation + lid-pitch coupling even during wariness |

---

## Part 2 — Exact Rig & GLB Geometry Measurements

Measured directly from `cat_v3_studio_web.glb` (glTF Y-up: `+X` = cat left, `+Y` = up, `+Z` = forward nose) and cross-checked with `v3_landmarks.json` + `03_morphs_rig_and_breed_gaits.py:454-485`:

| Metric | Value | Source | Engineering impact |
|---|---|---|---|
| **Interpupillary distance (IPD)** | **`53.22 mm`** (`half_ipd = 26.61 mm`) | `v3_landmarks.json:2-10` | Exact vergence baseline (scale by `curScale.x * curHeadScale`) |
| **Eyeball / Cornea L diameter** | `22.01 × 22.00 × 22.64 mm` (`r ≈ 11.0 mm`, `+0.64 mm` dome) | GLB `CatEye_Cornea_L` bbox | `Eye_L` center `(0.02660, 0.35365, 0.23470)` |
| **Iris L diameter** | `21.18 × 21.17 mm` (`r ≈ 10.59 mm`) | GLB `CatEye_Iris_L` bbox | Rigidly bound to `Eye_L` (`03_morphs...:548`) |
| **EyeRim L aperture** | **`20.60 mm` wide × `15.60 mm` high** | GLB `Cat_EyeRim_L` bbox | Bound to `Head` (`03_morphs...:551`), NOT `Eye_L` (safe when rotating) |
| **Eyelid L flap size** | **`17.73 mm` wide × `3.89 mm` tall** | GLB `Cat_Eyelid_L` bbox | **`2.87 mm` narrower than EyeRim** → side gaps during blink; no lower lid |
| **Head pivot offset** | `22 mm` behind `eye_mid`, `4 mm` below | `03_morphs...:454` | Rotating `Head` moves eyes laterally/vertically → requires VOR compensation! |
| **Bone local axis rule** | `+Z` up, `+Y` fwd, `+X` right (`+rot.z` = yaw LEFT, `+rot.x` = pitch UP, `rot.y` = roll) | `03_morphs...:457-458,911-913` | Verified against `build_v3_studio_card.py:1654-1687` |

### Critical Hidden Landmine: Breed Morph Eye-Pivot Shift
`03_morphs_rig_and_breed_gaits.py:263-273,386-404` rigidly shifts **eye/cornea/rim/lid mesh vertices** per shape key **without shifting `Eye_L`, `Eye_R`, `Eyelid_L`, or `Eyelid_R` bone rest pivots**:

| Morph Target | Left-Eye Delta `(x, y, z)` Blender (`m`) | Euclidean Shift | Uniform Eye Scale | Eyeball Swing Error at `25°` Yaw |
|---|---|---|---|---|
| `Morph_CobbyBSH` | `(+0.0008, +0.0010, +0.0004)` | `1.34 mm` | `1.045` | `0.57 mm` |
| `Morph_DollPersian` | `(+0.0012, +0.0022, +0.0002)` | `2.51 mm` | `1.065` | `1.06 mm` |
| **`Morph_RegalRagdoll`** | **`(+0.0004, -0.0045, +0.0020)`** | **`4.94 mm`** | `1.035` | **`2.09 mm` (pops out of rim!)** |
| `Morph_SleekTabby` | `(-0.0006, -0.0012, +0.0005)` | `1.43 mm` | `0.990` | `0.60 mm` |

**Mandatory fix before rotating `Eye_L/R`:** Translate `Eye_L/R` and `Eyelid_L/R` local rest origins by `∑ w[i] * dl[i]` (mirroring X for Right, converted Blender `(x,y,z) → glTF (x,z,-y)`) every time morph weights change.

---

## Part 3 — Code-Cited Defect Inventory

| # | Defect | Exact code citation | Why it feels robotic / dead |
|---|---|---|---|
| **D1** | **Frozen eyeballs (`Eye_L`/`Eye_R` never rotated)** | `03_morphs_rig_and_breed_gaits.py:481-482,548-549` binds iris+cornea to `Eye_L/R`, but zero clip keyframes touch them; `rg Eye_L\|Eye_R` in `build_v3_studio_card.py` returns **0 hits**; `skeleton.rs:70-138` has zero procedural bone overrides | Eyes stay glued dead-ahead inside the skull like taxidermy marbles — no darting, no eye-first shifts, no vergence, no VOR |
| **D2** | **Endless sinusoidal head turret in clips** | `03_morphs_rig_and_breed_gaits.py:894-896` (`look_yaw = -38.0 * sin(t) - 6.0 * sin(3t)`, `look_tilt = 7.5 * sin(t+0.5)`); `835-837` (walk scan); `1008` (`Happy_Purr` `11° cos(t)`); `1035` (`Sit_Loaf` `10° cos(t)`); `938-940` (`Turn_Step` freezes head `0°`) | Predictable looping metronome regardless of room events; contradicts real discrete holds (`finchen @ 00:05-00:06, 00:33-00:36`) |
| **D3** | **Screen-space `mouseNdcX` gaze frame bug & weak cap** | `build_v3_studio_card.py:1674-1675`: `mouseNdcX * 0.24` clamped `±0.30`, split `0.44` Head + `0.30` Neck2 = **`±10°` max**; no 3D raycast / head-relative azimuth; no `Happy_Purr` guard on line `1679` (collides with `pose_purr`) | Breaks completely when orbited to side/back; stares dimly in screen space instead of tracking a 3D point; collides with nuzzle |
| **D4** | **Additive double-blink socket clipping bug** | `03_morphs_rig_and_breed_gaits.py:916-917` (`-68°`), `981-982` (`-36°..-46°`), `1011-1012` (`-74°`), `1038-1039` (`-10°..-68°`), `1068-1069` (`-62°..-74°`); `build_v3_studio_card.py:1698-1700` **adds** `-Math.sin(blinkPhase * PI) * 1.18` (`-68°`) | Eyelids slam to **`-136°` (`-2.37 rad`)**, piercing straight through the socket whenever procedural blink overlaps clip blink/nap/purr/eat |
| **D5** | **Symmetric blink + missing lid lag + missing gaze-shift blink** | `build_v3_studio_card.py:1690-1696` (single `0.20s` sine, `slowBlinkDur` hardcoded to `0.20` on line `1695` — variable name lies!); `biomechanics.rs:410` (symmetric `sin(π·p)`); `994-1004` (`slow_blink_closure` spends `25%` closing, `45%` held shut, only `30%` reopening — **backwards vs `cat_blinking @ 00:01-00:08`**) | Snappy robot shutter; misses upper-lid droop on down-gaze (`finchen @ 00:09-00:10, 00:39-00:41`), misses slow lingering reopen + follow-up half-blink, misses blink-on-large-shift |
| **D6** | **Phantom `(0.5, 0.5)` pointer stalking bug** | `game.rs:159` and `build_v3_studio_card.py:915` reset pointer to **`(0.5, 0.5)`** when stopping petting; `biomechanics.rs:444-447` checks `pointer_x > 0.001 \|\| pointer_y > 0.001`, which evaluates **`true`** at `(0.5, 0.5)`! Within `pointer_dist < 0.38` (`line 461`, e.g., resting cat at `(0.48, 0.70)` has `dist = 0.15`), cat **permanently locks onto the invisible center pixel** | Ghost-staring even when user hasn't moved mouse! |
| **D7** | **No attention priority, habituation, IOR, eye-leads-head, vergence, roll, or neck extension** | `biomechanics.rs:424-478` has only 1 smoothed `(gaze_x, gaze_y)` pair in 2D `[0,1]` (`SensoryInput`, `types.rs:773-783` lacks 3D depth/position, sound events, camera pos, motion-onset). `saccade_x/y` (`436-438`) is random `±0.03/±0.02` jitter, NOT target acquisition. `ambient_gaze_target` (`1006-1022`) hardcodes static constants `(0.18, 0.28)` | No glance→assess→lose-interest→look-away; no `40–80 ms` eye-before-head delay; no vergence; no `10–18°` curious head roll (`build_v3_studio_card.py` never writes `Head.rotation.y`); no vigilance neck extension (`lotti @ 00:32-00:35`) |
| **D8** | **Desktop pipeline drops all micro-expression channels** | `game.rs:371-377` reads only `(snap.cat.anchor, snap.cat.posture)`; `main.rs:290-300` `CursorMoved` never updates `sim.set_pointer`; `game.rs:200-201` calls `slow_blink`/`set_pointer` ONLY inside `pet_cat()`; `skeleton.rs:70-138` only blends clips; `assets.rs:262-277` lacks `CatPartKind::EyeRim`; `renderer.rs:467-495` + `cat.wgsl:15-19,167-171` have zero pupil/lid shader uniforms | Desktop 3D cat cannot blink procedurally, dilate pupils, track cursor, swivel ears, or shift gaze at all |
| **D9** | **Baked static pupil + glowing iris shader** | `build_v3_studio_card.py:1329-1341` uses static `iris_*.png` with **`emissiveIntensity: 0.20`** (washes out upper brow shadow & locks pupil aperture); `cat.wgsl:167-171` uses flat `0.62 + 0.58 * n_dot_l` | Zero light/play/fear/curiosity pupil response even though `biomechanics.rs:311-346` already computes `pupil_dilation`! |
| **D10** | **Pupil dynamics miss orienting pulse, near triad, hippus & lux asymmetry** | `biomechanics.rs:311-346`: uses `omega = 9.5` (dilate) / `7.0` (constrict); zero phasic novelty pulse on target jump; zero trust/affection mild dilation; zero near-vergence miosis; zero physiological hippus; doesn't separate fast light constriction vs. slow dark adaptation | Even once wired to shader, pupils won't visibly flare on sudden upward curiosity (`finchen @ 00:05, 00:32`) or startle (`lotti @ 00:32`), and dim adaptation snaps too fast |

---

## Part 4 — Target Architecture: Attention & Gaze Target Arbiter

### 4.1 Ownership Contract (Stop Clip vs. Procedural Fighting)

1. **Base clips (`Idle_Breathe`, `Sit_Base`, `Walk_*`, `Turn_Step`, `Flop_Melt`, `Eat_Drink`, `Happy_Purr`)** provide torso, legs, spine, and breathing **only**. Remove `±38°` sweeps from `Idle_LookAround` and **strip or ignore baked `Eyelid_L/R` keyframes** at runtime.
2. **Arbiter owns EXCLUSIVELY** (absolute override or bounded delta on neutral rest tracks, applied **after** `mixer.update()` / `sample_clip()` and **before** world-matrix skinning):
   - `Eye_L`, `Eye_R` (rotation + morph-pivot translation!)
   - `Eyelid_L`, `Eyelid_R` (rotation — **replace, NEVER `+=`!**)
   - `Neck1`, `Neck2`, `Head` (rotation yaw/pitch/roll + vigilance neck-pitch offset; blended cleanly by `pose_gaze_authority ∈ [0, 1]`, e.g., `0.0` deep sleep, `0.25` Eat/Drink/Groom/Purr, `1.0` Idle/Sit/Walk/Turn)
   - `pupil_dilation` (`0.08..0.96` scalar fed to iris SDF shader in both Three.js and `cat.wgsl`)
   - Handoff output `(acoustic_dir_local, alertness, visual_confirmed)` to Ear/Tail emotional module (`09_ears_tail_emotional_language_audit.md`) — **never competes with `Ear_L/R` directly**.

### 4.2 3D Sensory Input Contract (Replace 2D-Only `SensoryInput`)

Extend `cat_core::types::SensoryInput` (keep existing 2D fields for 2D save/WASM backward compatibility via optional/derived bridge, and add `WorldAttentionInputs` for 3D runtimes):

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum GazeSlotKind {
    ThreatStartle,     // Loud sound, sudden cursor lunge < 0.35 m toward face, overstim >= 4
    ActiveToy,         // Moving prey/yarn ball
    PettingHand,       // Active touch contact (high trust = squint; overstim = avert)
    MotionTransient,   // Rapid pointer delta, prop spawned (bowl), camera snap
    FoodWaterBowl,     // Active bowl approach / inspect / sniff
    PlayerCamera,      // Social check-in with viewer (subject to eye-contact ceiling!)
    AcousticProbe,     // Unseen room sound cue (ears first, optional head check)
    AmbientPoi,        // Room anchors: window, sunbeam patch, floor corner, dust mote
    SelfGroomTarget,   // Wrist/flank during grooming
    RestNeutral,       // Forward-down unfocused gaze
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct AttentionCandidate {
    pub kind: GazeSlotKind,
    pub world_pos: [f32; 3],   // Y-up meters in world space
    pub velocity_mps: f32,     // Speed of candidate (motion gain!)
    pub base_priority: f32,    // 0.0..1.0 static tier weight
    pub valid: bool,           // Explicit presence flag! Kills (0.5, 0.5) phantom bug!
}
```

**Explicit presence invariant:** `cursor_valid: bool` becomes `false` whenever the cursor stops moving outside the window or petting ends — **never** infer presence from `pointer_x > 0.001` (`biomechanics.rs:446`).

### 4.3 Salience, Habituation, Inhibition of Return (IOR) & Interest Cycle

Every tick, compute each valid candidate's effective salience `S_i`:

```text
novelty_i   = 1.0 - habituation[i]                          // 0.0 = bored, 1.0 = brand new
motion_i    = 1.0 + clamp(vel_i / 0.80, 0.0, 1.40)          // movement steals attention!
fov_i       = 0.45 + 0.55 * smoothstep(-0.35, 0.65, cos_az) // frontal FOV outranks rear (rear starts as AcousticProbe!)
drive_mod_i = boost(hunger->Bowl, predatory->Toy, trust->PlayerCamera, arousal->Threat/Motion)
ior_i       = 1.0 - 0.55 * ior_cool[i]                      // just-visited spots suppressed 6–14 s

S_i = base_priority[i] * novelty_i * motion_i * fov_i * drive_mod_i * ior_i
```

| Slot Kind | `base_priority` | Habituation `τ_hab` (s) | Dwell Hold Range (s) | Wake Trigger / Reset |
|---|---:|---:|---:|---|
| `ThreatStartle` | `1.00` | `8.0` | `2.0–4.5` (freeze!) | Any lunge / overstim `>= 4` |
| `ActiveToy` | `0.86` | `9.0` | `1.5–4.0` | `vel > 0.04 m/s` or `Δpos > 0.05 m` |
| `PettingHand` | `0.78` | `6.0` | `2.0–5.0` | Active contact (overstim `>= 2` flips to avert!) |
| `MotionTransient` | `0.72` | `2.4` | `0.9–2.2` | Cursor `speed > 0.25 m/s` or `Δpos > 0.08 m` |
| `FoodWaterBowl` | `0.70` | `4.5` | `1.5–3.5` | Bowl placed / hungry |
| `PlayerCamera` | `0.48` | `4.2` | `lerp(1.5, 4.8, trust)` | Camera orbit / high trust greeting |
| `AcousticProbe` | `0.44` | `2.8` | `0.8–2.0` | Off-axis sound timer (every `8–22 s`) |
| `AmbientPoi` | `0.26` | `3.5` | `1.2–3.8` | Random room point (sunbeam, rug edge, paw, high corner) |
| `RestNeutral` | `0.10` | `∞` | `2.5–6.0` | Always available fallback |

**Switching & Attention State Machine (`Glance → Assess → Lose Interest → Look Away`):**
- **Hysteresis:** Challenger replaces current slot only if `S_chal > S_cur + 0.14` (or `ThreatStartle`, or current `dwell_remaining <= 0`). Prevents jittering between cursor and toy.
- **Habituation update:** While locked on static slot `k` (`vel < 0.03 m/s` and `Δpos < 0.03 m`), `habituation[k] += dt / τ_hab[k]`, clamped `[0, 0.92]`. Any non-locked slot recovers `habituation[j] -= dt / 14.0`. When `Δpos > 0.08 m` or `vel > 0.30 m/s`, `habituation[k] *= 0.25` (re-ignites curiosity!).
- **Lose-interest / Look-Away:** When `habituation[k] > 0.72` (or `PlayerCamera` exceeds social eye-contact ceiling `t_max = lerp(2.0, 5.5, trust)` — `0.8 s` if wary/overstim):
  1. Set `ior_cool[k] = 1.0` (decays linearly over `10 s`).
  2. If high trust (`>= 0.55`) & valence (`>= 0.25`) & `k == PlayerCamera`: **35% chance to emit a `SlowBlink`** instead of looking away!
  3. Otherwise force a **deliberate gaze-aversion offset** (`14–28°` lateral or `10–18°` downward toward floor/paws) and enter `AmbientPoi` or `RestNeutral`.
- **Rear-hemisphere rule:** If target azimuth `|ψ| > 110°`, **ears swivel FIRST** for `180–350 ms` (`AcousticProbe`), and head/eyes turn only if `S_i > 0.50`.
- **Microsaccades during holds:** While locked on a stationary point, **zero smooth sine drift**. Every `0.9–2.6 s` (Poisson-like), inject a crisp tiny `0.6–1.8°` angular impulse (`eye_only`, `ω = 55 rad/s`) that settles immediately back near target (or slightly inspects edges of bowl/hand/face).

### 4.4 Hierarchical Eye-Leads-Head Kinematics + VOR + Delay Ring Buffer

#### Step A: Morph-Aware Eye Pivot Update (Kills Ragdoll Pop-Out!)
Before computing gaze rays, translate local origins of `Eye_L`, `Eye_R`, `Eyelid_L`, and `Eyelid_R`:
```text
delta_L_blender = sum_{m=0..3} morph_w[m] * EYE_DELTA_L[m]
// Blender (x, y, z) -> glTF (x, z, -y); mirror X for Right eye:
eye_L_local = rest_eye_L + vec3( delta_L_blender.x,  delta_L_blender.z, -delta_L_blender.y)
eye_R_local = rest_eye_R + vec3(-delta_L_blender.x,  delta_L_blender.z, -delta_L_blender.y)
```

#### Step B: World Target → Head-Chain Neutral Azimuth / Elevation
Transform `world_target` into the **pre-gaze neutral `Head` frame** (`chest_world * rest_neck_head_offset`, so VOR never creates feedback oscillation!):
- Total desired `ψ_total = clamp(atan2(local.x, local.z), -78°, +78°)` (yaw, `+` = cat's left)
- Total desired `θ_total = clamp(atan2(local.y, hypot(local.x, local.z)), -38°, +32°)` (pitch, `+` = up)

#### Step C: Anatomical Split + Eye-Leads-Head Delay Pipeline
Use a tiny fixed-length ring buffer (e.g., `16` samples at `10 ms` stride = `160 ms` history of `(ψ_total, θ_total)`) so **exact latency** is framerate-independent:

| Joint Layer | Delay `τ_lag` | Share (Small `≤12°` / Med `12–45°` / Large `>45°`) | Hard Clamp (Yaw / Pitch / Roll) | `DampedSpring` `ω` (Calm / Alert / Drowsy) |
|---|---:|---|---|---|
| **`Eye_L`, `Eye_R`** (world-locked via VOR!) | **`0 ms`** | `85–100%` instantaneous! (residual `target - actual_head_world`) | Yaw `±22°`, Pitch `[-18°, +15°]` | **`48.0`** / `60.0` / `28.0` rad/s |
| **`Head`** | **`45–65 ms`** | `15%` / `45%` / `42%` | Yaw `±34°`, Pitch `[-20°, +22°]`, Roll `±18°` | **`13.0`** / `18.5` / `6.5` rad/s |
| **`Neck2`** | **`60–80 ms`** | `0%` / `30%` / `32%` | Yaw `±26°`, Pitch `[-18°, +18°]` | **`10.0`** / `14.5` / `5.5` rad/s |
| **`Neck1`** | **`80–105 ms`** | `0%` / `20%` / `26%` | Yaw `±18°`, Pitch `[-16°, +14°]` | **`7.5`** / `11.0` / `4.5` rad/s |
| **`Chest`** (additive yaw only if `|ψ|>35°`) | `100–130 ms` | `0%` / `0%` / `8–12%` | Yaw `±10°` | `5.5` / `8.0` / `3.5` rad/s |

**Critical VOR step (runs AFTER advancing `Neck1`, `Neck2`, `Head` springs):**
Compute exact current **world-space** eyeball-midpoint forward vector after applying `Neck1/Neck2/Head` rotations (`head_world_q`). Transform `world_target` into `head_world_q.inverse()` to compute exact **residual eyeball rotation** for `Eye_L` and `Eye_R`.
- Result: At `t = 0–50 ms` after a target jump, eyes **snap immediately** at `~400–550°/s` while the head is still parked (`40–80 ms` lead!). As `Head`/`Neck2`/`Neck1` swing toward the target over `100–320 ms`, eyes automatically **counter-rotate via VOR** so the gaze ray stays welded to the exact 3D point — zero overshoot, zero rubbery wobble, even during `Walk_*` bobbing!

#### Step D: Exact Binocular Vergence Math (`IPD = 53.22 mm`)
Compute each eye's exact world position `eye_L_w`, `eye_R_w` and transform `world_target` into **each eye's own `head_world_q.inverse()` frame**:

```text
ipd_eff = 0.053217 * curScale.x * curHeadScale     // ~53.2–57.5 mm across breeds
d_raw   = length(world_target - eye_mid_w)
d_eff   = max(d_raw, 0.18)                         // near-point accommodation floor (prevents cross-eye!)
half_ipd = 0.5 * ipd_eff

// Per-eye vergence convergence offset (inward yaw toward nose midline):
// Positive vergence rotates Eye_L RIGHT (-yaw) and Eye_R LEFT (+yaw)!
vergence_each = clamp(atan2(half_ipd, d_eff), 0.0, radians(9.5))

// Exact per-eye aim angles from head-local vector (v_eye = head_world_q^-1 * (tgt_eff - eye_pos_w)):
yaw_L   = clamp(atan2(v_L.x, v_L.z) , -22°, +22°)
pitch_L = clamp(atan2(v_L.y, hypot(v_L.x, v_L.z)), -18°, +15°)
yaw_R   = clamp(atan2(v_R.x, v_R.z) , -22°, +22°)
pitch_R = clamp(atan2(v_R.y, hypot(v_R.x, v_R.z)), -18°, +15°)
// Note: Enforce nose-bridge guard (yaw_L <= yaw_R + 0.0) so eyes never diverge outward!
```

Numerical verification table (`ipd_eff = 53.22 mm`, straight-ahead target):

| Target Distance `d` | Context | Per-Eye Convergence `atan(half_ipd / d)` | Total Convergence |
|---:|---|---:|---:|
| `0.15 m` (clamped to `0.18 m`) | Finger/nose-boop proximity | `8.41°` (raw `10.06°`, clamped!) | `16.82°` |
| `0.23 m` | Food/water bowl sniff standoff (`build_v3...:976`) | `6.60°` | `13.20°` |
| `0.38 m` | `Head Macro` camera (`build_v3...:789`) | `4.01°` | `8.01°` |
| `0.46 m` | `FaceCloseUp` camera (`game.rs:263`) | `3.31°` | `6.62°` |
| `0.72 m` | Active yarn toy orbit (`build_v3...:1573`) | `2.12°` | `4.23°` |
| `1.04 m` | `HeroThreeQuarter` (`game.rs:257`) | `1.47°` | `2.93°` |
| `2.05 m` | `FullRoom` (`game.rs:270`) | `0.74°` | `1.49°` |

*(Close-range bonus: if `d_raw < 0.22 m` and target is `MotionTransient` or `PlayerCamera`, bias head slightly back via `Neck1` pitch `-5°` or trigger a `StartleWink` if approaching rapidly!)*

#### Step E: Head Language — Curious Roll (`10–18°`) & Vigilance Neck Extension
- **Curious Head Roll (`Head.rotation.y`, `ω = 6.5 rad/s`):**
  Triggered ONLY when assessing an **ambiguous/novel** stimulus (`MotionTransient`, `AcousticProbe`, `ActiveToy` pause, or elevated `PlayerCamera` where `|θ_total| > 8°` and `habituation < 0.45`):
  ```text
  roll_target = sign_bias * lerp(10°, 18°, novelty * curiosity_factor)  // sign prefers target side or alternates per event
  ```
  Softly decays back toward `0°` (`τ ≈ 2.2 s`) once habituated or during walking/eating/sleep (`cat_looking_lotti @ 00:08, 00:18-00:22, 00:27-00:29`; milder `5–9°` in `cat_looking_finchen @ 00:05-00:06`).
- **Vigilance Neck Extension (`lotti @ 00:32-00:35, 00:43-00:46`):**
  - `ThreatStartle` / high-alert acoustic lock: add `Neck1.pitch += +10°`, `Neck2.pitch += +6°`, `Head.pitch -= 6°` (lifts head high while keeping eyes level on horizon — iconic meerkat-lite feline alert tower!), suspend ambient sway for `1.8–4.0 s`.
  - Low wary/rest (`lotti @ 00:00-00:04, 00:37-00:40`): `Neck1.pitch -= 7°`, `Neck2.pitch -= 4°`, chin tucks subtly down.
  - `SlowBlink` (`cat_blinking @ 00:02-00:03`): add `Head.pitch -= 4.0° * closure` (gentle affectionate dip!).

### 4.5 Unified Blink & Lid-Lag Controller (Replaces Clip Blinks & `appliedBlink +=`)

1. **Five explicit modes:**
   - `ReflexBlink`: `160–220 ms`, inter-blink `4.0–9.0 s` (`× 0.20` rate while stalking). Fast close (`0..32%`), brief seal (`32..48%`), smooth reopen (`48..100%`).
   - **`GazeShiftBlink`:** On any new target jump or saccade with angular delta `Δγ = hypot(Δψ, Δθ) > 22°` and cooldown `>= 0.70 s`, fire a `170–230 ms` blink with probability:
     ```text
     p_blink = clamp((Δγ_deg - 22.0) / 28.0, 0.0, 0.72)   // 0% at 22°, 36% at 36°, 72% at 50°+
     ```
     Trigger at `t = 0..20 ms` into the saccade so the lid closes across the fast head swing (masks retinal smear, mimics real feline gaze resets!).
   - **`SlowBlink` (corrected to match `cat_blinking @ 00:01-00:08`!):** Duration `1.8–2.4 s`:
     - `0.00–0.22`: smooth ease-in close + `Head.pitch -4°` dip
     - `0.22–0.44`: full soft seal (`0.02–0.05`) + lower-lid rise (`0.22`)
     - `0.44–1.00`: **slow lingering reopen** easing to `0.58` by `0.72`, then gradually lifting to `resting_open` by `1.00`!
     - `30%` probability to schedule a follow-up **`HalfBlink`** (`1.0–1.3 s`, min aperture `0.58`) `1.0–2.0 s` later (`cat_blinking @ 00:10-00:11`).
   - `StartleWink`: rapid `110 ms` close-open flinch if `ThreatStartle` distance `< 0.30 m` approaches at `> 0.6 m/s`.
   - `RemFlutter`: `0.04..0.16` flutter during `SleepStage::DeepRem` (existing `biomechanics.rs:352-359` preserved).
2. **Upper-lid pitch coupling (lid-lag, `cat_looking_finchen @ 00:09-00:10, 00:39-00:41`):**
   ```text
   // Note: eye_pitch_rad > 0 is UP, < 0 is DOWN
   lid_pitch_mult = clamp(1.0 + eye_pitch_rad * 0.72, 0.65, 1.08)
   resting_open_eff = resting_eyelid_aperture(input) * lid_pitch_mult
   ```
   *(Check: looking down `-18° = -0.314 rad` gives `mult = 0.77` → upper lid drapes naturally ~23–35% lower over upper iris; looking up `+12°` opens to `1.08` wide alert almond!)*
3. **Absolute lid write + geometry note:** Set `Eyelid_L/R.rotation.x = -(1.0 - lid_open_final) * 1.18` (absolute replace, NEVER `+=`). During v4 mesh work, widen `Cat_Eyelid_L/R` azimuth from `±82°` to `±98°` (`≥ 21.5 mm`) and add a subtle lower-lid rise strip/morph (`0..0.22`) shaped into an angled almond **V-seam** (inner canthus lower than outer canthus, `cat_blinking @ 00:03`).

### 4.6 Coupled Pupil Dilation Engine (Simulation + Shader Wiring)

Upgrade `biomechanics.rs:311-346` with 5 biologically distinct terms:

```text
optical_base = 0.92 - 0.82 * ambient_lux.powf(1.25)        // bright sun ~0.12 slit, dim ~0.90 round
tonic_affect = sympathetic_arousal * 0.90                  // play/stalk/zoomies/fear/overstim>=2
             + trust_social_lift                           // +0.08..+0.14 when PlayerCamera locked & trust>0.5
phasic_pulse = orient_pulse                                // +0.16..+0.32 spike on Δγ>15°, ThreatStartle, MotionTransient (decays exp(-dt/2.2))
near_miosis  = -0.07 * smoothstep(0.45, 0.18, d_raw)       // subtle near-triad constriction < 0.45 m
hippus       = 0.015 * sin(t * 2π * 0.43) + 0.008 * sin(t * 2π * 0.71 + 1.3)

target_raw = lerp(optical_base, 0.94, clamp(tonic_affect, 0, 1)) + phasic_pulse + near_miosis + hippus
target     = clamp(target_raw, 0.08, 0.96)                 // asleep caps at 0.72 * optical_base

// Asymmetric autonomic dynamics (fixes biomechanics.rs:340-344!):
omega = if phasic_pulse > 0.05 && target > pos { 12.0 }    // fast sympathetic spike (~0.25s!)
        else if target < pos                    {  9.0 }    // brisk pupillary light constriction
        else                                    {  2.2 };   // slow passive dark adaptation!
```

**Shader wiring contract (Mandatory to make pupils ACTUALLY move in 3D!):**
- Replace baked-pupil `iris_*.png` (`build_v3_studio_card.py:1329-1341`) with pupil-free radial iris stroma texture + **procedural vertical-almond SDF pupil mask** driven by `uPupilDilation` (`0.08` = razor vertical cat slit; `0.95` = nearly circular wide disk), and drop `emissiveIntensity` from **`0.20` → `0.02`** (preserves brow overhang shadow!).
- **Desktop (`cat-desktop`):** Add `eye_params: vec4<f32>` (`x = pupil_dilation`, `y = lid_open`, `z = lower_lid_rise`, `w = overstim_gloss`) to `CatModelUniform` in `renderer.rs:477-481` & `cat.wgsl:15-19`, and evaluate the identical pupil SDF inside `MODE_IRIS` (`cat.wgsl:167-171`). Also classify `eyelid_rim` / `eyerim` separately from `Body` in `assets.rs:262-277`.
- **Web (`build_v3_studio_card.py`):** Sync `uPupilDilation` from `wasm` snapshot (or JS mirror) every frame AND tie `TIMES` (`Studio Day / Golden Hour / Soft Studio`) to real `ambient_lux` (`0.88 / 0.50 / 0.14`) so changing lighting visibly narrows/dilates pupils live!

### 4.7 Desktop & Web Integration Checklist (Exact Touch Points)

1. **`crates/cat-core/src/attention.rs` (new module, pure deterministic Rust):** Implements `AttentionArbiter` + `GazeSlotKind` + delay ring buffer + vergence + `GazeShiftBlink` + `orient_pulse` using existing `DampedSpring` & `Rng64`.
2. **`crates/cat-core/src/biomechanics.rs`:**
   - Replace `step_gaze` (`424-478`) with `AttentionArbiter` output (keep 2D projection `gaze_x/y` for backward-compat 2D web renderer).
   - Fix `pointer_present` phantom `(0.5, 0.5)` bug (`444-447`) via explicit `pointer_valid` flag.
   - Fix `slow_blink_closure` (`994-1004`) to asymmetric slow reopen (`0..0.22` close, `0.22..0.44` hold, `0.44..1.0` lingering reopen).
   - Upgrade `step_pupil` (`311-346`) with `phasic_pulse`, `near_miosis`, `trust_social_lift`, `hippus`, and 3-speed `omega`.
   - Add `lid_pitch_mult` inside `resting_eyelid_aperture` (`945-968`).
3. **`crates/cat-desktop/src/main.rs` (`290-300`):** Raycast non-dragging `CursorMoved` onto a virtual attention plane (`~0.8 m` in front of cat or floor hit) to send live 3D pointer position + speed + `valid = true` to `GameWorld` (set `valid = false` on `CursorLeft`).
4. **`crates/cat-desktop/src/game.rs` (`371-416`) + `skeleton.rs` (`70-138`):** Read full `CatVisualSnapshot` + `AttentionPose`; pass `morph_weights` for eye-pivot shift; run post-clip procedural layer on `Eye_L/R`, `Eyelid_L/R`, `Neck1`, `Neck2`, `Head`, `Ear_L/R` before world-matrix multiply.
5. **`crates/cat-desktop/src/renderer.rs` + `shaders/cat.wgsl` + `assets.rs`:** Add `eye_params` uniform & Mode-`1.0` dynamic slit-to-round pupil SDF; separate `CatPartKind::EyeRim`.
6. **`build_v3_studio_card.py` (`1653-1701`):** Delete `mouseNdcX` screen-space hack and `appliedBlink += -1.18`; apply morph-aware eye-pivot delta; drive `Eye_L/R`, `Eyelid_L/R` (absolute), `Neck1/Neck2/Head` (yaw/pitch/roll + vigilance offset), and `uPupilDilation` directly from the WASM Arbiter (with full JS fallback mirror!).

---

## Part 5 — Objective Verification Matrix

| Test | Pass Criterion |
|---|---|
| **Eye-leads-head latency** | On `40°` instantaneous target jump, `|Δeye_yaw|` crosses `50%` of its initial snap by `t = 40 ms` while `|Δhead_yaw|` remains `< 15%` until `t ≥ 45 ms`; by `t = 350 ms`, head+neck absorb `~80–90%` and eyes return within `±8°` centered |
| **Binocular vergence** | Straight-ahead target at `0.38 m` yields `|yaw_L - (-4.01°)| < 0.3°` and `|yaw_R - (+4.01°)| < 0.3°`; target at `0.05 m` clamps cleanly to `≤ 9.5°` per eye (zero cross-eye) |
| **Morph-pivot safety (Ragdoll)** | Under `Morph_RegalRagdoll = 1.0` at `±22°` eye yaw, eyeball center translates `< 0.1 mm` relative to `Cat_EyeRim` (zero pop-out!) |
| **Gaze-evoked blink & zero double-blink** | `100` random `45°` jumps trigger `GazeShiftBlink` on `50–80%` of shifts (cooldown `≥ 0.7 s`); across all clips (`Idle`, `Sit`, `Purr`, `Eat`, `Flop`), `Eyelid_L/R.rotation.x` stays strictly in `[-1.22, +0.08] rad` |
| **Lid-pitch coupling** | Pitching gaze from `+12°` up to `-18°` down lowers `eyelid_open` by `20–35%` smoothly (`finchen @ 00:05 vs 00:10`) |
| **Habituation & look-away** | Static cursor held `0.5 m` ahead loses lock and triggers deliberate off-axis aversion (`≥ 14°`) or slow-blink within `5–10 s`; moving cursor `> 0.10 m` snaps attention back within `60 ms` |
| **Phantom `(0.5, 0.5)` regression** | After `stop_petting_pointer()`, resting cat at `(0.48, 0.70)` does NOT lock onto `(0.5, 0.5)` |
| **Pupil coupling** | Bright day (`lux = 0.90`) calm slit `0.10–0.20`; sudden `MotionTransient` pulses pupil `+0.18..+0.30` within `250 ms` and decays over `~2–4 s`; Soft Studio night (`lux = 0.14`) widens to `0.78–0.92` |
| **Side/rear orbit consistency** | Orbit camera `90°` and `180°` around cat; moving cursor across a floor point causes cat's eyes+head to track the **3D world point**, never inverting left/right |
