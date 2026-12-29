# 19. Animation Blend-Tree, Layered Pose Graph & IK Architecture Audit

> **Scope:** Read-only forensic audit of `crates/cat-desktop/src/skeleton.rs`, `crates/cat-desktop/src/game.rs`, `crates/cat-desktop/src/assets.rs`, `crates/cat-core/src/biomechanics.rs`, `crates/cat-core/src/types.rs`, `build_v3_studio_card.py`, and exported GLB rigs (`cat_v2_desktop.glb`, `cat_v3_studio_web.glb`). No files in `<REPO_ROOT>` were edited.  
> **Evidence labels:** `HIGH` = directly verified in source lines or GLB binary inspection; `MED` = derived from standard Three.js/glTF/biomechanical invariants; `LOW` = requires runtime capture confirmation.

---

## 1. Executive Summary

Both runtimes—desktop Rust (`SkeletonPlayer` in `skeleton.rs`) and WebGL2 Three.js (`THREE.AnimationMixer` in `build_v3_studio_card.py`)—operate as **1-track flat clip mixers**. Meanwhile, `cat-core::biomechanics` already computes **19 continuous, critically-damped expressive signals** per frame (eyes, eyelids, blink mode, gaze, independent ears, ear flatten, whiskers, 4 tail signals, breathing phase/BPM, REM twitch, skin ripple, body tension, coat gloss, overstimulation stage, plus fur strokes and purr/solicitation weights). **0 of 19** reach the skeleton in either desktop Rust or Three.js.

Because every pose is produced by a single full-body clip crossfade, the cat **cannot simultaneously walk, look at a moving toy/cursor, swivel ears independently, breathe, blink, hold a mood-specific tail/spine silhouette, and keep paws planted on the floor**. Worse, ad-hoc post-mixer patches in Three.js introduce measurable **15.3° Euler cross-axis roll distortion**, **`-141.6°` eyelid inversion inside the skull**, **1-frame head snaps** across clip boundaries, **phase-resetting mid-walk**, and **non-uniform tail-scale shear**. Binary inspection of `cat_v3_studio_web.glb` also confirms a **diagonal-sequence walk (`BL → FR → BR → FL`)** rather than a feline lateral sequence (`BL → FL → BR → FR`), plus **`cat_v2_desktop.glb` vs `cat_v3_studio_web.glb` clip-name incompatibility**.

### Capability Matrix (`HIGH`)

| Capability | `cat-core` Output | Desktop Rust (`skeleton.rs` + `game.rs`) | Studio WebGL2 (`build_v3_studio_card.py`) | Target Shared Pose Graph |
|---|---|---|---|---|
| Simultaneous layered clips & masks | 10 `PostureState` × 13 `ActionClip` | **No** (2-slot flat clip fade) | **No** (1 active `AnimationAction` fade) | **Yes** (Base + Masked Action + Additive) |
| Interruptible transitions (no snap) | N/A | **No** (`previous_clip` dropped mid-fade) | **No** (`reset()` + `crossFadeTo` race) | **Yes** (Critically-damped Inertialization) |
| `biomechanics.rs` signals wired to rig | **19/19** emitted | **0/19** | **0/19** (uses fake 5 Hz JS/mouse hacks) | **19/19** (+ 3D gaze target upgrade) |
| Phase-matched gait blending | Intent/speed signals | **No** (resets `time = 0.0`, no phase) | **No** (`next.reset()` on breed swap/turn) | **Yes** (normalized `φ ∈ [0,1)` + sync markers) |
| Feline walk footfall sequence | N/A | `v2` single `Walk` clip | **Broken** (`BL→FR→BR→FL` diagonal) | Lateral `BL→FL→BR→FR` + turn L/R |
| World-space quaternion gaze & eye lead | 2D `[0,1]` gaze only | **None** | **Buggy** (Euler `+=`, 15.3° `Neck2` roll) | Swing-twist world-axis + eye saccade lead |
| Safe blink / eyelid control | `eyelid_open` + `BlinkMode` | **None** (baked only) | **Buggy** (`-141.6°` double-blink flip) | Absolute eyelid override + `BlinkMask` |
| Additive mood/posture modifiers | `valence`, `arousal`, `trust`, `body_tension`, `overstim_stage` | **None** | **None** | Continuous spine/tail/pelvis/ear offsets |
| Foot-lock IK & paw contact events | `FoleyKind::PawStep` enum | **None** (`pivot_min=0.68` moonwalk) | **None** (min speed `0.48×` skating) | Analytical 2-bone digitigrade IK + events |
| Per-frame allocations / complexity | Fixed/small | **9 `Vec` allocs/frame**, recursive FK | GC churn + Euler↔Quat callback thrash | **0 allocs** (Rust), flat typed arrays (JS) |

---

## 2. Forensic Audit of Current Limitations

### A. Single-Track Mutual Exclusivity & Collapsed State Space (`HIGH`)

1. **Desktop 2-slot flat mixer (`skeleton.rs:6-14`):** `SkeletonPlayer` stores only `current_clip`, `previous_clip`, `time`, `prev_time`, `blend_alpha`, `blend_duration`, and `speed_scale`. There are zero bone masks, zero additive layers, zero procedural pose nodes, and no intermediate `LocalPose` struct between `sample_clip` (`skeleton.rs:76`) and `compute_world_matrix` (`skeleton.rs:118`).
2. **State collapse in `game.rs`:**
   - `game.rs:371-377` extracts only `lamp_on`, `food_fill`, `water_fill`, `snap.cat.anchor`, and `snap.cat.posture` from `sim.snapshot()`. All 19 fields of `CatVisualSnapshot` (`types.rs:863-883`), all `DrivesSnapshot` mood fields (`types.rs:888-900`), and all `AudioSnapshot` events (`types.rs:922-930`) are silently dropped.
   - `game.rs:483-489` collapses 10 `PostureState` variants (`types.rs:259-271`) into 3 clips (`Flop_Melt`, `Sit_Loaf`, `Idle_Breathe`) and maps 0 of 13 `ActionClip` variants (`types.rs:393-408`).
3. **WebGL2 flat mixer & 5 Hz snapshot disconnect (`build_v3_studio_card.py`):**
   - Line `867` maintains a single `mixer`, `actions` map, and `currentAnim` string. Every clip in `cat_v3_studio_web.glb` exports **108 channels** (translation, rotation, and scale for all 36 joints), so switching actions replaces all 36 bones simultaneously.
   - Lines `1543-1558` poll `readSnap()` every **0.2 s (5 Hz)** solely for `audio.update(snap)` and 3 HUD bars; `snap.cat.*` is never read. Line `1648-1650` unconditionally forces `"Idle_LookAround"` when idle, ignoring `snap.cat.posture`.
   - When WebAssembly is blocked by CSP, `createCspSafeCatBrain` (`build_v3_studio_card.py:817-854`) returns a stub with zero biomechanics, zero `posture` enum parity (`"stand"` lowercase vs `"Stand"`), and fake `vocal_event: "Trill"` (not in `VocalKind`).
