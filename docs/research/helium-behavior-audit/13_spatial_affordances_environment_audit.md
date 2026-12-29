# 13 — Spatial Awareness, World Affordances & Environment Interaction Audit

> **Scope:** Read-only code audit & architecture specification for spatial awareness across:
> - `crates/cat-core/src/room.rs` (`RoomState`, `SolarState`, anchors, decay)
> - `crates/cat-desktop/src/room_3d.rs` (`build_living_room_scene`, procedural geometry/textures)
> - `scratch/build_v3_studio_card.py` (Three.js studio stage, bowls, toy, floor bounds, locomotion)
> - Direct callers inspected read-only for cross-layer truth: `crates/cat-core/src/{types.rs,lib.rs,brain.rs,save.rs}`, `crates/cat-desktop/src/{game.rs,renderer.rs,shaders/room.wgsl}`, and `scratch/cat_3d_build/v3_cat_studio/{03_morphs_rig_and_breed_gaits.py,v3_landmarks.json}`.
>
> **Evidence convention:** `HIGH` = directly read in code/data or exact arithmetic on code constants; `MED` = analytical forward-kinematics estimate from Blender rig source (minor inter-segment bone-roll ignored); `LOW` = behavioral/perceptual inference requiring live visual test.

---

## Executive Summary

**HIGH:** `cat-core` models a 9-anchor corner room with an analytic moving sunbeam, stale food decay, shallow/deep bowl preference, water separation, litter tray tidiness, and breed perch desire — **but almost none of that spatial world survives into either 3D runtime.**

1. **Both renderers break coordinate truth (`HIGH`):** `room.rs` normalized `(0..1, 0..1)` layout mirrors X relative to `room_3d.rs` (`FoodMat` left in core, right in desktop; `WaterStation` right in core, left in desktop; `TidyCorner` right in core, left in desktop). Desktop `game.rs` anchors miss the actual 3D bowls by **190–197 mm**, collapse `SunbeamRug` and `RoomCenter` to the same static point `(0.0, 0.011, 0.04)`, and never spawn `CardboardBox` or litter tray meshes.
2. **Zero moving sunbeam coupling (`HIGH`):** `room.rs:103-160` computes drifting `sunbeam_x/y/w/h/warmth`, yet **WebGL** hardcodes a static `1.75 × 1.50 m` sunbeam at `(0.08, 0.007, 0.04)` and **Desktop** hardcodes `(0.02, 0.06)` in `renderer.rs:398`. Neither cat tracks moving sunlight or warmth gradients.
3. **Hard radial clamping & zero collision (`HIGH`):** WebGL uses three mismatched magic radii (`1.10 m` bowl, `1.22 m` wander, `1.55 m` click) over a featureless `7.2 m` floor circle with zero obstacle awareness; Desktop has **zero wall/furniture collision or clamping** and steers straight through the armchair, cat tree, bowls, and lamp pole.
4. **Floating off-rug paws (`HIGH`):** Both runtimes hardcode a single flat floor `y` (`0.006 m` WebGL, `0.011 m` Desktop) equal to the *rug top*, so stepping off the rug (`r > 0.94 m` WebGL, `r > 0.76 m` Desktop) floats the cat and bowls **6 mm / 11 mm in mid-air**.
5. **Bowl rim & snout height mismatch (`HIGH` geometry / `MED` FK):** WebGL's fixed `0.23 m` standoff + `0.045 m` arrival tolerance yields **`0.185–0.275 m`** actual distance (`90 mm` slop vs `81 mm` inner bowl radius!). Analytic FK of `Eat_Drink` places the snout **`46–60 mm` above** the food/water surface across breed scales (`0.93–1.06`) — hovering in air rather than reaching kibble/water. Desktop bowls are **solid closed-top cylinders** and `WaterSurface` ignores `water_fill`.
6. **Zero verticality, zero object novelty, zero spatial memory (`HIGH`):** Every `RoomAnchorId` is 2D `(x, y)` only (`WindowPerch` sill is `0.452 m` high and only `0.13 m` deep; `CatTree` platforms reach `0.525 m` and `0.928 m`, all unreachable). Props pop into existence/vanish instantaneously with zero sniff/investigate flow. `cat-core` reads omniscient live anchor coords every tick — no episodic memory of food/water moves, empty-bowl cooldowns, or preferred sleep spots.

---

## Defect Catalog (Code-Cited)

### 1. Empty Void & Missing Environmental Curiosity Targets (`HIGH`)

| # | Runtime | Location | Exact Defect | Consequence |
|---|---|---|---|---|
| E1 | WebGL | `build_v3_studio_card.py:453, 587-590, 644-662` | Stage is an empty `r = 7.2 m` circle fading to fog (`3.6..8.8 m`) with only a `r = 0.94 m` linen mat; explicitly *"ZERO walls or blocking furniture!"*. | Cat lives in a photographic void with zero landmarks, corners, vantage points, or persistent affordances. |
| E2 | WebGL | `build_v3_studio_card.py:704, 715, 950, 1018, 1155` | `bowlGroup` and `toyGroup` start `visible = false` and auto-hide whenever user clicks floor, turns, pets, or changes pose. | World resets to empty between button presses; no persistent home territory. |
| E3 | WebGL | `build_v3_studio_card.py:920-939, 1580-1589` | Autonomous wander calls `pick360ExplorePoint()` (uniform random polar angle + `0.58..1.13 m` radius). Completely ignores `snap.cat.anchor`, `snap.time.sunbeam_*`, bowls, and mat edge. | Cat paces aimlessly in a blank disc instead of investigating something meaningful. |
| E4 | Desktop | `room_3d.rs:231-628`, `room.rs:47, 96-97`, `types.rs:187, 189` | `CardboardBox` and `TidyCorner` (litter tray) are declared in `cat-core` (`RoomAnchorId`, `brain.rs:1410, 1782`) but **zero 3D meshes exist** in `room_3d.rs`. | Cat walks to invisible air anchors when `brain.rs` selects box or tidy corner. |
| E5 | Desktop | `room_3d.rs:336-352` | `WindowSky` is a static flat emissive box (`emissive: 0.78`) with no exterior depth, passing silhouettes (birds/leaves/clouds), or moving sunlight shaft. | `WindowWatch` (`brain.rs:888, 1554`) stares at a blank glowing rectangle. |
| E6 | Desktop | `room_3d.rs:28-39` | `RoomMeshPart` carries only render data (`vertices`, `indices`, `texture`, `tint`, `roughness`, `uv_scale`, `emissive`, `model`, `casts_shadow`) — zero affordance tag, collision shape, surface material, or elevation metadata. | Environment cannot tell gameplay or AI what objects exist or how to interact with them. |
| E7 | Desktop | `room_3d.rs:194-214, 490-572`, `renderer.rs:428-435` | `build_cylinder` always caps top, making `FoodBowl` and `WaterBowl` **solid blocks**. `FoodMound` (`y = 0.030..0.052`) intersects the `0.042` cap; `WaterSurface` (`y = 0.044..0.054`) intersects the `0.052` cap and is **never scaled by `water_fill`** in `renderer.rs:428-435`. | Empty water station still looks completely full; solid cap prevents concave bowl interior shading. |
| E8 | Desktop | `room_3d.rs:271-305`, `game.rs:276-279` | Corner room omits front wall and ceiling (intended cutaway), yet `orbit_camera` has unlimited `cam_yaw`, allowing users to orbit behind plaster walls. | Low-craft void reveal when inspecting from front-side angles. |

