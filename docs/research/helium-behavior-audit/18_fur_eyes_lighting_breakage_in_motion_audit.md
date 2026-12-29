# 18 — Fur, Eyes, Shadows & Lighting Breakage in Motion & 360° Orbit Audit

- **Scope:** Read-only forensic audit of shader, lighting, shadow, fur, and eye artifacts that break realism specifically when the cat moves (`Walk_*`, `Turn_Step`, `Eat_Drink`, `Flop_Melt`, head turns, fast stops) or the user orbits 360°.
- **Repo untouched:** Zero edits made inside `<REPO_ROOT>`.
- **Files inspected:**
  - `crates/cat-desktop/src/shaders/cat.wgsl` (252 lines)
  - `crates/cat-desktop/src/shaders/room.wgsl` (125 lines)
  - `crates/cat-desktop/src/shaders/shadow.wgsl` (41 lines)
  - `crates/cat-desktop/src/renderer.rs` (1694 lines)
  - Supporting desktop checks: `crates/cat-desktop/src/assets.rs`, `crates/cat-desktop/src/game.rs`, `crates/cat-desktop/src/room_3d.rs`, `crates/cat-desktop/src/skeleton.rs`
  - `scratch/build_v3_studio_card.py` (1786 lines) & `scratch/cat_3d_build/v3_cat_studio/v3_cat_meta.json`
  - Inspected frames: `scratch/verify_v3/01_front_bsh_exact.png`, `05_bsh_macro_fixed.png`, `07_bsh_walk_fixed.png`, `07_orbit_back_unobstructed.png`, `08_tabby_walk_fixed.png`

---

## 1. Visual Evidence Confirmed in Inspected Frames

| Frame | Observed Motion / Orbit Failure | Confidence | Linked Bug IDs |
| --- | --- | --- | --- |
| `01_front_bsh_exact.png` | Bright white floating speck/spike on left inner ear; flat/hazy copper irises with weak pinpoint catchlights; fuzzy shell halo on left shoulder; near-invisible paw contact shadows on white linen mat | `HIGH` | `MRE-04`, `MRE-09`, `MRE-13`, `MRE-15` |
| `05_bsh_macro_fixed.png` | Visible 4-shell fuzzy halo / stair-stepped edges on neck & shoulders (`SwiftShader` branch); milky grey haze across iris & pupil; sharp dark creases/white ear-card specks at inner ear ridges | `HIGH` | `MRE-01`, `MRE-04`, `MRE-09`, `MRE-13` |
| `07_bsh_walk_fixed.png` | All 4 paws appear to float above the linen mat (almost zero cast/contact shadow under toes); side profile loses eye catchlights; sharp crease bulge at chest/neck fold; dim spot/gap on left flank | `HIGH` | `MRE-01`, `MRE-07`, `MRE-09`, `MRE-14`, `MRE-15` |
| `07_orbit_back_unobstructed.png` | Dark Ragdoll tail shows mottled, blotchy transparent alpha overlap patches (unsorted 597-card single mesh); oak floor behind cat blows out into a flat white rectangle during rear orbit | `HIGH` | `MRE-04`, `MRE-12`, `MRE-16` |
| `08_tabby_walk_fixed.png` | Distinct dark diamond/square shading patches on flexing front-left elbow and hind-left hock; harsh chest/neck crease; paws float with almost zero grounded shadow directly under pads; tail curved upward with stiff un-drooped fur | `HIGH` | `MRE-02`, `MRE-03`, `MRE-07`, `MRE-09`, `MRE-18` |

> **Note on `08_tabby_walk_fixed.png` elbow/hock dark diamonds (`MED`):** Exact split between mesh weighting/UV pinch (`03_morphs_rig_and_breed_gaits.py`, audited by `@he20-skinning-deform`) and `PCFSoftShadowMap` self-shadow acne / flipped normal shading (`bodyMesh` `castShadow = true, receiveShadow = true`, `normalBias = 0.010`) requires toggling `receiveShadow = false` in a 1-frame repro to isolate percentages.

---

## 2. Executive Bug Index (WGSL/Rust Desktop + GLSL/Three.js Web)

| ID | Sev | Area | Platform | Root Defect Summary |
| --- | --- | --- | --- | --- |
| `MRE-01` | P0 | Fur Shells | GLSL + WGSL | Extrusion runs **before** morph/skin in Three.js; sparse 4–10 linear shells stair-step & fan open on flexing legs/neck; far-leg outer shells draw over near-leg inner shells |
| `MRE-02` | P0 | Fur Gravity | GLSL | Static bind-space `vec3(0, -0.0018, -0.0007)` droop rotates **with every bone** — tail curls, head lowers, or cat flops -> fur droops sideways/upward/forward |
| `MRE-03` | P0 | Fur Inertia | GLSL + WGSL | Zero velocity/angular-velocity/spring-damper uniform (`fur_params.w` uploaded in Rust but dead in WGSL); fur is rigid cast plastic during fast turns, stops, and walks |
| `MRE-04` | P0 | Fur Cards | GLSL + Rust | Single merged 597-card `SkinnedMesh` (`depthWrite: false`) has zero per-card camera-distance sorting -> 360° orbit popping/mottling; `assets.rs` misclassifies cards as opaque `Body` |
| `MRE-05` | P0 | Fur Aliasing | WGSL | `fur_strand_density` uses un-filtered `uv * 280.0` hash cells + hard `step()` + `ALPHA_BLENDING` + `depth_write: true` + `alpha_to_coverage: true` triple conflict |
| `MRE-06` | P0 | Shadow Swim | WGSL + GLSL | Un-snapped ortho shadow frustum (`3.6 m` / `1024 px` = `3.52 mm/texel` in Rust; fixed origin `4.4 m` / `512 px` = `8.6 mm/texel` in SwiftShader) boils/crawls as cat walks |
| `MRE-07` | P0 | Peter-Panning | WGSL + GLSL | Double bias in Rust (`DepthBiasState{2, 2.0}` + shader `0.0025 * 8.3 m = 20.8 mm`) and `normalBias = 0.010` (`1 cm`) in Three.js detach paw shadows completely |
| `MRE-08` | P0 | Eye Fog | GLSL + WGSL | Cornea uses white diffuse `color: "#ffffff", opacity: 0.14` (GLSL) and `alpha = 0.07 + fresnel*0.24` milky veil (WGSL), fogging pupils/irises especially on head turns |
| `MRE-09` | P0 | Catchlights | GLSL + WGSL | Catchlights rely on 2 tiny static `+Z` PMREM planes (GLSL) or hardcoded `fill_l` pinpoint `pow(..., 280)` (WGSL), vanishing on head turn/profile and ignoring time-of-day |
| `MRE-10` | P1 | Eye Depth | GLSL + WGSL | Iris has zero cornea refraction parallax, zero upper-eyelid AO shadow, zero pupil dilation, and unshadowed self-lit floors (`0.62` WGSL / `emissiveIntensity: 0.20` GLSL) |
| `MRE-11` | P1 | Texture Mips | WGSL + GLSL | Desktop creates ALL textures with `mip_level_count: 1`, samples cat at hardcoded `MIP 0`, anisotropy = `1`; Three.js uses `anisotropy = 1` and lossy JPEG Q84 normal map |
| `MRE-12` | P1 | Rear Specular | GLSL | `RoomEnvironment` un-blurred `7.5`-intensity softbox window reflects directly off `roughness: 0.42` oak floor into rear orbit camera -> blinding white floor blowout |
| `MRE-13` | P1 | Ear/Card Mask | GLSL | `earMask` forces `0.78` cream over cards (`01_front_bsh_exact.png` white ear spike); `silCard` uses transferred body `vNormal` instead of card normal; `renderOrder = 6` cornea hazes over cards |
| `MRE-14` | P1 | Contact AO | GLSL + WGSL | Three.js uses 1 faint static oval blob (`0.36` max alpha) glued to `catGroup`; desktop has ZERO paw contact shadow blob & unshadowed `0.58` ambient floor |
| `MRE-15` | P1 | Ground Height | Rust + GLSL | Cat walks past rug/mat radius (`0.74 m` Rust -> anchors at `0.83–0.89 m`; `0.92 m` Three.js -> walks to `1.22–1.55 m`) at constant mat height -> floats `6–11 mm` off oak floor |
| `MRE-16` | P1 | Coplanar Z | GLSL | 4 stacked floor discs separated by `1 mm` (`y = 0.006, 0.007, 0.008, 0.009`), top 3 transparent with default `renderOrder = 0` -> orbit draw-order popping |
| `MRE-17` | P1 | HDR Blend | WGSL + GLSL | `aces_filmic` runs inside transparent shaders **before** alpha blending into sRGB targets -> non-linear dark hair halos & crushed cornea highlights over bright vs dark coats |
| `MRE-18` | P1 | Fur Sheen/Nrm | WGSL + GLSL | Isotropic Blinn-Phong sheen (`cat.wgsl:243`); `dpdx/dpdy` TBN unguarded (`cat.wgsl:182-191`); no `front_facing` flip (`cat.wgsl:148`); `Tail1` non-uniform scale without normal matrix (`build_v3_studio_card.py:1664`); mismatched `Lambert` shells vs `Physical` body |
| `MRE-19` | P2 | Depth Order | WGSL + GLSL | `cat_fur` writes depth **before** `cat_cornea` (`renderer.rs:590-617`), punching depth holes into cornea/eyelids/whiskers; `shadow_static` uses `Face::Front` culling |
| `MRE-20` | P2 | Orbit Clip | Rust | `game.rs:278-282` allows `cam_distance` up to `2.85 m` with zero clamping against room walls (`1.55–2.15 m`) -> 360° orbit clips outside solid plaster walls |