4. **Mutually exclusive live symptoms:** Because all 36 bones come from one clip:
   - `Turn_Step` freezes `Head`, `Ear_L`, `Ear_R`, `Eyelid_L`, and `Eyelid_R` to `0.0°` delta (2-keyframe `STEP` tracks, verified in GLB binary).
   - `Walk_Plush`, `Walk_Cobby`, and `Walk_Brisk` bake `Eyelid_L = 0.0°` (wide-open unblinking stare unless procedural blink runs) and limit `Head` to `1.7°–2.3°` bob.
   - `Eat_Drink` and `Flop_Melt` disable procedural gaze altogether (`build_v3_studio_card.py:1679`).
   - `Eye_L` and `Eye_R` have **zero animation** in either runtime—pupils never track targets or perform micro-saccades before head turns.

### B. Non-Interruptibility, Double-Fade Pops & Crossfade Races (`HIGH`)

1. **Mid-fade discard pop (`skeleton.rs:38-48`):** Calling `transition_to(C, fade)` while blending `A → B` (`blend_alpha = 0.35`) overwrites `previous_clip = Some(B)` and drops `A` instantaneously—snapping the skeleton by **65% of `(A − B)`** in a single frame.
2. **Stale `prev_time` speed mismatch (`skeleton.rs:54-55` + `game.rs:384,480,490`):** `prev_time` advances at raw `dt_secs`, ignoring the outgoing clip's `speed_scale`. Fading out of a `1.65×` brisk walk causes outgoing legs to hitch abruptly to `1.0×` during the 0.30 s fade.
3. **Linear fade velocity discontinuity (`skeleton.rs:93`):** Blending uses raw linear `a = self.blend_alpha` instead of smoothstep/cubic-Hermite or inertial decay, producing sharp acceleration jerks at `t = 0` and `t = blend_duration`.
4. **Three.js `crossFadeTo` warp/reset collision (`build_v3_studio_card.py:906-912, 1625-1628`):**
   - `playAnim` calls `next.reset().setEffectiveTimeScale(1).setEffectiveWeight(1).play()` and `prev.crossFadeTo(next, fade, true)` (`warp = true`).
   - Passing `warp = true` schedules a time-scale interpolant proportional to `prevDur / nextDur` (e.g., `Idle_LookAround` `6.0 s` → `Walk_Brisk` `1.0 s` warps speeds wildly across the fade). Line `1628` immediately calls `actions[wClip].setEffectiveTimeScale(ts)` *after* `crossFadeTo`, overriding the destination warp while leaving the outgoing clip warped.
   - `next.reset()` destroys phase continuity on every transition (including mid-walk breed switching at lines `1110-1112`).
5. **Timer-locked states & 1-frame head snap:** Both `game.rs` (`manual_pose_timer = 18.0`, `purr_timer = 3.2`, `eat_drink_timer = 5.5`) and `build_v3_studio_card.py` (`manualPoseTimer = 20.0`, `purrTimer = 3.4`, `eatDrinkTimer = 5.0`) use imperative countdown timers that block autonomous transitions and break interruptibility. Worse, entering `"Eat_Drink"` or `"Flop_Melt"` zeros `appliedHeadZ/X/NeckZ` at line `1658` and skips re-applying them at line `1679`, snapping the head/neck back to clip pose in **1 frame** (up to `25.8°` + `18.3°`!).

### C. Quaternion vs Euler Override Bugs, Double-Blink Inversion & Undo Hack (`HIGH`)

Direct inspection of `cat_v3_studio_web.glb` rest transforms reveals **non-world-aligned local joint axes**:

| Bone | Rest Quat `[x,y,z,w]` | World `+X` | World `+Y` (bone axis) | World `+Z` |
|---|---|---|---|---|
| `Root` | `[0, 0.707, 0.707, 0]` | `[-1, 0, 0]` | `[0, 0, 1]` | `[0, 1, 0]` |
| `Neck2` | `[0.084, 0, 0, 0.996]` | `[-1, 0, 0]` | `[0, 0.837, 0.547]` | `[0, 0.547, -0.837]` |
| `Head` | `[-0.476, 0, 0, 0.880]` | `[-1, 0, 0]` | `[0, 0, 1]` | `[0, 1, 0]` |
| `Ear_L` | `[-0.204, 0.747, 0.610, 0.166]` | `[0.862, -0.497, -0.101]` | `[0.507, 0.845, 0.172]` | `[0, -0.200, 0.980]` |
| `Eyelid_L` | `[0, 0, 0, 1]` | `[-1, 0, 0]` | `[0, 0, 1]` | `[0, 1, 0]` |
| `Tail1` | `[-0.075, 0.307, 0.922, 0.225]` | `[0.888, -0.312, 0.338]` | `[0.460, 0.602, -0.653]` | `[0, 0.735, 0.678]` |

Measured bugs caused by `build_v3_studio_card.py:1653-1701`:

1. **`Neck2` Euler `+=` produces 15.3° unintended head roll (`line 1686`):** Adding `appliedNeckZ = +0.32 rad` rotates around `Neck2`'s tilted local `+Z = [0, 0.547, -0.837]` (**56.8° off vertical**), not world `+Y = [0, 1, 0]`. Result: `Head +X` tilts to `y = +0.263` → **`+15.3°` sideways roll** when simply turning the neck to look sideways.
2. **`Head` intrinsic `'XYZ'` cross-coupling (`lines 1682-1683`):** At exact rest (`rx0 = -56.8°`), `Head +Z` happens to align with world `+Y`. The moment `Head` pitches down `+28.6°` (sniff/curiosity/idle/eat), adding `rz = +0.45 rad` rotates `Head +X` to **`+12.0°` unintended roll**. With combined `(neckZ=0.32, headZ=0.45, headX=-0.28)`, roll partially cancels to **`+6.4°`**—making tilt direction pitch-dependent and corkscrewed.
3. **Unguarded double-blink flips eyelids inside the skull (`lines 1697-1701`):** Procedural blink adds `appliedBlink = -1.18 rad (-67.6°)` with **zero clip guard**. Binary GLB inspection confirms 5 of 9 clips already bake closed/half-closed `Eyelid_L/R` angles:
   - `Idle_LookAround`: baked `rx = [-66.6°, 0.0°]` → combined **`-134.2°`**
   - `Happy_Purr`: baked `rx = [-68.7°, -12.7°]` → combined **`-136.3°`**
   - `Sit_Loaf`: baked `rx = [-68.0°, -10.0°]` → combined **`-135.6°`**
   - `Eat_Drink`: baked `rx = [-46.0°, -36.0°]` → combined **`-113.6°`**
   - `Flop_Melt` (sleeping!): baked `rx = [-74.0°, -62.0°]` → combined **`-141.6°`**
