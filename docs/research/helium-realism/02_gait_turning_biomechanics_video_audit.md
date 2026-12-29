# Real Cat Locomotion, Turning & Quadruped Biomechanics Video Audit

**Author:** `he-gait-motion`  
**Date:** 2026-12-29  
**Scope:** Native video vision audit of real domestic cat motion vs. our current 36-bone Blender rig (`03_morphs_rig_and_breed_gaits.py`), v3 walk/turn renders (`07_bsh_walk_fixed.png`, `08_tabby_walk_fixed.png`, `08_turn_step_pivot.png`), and WebGL locomotion runtime (`build_v3_studio_card.py`).  
**Repository safety:** Read-only audit; zero files modified inside `<REPO_ROOT>`.

---

## 0. Executive Summary — Why the User Said *"Walking in Space, All Walk the Same, Never Turn Around"*

Every single user complaint traces directly to **quantifiable mathematical bugs** in our current rig and runtime loop (`HIGH` confidence — verified by executing the exact equations against `v3_landmarks.json` and `v3_cat_meta.json`):

| # | Root-Cause Bug | Current Value (Measured) | Real Cat Reference | User-Visible Symptom |
|---|---|---|---|---|
| **1** | **Reversed footfall sequence** (`p = (ph + phase_off) % 1.0` sign bug, lines 804, 849–852) | `BL (0.00) -> FR (0.26) -> BR (0.50) -> FL (0.76)` (**diagonal-sequence** primate walk) | `LH (0.00) -> LF (0.20–0.24) -> RH (0.50) -> RF (0.70–0.74)` (**lateral-sequence** direct-register) | Hindpaw steps forward into a *descending* ipsilateral forepaw instead of its vacated print; alien, clumsy gait |
| **2** | **Speed & cadence 2.5×–4.5× too slow** (`v3_cat_meta.json` lines 9–29) | `0.137–0.252 m/s`, `17.4–25.2 cm` stride, `1.00–1.40 s` cycle (even toy chase = `0.357 m/s`) | `0.49–0.76 m/s` (`0.43–0.60 m/s` Froude-scaled to `W=26 cm`), `36–48 cm` stride, `0.59–0.77 s` cycle | Classic **"walking in space" / underwater slow-mo** float |
| **3** | **Abnormal wide-stance waddle + L/R asymmetry** (`v3_landmarks.json` lines 79–100) | Front `8.9 cm` (`1.3 cm` asym.), Hind `11.7 cm` (`1.5 cm` asym.); `Walk_Cobby` = `10.5 / 13.8 cm` | Unconstrained cat: **`2.5–3.2 cm`** midline tightrope (`PMC4122701`, `Frontiers Vet Sci 2025`) | `Walk_Cobby` literally matches an *experimentally destabilized* wide-stance lab gait (`12.5/13.1 cm`) |
| **4** | **`Turn_Step` skates at 0.27–0.61 m/s** (`build_v3_studio_card.py` lines 1602–1613) | Root rotates `2.55–3.30 rad/s` (`146–189°/s`) over a linear-in-place clip (`rest_p.copy()`) | Planted paws stay world-locked (`0.00 m/s` slip); turning pivots *around* planted paw pairs | Planted paws slide sideways **2×–4× faster than the cat walks** |
| **5** | **Backwards turn causality + 20.8° yaw cap** (`lines 929–940`, `1585`, `1599–1688`) | Root turns frame 1; `Turn_Step` keys `Head=0°`; procedural head+neck capped at **`20.8°` total**; idle wait `8.5–13.5 s` | Eyes -> Head **`60–110°`** -> Ears -> Shoulders -> Forepaws -> Spine C-curve -> Hindpaws | **"Act like they never turn around"** — tank-turret spin on a lazy Susan |
| **6** | **Toe-off plunges underground** (`lines 754–756`, `810`, `818`) | Rigid 1-bone `Paw_FL/BL` rotates `+14°` around ankle (`z=3.4 cm`), pushing toe tail **`-7.0 mm` down** (`-11.2 mm` at `+25°`) | Digitigrade paw rolls around **floor-pinned toe pads (`z=0`)** while carpus lifts vertically | Slipper-like paws stabbing downward through the mat at liftoff |
| **7** | **Frozen scapula + 2-bone hindlimb excludes femur** (`lines 511–530`, `728–756`, `854–863`) | `Shoulder_L` fixed at `z=24.4 cm` (no slide); 2-bone IK hits **99.6% max-reach clamp** (`14.1 cm` sweep); `Hip_L` (femur) driven blindly outside IK | Floating clavicle + sliding scapula (`±1.5–2.5 cm` dorsal ridge); 3-segment spring leg (`Scapula/Humerus/Radius`, `Femur/Tibia/Metatarsus`) | Tabletop rigid back, wooden L-bracket hind hocks, stiff locked elbows |
| **8** | **Hard `z < 0.165` skinning cut + 3 recycled walk clips** (`lines 583–606`, `BREED_DEFS` lines 56–147) | `+10.0` weight barrier slices through elbow/stifle height; **6 of 9 breeds** share identical `Walk_Plush` (`0.153 m/s`) | Smooth joint falloff over flexion creases; mass/limb-length/coat-drape change cadence, duty, head carriage & tail inertia | Dark pinched crease on tabby elbow/hock (`08_tabby_walk_fixed.png`); **"they all walk the same"** |

**Target Outcome:** Upgrade `Cat_Rig` from **36 → 56 bones**, fix direct-register lateral-sequence gait timing and Froude-scaled speeds, replace linear-in-place turning with a **6-beat world-locked turning choreography**, and add runtime **contact-pin IK + velocity-matched playback (no `0.48×` clamp) + spring-driven scapula/tail/spine/pouch**.

---

## 1. Evidence Sources & Media Audited

### 1.1 Real Cat Video Observations (Watched Natively via `view_file`)
All videos live under `.../scratch/helium_research/videos/`. Note: Wikimedia Commons API returned HTTP 429 on bulk category queries; one direct 480p VP9 transcode download (`Black_Cat_walking.webm`) verified byte-identical to `cat_walking_black.webm` (`md5: a2e79c6f30df7872335e12fe1d511275`) and was deleted to avoid duplication. Classic gridded side-profile Muybridge Plates **716** (`muybridge_716_cat_walk.jpg`) and **718** (`muybridge_718_cat_trot.jpg`) were downloaded from the National Gallery of Art IIIF endpoint and inspected visually.

#### A. `cat_walking_black.webm` (`00:00–00:18`, lean-medium domestic shorthair on grass)
- **[00:00–00:03] Midline walk/brisk approach:** Forepaws step directly onto one narrow centerline (nearly zero horizontal gap between `LF` and `RF`). Head stays **horizon-locked** in pitch and roll while the **dorsal scapular blades piston visibly above the thoracic spine** (`00:03`: left scapula crests over the withers during stance loading while right shoulder drops).
- **[00:04–00:05] Brake + 90° pivot turn:** At `00:04`, hind leg stays planted and deeply extended back behind hip while forepaws widen slightly right to arrest momentum; **spine already curves laterally clockwise** as the head snaps right. At `00:05`, full side profile: forelegs stand straight beneath chest, **head turns ~90° right while torso stays perpendicular**; tail stands tall curving distally as counterbalance.
- **[00:06–00:08] Extreme independent neck yaw with zero foot slip:** All four paws stay **rock-solid pinned in grass (`0 mm` drift)** across 3 full seconds while the neck+head coil **`~100–110°` left** over the left shoulder (`00:07`), ears radar-lock toward camera, and the upper 40% of the tail drifts right to counterbalance.
- **[00:09–00:11] Walk re-initiation & forepaw cross-step:** Head leads straight at camera (`00:09`); front paws step diagonally across the chest centerline (`00:10`) before the pelvis follows.
- **[00:12–00:15] Textbook multi-beat standing turn:** `00:12` head snaps right while both forepaws remain planted -> `00:13` shoulders twist clockwise and left forepaw lifts to pivot -> `00:14` entire ribcage + lumbar spine bends into a **sweeping C-curve** -> `00:15` hind legs walk cleanly around the arc behind forelegs.
- **[00:16–00:18] Direct-register exit:** Narrow midline tracking past lens; distal 40% of tail exhibits gentle sinusoidal lag behind upright tail base.

