# 04 — Real Breed Morphology, Coat Texture & Silhouette Photo/Video Audit

**Confidence:** HIGH (all 8 current studio renders, 11 real Wikimedia Commons photographs, 1 real cat video, and 3 build scripts inspected directly; CFA/GCCF/TICA breed standards cross-checked).
**Verdict:** 🔴 **Current studio breeds read as one shared skull/body with millimeter morph nudges and flat airbrushed coats — NOT distinct authentic breeds.** Fixing this requires separate breed-accurate macro silhouettes (ear set/spacing, cheek/jowl mass, muzzle stop depth, leg/paw bone thickness, tail drape), real anatomical coat stratification via per-zone length/clump/flow/AO maps, sharp hair-broken bicolor masks, and breed-correct pigmentation (eyes, nose leather, lip/eye rims, paw pads).

---

## 1. Evidence Inventory (Real Media Downloaded & Inspected)

All real reference media were pulled from Wikimedia Commons (`User-Agent: CatResearchBot/1.0`) into `helium_research/photos/` and inspected alongside `verify_v3/` studio renders and `cat_looking_finchen.webm`.

| Breed | Real Reference File(s) Inspected | Studio Render(s) Inspected | Primary Audit Finding |
|---|---|---|---|
| **Blue-White British Shorthair** (`02_bsh_blue_white`) | `real_bsh_blue_white.jpg` (Jack Flash blue bicolor), `real_bsh_blue_adult.jpg` (adult British Blue) | `01_front_bsh_exact.png`, `05_bsh_macro_fixed.png`, `07_bsh_walk_fixed.png` | Ears too tall/close/pointy; jowls far too narrow; coat looks pale sky-blue plaster, not dense stand-up slate plush; inverted-V climbs too high up forehead; skinny legs & paws. |
| **Seal Bicolor Ragdoll** (`01_ragdoll`) | `real_ragdoll_seal_bicolor.jpg` (seal point + seal bicolor pair), `real_ragdoll.jpg` (outdoor blue lynx profile) | `02_front_ragdoll_exact.png`, `06_ragdoll_macro_fixed.png` | Zero silky flowing mane/ruff or britches silhouette; brown forehead mask fades like spray paint instead of sharp seal inverted-V; dirty stipple dots on muzzle; paper-clipping ear cards. |
| **Doll-Face Odd-Eye White Persian** (`05_persian_oddeye`) | `real_persian_oddeye.jpg` (true odd-eye white Persian), `real_persian_white.jpg` (doll-face white), `real_oddeye_white.jpg` (odd-eye white macro) | `03_front_persian_exact.png` | **Defect:** `white_grey_tail` mode paints a grey tail & grey ear tips onto a white Persian! Zero billowing cloud ruff/ear shelf; fox-long muzzle; harsh dark eyeliner ring instead of pink lid. |
| **Cream-White British Longhair** (`03_blh_cream_white`) | `real_blh_cream.jpg` (high-res cream BLH) | *(shares `bicolor_saddle` + `0.68 BSH + 0.35 Persian` morph)* | Same `bicolor_saddle` hard-coded shape; zero massive round neck ruff, zero horizontal cheek halo, zero long paw toe-tufts; cream color `(0.78,0.58,0.34)` is too dark/muddy tan. |
| **Ginger Tabby** (`04_ginger_tabby`) | `real_ginger_tabby_macro.jpg` (studio macro), `real_ginger_tabby_full.jpg` (full body), `real_ginger_tabby.jpg` *(rejected: hat)* | `04_front_tabby_exact.png`, `08_tabby_walk_fixed.png` | Best-looking coat of the 4 only because it uses a photo texture — but **identical skull/muzzle profile** to BSH, **dark UV-seam squares** on left elbow & hock, latex-dipped white socks. |
| **Silver Chinchilla** (`08_silver_chinchilla`) | `real_silver_chinchilla.jpg` (doll-face silver macro), `real_chinchilla_golden_silver.jpg` (silver + golden pair) | *(code-audited in `02_build_fur_cards_and_photo_coats.py` + `build_v3_studio_card.py`)* | **Defect:** Assigned `iris_violet` eyes instead of emerald/sea-green! Missing black kohl eye/lip/nose-rim outline & brick-red nose; flat grey saddle replaces delicate 1/8-length black hair tipping. |
| **Golden Tabby / Chinchilla** (`06_golden_tabby`) | `real_chinchilla_golden_silver.jpg` (right cat: real golden shaded/chinchilla) | *(code-audited)* | **Defect:** Literally `orange_tabby * (0.86, 0.80, 0.60)` with `iris_bluegrey`! Real golden chinchilla/tabby has honey-apricot undercoat, black hair tipping, emerald-green eyes, black kohl rims, rose-brick nose, black paw pads. |
| **Tuxedo Longhair** (`07_tuxedo_longhair`) | `real_tuxedo_longhair.jpg` (Spanky longhair tuxedo) | *(code-audited)* | Uses identical symmetric `bicolor_saddle` mask as Ragdoll/BSH/BLH, pink nose `(0.78,0.38,0.40)` instead of black/charcoal, and `0.42 Ragdoll + 0.65 Tabby` sleek morph with `Walk_Brisk` instead of lush ruff/toe-tufts. |
| **Seal Point Himalayan** (`09_seal_himalayan`) | `real_ragdoll_seal_bicolor.jpg` (left kitten: true seal colorpoint shading & mask reference) + CFA Persian/Himalayan standard | *(code-audited)* | **Note:** Dedicated Himalayan Wikimedia file hit HTTP 429; coat colorpoint reference comes from real Seal Point kitten in `real_ragdoll_seal_bicolor.jpg` + CFA Persian Himalayan standard. Morph is `0.88 Persian + 0.25 Ragdoll` — misses extreme cobby body, short thick legs, ultra-deep cloud fluff & tiny low ears. |