4. **Fragile undo-before-mixer hack & Euler↔Quat thrash (`lines 1653-1660`):** Three.js `AnimationMixer` writes `bone.quaternion`. Subtracting `appliedHeadZ/X`, `appliedNeckZ`, and `appliedBlink` via `bone.rotation` triggers `quaternion.setFromEuler` on undo, `rotation.setFromQuaternion` on mixer apply, and **two more `setFromEuler` calls** on re-apply—introducing gimbal-branch discontinuities across `crossFadeTo` or paused frames and collapsing completely if more procedural bones (ears, tail, spine, jaw, IK) are added.
5. **Non-uniform `Tail1` scale shear (`line 1664`):** `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` (up to `1.16` for Persian) propagates non-uniform scale down `Tail2..Tail6`. Whenever distal tail segments bend away from `Tail1`'s axis, inherited non-uniform scale **shears** the mesh. `Head.scale.setScalar` (`line 1663`) also fights the GLB's 36-bone scale tracks every frame and scales child eye/ear joints.

### D. Zero Phase-Matched Gait Blending, Diagonal Walk Bug & Skating (`HIGH`)

Binary FK inspection of `cat_v3_studio_web.glb` (20 bins across `[0, 1)`, stance threshold `y < 0.038 m`, `+Z` forward):

| Clip | Dur (s) | Stance Frac | `Paw_BL` TD | `Paw_FR` TD | `Paw_BR` TD | `Paw_FL` TD | Pelvis Y Δ |
|---|---|---|---|---|---|---|---|
| `Walk_Plush` | `1.400` | `0.68` | `0.00` | `0.25` | `0.50` | `0.75` | `5.5 mm` |
| `Walk_Cobby` | `1.267` | `0.68` | `0.00` | `0.25` | `0.50` | `0.75` | `8.3 mm` |
| `Walk_Brisk` | `1.000` | `0.62` | `0.00` | `0.25` | `0.50` | `0.75` | `9.4 mm` |
| `Turn_Step` | `0.800` | ~`0.70` | `0.25` | `0.50` | `0.75` | `0.00` | `5.2 mm` |

1. **Wrong footfall sequence (diagonal, not feline lateral):** All three walk clips execute **`BL(0.00) → FR(0.25) → BR(0.50) → FL(0.75)`** (hind followed by *contralateral* front—a primate diagonal sequence). Real domestic cats walk in **lateral sequence (`BL → FL → BR → FR`)** where the hind paw steps forward toward the ipsilateral front paw's track (`direct register`).
2. **`Turn_Step` is non-directional & phase-shifted +0.25:** Turning left and right play the exact same clip at fixed `timeScale = 1.15` (`build_v3_studio_card.py:1613`) regardless of angular velocity `turnRate` (`2.55` vs `3.3` rad/s), and its footfall phase is offset `+0.25` relative to `Walk_*`.
3. **Guaranteed foot skating on both runtimes:**
   - Desktop (`game.rs:445-450`): No `Turn_Step` clip exists; turning in place plays `"Walk"` at `pivot_min = 0.68` while `align = cos(ang_err)^2.2 ≈ 0` (`move_speed ≈ 0`), causing pure moonwalking.
   - Desktop (`game.rs:67`): Hardcodes `NATURAL_WALK_SPEED = 0.1846` for all 9 breeds, ignoring `v3_cat_meta.json` speeds (`0.137`, `0.1534`, `0.2516 m/s`).
   - WebGL2 (`build_v3_studio_card.py:1627`): Clamps `timeScale` to `[0.48, 1.75]`. During acceleration, deceleration, or tight arcs where `currentSpeed < 0.48 * natSpd`, paws cycle faster than root translation and slide across the oak floor.
   - WebGL2 (`line 903`): Scales natural walk speed by `curScale.z` (overall uniform root scale here) instead of actual limb length/morph leg factor.
   - No `Walk_Start`, `Walk_Stop`, or `Trot`/`Stalk` transition clips exist, and 220 ms flat crossfades between `Idle` (stationary paws) and `Walk` (sweeping paws) slide both stance feet.
4. **No left/right gait symmetry:** `Walk_Brisk` rotates `UpperArm_L` by `34.4°` vs `UpperArm_R` by **`57.4°`** (`23°` asymmetry) and `Thigh_L` `35.2°` vs `Thigh_R` `48.2°` (`13°` asymmetry), likely creating a subtle limp at brisk speed.

### E. Missing Additive Mood Layers & 2D/3D Coordinate Mismatch (`HIGH`)

- `biomechanics.rs` computes `body_tension`, `ear_flatten`, `whisker_spread`, `tail_elevation`, `tail_curl`, `tail_puff`, `tail_sway`, `back_skin_ripple`, and `breathing_phase`/`bpm`, while `DrivesSnapshot` carries `valence`, `arousal`, `trust`, `hunger`, `stimulation_load`. **Zero** posture-space additive modifiers (confident high chest + upright `?`-tail vs cautious low pelvis + tucked tail vs sleepy heavy shoulders) exist.
- **2D API bottleneck (`biomechanics.rs:62-83, 424-478`):** `BiomechInput` uses 2D `cat_x`, `cat_y`, `facing_right: bool`, and normalized screen `pointer_x/y ∈ [0, 1]`. In an orbitable 3D studio, a 2D `facing_right` flip cannot express continuous `yaw: f32`, camera-relative azimuth for ear radar, or 3D world-space look targets (toy, bowl rim, cursor ray, user camera).

### F. Zero Foot-Lock IK, Ground Alignment & Contact Events (`HIGH`)

- Neither runtime performs 2-bone analytical limb IK, paw-height floor clamping, Pelvis drop compensation (when a planted paw nears full extension), or paw orientation alignment to floor normals.
- `FoleyKind::PawStep` (`types.rs:739`) has no kinematic touchdown source; contact timing is divorced from actual animated paw motion.
- No upper-body reach IK exists for `BatToy`, `Knead`, `PawTapWater`, or snout-to-bowl alignment (`Eat_Drink`).

### G. Asset Pipeline, Rig Gaps & Runtime Fragilities (`HIGH`)

