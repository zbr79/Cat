# 06 — Photorealistic Feline Eye Optics, Wet Nose Leather, Ear SSS & Physically Plausible Lighting Architecture

**Author:** `@he-eyes-lighting` (Swarm Research Blueprint)
**Date:** 2026-12-29
**Scope:** Real-time desktop Rust (`wgpu` / WGSL) + interactive WebGL2 preview (Three.js `0.188.0` / GLSL ES 3.00)
**Constraint:** Read-only audit of `<REPO_ROOT>` and `/scratch/` assets; no repository files modified.
**Evidence key:** `HIGH` = directly observed in videos/renders/code/measured pixels or peer-reviewed primary sources; `MED` = strong technical synthesis / standard AAA approximation; `LOW` = extrapolated visual tuning starting point; `GUESS` = unverified hypothesis (avoided where possible).

---

## Executive Summary

Eyes, wet skin, backlit ear tissue, and lighting contrast account for the vast majority of the visual gap between a **living animal** and a **painted plastic toy**. Our audit of three real-cat close-up videos, four v3 studio renders, two current iris textures, and the live pipeline code identifies **eight concrete root causes** behind the current uncanny look — including three silent bugs already sitting in our v3 code (`HIGH`):

1. **Corneal milky haze bug (`build_v3_studio_card.py:1346–1356`):** `CatEye_Cornea` uses `color: "#ffffff", opacity: 0.14` on a `MeshPhysicalMaterial`, compositing **14% flat diffuse white** over the pupil and iris (`HIGH`).
2. **Discarded wet-nose mask bug (`01_straighten_and_detail_head.py:480` → `build_v3_studio_card.py:1245–1255`):** `wet_nose` is computed and exported in `_FURATTR.z`, yet `Cat_Body` never binds or reads `_FURATTR` — leaving the rhinarium bone-dry at `roughness: 0.90` (`HIGH`).
3. **White-cat chalkiness / blown albedo (`02_build_fur_cards_and_photo_coats.py:522`):** `05_persian_oddeye.png` measures **`p90 = 254`, `p99 = 255`** (linear reflectance **`0.991–1.000`**), exceeding even fresh snow (`~243/255` sRGB per Lagarde/Dontnod). Combined with flat 3-point + hemisphere + frontal `faceFill` + `RoomEnvironment` IBL + white `sheen: 0.54`, the rendered center crop of `03_front_persian_exact.png` spans only **47 sRGB levels (`p10 = 190 → p99 = 237`)** — an effective linear contrast ratio under `1.6:1` (`HIGH`).
4. **Static sticker irises (`build_v3_studio_card.py:1333–1341`, `02_build_fur_cards_and_photo_coats.py:105–158`):** Pupils are baked black slits inside `256×256` JPEGs with `emissiveIntensity: 0.20`, static `upper_ao` shadow baked into pixels, zero corneal refraction/parallax, zero directional iris caustics, and zero retro-reflective tapetum lucidum (`HIGH`).
5. **Broken `rimLight` preset (`build_v3_studio_card.py:636–638, 732–751`):** `applyLighting()` never updates `rimLight`, leaving a warm `#ffdeb4` rim light at `0.92` blazing during the cool `21:50` Night/Soft Studio preset (`HIGH`).
6. **Fake shell-only ear glow (`build_v3_studio_card.py:1424`):** `ear_sss` only adds flat view-rim brown haze (`vec3(0.18, 0.14, 0.10) * rim * uShellH`) on the translucent shells regardless of light direction or tissue thickness (`HIGH`).
7. **Missing tear meniscus, caruncle & nictitating membrane:** `Cat_EyeRim_L/R` is a uniform `0.38 mm` dark torus tube with no wet meniscus specular ribbon along the lower waterline and no tucked third eyelid at the inner canthus (`HIGH`).
8. **Single floating oval contact shadow (`build_v3_studio_card.py:763–769`):** One static `0.46 × 0.58 m` oval hovers at the cat root instead of per-paw ground contact AO, so paws float against the bright `roughness: 0.95` studio linen mat (`HIGH`).

---

## 1. Real-Cat Video & Current Render Audit

### 1.1 Media Inspected Directly (`HIGH`)

| Source | Duration / Format | Key Eye, Skin, SSS & Lighting Observations |
|---|---|---|
| `cat_blinking.webm` | `00:00–00:24` WebM (watched via native video vision) | **`00:00`**: Even under flat overcast daylight, dark upper lid + brow fur cast a soft horizontal shadow over the top **~15–20%** of the green-gold iris; sky catchlight wraps crisply across the convex cornea; pupil is a narrow vertical spindle (**~25%** of iris width) with **softly rounded poles**, never razor needle corners; subtle pale-pink/grey crescent of the **nictitating membrane** sits tucked in the inner (medial) canthus. **`00:01–00:03`**: Slow blink closes with *both* upper lid drop and lower lid/cheek rise forming a curved seam. **`00:04–00:08`**: Re-opening cleanly occludes the corneal highlight under the upper lid while a bright **wet tear meniscus bead** glints along the lower waterline (`00:06–00:07`). **`00:17–00:24`**: 15° head turn slides the corneal specular independent of the recessed iris; rhinarium shows matte pebbled center transitioning to moist comma-shaped dark nares. |
| `cat_looking_finchen.webm` | `00:00–00:55` WebM (watched) | **`00:00–00:04`**: Dim indoor tungsten lighting dilates pupils to huge near-circles (**~60–75%** of iris diameter), leaving a thin luminous ring of yellow-green iris framed by a sharp dark charcoal **limbal ring**. **`00:01–00:05`, `00:33`**: Inner pink ears glow **warm rose-pink** where cartilage thins toward the margins, silhouetting sparse pale inner hairs. **`00:09–00:10`, `00:21–00:22`, `00:39–00:40`, `00:54`**: Looking down casts a crisp dark upper-eyelid shadow band across the top **~25–30%** of the iris and clips the pinpoint ceiling catchlight. Pink heart-shaped rhinarium holds crisp wet speculars along the philtrum groove and lower nostril rims. Warm tan shadow bounce under the white chest and tucked paws gives pure white fur plush 3D form (zero chalk). |
| `cat_looking_lotti.webm` | `00:00–00:52` WebM (watched) | Real indoor key-to-ambient contrast: cat lies inside a dim brown cardboard box. Deep soft AO fills the box cavity behind the head and under the white chin/belly while directional room light hits the face and forepaw, producing a **>2–4× luminance drop** across white fur with rich warm-grey shadow modeling. **`00:08`, `00:17–00:21`, `00:32–00:36`, `00:42–00:46`**: Wide dilated pupils (~65–80%) inside shadowed sockets show crisp tiny room-light catchlights AND a whisper of **tapetum lucidum retro-reflection** deep inside the pupil/inner iris when aligned with the camera light axis — subtle, directional, never flatly emissive. |
| `cat_pupils.webm` / `.ogv` | `566978 B` | `file` confirmed **both** files are identical `Ogg data, Theora video` (`application/ogg`), which `view_file` rejects; `ffmpeg` is not installed on this VM. Per brief fallback instructions, pupil dynamics were verified from `cat_looking_finchen.webm` + `cat_looking_lotti.webm` + peer-reviewed `PMC4643806` (`HIGH`). |

### 1.2 Side-by-Side Gap Audit Against Current v3 Renders & Measured Pixels (`HIGH`)

| Feature | Real Cat (Video Proof) | Current v3 (`05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`, `03_front_persian_exact.png`, `iris_*.png`) | Root Cause in Code |
|---|---|---|---|
| **Iris depth & refraction** | Deep glass marble (`4.1–5.1 mm` aqueous chamber); iris refracts & magnifies cleanly under dome | Flat painted orange/blue sticker pasted close to surface | No corneal ray-refraction UV offset; flat `MeshStandardMaterial` |
| **Pupil shape & response** | Smooth vertical spindle in sun → wide near-circle in dim/play (`135×` area change) | Static sharp-pointed black almond baked inside `iris_amber.png` / `iris_blue.png` | `02_build_fur_cards_and_photo_coats.py:120,145` bakes `is_pupil` into `256×256` JPEG |
| **Pupil black depth & cornea clarity** | Pitch-black velvety aperture broken only by sharp reflected light sources | Washed/milky grey-black tint over pupil and iris | `build_v3_studio_card.py:1347–1349`: `color: "#ffffff", opacity: 0.14` |
| **Upper-lid & brow shadow** | Dynamic dark band over top 15–30% of iris + clips highlight as head/lids move | Faint static `28%` baked gradient that stays fixed when blinking/looking | `02_build_fur_cards_and_photo_coats.py:126` (`upper_ao`); `emissiveIntensity: 0.20` (`build_v3_studio_card.py:1339`) washes shadows out! |
| **Tear meniscus & third eyelid** | Wet bright specular bead along lower lid margin + faint pink/dark medial haw | Dry matte-black uniform torus tube (`0.38 mm`); empty inner corner | `01_straighten_and_detail_head.py:314–382` |
| **Catchlight crispness** | Razor-sharp curved window / room reflection on smooth dome | Slightly smeared reflection; risk of subtle facetting from `0.45` decimation | `pmrem.fromScene(envScene, 0.025)` blur + `Decimate 0.45` (`~650` tris) |
| **Nose leather (rhinarium)** | Pebbled epidermal papillae + moist clearcoat highlight on lower rims & philtrum | Completely flat matte pink/taupe (`roughness: 0.90`); painted dark dots for nares | `_FURATTR.z` (`wet_nose`) ignored by `Cat_Body` material |
| **Ear SSS translucency** | Warm rose-pink / peach backlit glow varying with cartilage thickness & sun angle | Faint tan/brown view-rim haze on fur shells even with light in front | `build_v3_studio_card.py:1424` additive view-only glow |
| **White-cat tonal modeling** | Crisp lit highlights rolling smoothly into deep warm/cool grey shadow folds | Chalky flat plaster (`p10=190, p50=215, p90=233, p99=237` in `03_front_persian_exact.png` — only **47 sRGB levels!**) | `05_persian_oddeye.png` texture hits **`p90=254, p99=255`**; flat 3-point + `hemi 0.58` + `faceFill 0.34` + `envI 0.52` + `sheen 0.54`; zero AO map |
| **Paw contact grounding** | Crisp dark contact crease right underneath each pad + soft cast penumbra | Faint blurry wash under body; individual paws float over pale linen mat | Single static `0.46×0.58 m` oval decal (`build_v3_studio_card.py:763–769`) |