---

### 2. Moving Sunbeam Patches & Daytime Warmth Coupling (`HIGH`)

| # | Runtime | Location | Exact Defect | Consequence |
|---|---|---|---|---|
| S1 | Core → WebGL | `build_v3_studio_card.py:664-668, 732-751` | `sunbeam` is a static `PlaneGeometry(1.75, 1.50)` pinned at `(0.08, 0.007, 0.04)`. `applyLighting()` changes only `opacity` (`0.30 / 0.42 / 0.00`), never position/size/angle. | No drifting sunbeam patch; beam is ~3× longer than the cat (`0.54 m`), destroying "seek the sunny spot" contrast. |
| S2 | Core → WebGL | `build_v3_studio_card.py:817-854, 1546-1557` | `readSnap()` reads `drives` only (ignoring `snap.time.sunbeam_*` and `snap.cat.anchor`), and JS mirror `createCspSafeCatBrain()` omits `time` altogether. | Core solar engine in `cat-core/src/room.rs:103-160` is 100% dead code in WebGL. |
| S3 | Core → Desktop | `renderer.rs:398`, `game.rs:320-360` | `exposure_and_sunbeam` hardcodes `[lit.exposure, 0.02, 0.06, lit.sunbeam_strength]`. `CozyNight` (21:30) keeps `sunbeam_strength: 0.10` despite `room.rs:127` returning `0.0`. | Desktop sunbeam never moves across the floor/rug between Morning (9:30) and Golden Sunset (17:30). |
| S4 | Desktop | `shaders/room.wgsl:98-101` | Sunbeam mask is a soft isotropic ellipse centered at `(0.02, 0.06)` independent of `sun_dir`, window opening (`x=-0.15, z=-1.45, y=0.42..1.56`), and mullion crossbars (`room_3d.rs:317-318`). | Looks like a painted spotlight rather than window-cast sunlight shearing across oak planks and rug fibers. |
| S5 | Desktop | `game.rs:551` | `anchor_to_world_pos` maps **both** `RoomAnchorId::SunbeamRug` and `RoomAnchorId::RoomCenter` to `Vec3::new(0.0, 0.011, 0.04)`. | Even when `brain.rs` selects `SunbeamNap`, the desktop cat never moves to follow the sunbeam. |
| S6 | Core | `room.rs:11, 79-85, 116-128` | `RoomState::compute_solar` drifts linearly (`sunbeam_x: 0.36..0.58`, `sunbeam_y: 0.66..0.72`, `w: 0.22..0.28`, `h: 0.14..0.18`) decoupled from 3D window/azimuth geometry, omits `rotation_rad` (shear angle), omits a continuous `warmth_at(x, z)` field, and snaps `SunbeamRug` discontinuously to `(0.48, 0.70)` at `sunbeam_warmth <= 0.25`. | Cannot cast an authentic rotating trapezoid sun patch, cannot track gradual patch-edge drift (micro-shuffling), and creates a snap discontinuity at dusk/dawn. |
| S7 | Core | `room.rs:130-149`, `brain.rs:1788-1835` | `lamp_on` adds `ambient_lux` bounce (`room.rs:143-147`) and a warm point light in `room_3d.rs` (`renderer.rs:392-397`), yet `brain.rs` has zero concept of a **warm lamp pool** as a nighttime thermal anchor. | At night, warmth-seeking cats ignore the glowing floor lamp zone completely. |

---

### 3. Single-Source-of-Truth Coordinate Inversion & Drift (`HIGH`)

Cross-layer map comparing `room.rs` normalized `(u, v)` vs `game.rs` 3D `(x, z)` vs `room_3d.rs` mesh center `(x, z)`:

| Anchor / Prop | `room.rs` `(u, v)` | `game.rs` `(x, y, z)` | `room_3d.rs` Mesh `(x, y_top, z)` | Discrepancy |
|---|---|---|---|---|
| `FoodMat` / `FoodBowl` | `(0.34, 0.85)` — **LEFT** | `(0.38, 0.011, 0.28)` — **RIGHT** | `(0.56, 0.042, 0.34)` — **RIGHT** | **X mirrored** vs core; **0.190 m** offset vs mesh |
| `WaterStation` / `WaterBowl` | `(0.63, 0.85)` sep / `(0.41, 0.86)` adj — **RIGHT** | `(-0.44, 0.011, 0.28)` — **LEFT** | `(-0.62, 0.052, 0.36)` — **LEFT** | **X mirrored** vs core; **0.197 m** offset vs mesh; `water_separated` ignored |
| `WindowPerch` / `WindowTrim` sill | `(0.21, 0.39)` | `(-0.15, 0.011, -0.82)` (floor) | `(-0.15, 0.452, -1.45)` (depth `0.13 m`) | Cat `0.63 m` away on floor; `0.441 m` below sill |
| `Armchair` | `(0.14, 0.65)` | `(-0.72, 0.011, -0.45)` (floor) | seat `(-1.12, 0.385, -0.80)` | Cat outside front-right leg; `0.374 m` below seat |
| `ScratchPost` / `CatTree` | `(0.74, 0.57)` | `(0.68, 0.011, -0.58)` (floor) | post1 `(0.92, 0.90, -0.88)`, base edge `x=0.70` | `0.384 m` from post1, `0.020 m` from base edge; no facing align |
| `CardboardBox` | `(0.84, 0.70)` | `(0.45, 0.011, -0.25)` | **MISSING** | Phantom anchor in empty space |
| `TidyCorner` | `(0.88, 0.56)` — **RIGHT** | `(-0.85, 0.011, -0.15)` — **LEFT** | **MISSING** | **X mirrored** vs core; phantom anchor |
| `SunbeamRug` | `(solar.sunbeam_x, solar.sunbeam_y)` | `(0.0, 0.011, 0.04)` | static shader `(0.02, 0.06)` | Never tracks `solar`; merged with `RoomCenter` |

