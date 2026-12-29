# Turning, Steering, Spine C/S-Bending & Natural Pathing Audit (`v3` → `v4`)

**Audit ID:** `07_turning_spine_flex_balance_audit` · **Scope:** Read/Watch-only audit (zero edits to `<REPO_ROOT>`).
**Primary Confidence:** `HIGH` (all source lines read directly, all 3 reference videos watched natively frame-by-frame, all slip/curvature/axis math verified via Python script). Pre-existing art/rig notes outside turning are cited in 1 line only where they directly warp turn geometry.

---

## 1. Sources Verified

| Source | Lines / Frames Checked | Evidence |
|---|---|---|
| `.../scratch/build_v3_studio_card.py` | Lines `1–1786` (full) | `HIGH` |
| `.../scratch/cat_3d_build/v3_cat_studio/03_morphs_rig_and_breed_gaits.py` | Lines `1–1209` (`pose_turn_step` `928–964`, `make_walk_pose_fn` `822–866`, rig `445–534`) | `HIGH` |
| `crates/cat-desktop/src/game.rs` | Lines `1–561` (full; `update_locomotion` `423–495`) | `HIGH` |
| `crates/cat-core/src/room.rs` | Lines `1–657` (full) | `HIGH` |
| Cross-checks: `brain.rs` (`1–250`, `470–640`, `680–780`, `900–1210`), `biomechanics.rs` (`1–260`, `420–660`), `skeleton.rs` (`1–242`), `room_3d.rs` (`1–620`), `types.rs` (`1–260`, `880–930`), `v3_cat_meta.json`, `v3_landmarks.json`, `verify_v3_card.py` | Exact lines cited below | `HIGH` |
| `.../helium_research/videos/cat_walking_black.webm` | `00:00–00:18` (1 fps native frames) | `HIGH` |
| `.../helium_research/videos/cat_play.webm` | `00:00–00:25` (1 fps native frames) | `HIGH` |
| `.../helium_research/videos/cat_snow_walk.webm` | `00:00–00:14` (1 fps native frames) | `HIGH` |
| `.../scratch/verify_v3/08_turn_step_pivot.png` (earlier `20:14` build), `07_bsh_walk_fixed.png`, `08_tabby_walk_fixed.png` | Visual check (note: `08_turn_step_pivot.png` predates `20:43` `build_v3_studio_card.py`) | `MED`/`HIGH` |

---

## 2. Executive Summary — Why It Feels Like an RC Car / Rigid Board

Across the WebGL2 studio card (`build_v3_studio_card.py`), the native desktop runtime (`game.rs` + `skeleton.rs`), the Blender clip baker (`03_morphs_rig_and_breed_gaits.py`), and the Rust simulation (`brain.rs` + `room.rs`), locomotion treats the cat as a **single rigid point-mass heading `ψ`** (`catGroup.rotation.y` / `cat_yaw`) dragging a straight stick figure over static paw loops:

1. **Pure straight-line beeline steering:** Zero path spline, zero start/end tangent matching, zero anticipation curve, zero obstacle SDF, zero corner-wrapping.
2. **Forced spin-in-place before moving:** Both runtimes halt translation on sharp turns (`|angErr| > 0.42 rad` hard branch in WebGL2; `cos(angErr)^2.2` kills speed at `≥ 90°` in Rust desktop).
3. **Mathematically zero spine C-curve:** Neither `Turn_Step` nor `Walk_*` contains any signed turn curvature (per-bone oscillating yaw cancels to `-0.2°·sin(t)` / `-0.5°·sin(t)`), **and `Cat_Rig` lacks `Spine3` completely** (only `Pelvis -> Spine1 -> Spine2 -> Chest -> Neck1 -> Neck2 -> Head`).
4. **Zero hindquarter lag, zero shoulder bank, zero tail rudder:** Every vertebra, hip, shoulder, and tail root shares one instantaneous yaw; `cat_model_matrix()` is strictly `T * R_y(cat_yaw)` (`0°` roll/pitch).
5. **Massive `Turn_Step` ice-skating & missing turn chirality:** `pose_turn_step` has **no left/right sign parameter**, moves all 4 paws symmetrically forward (`-1.8 cm`) and outward (`±1.0 cm`) in local space, and lets root yaw drag planted paws **`12.2–29.0 cm` across the floor per stance phase** (`0.270–0.611 m/s` slip).
6. **Instantaneous "RC-car obedience" with zero feline psychology:** Clicking the floor triggers immediate frame-1 root rotation with zero eyes→ears→head→chest lead-time, zero cautious standoff/sniff hesitation, zero flank-arc offset, and zero personality modulation from `cat-core`'s existing `BreedBehaviorProfile` / `DrivesSnapshot`.

---

## 3. Real-Cat Turning Reference Observations (Timestamped Video Proof)

### 3.1 `cat_walking_black.webm` (`00:00–00:18`, `HIGH`)
- **`00:00–00:01` (Curving while walking):** Walks diagonally toward the camera and arcs smoothly rightward **without stopping to spin**. Forequarters orient toward the camera at `00:00` while hindlegs trail along the old wall-parallel heading — a continuous soft C-bend mid-stride.
- **`00:03–00:05` (Textbook 90° pivot-turn with C-curve & hindquarter lag):** Head dips down-right toward grass/feet at `00:03` *before* shoulders turn. At `00:04`, head/neck/chest have already turned ~`60–75°` toward the leafy plant while the hind leg (`RH`/`LH`) remains stretched back along the `00:03` line — strong concave C-bend across the entire thoracolumbar spine. At `00:05`, forepaws stay **firmly anchored** while the hindquarters swing around behind the chest; the tail trails on a delayed arc.
- **`00:06–00:08` (Head-only look-back hesitation):** Body and all 4 paws stay planted at `0°` while head + neck whip **`~80–110°`** back over the right shoulder (`00:07–00:08`), forming a pronounced neck/upper-thorax coil *before* deciding whether to turn.
- **`00:11–00:14` (Multi-beat `~140°` reversal, zero rigid spin):** At `00:11`, front paws track near the midline; `00:12` head/neck whip ~`70°` left first while hindquarters stay straight; `00:13` chest shifts laterally over planted pivot forepaws; `00:14` exposes a **deep U/C backline** from rump through lumbar, thorax, and neck, stepping straight into the curved exit (`00:15–00:17`) over a branch without pausing.