**Video Reference Inspected (`cat_looking_finchen.webm`, calico-tabby bicolor shorthair):**
- White-to-color mask boundaries are **razor-crisp** at the skin level and broken only by **individual combed strands overlapping ~3–6 mm** — NEVER soft 15–25 mm airbrushed spray-paint blurs.
- White chest/cheek fur never reads as `#FFFFFF` chalk because **form curvature, ambient occlusion inside neck folds, and cool bounce shadows** push shaded white down to `#B8BAC0–#D2CFC8` while key-lit rims sit near `#F0ECE4`.
- Inner ear furnishings fan **horizontally outward** from the lower anterior ear edge as translucent soft tufts, never standing vertically like dark slivers inside the concha.

---

## 2. Systemic Root Causes Found in Code & Geometry (Why Every Breed Looks Identical)

These structural defects affect **all 9 breeds simultaneously** and directly explain the user's rejection of *"same bones, only change the color of her skin"* and *"flat/fake white coats"*:

1. **Millimeter-scale morphs cannot change skull type (`03_morphs_rig_and_breed_gaits.py:327–357`):**
   - Base model (`v3_landmarks.json`): body length ~54.6 cm (nose to tail tip), withers ~30–32 cm, inter-pupillary distance `5.32 cm`, nose projection `3.20 cm` forward of eye plane, nose drop `2.56 cm` below eye line, ear height `4.7 cm` tilting **31° outward** with sharp tips and `7.1 cm` base spacing (`12.1 cm` tip span).
   - Current morph deltas across all 4 targets are **tiny surface nudges**:
     - Ear tip height: BSH `-4.2 mm`, Persian `-5.5 mm`, Ragdoll `+2.8 mm`, Tabby `+6.2 mm` — **zero change to ear width, ear base height, lateral spacing, or rounded tip arc.** Every breed wears the exact same tall fox-like ears.
     - Cheek/jowl width: BSH `+5.8 mm`, Persian `+5.0 mm`, Ragdoll `+4.0 mm`, Tabby `-3.2 mm` (total spread `9.0 mm`, vs real adult BSH-to-Tabby spread of **~35–48 mm** including fur volume!).
     - Muzzle projection (`Y`): BSH `+2.2 mm` back, Persian `+4.8 mm` back, Tabby `-3.0 mm` forward (total spread `7.8 mm`, vs real Doll-Face Persian-to-Tabby spread of **~16–22 mm**).
     - Lower legs & paws: **zero morph displacement below `z = 0.055 m`!** Skinny stick paws are identical on massive cobby BSH, plush Persian, and lean Tabby.
     - Tail: radial inflation only (`+5 mm` BSH to `+18 mm` Ragdoll) on the exact same rigid J-hook tube — zero silky gravity drape or feathering on Ragdoll/Persian.
2. **Hard-coded shared procedural mask (`02_build_fur_cards_and_photo_coats.py:359–380, 401–425`):**
   - `01_ragdoll`, `02_bsh_blue_white`, `03_blh_cream_white`, and `07_tuxedo_longhair` ALL execute the **exact same `bicolor_saddle` geometry equations**! Every single one gets an identical blurry inverted-V, identical dorsal saddle, and identical tail dip.
   - `bicolor_face` starts the inverted-V too high/wide and uses `mapr(..., -0.008, 0.014)` (`22 mm` soft transition band), creating a **sprayed-on plaster fade** instead of crisp hair-broken pigmentation.
3. **Chalky, directionless white coats (`02_build_fur_cards_and_photo_coats.py:317, 383–385`):**
   - White base varies only `0.87x–1.04x` with one global isotropic-ish noise multiplied by `(1.4, 0.24, 0.78)` **ignoring body UV flow** (vertical chest, curving shoulders, down-swept legs, radial cheeks, wrapped tail).
   - **Zero baked cavity/root AO**: no darkening in eye hollows, under-chin, chest creases, shoulder pockets, armpits, groin, or between toes.
   - **Zero shadow hue shift** (no cool slate-blue/lavender ambient shadows vs warm ivory key lights).
4. **Chest/neck shelf crease & asymmetric base mesh (`01_straighten_and_detail_head.py:134–186`, `v3_landmarks.json:79–99`):**
   - Visible thick drooping dewlap/sleeve crease across the front chest in `01_front_bsh_exact.png`, `02_front_ragdoll_exact.png`, `03_front_persian_exact.png`, `07_bsh_walk_fixed.png`, and `08_tabby_walk_fixed.png` — caused by un-yawing an asymmetric source mesh around `neck_pivot = (0, -0.176, 0.258)`.
   - Base paws are skewed asymmetrically (`HL` `y=0.173`, `HR` `y=0.144` — a **29 mm fore-aft skew**; `FR` `x=-0.051`, `FL` `x=+0.038`).
5. **Broken sparse fur cards (`02_build_fur_cards_and_photo_coats.py:571–702`, `v3_cat_meta.json:46`):**
   - Only **597 cards total** — **ZERO** cards on torso, flanks, spine, britches, lower legs, paws, or brow!
   - Ear cards (`42 inner + 10 tip` per ear) sample the concave concha with `arch=0.0018`, **self-clipping through the ear mesh** and creating ugly **dark torn-paper slivers** in `05_bsh_macro_fixed.png` and `06_ragdoll_macro_fixed.png`.
   - Transferred normal `(0.85 * nrm + 0.15 * up)` ignores clump shadow depth and catches harsh dark lighting on inner ears.