Also `room.rs:42, 221` (`bowl_shallow`) and `room.rs:44, 216` (`water_separated`) are **100% unconsumed** by both `room_3d.rs`/`game.rs` and `build_v3_studio_card.py`! In WebGL, `placeBowlFor()` (`lines 961-978`) spawns bowls relative to wherever the cat currently stands (`±1.15 rad`, `0.62 m`), ignoring `room.rs` anchors completely.

---

### 4. Rug Edge vs Cool Oak Wood Preference & Floor Elevation Step (`HIGH`)

| # | Runtime | Location | Exact Defect | Metric / Impact |
|---|---|---|---|---|
| F1 | WebGL | `build_v3_studio_card.py:647-662, 756, 938, 968, 1153` | `floorMesh` is `y = 0.0`, `studioMat` top is `y = 0.006` (`r = 0.94 m`), but `catGroup.y` and `bowlGroup.y` are hardcoded `0.006`. | Walking off mat (`r ∈ (0.94, 1.55]`) **floats paws & bowls 6.0 mm in air** over oak wood. |
| F2 | Desktop | `room_3d.rs:232-257`, `game.rs:120, 551-558` | `OakFloor` top is `y = 0.0`, `WovenRug` top is `y = 0.011` (`r_bot = 0.76, r_top = 0.74`), but `cat_pos.y` is hardcoded `0.011` everywhere. | **Every non-center anchor** floats the cat **11.0 mm in air** above `OakFloor`. |
| F3 | Core | `room.rs` (entire file) | Zero surface classification (`OakWood` vs `WovenRug` vs `PlushCushion` vs `Cardboard` vs `Ceramic`), zero `thermal_conductivity` / `softness` / `friction` fields, zero `sample_ground_y(x, z)`. | Cat cannot cool off by sprawling on bare oak wood when warm, cannot prefer soft woven rug when drowsy/chilly, and emits identical footstep/claw feel on wood vs rug. |
| F4 | Both | `room_3d.rs:250-257`, `build_v3_studio_card.py:656-662` | Hard vertical cylinder step at rug rim (`6–11 mm`), no bevel/fringe transition, no paw-step/sniff cue when crossing texture border. | Crossing the rug edge feels like walking across a single mathematical plane. |

---

### 5. Bowl Rim Alignment & Snout-to-Kibble/Water Reach (`HIGH` geometry / `MED` FK)

**Analytic FK Check (`03_morphs_rig_and_breed_gaits.py:448-455, 971-978` + `v3_landmarks.json:17-21`, `MED`):**
In `Eat_Drink`, cumulative sagittal pitch sums to **`-91.0°` (mid-lap)** and **`-99.8°` (lowest lap)** (`Pelvis -6, Spine1 -6, Spine2 -7, Chest -12, Neck1 -24-2l, Neck2 -22-2.8l, Head -14-4l`), placing the nose tip relative to `catGroup` origin at:
- Scale `0.93` (Chinchilla): `nose_fwd = 0.227 m`, `nose_y = 0.090 m` (world, with `catGroup.y = 0.006 m`)
- Scale `0.96` (Seal Point): `nose_fwd = 0.234 m`, `nose_y = 0.093 m`
- Scale `1.00` (Cream-White): `nose_fwd = 0.244 m`, `nose_y = 0.096 m`
- Scale `1.06` (Ragdoll): `nose_fwd = 0.258 m`, `nose_y = 0.102 m`

Compare against **WebGL bowl geometry** (`build_v3_studio_card.py:681-705, 968-976`):
- Rim torus top: `y = 0.006 + 0.044 = 0.050 m` (outer radius `0.091 m`, inner radius `0.081 m`).
- `foodMound` peak: `y = 0.006 + 0.014 + 0.064 × 0.34 = 0.042 m`.
- `waterDisc` top: `y = 0.006 + 0.036 + 0.002 = 0.044 m`.

