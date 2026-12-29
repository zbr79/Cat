# Real Cat Face, Skull, Eyes, Nose, Ears & Whiskers — Video Audit (v3 → v4 Spec)

**Auditor:** `he-face-anatomy`  
**Date:** 2026-12-29  
**Evidence basis:** Native video frame inspection of 6 real cat `.webm` clips, pixel inspection of 11 v3 renders/textures, static audit of `01_straighten_and_detail_head.py`, `02_build_fur_cards_and_photo_coats.py`, `03_morphs_rig_and_breed_gaits.py`, `build_v3_studio_card.py`, `v3_landmarks.json`, binary inspection of `cat_v3_studio.glb`, and peer-reviewed feline ophthalmology & craniometry (`PMC12846405`, `PMC11921709`, `PMC8437713`, `PMC13359505`, `PMC8294563`, `PMC12374551`, `PubMed 3627798`, `PubMed 9492923`).

> **Bottom-line verdict (HIGH confidence):** The v3 head fails photorealism for structural, not polish, reasons. Every breed in the studio is the **same frozen, asymmetric, AI-generated tabby mesh (`hero_cat_a.blend`)** nudged by only `2.2–6.2 mm` of Gaussian vertex warp, wearing **floating black torus eyeliner**, **baked-pupil sticker irises that glow in shadow (`emissiveIntensity: 0.20`)**, **soap-bubble non-refractive corneas**, **painted pink nose dots on chalk-matte `Roughness = 0.88` skin**, **3-sided plastic needle whiskers with vertical forehead spikes**, and **paper-thin torn-seam ears lacking Henry's pocket**. No lighting tweak or coat texture swap will fix this. v4 requires clean symmetrical quad-based anatomy (or dedicated breed skull meshes), real eyelid/socket topology, a refractive parallax eye shader with dynamic pupil SDF, sculpted rhinarium/whisker pads, organic hair-curve vibrissae, and 2–3 mm thick ear cartilage with anterior tufts.

---

## 1. Source Media Inventory & Honest Limitations

| File | Duration Watched | Anatomical Value | Key Observations |
| --- | --- | --- | --- |
| `cat_blinking.webm` | `00:00–00:24` | **Primary (macro frontal/3/4)** | Crisp close-up of brown mackerel tabby eyelids, brow overhang, upper-iris shadow, bilateral blink + cheek squint, nictitating peek, corneal dome bulge on head turn. |
| `cat_looking_finchen.webm` | `00:00–00:55` | **Primary (macro frontal/up/down)** | Calico-tabby face with natural white eye surround (proves zero thick black rings!), live pupil dilation, upper lid pitch coupling (lid lag), double catchlight warp, anterior ear tufts, silky curved whiskers. |
| `cat_looking_lotti.webm` | `00:00–00:52` | **Primary (white eye margin proof)** | White fur right up to thin dark waterline, pink medial canthus/caruncle notch, deep eye socket shading, round startled pupil dilation, corneal glint floating ahead of pupil. |
| `cat_eating_pair.webm` | `00:00–01:18` | **Secondary (3/4 profile & muzzle)** | Clean jaw pivot, upper lip lift, rounded mystacial pad projection under nose, chin tuck, thick fleshy ear pinna edges during ear pitch. |
| `cat_grooming.webm` | `00:00–01:18` | **Secondary (true 90° profile & rear ear)** | Textbook mesocephalic DSH 90° profile at `00:32–00:34` (gentle nasal stop, straight bridge, proud nose leather, brow ridge ahead of cornea) + Henry's pocket fold on rear ear margin. |
| `cat_spied_idle.webm` | `00:00–00:07` | **Unusable for face audit** | High-angle distant balcony shot; tiny ginger cat occluded behind window pane watching mopeds. Zero facial macro utility. |
| `cat_pupils.webm` | N/A | **Failed read** | Misnamed `application/ogg` binary (`566978` bytes); rejected by `view_file`. |
| Wikimedia Commons API | N/A | **Rate-limited** | Returned `HTTP 429 Too Many Requests`; supplemented with peer-reviewed PMC craniometry/ophthalmology data instead. |

**Renders & textures inspected:** `01_front_bsh_exact.png`, `02_front_ragdoll_exact.png`, `03_front_persian_exact.png` (note: shows `球球 Odd-Eye`, Doll-Face White Persian), `04_front_tabby_exact.png`, `05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`, `04_persian_macro_head.png`, `05_tabby_macro_head.png`, `06_looking_right.png`, `check_01_face.png`, `check_02_side.png`, `iris_amber.png`, `iris_blue.png`.

---

## 2. Quantitative Comparison: Real Cats vs Current v3 GLB & Landmarks

### 2.1 Eye, Cornea, Nose, Ear & Whisker Metrics