**Measured coat texture audit (`PIL` luminance percentiles, 0–255 sRGB, `HIGH`):**

| Coat Texture | `p10` | `p50` | `p90` | `p99` | Est. Linear `p90` (`γ=2.2`) | Est. Linear `p99` (`γ=2.2`) | Verdict vs PBR Ceiling (`sRGB ≤ 243` fresh snow) |
|---|---:|---:|---:|---:|---:|---:|---|
| `05_persian_oddeye.png` | 108 | 235 | **254** | **255** | **0.991** | **1.000** | **Blown out** — exceeds fresh snow; guarantees chalk |
| `02_bsh_blue_white.png` | 93 | 218 | **242** | **255** | **0.891** | **1.000** | **Too hot** — white mask clips to `1.000` |
| `01_ragdoll.png` | 44 | 213 | 236 | **251** | 0.843 | **0.966** | **Hot** — shadows clip too high on white bib |
| `04_ginger_tabby.png` | 29 | 102 | 207 | 209 | 0.632 | 0.646 | **Physically reasonable** — why tabby always looks less chalky! |

**Measured render center-crop luminance (`35%–65% X × 25%–75% Y`, `HIGH`):**
- `03_front_persian_exact.png`: `p10 = 190`, `p50 = 215`, `p90 = 233`, `p99 = 237` (spread = `47` sRGB levels)
- `01_front_bsh_exact.png`: `p10 = 186`, `p50 = 209`, `p90 = 229`, `p99 = 235` (spread = `49` sRGB levels)
- `05_bsh_macro_fixed.png`: `p10 = 160`, `p50 = 203`, `p90 = 232`, `p99 = 237` (spread = `77` sRGB levels)
- `06_ragdoll_macro_fixed.png`: `p10 = 115`, `p50 = 206`, `p90 = 231`, `p99 = 236` (spread = `121` sRGB levels)

> **Key insight:** Our `v3_landmarks.json` already has physically accurate feline head scale: `eye_L = [+26.61, -234.69, 353.66] mm`, `eye_R = [-26.61, -234.69, 353.66] mm` → **IPD = `53.22 mm`**, nose tip at `[1.60, -266.65, 328.04] mm` (`HIGH`). Optical dimensions below map 1:1 onto this mesh scale!

---

## 2. Feline Ocular & Dermal Optical Constants (Primary Literature)

| Parameter | Value | Evidence | Rendering Consequence |
|---|---|---|---|
| Eye axial length (adult cat) | **`20.91 ± 0.53 mm`** | `HIGH` (PubMed 9492923) | Scleral globe radius `R_sclera ≈ 10.45 mm` (our mesh eye radius fits ~10.5–11.5 mm) |
| Corneal radius of curvature (mean) | **`8.82 ± 0.49 mm`** (median `8.85`, `<1 yr`: `8.04 mm`, `>2 yr`: `8.80–8.99 mm`, astigmatism `1.16 ± 0.83 D`) | `HIGH` (PMC8437713, *n*=73) | Cats have a **steeper, larger protruding dome** than humans (`R_cornea ≈ 7.8 mm` on a `24 mm` globe, ratio `0.325` vs cat `0.422`!) — produces dramatic glass-orb profile highlights! |
| Anterior chamber depth (ACD) | **`4.11 ± 0.32 mm`** (UBM, PMC12846405) to **`5.07 ± 0.36 mm`** (A-scan, PubMed 9492923); P-ACD **`3.11 ± 0.21 mm`** | `HIGH` (PMC12846405, *n*=20; PubMed 9492923) | **30–50% deeper** than human ACD (`~3.0 mm`). Drives strong refraction parallax when orbiting `15°–60°`! |
| Perilimbal corneal thickness (PCT) | **`0.59 ± 0.072 mm`** | `HIGH` (PMC12846405) | Cornea thickness refracts edge limbus softly (`smoothstep` feather ~`0.05` in UV). |
| Iridocorneal angle (ICA) | **`28.89° ± 4.40°`** | `HIGH` (PMC12846405) | Wide open angle keeps peripheral iris visible at oblique views. |
| Iris base / mid width | **`0.34 ± 0.06 mm` / `0.53 ± 0.11 mm`** | `HIGH` (PMC12846405) | Slight anterior bowing / thick radial fibers justify normal/POM micro-relief (`~0.5 mm`). |
| Corneal refractive index (`n`) | **`1.376`** (Gullstrand/AAO standard; stroma `1.369–1.380`, aqueous tear `1.336–1.337`, overlying **lipid tear film `1.482`**) | `HIGH` (AAO; PubMed 31064697) | Refraction `η = 1.0 / 1.376 = 0.72674`. Corneal `F0 = ((0.376)/(2.376))² = 0.0250`. Tear lipid `F0 = ((0.482)/(2.482))² = 0.0377` (bright razor catchlight!). |
| Pupil dynamic area ratio | **`~135-fold`** (vs human **`~15-fold`**) via sphincter + 2 lateral scissor muscles | `HIGH` (Banks et al., *Sci. Adv.* 2015, PMC4643806) | Never use uniform scaling; must morph smoothly from **narrow vertical spindle** (`w ≈ 0.035 R`) to **full circle** (`w ≈ 0.78 R`). |
| Tapetum lucidum | 15–20 layers of riboflavin/zinc crystal rodlets behind retina; **`~130×`** human fundal reflectance; adult color yellow-orange to green (kittens blue; blue-eyed colorpoints often show **ruby-red** choroidal reflection) | `HIGH` structure/color (Wikipedia/PMC1395665); `MED` ruby-red blue-eye shader hint | Strict **retro-reflector**: activates only inside pupil aperture when `dot(V, L) → 1` in low ambient light. |
| Third eyelid (nictitating membrane / haw) | Medial conjunctival fold sliding inferomedial → superolateral; **no striated muscle**, retracts passively; briefly visible when drowsy/blinking | `HIGH` (IMAIOS; PubMed 8569157) | Keep **5–8% visible** at inner canthus rest, sweeping diagonally across eye on deep blink/drowsy half-mast. |
| Nose leather (rhinarium) | Unique cobblestone epidermal papillae/grooves (individual "nose print"); moisture traps scent + aids VNO transfer via philtrum | `HIGH` (CFA 2025; PubMed 33368477) | Dual roughness: matte-satin dry papilla crests (`0.38–0.52`), wet clearcoat film (`0.06–0.14`, `F0 ≈ 0.025`) strongest in grooves/philtrum/lower nares. |

---

## 3. Multi-Layer Feline Eye Geometry Stack

Replace the current 3-object decimated setup (`Iris`, `Cornea` 0.14 white, `EyeRim` tube) with a **6-layer anatomical eye stack** per eye (total **~3,400–4,200 tris/eye** desktop, **~1,600 tris/eye** WebGL2):

```text
Side Cross-Section (Local +Z = optical axis forward, mm at IPD = 53.2 mm)

         Lid/Brow fur overhang (casts dynamic shadow onto iris & cornea)
       /   \
      |     \   <-- Layer 5: Tear Meniscus Ribbon (0.35 mm bead, specular-only, order 7)
      |  ( ) \  <-- Layer 4: Nictitating Membrane (medial crescent, order 3, bone/morph)
      |   |   ) <-- Layer 3: Corneal Dome (R_curve=8.8 mm, +2.6 mm bulge, IOR 1.376,
      |   |   )              pure Fresnel specular-only, NO diffuse, ~1024 tris, order 6)
      |  [I]  | <-- Layer 2: Iris/Sclera Inner Globe (R=10.4 mm, flattened iris disc
      |   ^   |              recessed 3.8-4.2 mm behind cornea apex; order 2)
      |   +---  <-- Layer 1: Dark Lacrimal Caruncle + Eyelid Socket Skirt / Wet Rim
                             (replaces uniform black torus; tapers thick upper, thin lower)
```

| Layer | Mesh Name | Geometry / Dimensions (scaled to IPD `53.2 mm`) | Tris (Desktop / Web) | `depthWrite` / `renderOrder` | Blend / Material Mode |
|---|---|---|---|---|---|
| 1 | `CatEye_SocketRim_L/R` | Asymmetric almond waterline lip tucked `0.15 mm` behind cornea limbus; thicker upper lash margin (`0.55 mm`), slender lower (`0.28 mm`), medial pink/dark **caruncle** pocket | `512 / 256` | `true / 1` | Opaque PBR wet skin (`roughness 0.22`, `clearcoat 0.70`) |
| 2 | `CatEye_Inner_L/R` | `R = 10.45 mm` sphere with anterior iris cap pushed **inward** (`z_iris = +6.3 mm` vs cornea apex `+10.45 + 1.8 mm` → **`~4.1 mm` effective ACD**, slightly concave `0.4 mm` dish!); UVs planar-mapped `[-1,1]` on iris (`r ≤ 1.0`), spherical sclera outside | `768 / 384` | `true / 2` | Opaque custom eye shader (Refraction + Slit SDF + Caustic + Tapetum + Lid AO) |
| 3 | `CatEye_Cornea_L/R` | **Smooth non-decimated** scleral sphere + steep anterior spherical/aspherical bulge (`R_curve = 8.8 mm`, `k = -0.15` prolate hint, **zero 0.45 decimation!**); covers eye + `0.25 mm` sclera clearance | `1024 / 512` | `false / 6` | **Specular-only** (`Additive` or premultiplied `Normal` with `alpha = F`, **0.00% diffuse color!**) |
| 4 | `CatEye_Haw_L/R` | Thin curved shell (`0.12 mm` offset from inner globe) tucked in medial canthus; leading edge pigmented dark-brown (or pale pink on white/Persian cats!); driven by bone/morph `hawExtend ∈ [0, 1]` | `192 / 96` | `true / 3` | Semi-translucent wet conjunctiva (`roughness 0.14`, thin SSS tint) |
| 5 | `CatEye_Meniscus_L/R` | Concave quarter-pipe ribbon (`0.35–0.45 mm` tall) running strictly along **lower lid + medial/lateral corners** bridging lid skin to cornea (`y = lowerLidY(t)`) | `256 / 128` | `false / 7` | Specular-only wet tear bead (`roughness 0.015`, `F0 = 0.025`, env-map glints!) |
| 6 | `CatEye_ShadowShell_L/R` | Soft inner orbital lid-shadow skirt conforming to `Cornea + 0.08 mm`, driven by upper/lower blink + gaze pitch (`lidDropUpper`, `lidRaiseLower`) | `192 / 96` | `false / 5` | **Multiplicative AO** (`BlendMode: Multiply` or computed analytically inside Layer 2 shader — analytical preferred to eliminate extra draw call!) |

