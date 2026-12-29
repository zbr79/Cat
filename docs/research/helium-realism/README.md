# Helium Deep Video & Realism Blueprint — Closing the Gap to a Living 3D Cat

**Evidence Confidence:** `HIGH` (12 real cat videos watched natively via frame-by-frame vision + 14 real breed photographs + peer-reviewed feline craniometry/optics/locomotion studies + AAA technical teardowns + direct audit of our Blender, WebGL2, and Rust `wgpu` codebases).

---

## 1. The 8 Brutal Smoking Guns We Found by Watching Real Cat Videos

| Area | What Real Cats Do on Video | What Our Current 3D Cat Actually Does | Root Fix |
| :--- | :--- | :--- | :--- |
| **1. Base Mesh & Breeds** | Persian vs DSH differs by **17.4 mm** skull length and **+41.7%** cephalic index; BSH has round plush jowls and wide-set small ears; Ragdoll has flat crown and silky plume tail. | Morphs **1 single AI-assisted ginger tabby mesh** (`hero_cat_a`, with a baked 29 mm stride twist + twisted neck collar + Joker `:3` grin) by `±2–6 mm` across all 9 breeds. | Build **4 clean symmetric breed archetypes** (Cobby BSH, Doll Persian, Large Semi-Long Ragdoll, Athletic Tabby) on 1 shared ~22k-tri quad topology + 14 CatFACS morphs. |
| **2. Real-Time Fur** | Crisp combed hair clumps following real swirl lines, dark undercoat valleys, soft rim glow, and dense layered silhouette edges. | **Threw away** all 115,000 Blender 5.2 hair curves and painted isotropic dot static (`fur_strands_256.png` / `hash21`) onto ~100 shattered UV islands with `MeshLambertMaterial` (zero anisotropy). | Keep Blender 5.2 Hair Curves to bake **2K Flow/Length + Clump/SSS + RootAO + 3×2K Cycles Clump-Card Atlases**; drive an instanced **10–14k `Cat_FurProxy`** (24–28 shells desktop) + dual-lobe Marschner/Kajiya-Kay shader. |
| **3. White Fur Chalkiness** | White cats retain rich warm-key to cool-shadow midtone range and grounded paw shadows. | Persian texture hits **254–255 sRGB** (brighter than fresh snow!), plus flat ambient (`0.58–0.62`), zero room IBL in Rust `wgpu`, and zero paw contact AO crush the cat into **47 flat sRGB steps**. | Cap white coat albedo at **214–226 sRGB**, drop ambient (`0.18–0.28`), add mullioned-window room IBL + **AgX Mild Punchy** tone mapping + bone-driven paw/belly contact AO. |
| **4. Eyes, Nose & Ears** | Almond eyes (`1.45–1.65:1`), deep **4.11 mm** refracting corneal dome (`IOR 1.376`), dynamic **135×** slit↔round pupil, lower-iris caustic crescent, 45–65% upper-lid shadow, wet tear line, cobblestone wet nose, Henry's pocket ears with pink backlit glow. | Detached black torus rim (`1.32:1`), `0.14` white-fog cornea, glowing `0.20` emissive flat iris with frozen static pupil, 100% upper-lid-only blink, `0.90` matte nose ignoring baked `wet_nose`, paper-thin ear cracks. | 6-layer refractive eye shader (Jimenez parallax, slit↔round SDF, caustics, tapetum lucidum, tear meniscus, upper+lower+cheek squint blink) + wet pebble nose normal/clearcoat + GDC 2011 backlit ear SSS. |
| **5. Gait & Turning** | Lateral-sequence tightrope walk (**`LH → LF → RH → RF`**) at **0.43–0.60 m/s**, narrow **2.5–3.2 cm** track, dorsal shoulder-blade pump, and **6-beat turn** led by eyes → ears → head (`±95°`) → chest → forepaws → C-spine → hindpaws. | **Backwards primate diagonal walk (`LH → RF → RH → LF`)**, **2.5–4.5× too slow** (`0.14–0.25 m/s`), abnormal **10.5–13.8 cm** wide stance, excluded femur, frozen scapula, toe-off plunging `-7 mm` underground, and `Turn_Step` skating **0.27–0.61 m/s** while spinning root on frame 1! | Upgrade symmetric **36 → 56-bone rig** (sliding scapula, 3-seg hind IK, carpal/digit toe-pivot, 6-seg spine, 8-seg tail whip), fix lateral direct-register math, world-space paw contact lock (`< 2 mm` slip), and 6-beat turn cascade. |
| **6. Micro-Behaviors** | **Stillness punctuated by ballistic snaps**: independent dual-ear radar, eye saccades before head turns, slow asymmetric V-curve blink, radial wrist grooming with mid-groom 3s vigilance freeze, tilted carnassial chewing, stationary-head J-hook water lapping. | `cat-core` emits rich micro-signals, but `cat-desktop` drops ~90% of them into a 6-clip flat player; idle clips loop continuous robotic sine waves instead of freeze-and-snap feline attention. | Wire an **8-layer deterministic procedural bone/morph stack** (`Jaw`, `Tongue`, `Eyelid_Lower`, `Wrist`, dual ears, pupils, breathing, spring tail/pouch) + interruptible 2-tier HFSM (`VigilanceFreeze`, `LipLick`, `GroomFace/Flank`, `Eat/Lap`). |
| **7. Wrong Breed Pigments** | Real Odd-Eye Persian is pure white with pale pink lids; Silver Chinchilla has emerald eyes + black kohl + brick-red black-rimmed nose + 1/8 black tipping; Cream BLH is pale champagne cream with huge ruff & toe tufts. | Odd-Eye Persian painted with a grey tail & harsh black liner; Silver Chinchilla given violet eyes; Golden Tabby tinted orange with blue-grey eyes; 4 breeds share one 22 mm blurry spray-paint bicolor mask. | Author per-breed pigment & coat-genome matrices (exact eye, nose, rim, pad colors + crisp **3–5 mm** hair-feathered mask transitions + distinct guard/undercoat ratios). |
| **8. Packaging & Perf** | Desktop Rust `wgpu` + lean WebGL2 preview must stay fast on office GPUs and light to download. | 10 shells run on the full 45k-poly mesh (~900k skinned tris/frame) with 1024px JPEGs and `export_morph_normal=False`. | Instanced 10–14k `Cat_FurProxy` (3× fewer tris at 24–28 shells) + `ktx create` UASTC/Zstd + `gltfpack` → **~12–19 MB** total for all 4 archetypes + 9 breeds (`~3.5–5.5 MB` web LOD1). |