---

## 3. Line-Cited Motion & Orbit Bug Catalog + Drop-In Fix Specs

### `MRE-01` — Fur Shell Stair-Stepping, Un-Morphed Extrusion & Cross-Limb Draw-Order Inversion (`P0`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:1383` — `const count = isSoftwareGl ? 4 : 10;`
  - `scratch/build_v3_studio_card.py:1399-1407` — `#include <begin_vertex>` injects `transformed += objectNormal * (uShellH * vFurLen * 0.0068 * uFurScale);`
  - `scratch/build_v3_studio_card.py:1432` — `sm.renderOrder = 2 + i * 0.01;` with `depthWrite: false` (`line 1387`)
  - `crates/cat-desktop/src/renderer.rs:20, 1669-1670` — `FUR_SHELL_COUNT = 16`, linear `shell_h = i / 16.0`
  - `crates/cat-desktop/src/shaders/cat.wgsl:78-83, 214-218` — `max_h = 0.0052 * fur_scale`, `allowed_shell = smoothstep(0.10, 0.60, in.fur_len)`, `norm_h = shell_h / max(allowed_shell, 0.05)`
- **Trace (`inputs -> state -> outputs`):**
  1. In Three.js `MeshLambertMaterial`, `#include <begin_vertex>` executes **before** `#include <morphtarget_vertex>` and **before** `#include <skinning_vertex>`. Therefore `objectNormal` is the **un-morphed rest normal** — during breed morphing (`Morph_DollPersian`, `Morph_SleekTabby`) and joint bending, shells extrude off the wrong axis, opening gaps on convex knees/elbows and colliding into concave throat/hock creases.
  2. In Software WebGL (`SwiftShader`, used by `verify_v3`), only **4 shells** span `0.0068 * 1.44 = 9.79 mm` (Persian) -> **`2.45 mm` air gap per layer**! Even 10 linear shells (`0.98 mm` gap) stair-step at `0.38 m` Head Macro distance (`05_bsh_macro_fixed.png`).
  3. Because all shells have `depthWrite: false` and draw strictly by shell index (`2.01 .. 2.10`), **outer shell `i=10` of a FAR leg draws ON TOP OF inner shells `i=1..9` of a NEAR leg** during side-profile walks (`07_bsh_walk_fixed.png`, `08_tabby_walk_fixed.png`), haloing the closer limb.
  4. In WGSL (`cat.wgsl:214-218`), `allowed_shell = smoothstep(0.10, 0.60, in.fur_len)` crushes shells nonlinearly along ankles/ears/muzzle transitions, creating visible step-rings where `shell_h` crosses `allowed_shell`.
- **Fix Spec (GLSL Three.js):**
  - Move shell extrusion **after** `#include <morphnormal_vertex>`, `#include <morphtarget_vertex>`, `#include <skinbase_vertex>`, `#include <skinnormal_vertex>`, and **`#include <skinning_vertex>`** (right before `#include <project_vertex>`), extruding along skinned `transformedNormal` (normalized in world/view space).
  - Use quadratic-biased shell spacing `h = pow(i / count, 1.35)` (denser near skin silhouette, minimum 8 shells on software GL / 16–24 on hardware GPU) and taper strand radius smoothly without abrupt shell truncation.
  - Add short **tangent-aligned fin strips** along silhouette bones (neck ruff, spine crest, foreleg backs, tail midline) or compute grazing-angle thickness compensation (`thickness *= mix(1.0, 1.35, fresnel)`) so gaps never open across bent elbows/hocks.
  - Fix cross-limb order by splitting `depthWrite: true` **only on an alpha-cutout inner shell base (shells 0..30%)** with non-blended A2C/discard, or rendering front-limbs/back-limbs/body/tail with per-part camera-sorted bounds, and switching soft outer tips to premultiplied blend with strict `depthTest: true` against the core.
- **Fix Spec (WGSL Desktop):**
  - Replace `norm_h = shell_h / max(allowed_shell, 0.05)` (`cat.wgsl:218`) with **direct vertex scaling** `extrude = wn * (shell_h * fur_len * max_h)` and test `strand` directly against `shell_h` (no abrupt `shell_h > allowed_shell` step-ring!). Use `shell_h = (i / N)^1.25` in `renderer.rs:1670`.

---

### `MRE-02` — Static Un-Skinned Object-Space Gravity Droop (Fur Droops Sideways / Upwards!) (`P0`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:1406` — `transformed += vec3(0.0, -0.0018, -0.0007) * (uShellH * uShellH * vFurLen * uFurScale);`
  - `crates/cat-desktop/src/shaders/cat.wgsl:80-82` — `let droop = vec3<f32>(0.0, -0.0014 * shell_h * shell_h * fur_len * fur_scale, 0.0); wp = wp + extrude + droop;`
- **Trace:**
  - **Three.js (severe):** Line 1406 adds `vec3(0.0, -0.0018, -0.0007)` **before `#include <skinning_vertex>`**. When `Tail1..Tail5` curl up 110° over the back (`08_tabby_walk_fixed.png`), `-Y` rotates forward/upward so tail fur **droops toward the sky**. When `Head` pitches down for `Eat_Drink`, cheek fur **slides upward toward the ears**. When `Flop_Melt` rolls the torso 90°, gravity pulls fur **horizontally across the floor**. Even rotating `catGroup.rotation.y` by 180° flips the hardcoded `-0.0007` Z rearward comb into world-space bias.
  - **WGSL (moderate):** `cat.wgsl:81` correctly adds `droop` in **world space** after `u_cat.model * skinned_pos`, **but** does NOT preserve strand length (`extrude + droop` shortens top-back fur by 27% where `extrude` is `+Y`, while over-stretching flanks), does NOT clamp underbelly droop against floor `y`, and ignores fur-growth tangent flow.