### 3.2 `cat_play.webm` (`00:00–00:25`, `HIGH`)
- **`00:01–00:03` (Curved approach + standoff hesitation):** Approaches prey in a crouched arc (`00:01–00:02`, deep hindlimb extension) and **halts ~1 body-length short** (`00:03`) with arched spine and dipped nose to inspect before committing.
- **`00:04–00:05` (Tight-space 150–180° fold-turn):** Chest and head whip nearly `180°` around a pinned left-forepaw pivot (`00:05`) while **pelvis and hind legs lag `~90–120°` behind**, spine folded into a tight lateral J/U-curve and legs splayed wider for angular traction.
- **`00:06–00:07` (Lateral bank/roll & braking):** Rolls fully onto side/back (`00:06`), springs into a wide-braced landing (`00:07`) banking the torso into the turn direction.
- **`00:09–00:13` (Seated `≥ 90°` head/neck twist):** Rump stays dead stationary while head sweeps right (`00:11–00:12`) and left (`00:13`) with zero pelvis spin.
- **`00:14–00:17` (Vertical corkscrew 180° fold-flip):** Hind paws root (`00:15`), mid-torso twists `180°`, forepaws land facing opposite (`00:16`) and hindquarters/tail whip around afterward into a coiled C-arc tripod (`00:17`).
- **`00:18–00:25` (S/C crouch reversals + stalk hesitation):** Tight S/C-curved crouch (`00:18–00:19`), axial 180° roll-flip (`00:20`), cautious slow stalk (`00:23–00:24`) with nose dipped and raised rump before striking (`00:25`).

### 3.3 `cat_snow_walk.webm` (`00:00–00:14`, `HIGH`)
- **`00:00–00:04` (Cautious obstacle standoff & head-probe hesitation):** Stops in snow in front of terracotta planters for **~4 s**, sweeping head/neck left, up, and right while body stays planted assessing the cold/unknown boundary — never pushes blindly toward the obstacle edge.
- **`00:05–00:07` (Constrained-space 180° fold-turn):** Trapped in a narrow pocket between fence and two planters (where a rigid `54.6 cm` cat board would clip). Instead of spinning about its center, it **tucks forelegs inward and folds into a `~110–140°` lateral C/U-curve** (`00:05`), emerging **front-quarters first** onto gravel (`00:06`) while rump and tail peel out around the planter corner (`00:07`).
- **`00:08` (Wide arcing turn with bank & stride asymmetry):** Smooth right arc with clear C-bend tail→pelvis→chest→neck, **short-stepping inner forepaw (`FR`)** vs **wider arcing outer hindpaw (`HL`)**, subtle inward shoulder bank, and tail lagging as a rudder.
- **`00:09–00:13` (Curving detour + S-bend weave):** Pauses to sniff a snow mound (`00:09–00:10`), then **detours wide around it** (`00:11–00:12`) and weaves in an **S-bend between the mound and saucer planter** (`00:12` hindquarters still pointing at gravel while head/chest round left into `00:13`).

---

## 4. Complete Code-Cited Defect Inventory