1. **`v2` vs `v3` asset divergence:** `assets.rs:221` searches for `cat_v2_desktop.glb` (6 clips: `Idle_Breathe`, `Walk`, `Eat_Drink`, `Flop_Melt`, `Happy_Purr`, `Sit_Loaf`; **0 morphs**). `cat_v3_studio_web.glb` has 9 clips (`Idle_LookAround`, `Walk_Plush`, `Walk_Cobby`, `Walk_Brisk`, `Turn_Step`, `Eat_Drink`, `Happy_Purr`, `Sit_Loaf`, `Flop_Melt`) and **zero `Idle_Breathe` or `Walk` clips**. Pointing desktop to v3 silently fails every `rig.clips.get(...)` lookup.
2. **Dropped glTF data in `assets.rs`:**
   - `NodeRest` (`assets.rs:42-47`) drops `node.name()`, making semantic addressing (`Head`, `Neck2`, `Eyelid_L`, `Paw_FL`) impossible in `skeleton.rs`.
   - `parse_animations` (`assets.rs:435-484`) ignores `sampler.interpolation()` (`STEP` tracks—76 to 85 per clip in v3!—are wrongly lerped), ignores `ReadOutputs::MorphTargetWeights` (`line 466`), and enforces `duration.max(0.1)`.
3. **Always-loop sampling (`skeleton.rs:211`):** `raw_time.rem_euclid(clip.duration)` prevents one-shot clips (`HeadBunt`, `StretchWake`, `BatToy`, `Yawn`, `Jump`).
4. **CPU overhead & edge-case safety (`skeleton.rs`):**
   - `compute_skin_matrices` (`lines 71-116`) makes **9 heap `Vec` allocations per frame** (`cur_t/r/s`, `prev_t/r/s`, `locals`, `globals`, `states`).
   - `compute_world_matrix` (`lines 141-171`) uses recursive DFS with a `states` memo array because raw glTF node indices are reverse-ordered (`Paw_BL = N00`, `Root = N35`).
   - `normalize()` (`line 99`) lacks a near-zero length fallback (`normalize_or_identity`).
5. **Missing facial rig joints in the 36-bone GLB:** There is currently **no `Jaw`**, **no `Tongue`**, **no `Whisker_L/R`**, and **no `Pupil_L/R` bone or morph** in either `v2` or `v3` (verified against joint list `J00..J35`). Meow jaw sync, lapping tongue, whisker spread, and pupil dilation require adding these joints/morphs or shader uniforms.

---

## 3. Target Architecture: Shared-Math Layered Animation & Procedural Pose Graph

Design goals:
- **Identical math** in pure safe Rust (`#![forbid(unsafe_code)]`, zero per-frame heap allocations, `glam`) and plain Three.js WebGL2 ES module (zero WASM dependency required, CSP-safe).
- **Direct pose ownership**—no `THREE.AnimationMixer` mutation fighting, no global undo scalars, no Euler setters on animated bones.
- **Full `cat-core` integration**—every biomechanical, affective, and vocal signal maps cleanly to one dedicated layer.
- **Minimal footprint**—7 deterministic stages over a single flat `Pose` buffer + 1 `Inertializer` buffer.

### 3.1 Canonical Evaluation Pipeline

```text
  cat-core snapshot (19 bio signals + drives + 3D targets + vocal_amp)
                                  │
                                  ▼
 [0] Rest Pose Reset ──► clean bind-local TRS[B] (zero frame carryover)
                                  │
 [1] Base Locomotion & Posture ──► phase-matched 1D/2D gait blend (φ ∈ [0,1))
                                   + PostureState + LoopMode + Event extraction
                                  │
 [1b] Inertialization Filter ───► C¹ critically-damped pose-offset decay on
                                   ANY state/clip interrupt (replaces N-way fade)
                                  │
 [2] Masked Action Overlay ─────► partial-body BoneMask (HeadBunt, GroomFace,
                                   Knead, LapWater, BatToy, StretchWake...)
                                  │
 [3] Additive Mood Layer ───────► continuous ref-relative Δ from valence,
                                   arousal, trust, body_tension, overstim_stage
                                  │
 [4] Additive Bio-Oscillators ──► breathing chest/shoulders, REM micro-twitch,
                                   back_skin_ripple spine wave, idle weight shift
                                  │
 [5] Procedural World-Axis Rig ─► swing-twist Aim (Eye→Head→Neck2→Neck1→Chest)
                                   absolute Eyelid + blink_mask (no -141° flip!)
                                   independent Ear L/R radar + airplane flatten
                                   6-seg traveling-wave Tail + spring lag + Jaw
                                  │
 [6] Foot-Lock 2-Bone IK Pass ──► contact-phase pin hysteresis, Pelvis drop,
                                   digitigrade leg IK, sole level, reach targets
                                  │
 [7] Topological FK & Events ───► linear pass over topo_order[B] → skin[B]
                                   + emit PawStep / EatTick / LapTick / ClipEnd
```

### 3.2 Canonical Data Contract (`BoneSlot`, `LocalTransform`, `Pose`)

Both Rust and JS load a **single `cat_rig_meta.json` manifest** alongside the GLB defining bone mapping, local forward/up axes, rest pose, reference pose for additive deltas, limb IK geometry, and per-clip sync markers.

```rust
#![forbid(unsafe_code)]

pub const MAX_BONES: usize = 64;

/// Semantic bone indices resolved once at asset load from glTF node names.
/// Unmapped optional slots (e.g., Jaw before rig v4) are stored as `u8::MAX`.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BoneSlot {
    Root = 0, Pelvis,
    HipL, ThighL, ShinL, PawBL,
    HipR, ThighR, ShinR, PawBR,
    Spine1, Spine2, Chest,
    Neck1, Neck2, Head,
    EarL, EarR,
    EyeL, EyeR, EyelidL, EyelidR,
    ShoulderL, UpperArmL, ForearmL, PawFL,
    ShoulderR, UpperArmR, ForearmR, PawFR,
    Tail1, Tail2, Tail3, Tail4, Tail5, Tail6,
    // Optional rig-v4 extension slots (safe no-op if absent in GLB):
    Jaw, Tongue, WhiskerL, WhiskerR,
    Count,
}

#[repr(C)]
#[derive(Debug, Clone, Copy)]
pub struct LocalTrs {
    pub t: [f32; 3],
    pub r: [f32; 4], // unit quaternion [x, y, z, w]
    pub s: [f32; 3],
}

/// Zero-allocation pose buffer (identical layout to JS Float32Arrays).
#[derive(Debug, Clone, Copy)]
pub struct PoseBuffer {
    pub local: [LocalTrs; MAX_BONES],
    pub bone_count: usize,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LoopMode {
    Loop,
    OnceHoldLast,
    OnceReturnBase,
}

/// 64-bit bone mask matching joint indices (bit i = bone i).
/// Weights per bone for feathered overlays use `[f32; MAX_BONES]`.
#[derive(Debug, Clone, Copy, Default)]
pub struct BoneMask(pub u64);

#[derive(Debug, Clone, Copy)]
pub enum PoseEvent {
    PawTouchdown { limb: u8, world_pos: [f32; 3], speed_mps: f32 },
    PawLiftoff { limb: u8 },
    ClipEnded { clip_id: u16 },
}
```