- **Fix Spec (WGSL + GLSL — world-space, tangent-projected, length-preserving):**
```wgsl
// WGSL replacement inside vs_cat (after computing wp and wn)
let max_h = 0.0056 * fur_scale * fur_len;
let g_world = vec3<f32>(0.0, -1.0, 0.0) * (0.28 * shell_h);
let inertia_w = u_cat.fur_motion_world.xyz * (shell_h * shell_h); // from MRE-03
let sway = g_world + inertia_w;
// Project external force onto surface tangent plane so fur combs around body instead of piercing skin/floor
let sway_tan = sway - wn * dot(sway, wn);
let raw_dir = wn + sway_tan;
// Preserve exact strand length: never shrink back fur or stretch flanks!
let final_dir = raw_dir / max(length(raw_dir), 1e-4);
var offset = final_dir * (shell_h * max_h);
wp = wp + offset;
// Hard floor guard so belly/paw fur never sinks into rug during Sit_Loaf / Flop_Melt
wp.y = max(wp.y, u_frame.floor_y_and_pad.x + 0.0005);
```
```glsl
// GLSL Three.js replacement AFTER #include <skinning_vertex> and #include <worldpos_vertex>
// Use mat4 modelMatrix + transformedNormal converted to world space
vec3 worldN = normalize(mat3(modelMatrix) * objectNormal);
vec3 swayW = vec3(0.0, -0.28 * uShellH, 0.0) + uFurInertiaWorld * (uShellH * uShellH);
vec3 swayTan = swayW - worldN * dot(swayW, worldN);
vec3 finalDirW = normalize(worldN + swayTan);
vec4 wpShell = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
  wpShell = instanceMatrix * wpShell;
#endif
wpShell = modelMatrix * wpShell;
wpShell.xyz += finalDirW * (uShellH * vFurLen * 0.0068 * uFurScale);
wpShell.y = max(wpShell.y, uFloorY + 0.0005);
gl_Position = projectionMatrix * viewMatrix * wpShell;
```
*(Apply the identical `wpShell` world-space displacement and `uFloorY` clamp to `Cat_FurCards`, scaled by `rootToTip * rootToTip` so card roots stay welded to skin while tips droop naturally with gravity regardless of pose!)*

---

### `MRE-03` — Rigid Zero-Inertia Fur During Fast Turns, Stops & Shakes (`P0`)
- **Citations:**
  - `crates/cat-desktop/src/renderer.rs:480, 490` — `fur_params: [sh.shell_h, breed.fur_scale, 0.0, world.elapsed_secs]`
  - `crates/cat-desktop/src/shaders/cat.wgsl:18, 71-83, 213` — `u_cat.fur_params.w` is **never read anywhere** in `cat.wgsl`!
  - `scratch/build_v3_studio_card.py:1263-1265, 1388-1393, 1602-1604` — Zero velocity, angular-velocity, or time uniforms passed to `furCardUniforms` or `shellUniforms`, even while `Turn_Step` spins at `turnRate = 3.3 rad/s` (toy chase)!
- **Trace:**
  - Rapid starts, stops (`dist <= 0.045`), `3.3 rad/s` pivots, head turns, and tail flicks apply zero trailing lag or overshoot to fur shells or the 597 fur cards -> fur reads as molded rubber rather than plush hair.
- **Fix Spec (Shared 2nd-Order Spring-Damper Driver in Rust `game.rs` & JS `stepWorld`):**
  - Track smoothed world linear velocity `v_root` and angular velocity `w_root` (plus `v_head`, `w_head`, `v_tail`, or per-bone world-space spring offset in a small uniform array `u_fur_spring[4]` for `[Root, Head, Chest, Tail]`).
  - Critical-ish damped spring per tick (`dt <= 0.05`, sub-stepped if `dt > 0.025`):
    - `target = clamp(-(v_part * 0.16 + cross(w_part, r_tip) * 0.18), -0.42, 0.42)`
    - `accel = (target - disp) * k_spring - vel * c_damp` (breed-tuned: Ragdoll/Persian plush `k = 55, c = 10.5`; BSH short `k = 120, c = 19.0`; Tabby sleek `k = 140, c = 21.0`).
    - Pass `fur_motion_world.xyz = disp` (plus `.w = breath_phase`) into both WGSL `CatModelUniform` and GLSL `shellUniforms`/`furCardUniforms`.
  - Add tiny high-frequency wind/ruffle (`sin(time * 3.1 + uv.x * 12.0) * 0.03 * shell_h * shell_h`) scaled by `speed` so moving limbs visibly ripple plush fur.

---

### `MRE-04` — Transparent Fur-Card Draw-Order Popping During 360° Orbit + Rust Misclassification (`P0`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:1256-1271` — `Cat_FurCards` is one single merged `SkinnedMesh` (`597` cards per `v3_cat_meta.json:46`) with `transparent: true`, `depthWrite: false`, `side: THREE.DoubleSide`, `renderOrder = 3`.
  - `crates/cat-desktop/src/assets.rs:262-277` — `classify_part(name)` only checks `iris_l`, `iris_r`, `cornea`, `eyelid`, `whisker`; everything else (including `Cat_FurCards`!) returns `CatPartKind::Body`!
  - `crates/cat-desktop/src/renderer.rs:525-528, 593-604` — Any `CatPartKind::Body` mesh casts solid shadows AND spawns 16 volumetric fur shells on top of itself.
- **Trace:**
  - **GLSL:** GPUs draw indices of a single mesh in fixed buffer order. As the user orbits 360° (`07_orbit_back_unobstructed.png`), front-side tail cards render **before** back-side tail cards depending on static index order — causing mottled dark patches, abrupt brightness pops when crossing 180°, and flickering edges on cheek/ruff silhouettes.
  - **Rust:** Loading a v3 GLB with `Cat_FurCards` in `cat-desktop` silently renders all 597 cards as **opaque solid triangles**, casts rectangular card shadows onto the rug, and extrudes **16x597 = 9,552 double-sided fur-shell cards!**
- **Fix Spec (GLSL Three.js — Eliminate Order Dependence):**
  1. **Preferred (Zero-Pop, Zero-Sort):** Split fur cards into **2 passes** using a **sharp-feathered alpha-to-coverage / cutout core + soft wispy tip**:
     - Pass A (opaque/cutout): `alphaTest: 0.42`, `transparent: false`, `depthWrite: true`, `alphaToCoverage: true` (on WebGL2 MSAA; fallback `alphaTest: 0.48` on SwiftShader) -> **perfect hardware depth ordering from all 360° angles with zero popping!**
     - Pass B (optional thin tip haze, low alpha `<= 0.25`): `transparent: true`, `depthWrite: false`, `blending: NormalBlending` (or premultiplied), restricted to `uTip > 0.65` so any residual order difference is imperceptible.
  2. **OR:** Group `Cat_FurCards` into 6–8 zone meshes (`Ear_L`, `Ear_R`, `Cheek_L`, `Cheek_R`, `Ruff`, `Tail_Base`, `Tail_Mid`, `Tail_Tip`) and keep `depthWrite: true` on `cardA > 0.5` OR implement 1-pass **Weighted Blended OIT** (accum RGB*w + revealage alpha) if MSAA A2C is off.
