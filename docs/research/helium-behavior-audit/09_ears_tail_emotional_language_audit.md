# 09 — Ear & Tail Emotional Communication & Secondary Motion Audit

**Status:** Complete read-only audit + procedural Ear & Tail Emotional Vocabulary specification  
**Scope:** Real-cat video observations (4 videos watched), Blender rig & baked clips (`03_morphs_rig_and_breed_gaits.py`, `v3_landmarks.json`), Rust simulation (`crates/cat-core/src/biomechanics.rs`, `types.rs`, `save.rs`), desktop runtime (`crates/cat-desktop/src/game.rs`, `skeleton.rs`), and web 3D studio card (`build_v3_studio_card.py`).  
**Repo Mutation Check:** Zero edits made to `<REPO_ROOT>`.

---

## 1. Executive Summary & Root-Cause Matrix

The cat's ears and tail appear lifeless, stiff, and emotionally mute **not** because the simulation lacks intent, but because of **five stacked disconnects** across simulation, rigging, baked clips, and runtime rendering:

| # | Severity | Root Cause | Evidence (Exact Location) | User-Visible Symptom |
|---|---|---|---|---|
| 1 | **P0 Critical** | **Complete sim-to-renderer severance** — all 7 ear/tail channels computed in `biomechanics.rs` are dropped before rendering | `biomechanics.rs:234-241` vs `game.rs:371-376` (reads only `anchor`, `posture`), `skeleton.rs:70-138` (zero overlay API), `build_v3_studio_card.py:1546-1558, 1654-1701` (zero `Ear_*`/`Tail*` updates) | Overstimulation, retreat, joy, greeting, play, and hearing produce **zero** runtime ear/tail reaction |
| 2 | **P0 Critical** | **Sensory input starvation** — real cursor coordinates/speed, sound impulses, and cat velocity never reach `biomechanics.rs` ear/tail logic | `game.rs:159,201` (hard-coded `(0.5, 0.5)` only on pet start/stop), `build_v3_studio_card.py:1006,1129-1132` (`mouseNdcX/Y` never passed to WASM), `biomechanics.rs:222-223` (`input.vx`/`vy` never read by ears/tail) | Unilateral ear-radar tracking toward cursor/sounds and dynamic turn counterbalance are impossible |
| 3 | **P0 High** | **Scalar collapse in `biomechanics.rs`** — 1-DOF ears + bilateral-only `ear_flatten`; 1-scalar `tail_sway` sine wave; no `tail_curl` polarity, tip-flick, quiver, floor thump, or wrap side | `biomechanics.rs:101-108, 480-566, 598-621, 824-943` | Cannot express pinna swivel, airplane-ear fold, unilateral groom pin, `?`-hook vs belly tuck, excitement quiver, tip-only irritation, or floor thump |
| 4 | **P1 High** | **Lifeless, static & floating baked clips** — `rot.y` (pinna swivel) is `0.0°` in all 9 clips; `Turn_Step` omits ears entirely; `Eat_Drink`/`Happy_Purr`/`Flop_Melt` freeze constant ear angles; `Sit_Loaf`/`Flop_Melt` tails **float 8–16 cm above the floor** | `03_morphs_rig_and_breed_gaits.py:838-847, 914-919, 929-963, 979-980, 1009-1010, 1036-1037, 1049-1050, 1066-1067, 1079-1080` + FK verification (§4) | Seated/napping tails hover rigidly off the oak floor; turning cat freezes ears at `(0,0,0)`; `Walk_Brisk` lacks a `?`-hook; `Walk_Cobby` droops `-70.2°` |
| 5 | **P1 Medium** | **Rest-pose asymmetry, kinked tail chain, hard skin cutoff & non-uniform scale shear** | `v3_landmarks.json:27-78`, `03_morphs_rig_and_breed_gaits.py:488, 578`, `build_v3_studio_card.py:1664` | Ears misaligned `6.9°` splay / `5.4°` pitch at rest; tail permanently bends `+48.1 mm` left with a `Tail5` yaw kink; `Tail1` `(s,1,s)` scale shears rotated children `Tail2..6`; underside of tail root creases at `z=0.270 m` |

---

## 2. Timestamped Real-Cat Video Reference Notes

Observed directly via `view_file` across the 4 assigned reference clips:

### `cat_grooming.webm` (`00:00–01:18`)
- **`00:00–00:08`:** Tail is tightly **C-wrapped around the right haunch and hind paws**, flush on the mat as a compact anchor. Ears rest softly lateral-back (~25°–35° outward), rotating subtly as the head twists toward the shoulder (`00:03–00:07`).
- **`00:09–00:31`:** **Unilateral reflexive ear pinning.** On every forepaw wipe over the right cheek/ear (`00:09, 00:13–00:14, 00:18–00:22, 00:25–00:29`), the **right (wiped) ear folds flat/downward** to protect the pinna while the **left ear stays upright/forward**. Distal 2–3 tail segments make subtle involuntary micro-curls upward/inward against the leg (`00:15, 00:21, 00:27`) without lifting the proximal tail off the mat.
- **`00:32–00:34`:** **Alert freeze-and-look interrupt.** Both ears snap upright and forward in ~0.2 s toward off-camera left stimulus, pinna cups opening directly at the sound source.
- **`00:35–00:54`:** Unilateral pin resumes cleanly (`00:36–00:38, 00:44–00:46, 00:50–00:53`) while opposite ear maintains ~30°–40° listening angle.
- **`00:55–01:18`:** Flank grooming keeps ears splayed laterally back ~30°–45° for rear acoustic watch while tail remains anchored on the mat around hind paws (`00:55–01:02`).

### `cat_play.webm` (`00:00–00:25`)
- **`00:01–00:03`:** Rapid transition from low curved approach (`00:01`) to a **high question-mark / inverted-J curve** (`00:02–00:03`) showing high-arousal playful curiosity. Ears lock sharply forward ("hunting V") aimed straight at prey.
- **`00:04`:** Head drops to sniff/grab; tail snaps rapidly as hip lowers; ears tilt forward-down protecting face while focusing close.
- **`00:05–00:08`:** **Violent counterbalance whips & defensive play flare.** Pivoting right (`00:05`), tail whips low and wide left along the ground to oppose hip torque; tumbling (`00:06`), tail shoots radially outward opposing body roll; rebounding upward (`00:07`), tail spikes vertical for pitch balance and curls into a tight hook (`00:08`) during left-paw swipe while ears **flare sideways/back** (mini airplane defensive reflex).
- **`00:09–00:13`:** Seated pause with tail curled loosely near flank. At `00:11–00:12`, head snaps to background sound while **ears swivel sharply backward-left** toward the sound, snapping forward to prey at `00:13`.
- **`00:14`:** Re-crouch locks ears forward in tight V.
- **`00:15–00:16`:** Rearing up (`00:15`), tail drops horizontal-low behind rump as a counterweight base; spinning (`00:16`), tail sweeps dramatically outward along the turn arc.
- **`00:17–00:25`:** Tail silhouette shifts across **vertical arch (`00:17`), forward hook (`00:18–00:19`), low floor whip (`00:20`), paused `?`-hook (`00:21–00:22`), elevated stalk (`00:23–00:24`), and horizontal lunge (`00:25`)** — full elevation reversals happen in `<0.5–1.0 s`.