| Measurement | Real Adult Cat (Peer-Reviewed / Video) | Current v3 (`v3_landmarks.json` / `cat_v3_studio.glb`) | Delta / Defect |
| --- | --- | --- | --- |
| Standing height / length | ~`230–250 mm` withers, `450–480 mm` nose–rump | `499.5 mm` H × `545.7 mm` L × `198.1 mm` W | Model is **~1.25× oversized** vs 4.2 kg DSH, skewing optical/scale intuition. |
| Eye globe axial length | `20.91 ± 0.53 mm` (`PubMed 9492923`) | `Cornea`: `22.0 × 22.0 × 22.6 mm` | Globe diameter ~right (slightly small for 1.25× body), **wrong shape** (uniform sphere, not protruding steep cornea). |
| Corneal diameter (H × V) | `16.5 ± 0.60 × 16.2 ± 0.61 mm` (`PubMed 3627798`, ratio `1.019:1`) | `EyeRim` opening: `20.6 × 15.6 mm` (`1.32:1`) | Opening is **+25% too wide**, vertical aperture too circular (`1.32:1` vs real `1.45–1.65:1` almond slant). |
| Corneal curvature radius | `8.82 ± 0.49 mm` (`PMC8437713`, median `8.85 mm`) | Uniform ~`11.0 mm` globe outer shell | Cornea is **~25% too flat** — fails tight window catchlight warp & side-view dome bulge. |
| Anterior chamber depth (ACD) | `4.11 mm` (`PMC12846405`) – `4.52 mm` (`PMC11921709`) (up to `5.07 mm`, `PubMed 9492923`) | `Cornea` D `22.6 mm` vs `Iris` D `19.3 mm` (`~1.65 mm` front gap) | **2.5–3.0× too shallow** + iris is convex shell instead of recessed concave/flat plane. |
| Perilimbal / central cornea thickness | `0.59 mm` / `0.755 mm` (`PMC12846405`, `PubMed 3627798`) | Single zero-thickness `opacity: 0.14` shell | Zero optical thickness, zero limbal refraction darkening. |
| Iris thickness / base–mid | `0.35 mm` base / `0.54 mm` mid (`PMC12846405`) | Zero-depth PNG mapped on convex ball + `emissiveIntensity: 0.20` | Reads as glowing flat sticker. |
| Pupil aperture range | Slit `~1–2 mm` wide → round `~13–14 mm` (`>100×` area change; video proof below) | **Baked static black vesica-piscis** in `iris_*.png` | **0% dynamic dilation**; razor-sharp polygon cusps top/bottom. |
| Upper eyelid coverage (alert) | Top `15–20%` of cornea covered + `45–65%` shadow drop | Hardcoded `upper_ao` max **`28%`** baked on PNG; lid tucked at `65°–137°` | Bare staring marble eyes; zero brow shadow band cutting catchlight. |
| Upper vs lower blink ratio | **~65–75% upper / ~25–35% lower + cheek squint** | **100% upper rigid cap** (`rotation.x: -1.18 rad`), **0% lower** | Mechanical shutter blink; no eye-smile warmth. |
| Eye L–R symmetry (IPD) | Symmetric; IPD ≈ `2.0–2.1×` visible palpebral width | `eye_L=[+26.6,-234.7,353.7]`, `eye_R=[-26.6,-234.7,353.7]` (IPD `53.2 mm`) | Eye centers leveled, **but** `nose_tip.x = +1.6 mm` off-center. |
| Ear L–R symmetry | Symmetric | `ear_L_tip=[+64.2,-211.8,432.6]`, `ear_R_tip=[-56.4,-217.4,433.5]` | **7.8 mm X asymmetry, 5.6 mm Y asymmetry** baked into base mesh! |
| Paw stance symmetry | Neutral standing pose for rigging | `FL=[+38,-99]`, `FR=[-51,-105]`, `HL=[+66,+173]`, `HR=[-51,+144]` | **29 mm Y / 15 mm X frozen mid-stride twist** creates diagonal collar/chest seam on ALL breeds. |
| Eyelid rim / skin transition | Continuous mucosal margin (`0.4–0.6 mm`) + tear meniscus | Floating torus tube (`r=0.38 mm`, `+0.18 mm` offset) + painted black ring `12.0–14.2 mm` | Detached goggle ring + smeared raccoon halo (`05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`). |
| Nose leather (rhinarium) | Sculpted protruding pad, comma slits angled `~35–40°`, cobblestone texture, wet specular (`Roughness ~0.18–0.30`) | Radial distance paint (`6.0–13.5 mm`) + two `1.3–2.6 mm` dark dot ovals; `Roughness = 0.88` | Flat blurry pink smudge as matte as chalk. |
| Whiskers | 4 rows × 12 curved tapered glossy keratin mystacial hairs per side + curved low-angle superciliary, genal, mandibular | 3-sided prism (`range(3)`), 6 segs, uniform `r0=0.38 mm`, fixed droop, 4 steep forehead spikes (`z=0.82`) | Straight white plastic needles; brow spikes pierce forehead like cockroach antennae (`04_persian_macro_head.png`, `06_looking_right.png`). |
| Head vs body poly budget | Balanced manifold quad loops around eyes/lips/ears | `38239` head / `6989` body (`84.5%` head decimated tris!) | AI-gen decimation produces crusty ear triangles & black crack seams (`05_tabby_macro_head.png`, `check_01_face.png`). |

### 2.2 Peer-Reviewed Breed Craniometry vs Current v3 Morphs

Morphing one DSH/tabby scan fails catastrophically because real breed skulls differ by **15–42%**, whereas `eval_breed_deform()` (`03_morphs_rig_and_breed_gaits.py:263–367`) moves vertices by only **2.2–6.2 mm**:

| Breed Parameter | Real Skull Data / Standard | Current v3 Morph Delta | Gap |
| --- | --- | --- | --- |
| **DSH** head / skull index | `70.18 ± 3.87` (`PMC13359505`), skull index `72.26 ± 2.27`, cranial index `61.48 ± 2.73`, facial index `186.64 ± 11.69` (`PMC8294563`), cranial length `75.18 ± 5.97 mm`, height `39.23 ± 3.16 mm` | `Morph_SleekTabby`: jowl `-3.2 mm`, muzzle Y `-3.0 mm`, ear tip `+6.2 mm`, eye scale `0.99` | Still shares AI tabby's crooked chest & concave nose dish. |
| **Persian (Doll-Face vs Show)** | Head index **`99.43 ± 7.10`** (`+41.7%` vs DSH!), skull index `94.55 ± 9.65`, cranial index `85.20 ± 13.93`, facial index **`256.03 ± 35.40`**, cranial length **`57.77 ± 2.80 mm`** (**`−17.4 mm` shorter**!), cranial height `42.42 ± 3.13 mm` (`+8.1%` taller), craniofacial angle `14.41°` vs `20.27°` (`PMC8294563`, `PMC13359505`) | `Morph_DollPersian`: muzzle Y **`+4.8 mm`** (only 28% of real shortening!), jowl `+5.0 mm`, crown `+4.2 mm`, ear tip `-5.5 mm`, eye scale `1.065` | Looks like the exact same long-faced tabby painted white (`03_front_persian_exact.png`, `04_persian_macro_head.png`). |
| **British Shorthair** | Broad cobby skull: male `MZW = 68.6–69.0 mm`, `CL = 75.1–75.7 mm`, `VL = 30.2 mm`, `GLN = 23.4 mm`, `GFB = 52.7 mm` (`PMC12374551`); rounded forehead, wide-set **medium-small broad-based round-tipped ears**, short broad nose with gentle break, very full round whisker/cheek pads | `Morph_CobbyBSH`: jowl `+5.8 mm`, crown `+3.2 mm` X / `+3.8 mm` Z, muzzle Y `+2.2 mm`, ear tip `-4.2 mm` Z | Ears stay tall, narrow, and peaked like a tabby (`01_front_bsh_exact.png`, `05_bsh_macro_fixed.png`), cheeks look puffy not dense-boned. |
| **Ragdoll** | Broad **modified wedge** with **flat plane between ears** (not domed!), straight nose with gentle upper-third curve, medium ears **broad at base, tilted slightly forward**, large **oval** blue eyes with outer corner level with ear base (FIFe standard) | `Morph_RegalRagdoll`: jowl `+4.0 mm`, ear tip `+2.8 mm`, eye shifted **`−4.5 mm` forward** + `+2.0 mm` up | Pushing eyes forward makes them **bulge out of the skull** (`06_looking_right.png`); forehead stays rounded instead of flat inter-ear plane. |

---

## 3. Brutally Honest Feature-by-Feature Uncanny-Valley Audit