| ID | Severity | Symptom | Exact Code Citation | Measured / Quantified Impact |
|---|---|---|---|---|
| **T-01** | **P0** | Straight-line beeline steering; zero curve/anticipation/arrival tangent | `build_v3_studio_card.py:1148–1162`, `1593–1600`; `game.rs:176–179`, `188–191`, `424–431`; `brain.rs:563–600` | Always computes `atan2(dx, dz)` to raw `targetPos`; arrival yaw is arbitrary approach angle; bowl click adds post-hoc pivot (`build_v3_studio_card.py:1633–1641`; `game.rs:455–468`). |
| **T-02** | **P0** | Spin-in-place before moving (binary dead-stop / tank turn) | `build_v3_studio_card.py:1609–1614`; `game.rs:436–439` | JS hard-stops forward speed when `\|angErr\| > 0.42 rad` (`24.1°`); a `180°` click spins in place for **`1.07 s`** (`2.55 rad/s`) before taking 1 forward step. Rust desktop uses `cos(angErr)^2.2`, giving **`0.000 m/s` at `≥ 90°`**, `0.042 m/s` at `60°`, and `0.159 m/s` at `24°`. |
| **T-03** | **P0** | Hard `0.42 rad` branch discontinuity + chatter risk (no hysteresis) | `build_v3_studio_card.py:1609–1630` | Instant jump between `Turn_Step` (`desiredSpeed = 0`) and `Walk_*` (`desiredSpeed = 0.82 × cruise`). While chasing the orbiting yarn ball (`1571–1579`, `turnRate = 3.3 rad/s`), `\|angErr\|` oscillating around `0.42 rad` flickers clips with zero hysteresis band. |
| **T-04** | **P0** | Rigid straight spine during turns + **missing `Spine3` bone** | `03_morphs_rig_and_breed_gaits.py:448–465`, `829–833`, `934–938`; `build_v3_studio_card.py:1653–1688` | Net yaw sum across `Pelvis+Spine1+Spine2+Chest`: `Walk_*` = `-2.8+3.2-3.0+2.4 =` **`-0.2°·sin(t)`**; `Turn_Step` = `-3.5+3.5-3.0+2.5 =` **`-0.5°·sin(t)`** → **`0.0°` mean C-curve**. Procedural code only bends `Head` + `Neck2` — `Pelvis`, `Spine1`, `Spine2`, `Chest`, `Neck1` receive **`0°`** turn input. Also: `Cat_Rig` has **no `Spine3`** (only 4 torso bones totaling `306.5 mm`). |
| **T-05** | **P0** | `Turn_Step` ice-skates `12.2–29.0 cm`/stance & lacks L/R chirality | `03_morphs_rig_and_breed_gaits.py:929–964`; `build_v3_studio_card.py:1602–1613`, `1638–1640` | `pivot_paw()` uses `rest_p.copy()` during `65%` stance (`0.452 s` at `1.15×`, `0.520 s` at `1.0×`). With root radii `FL=10.6 cm`, `FR=11.7 cm`, `HL=18.5 cm`, `HR=15.3 cm`, stance paws skate **`0.270–0.611 m/s`**: **`12.2 / 21.4 cm`** (`2.55 rad/s`, `1.15×`), **`16.5 / 28.9 cm`** (`3.00 rad/s`, `1.0×`), **`15.8 / 27.6 cm`** (`3.30 rad/s`, `1.15×`). Swing chord `shift_x=±1.0 cm, shift_y=-1.8 cm` moves **forward symmetrically** for both left and right turns (`3.1–5.4°` chord vs `66–89°` root yaw/stance!). |
| **T-06** | **P0** | Backwards turn causality + severe `20.8°–24.6°` head+neck yaw cap | `03_morphs_rig_and_breed_gaits.py:938–940`; `build_v3_studio_card.py:1601–1604`, `1667–1687`; `game.rs:431–434` | Root rotates on frame 1 at full `2.55–3.30 rad/s` while `Turn_Step` keys `Neck1=0, Neck2=0, Head=0` yaw! Procedural cap: explore `0.68 × 0.72 × (0.44 + 0.30) =` **`20.76°`** (`Head 12.3° + Neck2 8.4°`); toy **`24.59°`**; idle **`12.72°`** — vs `80–110°` observed in `cat_walking_black.webm @ 00:07–00:08` & `cat_play.webm @ 00:11–00:13`. `game.rs` adds **`0°`** head/neck/eye lead. |
| **T-07** | **P1** | Zero hindquarter follow-through & zero tail rudder lag | `build_v3_studio_card.py:1604`, `1664`; `game.rs:306`; `03_morphs_rig_and_breed_gaits.py:841–847`, `941–942` | `Pelvis` shares `cat_yaw` instantaneously (`0 ms` lag behind `Chest`). `Tail1..6` plays a fixed local sine wave (`±6.5–14.5°`) completely blind to angular velocity `ω`, curvature `κ`, or turn direction. |
| **T-08** | **P1** | Zero shoulder bank/roll, CoM weight shift, or accel/decel pitch | `game.rs:306`, `430–452`; `build_v3_studio_card.py:1604–1624`; `03_morphs_rig_and_breed_gaits.py:828–832` | `cat_model_matrix` = `T * R_y(cat_yaw)` (`0°` bank, `0°` pitch). `Walk_*` only rolls symmetrically with gait phase (`±1.6–4.6°`), never leaning into centripetal acceleration `v·ω` or shifting CoM toward the inner pivot paw (`cat_snow_walk.webm @ 00:08`, `cat_play.webm @ 00:07`). |
| **T-09** | **P1** | Zero tight-space `180°` fold-turn vs wide arcing turn distinction | `build_v3_studio_card.py:920–939`, `1598–1630`; `game.rs:423–452` | Same `2.55 rad/s` center-pivot spins regardless of whether turning `35°` in open space or `180°` beside the armchair/planter/bowl. No forequarter-pinned vs hindquarter-pinned pivot selection, no body-length clearance check (`54.6 cm` rigid spin clips walls/bowls!). Worse, `pick360ExplorePoint` forces `130–230°` behind the cat (`65%` of wanders, `100%` of Turn button) — forcing the worst-case tank spin constantly. |
| **T-10** | **P1** | Desktop bowl-align moonwalks `Walk` in place; WebGL2 leaks `timeScale` | `game.rs:463–468`; `build_v3_studio_card.py:906–912`, `1613`, `1640` | When reaching the bowl (`dist <= 0.045`), `game.rs` rotates at `3.0 rad/s` while playing `Walk` at `0.60×` with **`move_speed == 0`** (full-stride moonwalk spin!). In JS, `1640` calls `playAnim("Turn_Step", 0.18)` without setting `timeScale`, so it stays stuck at `1.15×` if entered from a turn, or `1.0×` if entered from `Walk` (inconsistent slip!). |
| **T-11** | **P1** | Zero obstacle avoidance, SDF clearance, or floor-traction awareness | `room.rs:75–99`; `room_3d.rs:273–616`; `game.rs:68–69`, `549–560`; `build_v3_studio_card.py:930–932`, `1151–1153` | `room.rs` exposes bare `(x, y)` points — **zero obstacle radii, zero walls, zero rug/hardwood surface tags**. In `game.rs`, `anchor_to_world_pos` ignores `room.rs` dynamic `water_separated=false` (`0.41, 0.86`) and drifting `sunbeam_x/y`, places `CardboardBox` at `(0.45, -0.25)` where **no mesh exists in `room_3d.rs`**, and places `Armchair` at `(-0.72, -0.45)` — **`0.5 cm` from the chair arm corner** (`x=-0.725, z=-0.49`)! JS clamps to a circle `r ≤ 1.55 m` ignoring `bowlGroup` and `toyGroup`. |
| **T-12** | **P1** | `brain.rs` 2D teleport steering & zero approach psychology | `brain.rs:6–12`, `563–600`, `755–780`, `923–1003`, `1073–1192`; `game.rs:371–377` | `move_toward()` translates along `(nx, ny)` at flat `WALK_SPEED = 0.16` with boolean `facing_right` flip (instant `180°` flip when `\|dx\| > 0.004`), zero acceleration/braking, zero curve/flank offset, zero pre-commit orient pause (only post-arrival `Sniff` in `step_eat`/`step_patrol`), and zero pre-sleep circling in `step_sleep` (`763–776` jumps straight to `Knead`). `game.rs` discards `facing_right`, `vx`, `vy`, `action`, `intention`, `gaze`, `ears`, and `tail` from `cat-core`. |
| **T-13** | **P1** | Short clicks (`5–20 cm`) trigger full `180°` spin + `Walk` clip | `build_v3_studio_card.py:1598`, `1627`; `game.rs:430`, `446–449` | Any click `> 4.5 cm` away forces `Turn_Step` + `Walk` with `timeScale >= 0.48` (JS) / `0.42–0.68` (Rust). Clicking `10 cm` behind or beside the cat causes an unnatural miniature RC turnaround instead of a head glance or 1–2 lateral side-steps. |
| **T-14** | **P1** | Toy chase orbits rigidly with zero stalk/ambush curve | `build_v3_studio_card.py:1571–1580` | `targetPos` tracks `0.78 × toyPos` every frame along a straight chord; zero head-lock stalking crouch, zero flank intercept, zero speed burst/pause cycle (`cat_play.webm @ 00:01–00:04, 00:23–00:25`). |
| **T-15** | **P2** | `SkeletonPlayer` cannot layer procedural spine/bank/gaze | `skeleton.rs:6–139` | Single 2-clip `lerp`/`slerp` crossfade with **no additive/override pass, no bone masks, no phase-matched transitions**. (`MAX_BONES = 64` already accommodates the `56-bone` v4 rig.) |
| **T-16** | **P2** | Asymmetric rest paws + offset tail bias left vs right turns | `v3_landmarks.json:79–100`; `03_morphs_rig_and_breed_gaits.py:488` | `HL` radius `18.5 cm` vs `HR` `15.3 cm` (`2.91 cm` Y skew, `1.53 cm` X shift); `Tail1` root starts `+1.2 cm` left (`x=0.012`). Left and right turns sweep unequal paw arcs and asymmetric silhouette. |
| **T-17** | **P2** | `game.rs` `0.18 m` anchor deadzone freezes gradual target drift | `game.rs:408–411` | `if desired.distance(self.target_pos) > 0.18` suppresses small sunbeam/anchor shifts indefinitely, disconnecting from `room.rs`'s drifting sunbeam (`0.36..0.58`). |
| **T-18** | **P2** | `FoodMat`/`WaterStation` standoff mismatch within `game.rs` | `game.rs:176`, `188` vs `552–553` | `serve_food()` walks to `(0.35, 0.24)` (`0.233 m` from bowl) while `anchor_to_world_pos(FoodMat)` uses `(0.38, 0.28)` (`0.190 m`); water `(−0.41, 0.26)` vs `(−0.44, 0.28)`. |
| **T-19** | **P2** | `08_turn_step_pivot.png` visual confirmation of rigid cylinder torso | `.../verify_v3/08_turn_step_pivot.png` (`20:14` snapshot) | Torso reads as a straight untwisted tube with an abrupt neck kink and stiff chimney tail while pivoting; *(note: `20:14` render predates `20:43` `build_v3_studio_card.py`, where current `angErr` sign IS consistent with `bones.Head.rotation.z`, though still capped at `20.76°`).* |