**Memory parity in Three.js:** Store `t` in `Float32Array(MAX_BONES * 3)`, `r` in `Float32Array(MAX_BONES * 4)`, and `s` in `Float32Array(MAX_BONES * 3)`. At GLB load time, compile `catGltf.animations` into typed flat channel tables (`times: Float32Array`, `values: Float32Array`, `interp: STEP | LINEAR`) and compute `topoOrder: Uint16Array` (every parent precedes its children). Stop using `THREE.AnimationMixer` for cat bones entirely; Stage 7 writes `bone.position.set(...)`, `bone.quaternion.set(...)`, and `bone.scale.set(...)` directly (zero Euler setters, zero undo hacks, zero GC churn).

### 3.3 Exact Shared-Math Primitives (Rust & JS Identical)

#### (a) Shortest-Arc Hemisphere-Safe Quaternion Blend
```text
dot = q0.x*q1.x + q0.y*q1.y + q0.z*q1.z + q0.w*q1.w
q1' = (dot < 0) ? -q1 : q1
q_out = slerp(q0, q1', smoothstep(alpha))   // fallback to nlerp when |dot| > 0.9995
if ||q_out||² < 1e-10 → [0, 0, 0, 1]        // never produce NaN
```
Smoothstep easing: `e(u) = u * u * (3.0 - 2.0 * u)` eliminates velocity pops at fade endpoints.

#### (b) Local Additive Delta (Reference-Relative)
For mood, breathing, or posture-delta clips evaluated against a neutral reference pose `q_ref`:
```text
q_delta = q_mod * conj(q_ref)
q_out   = normalize_or_id( slerp(I, q_delta, weight) * q_base )
t_out   = t_base + (t_mod - t_ref) * weight
```
*Invariant:* When `weight = 0`, `q_out == q_base` bit-for-bit; when `q_mod == q_ref`, `q_delta == I`.