- **Fix Spec (Rust `assets.rs` + `renderer.rs`):**
  - Add `CatPartKind::FurCards` to `assets.rs:24-31`, match `lower.contains("furcard")` in `classify_part` (`assets.rs:262`), skip it in `encode_shadow_pass` (`renderer.rs:526`) and the fur-shell loop (`renderer.rs:596`), and add a dedicated `cat_furcards_pipeline` with `alpha_to_coverage: true`, `depth_write: true`, `blend: REPLACE` (matching Pass A above).

---

### `MRE-05` — Un-Filtered Procedural Fur Aliasing + A2C/Blend/Depth Triple Conflict (`P0`)
- **Citations:**
  - `crates/cat-desktop/src/shaders/cat.wgsl:128-143` — `cell_uv = uv * 280.0`, `hash21(cell_id)`, `step(shell_h, max_h)`, zero `fwidth()` filtering!
  - `crates/cat-desktop/src/renderer.rs:1448-1451` — `blend: ALPHA_BLENDING`, `depth_write: true`, `alpha_to_coverage: true` (`MSAA_SAMPLES = 4`).
- **Trace:**
  1. `uv * 280.0` produces sub-pixel strands whenever the cat is `> 0.55 m` away. Combined with binary `step(shell_h, max_h)` and `hash21`, every 1-pixel camera orbit or walk step **aliases violently into crawling salt-and-pepper shimmer**.
  2. Enabling **`alpha_to_coverage: true` AND `blend: ALPHA_BLENDING` together** applies alpha **twice**: MSAA converts `alpha` to a 5-level discrete coverage mask (`0, 0.25, 0.5, 0.75, 1.0`) — causing severe screen-door stippling on motion — **then** alpha-blends those same subsamples by `alpha` (`effective opacity ≈ a²`), while **`depth_write: true`** occludes inner/outer shells behind partially transparent tips and punches depth holes in `cat_cornea` (`MRE-19`).
- **Fix Spec (WGSL + `renderer.rs`):**
  - **Pick ONE transparency mechanism per pipeline:**
    - Option A (sharpest, zero stipple-blend conflict): **`alpha_to_coverage: true`, `blend: wgpu::BlendState::REPLACE`, `depth_write: true`**, output `strand_aa` quantized cleanly, with **hash noise faded by `fwidth(cell_uv)`** toward mean shell density when `max(fwidth(cell_uv.x), fwidth(cell_uv.y)) > 0.45`:
```wgsl
let fw = max(length(dpdx(cell_uv)), length(dpdy(cell_uv)));
let alias_fade = smoothstep(0.35, 1.15, fw);
let avg_coverage = clamp(mix(0.82, 0.14, shell_h), 0.0, 1.0);
let inside_tip = 1.0 - smoothstep(max_h - 0.06, max_h + 0.06, shell_h);
let raw_strand = radial * inside_tip;
let strand_aa = mix(raw_strand, avg_coverage, alias_fade);
```
    - Option B (softest translucent halo): **`alpha_to_coverage: false`, `blend: PREMULTIPLIED_ALPHA_BLENDING`, `depth_write: false`**, plus the same `fwidth` anti-aliasing and an inner cutout shell pass (`0..25%`) that writes depth.
  - Pre-bake `280x280` multi-layer strand noise into a **mipmapped tileable RGBA texture** (`mips 0..9`) instead of running 3 `hash21()` calls per fragment per shell!

---

### `MRE-06` — Shadow Map Texel Swimming / Boiling During Walk (`P0`)
- **Citations:**
  - `crates/cat-desktop/src/renderer.rs:367-374` — `light_pos = world.cat_pos + lit.sun_dir * 3.0;`, `orthographic_rh(-1.8, 1.8, -1.8, 1.8, 0.2, 8.5)` over `SHADOW_SIZE = 1024` (`line 18`).
  - `scratch/build_v3_studio_card.py:625-631` — `mapSize: 512 (SoftwareGL) / 2048 (GPU)`, `left = -2.2, right = 2.2, top = 2.2, bottom = -2.2`, `sunLight.target` fixed at `(0, 0, 0)`.
- **Trace:**
  - **WGSL:** Frustum is `3.6 m / 1024 = 3.52 mm/texel` (an entire cat paw is only ~8–11 texels wide!), and because `light_view` tracks `world.cat_pos` with continuous floating-point precision (**zero texel snapping**), every fractional millimeter of cat motion slides every room shadow edge and self-shadow edge across texels -> **crawling/shimmering sawtooth edges**.
  - **GLSL:** On SwiftShader (`verify_v3`), `4.4 m / 512 = 8.59 mm/texel`! Even on hardware GPU (`2048`), the `4.4 m` fixed box wastes ~92% of texels on empty studio floor while leaving jagged shadow pixels around the walking cat.
- **Fix Spec (WGSL + GLSL):**
  - Tighten shadow frustum dynamically to cat-focused bounds: **`[-0.85, 0.85]` (`1.7 m` square)** at `2048x2048` (`0.83 mm/texel` — **4.2x sharper** on desktop, **10x sharper** on SwiftShader!) with tight `near = 0.8, far = 4.6` (`3.8 m` depth range instead of `8.3 m`). (Keep a separate static/cached low-rate room shadow map if distant walls/furniture need shadows in `cat-desktop`.)
  - **Texel-snap the light-space center** every frame so shadows never crawl as the cat walks:
```rust
let ortho_w = 1.7_f32;
let texel_w = ortho_w / 2048.0;
let mut center_ls = light_rot * (world.cat_pos + Vec3::new(0.0, 0.18, 0.0));
center_ls.x = (center_ls.x / texel_w).round() * texel_w;
center_ls.y = (center_ls.y / texel_w).round() * texel_w;
let snapped_target = light_rot.transpose() * center_ls;
```
  - Replace the uniform `3x3` PCF grid (`cat.wgsl:103-109`, `room.wgsl:66-72`) with an 8–12 tap **Poisson disk** with light-space UV rotation using screen-space IGN hash (`interleaved gradient noise`) so penumbrae look silky instead of blocky.

---

### `MRE-07` — Shadow Map Peter-Panning & Detached Floating Paws (`P0`)
- **Citations:**
  - `crates/cat-desktop/src/renderer.rs:926-930` — Hardware `DepthBiasState { constant: 2, slope_scale: 2.0, clamp: 0.0 }`
  - `crates/cat-desktop/src/shaders/cat.wgsl:99` — Receiver `bias = max(0.0025 * (1.0 - n_dot_l), 0.0008)`
  - `crates/cat-desktop/src/shaders/room.wgsl:62` — Receiver `bias = max(0.0022 * (1.0 - n_dot_l), 0.0007)`
  - `scratch/build_v3_studio_card.py:632-633` — `sunLight.shadow.bias = -0.0004; sunLight.shadow.normalBias = 0.010;`
- **Trace:**
  - **WGSL:** Depth range is `8.5 - 0.2 = 8.3 m`. Shader software bias `0.0025` alone pushes receivers back by **`0.0025 × 8.3 m = 20.75 mm` (`2.1 cm`!)** — minimum `0.0007 × 8.3 = 5.8 mm` even directly facing the sun — **stacked ON TOP OF** hardware `constant: 2, slope_scale: 2.0` bias! Every paw pad shadow detaches completely by 1–2 cm from the toes.
  - **GLSL:** `sunLight.shadow.normalBias = 0.010` shifts the shadow sample lookup `1.0 cm` along the floor/paw normal. On a `2.2 cm` tall paw, **`normalBias = 1.0 cm` practically erases the thin ankle/paw shadow right where toes touch the mat**, directly causing the pasted-on floating look in `07_bsh_walk_fixed.png` and `08_tabby_walk_fixed.png`.