> **Pre-existing non-turning issues noted in 1 line (owned by sibling audits):** `Walk_*` phase order is diagonal primate instead of lateral-sequence, rest stance is impaired-wide (`8.9/11.7 cm`), toe-off plunges `-7.0 mm`, and `6/9` breeds share `Walk_Plush` (see `#123`).

---

## 5. Exact Coordinate Convention & Sign Proof (Verified)

**Critical sign trap caught during verification:**
In `03_morphs_rig_and_breed_gaits.py:457–465`, every spine/neck/head bone uses `align_z = WORLD_Z`. Blender's glTF exporter maps `(x, y, z)_B → (x, z, -y)_G` (`det = +1`, preserves right-handedness):

| Bone Local Axis | Blender World Dir | glTF / Three.js / `glam` Dir | Positive Right-Hand Rotation (`+θ`) | Turn Sign Rule (LEFT turn = `+ω, +κ`) |
|---|---|---|---|---|
| **Local `+X`** | `(-1, 0, 0)` (Cat RIGHT) | `(-1, 0, 0)` (Cat RIGHT) | **Pitch nose UP** (`+Z_B` / `+Y_G`) | Arch/tuck = `-Δθ_x` (flex), crest = `+Δθ_x` |
| **Local `+Y`** | `(0, -1, 0)` (Cat FWD) | `(0, 0, +1)` (Cat FWD) | **Roll dorsal `+Z` toward `-X` (RIGHT!)** | **INWARD LEFT BANK = `-φ_bank` (NEGATIVE `rot.y`!)** |
| **Local `+Z`** | `(0, 0, +1)` (UP) | `(0, +1, 0)` (UP) | **Yaw nose toward `+X` (LEFT!)** | **LEFT C-curve = `+Δψ` (POSITIVE `rot.z`!)** |

**Required rotation composition (additive over clip pose, zero gimbal lock):**
```text
q_final = q_clip * Quat::from_rotation_z(d_yaw)
                 * Quat::from_rotation_y(d_bank)
                 * Quat::from_rotation_x(d_pitch)
```
*(In Three.js, apply strictly via quaternion premultiply/postmultiply on a clean snapshot of post-mixer bone locals — never mutate raw Euler `rotation.z` cumulatively or mix `"XYZ"` order with yaw+roll.)*

**Verified spine segment lengths (`03_morphs_rig_and_breed_gaits.py:448–455`):**
`Pelvis 78.4 mm` → `Spine1 80.0 mm` → `Spine2 80.6 mm` → `Chest 67.4 mm` (total torso `L_torso = 306.5 mm`; **add `Spine3` in v4**) → `Neck1 54.5 mm` → `Neck2 37.8 mm` (`L_neck = 92.3 mm`; **add `Neck3` in v4**) → `Head 64.0 mm`.

---

## 6. Exact Procedural Architecture & Math Specification

### 6.1 Dual-Heading Decoupled Kinematic State (Kill Single Rigid `cat_yaw`)

Replace single `cat_yaw` with **4 continuous headings + velocities**, updated with timestep-independent analytical critically-damped springs (`DampedSpring` already exists in `crates/cat-core/src/biomechanics.rs:17–58`!):

| State Variable | Anatomical Anchor | Natural Freq `ω_n` (rad/s) | Role |
|---|---|---|---|
| `ψ_G` | Gaze / Eye target | `18.0–28.0` | Instant eye+ear orient toward target/click/toy (world yaw) |
| `ψ_head` | Head/Neck lead heading | `10.0–15.0` (breed-scaled) | Tracks `ψ_G` clamped to `±78°` relative to `ψ_F` (total `~105°` w/ eyes!) |
| `ψ_F` | Chest / Forequarter heading | `5.5–8.5` | Follows planned curve tangent `ψ_path(s)` (or fold target during 180° fold) |
| `ψ_H` | Pelvis / Hindquarter heading | `3.2–5.2` (lagged!) | Trails `ψ_F` along the curve **or** follows a second spring during pivots |
| `p_CoM` | World XY ground pos `(x, z)` | Derived from `v_fwd` | Advances along **blend of `ψ_F` and `ψ_H`**: `ψ_move = ψ_H + 0.65 * wrap(ψ_F - ψ_H)` |

**Angular spring update (wrapping-safe):**
```text
err = wrap_pi(target_yaw - spring.pos)
spring.pos = wrap_pi(target_yaw - exp(-ω * dt) * (-err + (spring.vel - ω * err) * dt))
spring.vel = exp(-ω * dt) * (spring.vel - ω * (spring.vel - ω * err) * dt)
```
*(Clamped `|ψ_F - ψ_H| <= Δψ_spine_max` prevents rubber-band twisting past anatomy!)*

### 6.2 Dynamic Spine C-Curve, S-Curve, Arch & Inward Bank Math

Compute signed spine bend and curvature directly from heading divergence **plus** active path curvature `κ_path`:

```text
Δψ_geo   = clamp(κ_path * L_torso, -θ_curve_max, +θ_curve_max)
Δψ_lag   = wrap_pi(ψ_F - ψ_H)
Δψ_spine = clamp(0.60 * Δψ_lag + 0.40 * Δψ_geo, -Δψ_spine_max, +Δψ_spine_max)
```
*(Wide walk `R = 0.50 m → κ = 2.0 /m → κ·L_torso = 35.1°`; tight arc `R = 0.25 m → 70.2°`; tight fold-turn `R = 0.12 m →` clamped to `Δψ_spine_max = 82°–95°` depending on breed!)*

**Per-vertebra yaw distribution (exact weights summing to `1.00`):**

| Segment | `v3` 36-bone `w_spine` (drop-in today) | `v4` 56-bone `w_spine` (target) | Anatomical Reason |
|---|---|---|---|
| `Pelvis` | `0.00` *(anchors `ψ_H`)* | `0.00` *(anchors `ψ_H`)* | Hips hold rear-track heading |
| `Spine1` (lumbar) | **`0.30`** | **`0.20`** | High lateral flexion |
| `Spine2` (thoracolumbar) | **`0.36`** | **`0.26`** | Peak T10–L4 feline bend |
| `Spine3` (mid-thorax) | *missing* | **`0.28`** | Eliminates mid-back kink on 180° folds |
| `Chest` (cranial thorax) | **`0.34`** | **`0.26`** | Ribcage rotates into shoulders |
| *Sum (`Δψ_spine`)* | **`1.00`** | **`1.00`** | Exact `ψ_F - ψ_H` closure |