> **Engineering recommendation (`HIGH`):** Fold Layer 6 (dynamic upper-lid & brow shadow) **analytically inside Layer 2's fragment shader** using `uLidUpper`, `uLidLower`, and `uGazePitch` — zero extra draw call, zero z-fighting, and exact per-pixel soft penumbra over both iris stroma and caustic illumination!

---

## 4. Exact Production Eye Shaders (GLSL ES 3.00 & WGSL)

### 4.1 Required Iris Texture Pack (Replaces Static Baked-Slit `iris_*.png`)

Re-author **pupil-free annular radial maps** (`512×512` desktop BC7/KTX2, `256×256` WebGL2 WebP/PNG — ~`350 KB` compressed total for all 5 iris types!):
- **`iris_<id>_albedo.png` (sRGB):** Radial stroma fibers spanning **normalized `r ∈ [0.18, 1.00]`** (solid stroma continuing smoothly all the way to center — **ZERO baked black pupil!**). Author collarette ring at `r ≈ 0.42–0.50`, crypt valleys darker, golden/copper/blue/violet fibrous ridges brighter, **NO baked `upper_ao` shadow**.
- **`iris_<id>_data.png` (Linear RGBA):**
  - `R`: Stroma fiber **height** (`0` = deep crypt, `1` = raised trabeculae ridge) for subtle 4-step POM + crypt self-shadowing (`desktop`) / bump (`web`).
  - `G`: **Collarette / caustic scatter mask** (boosts translucent amber/green glow in inner fibrous ring).
  - `B`: **Limbal ring pigment mask** (feathered dark edge `r ∈ [0.85, 1.00]`).
  - `A`: **Fiber micro-variation / melanin fleck mask** (subtle organic speckles).

### 4.2 Complete Inner Eye Fragment Shader (GLSL ES 3.00 — Three.js WebGL2)

Inputs match our `EyeUniforms` struct:
- `uPupilDilation`: `0.0` (bright sun slit) → `0.5` (indoor calm) → `1.0` (dim/play full round).
- `uLidUpper` / `uLidLower`: normalized lid closure heights `[-1, +1]` synced identically to eyelid blink + gaze pitch!
- `uAmbientLux`: estimated scene illuminance `[0.0, 2.0]` (suppresses tapetum lucidum in bright daylight).
- `uKeyLightDir`, `uKeyLightColor`, `uKeyShadow`: dominant shadow-casting key light (world or eye-local space).
- `uTapetumColor`: `vec3(0.45, 0.95, 0.30)` (green/gold eyes) or `vec3(0.65, 0.14, 0.10)` (blue-eyed colorpoint ruby shift, `MED`).

```glsl
precision highp float;

uniform sampler2D uIrisAlbedo;   // sRGB -> linear auto-decoded by renderer
uniform sampler2D uIrisData;     // Linear: R=height, G=causticMask, B=limbus, A=flecks
uniform vec3  uKeyDirLocal;      // Normalized vector TO key light, eye-local (+Z forward)
uniform vec3  uKeyColor;         // Linear radiance of key light
uniform vec3  uAmbientColor;     // Linear hemisphere/IBL diffuse irradiance
uniform float uAmbientLux;       // Scalar luminance proxy [0..2]
uniform float uPupilDilation;    // [0..1] 0=slit, 1=full round (drive from lux + arousal!)
uniform float uIrisDepth;        // Normalized ACD depth ~0.34 (matches 4.1 mm on 10.5 mm R)
uniform float uIOR;              // 1.376 (cornea-to-aqueous effective refraction)
uniform float uLidUpper;         // Upper lid inner-edge eye-local Y (e.g. +0.72 open -> -0.05 closed)
uniform float uLidLower;         // Lower lid inner-edge eye-local Y (e.g. -0.68 open -> -0.05 closed)
uniform float uPomSteps;         // 0.0 (WebGL2 fast), 4.0-8.0 (Desktop / Macro)
uniform vec3  uLimbusTint;       // e.g. dark espresso (0.04,0.025,0.015) or slate (0.02,0.04,0.09)
uniform vec3  uTapetumColor;     // e.g. (0.45,0.95,0.30) adult yellow-green
uniform float uKeyShadow;        // 0.0 occluded -> 1.0 lit

in vec3 vLocalPos;               // On cornea/inner-eye unit sphere (optical axis = +Z)
in vec3 vLocalNormal;            // Corneal dome normal in eye-local space
in vec3 vViewDirLocal;           // Normalized vector FROM fragment TO camera, eye-local
in vec2 vIrisUvBase;             // Centered [-1, 1] planar UV spanning cornea aperture

out vec4 fragColor;

// Exact continuous feline vertical-slit -> circle SDF (PMC4643806 135x area curve)
float felinePupilSDF(vec2 p, float dilation, out float halfWidthAtY) {
    float d = clamp(dilation, 0.0, 1.0);
    // Nonlinear width curve gives wide dynamic range from blazing sun slit to dilated orb
    float w = mix(0.032, 0.78, pow(d, 1.35));
    float h = mix(0.84,  0.80, d);
    float pinch = mix(0.82, 0.0, smoothstep(0.0, 0.88, d));
    float ny = clamp(abs(p.y) / h, 0.0, 1.0);
    float roundCap = sqrt(max(1.0 - ny * ny, 0.0));
    float slitCap  = pow(max(1.0 - pow(ny, 1.65), 0.0), 1.0 + 0.55 * pinch);
    halfWidthAtY = w * mix(roundCap, slitCap, pinch);
    if (abs(p.y) <= h) return abs(p.x) - halfWidthAtY;
    return length(vec2(abs(p.x), abs(p.y) - h));
}

// Jimenez / UE4 corneal refraction onto recessed iris plane (glancing-angle safe!)
vec2 refractIrisUV(vec2 baseUv, vec3 V, vec3 N, float ior, float depth) {
    vec3 R = refract(-V, normalize(N), 1.0 / ior);
    // Clamp Z denominator to prevent edge stretching / UV swimming at 75-90 deg graze
    float denom = min(R.z, -0.28);
    // Refraction factor pulls outer rim inward & magnifies central pupil/iris slightly
    float rDist = clamp(length(baseUv), 0.0, 1.0);
    float domeFalloff = smoothstep(1.08, 0.72, rDist);
    float t = (depth * domeFalloff) / (-denom);
    return baseUv + R.xy * t;
}

// Optional 4-8 step Parallax Occlusion Mapping for fibrous iris depth & crypt shadows
vec2 irisPOM(vec2 uv, vec3 R_xy_z, float steps) {
    if (steps < 1.0) return uv;
    float layerH = 1.0 / steps;
    vec2 pStep = (R_xy_z.xy / max(-R_xy_z.z, 0.35)) * 0.032 / steps;
    vec2 curUv = uv;
    float curLayer = 0.0;
    float h = 1.0 - texture(uIrisData, curUv).r;
    for (int i = 0; i < 8; i++) {
        if (float(i) >= steps || curLayer >= h) break;
        curUv += pStep;
        curLayer += layerH;
        h = 1.0 - texture(uIrisData, curUv).r;
    }
    return curUv;
}

void main() {
    vec3 N = normalize(vLocalNormal);
    vec3 V = normalize(vViewDirLocal);
    vec3 L = normalize(uKeyDirLocal);

    // 1. Refract view ray through cornea (IOR 1.376, ~4.1 mm scaled ACD)
    vec2 refrUv = refractIrisUV(vIrisUvBase, V, N, uIOR, uIrisDepth);
    float r = length(refrUv);

    // 2. Sclera base outside iris aperture (cats show very little sclera!)
    vec3 scleraCol = vec3(0.56, 0.54, 0.50); // linear warm off-white, never 1.0!
    // Subtle dark scleral vascular shading near corners & limbus border
    scleraCol *= mix(0.68, 1.0, smoothstep(1.05, 1.32, r));

    // 3. Dynamic slit-to-round pupil SDF + anti-aliased edge
    float halfW = 0.0;
    float sdP = felinePupilSDF(refrUv, uPupilDilation, halfW);
    float aa = max(fwidth(sdP), 0.010);
    float pupilMask = 1.0 - smoothstep(-aa, aa, sdP);

    // 4. Radial stroma UV remapping so fibers COMPRESS & STRETCH dynamically as pupil dilates!
    float radialFrac = clamp((r - max(halfW, 0.01)) / max(1.0 - max(halfW, 0.01), 0.08), 0.0, 1.0);
    vec2 dir = (r > 1e-4) ? (refrUv / r) : vec2(1.0, 0.0);
    // Annular iris texture stores stroma from r_tex = 0.18 (pupil margin) to 0.96 (limbus)
    vec2 texUv = dir * (0.18 + 0.78 * radialFrac) * 0.5 + 0.5;
    vec3 R_pom = refract(-V, N, 1.0 / uIOR);
    texUv = irisPOM(texUv, R_pom, uPomSteps);

    vec3 irisAlbedo = texture(uIrisAlbedo, texUv).rgb;
    vec4 irisData   = texture(uIrisData, texUv);

    // 5. Concave iris bowl normal & directional corneal caustic illumination!
    // Light bends through curved cornea and focuses a crescent on the OPPOSITE side of the iris
    vec3 N_irisFlat = vec3(0.0, 0.0, 1.0);
    vec3 N_caustic  = normalize(mix(N_irisFlat, vec3(-dir, 0.55), 0.78));
    // Refract incoming light vector toward caustic bowl
    vec3 L_refr = refract(-L, N, 1.0 / uIOR);
    float causticDot = clamp(dot(N_caustic, -L_refr), 0.0, 1.0);
    float causticBand = pow(causticDot, 2.8) * (0.35 + 0.95 * irisData.g) * smoothstep(0.0, 0.25, radialFrac);
    float wrapDiff = clamp((dot(N_caustic, L) + 0.35) / 1.35, 0.0, 1.0);

    // 6. Dynamic upper-eyelid, brow & lower-lid occlusion shadow (replaces baked upper_ao!)
    float upperShadow = smoothstep(uLidUpper - 0.32, uLidUpper + 0.04, vIrisUvBase.y);
    float lowerShadow = smoothstep(uLidLower + 0.20, uLidLower - 0.04, vIrisUvBase.y);
    float lidAO = (1.0 - 0.68 * upperShadow) * (1.0 - 0.32 * lowerShadow);
    // Extra deep socket corner darkening (caruncle & lateral canthus AO)
    lidAO *= mix(1.0, 0.62, smoothstep(0.72, 1.08, abs(vIrisUvBase.x)));

    // Subtle dark iris-rim edge shadowing right against the pupil sphincter lip
    float pupilLipAO = smoothstep(0.0, 0.08, sdP);
    // Crisp dark limbal ring framing the iris (key living-eye separator!)
    float limbusMask = smoothstep(0.83, 0.97, r) * (1.0 - smoothstep(0.99, 1.06, r));
    float irisMask   = 1.0 - smoothstep(0.97, 1.04, r);

    // 7. Combine shaded iris (ZERO fake constant emissiveIntensity!)
    vec3 irisLit = irisAlbedo * (uAmbientColor * 0.95 + uKeyColor * uKeyShadow * (wrapDiff * 0.85 + causticBand * 1.45));
    irisLit *= mix(0.65, 1.0, pupilLipAO);
    irisLit  = mix(irisLit, uLimbusTint * (uAmbientColor * 0.55 + uKeyColor * 0.25), max(limbusMask, irisData.b * 0.65));

    // 8. Pitch-black interior pupil cavity + physically gated feline Tapetum Lucidum retro-reflection
    float retroAlign = pow(clamp(dot(V, L), 0.0, 1.0), 22.0);
    float dimFactor  = 1.0 - smoothstep(0.22, 0.95, uAmbientLux);
    // Subtle falloff inside pupil aperture so eyeshine softly blooms from center rather than flat cutout
    float tapRadial  = smoothstep(0.0, -0.18, sdP);
    vec3 tapetumGlow = uTapetumColor * uKeyColor * retroAlign * dimFactor * pow(uPupilDilation, 1.8) * tapRadial * 0.95;
    vec3 pupilCol    = vec3(0.002, 0.0025, 0.0035) + tapetumGlow;

    vec3 eyeCol = mix(scleraCol * (uAmbientColor + uKeyColor * uKeyShadow * max(dot(N, L), 0.0)), irisLit, irisMask);
    eyeCol = mix(eyeCol, pupilCol, pupilMask);
    // Apply dynamic eyelid & brow shadow strictly across the inner eye (never crushed by emissive!)
    eyeCol *= lidAO;

    fragColor = vec4(eyeCol, 1.0);
}
```