### `cat_walking_black.webm` (`00:00–00:18`)
- **`00:00–00:04`:** Friendly greeting meow walk. Tail stands **vertical (75°–90°)** with a plush soft tip curve leaning slightly forward/sideways, swaying smoothly side-to-side with **phase lag behind hip sway** (`00:02–00:04`). Ears stay forward-upright, gently tilting outward (`00:03–00:04`).
- **`00:05–00:08`:** Standing scan right (`00:05–00:06`) then left (`00:07–00:08`). Even stationary, the vertical greeting tail **curls tightly into a `?`-hook tip** (`00:06`), unfurling smoothly (`00:07–00:08`). At `00:07`, **asymmetric ear radar**: left ear tracks slightly toward camera/side while head looks back-left.
- **`00:09–00:14`:** Resumes approach meowing (`00:09–00:11`, vertical pole). At `00:12–00:13`, sharp head turn right triggers a **left counter-curving J-hook** opposing the turn, then resolves into a smooth travelling S-wave (`00:14–00:18`).
- **`00:17–00:18`:** Passing camera, high ~80° tail flexes softly backward at the distal third — flexible segmented spline, never a rigid rod pivoting at the sacrum.

### `cat_looking_lotti.webm` (`00:00–00:52`)
- Curled resting cat (tail tucked behind body out of sight). Masterclass in **asymmetric attack/decay ear-radar dynamics**:
- **`00:00–00:06`:** Relaxed resting ears sit softly forward-lateral (~25°–35° outward yaw).
- **`00:07–00:09`:** Alert shift snaps **both ears sharply upright and inward-forward** in ~0.2 s, narrowing lateral splay.
- **`00:10–00:13`:** **Independent relaxation**: cat's right ear (viewer-left) rotates slightly further outward/back while left ear holds position.
- **`00:24–00:30`:** Small unilateral micro-twitches and yaw deltas tracking off-camera sound.
- **`00:32–00:36`:** Peak startle/alertness: **maximum upright pitch + tight inward cup** aiming pinnae straight ahead, synchronized with widened eyes and raised chin.
- **`00:37–00:40`:** Relaxation decay takes **~2.0 s** — roughly **8–10x slower** than the ~0.2 s snap-up!
- **`00:42–00:46`:** Second alert flare with **strong bilateral asymmetry** at `00:46`: cat's left ear swivels outward-forward toward viewer-right stimulus while right ear aims straight ahead.
- **`00:48–00:52`:** Settles back into asymmetric watchful listening.

---

## 3. Code-Cited Defect Audit by Layer

### 3.1 Rig Geometry, Local Axes, Rest Pose & Skinning (`03_morphs_rig_and_breed_gaits.py`, `v3_landmarks.json`)

**Verified Bone Coordinate Conventions** (computed directly from `v3_landmarks.json` + `add_bone(..., align_x=WORLD_X)` at `03_morphs_rig_and_breed_gaits.py:437-441, 467-468, 494-502`):

> **Docstring Trap:** `03_morphs_rig_and_breed_gaits.py:457-458` documents `align_z=WORLD_Z` axes (Spine/Neck/Head, where `+rot.z` yaws LEFT). **`Ear_L/R` and `Tail1..6` instead use `align_x=WORLD_X`**, where local axes are completely different:

| Bone | Length (mm) | Rest World `+X` | Rest World `+Y` (bone axis) | Rest World `+Z` (front face) | `rot.x (+)` Effect | `rot.y (+)` Effect | `rot.z (+)` Effect |
|---|---|---|---|---|---|---|---|
| `Ear_L` | `55.6` | `(+0.86,+0.10,-0.50)` | `(+0.51,-0.17,+0.84)` | `(+0.00,-0.98,-0.20)` | Tip pitches **FORWARD** (`-Y`) | Pinna cup swivels **LEFT/OUTWARD** (`+X`) | Tip tilts **INWARD/UP** (`-X`) |
| `Ear_R` | `54.4` | `(+0.92,-0.11,+0.38)` | `(-0.39,-0.27,+0.88)` | `(+0.00,-0.96,-0.29)` | Tip pitches **FORWARD** (`-Y`) | Pinna cup swivels **INWARD/LEFT** (`+X`) | Tip tilts **OUTWARD/DOWN** (`-X`) |
| `Tail1..6` | `235.6` total | `~(+1,0,0)` | Back `+Y`, Up `+Z` (37°→83°) | Forward `-Y` | Tip bends **FORWARD/UP** (`+Z`→`-Y`) | Axial twist/roll | Tip swings **RIGHT** (`-X`) |

**Specific Rig & Skinning Defects:**
1. **Asymmetric Ear Rest Pose (`v3_landmarks.json:27-46`, `03_morphs_rig_and_breed_gaits.py:467-468`):**
   - `Ear_L`: `55.6 mm`, `+11.5°` forward tilt, **`+31.0°` outward lateral splay**.
   - `Ear_R`: `54.4 mm`, `+16.9°` forward tilt, **`+24.1°` outward lateral splay**.
   - Baked **`6.9°` lateral splay mismatch** and **`5.4°` pitch mismatch** — makes neutral poses look subtly crooked even when clips keyframe `(0,0,0)`.
2. **Rigid Single-Bone Ear (No Base-Fold Morph):**
   - One rigid bone (`Ear_L`, `Ear_R`) with `fc_obj` ear cards bound `100%` rigidly (`03_morphs_rig_and_breed_gaits.py:661-664`).
   - Real cats fold/flatten ears along the lateral-base crease (scapha flattening) during airplane/defensive/groom pins; rotating one rigid bone downward past ~38°–45° risks clipping the medial ear base edge into the skull crown.
3. **Asymmetric, Short & Kinked Tail Rest Chain (`v3_landmarks.json:47-78`, `03_morphs_rig_and_breed_gaits.py:488-502`):**
   - Despite comment `"100% Symmetrical"` (`:414`), `t_chain[0]` is `(0.012, 0.172, 0.272)` (**`+12 mm` off midline**), and `tail_lm[5]` ends at **`(+48.1, +250.4, +474.8) mm`** (**`+48.1 mm` left of midline**).
   - Segment elevations & yaw offsets:
     - `Tail1`: `38.8 mm`, elev `+37.0°`, yaw `+35.2°`
     - `Tail2`: `30.5 mm`, elev `+47.0°`, yaw `+8.5°`
     - `Tail3`: `40.1 mm`, elev `+65.1°`, yaw `+37.4°`
     - `Tail4`: `50.5 mm`, elev `+77.1°`, yaw `+44.0°`
     - `Tail5`: `47.2 mm`, elev `+82.9°`, yaw **`-122.7°`** (rest-pose kink reversing forward/right)
     - `Tail6`: `28.7 mm`, elev `+59.9°`, yaw `+8.2°`
   - Total length is **`235.6 mm`** (short vs adult domestic cat `260–300 mm`), baked pointing almost straight up (`~80°`), so any horizontal/sleeping pose must fight huge rest-pose pitch deltas (`-56°` to `-110°`).