**Neck + Head distribution (on top of `Chest` heading `ψ_F`, vestibulo-ocular lock):**
```text
Δψ_neck = clamp(wrap_pi(ψ_head - ψ_F), -θ_neck_max, +θ_neck_max)   // θ_neck_max = 72°..82°
Δψ_eye  = clamp(wrap_pi(ψ_G - ψ_head), -28°, +28°)                  // applied to Eye_L/Eye_R bones!
```
- **`v3` weights:** `Neck1: 0.26`, `Neck2: 0.34`, `Head: 0.40` (sum `1.00`).
- **`v4` weights:** `Neck1: 0.18`, `Neck2: 0.24`, `Neck3: 0.26`, `Head: 0.32` (sum `1.00`).
- **Automatic S-curve emerges for free** whenever:
  1. Gaze shifts across the midline toward the next corner (`sign(Δψ_neck) != sign(Δψ_spine)`, e.g. `cat_snow_walk.webm @ 00:11–00:13`), OR
  2. Look-back hesitation coils `Neck+Head` `+85°` while `Spine` holds `0°` (`cat_walking_black.webm @ 00:07–00:08`).
- **Gait-coupled traveling wave (superposed on C-curve, replacing cancelling `±3°` oscillation):**
  ```text
  δψ_gait[i] = A_lat[i] * sin(2π * gait_ph - 0.55 * i)    // A_lat ≈ 1.8°..3.4° * (1 - 0.4 * |κ| / κ_ref)
  ```
- **Tight-fold vertical arch (keeps torso clear & liquid during `> 90°` folds):**
  ```text
  arch_rad = -clamp((|Δψ_spine| - 0.45) / 1.15, 0.0, 1.0) * 0.14   // subtle dorsal arch (~8° spread)
  // Spine1: +0.35 * arch, Spine2: +0.45 * arch, Chest: -0.30 * arch (shoulders lower/brace!)
  ```
- **Centripetal Shoulder Bank / Roll + Lateral CoM Shift (verified `-rot.y` sign!):**
  ```text
  a_lat   = v_fwd * ω_F                                      // signed (+ = LEFT turn)
  φ_phys  = atan(|a_lat| / 9.81)                             // 2.4° @ 0.45m/s,R=0.5m; 18.3° @ 0.9m/s,R=0.25m
  φ_lean  = k_shift * min(|κ_path|, 4.5) / 4.5               // active visual inside-shoulder drop (3.5°..6.5°)
  φ_bank  = -sign(ω_F) * min(k_dyn * φ_phys + φ_lean, φ_max) // NEGATIVE rot.y for LEFT turn!
  // Spring-smooth φ_bank (ω_n = 7.5 rad/s), then distribute:
  //   Chest: 0.55 * φ_bank, Spine2(3): 0.30 * φ_bank, Spine1: 0.15 * φ_bank
  //   Pelvis: 0.35 * lag(φ_bank, τ=0.14s)                   // supple torso counter-twist!
  //   Head counter-stabilization (vestibular level!): -0.60 * φ_bank
  // CoM lateral offset toward inside pivot paw:
  //   Δx_pelvis = +sign(ω_F) * clamp(0.018 * (|Δψ_spine| / 1.2 + |a_lat| / 2.0), 0.0, 0.022)  // +X = LEFT
  ```
- **Accel / Brake Pitch Lean:**
  ```text
  θ_accel = clamp(a_fwd * 0.065, -0.09, +0.07)   // +a_fwd lifts chest (+rot.x); braking dips nose (-rot.x)
  ```
- **Tail Rudder & Delayed Counter-S (6-bone `Tail1..6` or 8-bone `Tail1..8`):**
  ```text
  // Ring buffer stores recent (ψ_H, ω_F) at 60 Hz; segment i reads delay τ_i = 0.055 * (i + 1) s
  // Plus outward centripetal counterweight flare (tail swings opposite turn briefly during snap!):
  yaw_tail[i] = clamp(0.55 * wrap_pi(ψ_H(t - τ_i) - ψ_H(t)) - 0.16 * ω_F * exp(-0.18 * i), -0.34, +0.34)
  ```

### 6.3 Three-Regime Turn & Path Controller (Replaces Binary `0.42 rad` Switch)

Evaluate once per new target `(p_goal, ψ_goal_opt, context)` — **never re-decide binarily every frame** (use hysteresis `±0.14 rad`!).

```text
dist   = ||p_goal - p_cat||
Δψ     = wrap_pi(atan2(dx, dz) - ψ_F)
clear  = min_sdf_clearance_along_disk(p_cat, R_body = 0.32 m)   // walls + furniture + bowls
```

| Regime | Entry Condition | Motion & Turn Mechanism | Speed & Foot Contact |
|---|---|---|---|
| **R1: Micro-Adjust / Side-Step** | `dist < 0.22 m` AND `\|Δψ\| < 110°` *(or `dist < 0.12 m`)* | **No `Turn_Step` or `Walk`!** Gaze + head orient to target (`0–220 ms`). If `dist > 0.05 m`, take 1–2 short **lateral crossing steps** (`Δx, Δz`) with pelvis shifting first; otherwise head/lean only. | `0.00–0.14 m/s`; stance paws locked `< 2 mm/frame`. |
| **R2: Wide Arcing Turn (Default Walk)** | `dist >= 0.22 m` AND `\|Δψ\| <= 115°` AND `clear >= 0.45 m` | Fit **anticipatory `C¹/C²` cubic Hermite / clothoid path** `P(u)` from `p_0` (tangent `T_0 = dir(ψ_F)`) through optional **flank-arc waypoint `p_mid`** (§6.5) to `p_goal` (tangent `T_1 = dir(ψ_goal)`). **Start moving immediately while curving** — ZERO stop-before-turn! Inside/outside stride scaling: `v_in = v*(1 - κ*w/2)`, `v_out = v*(1 + κ*w/2)`. | **`v_min >= 0.38 × v_cruise`** during moderate arcs; `v(κ) = v_cruise / (1 + 0.55 * (|κ| * R_turn_ref)^1.5)` (smooth drop, NEVER `0`!). |
| **R3: Tight-Space `180°` Fold-Turn** | `\|Δψ\| > 115°` **OR** `(clear < 0.45 m AND \|Δψ\| > 75°)` | **5-Phase Kinematic Fold Sequence** matching `cat_walking_black.webm @ 00:04–00:05, 00:12–00:14` & `cat_snow_walk.webm @ 00:05–00:06` (detailed below). Swept envelope shrinks from `r = 27.3 cm` (rigid spin) to **`r_inner ≈ 11–14 cm`**, wrapping around the pinned pivot paw! | Pivot forepaw/hindpaw **world-locked (`< 2 mm/frame` slip)** while opposite end peels out! |

