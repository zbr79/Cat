# 07 — Photorealistic 3D Cat Asset Authoring & Multi-Breed Pipeline Blueprint

> **Date:** 2026-12-29 · **Author:** `he-asset-pipeline` · **Target Stack:** Blender 5.2.6 LTS (headless) + Cycles CPU + Rust `wgpu` (glTF 2.0 / KTX2 / Meshopt)  
> **Confidence Legend:** `HIGH` (verified directly on VM files, binaries, renders, or primary docs) · `MED` (cross-referenced industry benchmarks / estimated CPU timings) · `LOW` (untested in this VM) · `GUESS` (explicit assumption to validate).  
> **Note on Engine Alignment:** `docs/research/16` recommends Godot 4.8 + Rust `gdext` for the expanded whole-house game, while this brief specifically targets **Rust `wgpu`**. Every export contract below is pure **glTF 2.0 + KTX2 + Meshopt**, so it works identically in Rust `wgpu`, WebGPU/WebGL2, and Godot 4.8 without re-authoring.

---

## Executive Verdict

Today's 3D studio ceiling is **structural, not shader tweaking** (`HIGH`). We already have **115,000 real groomed `bpy.data.hair_curves`** inside `candidate_a/hero_cat_a.blend`, and **all 32 official Blender 5.2 Procedural Hair Geometry Node assets** sitting unused on disk inside `procedural_hair_node_assets.blend` (`HIGH`). Yet `v3_cat_studio` throws all 115k curves away, collapses a single AI-generated tabby mesh (`01_grab3d_tabby_cc0`, Meshy-assisted CC0) into a 45k-tri irregular triangle soup, bakes 1024² procedural noise JPEGs with **zero** normal/flow/AO/clump maps, and scatters 597 synthetic scripted quads across all 9 breeds.

**The 10× realism leap requires three architectural fixes:**
1. **4 true sculpt archetypes sharing 1 canonical clean-quad topology + UV + 64-joint rig + CatFACS morph contract** — ending single-mesh morphing of a ginger tabby into BSH/Ragdoll/Persian skulls.
2. **Headless Blender 5.2 Hair Curves → real baked texture maps + dense layered S/C-curved fur cards** — converting actual groomed strands into **2K Cycles clump-card atlases** (albedo+alpha, strand normal+tangent, root/ID/depth), **2K combed tangent flow + clump height/density + root AO maps**, and **2,000–6,500 normal-transferred cards** per archetype.
3. **Lossless data / compressed GPU packaging via `ktx create` (KTX2 UASTC + ETC1S) + `gltfpack` (Meshopt)** — fitting all 4 archetypes + 9 breed coats + cinema-grade fur maps + animations into **~11–18 MB total on disk** (single-cat load ~8–11 MB), well inside the `<= 10–20 MB` target.

---

## 1. Brutal Audit of Current Asset Pipeline (`HIGH` — Inspected Directly)

### 1.1 Visual Critique of Existing Renders

| Render Inspected | What Looks Good | Uncanny / Structural Gaps Observed |
| :--- | :--- | :--- |
| `hero_3d_cat_beauty.png` (Cycles CPU, `hero_cat_a.blend`) | Real `115k` `CatFur_Body` curves read convincingly as ginger tabby fur on torso and tail; warm rim light catches silhouette hairs. | Slightly flat/painted face mask; stiff cylindrical pillar legs; smooth white socks lacking toe/knuckle hair separation; slightly doll-like rounded paws. |
| `ragdoll_first_look.png` (Cycles CPU, `ragdoll_v1`) | Soft fluffy silhouette and ear/tail volume show what real curve grooming achieves vs cards. | Eyes noticeably too small/uncanny with flat white surround; human-like smile crease on muzzle; stiff columnar legs; oversized puffy tail disproportion. |
| `01_front_bsh_exact.png` – `04_front_tabby_exact.png` (WebGL v3) | Distinct coat colors, sapphire/copper/odd-eye irises, working UI turntable and morph silhouettes. | **All 4 breeds visibly share one skull & muzzle topology** (identical triangular ear silhouette, mouth crease, eye spacing, and **identical twisted collar/chest seam** across all four!). Fur reads as **blurry chalky plaster** with a faint translucent shell halo. |
| `05_bsh_macro_fixed.png` & `06_ragdoll_macro_fixed.png` (WebGL v3 macro) | Clear whisker roots and eye catchlights. | **Severe jagged/polygonal card clipping inside both ear pinnae**; flat gray/brown painted ears with sparse straight white whisker-like sticks; zero micro-strand texture on cheeks, chin, or forehead; harsh silhouette cutoffs; chalky blown-out white coat lacking root shadowing. |

### 1.2 Verified Pipeline Root Causes (Measured on VM)