#### (c) World-Axis Rotation Delta (Eliminates the `Neck2` 15.3° Roll Bug!)
To apply a desired rotation `q_world_delta` (e.g., pure yaw about world `+Y = [0, 1, 0]`, or pure pitch about the cat's chest-horizontal right axis `R_cat = normalize(cross(+Y, F_head_horiz))`) to any bone regardless of its rest orientation:
```text
q_parent_w = world rotation of bone's parent AFTER previous stages
q_bone_w   = q_parent_w * q_bone_local
q_new_w    = normalize_or_id( q_world_delta * q_bone_w )
q_bone_local = normalize_or_id( conj(q_parent_w) * q_new_w )
```
Proof of fix: Even with `Neck2` pitched `56.8°` off vertical (`+Z = [0, 0.547, -0.837]`), `q_world_delta = axis_angle([0, 1, 0], θ)` rotates the neck **100.0% around world vertical** (`0.0°` unintended roll).

#### (d) Critically-Damped Inertialization (Smooth Infinite Interruptibility!)
Replaces `previous_clip` stacks and `crossFadeTo` completely using the **exact analytical critically-damped spring formula already in `cat-core/src/biomechanics.rs:35-49`**:

On **any** clip/state transition at time `t_switch` (even mid-transition from `A → B → C → D`):
1. Evaluate current final pre-inertial pose `P_prev` and its finite-difference velocity `(V_t, V_ω)` (stored from `dt_prev`, clamped to safe limits: `|V_t| <= 4.0 m/s`, `|V_ω| <= 18.0 rad/s`).
2. Switch instantly to new target pose `P_target`.
3. Compute new inertial offset **added on top of existing decaying offset** (guarantees C¹ continuity across chained interrupts!):
   - Translation: `x0[b] = P_prev.t[b] - P_target.t[b]`, `v0[b] = V_t[b]`.
   - Rotation: `q_err = hemisphere_pos(P_prev.r[b] * conj(P_target.r[b]))`, convert to rotation vector `r0[b] = axis * angle` (rad, `angle ∈ [0, π]`), `ω0[b] = V_ω[b]`.
4. Each frame, advance with angular frequency `ω = 4.0 / half_life_s` (e.g., `ω = 18.0` for snappy paw/turn, `ω = 10.0` for calm posture; `ω = 4.0 / 0.22 ≈ 18.2`):
   ```text
   decay = exp(-ω * dt)
   coeff = v0 + ω * x0
   x_new = decay * (x0 + coeff * dt)
   v_new = decay * (v0 - ω * coeff * dt)
   ```
5. Reconstruct output pose:
   ```text
   t_out = t_target + x_new
   r_out = normalize_or_id( quat_from_rotvec(r_new) * r_target )
   ```
Zero overshoot, unconditionally stable at **any** `dt` (15/30/60/144 Hz), **O(B)** time and fixed **~3 KB** state regardless of how many rapid interrupts happen!

#### (e) Phase-Matched Gait Blend Space & Sync Markers
Replace wall-clock `time += dt * speed_scale` with a **normalized cycle phase `φ ∈ [0, 1)`** owned by the locomotion controller:
```text
stride_eff = lerp_weighted(clip_stride_m[i]) * limb_length_scale
dφ         = (v_actual_mps * dt) / max(stride_eff, 0.08)
φ          = (φ + dφ) mod 1.0
```
- **Canonical sync markers (after fixing GLB walk sequence to feline lateral):** `LH_TD = 0.00`, `LF_TD = 0.25`, `RH_TD = 0.50`, `RF_TD = 0.75`.
- **1D/2D Blend Space (`(speed_norm, turn_rate)`):**
  - `speed_norm = v_actual / natural_speed_mps` blends `Idle_Stand (0.0) ↔ Walk_Slow/Stalk (0.45) ↔ BreedWalk (1.0) ↔ Trot (1.65)`.
  - `turn_rate ∈ [-1, 1]` blends `Turn_Left`, `Straight`, `Turn_Right` (with **arc-length phase drive** `dφ = |ω_actual| * dt / turn_cycle_rad` when turning in place so paws step cleanly without moonwalking!).
  - Switching breeds mid-walk swaps weights between `Walk_Plush / Walk_Cobby / Walk_Brisk` at the **same `φ`** → **0% stride reset, 0% paw teleport**.
  - `v_actual == 0` smoothly lowers blend weight to `Idle_Stand`, never forcing `0.48×` or `0.68×` cycling at zero velocity.

### 3.4 Detailed Layer Design (Stages 2–6)

#### Stage 2: Masked Upper-Body / Action Overlays
Define reusable 64-bit `BoneMask` constants with per-bone feathering weights:
- `MASK_HEAD_NECK`: `Neck1 (0.4), Neck2 (0.7), Head (1.0), EarL/R (0.8), Jaw (1.0)`
- `MASK_EYES_LIDS`: `EyeL/R, EyelidL/R` (exclusive ownership prevents clip double-blinks!)
- `MASK_FRONT_L` / `MASK_FRONT_R`: `Shoulder, UpperArm, Forearm, Paw` (for `BatToy`, `PawTapWater`, `PawBury`, `Knead`)
- `MASK_TAIL`: `Tail1..Tail6`
- `MASK_FULL_UPPER`: `Spine2, Chest, Neck1..Head, Forelimbs` (for `Eat_Drink` chew/lap while hind limbs stay grounded)

| `ActionClip` (`cat-core`) | Mask | Loop Mode | Duration / Layer Notes |
|---|---|---|---|
| `Sniff` | `MASK_HEAD_NECK` + `Spine2 (0.3)` | `Loop` | Low nose pitch + micro-bob + whisker flare (`0.85`) |
| `ChewDry` / `LickWet` / `LapWater` | `MASK_HEAD_NECK` + `Jaw/Tongue` | `Loop` | Rhythmic jaw/head tilt synchronized with `FoleyKind` ticks |
| `PawTapWater` / `PawBury` / `BatToy` | `MASK_FRONT_R` (or `L`) + `Chest (0.25)` | `OnceReturnBase` | Layered on Sit or Stand; IK-assisted paw reach target |
| `GroomFace` | `MASK_FRONT_L` + `MASK_HEAD_NECK` | `Loop` | Wrist lick → cheek wipe arc; closes `eyelid_open` to `0.36` |
| `Knead` | `MASK_FRONT_L | MASK_FRONT_R` | `Loop` | Alternating front-paw press; keeps hind legs settled |
| `HeadBunt` | `MASK_HEAD_NECK` + `Spine1/2 (0.35)` | `OnceReturnBase` | Forward crown lean-in toward 3D hand target |
| `StretchWake` | Full body | `OnceReturnBase` | Play-bow anterior drop → posterior arch recovery |
| `GentlePawPush` | `MASK_FRONT_R` | `OnceReturnBase` | Warning swat synced to `overstim_stage == 4` |

#### Stage 3: Additive Mood & Posture Modifiers (Zero Extra Clips!)
Driven continuously by `DrivesSnapshot` + `CatVisualSnapshot` (`body_tension`, `overstim_stage`, `valence`, `arousal`, `trust`, `hunger`), damped with `ω = 3.5–6.0 rad/s`:

| Mood Profile | Trigger | Additive Bone Offsets (Local/World) |
|---|---|---|
| **Confident / Greeting** | `trust >= 0.5, valence >= 0.35, overstim == 0` | `Pelvis.y +0.008 m`, `Chest` pitch `-5°` (proud), `Head` pitch `-4°`, `Tail1` elev `0.86`, curl `0.65` (`?`-hook) |
| **Cautious / Shy** | `trust < 0.35` or `IntentionKind::Retreat` | `Pelvis.y -0.028 m`, `Spine1/2` flex `+8°`, `Neck1/2` tuck, `Tail` tucked (`0.18`), `Ear` splay |
| **Alert / Stalk** | `CrouchStalk`, `PlayStalk`, `toy_active` | `Pelvis.y -0.055 m`, `Chest` drop `-0.04 m`, `Head` stabilized level, `Tail` low horizontal (`0.24`) + tip whip |
| **Sleepy / Relaxed** | `Drowsy`, `LightNrem`, `DeepRem` | `Pelvis.y -0.006 m`, `Chest` drop, `Neck` soften `+8°`, `Tail` curl `0.88`, `Eyelid` `0.04–0.44` |
| **Irritated / Overstim** | `overstim_stage >= 2` | `Spine1/2` slight arch, `body_tension` stiffens oscillators (`0.7×` chest softness), `Ear` flatten `0.40→0.96`, `Tail` low lash `1.1–2.8 Hz` |
| **Hungry Solicitation** | `hunger >= 0.5, SeekPlayer/BegAtBowl` | `Head` upward tilt `+8°` toward camera/owner, upright vibrating `?`-tail |

#### Stage 4: Additive Bio-Oscillators
- **Breathing (`breathing_phase`, `breathing_bpm`):** Smooth asymmetric inhale/exhale wave `b = 0.5 - 0.5 * cos(2π * φ_b)` (or `sin^1.6` for slower exhale pause). Expands `Chest` slightly in local radius via vertex/morph weight (not inherited scale!) and applies `+1.8°..+3.2°` pitch rock to `Spine2`/`Chest` and `+1.0°` counter-pitch to `Shoulder_L/R` (amplified `1.4×` during sleep so you see quiet chest rise/fall).
- **REM micro-twitches (`rem_twitch`):** Adds high-frequency decaying impulses to `Paw_FL/FR/BL/BR` (`±3°`), `Ear_L/R` (`±7°`), `Whisker_L/R`, and `Tail5/6` (`±6°`).
- **Skin ripple (`back_skin_ripple`):** Traveling sinusoidal wave down `Spine1 → Spine2 → Chest` (`±2°`, phase lag `0.25`) + drives existing fur shader ripple uniform.
- **Idle weight-shift:** Very slow dual-harmonic sway (`0.13 Hz` + `0.21 Hz`, `Pelvis.x ±4 mm`) suppressed whenever `v_actual > 0.02` or sleeping.

#### Stage 5: Procedural World-Axis Aim, Eyes, Eyelids, Ears, Tail & Jaw
1. **3D Gaze Upgrade in `cat-core` (Recommended):** Add `gaze_target_world: Option<[f32; 3]>` and `gaze_priority` (`Toy > Hand/Cursor > Bowl/Object > OwnerCamera > AmbientSaccade`) alongside existing 2D `gaze_x/y` (backward compatible for 2D tests).
2. **Distributed Look-At Solver (World-Axis Swing-Twist, with Eye Saccade Lead):**
   - Compute yaw `ψ` and pitch `θ` from `Head` world pos to target in **cat-root local frame**.
   - **Anatomical cones:** Total yaw `±75°`, pitch `[-42° down, +35° up]`. Clamp targets smoothly with `tanh` soft-knee near cone edges (never hard clamp). If target is behind (`|ψ| > 115°`), request root turn (`Turn_Step`).
   - **Eye saccade lead (30–80 ms faster spring):** `Eye_L/R` (`ω = 30 rad/s`, cap `±22° yaw, ±16° pitch`) move **first**, tracking `100%` of target error relative to `Head`!
   - **Head/Neck/Chest cascade (`ω` descending):** Distribute residual yaw/pitch using world-axis deltas (Section 3.3c):
     - `Chest`: `0.08` yaw, `0.05` pitch (`ω = 4.5`)
     - `Neck1`: `0.15` yaw, `0.15` pitch (`ω = 7.5`)
     - `Neck2`: `0.25` yaw, `0.20` pitch (`ω = 10.0`)
     - `Head`: `0.52` yaw, `0.60` pitch (`ω = 14.0`, plus **head-tilt roll** up to `±10°` on curiosity/cheek-petting!)
   - **No-clip hard cutoff:** Blend aim weight smoothly (`aim_w = 0.0` during `DeepRem`, `0.2` during `Eat_Drink`, `1.0` during `Idle/Walk/Turn/Sit`) via spring—**zero 1-frame snap**.
3. **Absolute Eyelid Ownership (`MASK_EYES_LIDS` — Permanently Fixes `-141.6°` Flip!):**
   - Completely **ignore** clip-baked `Eyelid_L/R` tracks during Stage 1/2.
   - Set `Eyelid_L/R` directly from `cat-core`'s `eyelid_open ∈ [0, 1]` mapped linearly onto the verified rest-to-closed arc:
     ```text
     rx_closed = -1.25 rad (-71.6°)   // verified in GLB: Flop_Melt = -74°, Idle blink = -66.6°
     rx_open   =  0.00 rad (  0.0°)   // verified in GLB: Walk/Turn = 0.0°
     rx_lid    = lerp(rx_closed, rx_open, clamp(eyelid_open, 0.0, 1.0))
     ```
   - `Normal` blink, `SlowBlink` (`1.6 s` trust reciprocity), `RemFlutter`, drowsy droop (`0.44`), and happy cheek-pet squint (`0.28`) **all flow automatically** from `biomechanics.rs:348-422` without ever stacking or inverting!
4. **Independent Ears (`Ear_L`, `Ear_R`):**
   - Map `ear_left_angle`, `ear_right_angle ∈ [-1, 1]` to **world-head-up** swivel (`±32°`) and `ear_flatten ∈ [0, 1]` to **lateral airplane roll** (`-52°` L / `+52°` R + `-18°` pin-back) via world-axis deltas relative to `Head`.
5. **6-Segment Traveling-Wave Tail (`Tail1..Tail6`):**
   - Driven by `tail_elevation`, `tail_curl`, `tail_sway`, `overstim_stage`, and `rem_twitch`:
     - Distribute elevation smoothly along `Tail1 (0.45), Tail2 (0.35), Tail3 (0.20)` using cat-root right axis (no bone-axis mismatch!).
     - Distribute curl (`?`-hook when greeting vs tucked loop when curled) along `Tail3..Tail6` (`0.12, 0.24, 0.30, 0.34`).
     - Apply **traveling lateral wave** with per-segment phase lag `δ = 0.45 rad`:
       `sway_k = sway_amp * (0.25 + 0.75 * k/5) * wave(tail_phase - k * δ)`.
     - Use soft-square `tanh(1.6 * sin)` shaping at `overstim_stage >= 4` (matches `biomechanics.rs:608-612`).
     - Drive `tail_puff` via shader shell extrusion (`uTailPuff` uniform), **not** non-uniform bone scale (`Tail1.scale`).
6. **Jaw / Throat / Whisker Hook (Rig v4):** When `Jaw` exists, drive `jaw_open = vocal_amp * 0.38 rad + chew_osc` during `VocalKind` emission and `ChewDry`/`LapWater`; drive `Whisker_L/R` flare from `whisker_spread ∈ [-1, 1]`; pass `pupil_dilation` to the iris shader uniform.

#### Stage 6: Analytical 2-Bone Foot-Lock IK & Ground Post-Pass
Apply per limb (`FL`, `FR`, `BL`, `BR`) right after Stage 5 FK evaluation:

1. **Contact Lock State Machine (with Hysteresis):**
   - From current clip phase `φ` + limb phase offset (or paw height `y_paw - floor_y`):
     - **Lock** when entering stance (`y < 0.008 m` & descending, or phase ∈ `[td, liftoff)`). Record `lock_world_xz = paw_world_xz` on touchdown; emit `PoseEvent::PawTouchdown`.
     - **Unlock** smoothly during late stance (`phase >= liftoff - 0.04`) or if drift exceeds safety break radius (`> 0.09 m` during emergency teleport/drag), blending IK weight `w_ik` from `1.0 → 0.0` over `0.06 s`.
   - Target paw position during stance: `p_target = (lock_x, floor_y + paw_sole_radius, lock_z)` (preventing both hovering and underground penetration).
2. **Pelvis Height Compensation (Prevents Knee Pop / Over-Extension):**
   - Before solving limb IK, measure max reach deficit across all locked paws (`max_stretch = max(0, |hip_to_target| - 0.985 * (L1 + L2))`).
   - Drop `Pelvis.y` smoothly by `max_stretch` (clamped `[-0.045 m, 0.0]`) so planted limbs always keep natural micro-bend.
3. **Exact Law-of-Cosines 2-Bone Digitigrade IK (Zero `unsafe`, Pure Trig):**
   - Feline limb chains (verified from GLB):
     - Front: `UpperArm (L1=0.0718 m) → Forearm (L2=0.0882 m) → Paw_F` (pole hint: **backward `-fwd`**, elbow points rear!)
     - Hind: `Thigh (L1=0.0860 m) → Shin (L2=0.0643 m) → Paw_B` (pole hint: **forward `+fwd`**, stifle/knee points front; hock below!)
   - Given root `A`, target `T`, pole hint `P`, segment lengths `L1, L2`:
     ```text
     d  = clamp(|T - A|, |L1 - L2| + 1e-4, 0.999 * (L1 + L2))
     α  = acos( clamp( (L1² + d² - L2²) / (2 * L1 * d), -1, 1 ) )
     β  = acos( clamp( (L1² + L2² - d²) / (2 * L1 * L2), -1, 1 ) )
     ```
     Construct orthonormal frame `(u, v, n)` from `u = normalize(T - A)`, `n = normalize(cross(u, P - A))`, `v = cross(n, u)`. Place mid-joint `B = A + L1*(cos(α)*u + sin(α)*v)`. Rotate `A` and `B` using minimal-arc `quat_from_two_vectors` in world space, converted back to parent-local space (`conj(q_parent_w) * q_new_w`). Blend by `w_ik`.
   - **Foot Leveling:** Counter-rotate `Paw_*` in world space toward ground normal `[0, 1, 0]` (pitch/roll only, preserving yaw) so paw pads sit flat on the oak floor and rug edge during stance!
4. **Upper-Body Reach IK (Optional):** Reuse the exact same 2-bone solver for `BatToy`, `PawTapWater`, and `Knead` contact points, plus gentle neck-pitch solve toward `bowl_surface_world` during `Eat_Drink`.

---

## 4. Implementation Blueprint & Shared-Parity Contract

### 4.1 Rust Module Layout (`#![forbid(unsafe_code)]`, Zero Alloc)
- **New module `crates/cat-core/src/pose.rs`** (no GPU/window deps, usable in desktop, headless tests, AND WASM!):
  - `BoneSlot`, `LocalTrs`, `PoseBuffer`, `BoneMask`, `LoopMode`, `PoseEvent`, `RigMeta` (loaded from JSON).
  - `Inertializer`, `GaitController` (phase-matched blend + sync markers), `TwoBoneIkSolver`, `PoseGraph::eval(&mut self, inputs, rig, clips, out_pose, out_events)`.
  - Uses `glam` (or tiny pure-Rust `[f32; 3]`/`[f32; 4]` helpers to keep `cat-core` dependency-free—matching current `cat-core`!).
- **Updates in `crates/cat-desktop/src/assets.rs`:**
  - Add `name: String` / `bone_slot: Option<BoneSlot>` to `NodeRest`, compute `topo_order: Vec<usize>` at load time.
  - Preserve `InterpMode::Step | InterpMode::Linear` (and support `CubicSpline` later) in `AnimChannel`.
  - Parse `ReadOutputs::MorphTargetWeights` for breed morphs and future facial blendshapes.
  - Replace hardcoded `cat_v2_desktop.glb` lookup with `cat_v3_studio.glb` / alias table (`Idle_Breathe` → `Idle_LookAround`, `Walk` → breed walk).
- **Replace `crates/cat-desktop/src/skeleton.rs`:**
  - Thin wrapper calling `PoseGraph::eval(...)` + single forward loop `for &i in &rig.topo_order { globals[i] = parent * local }` into stack-allocated `[Mat4; MAX_BONES]` → **0 heap allocations/frame** (down from 9).
- **Updates in `crates/cat-desktop/src/game.rs`:**
  - Pass full `FrameSnapshot` (all 19 `biomechanics.rs` signals + `DrivesSnapshot` + `AudioSnapshot` + 3D cursor/toy/bowl world targets) into `PoseGraph`.
  - Drive `cat_pos` and `cat_yaw` from real velocity/turn-rate coupled directly to `GaitController::natural_speed_mps(breed)` and `Turn_L`/`Turn_R` angular rate (delete `pivot_min = 0.68`).

### 4.2 Three.js WebGL2 Adapter (CSP-Safe, Zero `AnimationMixer` Hack)
- New compact ES module `pose_graph.js` (~350–450 lines, inlined into `build_v3_studio_card.py`), operating on flat `Float32Array` buffers matching `pose.rs` formulas line-for-line:
  - Compiles `catGltf.animations` once at boot into `ClipTable` (preserving `STEP` vs `LINEAR`).
  - Drops `THREE.AnimationMixer`, `playAnim`, `crossFadeTo`, `appliedHeadZ/X/NeckZ/Blink`, and `Head.scale`/`Tail1.scale` overrides.
  - Runs Stages `0..7` in `stepWorld(dt)` and writes `bone.position`, `bone.quaternion`, `bone.scale` directly.
  - Deletes `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` (replace with breed tail-fluff morph target or `uTailPuff` shader shell scale).
  - Feeds `PoseEvent::PawTouchdown` directly into `audio.playFoley("PawStep", speed)`!

### 4.3 Cross-Language Parity Test
Export a fixed 120-frame deterministic stimulus script (`idle → turn 135° → walk → mid-walk breed switch → play stalk → interrupt pet cheek → eat → deep REM`) and compare Rust `pose.rs` output vs Node.js `pose_graph.js` output frame-by-frame:
- Max joint quaternion angular error: **`<= 1e-4 rad` (`0.006°`)**
- Max paw world-space position error: **`<= 0.5 mm`**
- Zero `NaN`/`Inf`, unit quaternion norm drift **`<= 1e-5`**

---

## 5. Phased Rollout Plan & Quantitative Verification Gates

| Phase | Scope | Key Bug Eliminated |
|---|---|---|
| **P0 (Hotfix, <1 day)** | Guard `Eyelid_L/R` absolute range (`-141.6°` flip); switch `Head`/`Neck2` to world-axis quat delta; fix `v3` Blender walk phase to lateral `BL→FL→BR→FR` + symmetrize `Walk_Brisk` L/R arms; preserve `node.name` + `STEP` in `assets.rs`; alias `v2`/`v3` clip names | Eyelid inversion, 15.3° neck roll, diagonal walk, brisk limp, v2/v3 load mismatch |
| **P1 (Core Graph)** | Implement zero-alloc `pose.rs` + `pose_graph.js` (`topo_order`, `LoopMode`, `Inertializer`, `BoneMask`, Stages 0–4) + cross-language parity test | Single-track lock, mid-fade snap, `reset()` race, 9 `Vec` allocs/frame, undo-hack |
| **P2 (Gait & Full Signals)** | Phase-matched 1D/2D locomotion + `Turn_L`/`Turn_R` + upgrade `biomechanics.rs` with 3D `gaze_target_world` + wire all 19 signals & mood modifiers + remove `Tail1` non-uniform scale | Moonwalk turns, speed clamping skate, dead idle eyes, dropped core signals, tail shear |
| **P3 (IK & Rig v4)** | Analytical 2-bone digitigrade IK + contact lock + Pelvis drop + `PawStep` events + add `Jaw`, `Tongue`, `Whisker_L/R`, and pupil shader uniform | Paw slide/penetration, disconnected footstep foley, silent-jaw meows |

### Done-When Numeric Verification Gates
1. **Eyelid safety:** `Eyelid_L/R` local `rx` stays strictly within `[-1.29, +0.05] rad` (`[-74°, +3°]`) across all clip combinations + blink triggers.
2. **Zero unintended roll:** Commanding pure yaw gaze `ψ ∈ [-60°, +60°]` across base pitches `[-30°, +30°]` produces **`<= 0.5°`** `Head +X` world roll error.
3. **Interrupt continuity:** Chaining 4 random interrupts spaced `70 ms` apart produces max single-frame joint angular delta **`<= 8°` at 60 FPS** (down from 65% pose snaps).
4. **Foot-lock & gait authenticity:** Stance paw world XZ drift **`<= 2.0 mm/frame`**, floor Y penetration **`<= 1.0 mm`**, lateral touchdown order **`BL → FL → BR → FR`** (`Δphase ∈ [0.18, 0.32]`), and L/R shoulder/thigh range asymmetry **`<= 3°`**.
5. **Simultaneity:** During active `Walk`, assert non-zero independent delta on `Head`/`Eye` (tracking moving target), `Ear_L != Ear_R`, `Eyelid` (blink firing), `Tail1..6` (traveling wave), and `Chest` (breathing).
6. **Zero per-frame allocs:** Desktop `SkeletonPlayer::compute_skin_matrices` executes with **0 heap allocations** under `dhat`/allocator counter.