#### B. `cat_snow_walk.webm` (`00:00–00:14`, heavy long-coat Siberian/Ragdoll-class weight reference)
- **[00:00–00:04] Cautious low-CoM snow walk:** Nose drops low first (`00:01`) while rear stays high in snow; forepaw probes downward gently before committing weight (`00:03–00:04`). Notice **heavy chest ruff and flank fur drape lags 100–200 ms** behind torso shifts.
- **[00:05–00:08] High-inertia tight turn out of snow:** `00:05` chin tucks down-right eyeing exit -> `00:06` **chest swings through and laterally compresses before hindpaws unplant from snow** -> `00:07` narrow sternum-aligned placement with plush brush tail raised high -> `00:08` left turn across gravel shows clear **Head -> Neck -> RF cross-step -> Ribcage C-curve -> Trailing hind arc** cascade.
- **[00:09–00:13] Continuous curved arc walk (angular-momentum tail):** `00:09` side profile (diagonal-up brush tail, sniffing forward-down head). `00:10–00:11` progressive clockwise curve: **tail swings *outward* opposite the turn direction** to counteract yaw inertia. `00:12–00:13` rear view shows tail dropping into relaxed low arc as head lowers.
- **[00:14] Heavy side profile:** Shorter, smoother, damped stride cadence than `cat_walking_black.webm`; visibly rounder dorsal back arch and wider chest/ruff mass.

#### C. `cat_play.webm` (`00:00–00:25`, agile young tabby hunter — athletic extreme-ROM reference)
- **[00:01–00:03] Halt + massive hind extension & spine elongation:** `00:02` right hindleg stretches almost straight behind hip (`hip angle ~140°+`), pelvis high, sternum dropped low, nose dipping to inspect prey. `00:03` hindleg tucks smoothly under hip (direct-register recovery) while forepaws stay glued in dirt.
- **[00:04–00:06] Coiled torque -> airborne 180° whip-turn:** `00:04` hindpaws brace **wider than shoulders** for lateral pushoff torque. `00:05` **forequarters launch clockwise off ground while RH pushes fully extended**, tail whips left to drive angular spin. `00:06` lands with dramatic thoracic-lumbar axial twist (impossible on a rigid single-bone torso).
- **[00:07–00:08] Single-paw load + digit splay:** `00:08` RF lifts above shoulder height with wrist curled & toes splayed while LF carries 100% front load.
- **[00:09–00:14] Seated hip lock + instant head snap:** `00:11–00:12` head rotates **~90°** past shoulder while pelvis/hindpaws remain completely stationary.
- **[00:15–00:16] Vertical biped balance + rudder tail:** `00:15` cat balances vertically on hind metatarsals+toes (pelvis tucked under, lumbar curve reversed!), then twists cleanly into ground (`00:16`) leading with forepaws and tail extended flat behind as rudder.
- **[00:17–00:25] Stalk-walk transitions:** `00:20` lateral hop with tail whipping right. `00:23–00:25` classic low stalk: **shoulders sink deeply below protruding scapular blades**, tail flattens lower as hunting focus rises.

#### D. `cat_scratcher.webm` (`00:00–00:11`, plush lynx-point Ragdoll/Siberian vertical reach + dismount)
- **[00:00–00:07] Independent scapular slide + carpal conformity:** Compare `00:00–00:01` vs `00:02`: forepaws stay hooked on sisal while the **head/chest drops straight *between* the shoulder blades** (decoupled muscular sling!). `00:03–00:06` wrist/carpus conforms flat-to-curved against the slanted post with splayed gripping digits.
- **[00:08–00:11] Startled multi-beat dismount turn:**
  - `00:08` **Eyes & head snap to camera first** (ears rotate forward-outward), **both forepaws still locked on post**, torso still facing post.
  - `00:09` **Left forepaw releases first**, carpus drops limply flexed downward mid-air as shoulders begin rotating right toward camera.
  - `00:10` Weight transfers onto turning forelimbs; neck arcs down-right; hind torso initiates follow-through.
  - `00:11` Side-profile exit shows **prominent scapular ridge at withers above slight thoracic saddle**, arched lumbar spine, **swaying ventral primordial pouch**, and relaxed drooping brush tail.

#### E. Muybridge Plates 716 & 718 (Side-Profile Gridded Reference)
- **Plate 716 (`muybridge_716_cat_walk.jpg`, Walk -> Gallop):**
  - **Frames 1–6 (Walk):** Clean lateral sequence — `F1`: `LH` vertical under hip, `LF` lifting with **sharply flexed carpus (`~70–80°` back-fold)**, `RF` late stance, `RH` trailing toe-off. `F3–F5`: clear **dorsal scapular hump** above thoracic line while **head elevation stays razor-flat** across the background grid. `F5–F6`: `LF` lands with extended wrist/digits; tail angled `~35–45°` with subtle distal hook.
  - **Frames 7–14 (Acceleration crouch -> pushoff):** Deep coiling (`stifle ~70°`, `hock ~75°`), then **full thoracolumbar extension (`F13–14`)** flattening the spine and lengthening body ~20–25% as hind limbs extend straight behind.
  - **Frames 19–23 (Rotary gallop):** Spine alternates dramatic **ventroflexion (`F19–20`, hindpaws tucking past elbows)** and **dorsal extension (`F22–23`)**.
- **Plate 718 (`muybridge_718_cat_trot.jpg`, Trot -> Gallop):**
  - **Frames 1–11 (Diagonal trot):** Diagonal couplets (`RF+LH`, `LF+RH`) in sync; **carpus bends clearly under during mid-swing (`F3, 5, 7, 9`)** and **dorsiflexes (`~15–25°` wrist drop) during stance impact (`F4`)**. Notice `F11` hock extending straight backward as tarsus clears the floor.

---

### 1.2 Quantitative Peer-Reviewed Feline Biomechanics Benchmarks (`HIGH` Confidence)

| Parameter | Real Adult Cat Value (Peer-Reviewed) | Source | Froude-Scaled to Our `W=26 cm` Rig (`×0.77` linear, `×0.88` speed/time) |
|---|---|---|---|
| **Preferred walk speed** | `0.49–0.65 m/s` (light/dark), `0.55–0.76 m/s` (overground/ladder) | `PMC4986613`, `PMC4137248`, `PMC3701551` | **`0.43–0.67 m/s`** |
| **Walk cycle duration** | `594–768 ms` (`685–710 ms` mean regular walk) | `PMC4986613`, `PMC4137248` | **`520–680 ms`** (`16–20 f @ 30fps`) |
| **Stride length** | `36–47 cm` (`90%` of strides), `43.7–48.2 cm` avg | `PMC4986613`, `PMC4122701`, `PMC8417424` | **`32–36 cm`** (`~1.25–1.40× W`) |
| **Duty factor vs. speed** | `0.695` (`0.4 m/s`), `0.642` (`0.7 m/s`), `0.606` (`1.0 m/s`); `<0.50` = run/trot | `PMC11429932` | Same dimensionless ratio |
| **Fore vs. Hind duty factor** | **Fore `0.64 ± 0.04` > Hind `0.60 ± 0.02`** (swing `253 ms` vs `285 ms`) | `PMC4137248` | **Keep `+0.04` fore > hind delta!** |
| **Unconstrained stance width** | Fore **`2.7 ± 1.3 cm`** (`3.2 cm`), Hind **`2.5 ± 1.1 cm`** (`2.8 cm`) | `PMC4122701`, `Frontiers Vet Sci 2025` | **`2.2–2.8 cm`** (tabby) to **`4.0–4.8 cm`** (cobby BSH) |
| **2-leg vs. 3-leg support** | Unconstrained: **`70.8%` 2-leg / `29.2%` 3-leg**; Wide-stance: `56.2% / 43.8%` | `PMC4122701` | `~52–68%` 2-leg at normal/brisk walk |
| **Forelimb bone lengths** | Scapula `7.13`, Humerus `9.95`, Radius `9.17`, Carpal+MC `3.33 cm` | `PMC11275737`, `PMC4137248` | `5.5 / 7.7 / 7.1 / 2.6 cm` |
| **Hindlimb bone lengths** | Thigh `10.5`, Shank `11.2`, Tarsal+MT+digits `7.2 cm` | `PMC4137248` | `8.1 / 8.6 / 5.5 cm` |
| **Hindlimb contact/liftoff angles** | Hip `92–94° -> 135°`, Knee `115° -> 118–121°`, Ankle `113–115° -> 139°`, MTP `154° -> 155–156°` | `PMC8417424` (DLC/Expresso, 2500 cycles) | Same angles (dimensionless!) |
| **Segment angular ROM/cycle** | Fore UA `73–104°`, FA `85–118°`, FF `106–169°`; Hind T `69–98°`, S `63–92°`, HF `84–112°` | `PMC4137248` Table 2 | Same angular excursions! |
| **Head stabilization in walk** | Vertical `~1.5 cm`, Pitch `~3°` (`10–30°` nose-down), Roll `1.5–3°`, Lat `~1 cm`; head Z peak lags shoulder `20–90°`, nose-up pitch lags head Z `40–90°` | `PMC4986613` | `~1.1 cm` Z, `~3°` pitch, `1–2.5°` roll |
| **Scapula pitch excursion** | Small pronograde mammal benchmark: `~32–38°` (swing) to `~92–95°` (stance) ≈ **`55–60°` arc** (plus translational glide via muscular sling) | `Fischer et al. JEB 2005` (`cat` specific deg = `MED` / analogue!) | **`±18°–26°`** active pitch + **`±1.4–2.0 cm`** glide in relaxed walk |
| **Trunk turn dynamics** | Both **roll tilt** and **yaw bending** drive turning; roll tilt organizes inside leading limb (`PMC12590251`) | `PMC12590251`, `MDPI Biomimetics 2024` | Inside bank `3–6°` + spine C-curve `20–40°` |