4. **Hard Plane Tail-Root Skinning Cutoff (`03_morphs_rig_and_breed_gaits.py:578, 597-598`):**
   - `is_tail = (v_pos[:, 2] > 0.270) & (v_pos[:, 1] > 0.160)` applies `+10.0` (`INF`) distance penalty on vertices below `z=0.270 m` or forward of `y=0.160 m`.
   - Since `Tail1.head` sits at **`z=0.272 m`**, **only `2 mm` below the pivot** is forced 100% onto `Pelvis`! Pitching `Tail1` down `-48°` (`Sit_Loaf`) or `-56°` (`Flop_Melt`) or tucking underneath creates a hard crease/tear under the tail base.
5. **No Ear/Tail Emotional Shape Keys (`03_morphs_rig_and_breed_gaits.py:225-230, 394-404`):**
   - Shape keys contain only 4 breed sculpts (`Morph_CobbyBSH`, `Morph_DollPersian`, `Morph_RegalRagdoll`, `Morph_SleekTabby`). Zero `Morph_TailPuff` (piloerection) and zero `Morph_EarFold_L/R` (crease flatten).
6. **Non-Uniform Parent Scale Shear on `Tail1` (`build_v3_studio_card.py:1664`):**
   - `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` (`1.16` Persian, `1.14` Ragdoll, `0.92` Tabby) leaves bone-axis `Y=1.0` and scales `X/Z` only.
   - Because `Tail2..Tail6` are children of `Tail1`, every rotated distal tail segment inherits an **anisotropic shear matrix**, warping cross-sections into ovals that squash/stretch dynamically as the tail curves.

### 3.2 Baked Animation Clips (`03_morphs_rig_and_breed_gaits.py`)

**Universal Clip Defects:**
- **`Ear_L/R.rotation_euler.y` (pinna cup swivel) = `0.0°` in ALL 9 clips.** The single most iconic feline ear-radar DOF is never animated once.
- **`Tail1..6.rotation_euler.y` = `0.0°` in ALL 9 clips.** Zero axial roll/twist.
- **Zero `AirplaneEars`, `Alert`, `AnnoyedTipFlick`, `FloorThump`, `StalkLow`, `GroomEarPin`, `RetreatTuck`, `ExciteQuiver`, or `GreetHook` clips or additive pose tracks.**

**Per-Clip Audit & Exact Forward-Kinematics Tail Positions (`Pelvis` → `Tail1..6`, floor = `z = 0.0`):**

| Clip (Lines) | Ear Behavior | Tail Pitch Sum / Yaw Sum | Tip World Pos `(X, Y, Z)` m | Tail Z Range (m) | Specific Defect |
|---|---|---|---|---|---|
| `Walk_Plush` (`:838-847, :870-874`) | Constant `rx=-2.5°`, symmetric `rz=∓2.5°·sway` | `Σrx=-31.2°`, `Σrz=0°` (sine) | `(+0.051, +0.323, +0.420)` | `[0.257, 0.420]` | No forward `?`-hook; tiny symmetric ear flare; in-phase `bob` on all bones (no tip lag) |
| `Walk_Cobby` (`:838-847, :875-879`) | Same static `-2.5°`, `∓2.5°·sway` | **`Σrx=-70.2°`**, `Σrz=0°` (sine) | `(+0.038, +0.383, +0.333)` | `[0.254, 0.337]` | **Drooped near-horizontal tail** reads tired/guarded during normal happy walk |
| `Walk_Brisk` (`:838-847, :880-884`) | Same static `-2.5°`, `∓2.5°·sway` | `Σrx=-7.8°`, `Σrz=0°` (sine) | `(+0.050, +0.270, +0.452)` | `[0.256, 0.452]` | Stiff vertical pole curving slightly **backward** (no forward `+rx` tip hook on `Tail4..6`) |
| `Idle_LookAround` (`:903-919`) | `Ear_L` flicks at `ph=0.16`, `Ear_R` at `ph=0.62`, **both identical `rx=+12°`, `rz=∓9°`** | `rx` sin(2t), `rz` sin(t) | Upright ~`+0.47 m` | — | **Uncorrelated ear flicks**: at `ph=0.16`, `look_yaw=-32.8°` (right) yet `Ear_L` flicks! Zero `ry` pinna swivel; no bilateral startle/relax curve |
| `Turn_Step` (`:929-963`) | **OMITTED — ears reset to `(0, 0, 0)`!** | `Σrx=-37.5°`, `Σrz=sin(t)` | `(+0.050, +0.337, +0.407)` | `[0.257, 0.407]` | Ears freeze dead rigid during turns; tail wags generically instead of whipping **opposite** turn direction |
| `Eat_Drink` (`:979-984`) | **STATIC CONSTANT** `(-4.0°, 0°, ∓4.0°)` for entire 3.0 s | `Σrx=-46.5°`, `Σrz=sin(t)` | `(+0.047, +0.324, +0.392)` | `[0.247, 0.392]` | Ears frozen like plastic for 90 frames; zero background listening radar while head is in bowl |
| `Happy_Purr` (`:1009-1014`) | **STATIC CONSTANT** `(-4.0°, 0°, ∓4.0°)` — **identical to `Eat_Drink`!** | `Σrx=+15.0°`, `Σrz=sin(2t)` | `(+0.049, +0.236, +0.467)` | `[0.264, 0.467]` | Frozen ears identical to eating; no soft affectionate ear cup or distal excitement quiver |
| `Sit_Loaf` (`:1036-1037, :1049-1050`) | `rx=-2.5°`, symmetric `rz=∓3.0°·sway` | `Σrx=-64.0°`, `Σrz=+114.0°` | **`(-0.147, +0.286, +0.118)`** | **`[0.084, 0.145]`** | **Tail FLOATS 8.4–14.5 cm above floor** and swings behind rump (`y=+0.286 m`) instead of tightly wrapping forward around paws on the floor! |
| `Flop_Melt` (`:1066-1067, :1079-1080`) | **STATIC CONSTANT** `(-5.0°, 0°, ∓5.0°)` for entire 4.0 s | `Σrx=-68.0°`, `Σrz=+138.0°` | **`(-0.146, +0.218, +0.163)`** | **`[0.112, 0.163]`** | **Tail FLOATS 11.2–16.3 cm above floor — tip curves UP off the ground during sleep**, waving `±4.5°` in mid-air! Zero ear radar in light nap |

### 3.3 Rust Biomechanics Simulation (`crates/cat-core/src/biomechanics.rs`)

While `biomechanics.rs` establishes solid critically damped springs (`DampedSpring`, `:17-58`) and good unit-tested ethology foundations, it has **8 structural defects**:

1. **1-DOF Ear Model + Bilateral-Only Flatten (`biomechanics.rs:101-103, 234-236, 480-566`):**
   - Stores only scalar `ear_left`, `ear_right` (`[-1, 1]`) and shared `ear_flatten` (`[0, 1]`). Cannot separately command pitch (`rx`), pinna swivel (`ry`), lateral splay (`rz`), or **unilateral ear flatten** (`GroomFace` at `:490-491` wrongly sets tiny bilateral `0.12` instead of pinning only the wiped ear ~`0.85`!).
