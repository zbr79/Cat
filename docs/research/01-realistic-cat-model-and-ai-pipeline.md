# 01 — Realistic 3D Cat Model, Local AI Asset Generation & Animation Pipeline (Late-2026 R&D Dossier)

> **Scope & Design Philosophy:** This dossier specifies how to build an ultra-realistic, anatomically accurate, animation-ready **3D Domestic Shorthair (*Felis catus*) hero model, skeletal rig, fur/coat texture maps, and feline motion library** using **open-weights AI models, headless code-driven 3D automation, and a vision-model visual critique loop** — with **zero human 3D artist hiring** and **zero paid external SaaS dependencies**.
>
> **Strict Factory vs. Shipped App Separation:** All Python, PyTorch, CUDA, and Blender tooling described here runs **strictly offline on a creation machine (or temporary cloud GPU)** to manufacture clean binary assets (`.glb` + `.ktx2`). The shipped **native Windows desktop application** contains **zero Python, zero AI weights, and zero runtime generative dependencies** (see `04-windows-rust-engine-and-graphics.md` and `05-windows-packaging-github-updates-and-toolchain.md`).

---

## Executive Verdict (TL;DR)

1. **Pure Single-Shot Image-to-3D Cannot Ship a Hero Interactive Cat (Yet):** Late-2026 open-weights 3D generators (`TRELLIS.2-4B`, `Hi3DGen`, `TripoSG`, `Hunyuan3D-2.1`, `Step1X-3D`) now produce remarkably convincing *static* animal silhouettes and PBR surfaces. However, **every single one fails on the exact anatomical subsystems required for a living close-up pet**: sealed mouth interiors (no 3-joint lapping tongue), flat painted eyes (breaking corneal refraction and dynamic vertical-slit pupils), fused mitten paws (breaking kneading/toe-splay), solid wedge ears (missing thin translucent cartilage and Henry's pocket), and isotropic triangle soup that pinches violently when curled into a sleep donut.
2. **Watch the License Landmines (Commercial-Safety Audit):** Several headline research models carry hard legal restrictions that would poison a distributed Windows game if used carelessly:
   - **`SMAL` / `SMALR` / `BITE`** (Max Planck Institute): Explicitly **non-commercial scientific research only**; prohibits incorporating the model or derivative artefacts into commercial products.
   - **`Hunyuan3D-2.1` & `Tencent BPT`** (Tencent Hunyuan Community License): **Void in the EU, UK, and South Korea**, and §5(c) forbids distributing or displaying outputs in those territories (plus a 1M MAU threshold). Note also that `Hunyuan3D 2.5 / 3.0 / 3.1` are **closed hosted APIs**, not open weights.
   - **`PhysFauna`** (weights/dataset: `CC BY-NC-SA 4.0`) and **`FMPose3D`** (weights: `NC`): Code is permissive (`MIT`/`Apache-2.0`), but pretrained checkpoints are **non-commercial**.
   - **`MeshAnything V2`** (`S-Lab Non-Commercial`), **`FLUX.1-dev`** (`Non-Commercial`), and demo **`briaai/RMBG-1.4`** (`Non-Commercial`).
   - **Clean Commercially Usable Core Stack:** `Blender 5.2 LTS / 4.5 LTS` (`GPL-3.0` tool; outputs belong 100% to creator) + `Stable-X/Hi3DGen` (`MIT`, explicitly stripped of non-commercial NVIDIA libs) + `VAST-AI/TripoSG` (`MIT`, using `BiRefNet` instead of `RMBG-1.4`) + **`VAST-AI/UniRig` Stage 2 (`MIT`)** (primary custom-skeleton skinner, with `VAST-AI/SkinTokens` gated on a Phase-0 check) + `FLUX.1-schnell` (`Apache-2.0`) + `SLEAP` (`BSD-3`) / `Anipose` (`BSD-2`) + `gltfpack` (`MIT`) + `KTX-Software` (`Apache-2.0`).
3. **Winning Creation Strategy → Path 3 (Hybrid Procedural Master + AI Sculpt Oracle + Template 64-Joint Rig + `UniRig` Neural Skinning + Video-Lifted/Procedural Motion + Vision-Model Critique Loop):** Instead of hoping an AI spits out a rigged, watertight, anatomically flawless cat in one shot, we use **open-weights 3D AI (`Hi3DGen` / `TRELLIS.2`) as a high-res volumetric sculpt oracle**, shrinkwrap/conform a **clean, modular, code-authored Blender 4-sub-mesh quad topology** (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`) onto it (separating the 14 facial morph targets from body fur shells while preserving optical eyes, inner mouth/tongue, 4+1/4 toes, Henry's ear pocket, and whisker cards), project **neural skinning weights onto our fixed 64-deform-joint feline skeleton** via **`UniRig` Stage 2 (`generate_skin.sh`) + Blender Voxel/Heat + analytic vertex-group weights** (testing `SkinTokens --use_skeleton` in Phase 0), combine **video-lifted locomotion** with **biomechanical pose curves**, and run a **4K 8-panel automated Vision-Model Critique Loop** until every anatomical and shader check passes.

---

## 1. State of Open-Weights / Local 3D Generative AI for Realistic Animals (2025–2026)

Between early 2025 and late 2026, open-weights image-to-3D generation leaped from blobby 256³ marching-cubes drafts (`TripoSR`, `InstantMesh`) to native sparse-voxel and rectified-flow 3D foundation models reaching **1024³–1536³ effective resolution with native PBR material synthesis**.

### 1.1 Open-Weights Local 3D Generation Models Comparison (Verified Late 2026)

| Model & Official Repo | Release / Paper | Core Architecture & Output | Native PBR? | Weights / Disk Size | GPU VRAM (Min / Rec) | License & Commercial Caveats | Best Role in Our Cat Pipeline |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TRELLIS.2 (`TRELLIS.2-4B`)**<br>`microsoft/TRELLIS.2` | Dec 2025<br>`arXiv:2512.14692` | 4B params (3×1.3B DiT + 800M SC-VAE) on **O-Voxel** field-free sparse voxels; 512³–1536³; handles open surfaces & thin geometry. Also supports **shape-conditioned PBR texturing** (`example_texturing.py`). | **Yes** (Albedo, Roughness, Metallic, Opacity; up to 4K bake) | ~8 GB weights (~18 GB disk w/ RMBG & deps) | 24 GB official (Linux); 12–16 GB w/ community CPU offload | **MIT** for code & weights.<br>*Caveat:* default rendering deps (`nvdiffrast`, `nvdiffrec`) use NVIDIA non-commercial license; avoid or replace for commercial texture baking. | Best **all-around open-weights PBR sculpt & shape-conditioned texture** model; strong on room props & reference shapes. |
| **Hi3DGen (`Stable3DGen`)**<br>`Stable-X/Hi3DGen` | Mar 2025<br>`arXiv:2503.22236` | Image → Normal-map bridging → TRELLIS structured-latent flow; ultra-sharp clay geometry (~850k avg faces; ~88s on 24 GB L4). | **No** (clay geometry only) | ~5.4 GB across 3 repos (~15 GB w/ env) | ~17 GB peak (fits 16–24 GB GPUs; ROCm port exists) | **100% Commercial-Clean MIT** — authors explicitly removed `kaolin`, `nvdiffrast`, and `flexicube` dependencies. | **Primary Commercially Clean 3D Sculpt Oracle** for shrinkwrapping organic feline anatomy & baking micro-normals. |
| **Hunyuan3D-2.1**<br>`Tencent-Hunyuan/Hunyuan3D-2.1` | Jun 2025<br>`arXiv:2506.15442` | Two-stage: `Hunyuan3D-DiT` (3.3B watertight shape) + `Hunyuan3D-PaintPBR` (4K PBR). *(Note: **2.5 / 3.0 / 3.1** are closed hosted APIs, NOT open weights.)* | **Yes** (4K PBR Albedo, Metallic, Roughness, Normal) | ~14.9 GB total (`dit`: 7.37 GB + `paintpbr` + `vae`) | 10 GB shape / 21 GB paint / 29 GB combined (8 GB via community FP16 offload) | **Tencent Hunyuan Community License** — **VOID in EU, UK & South Korea** (§5(c) bars distributing/displaying outputs there); 1M MAU cap. | **Experiment/Reference ONLY** if shipping globally (do not ship raw outputs in EU/UK/SK commercial builds). |
| **TripoSG**<br>`VAST-AI-Research/TripoSG` | Mar 2025<br>`arXiv:2502.06608` | 1.5B Rectified Flow Transformer + SDF VAE (2048 latent tokens, DINOv2-Large conditioning); crisp watertight shapes. | **No** (shape only) | ~7.95 GB full HF repo (`VAST-AI/TripoSG`) | **≥8 GB VRAM** (most consumer-friendly) | **MIT** (weights & code).<br>*Caveat:* swap demo `briaai/RMBG-1.4` (NC) for MIT `BiRefNet`; keep `use_flash_decoder=False` (avoids Tencent FlashVDM + CC BY-NC `diso`). | Best **low-VRAM (8–12 GB)** commercially clean shape generator & fast anatomical silhouette iteration. |
| **TripoSF (`SparseFlex`)**<br>`VAST-AI-Research/TripoSF` | Mar 2025<br>`arXiv:2503.21732` | SparseFlex 1024³ sparse-voxel VAE supporting arbitrary open surfaces & thin internal structures. | **No** (3D VAE / shape recon) | ~2–4 GB | ≥12 GB VRAM | **MIT** | High-res open-surface reconstruction (useful for thin structures / research reference). |
| **Step1X-3D**<br>`stepfun-ai/Step1X-3D` | May 2025<br>`arXiv:2505.07747` | 1.3B hybrid VAE-DiT (watertight TSDF + sharp-edge sampling) + 3.5B SDXL synchronized multi-view texture synthesizer; supports 2D LoRA transfer. | **Yes** (SDXL multi-view sync texture) | ~19.6 GB full HF repo (`stepfun-ai/Step1X-3D`) | 27–29 GB VRAM (~152s / 50 steps) | **Apache-2.0**.<br>*Caveat:* install script uses `kaolin` and reuses Hunyuan3D 2.0's custom rasterizer baker — audit texture baker for strict commercial use. | Strong open-training controllable generator (LoRA-extensible for breed-specific 3D fine-tuning if ever needed). |
| **UltraShape 1.0**<br>`PKU-YuanGroup/UltraShape-1.0` | Dec 2025<br>`arXiv:2512.21185` | Two-stage voxel-anchored geometric refinement (takes a coarse mesh + reference image → refines fine surface sculpt detail). | **No** (geometry refinement) | ~6–8 GB + coarse generator | 16–24 GB (`--low_vram` supported) | Built atop **Hunyuan3D-2.1** (carries `Notice.txt` / Tencent license lineage — treat as region-restricted!). | Conceptually strong coarse-to-fine refinement pattern, but license-tainted for global commercial shipping. |
| **Sparc3D**<br>`lizhihao6/Sparc3D` | May 2025 | Sparcubes + Sparconv-VAE (1024³ arbitrary topology, ~1.8M tris). | **No** (shape only) | Partial repo | ~8 GB VRAM (paper) | **Controversy/Pivot (Mid-2025):** Full production pipeline pivoted to paid **Hitem3D** cloud platform; limited turnkey local weights. | **Skip** — superseded by `TRELLIS.2` and `Hi3DGen` for reproducible local pipelines. |
| **AnimalLift** *(Specialized)*<br>`arXiv:2609.09513` | Sep 2026 (Oxford) | Reconstructs structured, animatable 3D animals with **canonical shape, texture, and explicit fur maps** from a single image via SMAL template. | **Yes** (albedo + fur maps) | Academic release | 16–24 GB | Built on **SMAL** (non-commercial scientific research license). | Valuable **research blueprint** for canonical fur/comb map parameterization, not commercially shippable directly. |

### 1.2 Auto-Retopology & Artist-Style Mesh Generation (2025–2026) vs. Deterministic Remeshers

Raw meshes from `TRELLIS.2` (~240k faces), `Hi3DGen` (~850k faces), or `Hunyuan3D-2.1` (40k–600k faces) are dense marching-cubes or dual-contouring triangle soups unsuitable for real-time skeletal deformation. Late-2026 neural mesh generators attempt to convert dense shapes into "Artist-Created Meshes" (AMs):

| Tool / Model | Year / Venue | Max Face Budget | Topology Quality | License & Commercial Status | Verdict for Hero Cat vs. Room Props |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BvhMesh**<br>`sig-pku/BvhMesh` | Dec 2026 / ICLR 2027<br>`arXiv:2612.33031` | **10,000–20,000+ faces** (parallel OctBVH + EdgeMatch, ~15s) | **0% non-manifold edges**, 100% consistent winding; clean artist triangulation | **MIT** (point-cloud encoder uses Hunyuan3D-Omni for training; image flow uses DINOv3) | **Best 2026 neural mesh generator** for static room props (bowls, lamp, chair, cat tree). Still triangle-soup for facial/joint loops. |
| **DeepMesh**<br>`zhaorw02/DeepMesh` | ICCV 2025<br>`arXiv:2503.15265` | ~5k–10k faces (0.5B AR + DPO RL) | Crisp sharp edges; slow autoregressive decoding | **Apache-2.0** | Good open-licensed prop retopo; struggles with fine symmetric anatomical loops. |
| **EdgeRunner**<br>`NVlabs/EdgeRunner` | ICLR 2025<br>`arXiv:2409.18114` | Up to 4,000 faces (512³ coords) | Clean compact triangulation via EdgeBreaker tokens | NVIDIA Research / Non-Commercial | Too low-poly for a close-up hero cat; restricted license. |
| **Tencent BPT**<br>`Tencent-Hunyuan/bpt` | 2025<br>`arXiv:2411.07025` | ~8,000 faces | High patch locality; good silhouette compression | **Tencent Restricted License** (EU/UK/SK excluded) | Skip due to license + lack of animation quad loops. |
| **MeshAnything V2**<br>`buaacyw/MeshAnythingV2` | ICCV 2025 | 1,600 faces max | Severe detail loss above simple shapes | **S-Lab Non-Commercial** | Disqualified (face cap + non-commercial). |
| **QuadriFlow** (Built into Blender) & **Instant Meshes** (`wjakob/instant-meshes`) | Deterministic | Unlimited (target 12k–18k quads) | Uniform isotropic quads, fast CPU execution | **GPL** (Blender built-in) / **BSD-3** (`Instant Meshes`) | Great for **props & intermediate remeshing**, but isotropic quads still lack concentric eyelid/mouth/paw deformation rings! |

> **Critical Topology Takeaway:** Even the strongest late-2026 neural retopology models (`BvhMesh`, `DeepMesh`) optimize for *static geometric silhouette error* (Chamfer Distance / Normal Consistency), **not animation deformation edge-flow**. A realistic cat requires deliberate concentric quad loops around the **eyelids, lips, nostrils, ear bases, scapulae, digitigrade elbows/knees/hocks, separated toe webs, and tail rings**. No auto-retopologizer in 2026 places those reliably — which is why our master hero cat topology **must be parametrically/procedurally constructed** and shrinkwrapped to the AI sculpt, rather than auto-retopologized from scratch.

### 1.3 Honest Failure Modes of Pure AI 3D Generators on Realistic Cats

When you feed a photorealistic Domestic Shorthair cat photograph into `TRELLIS.2-4B`, `Hi3DGen`, or `Hunyuan3D-2.1`, seven specific anatomical defects reliably break close-up realism and animation:

| # | Anatomical Subsystem | What Pure AI 3D Models Actually Output | Why It Kills Realism in a Daily Companion App |
| :--- | :--- | :--- | :--- |
| **1** | **Mouth Interior & Tongue** | Completely sealed solid muzzle; lips fused shut with painted dark crease. | Impossible to animate **eating kibble, J-scoop water lapping (3-joint tongue), grooming, yawning, meowing, or bird-chattering**. |
| **2** | **Eyes (Cornea, Iris, Eyelids)** | Convex painted bumps merged directly into the skull mesh. | Destroys the #1 realism lever (`04-windows-rust-engine-and-graphics.md`): **dual-layer IOR 1.38 corneal dome refraction, dynamic sunlit-slit to night-saucer pupil dilation, wet lower tear meniscus, slow-blink eyelid closure, and third eyelid (nictitating membrane)**. |
| **3** | **Paws, Toes & Toe Beans** | Fused "mitten" blobs; hind/front paws often flattened into the floor plane; missing front dewclaw. | Breaks **kneading ("making biscuits")**, paw-tapping water, and close-up floor contact (looks like a ceramic figurine). |
| **4** | **Ear Pinnae & Henry's Pocket** | Thick, opaque triangular wedges with filled-in ear canals and no lateral marginal pouch. | Fails backlit **warm pink subsurface scattering (SSS)** in sunbeams and misses the instantly recognizable **Henry's pocket** notch on real cat ears. |
| **5** | **Whisker Pads & Vibrissae** | Either omitted completely or turned into noisy floating voxel spikes. | Whiskers must be **separate, ultra-thin tapered geometry strips** (4 rows × 3/side = 24 mystacial + brow/cheek) that flare forward when sniffing/hunting and pull back when startled. |
| **6** | **Pose Bias & Ventral Occlusion** | Trained on photos where cats sit, loaf, or walk; inner thighs, groin, armpits (axillae), and belly often merge or warp asymmetrically. | Skinning requires a **symmetrical neutral standing pose** with clean limb clearance so legs don't tear the ribcage or groin during walk/curl/stretch. |
| **7** | **Extreme Deformation Topology** | Unstructured triangles or uniform quads across bending zones. | A cat's spine bends ~180° into a **tight sleep donut** and arches deeply during a **bow stretch**; bad edge flow causes jagged pinching and fur-shell tearing. |

---

## 2. AI Auto-Rigging & Quadruped Skinning Pipelines (2025–2026)

Auto-rigging saw a massive breakthrough in 2025–2026: autoregressive transformer riggers trained on `Articulation-XL2.0` (48K rigged meshes) and `Rig-XL` (14K rigged meshes) replaced fragile 2020 GNN baselines (`RigNet`). Crucially, the best 2026 models support **skeleton-conditioned neural skinning**, letting us combine a **deterministic feline skeleton** with **AI-predicted deformation weights**.

### 2.1 Local / Open Auto-Rigging Models & Tools Comparison (Verified Late 2026)

| Tool / Model & Repo | Year / Venue | Quadruped Support? | Predicts Skeleton? | Predicts Skin Weights? | Custom Skeleton Input? | Weights / VRAM | License | Honest Assessment for Hero Cat |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **UniRig**<br>`VAST-AI-Research/UniRig` | SIGGRAPH 2025 TOG<br>`doi:10.1145/3730930` | **Yes** (Rig-XL / Articulation-XL2.0) | Yes (Skeleton Tree Tokenization) | **Yes** (Bone-Point Cross Attention) | **YES!** (Stage 2 `generate_skin.sh` explicitly supports edited custom FBX skeletons) | ~5.5 GB (`1.4 GB` skel + `4.1 GB` skin) / **≥8 GB VRAM** | **MIT** | **#1 Primary Safe Custom-Skeleton Skinner.** Works directly on edited custom quadruped FBX armatures (and fits 8 GB consumer GPUs) with Blender Voxel/Heat + analytic vertex groups as deterministic fallback. |
| **SkinTokens (`TokenRig`)**<br>`VAST-AI-Research/SkinTokens` | Feb 2026<br>`arXiv:2602.04805` | **Yes** (Articulation-XL2.0 + VRoid + ModelsResource + GRPO RL) | Yes (Qwen3-0.6B AR) | **Yes** (FSQ-CVAE discrete skin tokens; **98%–133% better skinning** on standard rigs) | **Partial / Caveat!** (`--use_skeleton` flag exists, *but see `SkinTokens#12` below*) | ~1.6 GB weights / **≥14 GB VRAM** | **MIT** | **Phase-0 Experimental Upgrade Only.** Upstream bug (`VAST-AI-Research/SkinTokens#12`, Sep 2026) shows `--use_skeleton` can scramble weights on custom rigs diverging from the 52-joint Mixamo/VRoid template (e.g., extra floating scapulae / accessory chains). Gate on a Phase-0 test on our cat skeleton before replacing `UniRig` Stage 2! |
| **Puppeteer**<br>`ByteDance-Seed/Puppeteer` | Aug 2025<br>`arXiv:2508.10898` | **Yes** | Yes (MagicArticulate lineage) | Yes | Partial | ~4–6 GB / 16–24 GB VRAM | **Apache-2.0** | Strong unified rigging + video-guided differentiable animation, but animation optimization takes ~30 min/clip and is heavier than `UniRig` Stage 2. |
| **MagicArticulate**<br>`Seed3D/MagicArticulate` | CVPR 2025 | **Yes** (48K Articulation-XL2.0) | Yes (1–2s/mesh) | Separate / superseded by Puppeteer | No | ~2 GB / **4.6 GB VRAM** | **Apache-2.0** | Very fast skeleton predictor, but predicts generic ~36-joint skeletons lacking facial/scapula/toe bones. |
| **RfM (Zero-Shot Video SDS)**<br>`arXiv:2612.12264` | Dec 2026 | **Yes** (data-free OOD) | Yes (~31.7 joints avg) | Yes (RBF weights) | No | Video diffusion prior / 40 GB A100 (~1 hr/mesh) | Research | Impressive zero-shot OOD rigging, but 1 hr/mesh on A100 and unpredictable joint topology make it unsuitable for a fixed game rig. |
| **RigAnything**<br>SIGGRAPH 2025 | 2025 | **Yes** | Yes (template-free AR) | Yes | No | Research | Academic | Superseded in open-source ergonomics and accuracy by `UniRig` / `SkinTokens`. |
| **RigNet**<br>`zhan-xu/RigNet` | SIGGRAPH 2020 | Weak/noisy | Yes (GNN) | Yes | No | <1 GB / 8 GB | **GPL-3.0** | Obsolete; noisy joint placement and poor quadruped leg/tail skinning compared to 2025–2026 models. |
| **Make-It-Animatable**<br>`jasongzy/Make-It-Animatable` | CVPR 2025 Highlight | **NO — Humanoid Only** | 52-bone Mixamo biped | Yes (humanoid) | No | ~2 GB / 8–12 GB | **MIT** | **Disqualified for cats** (strictly Mixamo humanoid topology). |
| **Reallusion AccuRIG** | 2026 (v2.0.1) | **NO — Humanoid Only** | Biped only | Yes (humanoid) | No | Free Windows app (Proprietary) | Proprietary | **Disqualified for cats** (cannot rig quadrupeds/tails/digitigrade legs). |
| **Blender 5.2 LTS / 4.5 LTS `Rigify` Cat Metarig + `bpy` Scripts** | Built-in (`Animals > Cat`; 5.2 LTS Jul 2026) | **YES (Native Cat!)** | Deterministic parametric metarig → full IK/FK control rig | Bone Heat / Geodesic Voxel Weighting | **100% Exact Control** | ~350 MB Blender / CPU | **GPL-3.0** (output assets are 100% yours!) | **Mandatory Offline Rigging Backbone.** Authoritative 64-deform-joint hierarchy, symmetrical axes, IK/FK animator controls, Voxel/Heat weight baseline, and glTF deform-bone export (`only_deform_bones=True`). |

### 2.2 Can AI Auto-Rig a 64-Joint Hero Cat? (What Works Automatically vs. What Must Be Parametric)

**Direct Answer: No pure AI auto-rigger should generate the hero cat's *skeleton hierarchy*, and custom-skeleton neural skinning must use `UniRig` Stage 2 + Blender Heat/Voxel + analytic overrides (with `SkinTokens --use_skeleton` gated on a Phase-0 test).**

Why? Benchmarks from late 2026 (`RfM`, `UniRig`, `SkinTokens`) show that unconstrained autoregressive skeleton generators average **31–36 joints** on quadrupeds in `Rig-XL` / `Articulation-XL2.0`. They reliably place a coarse spine, 4 legs, neck, head, and short tail — **and consistently omit or scramble**:
- **Floating scapulae** (cats have free-floating clavicles; the shoulder blades slide dorsally above the spine on each forelimb step — the single biggest biomechanical difference between a cat and a stiff dog!).
- **Exact bone naming, symmetrical L/R roll axes, and game-engine orientation** required by `cat-core`'s Rust 3-bone digitigrade IK, spring-tail solver, and gaze look-at (`03-cat-ai-brain-and-motion-architecture.md`).
- **Fine facial & grooming bones**: 3-joint lapping tongue, jaw hinge, dual eyeballs, 2-segment independent ears (base + pinna tip), whisker-pad bones, grouped kneading toes, and ribcage breathing/primordial pouch secondary bones.

Furthermore, a verified upstream issue in **`VAST-AI-Research/SkinTokens#12` (Sep 2026)** revealed that `SkinTokens --use_skeleton` can scramble skin weights when given custom skeletons that diverge from standard 52-joint Mixamo/VRoid templates (such as our extra `scapula_L/R`, digitigrade paw/toe, and accessory bones). Consequently, our **primary production skinning path** uses **`UniRig` Stage 2 (`generate_skin.sh`, MIT)** — whose Bone-Point Cross-Attention stage was explicitly built for edited custom skeletons — blended with **Blender Bone Heat / Voxel smoothing** and **100% deterministic analytic vertex-group weights** for facial/eye/tongue/ear/toe sub-parts. `SkinTokens --use_skeleton` is evaluated in Phase 0 specifically on our 64-joint cat rig (or its core torso/limb/tail subset) and promoted only if it passes deformation stress panels `P5` and `P7` with zero weight scrambling.

#### Canonical Hero Feline Rig Contract: 64 Deform Joints + 14 Facial Morph Targets (Shared Across `01`, `03`, and `04`)

| Skeletal Region | Deform Joints | Bone Chain / Purpose | Weight Assignment Strategy (Zero Manual Painting!) |
| :--- | :---: | :--- | :--- |
| **Root, Pelvis & Spine** | 6 | `root`, `pelvis`, `spine_01..04` (5 thoracolumbar bend zones for tight donut curl & bow stretch) | **`UniRig` Stage 2 (`generate_skin.sh`)** + Blender Heat/Voxel smoothing along spine loops *(or Phase-0-verified `SkinTokens`)* |
| **Neck & Head Core** | 4 | `neck_01..03`, `head` (staged eye→neck→spine look-at + curious head tilt) | **`UniRig` Stage 2** + Blender Heat/Voxel smoothing |
| **Floating Scapulae** | 2 | `scapula_L/R` (independent dorsal glide & pivot above ribcage during forelimb stance) | **Parametric Radial Falloff Mask** blended cleanly over upper-thorax weights |
| **Forelimbs (Digitigrade)** | 14 | L/R × 7: `upper_arm`, `forearm`, `carpal`, `metacarpal`, `paw_pad`, `toes_inner`, `toes_outer` (supports kneading splay & dewclaw) | **`UniRig` Stage 2** for limbs; **Vertex-Group Analytic Assignment** for separated toe capsules |
| **Hindlimbs (Digitigrade)** | 14 | L/R × 7: `thigh`, `shin`, `tarsal_hock`, `metatarsal`, `paw_pad`, `toes_inner`, `toes_outer` (3-bone IK hock chain) | **`UniRig` Stage 2** for limbs; **Vertex-Group Analytic Assignment** for separated toe capsules |
| **Tail Chain** | 9 | `tail_01..09` (smooth continuous curve for greeting `?` hook, low sway, and wrap-around-paws rest) | **`UniRig` Stage 2** + monotonic spline falloff clamping (prevents cross-leg bleed) |
| **Ears (Dual Radar)** | 4 | L/R × 2: `ear_base_L/R`, `ear_tip_L/R` (180° independent swivel + airplane flatten + tip twitch) | **Rigid/Gradient Vertex-Group Weights** authored directly on procedural ear pinna geometry |
| **Eyes, Jaw, Tongue & Whiskers** | 11 | `eye_L/R`, `jaw`, `tongue_01..03`, `whisker_pad_L/R`, `nose_tip`, `ribcage_breath`, `primordial_pouch` | **100% Deterministic Vertex-Group Weights** (zero bleed into skull/lips!) |
| **Subtotal — Deform Skeleton** | **64 Joints** | `6 + 4 + 2 + 14 + 14 + 9 + 4 + 11 = 64` exact deformation joints (cleanly within GPU skinning limits; 100% deterministic naming for Rust `cat-core` & Godot 4.8 `Skeleton3D`). | **Hybrid `UniRig` Stage 2 + Blender Heat/Voxel + Analytic** = zero manual weight painting and zero cross-part tearing! |
| **Facial Morph Targets** *(on `Cat_FaceMorph` only)* | **+ 14 Morphs** | `blink_L/R`, `slow_blink_squint`, `third_eyelid_L/R`, `ear_flatten_L/R`, `meow_open`, `chatter_jaw`, `lip_lick`, `whisker_flare`, `whisker_pullback`, `cheek_press`, `back_skin_ripple` *(isolated from `Cat_BodyFur` so morphs never deform 24–32 body fur shells!)* | **Procedural Geometric Morphs** authored directly by our headless Blender Python generator |

> **Critical Headless Blender Skinning Trap (Verified):** When importing any AI-generated or external `.glb` mesh into Blender for `Rigify` / Bone Heat Weighting or `UniRig` / `SkinTokens`, flat-shaded or UV-seam-split exports frequently arrive with **disconnected vertex islands** (thousands of duplicate coincident vertices), causing heat-diffusion skinning to fail completely or explode on pose. Always run `bmesh.ops.remove_doubles(bm, dist=1e-4)` (**Merge by Distance**) and verify `connected_components == 1` on `Cat_BodyFur` before skinning!

---

## 3. Generating Lifelike Cat Animations Without Hand-Keyframing (Video-to-3D-Cat & Motion AI)

Realistic movement carries **~60% of the perceived realism** of a digital animal (`04-windows-rust-engine-and-graphics.md` & `02-feline-ethology-and-behavior-bible.md`). Because hand-keyframing 30+ feline clips from scratch takes months of specialist creature animation, we evaluate **2024–2026 Video-to-3D-Quadruped**, **Multi-Camera Markerless Mocap**, and **Generative Animal Motion Diffusion** pipelines.

### 3.1 Comparative Landscape of Open Video-to-3D & Animal Motion AI (Verified Late 2026)

| Pipeline / Model & Repo | Year / Venue | Input → Output | Keypoint / Rig Coverage | Hardware & Speed | License & Commercial Status | Honest Reproducibility & Quality on Domestic Cats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PhysFauna**<br>`yoharol/PhysFauna` | Dec 2026 (UTokyo & Autodesk)<br>`arXiv:2612.39975` | Single RGB video → **World-grounded, constant-bone-length 3D quadruped motion** + **4-paw stance contact flags** | 17-point quadruped skeleton across **23 species** (incl. felids); 20,906 clips (~40.5h) | **57 MB ckpt** (14.8M params); **3.1 ms/clip** GPU (>15 fps w/ ViTPose-H); ≥6 GB VRAM | Code: **MIT**<br>Weights & Dataset: **CC BY-NC-SA 4.0** *(Non-Commercial!)* | **Current SOTA for monocular video-to-3D quadrupeds!** Beats AniMer, 3D-Fauna, 4D-Fauna, Kirin; solves floating feet & leg-length drift. Use for **non-commercial R&D / reference study**, NOT directly for commercial shipping unless retrained on clean data. |
| **FMPose3D + SuperAnimal-Quadruped**<br>`AdaptiveMotorControlLab/FMPose3D` | CVPR 2026<br>`arXiv:2602.05755` | Single image/video → 26-joint 2D (`SuperAnimal-Quadruped`) → Flow-matching 3D pose lifter | 26 quadruped joints; integrated directly into **DeepLabCut** (Mar 2026) | Consumer GPU (6–8 GB VRAM); fast ODE sampling | Code: **Apache-2.0**<br>Pretrained Models: **Non-Commercial (NC)** | Excellent 26-joint single-frame 3D lifting, but per-frame predictions need temporal smoothing + foot-lock IK; NC weights caveat applies. |
| **SLEAP + Anipose** *(or DeepLabCut 3.0 + Pose2Sim)*<br>`talmolab/sleap`, `lambdaloop/anipose`, `perfanalytics/pose2sim` | 2022–2026 (Mature Production) | **2–3 synchronized smartphone videos** of a real cat + ChArUco calibration → **sub-centimeter triangulated 3D keypoints** | Arbitrary user-defined skeleton (can track **35+ feline landmarks**, e.g., **CatBCS 2026** convention!) | Consumer 6–8 GB GPU (training 30–90 min; inference 30–100+ fps) | **SLEAP (`BSD-3`) + Anipose (`BSD-2`)** / **Pose2Sim (`BSD-3`)** / **DLC (`LGPL-3.0`)** — **100% Commercially Clean!** | **Gold Standard for Commercial Ground-Truth Cat Mocap!** Film a real cat walking, trotting, jumping, stretching for 15 min with 2 phones → zero depth ambiguity, zero floating feet, 100% clean IP! |
| **AniMer / AniMer+**<br>`luoxue-star/AniMer` | CVPR 2025 / Aug 2025<br>`arXiv:2412.00837`, `2508.00298` | Single RGB image → SMAL 3D pose + shape mesh (trained on 41.3k images incl. `Animal3D` + `CtrlAni3D`) | SMAL 35-joint quadruped skeleton | 8–12 GB VRAM | **SMAL Non-Commercial License** | Strong single-frame pose regressor, but camera-relative (not world-grounded), temporal jitter across video frames, and NC-tainted via SMAL. |
| **3D-Fauna & 4D-Fauna**<br>`3DAnimals/3DAnimals` | CVPR 2024 / NeurIPS 2025<br>`arXiv:2401.02400`, `2511.01169` | Single image (`3D-Fauna`) or video (`4D-Fauna`) → model-free articulated 3D mesh (100+ species) | Learned coarse quadruped bone template | 12–24 GB VRAM (4D-Fauna requires per-clip test-time optimization) | Academic/Research (check repo terms) | Avoids SMAL template, but coarse limb anatomy and occasional awkward leg bends / floating paws compared to PhysFauna. |
| **SMAL / SMALR / BITE**<br>`smal.is.tue.mpg.de` | CVPR 2017 / CVPR 2023 | Parametric 3D quadruped fitting (`BITE` specializes in dogs via `D-SMAL`) | 35 joints (coarse paws, no facial/ear-pocket/tongue) | 8–12 GB VRAM | **Max Planck Non-Commercial Scientific Research License** | **Hard Commercial Block.** Explicitly forbids commercial product use or generating commercial artefacts. |
| **AnyTop**<br>`Anytop2025/Anytop` | SIGGRAPH 2025 | Arbitrary skeleton → unconditional motion diffusion (`.bvh` + Blender viz script) | Any skeleton (needs `cond.npy` motion stats from target rig!) | 8–12 GB VRAM | Code: **MIT**<br>Training Data (`Truebones Zoo`): **Separate Commercial License** | Clever topology-agnostic diffusion, but **no text prompt control** and requires existing target-skeleton motions to normalize statistics. |
| **AniMo**<br>`WandererXX/AniMo` | CVPR 2025 | Text + species tag → quadruped motion (`AniMo4D`) | Fixed quadruped template | 12–16 GB VRAM | Academic (missing dataset/repro issues reported late 2026) | Promising text-to-animal-motion concept, but immature open reproducibility for production cat clips. |
| **UniMate**<br>`arXiv:2609.05415` | Sep 2026 | Arbitrary rigged asset + text prompt → skeletal motion (`TADiT`, trained on 13,006 `UniML3D` sequences) | Arbitrary skeleton (no reference motion needed at inference!) | 16–24 GB VRAM | Paper `CC BY 4.0`; verify weights/dataset commercial clearance as released | Most promising **late-2026 frontier** for text-to-motion on custom rigs; monitor for commercially cleared checkpoints in Phase 2/3. |

### 3.2 Action-by-Action Motion Sourcing Strategy (What Video Lifting Solves vs. Procedural Solvers)

A major mistake developers make is trying to extract *every* cat animation from monocular video. Monocular 17-joint lifters excel at **full-body locomotion**, but collapse completely when a cat curls into a tight ball (heavy self-occlusion) or laps water (invisible 3-joint tongue). The winning strategy partitions our ~30-clip library across **three complementary automated sources**:

| Cat Behavior Category | Core Clips Needed (~28–32 Total, 1–3s each) | Primary Creation Method (Zero Hand-Keyframing) | Runtime Procedural Refinement (`cat-core`, see Doc `03`) |
| :--- | :--- | :--- | :--- |
| **1. Locomotion & Jumps** | `walk_casual`, `stalk_creep`, `trot`, `zoomie_sprint`, `turn_L/R`, `jump_up_arc`, `jump_down_land`, `pounce_short` | **Video-to-3D Mocap Lifting:**<br>• *Commercial-clean:* 2-camera `SLEAP` (`BSD-3`) + `Anipose` (`BSD-2`) filming a real cat (15-min capture session).<br>• *Rapid non-commercial R&D:* `PhysFauna` (`57 MB`, 3.1 ms/clip) on reference cat videos.<br>Retargeted onto our 64-joint rig via headless Blender IK + foot-lock + Savitzky-Golay filter. | Analytic **3-bone digitigrade foot-placement IK** (eliminates skating on rugs/perches) + path-curvature Hermite spine bend + **forelimb-weight scapula elevation** (`scapula_L/R`). |
| **2. Rest & Sleep Postures** | `stand_neutral`, `sit_alert`, `loaf_tuck`, `sphinx_rest`, `curled_donut`, `side_sprawl`, `belly_up_trust`, `stand↔sit↔lie` transitions | **Parametric Biomechanical Pose Solver (Headless Blender `bpy`)** + **Vision-Model Critique Loop:** Monocular video fails on curled self-occlusion; writing exact spine-arc, limb-tuck, and tail-wrap target transforms in Python and iterating with the Vision Model produces cleaner, zero-clipping sleep poses! | Continuous asymmetric **ribcage breathing wave** (16–45 bpm), slow-wave ear radar, and REM sleep paw/whisker/eyelid micro-twitches. |
| **3. Stretches & Grooming** | `bow_stretch_wake`, `halloween_arch`, `scratch_post_upright`, `paw_lick_face_wash`, `flank_groom`, `head_shake`, `yawn_full` | **Parametric IK Keyframe Curves in Blender `bpy`** constrained by veterinary joint limits + **side-view 2D video phase timing** (extracting exact timing/velocity envelopes from real cat video via `SLEAP`/`ViTPose` rather than guessing timing!). | Smooth inertialized transition blending + bone-capsule contact detection (ensures licking paw actually brushes cheek/ear without interpenetrating!). |
| **4. Feeding & Hydration Showcase** | `approach_sniff`, `crouch_eat_dry`, `crouch_lick_wet`, `drink_lap_water`, `paw_tap_water`, `phantom_paw_bury`, `lip_nose_lick` | **Biomechanical Formula Synthesis (Blender `bpy`):**<br>• **Water lapping:** 3-joint tongue J-curl backwards at **3.5–4.0 Hz** (Reis et al. 2010, *Science* inertia-column physics).<br>• **Eating:** Digitigrade crouch + dip-bite + slight head-lift & **carnassial sideways head-tilt chew**.<br>• **Sniffing:** Low neck extension + rapid nose-tip & whisker-flare oscillation. | Analytic IK adjusts crouch/neck reach to exact bowl rim height (`RoomManifest`); water surface shader triggers concentric ripples synced to tongue-contact frame events. |
| **5. Social Affection & Play** | `head_bunt`, `cheek_rub`, `knead_biscuits`, `petting_lean_arch`, `paw_swat_toy`, `gentle_paw_push` | **Parametric Keyframe Clips** (`knead` alternating left/right toe-splay + claw extend at ~1.0–1.5 Hz) validated via Vision-Model Critique Loop. | **Staged eye-then-head look-at** (50–80 ms eye saccade lead), independent dual-ear swivel, critically-damped **spring-chain tail**, petting-zone cursor lean IK, and `back_skin_ripple` morph. |

### 3.3 Reproducible Video-to-GLB Clip Retargeting Pipeline (Single Windows Consumer GPU)

```mermaid
flowchart LR
    V["Real Cat Video(s)<br/>(2x Phone Cam w/ ChArUco<br/>OR Single Ref Clip)"] --> D["2D Keypoint Tracking<br/>SLEAP (BSD-3) / ViTPose-H<br/>(26-35 feline landmarks)"]
    D --> L["3D Trajectory Lifting<br/>Anipose Triangulation (BSD-2)<br/>OR PhysFauna (R&D Only)"]
    L --> C["Signal Cleanup (Python)<br/>Savitzky-Golay Filter +<br/>Constant Bone-Length Projection +<br/>Foot-Contact Detection"]
    C --> B["Headless Blender Retargeter<br/>Map 3D Landmarks -> 64-Joint<br/>Rigify Cat IK/FK Controls +<br/>Cycle Loop Blending"]
    B --> Q["QC Render & Vision Check<br/>Side/3/4 Contact Filmstrip<br/>(Check skating, hock angle, gait)"]
    Q --> E["gltfpack (Meshopt)<br/>Quantized 1-3s .glb Clips<br/>(~1.5-3.5 MB entire bank!)"]
```

**Why this works on a single Windows PC (6–8 GB VRAM):**
- `SLEAP` + `Anipose` (or `PhysFauna` for R&D) runs smoothly on an **RTX 3060 / 4060 (8 GB VRAM)** in seconds per clip.
- **Bone-length normalization + 3-bone digitigrade IK fitting** maps noisy 17-to-35-point 3D markers onto our exact 64-deform-joint feline rig without distorting limb proportions.
- **Cycle loop closure** (blending last 15% frames smoothly into frame 0 with matched foot-contact phase) plus **root-motion extraction** produces clean, drift-free locomotion loops that compress via `gltfpack -cc` to **~50–120 KB per clip** (~2–3.5 MB for the entire ~30-clip animation bank!).

---

## 4. Parametric / Code-Driven Anatomy + Vision-Model Critique Loop

Because the creator is **not a cat owner** and explicitly has access to a **strong vision-capable AI model**, we convert feline anatomy from "artistic intuition" into **measurable geometric invariants + an automated visual inspection loop**.

### 4.1 Domestic Shorthair (*Felis catus*) Anatomical Ground-Truth Blueprint

Every parametric proportion below is grounded in veterinary anatomy and peer-reviewed felid biomechanics (Day & Jayne 2007, *Journal of Experimental Biology* — "Interspecific scaling of the morphology and posture of the limbs during the locomotion of cats"; Felidae Conservation Fund; radiographic feline skeletal morphometrics) and serves simultaneously as (a) **hard numeric constraints** in our headless Blender builder and (b) the **scoring ground truth** for the Vision-Model Critique prompt:

| Anatomical Feature | Peer-Reviewed Ground-Truth Metric (*Felis catus* Adult DSH) | Procedural / Rig Implementation Constraint | Common Uncanny-Valley Violation to Flag |
| :--- | :--- | :--- | :--- |
| **Body Mass & Overall Frame** | Mass: **3.5–4.5 kg** (mean 3.7–4.0 kg); Head-to-rump body length: **46–51 cm**; Standing shoulder height: **20–25 cm** (~45–50% of body length). | Normalize world scale to `1.0 unit = 1.0 meter`; default adult standing shoulder height = `0.235 m`, nose-to-rump = `0.48 m`. | Over-tall "mini-panther" or stubby "corgi" proportions. |
| **Inter-Girdle Distance (IGD) & Spine** | Shoulder-to-hip IGD = **32 ± 1 cm** (Day & Jayne 2007). **7 cervical, 13 thoracic, 7 lumbar, 3 sacral** vertebrae (extra lumbar/thoracic mobility vs. humans/dogs). | 5 thoracolumbar spine bones + 3 cervical neck bones; thoracic ribcage slightly narrower laterally than vertically (deep-chested ambush sprint profile). | Rigid "sausage cylinder" torso; wide barrel-shaped dog chest. |
| **Limb Ratios (`HLL / FLL`)** | Forelimb anatomical length (**FLL**) = **24 ± 1 cm**; Hindlimb anatomical length (**HLL**) = **33 ± 1 cm** → **`HLL / FLL ≈ 1.38`** (Day & Jayne 2007). Tibia slightly longer than femur; ulna/radius slightly longer than humerus. | Hindlimb total chain must be **~35–40% longer** than forelimb chain; croup/pelvis subtly elevated or level in neutral stance, coiling cleanly in crouch. | Equal-length front/back legs (reads immediately as a toy or canine). |
| **Digitigrade Stance & Joint Angles** | Standing shoulder/hip height is **<80% of anatomical leg length**; **elbow, knee (stifle), and ankle (tarsal hock) stay flexed at ~135°** throughout stance (never straightened to 180°; Day & Jayne 2007). Walk duty factor ≈ **64%** ground contact. | Rest-pose skeleton builds explicit **~130°–140° pre-bend** at elbow, stifle, and tarsal hock; elevated metacarpals/metatarsals angling steeply (~65–75° from ground) onto toe pads. | Straight column legs ("table-leg cat") or plantigrade flat heels touching the floor. |
| **Floating Scapulae** | Clavicles are tiny vestigial free-floating bones embedded in muscle; scapulae glide freely dorsally and cranially over the upper ribcage. | Explicit `scapula_L/R` bones whose dorsal crest subtly **rises above the thoracic topline** during weight-bearing forelimb stance and crouch-stalk. | Smooth motionless shoulder cylinder during walking/stalking. |
| **Head, Skull & Muzzle** | Skull length ~**8.5–9.5 cm** (~1 : 5.2 of head-body length); rounded-wedge cranium; **short rostrum/muzzle** (~25–30% of skull length), distinct whisker-pad ("peanut") contour, subtle concave nasal bridge stop. | Parametric cranial dome + prominent zygomatic cheek width + short wedge muzzle + distinct triangular damp **nose leather (rhinarium)** with philtrum cleft. | Elongated fox/dog snout or flat human-like face ("Cats 2019" uncanny valley). |
| **Eyes & Optical Geometry** | Large forward-facing globes (**~20–22 mm diameter**, ~115–120° binocular overlap); steep glossy corneal dome (`IOR 1.38`); **vertical elliptical slit pupil** (expands from <1 mm bright slit to ~13 mm round dark saucer); nictitating membrane at medial canthus. | Dedicated `Cat_Eyes` sub-mesh: recessed concave fibrous iris + refractive corneal outer dome + thin glossy lower-eyelid tear meniscus strip. | Flat painted iris on skull; circular human pupil in bright sunlight; dead dry eyes without catchlights. |
| **Ears & Henry's Pocket** | Upright triangular pinnae (**~5.0–6.0 cm tall**, ~4.5 cm base width), angled ~15–20° outward in relaxed alert; thin translucent cartilage (~1.5–2.5 mm); distinct **Henry's pocket** (*cutaneous marginal pouch*) fold on the lower posterior-lateral rim. | Thin double-sided pinna shell (thickness map baked for warm pink backlit SSS) + explicit geometric **Henry's pocket** notch/fold + inner-ear furnishing tuft cards. | Thick solid clay triangles; floppy/rounded mouse ears; missing posterior ear notch. |
| **Whiskers (Vibrissae)** | **40–50 total vibrissae**: **12 mystacial whiskers per side in 4 distinct rows** (shorter anteriorly, ~5–10 cm posteriorly ≈ body width), plus **3–5 superciliary (brow)** per side, 2–3 genal (cheek), and subtle carpal (wrist) vibrissae. | Tapered alpha-tested/smooth cards rooted cleanly in 4 anatomical rows on `whisker_pad_L/R` + brow + cheeks (driven by `whisker_spread [-1..+1]` from `cat-core`). | Random radial hedgehog bristles, thick wire rods, or zero whiskers. |
| **Paws, Digits & Claws** | **18 digits total:** **5 on each forepaw** (4 weight-bearing + medial elevated **dewclaw**), **4 on each hindpaw** (no hind dewclaw). Protractile claws fully sheathed in relaxed walk/rest; plump metacarpal/metatarsal + digital pads ("toe beans"). | Distinct sculpted toe separations (able to splay during kneading), clean central + 4 digital pad islands on plantar underside, retractable claw meshes hidden inside toe sheaths. | Smooth featureless stumps, wrong toe count (5 hind toes), or permanently exposed dog-like claws. |
| **Tail & Primordial Pouch** | Tail length **25–38 cm** (~0.65–0.85× head-body length, ~1:1 torso length; 19–23 caudal vertebrae), smooth cylindrical taper (~2.8 cm base → ~1.2 cm rounded tip). Subtle loose ventral **primordial pouch** anterior to hind legs. | 9-joint smooth-tapered tail (`tail_01..09`) + subtle ventral belly drape driven by `primordial_pouch` secondary spring during trot/walk. | Short rat tail, stiff cone, or unnaturally taut greyhound tuck without soft ventral drape. |

### 4.2 Automated Vision-Model Critique Loop Architecture

This closed-loop system exploits the user's access to a **strong frontier vision-capable AI model** so that code and AI agents can *see*, measure, and fix visual and anatomical defects automatically without requiring the creator to know feline anatomy or open Blender manually:

```mermaid
flowchart TD
    A["1. Parametric Cat Spec (cat_dna.json)<br/>Proportions, Eye/Ear Params, Comb Flow, Morphs"] --> B["2. Headless Asset Build<br/>Blender bpy Builder + AI Sculpt Shrinkwrap +<br/>UniRig Stage 2 Weighting + Texture Baking"]
    B --> C["3. Standardized QC Capture (--capture-qc-sheet)<br/>Headless Blender Cycles/EEVEE & Native Windows Engine<br/>Renders 8-Panel 4K 3840x2160 Diagnostic Sheet"]
    C --> D["4. Vision-Capable AI Critique Oracle<br/>Evaluates 8-Panel Sheet Against DSH Anatomy Table<br/>Outputs Strict JSON Scores + Defect Patches"]
    D --> E{"5. Automated Quality Gate<br/>All 8 Rubric Scores >= 8.5/10<br/>& 0 Critical Uncanny Flags?"}
    E -- "No (Iter 1..N)" --> F["6. Automated Patch Translator<br/>Updates cat_dna.json / Blend Weights / Shader Params<br/>(or Regenerates AI Sculpt Seed)"]
    F --> B
    E -- "Yes (PASS)" --> G["7. Production Export<br/>gltfpack (Meshopt) + ktx create (BC7/UASTC KTX2)<br/>Shipped to Windows App Repo"]
```

#### Standardized 8-Panel Diagnostic QC Contact Sheet (`3840 × 2160` 4K, 4×2 Grid of `960 × 1080` Panels)

Shared identically between headless Blender creation validation and the real Windows engine's `--capture-qc-sheet` mode (`05-windows-packaging-github-updates-and-toolchain.md`):

| Panel | Camera & Lighting Setup | What the Vision Model Audits |
| :---: | :--- | :--- |
| **P1** | **Full Side Profile** (85mm ortho-like lateral view, neutral stance mid-stride, 10 cm metric grid, neutral daylight `5500 K`) | `HLL/FLL ≈ 1.38`, ~135° elbow/knee/hock flex, head-to-body ~1:5.2, dorsal topline, primordial pouch, tail taper & length. |
| **P2** | **Front Portrait** (85mm eye-level alert sit, soft window key light + warm bounce, symmetry check) | Skull wedge vs. dog snout, binocular eye spacing, ear base width & 15–20° angle, **Henry's pocket**, 4-row whiskers, bilateral symmetry, clean muzzle-to-fur blend. |
| **P3** | **Macro Eye — Bright Sunbeam** (`120mm` macro, `ambient_lux = 1.0`, calm valence) | Vertical thin slit pupil, crisp corneal dome catchlight & refraction parallax, damp nose-leather micro-roughness, wet lower-lid tear meniscus, zero eyelid fur clipping. |
| **P4** | **Macro Eye — Cozy Dim Night** (`120mm` macro, `ambient_lux = 0.08`, curious/aroused + warm lamp off-axis) | Wide round dilated pupil, warm lamp corneal reflection, subtle emerald-gold *tapetum lucidum* retroreflection, living depth (never lifeless glass marbles). |
| **P5** | **Curled Sleep Stress Test** (45° elevated tight framing + sharp grazing rim light, tight "croissant" donut sleep) | **#1 Deformation & Fur Killer:** spine curvature smoothness (zero pinching), fur-shell MSAA A2C depth-sorting (zero back-limb bleed-through or onion-ring stepping!), seamless tail wrap, closed-eyelid seam integrity. |
| **P6** | **Paw & Floor Contact Close-Up** (ultra-low floor-level macro across rug edge & hardwood) | Digitigrade paw elevation, distinct 4+1 front / 4 hind toe silhouettes, soft analytical contact shadow under pads (zero hovering/floor-clipping), matte-velvet toe-bean roughness. |
| **P7** | **Eating Crouch & Dynamic Walk/Scapula Articulation** (3/4 low angle at shallow bowls + dynamic midstance/stretch check) | Natural low crouch neck reach (zero robotic kink), visible dorsal **floating scapula** rise, jaw/3-joint tongue clearance, axilla/groin skinning stretch (zero weight bleed), whisker-to-bowl clearance. |
| **P8** | **Backlit Ear SSS & Petting Fur Deflection** (3/4 rear-side view with warm backlit sunbeam + simulated flank petting stroke) | Subtle warm rose-pink subsurface translucency (SSS) through thin ear pinna & **Henry's pocket** (never neon wax), clean tangent comb-map flow, smooth cursor-stroke fur parting & deflection. |

#### Structured Vision-Critique JSON Output Contract

To keep iterations deterministic and machine-actionable (no vague "make it cuter" feedback), the vision oracle always responds with a strict JSON report:

```json
{
  "iteration": 3,
  "pass_gate": false,
  "scores": {
    "silhouette_proportions": 8.8,
    "head_muzzle_ears": 7.4,
    "eyes_optical_realism": 9.1,
    "paws_digitigrade_contact": 8.6,
    "fur_shells_and_rim_light": 8.2,
    "deformation_curled_donut": 7.9,
    "deformation_crouch_walk_scapula": 8.7,
    "uncanny_valley_absence": 8.0
  },
  "defects": [
    {
      "panel": "P8",
      "region": "ear_pinna_lateral",
      "severity": "major",
      "observation": "Ear pinna appears too thick at outer margin and lacks distinct Henry's pocket indentation under backlit SSS.",
      "target_param": "cat_dna.ear.pinna_thickness_mm",
      "suggested_action": "reduce from 3.4 to 2.0 and deepen henrys_pocket_depth from 0.15 to 0.42"
    },
    {
      "panel": "P5",
      "region": "lumbar_spine_curl",
      "severity": "moderate",
      "observation": "Slight fur-shell slicing visible along outer lumbar curve at grazing angle in curled sleep.",
      "target_param": "fur_shader.shell_comb_tangent_bias",
      "suggested_action": "increase comb tangent grazing droop by +0.18 and bump close-up shell count from 16 to 24"
    }
  ]
}
```

**Exit Gate Criteria:** Production export unlocks automatically only when **every dimension ≥ 8.5/10**, `uncanny_valley_absence ≥ 8.5`, and **`critical` defect count == 0** across two consecutive 4K renders (Blender Cycles reference + real Windows DX12/Vulkan engine capture).

---

## 5. Open-Licensed / CC0 Foundations vs. Pure AI Generation (Honest Feasibility Verdict)

### 5.1 Honest Audit of Free / CC0 / Open-Licensed Quadruped Foundations (Late 2026)

| Source / Foundation | What It Actually Provides | License & Commercial Reality | Honest Usability Verdict |
| :--- | :--- | :--- | :--- |
| **SMAL / SMALR / BITE**<br>`smal.is.tue.mpg.de` | Statistical 3,889-vertex 35-joint quadruped shape space covering Felidae (big cats + domestic cat prior). | **Max Planck Non-Commercial Scientific Research License.** Explicitly bans commercial products, commercial artefact production, and redistribution. | **Disqualified for any commercially distributed or cleanly open-sourced app.** Only usable as academic reference math. |
| **Sketchfab / BlendSwap / OpenGameArt (CC0 / CC-BY)** | Scattered community cat models; Poly Haven has zero rigged realistic animals. | Mixed (`CC0`, `CC-BY`, many `CC-BY-NC` or unverified re-uploads). | **Not reliable as a turnkey hero base.** Virtually no verified CC0 cat combines realistic DSH anatomy, clean animation quad loops, open mouth + 3-joint tongue, dual-layer eyes, and separated toes. |
| **Objaverse-XL / Rig-XL / Articulation-XL2.0** | Massive ML training corpora of rigged 3D meshes. | Mixed per-UID upstream licenses (many `CC-BY-NC` / `ND` / unknown provenance). | **Never extract a raw mesh into the shipped game.** Safe only indirectly via MIT-licensed model weights trained on them (`TripoSG`, `SkinTokens`, `UniRig`). |
| **Blender Built-In `Rigify` (`Animals > Cat`)** | Production-grade feline metarig & IK/FK control-rig generator built straight into Blender 5.2 LTS / 4.5 LTS. | **GPL-3.0 tool; generated rigs, meshes, and animations belong 100% to the creator with zero GPL contagion.** | **100% Commercially Clean & Essential** for offline control-rig generation and motion retargeting. |
| **Parametric Blender `bpy` Feline Master (Owned in Repo)** | Modular Python generator building clean 4-sub-mesh quad topology (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`) + 64 deform joints + 14 facial morphs. | **100% First-Party Authored Code (MIT/Proprietary — zero upstream IP taint!).** | **The Only Foundation Guaranteed Clean, Animatable, and Vision-Loop-Tunable!** |

### 5.2 Three Concrete End-to-End Creation Workflows Compared

| Criterion | Path 1: Pure Local AI<br>*(AI 3D Gen → Auto-Retopo → Auto-Rig → Video Lift)* | Path 2: Parametric Base + AI Textures<br>*(SMAL / Procedural Base → AI Texture Paint → Template Rig → Video/Proc Motion)* | **Path 3 (RECOMMENDED): Hybrid Sculpt-Guided Master**<br>*(AI Ref + AI 3D Sculpt Oracle → Modular Procedural 4-Sub-Mesh Quad Master Shrinkwrap + Bake → 64-Joint Template + `UniRig` Stage 2 Skinning → Video/Proc Motion + 4K Vision Critique Loop)* |
| :--- | :--- | :--- | :--- |
| **Anatomical & Silhouette Realism** | High in static room view; **breaks down** in close-ups (fused toes, flat eyes, sealed mouth, thick wedge ears). | Accurate proportions, but pure procedural base without high-res sculpt guidance can read slightly "smooth/CG" around cheek/ribcage/musculature. | **Highest achievable without a human sculptor (~85–92% AAA ceiling).** Captures organic AI sculpt curvature *while enforcing* exact veterinary proportions, real optical eyes, Henry's pocket, separated toes, and open mouth/tongue. |
| **Animation & Deformation Quality** | **Poor** — non-animation triangle soup pinches in curled sleep; generic ~35-joint AI skeleton lacks floating scapulae, eyes, tongue, toes. | **High** — clean quad loops + canonical 64-deform-joint skeleton + deterministic facial/eye/paw sub-meshes. | **Highest** — identical clean quad loops & 64-deform-joint + 14-morph rig, upgraded with **`UniRig` Stage 2 neural skinning + Blender Heat/Voxel + analytic weights** (plus Phase-0 `SkinTokens` test) and vision-verified stress-pose passes (`P5` donut curl, `P7` crouch/walk/scapula). |
| **Fur Shader & Small Asset Budget Fit (`04`)** | **Poor** — baked static fur textures fight real-time micro-shells; bloats download if shipping per-coat 4K textures. | **Excellent** — clean UVs support procedural ~200 KB Coat Genome + baked tangent comb/length maps. | **Excellent** — isolates `Cat_FaceMorph` from `Cat_BodyFur` shells and automatically bakes **2K tangent-comb, normal, AO, 512² BC4 ear-SSS thickness, and 1K Coat Genome mask** into <4 MB BC7/UASTC KTX2; zero bloated per-breed textures. |
| **Commercial License Hygiene** | **Risky** unless strictly using `Hi3DGen` + `BvhMesh` + `UniRig` + `SLEAP/Anipose` (avoiding Hunyuan/PhysFauna/RMBG-1.4). | **Blocked if SMAL**; clean if pure procedural Blender base. | **100% Commercially Clean** when using `FLUX.1-schnell` (`Apache-2.0`) + `Hi3DGen` (`MIT`) + Blender `bpy` (`GPL` tool, clean outputs) + `UniRig` (`MIT`) + `SLEAP/Anipose` (`BSD`). |
| **Iteration Speed & Automation** | Fastest first draft (~30 min), but **dead-ends** when fixing uncanny defects (cannot parametrically adjust ear pocket or eye refraction). | Fast code-driven iteration, moderate effort to dial in organic musculature. | **Best long-term velocity:** 1–2 weeks to build the headless Blender + AI + Vision-Critique pipeline, then **automated 10-minute rebuild loops** to polish every millimeter! |

### 5.3 Concrete Recommendation & Honest Realism Ceiling

**Adopt Path 3 (Hybrid Sculpt-Guided Modular Master + Vision-Model Critique Loop).**

How Path 3 works end-to-end without a human 3D sculptor:
1. **Reference Blueprint Generation (`FLUX.1-schnell`, `Apache-2.0`):** Generate matched orthographic side, front, and 3/4 reference sheets of a healthy neutral-standing Domestic Shorthair cat (plus close-ups of eyes, nose, ears, paws). Verify silhouette proportions against Section 4.1 via the Vision Model before entering 3D.
2. **High-Res Organic Sculpt Oracle (`Stable-X/Hi3DGen`, `MIT` — or `TRELLIS.2-4B` on 24 GB GPUs):** Feed the clean neutral-stance reference image (segmented with `MIT`-licensed `ZhengPeng7/BiRefNet`) to generate a ~500k–850k face organic feline sculpt mesh. This automatically captures subtle real-cat soft-tissue volume (zygomatic cheeks, ribcage taper, shoulder-blade contour, muscular hindquarters) that pure math primitives struggle to nail.
3. **Modular Procedural Quad Master (`scripts/build_cat_master.py` in Headless Blender 5.2 LTS / 4.5 LTS):**
   - Constructs a clean **~21k tri total quad-dominant hero cage** split into the exact **4 sub-meshes** required by `04-windows-rust-engine-and-graphics.md` (ensuring the 14 facial morph targets never deform the 12–32 body fur shells!):
     - `Cat_BodyFur` (~14,000 tris, 0–1 breathing morph): torso, neck, limbs, tail, outer ear pinnae with **Henry's pocket**, and separated 4+1 front / 4 hind toes with plantar paw pads; receives full 12–32 fur shells / Tier-2 compute strands.
     - `Cat_FaceMorph` (~3,500 tris, **14 facial morph targets** + inner mouth cavity & 3-joint articulated tongue): concentric quad loops around eyelids, lips, muzzle/whisker pads, and nose leather; 0–4 short micro-shells on nose bridge only, masked strictly to `0.0` over eyelids, lips, nose leather, and inner mouth/tongue.
     - `Cat_Eyes` (~1,200 tris): dual-layer concave iris + IOR 1.38 corneal dome + wet lower tear meniscus + nictitating membrane.
     - `Cat_AccentCards` (~2,500 tris): 24 mystacial whiskers (4 rows/side), 6 brow & 4 cheek vibrissae, inner-ear tufts, cheek ruffs, tail-tip fluff.
   - **Controlled Shrinkwrap Conformance:** Headless Blender aligns the AI sculpt oracle to canonical coordinates, runs a masked surface `Shrinkwrap` + `Corrective Smooth` projection **only** onto the torso/limbs/skull macro-envelope (clamped by Section 4.1 anatomical bounds and **protecting** the precision-authored eye sockets, eyelids, ear pockets, paw toes, and mouth cavity!).
4. **Automated Texture & Groom-Map Baking (Headless Blender Cycles):**
   - Generates procedural hair-groom guide curves combed anatomically along the feline flow field (radiating from nose bridge, sweeping down cheeks/flanks/limbs/tail).
   - Bakes GPU-native KTX2 maps directly from the high-res sculpt + groom guides: **2K Tangent-Space Normal**, **2K Fur Comb Direction + Length + Clump**, **1K Ambient Occlusion**, **512² BC4 Ear/Skin SSS Thickness**, and the **1K 4-channel BC7 Coat Genome Anatomical Mask** (~200 KB — white-spotting gradient, Siamese temperature points, dorsal countershading, nose/toe-bean pigment — replacing 100+ MB of breed texture packs!).
5. **Canonical 64-Deform-Joint Rig + Safe Hybrid Neural/Analytic Skinning (`UniRig` Stage 2 + Blender Heat/Voxel):**
   - Snaps the canonical **64-deform-joint** skeleton (`Rigify` cat-derived deform hierarchy) to exact anatomical vertices; welds mesh vertices (`Merge by Distance`).
   - Runs **`UniRig` Stage 2 (`generate_skin.sh`, MIT)** blended with Blender Geodesic/Heat smoothing to predict organic skin weights for spine, limbs, neck, and tail; overwrites eyes, eyelids, jaw, tongue, ears, whiskers, floating scapulae falloffs, and toes with exact analytical vertex-group weights. *(Evaluates `SkinTokens --use_skeleton` as an optional Phase-0 upgrade only if verified immune to the `SkinTokens#12` custom-skeleton scrambling bug on our 64-joint cat rig.)*
6. **Automated Motion Library + 4K Vision-Model Critique Loop:**
   - Lifts locomotion clips via **2-cam `SLEAP` + `Anipose`** (commercial-clean) or **`PhysFauna`** (R&D prototyping), synthesizes rest/eat/lap/groom clips parametrically, and runs **3–6 automated 4K 8-panel Vision-Model Critique cycles** until every score passes ≥ 8.5/10.
   - Compresses final assets with `gltfpack` (Meshopt) + `ktx create` (BC7/UASTC KTX2) → ships a **~6–12 MB total cat asset pack** into the native Windows Rust app!

> **Honest Realism Ceiling Note:** Path 3 realistically achieves **~85–92% of hand-sculpted AAA creature realism** at desktop viewing and close-up petting distances — far beyond stylized pets and completely avoiding the "AI wax figurine" uncanny valley. The remaining ~8–15% polish (e.g., ultra-subtle eyelid-fold crease dynamics or lip-corner curl during wide yawns) can be progressively refined in Phase 2/3 by iterating morph targets through the exact same Vision-Model Critique Loop — still with zero paid artists.

---

## 6. Plain-English "Creation Bill of Materials" (What to Download)

To avoid any confusion between **what players download** and **what is needed once on the creation machine to build the cat**, keep these two environments strictly separate:

### Box A — What End Users Download to Run the Windows App (Shipped Product)

- **ZERO AI models. ZERO Python. ZERO Blender. ZERO CUDA.**
- Just **one lightweight Windows installer (`Setup.exe`, ~65–110 MB total)** downloaded from GitHub Releases (detailed in `05-windows-packaging-github-updates-and-toolchain.md`). Inside that tiny package sits the compiled Godot 4.8 + Rust (`gdext`) executable plus the pre-baked, compressed cat model (~6–12 MB `.glb` + `.ktx2` + `.opus` foley audio).

### Box B — Offline Asset Creation "Factory" (What to Download to Build the Cat Model)

Everything below is **100% free & open-source** and runs **only during offline asset creation** (and can be deleted once the cat `.glb` + `.ktx2` files are built, or run on a rented cloud GPU pod for ~2–4 hours total — roughly **USD 2–5 one-time cost** — if your local Windows PC does not have an NVIDIA 16–24 GB GPU).

#### 1. Core Required Creation Tools (~20–28 GB Disk Total for Commercially Clean Pipeline)

| Tool / Model Weights | Plain-English Role | License & Commercial Status | Download / Disk Size | GPU VRAM (Min / Rec) | Official Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Blender 5.2 LTS** *(Jul 2026) or **4.5 LTS** (Windows x64)* | Headless 3D engine: builds our modular 4-sub-mesh cat quad cage, runs shrinkwrap conformance, bakes fur-comb/normal/AO/SSS maps, generates Rigify control rigs, runs Heat/Voxel weight baseline, retargets animations, renders QC sheets. | **GPL-3.0** *(All created models/textures/anims are 100% yours commercially)* | ~350 MB download (~1.0 GB installed) | CPU / any GPU (4 GB+ speeds Cycles/EEVEE QC) | `https://www.blender.org/download/` |
| **Python 3.11 + `uv` + PyTorch (CUDA 12.4/12.8)** | Offline AI inference runtime **strictly for the creation factory** (never enters the shipped Rust Windows app). | **PSF / MIT / BSD** | ~4–6 GB virtual env | NVIDIA CUDA GPU (RTX 3060+ / 4060+ / 4090 / 5090) | `https://pytorch.org/` & `https://github.com/astral-sh/uv` |
| **Hi3DGen (`Stable3DGen`) + `BiRefNet`** *(Primary Clean Sculpt Oracle)* | Turns clean cat reference photos into an ultra-sharp ~850k-face 3D clay sculpt oracle for organic musculature shrinkwrapping. | **100% Clean MIT** *(explicitly stripped `kaolin`/`nvdiffrast`/`flexicube`)* | ~5.4 GB weights (~15 GB w/ env) | ~16–17 GB VRAM peak *(use `TripoSG` below if on 8–12 GB)* | `https://github.com/Stable-X/Hi3DGen` |
| *Alternative (8–12 GB GPUs):* **TripoSG** *(w/ `BiRefNet`, `use_flash_decoder=False`)* | Lightweight MIT-licensed 3D shape generator for consumer 8–12 GB NVIDIA cards. | **MIT** *(swap out NC `RMBG-1.4` for MIT `BiRefNet`)* | ~7.95 GB weights | **≥8 GB VRAM** | `https://github.com/VAST-AI-Research/TripoSG` |
| *Alternative (24 GB+ GPUs, PBR Props):* **TRELLIS.2-4B** | Native O-Voxel image-to-3D + shape-conditioned 4K PBR texturing; best for room props & rich texture baking. | **MIT** *(audit `nvdiffrast`/`nvdiffrec` deps before commercial use)* | ~8 GB weights (~18 GB w/ deps) | 24 GB native (12–16 GB w/ offload) | `https://github.com/microsoft/TRELLIS.2` |
| **UniRig Stage 2** *(Primary Safe Custom-Skeleton Skinner)* | Projects organic neural skinning weights directly onto our edited 64-deform-joint feline FBX skeleton (`generate_skin.sh`); pairs with Blender Heat/Voxel + analytic overrides. | **MIT** | ~5.5 GB (`1.4` skel + `4.1` skin) | **≥8 GB VRAM** | `https://github.com/VAST-AI-Research/UniRig` |
| *Optional Phase-0 Test:* **SkinTokens (`TokenRig`)** | Successor to UniRig (`--use_skeleton --use_transfer`); **gated on Phase-0 validation** due to `SkinTokens#12` custom-rig weight-scrambling caveat. | **MIT** | **~1.6 GB weights** | **≥14 GB VRAM** | `https://github.com/VAST-AI-Research/SkinTokens` |
| **`gltfpack` (`meshoptimizer`) + `ktx create` (`KTX-Software`)** | Compresses final hero `.glb` (vertices, morphs, animations) and encodes PBR/fur/genome textures to GPU-native BC7/UASTC `.ktx2`. | **MIT** / **Apache-2.0** | <50 MB CLI binaries | CPU only | `https://github.com/zeux/meshoptimizer` & `https://github.com/KhronosGroup/KTX-Software` |

#### 2. Optional Creation Modules (2D Reference Sheets, Props, Motion Capture & Vision Critique)

| Tool / Model Weights | Plain-English Role | License & Commercial Status | Download / Disk Size | GPU VRAM | Official Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FLUX.1-schnell** *(FP8 or NF4)* *(or SDXL 1.0)* | Generates consistent multi-view Domestic Shorthair orthographic turnaround reference sheets offline. *(Avoid `FLUX.1-dev` for commercial use.)* | **Apache-2.0** (`FLUX.1-schnell`) / `Open RAIL++-M` (`SDXL`) | ~6–12 GB (FP8/NF4) or ~6.5 GB (SDXL) | 8–16 GB VRAM | `https://huggingface.co/black-forest-labs/FLUX.1-schnell` |
| **BvhMesh** *(or `Instant Meshes`)* | Clean manifold auto-retopology for static room props (bowls, water fountain, lamp, cat tree, cushion). | **MIT** (`BvhMesh`) / **BSD-3** (`Instant Meshes`) | ~3–5 GB (`BvhMesh`) / <20 MB (`Instant Meshes`) | 12–16 GB (`BvhMesh`) / CPU | `https://github.com/sig-pku/BvhMesh` |
| **SLEAP + Anipose** *(Commercially Clean Cat Mocap)* | Extracts sub-centimeter 3D cat locomotion trajectories from 2 synchronized smartphone videos + printed ChArUco board. | **BSD-3** (`SLEAP`) + **BSD-2** (`Anipose`) — **100% Commercial-Clean** | ~2–3 GB env + models | 6–8 GB VRAM | `https://github.com/talmolab/sleap` & `https://github.com/lambdaloop/anipose` |
| **PhysFauna** *(R&D / Non-Commercial Single-Video Motion Only!)* | Extracts world-grounded 3D quadruped locomotion + paw contacts from any single YouTube/phone cat video in 3.1 ms/clip. | Code: **MIT**; Pretrained Weights/Dataset: **CC BY-NC-SA 4.0 (Non-Commercial!)** | **57 MB** (+ ~1.2 GB `ViTPose-H`) | 6–8 GB VRAM | `https://github.com/yoharol/PhysFauna` |
| **Strong Vision-Capable AI Model** *(User-Provided Critique Oracle)* | Reviews the 4K 8-panel QC contact sheets against our Section 4.1 Domestic Shorthair rubric and emits structured JSON defect patches. | User's chosen frontier VLM API or local VLM (e.g., Qwen3-VL) | 0 MB local if cloud API | N/A (API) | Plugged into QC critique harness (`05`) |

#### 3. Practical Hardware Tier Guide (What If Your Windows PC Doesn't Have a Big GPU?)

| Creator Machine Hardware | Recommended Factory Configuration | Expected Creation Time (Full Hero Cat) |
| :--- | :--- | :--- |
| **RTX 3090 / 4090 / 5090 (24–32 GB VRAM, 64 GB RAM)** | Run the entire stack locally (`FLUX.1-schnell` + `Hi3DGen` / `TRELLIS.2-4B` + `UniRig` Stage 2 + optional `SkinTokens` Phase-0 check + Blender 5.2 LTS + `SLEAP/Anipose`) with zero offloading. | ~1–2 min per sculpt/skin iteration; full vision-critique loop runs comfortably on desktop. |
| **RTX 4070 Ti / 4080 / 5070 Ti (12–16 GB VRAM, 32 GB RAM)** | Run `Hi3DGen` (or `TripoSG`) + `UniRig` Stage 2 locally; use FP8/NF4 `FLUX.1-schnell`. | ~2–4 min per iteration; fully self-contained on one Windows desktop. |
| **RTX 3060 / 4060 Laptop (8 GB VRAM, 16–32 GB RAM)** | Run `TripoSG` (`MIT`, 8 GB) + `UniRig` Stage 2 (`MIT`, 8 GB) + Blender 5.2 LTS + `SLEAP/Anipose` locally — **or** offload just the high-res `Hi3DGen` sculpt pass to a cloud GPU. | ~3–6 min locally; zero cost. |
| **No NVIDIA GPU (AMD / Intel iGPU Laptop Only)** | Keep **Blender 5.2 LTS / 4.5 LTS + `gltfpack` + `ktx create` + Rust** local; rent a single **RTX 4090 / L40S cloud pod (~USD 0.40–0.80/hr)** for **2–4 hours total** to run `Hi3DGen` + `UniRig` Stage 2 + motion lifting → download the resulting `.glb` + `.ktx2` files (~10 MB) back to your repo! | **<USD 5 total one-time compute**, zero permanent multi-GB AI downloads on your Windows PC! |

---

## 7. Cross-File Handoff Contracts (Alignment with Research Docs `02`–`05`)

To keep the entire research library and subsequent Phase-1 implementation tightly synchronized, this pipeline guarantees the following exact asset & interface contracts:

| Downstream Dossier | Contract Delivered by This Pipeline (`01`) |
| :--- | :--- |
| **`02-feline-ethology-and-behavior-bible.md`** | Visual/anatomical fidelity for every ethological signal: 4-row mystacial whisker flare (`whisker_spread`), vertical slit-to-round pupil geometry, 180° independent dual-ear swivel + airplane flatten, **Henry's pocket** pinna fold, 3-joint tongue for Reis et al. J-scoop water lapping, separated toes for kneading, and primordial belly pouch. |
| **`03-cat-ai-brain-and-motion-architecture.md`** | Fixed **64 deform joints** (`root`, `pelvis`, `spine_01..04`, `neck_01..03`, `head`, `scapula_L/R`, 4×7 digitigrade leg/paw chains, `tail_01..09`, `ear_base/tip_L/R`, `eye_L/R`, `jaw`, `tongue_01..03`, `whisker_pad_L/R`, `nose_tip`, `ribcage_breath`, `primordial_pouch`) + **14 named facial morph targets** + ~30 loop-cleaned, root-motion-separated Meshopt `.glb` clips + matching bone-parented analytical petting capsule definitions. |
| **`04-windows-rust-engine-and-graphics.md`** | Clean **4-sub-mesh glTF 2.0 hero structure** (`Cat_BodyFur` ~14k tris / 0–1 breathing morph, `Cat_FaceMorph` ~3.5k tris / 14 facial morph targets + inner mouth & 3-joint tongue isolated from body fur shells, `Cat_Eyes` ~1.2k tris, `Cat_AccentCards` ~2.5k tris) + GPU-native **BC7 / UASTC / BC4 KTX2 texture pack** (2K Normal, 2K Comb/Length/Clump, 1K AO, 512² BC4 Ear-SSS-Thickness, **1K 4-channel BC7 Coat Genome Anatomical Mask** ~200 KB) — total cat asset payload **~6–12 MB**. |
| **`05-windows-packaging-github-updates-and-toolchain.md`** | Shared **4K (`3840×2160`, 4×2 of `960×1080`) 8-Panel QC Contact Sheet layout** (`P1`–`P8`) and JSON Vision-Critique rubric for `--capture-qc-sheet` automated visual verification, plus strict separation between the **~20–28 GB offline creation factory** and the **~65–110 MB zero-Python shipped Windows app**. |

---

## 8. Concrete Offline Execution Blueprint & Automated Asset Validation Gates

The commands below show how the **Path 3 creation factory** runs headlessly end-to-end on Windows/Linux (or a temporary cloud GPU pod), using the exact verified CLI interfaces from each upstream repository.

### 8.1 Step-by-Step Headless Creation Commands

```bash
# 1. Generate high-res feline sculpt oracle (100% commercially clean MIT stack)
#    Option A (16-24 GB VRAM): Stable-X Hi3DGen (normal-bridged clay sculpt)
#    Option B (8-12 GB VRAM): VAST-AI TripoSG (pre-masked RGBA via MIT BiRefNet, no FlashVDM)
python -m scripts.inference_triposg \
  --image-input refs/dsh_side_ortho_rgba.png \
  --output-path build/cat_sculpt_oracle.glb

# 2. Build modular 4-sub-mesh quad master (Cat_BodyFur, Cat_FaceMorph, Cat_Eyes, Cat_AccentCards),
#    shrinkwrap to sculpt oracle, fit canonical 64-deform-joint skeleton + 14 facial morphs,
#    bake 2K Normal / Comb / AO / 512px BC4 SSS / 1K Coat Genome maps, and export welded pre-skin FBX/GLB
blender -b --factory-startup -P factory/build_cat_master.py -- \
  --dna factory/cat_dna.json \
  --sculpt-oracle build/cat_sculpt_oracle.glb \
  --out-unskinned build/cat_with_skeleton.fbx \
  --out-maps build/maps/

# 3. Project organic neural skinning weights onto our exact 64-deform-joint custom feline skeleton
#    Primary Safe Path (8 GB+ VRAM — MIT): UniRig Stage 2 (explicitly designed for edited custom skeletons)
bash launch/inference/generate_skin.sh \
  --input build/cat_with_skeleton.fbx \
  --output build/cat_skin.fbx
bash launch/inference/merge.sh \
  --source build/cat_skin.fbx \
  --target build/cat_with_skeleton.glb \
  --output build/cat_neural_skinned.glb

#    Optional Phase-0 Experiment ONLY (14 GB+ VRAM — MIT; gate on SkinTokens#12 custom-rig check!):
#    python demo.py --input build/cat_with_skeleton.glb --output build/cat_neural_skinned.glb --use_skeleton --use_transfer

# 4. Blend Blender Heat/Voxel smoothing + lock deterministic analytic eye/face/tongue/ear/scapula/toe weights
#    + retarget motion clips + render standardized 4K (3840x2160) 8-panel QC sheet for Vision-Model Critique
blender -b --factory-startup -P factory/finalize_and_qc.py -- \
  --in-skinned build/cat_neural_skinned.glb \
  --mocap-dir build/mocap_3d/ \
  --out-raw-glb build/cat_hero_raw.glb \
  --out-qc-sheet build/qc_sheet_iter01.png

# 5. (After Vision-Model Critique Gate PASS >= 8.5/10 across all 8 dimensions)
#    Compress GPU-native BC7/UASTC KTX2 textures (modern `ktx create`; legacy `toktx` deprecated in 4.4.2)
#    + Meshopt GLB for the shipped Windows app
ktx create --format R8G8B8A8_UNORM --encode uastc --uastc-quality 2 --zstd 18 --generate-mipmap \
  build/maps/cat_normal_comb.png dist/assets/cat_normal_comb.ktx2
ktx create --format R8G8B8A8_UNORM --encode uastc --uastc-quality 2 --zstd 18 --generate-mipmap \
  build/maps/cat_coat_genome.png dist/assets/cat_coat_genome.ktx2

gltfpack -i build/cat_hero_raw.glb -o dist/assets/cat_hero.glb -cc -kn -km -ke
```

### 8.2 Automated CI / Factory Asset Validation Invariants (Fail-Fast Before Vision Critique)

Every build emitted by `factory/finalize_and_qc.py` must pass these programmatic assertions before even spending a Vision-Model critique call:

| Validation Check | Hard Acceptance Threshold | Failure Mode Prevented |
| :--- | :--- | :--- |
| **Vertex Welding & Manifoldness** | `connected_components(Cat_BodyFur) == 1`; `non_manifold_edges == 0` | Prevents Bone Heat / `UniRig` tearing and fur-shell normal spikes. |
| **Triangle & Morph Isolation Budget** | `Cat_BodyFur ≤ 15,000` tris (≤1 breathing morph; **0 facial morphs**); `Cat_FaceMorph ≤ 4,000` tris (14 morphs); total hero mesh `≤ 22,000` tris | Guarantees <2.5 ms GPU fur budget on integrated Windows laptop GPUs (`04`) and zero eyelid/fur-shell morph bleed. |
| **Canonical Joint Contract** | Exact match on all **64 required deform bone names** + **14 facial morph target names** + bilateral L/R symmetry `< 0.5 mm` | Prevents silent runtime IK/gaze/spring failures in Rust `cat-core` (`03`). |
| **Skin Weight Hygiene** | Every vertex weight row sum `∈ [0.999, 1.001]`; max 4 influences/vertex; `0.0` cross-bleed between `Cat_Eyes` / tongue / eyelids and torso bones | Prevents floating eyeballs, exploding vertices, `SkinTokens#12`-style scrambling, and GPU 4-bone truncation. |
| **Anatomical Ratio Guardrails** | `HLL / FLL ∈ [1.30, 1.46]`; shoulder height `∈ [0.20, 0.25] m`; elbow/stifle/hock rest angles `∈ [125°, 145°]` | Stops proportion drift across shrinkwrap or DNA-tuning iterations. |
| **Payload Size Budget** | `cat_hero.glb` (w/ ~30 clips) `≤ 5 MB`; entire cat KTX2 texture pack `≤ 7 MB` (total cat payload `≤ 12 MB`) | Keeps total shipped Windows app comfortably inside the lightweight `65–110 MB` target (`05`). |

---

## 9. Primary Verified Technical References (2024–2026)

- **3D Generation & Retopology:**
  - Xiang et al. (Dec 2025), *Native and Compact Structured Latents for 3D Generation (TRELLIS.2)* — `arXiv:2512.14692`, `https://github.com/microsoft/TRELLIS.2`
  - Ye et al. (Mar 2025), *Hi3DGen: High-fidelity 3D Geometry Generation from Images via Normal Bridging* — `arXiv:2503.22236`, `https://github.com/Stable-X/Hi3DGen`
  - Li et al. (Feb/Mar 2025), *TripoSG: High-Fidelity 3D Shape Synthesis using Large-Scale Rectified Flow Models* — `arXiv:2502.06608`, `https://github.com/VAST-AI-Research/TripoSG`
  - He et al. (Mar 2025), *SparseFlex: High-Resolution and Arbitrary-Topology 3D Shape Modeling (TripoSF)* — `arXiv:2503.21732`, `https://github.com/VAST-AI-Research/TripoSF`
  - Li et al. (May 2025), *Step1X-3D: Towards High-Fidelity and Controllable Generation of Textured 3D Assets* — `arXiv:2505.07747`, `https://github.com/stepfun-ai/Step1X-3D`
  - Tencent Hunyuan3D Team (Jun 2025), *Hunyuan3D-2.1* — `arXiv:2506.15442`, `https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1`
  - Wei et al. (Dec 2026 / ICLR 2027), *BvhMesh: Face-First Mesh Generation on a Bounding Volume Hierarchy* — `arXiv:2612.33031`, `https://github.com/sig-pku/BvhMesh`
  - Zhao et al. (ICCV 2025), *DeepMesh: Auto-Regressive Artist-Mesh Creation with Reinforcement Learning* — `arXiv:2503.15265`, `https://github.com/zhaorw02/DeepMesh`
- **Auto-Rigging & Skinning:**
  - Zhang et al. (Feb 2026), *SkinTokens: A Learned Compact Representation for Unified Autoregressive Rigging (TokenRig)* — `arXiv:2602.04805`, `https://github.com/VAST-AI-Research/SkinTokens`
  - Zhang et al. (SIGGRAPH 2025 TOG), *One Model to Rig Them All: Diverse Skeleton Rigging with UniRig* — `doi:10.1145/3730930`, `https://github.com/VAST-AI-Research/UniRig`
  - Song et al. (CVPR 2025 / Aug 2025), *MagicArticulate* & *Puppeteer* — `https://github.com/Seed3D/MagicArticulate`, `https://github.com/ByteDance-Seed/Puppeteer`
- **Video-to-3D Quadrupeds & Animal Motion:**
  - Wu & Zhang (Dec 2026), *PhysFauna: World-Grounded 3D Quadruped Motion Across Species* — `arXiv:2612.39975`, `https://github.com/yoharol/PhysFauna`
  - Wang, Yu & Mathis (CVPR 2026), *FMPose3D: Monocular 3D Pose Estimation via Flow Matching* — `arXiv:2602.05755`, `https://github.com/AdaptiveMotorControlLab/FMPose3D`
  - Ye et al. (Nature Communications 2024), *SuperAnimal Pretrained Pose Estimation Models for Behavioral Analysis* (DeepLabCut 3.0)
  - Pereira et al. (*Nature Methods* 2022) & Karashchuk et al. (*Cell Reports* 2021), *SLEAP* & *Anipose* — `https://github.com/talmolab/sleap`, `https://github.com/lambdaloop/anipose`
  - Gat et al. (SIGGRAPH 2025), *AnyTop: Character Animation Diffusion with Any Topology* — `https://github.com/Anytop2025/Anytop`
  - UniMate Team (Sep 2026), *UniMate: One Unified Model to Animate Diverse Skeletons* — `arXiv:2609.05415`
  - Han et al. (Sep 2026), *AnimalLift: Reconstructing Animatable 3D Animals from a Single Image* — `arXiv:2609.09513`
  - Zuffi et al. (CVPR 2017), *3D Menagerie: Modeling the 3D Shape and Pose of Animals (SMAL)* — `https://smal.is.tue.mpg.de/license.html`
- **Feline Anatomy & Biomechanics Ground Truth:**
  - Day & Jayne (2007), *Interspecific scaling of the morphology and posture of the limbs during the locomotion of cats (Felidae)*, *Journal of Experimental Biology*, 210(4):642–654.
  - Reis, Jung, Aristoff & Stocker (2010), *How Cats Lap: Water Uptake by Felis catus*, *Science*, 330(6008):1231–1234.