6. **Universal dark eyeliner & dirty whisker-pad stippling (`02_build_fur_cards_and_photo_coats.py:449–468`):**
   - Paints a universal dark brown-black eyeliner `(0.028, 0.018, 0.015)` onto **every breed** (wrong for white Odd-Eye Persian, cream BLH, and pink-rimmed areas of bicolor masks!).
   - Voronoi noise `Scale=340.0` produces dirty smudge speckles along the lower cheek/chin (`06_ragdoll_macro_fixed.png`) instead of clean horizontal follicle rows inside convex whisker pads.
   - Whiskers pierce directly out of the upper brow/inner ear rim as thick rigid white needles (`05_bsh_macro_fixed.png`, `06_ragdoll_macro_fixed.png`).
7. **Visible UV seam squares (`08_tabby_walk_fixed.png`):**
   - Dark rectangular texture-seam discontinuities on the Ginger Tabby's left fore-elbow and left hind hock (`cat_albedo_1k.jpg` seams).
8. **Incorrect breed eye/nose pigments (`build_v3_studio_card.py:56–147`, `02_build_fur_cards_and_photo_coats.py:517–527`):**
   - `08_silver_chinchilla`: **violet eyes** (`iris_violet`) instead of **emerald/sea-green** with black kohl rim!
   - `06_golden_tabby`: **blue-grey eyes** (`iris_bluegrey`) instead of **emerald-green** with black kohl rim!
   - `05_persian_oddeye`: grey tail + grey ear tips painted onto a white odd-eye Persian!
   - `07_tuxedo_longhair`: pink nose on a black-masked tuxedo face (typically black/charcoal or mottled!).
   - `02_bsh_blue_white`: pale pastel sky-blue `#8EA0B5` rendered under bright lighting instead of rich matte slate-blue `#4E535D–#5D636F`!

---

## 3. Brutally Honest Breed-by-Breed Visual Teardown

### 3.1 Blue-White British Shorthair (`02_bsh_blue_white`)
- **Real photos (`real_bsh_blue_white.jpg`, `real_bsh_blue_adult.jpg`) vs renders (`01`, `05`, `07`):**
  - **Ear set/size/spacing:** Real BSH ears are **small-to-medium, broad-based, heavily rounded tips, set low and WIDE apart** on the outer rim of a massive round skull, leaving a **broad flat dome between them**. Our render has **tall, narrow, pointed upright ears** too close together (`7.1 cm` base span), giving a lynx/DSH look.
  - **Cheek/jowl bone vs fur:** Real BSH has massive **round "teddy bear / chipmunk" jowls** (both thick zygomatic bone + standing plush coat) giving face width:height ≈ **1.25:1**. Our render (`05_bsh_macro_fixed.png`) is nearly circular/vertical (`~1.0:1`) with flat pinched cheeks and a protruding chin shelf.
  - **Muzzle stop depth:** Medium, broad, short-ish muzzle with **prominent round whisker pads** and a **gentle nose dip** (NOT flat Persian stop, NOT pointy fox bridge). Profile in `07_bsh_walk_fixed.png` shows a flat vertical forehead drop with weak whisker pads.
  - **Body, legs, paws, tail:** Real BSH is **cobby, heavy-boned, deep broad chest ("no neck"), thick pillar legs, large round firm paws, thick-based medium tail with blunt rounded tip** (`real_bsh_blue_adult.jpg`). Our `07_bsh_walk_fixed.png` has thin spindly limbs, tiny flat paws, a saggy throat fold, and a skinny upturned foam tube tail.
  - **Coat stratification:** **Short (`18–25 mm`), ultra-dense, crisp stand-up plush double coat** with matte velvet feel — hairs stand **~40–60° off the skin** rather than lying flat, creating subtle **horizontal pile-parting creases** across the broad chest and shoulder fold! NOT silky draping cards and NOT smooth painted plaster.
  - **Bicolor white mask:** Real classic blue-white BSH (`real_bsh_blue_white.jpg`) has a **crisp, tight inverted-V starting right between the eyes** (barely above the inner brow!), widening past the whisker pads onto the chin, connecting smoothly to a **pure white bib, broad chest, belly, and all 4 lower legs/paws**; matte slate blue (`#4D535E`) blankets crown, ears, outer cheeks, entire back, flanks, upper thighs, and tail — hair-broken edge (~3–5 mm feather, NOT 22 mm blur!).
  - **Pigmentation:**
    - **Eyes:** Deep **burnished copper / burnt amber** (`#C86C14`–`#E38F22`, darker limbal rim, NEVER lemon-yellow!). Slightly recessed beneath heavy brow plush.
    - **Nose leather:** Pink (`#DE9DA3`) when inside white mask; slate-blue (`#4B4F59`) on solid blue. Matte pebbled texture.
    - **Eye/lip rims:** Pale pink/dusty-rose inside white mask area (blue-grey where blue touches upper outer lid!).
    - **Paw pads:** Bubblegum pink (`#CF8690`) on white paws (blue-grey only where blue hair reaches pad edge).