---

## 2. Prioritized Build Order (Highest Visual Jump First)

> [!IMPORTANT]
> **What runs 100% deterministically on our Linux CPU VM today vs needs a one-time GPU burst:**
> - **Runs in VM today (zero external GPU needed):** Blender 5.2.6 LTS Hair Curves grooming (all 32 official procedural hair node groups are already bundled!), NumPy 2K Flow/Length rasterization (`3–10 s`), Cycles CPU clump-card atlas & RootAO bakes (`60–180 s`), clean canonical quad cage + 56-bone rig + direct-register lateral gait + 6-beat turn cascade, WGSL/GLSL refractive eye + dual-lobe fur + AgX + window IBL + ear SSS + wet nose shaders, and 8-layer micro-behavior stack!
> - **Needs 1-time external GPU / artist burst (optional for Phase 3):** Generating 4 distinct hairless-first high-res AI/sculpt breed base meshes (`Hi3DGen`/`TripoSG`/Blender sculpt) before shrinkwrapping our clean canonical quad cage onto them.

### Phase 1 — Instant High-Impact Leap *(Zero New Dependencies, Runs in VM Now)*
1. **Lighting, AgX & White-Cat Fix:** Cap white albedo (`<= 226 sRGB`), lower ambient (`0.18–0.28`), add procedural mullioned-window room IBL, port AgX Mild Punchy to `wgpu` + Three.js, and add bone-driven paw/belly contact AO.
2. **Living Feline Eyes + Wet Nose + Backlit Ears:** Deploy the 6-layer corneal refraction (`IOR 1.376`) + 135× dynamic slit↔round pupil + caustic crescent + wet tear meniscus + upper/lower lid blink + pebble wet nose + GDC 2011 ear SSS shader.
3. **Real Blender 5.2 Groom Maps + Dual-Lobe Fur Shader:** Stop deleting Blender Hair Curves! Bake **2K Flow/Length + Clump + 1K RootAO + 3×2K real Cycles Clump-Card Atlases**, replace `hash21` dot noise with combed dual-lobe Kajiya-Kay/Marschner fur + instanced `Cat_FurProxy` + Capcom RE:2023 tip-first shell LOD, and fix all 9 breed pigments.