> **Note (`HIGH`):** Notice we completely removed `emissiveIntensity: 0.20` — iris vibrancy now comes from **refracted wrap diffuse + directional caustic crescent (`causticBand * 1.45`)** and disappears naturally beneath the descending upper eyelid shadow when blinking or squinting!

### 4.3 WGSL Port Key Differences (`wgpu` Desktop Rust)

In Rust `wgpu`, compute the same exact equations in `eye_inner.wgsl` with these exact WGSL adaptations:
- Use `dpdx` / `dpdy` → `let aa = max(fwidth(sd_p), 0.010);` (native in WGSL fragment stage!).
- Use `textureSample(t_iris_albedo, s_eye, tex_uv).rgb` (outside dynamic loop, or `textureSampleGrad` / `textureSampleLevel` inside the `iris_pom` loop to satisfy WGSL **uniform control flow** rules — mandatory in `wgpu` / Naga validation!).
- Pass `EyeUniforms` in a 16-byte-aligned `@group(2) @binding(0) var<uniform> eye: EyeUniforms;` buffer (`pupil_dilation`, `lid_upper`, `lid_lower`, `ambient_lux`, `ior = 1.376`, `iris_depth = 0.34`, `key_shadow`, `pom_steps = 8.0`).
- **Sclera-to-cornea continuity:** Compute `cornea_lod` in a separate transparent forward pass (`eye_cornea.wgsl`, Section 4.4) **after** the opaque cat + eyelids + haw render.

### 4.4 Pure Specular-Only Corneal Dome Shader (Fixes Milky `opacity: 0.14` Bug!)

**WebGL2 + WGSL Formula (Additive Blending `ONE, ONE`, `depthWrite: false`, ZERO diffuse color):**

```glsl
// Vertex passes worldNormal N, view vector V, key light vector L, lid occlusion mask lidVis
float NdotV = max(dot(N, V), 1e-4);
// Exact dielectric Schlick Fresnel for cornea/tear-lipid interface (n=1.376..1.482)
float F0_lipid = 0.038; // PubMed 31064697 tear lipid film IOR 1.482!
float F = F0_lipid + (1.0 - F0_lipid) * pow(1.0 - NdotV, 5.0);

// Upper-lid occlusion MUST clip the corneal catchlight cleanly (seen in cat_blinking @ 00:05!)
float lidClip = smoothstep(uLidUpper + 0.03, uLidUpper - 0.06, vLocalPos.y)
              * smoothstep(uLidLower - 0.03, uLidLower + 0.06, vLocalPos.y);

// Dual-lobe GGX: ultra-crisp tear film (alpha=0.008) + gentle stroma gloss (alpha=0.045)
vec3 H = normalize(L + V);
float specTight = ggxSpec(N, V, L, H, 0.010) * 1.00;
float specBroad = ggxSpec(N, V, L, H, 0.055) * 0.22;
vec3 directSpec = (specTight + specBroad) * uKeyColor * uKeyShadow;

// Sharp HDR PMREM / window-cubemap reflection (mip 0..1 ONLY, never blurred 0.025!)
vec3 R = reflect(-V, N);
vec3 envLipid  = sampleSharpEnv(R, 0.012);
vec3 envStroma = sampleSharpEnv(R, 0.080) * 0.14;
// Attenuate reflection slightly at extreme grazing where upper brow casts ambient shadow
float envOcc = mix(0.45, 1.0, lidClip);

vec3 specRGB = (directSpec + (envLipid * F + envStroma * F0_lipid) * uEnvIntensity) * lidClip * envOcc;
// Output with AdditiveBlending (src=ONE, dst=ONE) -> ZERO white haze over pitch-black pupil!
fragColor = vec4(specRGB, 1.0);
```

> **Alternative when using Three.js `MeshPhysicalMaterial` directly:** Set `color: "#000000"` (black diffuse!), `opacity: 0.0`, **`transparent: true`**, `blending: THREE.AdditiveBlending`, OR simply use a `ShaderMaterial` above (100% deterministic, ~30 ALU ops, eliminates Three.js physical diffuse leak).

### 4.5 Wet Tear Meniscus Ribbon & Nictitating Membrane (Haw)

- **Tear Meniscus (`CatEye_Meniscus_L/R`):**
  - Narrow concave ribbon (`0.35–0.45 mm` high along lower lid rim, flaring subtly to `0.65 mm` near the inner medial caruncle).
  - Shader: **Additive specular-only** (`roughness = 0.018`, `F0 = 0.025`), normal tilted **upward `~28°–38°` toward sky/window** so it catches the signature wet glistening lower-waterline bead observed in `cat_blinking.webm @ 00:06–00:07`! Modulate alpha smoothly to `0.0` at upper lid contact and fade with `pow(1.0 - abs(2.0 * u - 1.0), 0.7)`.
- **Nictitating Third Eyelid (`CatEye_Haw_L/R`):**
  - Curved triangular conjunctival flap nestled behind the medial corner (`0.12 mm` outside inner globe, `0.25 mm` inside cornea).
  - **Rest state:** `5–8%` visible crescent right inside the medial canthus (matches `cat_blinking.webm @ 00:00`).
  - **Animated coupling:** Sweep diagonally upward/outward (`hawExtend: 0.0 → 0.55`) during deep slow blinks and drowsy `Flop_Melt` half-mast moments; retract completely (`0.04`) when alert/chasing toy.
  - **Pigmentation & shader:** Two-zone ramp — **pale rose-pink translucent membrane** (`sRGB #d89694`, `roughness: 0.14`, thin SSS wrap `0.5`) bordered by a **breed-matched `0.4 mm` pigmented leading edge** (`#201512` dark brown/black on Tabby/BSH/Ragdoll/Tuxedo; soft dusty pink `#c97b7e` on pure white/Persian cats!).

### 4.6 Biological Pupil Driver Formula (Rust `wgpu` + JS Preview)