---

## 2. Forensic Visual & Code Audit — Current v3 Rig vs. Real Cats

### 2.1 Visual Audit of Current v3 Renders (`07_bsh_walk_fixed.png`, `08_tabby_walk_fixed.png`, `08_turn_step_pivot.png`)
- **`07_bsh_walk_fixed.png` (BSH Side Profile):**
  - **Boxy thoracic lump at base of neck:** Stiff chest/ruff mass projects straight forward like a plaster collar because the scapula is rigidly pinned and `Chest` rotates without clavicle/manubrium cushioning.
  - **Flat tabletop back:** Zero dorsal scapular ridge at the withers, zero slight saddle dip behind shoulders, zero lumbar arch wave (`Pelvis/Spine1/Spine2/Chest` only bob `±0.9–1.4°`!).
  - **Rigid L-bracket hind legs:** Sharp boxy hock bend with zero soft Achilles tendon sweep or stifle flexion; hind paws look like **flat vertical boots** hovering stiffly near the floor.
  - **Straight hockey-stick front paws:** Wrist (`Forearm_L.tail`) sits stiffly angled with a rigid plank toe segment — no metacarpal spring drop under body weight.
  - **Stiff inflated balloon tail:** Identical curved cylinder shape stuck onto pelvis with zero flexible sacral transition or tapered distal brush curve.
- **`08_tabby_walk_fixed.png` (Ginger Tabby Side Profile):**
  - **Severe dark pinched square creases** directly at **left elbow** and **left hock/stifle** — caused by hard `is_low = v_pos[:, 2] < 0.165` skinning partition (`03_morphs_rig_and_breed_gaits.py:583–606`) injecting `+10.0` distance barriers across active bending joints!
  - **Stiff upright posture & flat top line** identical to BSH despite claiming *"Brisk Stalk"* — head sits high and rigid, shoulder blades completely missing from silhouette, belly pouch lacks secondary drape.
  - **White paws look like molded clay socks** (zero digit curve, zero carpal angle shift between planted and swinging paws).
- **`08_turn_step_pivot.png` (BSH Mid-Turn Rear View):**
  - **Sausage tail bolted to flat rump:** Zero sacral muscular bridge; `Tail1` starts abruptly at `z=0.272` (`x=0.012` — **1.2 cm off-center asymmetry!**) with dark seam pinching underneath.
  - **Stiff rear silhouette during turn:** Zero lateral C-curve visible through ribcage/lumbar waist; hind legs stand splayed wide (`13.8 cm`!) like a table instead of gathering underneath the center of mass to pivot.

### 2.2 Code-Level Smoking Guns (Exact Line References)

1. **Footfall sequence inverted** — `03_morphs_rig_and_breed_gaits.py:804, 849–852`:
   - `p = (ph + phase_off) % 1.0` causes touchdown at `ph = (1 - phase_off) % 1.0`.
   - Current offsets `(BL=0.00, FL=0.24, BR=0.50, FR=0.74)` produce **touchdowns `(BL=0.00, FR=0.26, BR=0.50, FL=0.76)`** = **diagonal-sequence `LH -> RF -> RH -> LF`**, backwards from feline lateral-sequence `LH -> LF -> RH -> RF`.
   - Fix requires `p = (ph - td_phase) % 1.0` with `td_phase = (LH: 0.00, LF: 0.22, RH: 0.50, RF: 0.72)`.
2. **Impossible slow speeds & short strides** — `03_morphs_rig_and_breed_gaits.py:869–885` & `v3_cat_meta.json`:
   - `Walk_Plush`: `42 f` (`1.40 s`), `d_stance=0.146 m`, `duty=0.68`, `stride=0.215 m`, **`0.1534 m/s`**.
   - `Walk_Cobby`: `38 f` (`1.27 s`), `d_stance=0.118 m`, `duty=0.68`, `stride=0.174 m`, **`0.1370 m/s`**.
   - `Walk_Brisk`: `30 f` (`1.00 s`), `d_stance=0.156 m`, `duty=0.62`, `stride=0.252 m`, **`0.2516 m/s`**.
   - **Direct-register spatial deficit:** With wheelbase `W = 0.2604 m`, `0.76 × 0.215 = 0.163 m` — **`9.7 cm` SHORT** of stepping into the vacated forepaw print!
3. **Identical fore & hind duty factors** — `lines 849–852`:
   - Both forelimbs and hindlimbs share `stance_frac` (`0.68`/`0.62`). Real cats run `duty_fore ≈ duty_hind + 0.04` (`PMC4137248`).
4. **Wide, asymmetric rest paw positions** — `v3_landmarks.json:79–100` & `03_morphs_rig_and_breed_gaits.py:511–530, 849–852`:
   - `FL.x=+3.80 cm`, `FR.x=-5.07 cm` (`8.88 cm` wide, **`1.27 cm` off-center!**).
   - `HL.x=+6.62 cm`, `HR.x=-5.09 cm` (`11.71 cm` wide, **`1.53 cm` off-center!**).
   - `Tail1` head at `(0.012, 0.172, 0.272)` (`1.2 cm` left bias!).
   - `Walk_Cobby` multiplies by `paw_x_scale=1.18` -> **`10.5 cm` front / `13.8 cm` hind** (matching the *impaired* wide-stance condition in `PMC4122701`).
5. **2-bone IK reach clamping + excluded femur + fixed scapula** — `lines 511–530, 728–756, 854–863`:
   - `UpperArm_L (7.18 cm) + Forearm_L (8.82 cm) = 16.00 cm` max reach. At `dz = 14.3 cm`, horizontal max sweep is only **`14.1 cm`** (`Walk_Brisk` demands `15.6 cm`, only succeeding by violently clamping `99.6%` straight while pitching `Shoulder_L` forward).
   - `Hip_L` (`7.72 cm`, anatomically the **Femur**) is excluded from `solve_leg_ik("Thigh_L", "Shin_L", "Paw_BL", ...)`, which actually solves **Tibia (`8.60 cm`, misnamed `Thigh_L`) + Metatarsus (`6.43 cm`, misnamed `Shin_L`)**. Result: rigid L-hook hock + uncoordinated stifle!
   - `Shoulder_L` (Scapula) is pinned at fixed `(0.036, -0.092, 0.244)` with zero dorsal/cranial-caudal translation.
6. **Toe-tip underground plunge during toe-off** — `lines 754–756, 809–818`:
   - Rotating `Paw_FL` (`length=4.06 cm`, `dy=-3.2 cm, dz=-2.5 cm`) around ankle `z=3.40 cm` by `curl = +14°` drops the toe tip by **`-7.0 mm`** (`z=0.90 -> 0.20 cm`, pushing skin `-7.0 mm` underground!). Mid-swing `+25°` drops it **`-11.2 mm`**.