### 3.1 Eye Almond Slant, Palpebral Shape & Inner Canthus Tear Duct
- **Video truth:**
  - `[cat_blinking.webm @ 00:00]`: Alert feline aperture is a **horizontal-to-slightly-upturned almond** whose lateral canthus sits **~8–12° higher** than the medial canthus. The upper lid flattens slightly over the superior iris; the lower lid forms a smooth upward arc.
  - `[cat_looking_lotti.webm @ 00:08–00:15, 00:32–00:36]`: On pure white facial fur, there is **NO thick black eyeliner ring**. Instead, there is a razor-thin (`0.4–0.6 mm`) dark-brown/pink mucosal waterline hugged tight to the wet tear meniscus, plus a distinct **recessed medial canthus teardrop notch** angled downward toward the nasal bridge showing a tiny pinkish-white fold (plica semilunaris / caruncle).
  - `[cat_looking_finchen.webm @ 00:01–00:04]`: Even wide-open, the white sclera is almost completely hidden — only tiny slivers appear during extreme lateral gaze.
- **v3 failure & root cause:**
  - `01_straighten_and_detail_head.py:314–382` spawns a **detached cylindrical torus tube** (`Cat_EyeRim_L/R`, `tube_r = 0.00038`, offset `rad + 0.00018`, pitch-black `#1b120e`) floating over the ball instead of skin folding into a wet margin. It lacks a medial tear-duct recess, caruncle geometry, and tear meniscus strip.
  - `02_build_fur_cards_and_photo_coats.py:465–468` paints a **circular spherical-distance black ring** (`d_eye_min` from `12.0–14.2 mm`, plus AO to `18.5 mm`) directly onto `Cat_Body`. On white cats (`05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`, `04_persian_macro_head.png`), this produces smeared **clown/goggle halos** instead of crisp anatomical margins.
  - `build_v3_studio_card.py:1361–1368` renders the torus glossy and black at `renderOrder = 5`, visually cutting out the eye like a comic-book ink outline.

### 3.2 Upper Brow Fur Overhang, Socket Depth & Upper-Iris Shadow
- **Video truth:**
  - `[cat_blinking.webm @ 00:00, 00:04–00:07]`: Real cats have a prominent **supraorbital brow cushion** lined with short dark-directed hairs that physically overhangs the upper cornea by `1.5–3.0 mm`, casting a **soft curved shadow band dropping iris luminance ~45–65%** across the top `20–30%` of the eye (and clipping the top edge of bright catchlights!).
  - `[cat_looking_finchen.webm @ 00:10–00:12, 00:21–00:22, 00:39–00:40, 00:54]`: **Lid lag (eye-pitch coupling)** — whenever gaze pitches downward, the upper eyelid tracks smoothly downward to stay flush against the iris, never exposing a bare gap.
  - `[cat_grooming.webm @ 00:32–00:34]`: In 90° profile, the furred brow ridge clearly projects **anterior to the cornea apex**, sheltering the eye.
- **v3 failure & root cause:**
  - `01_straighten_and_detail_head.py:474–477` suppresses fur right around the eye (`fur *= smoothstep(0.016, 0.027, d_eye)`, forehead capped at `0.24`), eliminating brow overhang silhouette completely.
  - `06_looking_right.png`: In 3/4 view, the eyeball literally sits **flush on the flat cheek wall** like a glued-on glass marble. `Morph_RegalRagdoll` exacerbates this by translating the eye `−4.5 mm` forward (`03_morphs_rig_and_breed_gaits.py:270`).
  - `02_build_fur_cards_and_photo_coats.py:126` bakes only a weak `28%` static gradient (`upper_ao = 1.0 - 0.28 * smoothstep(0.22, 0.88, ny)`) into the flat PNG — completely erased visually by `emissiveIntensity: 0.20` (`build_v3_studio_card.py:1339`).

### 3.3 Upper + Lower Eyelid Blink, Cheek Squint & Nictitating Membrane
- **Video truth:**
  - `[cat_blinking.webm @ 00:01–00:03]`: A feline blink/slow-blink is a **bilateral orbicularis squeeze**:
    1. Upper lid descends **~65–75%** down the palpebral span, slightly faster laterally→medially.
    2. Lower lid + infraorbital cheek pad rises **~25–35%**, flattening the bottom arc and gently compressing whisker-cheek fur upward.
    3. At `00:01–00:02`, the **translucent pale-pink third eyelid (nictitating membrane)** briefly sweeps diagonally across the **lower-medial corner** (up and outward).
    4. At `00:03`, closed lids form a **soft curved seam bowed gently downward and rising ~10–14° laterally** with furred skin crease compression — never a razor-flat line.
    5. Forehead M-markings and brow cushion compress subtly downward during squint (`00:01–00:02`, `00:10–00:11`).
- **v3 failure & root cause:**
  - `03_morphs_rig_and_breed_gaits.py:174–217` generates only a tiny **rigid upper spherical flap** (`elev = 65°..137°`, `17.7 × 3.9 mm`), floating `0.28 mm` outside the cornea with matte solid-color `makeEyelidTexture()` (`build_v3_studio_card.py:517–530`, `roughness: 0.88`).
  - `build_v3_studio_card.py:1697–1701` rotates that single flap by `-Math.sin(blinkPhase * Math.PI) * 1.18` (`67.6°`). Zero lower-lid rise, zero cheek/brow squint blendshape, zero nictitating membrane, zero asymmetric slow-blink hold curve (`sin` snaps back immediately instead of easing through a relaxed squint!).

### 3.4 Corneal Depth, Parallax, Aqueous Refraction & Dynamic Iris/Pupil
- **Video truth:**
  - `[cat_blinking.webm @ 00:17–00:24]`: Turning the head `25–30°` reveals unmistakable **parallax and refractive shift**: the curved glossy cornea projects visibly in front of the flat iris plane, magnifying and subtly bending the far-side iris stroma inward.
  - `[cat_looking_finchen.webm @ 00:01–00:05 vs 00:33–00:35]` and `[cat_looking_lotti.webm @ 00:14 vs 00:32–00:35]`: Pupillary dynamics are a HUGE realism cue — smoothly morphing from narrow **soft-tipped vertical slit** (bright daylight, `[cat_blinking.webm @ 00:00]`) → tall oval (`[cat_looking_finchen.webm @ 00:01]`) → huge **round disk** (`[cat_looking_finchen.webm @ 00:05, 00:34]`, `[cat_looking_lotti.webm @ 00:32]`) leaving only a thin crisp ring of iris.
  - Real feline irises show **layered multi-hue optical depth**: dark recessed crypts & ciliary furrows, distinct inner **collarette/sphincter band** (often warmer olive/gold near pupil shifting to richer copper/amber or misty aqua-to-deep-sapphire rim), and a **soft translucent blue-grey/brown limbal ring** rather than a fuzzy pitch-black airbrush vignette.
  - Catchlights wrap tightly across the steeply curved `8.8 mm` corneal dome, sitting visually **in front of** the refracted iris and pupil (`[cat_looking_finchen.webm @ 00:01]`, `[cat_looking_lotti.webm @ 00:33]`).