2. **Broken Toy Ear Tracking (`biomechanics.rs:526-528`):**
   - Outputs identical `(az * 0.75, az * 0.75)` ignoring `facing_right`, `cat_yaw`, vertical `toy_y`, and hunting-V inward cupping. Real cats aim *both* pinnae forward-inward at prey (`cat_play.webm` `00:02–00:03, 00:14`) and briefly flare sideways/back on bat impact (`00:08, 00:18`).
3. **2D Pointer Radar Without Heading, Verticality, or Habituation (`biomechanics.rs:530-558`):**
   - Uses screen `ptr_horiz = pointer_x - cat_x`, ignoring `facing_right`, 3D `cat_yaw`, and `ptr_vert`.
   - `pointer_audible` (`:533-536`) triggers on **static proximity** (`pointer_dist < 0.45`) even when `pointer_speed == 0.0`! Real cats quickly habituate and disengage from motionless objects.
   - Symmetric spring stiffness `omega = 26.0` (`:564-565`) both snaps up **and** drops down in ~0.15 s, missing the **~8–10x slower relaxation decay (`~1.5–2.2 s`)** seen in `cat_looking_lotti.webm` (`00:37–00:40`).
   - Zero discrete acoustic stimulus channel (floor click, bowl clink, voice/meow, toy bounce) and zero fast `ear_flick` impulse (`80–140 ms`).
4. **Tail Scalar Collapse (`biomechanics.rs:105-108, 598-621`):**
   - `self.tail_sway_amp.pos * wave + rem_flick` collapses 6 articulated joints into one global scalar. Cannot encode:
     - **Base-to-tip phase wave** vs **tip-only twitch** (proximal joints stationary!).
     - **Excitement tip quiver** (`9–13 Hz` micro-rattle at vertical pose).
     - **Floor thump** (lift + gravity slam + damped bounce onto `z=0`).
     - **`tanh`-only lash (`:608-612`):** clips a symmetric sine wave instead of asymmetric snap/return lashing.
5. **Velocity Completely Ignored (`biomechanics.rs:67-68, 222-223`):**
   - `input.vx` and `input.vy` are copied straight to `CatVisualSnapshot` and **never read anywhere** in `step_ears`, `step_tail`, or `step_body_tension`. Zero angular velocity `omega_yaw` or acceleration input exists for counterbalance tail whips during turns/pounces.
6. **Missing Tail Behavioral States (`biomechanics.rs:832-943`):**
   - `PlayStalk` (`:856-859, 932-935`) produces continuous `0.55 Hz` sine wag instead of crouched rigid tail + sporadic twitch bursts.
   - `Retreat` (`:850, 882-894`) drops elevation to `0.18` with `puff = 0.76` but leaves `curl = 0.36` neutral (fails to tuck sharply under belly!).
   - `Eat` / `Drink` / `Groom` / `Turn` fall through to generic valence-based defaults (`:870, :941`).
   - `Happy_Purr` has no tip-quiver flag.
   - `tail_curl` (`[0, 1]`) has no sign/axis distinguishing forward `?`-hook (`+rx`), ventral tuck (`-rx`), and lateral paw-wrap (`±rz`, plus no `tail_wrap_side`).
7. **Unconsumed `tail_puff` (`biomechanics.rs:896-908`):**
   - Computes piloerection `0.02 → 0.76` (`Retreat` / `overstim_stage >= 4`), yet zero geometry/shader path reads it anywhere in the repo or web card.
8. **Contract Tests to Preserve (`biomechanics.rs:1340-1349, 1490`, `save.rs:1538-1555`, `soak_30_days.rs:755-762`):**
   - Existing unit/soak tests assert `tail_elevation ∈ [0.80, 0.92]` and `tail_curl ∈ [0.58, 0.72]` on greeting, `ear_right_angle > 0.20` on `LightNrem` right stimulus, and exact JSON field names (`ear_flatten`, `ear_left_angle`, `ear_right_angle`, `tail_curl`, `tail_elevation`, `tail_puff`, `tail_sway`). **Keep all 7 fields backward-compatible and add new fields alongside them.**

### 3.4 Desktop Runtime (`crates/cat-desktop/src/game.rs`, `skeleton.rs`)

- **`game.rs:371-376`:** Reads only `(snap.cat.anchor, snap.cat.posture)` from `self.sim.snapshot()` — **drops** all 7 ear/tail channels plus `overstim_stage`, `rem_twitch`, `back_skin_ripple`, and `body_tension`.
- **`game.rs:159, 201`:** Calls `sim.set_pointer(0.5, 0.5, ...)` only on pet start/stop — **zero live cursor position/speed tracking** anywhere in `game.rs`.
- **`game.rs:445, 466`:** Uses `"Walk"` even during in-place pivot turns — lacks `"Turn_Step"` and angular-velocity tail counterbalance!
- **`skeleton.rs:70-138`:** `compute_skin_matrices` evaluates pure clip channels with **zero additive procedural bone-override hook** (`Ear_L/R`, `Tail1..6`) and zero post-clip floor-contact constraint.

### 3.5 Web 3D Studio Card (`build_v3_studio_card.py`)

- **`build_v3_studio_card.py:1546-1558`:** Reads `snap` from WASM only for `audio.update(snap)`, HUD bars, and `formatMood()`. Never inspects `snap.cat.ear_*`, `snap.cat.tail_*`, `overstim_stage`, `rem_twitch`, or `body_tension`.
- **`build_v3_studio_card.py:1654-1701`:** Implements clean undo-before-mixer procedural deltas for **only** `Head`, `Neck2`, `Eyelid_L`, and `Eyelid_R`. **`Ear_L`, `Ear_R`, and `Tail2..6` are untouched.**
- **`build_v3_studio_card.py:1664`:** Non-uniform `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` shears rotated child bones `Tail2..6`.
- **`build_v3_studio_card.py:1129-1132`:** `pointermove` updates only local `mouseNdcX/Y`; never computes world cursor azimuth/velocity or pushes to `wasm.cat_set_pointer(...)`.
- **`build_v3_studio_card.py:1602-1613`:** Constant `turnRate` (`2.55` / `3.3 rad/s`) feeds zero angular-velocity whip to `Tail1..6` and zero ear lead into the turn.
- **`build_v3_studio_card.py:817-854`:** CSP JS fallback `createCspSafeCatBrain()` discards `_x, _y, _sp` and outputs zero ear/tail fields.
- **`build_v3_studio_card.py:1679`:** Head gaze skips `Eat_Drink` and `Flop_Melt` — future ear radar **must not** be placed inside that `if`, because real cats keep ears active while eating, grooming, and light-sleeping!
- **`build_v3_studio_card.py:1511-1520`:** `formatMood()` omits alert, curious, annoyed, overstimulated, stalking, and retreat states.

---

## 4. Complete Procedural Ear Emotional & Acoustic Vocabulary Spec