Drive `uPupilDilation` continuously via an **overdamped spring** (realistic cat **constriction τ ≈ 0.35 s** is faster than **dilation τ ≈ 1.1 s**, matching veterinary pupillary light reflex timing!):
```rust
let target_lux_term = 1.0 - smoothstep(0.18, 1.35, scene_key_lux);
let target_arousal = clamp(0.45 * toy_focus + 0.35 * fear_or_play + 0.20 * curiosity, 0.0, 1.0);
let target_dilation = clamp(0.68 * target_lux_term + 0.42 * target_arousal, 0.06, 0.96);
let tau = if target_dilation < pupil_dilation { 0.32 } else { 1.05 };
pupil_dilation += (target_dilation - pupil_dilation) * (1.0 - (-dt / tau).exp());
```

---

## 5. Feline Wet Nose Leather (Rhinarium), Lips & Paw-Pad PBR

### 5.1 Root Fix: Wire `_FURATTR.z` & Split Material Zones

Our pipeline **already computes** `wet_nose = smoothstep(0.0125, 0.0075, d_nose)` in `01_straighten_and_detail_head.py:480`! Instead of leaving `Cat_Body` at uniform matte `roughness: 0.90`, pack a **2-channel dermal PBR mask** (into vertex/texture `BodyData.rgba` or a dedicated `512×512` UV-atlas patch for head/paws):
- `R`: **`skin_nose_mask`** (`0` = fur, `1` = hairless rhinarium leather + lip margins + inner nostrils).
- `G`: **`paw_pad_mask`** (`0` = fur, `1` = metacarpal & digital toe beans!).
- `B`: **`moisture_mask`** (`1.0` inside philtrum groove, lower nostril rim, wet lip edge; `0.55` central rhinarium bridge; `0.15` upper dry haired junction; dynamically multiplied by runtime `uNoseWetness ∈ [0.35, 1.0]` — **drier after napping in sunbeam, wetter after grooming/drinking!**).
- `A`: **`baked_cavity_ao`** (nostril recesses darkened to `0.08`, lip crease `0.35`, paw-pad crevices `0.28`, brow/chin hollows `0.55–0.72`).

### 5.2 Micro-Pebble Cobblestone Normal Map (Deterministic Bake Recipe)

Generate a tileable **`512×512` linear normal + height map (`nose_pebble_nrm.png`)** in Python/Blender (or procedural GLSL/WGSL):
- **Cell frequency:** Real cat nose papillae measure **`~0.25–0.40 mm`** across across a `~10–14 mm` wide rhinarium → **`~30–40` cells across the nose width**!
- **Layer 1 (primary cobblestone domes):** Worley/Voronoi `F2 - F1` ridges (`scale = 34` across nose), shaped via `pow(clamp(edge * 2.2, 0.0, 1.0), 0.55)` so each cell forms a **plump domed cushion** separated by crisp narrow creases (NOT sharp spiky pyramids!).
- **Layer 2 (micro-wrinkles):** Multi-octave value noise (`scale = 110`, amplitude `12%`) breaking perfect Voronoi regularity.
- **Derive tangent normal (`Sobel`, strength `0.85–1.15`) + valley cavity mask (`AO = 0.68 + 0.32 * h`)** stored in `RGB` + `A`.

### 5.3 Wet-Surface Clearcoat + Porosity Shader (GLSL ES 3.00 / WGSL)

Applies physically based wet-surface darkening (**Lagarde, "Water drop" / Dontnod porosity**: thin water film internally reflects diffuse light, lowering effective albedo saturation/brightness!):

```glsl
// Sampled only where skinNoseMask > 0.01 or pawPadMask > 0.01
vec4 dermal = texture(uDermalMask, vUv); // R=nose, G=pawPad, B=moistureZone, A=cavityAO
vec4 pebNH  = texture(uPebbleNormal, vNosePlanarUv * 1.0); // RGB=normal, A=papillaHeight

float wetness = clamp(dermal.b * uNoseWetness, 0.0, 1.0);
// Porosity darkening: wet nose leather gets slightly richer/deeper & more saturated!
float darken = mix(1.0, 0.78, wetness * dermal.r);
baseAlbedo *= darken * mix(0.62, 1.0, pebNH.a) * dermal.a;

// Dual-roughness response: dry papilla tops ~0.48, moist valleys/philtrum ~0.12-0.22
float noseBaseRough = mix(0.50, 0.24, pebNH.a * 0.4 + wetness * 0.6);
// Clearcoat water/mucin film floats smoother over the cobblestone (normal damped 35%!)
float coatWeight = clamp(dermal.r * (0.28 + 0.72 * wetness), 0.0, 0.95);
float coatRough  = mix(0.24, 0.06, wetness);
// Wet mucin IOR ~1.35..1.40 -> F0 ~0.025 (never metallic plastic 0.08!)
vec3  coatNormal = normalize(mix(N_geom, N_pebbled, 0.38));

// Paw pads: slightly thicker dry keratinized pebble leather (roughness 0.58-0.74, coatWeight 0.08)
float padRough = mix(0.74, 0.54, pebNH.a);
roughness   = mix(roughness, noseBaseRough, dermal.r);
roughness   = mix(roughness, padRough, dermal.g);
```

### 5.4 Breed Pigmentation Table (Rhinarium, Eyelid Margin & Paw Pads)

| Breed | Nose Leather Center (`sRGB`) | Nose Rim / Nostril Interior (`sRGB`) | Paw Pads (`sRGB`) | Moisture Specular |
|---|---|---|---|---|
| **Ragdoll / Odd-Eye Persian / Cream-White BLH** | Rose-pink `#d98d90` (subtle pebble darkening `#b86c70`) | Deep coral `#9e4f55` (nares `#2a0f12`) | Soft bubblegum pink `#d68f94` | `coatWeight 0.65–0.90` |
| **Blue-White BSH** | Slate-mauve / dusky plum `#6e5a64` | Charcoal-plum `#3f3138` (nares `#1c1417`) | Mauve-grey `#67545c` | `coatWeight 0.55–0.85` |
| **Ginger / Golden Tabby** | Brick terracotta pink `#c46d58` | Outlined sepia `#6a392e` (nares `#24110e`) | Cinnamon-pink `#b26c5c` | `coatWeight 0.65–0.90` |
| **Tuxedo Longhair** | Pink or black-mottled `#b86c72` + `#2a2426` | Charcoal `#282123` (nares `#120d0e`) | Mottled pink + charcoal | `coatWeight 0.65–0.90` |
| **Seal Point Himalayan** | Dark seal espresso `#2b1e1a` | Velvet black `#160e0d` (nares `#0a0606`) | Deep seal brown `#2f211c` | `coatWeight 0.60–0.85` |
| **Silver Chinchilla** | Brick-rose outlined black `#c87478` | Crisp kohl rim `#1f1c1e` (nares `#120d0e`) | Black / dark charcoal `#282628` | `coatWeight 0.65–0.90` |

> **Geometry upgrade (`HIGH`):** Replace painted dark circles (`02_build_fur_cards_and_photo_coats.py:488–493`) with **real recessed comma-shaped nostril cavities** (3 mm deep) + a thin sculpted **`0.6 mm` philtrum vertical groove** down to the `ω` upper-lip split. Even at 3/4 macro angles, recessed nares catch rim light naturally and hold crisp dark interiors with zero UV stretching.

---

## 6. Thin-Tissue Subsurface Scattering (SSS) for Backlit Ears & Pink Paw Pads

### 6.1 Why Current Ear Glow Fails (`HIGH`)

`build_v3_studio_card.py:1424` computes:
```glsl
gl_FragColor.rgb += vec3(0.18, 0.14, 0.10) * rim * uShellH * (0.50 + 0.90 * vEarSss);
```
This fires **equally whether the ear is front-lit or backlit**, uses muddy brown instead of blood-oxygenated rose/salmon scattering, never accounts for **ear cartilage thickness** (paper-thin `~1.0 mm` at pinna tip/edge vs `~4.5 mm` at concha base), and renders only on the fuzzy shell overlay instead of the ear skin itself.

### 6.2 Real-Time Fast Translucency Model (Barré-Brisebois & Bouchard, GDC 2011)

Per Barré-Brisebois & Bouchard (*Approximating Translucency for a Fast, Cheap and Convincing Subsurface Scattering Look*, Frostbite 2 / GPU Pro 2): when light `L` enters the back of a thin organ (ear pinna or pink toe pad), it diffuses outward roughly along `-L`, perturbed slightly by the surface normal `N` with distortion factor `δ`:

$$\mathbf{H}_t = \operatorname{normalize}(\mathbf{L} + \mathbf{N} \cdot \delta)$$
$$I_{\text{trans}} = \left(\operatorname{sat}(\mathbf{V} \cdot (-\mathbf{H}_t))\right)^{p} \cdot s$$
$$\mathbf{C}_{\text{SSS}} = \left(I_{\text{trans}} + k_{\text{amb}}\right) \cdot \mathbf{T}_{\text{local}} \cdot \mathbf{C}_{\text{light}} \cdot \mathbf{C}_{\text{scatter\_tint}} \cdot \text{shadow}_{\text{back}}$$

Where:
- **`T_local` (`thickness_inv ∈ [0, 1]`):** `1.0` at paper-thin ear edge/tip & thin paw-pad margins, `0.0` on thick skull/torso! (Bake in Blender Cycles using **inverted ambient occlusion** with `Inside = True`, distance `0.015 m` — deterministic, ~5 seconds CPU bake at `512×512`!)
- **`δ` (`distortion`):** `0.32–0.45` for cat ear cartilage (scatters light softly beyond pure silhouette), `0.55` for softer pink paw pads.
- **`p` (`power`):** `2.8–3.6` (broad warm pinna glow without harsh plastic laser spot).
- **`s` (`scale`):** `1.15–1.55` on pale ears, **`0.20–0.38`** on dark melanated ears (Seal Point / Tuxedo!).
- **`C_scatter_tint` (Beer-Lambert blood/tissue spectral absorption, linear!):**
  - Pale pink ears (Ragdoll, Persian, Cream BLH, Calico like `cat_looking_finchen.webm`): **`vec3(0.95, 0.28, 0.22)`** (rich warm rose-coral!).
  - Pigmented warm ears (Ginger/Golden Tabby): **`vec3(0.88, 0.34, 0.16)`** (peach-amber).
  - Cool/dark ears (BSH Blue, Seal Point, Tuxedo): **`vec3(0.45, 0.14, 0.12)`** (subtle muted burgundy, never neon pink!).
  - Pink paw pads (wrap diffuse + thin rim glow): **`vec3(0.92, 0.36, 0.34)`**, `k_amb = 0.08`, `s = 0.45`.