### 3.2 Seal Bicolor Ragdoll (`01_ragdoll`)
- **Real photos (`real_ragdoll_seal_bicolor.jpg`, `real_ragdoll.jpg`) vs renders (`02`, `06`):**
  - **Ear set/size/spacing:** Medium-sized ears, broad base, rounded tips, **set wide on outer corners with distinct slight forward tilt** (`~10–15°` forward pitch!), creating a **broad flat plane between the ears** (modified wedge skull — NOT round BSH dome, NOT sharp upright cat-ear points).
  - **Cheek/jowl bone vs fur:** Longer, softer oval/modified-wedge face than BSH; fullness comes from **lush cascading ruff & cheek fringe**, NOT blocky bulldog jowls.
  - **Muzzle stop depth:** Gentle **slight curve** in profile (between straight tabby and gentle BSH dip), strong firm chin aligning beneath nose tip, prominent soft rounded muzzle (`real_ragdoll.jpg`).
  - **Body, legs, paws, tail:** **Large, long, heavy-boned rectangular torso** (`1.12–1.18x` body length vs BSH!), plush heavy legs, **large round tufted paws** with toe-tufts, and a **very long lush feathery plume tail** sweeping with soft gravity droop (`>= length of body`).
  - **Coat stratification:** **Semi-long (`35–75 mm` body, `80–110 mm` ruff & britches, `90–130 mm` tail plume)**, **silky rabbit-like single-dominant coat** (sparse undercoat — hairs **lie sleekly draped along flow contours**, NOT puffing out like cotton balls!). Strong **4-zone stratification**: (1) short velvet plush on muzzle/forehead/paws (`10–18 mm`), (2) medium sleek-flowing saddle (`35–55 mm`), (3) **huge dramatic cascading neck ruff / chest bib** (`80–110 mm`), (4) **fluffy feathered rear-thigh "britches" & sweeping bottle-brush plume tail** (`90–130 mm`).
  - **Bicolor white mask (CFA/ACF standard):** **Symmetrical centered inverted-V of white** starting on the forehead just above the eyes, widening strictly across nose, whisker pads, and chin — **MUST NOT extend past the outer aperture of the eyes!** Rich dark seal-brown mask surrounds both eyes, temples, cheeks, and ears. **Pure white ruff, chest, belly, all 4 legs & paws.** Back/saddle is **warm cream-fawn-to-taupe** (`#9C8674`–`#BFA995`, shade lighter than points!), **never uniform dark chocolate plaster**; tail and ears are deep seal chocolate (`#2E1E16`–`#3D291E`).
  - **Pigmentation:**
    - **Eyes:** Vivid **oval sapphire/sky-cerulean blue** (`#1E6FD9`–`#5AA9F5`), larger/more oval than BSH, angled slightly upward at outer corners.
    - **Nose leather:** Baby pink (`#E5A2AE`) for bicolor! *(Dark seal `#231814` for seal colorpoint only.)*
    - **Eye rims:** Dark seal charcoal (`#2C1E17`) around blue eyes inside the seal mask; pale pink lip edge inside white muzzle!
    - **Paw pads:** Baby pink (`#DC95A0`) on white paws.

### 3.3 Doll-Face Odd-Eye White Persian (`05_persian_oddeye`)
- **Real photos (`real_persian_oddeye.jpg`, `real_persian_white.jpg`, `real_oddeye_white.jpg`) vs render (`03`):**
  - **CRITICAL BUG:** Remove `white_grey_tail` mode immediately! Odd-eye white Persian is **100% pure luminous ivory-white** head-to-tail (ZERO grey tail, ZERO grey ear tips!).
  - **Ear set/size/spacing:** **Small, rounded tips, set VERY LOW and VERY wide apart** (`~10–11 cm` base span), **partially buried inside huge horizontal ear furnishings** fanning `35–55 mm` sideways! Our render (`03_front_persian_exact.png`) shows tall bare upright ears sticking straight up off a smooth crown!
  - **Cheek/jowl bone vs fur:** Broad, massive round skull hidden inside a **360° cotton-cloud cheek/ruff halo** — head silhouette is almost **circular-to-wide-cloud** with zero visible neck gap!
  - **Muzzle stop depth:** Traditional **Doll-Face** (NOT extreme flat peke-face!): **short broad dainty nose** projecting only `~16–19 mm` forward of the eye plane (ours is `27.2 mm`!), **soft gentle stop** with nose tip aligned near **lower eye rim**. Chin firm and aligned vertically with nose.
  - **Body, legs, paws, tail:** **Compact cobby low-slung body**, short thick sturdy legs **almost buried under skirt fur**, **huge round fluffy tufted paws**, **short-to-medium enormously plush round bottle-brush tail**.
  - **Coat stratification:** **Very long (`60–140 mm`) double cloud coat** with **dense cottony undercoat pushing fine guard hairs outward ~55–75°** from skin — **drastically different from Ragdoll!** Ragdoll lies flat & silky; Persian **billows outward off the body** in layered radial cloud locks (`ruff 100–140 mm`, `flanks 75–110 mm`, `belly skirt 90–120 mm`, `tail plume 100–130 mm`), **plus long wispy ear furnishings (`40–60 mm`) and long paw toe-tufts (`15–25 mm`).**
  - **How real white stays NOT chalky (`real_persian_oddeye.jpg`):** Key-lit hair tips reach warm ivory (`#F4F2EC`); mid-coat base sits at pearl (`#DEDDD9`); **deep clump shadow troughs drop to cool sky-slate (`#9CA4AE`–`#B2B8C0`)**, **ear interiors glow translucent peach-pink (`#E5B2AE`)**, and **backlit rim wisps scatter warm sunlight** (`#FFF9EE`).
  - **Pigmentation:**
    - **Eyes:** Large, round, wide-set **odd eyes** — one deep **copper/honey-amber** (`#C9680E`), one clear **ice-cerulean blue** (`#4E9EE0`).
    - **Nose leather:** Delicate **rose/coral pink** (`#E08C8C`), matte tiny button heart-shape.
    - **Eye/lip rims:** **Unpigmented pale rosy-pink** (`#C89898`) — REMOVE the harsh `#070504` black eyeliner ring currently baked onto white Persians!
    - **Paw pads:** Clear soft pink (`#DF9AA3`).