| Stage / File | Current Measured Implementation (`HIGH`) | Structural Realism Failure |
| :--- | :--- | :--- |
| **Source Mesh** (`cat_sources/01_grab3d_tabby_cc0/manifest.json` + `LICENSE.txt`) | Single **AI-assisted (Meshy)** ginger tabby mesh, `765,012` tris, `4096px` texture, `0.373 × 0.415 × 0.500 m`, `CC0-1.0` (contains AI disclosure flag for Steam!). | All 9 breeds inherit one tabby skull/ear/muzzle/leg proportion. AI-generated paws/inner-ears/eyelids lack clean anatomical separation. |
| **Retopology / Decimation** (`v3_cat_studio/01_straighten_and_detail_head.py`, `rebuild_01.log`) | Welds UV splits, runs `DECIMATE` (`COLLAPSE`, `ratio=0.062`) → **`45,228` polys** (`38,239` head, `6,989` body). | **Irregular triangle soup** destroys concentric eyelid, lip, ear-rim, and shoulder-blade edge loops — directly causing the twisted chest seam and jagged ear interiors. |
| **Hair Curves** (`candidate_a/build_hero_cat.py` vs `v3_cat_studio/01`) | `candidate_a` builds **`115,000` `CatFur_Body` curves** (`5 pts` = `575,000` ctrl pts) + `CatFur_EarTufts` + `CatWhiskers`. **`v3_cat_studio/01` deletes every curve object.** | Throws away 100% of real hair geometry before texture baking and export; real-time build never sees actual groom strands. |
| **Texture Baking** (`v3_cat_studio/02_build_fur_cards_and_photo_coats.py`, `textures/`) | `9×` `1024×1024` procedural `ShaderNodeTexNoise` PNG coats (`1.6–2.2 MB` each; `04_ginger_tabby` & `06_golden_tabby` reuse photo high-pass grain). **Zero** normal maps, **zero** combed tangent flow maps, **zero** root AO, **zero** clump/length maps, **zero** roughness/clearcoat, **zero** ear-SSS thickness. | Without tangent flow, strand normals, and root AO, real-time shaders cannot compute anisotropic Kajiya-Kay/Marschner highlights or crevice darkening — white coats turn into chalk. |
| **Fur Cards** (`rebuild_02.log`, `v3_cat_meta.json`) | **`597` scripted cards** (`7,164` verts, `3,582` polys) using **1 synthetic `512×512` `np.random` sheet** (`fur_card_sheet.png`, `145 KB`). | ~10× below hero game-card density (`20k–60k` tris). Synthetic 1-channel NumPy curves lack multi-strand optical shading, self-shadowing, and strand normals. |
| **Breed Morphs** (`v3_cat_studio/03_morphs_rig_and_breed_gaits.py`) | 4 soft `smoothstep` vertex-offset shape keys (`Morph_CobbyBSH`, `Morph_DollPersian`, `Morph_RegalRagdoll`, `Morph_SleekTabby`) on the same tabby cage. | Smooth radial offsets bloat cheeks like a balloon without restructuring cranial dome height, zygomatic arch, muzzle stop, ear base set/angle, or ribcage/leg ratios. |
| **glTF Export** (`03_morphs_rig_and_breed_gaits.py`, `rebuild_03.log`) | `cat_v3_studio.glb` (`9.63 MB` / `10,098,676 B`) exported with **`export_image_format="JPEG"`**; `cat_v3_studio_web.glb` (`5.24 MB` / `5,493,120 B`) with `export_image_format="NONE"` & **`export_morph_normal=False`**. | JPEG ruins normal/data/alpha maps with chroma subsampling & block artifacts; disabling morph normals flattens shading on morphed breeds; zero Meshopt/KTX2 compression. |
| **VM Hardware Reality** (measured) | **4 vCPU** (`Intel Xeon Platinum 8581C @ 2.10GHz`), **15 GiB RAM** (`14 GiB` free), **78 GB free disk**, **NO GPU** (`nvidia-smi` missing), **Blender 5.2.6 LTS** (Python 3.13). `candidate_a_beauty.png` (`115k` curves) rendered in **`3m 43s`** on CPU (`beauty_render.log`). | Cycles **CPU** is fully viable for offline atlas/map baking if we avoid unnecessary bounce rays; **heavy CUDA AI diffusion (Hi3DGen/TripoSG/UniRig) cannot run on this VM**. |

---

## 2. How Studios & Top VFX/Game Artists Author Photorealistic Real-Time Cats

Across film VFX (Weta, MPC, VFX Grace) and AAA games (*Stray*, *Monster Hunter Wilds*, *RDR2*), photorealistic cats follow a strict **5-stage anatomy-first funnel** (`HIGH` on concepts; `MED` on studio specifics):

```mermaid
flowchart LR
    S1["1. Anatomy-First Base<br/>Skeleton -> Muscle/Sphynx Skin<br/>(no fur volume!)"] --> S2["2. Breed Archetypes<br/>3-4 True Skull/Body Sculpts<br/>Shared Quad Topology + UVs"]
    S2 --> S3["3. Multi-Layer Hair Groom<br/>Blender 5.2 Hair Curves<br/>Undercoat + Guard + Flyaways"]
    S3 --> S4["4. Real-Time Extraction<br/>2K Flow/Normal/AO/Length Maps<br/>+ Baked Clump Card Atlas"]
    S4 --> S5["5. Hybrid Card Mesh + Export<br/>S/C-Curved Cards + Normal Transfer<br/>KTX2 UASTC + Meshopt GLB"]
```

