# 08 — Feline Breed Visual Morphology, Procedural Coat Shaders & Multi-Breed Scaling Blueprint

> **Scope & Design Philosophy:** While [`07-cat-breeds-coats-and-behavior-catalog.md`](./07-cat-breeds-coats-and-behavior-catalog.md) maps *"what each cat looks like → how it behaves,"* this dossier specifies the **3D visual engineering architecture** that turns **one lightweight 64-deform-joint + 14-morph Domestic Shorthair master rig (~6–12 MB)** into **16+ visually unmistakable, photorealistic cat breeds and coats** — without exploding Windows download size, without re-rigging animations, and without hiring manual 3D sculptors.
>
> **Strict Cross-File Alignment:** All sub-mesh names (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`), texture channels (`cat_anatomy_mask.ktx2`), skeleton counts (`64 deform joints + 14 facial morph targets`), and 4K (`3840×2160`) QC sheet panels (`P1`–`P8`) match `01`, `03`, `04`, and `05` bit-for-bit.

---

## 1. 3-Tier Visual Scaling Architecture (One ~12 MB Rig → 16+ Realistic Cats)

Shipping separate sculpted meshes, skeletal rigs, and 4K albedo texture packs for 16 breeds would inflate the app by **400–800 MB** and multiply animation bugs by 16×. Instead, feline genetics naturally decouples **pigment patterning** (coat color/markings), **skeletal conformation** (cobby vs. wedge), and **hair shaft length** (shorthair vs. longhair vs. hairless) — letting us scale visuals cleanly across **three additive tiers**:

```mermaid
flowchart LR
    M["Base Hero Master Rig — 64 Deform Joints + 14 Facial Morphs, 4 Sub-Meshes (~6-12 MB)"] --> TA["Tier A: Zero-Geometry Coats — 0 Extra Bytes (32 B CoatGenome + 200 KB Mask + EyeGenetics = 10+ DSH Coats Day 1)"]
    TA --> TB["Tier B: Parametric Breed Morphs — +1.5 MB Deltas + Bone Scale, Zero Re-Rigging (British, Siamese, Abyssinian, Bengal, Russian Blue)"]
    TB --> TC["Tier C: Fur/Skin Extensions (Phase 2-3) — Maine Coon/Ragdoll Cards (+4.3 MB) and Sphynx 0-Shell Wrinkle/Velvet (+0.6 MB)"]
```

| Visual Tier | Target Launch Window | Extra Disk Payload | Extra VRAM | Extra Animation / Rig Work | Breeds / Coats Unlocked |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Tier A: Zero-Geometry Coat-Only** | **V1 Launch (Phase 0–1)** | **0 KB** (32 B `CoatGenome` + 16 B `EyeGenetics` per preset) | **0 MB** (reuses single 1024² BC7 `cat_anatomy_mask.ktx2`, ~200 KB disk / 1.33 MB VRAM) | **Zero** | Orange Mackerel Tabby, Brown Mackerel & Classic Tabby, Silver Classic Tabby, Tuxedo, Calico, Tortoiseshell, Solid Black ("Void"), Solid White (Blue / Amber / Odd-Eyed), Solid Blue/Grey, Colorpoint DSH |
| **Tier B: Parametric Breed Morphs** | **V1.0–V1.5 (Phase 1–2)** | **~1.2–1.8 MB** (Meshopt-compressed sparse vertex delta morphs) | **~2–4 MB** (morph buffer on base meshes) | **Zero** (same 64-joint skeleton + rest-pose scale offsets; 3-bone IK adapts automatically!) | **British Shorthair**, **American Shorthair**, **Siamese**, **Abyssinian**, **Bengal** (with `Fgfr2` glitter shader), **Russian Blue**, *(optional welfare-capped aesthetic ear-tip droop)* |
| **Tier C: Dedicated Fur/Skin Extensions** | **Phase 2–3 Expansion** | **~4.3 MB** (Longhair card pack) + **~0.6 MB** (Sphynx wrinkle normal map) | **~5–8 MB** (Longhair) / **-12 MB saved** (Sphynx uses 0 fur shells!) | **Minimal** (spring-bone chains on plumed tail & ruff cards) | **Maine Coon**, **Ragdoll**, **Sphynx** |

---

## 2. Tier A — Zero-Geometry Coat-Only Variants & Exact Shader Math

Every Tier A coat evaluates in the `Cat_BodyFur` and `Cat_FaceMorph` fragment shader using **one shared 1024² BC7 anatomical mask (`cat_anatomy_mask.ktx2`, ~200 KB on disk)** paired with a **32-byte `CoatGenome` uniform**:
- `mask.r`: **White-spotting distance field (`KIT` locus)** — smooth geodesic distance from ventral paws → chest/bib → belly → chin/muzzle blaze → flank → dorsal crown (`0.0` = first area to turn white, `1.0` = last dorsal/ear cap to retain pigment).
- `mask.g`: **Thermal acromelanism field (`TYR` `cs/cs` locus)** — `1.0` at cool extremities (muzzle/face mask, ear pinnae, lower paws, tail tip), `0.0` across warm core torso (~38.5°C).
- `mask.b`: **Countershading & dorsal/facial anchor field** — `1.0` along dorsal spine ridge, `0.0` at warm cream chin, belly, and pale tabby "eyeliner" rings.
- `mask.a`: **Non-fur skin pigment zone** — masks nose leather (rhinarium), lip rim, and plantar paw pads ("toe beans") so pink vs. charcoal/slate skin coordinates automatically with white spotting and calico patches.

### 2.1 Genetic Ground Truth → Real-Time Shader Equations (All 10+ Patterns)

Modern feline genomics (Kaelin, Barsh & collaborators, *Science* 2012, *Nature Communications* 2021, *Current Biology* 2024 & 2025; Toh & Sasaki, *Current Biology* 2025) proves that real cat coats are built by **layered biological masks**, which map cleanly to fast, branch-light GPU fragment math:

1. **Mackerel Tabby (`Ta^M` — Wild-Type Ancestral Stripes, Forehead "M", Leg & Tail Rings):**
   - *Biology:* Embryonic `Dkk4`/`WNT` Turing pre-patterning (days 25–28 gestation) lays down thin vertical rib-like dark stripes off a dark dorsal spine band, leg/tail bracelets, chest "necklaces," and the classic forehead **"M"** (a geometric consequence of cranial stripe convergence, not a separate decal!).
   - *Shader Math (evaluated in UV-aligned body coordinates `(u_axial, v_girth)` warped by low-freq 3D simplex noise `W(p)` to prevent UV seam artifacts):*
     ```glsl
     // Flow-warped vertical rib stripes + dorsal spine stripe
     vec2 q = vec2(u_axial * 14.0, v_girth * 3.5) + 0.55 * fbm2(p_obj * 3.2 + seed);
     float mackerel = smoothstep(0.18, 0.58, abs(sin(q.x * PI)));
     float dorsal   = smoothstep(0.72, 0.94, mask.b);
     float pattern_dark = max(1.0 - mackerel, dorsal);
     // Forehead "M" + cheek mascara + pale eye-liner driven by high-res facial UV coordinates
     pattern_dark = max(pattern_dark, sample_facial_tabby_m(uv_face) * tabby_face_weight);
     ```
2. **Classic / Blotched Tabby (`Ta^b / Ta^b` — Recessive `Taqpep` Marbled Bullseye):**
   - *Biology:* Loss-of-function in `Taqpep` (Kaelin et al., *Science* 2012 — same gene as the king cheetah) widens stripes into swirling oyster-shell flank bullseyes and 3 broad dorsal shoulder stripes ("butterfly" pattern).
   - *Shader Math:* Replace linear `u_axial` wave with **curl-warped radial flank distance**:
     ```glsl
     vec2 p_flank = vec2((u_axial - 0.52) * 2.4, (abs(v_girth) - 0.45) * 2.8);
     vec2 swirl   = p_flank + 0.48 * curl_noise2(p_obj * 2.4 + seed);
     float bullseye = smoothstep(0.15, 0.55, abs(sin(length(swirl) * 11.5)));
     float classic_dark = max(1.0 - bullseye, smoothstep(0.68, 0.92, mask.b));
     ```
3. **Orange / Ginger Mackerel & Classic Tabby (`ARHGAP36` X-Linked 5.1 kb Deletion — Kaelin et al. & Toh et al., *Current Biology* 2025):**
   - *Biology:* Ectopic melanocyte expression of `ARHGAP36` switches eumelanin to warm rufoused **pheomelanin**. **Critical realism rule:** *There is no truly solid orange cat* — non-agouti (`a/a`) fails to suppress tabby striping on pheomelanin, so every orange cat displays visible mackerel/classic stripes (lower contrast in `a/a` "solid" red, high contrast in `A/-` ginger tabbies), warm pale cream chin/belly, pink nose leather (often with harmless dark **lentigo** micro-freckles), and ~80% male prevalence.
   - *Shader Rule:* Set `pigment_dark = rich_ginger (#C9621E)`, `pigment_light = warm_apricot (#E8A662)`, `tabby_contrast >= 0.35` (never `0.0`), and pink nose/toe-bean mask with sparse procedural lentigo specks.
4. **Silver Classic / Mackerel Tabby (`I/-` Melanin Inhibitor):**
   - *Biology:* Dominant Inhibitor (`I`) suppresses pheomelanin completely along the hair shaft base, turning warm tan ground color into cool **silver-white undercoat** while keeping crisp charcoal-black (`eumelanin`) stripes and brick-red outlined nose leather.
   - *Shader Rule:* Set `undercoat_root = #DCE0E5` (`shell_t < 0.35`) with crisp `#191B1F` classic bullseyes + cool specular rim.
5. **Bengal Two-Tone Leopard Rosettes & `Fgfr2` Glitter (`Current Biology` 2024, PMC11162505):**
   - *Biology:* Whole-genome analysis of 947 Bengals (Kaelin et al., *Current Biology* 2024) showed that although Bengals descend from Asian leopard cat (*Prionailurus bengalensis*) hybrids (~3.5% mean residual leopard-cat DNA), most signature pelage traits — including the two-tone dark-rimmed **donut rosettes** and the **glitter** trait — reflect strong artificial selection on **domestic-cat alleles** (whereas leopard-cat `Asip` introgression specifically produces the rare **charcoal** Bengal via genomic incompatibility, and leopard-cat `Corin` contributes to pheomelanin warmth). Specifically, ~60% of Bengals carry a domestic-origin 585-bp LTR hypomorphic insertion in `Fgfr2` that narrows the hair medulla into a translucent, silky shaft producing a warm **gold-dust specular sparkle ("glitter")**.
   - *Shader Math (Dual-Threshold Worley/Voronoi Rosette + Micro-Sparkle Lobe):*
     ```glsl
     vec2 cell = voronoi_f1_f2(p_obj * 13.5 + 0.35 * fbm3(p_obj * 4.0) + seed);
     float r = cell.x; // Distance to nearest rosette center (anisotropically stretched along spine)
     float rosette_inner = smoothstep(0.36, 0.24, r);                       // Warm amber-caramel center
     float rosette_rim   = smoothstep(0.46, 0.36, r) * smoothstep(0.22, 0.31, r); // Dark charcoal ring
     // Directional crescent bias (real leopard rosettes open slightly cranially!)
     float glitter_spark = pow(max(dot(N_micro_jitter, H), 0.0), 48.0) * glitter_strength * smoothstep(0.45, 0.95, shell_t);
     ```
6. **Tortoiseshell & Calico (`ARHGAP36` Heterozygous `O/o` X-Inactivation + `KIT` White-Spotting Coalescence):**
   - *Biology:* ~99.9% female mosaic. **Crucial visual distinction non-cat-owners miss:**
     - **Tortoiseshell (minimal white):** Dense, fine **brindled/mottled** black-and-orange interweaving (`low white_threshold < 0.12`).
     - **Calico (substantial white, `white_threshold ∈ [0.35, 0.65]`):** Because `KIT` white spotting delays and reduces embryonic melanoblast migration, fewer pigment clones colonize the non-white skin — causing black and orange patches to **coalesce into large, distinct solid islands** rather than fine brindling!
   - *Shader Math:* Couple the X-inactivation Voronoi frequency inversely to `white_threshold`:
     ```glsl
     float mosaic_freq = mix(14.0, 3.2, smoothstep(0.10, 0.45, white_threshold)); // Tortie fine -> Calico broad!
     float xci_field   = fbm3(p_obj * mosaic_freq + seed * 7.3);
     float is_orange   = smoothstep(-0.08, 0.08, xci_field + orange_ratio_bias);
     ```
7. **Tuxedo / Bicolor / Van (`KIT` White Spotting `S/-`) & Solid White (`KIT` Dominant `W/-`):**
   - *Shader Math:* Organic edge breakup on `mask.r`:
     ```glsl
     float white_edge = mask.r + 0.14 * fbm3(p_obj * 5.5 + seed);
     float is_white   = smoothstep(white_threshold - 0.03, white_threshold + 0.03, 1.0 - white_edge);
     ```
     - `white_threshold = 0.0` → Solid; `0.15` → Mitted paws + chest locket; `0.34` → **Classic Tuxedo** (white paws, chest bib, chin, optional nose blaze); `0.55` → Bicolor / Calico; `0.85` → Turkish Van (color only on ears & tail); `1.0` → **Solid White** (soft warm-ivory subsurface bounce `#F2EFE9`, never clipped `#FFFFFF`!).
8. **Colorpoint / Siamese (`TYR` `cs/cs` Temperature-Sensitive Acromelanism):**
   - *Biology:* Heat-sensitive tyrosinase shuts off over the warm torso (~38.5°C, pale warm cream/ivory) and produces dark melanin only on cool extremities (face mask, ears, lower limbs/paws, tail), deepening softly with age.
   - *Shader Math:* `float point_mask = smoothstep(0.18, 0.85, mask.g + 0.08 * fbm3(p_obj * 4.0) + age_darkening * 0.15);` — blends smoothly from warm cream `#E8DEC8` body to deep seal-brown `#241B16` (or blue-point `#626E7B` under `MLPH` dilution) across the extremities with zero hard texture seams.
9. **Agouti Root-to-Tip Hair Shaft Banding (`ASIP` + `shell_t`, 0 Extra Texture Bytes!):**
   - *Biology:* Wild-type agouti (`A/-`) hairs alternate dark eumelanin and golden pheomelanin bands along the shaft (3 bands on DSH tabbies; **4–6 crisp bands on `Dkk4` Ticked Abyssinians**); non-agouti (`a/a`) solid coats suppress banding completely; **Russian Blue** (`a/a d/d` plush double coat) has translucent silver-tipped guard hairs that create a luminous silvery Fresnel halo!
   - *Shader Math:*
     ```glsl
     // Evaluate pigment along fur shell height shell_t in [0, 1]
     float band_wave = 0.5 + 0.5 * cos(shell_t * PI * agouti_band_count); // 0=solid, 2=DSH, 5=Abyssinian
     vec3 shaft_col  = mix(root_undercoat, mid_band_col, smoothstep(0.12, 0.45, shell_t));
     shaft_col       = mix(shaft_col, tip_dark_col, smoothstep(0.68, 0.96, shell_t) * agouti_strength);
     // Russian Blue silver-tipped grazing halo (view-dependent translucent guard tips)
     shaft_col      += vec3(0.68, 0.74, 0.82) * pow(1.0 - max(dot(N, V), 0.0), 3.0) * silver_tip_sheen * shell_t;
     ```
10. **Solid Black ("Void" / Bombay) Anti-Silhouette Specular Shift:**
    - *Real-world optical pitfall:* Pure `#050505` diffuse black turns a 3D cat into a flat unreadable void in dim indoor lighting. Real jet-black cats (especially patent-leather **Bombays**) display **subtle warm espresso-brown undertones in direct sunlight** (`albedo ~#110E0D` at `shell_t = 0.2..0.7`) plus a **crisp, tight dual-lobe Kajiya-Kay specular highlight** (`roughness = 0.24`, cool sky-blue grazing reflection on top, warm lamp catchlight at night) so every floating scapula glide and ear swivel reads vividly!

---

## 3. Tier B — Parametric Breed Shape Morphs (Same 64-Joint Rig, Zero Re-Rigging)

Transforming a Domestic Shorthair into a **British Shorthair**, **Siamese**, **Abyssinian**, **Bengal**, or **Russian Blue** requires **zero new topology and zero animation re-authoring**. All Tier B breeds share our exact **64-deform-joint + 14-facial-morph** master rig, driven by **8 additive breed shape-key morphs** (~1.2–1.8 MB Meshopt-compressed vertex deltas total) plus matching **bone rest-length scale offsets** loaded into Godot 4.8's `Skeleton3D` on spawn (our analytical 3-bone digitigrade IK in `cat-core` automatically reads each breed's scaled limb bone lengths so paws never hover or sink!).

### 3.1 The 8 Parametric Breed Conformation Axes

| Axis Parameter (`BreedMorphs`) | Range | Geometric & Skeletal Effect |
| :--- | :---: | :--- |
| `head_width_cobby_vs_wedge` | `-1.0` (Foreign/Oriental wedge) … `0.0` (DSH) … `+1.0` (Cobby British) | Widens zygomatic arches, plush jowl pads, and cranial roundness (`+`) vs. narrows cheeks into sleek triangular Siamese/Abyssinian wedge (`-`). |
| `muzzle_length` | `-0.6` (short plush British) … `0.0` (DSH) … `+0.8` (long straight Oriental/Siamese) | Shortens/rounds rostrum (`-`) vs. elongates straight Roman-profile nasal bridge (`+`). *(Hard-clamped ≥ `-0.6` to avoid extreme brachycephalic Persian airway pathology!)* |
| `ear_size_and_angle` | `-0.6` (small rounded British/Bengal) … `0.0` (DSH) … `+1.0` (large low-flared Siamese/Abyssinian) | Scales ear pinna mesh & `ear_base/tip` rest lengths (`0.82×` to `1.32×`) and outward splay angle (`12°` upright → `32°` bat-like Oriental flare). |
| `ear_fold_tip` | `0.0` (upright) … `+0.65` (mild aesthetic tip fold) | Bends distal pinna forward/downward. *(See **Ethical Welfare Note** below — never default to extreme pathological folding.)* |
| `body_stockiness` | `-0.8` (lithe tubular Oriental) … `0.0` (DSH) … `+1.0` (broad cobby muscular chest/hips) | Scales ribcage depth/width, neck thickness, bone girth, and primordial pouch fullness. |
| `leg_length_ratio` | `-0.4` (sturdy short-legged cobby) … `0.0` (DSH) … `+0.7` (long-legged Bengal/Siamese) | Scales `upper_arm`/`forearm`/`thigh`/`shin` rest bone lengths uniformly while preserving exact feline `HLL/FLL ≈ 1.35–1.40` ratio. |
| `tail_thickness` | `-0.7` (whip-like Siamese) … `0.0` (DSH) … `+0.8` (thick plush British/Maine Coon base) | Taper profile radius along `tail_01..09`. |
| `fur_length_scalar` | `0.0` (Sphynx) / `0.55` (Siamese sleek) / `1.0` (DSH) / `1.35` (British plush) | Scales shell extrusion depth (`mm`), density, and active shell layer count in the `Cat_BodyFur` shader. |

### 3.2 How Each Tier B Breed Maps Onto the Axes

- **British Shorthair & American Shorthair:** `head_width = +0.85`, `muzzle = -0.35`, `ear_size = -0.45` (small, wide-set rounded tips), `body_stockiness = +0.80`, `leg_length = -0.25`, `tail_thickness = +0.55`, `fur_length = 1.30` (dense, crisp upright plush double coat: **20–24 shells**, higher stiffness `comb_droop = 0.25` so coat stands off body like velvet plush rather than lying flat!). Paired with signature deep **copper/amber eyes** on British Blue (`MLPH` `d/d`).
- **Siamese & Oriental Shorthair:** `head_width = -0.85`, `muzzle = +0.70`, `ear_size = +0.85` (tall, wide-flared), `body_stockiness = -0.75` (slinky tubular frame), `leg_length = +0.50`, `tail_thickness = -0.65` (fine tapering whip tail), `fur_length = 0.58` (**10–14 tight glossy shells**, zero thick undercoat, high anisotropy). Paired with `TYR` `cs/cs` colorpoint mask + **vivid sapphire blue eyes**.
- **Abyssinian:** `head_width = -0.45`, `muzzle = +0.25`, `ear_size = +0.75` (large alert cupped ears with subtle ear-tip tuft cards), `body_stockiness = -0.45`, `leg_length = +0.40`, `fur_length = 0.85` (**5-band `Dkk4` ticked agouti**, warm ruddy/cinnamon base `#B35827` with dark espresso tipping, zero flank stripes, subtle dark dorsal eel-stripe and eye mascara).
- **Bengal:** `head_width = -0.10`, `muzzle = +0.15` (broad wild-cat whisker pads), `ear_size = -0.35` (small rounded-tip leopard ears), `body_stockiness = +0.25` (muscular athletic shoulders & hindquarters), `leg_length = +0.35`, `fur_length = 0.72` (short, ultra-silky pelt with **`Fgfr2` glitter sparkle lobe** + two-tone dark-rimmed golden rosettes).
- **Russian Blue:** `head_width = -0.20`, `muzzle = +0.10`, `ear_size = +0.35`, `body_stockiness = -0.30` (graceful fine-boned), `leg_length = +0.30`, `fur_length = 1.25` (distinctive **plush double coat standing upright** with `silver_tip_sheen = 0.75` grazing Fresnel halo) + **vivid emerald-green eyes** (`#22A84A`).
- **Scottish Fold *(Veterinary Welfare & Ethical Design Note)*:** Folded ears in real cats are caused by a dominant mutation in **`TRPV4`** (Gandolfi et al., *Osteoarthritis and Cartilage* 2016) that causes **systemic osteochondrodysplasia** — progressive painful cartilage and joint deformity across limbs and tail (especially severe in `Fd/Fd` homozygotes; banned or welfare-restricted across multiple European registries). **Our product policy:** Because our core mission is celebrating healthy feline joy without harm (`02`, `07`), we either (a) omit Scottish Fold from default launch presets, or (b) if offered in Phase 2, cap `ear_fold_tip ≤ 0.55` (gentle aesthetic forward fold with zero stiffened-tail/arthritic joint distortion) paired with a brief, non-preachy veterinary welfare note inside the breed info card explaining why real-world breeding is controversial.

---

## 4. Tier C — Dedicated Longhair & Hairless Extensions (Phase 2–3)

### 4.1 Why Short Fur Shells Alone Fail on Semi-Longhair Breeds (Maine Coon & Ragdoll)

Instanced shell texturing excels up to **~25–35 mm** (shorthair & plush double coats) because inter-shell spacing stays `<1.5 mm` at 20–24 shells. On a **Maine Coon** or **Ragdoll** (`FGF5` recessive longhair mutation extending anagen growth):
- Neck ruffs, belly britches, and tail plumes reach **60–110 mm** (`3–4×` DSH length).
- Pushing 24 shells out to `90 mm` creates `3.75 mm` gaps between slices — causing severe **horizontal "onion-ring" stair-stepping** at grazing silhouettes and stiff radial spikes that cannot drape smoothly under gravity or swing lazily as the tail swishes!

**Concrete Hybrid Longhair Extension Strategy (Phase 2–3):**
1. **Body Undercoat (`Cat_BodyFur`, existing mesh):** Run **20–24 medium shells** capped at **28–35 mm** (`fur_length_scalar = 1.45`) with stronger downward gravity droop (`gravity_bias = 0.55`) to form the dense, volumetric body pelage.
2. **Modular Layered Groom Card Add-On (`Cat_LonghairCards`, +6,000–9,000 tris):** Attach a single optional glTF sub-mesh parented to the exact same 64-joint skeleton containing multi-layered, alpha-to-coverage tapered fur-clump strips **only in the four longhair silhouette zones**:
   - **Neck Ruff / Lion Mane (~2,200 tris):** Layered cascading collar cards framing the jaw/chest.
   - **Plumed Tail Fan (~2,600 tris):** Overlapping sweeping pennant cards skinned to `tail_01..09` (automatically inheriting `cat-core`'s spring-chain tail inertia!).
   - **Hindquarter Britches & Belly Fringe (~2,000 tris):** Soft downward-draping cards along posterior thighs and ventral belly.
   - **Ear Lynx-Tips & Toe-Tufts (~1,200 tris):** Iconic Maine Coon pointed ear-tip tufts + interdigital snowshoe paw tufts (`Cat_AccentCards` swap).
3. **Exact Resource & Performance Delta (Maine Coon / Ragdoll vs. DSH):**
   - **Disk size:** `+1.8 MB` Meshopt `.glb` cards + `+2.5 MB` 2K BC7/UASTC longhair alpha/normal/flow atlas = **`+4.3 MB` total** (still easily within the ~65–110 MB Windows app budget!).
   - **VRAM:** `+6.5 MB` (atlas + skinned vertex buffer).
   - **GPU Frame Cost:** `+1.1 ms` at 1440p on RTX 4060/5060 (`3.5–4.1 ms` total); `+1.8 ms` at 1080p on Radeon 780M (`5.8–7.3 ms` total — safely under 16.6 ms @ 60 FPS!).

### 4.2 Sphynx Hairless Skin Extension (`KRT71` `hr/hr`, Gandolfi et al., *Mammalian Genome* 2010)

A realistic Sphynx is **NOT** a bare plastic mesh with fur disabled — real Sphynx skin feels like a **warm peach or chamois suede** covered in `<1 mm` micro-vellus fuzz with elastic wrinkles around the forehead, nape, shoulders, and belly:
- **0 Fur Shells (`fur_shell_count = 0`):** Completely disables the shell pass on `Cat_BodyFur`, **saving ~1.5–2.2 ms GPU and ~12 MB VRAM**!
- **Baked Wrinkle Normal + Tension Blend (`+0.6 MB` 1K `BC5` KTX2):** Baked high-frequency skin folds along brow, neck nape, axillae, and belly; shader modulates fold sharpness dynamically by local bone compression (deepening forehead wrinkles when curious/looking up, relaxing when stretched!).
- **Velvet Peach-Fuzz Fresnel + Sebum Micro-Sheen + High Warm SSS:**
  - Grazing micro-fuzz rim: `albedo += warm_fuzz_tint * pow(1.0 - max(dot(N, V), 0.0), 3.2) * 0.28`.
  - Soft chamois roughness (`0.42–0.56`, slightly oilier `0.34` along chin/nose bridge matching real sebaceous lipid profiles).
  - Elevated screen-space SSS (`SSS_STRENGTH = 0.85`, warm rose-terracotta transmittance) across ears, paws, and skin folds — immediately telegraphing the Sphynx's famous warm-blooded touch! *(Uses `Cat_AccentCards` set to short sparse stubby whiskers rather than long DSH vibrissae.)*

---

## 5. Anatomical Ground-Truth Table for Vision-Model Critique (4 Primary Body Archetypes)

To prevent generic "one-shape-fits-all" cats during automated 4K Vision-Model Critique (`01` & `05`), every breed archetype is judged against these peer-reviewed & breed-standard measurable ranges (Day & Jayne 2007, *J. Exp. Biol.*; Huizing, Sparkes, & Dennis 2016/2017, `PMC11110983` feline cranial ICCR morphometrics; TICA/CFA conformation standards):

| Morphometric Dimension | **Cobby**<br>*(British Shorthair)* | **Moderate / Semi-Foreign**<br>*(DSH, American SH, Bengal)* | **Foreign / Oriental**<br>*(Siamese, Abyssinian)* | **Large Semi-Long**<br>*(Maine Coon, Ragdoll)* |
| :--- | :--- | :--- | :--- | :--- |
| **Adult Mass & Shoulder Height** | 4.5–7.0 kg; 23–27 cm (heavy-boned compact) | 3.5–5.0 kg; 20–25 cm (baseline `0.235 m`) | 2.8–4.2 kg; 22–26 cm (slender fine-boned) | 5.5–9.0 kg (MC males up to 10 kg); 26–33 cm |
| **Skull Width : Length Ratio (Cranial Index)** | **0.80–0.85** *(healthy mild brachycephaly; wide plush cheeks — never extreme >0.90 Persian pathology)* | **0.74–0.78** *(mesaticephalic rounded wedge)* | **0.66–0.72** *(dolichocephalic sleek triangular wedge)* | **0.75–0.80** *(MC: slightly longer square muzzle box; Ragdoll: broad modified wedge)* |
| **Muzzle Length (% of Skull)** | **20–24%** (short broad whisker pads) | **25–30%** (balanced feline wedge) | **32–38%** (long straight profile, minimal nose stop) | **28–33%** (MC: prominent square chin/muzzle box) |
| **Ear Height : Head Height & Set Angle** | **0.48–0.56×**; small, wide-set rounded tips (`15°`) | **0.58–0.66×**; upright triangular (`15–20°`) | **0.75–0.92×**; tall wide-flared (`25–32°`) | **0.65–0.78×** (MC tall w/ lynx tips; Ragdoll medium-wide) |
| **Leg : Torso & `HLL / FLL`** | Compact legs (`FLL ≈ 22 cm`), `HLL/FLL ≈ 1.34`; thick paws | Balanced (`FLL ≈ 24 cm`, `HLL ≈ 33 cm`), `HLL/FLL ≈ 1.38` | Long slender legs (`FLL ≈ 26 cm`), `HLL/FLL ≈ 1.36` | Long sturdy legs (MC) / heavy-boned medium (Ragdoll), `HLL/FLL ≈ 1.37` |
| **Coat Length by Region (mm)**<br>*(Muzzle / Flank / Ruff / Tail)* | `6 / 20–25 / 24 / 26 mm` *(dense plush double coat)* | `5 / 15–28 / 22 / 28 mm` *(Bengal sleeker: `4 / 12–18`)* | `4 / 8–14 / 10 / 14 mm` *(Abyssinian: `5 / 16–22` for 4–6 bands)* | `12 / 45–65 / 70–100 / 80–120 mm` *(layered shaggy/silky plume)* |
| **Genetically Valid Eye Colors & *Tapetum* Optics** | **Deep Copper / Gold** (British Blue, Black, Tabby); Emerald (Silver Tabby); Sapphire (Colorpoint) | **Gold, Hazel, Green, Amber** (Tabbies, Tortie, Calico, Tuxedo); **Copper** (Bombay); **Blue / Amber / Odd-Eye** (White `KIT` `W/-`) | **Obligate Vivid Sapphire Blue** (Siamese `TYR` `cs/cs` — zero iris melanin, Rayleigh scattering!); **Gold / Green** (Abyssinian); **Vivid Emerald** (Russian Blue) | **Sapphire Blue** (Ragdoll `cs/cs`); **Gold, Green, Copper, or Odd-Eye** (Maine Coon) |

> **Optical Eye Genetics Detail (Massive Photorealism Touch):** In low-melanin blue-eyed cats — especially `TYR` `cs/cs` **Siamese** and **Ragdolls** — reduced pigment behind the retina causes night-time *tapetum lucidum* retroreflection to shift from **emerald-gold** toward a subtle **ruby-violet / deep-red glint**! Encoding `tapetum_tint` inside `EyeGenetics` automatically reproduces this real-world feline optical signature in Panel `P4` (Dim Night Macro)!

---

## 6. Concrete Rust `CoatGenome`, `EyeGenetics` & `BreedMorphs` Spec (Phase-0 Ready)

All visual traits pack into **80 bytes of POD data** (`#[repr(C)]`, `serde`/`postcard`-serializable inside `.cat` saves, and directly uploadable to Godot 4.8's `ShaderMaterial` / uniform buffer with zero per-frame allocations):

```rust
/// Genetic coat pattern selector evaluated in the Cat_BodyFur / Cat_FaceMorph shader.
#[repr(u8)]
#[derive(Copy, Clone, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum CoatPattern {
    Solid = 0,         // Non-agouti a/a (Black/Void, Blue/Grey, White)
    MackerelTabby = 1, // Wild-type Ta^M vertical stripes + forehead "M"
    ClassicTabby = 2,  // Recessive Taqpep swirled flank bullseyes
    TickedAgouti = 3,  // Dkk4 loss-of-function (Abyssinian 4-6 bands, minimal body stripes)
    BengalRosette = 4, // Two-tone dark-rimmed Voronoi rosettes + optional Fgfr2 glitter
    TortieCalico = 5,  // ARHGAP36 O/o X-inactivation mosaic (brindled tortie -> broad calico via white_threshold)
    Colorpoint = 6,    // TYR cs/cs temperature-sensitive extremities (Siamese / Ragdoll)
}

/// 32-byte compact CoatGenome (zero extra texture bytes; matches 04-windows-rust-engine-and-graphics.md).
#[repr(C)]
#[derive(Copy, Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct CoatGenome {
    pub pattern: CoatPattern,
    pub agouti_bands: u8,         // 0 = solid, 3 = DSH tabby, 5 = Abyssinian ticked
    pub coat_seed: u16,           // Deterministic per-cat noise seed (unique markings per individual!)
    pub base_rgb: [u8; 3],        // Primary ground / pheomelanin or light-band color (sRGB)
    pub dark_rgb: [u8; 3],        // Stripe / rosette-rim / point / eumelanin color (sRGB)
    pub undercoat_rgb: [u8; 3],   // Root-shell color (shell_t < 0.25; e.g., silver-white for Silver Tabby)
    pub skin_rgb: [u8; 3],        // Nose leather & paw-pad base pigment (blended with white mask)
    pub white_threshold: f32,     // 0.0 (none) .. 0.34 (tuxedo) .. 0.55 (calico) .. 1.0 (solid white)
    pub pattern_contrast: f32,    // 0.0..1.0 (>= 0.35 enforced for ARHGAP36 orange cats)
    pub silver_tip_sheen: f32,    // 0.0..1.0 (Russian Blue grazing silver guard-hair Fresnel)
    pub glitter_glint: f32,       // 0.0..1.0 (Bengal Fgfr2 translucent shaft sparkle lobe)
}

/// 16-byte optical eye genetics (exact 4-byte aligned, zero implicit padding for GPU UBO upload).
#[repr(C)]
#[derive(Copy, Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct EyeGenetics {
    pub iris_left_rgb: [u8; 3],   // Primary stroma color, left eye
    pub iris_right_rgb: [u8; 3],  // Supports true odd-eyed heterochromia on KIT white/bicolor cats!
    pub tapetum_rgb: [u8; 3],     // Emerald-gold [60, 220, 140] or ruby-violet [195, 55, 85] for cs/cs blue
    pub heterochromia_flags: u8,  // Bit 0: odd-eyed; Bit 1: blue-eye ruby tapetum on left; Bit 2: on right
    pub _pad: [u8; 2],            // Explicit padding so f32 starts cleanly on 12-byte offset
    pub limbal_darkening: f32,    // Outer iris ring depth (0.25..0.75)
}

/// 32-byte parametric breed conformation & fur profile (drives Tier B morphs + Skeleton3D bone scales).
#[repr(C)]
#[derive(Copy, Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct BreedMorphs {
    pub head_width_cobby_vs_wedge: f32, // -1.0 (Oriental) .. 0.0 (DSH) .. +1.0 (British Cobby)
    pub muzzle_length: f32,             // -0.6 (plush short) .. 0.0 (DSH) .. +0.8 (Siamese long)
    pub ear_size_and_angle: f32,        // -0.6 (small rounded) .. 0.0 (DSH) .. +1.0 (large flared)
    pub ear_fold_tip: f32,              // 0.0 (upright; welfare cap <= 0.55 if ever enabled)
    pub body_stockiness: f32,           // -0.8 (tubular) .. 0.0 (DSH) .. +1.0 (broad cobby)
    pub leg_length_ratio: f32,          // -0.4 (compact) .. 0.0 (DSH) .. +0.7 (long slender)
    pub tail_thickness: f32,            // -0.7 (whip) .. 0.0 (DSH) .. +0.8 (plush thick)
    pub fur_length_scalar: f32,         // 0.0 (Sphynx) | 0.55 (Siamese) | 1.0 (DSH) | 1.35 (British) | 1.45+ (Tier C)
}

/// Complete 80-byte per-cat visual identity stored in `.cat` saves and uploaded once on spawn/edit.
#[repr(C)]
#[derive(Copy, Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct CatVisualGenome {
    pub coat: CoatGenome,         // 32 B
    pub eyes: EyeGenetics,        // 16 B
    pub morphs: BreedMorphs,      // 32 B
}

const _: () = {
    assert!(core::mem::size_of::<CoatGenome>() == 32);
    assert!(core::mem::size_of::<EyeGenetics>() == 16);
    assert!(core::mem::size_of::<BreedMorphs>() == 32);
    assert!(core::mem::size_of::<CatVisualGenome>() == 80);
};
```

> **Nose Leather & Toe-Bean (`skin_rgb`) Automatic Coordination:** In the shader, `skin_rgb` sets the non-white base skin (`#D88B8C` pink for Orange/White, `#A24D46` brick-red w/ dark rim for Brown/Silver Tabbies & Bengals, `#221F20` charcoal for Solid Black/Tuxedo, `#4B525C` slate-mauve for British Blue/Russian Blue, `#2E231D` seal-brown for Seal-Point Siamese), and wherever `is_white > 0.5` or `is_orange > 0.5` overlaps a paw pad or nose tip, it smoothly blends to soft pink `#E29B9E` — creating authentic **mottled "pinto" toe beans** on Tuxedos, Calicos, and Torties automatically!

### 6.1 10 Launch-Ready Visual Presets (+ 3 Tier B Showcase Presets)

Every preset below produces an unmistakably distinct realistic cat on Day 1 from **80 bytes of config** (paired with matching behavioral offsets in `07-cat-breeds-coats-and-behavior-catalog.md`):

| # | Preset Name (Tier) | `CoatPattern` / `agouti` | `base_rgb` / `dark_rgb` / `undercoat` | `white` / `contrast` / `sheen` / `glitter` | Eye Colors (`L` / `R`) & *Tapetum* | Key `BreedMorphs` (`head`, `muzzle`, `ear`, `stocky`, `leg`, `tail`, `fur`) |
| :---: | :--- | :--- | :--- | :---: | :--- | :--- |
| **1** | **Orange Mackerel Tabby** *(A)* | `MackerelTabby` / `3` | `#E69F54` / `#BA5518` / `#F3C892` | `0.12` / `0.78` / `0.0` / `0.0` | Warm Amber `#D48A22` / `#D48A22` (Emerald-Gold) | `0.0, 0.0, 0.0, 0.05, 0.0, 0.0, 1.0` |
| **2** | **Brown Classic ("Standard Issue") Tabby** *(A)* | `ClassicTabby` / `3` | `#9C8365` / `#221B15` / `#6E665E` | `0.06` / `0.90` / `0.0` / `0.0` | Hazel-Green `#8AA84C` / `#8AA84C` (Emerald-Gold) | `0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0` |
| **3** | **Silver Classic Tabby** *(A/B)* | `ClassicTabby` / `3` | `#C8CDD4` / `#191B1F` / `#E4E8EE` | `0.05` / `0.95` / `0.15` / `0.0` | Crisp Green `#48A85A` / `#48A85A` (Emerald-Gold) | `+0.25, -0.10, -0.15, +0.25, -0.05, +0.15, 1.05` |
| **4** | **Tuxedo Bicolor** *(A)* | `Solid` / `0` | `#121011` / `#0D0B0C` / `#1D191B` | `0.34` / `0.0` / `0.12` / `0.0` | Golden-Yellow `#D8B030` / `#D8B030` (Emerald-Gold) | `0.0, 0.0, 0.05, 0.0, 0.0, 0.0, 0.95` |
| **5** | **Calico (Tri-Color)** *(A)* | `TortieCalico` / `1` | `#DA7628` / `#1A1614` / `#EFECE6` | `0.52` / `0.85` / `0.0` / `0.0` | Warm Gold `#C99A2E` / `#C99A2E` (Emerald-Gold) | `0.0, 0.0, 0.0, -0.05, 0.0, 0.0, 1.0` |
| **6** | **Tortoiseshell ("Tortie")** *(A)* | `TortieCalico` / `1` | `#D87222` / `#171311` / `#2D231C` | `0.04` / `0.90` / `0.0` / `0.0` | Rich Amber `#CF7E1C` / `#CF7E1C` (Emerald-Gold) | `0.0, 0.0, 0.0, -0.05, 0.0, 0.0, 1.0` |
| **7** | **Solid Black ("Void" / Bombay)** *(A)* | `Solid` / `0` | `#110E0D` / `#0B0909` / `#1C1614` | `0.00` / `0.0` / `0.20` / `0.0` | Deep Copper `#C86416` / `#C86416` (Emerald-Gold) | `+0.15, -0.15, -0.10, +0.10, 0.0, 0.0, 0.85` |
| **8** | **Odd-Eyed Solid White** *(A)* | `Solid` / `0` | `#F2EFE9` / `#E5E0D6` / `#F7F5F0` | `1.00` / `0.0` / `0.10` / `0.0` | **Sapphire `#4EA4E8` / Amber `#D6982A`** (Mixed!) | `0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.05` |
| **9** | **British Shorthair Blue** *(B)* | `Solid` / `0` | `#6C7684` / `#555F6D` / `#7C8694` | `0.00` / `0.0` / `0.25` / `0.0` | **Deep Copper `#C45A12`** / `#C45A12` (Emerald-Gold) | `+0.85, -0.35, -0.45, +0.80, -0.25, +0.55, 1.30` |
| **10** | **Seal-Point Siamese** *(B)* | `Colorpoint` / `0` | `#EAE0CA` / `#261C16` / `#F0E8D8` | `0.00` / `0.92` / `0.05` / `0.0` | **Sapphire Blue `#348CE0`** / `#348CE0` (**Ruby-Violet!**) | `-0.85, +0.70, +0.85, -0.75, +0.50, -0.65, 0.58` |
| *11* | *Russian Blue (Tier B Bonus)* | `Solid` / `0` | `#5E6B7A` / `#4A5666` / `#6F7C8C` | `0.00` / `0.0` / **`0.75`** / `0.0` | **Vivid Emerald `#22A84A`** / `#22A84A` (Emerald-Gold) | `-0.20, +0.10, +0.35, -0.30, +0.30, -0.10, 1.25` |
| *12* | *Golden Rosetted Bengal (Tier B Bonus)* | `BengalRosette` / `3` | `#D89C44` / `#221810` / `#C48430` | `0.00` / `0.95` / `0.0` / **`0.85`** | Bright Green-Gold `#6EA83A` / `#6EA83A` (Emerald-Gold) | `-0.10, +0.15, -0.35, +0.25, +0.35, +0.05, 0.72` |
| *13* | *Ruddy Abyssinian (Tier B Bonus)* | `TickedAgouti` / `5` | `#BA602B` / `#2B1B12` / `#D68848` | `0.00` / `0.80` / `0.10` / `0.0` | Amber-Gold `#C88D24` / `#C88D24` (Emerald-Gold) | `-0.45, +0.25, +0.75, -0.45, +0.40, -0.30, 0.85` |

---

## 7. Automated Breed-Morph Production & Vision-Model Verification Workflow

Generating all Tier A coats and Tier B breed morphs requires **zero manual Blender sculpting** and plugs straight into the Path 3 offline factory defined in [`01-realistic-cat-model-and-ai-pipeline.md`](./01-realistic-cat-model-and-ai-pipeline.md):

1. **Lock the Phase-0 DSH Master First:** Complete and pass the 4K 8-panel Vision-Model Critique (`≥ 8.5/10`) on the neutral Domestic Shorthair (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`, 64 deform joints + 14 facial morphs).
2. **Generate Archetype Sculpt Oracles (Only 2 Extra Runs!):** Feed clean orthographic photos of a **British Shorthair** (Cobby pole) and a **Siamese** (Foreign/Oriental pole) into `Stable-X/Hi3DGen` (`MIT`) or `TripoSG` (`MIT`) — ~3 minutes total on GPU.
3. **Headless Morph-Delta Extraction in Blender 5.2 LTS / 4.5 LTS (`factory/extract_breed_morphs.py`):**
   - Duplicate the verified DSH master mesh (preserving **exact 1:1 vertex count & order**), align and shrinkwrap it onto the Cobby and Foreign sculpt oracles (clamped by Section 5's skull cephalic index & ear-ratio guardrails, keeping eye sockets and inner mouth rigid!).
   - Subtract vertex positions `delta = V_breed - V_dsh` to bake sparse **Blendshape / Shape Key morph targets** directly onto `Cat_BodyFur` and `Cat_FaceMorph` — plus export matching `Skeleton3D` rest-pose bone scale vectors (`breed_scales.json`).
   - Run `gltfpack -cc` → all 8 morph axes compress to **~1.2–1.8 MB total**!
4. **Automated Multi-Breed 4K Vision-Model QC Pass:**
   - Invoke the Windows engine's `--capture-qc-sheet --preset <breed_id>` across our 10 launch presets plus a single **Breed Silhouette Lineup Sheet** (`4K`, side-by-side British Blue, DSH Tabby, Bengal, and Seal-Point Siamese standing on the same 10 cm metric grid).
   - Feed both sheets to the user's strong vision-capable AI model alongside **Section 5's Ground-Truth Table** to verify automatically:
     - Does the British Blue visibly read rounder, stockier, and plusher with deep copper eyes (not just a grey DSH)?
     - Does the Seal-Point Siamese show a sleek wedge skull, flared ears, smooth thermal point gradient, and sapphire eyes with subtle ruby-violet night *tapetum* glint?
     - Does the Solid Black cat retain crisp specular highlight readability across its floating shoulders in dim room light?
     - Do Calico patches look naturally broad and coalesced while Tortoiseshell looks finely brindled?
     - Do Orange Tabby stripes stay clearly visible (`contrast >= 0.35`) with warm apricot-to-ginger agouti banding?

---

## 8. Primary Verified Scientific & Technical References

- **Feline Coat Color, Pattern & Hair Optics Genetics:**
  - Kaelin et al. (2012), *Specifying and Sustaining Pigmentation Patterns in Domestic and Wild Cats* (`Taqpep` mackerel vs. classic tabby), *Science*, 337(6101):1536–1541.
  - Kaelin, McGowan & Barsh (2021), *Developmental genetics of color pattern establishment in cats* (`Dkk4`/`WNT` Turing pre-patterning & ticked tabby), *Nature Communications*, 12:5127.
  - Kaelin, Barsh et al. (2024), *Ancestry dynamics and trait selection in a designer cat breed* (domestic-cat `Fgfr2` 585-bp LTR glitter sweep; Asian leopard cat `Asip` charcoal incompatibility & `Corin` introgression, n=947), *Current Biology* / `PMC11162505`.
  - Toh, Sasaki et al. (May 2025), *A deletion at the X-linked `ARHGAP36` gene locus is associated with the orange coloration of tortoiseshell and calico cats*, *Current Biology*, 35(12):2816–2825 (`OMIA:001201-9685`).
  - Kaelin, McGowan, Barsh et al. (May 2025), *Molecular and genetic characterization of sex-linked orange coat color in the domestic cat* (`ARHGAP36` regulatory deletion), *Current Biology*, 35(12):2826–2836.
  - Ishida et al. (2006), *A homozygous single-base deletion in `MLPH` causes the dilute coat color phenotype in the domestic cat*, *Genomics*, 88(6):698–705.
- **Breed Morphology, Welfare & Conformation:**
  - Gandolfi et al. (2010), *The naked truth: Sphynx and Devon Rex cat breed mutations in `KRT71`*, *Mammalian Genome*, 21(9–10):509–515.
  - Gandolfi et al. (2016), *A dominant `TRPV4` variant underlies osteochondrodysplasia in Scottish fold cats*, *Osteoarthritis and Cartilage*, 24(8):1441–1450.
  - Huizing, Sparkes, & Dennis (epub Nov 2016 / issue Oct 2017), *Shape of the feline cerebellum and occipital bone related to breed on MRI of 200 cats* (intracranial width:length ICCR across DSH, BSH, Siamese, Persian), *Journal of Feline Medicine and Surgery*, `DOI: 10.1177/1098612X16676022` (`PMC11110983`).
  - Day & Jayne (2007), *Interspecific scaling of the morphology and posture of the limbs during the locomotion of cats (Felidae)*, *Journal of Experimental Biology*, 210(4):642–654.
  - TICA & CFA Official Breed Standards (Abyssinian 4–6 agouti bands; British Shorthair cobby conformation; Siamese oriental wedge; Maine Coon / Ragdoll semi-longhair standards).
- **Cross-File References:**
  - Offline hero model factory & 64-joint rig: [`01-realistic-cat-model-and-ai-pipeline.md`](./01-realistic-cat-model-and-ai-pipeline.md)
  - Native Godot 4.8 fur shells, optical eyes & `cat_anatomy_mask.ktx2`: [`04-windows-rust-engine-and-graphics.md`](./04-windows-rust-engine-and-graphics.md)
  - 4K 8-panel `--capture-qc-sheet` verification harness: [`05-windows-packaging-github-updates-and-toolchain.md`](./05-windows-packaging-github-updates-and-toolchain.md)
  - Behavioral & personality encyclopedia paired to these presets: [`07-cat-breeds-coats-and-behavior-catalog.md`](./07-cat-breeds-coats-and-behavior-catalog.md)