### 3.4 Cream-White British Longhair (`03_blh_cream_white`)
- **Real photo (`real_blh_cream.jpg`) vs current setup (`02_build_fur_cards_and_photo_coats.py:520`):**
  - **Morphology:** Shares the **heavy cobby BSH bone structure** (broad round massive skull, small-to-medium rounded wide-set ears, thick "no-neck" chest, short thick pillar legs, large round paws, medium blunt thick tail) — **NOT** the elongated Ragdoll or tiny-framed Persian!
  - **Coat stratification:** **Medium-long (`35–75 mm` body, `70–100 mm` massive round lion ruff & chest bib, `80–105 mm` thick plush tail, `25–35 mm` horizontal cheek tufts, `15–25 mm` toe tufts)**. Crucial difference from Ragdoll: **rich, dense undercoat makes the long hair stand UP and OUT in a fluffy plush teddy cloud** (standing `~40–55°` rather than draping flat!).
  - **Color & mask:** Current cream `(0.78, 0.58, 0.34)` looks like dark tan/orange-brown! Real cream is **soft pastel buff/champagne cream** (`#E5C8A0`–`#F0DEC0` outer, `#D6B080` warm apricot-cream shadow troughs — cool-free warm ivory highlights `#FAF2E6` on white ruff/bib/paws!). Crisp hair-broken bicolor white mask (`inverted-V` between eyes, pure white ruff/chest/belly/4 legs), matching BSH bicolor rules — **subtle ghost tabby swirls on forehead/cheeks** only at low contrast (`~8%`)!
  - **Pigmentation:**
    - **Eyes:** CFA/GCCF standard for cream-white bicolor BLH is **deep copper / burnished amber-gold** (`#CC6E16`) — *(olive/green only for shaded/golden BLH)*.
    - **Nose leather / lip rims / paw pads:** Soft **pink** (`#E0979B`), matte fine pebble grain.

### 3.5 Ginger Tabby (`04_ginger_tabby`)
- **Real photos (`real_ginger_tabby_macro.jpg`, `real_ginger_tabby_full.jpg`) vs renders (`04`, `08`):**
  - **Ear set/size/spacing:** **Tallest, most alert, narrowest-spaced ears** of the 9 breeds (still naturally curved tips — never razor-sharp devil horns), angled slightly upright-forward (~15° lateral splay), very short sleek fur on pinna with visible peach-pink skin translucency.
  - **Cheek/jowl bone vs fur:** **Leanest, most athletic skull** — clean modified wedge, **zero heavy jowls or cloud ruff**, visible jawline muscle taper into slender athletic neck (`face width:height ≈ 1.0:1`).
  - **Muzzle stop depth:** Longest, sleekest nose bridge of the 9 breeds (`~30–34 mm` projection from eye plane), **gentle flat-to-slight dip** (no stop break!), firm chin.
  - **Body, legs, paws, tail:** Lithe, sinuous, long-waisted runner with **tucked flank, lean muscular shoulders, slender agile legs, small oval paws, long sleek whippy tapered tail** (no plume).
  - **Coat stratification:** **Short (`14–22 mm`), sleek, close-lying glossy single/light-undercoat (`~10–20°` lift angle!)** that **hugs shoulder/rib/haunch anatomy** and shows crisp **agouti hair banding**! Real individual hairs alternate **warm cream-apricot -> bright ginger -> rich burnt-cinnamon tip**, producing shimmering anisotropic golden sheen on shoulder curves and spine (`real_ginger_tabby_macro.jpg`).
  - **Markings & white spotting:** Fix the **UV seam squares** on left elbow/hock (`08_tabby_walk_fixed.png`)! Author clean: (a) **sharp forehead `M` / scarab**, (b) **2–3 horizontal cheek mascara lines**, (c) **mackerel/classic dark cinnamon swirls (`#8A3B0E`) over apricot-gold agouti base (`#D88E42`)**, (d) **spine dorsal line + banded tail rings with dark tip**, (e) **leg bracelets**, and (f) optional **hair-broken white locket/belly/socks** (NOT flat latex-dipped straight lines!).
  - **Pigmentation:**
    - **Eyes:** Rich **burnished amber-copper-gold** (`#CC7210`–`#E6A228`) with fibrous radial stroma & dark thin limbal rim.
    - **Nose leather:** **Terracotta-brick pink** (`#D68072`) with **darker rim pencil-line** and **authentic subtle black lentigo freckles** (classic hallmark of real orange tabbies visible right in `real_ginger_tabby_macro.jpg`!).
    - **Eye/lip rims:** Warm dark rust-brown (`#4E2918`) thin liner (black lentigo dots allowed on lips).
    - **Paw pads:** Pinkish terracotta (`#CE837A`), mottled only where orange fur touches pad edge.

### 3.6 Silver Chinchilla (`08_silver_chinchilla`)
- **Real photos (`real_silver_chinchilla.jpg`, `real_chinchilla_golden_silver.jpg`) vs current code:**
  - **Morphology:** **Doll-Face Persian bone structure** — compact cobby body, broad round skull, **small wide-set rounded ears**, short dainty doll-face nose with gentle stop, **huge billowing round ruff**, thick short legs buried in plush skirt, massive tufted paws, lush short-medium bottle-brush tail.
  - **CRITICAL PIGMENTATION FIXES:**
    - **Eyes:** Change immediately from `iris_violet` (`build_v3_studio_card.py:131`) to **luminous emerald / sea-green** (`#4FB596`–`#7ED4B4`) with **bold jet-black kohl eye rims** (`#111316`)!
    - **Nose leather:** **Brick-red / dusty terracotta-rose** (`#C46A62`) **sharply outlined in jet-black charcoal** (`#181A1E`)!
    - **Lips & whisker-pad stipple:** Subtle **black lip outline** & delicate silver-charcoal whisker-pad dusting (`real_silver_chinchilla.jpg`).
    - **Paw pads:** **Jet-black** (`#1D1E22`) — iconic CFA Silver Chinchilla trait!
  - **Coat stratification & tipping (NOT grey saddle!):** Pure sparkling **snow-white undercoat (`7/8` of hair length = pure white!)**, with **razor-fine jet-black/charcoal tipping ONLY on the outer `1/8` tip** across the back, flanks, head crown (faint forehead `M`), upper legs, and tail top (`real_silver_chinchilla.jpg`). **Chin, ear tufts, chest ruff, stomach, and underside of tail = 100% pure tipped-free white!** Shader must render **tip-angle darkening / Fresnel sparkling silver** (pure white head-on where you see the shaft, misty sparkling pewter-silver at grazing angles where tips align!).