- **v3 failure & root cause:**
  - `build_v3_studio_card.py:1342–1356`: Cornea uses `transparent: true, opacity: 0.14, roughness: 0.008, clearcoat: 1.0, depthWrite: false` — **zero refraction (`ior` absent), zero `transmission`, zero parallax UV ray-offset**. It is an empty soap bubble over a painted ball.
  - `build_v3_studio_card.py:1333–1341`: Iris has **`emissive: #ffffff, emissiveIntensity: 0.20`**, turning eyes into self-lit anime/LED marbles unaffected by head shadow!
  - `02_build_fur_cards_and_photo_coats.py:120–145` & inspected `iris_amber.png` / `iris_blue.png`: **Sharp-pointed football pupil baked as dead black pixels** (`col[is_pupil] = [0.006, 0.007, 0.010]`). Monotone flat tinting per breed with zero radial multi-hue variation, zero collarette, and fuzzy pure-black outer fade instead of translucent limbal darkening.
  - In `03_front_persian_exact.png` and `02_front_ragdoll_exact.png`, static eye forward axes + overly wide circular apertures produce a vacant, slightly **walleyed/cross-eyed stare** (no micro-saccades or vergence convergence onto the viewer/toy).

### 3.5 Nose Bridge Profile, Rhinarium Leather, Philtrum & Nostrils
- **Video truth:**
  - `[cat_grooming.webm @ 00:32–00:34]`: Textbook mesocephalic DSH 90° profile — gently sloping forehead → subtle shallow **nasal break** → **straight-to-slightly-convex nasal dorsum** → slightly proud (`~1–2 mm`) leather **rhinarium** with distinct **flat anterior shield plane**, crisp **philtrum** dropping vertically to meet the lip commissure, and **rounded chin** aligned slightly behind the nose tip.
  - `[cat_eating_pair.webm @ 00:18–00:20]`: Side 3/4 view confirms how narrow and crisp the nasal bridge is between the eyes, transitioning smoothly into rounded muzzle pads below.
  - `[cat_looking_finchen.webm @ 00:00–00:04]`: Nose leather shows a soft **cobblestone/pebbled micro-texture** with subtle **moist satin sheen** (specular highlights strictly on the dorsum/upper rim, dry matte hair immediately adjacent), flanked by **comma-shaped dark nostrils angled `~35–40°` outward/downward** and bounded by rounded fleshy alar rims.
- **v3 failure & root cause:**
  - `06_looking_right.png`: Profile reveals a **concave vertical ski-slope dish** ending in a tiny stuck-on pink bead — totally wrong bone structure for BOTH Ragdoll (modified wedge, gentle upper-third curve) AND DSH (straight bridge).
  - `02_build_fur_cards_and_photo_coats.py:481–493`: Nose leather is **purely painted onto smooth skin** using spherical distance `d_nose` (`6.0–13.5 mm`), and nostrils are **two painted dark ovals** at fixed `±3.8 mm, +1.2 mm Y, -1.2 mm Z` (`1.3–2.6 mm` radius) — zero recessed nostril cavities, zero alar wing lip, zero raised rhinarium rim, zero cobblestone normal map.
  - `03_morphs_rig_and_breed_gaits.py:82`: Single `Mat_CatV3Body` with constant `Roughness = 0.88` makes the nose leather **chalk-dry** (even though `_FURATTR.z` stores `wet_nose` in `01_straighten_and_detail_head.py:480`, the WebGL shader in `build_v3_studio_card.py` **never binds `wet_nose` to roughness or clearcoat!**).

### 3.6 Mystacial Whisker Pads, `:3` Mouth Grin & Tapered Vibrissae
- **Video truth:**
  - `[cat_blinking.webm @ 00:00]` & `[cat_looking_finchen.webm @ 00:01–00:04, 00:34–00:36]`: Muzzle features **two compact, plump, rounded bilateral mystacial pads** directly beneath/beside the nose leather separated by a crisp vertical **philtrum crease**. The resting mouth line (`ω`) is **nearly neutral/level laterally**, NOT swept far outward into a human smile!
  - `[cat_eating_pair.webm @ 00:43–00:48, 01:09–01:12]`: Resting chin tucks tightly and neatly below the lip line — never bulging outward like a heavy double-chin shelf.
  - **Whisker architecture (`[cat_blinking.webm @ 00:00–00:24]`, `[cat_looking_finchen.webm @ 00:01–00:04, 00:34]`):**
    - **Mystacial:** 4 staggered horizontal rows × ~12 hairs per side (~24 total), **shortest rostrally** near nose (`30–45 mm`), **longest in central rows 2–3** (`75–100 mm`, spanning ~1.0–1.25× head/body width). Upper 2 rows arch slightly **forward/outward then sweep gently back and down** in a continuous parabolic curve; lower 2 rows sweep downward/outward softly.
    - **Superciliary (brow):** Fine tapered wisps (typically 4–6 per side) sweeping **gracefully outward/forward at only ~25–45° above horizontal** curving back past the lateral temple — translucent and delicate.
    - **Genal (cheek) + mandibular (chin):** Subtle shorter fine vibrissae below cheek tufts and chin (missing in v3).
    - **Optical look:** Slightly **translucent glossy keratin** catching rim light (never opaque chalk white `#faf6f0`), tapering cleanly from `~0.25–0.32 mm` at follicle root to `<0.04 mm` invisible hair-fine tip!
- **v3 failure & root cause:**
  - **Static Joker/anime `:3` grin:** Baked directly into `hero_cat_a.blend` and reinforced by painted lip shadow (`02_build_fur_cards_and_photo_coats.py:471–479`, `lip_m`). Muzzle pads are smeared wide horizontally into puffy cheeks on ALL breeds (`01_front_bsh_exact.png`–`04_front_tabby_exact.png`, `06_ragdoll_macro_fixed.png`), with lumpy polygonal lower jaw creases.
  - **Rigid plastic whiskers:** `01_straighten_and_detail_head.py:388–442` builds **3-sided triangular prisms** (`range(3)`), **6 segments**, **uniform `r0 = 0.38 mm`**, identical linear droop (`0.014 + row_i*0.003`), flat opaque `#faf6f0` (`build_v3_studio_card.py:1377`), and **zero pad curvature normal alignment**.
  - **Absurd forehead needles:** Lines `426–429` shoot 4 thick white spikes at `d = (side*0.52, -0.22..+0.02, 0.82)` (~**55–60° straight vertical!**) out of the flat forehead — clearly visible stabbing upward like insect antennae in `04_persian_macro_head.png`, `05_tabby_macro_head.png`, and `06_looking_right.png`!