### 6.3 Production WGSL / GLSL Thin-Tissue SSS Function

```glsl
// Evaluates BOTH front-wrap colored penumbra AND backlit thin-tissue translucency!
vec3 evalFelineThinSSS(
    vec3 N, vec3 V, vec3 L, vec3 lightColor, float keyShadow,
    float invThickness,      // 1.0 = thin ear rim, 0.0 = thick body/skull
    float melaninAtten,      // 1.0 = pink skin, 0.22 = dark Seal Point / Tuxedo
    vec3  sssTint            // linear absorption tint (e.g. vec3(0.95, 0.28, 0.22))
) {
    if (invThickness < 0.01) return vec3(0.0);

    // 1. Backlit transmission (Barré-Brisebois & Bouchard GDC 2011)
    const float distortion = 0.36;
    const float power      = 3.0;
    const float ambientSSS = 0.10;
    vec3 H_t = normalize(L + N * distortion);
    float vDotNegH = clamp(dot(V, -H_t), 0.0, 1.0);
    // Do NOT gate backlit SSS by front shadow map — thin ears receive light FROM BEHIND!
    float backTrans = (pow(vDotNegH, power) * 1.40 + ambientSSS) * invThickness;

    // 2. Soft warm shadow-terminator wrap on front side (eliminates hard clay ear edge!)
    float ndl = dot(N, L);
    float wrapDiff = max(0.0, (ndl + 0.45) / 1.45) - max(0.0, ndl);
    float frontWrap = wrapDiff * 0.42 * invThickness * mix(0.35, 1.0, keyShadow);

    // Modulate by internal ear-vein / melanin attenuation (subtle blood vessels in macro!)
    return lightColor * sssTint * (backTrans + frontWrap) * melaninAtten;
}
```

> **Desktop `wgpu` enhancement:** On `wgpu`, evaluate `evalFelineThinSSS` for **BOTH** the directional key window light **AND** the rim/back light (`rimLight`), plus multiply ear inner skin `baseAlbedo` subtly by a low-frequency capillary vein tint (`±6%` red shift) for living macro close-ups. **Zero extra render targets!**

---

## 7. Physically Plausible Interior Lighting, Procedural Window IBL & White-Cat Chalkiness Fix

### 7.1 Physics of Why White Cats Look Like Chalk (and Exact Fix)

White fur looks like chalk whenever **three failures stack together** — all three are active in our v3 studio (`HIGH`):

1. **Albedo clipping above physical limits:** `05_persian_oddeye.png` hits **`sRGB 254–255` (linear `0.99–1.00`)**. Real white cat fur is actually a *multi-scattering volume of semi-translucent keratin tubes* whose macro-diffuse albedo sits closer to **`sRGB 205–228` (linear `0.61–0.77`)**, with warm ivory-cream undertones in shadow crevices! At `1.00` reflectance, bounce light multiplies toward infinity and blows out every surface normal facing *any* fill light.
2. **Low key-to-fill lighting ratio:** Our current `Studio Day` preset throws:
   - `sunLight = 1.82` (front-right `1.65, 2.55, 1.55`)
   - `hemi = 0.58` (sky `#eef4ff` + ground `#9a7d60` — **fills ALL crevices evenly!**)
   - `faceFill = 0.34` (**dead-on frontal**, erasing cheek, nose-wing, and chin shadows!)
   - `rimLight = 0.92`
   - `envI = 0.52` (on bright `RoomEnvironment` white walls!)
   - `sheen = 0.54` pure white grazing layer on top!
   Result: shadow side irradiance ≈ **`0.58*0.5 + 0.34 + 0.52*0.6 ≈ 0.94`** vs lit side ≈ **`1.82 + 0.94 ≈ 2.76`** — an effective **2.9:1 raw ratio** that `ACESFilmic` + `1.00` albedo crushes down to **`1.6:1` rendered (`p10=190 → p99=237`)**!
3. **Zero cavity / ambient occlusion:** Neck folds, under-chin hollow, behind whisker pads, inner ear bowls, and between toes receive the exact same `hemi` + `envI` irradiance as the sun-struck forehead!

**Corrected PBR Albedo Ceiling Table (All 9 Breeds, Target Linear / sRGB):**

| Coat Zone / Breed | Current v3 `p90` (`sRGB`) | Target Lit White/Base (`sRGB` / Linear) | Target Crevice/Dark (`sRGB` / Linear) | Sheen Color / Strength |
|---|---|---|---|---|
| Pure white fur (Persian, BSH mask, Ragdoll bib) | `242–255` (**blown**) | **`214–226`** (`0.67–0.76`) | **`172–190` warm/cool grey** (`0.41–0.52`) | Warm ivory `#ede6dc`, `0.28` (was `0.54` white!) |
| Cream-White BLH | ~`238–252` | **`212–222`** (`0.66–0.73`) | **`165–182`** (`0.38–0.47`) | Cream `#e8d5b8`, `0.30` |
| Silver Chinchilla | ~`242–255` | **`208–220`** (`0.63–0.71`) | **`128–150` tipped** (`0.22–0.31`) | Cool silver `#d8deea`, `0.32` |
| Blue-White BSH blue | `93–115` | **`82–104`** (`0.08–0.14`) | **`48–62`** (`0.03–0.05`) | Slate `#9aa6b8`, `0.26` |
| Tuxedo black / Seal dark | ~`30–40` (crushes!) | **`44–56`** (`0.025–0.040`) | **`32–40`** (`0.015–0.022`, Lagarde floor!) | Cool sheen `#7e889a`, `0.34` |
| Ginger / Golden Tabby | `207` (good!) | **`185–208`** (`0.48–0.63`) | **`52–82`** (`0.03–0.08`) | Warm gold `#dfc094`, `0.28` |

> **Rule (`HIGH`):** Always check `05_persian_oddeye` & `02_bsh_blue_white` in renders: healthy white-cat fur should show **`p10 ≤ 135`, `p50 ≈ 180–200`, `p90 ≈ 225–238`, `p99 ≤ 246`** (spread **`≥ 95 sRGB levels`**, matching real lit white fur in `cat_looking_finchen.webm` & `cat_looking_lotti.webm`!).

### 7.2 Re-Engineered Interior Window Lighting Rig (3 Presets, Fixes `rimLight` Bug!)

Model the room like a **real cozy daylight apartment next to one tall window** — side-key (`45°–60°` azimuth, `32°–42°` elevation), minimal frontal fill (**zero dead-on flat `faceFill`!**), rich warm oak floor bounce, and asymmetric cool sky fill:

| Preset | Key Window Light (Shadow-casting) | Hemisphere / Sky+Floor Bounce | Back Rim Light (**NOW updated!**) | Frontal Fill | Env IBL (`envI`) | Backdrop / Linen Mat (`sRGB`) | Key:Fill Ratio |
|---|---|---|---|---|---|---|---|
| **Daylight Window** (`10:30`) | `#fff4e2`, **`I = 2.85`**, pos `[2.15, 2.05, 1.15]` (~55° side-key!), `PCFSoft` / PCSS `2048²` | Sky `#bdd4f2` / Floor `#6f5339`, **`I = 0.28`** | `#dceaff` (cool sky rim), **`I = 0.55`**, pos `[-1.85, 1.35, -1.35]` | **`0.08`** (nearly off!) | **`0.32`** | BG `#b6aa9c`, Mat `#c8beaf` (drop blinding white mat!) | **~6 : 1** |
| **Golden Hour** (`17:30`) | `#ff9d4d`, **`I = 3.40`**, pos `[2.85, 1.10, 0.85]` (low raking sun!), warm ear SSS lights up! | Sky `#6f88b8` / Floor `#7d4d2c`, **`I = 0.20`** | `#ffd199`, **`I = 0.85`**, pos `[-2.10, 1.15, -1.45]` | **`0.04`** | **`0.22`** | BG `#7b614e`, Mat `#9c8572` | **~9 : 1** |
| **Evening Lamp** (`21:30`) | Warm desk lamp `#ffbe78`, **`I = 2.10`**, pos `[1.55, 1.65, 1.25]` | Sky `#24324d` / Floor `#33251c`, **`I = 0.14`** | Cool moon window `#7ea4e0`, **`I = 0.62`**, pos `[-1.75, 1.50, -1.30]` (fixes warm-rim bug!) | **`0.05`** | **`0.18`** | BG `#1c212e`, Mat `#353238` | **~7 : 1** |

- **Why this single change transforms realism:** Side-key at `~55°` azimuth creates a **Rembrandt/cheek modeling shadow** across the white cat's muzzle bridge, under the brow fur overhang, and under the chin — instantly revealing bone volume without changing a single vertex!
- **Darken the studio mat (`#c8beaf`, `roughness: 0.96`)** so individual paw contact shadows pop sharply instead of vanishing against near-white linen.

### 7.3 Procedural High-Contrast Interior Window IBL (Replaces Blurred `RoomEnvironment`)