### 3.7 Remaining 3 Requested Breeds (Compact Spec for Pipeline Completeness)

- **Golden Tabby / Shaded Golden (`06_golden_tabby`, `real_chinchilla_golden_silver.jpg` right cat):**
  - *Morphology:* Doll-Face Persian / plush BLH hybrid (`cobby, wide-set small ears, gentle short muzzle, cloud ruff, big tufted paws, lush plume tail`).
  - *Fix:* Replace lazy `orange_tabby * (0.86, 0.80, 0.60)` and `iris_bluegrey`! Use **warm honey-to-apricot undercoat (`#E7C58B`–`#F2D8A6`)** tipped in **dark seal-black (`#1E1A16`, outer `1/4–1/3` on back/crown/tail/legs, crisp forehead `M`, faint cheek lines & leg bracelets)**; pure pale cream chin/ruff/chest/belly; **vivid emerald-green eyes (`#48B088`) with thick black kohl liner**; **rose-brick nose outlined in black**; **black paw pads**.
- **Tuxedo Longhair (`07_tuxedo_longhair`, `real_tuxedo_longhair.jpg`):**
  - *Morphology:* Medium-large agile-plush domestic longhair (between Ragdoll & Tabby — natural wedge head, medium upright ears with white ear furnishings, flowing ruff, tufted paws, long feathery plume tail). Stop sharing Ragdoll's symmetric inverted-V!
  - *Mask & coat:* **Unique asymmetric tuxedo mask** (e.g. crisp white muzzle/chin + tiny asymmetric white nose-bridge blaze, black forehead/ears/eyes/back/tail, pure white chest bib/tuxedo front, white belly, white mittens/socks, ~5–8% crisp hair-broken edges). **Jet-black coat must NOT be `#000000` flat void**: albedo `#181A20`–`#242730` with **high glossy cool-blue/silver specular sheen** (`roughness ~0.35–0.45`) and subtle brown-charcoal warm undertone on sunlit tips (`real_tuxedo_longhair.jpg`).
  - *Pigmentation:* **Black/charcoal velvet nose leather (`#1C1C20`)** (or realistic mottled black-pink — NOT solid bright pink!), **dark black lip edges**, **luminous yellow-green / amber-chartreuse eyes (`#B8C450` or `#D49A28`)**, **black or mixed pink-black paw pads**.
- **Seal Point Himalayan (`09_seal_himalayan`, `real_ragdoll_seal_bicolor.jpg` left kitten + CFA standard):**
  - *Morphology:* **Pure Persian body type** — compact cobby barrel, **massive short thick legs, huge round tufted paws**, very low tiny rounded wide-set ears engulfed in white/cream ear fluff, **short broad doll-face nose with soft gentle stop** (`~16–19 mm` projection), enormous **cloud double coat (`60–140 mm`)** billowing outward off the body (NOT sleek flat Ragdoll drape!).
  - *Colorpoint gradient:* Warm **ivory-cream/fawn body (`#E4D2BA`)** with subtle warm shading on flanks/shoulders; **deep rich seal-chocolate mask (`#251711`–`#38231A`)** covering **entire nose, whisker pads, chin, around eyes, feathering cleanly out to cheekbones** (NOT sharp bicolor cut!), **dark seal ears, dark seal lower legs/feet/stockings, and dark seal plush bottle-brush tail**.
  - *Pigmentation:* **Vivid deep sapphire-blue eyes (`#1562C9`)**; **dark seal-black/brown nose leather (`#1F1512`)**; **dark seal eye & lip rims**; **dark seal-brown paw pads (`#221714`)**.

---

## 4. Quantitative Target Spec — Breed Morphology & Proportions

All deltas are relative to an **adult medium domestic cat baseline (`~52–54 cm` nose-to-tail-base-scaled canonical rig, `withers ≈ 0.30 m`, `IPD = 5.32 cm`)** so breeds diverge at real-world **centimeter scale**, not 2–5 mm nudges!