- **Fix Spec:**
  - **WGSL (`renderer.rs:926-930`, `cat.wgsl:99`, `room.wgsl:62`):** Shrink `far - near` to `3.8 m` (`MRE-06`). **Remove software constant/slope bias stacking:** keep ONE normal-offset bias (`~0.0025 m = 2.5 mm` in world space scaled by `sqrt(1 - n_dot_l^2)`) plus tiny hardware `DepthBiasState { constant: 1, slope_scale: 1.0, clamp: 0.01 }`, and receiver `bias = 0.00015` (`0.57 mm`). Use `cull_mode: Some(Face::Front)` **only on watertight closed meshes** (body core, not paws if open).
  - **GLSL (`build_v3_studio_card.py:632-633`):** Set `sunLight.shadow.bias = -0.00015; sunLight.shadow.normalBias = 0.0028;` once the frustum is tightened to `[-0.85, 0.85]` at `2048 px` (`1024 px` min on SwiftShader). Always supplement with **per-paw dynamic contact decals** (`MRE-14`).

---

### `MRE-08` — Cornea Milky White Fogging as Head Turns (`P0`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:1346-1356` — `MeshPhysicalMaterial({ color: "#ffffff", transparent: true, opacity: 0.14, roughness: 0.008, clearcoat: 1.0, clearcoatRoughness: 0.008, envMapIntensity: 3.6, depthWrite: false })`
  - `crates/cat-desktop/src/shaders/cat.wgsl:153-163` — `spec_rgb = ... + vec3(0.95, 0.98, 1.0) * fresnel * 0.42;` and `alpha = clamp(0.07 + fresnel * 0.24 + (catch1 + catch2) * 0.52, 0.0, 0.94);`
- **Trace:**
  - **GLSL:** A `MeshPhysicalMaterial` with **`color: "#ffffff"` and `opacity: 0.14`** renders a **14% opaque diffuse white plastic shell** in front of the iris and pupil — `sunLight` lights that white diffuse lobe, graying out the black cat pupil and washing out amber/blue irises (`01_front_bsh_exact.png`, `05_bsh_macro_fixed.png`)!
  - **WGSL:** Hardcoded baseline `alpha = 0.07` even straight-on adds a 7% milky veil; as the head turns `45°–70°`, `fresnel` ramps to `1.0`, driving **`alpha` up to `0.31` (31% opaque grey-white film!)** directly across the iris.
- **Fix Spec (Pure Optical Specular Overcoat — Zero Diffuse Fog):**
  - **GLSL (`build_v3_studio_card.py:1346-1356`):** Change cornea to `color: "#000000"`, `opacity: 0.0`, **`blending: THREE.AdditiveBlending`** (or custom physical Fresnel shader with `premultipliedAlpha: true`, zero diffuse contribution, `diffuseColor = vec4(0.0)`!), `roughness: 0.015`, `clearcoat: 1.0`, `clearcoatRoughness: 0.015`, `envMapIntensity: 1.8`, `depthWrite: false`. Result: **pitch-black velvet pupils at every angle, crystal-clear irises, and crisp wet Fresnel reflections strictly at grazing edges!**
  - **WGSL (`cat.wgsl:153-163`):** Switch `cat_cornea_pipeline` (`renderer.rs:1434`) to **premultiplied/additive specular** (`src: ONE, dst: ONE_MINUS_SRC_ALPHA` with `alpha = clamp(fresnel * 0.06, 0.0, 0.12)` **for edge reflection only**; zero `0.07` white veil, zero milky diffuse wash!).

---

### `MRE-09` — Catchlights Freezing, Vanishing, or Ignoring Time-of-Day on Head Turn (`P0`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:596-604, 732-751` — `envScene` puts 2 static planes (`win1` at `(3.2, 3.8, 4.6)` color `(7.5,7.2,6.6)`, `win2` at `(-4.0, 2.8, 3.8)` color `(4.2,4.5,5.2)` — **both on `+Z`!**). `applyLighting()` never swaps/rotates `scene.environment` for `Golden Hour` / `Soft Studio`!
  - `crates/cat-desktop/src/shaders/cat.wgsl:155-160` — Hardcoded `fill_l = normalize(vec3(-0.45, 0.85, 0.95))` ignores `lamp_pos_intensity` and `TimeOfDay`; `pow(..., 280.0)` / `pow(..., 150.0)` pinpoint dots!
- **Trace:**
  - Turn the cat's head past `±60°` or orbit to side profile (`07_bsh_walk_fixed.png`, `08_tabby_walk_fixed.png`): both `+Z` softbox windows fall behind the cornea reflection lobe -> **eye goes completely flat, dead, and matte**.
  - On `Golden Hour` or `Soft Studio` night (`TIMES[1]`, `TIMES[2]`), catchlights stay **cold white studio windows** regardless of warm sunset/lamp lighting.
  - Ultra-tight `roughness: 0.008` / `pow(..., 280.0)` makes catchlights only 1–2 pixels wide at `1.0 m`, causing **flicker/strobe popping** across sub-pixels as the head breathes or turns.
- **Fix Spec (WGSL + GLSL — Dual-Lobe Softbox Area Reflection + Sky Ring):**
  - Replace pinpoint `pow(N·H, 280)` in `cat.wgsl` with **spherical-cap / rectangular softbox lobe** (`smoothstep(0.955, 0.985, dot(reflect(-v, n), key_dir))` + soft halo `pow(max(N·H, 0.0), 42.0) * 0.25`) paired with a **real `u_frame.lamp_pos_intensity` lobe** AND subtle curved sky-dome horizon gradient (`mix(ground, sky, smoothstep(-0.1, 0.25, R.y))`) so catchlights **stay smoothly alive across 360° head turns** and tint warm at sunset / cozy amber from the lamp at night!
  - In Three.js (`build_v3_studio_card.py:592-606`), add **4 wraparound studio softboxes** (front-right key, front-left fill, soft side-back rim panel, and warm floor bounce card), bake **3 lightweight PMREM cubemaps** (Day / Golden Hour / Soft Studio, or tint a single SH/PMREM via `ShaderMaterial`), and raise cornea `roughness`/`clearcoatRoughness` to `0.025–0.032` so catchlights stay crisp yet anti-aliased across movement!

---

### `MRE-10` — Flat Self-Lit Iris (No Cornea Refraction Parallax, Eyelid AO, or Pupil Response) (`P1`)
- **Citations:**
  - `crates/cat-desktop/src/shaders/cat.wgsl:167-171` — `let lit = tex_rgb * (0.62 + 0.58 * n_dot_l * u_frame.sun_color.rgb);`
  - `scratch/build_v3_studio_card.py:1333-1341` — `emissive: "#ffffff", emissiveMap: iris0, emissiveIntensity: 0.20`
- **Trace:**
  - Real feline eyes have a deep convex cornea (`IOR ≈ 1.376`) over a recessed concave iris: turning the head shifts the apparent pupil/iris edge smoothly toward the viewer, and the **upper eyelid casts a soft dark crescent AO shadow** over the top 25% of the iris. Current irises are flat stickers with a glowing `0.62`/`0.20` floor — they never darken in shadow or respond to light/arousal (`Golden Hour` vs `Cozy Night`).