### 3.7 Ear Pinna Thickness, Henry's Pocket, Anterior Tufts & Artifacts
- **Video truth:**
  - `[cat_eating_pair.webm @ 00:26–00:35, 01:14–01:17]` & `[cat_grooming.webm @ 00:04–00:06, 00:57–01:01]`: The feline pinna is a **deep, sculpted cartilaginous funnel** with **2.0–3.0 mm thick rounded outer edges** (tapered softly toward the rounded apex), a complex concave interior (**concha / scapha** with antihelix cartilage folds/ridges), NOT a flat sheet!
  - `[cat_grooming.webm @ 00:04–00:06, 00:57–01:01, 01:12–01:14]`: **Henry's pocket (cutaneous marginal pouch)** sits unmistakably on the **lower posterior/lateral outer ear edge** (`~12–16 mm` slit forming an open folded skin pouch with pale inner lining).
  - `[cat_looking_finchen.webm @ 00:01–00:06, 00:33–00:35]`: **Anterior ear furnishings** grow densely *out of the anterior helix/tragus margin*, sweeping **medially and slightly downward/backward across the lower inner concha** as delicate translucent curved wisps — revealing soft pink vascularized ear skin behind them with subtle warm subsurface translucency.
- **v3 failure & root cause:**
  - **Paper-thin flat triangles & torn black creases:** `05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`, `05_tabby_macro_head.png`, `06_looking_right.png` all show **razor-thin jagged rims**, **crusty decimation triangles**, **black horizontal scratch/seam lines**, and a **floating white speck/artifact inside the BSH left ear**! Root cause: `hero_cat_a.blend` AI-gen ears collapsed + `AdaptiveDecimate` (`01_straighten_and_detail_head.py:261–268`, `ratio = 0.062`, `delimit = {"UV"}`) leaving dirty non-manifold/normal-flip creases.
  - **Zero Henry's pocket & zero tragus/antihelix ridges:** Ears read as flat concave cardboard cones.
  - **Floating inner-ear fur cards:** `02_build_fur_cards_and_photo_coats.py:626–635` scatters `42` flat cards (`10–17 mm × 6–10 mm`) randomly across `h_frac = 0.06..0.66` with `seed = ... + (lat, -0.011, 0.0)`, projecting onto **both inner and outer torn surfaces** and creating sharp flat grey/white patchy flakes inside the ear bowl (`05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`). Also, `build_v3_studio_card.py:1310` overrides ear card color toward flat off-white `(0.95, 0.92, 0.88)` instead of natural translucent root-matched tufts.
  - **7.8 mm ear asymmetry:** Baked from `hero_cat_a.blend` (`v3_landmarks.json`: `ear_L_tip.x = +64.2 mm`, `ear_R_tip.x = -56.4 mm`).

### 3.8 Why Morphing 1 Frozen Asymmetric Tabby Base Mesh Fails (Plus Body/Tail Coherence Note)
- **Every single breed inherits the exact same fatal defects from `hero_cat_a.blend`:**
  1. Same twisted asymmetric mid-stride pose (`FL/FR/HL/HR` paws offset up to `29 mm` Y, `15 mm` X) producing the identical **diagonal twisted neck/chest collar fold** visible in `01_front_bsh_exact.png`, `02_front_ragdoll_exact.png`, `03_front_persian_exact.png`, `04_front_tabby_exact.png`, and giant chest bulge in `06_looking_right.png`.
  2. Same `1.6 mm` nose offset, `7.8 mm` ear asymmetry, static `:3` grin, flat ski-slope nasal dish, and torn AI ear mesh.
  3. **Scale mismatch:** `eval_breed_deform` caps cranial changes at `2.2–5.8 mm`, whereas true Persian vs DSH differs by **`17.4 mm` cranial length and `+41.7%` cephalic index** (`PMC13359505`), and Ragdoll/BSH differ completely in ear placement, ear flare, forehead flatness vs dome, orbital depth, and nose-stop curvature.
- **Bonus visual note (adjacent silhouette):** `06_looking_right.png` also shows **pinecone/fish-scale scalloped tail cards** (`02_build_fur_cards_and_photo_coats.py:685–702`, `195` large wide dark-edged cards `20–34 × 12–19 mm`). Even on the head macro shots, the oversized blurred tail sticks right behind the left ear like a fuzzy brown cactus — distracting from the silhouette.

---

## 4. Exact Engineering Fix Specifications for v4

### 4.1 Asset Strategy: Clean Symmetrical Quad Topology + True Breed Skulls
**Stop patching `hero_cat_a.blend`.** Replace it with a clean, **100% X-mirrored (`abs(L.x + R.x) < 0.05 mm`), neutral symmetrical standing** quad-topology feline mesh (real scale: **`245 mm` shoulder height, `460 mm` nose-to-rump, `~96–108 mm` bizygomatic face width with plush coat**).