| # | Defect | Exact Math / Citation | Visual Failure |
|---|---|---|---|
| B1 | **Vertical hover gap** (`MED`) | `nose_y (0.090..0.102 m)` minus `food (0.042 m)` / `water (0.044 m)` / `rim (0.050 m)` | Snout hovers **`48–60 mm` above kibble**, **`46–58 mm` above water**, **`40–52 mm` above rim** — lapping empty air. |
| B2 | **Radial arrival slop > bowl radius** (`HIGH`) | `build_v3_studio_card.py:976` sets standoff `0.23 m`; `line 1598` stops when `dist <= 0.045 m` → actual dist **`0.185–0.275 m`** (`90 mm` band vs `81 mm` inner radius!). Desktop `game.rs:176,188,430` gives `0.188–0.278 m`. | Ragdoll (`0.258 m` reach) stopping at `0.185 m` places snout **`-73 mm` past center** (nearly colliding with far rim at `-81 mm`); small breed stopping at `0.275 m` lands **`+48 mm` short** of center. |
| B3 | **No breed-scale standoff** (`HIGH`) | Standoff `0.23 m` is hardcoded (`line 976`) while `curScale.z` spans `0.93..1.06` (`32 mm` nose-reach delta!). | Small Chinchilla and large Ragdoll cannot both align accurately. |
| B4 | **Yaw stop error adds lateral drift** (`HIGH`) | `build_v3_studio_card.py:1638`, `game.rs:463`: `|bErr| <= 0.08 rad` (`4.6°`) → `±21 mm` sideways snout shift at `0.26 m`. | Head dips off-center toward the ceramic rim instead of the mound peak. |
| B5 | **Zero fill-height or `bowl_shallow` coupling** (`HIGH`) | WebGL never shrinks `foodMound` / lowers `waterDisc`; Desktop scales `FoodMound` down (`renderer.rs:429-432`) without lowering head IK, and never updates `WaterSurface`. `bowl_shallow` (`room.rs:42`) has no visual geometry. | Cat eats/drinks at a fixed posture even when bowl is nearly empty; whisker-fatigue rim design (`brain.rs:1526`) is invisible. |
| B6 | **No Eat vs Drink vs Sniff animation** (`HIGH`) | Both modes trigger identical `Eat_Drink` (`build_v3_studio_card.py:1643`, `game.rs:473`), skipping the pre-eat sniff asserted by `brain.rs:2458`. | Water lapping, kibble chewing, and cautious sniffing look identical. |
| B7 | **Pitch under-curl** (`MED`) | Lowest lap hits `-99.8°` cumulative pitch — chin tucks slightly *backward* toward front paws during downward bob. | Snout sweeps down-and-back rather than reaching forward into the dish. |

---

### 6. Obstacle / Edge Awareness vs Hard Radius Clamping (`HIGH`)

| # | Runtime | Location | Exact Defect | Consequence |
|---|---|---|---|---|
| O1 | WebGL | `build_v3_studio_card.py:932, 967, 1152` | Three contradictory magic circles: wander `r > 1.22 -> 1.05`, bowl `r > 1.10 -> 0.95`, floor click `r > 1.55 -> 1.55`. Pure radial projection (`pt *= R / r`). | Clicking outside `r = 1.55` snaps the target ripple to an invisible fence on a `7.2 m` floor. |
| O2 | WebGL | `build_v3_studio_card.py:1148-1162` | Floor click raycasts only `[floorMesh, studioMat]`, ignoring `bowlGroup` and `toyGroup`. Clicking a bowl hits the floor beneath it and **hides the bowl**. | Direct world-object interaction is broken. |
| O3 | WebGL | `build_v3_studio_card.py:1571-1579` | Toy runs an unclamped `0.72 × 0.62 m` Lissajous orbit; cat chases `0.78 * toy` with zero cat-toy contact/bat reaction or obstacle avoidance. | Toy bounces independently through air with zero physics interaction. |
| O4 | Desktop | `game.rs:423-452`, `room_3d.rs:271-616` | **Zero wall clamping, zero furniture collision, zero bowl avoidance.** Pure straight-line Euler step `cat_pos += forward * step`. | Cat clips straight through `Armchair` (`x∈[-1.48,-0.76], z∈[-1.16,-0.48]`), `CatTree` (`x∈[0.70,1.34], z∈[-1.10,-0.58]`), `FoodBowl`/`WaterBowl` (`r=0.105/0.11 m`), `LampPole` (`-1.54,-1.16`), and can walk off the open `+Z` front floor edge (`z=3.2`). |
| O5 | Desktop | `game.rs:455-474` | Arrival yaw alignment runs ONLY for `pending_bowl_target`. | At `ScratchPost`, `WindowPerch`, or `Armchair`, cat stops at arbitrary yaw (even facing away from the window or post!). |
| O6 | Both | `cat-core/src/room.rs` | No obstacle list, no capsule clearance (`r_cat ≈ 0.14 m`), no edge/cliff detection (for perches/open studio edge). | Core brain cannot score path cost or blocked routes. |

---

### 7. Vertical Elevation & Perch Desire (`HIGH`)

- **Core desire is rich, world height is zero:** `brain.rs:1554-1568, 1811-1826, 1881, 1920, 1987` actively scores `profile.perch_elevation` and `QuirkTag::PerchKing` for resting and watching. Yet `room.rs:75-99` returns **2D `(f32, f32)`** only — zero height, zero surface normal, zero jump entry/exit zones!
- **Desktop has 4 unreachable elevated surfaces (`room_3d.rs`):**
  1. `WindowTrim` sill (`line 313`): `y_top = 0.452 m`, **depth only `0.13 m`** (`half.z = 0.065` — narrower than cat body width `0.198 m` from `v3_landmarks.json:107,112`!). Cat stands `0.63 m` away on floor (`game.rs:555`).
  2. `Armchair` seat (`line 360`): `y_top = 0.385 m`, `0.64 × 0.60 m`, partially blocked by `ThrowPillow` (`line 413`, `z∈[-0.995,-0.885]`). Cat stands beside right leg at `y = 0.011 m` (`game.rs:554`).
  3. `CatTree` mid platform (`line 469`): `y_top = 0.525 m`, `0.40 × 0.36 m` — no `RoomAnchorId`!
  4. `CatTree` top perch (`line 470`): `y_top = 0.928 m`, `0.48 × 0.44 m` — no `RoomAnchorId`! (And base plush `line 468` is `y_top = 0.050 m` — a `5 cm` lip cats clip through!)
- **Zero jump choreography:** No `PreJumpCrouch -> LaunchBallisticArc -> LandingCompression -> Settle` animation or parabolic trajectory (`y(t) = y0 + vy*t - 0.5*g*t^2`).
- **WebGL has zero elevation at all:** Pure flat disc; no low unobtrusive perch/cushion/step-stool option, and cat never glances upward toward high vantage points.

---

### 8. Sniffing Newly Placed Objects & Novelty Decay (`HIGH`)

- `room.rs` has **no object registry**, no `placed_at_ms`, no `moved_count`, no `familiarity ∈ [0, 1]`, and no `scent_marked: bool`.
- When bowls or toys appear/move (`build_v3_studio_card.py:961-1028`, `game.rs:170-192`), they **teleport instantaneously** with zero spawn event pushed into `cat-core`.
- No novelty reaction state machine (`NoticeHeadSnap -> SlowApproach -> CrouchSniff -> CheekRub/Tap -> Habituate`). Even though `brain.rs:2458` explicitly asserts `"Eat ritual must sniff before eating"`, neither runtime visualizes sniffing on approach.
- When `bowlGroup` or `toyGroup` is hidden (`lines 950, 1018, 1155`), there is **zero object-permanence glance** at the last known coordinate ("where did it go?").