- **Fix Spec (WGSL + GLSL Custom Iris Shader):**
  - Add **1-step UV parallax offset** using view vector transformed into eye-local tangent space (`refract(-v_local, n_local, 1.0 / 1.376)` * `iris_depth = 0.0045 m`) so the iris visibly shifts in depth as the cat turns its head!
  - Add procedural **upper-eyelid crescent AO** (`smoothstep(0.52, 0.92, iris_uv.y)` multiplied by `mix(0.45, 1.0, lid_open)`) and **limbal ring darkening** (`smoothstep(0.40, 0.50, r)`).
  - Add dynamic **vertical-slit pupil dilation** driven by `TimeOfDay` ambient luminance + arousal/toy/petting (`uPupilOpen`: bright day `0.28` slit -> dim night/excited toy chase `0.86` wide round pupil!). Drop self-lit floor from `0.62` -> `0.28` ambient (`emissiveIntensity: 0.04` max).

---

### `MRE-11` — Missing Mipmaps, Hardcoded MIP 0, Zero Anisotropy & JPEG Normal Map (`P1`)
- **Citations:**
  - `crates/cat-desktop/src/renderer.rs:858` — `mip_level_count: 1` for **every** uploaded texture (coat, iris, normal, and all 7 room textures!)
  - `crates/cat-desktop/src/renderer.rs:1077-1085` — `linear_sampler` omits `anisotropy_clamp` (defaults to `1`)
  - `crates/cat-desktop/src/shaders/cat.wgsl:165, 181, 224` — `textureSampleLevel(..., 0.0)` hardcodes MIP 0!
  - `crates/cat-desktop/src/shaders/room.wgsl:87` — `textureSample` on 1-mip room textures
  - `scratch/build_v3_studio_card.py:159, 426-451` — `norm_b64` JPEG `quality=84`; `loadImgTexture` never sets `tex.anisotropy`
- **Trace:**
  - Orbiting or zooming out turns high-frequency coat hairs, normal bumps, oak plank lines, and woven rug cross-hatch into **crawling moiré and pixel sparkle**.
- **Fix Spec:**
  - **Rust (`renderer.rs`):** Generate full mip chains on CPU (or compute downsample pass) before uploading (`mip_level_count = floor(log2(max(w, h))) + 1`), replace `textureSampleLevel(..., 0.0)` in `cat.wgsl` with **`textureSample(...)`** (keeping derivatives uniform outside divergent branches, or `textureSampleGrad`), and set `anisotropy_clamp: 8` on `linear_sampler` (with required feature guard / fallback `1` on software adapters).
  - **GLSL (`build_v3_studio_card.py`):** Set `tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter;` in `loadImgTexture`, `makeOakTexture`, and `makeStudioMatTexture`. Switch `norm_b64` from lossy JPEG Q84 to lossless **PNG** (or WebP lossless / RG normal-packed PNG) to stop 8×8 DCT block shimmer in Head Macro.

---

### `MRE-12` — Rear-Orbit Specular Blowout on Oak Floor (`P1`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:596-599, 648` — `winMat = color(7.5, 7.2, 6.6)` plane in `RoomEnvironment`; `floorMat = roughness: 0.42, envMapIntensity: 0.42`
  - **Frame evidence:** `07_orbit_back_unobstructed.png` right background shows a blinding blown-out flat white floor band!
- **Trace:**
  - When orbiting behind the cat (`+Z -> -Z` viewing direction), the forward-facing `7.5`-intensity un-blurred softbox reflects at near-Fresnel grazing angle right off the `roughness: 0.42` oak floor straight into the camera, erasing plank detail and swallowing the cat's white rear silhouette.
- **Fix Spec (`build_v3_studio_card.py`):**
  - Lower `win1`/`win2` HDR energy in the **floor-facing** PMREM (`2.8`–`3.6` instead of `7.5`, slightly larger softbox with blur `0.045` for room environment vs a dedicated eye-only reflection rig), and raise oak floor `roughness: 0.64`, `envMapIntensity: 0.20` (satin-matte brushed oak) with subtle micro-roughness map variation (`0.52..0.78`).

---

### `MRE-13` — Ear-Card Cream Mask Specks, Wrong Silhouette Normal & Cornea-Over-Card Haze (`P1`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:1309-1310` — `coatCol = mix(coatCol, vec3(0.95, 0.92, 0.88), earMask * 0.78);`
  - `scratch/build_v3_studio_card.py:1314-1317` — `silCard = clamp(1.0 - abs(dot(normalize(vNormal), vdCard)), 0.0, 1.0);`
  - `scratch/build_v3_studio_card.py:1260, 1345` — `Cat_FurCards` `renderOrder = 3` (`depthWrite: false`), `Cornea` `renderOrder = 6` (`depthWrite: false`)
  - `scratch/build_v3_studio_card.py:1324` — `gl_FragColor.rgb += vec3(0.10, 0.08, 0.06) * rim;` (constant unshadowed night glow!)
- **Trace:**
  1. `earMask * 0.78` paints bright cream flecks right across outer/upper grey-blue BSH ear tufts -> visible **white spike/dot on left ear** in `01_front_bsh_exact.png` & `05_bsh_macro_fixed.png`.
  2. `silCard` measures grazing angle against **transferred body normal `vNormal`**, not the **card's geometric normal**! So cards perpendicular to the forehead pop ON right at silhouette borders while standing edge-on as harsh razor lines during orbit.
  3. Because `Cat_FurCards` (`renderOrder = 3`) writes NO depth and `Cornea` (`renderOrder = 6`) draws later, **the milky cornea layer paints ON TOP OF cheek/brow fur cards physically closer to the camera** during 3/4 longhair orbits (Ragdoll/Persian).
  4. Hardcoded `vec3(0.10, 0.08, 0.06) * rim` makes fur cards glow faintly even in deep shadow and `Soft Studio` night.
- **Fix Spec (`build_v3_studio_card.py`):**
  - Restrict cream ear-tuft tint using **face-normal check against head-forward/inner-ear UV** (never overwrite outer ear coat color!).
  - Blend `silCard` with `abs(dot(geomCardNormal, vdCard))` (`smoothstep(0.15, 0.45, ...)`) to smoothly **fade out cards that rotate edge-on** during 360° orbit!
  - Fix cornea-over-card order: once `Cat_FurCards` Pass A (`MRE-04`) writes depth via cutout/A2C, closer cheek/brow cards properly occlude `Cornea`! Replace hardcoded `vec3(0.10, 0.08, 0.06)` rim with `uRimColor * rim * uRimStrength` driven by `TIMES[timeIdx]`.

---

### `MRE-14` — Missing Per-Paw Dynamic Contact Shadows & Washed Ambient Floor (`P1`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:532-542, 763-769` — Single `0.46 × 0.58 m` oval plane, peak alpha `0.36`, glued rigidly to `catGroup`.
  - `crates/cat-desktop/src/shaders/cat.wgsl:194, 231` — Shadow clamped to `0.38` / `0.42` minimum!
  - `crates/cat-desktop/src/shaders/room.wgsl:104, 117` — Unshadowed `ambient = ... * 0.58`, static room-center `room_ao`.
- **Trace:**
  - When a cat walks (`07_bsh_walk_fixed.png`, `08_tabby_walk_fixed.png`), **the planted paws have zero dark ambient occlusion ring touching the toes**, while lifted swing paws still float over the unchanging single oval blob -> brain immediately perceives "hovering 3D asset on a rug."