1. **Dedicated Base Skull/Head Archetypes (minimum 3, ideally 4 — NOT 5 mm vertex nudges):**
   - **Archetype A (`DSH_Mesocephalic`):** Skull index `~72`, cranial length `~75 mm`, straight nasal dorsum with mild `~150–160°` break, tall rounded-base pointed-tip ears (`~52–56 mm` H), oval-almond eyes (`1.50:1`, `+10°` lateral slant).
   - **Archetype B (`BSH_BroadCobby`):** Skull index `~80–84`, broad zygomatic arches (`MZW ~69–72 mm` bone + dense plush cheeks), taller rounded cranium, **shorter broad-based rounded-tip ears (`~42–46 mm` H) set wider apart**, short broad nose (`~20–22 mm` bridge) with gentle dip, large round-almond copper eyes (`1.28:1`, `+6°` slant).
   - **Archetype C (`Ragdoll_ModifiedWedge`):** Medium-large broad modified wedge, **flat plane between ears** (zero rounded dome!), straight nose with subtle upper-third curve, **medium rounded ears (`~48–52 mm` H) broad at base, tilted `+8–10°` forward**, large oval sapphire eyes (`1.38:1`, `+7°` slant) outer corner aligned with ear base, full neck bib.
   - **Archetype D (`Persian_Brachycephalic`):** Split into **Doll-Face** (head index `~88–94`, cranial length `~62–64 mm`, `-11–13 mm` nose recession, higher break, small low-set rounded ears `~36–40 mm` H) vs optional Show-Face (`~99`, `-17 mm` recession). **Rule:** Always co-sculpt the bony orbital margin WITH the eye position so eyeballs never bulge forward un-sheltered (`PMC8294563`).
   - *Topology budget (re-balanced):* `~28k–36k` quads total (or `45k–55k` tris after triangulate): **~16k–20k tris head** (clean concentric orbicularis/eye-loop × 8 rings, orbicularis oris/muzzle-pad loops, inner nasal cavity fold, double-walled ear pinna with Henry's pocket), **~24k–30k tris body/limbs/paws/tail** (eliminating the `6989`-tri starved body!).

### 4.2 Exact Blender Geometry & Rig Specs

1. **Eye Assembly (Per Eye, Symmetrical):**
   - **Eyeball Core (`CatEye_ScleraIris_L/R`):** Radius `10.5 mm` (`21.0 mm` diameter) centered inside the orbital cavity so **only the anterior ~38–42%** is visible through the palpebral fissure (never protruding!).
   - **Iris Plane / Shallow Concave Dish (Separate UV disk or recessed anterior face):** Diameter **`15.8–16.6 mm`** (`PubMed 3627798`), recessed **`4.1–4.4 mm`** behind the anterior corneal apex (`PMC12846405`, `PMC11921709`), slightly concave (`~0.5 mm` bowl dip at center) or flat with radial stroma normal map.
   - **Corneal Dome (`CatEye_Cornea_L/R`):** Separate smooth high-segment hemisphere cap (`32 × 16` quads) seamlessly bulging forward over the limbus with **corneal curvature radius `8.8 mm`** (`PMC8437713`, **NOT** the globe's `10.5 mm`!).
   - **Palpebral Skin Fold + Waterline + Tear Duct (Integrated on `Cat_Body` — DELETE `Cat_EyeRim` torus!):**
     - Continuous skin mesh turns **1.2 mm inward** to form the mucosal tarsal margin (thickness `0.6–0.8 mm`), textured dark brown/pink-grey per breed (NOT `#000000` paint halo!).
     - Sculpt **medial canthus teardrop notch** (`2.2 mm` deep inward-downward point) containing small pale-pink **caruncle / plica semilunaris** mesh (`1.8 × 2.5 mm`).
     - Add ultra-thin **`0.4 mm` wet tear meniscus ribbon** tucked along the lower waterline junction (`MeshPhysicalMaterial`, `roughness: 0.02`, `clearcoat: 1.0`, `transparent: true, opacity: 0.55`, subtle warm-pink fresnel).
   - **Blink & Expression Shape Keys (DELETE rigid upper-cap `Cat_Eyelid_L/R` flap!):**
     - Drive eyelid closure **directly via vertex Shape Keys on `Cat_Body`** (plus matching deformation on local brow/cheek fur shells):
       - `Blink_Upper_L/R`: drops upper lid margin **70%** across palpebral height, lateral side leading by ~`10°`, pulls supraorbital brow fur down `~1.5 mm`.
       - `Blink_Lower_L/R`: lifts lower lid margin **30%** + gently raises infraorbital cheek pad `~1.2 mm`.
       - `Eye_Squint_L/R`: partial `0.45` upper + `0.50` lower + brow furrow squeeze (for slow-blink / purr / bright light!).
       - `Lid_Lag_Down_L/R` & `Lid_Lag_Up_L/R`: couples upper lid vertically with eye pitch (±`18°`).
       - `Nictitating_L/R`: thin translucent pale-pink curved triangular membrane (`opacity ~0.72`, `roughness: 0.12`) emerging from medial-lower corner diagonally up-outward (fires subtly `0.15–0.35` on slow-blink onset and sleep transitions!).

2. **Rhinarium (Nose Leather), Philtrum & Mystacial Pads:**
   - Sculpt true raised triangular-shield rhinarium (`~11–13 mm W × 8–9 mm H`, protruding `1.5–2.2 mm` proud of muzzle fur line; flatter/wider `13–15 mm` for BSH, slightly smaller/recessed for Persian).
   - **Sculpt actual recessed comma-shaped nostrils** (`3.5 mm` curved slit, flared medially, narrow tail curling laterally-upward at `35–40°`), `2.5–3.5 mm` deep dark cavity (`Base Color #1a0909`, `Roughness 0.55`) with rounded `0.9 mm` fleshy alar rims.
   - Crisp vertical **`0.8 mm` recessed philtrum** dropping `~5–6 mm` from base of nose shield to neutral **`ω` upper lip junction** (flatten lateral upturned corners — kill the `:3` Joker grin!).
   - Sculpt **two compact bilateral rounded mystacial pads** (`~16–18 mm W × 11–13 mm H`, projecting `2.5–3.5 mm` forward beneath nostrils) and a neat **tucked chin** (`~2–3 mm` behind nose tip vertically in DSH profile).
   - Separate **material slot or PBR roughness/clearcoat mask** using baked `_FURATTR.z` (`wet_nose`): cobblestone Voronoi normal map (cell size `~0.35 mm`, bump depth `~0.12 mm`), `Roughness = 0.22–0.32` (drier `0.42` along lower alar edge), `Clearcoat = 0.55–0.75`, subtle warm red-pink subsurface scattering (`SSS weight 0.25`, radius `[1.0, 0.35, 0.25]`).

3. **Ear Pinna, Henry's Pocket & Anterior Tufts:**
   - Solid **double-walled manifold pinna** with **`2.2–2.8 mm` wall thickness** at lower lateral/tragus rim tapering smoothly to `~1.0 mm` rounded apex.
   - Sculpt **antihelix horizontal ridges + tragus bump** inside concha base so ear cavity catches directional light realistically.
   - Sculpt **Henry's pocket (`cutaneous marginal pouch`)** on the lower posterior-lateral margin: `12–15 mm` vertical/diagonal slit opening into a `3–4 mm` deep pocket lined with paler thinner skin.
   - Enable **warm pink ear-pinna subsurface backlighting** (`_FURATTR.y` `ear_sss`, wrap lighting + `vec3(0.92, 0.32, 0.24)` transmittance scaled by `pow(max(dot(-viewDir, lightDir), 0.0), 3.0)`).
   - **Replace floating ear cards** with **22–28 curved tapered strand ribbons per ear rooted STRICTLY along the anterior helix rim & tragus bump**, curving **medially-downward** across the lower inner bowl (`length 12–22 mm`, `width 2–4 mm`, alpha feathered to zero, color sampled directly from root skin + slight warm translucency, NOT flat white `0.95, 0.92, 0.88`).

4. **Whiskers & Vibrissae (Replace `build_symmetrical_whiskers` Completely):**
   - Cross-section: **4–5 sided circular tube** (`segs = 10–12` along arc, smooth quadratic Bézier curve!).
   - Radius taper: `r(u) = r0 * pow(1.0 - 0.92 * u, 1.35)` with `r0 = 0.24–0.30 mm` (finer than v3's chunky `0.38 mm`!).
   - **Mystacial pads (4 staggered rows × 3 columns = 12/side = 24 total; add 3–4 short rostral hairs for macro realism):**
     - Row 0 (upper, slightly mobile): root slightly rostral-dorsal, initial elevation `+12°`, slight forward bow (`-Y`), graceful downward droop (`droop = 0.14 * length`), length `38 → 78 mm` rostral-to-caudal.
     - Row 1 (longest sensory span): initial elevation `+3°`, length `48 → 95 mm`, gentle sweep aft `+Y` (`0.28 * length` parabolic bow).
     - Row 2: initial elevation `-5°`, length `45 → 88 mm`, outward-back sweep.
     - Row 3 (lowest): initial elevation `-14°`, length `34 → 64 mm`, soft downward drape.
     - Root each strand normal-aligned to **tiny pigmented follicle dimple** on the mystacial pad with small random variation (`±3°` angle, `±8%` length, asymmetric natural micro-bow!).
   - **Superciliary (brow):** 4–5 **ultra-fine (`r0 = 0.16 mm`)** hairs per side rooted along the **upper-medial brow ridge** (NOT center forehead!), initial direction **`+32°` elevation, `+45°` lateral, `-18°` forward**, sweeping gracefully **outward & curving gently backward** (NEVER straight vertical `0.82` spikes!).
   - **Genal & mandibular:** 2–3 fine shorter cheek vibrissae (`22–32 mm`, `r0 = 0.14 mm`) + 2–3 tiny chin vibrissae (`12–18 mm`).
   - **Material:** Translucent glossy keratin (`color: #f3efe8`, `opacity: 0.72` fading to `0.15` along `u ∈ [0.65, 1.0]`, `roughness: 0.22`, subtle rim backlight glint!).

5. **Fur Flow & Brow Overhang:**
   - Bake a **tangent-space fur-flow comb map** on the face (radiating cleanly outward from the nasal bridge, parting smoothly around the eyes, flowing backward across brow ridge and diagonally down across cheeks/jowls) so shell fur and alpha cards follow true feline hair whorls (`trichoglyphs`).
   - **Restore short directional supraorbital brow fur (`2.5–4.5 mm`)** sloping downward-outward right over the upper tarsal margin so the brow casts real soft occlusion onto the superior cornea (keep **inner 1.5 mm** mucosal margin clear!).
   - Add **soft thin tail-plume feathering** (reduce card width from `12–19 mm` to `4–7 mm`, eliminate dark borders) so tails read silky instead of pinecone-scaled (`06_looking_right.png`).

---

### 4.3 Exact Real-Time WebGL / Shader Fixes (Drop-In GLSL Specs)

Replace `CatEye_Iris_L/R` (`emissiveIntensity: 0.20`) and `CatEye_Cornea_L/R` (`opacity: 0.14`) in `build_v3_studio_card.py` with a **physically grounded 2-pass feline eye shader**:

#### Pass 1: Recessed Dynamic Iris Shader (NO baked pupil, NO fake emission!)
- **Texture (`iris_stroma_*_1024.png`):** Pure **iris ring only** (inner hole extends transparently to `r = 0.08` so the pupil can shrink to a razor slit without missing fibers!). Layer:
  1. High-freq radial ciliary fibers + darker recessed stroma crypts (baked **height/depth map** in alpha or green channel for internal shadow relief).
  2. Breed-accurate **multi-hue gradient** (e.g., BSH Copper: amber-gold collarette → deep burnt-copper mid → dark bronze-olive limbus; DSH Green/Amber: bright chartreuse-gold collarette → mossy emerald/amber mid → dark slate-amber limbus; Ragdoll Blue: pale ice-cyan peripupillary ring → rich sapphire fibrous mid → dusky steel-blue limbus).
  3. Crisp **soft translucent limbal ring** (`r = 0.86..1.00`) blending into warm off-white sclera (`#d8d2c8` with faint radial vessels, NOT `#000000`!).
- **Uniforms:** `uPupilOpen` (`0.08` bright-light vertical slit → `1.0` full dim-light round disk, smooth spring-driven from scene brightness + arousal/curiosity!), `uLookDir`, `uUpperLidY` (driven live by blink/squint + gaze pitch!), `uLightDir`.
- **GLSL Core Logic:**
```glsl
// 1. Dynamic feline vertical-slit → round-disk pupil SDF (smooth rounded tips, NEVER sharp polygon cusps!)
float wX = mix(0.085, 0.72, pow(uPupilOpen, 0.82)); // slit half-width
float wY = mix(0.66,  0.74, uPupilOpen);            // slit half-height
// Superellipse exponent smoothly shifts almond (p=1.55) → circle (p=2.0)
float pExp = mix(1.55, 2.0, smoothstep(0.15, 0.85, uPupilOpen));
vec2 q = abs(uvCentered) / vec2(wX, wY);
float sdf = pow(pow(q.x, pExp) + pow(q.y, pExp), 1.0 / pExp);
float pupilMask = smoothstep(0.96, 1.02, sdf);

// 2. Aqueous Refraction Parallax Offset (anterior chamber depth ~4.1 mm / 16.5 mm ≈ 0.25!)
// Project view ray in iris tangent space across curved cornea normal (IOR 1.376 air→cornea→aqueous):
vec3 refractDir = refract(-viewDirLocal, corneaNormalLocal, 1.0 / 1.376);
float irisDepth = 0.26 * (1.0 - smoothstep(0.0, 0.92, dot(uvCentered, uvCentered)));
vec2 refrUv = uvCentered - refractDir.xy * (irisDepth / max(abs(refractDir.z), 0.35));

// 3. Re-map iris stroma fibers radially as pupil dilates (muscles compress outward!)
float rRef = length(refrUv);
float rNorm = clamp((rRef - 0.50 * wX) / max(1.0 - 0.50 * wX, 0.25), 0.0, 1.0);
vec2 fiberUv = normalize(refrUv + 1e-5) * mix(0.16, 0.95, rNorm);
vec3 irisCol = texture2D(uIrisStromaTex, fiberUv * 0.5 + 0.5).rgb;

// 4. Collarette/sphincter rim shading + internal fiber normal bump + tapetum subtle retroreflection
float collarette = exp(-pow((rRef - mix(wX, 0.72, 0.18)) * 9.0, 2.0));
irisCol *= mix(1.0, 0.82, collarette); // faint shaded ridge around pupil
float limbus = smoothstep(0.76, 0.99, rRef);
irisCol = mix(irisCol, uLimbalColor, limbus * 0.72);

// 5. Real curved Upper-Eyelid + Brow Overhang Shadow (45–68% drop, moves live with lid pitch/blink!)
float lidEdge = uUpperLidY - 0.12 * refrUv.x * refrUv.x;
float upperShadow = mix(0.36, 1.0, smoothstep(lidEdge + 0.08, lidEdge - 0.24, refrUv.y));
// Soft ambient socket rim falloff around sclera perimeter
float socketAO = mix(0.58, 1.0, smoothstep(1.04, 0.74, rRef));

vec3 finalEye = mix(vec3(0.004, 0.005, 0.008), irisCol * diffuseLight, pupilMask);
// Subtle tapetum lucidum glint ONLY when light ray & view ray nearly align (angle < 18 deg) & pupil open:
float tapetum = pow(max(dot(viewDirWorld, -lightDirWorld), 0.0), 18.0) * smoothstep(0.35, 0.9, uPupilOpen) * (1.0 - pupilMask);
finalEye += uTapetumColor * tapetum * 0.35; // amber-green or ruby-blue for blue-eyed cats!
finalEye *= upperShadow * socketAO;
```
- **Delete** `emissive: #ffffff, emissiveIntensity: 0.20` entirely!

#### Pass 2: Wet Refractive Cornea Dome (`CatEye_Cornea_L/R`)
- Pure **specular + Fresnel reflection layer** (zero opaque milky fog!):
  - `MeshPhysicalMaterial`: `color: "#000000"`, `transparent: true`, `opacity: 0.0`, **`blending: THREE.AdditiveBlending` (or custom Fresnel alpha `mix(0.04, 1.0, pow(1.0 - NdotV, 5.0))`)**, `roughness: 0.015`, `ior: 1.376`, `clearcoat: 1.0`, `clearcoatRoughness: 0.01`, `envMapIntensity: 1.8` (down from blasted `3.6`!), **masked softly by the exact same live upper-lid shadow (`upperShadow`)** so softbox window catchlights are naturally clipped by the overhanging brow and blink lid!
- **Add micro-gaze life:** Tiny involuntary eye microsaccades (`±0.6–1.2°` every `0.8–2.5 s`) + **vergence convergence** onto camera/cursor/toy + **eyelid lag** coupled to gaze pitch!

#### Pass 3: Skin/Nose/Ear Material Upgrade
- Wire `_FURATTR.z` (`wet_nose`) into `bodyMesh` roughness (`mix(0.88, 0.24, wetNose)`), clearcoat (`wetNose * 0.72`), and high-frequency rhinarium cobblestone normal map.
- Wire `_FURATTR.y` (`ear_sss`) into warm backlight subsurface scattering (`#eb523d`).
- Wire smooth **head-to-fur-shell shadow** so shells around brow ridge actually darken the eye crevice instead of glowing bright rim light right on the eye margin.

---

## 5. Prioritized Execution Roadmap & Objective Acceptance Gates

| Priority | Work Package | Key Deliverables | Acceptance Gate (Macro Render Check) |
| --- | --- | --- | --- |
| **P0** | Clean symmetrical base mesh + dedicated breed skulls | Replace `hero_cat_a.blend` with X-symmetric neutral-stance quad mesh (`DSH`, `BSH`, `Ragdoll`, `DollPersian`); remove frozen pose crease & AI ear cracks | `|L.x + R.x| < 0.2 mm` across eyes/ears/nose/paws; 90° profile shows breed-accurate nasal stop & zero ski-slope dish; Persian cranial length `≤ 0.85×` DSH |
| **P0** | Integrated socket, eyelid blink + dynamic refractive eye shader | Delete `Cat_EyeRim` torus & rigid upper-cap `Cat_Eyelid`; build continuous mucosal margin, tear duct, meniscus, ShapeKey upper+lower blink + squint + nictitating membrane; 2-pass parallax SDF eye shader | Zero floating black rings on white fur; 3/4 turn shows clear corneal dome refraction & `~4 mm` depth; pupil smoothly sweeps slit→round; upper brow casts `≥ 45%` curved shadow band across top `20–30%` of iris |
| **P1** | Sculpted rhinarium, neutral `:3`-free muzzle & organic vibrissae | Sculpt comma nostrils (`35–40°`), raised pebbled wet nose (`Roughness 0.24`), compact mystacial pads, tucked chin; replace 3-sided needle whiskers & vertical forehead spikes with smooth tapered curved tubes | Side profile matches `[cat_grooming.webm @ 00:32–00:34]`; specular glint strictly on wet nose shield; brow vibrissae angle `≤ 45°` elevation; whiskers taper invisibly at tips |
| **P1** | Thick ear pinnae, Henry's pocket & anterior tuft flow | Double-walled `2.2–2.8 mm` ear cartilage, inner antihelix folds, marginal pouch (Henry's pocket), root-matched anterior helix tufts (delete 42 scattered ear-bowl cards) | Rear/3/4 shot matches `[cat_grooming.webm @ 00:57–01:01]`; zero black seam cracks or white floating ear specks; warm backlit ear translucency |
| **P2** | Brow overhang fur flow, micro-saccades & tail silk fix | Facial trichoglyph comb map, supraorbital `2.5–4.5 mm` overhang fur, vergence + lid lag + arousal pupil response, narrower silky tail plume cards | Full 10-breed side-by-side macro sheet passes blind comparison next to `cat_blinking.webm @ 00:00/00:02`, `cat_looking_finchen.webm @ 00:01`, `cat_looking_lotti.webm @ 00:32` |

---

## 6. Reference Citations
1. Ultrasound biomicroscopy of normal feline anterior segment (`PMC12846405`, Jan 2026) — corneal thickness `0.59 mm`, ACD `4.11 mm`, peripheral ACD `3.11 mm`, ICA `28.89°`, iris thickness `0.35 / 0.54 mm`.
2. Comparative iridocorneal angle in cats vs dogs (`PMC11921709`, Mar 2025) — feline ACD `4.52 mm` vs canine `3.76 mm`.
3. Keratometry in 73 normal domestic cats (`PMC8437713`) — mean corneal curvature radius `8.82 ± 0.49 mm` (median `8.85 mm`).
4. Corneal thickness & diameter (`PubMed 3627798`) — central corneal thickness `0.755 mm`, H × V diameter `16.5 ± 0.60 × 16.2 ± 0.61 mm`.
5. Ocular biometry (`PubMed 9492923`) — live cat axial globe length `20.91 ± 0.53 mm`.
6. Craniofacial morphometrics, Persian vs DSH (`PMC13359505`, Jun 2026) — head index `99.43` vs `70.18`, cranial length `57.77` vs `75.18 mm`, cranial height `42.42` vs `39.23 mm`.
7. Brachycephaly & exophthalmos CT study (`PMC8294563`) — facial index `256.03` vs `186.64`, skull index `94.55` vs `72.26`, cranial index `85.20` vs `61.48`, craniofacial angle `14.41°` vs `20.27°`.
8. British Shorthair craniometry (`PMC12374551`, Aug 2025) — male `MZW 68.6–69.0 mm`, `CL 75.1–75.7 mm`, `VL 30.2 mm`, `GLN 23.4 mm`, `GFB 52.7 mm`.
9. Video references: `cat_blinking.webm`, `cat_looking_finchen.webm`, `cat_looking_lotti.webm`, `cat_eating_pair.webm`, `cat_grooming.webm` (`helium_research/videos/`).