Replace `RoomEnvironment()` + blurred `pmrem.fromScene(envScene, 0.025)` with a **dual-purpose procedural HDR studio/room cubemap** (`512×512×6` HDR `Float16` on `wgpu` / `PMREM` with `sigma = 0.0` on cornea & `0.03` on fur/oak):
1. **Interior shell:** Dark matte walls (`linear 0.08–0.14`, NOT bright white!), darker lower oak floor bounce (`0.16, 0.11, 0.07`), dim warm ceiling (`0.09`). *Dark interior walls preserve deep velvet shadow pockets in cat eyes and fur!*
2. **Primary Window (Sharp Catchlight #1):** Mullioned `2×2` tall rectangular window softbox at `[+3.2, +2.6, +3.6]` (`luminance = vec3(14.0, 13.4, 12.2)`) with **dark `8 cm` window mullions** separating panes — when reflected on the cat's convex corneal dome, a **tiny mullioned window reflection** screams *real photograph* instantly!
3. **Secondary Bounce Fill Card (#2):** Soft cool sky fill panel at `[-4.2, +1.8, +2.8]` (`luminance = vec3(2.8, 3.3, 4.2)` — `5×` dimmer than primary window, creating crisp asymmetrical catchlight hierarchy!).
4. **Warm Backlight Strip (Ear SSS cue):** High narrow skylight/doorway slit at `[-2.2, +2.5, -4.0]` (`luminance = vec3(5.5, 4.8, 3.9)`).
5. **Two-sampling rule (`HIGH`):** Sample **sharp unblurred cubemap mip 0** (`sigma = 0.002`) for `CatEye_Cornea` and `CatEye_Meniscus`, and **cosine-convolved diffuse SH / blurred PMREM** for `Cat_Body` and `oak floor`! (Eliminates the smeared cornea catchlight without adding noise to rough fur.)

### 7.4 Tone Mapping: AgX vs ACES Filmic vs Khronos PBR Neutral

Verified directly inside this VM's `three_bundle/node_modules/three/build/three.module.js` (**Three.js `0.188.0`**, line `495`): all three (`ACESFilmicToneMapping`, `AgXToneMapping`, `NeutralToneMapping`) are built into Three.js `0.188.0`!

| Tone Mapper | Highlight Desaturation | Hue Stability (Amber/Orange Iris, Ginger Fur, Pink Ears) | Contrast / White-Cat Rendering | Availability |
|---|---|---|---|---|
| **ACES Filmic** (current `build_v3_studio_card.py:577`) | Moderate-aggressive; clips hard shoulders | **Skews!** Bright orange/amber irises shift toward harsh yellow-lime; reds shift pink/orange; bright blues drift purple (`HIGH`, community + Blender 4 color studies) | Baked `/ 0.6` pre-exposure + steep toe crushes dark fur (`Tuxedo`) while flattening bright white fur (`190–237`) | Built-in Three.js `0.188.0` |
| **AgX (Base)** | **Camera-like smooth path-to-white** (matches ARRI film roll-off) | **Zero skew!** Copper/amber irises stay rich warm amber into highlights; pink backlit ears stay natural rose-coral; blue Ragdoll eyes stay pure sapphire | Base contrast looks *slightly* flat out-of-the-box without a Look transform (`discourse.threejs.org #60609`) | Built-in `THREE.AgXToneMapping` (`three.module.js:495`) |
| **AgX + Mild Punchy Look** (**RECOMMENDED!**) | Camera-like smooth roll-off | **Zero skew** + rich natural iris & pink-nose vibrancy | ASC-CDL power (`1.18–1.28`) & saturation (`1.18–1.25`) restores crisp studio contrast **without** clipping white fur or crushing black cats! | **Native WGSL post-pass** in Rust `wgpu` + tiny custom chunk / `EffectComposer` pass in WebGL2! |
| **Khronos PBR Neutral** | Gentle compression above `0.76` | Exact texture color match (intended for e-commerce) | Lowest cinematic punch; white cats still need strong key:fill ratio | Built-in `THREE.NeutralToneMapping` |

#### Exact `AgX` + Mild Punchy Look Implementation (WGSL for Rust `wgpu` — verified vs `three.module.js:495` & Benjamin Wrensch MIT Minimal AgX!)

```wgsl
// Exact constants matching Three.js 0.188.0 three.module.js:495 (Blender 4/5 AgX)
// + Benjamin Wrensch Minimal AgX ASC-CDL Look (power/sat tuned mildly for photoreal fur & skin)
const LINEAR_SRGB_TO_REC2020 = mat3x3<f32>(
    vec3<f32>(0.6274, 0.0691, 0.0164),
    vec3<f32>(0.3293, 0.9195, 0.0880),
    vec3<f32>(0.0433, 0.0113, 0.8956),
);
const LINEAR_REC2020_TO_SRGB = mat3x3<f32>(
    vec3<f32>( 1.6605, -0.1246, -0.0182),
    vec3<f32>(-0.5876,  1.1329, -0.1006),
    vec3<f32>(-0.0728, -0.0083,  1.1187),
);
const AGX_INSET = mat3x3<f32>(
    vec3<f32>(0.856627153315983,  0.137318972929847,  0.11189821299995),
    vec3<f32>(0.0951212405381588, 0.761241990602591,  0.0767994186031903),
    vec3<f32>(0.0482516061458583, 0.101439036467562,  0.811302368396859),
);
const AGX_OUTSET = mat3x3<f32>(
    vec3<f32>( 1.1271005818144368, -0.1413297634984383,  -0.14132976349843826),
    vec3<f32>(-0.11060664309660323, 1.157823702216272,   -0.11060664309660294),
    vec3<f32>(-0.016493938717834573,-0.016493938717834257, 1.2519364065950405),
);

fn agx_default_contrast_approx(x: vec3<f32>) -> vec3<f32> {
    let x2 = x * x;
    let x4 = x2 * x2;
    return 15.5 * x4 * x2
         - 40.14 * x4 * x
         + 31.96 * x4
         - 6.868 * x2 * x
         + 0.4298 * x2
         + 0.1191 * x
         - vec3<f32>(0.00232);
}

fn agx_punchy_look(val_in: vec3<f32>, power: f32, sat: f32) -> vec3<f32> {
    // Full Wrensch "Punchy" is power=1.35, sat=1.40; fur/skin prefers milder 1.22, 1.20!
    var v = pow(max(val_in, vec3<f32>(0.0)), vec3<f32>(power));
    let luma = dot(v, vec3<f32>(0.2126, 0.7152, 0.0722));
    return clamp(vec3<f32>(luma) + sat * (v - vec3<f32>(luma)), vec3<f32>(0.0), vec3<f32>(1.0));
}

fn agx_tonemap(linear_srgb: vec3<f32>, exposure: f32) -> vec3<f32> {
    let agx_min_ev: f32 = -12.47393;
    let agx_max_ev: f32 =   4.026069;
    var c = max(linear_srgb * exposure, vec3<f32>(0.0));
    c = LINEAR_SRGB_TO_REC2020 * c;
    c = AGX_INSET * c;
    c = max(c, vec3<f32>(1e-10));
    c = clamp((log2(c) - vec3<f32>(agx_min_ev)) / (agx_max_ev - agx_min_ev), vec3<f32>(0.0), vec3<f32>(1.0));
    c = agx_default_contrast_approx(c);
    c = AGX_OUTSET * c;
    c = pow(max(c, vec3<f32>(0.0)), vec3<f32>(2.2));
    // Apply mild Punchy look in linear display space (Wrensch MIT; tuned for natural fur/eyes)
    c = agx_punchy_look(c, 1.22, 1.20);
    c = LINEAR_REC2020_TO_SRGB * c;
    return clamp(c, vec3<f32>(0.0), vec3<f32>(1.0));
}
```
> **Note on WGSL matrix column order (`MED`):** WGSL `mat3x3<f32>(v0, v1, v2)` is **column-major** — identical to GLSL `mat3(v0, v1, v2)` in Three.js `three.module.js:495`, so the column vectors transfer **1:1 without transposing!** Note that in Wrensch's original GLSL, `agxLook` ran *before* `agxOutset`/`pow(2.2)` in log-encoded space — running `agx_punchy_look` *before* `AGX_OUTSET` (`power=1.25, sat=1.22`) matches Blender 4/5 AgX `"Medium High Contrast"` / `"Punchy"` even more closely! Verify via side-by-side macbeth/cat test in Step 8.
> **In WebGL2:** Switch immediately from `THREE.ACESFilmicToneMapping` to **`THREE.AgXToneMapping`** (`toneMappingExposure = 1.08`), and optionally apply `agxLook(1.22, 1.20)` inside a lightweight post-pass (or bake slight `0.06` S-curve contrast in Blender match).

### 7.5 Contact Shadows & Micro-AO Architecture

1. **Baked Vertex/Texture Macro+Micro AO (`1024×1024`, Blender Cycles `AO` bake, 64 samples, `distance = 0.08 m`):**
   - **Brow overhang + orbital eye socket:** `0.42–0.62` (instantly seats eyeballs *deep inside* the skull!).
   - **Under chin / jaw / neck ruff crease:** `0.38–0.58` (separates plush chin from white chest!).
   - **Nostrils / philtrum / `ω` mouth fold:** `0.10–0.42`.
   - **Inner ear concha ridges / Henry's pocket:** `0.35–0.60`.
   - **Axillae (armpits), groin, inter-toe spaces:** `0.28–0.52`.
   - **CRITICAL:** Multiply **indirect/IBL/hemi diffuse** by `AO` (`specAO = computeSpecularAO(NdotV, AO, roughness)` per Lagarde/Jimenez — **NOT** blindly zeroing direct sunlight on curved surfaces!).
2. **4-Paw + Belly Dynamic Ground Contact AO (WebGL2 + `wgpu`, ~10 ALU ops!):**
   - Replace the single static `0.46×0.58 m` oval decal with **analytical capsule/ellipsoid occlusion** evaluated right inside the **floor & linen mat fragment shader**! Pass the **5 live world positions** (`FL`, `FR`, `HL`, `HR` paw centers + `chest/belly` midpoint, updated from skeleton bones each frame!):
   ```glsl
   // Evaluated inside floor/mat fragment shader — ZERO extra draw calls, moves with EVERY step & loaf!
   float sphereContactAO(vec3 pFloor, vec3 pCenter, float radius, float heightSoft) {
       vec3 d = pFloor - pCenter;
       float h = max(pCenter.y, 0.002);
       float fall = exp(-dot(d.xz, d.xz) / (2.0 * radius * radius + h * h * 1.4));
       float contact = 1.0 - smoothstep(0.0, heightSoft, h);
       return fall * contact;
   }
   // Sum: 4 tight dark pawAO blobs (r=0.022 m, heightSoft=0.065 m, max darkening 0.72)
   //    + 1 soft wide bellyAO (r=0.095 m, heightSoft=0.18 m, max darkening 0.45)!
   ```
   - When a paw **lifts** during a walk step, its contact dot softens and shrinks smoothly; the instant it **plants**, a crisp dark crease hugs the toe beans! When the cat **loafs / naps (`Flop_Melt`)**, the belly contact AO darkens cleanly against the rug!
3. **Desktop `wgpu` Screen-Space Upgrade (`MED`):**
   - Half-resolution **XeGTAO** (Jimenez et al. 2016) or 8-tap horizon AO pass across depth + normals (`~0.35 ms` on office iGPU, `< 0.1 ms` dGPU) catches inter-paw self-occlusion, tail-on-haunch shadow, and chin-to-floor AO during eating/drinking!
   - **High-resolution shadow map:** `2048×2048` tight frustum (`±0.65 m` around cat, NOT `±2.2 m`! — **11.5× higher texel density** = **`0.63 mm/texel`**, crisp enough for ear, muzzle, and **brow-overhang shadows across the cat's eyes!**).

---

## 8. Texture Budget, Phased Implementation & Proof Gates

### 8.1 Asset & Memory Budget

| Asset | Resolution | Format (Desktop `wgpu` / WebGL2) | Size (Desktop / Web) | Purpose |
|---|---|---|---|---|
| `iris_<id>_albedo` (×5) | `512²` / `256²` | BC7 KTX2 / WebP | ~`1.1 MB` / ~`90 KB` | Pupil-free annular radial iris fibers (no baked slit/AO!) |
| `iris_<id>_data` (×5) | `512²` / `256²` | BC7 / PNG | ~`1.1 MB` / ~`120 KB` | `R`=height, `G`=caustic mask, `B`=limbus, `A`=flecks |
| `nose_pebble_nrm` (shared) | `512²` / `256²` | BC5 / PNG | ~`260 KB` / ~`75 KB` | Cobblestone rhinarium papillae normal + height (`A`) |
| `dermal_mask` (per archetype) | `512²` / `512²` | BC7 / PNG | ~`260 KB` / ~`45 KB` | `R`=nose, `G`=pawPad, `B`=moisture, `A`=cavityAO |
| `thickness_inv` (per archetype) | `512²` / `256²` | BC4 / PNG | ~`130 KB` / ~`20 KB` | Inverted Cycles AO (`dist=0.015 m`) for ear/paw SSS |
| `room_window_hdr` (procedural) | `512²×6` / `256²×6` | BC6H / gen at load | ~`1.5 MB` / `0 KB` | Crisp mullioned-window HDR IBL (sharp mip 0 catchlight!) |
| **Total New Eye+Skin+IBL** | — | — | **`~4.35 MB`** / **`~350 KB`** | **+4 draw calls/cat** (2 eyes + 2 corneas + 2 haw + 2 menisci instanced/batched) |

### 8.2 Phased Implementation Order (Highest Visual ROI First)

1. **P0 (Immediate, <1 hour, massive leap):**
   - Fix `CatEye_Cornea` milky bug (`opacity: 0.14` → pure specular-only Fresnel additive shader).
   - Drop `emissiveIntensity: 0.20` → `0.0`; switch `05_persian_oddeye` / `02_bsh_blue_white` / `01_ragdoll` white albedo ceiling to **`sRGB 214–226`**; fix `rimLight` bug in `TIMES` presets.
   - Switch WebGL2 to `THREE.AgXToneMapping`, apply **Daylight Window 6:1 rig**, darken studio mat to `#c8beaf`, tighten shadow frustum `±2.2 m → ±0.65 m` (`0.63 mm/texel`!).
2. **P1 (Eye Life):**
   - Re-author 5 pupil-free annular iris albedo + data maps.
   - Deploy refraction (`IOR = 1.376`, ACD `~4.1 mm`) + dynamic slit-to-round pupil SDF + radial fiber compression + caustic crescent + dynamic upper-lid shadow + subtle tapetum lucidum.
   - Add smooth un-decimated `1024`-tri cornea + procedural mullioned-window HDR cubemap (`sigma = 0` for eyes!) + lower **wet tear meniscus** ribbon + medial **nictitating membrane (haw)**.
3. **P2 (Tactile Skin & Backlit Ears):**
   - Sculpt recessed `3 mm` nostril cavities + philtrum groove in Blender archetype.
   - Wire `wet_nose` / `dermal_mask` + `nose_pebble_nrm` + moisture-reactive clearcoat (`IOR ~1.38`).
   - Bake `thickness_inv` map in Cycles and wire `evalFelineThinSSS` for rose-pink backlit ears & warm paw pads.
4. **P3 (Grounding & Desktop `wgpu` Parity):**
   - Replace static oval contact shadow with 5-point bone-driven floor shader contact AO (`FL/FR/HL/HR + belly`).
   - Port `agx_tonemap` (with mild Punchy look `1.22 / 1.20`), `eye_inner.wgsl`, `eye_cornea.wgsl`, and half-res **XeGTAO** to Rust `wgpu`.

### 8.3 Objective Automated Visual Proof Gates

| Check | Metric / Test | Pass Bar |
|---|---|---|
| White-cat non-chalkiness | Center-crop `03_front_persian_exact` sRGB luminance percentiles | **`p90 - p10 ≥ 75` sRGB levels**, **`p99 ≤ 246`**, zero clipped white patches |
| Pupil blackness & cornea clarity | Mean luminance inside pupil core (away from catchlight) | **`≤ 8 / 255` sRGB** (vs washed grey from `opacity: 0.14`) |
| Catchlight sharpness | FWHM of primary window reflection on cornea in macro shot | Sharp crisp mullioned rectangle; **zero visible polygon facets** |
| Pupil dilation sweep | Render `d = 0.08`, `d = 0.50`, `d = 0.92` macro sequence | Area expands smoothly **`≥ 10×`** (`135×` max), rounded slit poles, fibers compress cleanly |
| Backlit ear SSS test | Golden Hour camera facing sun behind cat's ears | Clear warm rose/peach translucency on thin outer ear margins; **zero glow when front-lit!** |
| Wet nose macro test | 3/4 macro nose shot with window key | Distinct cobblestone micro-specular glints on lower nostril rim & philtrum (`roughness` visibly glossy vs dry cheek fur) |
| Paw grounding test | Side walk frame + Loaf frame | Dark contact crease directly under planted pads, softens cleanly when lifted mid-stride |

---

## 9. Primary Sources Referenced

- Kim, D. et al. (2026). *Anterior Segment Measurements in Normal Cats Using Ultrasound Biomicroscopy.* **Vet. Sci.** 13(1):50. [PMC12846405](https://pmc.ncbi.nlm.nih.gov/articles/PMC12846405/)
- Keratometry in normal domestic cats (*n*=73). [PMC8437713](https://pmc.ncbi.nlm.nih.gov/articles/PMC8437713/)
- Ultrasonic biometry / axial length & ACD in live cats. [PubMed 9492923](https://pubmed.ncbi.nlm.nih.gov/9492923/)
- Banks, M. S. et al. (2015). *Why do animal eyes have pupils of different shapes?* **Science Advances**. [PMC4643806](https://pmc.ncbi.nlm.nih.gov/articles/PMC4643806/)
- Tutchenko, L. et al. *The refractive index of the human cornea: A review.* **Contact Lens & Anterior Eye**. [PubMed 31064697](https://pubmed.ncbi.nlm.nih.gov/31064697/)
- American Academy of Ophthalmology — *What is the refractive index of the cornea?* [AAO PDF](https://www.aao.org/Assets/468fe105-c007-4ec5-bcca-745d761caff4/637153836588370000/rs3u-pdf?inline=1)
- Reflective properties of the cat tapetum lucidum. [PMC1395665](https://pmc.ncbi.nlm.nih.gov/articles/PMC1395665/)
- Rhinarium skin morphology & epidermal innervation. [PubMed 33368477](https://pubmed.ncbi.nlm.nih.gov/33368477/) & [CFA 2025](https://cfa.org/cat-talk/inside-the-cats-nose/)
- Nictitating membrane musculature in the cat. [PubMed 8569157](https://pubmed.ncbi.nlm.nih.gov/8569157/)
- Jimenez, J. (2013). *Next Generation Character Rendering.* [iryoku.com](https://www.iryoku.com/stare-into-the-future/)
- Barré-Brisebois, C. & Bouchard, M. (2011). *Approximating Translucency for a Fast, Cheap and Convincing Subsurface Scattering Look.* **GDC 2011 / GPU Pro 2** ([blog](https://colinbarrebrisebois.com/2011/03/07/gdc-2011-approximating-translucency-for-a-fast-cheap-and-convincing-subsurface-scattering-look/), [Zucconi breakdown](https://www.alanzucconi.com/2017/08/30/fast-subsurface-scattering-1/))
- Lagarde, S. (2014). *DONTNOD Physically based rendering chart for Unreal Engine 4.* [seblagarde.wordpress.com](https://seblagarde.wordpress.com/2014/04/14/dontnod-physically-based-rendering-chart-for-unreal-engine-4/)
- Wrensch, B. (2023/2025). *Minimal AgX Implementation (MIT).* [IOLITE](https://iolite-engine.com/blog_posts/minimal_agx_implementation)
- Three.js `0.188.0` exact `tonemapping_pars_fragment` inspected locally in `scratch/three_bundle/node_modules/three/build/three.module.js:495`.