### Phase 2 — Real Cat Locomotion & Living Micro-Behaviors *(Runs in VM Now)*
4. **Fix the Backwards Walk & Tank Turn:** Upgrade to symmetric **56-bone rig** (sliding scapula, 3-seg hind IK including femur, carpal/digit toe-pivot, 6-seg spine, 8-seg tail), fix lateral sequence (`LH → LF → RH → RF`), calibrate realistic `0.43–0.60 m/s` direct-register narrow stance, eliminate `-7 mm` toe plunge and `Turn_Step` skating, and implement the **6-beat turn cascade**.
5. **Wire `cat-core` Living Life Layers:** Connect `cat-desktop` and the WebGL preview to the 8-layer procedural stack (independent dual-ear radar, eye-saccade-before-head, asymmetric slow-blink, mid-groom vigilance freeze, tilted chewing, J-hook lapping, spring tail/pouch inertia, and multi-surface foley).

### Phase 3 — True Multi-Breed Anatomy & Production Packaging
6. **Clean ~22k Quad Cage + 4 True Breed Archetypes:** Replace the single twisted tabby scan with 1 clean symmetric quad topology + 14 CatFACS morphs fitted to **4 anatomically distinct breed sculpts** (`Cobby BSH`, `Doll Persian`, `Large Semi-Long Ragdoll`, `Athletic Tabby`).
7. **KTX2 + Meshopt CI Gate:** Compress all 4 archetypes + 9 breeds under **12–19 MB** total (`~3.5–5.5 MB` web LOD1) with automated side-by-side macro, front-on, and slow-mo gait verification gates.

---

## 3. Explicit Dead Ends to Skip (Zero Wasted Effort)
- **No UE5-style real-time million-strand body fur:** Kills office laptops/iGPUs and bloats assets; Capcom RE:2023 proved hybrid combed shells + silhouette cards wins on performance and visual clarity.
- **No stacking 32–64 shells on current `hash21` dot noise:** Renders slower flocked plaster without flow maps, root AO, and directional lighting.
- **No aggressive TAA / FSR over fine fur:** Turns fur silhouettes into shimmering blur (*MH Wilds* / *Stray* lesson); use crisp MSAA + Alpha-to-Coverage / dithering.
- **No live cat mocap or FEM movie muscles:** Even *Stray* used zero mocap; sliding scapula + spring-damped pouch + corrective morphs deliver ~90% of film quality at 5% cost.
- **No expanding room furniture/shops until hero close-up realism passes:** Putting nicer furniture around an uncanny cat only makes flaws stand out more.

---

## 4. Full Helium Specialist Reports (384 KB Total)

1. [01_face_eyes_skull_video_audit.md](./01_face_eyes_skull_video_audit.md) — Skull craniometry, eye/lid/nose/ear/whisker macro video audit & v4 geometry/shader spec
2. [02_gait_turning_biomechanics_video_audit.md](./02_gait_turning_biomechanics_video_audit.md) — 8 locomotion smoking guns, 56-bone rig spec, direct-register lateral gait & 6-beat turn cascade
3. [03_micro_behavior_grooming_video_audit.md](./03_micro_behavior_grooming_video_audit.md) — Timestamped grooming/eating/lapping/blink/ear-radar audit & 8-layer procedural stack
4. [04_breed_morphology_coat_video_photo_audit.md](./04_breed_morphology_coat_video_photo_audit.md) — 9-breed photo/video morphology teardown, proportion targets & corrected pigment matrix
5. [05_realtime_fur_rendering_aaa_teardown.md](./05_realtime_fur_rendering_aaa_teardown.md) — Hybrid Tri-Layer WGSL/GLSL dual-lobe fur architecture, `Cat_FurProxy`, XPBD petting & GPU budgets
6. [06_eye_optics_skin_sss_lighting.md](./06_eye_optics_skin_sss_lighting.md) — 6-layer corneal refraction, 135× slit pupil, tapetum, wet nose, backlit ear SSS, AgX & window IBL
7. [07_photoreal_cat_asset_authoring_pipeline.md](./07_photoreal_cat_asset_authoring_pipeline.md) — Blender 5.2 Hair Curves CPU baking, 4 breed archetypes, KTX2/Meshopt <= 19 MB packaging & CI gates
8. [08_aaa_cat_benchmarks_and_roi_roadmap.md](./08_aaa_cat_benchmarks_and_roi_roadmap.md) — Stray, Capcom RE:2023, VFX Grace BCON26, Yan 2020 teardown & Top-10 ROI build order