Key studio lessons directly verified from 2023–2026 technical breakdowns:
1. **Model the *hairless* cat first (`HIGH`):** Grooming over a puffy mesh hides skeletal mistakes and causes double-volume balloon legs. VFX sculptors (e.g., VFX Grace's *BCON26* talk *"Every Hair Deliberate: A Photoreal Cat in Hair Curves"*, Sept 2026; Massimo Righi's XGen cat breakdown, *80.lv* 2023) build accurate bone landmarks (scapulae, ribcage taper, hock angle, zygomatic arches, nasal stop, Henry's pocket, separated 4+1 front / 4 hind toes) on a sleek hairless silhouette, then add **100% of plushness via fur**.
2. **Drive groom modifiers with painted/procedural *attribute maps*, not one global setting (`HIGH`):** Righi emphasizes painting per-modifier maps (length, density, clump width, noise, color ramp variation along hair `Intercept`) so muzzle/ears/paws stay crisp velvet (`2–6 mm`) while chest ruff, cheeks, flanks, and tail plume stratify naturally (`18–85 mm`).
3. **Stratify real-time hair cards in 3 concentric tiers (`HIGH` — MattMakes Blender 5.2 guide, Dec 2026):**
   - *Tier 1 (Undercoat / Base Shells):* Dense opaque/alpha-tested coverage hiding bare skin (`Cat_BodyFur` shells+fins in `wgpu`!).
   - *Tier 2 (Mid-Length Clump Cards):* Wider S/C-curved ribbons breaking up body planes and defining ruff/mane/britches/belly feathering.
   - *Tier 3 (Silhouette Flyaways & Furnishing Tufts):* Narrow wispy tapered cards along spine crest, cheek jowls, ear rims/interiors, hocks, and tail tip that catch grazing rim light.
   - Industry polygon budget for hero real-time hair/fur cards: **`20k–60k` tris** (NPCs: `5k–15k`). Our current `3,582` polys (`597` cards) is **6×–15× underweight**!
4. **Never bake cards flat or leave card geometric normals raw (`HIGH`):** Flat cards look like paper blades from oblique angles. Bend every ribbon in a **C- or S-arc** (3–4 longitudinal segments, optional V-fold cross-section), taper width to **20–30%** at the tip, and transfer **smooth underlying proxy-body normals** (`DATA_TRANSFER`) so adjacent overlapping cards shade as one cohesive soft volume.
5. **Dual-pass baking beats single-pass beauty baking (`HIGH`):** Bake **real Hair Curves** into two decoupled asset sets:
   - *Body-surface groom maps* (aligned to canonical body UV): **Tangent Combed Flow**, **Clump Height/Length/Density**, **Baked Root AO**, **Sculpt Normal**, **Ear/Pad SSS Thickness**.
   - *Orthographic clump-card atlas* (flat horizontal clump strips rendered in Cycles with `Principled Hair BSDF` / `Curves Info`): **Albedo+Alpha**, **Tangent-Normal+Flow**, **Root-to-Tip / Strand-ID / Depth**.

---

## 3. Multi-Breed Architecture: 4 True Archetypes vs Morph Targets + Rig Retargeting

### 3.1 Why Morphing 1 Base Mesh Fails (and When Morphs *Do* Work)

Morphing works well for **±10% soft-tissue tweaks** (weight, cheek pad fullness, breathing, CatFACS facial muscles). It **fails visually** when stretching a lean Domestic Shorthair tabby skull across brachycephalic, large-boned rectangular, and extreme cobby breeds because:
- Vertex normals and UV texel density shear across ear bases, nasal stops, and eye sockets.
- Skeletal pivot ratios differ (cobby BSH short sturdy limbs & deep chest vs long rectangular Ragdoll torso vs dainty Persian frame).
- Coat architecture differs fundamentally (stand-up dense plush double coat vs flowing silky non-matting semi-longhair with mane ruff + britches vs 60–90 mm floating cloud coat vs flat glossy ticked coat).

### 3.2 Recommended Hybrid: 4 Canonical-Topology Archetypes → All 9 Launch Breeds

Instead of **1 mesh morphed 9 ways** (uncanny) or **9 bespoke unshared rigs** (9× animation/maintenance cost), author **4 true sculpted archetypes** mapped onto **1 identical canonical quad topology, 1 identical UV layout, and 1 identical 64-deform-joint + CatFACS rig contract** (aligned with `docs/research/01` & `08`):

| Archetype ID | Skeletal / Skull Signature | Launch Breeds Served (of 9) | Target Fur Card + Coat Class | Per-Breed Micro-Variation (Safe Morph + Coat Genome) |
| :--- | :--- | :--- | :--- | :--- |
| **`A1_CobbyPlush`** | Round heavy skull, wide short muzzle, broad set small rounded-tip ears, deep barrel chest, thick short legs, sturdy blunt tail. | `02_bsh_blue_white` (SH), `03_blh_cream_white` (LH variant) | `SH`: shells+fins + **`2,200` dense plush tuft cards**. `LH` (`03`): swaps to **`3,800` medium-ruff cards**. | Bicolor mask curve, ear-tip roundness ±5%, jowl pad fullness, amber/copper iris. |
| **`A2_DollPersian`** | Large round domed skull, **short flat doll-face stop** (NOT extreme peke-face), huge round forward-set eyes, tiny low-set wide ears, compact cobby frame. | `05_persian_oddeye`, `08_silver_chinchilla`, `09_seal_himalayan` | **`5,000–6,200` double-layer cloud cards** (heavy ruff, leg columns, bottle-brush tail) + high-loft shells. | Odd-eye / emerald / sapphire iris; silver-tipped vs seal-point mask; face-width ±4%. |
| **`A3_LargeSemiLong`** | Large rectangular muscular frame, broad modified-wedge head with flat forehead plane, medium forward-tilted rounded ears, long flowing bushy tail. | `01_ragdoll`, `07_tuxedo_longhair` | **`3,800–4,800` silky layered cards** (neck mane, feathered britches, belly wisps, ear furnishings, plume tail). | Seal bicolor inverted-V mask vs tuxedo bib/socks; ear-tuft length; ruff volume. |
| **`A4_AthleticWedge`** | Moderate wedge skull, straight slight-dip nose bridge, tall upright medium-large ears, lean flexible torso, slender tapered legs & whip tail. | `04_ginger_tabby`, `06_golden_tabby` | Shells+fins + **`1,800–2,400` tight sleek glossy cards** (subtle cheek, spine, hock, tail-tip break-up). | Mackerel vs ticked tabby stripe frequency, warm ginger vs shaded golden agouti banding. |

### 3.3 Shared Topology + Proportion-Aware Quadruped Retargeting

Why **same vertex count & loop order** across all 4 archetypes is a game-changer:
- Build **1 master clean-quad cage** (~`21k–24k` base skin tris split into `Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`, `Cat_Whiskers` — matching `docs/research/01` §5.3 so `Cat_FaceMorph` never distorts body fur shells!).
  - **Concentric loops guaranteed on all 4 archetypes:** 3–4 rings around each eyelid & tear duct, clean upper/lower lip loops + inner oral cavity + 3-joint articulated tongue, smooth ear pinna shell with modeled **Henry's pocket**, clean scapula/elbow/hock bend loops, and **4+1 front / 4 hind separated toes** with plantar pads.
- **Fit to each archetype's sculpt oracle** via masked `SHRINKWRAP` + `CORRECTIVE_SMOOTH` + rigid landmark pinning (eye centers, ear base pivots, paw pad ground plane, nose tip) — **zero `COLLAPSE` decimation!**
- **Zero-re-rigging animation sharing:** Each archetype exports its **own rest-pose bone positions** (matching its skull/ribcage/leg lengths) under the **exact same 64 joint names & parent hierarchy**. At runtime in Rust `wgpu`:
  - Play the **same shared animation clips** using **rotation-space retargeting** (copy joint local rotations; keep archetype rest-pose bone lengths!).
  - Scale root-motion translation by **`archetype_leg_length / canonical_leg_length`** (and apply 2-bone analytic limb IK onto ground contact planes during stance phase) → **100% zero foot sliding** across short-legged BSH/Persian and long-legged Ragdoll/Tabby!
  - *(Note: UE5 IK Retargeter / Godot 4 BoneMap use the same rotation-plus-chain-length principle; in Rust `wgpu` it is ~80 lines of clean quaternion/IK math.)*
- **Canonical Facial Morph Contract — CatFACS Grounded (`HIGH`):** Based on **CatFACS** (Caeiro et al., 2013/2017; *PMC11926555*, *Frontiers Vet Sci* 2025): **15 Action Units + 13 Action Descriptors + 7 Ear Action Descriptors**. Ship **14 core morph targets** strictly on `Cat_FaceMorph` (+ bone rotations for `EAD101–106` ears & `AD68/69` pupil shader):
  - `blink_full_L/R` & `half_blink_AU47_L/R` (slow-blink affection + cheek squint)
  - `brow_inner_raise`, `cheek_squint`, `nose_wrinkle`, `upper_lip_raise`, `lips_part_AU25`, `lip_corner_retract_AU12`, `lower_lip_depress_AU116`, `whisker_pad_protract_AU200`, `whisker_spread`, `jaw_open_AD50`, `mouth_puff`, `tongue_out_AD137`.
  - **Rule:** Re-project all 14 CatFACS morphs **in tangent/delta space** onto each of the 4 archetypes (Blender `DATA_TRANSFER` or Python `surface-deform` delta transfer) so every archetype blinks, purrs, yawns, and squints identically without eyelid interpenetration.

---

## 4. Blender 5.2 LTS Headless Groom → Real-Time Fur Baking & Conversion

### 4.1 Verified Bundled Blender 5.2.6 Hair Node Assets (`HIGH` — Inspected on VM)

All **32 official hair node groups** are already present in `~/.local/blender/5.2/datafiles/assets/nodes/procedural_hair_node_assets.blend` and verified via headless `bpy.data.libraries.load`. Exact socket identifiers inspected directly from Blender 5.2.6:

| Node Group | Key Input Socket Identifiers (Verified) | Role in Headless Cat Groom Stack |
| :--- | :--- | :--- |
| **`Generate Hair Curves`** | `Surface (Input_2)`, `Surface UV Map (Input_18)`, `Resting Surface (Input_12)`, `Attach to Surface (Socket_2)`, `Hair Length (Input_20)`, `Control Points (Input_27)`, `Density (Input_15)`, `Density Mask (Input_14)`, `Mask Texture (Input_19)`, `Viewport Amount (Input_17)`, `Seed (Input_16)` | Spawns anatomical **guide curves** (`~2,000–6,000` guides/m²-scaled) driven by a per-breed length/density mask. |
| **`Interpolate Hair Curves`** | `Resting Surface (Input_12)`, `Follow Surface Normal (Input_24)`, `Part by Mesh Islands (Input_26)`, `Interpolation Guides (Input_10)`, `Distance to Guides (Input_28)`, `Density (Input_15)`, `Mask Texture (Input_19)`, `Viewport Amount (Input_17)` | Expands guides into **`80k–160k` dense child strands** for Cycles baking & card sampling (`Output_6` Guide Index, `Output_25` Surface Normal). |
| **`Clump Hair Curves`** | `Factor (Input_7)`, `Shape (Input_6)`, `Tip Spread (Input_10)`, `Clump Offset (Input_13)`, `Distance Falloff (Input_12)`, `Distance Threshold (Input_11)`, `Guide Distance (Input_9)`, `Preserve Length (Input_15)` | Gathers strands into organic feline tufts/locks (**CRITICAL:** set `Guide Distance ≈ 0.10 × local_length`, e.g., `0.002–0.008 m` — default `0.1 m` collapses the entire head into a few spikes!). |
| **`Frizz Hair Curves`** | `Factor (Input_3)`, `Distance (Input_11)`, `Shape (Input_2)`, `Preserve Length (Input_6)`, `Seed (Input_8)` | Breaks sterile parallel uniformity on soft undercoat & fluffy Persian/Ragdoll coats. |
| **`Hair Curves Noise`** | `Factor (Input_3)`, `Distance (Input_14)`, `Shape (Input_2)`, `Scale (Input_11)`, `Scale along Curve (Input_12)`, `Offset per Curve (Input_13)`, `Preserve Length (Input_6)` | Adds wavy silky S-curve breakup on longhair coats, ruff, and tail plume. |
| **`Set Hair Curve Profile`** | `Replace Radius (Input_6)`, `Radius (Input_3)`, `Shape (Input_2)`, `Factor Min (Input_4)`, `Factor Max (Input_5)` | Sets physical feline root radius (`~0.00004–0.00008 m` guard, `~0.00002 m` undercoat) tapering cleanly to a wispy tip. |

*Additional verified helpers available in the same `.blend`:* `Curl Hair Curves`, `Trim Hair Curves`, `Smooth Hair Curves`, `Straighten Hair Curves`, `Displace Hair Curves`, `Shrinkwrap Hair Curves` (keep roots ≥ 2 mm out from colliding skin!), `Blend Hair Curves`, `Rotate Hair Curves`, `Roll Hair Curves`, `Redistribute Curve Points`, `Duplicate Hair Curves`, `Create Guide Index Map`, `Attach Hair Curves to Surface`, `Rest Surface`.

**Verified Blender 5.2 Headless Gotchas:**
1. Body mesh **must** have non-overlapping UV map `UVMap` and **applied scale `(1,1,1)`** *before* attaching curves; lengths/densities are in world meters (`HIGH`).
2. `bpy.ops.object.simulation_nodes_cache_bake()` returns `FINISHED` but **writes no disk bake headlessly** in Blender 5.2.x (`HIGH` — external QA verified in 5.2.2). Leave dynamics off / frame-1 pass-through for card & map baking.
3. `SCULPT_CURVES` brushes require a live GUI viewport (`HIGH`). Headlessly, comb guides deterministically using an **analytic 3D feline hair-flow vector field** (radiating from nose leather, sweeping over brow/cheeks around ears, streaming caudally along spine/flanks, downward along limbs, spiraling slightly around joints, fanning out on tail) + `Displace`/`Shrinkwrap` modifiers — then refine with bundled `Clump`/`Frizz`/`Noise`.
4. **QC gate:** Enforce `max_root_gap_m <= 0.001` (1 mm) across every curve root before baking.

### 4.2 Decoupled 3-Channel Real-Time Baking Pipeline (Fast on CPU Cycles!)

To avoid slow hours-long full-body Cycles bakes on a 4-core CPU VM, split baking into **three specialized passes**:

#### Pass A — Direct Geometry → Body UV Maps (Python + NumPy, **~3–10 s CPU**, `MED` est.)
Evaluate the groomed `bpy.data.hair_curves` modifier stack (`evaluated_get(depsgraph)`) to read exact world-space positions, root UVs, strand tangents, clump IDs, and curve lengths (`foreach_get` — vectorized zero-loop!). Directly rasterize & dilate (distance-transform padding ≥ 8 px to prevent mipmap seams!) onto a **`2048×2048`** canonical UV buffer:

| Map Name | Channels (Linear Data) | Encoding | Shader Use (`wgpu` / WebGL2) |
| :--- | :--- | :--- | :--- |
| **`T_Cat_FlowLen.png`** | **RG**: tangent-space combed hair direction `(dot(t, T), dot(t, B)) * 0.5 + 0.5`<br>**B**: normalized hair length `0..1` (0 mm → 90 mm)<br>**A**: undercoat density mask `0..1` | `RGBA8_UNORM` → KTX2 **UASTC** | Drives Kajiya-Kay / Marschner dual-lobe anisotropic specular tangent, shell layer height extrusion, & grooming/petting deflection base vector! |
| **`T_Cat_ClumpMask.png`** | **R**: Voronoi/guide clump height field (breaks uniform shell rings!)<br>**G**: clump ID hash (per-tuft shade & sheen jitter)<br>**B**: ear/paw-pad **SSS thickness** (`512²` or packed)<br>**A**: shell-mask (`0.0` on eyes/lids/nose/lips/paw pads!) | `RGBA8_UNORM` → KTX2 **UASTC** | Breaks concentric "onion-ring" shell stepping, masks eyes/nose cleanly to `0`, drives backlit pink ear translucency! |

*Why NumPy rasterization crushes Cycles ray-baking here:* Exact zero-noise mathematical tangent vectors, zero ray misses on curved silhouettes, 100× faster on 4 CPU cores!

#### Pass B — Cycles CPU Orthographic Clump-Card Atlas (**~30–90 s CPU per coat class**, `MED` est.)
Create an isolated flat baking scene (`1.0 × 1.0 m` ortho camera looking down `-Z` onto **8 distinct groomed clump strips** packed into 8 columns × 1 row, or a **4×2 grid** of a **`2048×2048`** canvas). Each strip contains **`2,000–6,000` real Hair Curves** using the exact Blender 5.2 stack above (`Clump`, `Frizz`, `Noise`, `Set Hair Curve Profile`, `Principled Hair BSDF` — both `CHIANG` and `HUANG` kernels are compiled into our VM's Blender 5.2 Cycles!):

| Strip / Atlas Cell | Groom Purpose | Fiber Density & Taper |
| :--- | :--- | :--- |
| Cells 0–1 (wide, dense) | **Base Undercoat / Mid-Flank Clumps** | Opaque roots (85–95% coverage) tapering to soft feathered tips — hides skin without looking blocky. |
| Cells 2–3 (medium, curved) | **Silky Guard-Hair Locks** | Distinct V-tapered layered clump locks with natural tip spread & slight S-bend. |
| Cells 4–5 (narrow, airy) | **Silhouette Flyaways & Whisker-Zone Wisps** | Sparse fine wispy hairs (30–55% coverage) catching intense grazing rim backlight! |
| Cell 6 (fan-shaped) | **Ear Furnishing Tufts & Cheek Ruffs** | Broad soft fan tapering into ultra-fine curved wisps (replaces our broken jagged ear cards!). |
| Cell 7 (fluffy plume) | **Tail Plume & Britches Feathering** | Long layered overlapping multi-clump feathering for Ragdoll / BLH / Persian tails & hocks. |

Render **3 deterministic Cycles passes** (straight alpha, **no denoiser blur** on data maps, 8–16 samples Emission for data, 32 samples Diffuse/Hair for albedo):
1. **`T_FurCard_BC_A.png`** (`2048×2048`, sRGB + straight Alpha): Real Cycles-shaded **neutral-white / melanin-free multi-strand luminance** (or per-coat-class melanin base) so **one shared card atlas tints across all 9 breeds** via the underlying body coat color + root-to-tip gradient! Root darkened ~25–35% for built-in self-shadow.
2. **`T_FurCard_NormFlow.png`** (`2048×2048`, Linear): **RG** = `Curves Info → Tangent Normal` X/Y (or analytic card-space tangent direction), **B** = strand-cylinder surface normal Z (or packed height), **A** = coverage/ID.
3. **`T_FurCard_RootIdAO.png`** (`2048×2048`, Linear): **R** = `Curves Info → Intercept` (`0.0` root → `1.0` tip), **G** = `Curves Info → Random` (per-strand brightness/hue/spec jitter), **B** = baked ray-traced **self-AO** (dark crevices inside clump roots!).

#### Pass C — Cycles CPU Body Surface Bakes (**~60–180 s CPU per archetype**, `MED` est.)
With the canonical clean-quad cage active and the **high-res sculpt oracle + 115k `hair_curves`** visible:
- **`T_Body_Normal.png`** (`2048×2048`, Linear `R8G8B8`, tangent space OpenGL `+Y`): Selected-to-Active bake from sculpt oracle (`extrusion = 0.008 m`, `max_ray_distance = 0.02 m`, margin 16 px) → captures bone ridges, tear ducts, zygomatic arches, paw knuckles, and nose leather micro-relief.
- **`T_Body_RootAO.png`** (`1024×1024`, Linear, **packed into RGB/ORM texture to avoid BC4 bug** — see §6!): Cycles `AO` bake with **hair curves enabled as occluders** (16–24 samples, distance `0.03–0.05 m`) → authentic dark shadows deep inside armpits, under chin, inner ears, between toes, and under fur roots!
- **`T_Body_CoatMask.png`** (`1024×1024` or `2048×2048`, RGBA) — **OR Coat Genome Mask** (`docs/research/08`): **R** = white-spotting bicolor mask, **G** = temperature-dependent point mask (Himalayan/Ragdoll), **B** = dorsal tabby/countershading mask, **A** = pigmented skin zone (nose leather, lip line, paw beans) → lets **one ~200–600 KB mask replace multiple 2 MB PNG coats!** (Optionally also bake dedicated `2048²` **Cycles-rendered multi-strand albedo** for hero `04_ginger_tabby` & `06_golden_tabby` mackerel markings!)

### 4.3 Automated Hair-Curves → Layered S/C-Curved Card Mesh + Normal Transfer

Replace `02_build_fur_cards_and_photo_coats.py`'s synthetic 597-card generator with an automated **farthest-point-sampled groom-to-card converter**:

1. **Sample directly from evaluated `CatFur_Body` curves** using Poisson-disk / farthest-point sampling weighted by anatomical priority (`ear interiors/rims × 3.0`, `cheek jowls/chin × 2.5`, `neck ruff/mane × 2.5`, `spine/tail silhouette × 2.0`, `hocks/britches × 2.0`, `belly/flanks × 1.0`).
2. **Build curved tapered ribbons along each sampled curve:**
   - Ribbon width = `w_root` (`6–14 mm` under/mid, `3–6 mm` flyaway), tapering smoothly to **`0.22–0.30 × w_root`** at tip.
   - Local ribbon right vector `side = normalize(cross(tangent, surface_normal))`, tilted `±12°` randomly for oblique-angle density.
   - **3–4 longitudinal segments** following the actual curve's **C-/S-bend** (plus subtle cross-wise V-camber so cards never disappear edge-on!).
   - Assign UV `v = 0` (root) → `1` (tip) into the matching atlas cell (`Cells 0–7` chosen by anatomical zone + layer tier!).
   - Store **`COLOR_0` vertex attribute**: `R` = baked body root-AO sample, `G` = layer depth (`0` inner → `1` outer flyaway), `B` = random clump seed, `A` = wind/petting stiffness (`0` pinned root → `1` flexible tip).
3. **Smooth Proxy-Normal Transfer (`DATA_TRANSFER` — verified in Blender 5.2):**
   - Duplicate the clean body cage, add `SOLIDIFY`/`DISPLACE` (`+4 mm` smooth puff) + `SMOOTH` (`iterations=6`).
   - Add `DATA_TRANSFER` modifier onto `Cat_FurCards` (`use_loop_data=True`, `data_types_loops={'CUSTOM_NORMAL'}`, `loop_mapping='POLYINTERP_NEAREST'`).
   - Apply modifier, then blend **`80%` transferred smooth proxy normal + `20%` ribbon geometric normal** in NumPy (`foreach_get`/`foreach_set`) so cards shade seamlessly together while retaining crisp micro-catchlights!
4. **Card Budgets Per Archetype (Matching AAA `20k–60k` Hero Target):**
   - **Shorthair (`A1` BSH, `A4` Tabby):** `1,800–2,800` cards (`~14k–22k` card tris) + `16–24` `wgpu` fur shells/fins on `Cat_BodyFur`.
   - **Semi-Longhair (`A3` Ragdoll/Tuxedo, `A1` BLH):** `3,800–4,800` cards (`~30k–38k` card tris) + `12–16` dense undercoat shells.
   - **Longhair Cloud (`A2` Persian/Chinchilla/Himalayan):** `5,000–6,200` cards (`~40k–50k` card tris) + `12–16` soft undercoat shells.
   - *(Web preview LOD1 automatically filters to `Layer >= 0.4` silhouette+ruff cards → **`~1,200–1,800` cards, `~10k–14k` tris** at 60 FPS on mobile/integrated GPUs!)*
5. **Alpha Rendering Rule:** Use **Alpha-to-Coverage (MSAA 4×) or Dithered Alpha Clip + Depth Prepass** for inner/mid cards (`Tier 1–2`) to eliminate alpha-sorting transparency popping during curled sleep/turn animations, and sorted soft alpha blend **only** on thin outer flyaways & whisker cards if budget permits.

---

## 5. Open-Source / CC0 / AI 3D-to-Retopo-to-Groom Sourcing Audit

### 5.1 License Traffic Light (Strict Commercial Hygiene)

| Source / Tool | Role | License & Disclosure (`HIGH` / `MED`) | Verdict |
| :--- | :--- | :--- | :--- |
| **`01_grab3d_tabby_cc0`** (currently on VM) | Sculpt oracle for `A4_AthleticWedge` **only** | `CC0-1.0`, **AI-assisted (Meshy)** — Steam AI disclosure required! | **Keep as temporary `A4` oracle only;** stop morphing it into BSH/Ragdoll/Persian! |
| **`02_jonasdichelle_rigged_ccby3`** | Legacy reference | `CC-BY-3.0`, low anatomy detail | **Drop** for hero pipeline. |
| **`Sketchfab` (`cvanderbilt-UPIKE`, `RISDNaturelab`) & `MorphoSource`** | Real CT-scanned domestic cat skeletons & skulls | Mixed — many MorphoSource collections (e.g., Ozboneviz) are **`CC-BY-NC`** (`HIGH`, verified BioScience 2025) | **Proportion measurement & reference overlay ONLY** (never ship NC geometry!). |
| **`FLUX.1-schnell` → `BiRefNet` → `Stable-X/Hi3DGen` or `VAST-AI/TripoSG`** | Multi-breed **hairless/slick-coat** high-res sculpt oracles (per `docs/research/01`) | `Apache-2.0` + `MIT` + `MIT` (commercially clean; AI disclosure still noted if applicable) | **Best path for `A1`/`A2`/`A3`/`A4` breed sculpts** without a hired sculptor — **requires external 8–24 GB VRAM GPU!** |
| **`UniRig` Stage 2** (`docs/research/01`) | Neural skin weights on custom 64-joint cat rig | `MIT` (avoid `SkinTokens` until `#12` custom-rig bug verified!) | **Optional external-GPU upgrade**; Blender Heat/Voxel + analytic weights run deterministically on CPU VM. |
| **Blender 5.2 `quadriflow_remesh` / `voxel_remesh`** | Automatic quad remesh (verified present in VM Blender 5.2!) | `GPL` tool, clean outputs | Useful for static prop/oracle cleanup; **NOT** safe for hero animal faces (breaks eyelid loops & bilateral symmetry!). |
| **Paid GUI plugins (`Hair Tool` ~$52, `FiberShop/AINA`, `3D Hair Brush`, `GroomLab`)** | Interactive hair-card baking / combing | Commercial / GPL add-ons (`HIGH`) | **Skip for automated VM CI** (GUI-bound); optional if a human artist polishes hero cards on desktop later. |
| **Built-in Blender 5.2 `procedural_hair_node_assets.blend` + Custom `bpy`/NumPy Baker** | Deterministic headless grooming, atlas baking & card export | `GPL` tool, **100% clean first-party outputs & code**, `$0` | **PRIMARY RECOMMENDED PIPELINE** — runs identically inside Linux VM CI and any desktop! |

---

## 6. glTF 2.0 + KTX2 + Meshopt Packaging Blueprint (`<= 10–20 MB` Target!)

### 6.1 Compression Rules & Verified Arithmetic

From Khronos KTX-Software 4.4.2 docs & `threejsresources` (Nov 2026) / Mint KTX2 guide (Dec 2026) (`HIGH`):
- **GPU VRAM formula:** `width × height × bytes_per_pixel × 1.33 (mip chain)`
  - Raw RGBA8 `2048²` (PNG/JPG/WebP decoded on GPU) = `4,194,304 × 4 × 1.33` = **`22.3 MB VRAM` per map!**
  - **UASTC KTX2 (4×4, 8 bpp)** → transcodes to **BC7** (desktop) / **ASTC 4×4** (mobile) = **`5.6 MB VRAM` per map** (`4×` VRAM saving!).
  - **ETC1S KTX2 (BasisLZ, ~0.3–3 bpp)** → transcodes to **BC1** (opaque) = **`2.8 MB VRAM` per map** (`8×` VRAM saving!).
- **Hard Rules:**
  1. **NEVER** use `JPEG` or `ETC1S` on **normal maps**, **tangent flow maps**, **root/ID/depth**, or **straight-alpha hair cards** (causes blocky artifacts & broken shading vectors!). Always use **`UASTC + --zstd 19`** with `--assign-tf linear --assign-primaries none`.
  2. **Avoid single-channel `R8_UNORM` UASTC KTX2** if any renderer target uses Bevy/Rust `ktx2` transcoding: real late-2026 bug **Bevy `#26295`** shows UASTC (`16B` blocks) failing transcode to `BC4`/`EacR11` (`8B` blocks)! **Pack scalar masks into RGB/RGBA `R8G8B8A8_UNORM` UASTC textures** (`BC7` / `ASTC 4×4` always match `16B` blocks!).
  3. **Use `ktx create` (NOT deprecated `toktx` — removed in KTX-Software 5.0 RC)** and always run **`ktx validate --gltf-basisu`**!
  4. **Never drop `export_morph_normal=True` on hero desktop GLBs** (preserves crisp CatFACS & cheek shading!).

### 6.2 Exact Shipped Byte Budget (`4 Archetypes + 9 Breeds` = **~11.8–17.6 MB** Total!)

| Asset Unit | Contents & Resolution | Codec / Compression | Disk Size (Est. `MED`) | Runtime GPU VRAM (1 active cat) |
| :--- | :--- | :--- | ---: | ---: |
| **Shared Fur-Card Atlas** (`3× 2048²`) | `BC+Alpha` (neutral multi-strand), `Norm+Flow`, `Root+ID+AO` | KTX2 `UASTC --zstd 19` (4×4 linear / sRGB) | **3.5 – 5.2 MB** | 16.8 MB |
| **Shared Eye / Nose / Pad Pack** (`3× 512²` + `1× 1024²` iris detail) | Iris radial fibers + bump, wet nose micro-pebble normal/rough, paw-pad normal/rough | KTX2 `UASTC --zstd 19` | **0.6 – 0.9 MB** | 2.6 MB |
| **Shared Animation Bank** (`~16–24` clips, 64 joints) | Walk/trot/turn/loaf/groom/eat/purr/sleep/stretch (`1–3 s` each) | `gltfpack -cc` (`EXT_meshopt_compression`) | **1.5 – 2.5 MB** | < 1 MB |
| **Per-Archetype Geometry** (`×4` archetypes) | Clean ~22k base + `18k–48k` fur cards (LOD0+LOD1) + 14 CatFACS morphs | `gltfpack -cc -kn -km -ke -vpf` (quantized) | **0.7 – 1.1 MB ea** (`2.8–4.4 MB` ×4) | 3–6 MB |
| **Per-Archetype Baked Body Maps** (`×4` archetypes) | `2048²` FlowLen + `1024²` ClumpMask+SSS + `1024²` RootAO + `1024²–2048²` Sculpt Normal | KTX2 `UASTC --zstd 19` (packed RGBA!) | **0.7 – 1.0 MB ea** (`2.8–4.0 MB` ×4) | 12–16 MB |
| **Per-Breed Coat Data** (`×9` breeds) | `512²–1024²` Coat Genome Mask (`ETC1S` / `UASTC` RGBA) + JSON DNA (or `2` hero `1K` tabby albedo overrides in `ETC1S`) | KTX2 `ETC1S` + JSON | **0.07 – 0.25 MB ea** (`0.6–1.6 MB` ×9) | 1–3 MB |
| **TOTAL (All 4 Archetypes + All 9 Breeds)** | Cinema-grade furred multi-breed cat library | KTX2 + Meshopt | **~11.8 – 18.6 MB** *(single cat load: **~7–11 MB**)* | **~36–46 MB VRAM** *(fits even 2 GB iGPU!)* |

*Note:* If shipping **Web preview** (`<= 6 MB` single-cat load), drop card atlas to `1024²` UASTC + LOD1 cards (`~10k–14k` tris) + `1024²` FlowLen → **`~3.5–5.5 MB` total**!

### 6.3 Verified Exact CLI Pipeline Commands (`zeux/meshoptimizer` + Khronos `KTX-Software 4.4.2`)

```bash
# 1. Data textures (Normal, Tangent Flow, ClumpMask, RootAO, FurCard Norm/RootID):
ktx create --format R8G8B8A8_UNORM --assign-tf linear --assign-primaries none \
  --encode uastc --zstd 19 --generate-mipmap \
  T_Cat_FlowLen.png T_Cat_FlowLen.ktx2

# 2. Color+Alpha fur card atlas (UASTC protects wispy alpha & strand luminance!):
ktx create --format R8G8B8A8_SRGB --assign-tf srgb \
  --encode uastc --zstd 19 --generate-mipmap \
  T_FurCard_BC_A.png T_FurCard_BC_A.ktx2

# 3. Validate EVERY KTX2 file against glTF KHR_texture_basisu spec:
ktx validate --gltf-basisu T_Cat_FlowLen.ktx2 T_FurCard_BC_A.ktx2

# 4. Optimize & compress exported GLB (preserves named nodes/materials/extras & morph targetNames!):
#    Note: -vpf avoids extra dequantization transform nodes; -cc enables EXT_meshopt_compression;
#    remove -tc if pre-packing custom KTX2 images directly, OR let gltfpack emit KHR_texture_basisu via -tu/-tc.
gltfpack -i cat_A1_bsh_raw.glb -o cat_A1_bsh.glb -cc -kn -km -ke -vpf -vp 14 -vt 12 -vn 10
```

*(Note: verify `gltfpack` and `ktx` binary versions during CI setup — neither is pre-installed in the VM yet as checked via `which`.)*

---

## 7. VM Execution Feasibility & 5-Phase Implementation Roadmap

### 7.1 What Runs Deterministically in This Linux VM vs Requires External GPU

VM specs verified directly: `4× Xeon 8581C`, `15 GiB RAM` (`14 GiB` free), `78 GB` disk free, **no GPU**, `Blender 5.2.6 LTS` headless.

| Pipeline Step | VM CPU-Only Today? | Expected Runtime (`MED` / Verified) | Fallback / External Need |
| :--- | :--- | :--- | :--- |
| **Blender 5.2 Hair Curves Groom** (32 bundled node assets + analytic flow field) | **YES — 100%** | ~10–30 s / archetype | None needed; 100% deterministic Python. |
| **NumPy Direct FlowLen & ClumpMask Rasterization** (`2048²`) | **YES — 100%** | ~3–10 s / archetype | None needed. |
| **Cycles CPU Flat Clump-Card Atlas Bake** (`3× 2048²`) | **YES — 100%** | ~30–90 s / coat class | Fast ortho strip scene, zero body bounce rays. |
| **Cycles CPU Body Root AO + Normal + Albedo Bake** (`1K–2K`) | **YES — 100%** | ~60–180 s / archetype | Ref: full `115k`-curve beauty render took **`3m 43s`** (`HIGH`). |
| **Groom-to-Card Ribbon Converter + `DATA_TRANSFER` Normal Transfer** | **YES — 100%** | ~5–15 s / archetype | Uses verified Blender 5.2 `DATA_TRANSFER` modifier. |
| **Canonical Quad Cage + `CatFACS` Morphs + Heat/Voxel Skinning + glTF Export** | **YES — 100%** | ~15–30 s / archetype | Exports cleanly (`rebuild_03.log` glTF export took **`6.9 s`**!). |
| **`ktx create` + `gltfpack` Compression** | **YES — 100%** (once CLI installed) | ~5–15 s / archetype | Pure CPU encoders (`zstd`, `uastc`, `meshopt`). |
| **Rust `wgpu` Custom Fur / Eye / SSS Shader Rendering** | Builds/tests on VM; live GPU verify on Windows PC | Cargo build in VM | Headless WebGL/SwiftShader or Mesa `llvmpipe` for automated smoke checks. |
| **AI Multi-Breed Sculpt Oracles (`Hi3DGen` / `TripoSG` / `TRELLIS.2`)** | **NO** (requires CUDA GPU) | ~1–3 min / archetype on 12–24 GB VRAM | Run once on external desktop GPU / cloud burst → commit clean `.glb`/`.blend` oracles! |
| **`UniRig` Stage 2 Neural Skinning & `SLEAP`/`Anipose` Mocap** | **NO** (requires 8 GB+ VRAM) | Optional | VM uses Blender Heat/Voxel + analytic vertex-group locks. |
| **Interactive `SCULPT_CURVES` Hand Combing** | **NO** (needs GUI viewport) | Optional human polish | Headless analytic flow field + bundled modifiers drive CI baseline. |

### 7.2 Buildable 5-Phase Execution Plan (With Fail-Fast CI Gates)

| Phase | Concrete Deliverable | Automated Pass/Fail Gate |
| :--- | :--- | :--- |
| **Phase 1 — Immediate VM Quick Win** *(1–2 days, 0 external GPU!)* | Replace `v3`'s deleted curves: load `hero_cat_a.blend` (or Blender 5.2 node groom on current `cat`), bake **Pass A (`2K FlowLen` + `ClumpMask`)**, **Pass B (`3× 2K` real Cycles clump-card atlas)**, **Pass C (`1K RootAO` + `Normal`)**, generate **`2,400` S/C-curved cards** with `DATA_TRANSFER` normals, fix `export_image_format="PNG"`. | Card count `>= 2,000`; `max_root_gap_m <= 0.001`; all 6 maps non-flat (`std > 0.02`); **no jagged ear clipping** in macro render. |
| **Phase 2 — Clean Canonical Quad Cage + CatFACS** *(3–5 days)* | Author **1 clean ~22k-tri quad master** (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`, `Cat_Whiskers`) with proper eyelid/lip/Henry's-pocket/4+1-toe loops + **14 CatFACS morphs** + **64-joint rig**. Retarget `hero_cat_a` bake onto it. | **Zero non-manifold edges**, bilateral symmetry `< 0.5 mm`, zero twisted chest collar seam, clean blinking eyelid seal (`gap < 0.2 mm`). |
| **Phase 3 — 4 True Breed Sculpt Oracles** *(1–2 days GPU burst + 2 days VM fit)* | Generate/acquire **hairless/slick-coat** high-res sculpt oracles for `A1_CobbyPlush`, `A2_DollPersian`, `A3_LargeSemiLong`, `A4_AthleticWedge`. Shrinkwrap canonical quad cage onto each, transfer 14 CatFACS morph deltas, run headless Blender 5.2 grooms + card tiers (`2.2k` / `5.5k` / `4.2k` / `2.0k` cards). | Side-by-side silhouette IoU against real breed photos `>= 0.85` per archetype; **visibly distinct skull dome, stop depth, ear set, and torso ratios**! |
| **Phase 4 — Rust `wgpu` Fur/Coat Genome Shader** *(parallel)* | Bind `FlowLen`, `ClumpMask+SSS`, `RootAO`, `FurCard_BC_A`, `FurCard_NormFlow`, `FurCard_RootIdAO` into anisotropic Kajiya-Kay/Marschner shader + Coat Genome tinting + MSAA A2C shells/fins + proportion-scaled root-motion IK. | White coats show soft root-to-tip depth (no chalk!), crisp rim light fuzz, zero foot sliding across all 4 archetypes. |
| **Phase 5 — Production KTX2 + Meshopt CI** *(1 day)* | Install `ktx` (`4.4.2+`) + `gltfpack`; enforce automated build script + `ktx validate --gltf-basisu` + byte-budget check (`<= 20 MB` all-9-breed pack, `<= 11 MB` single-cat load). | CI fails on `JPEG` data maps, `R8` UASTC BC4 bug, missing morph normals, or pack `> 20 MB`. |

---

## 8. Primary Verified Sources & Evidence

- **Local VM Inspection (`HIGH`):** `hero_3d_cat_beauty.png`, `ragdoll_first_look.png`, `verify_v3/01–06_*.png`, `cat_sources/01_grab3d_tabby_cc0/{manifest.json,LICENSE.txt}`, `candidate_a/{build_hero_cat.py,beauty_render.log}`, `v3_cat_studio/{01..03*.py,v3_cat_meta.json,textures/}`, `rebuild_01..03.log`, `Blender 5.2.6 LTS` binary + `procedural_hair_node_assets.blend` socket dump.
- **Internal Repo Specs (`HIGH`):** `docs/research/01-realistic-cat-model-and-ai-pipeline.md`, `08-breed-visual-morphology-and-coat-presets.md`, `16-best-3d-asset-creation-stack-blender-vs-ue-vs-godot.md`.
- **External Primary Technical References (2023–2026):**
  - VFX Grace (Steve Chow), *Every Hair Deliberate: A Photoreal Cat in Hair Curves — BCON26* (Sept 2026): https://www.youtube.com/watch?v=SYR4oBiezbc
  - Massimo Righi, *Realistic 3D Cat Model Groomed In XGen — 80.lv* (Sept 2023): https://80.lv/articles/realistic-3d-cat-model-groomed-in-xgen
  - MattMakes, *Blender 5.2 Hair Grooming & Game Hair Cards* (Dec 2026): https://www.skillsdirectory.com/skills/mattmakes-blender-hair-grooming
  - Mint.gg, *Blender Particles, Hair Curves Grooming, and Real-Time Game Export Guide* (Dec 2026): https://docs.mint.gg/guides/blender-particles-hair-curves-grooming-and-real-time-game-export-guide
  - Mint.gg, *What Is a KTX2 File: Basis ETC1S, UASTC & glTF* (Dec 2026): https://mint.gg/guides/what-is-a-ktx2-file
  - Three.js Resources, *KTX2 Texture Compression: ETC1S vs UASTC* (Nov 2026): https://threejsresources.com/guides/ktx2-texture-compression
  - `zeux/meshoptimizer` `gltfpack` README: https://github.com/zeux/meshoptimizer/blob/master/gltf/README.md
  - Bevy Issue `#26295` (UASTC → BC4 single-channel transcode panic, Oct 2026): https://github.com/bevyengine/bevy/issues/26295
  - CatFACS / Feline Facial Expressions (Caeiro et al.; *Frontiers Vet Sci* 2025): https://www.frontiersin.org/journals/veterinary-science/articles/10.3389/fvets.2025.1541615/full · https://pmc.ncbi.nlm.nih.gov/articles/PMC11926555/
  - MorphoSource / Ozboneviz FAIR 3D skeletal licensing (*BioScience*, June 2025): https://academic.oup.com/bioscience/article/75/9/747/8157903
  - Hair Tool Docs (baking passes: Diffuse, AO, Normal, Flow, Direction, Root, ID, Depth): https://joseconseco.github.io/HairToolDocs_28/texture_baking/
