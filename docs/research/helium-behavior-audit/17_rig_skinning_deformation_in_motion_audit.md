# Rig Skinning, Weight Painting & Mesh Deformation in Motion Audit

**Confidence:** `HIGH` (all metrics measured directly from `cat_v3_studio_rigged.blend` in headless Blender 5.2.6 LTS with exact LBS evaluation, cross-checked against `01_straighten_and_detail_head.py`, `02_build_fur_cards_and_photo_coats.py`, `03_morphs_rig_and_breed_gaits.py`, `build_v3_studio_card.py`, `v3_landmarks.json`, `rebuild_03.log`, and verification renders).
**Scope:** Read/inspect only. Zero edits made to `<REPO_ROOT>` or build outputs.
**User quote:** *"It looks like a real cat once it starts moving, it doesn't feel like it."*

---

## 1. Executive Summary & Failure Matrix

In a static front/idle pose, the cat reads convincingly because 86% of its triangles sit on the head, Blender hides joint collapse behind `use_deform_preserve_volume = True` (Dual Quaternion Skinning, unavailable in glTF/Three.js), and the chest mane cards align with rest-pose skin. The instant the cat **walks, turns, looks ≥ 40°, eats, sits, naps, blinks, or switches breeds**, 9 compounding rigging, weighting, topology, and export failures trigger visible creasing, shearing, floating fur, volume collapse, and rigid drift.

| Priority | Failure Mode | Hidden in Idle? | Peak Measured Severity | Primary Source |
| :--- | :--- | :--- | :--- | :--- |
| **P0-1** | Hard `z/y/x/d_eye` weight cutoffs & 4-way belly tear | Yes (rest = 0° bend) | **`L1 = 2.000`** max edge jump (`900` edges `>0.5`, `36` `>1.0`); `94` low-belly verts 0% spine-owned | `03_morphs_rig_and_breed_gaits.py:578-629` |
| **P0-2** | **125/125** chest mane fur cards locked rigid to `Head` | Yes (rest matches chest) | **`63.8 mm`** drift (`Idle f=45`), **`138.3 mm`** (`Idle+RT`), **`124.6 mm`** (`Eat_Drink`), **`85.4 mm`** (`Sit_Loaf`) | `02_build_fur_cards_and_photo_coats.py:678` + `03_...py:665-667` |
| **P0-3** | DQS preview vs glTF/Three.js LBS collapse + over-smoothed weights | Yes (Blender uses DQS) | **`det_min = 0.258`** (**74.2% collapse**, `54.0 mm` DQS-vs-LBS gap) in `Flop_Melt`; `0.317` (`47.9 mm`) in `Eat_Drink`; `0.630` (`20.0 mm`) in `Walk_Brisk` | `03_...py:560, 606-629, 643, 1170, 1188` |
| **P0-4** | **`Hock_R` outside mesh**, `Elbow_R` 16 mm off-center, asymmetric limbs & tail | Yes (no bend around wrong pivot) | `Hock_R` **`in_bbox=False`**, `37 mm` forward & `15 mm` lateral; `Hip` L/R diff **`6.01 mm`**; `Tail5` **`+51.0 mm`** off midline | `03_...py:488, 505-530`; `v3_landmarks.json:47-99` |
| **P0-5** | Body/joint polygon starvation & giant spine/forearm slivers | Partially (hidden by texture) | Head/neck **`86.0%`** (`38906` tris); all 4 legs **`5.4%`** (`2455`); elbows `99/125` tris; max edge **`127.4 mm`** (spine), **`71.3 mm`** (forearm) | `01_straighten_and_detail_head.py:254-268` |
| **P0-6** | Neck shear cliff at ≥ 40° yaw & stacked clip+runtime yaw (`±88°`) | Yes (straight 0° rest) | At `40°`: edge stretch **`0.13x..6.15x`**; at `Idle+RT`: **`0.01x..16.50x`** (`det_min=0.778`); `110°`: `det_min=0.677` | `03_...py:894, 910-913`; `build_v3_studio_card.py:1654-1688` |
| **P1-1** | Rigid single-root fur cards & rest KDTree anchor mismatch | Partially (shingled tail) | **`62/195`** tail cards `>5 mm` off nearest vertex at rest (max **`11.76 mm`**); morph drift max **`6.29 mm`** (`Ragdoll`) | `02_...py:551, 681-702`; `03_...py:638-675` |
| **P1-2** | Eyelid cannot close, clips skin & rim, morph eye-pivot drift, floating brows | Yes (open at rest, static eyes) | Blink `-68°` stops at **`-2.9°`** (`~35°` gap); `92/162` verts inside skin at `-36°`; Ragdoll blink arc error **`5.52 mm`**; brows float **`4.16–6.73 mm`**; `Eye_L/R` `0.00°` in all 9 clips | `01_...py:426-429`; `03_...py:174-217, 263-273, 481-484, 916-917`; `build_v3_...py:1698-1700` |
| **P1-3** | `export_morph_normal=False`, frozen card normals & morph sum `> 1.0` | Yes (hidden on Basis mesh) | `RegalRagdoll`: **`p99 = 23.70°`**, **`2918`** verts `>10°`, **`319`** `>20°`, **`max = 90.0°`**; `Seal Point` sum = **`1.13`** | `03_...py:394-404, 1184`; `02_...py:712`; `build_v3_...py:83,113,123,143,1405` |
| **P1-4** | Non-uniform `Tail1` scale shears `Tail2..Tail6` | Yes (hidden at default `1.0`) | At `1.25×`: **`12.2°`** bone axis skew on `Tail3` (`angle(X,Y)=102.2°`), `1.000→1.238×` bone-length warp | `build_v3_studio_card.py:104, 1664` |
| **P2-1** | Pre-baked neck straighten warp, glTF dual-texture warning, 1-bone spine segs | Subtle | `rebuild_03.log:38` sampler warning; collar diagonal fold on macro renders | `01_...py:153-187`; `03_...py:113-141` |

---

## 2. Visual Verification Evidence (`verify_v3/`)

Inspected directly via `view_file`:

- **`07_bsh_walk_fixed.png`** (plus `09_bsh_walk_profile.png`): Distinct protruding dewlap/throat shelf where `100% Head` vertices stop against `Neck1/Chest`; sharp pinched crease/dimple behind the front-left shoulder blade; lumpy sawtooth fold along the lower belly where `z < 0.165` hands belly vertices directly to leg bones; rounded low-poly elbow contour.
- **`08_tabby_walk_fixed.png`** (plus `10_tabby_walk_profile.png`): Unmistakable **dark diamond crease folds directly at the front-left elbow (`UpperArm_L/Forearm_L`) and hind-left hock (`Thigh_L/Shin_L`)** cutting straight across tabby stripes; heavy chest/throat shelf ledge below the chin; sharp angular shading break down the long front-left forearm triangle.
- **`05_bsh_macro_fixed.png`**: All **4 brow vibrissae** visibly hover off the forehead near the ear bases (`4.16–6.73 mm` gap); jagged dark-notched inner-ear furnishing cards poke across ear edges; diagonal fold across lower neck/chest.
- **`06_ragdoll_macro_fixed.png`**: Same floating brow vibrissae and notched ear cards; prominent diagonal fold across lower-left chest/neck as the head turns right (chest mane cards locked rigidly to `Head`); minor white stipple/card edge artifacts along muzzle/jaw.
- **Additional corroborating renders (`06_looking_right.png`, `07_orbit_back_unobstructed.png`, `08_turn_step_pivot.png`)**: `06_looking_right.png` exposes a massive flat chest-to-shoulder shelf seam and horizontal throat pinch under `44°` yaw plus dark shingled scales along the brown tail plume; `08_turn_step_pivot.png` and `07_orbit_back_unobstructed.png` show the tail visibly rooted **right-of-center** (cat's left, `+X`) with dark concave divots where rigid tail cards sink into the curved tail mesh.

---

## 3. Code-Cited Findings & Measured Data

### P0-1: Hard Spatial Cutoff Cliffs & 4-Way Cross-Leg Belly Contamination

In `03_morphs_rig_and_breed_gaits.py:578-624`, skin weights are partitioned using boolean axis-aligned boxes plus `+10.0` distance penalties, then `Head` is hard-stamped to `1.0` inside a `7.8 cm` sphere **after every single Laplacian smoothing pass**:

- Lines `578`: `is_tail = (z > 0.270) & (y > 0.160)`
- Lines `582, 609-610, 623-624`: `is_face = (dist(eye_mid) < 0.078) & ~is_ear_l & ~is_ear_r` → overwritten to `Head = 1.0` inside the smoothing loop (`for _ in range(16)`).
- Lines `583-587`: `is_low = z < 0.165`, split hard on `x > 0` vs `x <= 0` and `y < 0.02` vs `y >= 0.02` — **banning `Pelvis`, `Spine1`, `Spine2`, and `Chest` from every vertex below `z = 0.165`**, including the lower chest brisket and belly!
- Lines `603-604`: lateral `+10.0` penalty at `x < -0.015` and `x > 0.015` creates another hard strip inside the sternum and groin.

**Measured edge weight jumps (`67,690` edges on `Cat_Body`, L1 = `∑|w_a - w_b| ∈ [0, 2]`):**

| Cutoff Boundary | Edges Crossed | `L1 > 0.5` | `L1 > 1.0` | Max `L1` | Max `Δw` | Worst Location & Bones |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `y = 0.02` (FL/BL split) | 52 | 14 | 3 | **`2.000`** | `0.308` | `(-0.003, +0.022, +0.129)` `Thigh_L → UpperArm_R` (`17.6 mm`) |
| `x = 0` (L/R low leg) | 44 | 30 | 5 | **`2.000`** | `0.350` | `(-0.003, +0.022, +0.129)` `Thigh_L → UpperArm_R` (`17.6 mm`) |
| `y = 0.160` (tail Y cut) | 33 | 14 | 9 | **`1.503`** | `0.325` | `(+0.023, +0.148, +0.315)` `Tail2 → Pelvis` (`36.9 mm`) |
| `z = 0.165` (leg Z cut) | 239 | 12 | 1 | **`1.195`** | `0.299` | `(+0.054, +0.005, +0.166)` `UpperArm_L → Hip_L` (`13.8 mm`) |
| `d_eye = 0.078` (face stamp) | 739 | **177** | 5 | **`1.114`** | **`0.557`** | `(+0.062, -0.193, +0.381)` ear base `Head → Ear_L/Neck` (`3.8 mm`) |
| `|x| = 0.015` (L/R guard) | 181 | 11 | 0 | `0.989` | `0.269` | `(+0.010, +0.185, +0.185)` `Hip_L → Pelvis` (`20.5 mm`) |
| `z = 0.270` (tail Z cut) | 29 | 10 | 0 | `0.945` | `0.315` | `(+0.031, +0.224, +0.272)` `Tail2 → Hip_L` (`35.5 mm`) |
| **Entire mesh** | 67,690 | **900** | **36** | **`2.000`** | `0.557` | `p95 = 0.275`, `p99 = 0.543` |

**Top 6 worst edges (all guaranteed tearing/pinching sites in stride):**
1. `L1 = 2.000` (`17.6 mm`) @ `(-0.003, +0.022, +0.129)`: `Thigh_L 0.26, Hip_L 0.26` ↔ `UpperArm_R 0.30, Forearm_R 0.30` (zero shared bones — pure opposite-diagonal tear across one belly edge!)
2. `L1 = 1.503` (`36.9 mm`) @ `(+0.023, +0.148, +0.315)`: `Tail2 0.27, Tail1 0.26` ↔ `Pelvis 0.38, Hip_L 0.26`
3. `L1 = 1.428` (`42.8 mm`) @ `(+0.003, +0.152, +0.315)`: `Pelvis 0.29, Tail2 0.26` ↔ `Pelvis 0.38, Hip_L 0.26`
4. `L1 = 1.428` (`39.2 mm`) @ `(-0.004, +0.151, +0.315)`: `Pelvis 0.29, Tail2 0.26` ↔ `Pelvis 0.38, Hip_R 0.23`
5. `L1 = 1.344` (`18.6 mm`) @ `(-0.002, +0.015, +0.129)`: `Forearm_L 0.34, UpperArm_L 0.34` ↔ `UpperArm_R 0.30, Forearm_R 0.30`
6. `L1 = 1.323` (`21.5 mm`) @ `(-0.076, -0.005, +0.182)`: `Hip_R 0.33, Thigh_R 0.33` ↔ `UpperArm_R 0.27, Shoulder_R 0.27` (flank crease!)

**Low-belly contamination (`94` verts with `z < 0.165, |x| < 4 cm, y ∈ [-0.06, 0.10]`):**
Dominant bones: `Forearm_L (25)`, `Thigh_L (24)`, `Thigh_R (21)`, `UpperArm_L (12)`, `UpperArm_R (9)`, `Forearm_R (3)` — **`0` vertices owned by `Spine1`, `Spine2`, `Chest`, or `Pelvis`**. When diagonal pairs stride apart by `156 mm` in `Walk_Brisk`, the ventral belly gets pulled four directions simultaneously.

---

### P0-2: 125/125 Chest Mane & Neck Bib Fur Cards Locked Rigidly to `Head`

`02_build_fur_cards_and_photo_coats.py:665-678` reuses the cheek zone vector `(0.0, 1.0, 0.0)` for all chest mane / neck bib cards (`z` down to `0.183 m`):
```python
# 02_build_fur_cards_and_photo_coats.py:678
add_curved_fur_card(..., zone_vec=(0.0, 1.0, 0.0), ...)
```
Then `03_morphs_rig_and_breed_gaits.py:665-667` routes every card with `zv[1] > 0.5` rigidly to `Head`:
```python
elif zv[1] > 0.5:
    # Cheek/jawline card -> 100% rigid to Head!
    fc_vgs[b_idx["Head"]].add(card_v_indices, 1.0, "REPLACE")
```
**Measured result:** **`125 / 125`** chest mane cards (`zv[1] > 0.5, z < 0.310`) are **100% rigid to `Head`**, ignoring `Chest`, `Neck1`, and `Neck2` completely.

| Pose | Max Mane Root Drift vs Body | Median Drift | Cards `> 5 mm` Off Body |
| :--- | ---: | ---: | ---: |
| `Idle_LookAround f=0` | `12.6 mm` | `6.4 mm` | `6 / 125` (rest KDTree offset) |
| `Idle_LookAround f=45 (R 44°)` | **`63.8 mm`** | `37.5 mm` | **`105 / 125`** |
| `Idle_Look + Runtime (+44°)` | **`138.3 mm`** | **`84.6 mm`** | ~`125 / 125` (27.7% of cat height!) |
| `Eat_Drink f=22` | **`124.6 mm`** | `63.9 mm` | **`120 / 125`** |
| `Sit_Loaf f=30` | **`85.4 mm`** | `42.6 mm` | **`110 / 125`** |
| `Flop_Melt f=30` | **`64.9 mm`** | `28.0 mm` | — |

---

### P0-3: DQS-vs-LBS Volume Collapse & Over-Smoothed Gaussian Weights

`03_morphs_rig_and_breed_gaits.py:560, 643` enables `use_deform_preserve_volume = True` (Dual Quaternion Skinning) on both `Cat_Body` and `Cat_FurCards`. **glTF 2.0 (`export_skins=True`, `:1170, 1188`) and Three.js `SkinnedMesh` exclusively run Linear Blend Skinning (LBS).** Blender's viewport therefore hides catastrophic volume collapse shipped to browsers.

Simultaneously, `03_...py:606` uses a massive **`28 mm` Gaussian sigma** across bones only `28.7–80.6 mm` long, followed by **16 Laplacian smooth passes** (`:618-624`) and **top-4 truncation** (`:626-629`). Measured vertex group ownership:

- **`w > 0.50` count = `0`** on **`Neck2` (`max 0.356`), `Neck1` (`0.417`), `Chest` (`0.417`), `Spine2` (`0.330`), `Spine1` (`0.356`), `Pelvis` (`0.445`), `Shoulder_L` (`0.472`), `UpperArm_L` (`0.490`), `Shin_L` (`0.475`), `Tail1` (`0.319`)**.
- Only `Head` (`8658`), `Ear_L/R` (`2213/2316`), `Forearm_L` (`51`), `Hip_L` (`40`), and `Thigh_L` (`4`) hold majority weights anywhere on the cat.

**Exact simulated Three.js LBS deformation across all actions (`det(3×3)` < 1.0 = volume collapse):**

| Action / Frame | Min `det` (Loss %) | `< 0.70` | `< 0.50` | Edge Stretch `[min, max]` | DQS-vs-LBS Max Gap | Worst Vertex Owner Blend |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `Idle_LookAround f=45` | `0.964` (3.6%) | 0 | 0 | `[0.05x, 5.56x]` | `1.3 mm` | `Head 0.39, Neck1 0.22, Neck2 0.20` |
| `Idle_Look + RT (+44°)` | `0.778` (22.2%) | 0 | 0 | **`[0.01x, 16.50x]`** | `7.8 mm` | `Head 0.47, Neck1 0.19, Neck2 0.18` |
| `Walk_Plush f=10` | `0.858` (14.2%) | 0 | 0 | `[0.25x, 5.99x]` | `8.6 mm` | `UpperArm_L 0.33, Forearm_L 0.24, UpperArm_R 0.24` |
| `Walk_Cobby f=10` | `0.824` (17.6%) | 0 | 0 | `[0.17x, 4.70x]` | `9.7 mm` | `Thigh_L 0.33, Shin_L 0.23, Thigh_R 0.22` |
| `Walk_Brisk f=8` | `0.779` (22.1%) | 0 | 0 | `[0.24x, 5.81x]` | `10.4 mm` | **`Thigh_R 0.29, Hip_R 0.29, UpperArm_R 0.21`** |
| `Walk_Brisk f=15` | **`0.630` (37.0%)** | **122** | 0 | `[0.23x, 5.38x]` | **`20.0 mm`** | `UpperArm_L 0.47, Forearm_L 0.45, Shoulder_L 0.06` |
| `Turn_Step f=6` | `0.709` (29.1%) | 0 | 0 | `[0.33x, 2.92x]` | `13.7 mm` | `Forearm_R 0.50, UpperArm_R 0.44, Paw_FR 0.04` |
| `Sit_Loaf f=30` | **`0.571` (42.9%)** | **461** | 0 | `[0.09x, 6.63x]` | **`18.1 mm`** | `Thigh_L 0.42, Hip_L 0.42, Thigh_R 0.08` |
| `Eat_Drink f=22` | **`0.317` (68.3%)** | **462** | **294** | `[0.12x, 8.22x]` | **`47.9 mm`** | `UpperArm_R 0.31, Forearm_R 0.30, UpperArm_L 0.20` |
| `Flop_Melt f=30` | **`0.258` (74.2%)** | **1563** | **729** | **`[0.08x, 8.64x]`** | **`54.0 mm`** | `Forearm_L 0.37, UpperArm_L 0.37, UpperArm_R 0.13` |

*(No vertex inverted completely `det < 0`, but 729 vertices in `Flop_Melt` and 294 in `Eat_Drink` collapse below 50% local volume — and every peak `DQS-vs-LBS` gap sits directly at `(±0.01, +0.01, +0.13)`, the exact 4-way belly tear from P0-1.)*

---

### P0-4: Misplaced Limb Joints (`Hock_R` Outside Mesh) & Rest-Pose Asymmetry

`01_straighten_and_detail_head.py` only straightened the head/neck — the torso, legs, and tail stayed asymmetric (`v3_landmarks.json:47-99`), and `03_...py:505-530` hard-coded joint offsets relative to asymmetric paw centers:

- **Limb-joint containment vs actual `Cat_Body` cross-section:**
  - **`Hock_R` (`Shin_R.head_local`):** bone at `(-0.055, +0.138, +0.095)` vs mesh slice `x ∈ [-0.061, -0.016], y ∈ [+0.139, +0.208]` (center `(-0.040, +0.175)`). **`in_bbox = False` — completely outside the right hind leg in empty air**, `37.0 mm` in front of and `15.0 mm` lateral to the leg center!
  - **`Elbow_R` (`Forearm_R.head_local`):** bone at `(-0.056, -0.101, +0.122)` vs mesh slice `x ∈ [-0.085, -0.030], y ∈ [-0.106, -0.054]` (center `(-0.060, -0.085)`). `16.0 mm` forward of elbow center (only `5 mm` inside front skin).
  - `Elbow_L`: `(+0.044, -0.095)` vs center `(+0.048, -0.090)` (`3.6 mm` X, `5.6 mm` Y error).
  - `Hock_L`: `(+0.058, +0.167)` vs center `(+0.055, +0.171)` (`3.8 mm` X, `1.4 mm` Y error).
- **Rest-pose paw asymmetry (`v3_landmarks.json:79-99`):** `HL.y = +0.1731` vs `HR.y = +0.1440` (**`29.1 mm` Y offset!**), `FL.x = +0.0380` vs `FR.x = -0.0507` (`12.7 mm` X offset).
- **Asymmetric bone lengths:** `Hip_L` **`77.19 mm`** vs `Hip_R` **`83.20 mm`** (`-6.01 mm`), `Shoulder_L` **`56.19 mm`** vs `Shoulder_R` **`59.80 mm`** (`-3.61 mm`), `Ear_L` `55.57` vs `Ear_R` `54.39` (`+1.18 mm`), `Thigh_L` `86.02` vs `Thigh_R` `84.90` (`+1.12 mm`).
- **Off-center tail chain (`03_...py:488`):** `Tail1` `+12.0 mm`, `Tail2` `+29.8 mm`, `Tail3` `+32.9 mm`, `Tail4` `+43.2 mm`, `Tail5` **`+51.0 mm`**, `Tail6` `+46.1 mm` left of midline (`X = 0`), visible as a crooked tail root in `08_turn_step_pivot.png` and `07_orbit_back_unobstructed.png`.

---

### P0-5: Starved Body/Joint Topology & Giant Sliver Triangles

`01_straighten_and_detail_head.py:254-268` collapses the source 765k-poly mesh with `ratio = 0.062` and `Body_Decimate` vertex weight `0.72` (head) vs `1.00` (body), `vertex_group_factor = 0.50`:

| Region | Triangle Count | Share of `45,228` Total | Deformation Consequence |
| :--- | ---: | ---: | :--- |
| Head + Neck (`y < -0.13, z > 0.24`) | `38,906` | **`86.0%`** | Over-dense rigid dome |
| Torso (`y ∈ [-0.13, 0.16], z > 0.14`) | `2,621` | **`5.8%`** | Spine bends faceted across 1–2 tris |
| All 4 Legs combined (`z <= 0.17`) | `2,455` | **`5.4%`** | Harsh creases, UV stretch |
| Tail (`y > 0.16, z > 0.25`) | `1,467` | `3.2%` | Coarse card-base attachment |
| `Elbow_L` / `Elbow_R` bands (`z ∈ [0.10, 0.14]`) | `99` / `125` | `0.2%` / `0.3%` | Diamond creases (`08_tabby_walk_fixed.png`) |
| `Hock_L` / `Hock_R` bands (`z ∈ [0.075, 0.115]`) | `144` / `136` | `0.3%` / `0.3%` | Diamond creases (`08_tabby_walk_fixed.png`) |

- **`73` edges `> 40 mm`**, `10` edges `> 60 mm`, `3` edges `> 80 mm`:
  - Spine diagonals: **`127.4 mm`** `(-0.030, 0.017, 0.321) ↔ (0.065, -0.068, 0.326)` and **`112.1 mm`** `(-0.030, 0.017, 0.321) ↔ (0.061, -0.049, 0.325)` — a single triangle spanning nearly the entire thoracic spine!
  - Front-left forearm vertical edge: **`71.3 mm`** `(0.015, -0.063, 0.123) ↔ (0.022, -0.077, 0.054)` — running unbroken from elbow to wrist!
- `1` near-degenerate triangle (`area = 5.86e-12 m²`), plus vertex `2787` producing the `90.0°` morph-normal flip (see P1-3).

---

### P0-6: Neck Shear Cliff at ≥ 40° & Stacked Clip+Runtime Yaw (`±88°`)

`03_morphs_rig_and_breed_gaits.py:894, 910-913` peaks `Idle_LookAround` at **`±44°`** (`Chest 10%`, `Neck1 28%`, `Neck2 32%`, `Head 30%`). Then **`build_v3_studio_card.py:1654-1688`** mutates Euler `rotation.z +=` directly after `mixer.update(dt)` — adding up to **`±18.3°` on `Neck2`** and **`±25.8°` on `Head`** on top of the active clip quaternion, allowing **up to `±88°` stacked yaw** (`toyActive` / `Turn_Step` / `Idle_LookAround`!).

**Clean NLA-muted neck LBS test (`11,135` verts `z > 0.24, y < -0.10, d_eye > 6.8 cm`):**

| Total Yaw (Distribution) | `det_min` | `p01` | Verts `< 0.85` | Verts `< 0.70` | Neck Edge Stretch `[min, max]` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `0°` (rest) | `1.000` | `1.000` | 0 | 0 | `[1.00x, 1.00x]` |
| **`40°`** (10/28/32/30%) | `0.951` | `0.955` | 0 | 0 | **`[0.13x, 6.15x]`** |
| **`55°`** | `0.910` | `0.916` | 0 | 0 | **`[0.09x, 8.15x]`** |
| **`70°`** | `0.857` | `0.867` | 0 | 0 | **`[0.16x, 10.13x]`** |
| **`88°`** (Clip 44° + RT 44°) | **`0.782`** | `0.797` | **`4,244`** | 0 | **`[0.11x, 12.45x]`** |
| **`110°`** | **`0.677`** | `0.698` | **`6,163`** | **`296`** | **`[0.10x, 15.15x]`** |
| Runtime-only `N2 +18.3° / H +25.8°` | `0.904` | — | 0 | 0 | `[0.06x, 9.90x]` |
| Clip+RT `N2 32° / H 40°` | **`0.761`** | — | **`4,188`** | 0 | **`[0.02x, 14.85x]`** |

**Key insight:** True radial candy-wrapper collapse only explodes above `~80°` (which runtime stacking hits!). Between `40°` and `70°`, the *primary* visual break is **the `100% Head` hard-stamp shelf (`d_eye = 0.078`) shearing against `Head 0.39 / Neck1 0.22 / Neck2 0.20` at `(-0.011, -0.199, +0.282)`**, crushing throat edges to `1–13%` and stretching adjacent edges **`6.15×–16.50×`**!

---

### P1-1: Rigid Single-Root Fur Cards & Rest/Morph Anchor Drift

`03_morphs_rig_and_breed_gaits.py:638-675` copies weights from a **single KDTree vertex** nearest `root_co = verts[v_start + 1]` onto **all 12 vertices** of each fur card (`length` up to `35.0 mm` on tail — longer than `Tail2`'s entire `30.5 mm` bone!). Meanwhile `02_build_fur_cards_and_photo_coats.py:551` originally snapped cards via `BVHTree.find_nearest` (surface face, not vertex).

- **Rest-pose `root_to_body_dist`:**
  - `ear` (`104` cards, len max `19.0 mm`): med `1.21 mm`, max `1.81 mm` (`0` cards `> 5 mm`).
  - `cheek+chest` (`298` cards, len max `25.4 mm`): med `1.45 mm`, max `6.86 mm` (`6` mane cards `> 5 mm`).
  - **`tail` (`195` cards, len max `35.0 mm`): med `4.04 mm`, max `11.76 mm` (`62 / 195` cards `> 5 mm` even at rest!)**; tail tip sits `med 9.6 mm, max 24.9 mm` off body.
- **Divergence under morphs (unmatched vertex vs face sampling):** `fc_root_vs_body_drift` reaches **`6.29 mm`** (`Morph_RegalRagdoll`), **`5.79 mm`** (`Morph_DollPersian`), `2.09 mm` (`Morph_SleekTabby`), `1.80 mm` (`Morph_CobbyBSH`).
- Because cards stay rigid rather than bending across their 4 rows, curved tail poses show shingled flat tiles slicing into the tail surface (`06_looking_right.png`, `07_orbit_back_unobstructed.png`, `08_turn_step_pivot.png`).

---

### P1-2: Eye, Cornea, Eyelid, Eye-Rim & Whisker Defects in Motion

1. **Eyelid physically cannot close the eye:** `03_...py:182` builds `Cat_Eyelid_L/R` spanning `elev = 65°..137°`. At full clip blink (`rotX = -68°`, `:916-917`), the lower lip stops at **`-2.9°`** (equator!) vs the lower `Cat_EyeRim` arc at **`-37.7°`** (`~35°` gap leaving the bottom half of the iris exposed!). Even `Flop_Melt` (`-74°`) stops at **`-9°`**.
2. **Double-stacked runtime blink:** `build_v3_studio_card.py:1656-1657, 1698-1700` *adds* `-1.18 rad (-67.6°)` onto keyed clips already at `-68°..-74°`, slamming eyelids to **`-135.6°..-141.6°`** straight through the lower cheek/socket!
3. **Eyelid clips both `Cat_EyeRim` and socket skin:** Measured radial bands: `iris [8.33, 10.85] mm`, `cornea [10.69, 11.96] mm`, **`rim [11.69, 12.60] mm`**, **`lid 12.24 mm`**. The lid passes *inside* the `EyeRim` tube (`0.36 mm` interference) AND sits inside `Cat_Body` skin on **`28/162` verts at `0°` (open)**, **`46/162` at `-10°`**, **`92/162` (`56.8%`) at `-36°` (`Eat_Drink`)**, and **`44/162` at `-68°`**.
4. **Morph-shifted eye/eyelid pivot error (`03_...py:263-273, 397-404, 481-484`):** Shape keys translate eye/lid geometry rigidly (`Ragdoll`: `(+0.4, -4.5, +2.0) mm = 4.94 mm`; `Persian`: `2.51 mm`; `BSH`: `1.34 mm`), while bone pivots stay frozen at Basis `eye_l_pos/eye_r_pos`. Rotating `Eyelid_L` `-68°` on Ragdoll swings the lid on a **`5.52 mm` off-sphere arc** (`2 × 4.94 × sin 34°`)! Rotating `Eye_L` `20°` shifts the eyeball **`1.72 mm`** off-center (`2.09 mm` surface pop-out across full gaze).
5. **Dead eyeballs:** `Eye_L` and `Eye_R` have **`0.00°` rotation delta across all 9 actions** (and zero JS runtime rotation).
6. **Floating brow vibrissae (`01_...py:426-429`):** Measured root-to-skin distance for the 8 brow vibrissae is **`min 4.16 mm, med 5.91 mm, max 6.73 mm`** (clearly floating in `05_bsh_macro_fixed.png` and `06_ragdoll_macro_fixed.png`). Muzzle whiskers (`0.27–1.52 mm`) and `EyeRim` (`0.28–2.82 mm`, morph drift `0.03–0.18 mm`) are well anchored.

---

### P1-3: Morph Target Normal Breakage, Frozen Custom Normals & Weight Sum `> 1.0`

`03_morphs_rig_and_breed_gaits.py:1184` exports the shipped web asset (`cat_v3_studio_web.glb`) with **`export_morph_normal=False`**. Both `Cat_Body` and `Cat_FurCards` carry `has_custom_normals = True`, and `add_morphs_to_mesh` (`:370-390`) writes vertex positions only, leaving Basis custom normals unchanged across all 4 breed shapes.

| Morph Target (`Cat_Body`) | Max Disp | Normal Error `med` | `p95` | `p99` | Max | Verts `> 10°` | Verts `> 20°` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Morph_CobbyBSH` | `17.0 mm` | `3.68°` | `9.55°` | `11.94°` | **`90.0°`** | `854` | `36` |
| `Morph_DollPersian` | `18.6 mm` | `4.25°` | `14.94°` | `18.81°` | **`90.0°`** | **`3,458`** | `158` |
| `Morph_RegalRagdoll` | **`25.2 mm`** | `2.03°` | `14.92°` | **`23.70°`** | **`90.0°`** | **`2,918`** | **`319`** |
| `Morph_SleekTabby` | `9.0 mm` | `1.63°` | `6.84°` | `10.02°` | **`90.0°`** | `227` | `6` |

*(The `90.0°` peak sits on vertex `2787` at `(0.0304, -0.2440, 0.3122)` — a muzzle/cheek seam outlier.)*

- **Compounding fur-shell breakage:** `build_v3_studio_card.py:1382-1437` generates **10 volumetric fur shells** extruding vertices along `objectNormal * (uShellH * vFurLen * 0.0068 * uFurScale)`. Without morph normals, shells on Ragdoll/Persian extrude **`15°–24°` off true surface normal** and break sheen/rim lighting.
- **Additive morph sums `> 1.0`** (`build_v3_studio_card.py:83, 113, 123, 143`): `Cream-White` = `1.03`, `Golden Tabby` = `1.05`, `Tuxedo` = `1.07`, **`Seal Point` = `1.13`** (compounding eyeball scale to `1.0659` and over-pushing cheek/ruff displacements).

---

### P1-4: Non-Uniform `Tail1` Scale Shears Child Bones `Tail2..Tail6`

`build_v3_studio_card.py:1664` applies `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` (`tailScale` up to **`1.16`** on Persian, `:104`) after `mixer.update(dt)`. In any bent pose (`Sit_Loaf`, `Flop_Melt`), non-uniform parent scale shears every rotated child bone axis:

- Stress-tested at `1.25×` in `Sit_Loaf` tail curve: **`Tail2` skew = `11.8°`** (`angle(X,Y)=101.8°`), **`Tail3` = `12.2°`**, **`Tail4` = `5.7°`**, **`Tail5` = `8.0°`**, **`Tail6` = `9.4°`**, and bone-axis length scales warp non-uniformly from `1.000×` to `1.238×` along local `Y`. At `1.16×` (Persian), skew reaches `~7.9°`, ovalizing and distorting the curved tail silhouette and normals.

---

### P2-1: Secondary Build / Hierarchy Issues

- **`rebuild_03.log:38`**: glTF exporter warning `More than one shader node tex image used for a texture` on `Mat_CatV3FurCards` (`UVMap` and `UVMap_Coat` share one sampler config).
- **Pre-rig asymmetric neck warp (`01_straighten_and_detail_head.py:153-187`)**: Smoothly un-yawing the raw scan around `neck_pivot` baked a subtle diagonal skin fold across the throat before skinning (visible in `05_bsh_macro_fixed.png` and `06_ragdoll_macro_fixed.png`).
- **Single-bone neck/spine/forearm segments**: No dedicated twist-helper bones (`Neck_Twist`, `Forearm_Twist_L/R`) to absorb axial roll during head tilts or turning steps.

---

## 4. Exact Blender Weighting, Topology, Rig & Corrective-Pose Fix Specs

### Spec 1 — Rebalance Decimation & Eliminate Joint Slivers (`01_straighten_and_detail_head.py`)
1. Replace `w_dec = 0.72 + 0.28 * smoothstep(...)` with a **3-tier joint-preserving density map** (target `45k–48k` tris total):
   - Head/face/ears (`d_eye < 0.105`): `w_dec = 0.65` → **`~20k–22k` tris (45%)**.
   - **Joint bands** (`Elbow`, `Hock`, `Shoulder`, `Hip`, `Neck1/2`, `Tail1` within `35 mm` of joint centers): `w_dec = 0.45` → **minimum `450` tris per elbow/hock band** (`>= 3` edge loops spanning each bend axis!).
   - Torso/belly/tail shaft: `w_dec = 0.75`, limbs shaft `0.60` → **torso `~10k` (22%), legs+joints `~11k` (25%), tail `~3.5k` (8%)**.
2. Post-decimate cleanup: remove triangles with `area < 1e-8 m²`, enforce `max edge <= 18 mm` on spine/torso and `<= 12 mm` on legs/joints (via `bmesh.ops.subdivide_edges` loop on any edge exceeding threshold, then re-project onto original BVH).
3. Clean pre-rig neck topology with `2–3` Laplacian surface-relax passes (volume-preserving Taubin `λ=+0.33, μ=-0.34`, `8` iters) inside the `neck_pivot` transition band only.

### Spec 2 — Symmetrical Medial-Axis Rig & Twist Helpers (`03_morphs_rig_and_breed_gaits.py`)
1. **Compute every joint center from actual mesh cross-sections** (medial-axis slice centroid, never fixed offset from asymmetric paw X/Y!), then **average & mirror `L/R`** so `abs(len_L - len_R) <= 0.5 mm` and every joint satisfies **`in_bbox == True`** (centered within `<= 3 mm` of slice centroid). Specifically:
   - Move `Hock_R` from `(-0.055, +0.138, +0.095)` back into **`(-0.045, +0.171, +0.095)`** (matching mirrored `Hock_L`).
   - Move `Elbow_R` from `(-0.056, -0.101, +0.122)` back into **`(-0.052, -0.088, +0.122)`** (matching mirrored `Elbow_L`).
   - Center `Tail1` head strictly at **`(0.0, 0.172, 0.272)`** and straighten `Tail2..Tail6` to `|X| <= 5 mm` via a C2 rest-mesh un-curve (matching what `01_...py` did to the head) or symmetrized spline.
2. Add **2 non-destructive twist helpers** (total `38–40` bones, staying well inside WebGL uniform limits): `Neck_Twist` (50% roll/yaw split between `Neck1` and `Neck2` to cut shear in half), plus `Chest_Ribcage` child or keep `Spine2→Chest` breathing morph.
3. For **`Head` / `Tail1` runtime scaling**: delete `bones.Tail1.scale.set(s, 1, s)` (`build_v3_studio_card.py:1664`). Encode tail fluff thickness as a **radial vertex morph (`Morph_TailPlume`)** or pure fur-card/shell scale (`0°` bone shear!). Keep `Head` scale strictly uniform (`setScalar`).

### Spec 3 — Replace Hard Cutoffs with Biharmonic / Geodesic Diffusion Weights (`03_...py:556-635`)
1. **Delete lines `578-610` (`is_low`, `is_fl/fr/bl/br`, `is_tail`, `|x|>0.015`, hard `is_face` stamp).**
2. **Use Blender Automatic Heat Weighting or Surface-Geodesic Bone Diffusion** (fallback if non-manifold: Dijkstra/BFS geodesic distance along mesh edges instead of Euclidean distance!):
   - **Topological limb separation:** Compute weights via mesh-surface geodesic distance (belly verts stay closer along skin to `Spine1/Spine2/Chest/Pelvis` than to legs; opposite legs never bleed across empty air!).
   - **Tight Gaussian falloff:** Change `sigma` from `0.028 m` → **`0.011 m`** (limbs/tail) and **`0.016 m`** (torso/neck), yielding crisp majority ownership (`max_w >= 0.70`) at the mid-shaft of **every** bone (`Chest`, `Spine1`, `Spine2`, `Pelvis`, `Neck1`, `Neck2`, `Shoulder`, `UpperArm`, `Forearm`, `Hip`, `Thigh`, `Shin`, `Tail1..6`).
   - **Belly & brisket lock:** Guarantee `Spine1 + Spine2 + Chest + Pelvis >= 0.70` on all ventral trunk verts (`|x| < 3.5 cm, y ∈ [-0.08, +0.12]`, `z > 0.115`).
   - **Soft face/ear/neck transition:** Replace hard `is_face` stamp inside the smoothing loop with a pre-smooth soft mask `w_face = smoothstep(0.096, 0.062, d_eye)` (zero hard overwrite after smoothing!). Blend `Ear_L/R` smoothly across a `12 mm` cuff at the skull base (`0.0 → 1.0`).
   - **Verify strictly in LBS mode** (`amod.use_deform_preserve_volume = False` during validation!). Smooth only **`4–6` edge-weighted iterations** (weighted by `1/edge_len`) followed by top-4 renormalize.

### Spec 4 — Fur-Card 4-Zone Split, Barycentric Transfer & Per-Row Bending (`02_...py`, `03_...py`)
1. **Fix `_CARDZONE` bug immediately (`02_...py:665-678`):**
   - Change chest mane cards (`z < 0.310`) from `(0, 1, 0)` → **`(0, 0, 1)`** (or add a 4th attribute `_CARDTYPE`: `0=ear, 1=cheek, 2=chest_mane, 3=tail`). Keep shader fluff control independent of skinning zone!
   - Route `ear` → smooth blend `Ear_L/R` + `Head` at base; `cheek` → `Head`; **`chest_mane` → barycentric `Cat_Body` (`Chest`/`Neck1`/`Neck2`)**; **`tail` → barycentric `Cat_Body` (`Tail1..6`/`Pelvis`)**.
2. **Barycentric triangle binding (zero rest/morph drift):** Store `(face_idx, bary_u, bary_v, bary_w)` from `BVHTree.find_nearest` in `02_...py` (as a JSON sidecar or mesh attribute). In `03_...py`:
   - Sample **both** skinning weights AND morph displacements from the **same 3 triangle vertices** (`sum(bary_k * w_k)` and `sum(bary_k * dp_k)` + normal-offset rotation) → **`fc_root_vs_body_drift == 0.00 mm`**.
3. **Per-row flexible card weights (stop rigid shingle poke-through):** On each 4-row (`12`-vert) card:
   - Row 0 (root): `100%` barycentric root weight.
   - Row 1 (`v=1/3`): `85%` root + `15%` tip-surface barycentric weight (lookup `BVH.find_nearest` at row pos on `Cat_Body`!).
   - Row 2 (`v=2/3`): `65%` root + `35%` mid/tip-surface weight.
   - Row 3 (tip): `45%` root + `55%` tip-surface weight (clamped to `top 4` influences per vertex).
   - Clamp tail card length `<= 26 mm` (below `Tail2` length) and bias root offset `-0.8 mm` along skin normal (`02_...py:590`) so cards emerge organically instead of floating.

### Spec 5 — Eyelid Full-Closure, Clearance, Whisker Snap & Morph Eye Pivots
1. **Full-closure upper eyelid (`03_...py:174-217`):**
   - Increase radial clearance: **`r_lid = max_rim_outer_r + 0.00025` (`12.85 mm`)** (or tuck `EyeRim` inner margin behind cornea equator so lid sweeps outside rim with `0` z-fight!).
   - Expand upper lid arc to **`elev ∈ [62°, 158°]`** and animate blink to **`-104°`** (`lower lip reaches -42°`, cleanly sealing past `EyeRim`'s `-37.7°` lower margin!). Add a subtle `12°` rising lower-lid shape key (`Blink_Lower_L/R`) or bone so slow blinks form an authentic feline crescent seam.
   - Add a `0.4 mm` brow-recess pull on `Cat_Body` upper-lid pocket verts (or open-state vertex scale tucked smoothly inside brow fold) so **`0/162`** lid verts pierce the brow skin across `-104°..0°`.
2. **Eliminate double-stacked blink (`build_v3_studio_card.py:1656-1657, 1698-1700`):** Use `Math.max(clipLid, runtimeLid)` (never additive `+=`).
3. **Morph-synced eye & eyelid pivots:** Export `morph_eye_deltas: { Morph_*: { L: [dx,dy,dz], R: [dx,dy,dz] } }` into `v3_cat_meta.json`. In Three.js (`stepWorld`), offset `bones.Eye_L/R.position` and `bones.Eyelid_L/R.position` by `restPos + Σ curMorphs[i] * delta[i]` before rotation → **`0.00 mm` blink/gaze arc drift on Ragdoll/Persian/BSH!** (Plus remove eye center translation from `add_morphs_to_mesh` only if pivoting at runtime — otherwise keep eye mesh at rest + translate pivot to match morphed center; **do not double-apply!** Better: keep morph target vertices unchanged for `Eye/Lid` and move the bone offset to match `eval_breed_eye_params` — wait, verify bind matrix in Three.js or apply inverse offset to mesh morph! Safest glTF-native fix: add a tiny `EyePivot_L/R` parent node driven by a pose-only morph/position track weighted by `curMorphs`.)
4. **Re-snap brow vibrissae (`01_...py:426-429`):** Snap each strand's `p0` to `BVHTree.find_nearest(p0)` minus `0.5 mm * nrm` so root distance is **`0.00 mm` embedded** (vs current `4.16–6.73 mm` floating).

### Spec 6 — Corrective Pose-Space Blendshapes (PSD) for glTF LBS
Since glTF 2.0 lacks DQS, bake **10 sparse pose-space corrective shape keys** directly in Blender as **`(DQS_posed - LBS_posed)`** transformed back into rest-pose space via inverse skinning (`T_lbs^-1`), keeping deltas sparse (`|d| > 0.3 mm` only, `< 400 KB` gzipped total!):

| Corrective Shape Key | Trigger Joint & Angle Range (Smoothstep) | Fixes |
| :--- | :--- | :--- |
| `PSD_ElbowBend_L` / `_R` | `Forearm` flex `15° → 85°` | `0.630 → 0.90+` elbow volume & diamond fold |
| `PSD_HockBend_L` / `_R` | `Shin` flex `15° → 80°` | Hock crease & Achilles tendon contour |
| `PSD_ShoulderFwd_L` / `_R` | `Shoulder` pitch `10° → 38°` | Deltoid volume loss & brisket pinch in `Walk_Brisk`/`Eat` |
| `PSD_HipTuck_L` / `_R` | `Hip` pitch `-15° → -50°` | Thigh compression & `0.571` Sit/Flop collapse |
| `PSD_NeckYaw_L` / `_R` | Combined `Neck1+Neck2+Head` yaw `±20° → ±55°` | Throat volume preservation & anti-pinch |
| `PSD_NeckPitchDown` | Combined `Neck1+Neck2+Head` pitch `-15° → -55°` | `Eat_Drink` `0.317` chest/dewlap collapse |

*(Drive weights in Three.js every frame from live evaluated bone quaternions before render — zero runtime shader changes required!)*

### Spec 7 — Morph Normals, Normalization & Bounded Yaw Budget
1. Set **`export_morph_normal=True`** in `03_...py:1184` for `cat_v3_studio_web.glb` (pair with Meshopt/Draco quantization if bundle budget requires; never strip morph normals while volumetric fur shells extrude along `objectNormal`!).
2. Recompute `Cat_FurCards` custom split normals **from morphed `Cat_Body` normals** per shape key via barycentric face lookup.
3. Inspect & fix vertex `2787` (`(0.0304, -0.2440, 0.3122)`) on `Cat_Body` (`90.0°` normal flip across all morphs) — weld/dissolve zero-area neighbor tris before exporting.
4. Normalize `BREED_DEFS` morph vectors (`build_v3_studio_card.py:83, 113, 123, 143`) so `Σ morphs <= 1.00`.
5. Replace Euler `bone.rotation.z +=` (`build_v3_studio_card.py:1654-1688`) with **quaternion post-multiply (`q.premultiply(qDelta)`)** and enforce a **hard combined yaw clamp of `±52°` across `Neck1 + Neck2 + Head`** (split `15/30/30/25%` across `Chest/Neck1/Neck2/Head`) — never stack un-clamped runtime yaw onto `Idle_LookAround`!
6. Fix `Mat_CatV3FurCards` dual-UV export warning (`03_...py:113-141`) by assigning explicit clean sampler nodes per UV channel.

---

## 5. Automated Pre-Export Acceptance Gate (Verify Before Re-Shipping)

Add these exact assertions to the end of `03_morphs_rig_and_breed_gaits.py` (with `use_deform_preserve_volume = False` during LBS check):

| Metric | Current v3 (`cat_v3_studio_rigged.blend`) | Required Pass Gate |
| :--- | ---: | ---: |
| Max edge weight jump (`L1`, `67k` edges) | **`2.000`** (`36 > 1.0`, `900 > 0.5`) | **`<= 0.45`** (`0` edges `> 0.65`) |
| Low-belly trunk bone ownership (`Chest+Spine+Pelvis`) | **`0%`** | **`>= 70%`** |
| Joint containment (`Elbow_L/R`, `Hock_L/R` in mesh bbox) | `3/4` (`Hock_R` **outside**) | **`4/4`**, centroid err `<= 3.0 mm` |
| L/R limb bone length asymmetry | **`6.01 mm`** (`Hip`), `3.61 mm` (`Shoulder`) | **`<= 0.5 mm`** |
| Elbow / Hock triangle count per band | `99–144` tris (`max edge 71.3–127.4 mm`) | **`>= 450` tris**, max edge `<= 18 mm` |
| `Cat_Body` LBS `det_min` (all 9 clips + max gaze) | **`0.258`** (`Flop_Melt`), `0.317` (`Eat_Drink`) | **`>= 0.78`** (pre-PSD `>= 0.70`, post-PSD `<= 4 mm` gap) |
| Chest mane card max drift (`Idle/Eat/Sit/Flop`) | **`63.8–138.3 mm`** (`125/125` rigid to Head) | **`<= 3.0 mm`** |
| Tail fur card rest `root_to_body_dist` max | **`11.76 mm`** (`62/195 > 5 mm`) | **`<= 2.0 mm`** (`0 > 5 mm`) |
| Brow vibrissae root-to-skin dist max | **`6.73 mm`** | **`<= 0.5 mm`** |
| Full-blink lower lip elevation vs `EyeRim` (`-37.7°`) | **`-2.9°`** (`~35°` gap) + `92/162` skin clip | **`<= -39°`**, `0/162` brow clip |
| Morph eye/lid pivot blink arc error (`Ragdoll`) | **`5.52 mm`** | **`<= 0.2 mm`** |
| `Cat_Body` morph normal error (`p99` / `max`) | **`23.70°`** / **`90.0°`** (`export_morph_normal=False`) | **`p99 <= 4.0°`**, **`max <= 12.0°`** |
| `Tail1..6` axis skew under max breed tail fluff | **`12.2°`** (`7.9°` at `1.16×`) | **`0.0°`** (no non-uniform bone scale) |
| Combined clip+runtime neck/head yaw | **`±88°`** (`[0.01x, 16.50x]` edge stretch) | **`<= ±52°`** (`[0.55x, 1.85x]` stretch) |
| `BREED_DEFS` morph weight sum | **`1.13`** (`Seal Point`) | **`<= 1.00`** |