| Parameter | Current Studio Base (`v3`) | BSH Blue-White | BLH Cream-White | Ragdoll Seal Bicolor | Persian Odd-Eye White | Ginger Tabby | Silver Chinchilla | Golden Tabby | Tuxedo Longhair | Seal Himalayan |
|---|---|---|---|---|---|---|---|---|---|---|
| **Face Width : Height** | ~1.00 : 1 (all breeds!) | **1.25 : 1** (massive jowls) | **1.26 : 1** (jowl + ruff) | **1.06 : 1** (mod. wedge + ruff) | **1.28 : 1** (round cloud) | **0.96 : 1** (athletic wedge) | **1.28 : 1** (round cloud) | **1.24 : 1** (plush round) | **1.04 : 1** (lithe + ruff) | **1.28 : 1** (round cloud) |
| **Ear Height (mm)** | 47 mm (Δ -5.5..+6.2) | **34–38 mm** | **34–38 mm** | **44–48 mm** | **28–33 mm** | **49–54 mm** | **29–34 mm** | **33–38 mm** | **43–47 mm** | **28–33 mm** |
| **Ear Base Spacing (mm)** | 71 mm (fixed!) | **92–98 mm** (wide!) | **92–98 mm** | **82–88 mm** | **96–104 mm** (very wide!) | **66–72 mm** (close/alert) | **96–104 mm** | **90–96 mm** | **74–80 mm** | **96–104 mm** |
| **Ear Tip Shape & Pitch** | Sharp, 31° out, 0° fwd | Broad base, **rounded**, 28° out | Broad, rounded, **tufted** | Broad, rounded, **12° fwd tilt** | Tiny, blunt, **buried in fluff** | Tall, slightly curved, **16° out** | Tiny, blunt, buried | Small-med, rounded | Med, pointed, white tufts | Tiny, blunt, buried |
| **Cheek/Jowl Bone+Fur ΔX** | Δ -3.2..+5.8 mm | **+16 mm bone + 14 mm pile** | **+16 mm bone + 32 mm ruff** | **+6 mm bone + 30 mm ruff** | **+10 mm bone + 45 mm cloud** | **-4 mm bone (lean)** | **+10 mm + 45 mm cloud** | **+10 mm + 35 mm cloud** | **0 mm + 28 mm ruff** | **+10 mm + 45 mm cloud** |
| **Nose Projection (mm fwd of eye plane)** | 32.0 mm (Δ -4.8..+3.0) | **23–26 mm** (gentle dip) | **23–26 mm** (gentle dip) | **26–29 mm** (slight curve) | **16–19 mm** (doll stop) | **31–34 mm** (long straight) | **16–19 mm** (doll stop) | **18–22 mm** (soft stop) | **27–30 mm** (clean wedge) | **16–19 mm** (doll stop) |
| **Body Length / Mass Scale** | 0.93–1.06 uniform | **0.96L / 1.15W** (cobby) | **0.98L / 1.16W** (cobby) | **1.16L / 1.12W** (large rect) | **0.92L / 1.14W** (compact) | **1.06L / 0.88W** (sleek) | **0.90L / 1.12W** (dainty) | **0.94L / 1.14W** (cobby) | **1.05L / 0.96W** (lithe) | **0.92L / 1.16W** (cobby) |
| **Lower Leg & Paw Scale** | **1.00 (unmorphed!)** | **1.24x thick, big round paws** | **1.24x thick + toe tufts** | **1.14x heavy + toe tufts** | **1.26x short pillar + plush** | **0.88x slender oval paws** | **1.24x short plush paws** | **1.20x plush paws** | **0.96x + toe tufts** | **1.26x short pillar + plush** |
| **Tail Length & Posture** | Same rigid J-tube | Med, blunt tip, 22 mm rad | Med, plush cloud, 50 mm rad | **Long (1.18x)**, **draped plume**, 65 mm rad | Med-short, **huge brush**, 68 mm rad | Long sleek whip, **14 mm rad** | Med-short, brush, 65 mm rad | Med, plush brush, 58 mm rad | Long feathery drape, 48 mm rad | Med-short, brush, 68 mm rad |

---

## 5. Required Coat, Fur-Length, Clump, Lift & Pigment Maps Per Breed

Stop using a single `fur_card_sheet.png` + global float `fur` scale! Each breed requires **6 per-breed texture/data maps** authored in canonical UV space (with `flow` + `length` + `clump` + `lift` + `mask` + `AO`):

- **`coat_albedo`** (`2048×2048` sRGB): Hair-broken mask edge (`2–5 mm` anisotropic feather along flow map, never 22 mm blur!), anatomical markings, agouti bands / 1/8 tipping where applicable, **NO baked high-exposure white (`max diffuse sRGB ≤ 0.86–0.90` on white fur!)**, zero UV seams.
- **`fur_length_mm`** (`512×512` Linear grayscale, encoded `0–150 mm`): Per-zone anatomical length (`muzzle/bridge`, `forehead`, `ear_pinna`, `ear_furnishing`, `cheek_ruff`, `chest_bib`, `back_saddle`, `flanks_belly`, `britches`, `lower_legs`, `paw_toes`, `tail`).
- **`fur_lift_deg`** (`512×512` Linear): Controls hair stand-off angle from skin (`10–20°` sleek lying tabby vs `45–60°` stand-up BSH plush vs `55–75°` Persian cotton-cloud vs `20–35°` silky draped Ragdoll!).
- **`fur_clump_map`** (`512×512` RGB Linear: `R=clump_width`, `G=clump_contrast/root_ao`, `B=tip_taper/strayness`): Defines plush micro-pile splits (BSH) vs long silky separated ribbon locks (Ragdoll/Tuxedo) vs airy fanned cotton clusters (Persian/Chinchilla).
- **`flow_map`** (`512×512` RG tangent-space): Anatomical grooming vectors — radial outward from nose bridge across cheeks/brow, sweeping horizontally out of lower ear concha, cascading downward over chest bib/ruff, flowing aft along spine/flanks, downward on legs to toes, fanning backward-downward along tail plume.
- **`baked_root_ao`** (`1024×1024` Linear): Ray-traced/curvature cavity occlusion (`under_chin`, `neck_folds`, `armpits`, `groin`, `eye_sockets`, `ear_concha`, `toe_gaps`) so white coats read as **sculpted 3D velvet**, never flat chalk!

### Per-Breed Fur Stratification & Pigmentation Matrix