**Cubic Hermite Anticipatory Path `P(u)` (open arc + arrival facing!):**
```text
d = ||p_goal - p_0||
m_scale = clamp(0.45 * d + 0.14 * |Δψ|, 0.22, 0.72)      // bigger tangent handle for larger angle change = natural wide lead-in!
T_0 = (sin(ψ_F), cos(ψ_F)) * m_scale
T_1 = (sin(ψ_goal), cos(ψ_goal)) * clamp(0.42 * d, 0.16, 0.58)
// P(u) = h00*p0 + h10*T0 + h01*p1 + h11*T1, sample 16 arc-length points
// Signed curvature: κ(u) = (x'*z'' - z'*x'') / (x'^2 + z'^2)^1.5   (flip sign for Y-up +X=LEFT, +Z=FWD so LEFT=+κ!)
// Follow via Pure Pursuit with adaptive lookahead L_d = clamp(0.18 + 0.30 * v, 0.18, 0.38) m
```
*(Verify sign: for `p(t) = (R(1 - cos t), R sin t)` curving LEFT toward `+X` from `(0,0)` heading `+Z`: `p'=(R sin t, R cos t)`, `p''=(R cos t, -R sin t)`, so `(z'*x'' - x'*z'') = R^2(cos^2 + sin^2) = +R^2 > 0` → use **`κ = (z'·x'' - x'·z'') / (x'^2 + z'^2)^1.5`** in Y-up `+X=LEFT, +Z=FWD`!)*

**If an obstacle SDF `d(p) < R_clear = 0.28 m` intersects `P(u)`:** push control point outward along `∇d(p)` + perpendicular tangent `±(-g_z, g_x)` picking the side with shorter path length (produces exact S-bend corner-wrap from `cat_snow_walk.webm @ 00:11–00:13`!).

**5-Phase Tight-Space `180°` Fold-Turn (Replaces `Turn_Step`):**
1. **Phase A — Orient & Coil (`0.00–0.18 s`):** Eyes + ears snap onto `ψ_G` (`0–60 ms`), head/neck sweep `±65–85°`, all 4 paws stay **world-pinned**. Choose **turn chirality `σ ∈ {+1 LEFT, -1 RIGHT}`** (`σ = sign(Δψ)`; if obstacle blocks that side, flip `σ` to the open side!).
2. **Phase B — Weight Shift & Unload (`0.18–0.30 s`):** Shift `p_CoM` `1.5–2.2 cm` onto the **inside forepaw** (e.g. `FL` for left fold) while dropping inside shoulder `-5°` (`-σ·5°` roll) — freeing the outside forepaw (`FR`) and hind paws.
3. **Phase C — Deep Lateral Fold (`0.30–0.62 s`):** Inside forepaw (`FL`) acts as **world-space anchor**. Lift outside forepaw (`FR`) and plant it **`σ·6–9 cm` laterally & aft** along the new heading; simultaneously drive `ψ_F` toward `ψ_goal` while **hind paws stay pinned**! `Δψ_spine` peaks at **`σ · 68°–92°`** (liquid C/U-fold, slight dorsal arch `+6°`, tail flares opposite `-σ·20°`).
4. **Phase D — Hindquarter Peel-Out & Follow-Through (`0.62–0.92 s`):** Forepaws lock in their new stance! Outside hindpaw (`HR`) lifts and arcs forward/around inside the curve, then inside hindpaw (`HL`) steps underneath; `ψ_H` springs rapidly to catch `ψ_F` (`ω_n = 7.5 rad/s`), **uncoiling `Δψ_spine → 0°`** while body translates `8–16 cm` forward along the exit direction (**exiting forward mid-uncoil, zero dead stop!**).
5. **Phase E — Seamless Launch (`0.92+ s`):** Blend straight into `Walk_*` stride phase aligned to the stepping hindleg (`LH` or `RH` touchdown)!

### 6.4 Zero-Slip World-Space Turning IK (Kills the `12–29 cm` Skate)

Replace `pivot_paw()`'s `rest_p.copy()` with **per-paw world-space anchors `P_world[leg]`**:
1. While `state[leg] == STANCE`: keep `P_world[leg]` **frozen in world coordinates** (`dx=dz=0`), transform into pelvis/chest local space `P_local = M_root^-1 * P_world[leg]` each frame, and run analytical leg IK (`< 2 mm/frame` slip guaranteed!).
2. Compute **ideal rest projection `P_ideal[leg]`** in world space under the current `ψ_F` (front legs) / `ψ_H` (hind legs) **plus velocity lead `0.5 * v_foot * T_stance`**.
3. Trigger `SWING` when **angular/reach drift** exceeds threshold:
   ```text
   ||P_world[leg] - P_ideal[leg]|| > d_step_max   (0.055 m turn / 0.5 * d_stance walk)
   AND opposite-side/diagonal support count >= 2
   ```
4. During `SWING` (`T_swing = 0.22–0.28 s`): interpolate `P_world[leg]` from lift-off world point to updated `P_ideal[leg]` with smoothstep XY and `h_lift * sin(π·u)^1.15` Z arc (`h_lift = 2.6–3.8 cm`). **Left and right turns automatically produce correct asymmetric stride lengths and cross-steps with zero separate clips!**

### 6.5 Ethology Layer — Why a Real Cat Curves Around or Hesitates Before Approaching a Point

Wire **existing `cat-core` fields** (`types.rs:161–175`, `888–900`) directly into a deterministic `ApproachProfile` computed once per target click / anchor switch:

```text
caution     = clamp01(0.50 * (1 - drives.trust) + 0.35 * profile.neuroticism + 0.15 * (1 - profile.extraversion))
urgency     = clamp01(max(drives.hunger * (target==Food ? 1.1 : 0.0), drives.thirst * (target==Water ? 1.0 : 0.0), sensory.toy_active ? 0.9 : 0.0))
curiosity   = clamp01(0.55 * profile.extraversion + 0.30 * drives.predatory_energy + 0.15 * (1 - drives.sleep_pressure))
shy_bound   = has_quirk(GentleBoundary) ? 0.22 : (has_quirk(VelcroShadow) ? -0.18 : 0.0)
caution_eff = clamp01(caution + shy_bound - 0.55 * urgency)
```