### 4.1 Rig Prerequisites
1. **Symmetrize rest ears** in `03_morphs_rig_and_breed_gaits.py` so `Ear_L` and `Ear_R` mirror exactly (`±26°` outward splay, `+13°` forward pitch, `55 mm` length) — zero baked crookedness.
2. **Add `Morph_EarFold_L` and `Morph_EarFold_R` shape keys** (optional Tier-2 polish, recommended): collapse lateral margin & flatten pinna cup along base crease by 6–9 mm as `fold ∈ [0, 1]` drives past `0.45`, preventing skull clipping during full airplane/groom pins.
3. **Neutralize baked ear tracks** in procedural mode (keep tiny breathing baseline only; clear static constant overrides in `Eat_Drink`, `Happy_Purr`, `Flop_Melt`, and add `Ear_L/R` to `Turn_Step`), letting the runtime solver own emotional & acoustic ear pose cleanly.
4. **Canonical Per-Ear Additive State (Euler XYZ in `align_x=WORLD_X` local frame, mirrored cleanly for `R`):**
   - `pitch_x` (deg): `+` forward alert, `−` pinned back
   - `swivel_y` (deg): **sign normalized as `outward_swivel >= 0`** (`Ear_L.ry = +outward`, `Ear_R.ry = -outward`) so `+90°` always turns the pinna cup sideways-outward and `+155°` aims it rearward!
   - `splay_z` (deg): **sign normalized as `outward_splay >= 0`** (`Ear_L.rz = -splay`, `Ear_R.rz = +splay`) so `+` tilts the tip sideways-downward toward horizontal (airplane/pin) and `−` pulls upright/inward (alert V)!
   - `fold` (`0..1`): optional crease shape key weight.

### 4.2 Exact 9-State Ear Pose Matrix (Normalized Per-Ear Angles in Degrees)

| State / Emotion | `pitch_x` (+fwd/−back) | `outward_swivel_y` (+out/rear) | `outward_splay_z` (+flat/−upright) | `fold` | Attack `ω` (≈settle) | Decay `ω` (≈settle) | Video / Trigger Source |
|---|---|---|---|---|---|---|---|
| **1. Alert / Startle / Hunting V** | `+10°` to `+14°` | `0°` (cup locked ahead) | `−8°` to `−12°` (narrow V) | `0.00` | `28.0` (`~0.16 s`) | `3.2` (`~1.5 s`) | `cat_looking_lotti` `00:32–00:36`; `cat_play` `00:02, 00:14` |
| **2. Neutral Relaxed** | `0°` | `+12°` to `+18°` | `0°` to `+5°` | `0.00` | `6.0` (`~0.75 s`) | `4.0` (`~1.1 s`) | `cat_looking_lotti` `00:00–00:06` |
| **3. Unilateral Radar (Acoustic)** | Tracked `[-18°, +10°]` | Tracked `[0°, +135°]` | Tracked `[−6°, +14°]` | `0.00` | `24.0` (`~0.19 s`) | `3.0` (`~1.6 s`) | `cat_looking_lotti` `00:10–00:13, 00:46`; `cat_walking_black` `00:07` |
| **4. Mild Irritation (`overstim 1–2`)** | `−10°` to `−18°` | `+45°` to `+75°` | `+14°` to `+24°` | `0.20` | `18.0` (`~0.25 s`) | `5.5` (`~0.8 s`) | Early warning sideways tilt |
| **5. Full Airplane (`overstim 3–6` / Retreat)** | `−22°` to `−36°` | `+95°` to `+130°` | **`+36°` to `+52°`** | `0.75–1.0` | `30.0` (`~0.15 s`) | `5.0` (`~0.9 s`) | Defensive flat silhouette |
| **6. Play-Bat Defensive Flare** | `−12°` | `+60°` to `+80°` | `+22°` to `+30°` | `0.35` | `32.0` (`~0.14 s`) | `8.0` (`~0.55 s`) | `cat_play` `00:08, 00:18` |
| **7. Grooming Unilateral Pin** | Wiped: `−28°` / Other: `+4°` | Wiped: `+70°` / Other: `+18°` | Wiped: **`+48°`** / Other: `+2°` | Wiped: `0.9` | `26.0` (`~0.17 s`) | `14.0` (`~0.32 s`) | `cat_grooming` `00:09–00:53` (`groom_side`) |
| **8. Affectionate Purr / Chin Pet** | `−4°` | `+25°` to `+35°` | `+8°` to `+14°` | `0.05` | `5.0` (`~0.9 s`) | `4.0` (`~1.1 s`) | Softened slightly outward-back, never rigid |
| **9. Light-NREM Guard / Deep-REM Twitch** | Light: `−6°` + radar×0.55; REM: burst | Light: `+35°` + radar | Light: `+10°`; REM: `±12°` burst | `0.00` | Light: `14.0`; REM: `34.0` | `2.6` (`~1.9 s`) | `cat_grooming` `00:32`; REM twitch burst |

### 4.3 Independent Unilateral Ear-Radar & Flick Math

Compute stimulus bearing **in the Head's world frame** (never raw 2D screen `pointer_x - cat_x`!):

```text
head_fwd   = normalize(Head.world_forward_xz_pitch)
to_stim    = normalize(stim_world_pos - Head.world_pos)
az         = atan2(dot(to_stim, head_left), dot(to_stim, head_fwd))  // ∈ [-π, +π], + = cat's LEFT
el         = asin(clamp(dot(to_stim, head_up), -1, 1))                // ∈ [-π/2, +π/2]
```

**Salience & Habituation Gate** (eliminates zombie cursor lock):
- Continuous motion salience: `s_ptr = smoothstep(0.06, 0.45, pointer_speed_mps) * exp(-dist / 1.4)`.
- **Habituation decay:** If `|pointer_vel| < 0.03 m/s` for `t_still > 0.6 s`, decay `interest *= exp(-(t_still - 0.6) / 1.1)` so a parked mouse releases the ear within ~2 s.
- **Discrete acoustic impulses** (`SoundEvent { pos, intensity, age }`: floor click, bowl clink, toy bounce, pet contact, off-screen noise): instantaneous `priority = 1.0`, holds radar lock for `0.6–1.4 s` then decays.

**Ipsilateral vs Contralateral Pinna Swivel** (for stimulus at azimuth `az`, `+` = left):
- **Left ear** (ipsilateral when `az > 0`, contralateral when `az < 0`):
  - If `az >= 0` (same side / behind-left): `outward_swivel_L = clamp(deg(|az|) * 0.92, 0, 140)`, `pitch_L = 10° * cos(az)`
  - If `az < 0` (across midline right): `outward_swivel_L = clamp(12° - deg(|az|) * 0.10, 0, 18)` (stays mostly forward, slightly relaxes outward — matches `cat_looking_lotti` `00:46`!)
- **Right ear**: exact mirror replacing `az` with `-az`.
- **Elevation coupling:** `pitch_x += clamp(deg(el) * 0.22, -6°, +8°)`; `splay_z -= clamp(deg(el) * 0.14, -4°, +5°)` (overhead sound perks tips taller/narrower!).
- **Asymmetric Attack/Decay Spring** (replaces symmetric `omega=26.0` in `biomechanics.rs:564-565`):
  ```text
  alert_metric = |target_swivel| + 2.0 * max(0, target_pitch) + 1.5 * target_flatten
  cur_metric   = |cur_swivel|    + 2.0 * max(0, cur_pitch)    + 1.5 * cur_flatten
  omega = (alert_metric > cur_metric) ? attack_omega : decay_omega  // e.g. 24.0 vs 3.0!
  ```