7. **Hard skinning cutoff crease** — `lines 583–606`:
   - `is_low = v_pos[:, 2] < 0.165` sits *right across* the elbow/stifle zone (`Hip_L` tail = `0.165`, `UpperArm_L` head = `0.192`), adding `+10.0` infinity distance penalties to `Pelvis`/`Chest`/upper bones below `0.165` and creating sharp dark pinched creases.
8. **Runtime sliding, tank-turret turning & 0.48× moonwalk clamp** — `build_v3_studio_card.py:1582–1690`:
   - `wanderCountdown = 8.5 + Math.random() * 5.0` -> static cat most of the time.
   - `Turn_Step` (`lines 1609–1613`) rotates `catGroup.rotation.y` at **`2.55–3.30 rad/s`** while "planted" paws stay at `rest_p.copy()` -> front paws skate **`0.27–0.35 m/s`**, hind paws skate **`0.47–0.61 m/s`**.
   - `Turn_Step` clip keys `Neck1=1.5°, Neck2=1.0°, Head=0.0°` (`lines 938–940`). Procedural head+neck yaw caps at **`12.3° + 8.4° = 20.8°`** (`lines 1667, 1680, 1685`) vs **`60–110°`** real cats (`cat_walking_black.webm @ 00:07`).
   - Playback speed clamp `THREE.MathUtils.clamp(currentSpeed / natSpd, 0.48, 1.75)` (`line 1627`) guarantees foot sliding whenever `desiredSpeed < 0.48 * natSpd` (every start, stop, and turn exit).
   - Zero phase sync on `playAnim(wClip, 0.22)` crossfades (`line 1625`), and Euler `rotation.z += ...` mutation (`lines 1654–1686`) risks skewing multi-axis neck/head rotations over glTF quaternions.
   - **6 of 9 breeds share `Walk_Plush`** (`BREED_DEFS`, lines 56–147), differentiated only by uniform scalar `scale` (`0.93–1.06`).
9. **Note on `Idle_LookAround` (`03_morphs_rig_and_breed_gaits.py:888–925`)**: Symmetric `sin(t)` pendulum sweep (left-right-left at uniform speed) instead of saccadic fixation pauses (real cats dart -> freeze 1–3 s -> twitch ear -> look elsewhere).

---

## 3. Target Feline Rig Upgrade: **36 Bones → 56 Bones**

56 bones stays well inside WebGL/Three.js (`MAX_BONES ≥ 128` even on mobile/SwiftShader) and Rust `wgpu` skinning budgets (`<= 64` mat4 uniforms = 4 KB UBO!), while unlocking true feline scapular slide, flexible spine S-wave, digitigrade paw roll, and breed inertia.

### 3.1 Exact Bone Additions & Renames (World Rest Frame: `-Y` Forward, `+Z` Up, `+X` Left)

> **Symmetry invariant:** ALL midline bones (`Pelvis..Head`, `Tail1..Tail8`, `Pouch_Base`) sit strictly at `x = 0.000`. All L/R limbs mirror `x_R = -x_L` exactly (`0.0 mm` asymmetry!).

| Group | Bones (Count) | Parent | Changes vs. Current 36-Bone Rig | Anatomical Role & DoF Limits (XYZ, deg) |
|---|---|---|---|---|
| **Root** | `Root` (1) | — | Keep (ground origin `z=0`) | World locomotion root motion `(Δx, Δy, Δyaw)` extracted during bake / driven by contact pin |
| **Pelvis & Spine** | `Pelvis`, `Lumbar1`, `Lumbar2`, `Thoracic1`, `Thoracic2`, `Withers`, `Sternum` (7) | `Root -> Pelvis -> Lumbar1 -> Lumbar2 -> Thoracic1 -> Thoracic2 -> Withers -> Neck1`; `Thoracic2 -> Sternum` | **+2 spine** (`Pelvis..Chest` 4 -> 6) + **+1 `Sternum`** | Separates **high-mobility lumbar arch/twist** (`±14°` pitch, `±18°` yaw/seg) from stiffer ribcage (`±5°` pitch, `±8°` yaw) and lets `Sternum` drop independently inside the muscular sling! |
| **Neck & Head** | `Neck1`, `Neck2`, `Neck3`, `Head`, `Jaw` (5) | `Withers -> Neck1 -> Neck2 -> Neck3 -> Head -> Jaw` | **+1 `Neck3`** (atlas-axis pivot) + **+1 `Jaw`** | Smooth S-neck curve during **100° turns**, independent head pitch/horizon-stabilization (`Neck3` carries ±35° yaw, `Neck1–2` carry ±35° each -> **`105°` natural turn!**). |
| **Facial & Ears** | `Eye_L/R`, `UpperLid_L/R`, `LowerLid_L/R`, `EarBase_L/R`, `EarTip_L/R` (10) | `Head` (ear tip -> ear base) | **+2 lower lids** + **+2 ear tips** (from 6 -> 10) | Enables eyes-lead-head saccades, cheek-squint slow blinks, and independent ear-swivel + flatten/cupping on turns/stalks (see `01_face_eyes_skull_video_audit.md`). |
| **Pectoral Girdle** | `Clavicle_L/R` (vestigial), `Scapula_L/R` (4) | `Withers` -> `Clavicle` (soft guide); `Thoracic2` -> **`Scapula_L/R`** (floating, `use_connect=False`!) | **+2 `Clavicle_L/R`** + **Upgrade `Shoulder_L/R` -> floating sliding `Scapula_L/R`** | **TRUE feline floating shoulder!** Allows **`Δz ∈ [-1.2, +2.4] cm` dorsal slide**, **`Δy ∈ [-1.8, +1.8] cm` fore-aft glide**, **`pitch ∈ [-24°, +26°]`**, **`yaw ±8°`** wrapping around ribcage. Creates the iconic dorsal shoulder-blade ridge! |
| **Forelimbs (each side)** | `Humerus_L/R`, `Radius_L/R`, `Carpus_L/R`, `ForeDigits_L/R` (8) | `Scapula -> Humerus -> Radius -> Carpus -> ForeDigits` | **+2 `Carpus/Metacarpal` split!** (from 3 -> 4 segments below scapula) | `Carpus` (`3.3 cm` scaled `2.6 cm`) **dorsiflexes `+15°..+22°` under stance load** and **flexes `-70°..-85°` in mid-swing** (Muybridge 716/718!). `ForeDigits` (`2.2 cm`) **stays flat on floor (`z=0`) during toe-off** via ground-pinned toe pivot! |
| **Hindlimbs (each side)** | `Femur_L/R`, `Tibia_L/R`, `Metatarsus_L/R`, `HindDigits_L/R` (8) | `Pelvis -> Femur -> Tibia -> Metatarsus -> HindDigits` | **Rename accurately** (`Hip->Femur`, `Thigh->Tibia`, `Shin->Metatarsus`, `Paw->HindDigits`) + **+2 `HindDigits` / MTP split** | **FIXES excluded-femur bug!** All 3 upper joints (`Femur`, `Tibia`, `Metatarsus`) participate in a **3-segment spring IK solver** (matching `PMC8417424` hip/knee/ankle/MTP angles), while `HindDigits` stays glued flat to floor during push-off! |
| **Tail Chain** | `Tail1..Tail8` (8) | `Pelvis -> Tail1 -> ... -> Tail8` (centered `x=0.000`, sacral root `y=0.168, z=0.258`) | **+2 tail segments** (6 -> 8) + fix `1.2 cm` left offset | Smooth sacral muscular transition + traveling sinusoidal wave + counter-yaw whip in turns + expressive distal hook (`Tail6–8` damped soft spring). |
| **Secondary Soft-Tissue** | `Pouch_Belly`, `Flank_L`, `Flank_R`, `Ruff_Chest` (4) | `Lumbar1` (`Pouch_Belly`, `Flank_L/R`), `Sternum` (`Ruff_Chest`) | **+4 secondary jiggle bones** | Gives BSH/Ragdoll/Persian authentic **primordial pouch lateral sway (`cat_scratcher.webm @ 00:11`)**, breathing flank expansion, and plush chest-ruff lag (`cat_snow_walk.webm @ 00:04`)! |
| **Total** | **56 bones** (`+20` vs. 36) | — | Cleanly within 64-bone GPU/UBO limit | *Note: `Clavicle_L/R` and `Pouch`/`Ruff` can stay non-deform or soft-weighted; export 56 total (or omit `Clavicle` if unused -> 54).* |