| Breed | Coat Type & Lift Angle | Length Zones (mm): Muzzle / Cheek / Back / Bib / Britches / Toe / Tail | Clump Style | Eye Color (CFA/GCCF) | Nose Leather | Eye & Lip Rims | Paw Pads |
|---|---|---|---|---|---|---|---|
| **BSH Blue-White** | Stand-up plush double coat (**45–60°**) | 8 / 22 / 22 / 28 / 26 / 0 / 32 | Tight velvet micro-tufts; horizontal chest-fold parting | Deep Copper `#C86C14` | Pink `#DE9DA3` *(blue if solid)* | Pink in white; slate where blue touches | Pink `#CF8690` |
| **BLH Cream-White** | Stand-up plush semi-long (**40–55°**) | 10 / 45 / 55 / **90** / 75 / **20** / **95** | Thick bouncy cloud locks; big horizontal cheek halo | Deep Copper `#CC6E16` | Soft Pink `#E0979B` | Soft Pink | Pink `#DF9AA3` |
| **Ragdoll Seal Bicolor** | Silky draped single-dom (**20–35°**) | 10 / 38 / 52 / **105** / **95** / **18** / **125** | Long silky separated ribbon plumes; gravity drape | Sapphire Blue `#2273DC` | Baby Pink `#E5A2AE` | Seal `#2C1E17` around eye; pink lip | Baby Pink `#DC95A0` |
| **Persian Odd-Eye White** | Billowing cotton cloud double (**55–75°**) | 12 / **58** / **95** / **135** / **105** / **22** / **125** | Airy wide radial cloud tufts; zero flat collar | L: Amber `#C9680E`, R: Ice Blue `#4E9EE0` | Rose Pink `#E08C8C` | **Pale Rosy-Pink `#C89898`** (NO black!) | Soft Pink `#DF9AA3` |
| **Ginger Tabby** | Tight glossy agouti shorthair (**10–20°**) | 6 / 14 / 18 / 20 / 20 / 0 / 22 | Smooth continuous satin; 3-band agouti hairs | Amber-Gold `#D48216` | Brick-Pink `#D68072` + black freckles | Rust-Brown `#4E2918` | Terracotta `#CE837A` |
| **Silver Chinchilla** | Billowing cloud, **1/8 black tip** (**55–75°**) | 12 / **55** / **90** / **130** / **100** / **22** / **120** | Airy cloud; pure white shaft + black tip Fresnel | **Emerald Green `#56BA9A`** | **Brick-Red `#C46A62` w/ black outline** | **Jet-Black Kohl `#111316`** | **Jet-Black `#1D1E22`** |
| **Golden Tabby** | Plush/cloud, **1/4–1/3 black tip** (**45–65°**) | 10 / 48 / 75 / **110** / 88 / **18** / **105** | Warm honey-gold base + dark tipped dorsal mantle | **Emerald Green `#48B088`** | **Rose-Brick `#C96F66` w/ black outline** | **Jet-Black Kohl `#141518`** | **Black `#1E1F23`** |
| **Tuxedo Longhair** | Silky flowing longhair (**22–38°**) | 9 / 34 / 48 / **90** / 78 / **18** / **105** | Glossy black ribbons (`#1B1E24` + cool spec!) + crisp white bib | Chartreuse/Amber `#B8C450` | **Black `#1C1C20`** *(or mottled)* | **Black `#151619`** | Black / Mixed |
| **Seal Point Himalayan** | Billowing cloud double (**55–75°**) | 12 / **55** / **90** / **130** / **105** / **22** / **125** | Airy cloud + warm fawn/seal point temperature fade | Deep Sapphire `#1562C9` | **Dark Seal `#1F1512`** | **Dark Seal `#221611`** | **Dark Seal `#221714`** |

---

## 6. Top Priority Action Checklist (Before Any More Coat Tweaks)

1. **Re-sculpt canonical base mesh first:** Fix asymmetric paws (`HL/HR` 29 mm skew), remove chest/throat dewlap shelf from `01_straighten_and_detail_head.py`, clean the Ginger Tabby UV seams on elbow/hock, and establish true **3-archetype skull+body sculpts** (or full-amplitude morphs): **(A) Cobby Teddy** (`BSH/BLH`), **(B) Doll-Face Cloud** (`Persian/Chinchilla/Himalayan`), **(C) Rectangular Semi-Long** (`Ragdoll/Tuxedo`), **(D) Sleek Hunter** (`Ginger Tabby`) — including **lower-leg/paw thickness & ear spacing/width**!
2. **Stop sharing `bicolor_saddle` & fix glaring breed errors:** Unique masks per breed (`BSH` tight blue mask, `Ragdoll` exact CFA inverted-V stopping inside outer eye corners, `Tuxedo` asymmetric blaze + black nose, `Persian Odd-Eye` pure white with pink lids, `Silver Chinchilla` 1/8 tipping + emerald eyes + black kohl + black paw pads, `Golden Tabby` honey-apricot + black tipping + emerald eyes + black kohl, `Seal Himalayan` soft radial mask).
3. **Replace sparse 597-card ear-clipping setup with multi-zone anatomy-driven fur system** (see parallel report `05_realtime_fur_rendering_aaa_teardown.md`): eliminate inner-ear dark clipped card slivers, replace vertical needle brow whiskers with delicate arched placements strictly on muzzle pads + 2–3 faint supercilium arcs, add real paw toe-tufts, chest ruff volume, cheek halos, and thigh britches.
4. **Kill chalky white forever:** Cap pure white diffuse albedo `≤ 0.88`, bake anatomical cavity + root AO, add cool-shadow vs warm-rim scatter (see `06_eye_optics_skin_sss_lighting.md`), and render real directional hair clumps driven by tangent `flow_map` + per-breed `fur_lift_deg`.
5. **Fix eye/nose/whisker-pad realism:** Replace uniform `Scale=340` Voronoi chin smudges with 4 clean curved follicle rows strictly on puffy whisker pads; remove global black eyeliner override; add subtle pink inner-ear SSS glow and pebble normal + wet clearcoat on breed-accurate nose leathers (plus lentigo freckles on Ginger Tabby!).