- **Stochastic Unilateral Ear-Flick Impulse** (dust/tickle/mild annoyance/touch):
  - Triggered by `ear_touch`, `overstim_stage 1–2`, or random `7–18 s` awake / `4–9 s` light-nap interval.
  - Waveform over `dur = 0.11 s`: `f(u) = sin(π * u)^1.6` adds `pitch_x = -26° * f`, `outward_splay_z = +34° * f`, `outward_swivel_y = +38° * f` to **one** ear only (fast crisp flick, zero mirrored twin!).
- **Priority Arbiter (Highest Wins, Soft Blend):**
  `1. GroomFace unilateral pin (wiped ear only)` → `2. Full Airplane (overstim ≥ 3 / Retreat)` → `3. Discrete Acoustic Impulse / Startle` → `4. Active Toy Hunting-V` → `5. Dynamic Turn Lead (ear leads yaw 0.15 s ahead)` → `6. Moving Cursor Radar (with habituation)` → `7. Head-Scan Asymmetric Idle Listening / Light-NREM Guard`.

---

## 5. Complete Procedural Tail Emotional & Silhouette Vocabulary Spec

### 5.1 Rig & Shader Prerequisites
1. **Straighten & lengthen tail chain** in `03_morphs_rig_and_breed_gaits.py`:
   - Center `t_chain[0]` on `X = 0.0` (fix `+0.012 m` offset), eliminate `+48.1 mm` rest lean and `Tail5` `-122.7°` yaw kink.
   - Standardize **neutral horizontal-back rest pose** (or smooth `+25°` base rise) with total bone length `270 mm` across 6 evenly spaced `45 mm` segments (`Tail1..Tail6`). *Why horizontal rest?* Cuts peak pose deltas in half across upright `?`-hook (`+65°`), horizontal stalk (`0°`), belly tuck (`-60°`), and floor wrap (`-20°`), dramatically reducing skinning stretch and Euler gimbal edge cases!
2. **Smooth tail-root skin weights (`03_morphs_rig_and_breed_gaits.py:578`):**
   - Replace hard plane `is_tail = (z > 0.270) & (y > 0.160)` with a **capsule-distance + smoothstep blend** centered on `Tail1.head` (`r_blend = 0.042 m`), allowing smooth weight falloff `Pelvis ↔ Tail1` below the tail base so deep tucks and seated floor wraps never crease.
3. **Eliminate `Tail1` `(s, 1.0, s)` shear (`build_v3_studio_card.py:1664`):**
   - Delete `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)`.
   - Replace breed plume & dynamic piloerection (`tail_puff`) with **vertex-shader radial normal expansion** along `tail_mask` (`uTailPuff` + breed base fluff) + `Cat_FurCards` `uCardZones.z` scaling (`1.0 → 1.95` radial flare on `Retreat` / `overstim >= 4`) — zero child-bone shear! Breed tail *length* varies cleanly via `uniform` bone translation offsets along `Tail2..6` local `+Y` (or uniform root length morph), never anisotropic `Tail1` X/Z scaling.

### 5.2 Complete 12-Silhouette Tail Vocabulary Table

Angles are **cumulative-relative per-joint additive deltas in degrees** measured from a **straight horizontal-back rest chain** (`0°` = straight back along `-fwd`). `rx (+)` bends UP / forward over back; `rx (-)` bends DOWN / under belly; `rz (+)` swings tip RIGHT (`-X`), `rz (-)` swings LEFT (`+X`). `wrap_s ∈ {-1, +1}` selects left/right wrap side.