- **Fix Spec (WGSL + GLSL):**
  - Add **4 small per-paw contact shadow decals** (`0.065 × 0.085 m`, soft radial falloff peak alpha `0.62` at `y = floorY + 0.0008`), updated every frame from the world positions of the 4 paw/toe bones (`Paw_FL/FR/BL/BR` or `Toe_*`):
    - `height = max(0.0, pawWorld.y - floorY)`
    - `opacity = 0.62 * exp(-height * 28.0)` (full dark crease when planted `< 3 mm`; smoothly fades to `0.06` broad smudge when lifted `8 cm` mid-stride!)
    - `scale = 1.0 + height * 6.0` (tight crisp toe print at contact, softer wider penumbra when lifted!)
  - Keep 1 softer broad **belly ambient shadow decal** scaled dynamically by `hipsWorld.y` (darkens during `Sit_Loaf` / `Flop_Melt`, softens when standing!).
  - In `room.wgsl:104`, lower floor ambient from `0.58` -> `0.34` (or modulate ambient by `cat_capsule_ao` analytic ellipsoid occlusion right inside `room.wgsl`!), and let `cat.wgsl` shadows reach `0.22` in crevices instead of `0.38–0.42`.

---

### `MRE-15` — Cat Walks Off Rug/Mat at Constant Elevated Y (6–11 mm Floating!) (`P1`)
- **Citations:**
  - `crates/cat-desktop/src/room_3d.rs:250-257` — `WovenRug` top `y = 0.011`, top radius `0.74 m`.
  - `crates/cat-desktop/src/game.rs:120, 550-559` — `cat_pos.y = 0.011` hardcoded! Anchors `Armchair` (`r = 0.85 m`), `WindowPerch` (`0.83 m`), `ScratchPost` (`0.89 m`), `TidyCorner` (`0.86 m`) are ALL **outside** the `0.74 m` rug!
  - `scratch/build_v3_studio_card.py:656-660, 756, 932, 1152` — `studioMat` top `y = 0.006`, radius `0.92 m`; `pick360ExplorePoint` walks to `r = 1.22 m` and click-to-walk allows `r = 1.55 m` while hardcoding `y = 0.006`!
- **Trace:**
  - Whenever the cat walks beyond `0.74 m` (desktop) or `0.92 m` (web studio), **all 4 paws literally hover `11 mm` (desktop) or `6 mm` (web) above `OakFloor` (`y = 0.0`)!**
- **Fix Spec:**
  - Add a shared `sampleFloorHeight(x, z)` function in both `game.rs` and `build_v3_studio_card.py` (smooth bevel ramp across the rug/mat rim: `0.011 * smoothstep(0.76, 0.72, hypot(x, z - 0.04))` in Rust; `0.006 * smoothstep(0.94, 0.90, hypot(x, z))` in Three.js) — drive `cat_pos.y` / `catGroup.position.y`, `contactShadow`, per-paw decals, bowls, and click ripple from it! (Even better: make `studioMat` taper smoothly to `0.0` at its outer edge `0.94 m`!)

---

### `MRE-16` — 4 Stacked Coplanar Floor Discs at 1 mm Spacing (`P1`)
- **Citations:**
  - `scratch/build_v3_studio_card.py:660, 667, 768, 676` — `studioMat` top `y = 0.006`, `sunbeam` `y = 0.007`, `contactShadow` `y = 0.008`, `clickRing` `y = 0.009`. Top 3 all have `depthWrite: false` and default `renderOrder = 0`!
- **Trace:**
  - Three.js sorts equal-`renderOrder` transparent meshes by **origin distance to the camera**. As the user orbits 360° or the cat walks around `(0.08, 0.04)`, **`contactShadow` and `sunbeam` swap draw order**, popping additive sunlight OVER the cat's dark shadow! At far distance, `1 mm` spacing also risks precision fighting on mobile 16-bit/24-bit depth buffers.
- **Fix Spec (`build_v3_studio_card.py`):**
  - Assign explicit deterministic `renderOrder` (`sunbeam = 1`, `clickRing = 2`, `contactShadow = 3` — *or* `contactShadow = 1` with `NormalBlending`, `sunbeam` shader-projected onto `floorMat`/`studioMat` directly!) and add `polygonOffset: true, polygonOffsetFactor: -1..-3, polygonOffsetUnits: -1..-3` to avoid 1 mm depth collisions!

---

### `MRE-17` — Non-Linear ACES Tonemapping Applied BEFORE Alpha Blending (`P1`)
- **Citations:**
  - `crates/cat-desktop/src/shaders/cat.wgsl:162, 250` & `renderer.rs:167, 200-202` — `fs_cat_solid` (cornea) and `fs_cat_fur` call `aces_filmic(...)` before hardware `ALPHA_BLENDING` into an `Rgba8UnormSrgb` buffer!
  - `scratch/build_v3_studio_card.py:577-578` — Default `WebGLRenderer` runs `ACESFilmicToneMapping` inside each forward shader before blending directly into the 8-bit backbuffer!
- **Trace:**
  - Blending two ACES-compressed sRGB values violates linearity: bright HDR catchlights (`4.0 -> 0.85`) alpha-blended at `0.5` collapse to dull grey instead of crisp white; semi-transparent white fur tips over dark Ragdoll tail (`07_orbit_back_unobstructed.png`) turn muddy brown-grey.
- **Fix Spec:**
  - **WGSL (`renderer.rs`):** Render scene (room, cat, fur, cornea, particles) into an **`Rgba16Float` linear HDR MSAA target**, then run **one fullscreen `aces_filmic` + sRGB resolve pass** at the end!
  - **GLSL (`build_v3_studio_card.py`):** Render transparent fur/cornea into a `HalfFloatType` `WebGLRenderTarget` (or `EffectComposer` + `OutputPass`) with `renderer.toneMapping = THREE.NoToneMapping` during scene pass, applying ACES exactly once during final resolve.

---

### `MRE-18` — Fur Sheen, TBN Instability, Backface Normals & Non-Uniform Scale (`P1`)
- **Citations:**
  - `crates/cat-desktop/src/shaders/cat.wgsl:69, 76` — `skin * vec4(v.normal, 0.0)` and `u_cat.model * vec4(skinned_nrm, 0.0)` (no inverse-transpose normal matrix).
  - `crates/cat-desktop/src/shaders/cat.wgsl:148` — `n_base = normalize(in.world_normal)` ignores `@builtin(front_facing)` despite `renderer.rs:1421` setting `cull_mode: None`!
  - `crates/cat-desktop/src/shaders/cat.wgsl:182-191` — `dpdx/dpdy` screen-space TBN has zero UV-mirror / degenerate-det guard.
  - `crates/cat-desktop/src/shaders/cat.wgsl:242-243` — Isotropic Blinn-Phong `pow(max(dot(n, h_vec), 0.0), 18.0)` on body normal instead of tangent hair sheen (Kajiya-Kay).
  - `scratch/build_v3_studio_card.py:1245-1255, 1387, 1266, 1664` — `bodyMesh` uses `MeshPhysicalMaterial` (`sheen: 0.54`, `normalMap`), while `shellMeshes` & `Cat_FurCards` use `MeshLambertMaterial` (zero sheen, zero normal map!); `bones.Tail1.scale.set(curTailScale, 1.0, curTailScale)` applies non-uniform scale during morphing!