### 3.2 Mandatory Skinning Fixes (Eliminating Dark Elbow/Hock Creases)
- **DELETE** the hard `is_low = v_pos[:, 2] < 0.165` cutoff (`03_morphs_rig_and_breed_gaits.py:583`) and replace with **geodesic/topological bone-region masks** (BFS along mesh edges from joint caps) + **smooth `0.036 m` Gaussian falloff** + **24-iteration Laplacian weight smooth** excluding inter-leg crotch/armpit bleed.
- **Keep `use_deform_preserve_volume = True`** (dual-quaternion skinning in Blender); additionally verify glTF export uses **4-influence linear blend skinning (LBS)** cleanly by inserting **2 extra edge loops** at Elbow, Wrist/Carpus, Stifle/Knee, Hock/Ankle, and Tail1 sacral root — OR adding 2 corrective driver/blend weights on Elbow & Hock flexion so sharp bends never pinch flat.
- **Symmetric rest pose fix:** Force mirror-symmetrical rest landmarks (`x_R = -x_L`, `Tail1.x = 0.000`, `FL/FR.x = ±0.034 m` rest pose before animation narrows them to breed stance width!).

---

## 4. Exact Footfall Phase Timings & Direct-Register Gait Specs

### 4.1 Fixing the Phase Equation (Guaranteed Lateral Sequence!)
Define **touchdown phase** `td_ph` directly (zero ambiguity!):
```python
def phase_in_cycle(ph, td_ph):
    """Returns 0.0 at touchdown, increasing to duty_f at liftoff, 1.0 at next touchdown."""
    return (ph - td_ph) % 1.0
```
**Universal Feline Lateral Sequence (`LH -> LF -> RH -> RF`):**
- `td_LH = 0.00`
- `td_LF = lag` (`0.20–0.24`, **ipsilateral front lands ~22% after hind**)
- `td_RH = 0.50`
- `td_RF = 0.50 + lag` (`0.70–0.74`)

*Why this matches real cats (`PMC4137248`, Muybridge 716):* Notice that `LF` touches down at `0.22`, stays planted for `duty_F = 0.64`, **vacates at `0.86`**, and `LH` lands in **that exact world footprint `0.14` cycle (`~95–100 ms`) later at `1.00 (= 0.00)`**! Zero foot collision, true stealth direct-register!

### 4.2 Direct-Register Spatial Coupling Formula
For a cat with wheelbase $W$ (rest distance from hip-center line to shoulder-center line, currently $W = 0.2604\text{ m}$), lateral lag $\Delta\phi = \text{td}_{LF} - \text{td}_{LH}$, stride length $S$, and touchdown reach offset $\Delta r = r_{H,\text{td}} - r_{F,\text{td}}$ (positive if hind reaches slightly farther rostral relative to hip than fore reaches relative to shoulder):

$$S = \frac{W - \Delta r}{1 - \Delta\phi} \qquad\text{and}\qquad \text{vacate margin} = \big(1 - (\Delta\phi + d_F)\big)\cdot T > 0$$

For our $W = 0.2604\text{ m}$ rig with $\Delta r = 0$:
- At $\Delta\phi = 0.22 \implies S = \frac{0.2604}{0.78} = \mathbf{0.3338\text{ m}}$!
- Sweep lengths: $d_{\text{stance},F} = S \cdot d_F$, $d_{\text{stance},H} = S \cdot d_H$ (**hind stance sweep is slightly shorter than fore**, matching `PMC4137248`!).
- **Natural root speed** (baked strictly from foot sweep): $v = \frac{S}{T}$!

### 4.3 Five Calibrated Locomotion Gaits (Replacing Slow `0.137–0.252 m/s` Clips)

| Gait Clip | Cycle $T$ (`@30fps`) | Lag $\Delta\phi$ | Duty $d_F / d_H$ | Stride $S$ | Speed $v$ | Stance Sweep $d_F / d_H$ | Support Split (2-leg / 3-leg / 0-leg) | Vacate Margin | Use Case |
|---|---|---|---|---|---|---|---|---|---|
| **`Walk_Stalk`** | `0.90 s` (`27 f`) | `0.20` | `0.72 / 0.68` | `32.6 cm` | **`0.362 m/s`** | `23.4 / 22.1 cm` | `12% / 88% / 0%` | `+72 ms` | Cautious approach, toy sneak, snow |
| **`Walk_Cobby`** | `0.76 s` (`23 f`) | `0.22` | `0.68 / 0.64` | `33.4 cm` | **`0.439 m/s`** | `22.7 / 21.4 cm` | `34% / 66% / 0%` | `+76 ms` | BSH / heavy rounded builds |
| **`Walk_Plush`** | `0.72 s` (`22 f`) | `0.22` | `0.64 / 0.60` | `33.4 cm` | **`0.464 m/s`** | `21.4 / 20.0 cm` | `52% / 48% / 0%` | `+101 ms` | Ragdoll / Doll Persian / fluffy |
| **`Walk_Brisk`** | `0.58 s` (`17 f`) | `0.24` | `0.60 / 0.56` | `34.3 cm` | **`0.591 m/s`** | `20.6 / 19.2 cm` | `68% / 32% / 0%` | `+93 ms` | Ginger Tabby / Tuxedo athletic |
| **`Trot_Play`** | `0.42 s` (`13 f`) | **`0.50`** (diag.) | `0.44 / 0.42` | `42.0 cm` | **`1.000 m/s`** | `18.5 / 17.6 cm` | `84% / 0% / 16%` air | diagonal | `toyActive` chase (Muybridge 718!) |