| # | Silhouette / State | `Tail1..Tail6` Base `rx` (deg) | `Tail1..Tail6` Base `rz` (deg) | Dynamic Motion / Tip Waveform | `tail_puff` | Floor Contact | Trigger / Video Ref |
|---|---|---|---|---|---|---|---|
| 1 | **Greeting Vertical `?`-Hook** | `[+42, +26, +12, +4, +14, +22]` (stem ~80°–88°, tip hooks **forward** `+36°`!) | `[0,0,0,0,0,0]` | Gentle travelling S-wave `0.75 Hz`, `±3°..±9°`, phase lag `0.48 rad/j` | `0.05` | Free | `SeekPlayer`, `BegAtBowl`, happy walk (`cat_walking_black` `00:01–00:18`, `cat_play` `00:02–00:03`) |
| 2 | **Quivering Excitement** | `[+46, +28, +14, +2, +4, +6]` (ramrod ~90°!) | `[0,0,0,0,0,0]` | **`10.5 Hz` high-freq micro-quiver** on `Tail4..6` only (`±2.2°..±4.5°`), `1.2 s` burst | `0.10` | Free | Treat/food/greeting anticipation peak, `HeadBunt` |
| 3 | **Neutral Relaxed Walk** | `[+14, +8, +4, +2, +6, +8]` (gentle S/scoop ~35°–42° above horiz) | `[0,0,0,0,0,0]` | Phase-lagged hip counterbalance `rz: ±(4°+1.6°·i)·sin(t−0.52·i)` + vertical bob lag | `0.02` | Free | Default `Walk_Plush/Cobby/Brisk` (fixes `Walk_Cobby`'s `-70°` droop!) |
| 4 | **Slow Irritated Tip-Flick** | Posture-locked (`Tail1..3` **rigidly still!**) | Posture-locked (`Tail1..3` = `0°`!) | **Distal-only `Tail4..6`** asymmetric snap-flick at `0.6–0.9 Hz`: fast `110 ms` whip `±28°` → `0.7 s` hold | `0.08` | Proximal clamped | `overstim_stage 1–2`, mild impatience |
| 5 | **Annoyed Side Lash / Whip** | `[+4, -2, -4, -2, 0, 0]` (low tense ~0° to −4°) | `[0,0,0,0,0,0]` | Full-chain whip `1.8–2.8 Hz`, asymmetric snap wave (`t_up=22%`, `t_hold=18%`, `t_ret=60%`), peak `±20°/j` distally | `0.30–0.58` | Free / graze | `overstim_stage 3–5`, `valence < -0.35` |
| 6 | **Annoyed Floor Thump** | Seated/lying base (`[-18, -10, -4, ...]`) + **vertical lift `+18°` → slam `0°`** | Slight side offset `±20°` | Ballistic thump every `0.9–1.8 s`: slow lift `0.32 s` → **`g`-accel slam `0.09 s`** → clamp `z=0.014 m` + `1` damped `3 mm` bounce | `0.15` | **Hard floor impact clamp** | `Loaf`/`Sit`/`Flop` while `overstim >= 2` or annoyed |
| 7 | **Low Swishing Stalk Tail** | `[-12, -8, -4, +2, +6, +8]` (low horizontal trailing, subtle tip lift) | `[0,0,0,0,0,0]` | Proximal stiff; **distal `Tail4..6` sporadic switch** (`±18°`, burst `0.4 s`, freeze `1.1–2.4 s`) | `0.12` | Clear `z >= 0.025 m` | `CrouchStalk`, `PlayStalk` (`cat_play` `00:25`) |
| 8 | **Tight Loaf Paw-Wrap** | `[-28, -12, +4, +2, 0, 0]` (slopes smoothly down to floor in 2 joints!) | `wrap_s * [24, 34, 36, 30, 22, 14]` (curves cleanly around flank & front paws!) | Still anchor; tiny tip curl `±3.5°` every `4–8 s` synced with breath/attention | `0.02` | **Grounded `z=0.014 m` on `Tail3..6`** | `Sit_Loaf`, `CurledBall` |
| 9 | **Sleep / Flop Grounded Rest** | `[-24, -10, +2, 0, 0, 0]` (melts flat onto floor immediately!) | `wrap_s * [18, 22, 14, 6, -4, -6]` (lazy loose S on oak floor) | Dead calm; `DeepRem` burst adds tip twitch `±9°` on `Tail5..6` only | `0.02` | **Grounded `z=0.014 m` on `Tail2..6`** | `Flop_Melt`, `SideSprawl`, `BellyUp` |
| 10 | **Fearful Tuck / Bottlebrush** | Tuck: `[-42, -32, -22, -8, +10, +16]` (under belly between hind legs!) / Startle arch: `[+52, +30, -8, -28, -24, -12]` (inverted U) | `[0,0,0,0,0,0]` | High-tension freeze (`tuck`) or brief puffed bristle wobble (`arch`) | **`0.78–1.00`** | Clear belly/floor | `Retreat` (`tuck`) vs sudden threat (`arch`) |
| 11 | **Grooming Anchor Wrap** | `[-26, -12, +4, +2, +6, +10]` (tucked tight to mat, tip slightly up) | `wrap_s * [26, 36, 34, 24, 18, 12]` | Proximal dead still; **involuntary `±7°` tip-curl pulses** on paw-wipe cadence | `0.02` | **Grounded `z=0.014 m` on `Tail2..5`** | `GroomFace` / `GroomFlank` (`cat_grooming` `00:00–01:02`) |
| 12 | **Dynamic Counterbalance Whip** | Additive pitch torque: `−clamp(a_fwd * 4.5, -18°, +18°)` | Additive yaw whip: **`−clamp(ω_yaw * 14.0 + α_yaw * 2.2, -34°, +34°)`** distributed `[0.35,0.28,0.18,0.10,0.06,0.03]` | Spring-delayed wave down chain (`τ = 0.045 s` per joint!) + rebound overshoot | `+0.08` on burst | Floor clamp active | Any turn (`Turn_Step`, walk arc), lunge, pounce (`cat_play` `00:05–00:08, 00:16, 00:20`, `cat_walking_black` `00:12–00:13`) |

---

## 6. Runtime Multi-Segment Secondary Motion & Floor-Clamp Solver

Run identically in **Rust (`cat-core` / `cat-desktop`)** and **Three.js (`build_v3_studio_card.py`)** after base clip evaluation and **before** skin matrix computation:

```text
// Inputs per frame (dt clamped to [0.001, 0.05]):
//   pose_profile: target rx[6], rz[6], puff, floor_mode, motion_mode
//   angular_vel_yaw (rad/s), angular_accel_yaw (rad/s^2), linear_accel_local (m/s^2)
//   groom_side ∈ {-1, 0, +1}, wrap_side ∈ {-1, +1}
//   base_world_pos, pelvis_world_matrix, cat_floor_y, tail_radius[6] (0.014..0.022 m scaled by puff)

// 1. Per-joint critically damped (slightly underdamped ζ=0.72..0.85 for whip!) spring chain
const OMEGA = [14.0, 12.0, 10.5, 9.2, 8.2, 7.5];  // softer toward tip -> organic lag!
const WHIP_W = [0.34, 0.26, 0.18, 0.11, 0.07, 0.04];

// 2. Dynamic counterbalance torque (opposes turn rotation & sudden lunge/stop!)
whip_rz_total = clamp(-omega_yaw * 14.0 - alpha_yaw * 2.2 - a_lat * 18.0, -45.0, +45.0);
// On forward start acceleration, tail dips slightly; on braking stop, tail arcs up/forward
whip_rx_total = clamp(-a_fwd * 14.0, -18.0, +22.0);

// 3. Motion waveform generator (chosen by TailMotionMode)
//    - SwayWave:       sin(2π * (phase - 0.08 * i))                     (greeting, walk)
//    - TipFlick:       proximal i<3 -> 0; i>=3 -> asymSnap(phase)       (mild irritation)
//    - ExciteQuiver:   proximal i<3 -> 0; i>=3 -> sin(2π * 10.5 * t)    (excitement rattle)
//    - AnnoyedLash:    asymWhip(phase - 0.07 * i)                       (fast snap, slow return)
//    - FloorThump:     lift ease-in 0.32s -> gravity drop 0.09s -> 1 bounce (lying annoyed)
//    - StalkSwitch:    i<3 -> 0; i>=3 -> gatedBurst(phase, duty=0.28)   (frozen pause + slow switch)

for i in 0..6:
    targ_rx[i] = profile.rx[i] + whip_rx_total * WHIP_W[i] + wave_rx(i)
    targ_rz[i] = profile.rz[i] + whip_rz_total * WHIP_W[i] + wave_rz(i)
    // Delay distal tracking via chain stiffness falloff (ζ = 0.78 for lively whip overshoot)
    step_spring_2nd_order(&mut tail_rx[i], targ_rx[i], OMEGA[i], zeta=0.78, dt)
    step_spring_2nd_order(&mut tail_rz[i], targ_rz[i], OMEGA[i], zeta=0.78, dt)

// 4. Analytical forward floor-plane & pelvis keep-out clamp (Tail1 -> Tail6)
//    Ensures Sit_Loaf, Flop_Melt, FloorThump, and Stalk never float OR penetrate oak floor!
for i in 0..6:
    apply_local_euler(Tail[i], tail_rx[i], 0, tail_rz[i])
    update_world_transform(Tail[i])
    min_y = cat_floor_y + tail_radius[i] * (1.0 + 0.35 * puff)
    tail_end_y = world_tail_tip_y(Tail[i])
    if tail_end_y < min_y:
        // Solve exact upward pitch delta Δrx so segment tip kisses floor plane cleanly!
        seg_len = bone_length[i]
        dy_needed = min_y - world_joint_head_y(Tail[i])
        target_elev = asin(clamp(dy_needed / seg_len, -0.99, 0.99))
        cur_elev    = asin(clamp((tail_end_y - world_joint_head_y(Tail[i])) / seg_len, -0.99, 0.99))
        // Keep floor-resting tail horizontally curved while sliding along the mat!
        apply_additive_rx(Tail[i], target_elev - cur_elev)
        update_world_transform(Tail[i])
    // Ellipsoidal haunch/thigh keep-out for Loaf/CurledBall wraps (push rz outward by wrap_side)
    push_outside_ellipsoid(Tail[i], pelvis_haunch_ellipsoid, wrap_side)
```

**Asymmetric Snap Waveform (`asymSnap(u)` for `u ∈ [0, 1)`):**
- `0.00 ≤ u < 0.14`: sharp snap `smoothstep(0, 0.14, u)` (`0 → +1` in ~`110 ms`)
- `0.14 ≤ u < 0.28`: brief peak tension hold `+1.0`
- `0.28 ≤ u < 0.50`: crisp return to opposite or center via `cos` ease
- `0.50 ≤ u < 1.00`: **dead still pause** (`0.0`) — real cats don't metronome!

**Zero-Accumulation Rule (Both Runtimes):**
- In `build_v3_studio_card.py`: extend the undo-before-mixer pattern at `:1654-1658` to save & restore `appliedEarL`, `appliedEarR`, and `appliedTail[0..5]` quaternions/Eulers **before** `mixer.update(dt)`, OR overwrite `Ear_L/R` & `Tail1..6` via `pose_weight` blending directly on top of neutral clip channels so crossfades never double-apply!
- In `crates/cat-desktop/src/skeleton.rs`: add `pub struct ProceduralOverlay` parameter (`compute_skin_matrices_with_overlay(&self, rig, &overlay)`) applying `Ear_L/R` and `Tail1..6` local rotations **after** clip blend (`lines 94-105`) and **before** `compute_world_matrix` (`line 118`), followed by the exact floor-clamp pass above.

---

## 7. Data Contract, Wiring & Verification Plan

### 7.1 Additive Snapshot Fields (`crates/cat-core/src/types.rs`, `biomechanics.rs`, `save.rs`)
Keep all 7 existing fields (`ear_left_angle`, `ear_right_angle`, `ear_flatten`, `tail_elevation`, `tail_sway`, `tail_curl`, `tail_puff`) **unchanged in name and valid range** so `biomechanics.rs:1340-1349, 1490`, `save.rs:1538-1555`, and `soak_30_days.rs:755-762` continue passing. Add:

| Field | Type / Range | Purpose |
|---|---|---|
| `ear_left_pitch`, `ear_right_pitch` | `f32` `[-1.0, 1.0]` | Normalized forward (`+`) / back (`−`) tilt (`[-36°, +14°]`) |
| `ear_left_swivel`, `ear_right_swivel` | `f32` `[0.0, 1.0]` | Normalized outward pinna cup rotation (`0°..140°`) — fixes dead `rot.y`! |
| `ear_left_flatten`, `ear_right_flatten` | `f32` `[0.0, 1.0]` | **Unilateral** airplane/groom flatten (replaces single bilateral limit) |
| `tail_mode` | `TailMotionMode` (`u8`) | `GreetHook`, `Quiver`, `NeutralWalk`, `TipFlick`, `AnnoyedLash`, `FloorThump`, `StalkSwitch`, `LoafWrap`, `SleepRest`, `FearTuck`, `StartleArch`, `GroomAnchor` |
| `tail_hook_curl` | `f32` `[-1.0, 1.0]` | Signed distal curvature: `+` forward `?`-hook, `−` ventral belly tuck |
| `tail_wrap_side` | `i8` (`-1` or `+1`) | Consistent left/right paw-wrap side for `Loaf`/`Sleep`/`Groom` |
| `tail_tip_impulse` | `f32` `[0.0, 1.0]` | Discrete flick / floor-thump / REM twitch trigger amplitude |
| `cat_yaw_rate` (input in `BiomechInput`) | `f32` (`rad/s`) | Drives dynamic counterbalance tail whip & turn-lead ear swivel |
| `acoustic_event` (input in `SensoryInput`) | `Option<AcousticStimulus>` | `{ x, y, z, intensity }` discrete sound stimulus (click, bowl, toy bounce) |

### 7.2 File-by-File Implementation Checklist
1. **`03_morphs_rig_and_breed_gaits.py`:** Symmetrize `Ear_L/R`; straighten/center/lengthen `Tail1..6` (`270 mm`, horizontal-back rest); replace `z > 0.270` hard cutoff with `smoothstep` radial blend; add `Morph_EarFold_L/R` & `Morph_TailPuff`; fix `Turn_Step` ears and ground `Sit_Loaf`/`Flop_Melt` baked fallback poses to floor `z=0.014 m`.
2. **`crates/cat-core/src/biomechanics.rs` + `types.rs` + `save.rs`:** Add per-ear 3-DOF springs with asymmetric `attack_omega`/`decay_omega`, pointer habituation, head-frame 3D azimuth/elevation radar, unilateral groom pin (`groom_side`), `ear_flick` impulse, `TailMotionMode` state machine, signed `tail_hook_curl`, `tail_wrap_side`, and `cat_yaw_rate` counterbalance coupling.
3. **`crates/cat-desktop/src/skeleton.rs` + `game.rs`:** Add `ProceduralOverlay` post-blend hook + floor-clamp pass; wire live cursor position/velocity (`sim.set_pointer`), `cat_yaw_rate`, `Turn_Step` clip, and all ear/tail snapshot fields + `tail_puff` shader uniform into the renderer.
4. **`build_v3_studio_card.py`:** Remove `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` shear hack; forward live `pointermove` (NDC raycast to studio floor/plane + velocity) and floor-click/toy-bounce acoustic impulses to WASM; mirror procedural Ear & 6-joint Tail solver + floor-clamp + `uTailPuff` fur expansion on **both** WASM and CSP-JS paths; keep ear radar active during `Eat_Drink`, `Flop_Melt` (Light-NREM), and `Groom`; enrich `formatMood()`.

### 7.3 Acceptance & Proof Tests
- **Ear radar asymmetry:** Stimulus at `+60°` left produces `outward_swivel_L > 45°`, `outward_swivel_R < 15°`, `|Δswivel| > 35°`; parked stationary cursor releases lock within `2.5 s`.
- **Asymmetric ear attack/decay:** Alert snap reaches 90% peak in `<= 0.25 s`; relaxation back to neutral takes `>= 1.2 s`.
- **Grooming unilateral pin:** During right-cheek wipe, `Ear_R` `outward_splay_z >= 40°` while `Ear_L` `outward_splay_z <= 10°`.
- **Airplane ears:** At `overstim_stage == 4`, both ears satisfy `pitch_x <= -20°` and `outward_splay_z >= 35°` with zero skull clipping in close-up screenshots.
- **Grounded tail contact:** In `Sit_Loaf`, `Flop_Melt`, and `FloorThump` contact phase, `Tail3..6` world `z` lies in `[0.012 m, 0.032 m]` (never floating `8–16 cm` above floor, never penetrating `< 0.0 m`).
- **Tail `?`-hook & curl polarity:** Greeting vertical tail achieves `Tail1..3` elevation `>= 72°` and forward distal hook (`Σrx(Tail4..6) >= +28°`); `Retreat` tucks downward (`Σrx <= -75°`) with `tail_puff >= 0.70` visibly expanding fur cards/shell radius.
- **Counterbalance whip sign:** Left turn (`ω_yaw > +1.5 rad/s`) swings `Tail2..6` right (`rz > +10°` cumulative), rebounding cleanly with zero jitter or shear distortion when `breed` changes from Ragdoll to Ginger Tabby.