- **Fix Spec:**
  - Pass vertex `tangent` attribute (or MikkTSpace tangents baked into GLB) instead of `dpdx/dpdy`; guard `if (!front_facing) { n_base = -n_base; }` in `fs_cat_solid` & `fs_cat_fur` (or restore `cull_mode: Some(Back)` on solid body/iris/eyelid).
  - Replace Blinn-Phong fur sheen in `cat.wgsl:242-243` with **Kajiya-Kay shifted-tangent dual-lobe sheen** (`t_hair = normalize(tangent + wn * shift)`, `sinTH = sqrt(max(1.0 - dot(t_hair, h)^2, 0.0))`, `pow(sinTH, 36.0)` primary white lobe + `pow(sinTH, 12.0)` tinted coat lobe).
  - Match `shellMeshes` & `Cat_FurCards` shading to `bodyMesh` (`MeshPhysicalMaterial` sheen/roughness or unified custom Lambert+sheen lobe driven by `BREED_SPECS.sheen` and `TIMES` rim color). Use inverse-transpose normal matrices (`adjugate`) in WGSL if any bone uses non-uniform scale.

---

### `MRE-19` — `cat_fur` Writes Depth Before `cat_cornea` + `shadow_static` Front Culling (`P2`)
- **Citations:**
  - `crates/cat-desktop/src/renderer.rs:590-617, 1450` — `cat_fur` renders at line 590 with `depth_write: true` (`line 1450`); `cat_cornea` renders afterward at line 606 (`depth_compare: LessEqual`).
  - `crates/cat-desktop/src/renderer.rs:1281` — `shadow_static_pipeline` sets `cull_mode: Some(wgpu::Face::Front)`.
- **Trace:**
  - Any fur shell around the eye rim or cheek (`fur_len >= 0.10`, `cat.wgsl:215`) writes MSAA depth samples ahead of the cornea/eyelid, **clipping holes into cornea specular catchlights** when the cat turns its head 3/4.
  - Open single-sided room planes (rug/window/shade if non-manifold) drop shadows under `Face::Front` culling.
- **Fix Spec:**
  - Render `cat_solid` -> `cat_cornea` (only writes color; depth test against eye/eyelid) -> soft outer `cat_fur` (`depth_write: false`), **OR** strictly paint `fur_len = 0.0` on eye-rim/inner-lid margin rings and enforce `depth_write: true` only on opaque cutout base shells (`MRE-04`/`MRE-05`). Use `cull_mode: Some(Back)` for open shadow-casting static props.

---

### `MRE-20` — Desktop Orbit Camera Clips Outside Plaster Walls (`P2`)
- **Citations:**
  - `crates/cat-desktop/src/game.rs:278-283` — `cam_distance.clamp(0.32, 2.85)`, zero room-bound ray/AABB clamp!
  - `crates/cat-desktop/src/room_3d.rs:275-285` — Walls sit at `z = -1.55`, `x = -1.85`, `x = +2.15`.
- **Trace:**
  - Orbiting behind or beside the cat at default/zoomed distances pushes the camera outside the room behind back-face-culled walls (`renderer.rs:1328`), flashing room geometry across the viewport.
- **Fix Spec:**
  - Clamp `eye = camera_position()` against inner room bounds `x ∈ [-1.72, 2.02]`, `z ∈ [-1.42, 2.60]`, `y ∈ [0.08, 2.40]` by shortening `cam_distance` along the ray `cam_target -> eye` (`room_ray_hit - 0.12 m`).

---

## 4. Unified Motion-Proof Shader & Pipeline Architecture

```
Per-Frame CPU Simulation (Rust game.rs & JS stepWorld — identical math)
├── sampleFloorHeight(x, z)            -> cat_pos.y, bowl.y, ripple.y (MRE-15)
├── 2nd-Order Fur Spring (Root/Head/Tail) -> fur_motion_world[4], breath_phase (MRE-03)
├── Texel-Snapped Ortho Light Frustum  -> 1.7m box, 2048px, tight near/far (MRE-06, MRE-07)
├── Dynamic Per-Paw Contact Decals     -> 4x (pos, height, opacity, scale) + belly (MRE-14)
└── Eye State                          -> pupil_open(TOD, arousal), lid_open, key/lamp dirs (MRE-09, MRE-10)

Linear HDR MSAA Render Pass (Rgba16Float / HalfFloatType — ZERO mid-pass ACES!) (MRE-17)
├── 1. Shadow Pass: static + body core (tight normal-offset bias only, NO double bias) (MRE-06, MRE-07)
├── 2. Room Pass: mipmapped aniso-8x oak (rough 0.64) + analytic paw/belly AO (MRE-11, MRE-12, MRE-14)
├── 3. Cat Core: Body (MikkTSpace tangent + mipmaps) + Iris (refract parallax, lid AO, pupil slit) + Eyelid + Whiskers
├── 4. Fur Base + Cards Pass A: A2C / cutout depthWrite=true (NO single-mesh popping, world-space length-preserving droop + inertia!) (MRE-01..MRE-05)
├── 5. Cornea Pass: zero-diffuse additive/premult optical Fresnel + dual-lobe 360° softboxes + lamp reflection (MRE-08, MRE-09)
└── 6. Soft Fur Outer Tips / Cards Pass B: Kajiya-Kay sheen, fwidth-AA strand mips, depthWrite=false, ordered by zone (MRE-04, MRE-05, MRE-18)

Final Fullscreen Resolve Pass
└── Single ACES Filmic Tonemap -> sRGB Encode (MRE-17)
```

---

## 5. Verification Matrix (Must Pass in Motion Before Calling Fixed)

| Check | Automated Test / View | Numeric / Visual Pass Bar |
| --- | --- | --- |
| **Gravity orientation** | Compare `Flop_Melt`, `Eat_Drink`, and curled `Tail` (`Walk_Brisk`) frames | Fur tips sag strictly toward `-Y` world (never upward/sideways into head or sky); zero belly fur `< floorY` |
| **Inertia lag** | Trigger `doTurnAndWalk()` 180° pivot (`3.3 rad/s`); sample peak-turn frame vs stopped frame | Fur shell/card tip displacement trails angular velocity `>= 2–4 mm` on Ragdoll/Persian and settles within `0.45 s` with zero NaN/explosion |
| **360° fur-card stability** | Render 24-angle turntable around dark Ragdoll tail (`0°..345°`, step `15°`) | Zero single-frame patch popping or mottled dark/light swaps on tail & ear tufts; smooth card silhouette fade edge-on |
| **Shell continuity on flex** | Side-profile `Walk_Brisk` & `Head Macro` at elbow/hock/neck bend | Zero gaps `> 1 px` between shells; zero far-leg outer shell bleeding over near-leg inner shell |
| **Shadow stability & contact** | Side-profile walk frames (`0.05 s` steps) + walk beyond `r = 1.0 m` | Paw shadow edge jitter `<= 1 px` frame-to-frame; planted paw shadow gap `<= 2 mm` from toe pad; dark contact AO visible under planted paws, fades cleanly when lifted |
| **Specular & aliasing** | Rear-orbit `180°` frame + slow camera zoom `0.4 m -> 2.4 m` | Zero blown-out white floor hotspot (`luminance < 0.90`); zero salt-and-pepper shimmer on coat/floor across consecutive frames |
| **Eye realism across head turn** | Sweep `Head` yaw `-45°..+45°`, switch `Day / Golden Hour / Cozy Night` | Zero milky pupil fogging (`pupil RGB <= 0.04` dead-on & `<= 0.08` at `45°`); catchlight remains visible & matches active key/lamp color temperature; visible iris parallax shift |
| **Desktop Rust asset parity** | Load v3 GLB containing `Cat_FurCards` in `cat-desktop` | `Cat_FurCards` classified as `CatPartKind::FurCards` (zero card shadows, zero shells stacked on cards) |