| Natural Feline Behavior | Quantitative Trigger & Math | Video Match |
|---|---|---|
| **1. Orient-First Latency (`t_orient`)** | Before body moves: `t_orient = 0.12 + 0.36 * caution_eff + 0.12 * (1 - drives.arousal)` (`0.12 s` eager play/food → `0.55 s` wary idle). Eyes snap at `0 ms`, ears at `40 ms`, head at `80–220 ms`, body commits at `t_orient`. | `cat_walking_black.webm @ 00:06–00:08` |
| **2. Flank-Arc Approach Offset (`d_flank`)** | Real cats rarely walk dead-straight head-on into an unknown point or human click! Offset Hermite midpoint laterally by `d_flank = sign_open * (0.04 + 0.22 * caution_eff) * min(dist / 0.8, 1.0)` (`4 cm` bold/hungry → `26 cm` shy/cautious detour!). Pick `sign_open` facing open room SDF clearance (away from walls/furniture). | `cat_walking_black.webm @ 00:00–00:01`, `cat_snow_walk.webm @ 00:11–00:13` |
| **3. Standoff Check & Sniff Hesitation (`t_hesitate`)** | When approaching a bowl, novel floor click near an obstacle (`clear < 0.38 m`), or prey/toy (`dist < 0.32 m`): pause `d_stop = 0.14 + 0.12 * caution_eff` **short of goal** for `t_hesitate = 0.35 + 1.40 * caution_eff` (`0.4 s` confident → `1.75 s` snow/new-bowl inspect), lowering head `-18°..-28°`, fanning whiskers `+0.7`, shifting `Pelvis` `-1.5 cm` aft (ready to bail!), then creeping the final `d_stop` in 1–2 slow steps. | `cat_play.webm @ 00:03, 00:23–00:24`, `cat_snow_walk.webm @ 00:00–00:04, 00:09–00:10` |
| **4. Arrival Heading Intent (`ψ_goal`)** | Never stop at arbitrary walk angle! Bowl → face bowl center (`atan2(bx-x, bz-z)`); user floor click → subtle `20–35°` 3/4 flanking turn toward camera (`caution_eff > 0.45`) or straight at camera if `trust > 0.65`; window → face window `-Z`; armchair/sunbeam → face room interior (defensive sightline). | Real indoor cat sightline habit (`MED` ethology) |
| **5. Pre-Sleep Circling Loop** | In `brain.rs:763–776` (`step_sleep`), insert `1.0–1.5` tight circles (`R = 0.14–0.18 m`, `Δψ_spine = +55°..+75°`) before `Knead` / `Flop_Melt`. | Standard feline nesting (`MED` ethology) |
| **6. Wall-Hugging / Soft-Rug Bias & Ignore** | Add SDF cost term `C_rug = -0.15` (prefers warm rug/sunbeam over slick hardwood) and `C_open_center = +0.20 * caution_eff` (cautious cats curve closer to safe room edges, never cutting dead-center). If `overstim_stage >= 3` or `sleep_stage >= LightNrem` on non-urgent floor click: **head/ear acknowledge ONLY** (zero RC-car forced march!). | `cat_snow_walk.webm @ 00:05–00:07` |

**Concrete `room_3d.rs` obstacle SDF primitives (export from `room.rs` as single source of truth!):**
- Room walls: `x ∈ [-1.72, +2.02]`, `z ∈ [-1.42, +1.45]` (inward margin `0.13 m` from `room_3d.rs:274–288`).
- `Armchair` AABB: `x ∈ [-1.52, -0.72]`, `z ∈ [-1.16, -0.49]` (`room_3d.rs:359–364`) — move `Armchair` sit-anchor to `(-0.60, -0.34)` (clear of right arm corner!).
- `CatTree` base AABB: `x ∈ [0.70, 1.34]`, `z ∈ [-1.10, -0.58]` (`room_3d.rs:468`).
- `LampPole` circle: `(-1.54, -1.16)`, `r = 0.14 m` (`room_3d.rs:577`).
- `FoodBowl` circle: `(0.56, 0.34)`, `r = 0.16 m` (`room_3d.rs:491`); `WaterBowl`: `(-0.62, 0.36)`, `r = 0.16 m` (`room_3d.rs:533`) — parameterized by `room.water_separated`!
- Remove/mesh-match `CardboardBox` anchor `(0.45, -0.25)` until its geometry exists in `room_3d.rs`.
- `WovenRug` soft-surface circle: `(0.0, 0.04)`, `r = 0.75 m` (`room_3d.rs:251`).

---

## 7. Per-Breed Turning, Spine-Flex & Bank Matrix (9 Studio Breeds)

| Breed | `Δψ_spine_max` | `ω_F` Spring | `ω_H` Lag Spring | `φ_max` Bank | Fold Threshold | Caution Bias | Behavioral Feel |
|---|---|---|---|---|---|---|---|
| `01_ragdoll` | `78°` | `6.0` | `3.6` | `10°` | `110°` | `0.25` | Flowing, plush wide arcs, soft tail lag |
| `02_bsh_blue_white` | `64°` | `5.2` | `3.3` | `7°` | `100°` | `0.40` | Compact sturdy turn, heavier inertia, shorter fold |
| `03_blh_cream_white` | `70°` | `5.6` | `3.4` | `8°` | `105°` | `0.38` | Plush cushioned arc, deliberate orient pause |
| `04_ginger_tabby` | `92°` | `8.6` | `5.2` | `16°` | `125°` | `0.15` | Whip-fast athletic curves, deep bank, crisp chase |
| `05_persian_oddeye` | `68°` | `5.2` | `3.2` | `7°` | `102°` | `0.50` | Dignified slow turn, longer head-first check |
| `06_golden_tabby` | `72°` | `5.8` | `3.5` | `8°` | `106°` | `0.42` | Gentle cautious arc, slight standoff sniff |
| `07_tuxedo_longhair` | `88°` | `8.2` | `4.9` | `14°` | `122°` | `0.22` | Aristocratic agile S-weaves, snappy head-lead |
| `08_silver_chinchilla` | `72°` | `6.0` | `3.8` | `8°` | `105°` | `0.55` | Dainty hesitant flank-arc, prolonged inspect |
| `09_seal_himalayan` | `70°` | `5.5` | `3.4` | `8°` | `104°` | `0.44` | Unhurried plush curve, warm rug preference |

*(All values `MED` artistic/biomechanical targets scaled from breed mass/morphology & `cat_snow_walk.webm` vs `cat_play.webm` range.)*

---

## 8. Drop-In Reference Math & Remediation Roadmap

### 8.1 Minimal Per-Frame Turn/Spine Solver (Rust/`glam` & Three.js Parity)