---

### 9. Spatial Memory of Food / Water / Sleep Spots (`HIGH`)

- `cat-core/src/brain.rs:1758-1772` (`anchor_position`) reads **omniscient live ground truth** (`input.food_pos`, `input.water_pos`, `input.sunbeam_pos`) on every single tick!
- **No episodic spatial memory exists** anywhere in `room.rs`, `brain.rs`, `types.rs`, or `save.rs`:
  1. Moving water via `toggle_water_placement()` (`room.rs:216-218`) grants instant psychic knowledge — cat never visits the old spot, notices it's gone, and searches.
  2. WebGL `placeBowlFor()` (`lines 961-968`) moves bowls to a brand-new arbitrary spot relative to the cat on every click, destroying any stable room mental map.
  3. `choose_rest_anchor()` (`brain.rs:1788-1835`) is stateless utility + RNG; sleeping comfortably in the sunbeam or armchair never reinforces a favorite spot over days.
  4. No `last_checked_ms` / `believed_fill` cooldown when a bowl is empty or stale (so a cat can't distinguish "I haven't checked food in 4 hours" vs "I just saw it was empty 20 s ago — meow at human instead of re-walking").
  5. No `last_seen_toy_pos` memory for object permanence when a rolling ball hides or disappears.
  6. Nothing spatial is persisted in `save.rs`.

---

## Target Architecture: Spatial Affordance & Sunbeam/Object Interaction

Design goal: **one pure-Rust single source of truth** in `cat-core` (shared by `cat-desktop` and WASM `build_v3_studio_card.py`), preserving **zero walls blocking 360° orbit** in the WebGL studio card while giving the cat a genuine, physically grounded room with surfaces, sunbeams, bowls, perches, obstacles, novelty, and memory.

### A. Coordinate Contract (Single Source of Truth)

Eliminate normalized-vs-3D mirroring forever. Use **metric world space `(x, y, z)` in meters**, right-handed Y-up (`+X` right, `+Y` up, `+Z` toward viewer — matching glTF, Three.js, `room_3d.rs`, and `game.rs`):

```text
cat-core RoomLayout (meters, Y-up, +Z front)
  ├── Desktop adapter: 1:1 identity (room_3d.rs builds meshes FROM RoomLayout!)
  ├── WebGL Studio adapter: 1:1 identity on studio zone (r <= 1.45 m), optional low props
  └── Legacy 2D save/WASM shim: project_to_norm(x, z) -> (u, v) ONLY at wire boundary
```

Fix `room.rs` anchor mirroring directly via `RoomLayout`:
- `FoodStation`: `(+0.56, 0.0, +0.34)` (matches `room_3d.rs:491` & `game.rs:68`).
- `WaterStation`: `(-0.62, 0.0, +0.36)` when separated; `(+0.30, 0.0, +0.36)` when adjacent (read `water_separated` dynamically!).
- `CardboardBox`: `(+0.52, 0.0, -0.26)` (spawn real open-flapped box mesh in `room_3d.rs` and optional studio prop!).
- `TidyCorner`: `(-0.92, 0.0, -0.10)` (spawn low ceramic litter tray mesh in `room_3d.rs`).
- `WindowPerch`: sill widened to **`0.22 m` deep** (`half.z = 0.11`, top `y = 0.452 m`), with a floor launch marker at `(-0.15, 0.0, -1.06)`.
- `CatTree` adds distinct `CatTreeMid` (`(1.16, 0.525, -0.78)`) and `CatTreeTop` (`(0.92, 0.928, -0.88)`) perches + `ScratchPost` stand point facing post1 (`(0.70, 0.0, -0.68)`, yaw facing `(0.92, -0.88)`).

### B. Core Data Model (`cat-core/src/spatial.rs`, pure safe Rust + mirrored JSON)

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SurfaceKind { CoolOak, WovenRug, PlushCushion, Cardboard, Ceramic, SunlitPatch }

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AffordanceKind {
    FoodBowl, WaterBowl, Toy, ScratchPost, Perch, BoxHide, LitterTray,
    FloorSpot, SunbeamCore, LampPool,
}

#[derive(Debug, Clone, Copy)]
pub struct ThermalZone {
    pub center: [f32; 2],      // (x, z) meters
    pub half_extents: [f32; 2],// rotated rectangle (window projection) or ellipse
    pub angle_rad: f32,        // sun azimuth rotation
    pub warmth: f32,           // 0..1 peak warmth delta (+C equiv normalized)
    pub softness_mul: f32,     // window mullion/edge feathering
}

#[derive(Debug, Clone, Copy)]
pub struct SupportSurface {
    pub id: u16,
    pub surface: SurfaceKind,
    pub shape: Footprint2D,    // Circle { cx, cz, r } | Obb { cx, cz, hx, hz, yaw }
    pub top_y: f32,            // exact standing surface height (m)
    pub edge_bevel: f32,       // smooth step ramp width (m)
    pub thermal_offset: f32,   // CoolOak = -0.15, WovenRug = +0.10, Plush = +0.25
    pub traction: f32,         // 0.72 oak .. 1.00 rug
    pub walkable: bool,
    pub jumpable_perch: bool,
    pub max_cat_clearance_y: f32,
}

#[derive(Debug, Clone, Copy)]
pub struct Obstacle2D {
    pub id: u16,
    pub shape: Footprint2D,
    pub bottom_y: f32,
    pub top_y: f32,            // cat walks around when top_y > cat_y + 0.06
}

#[derive(Debug, Clone, Copy)]
pub struct RoomObject {
    pub id: u32,
    pub kind: AffordanceKind,
    pub pos: [f32; 3],         // world meters (bottom-center on SupportSurface)
    pub facing_yaw: f32,
    pub radius: f32,
    pub rim_height: f32,       // bowl rim height above pos.y
    pub content_height: f32,   // live kibble/water surface above pos.y
    pub shallow: bool,         // drives real bowl geometry & whisker comfort
    pub placed_at_s: f32,      // triggers novelty/sniff!
    pub familiarity: f32,      // 0.0 (brand new) -> 1.0 (habituated)
    pub scent_marked: f32,     // cheek-rub comfort 0..1
}

#[derive(Debug, Clone, Copy)]
pub struct MemoryEntry {
    pub kind: AffordanceKind,
    pub object_id: u32,
    pub believed_pos: [f32; 3],
    pub last_verified_s: f32,
    pub believed_fill: f32,    // 0..1 for bowls, -1.0 = unknown
    pub comfort_ema: f32,      // exponential moving avg for sleep/perch habit
    pub visit_count: u16,
    pub negative_surprise: f32,// saw empty / vanished object -> look-around / beg!
}
```

Include a fixed-capacity ring/array `SpatialMemory { entries: [Option<MemoryEntry>; 16], last_toy_pos: Option<[f32; 3]>, last_toy_seen_s: f32 }` — zero heap allocations, deterministic serialization in `save.rs`!

### C. Physically Coupled Sunbeam Projection (Daytime Warmth Field)

Replace ad-hoc linear `sunbeam_x/y` and hardcoded `(0.02, 0.06)` / `(0.08, 0.04)` shaders with **one ray-plane window projection**:

1. Define `WindowAperture { center: (-0.15, 0.99, -1.49), width: 1.24, height: 1.08 }` (matching `room_3d.rs:336-339`, or virtual studio side-window off-camera in WebGL so zero walls block orbit!).
2. Given `local_hour`, compute solar azimuth `az(h)` and elevation `el(h)` → unit direction `sun_dir`.
3. Intersect the 4 window corners along `-sun_dir` onto floor plane `y = ground_y`:
   - `t = (y_corner - ground_y) / sun_dir.y` → exact skewed trapezoid/OBB on the oak floor & rug!
   - When `sun_dir.y <= 0.04` (twilight/night), `warmth = 0.0` (exact zero — eliminates desktop's `0.10` night sunbeam bug!).
   - When `lamp_on`, expose a secondary `ThermalZone` (`LampPool`) centered under `lamp_pos` (`warmth = 0.35`, radius `0.55 m`).
4. **Continuous thermal query:** `warmth_at(x, z) = max_zone(zone.warmth * feathered_sdf(x, z)) + surface.thermal_offset`.
   - Warm/drowsy cat (`energy < 0.45` or `sleep_pressure > 0.55`): picks argmax of `warmth_at(x, z) + softness + habit_comfort`.
   - Overheated/active/rested cat: prefers `CoolOak` bare planks (`surface == CoolOak`, `warmth_at < 0.15`) near the **shady rim** of the rug!
   - **Sunbeam drift shuffle:** while napping on `SunbeamCore`, if `warmth_at(cat.x, cat.z)` drops below `0.65 * peak_warmth`, trigger a sleepy micro-shuffle (crawl/step 15–25 cm toward the new beam centroid instead of teleporting or staying stranded in shade).
5. **Shader rendering:** Send `ThermalZone` center, half-extents, `angle_rad`, and `warmth` to BOTH `room.wgsl` and WebGL `sunbeam` shader, adding a soft 4-pane window-mullion gobo texture + subtle drifting golden dust motes inside the shaft volume (zero walls needed in WebGL!).

### D. Exact Ground Sampling & Surface-Edge Awareness

Replace hardcoded `y = 0.006` (WebGL) and `y = 0.011` (Desktop) with:
```rust
pub fn sample_ground(layout: &RoomLayout, x: f32, z: f32, current_y: f32) -> (f32, SurfaceKind, f32 /*traction*/)
```
- Evaluates all walkable `SupportSurface`s where `top_y <= current_y + 0.08`, picks highest `top_y`, and applies a smooth `edge_bevel` cosine ramp over `0.03 m` at the rug perimeter so paws transition smoothly from `0.000 m` oak → `0.006 / 0.011 m` rug with **zero floating paws**.
- Same function grounds `bowlGroup.y`, `toyGroup.y`, and `clickRing.y`.
- Crossing a `SurfaceKind` boundary emits `SurfaceEntered(from, to)` so biomechanics can add a brief downward curiosity glance (`gaze_pitch -= 0.12 rad`) or rug-kneading trigger and audio switches footstep foley (`wood_tap` vs `rug_thud`).

### E. Exact Bowl Rim Alignment & Snout-Target IK

Replace fixed `0.23 m` standoff + `0.045 m` slop with **pose-coupled target computation**:

1. **Hollow bowl geometry** (fix Desktop `room_3d.rs:490-572`): build bowls with lathe/revolved profile (outer wall → rounded lip → inner wall → floor) and support **two real meshes** driven by `room.bowl_shallow`:
   - `Shallow` (`whisker_friendly`): wide `r_inner = 0.095 m`, low rim `h = 0.028 m` (comfort `1.0`).
   - `Deep`: narrower `r_inner = 0.072 m`, high rim `h = 0.056 m` (triggers real rim-proximity caution!).
2. **Scale-aware standoff:** compute `reach_m = base_eat_nose_fwd * cat_scale_z` (measured at build time from the actual glTF `Eat_Drink` pose and stored in `v3_cat_meta.json`, NOT guessed!).
   - Place approach standoff at `d_standoff = reach_m - 0.005` (`±0.015 m` radial tolerance, **not** `±0.045 m`!).
   - Tighten yaw gate to `|bErr| <= 0.04 rad` (`2.3°`, `±10 mm` lateral error) with a crisp `Turn_Step` final pivot.
3. **2-bone/spine Head-Neck Target IK during `Eat_Drink` / `Sniff`:**
   - Target point = `(bowl.x, bowl.y + bowl.content_height + 0.006, bowl.z)`.
   - Distribute residual pitch + neck extension across `Chest → Neck1 → Neck2 → Head` (clamping `Head` pitch against chin-chest collision so cumulative pitch stays in `[-72°, -88°]`, never `-99.8°`!).
   - As `food_fill` / `water_fill` drops, **both** the mesh (`FoodMound` AND `WaterSurface`!) and the IK snout target lower together in lockstep; when `fill < 0.08`, cat tilts head slightly sideways/reaches rim corner and finishes with lip-lick.
   - Separate `Sniff_Inspect` (1.2 s head-forward hover `~25 mm` above kibble/rim, whisker spread `+0.6`, ear focus forward) → `Eat_Kibble` (nodding bite) vs `Drink_Lap` (higher steady hover `~10 mm` above liquid + subtle ring ripple on `WaterSurface`!).

### F. Continuous SDF Navigation, Soft Boundaries & Edge Awareness

Replace all three magic clamp circles (`1.10 / 1.22 / 1.55`) and desktop's collision-free straight line with **one lightweight 2D Signed Distance Field (SDF) + whisker steering solver** (zero navmesh bake needed for a compact room!):

- Every `Obstacle2D`, wall plane (`room_3d.rs`), and soft studio boundary (`r_soft = 1.15 m`, `r_hard = 1.38 m` in WebGL) exposes `signed_dist(x, z)` and outward gradient `grad(x, z)`.
- **Capsule radius:** `r_cat = 0.145 m` (`0.104 m` body half-width + `0.04 m` fur/turn margin).
- **Steering tick:**
  1. Direct seek vector `to_goal = normalize(goal - pos)`.
  2. Sample SDF at nose (`+0.20 m`), front-left (`±30°, 0.24 m`), front-right; accumulate repulsive sliding tangent force `F_obs` when `d < r_cat + 0.12 m` (smooth lateral skirt around bowls, armchair legs, cat tree base — **never** snapping directly through them!).
  3. Hard projection safety clamp **only** against true physical walls (`z >= -1.49 + r_cat`, `x ∈ [-1.79 + r_cat, 2.09 - r_cat]`) or soft edge turn-back in WebGL (when user clicks past `r_soft`, place the ripple *at* the edge, have the cat walk to the edge, **glance outward curiously**, then stay grounded inside the well-lit ring — visible intent instead of invisible wall!).
  4. **Ray-pick priority in WebGL:** raycast `[cat, bowls, toy, perch, studioMat, floor]` in that order — clicking a bowl calls the cat to *inspect/eat/drink* from it instead of deleting it!

### G. Vertical Elevation & Perch Jumping

1. Promote every elevated surface in `SupportSurface` with `jumpable_perch: true` (`WindowPerch` widened to `0.22 m` deep, `Armchair` seat excluding `ThrowPillow` footprint, `CatTreeMid` `0.525 m`, `CatTreeTop` `0.928 m`).
2. Compute a valid **launch pad** on the floor (`0.38–0.52 m` horizontally from perch edge along clear SDF ray) and **landing spot** (`>= 0.12 m` inset from perch edges!).
3. Add a 4-phase vertical jump state machine driven by `cat-core`:
   - `LookUp` (0.35 s, head pitches up toward target perch, ears lock forward)
   - `Crouch` (0.40 s, pelvis drops, weight shifts back, tail twitches)
   - `BallisticArc` (`x(t), z(t)` linear; `y(t) = lerp(y0, y1, u) + 4 * apex_extra * u * (1 - u)`, `apex_extra = max(0.14, 0.22 * |y1 - y0|)`)
   - `LandSettle` (0.28 s front-paw shock absorption, squash pelvis `-0.035 m`, turn to face room center/window!)
4. **High-perch awareness:** while perched on `y > 0.30 m`, forbid random horizontal walks off the edge — cat must choose a `JumpDown` path to a clear floor landing pad.
5. **WebGL studio option:** keep default open 360° orbit unobstructed by placing **low, sleek, non-blocking affordance props** on a toggle or far perimeter (`h <= 0.14 m` warm rounded wool cushion on one side, ceramic food+water mat, optional low `0.32 m` window bench/box outside the close-up cone) so close-up 360° camera stays crystal-clear while still showcasing elevation jumps!

### H. Novelty Detection & Sniff-Newly-Placed-Objects Loop

1. Route every spawn/move/toggle through `cat_place_object(id, kind, x, y, z, shallow)` (both WASM and desktop).
2. On spawn or move (`delta > 0.15 m`):
   - Set `object.familiarity = 0.0`, `object.placed_at_s = now`.
   - Emit `WorldEvent::ObjectChanged { id, old_pos, new_pos }` → interrupts low-priority idle/wandering.
3. **Novelty investigation state machine** (weighted by `curiosity` vs `neuroticism`!):
   - `OrientStartle` (0.25–0.5 s): ears swivel toward sound/object, pupils dilate slightly, head locks onto `new_pos`.
   - `CautiousApproach`: slower stalk walk (`0.72×` natural speed), stops at `reach_m + 0.06 m` (further back if shy/high neuroticism).
   - `ExtendSniff` (1.4–2.5 s): body leans forward, paws stay planted further back (classic cautious cat neck stretch!), whisker spread `+0.6`, subtle nose-bob.
   - `InteractOrRub`: either cheek-rubs corners (`scent_marked += 0.35`, raising comfort), gently taps toy with one forepaw (`Tap_Test`), or proceeds to `Eat`/`Drink`.
   - `Habituate`: `familiarity` decays toward `1.0` over ~30–60 s (`1 - exp(-t / 25.0)`), so returning cats don't endlessly re-sniff the same stationary bowl.
4. **Vanish / move curiosity (Object Permanence):** When a toy/bowl disappears or moves, the cat does a `0.8 s` gaze check toward `last_known_pos` (ears alert, slight head tilt) before searching or returning to idle.

### I. Episodic Spatial Memory & Belief-Driven Navigation

Replace omniscient `brain.rs:1758` lookups with **belief vs truth**:

1. **Food & Water:**
   - Cat navigates to `memory.believed_pos` (not live `room.pos`!).
   - Upon arriving within sensory range (`0.55 m` visual cone or `0.90 m` fresh wet-food scent radius!), cat perceives **actual** `RoomObject`:
     - If missing (e.g., `water_separated` toggled while cat slept!): mark `negative_surprise = 1.0`, look left/right, emit brief scan patrol (`ScanForStation`), then discover new pos and update `believed_pos`!
     - If empty/stale: record `believed_fill = 0.0, last_verified_s = now`, wait a cooldown (e.g., 180 s or until a `Feed`/`Water` sound event resets `believed_fill = 1.0`!) instead of fruitlessly re-walking every decision tick — and shift toward `BegAtBowl` / vocal solicitation!
2. **Sleep / Perch Habit Formation:**
   - After resting ≥ 30 s at spot `id`, update `comfort_ema = lerp(comfort_ema, actual_comfort, 0.25)` where `actual_comfort = warmth_bonus + softness + safety_height + low_disturbance - stale_litter_penalty`.
   - `choose_rest_anchor()` adds `+0.28 * (comfort_ema - 0.5)` so individual cats genuinely develop favorite afternoon sunbeam rugs, preferred boxes, or favorite perch corners — persisted across restarts in `save.rs`.
3. **Morning Sunbeam Anticipation:** Store `last_warm_sunbeam_pos` + coarse hour bucket (`morning/noon/afternoon`). Even slightly before sun peaks, a `SunbeamChaser` wanders back to inspect yesterday's sunny spot!

---

## Phased Implementation Roadmap (Minimal, High-Leverage Order)

| Phase | Target Files | Change | User-Visible Proof |
|---|---|---|---|
| **P1 — Shared Ground & Coordinate Truth** | `room.rs`, `room_3d.rs`, `game.rs`, `build_v3_studio_card.py` | Unify metric `(x, y, z)` coordinates; fix mirrored Food/Water/Tidy; add `sample_ground(x, z)` so paws & bowls rest on oak (`0.0`) or rug (`0.006 / 0.011`) with beveled edge; add hollow bowl + `WaterSurface` fill scale + `bowl_shallow` mesh toggle; spawn missing `CardboardBox` + `TidyCorner` meshes in desktop. | Zero floating paws off rug; zero mirrored anchors; empty water looks empty; shallow vs deep bowl visually switches. |
| **P2 — Real Moving Sunbeam & Thermal Curiosity** | `room.rs`, `renderer.rs`, `room.wgsl`, `build_v3_studio_card.py` | Ray-plane window-to-floor trapezoid projection (`angle_rad`, mullion gobo, zero night beam + `LampPool`); pipe `snap.time.sunbeam_*` into WebGL & Desktop; add `CoolOak` vs `WovenRug` thermal preference + drowsy beam-drift micro-shuffle; replace pure random WebGL wander with curiosity targets (sun patch, mat rim, bowl, toy). | Visible moving sunlit window patch sweeps the floor across day modes; cat seeks beam when chilly/sleepy and bare cool oak when warm. |
| **P3 — Bowl Rim Alignment & Sniff Ritual** | `v3_cat_meta.json`, `build_v3_studio_card.py`, `game.rs`, `skeleton.rs` | Export exact `Eat_Drink` nose reach; replace `0.23 ± 0.045` slop with `reach_m - 0.005 ± 0.015`, `|bErr| <= 0.04`; add spine/neck/head IK targeting live `content_height`; split `Sniff_Inspect`, `Eat_Kibble`, `Drink_Lap` (+ water ripple); clamp pitch `>= -88°`. | Snout physically dips into kibble/water surface across all 9 breeds (`0.93–1.06`) with zero air-lapping or rim clipping. |
| **P4 — SDF Steering & Soft Edge Behavior** | `cat-core/src/spatial.rs`, `game.rs`, `build_v3_studio_card.py` | Replace `1.10/1.22/1.55` magic clamps & straight-line desktop clip with capsule SDF whisker steering around bowls/armchair/tree/walls; fix WebGL click raycast priority so bowls are clickable; soft studio edge glance-out. | Zero clipping through furniture/bowls; natural curving detours around obstacles. |
| **P5 — Elevation Perches, Novelty & Spatial Memory** | `spatial.rs`, `brain.rs`, `save.rs`, `room_3d.rs`, `build_v3_studio_card.py` | Widen `WindowPerch` sill to `0.22 m`; add `CatTreeMid`/`Top` perches + 4-phase ballistic jump arc; wire `cat_place_object` novelty sniff-stretch-rub flow + vanish glance; persist `SpatialMemory` in `save.rs`. | Cat jumps onto sill/chair/tree cleanly, cautiously sniffs newly placed/moved objects, checks old water spot before discovering new one, and remembers favorite sunbeam naps. |

---

## Measurable Verification Gates

1. **Zero Ground Float / Penetration:** Across 200 samples covering `r ∈ [0, 1.45]` (both on-rug and off-rug), `|min_paw_y - sample_ground(paw_x, paw_z)| <= 0.003 m` (`3 mm`).
2. **Coordinate Parity Test:** Automated unit test asserting `dist(anchor_pos_3d(id), mesh_interact_center(id)) <= 0.02 m` for all 9+ room anchors (zero X-mirroring, zero phantom missing meshes).
3. **Snout-to-Content Alignment:** Across smallest (`0.93` Chinchilla) and largest (`1.06` Ragdoll) breeds and `fill ∈ {0.2, 0.6, 1.0}`, during `Eat_Drink` peak down-phase: radial offset from bowl center `<= 0.035 m` (inside `0.072–0.095 m` rim) AND vertical distance `|nose_y - content_surface_y| <= 0.015 m` (down from `46–60 mm` hover!).
4. **Sunbeam Coupling & Night Zero:** Moving clock `08:00 -> 13:00 -> 17:30` shifts rendered floor sunbeam centroid monotonically `>= 0.45 m` across the room; at `21:30`, `sunbeam_warmth == 0.0` in **both** `cat-core` and Desktop/WebGL shader uniforms.
5. **Obstacle Clearance:** 10-minute headless navigation soak over all anchor pairs verifies `min_sdf(cat_center_x, cat_center_z) >= r_cat - 0.01 m` for walls, armchair, cat tree base/posts, bowls, and lamp pole (0 clip frames!).
6. **Novelty & Memory Tests:** Moving `WaterBowl` while cat sleeps causes next `Drink` trip to visit `old_pos` first, trigger `negative_surprise > 0`, scan, then discover `new_pos` and update `SpatialMemory`. Newly spawned object triggers `ExtendSniff` before `Eat`/`Rub` (`familiarity` rises `0.0 -> >= 0.8` after habituation).