*Reachability proof (`HIGH` confidence):* Using our 3-segment forelimb (`Scapula 5.62 + Humerus 7.18 + Radius 8.82 = 21.62 cm`) and hindlimb (`Femur 7.72 + Tibia 8.60 + Metatarsus 6.43 = 22.75 cm`) at natural walking pelvis/shoulder height `dz = 17.5 cm` (pelvis drop `~2.4 cm` below standing rest), **max 96%-extended sweep is `22.3 cm` fore / `26.1 cm` hind** — every gait above hits `dF <= 23.4 cm` cleanly **with relaxed natural elbow/stifle curvature and zero hyperextension clamping!** (Add `±1.5 cm` scapula anterior-posterior glide for `Walk_Stalk`'s `23.4 cm` sweep so elbows stay softly bent.)

### 4.4 ASCII Footfall Gantt Diagram — `Walk_Plush` (`LH -> LF -> RH -> RF`, `lag=0.22`, `dF=0.64`, `dH=0.60`)
```text
Phase:  0.00  0.10  0.22  0.30  0.40  0.50  0.60  0.72  0.80  0.86  1.00
LH:     [================STANCE (0.00-0.60)================]..SWING.....[
LF:     ..SWING...[================STANCE (0.22-0.86)================]..
RH:     ....SWING........[================STANCE (0.50-1.10 -> wrap)====
RF:     [STANCE..0.36]..........SWING............[====STANCE (0.72-1.36)
Support:   2L     3L      2L    3L    2L    3L     2L    3L    2L    3L
                                                     ^LF vacates     ^LH lands
                                                      (+101ms gap!)   EXACT print!
```
Compare **current broken clip** (`FL=0.24 -> TD 0.76`): `LH (0.00) -> RF (0.26) -> RH (0.50) -> FL (0.76)` puts **RF** immediately after **LH** — literally backwards!

### 4.5 Secondary Wave Timing Inside Each Walk Cycle (`t = 2π·ph`)
- **Pelvis/Withers vertical oscillation (`2×/cycle`):** Low at double-support absorption (`ph ≈ 0.08, 0.58`), high at mid-stance vaulting (`ph ≈ 0.30, 0.80`); amplitude `0.6–1.1 cm` (smaller than human bounce; cats glide!).
- **Scapula dorsal slide (per forelimb, `s` = stance fraction `0..1`):**
  - Impact (`s=0.05`): scapula slides **down `-0.6 cm`** (shock absorption) and tilts **cranial `+22°`**.
  - Mid-stance (`s=0.45`): scapula drives **dorsally UP `+1.8 cm`** above `Thoracic2` (iconic feline shoulder-blade hump!) at `pitch = 0°`.
  - Lift-off (`s=1.00`): scapula glides **caudal `-22°`**, slightly low (`-0.2 cm`).
- **Spine lateral S-wave (`1×/cycle`, top-down view):** When `LH` and `RF` are mid-stance/extending, pelvis yaws slightly **left (`+3..5°`)** and `Withers` counter-yaws **right (`-3..5°`)** — opposite of a stiff board! (`Pelvis -> Lumbar1 -> Lumbar2 -> Thoracic1 -> Thoracic2` carries a **phase lag of `0.06` cycle/segment**!).
- **Vestibular head stabilization (`PMC4986613`):** Base orientation **`12–20°` nose-down** (relaxed) or **`20–28°`** (stalking). Vertical head peak lags shoulder peak by **`20–90°`** (`0.06–0.25` half-cycle); nose-up pitch (`±1.5–2.5°` only!) lags head vertical peak by **`40–90°`**.
- **Tail traveling wave (`8` segments):** Phase delay **`-0.38 rad/segment`** down `Tail1..Tail8`; `Tail1` anchored firmly in pitch (breed carriage), lateral sway amplitude ramps `2.0°` at `Tail1` -> `12°` at `Tail8` (soft whip tip).

---

## 5. Contact Lock, Toe-Pivot Paw Roll & Zero-Slip Root Motion Math

### 5.1 Four-Stage Digitigrade Paw Roll (Pivoting on Floor-Pinned Toe Pads, NEVER the Ankle!)
Replace rigid `aim_bone_world` ankle rotation with a **2-point foot-roll rig** (`Ball/MTP` contact point at `z = 0.000` + `Carpus/Hock` target height):

| Sub-Phase (`u` in limb cycle) | Forelimb (`Carpus` angle vs. floor / `ForeDigits`) | Hindlimb (`Hock` / `MTP` angle / `HindDigits`) | Ground Pivot Point |
|---|---|---|---|
| **Contact (`0.00–0.08` stance)** | Wrist descends gently from `+80°` -> `+65°`; digits land flat (`0°` pitch, `z=0`) | `MTP ~154°` (`PMC8417424`), hock flexes `115° -> 108°`; digits flat (`z=0`) | **Toe-pad center (`z=0`)** |
| **Mid-Stance Loading (`0.08–0.70`)** | **Wrist dorsiflexes (`+65° -> +52°`)** absorbing ~60% BW shock! Digits glued flat (`z=0`) | Hock compresses slightly then extends smoothly (`108° -> 125°`); digits glued flat (`z=0`) | **Metacarpal/MTP pad (`z=0`)** |
| **Peel / Push-Off (`0.70–1.00` stance)** | **Carpus rises upward** (`+52° -> +88° -> +105°`), wrist lifts `Δz = L_mc * sin(θ)` while **`ForeDigits` remains FLAT at `z=0`!** | Hock extends aggressively (`125° -> 140°`, `PMC8417424`); `MT` lifts off floor while **`HindDigits` bends smoothly behind at `z=0`**! | **Distal toe tips (`z=0`) — ZERO floor plunge!** |
| **Early-Mid Swing (`0.00–0.65` swing)** | **Carpus folds sharply backward (`-65°..-82°`)**, elbow tucks close to ribs, paw clears floor by **`3.5–5.0 cm`** | Hock flexes tightly (`~85°`), digits trail downward relaxed, clears floor by **`3.5–4.5 cm`** | Free (aerial) |
| **Terminal Swing Reach (`0.65–1.00` swing)** | Wrist snaps open straight (`-65° -> +78°`, poised slightly nose-down) ready for silent pad strike | Knee+hock unfold smoothly ahead of hip (`hip ~93°`, `knee ~115°`, `PMC8417424`) | Free -> lock at `0.00` |

*Exact toe-pivot math for Blender bake & runtime IK:*
```python
# Given world-locked toe-pad position P_pad (z = 0.000) and desired wrist/MTP peel angle alpha:
P_digits_tip = P_pad + fwd * L_digit * 0.5          # stays pinned at z = 0.000 during stance!
P_mcp_joint  = P_pad - fwd * L_digit * 0.5          # z = 0.008 (pad radius)
# During peel (s in [0.70, 1.00]): hinge metacarpal UP around P_mcp_joint!
peel_rad = math.radians(peel_deg * sstep01((s - 0.70) / 0.30))
P_wrist_target = P_mcp_joint + (-fwd * math.cos(peel_rad) + UP * math.sin(peel_rad)) * L_metacarpal
# Solve 3-segment IK (Scapula+Humerus+Radius) to P_wrist_target -> IMPOSSIBLE to penetrate z < 0!
```

### 5.2 Analytic 3-Segment Quadruped IK (Scapula + Upper + Lower / Femur + Tibia + Metatarsus)
Never let `Hip_L` or `Shoulder_L` sit outside the solver! Use **percentage-distributed 3-segment IK** (classic VFX quadruped spring-leg pattern):
1. Compute total vector `V = P_wrist - P_scapula_pivot` and extension ratio `r = |V| / (L0 + L1 + L2)`.
2. Drive **Scapula / Femur** (`L0`) rotation smoothly along `V` **plus** dorsal muscular-sling curve:
   - Fore: `scapula_slide_z = -0.006 * impact + 0.018 * mid_stance_dome`, `scapula_pitch = clamp(0.42 * angle(V) + 0.12 * reach_bias, -24°, +26°)`.
   - Hind: **3-segment spring solver** (`Femur`, `Tibia`, `Metatarsus`): place a virtual femur-to-ankle line using a **spring extension ratio** (so `knee_flex` and `hock_flex` load *equally* as a natural Z-spring accordion — `PMC8417424`: Knee `115°`, Ankle `113–115°` at contact!), solving `Femur` via desired stifle height, then exact 2-bone law-of-cosines on `Tibia + Metatarsus` to `P_ankle`.
3. Enforce **soft reach clamp at `0.975 * (L1 + L2)`** with cubic ease-in (prevents robotic knee-popping snaps!).

### 5.3 Runtime Zero-Slip Locomotion Engine (Replacing `build_v3_studio_card.py:1598–1630`)
Eliminate **100%** of foot sliding using **three mandatory invariants**:

1. **DELETE the `0.48×` minimum playback clamp (`line 1627`)!**
   - Compute exact clip time-scale directly from horizontal ground speed + yaw arc velocity:
     $$\text{timeScale} = \frac{v_{\text{actual}}}{v_{\text{clip,scaled}}}$$
   - If `v_actual < 0.08 m/s` (starting, stopping, or arriving at bowl), **blend out walk weight into `Idle`/`Step_Stop` via inertialization** (NEVER play a walk cycle slower than `0.30×` while standing nearly still!).
2. **World-Space Foot Contact Locking (2-Pass Runtime IK in Rust/Three.js):**
   - Each clip exports a lightweight **contact curve per paw** (`contact_FL, FR, BL, BR ∈ [0, 1]`, baked from Blender `s ∈ [0, d]`).
   - Whenever `contact[i] > 0.75` and `prev_contact[i] <= 0.75`: **latch `lockedWorldPos[i] = pawWorldPos[i]`** (clamped `y = 0.000`).
   - While `contact[i] > 0.75`: hold `pawWorldPos[i] = lockedWorldPos[i]` in world space (even if the body accelerates, decelerates, curves, or crossfades!), solving the 2-bone leg IK toward the locked world ankle (with smooth unlock cubic fade over `contact ∈ [0.75 -> 0.0]`).
   - **Maximum legal slip threshold:** `||Δp_paw_world|| < 2.0 mm/frame` while `contact == 1.0`.
   - **Bonus — Curve Walking (Arc Blending):** When walking along a curved path with yaw rate $\omega$ (`|angErr| <= 0.75 rad`), the cat **curves its spine laterally** ($\theta_{\text{spine}} = \text{clamp}(\omega \cdot 0.28, -32^\circ, +32^\circ)$ distributed across `Neck1–3`, `Withers`, `Thoracic1–2`, `Lumbar1–2`) AND **rotates the ground-plane target trajectory of each paw around the instantaneous turn center** $R = v / \omega$ (`inner` paws take shorter arcs, `outer` paws take longer arcs — automatic natural turning walk!).
3. **Phase-Synced Transitions & Inertialization:**
   - Track normalized gait phase `φ ∈ [0, 1)` continuously across `Walk_Stalk <-> Walk_Cobby <-> Walk_Plush <-> Walk_Brisk <-> Trot_Play` so breed switching or speed changes **preserve `φ` identically** (no teleporting feet!).
   - Transitions into/out of `Turn_Pivot` / `Idle` use **0.18–0.28 s dead-blended inertialization** while keeping locked stance paws pinned.
4. **Quaternion-Only Procedural Layering:**
   - Replace Euler `bones.Head.rotation.z += appliedHeadZ` (`lines 1654–1688`) with **post-multiplied additive quaternions** (`q_add = setFromAxisAngle(axis, angle); bone.quaternion.multiply(q_add)`) applied *after* `mixer.update(dt)`, avoiding any Euler gimbal order mismatch.

---

## 6. Natural Multi-Beat Turning Choreography (Head -> Eyes -> Shoulders -> Spine -> Hindpaws)

Replace our single rigid `Turn_Step` clip + lazy-Susan `catGroup.rotation.y` spin with a **6-beat biomechanically faithful turn cascade** matching `cat_walking_black.webm @ 00:04–00:08, 00:12–00:15`, `cat_snow_walk.webm @ 00:05–00:08`, and `cat_scratcher.webm @ 00:08–00:11`:

### 6.1 Causal Timeline (Example: **90° Right Turn from Stand**)

| Beat | Time Window (`ms`) | Anatomical Action | Key Joint Angles / Displacement | Paw Ground State |
|---|---|---|---|---|
| **1. Eye Saccade** | `0–80 ms` | Eyes snap toward target **first** (`cat_scratcher @ 00:08`). | `Eye_L/R` yaw **`-28°..-35°`** (inside eye limits) | **ALL 4 PAWS LOCKED (`0 mm` slip)** |
| **2. Head & Ear Radar** | `60–240 ms` | Ears swivel toward target ahead of skull; head turns past `50°` before chest moves (`cat_walking_black @ 00:07`). | `Ear_R` fwd/out `+22°`, `Ear_L` tilts `-10°`; `Neck3+Head` yaw **`-40°`**, `Neck1+2` yaw **`-25°`** (**`-65°` total**!) | **ALL 4 PAWS LOCKED (`0 mm` slip)** |
| **3. Chest Weight Shift & Inside Forepaw Lift** | `220–360 ms` | `Sternum` & `Withers` twist right (`-18°`), **CoM shifts left/back off lifting paw** (`-1.2 cm` lat). Outside paw bears load (`Scapula` rises `+1.4 cm`). | **`RF` (inside front) lifts `3.0 cm`**, arcs tangentially **+38° clockwise** around pelvis center, plants at new heading! | `LF, LH, RH` **LOCKED** (`3L` support) |
| **4. Forelimb Re-Plant & Spine C-Curve** | `340–520 ms` | Torso compresses into a **dramatic right C-curve** (`cat_walking_black @ 00:14`, `cat_snow_walk @ 00:08`). **Tail arcs left** (`+20..+35°`) as angular counterbalance! | `Thoracic1–2 + Lumbar1–2` cumulative yaw **`-28°..38°`**; **`LF` crosses/steps clockwise** to match `RF`; `Root` begins turning **around planted `RH/LH` centroid**! | `RF, LH, RH` **LOCKED** (`3L` support) |
| **5. Hindpaw Follow-Through** | `480–700 ms` | Inside hindpaw (`RH`) unplants **first**, steps tightly under new hip line; outside hindpaw (`LH`) follows on wider outer arc, straightening spine C-curve back toward `0°`. | Spine unwinds `-35° -> -8°`; **`Pelvis` catches up** to `Withers` yaw; inside body bank `3–5°` (`PMC12590251`) | `RF, LF` **LOCKED** (`2L/3L` alternating) |
| **6. Settle / Walk-Out** | `680–820 ms` | Tail whips through with `150–250 ms` spring lag; head returns smoothly to aligned target gaze (or flows straight into `Walk_*` stride with **`φ` preserved**!). | Zero snap; `Root` heading matches target `±3°` | Smooth blend into `Walk` or `Idle` |

### 6.2 Three Turn Archetypes (Eliminating *"They Act Like They Never Turn Around"*)
1. **Small glance/re-aim (`|Δyaw| < 35°`):** **NO foot step!** Eyes -> Ears -> Head -> Neck3/2 only (`cat_walking_black @ 00:06–00:08`).
2. **In-place Pivot Turn (`35° <= |Δyaw| <= 180°` while stationary):** Run Beats 1–6 above using **real `Turn_Pivot_L_90` / `Turn_Pivot_R_90` and `Turn_Pivot_L_180` / `Turn_Pivot_R_180` root-motion clips** (with world-locked stepping paws, **NOT** linear `rest_p.copy()` under continuous spin!). For `180°`, execute two rapid linked `90°` beats (total `~1.1–1.4 s` athletic tabby, `~1.6–2.0 s` heavy BSH/Ragdoll!).
3. **Walking Arc Turn (moving, `|Δyaw| > 10°`):** Never brake to spin like a tank! Stay in `Walk_*`, lead gaze+head+ears by `clamp(Δyaw, -75°, +75°)`, bend spine into a continuous C-curve (`clamp(Δyaw * 0.45, -35°, +35°)`), bank `Withers/Pelvis` inward `2–6°`, swing tail outward `-0.6×` curve, and offset paw arc targets by instantaneous turn radius `R = v / ω`.
4. **Autonomous Exploration Cadence:** Reduce `wanderCountdown` from `8.5–13.5 s` to **`3.5–7.5 s`** (breed-weighted: Tabby explores often, Persian/BSH lounge longer) and include **40% glance-only micro-turns** (`head + ears + tail tip`) even while seated or resting!

---

## 7. Breed Weight, Inertia & Locomotion Matrix (All 9 Breeds — Truly Distinct Motion!)

Replace 3 recycled clips + uniform scaling with **parametric breed locomotion profiles** driving gait clip, limb/torso non-uniform scale, cadence, stance width, scapula amplitude, spine stiffness, tail physics, and turn latency:

| # | Breed | Est. Mass (`kg`) | Limb / Torso Scale `[W, H, L]` | Base Gait Clip | Speed (`m/s`) | Cycle $T$ (`s`) | Duty $d_F/d_H$ | Stance Width (`F / H cm`) | Scapula Slide / Bob | Spine Stiffness & Sway | Tail Carriage & Spring Freq | Turn Delay / `180°` Dur | Visual Signature |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Ragdoll** (`01`) | `5.8–7.2` | `[1.06, 1.04, 1.12]` | `Walk_Plush` | `0.45` | `0.78` | `0.65 / 0.61` | `3.6 / 3.4` | `1.5 cm` / smooth `0.7 cm` | Loose relaxed (`+1.5 cm` pouch lag) | High diagonal plume (`+25°`), slow `1.2 Hz` sway | Slow heavy (`1.7 s`) | Long sweeping royal glide, floppy inertia |
| 2 | **Blue-White BSH** (`02`) | `5.0–6.2` | `[1.08, 0.92, 0.98]` | `Walk_Cobby` | `0.41` | `0.74` | `0.68 / 0.64` | `4.6 / 4.4` | `1.2 cm` / sturdy `1.0 cm` | Stiff barrel, **`±3.8°` roll** (moderate!) | Horizontal-low (`+5°`), thick damped `1.6 Hz` | Deliberate (`1.8 s`) | Grounded teddy waddle (NO `13.8 cm` splay!) |
| 3 | **Cream-White BLH** (`03`) | `4.8–5.8` | `[1.06, 0.95, 1.01]` | `Walk_Cobby` | `0.42` | `0.76` | `0.67 / 0.63` | `4.2 / 4.0` | `1.3 cm` / plush `0.9 cm` | Soft medium roll (`±3.0°`) | Mid-high fluffy (`+18°`), damped `1.3 Hz` | Deliberate (`1.7 s`) | Round padded march, ruff lag |
| 4 | **Ginger Tabby** (`04`) | `4.0–4.8` | `[0.96, 1.04, 1.05]` | `Walk_Brisk` | **`0.62`** | **`0.56`** | `0.59 / 0.55` | **`2.4 / 2.2`** | **`2.2 cm` / crisp `0.6 cm`** | Very supple S-wave, `±1.8°` roll | Alert upright `?`-hook (`+55°`), snappy `2.2 Hz` | **Agile (`1.1 s`)** | Tightrope predator stalk, crisp shoulders |
| 5 | **Odd-Eye Persian** (`05`) | `3.6–4.5` | `[1.04, 0.90, 0.94]` | `Walk_Plush` | `0.38` | `0.80` | `0.69 / 0.65` | `4.0 / 3.8` | `1.1 cm` / soft `0.6 cm` | Calm cushioned, minimal bounce | Low majestic brush (`+10°`), very slow `1.0 Hz` | Slowest (`2.0 s`) | Floating unhurried cloud, high pauses |
| 6 | **Golden Tabby** (`06`) | `3.8–4.6` | `[1.02, 0.93, 0.97]` | `Walk_Plush` | `0.43` | `0.75` | `0.66 / 0.62` | `3.5 / 3.3` | `1.4 cm` / gentle `0.7 cm` | Soft cushioned sway | Mid curved brush (`+22°`), soft `1.4 Hz` | Gentle (`1.6 s`) | Sweet bouncy trotting curiosity |
| 7 | **Tuxedo Longhair** (`07`) | `4.2–5.0` | `[0.97, 1.05, 1.07]` | `Walk_Brisk` | **`0.58`** | **`0.60`** | `0.61 / 0.57` | **`2.6 / 2.4`** | **`2.0 cm` / fluid `0.7 cm`** | Lithe S-wave, low head poise | Sweeping high ribbon (`+40°`), `1.7 Hz` | Quick (`1.25 s`) | Aristocratic brisk stride + silky plume |
| 8 | **Silver Chinchilla** (`08`) | `3.2–3.9` | `[0.94, 0.91, 0.93]` | `Walk_Stalk` | `0.40` | `0.72` | `0.66 / 0.62` | `3.0 / 2.8` | `1.3 cm` / dainty `0.5 cm` | Delicate quick micro-shifts | Soft trailing feather (`+15°`), `1.5 Hz` | Light/quick (`1.35 s`) | Dainty tip-toe float, short quick steps |
| 9 | **Seal Himalayan** (`09`) | `4.0–4.8` | `[1.03, 0.91, 0.95]` | `Walk_Cobby` | `0.41` | `0.77` | `0.68 / 0.64` | `4.0 / 3.8` | `1.2 cm` / soft `0.8 cm` | Calm heavy plush roll (`±2.8°`) | Mid-low plush (`+12°`), damped `1.2 Hz` | Unhurried (`1.8 s`) | Compact velvety stroll, deep ruff sway |

*Note on non-uniform scale & foot-lock:* Unlike current uniform `curScale` (`build_v3_studio_card.py:903`), **walk speed must multiply by leg-length `curScale.z` (forward axis = `curScale.z` in Three.js)** and **separate visual torso breadth (`morphs`) from skeletal leg-reach** so knees never bow outward. All 9 breeds inherit **spring-damper inertia constants** (`k_tail`, `ζ_tail`, `k_pouch`, `ζ_pouch`, `k_head`) scaled inversely with estimated body mass (`ω_n ∝ m^{-1/2}`)!

---

## 8. Concrete Engineering Implementation Plan & Verification Bar

### 8.1 Pipeline Changes (In Exact Order)
1. **Blender Rig Rebuild (`03_morphs_rig_and_breed_gaits.py`):**
   - Symmetrize `paws_lm` (`x_R = -x_L`) and `Tail1.x = 0.000`.
   - Expand `Cat_Rig` from **36 → 56 bones** per Section 3.1 (`Scapula_L/R` floating, `Carpus_L/R` + `ForeDigits_L/R`, properly named `Femur -> Tibia -> Metatarsus -> HindDigits`, 6-segment spine + `Sternum`, `Neck3` + `Jaw`, `Tail1..8`, `Pouch_Belly`, `Flank_L/R`, `Ruff_Chest`).
   - Replace `is_low = z < 0.165` skinning barrier with edge-BFS limb masks + `0.036 m` Gaussian falloff + 24 Laplacian iterations + extra elbow/hock loops.
   - Replace `paw_cycle_target` sign bug with `phase_in_cycle = (ph - td_ph) % 1.0`, split `duty_fore` / `duty_hind` (`+0.04`), implement floor-pinned toe-pivot roll (`z=0` locked), 3-segment spring IK for fore+hind limbs, and export **baked `contact[FL,FR,BL,BR]` curves** alongside the GLB.
   - Author the **5 locomotion clips** (`Walk_Stalk`, `Walk_Cobby`, `Walk_Plush`, `Walk_Brisk`, `Trot_Play`) + **4 root-motion turn clips** (`Turn_Pivot_L_90`, `Turn_Pivot_R_90`, `Turn_Pivot_L_180`, `Turn_Pivot_R_180`) + **start/stop micro-step clips** (`Step_Start`, `Step_Stop`).
2. **Runtime Engine (`build_v3_studio_card.py` & Rust core `crates/`):**
   - Delete `0.48×` minimum walk time-scale clamp.
   - Implement **world-space contact-lock IK + quaternion post-multiply look-at + 6-beat turn state machine** (eyes -> ears -> head/neck up to `±95°` -> chest -> forepaw -> spine C-curve -> hindpaw) + **arc-turn spine bending + tail counter-yaw spring**.
   - Wire all 9 breed locomotion parameter structs (mass, stiffness, damping, stance width, wander cadence, tail carriage) so no two breeds move identically.
   - Replace uniform `sin(t)` `Idle_LookAround` with **saccadic gaze fixation + ear radar** (coordinated with `he-behavior-micro`'s report `03_micro_behavior_grooming_video_audit.md`).

### 8.2 Automated Physics & Visual Done-Bar (Must Pass Before Shipping)
| Assertion | Threshold | How to Verify |
|---|---|---|
| **Footfall sequence test** | Strict **`LH -> LF -> RH -> RF`** (`td_LF - td_LH ∈ [0.18, 0.25]`) on all 4 walk clips | Python check on exported GLB keyframes |
| **Zero toe-floor penetration** | `min(z_digits_tip, z_mcp_pad) >= -1.0 mm` across **100%** of frames & clips | Blender depsgraph check (current code fails `-7.0 mm`!) |
| **Zero stance foot slip** | `||Δp_paw_world|| <= 2.0 mm/frame` while `contact == 1.0` during **straight walk, curve walk, accel/stop, AND `90°`/`180°` turns** | Automated headless runtime telemetry (`__CAT_3D_DEBUG`) |
| **Direct-register print accuracy** | `|x_LH(1.0) - x_LF(lag)| <= 15 mm`, vacate margin `>= +60 ms` | Python root-motion trajectory check |
| **Head-leads-turn causality** | Head/neck reaches `>= 50%` of yaw delta **at least `120 ms` BEFORE** pelvis exceeds `15°`; peak cumulative head+neck yaw **`>= 65°`** on `90°+` turn | Runtime frame dump comparing `Head`, `Withers`, `Pelvis` yaw curves |
| **Visual side-by-side contact sheet** | 8-frame strip of `Walk_Brisk` (side profile, vs. Muybridge 716), 8-frame strip of `Turn_Pivot_R_90` (top-down + 3/4), elbow/hock macro close-up (zero crease), BSH vs. Tabby vs. Ragdoll overlaid silhouette comparison | Native `view_file` visual check |

---

## 9. Confidence & Open Items
- **`HIGH`:** All v3 code bugs, reversed footfall sequence (`LH->RF->RH->FL`), `-7.0 mm` toe plunge, `0.137–0.252 m/s` speed error, `0.27–0.61 m/s` `Turn_Step` skating, `20.8°` head yaw cap, hard `z=0.165` skinning cut, and peer-reviewed adult-cat gait metrics (`PMC4986613`, `PMC4137248`, `PMC4122701`, `PMC8417424`, `PMC11275737`, `PMC11429932`).
- **`MED`:** Exact domestic-cat-specific *in vivo* **scapula linear translation (cm)** (values `1.2–2.2 cm` synthesized from `cat_walking_black.webm` + `cat_scratcher.webm` + `PMC11275737` `7.13 cm` bone length + *Fischer et al. 2005* small-mammal angular ROM). Tune visually against side-profile video reference during Blender polish.
- **Suggested follow-up reference:** One clean 60 fps **strict orthographic side-profile** video of a domestic cat walking straight past a tripod (`>= 3` uninterrupted strides on flat floor) and one overhead `180°` turn clip would allow sub-frame verification of scapula slide and spine C-curve amplitude during Phase 2 implementation.