```rust
// 1. Update decoupled angular springs (after orient_timer expires -> ψ_F tracks Pure Pursuit tangent)
let (path_pt, path_tan, kappa) = path.sample_lookahead(cat_pos, lookahead_dist(speed));
let psi_path = path_tan.x.atan2(path_tan.z); // +X=LEFT, +Z=FWD
spring_gaze.step_angle(desired_gaze_yaw, omega_gaze, dt);
spring_head.step_angle(clamp_rel(spring_gaze.pos, spring_F.pos, neck_max), omega_head, dt);
if orient_timer <= 0.0 {
    spring_F.step_angle(psi_path, breed.omega_F, dt);
    let psi_H_goal = if fold_phase == FoldPhase::DeepFold { pinned_hind_yaw } else { spring_F.pos };
    spring_H.step_angle(psi_H_goal, breed.omega_H, dt);
}
// 2. Clamp spine twist & compute exact curvature + bank + CoM shift
let d_lag   = wrap_pi(spring_F.pos - spring_H.pos).clamp(-breed.spine_max, breed.spine_max);
let d_spine = (0.60 * d_lag + 0.40 * (kappa * L_TORSO).clamp(-breed.spine_max, breed.spine_max))
                .clamp(-breed.spine_max, breed.spine_max);
let d_neck  = wrap_pi(spring_head.pos - spring_F.pos).clamp(-neck_max, neck_max);
let a_lat   = speed * spring_F.vel;
let phi_raw = -(spring_F.vel.signum())
    * ((a_lat.abs() / 9.81).atan() * 1.15 + 0.085 * (kappa.abs() / 4.5).min(1.0))
        .min(breed.bank_max); // NEGATIVE rot.y = LEFT inward bank!
spring_bank.step(phi_raw, 7.5, dt);
// 3. Apply post-clip additive quaternions (v4 weights; drop Spine3 for v3)
// Pelvis: yaw_offset = 0, bank = 0.35 * bank_lag, x_shift = +omega_sign * com_shift
// Spine1..3, Chest: q *= Qz(w_s[i] * d_spine + wave[i]) * Qy(w_b[i] * spring_bank.pos) * Qx(w_p[i] * accel_pitch)
// Neck1..3, Head:   q *= Qz(w_n[i] * d_neck) * Qy(head_counter_bank)
// Eye_L / Eye_R:    q *= Qz(clamp(wrap_pi(spring_gaze.pos - spring_head.pos), -0.49, 0.49))
// Tail1..8:         q *= Qz(clamp(0.55 * wrap_pi(hist_psi_H(t - tau_i) - spring_H.pos) - 0.16 * spring_F.vel * (-0.18*i).exp(), -0.34, 0.34))
// 4. Advance CoM smoothly (zero dead-stop on moderate arcs!)
let v_turn = v_cruise / (1.0 + 0.55 * (kappa.abs() * 0.35).powf(1.5));
let psi_move = wrap_pi(spring_H.pos + 0.65 * wrap_pi(spring_F.pos - spring_H.pos));
cat_pos += Vec3::new(psi_move.sin(), 0.0, psi_move.cos()) * (speed * dt);
// 5. World-space foot lock: transform P_world[leg] into local space -> analytical leg IK (<2 mm slip)
```

### 8.2 Prioritized File-by-File Fixes

| Priority | File | Concrete Change | Fixes |
|---|---|---|---|
| **P0** | `build_v3_studio_card.py` | Replace lines `1593–1688` with dual-heading springs + Hermite path + 3-regime controller + post-mixer C/S-spine/bank/tail pass (remove `0.42 rad` branch, raise gaze cap to `±78°` neck + eyes, fix `timeScale` leak at `1640`, relax `pick360ExplorePoint` behind-bias). | T-01..09, T-10, T-13, T-14 |
| **P0** | `crates/cat-desktop/src/game.rs` | Replace `update_locomotion()` (`423–495`) & rigid `cat_model_matrix()` (`306`) with shared `cat-core` steering/dual-heading solver + `ApproachProfile` + stop moonwalking `Walk` at bowl (`463–468`); fix `FoodMat`/`WaterStation` mismatch (`176/188` vs `552/553`) & `0.18 m` deadzone (`409`). | T-01, T-02, T-06..13, T-17, T-18 |
| **P0** | `crates/cat-desktop/src/skeleton.rs` | Add post-clip layered procedural bone-override hook (C/S-spine, neck, eyes, ears, bank, tail ring-buffer, world-space foot-lock IK callback) + phase-matched crossfades. | T-04, T-05, T-07, T-08, T-15 |
| **P0** | `03_morphs_rig_and_breed_gaits.py` | Add `Spine3` & `Neck3` (v4 `56-bone` rig per `#123`), fix `HL/HR` `2.91 cm` skew & `Tail1` `+1.2 cm` offset, remove cancelling spine yaw from clips, replace single un-chiraled `Turn_Step` (`929–964`) with chirality-aware fold-step or world-space runtime IK. | T-04, T-05, T-07, T-16 |
| **P1** | `crates/cat-core/src/room.rs` & `room_3d.rs` | Export single-source obstacle SDF list (`Armchair`, `CatTree`, `LampPole`, `FoodBowl`, `WaterBowl`, walls) + `WovenRug` soft-surface circle + fix `Armchair` anchor `(-0.60, -0.34)` & missing `CardboardBox`. | T-11 |
| **P1** | `crates/cat-core/src/brain.rs` | Upgrade `move_toward()` (`563–600`) to output heading `ψ_F`, curvature `κ`, `ApproachProfile` (`t_orient`, `d_flank`, `t_hesitate`, `ψ_goal`), add pre-sleep circling (`763–776`) and non-urgent click ignore/head-ack. | T-01, T-12 |

---

## 9. Automated Verification Assertions (Pass/Fail Gates for v4)

1. **Zero-slip turning:** On `90°` & `180°` turns (`ω <= 3.3 rad/s`), max world horizontal displacement of any `STANCE` paw between consecutive frames is **`< 2.0 mm/frame`** (vs `12.2–29.0 cm` total slide in `v3`!).
2. **No spin-before-move on wide arcs:** For any unobstructed floor click with `|Δψ| ∈ [30°, 110°]` and `dist >= 0.45 m`, forward speed stays **`>= 0.35 × v_cruise`** after `t_orient` (`0` frames stopped at `v = 0` mid-arc).
3. **Strict phase-order causality:** On a `120°` click from rest, crossing `15°` deflection satisfies **`t_eye < t_head < t_chest < t_pelvis`** by `>= 40 ms` per stage.
4. **Verified spine C-curve & bank:** During a `R = 0.50 m` left arc, `sum(Spine1..3 + Chest yaw) ∈ [28°, 44°]`, `Chest.rot.y ∈ [-12°, -3°]` (LEFT inward bank), and on `180°` fold-turn `max(|Δψ_spine|) >= 65°` with `Pelvis` trailing `Chest` by `>= 250 ms`.
5. **Zero clip chatter & tight-space clearance:** Toy chase over `30 s` yields `<= 1` regime switch per `0.5 s` (hysteresis verified); `180°` fold-turn near `Armchair` maintains minimum capsule clearance **`>= 0.14 m`** from every `room_3d.rs` obstacle.
6. **Ethology divergence:** Low-trust/high-neuroticism cat (`trust=0.25`) vs hungry/bold cat (`hunger=0.90, trust=0.85`) exhibits measurably higher `t_orient` (`>= +0.20 s`), wider `d_flank` (`>= +0.10 m`), and longer standoff `t_hesitate` (`>= +0.60 s`) on the exact same floor click.
7. **Full-range gaze:** Seated/standing look-back reaches `>= 75°` head+neck (`>= 95°` including eyes) with `0°` pelvis spin (`cat_walking_black.webm @ 00:07–00:08` parity).
