# Feline Ethology, Biology & Biomechanics Bible

> **Purpose:** Authoritative scientific and behavioral reference for building an ultra-realistic, lightweight Windows desktop digital cat companion (*Felis catus*). Written specifically so a **non-cat-owner creator**, AI designer, animator, and audio engineer can understand *why* real cats look, move, sound, eat, sleep, and bond the way they do—capturing everything magical about living with a cat while cleanly filtering out real-life downsides.

---

## 0. Executive Mental Model for Non-Cat-Owners

If you have never lived with a cat, the single most important rule for realism is this: **a cat is not a small, quiet, or stubborn dog.**

Dogs (*Canis lupus familiaris*) evolved from cooperative, cursorial pack hunters and underwent 15,000+ years of intense artificial selection for human obedience, eye-contact compliance, and daytime social labor. Domestic cats (*Felis catus*) descended from a solitary, territorial desert ambush-predator—the Near Eastern / African wildcat (*Felis lybica*)—through a **commensal "self-domestication" pathway** starting ~9,500–10,000 years ago around Neolithic grain stores (Vigne et al., 2004; Driscoll et al., 2007; Ottoni et al., 2017). Humans never bred cats to obey commands; cats chose to live beside rodents and humans, keeping their wild sensory hardware, predatory motor loop, and personal autonomy almost completely intact.

| Dimension | Domestic Dog (*Canis familiaris*) | Domestic Cat (*Felis catus*) | Desktop Companion Design Consequence |
|---|---|---|---|
| **Ancestral Niche** | Cooperative, endurance pack hunter | Solitary, stealth desert ambush-predator (*F. lybica*) | Behavior runs on a **Hunt → Catch → Eat → Groom → Sleep** loop, not constant social attention-seeking. |
| **Spatial Map** | Primarily 2D floor territory | **3D vertical territory** (elevation = safety + vantage) | Perches, windowsills, bookshelves, and monitor tops matter as much as floor anchors. |
| **Social Contract** | Hierarchical obedience & eager compliance | **Consent-based bonding among equals** | Earning a purr, slow blink, or head-bunt feels deeply real *precisely* because she can choose to walk away. |
| **Daily Rhythm** | Diurnal (day-active with humans) | **Crepuscular** (dawn/dusk peaks), gently entrained to human routine | Expect 12–16 hrs of polyphasic naps, lively dusk/dawn bursts, and serene nighttime prowling. |
| **Body Language** | Broad, overt (tail wag = joy) | Subtle, **multimodal** (tail thump = irritation; slow blink = love) | Never copy dog tropes; animate eyes, ears, whiskers, skin twitches, and tail as a unified cluster. |
| **Locomotion Style** | Stiff, energy-efficient inverted-pendulum trot | Chronically flexed, silent, liquid stealth glide | Flexed joints, visible floating shoulder blades, and zero paw-claw clatter define the feline silhouette. |

> **Design North Star:** Real cats give humans a uniquely calm, low-pressure emotional reward—an independent creature that *chooses* to share your desk, curl in your afternoon sunbeam, and trust you with her eyes closed. Preserve that autonomy; eliminate the real-world pain (vet bills, litter odor, allergies, 3 AM yowling, shredded furniture, and neglect guilt).

---

## 1. Evolutionary Blueprint & Biomechanics of Movement

A digital cat instantly enters the "uncanny valley" if rigged like a generic quadruped. Every unmistakable visual signature of a cat—its liquid stretch, silent glide, vertical leap, and effortless squeeze into tiny boxes—comes directly from specialized felid anatomy.

### 1.1 Skeletal & Muscular Mechanics

1. **Hyper-Flexible Vertebral Column (`C7 T13 L7 S3 Cd18–23`):**
   - A domestic cat has **30 pre-caudal vertebrae** (7 cervical, 13 thoracic, 7 lumbar, 3 sacral) plus **18–23 caudal (tail) vertebrae**—totaling **50–53 vertebrae** (compared to 33 in humans) and ~230–250 bones overall.
   - Extra-long lumbar vertebrae, unusually **thick elastic intervertebral discs**, and loose ligamentous connections allow massive sagittal flexion and extension. Biomechanical mapping shows the upper thoracic column specializes in **dorsiflexion** (sway-back/stretch), while the lower thoracic and lumbar segments (pivoting around the anticlinal vertebra `T11`) excel in **ventroflexion** (Halloween-cat arch and tight sleep curl) (Macpherson & Ye, 1998).
   - *Animation payoff:* During a gallop or bound, spinal flexion-extension acts as an elastic spring that doubles stride length; during wake-up stretches, the spine shifts sequentially from a deep concave "bow" to a convex "arch."

2. **Floating Clavicles & Visible Scapula Glide:**
   - Unlike humans (whose collarbone forms a rigid strut between sternum and shoulder), a cat's clavicle is a **tiny vestigial sliver** suspended solely inside the `brachiocephalicus`/`cleidobrachialis` muscles with **no bony joint to the sternum or scapula**.
   - **Three unmistakable visual effects:**
     1. *Dorsal scapula pistoning:* On every slow walk or stalk step, the top ridge of the left and right shoulder blades rises and glides visibly above the line of the spine—an immediate visual cue separating cats from dogs or stiff rigs.
     2. *Impact suspension sling:* On jump landings, the ribcage drops smoothly into a muscular shoulder sling (`serratus ventralis`) rather than jarring bone-on-bone.
     3. *Narrow-gap compression:* Shoulders collapse inward so a healthy cat can pass through any opening wide enough for its skull.

3. **Digitigrade Stance & Silent Protractile Claws:**
   - Cats are strictly **digitigrade**—walking on their toes (phalanges) with elongated metacarpals/metatarsals acting as spring levers and cushioned digital/metacarpal paw pads absorbing vibration.
   - Contrary to popular phrasing ("retractable claws"), felid claws are anatomically **protractile** (Bryant et al., 1996). At rest, **dorsal elastic ligaments passively hold the distal (ungual) phalanx folded laterally** alongside the middle phalanx inside a fleshy sheath at **zero muscular energy cost**. Only active contraction of the `flexor digitorum profundus` rotates the curved keratin hook outward for climbing, prey capture, scratching, or kneading.
   - *Audio/Animation payoff:* Because claws remain sheathed by default, footsteps on hardwood or a desk are almost silent soft pads—never the hard clicking of dog nails. Claws appear visibly only during kneading ("biscuits"), vertical scratching, pounce grabs, or sudden traction sprints.

4. **Aerial Righting Reflex (Zero-Angular-Momentum Physics):**
   - Triggered within ~100 ms by vestibular (inner ear) and visual cues, a falling cat rotates 180° to land feet-first even from drops as short as **~30 cm** without violating conservation of angular momentum.
   - **Kane & Scher (1969)** mathematically modeled this as a two-cylinder "bend-and-twist" geometric phase: the cat bends its flexible lumbar spine at the waist, **tucks its forelimbs** (lowering front rotational inertia) while **extending its hindlimbs** (raising rear inertia), rotates the front half rapidly with minimal rear counter-rotation, then reverses limb extension to bring the hindquarters into alignment—all independent of tail torque (even tailless cats self-right, though the tail provides minor aerodynamic trim).

5. **Independent Dual-Radar Ear Musculature:**
   - Each feline pinna (outer ear) is driven by **~32 individual muscles** (vs. 6 vestigial muscles in humans), allowing **180° independent rotation**, pitch tilting, and defensive lateral flattening ("airplane ears"). The upright conical pinna naturally amplifies frequencies between **2–6 kHz by 2–3×** and creates subtle elevation-dependent spectral notches.

6. **Vibrissae (Whiskers) — Precision Tactile Radar:**
   - Whiskers are not ordinary hairs; they are thick, tapered keratin shafts rooted 3× deeper inside blood-filled **follicle–sinus complexes (F-SCs)** packed with Merkel cell–neurite complexes and lanceolate mechanoreceptors. Tiny air currents (even off-axis pressure ripples around a moving mouse or approaching fingertip) bend the shaft and fire trigeminal nerve signals.

| Vibrissae Group | Anatomical Location | Typical Count | Sensory & Behavioral Function |
|---|---|---|---|
| **Mystacial** | Upper lip / muzzle pads | ~24 (12 per side in 4 ordered rows) | Gauges gap width (~body width), detects air currents & prey position in the <25 cm visual blind spot; sweeps forward when hunting/curious, pins back when defensive. |
| **Superciliary** | Brow ridge above eyes | ~4–6 per side | Instant protective eye-closure blink reflex when brushing foliage or objects. |
| **Genal** | Lateral cheek tufts | ~2–4 per side | Lateral spatial clearance and facial contact feedback during cheek-rubbing. |
| **Mandibular / Submental** | Under chin | Small cluster | Close-range texture/food verification directly under the jaw. |
| **Carpal** | Posterior wrist (forelimbs) | ~3–5 per wrist | **Critical ambush sensor:** detects movement and orientation of trapped prey/toys pinned beneath the paws where the cat cannot see! |

### 1.2 Gait Kinematics & Jump Mechanics

**Why cats walk like liquid (Bishop, Pai, & Schmitt, 2008):** Endurance runners like dogs, horses, and humans walk on relatively straight legs to exploit an energy-saving "inverted pendulum" exchange of potential and kinetic energy. In contrast, *PLOS ONE* gait dynamics research proved that **cats walk with chronically flexed limbs and higher diagonality**, deliberately sacrificing mechanical energy recovery (~half that of dogs) to keep their **center of mass (CoM) extraordinarily flat, quiet, and instantly spring-loaded for ambush**.

| Gait / Maneuver | Footfall Pattern & Speed | Biomechanical Signature (What Makes It Read "Cat") |
|---|---|---|
| **Stealth Stalk** | Slow 4-beat lateral sequence (~0.1–0.4 m/s) | Belly nearly brushes floor; extreme elbow/knee flexion; head stays laser-level while scapulae rise sharply above spine; pauses mid-stride with one forepaw hovering; ends in a rapid lateral **butt-wiggle** (calibrating hind-paw traction before pounce). |
| **Direct-Register Walk** | 4-beat lateral sequence (`LH → LF → RH → RF`, ~0.5–1.0 m/s) | **Direct registering:** each hind paw steps cleanly into the *exact footprint* just vacated by the ipsilateral forepaw! Minimizes noise on dry debris and lets a cat stroll effortlessly along a 4 cm windowsill or desk bezel without watching its back feet. |
| **Trot** | 2-beat diagonal pairs (~1.2–2.2 m/s) | Crisp diagonal suspension used for purposeful transit (e.g., trotting to the kitchen at mealtime); noticeably bouncier than the walk, tail often elevated. |
| **Half-Bound / Rotary Gallop** | Asymmetric suspension (~4–10+ m/s burst) | Explosive spinal flexion-extension pump (used during 2–5 min "zoomies"); hind legs drive together, forelegs lead sequentially, tail streams low and straight as a high-speed cornering rudder. |
| **Vertical Jump-Up** | Standing crouch → explosive takeoff | **Harris & Steudel (2002, *J. Exp. Biol.*):** Takeoff velocity depends primarily on **hindlimb length and lean body mass** (not fat). The cat visually measures height (slight head bob), sinks into a compressed spring crouch (hip/knee/ankle flexion), lifts forepaws first to pitch torso upward, then fires fast-twitch `MHC IIx` hind extensors to clear **5–6× shoulder height (~1.5–1.8 m)**. Tail swings counter-phase for pitch balance; forepaws touch down gently before hind paws tuck in. |

> **Design Callout (For Non-Cat-Owners):** Never animate a cat leaping straight from a stiff stand or landing with a heavy thud. Always include the **0.4–1.0 s visual lock + weight-shift crouch** before any jump, **visible scapula rise** during walks, and **direct-register narrow-ledge confidence**.

---

## 2. The Feline Sensory World (*Umwelt*)

To simulate authentic reactions to a Windows desktop—sunlight shifting across a room, a mouse cursor zipping past, a treat dropped near her nose, or a soft voice—you must model **how a cat actually perceives the world**, which differs radically from human perception.

### 2.1 Vision: Built for Twilight Ambush, Not Fine Print

| Optical / Visual Metric | Domestic Cat (*Felis catus*) | Human Baseline | Practical Behavioral Consequence |
|---|---|---|---|
| **Color Spectrum** | **Dichromatic** (S-cones ~454 nm blue; M/L-cones ~561 nm yellow-green; Loop et al., 1987) | Trichromatic (red, green, blue) | Blues and yellows look vivid; reds, oranges, and greens desaturate into muted yellows/greys. |
| **Visual Acuity** | **~20/100 to 20/200** classically (behavioral estimates up to ~20/30–20/100 in high contrast; sharp sweet spot 2–6 m) | 20/20 | Distant details blur, so cats rely on **motion + silhouette**, not static facial fine detail across a room. |
| **Near-Focus Limit** | **~25–30 cm minimum** (weak lens accommodation, ~2–4 diopters) | ~10–15 cm (~10–14 diopters) | **Close-up blind spot:** treats placed directly under her nose disappear optically; she switches to sniffing + whiskers and **taps still water with a paw** to gauge depth! |
| **Field of View** | **~200° total** (~130–140° binocular overlap) | ~180° (~120° binocular) | Wider peripheral motion radar with strong central 3D depth estimation. |
| **Dim-Light Sensitivity** | **~6–8× lower threshold** (rod-rich retina, peak 497 nm + **tapetum lucidum**) | Baseline | Reflective riboflavin/zinc-cysteine *tapetum lucidum* behind photoreceptors bounces photons back through the retina (+40–50% light capture), creating luminous green-gold eyeshine in dim scenes. |
| **Pupil Dynamic Range** | **135-fold area change** (vertical slit → full circular saucer; Banks et al., 2015) | ~15-fold (circular) | Protects hyper-sensitive night retinas in noon sunlight without sacrificing dim-light vision—and doubles as a huge emotional/arousal tell! |
| **Flicker Fusion (CFF)** | **~40–55 Hz behavioral** (Loop & Berkley, 1975); fast retinal Y-cells/horizontal units **55–70+ Hz** (up to 95–110 Hz; Foerster et al., 1977) | ~50–60 Hz | Cats see fast motion with ultra-crisp temporal resolution—**they notice sudden jerky cursor/bug motion instantly**, while slow smooth drift can be ignored. |

**The Physics of the Vertical Slit Pupil (Banks et al., 2015, *Science Advances*):**
Why do house cats have vertical slit pupils while lions, tigers, and humans have round ones? Banks et al. analyzed 214 terrestrial species and discovered two coupled optical advantages:
1. **Astigmatic Depth of Field:** A narrow vertical slit creates sharp focus across a wide depth range for **vertical contours** (maximizing horizontal binocular **stereopsis** without blur) while simultaneously creating strong **defocus blur** for foreshortened **horizontal contours** along the ground—letting a stationary ambush predator triangulate strike distance *without moving its head* (no motion parallax to tip off prey).
2. **The 42 cm Ambush-Height Rule:** Because ground-plane defocus gradients scale inversely with eye height above ground, **82% of frontal-eyed ambush predators with vertical-slit pupils have shoulder heights < 42 cm**, compared to only 17% of circular-pupil predators!

> **Design Callout (Desktop Cursor & Lighting Hook):** Couple `pupil_dilation` simultaneously to **ambient room luminance** (bright afternoon slit → dusk/night wide oval) *and* **sympathetic arousal** (dilates rapidly into wide "saucer eyes" during play lock, cursor stalking, or startle—even in bright daylight!). Model the <25 cm near-focus limit: when a player drops a treat right under her chin, have her momentarily scan left-right and lower her nose/whiskers to locate it—an instant "OMG my real cat does that!" detail.

### 2.2 Hearing: Ultrasonic Prey Radar

- **Frequency Range (Heffner & Heffner, 1985, *Hearing Research*):** Behavioral audiograms show domestic cats hear from **48 Hz to 85 kHz** (at 70 dB SPL)—one of the widest hearing spans of any terrestrial mammal, extending **~2 octaves above humans (~20 kHz)** and nearly **1 octave above dogs (~44–45 kHz)** without sacrificing low-frequency hearing. Peak sensitivity spans **500 Hz – 32 kHz** (sweet spot ~8 kHz).
- **Why Ultrasonic?** Rodents (mice/rats) communicate and rustle at **20–60+ kHz**. A cat's specialized **dual-chambered middle ear (auditory bulla)** widens tympanic resonance across this massive spectrum.
- **3D Sound Localization:** Cats localize sound sources within **~5° minimum audible angle** (~7.6 cm precision at 0.9 m distance), using interaural time/intensity differences plus independent 180° pinna swivels to map azimuth *and* elevation.
- *Desktop Realism Hook:* Even while seemingly sound asleep in light NREM, one independent ear should subtly swivel toward subtle room foley (a distant bird outside the window, a kibble bag rustle, or a soft click) while her eyes stay shut!

### 2.3 Olfaction, Vomeronasal Chemoreception & Scent Territory

- **Coiled Parallel Gas Chromatograph (Wu et al., 2023, *PLOS Computational Biology*):** The domestic cat's olfactory mucosa covers **~20–27.5 cm²** (4–5× human surface area), folded inside intricate posterior ethmoid turbinates that separate odorant molecules by solubility and flow rate—functioning hydrodynamically like a **parallel coiled gas chromatograph** for rapid odor discrimination. (Note: popular blogs often cite "200 million" olfactory neurons, whereas anatomical/genomic analyses place cats at tens of millions of neurons—far above humans, below specialized scent-tracking dogs—with **Montague et al., 2014, *PNAS*** proving an evolutionary tradeoff: *cats expanded their functional vomeronasal `V1R` pheromone gene repertoire relative to dogs*!)
- **Vomeronasal (Jacobson's) Organ & Flehmen Response:** Located in the roof of the mouth behind the upper incisors (accessed via the incisive papilla/nasopalatine ducts), the VNO analyzes heavy, non-volatile pheromones. When inspecting a fascinating novel scent, a cat occasionally lifts her head, holds her mouth slightly ajar with lips pulled slightly back for 2–4 seconds—the **Flehmen response ("stinky face")**—pumping scent molecules into the VNO.
- **Scent-Gland Architecture (Pageat & Gaultier, 2003):** Cats build a reassuring invisible "scent map" of their territory using five identified facial pheromone fractions (`F1–F5`) plus pedal glands:
  - **`F3` (Object-Marking Pheromone):** Secreted from cheek, perioral (lip/chin), and temporal (temple) glands when rubbing furniture corners, doorways, or a monitor bezel—stamping *"safe, familiar home."*
  - **`F4` (Allomarking / Social-Bond Pheromone):** Deposited during **head-bunting and cheek-rubbing onto trusted humans** or bonded cats—literally blending scents to mark you as safe family!
  - **Interdigital / Plantar Glands:** Located between toe pads; released during **scratching**, combining a visual territory marker (shredded bark/sisal), a pheromone signature, claw-sheath shedding, and an upper-back stretch.

### 2.4 Thermoregulation: Why Cats Worship Sunbeams & Warm Laptops

- **Thermoneutral Zone (TNZ):** According to the **National Research Council (NRC, 2006)** and welfare reviews (**Stella & Croney, 2016**), the domestic cat's thermoneutral zone is **30–38°C (86–100°F)**—dramatically higher than humans (**~20–24°C**) or dogs (**~20–30°C**). Normal feline core body temperature is **38.0–39.2°C (100.5–102.5°F)**.
- **The Indoor Thermal Gap:** A typical human-heated home at 21°C sits **~9°C below a cat's lower critical temperature**. Because desert-evolved *Felis lybica* conserves energy whenever possible, indoor cats constantly hunt micro-climates:
  1. **Sunbeam migration:** Physically shifting across the floor/rug hour-by-hour to stay inside sunlit patches.
  2. **Heat-source magnetism:** Curling beside radiators, warm laptop exhausts, sunny windowsills, or high shelves (where warm room air rises).
  3. **Cardboard boxes & insulated nooks:** Three-sided enclosures trap radiant body heat *and* fulfill ambush-cover security.
  4. **Postural surface-area modulation:** Tight coiled balls minimize heat loss in cool rooms; stretched-out lateral sprawls expose thin belly fur in hot sunbeams.
- **Cooling Limits:** Cats lack functional sweat glands across their torso (possessing eccrine sweat glands **only on their paw pads**). When overly warm, they stretch lengthwise on cool hardwood/tile and increase **evaporative saliva grooming**.

---

## 3. 24-Hour Chronobiology, Sleep Architecture & Micro-Cycles

### 3.1 Crepuscular Heritage vs. Human Schedule Entrainment

Cats are **not truly nocturnal**; they are **crepuscular**, ancestrally peaking at **dawn (~05:00–08:30)** and **dusk (~18:00–22:00)** to match wild rodents and roosting birds. However, chronobiological telemetry by **Piccione et al. (2013, *Journal of Veterinary Behavior*)** proved remarkable plasticity:
- Cats given nighttime outdoor access display strong nocturnal/crepuscular peaks.
- **Strictly indoor cats living closely with humans strongly entrain their 24-hour circadian activity rhythms to match their owner's diurnal wake, feeding, and sleep schedule**—retaining softened crepuscular peaks around morning wake-up and early evening, while resting deeply alongside their humans overnight!
- *The Daylight Saving / Early-Begging Effect:* Mammalian internal circadian oscillators free-run slightly off 24.0 h (and food-entrainable oscillators fire 30–60 min early), explaining why cats reliably start patrolling near their bowl half an hour before dinner or immediately after a clock change.

### 3.2 Polyphasic Sleep Neuroscience & Observable Stages

Unlike monophasic human sleep (one ~8-hour block), adult cats are **polyphasic sleepers**, logging **12–16 hours/day** across numerous short bouts (18–20 hours in kittens and seniors). Classic feline polysomnography (**Sterman et al., 1965; Ursin, 1968; Ursin & Sterman, 1981; Bálint et al., 2024**) breaks a healthy adult cat's 24-hour budget roughly into:
- **Awake (Active + Quiet Alert):** ~30–35% (~7–8.5 hrs)
- **Drowsy / Dozing:** ~10–15% (~2.5–3.5 hrs)
- **NREM Slow-Wave Sleep (SWS):** ~40–45% (~9.5–11 hrs; ~70–75% of total sleep time)
- **REM (Paradoxical) Sleep:** ~12–15% (~2.5–3.5 hrs; ~20–25% of total sleep time)

**Ultradian Micro-Cycle (~24–30 minutes):** A resting cat cycles through ~20–25 minutes of NREM catnap (progressing from light to deep SWS) into a **~5–7 minute REM episode** (mean baseline ~5.9 ± 1.2 min; Sterman/Ursin criteria), followed either by a brief micro-arousal/reposition or another NREM cycle.

| Sleep Stage | Duration / Bout | Breathing & Muscle Tone | Observable Visual & Audio Cues (Animation Goldmine) | Arousal Latency |
|---|---|---|---|---|
| **Drowsy / Doze** | 2–10 min transitions | Slowing (18–24 bpm); full postural tone intact | Half-closed heavy eyelids, slow blinks, seated/loaf posture, head gently bobbing; ears track every room sound. | Instant (<0.2 s) |
| **Light NREM (Catnap)** | 15–25 min | Steady, rhythmic (16–22 bpm); moderate neck tone retained | Eyes closed, loaf or loose curl; **independent radar ears swivel toward faint clicks/voices** without opening eyes. | Very fast (~0.3–0.6 s; spring-ready) |
| **Deep NREM (SWS)** | 10–20 min | Deep, slow, regular chest rise (14–18 bpm); lowered tone | Chin resting on paws or floor, tight curl or relaxed sprawl; ears mostly still; occasional deep settling sigh. | Moderate (~1–2 s; blink + stretch) |
| **REM (Paradoxical)** | **5–7 min** (rarely >12 min) | **Irregular rate/depth**; pontine **skeletal muscle atonia** (limp!) | Head collapses heavy onto surface (impossible to stay upright in a loaf!); **phasic PGO-driven twitches**: fluttering whiskers, trembling eyelids, paddling/flexing paws, tail-tip flicks, occasional muffled tiny squeak/chirp. | Highest (~2–4 s; groggy orient + yawn) |

### 3.3 Complete Sleep & Rest Posture Matrix

Every feline rest posture simultaneously broadcasts **thermal balance**, **perceived safety/trust**, and **sleep depth**. Mapping postures strictly to these axes makes the cat feel uncannily alive:

| Posture | Visual Silhouette | Thermal State | Trust / Safety Level | Typical Sleep Depth | Arousal Latency & Animation Notes |
|---|---|---|---|---|---|
| **Loaf ("Meatloaf")** | Upright sternal crouch; forepaws tucked neatly under chest, tail wrapped tight | Slightly cool to comfortable | Low–Medium (or casual alert rest) | Awake / Drowsy / Light NREM | **Fast escape pose:** chest/belly shielded, weight centered over feet; cannot enter deep REM without head drooping forward. |
| **Sphinx** | Sternal rest with forepaws extended straight ahead, head upright or chin on wrists | Comfortable | Medium | Awake / Drowsy / Light NREM | Regal lookout pose (windowsills, desk edge); ears actively scanning, slow tail-tip flicks. |
| **Curled Croissant** | Nose tucked toward tail/hindquarters, paws hidden, tight circle | **Cool** (minimizes heat loss) or seeking cozy security | Medium–High | Light NREM → Deep NREM → REM | Classic energy-saving desert pose; protects vital organs and warms inhaled air against tail/flank. |
| **Shrimp / Half-Moon** | Lateral C-curve, hind legs slightly extended parallel to forepaws | Comfortable–Warm | High | Deep NREM / REM | Signature relaxed nap pose in warm beds or afternoon sunbeams; prime stage for REM paw/whisker twitches. |
| **Side-Sprawl** | Fully stretched lengthwise on side, legs extended, flank & throat exposed | **Warm** (sunbeam / heated room) | **Very High** | Deep NREM / REM | Low escape readiness; signals complete environmental security. Transitioning out always triggers a huge arched wake-stretch. |
| **Belly-Up (Supine)** | Twisted onto back, limbs splayed loosely in air, pale belly exposed | **Warm–Hot** (maximizes heat dissipation) | **Peak Trust** (Week 3–4+ bond) | Deep NREM / REM | **Crucial non-cat-owner rule:** Signals *"I trust you completely not to attack my vulnerable stomach"*—**NOT** an automatic request for belly rubs! |
| **Face-Cover (Paw-Over-Eyes)** | Curled or lateral, one forepaw draped snugly over eyes/muzzle | Cool–Comfortable; **bright ambient light** | High | Deep NREM / REM | Blocks overhead glare and warms the sensitive nose tip; peak "melt the player's heart" daytime micro-pose. |

### 3.4 Zoomies (FRAPs) & Quiet Nighttime Rhythms

- **Zoomies (FRAPs — Frenetic Random Activity Periods):** Sudden **2–5 minute bursts** of full-speed sprinting, wall-kicks, sideways "crab-puff" hops, and dramatic leaps onto perches with wide saucer pupils.
  - *Biological triggers:* (1) Unspent crepuscular predatory energy at dusk/dawn; (2) post-grooming or **post-litter-box euphoria** (linked to vagus nerve stimulation and ancestral instinct to sprint away from elimination scent); (3) sudden temperature drop or novel breeze/insect stimulus.
  - *Authentic ending:* Zoomies end abruptly—the cat skids to a halt, pants/breathes briskly for 5 seconds, performs a quick **displacement flank-lick** (pretending nothing happened), and settles into a Sphinx or nap.
- **Nighttime Window (~23:00–05:00):** Rather than noisy chaos, a well-adjusted bonded indoor cat alternates between **2–3 hour quiet sleep blocks** (often near the player's desk or chair), **slow silent perimeter patrols** (sniffing room corners, pausing by the window to watch moths/streetlights), brief kibble nibbles, and a soft grooming session before dawn energy rises.

---

## 4. Feeding, Hydration & Nutritional Physiology (Core Game Mechanics)

Feeding a cat is not just refilling a hunger bar—it is a tactile, olfactory, moisture-coupled ritual rooted in hyper-carnivore biochemistry.

### 4.1 Obligate Carnivore Biochemistry & Sensory Palatability

1. **Genetic Sweet-Taste Blindness (Li et al., 2005, *PLOS Genetics*):**
   - Mammalian sweet taste requires a `Tas1r2/Tas1r3` receptor heterodimer. Li et al. proved that across *Felidae* (domestic cats, tigers, cheetahs), `Tas1r2` carries a **247-base-pair microdeletion in exon 3** and premature stop codons in exons 4 and 6—rendering it an unexpressed pseudogene. Cats literally **cannot taste sugar** (if a cat licks ice cream or yogurt, she is tasting fat and amino acids, not sweetness—and most adult cats are **lactose intolerant**!).
2. **Tuna-Tuned Umami Receptors (McGrane et al., 2023, *Chemical Senses*):**
   - Cats *do* possess an intact `Tas1r1/Tas1r3` umami heterodimer, but unlike humans (whose umami receptor fires on L-glutamate/MSG), the feline receptor is uniquely tuned to **purine nucleotides (inosine monophosphate, IMP) paired with specific L-amino acids such as L-histidine**—compounds extraordinarily concentrated in **tuna and fresh meat**. This molecular quirk scientifically explains cats' legendary obsession with fish and meat broths!
3. **Body-Warm Prey Temperature Preference (Eyre et al., 2022, *J. Vet. Behav.*):**
   - In controlled two-bowl trials at **6°C (refrigerated), 21°C (room temp), and 37°C (fresh prey body temp)**, cats overwhelmingly preferred **37°C > 21°C > 6°C** (peak palatability ~37–38°C, declining >40°C; Edney, 1973). Gas chromatography proved warming altered **11 of 15 volatile aroma classes**—cold food straight from a fridge smells nearly dead to a cat!
4. **Strict Metabolic Dependencies (Zoran, 2002, *JAVMA*):**
   - Natural small-prey composition is ~52–63% protein, ~22–36% fat, and only ~1–2% carbohydrate (dry matter). Cats maintain permanently upregulated hepatic gluconeogenesis and lack enzymatic pathways to synthesize adequate **taurine** (mandatory for bile-acid conjugation, retina, and heart), **arachidonic acid**, **preformed Vitamin A** (cannot convert plant β-carotene), **niacin**, and **arginine**.

### 4.2 Daily Caloric & Hydration Math (Adult Indoor ~4.0–4.5 kg Cat)

Standard veterinary nutrition equations (**AAHA / WSAVA Guidelines; NRC, 2006**):
- **Resting Energy Requirement (RER):**
  $$\text{RER (kcal/day)} = 70 \times (\text{BW}_{\text{kg}})^{0.75} \quad \text{(practical linear approx: } 30 \times \text{BW}_{\text{kg}} + 70 \text{)}$$
  - For a **4.0 kg** adult cat: $\text{RER} = 70 \times 4.0^{0.75} \approx \mathbf{198\text{ kcal/day}}$
  - For a **4.5 kg** adult cat: $\text{RER} = 70 \times 4.5^{0.75} \approx \mathbf{216\text{ kcal/day}}$
- **Maintenance Energy Requirement (MER):**
  - Neutered indoor adult multiplier (AAHA): **$1.2\text{–}1.4 \times \text{RER}$** (sedentary / low-activity indoor: **$1.0\text{–}1.2 \times \text{RER}$**).
  - **Target Daily Energy Budget:** **~198–238 kcal/day** for a sedentary-to-typical 4.0 kg indoor cat (**~216–260 kcal/day** at 4.5 kg; rising to ~277–303 kcal/day at $1.4 \times \text{RER}$ for highly active adults—closely aligned with WSAVA 2020 reference tables of 225–250 kcal at 4.0 kg and 240–270 kcal at 4.5 kg).
  - **Treats Cap & Flavor Rotation:** Keep treats **≤10% of daily kcal** (~20–25 kcal/day; e.g., 1 lickable meat-puree tube ≈ 6–10 kcal, or 3–5 freeze-dried meat bites). Note also the **monotony effect** (Bradshaw, 2006): repeated exposure to one identical flavor gradually lowers short-term enthusiasm relative to rotating contrasting textures/proteins.
- **Daily Water Requirement:** **~45–60 mL/kg/day** (roughly **1 mL water per 1 kcal ME**), equaling **~180–270 mL/day total water** (combining dietary moisture + free drinking + ~15–20 mL metabolic water).

#### Wet Food vs. Dry Kibble: The Hydration & Behavioral Split

**Buckley et al. (2011, *British Journal of Nutrition*)** fed cats diets at 6.3%, 25.4%, 53.2%, and 73.3% moisture and proved a landmark desert-physiology truth: **cats on dry kibble (~6–10% moisture) possess too weak a thirst drive to drink enough bowl water to match the total hydration of cats eating wet food (~73–80% moisture).**

| Diet Format | Moisture Content | Typical ~240 kcal Portion | Dietary Water Supplied | Free Water Still Needed | Authentic Behavioral Rhythm |
|---|---|---|---|---|---|
| **Wet Food** (pâté, chunks in gravy, mousse) | **75–82%** | ~260–300 g/day (split into 2–3 meals) | **~200–240 mL** (~75–90% of daily need!) | Minimal (~10–40 mL/day) | High aroma excitement; eaten in discrete 5–10 min meals; **oxidizes/crusts & loses aroma after 2–4 hours** at room temp (cats reject dried-out leftovers). |
| **Dry Kibble** (extruded bites) | **8–10%** | ~60–65 g/day | **~5–6 mL** (~2–3% of daily need!) | **Heavy (~180–230 mL/day)** | Stays crisp all day; supports ancestral **10–20 tiny mouse-sized grazing nibbles/day** (~15–30 kcal each; Bradshaw, 2006; AAFP, 2018); creates high dependency on appealing water sources. |
| **Mixed Diet** (1–2 wet meals + measured dry grazing) | ~45–60% combined | 1 wet pouch/can (~85–100 kcal) + ~35–40 g dry | ~70–100 mL | Moderate (~100–140 mL/day) | **Cozy gold standard:** gives player rewarding ritual wet mealtimes *plus* autonomous daytime kibble nibbling and active fountain visits. |

### 4.3 Drinking Physics & Water-Source Psychology

1. **Inertia-Column Lapping Biomechanics (Reis, Jung, Aristoff, & Stocker, 2010, *Science* 330:1231–1234):**
   - Dogs plunge their tongues deep and curl the tip backward into a messy ladle scoop. Cats do something far more elegant: they curl the **smooth dorsal tip of the tongue backward into a J-shape** so only the top surface gently kisses the water *without breaking deeply beneath it*.
   - The cat then accelerates the tongue upward at **~78 cm/s (up to ~1 m/s)**, pulling a vertical **liquid column** upward via adhesion and fluid inertia.
   - Precisely **10–70 ms before gravity overcomes inertia and pinches off the column**, the cat snaps its jaws shut cleanly around the top of the column—capturing **$0.14 \pm 0.04\text{ mL}$ per lap** at **~3.5–4.0 laps/second (~4 Hz)** (frequency scales across all felids by body mass as $f \propto M^{-1/6}$). Result: zero splashing, dry chin, dry whiskers!
2. **Paw-Dipping & Water-Tapping:** Because of the **<25–30 cm near-vision blur**, still water in a solid bowl is visually invisible up close. Many cats gently **tap the water surface with a forepaw** to create ripples and reflections before lowering their muzzle—or dip a paw and lick drops cleanly off their toes.
3. **Water Placement & Moving-Water Attraction:**
   - **Fountains / Flowing Water:** Moving water creates continuous visual glints (bypassing near-focus blur), gentle acoustic cues, and evolutionary freshness signals ("flowing stream > stagnant puddle"), encouraging longer, more frequent drinking bouts.
   - **Water Away from Food & Litter:** Feline environmental guidelines (Ellis et al., 2013; International Cat Care) strongly recommend separating water stations from food bowls and litter trays—mirroring ancestral instincts to avoid water near carcass contamination or waste. *(Scientific rigor note: Delgado & Dantas, 2020 observed that strict controlled lab testing of food-water separation remains sparse, yet as a cozy room-layout discovery mechanic it aligns with veterinary consensus and teaches real-world cat care intuitively!)*

### 4.4 Bowl Geometry, Eating Rituals & Anticipatory Begging

- **Whisker Comfort ("Whisker Fatigue / Stress"):** Because mystacial follicle–sinus receptors fire continuously whenever whiskers press against steep bowl walls, wide (**≥14–16 cm diameter**), shallow (**≤3–4 cm rim height**) flat-bottom ceramic or stainless dishes prevent sensory annoyance.
  - *Evidence nuance (Delgado et al., 2020, *JFMS*, $n=38$ cats):* Short-term trials showed no change in total calories eaten or meal duration between deep and shallow dishes, **but 24 of 38 cats (63%) preferred the wide, whisker-friendly dish** when offered side-by-side.
  - *Iconic quirky behavior:* In a deep/narrow kibble bowl, cats often eat only the **center ring**, then stare at the remaining outer rim and meow as if the bowl is empty—or scoop individual kibbles onto the floor with a paw to eat in open space!
- **Eating Posture & Carnassial Shearing:** Cats possess **30 permanent teeth** (`I 3/3, C 1/1, P 3/2, M 1/1`) with **no flat grinding molars** and minimal side-to-side jaw motion. They eat in a **low sternal crouch** (never lying sprawled—prey vigilance!), tilting their head **15–30° sideways** to shear kibble or meat chunks with their blade-like **carnassial teeth** (upper P4 against lower M1), crunching 1–3 times before swallowing.
- **The Full Post-Meal Ritual:**
  1. *Approach & Sniff-Audit (1–3 s):* Checks aroma volatility and temperature (walks off with a tiny head shake if stale/chilled).
  2. *Crouch Eat / Lick:* Alternating head-tilt crunches (dry) or rhythmic tongue sweeps (wet).
  3. *Lip-Lick & Face-Wash Groom (30–90 s):* Wipes muzzle with licked inner forewrist to erase food odor that could betray location to larger predators.
  4. *Phantom Food Burying (Optional Quirk):* Rapidly scrapes one forepaw repeatedly across the bare floor beside leftovers—an ancestral **caching / scent-hiding instinct** (a classic non-cat-owner misconception is thinking she hates the food; she is actually saving it for later!).
- **Food-Anticipatory Begging Psychology:** Beginning 30–60 minutes before learned feeding hours, a cat's food-entrainable circadian oscillator drives figure-eight ankle/desk weaving, upright quivering tail, silent-or-bright meows, and **solicitation purrs** (Section 5.2). **Begging ≠ starving:** cats beg for predictable social ritual and attention as strongly as for calories.

---

## 5. Complete Feline Ethogram: Body Language, Acoustics & Social Consent

Non-cat-owners almost always misread cats by looking at **one signal in isolation** (e.g., assuming a wagging tail means happiness like a dog, or wide eyes mean love). Veterinary ethology (**Stanton et al., 2015; Caeiro et al., 2017 CatFACS; Ellis, 2018**) emphasizes reading the **entire multimodal cluster** simultaneously.

### 5.1 Multimodal Body-Language Matrix

| Emotional / Motivational State | Eyes & Pupils | Eyelids & Blinking | Ears (32 Muscles) | Whiskers | Tail Posture & Motion | Spine, Body Tension & Coat |
|---|---|---|---|---|---|---|
| **1. Relaxed / Blissful** | Pupils narrow-to-medium (matched strictly to ambient light) | Soft, half-lidded; frequent **slow blinks** (`AU147`/`AU143`) | Neutral upright, rotated slightly outward (soft V) | Loose, gently curved outward/downward | Low, loose curve, or resting softly beside body; minimal motion | Loose weight, heavy slump or soft loaf/sprawl; smooth flat coat; rhythmic 16–22 bpm breath. |
| **2. Curious / Playful** | Moderate-to-wide dilation (bright alert gleam) | Wide open, rapid saccades tracking target | Pricked upright and angled sharply **forward** toward stimulus | **Fanned forward** toward object of interest | Upright or angled ~45° back; lively gentle **S-curve tip twitch** | Elastic, spring-loaded posture; subtle forward weight shift; smooth coat. |
| **3. Focused / Stalking (Predatory)** | **Fully dilated** ("saucer / boba eyes") locked onto target | Unblinking laser stare (`0` blinks for 5–15 s) | Rotated strictly forward like radar dishes, slightly lowered to silhouette | Pushed far forward to frame prey ahead | Pressed low along floor, **slow hypnotic tip-sway** (accelerating right before pounce) | Extreme crouched belly-to-floor compression; motionless freeze punctuated by pre-pounce **haunch wiggle**. |
| **4. Affectionate / Soliciting** | Soft, medium pupils | **Initiated slow-blink sequence** (half-blinks → >0.5 s soft closure; Humphrey et al., 2020) | Forward and soft; slightly tilted toward hand during cheek-rubs | Relaxed, slightly forward | **Vertical flagpole with soft "?" hook at tip**; subtle **rapid tail quiver** ("rattlesnake greeting") at peak joy | Arched flank pressing into hand/desk edge, **head-bunting**, rhythmic alternating **kneading ("making biscuits")** on soft fabric. |
| **5. Impatient / Demanding** | Alert, medium-wide, alternating gaze between player & bowl/door | Direct attentive eye contact, few blinks | Upright, pivoting briskly between human and target resource | Slightly forward | High upright with brisk, stiff tip-flicks or briskly wrapping around legs/objects | Restless pacing, figure-eight weaving, sitting tall directly in front of screen/keyboard blocking view. |
| **6. Mildly Annoyed / Overstimulated** | Rapid pupil widening (sympathetic surge) | Tense wide stare or abrupt glance back toward petting hand | **Rotated sideways & flattened ("airplane ears")** | Pulled taut / slightly swept back | **Fast, rhythmic slapping/thumping** against floor or sharp side-to-side lashing | Sudden freeze, lowered shoulders, **rippling dorsal back skin (`cutaneous trunci` twitch)**; fur sleek-to-slightly-bristled. |
| **7. Startled / Cautious** | Max dilation (even in bright room) | Wide open, rapid environmental scanning | Pinned **flat back/sideways** flush against skull | Flattened tightly back against cheeks | Tucked low around body (cautious) or **puffed "bottlebrush"** + arched back (acute startle) | Compressed crouch hugging walls/corners (cautious) or sudden vertical spring-back + arched spine with **piloerection** along ridge/tail. |

#### Deep Dive: The Science of the Slow Blink (Humphrey et al., 2020, *Scientific Reports*)
Using **CatFACS** (Caeiro et al., 2017), **Humphrey, Proops, Forman, Spooner, & McComb (2020)** formally defined the feline slow-blink sequence as a series of **half-blinks (`AU147`)** followed by **prolonged eye narrowing** or **full soft closure lasting >0.5 s (`AU143`)**—functional equivalent of the human Duchenne smile:
- **Experiment 1 ($n=18$ owner–cat dyads):** When owners slow-blinked at their cats, cats significantly increased both eye narrowing ($p=0.017$) and half-blinking ($p=0.003$) compared to no interaction, while ordinary reflexive maintenance blinks (`AU145`) did not change.
- **Experiment 2 ($n=18$ stranger–cat trials):** Even with an unfamiliar person, cats reciprocated slow blinks ($p=0.002$) *and* had a **significantly higher propensity to approach an offered flat palm** afterward ($M=2.78$ vs. $2.39$, $p=0.035$) compared to a neutral face! (Pilot trials also confirmed **unbroken direct staring is perceived as threatening**.)
- *Gameplay Gold:* Let the player trigger a "Slow Blink" gesture (hotkey or soft hold-click near her gaze); when she reciprocates after a 1–2 s beat and trots closer, non-cat-owners experience an unforgettable, scientifically accurate interspecies conversation!

### 5.2 Feline Vocal Acoustics Catalog

Domestic cats possess the richest vocal repertoire in Carnivora (~17 distinct calls), classically grouped by **Moelk (1944)** into **murmur patterns** (closed mouth), **vowel patterns** (opening-to-closing mouth), and **strained-intensity patterns** (fixed open mouth). Crucially, **adult cats rarely meow at other cats**—meowing is an infant-retained signal co-opted almost exclusively for communicating with humans (Bradshaw & Cameron-Beaumont, 2000; Nicastro & Owren, 2003). Moreover, **Fermo et al. (2019, *Animals*, $n=74$ cats)** demonstrated that vocalizations other than meowing—**trills, squeaks, purrs, and chatters**—occurred *exclusively* in positively valenced contexts (never during aversive stress).

| Vocalization | Acoustic Class | Fundamental Frequency ($F_0$) & Harmonics | Duration & Cadence | Biomechanical Mechanism & Social Context |
|---|---|---|---|---|
| **Contentment Purr** | Murmur (closed mouth) | **25–50 Hz** core $F_0$ (harmonics up to 150 Hz; ~45–50 dB soft) | Continuous, bidirectional (**both inhale & exhale**), 2–700+ s | **Herbst et al. (2023, *Current Biology*):** Embedded ~4 mm fibrous **vocal-fold pads** allow passive myoelastic-aerodynamic low-frequency oscillation without continuous neural contraction (supplemented by gentle laryngeal modulation). Signals deep contentment, social bonding, or occasional quiet self-soothing. |
| **Solicitation Purr** | Murmur + Voiced Cry | 25–50 Hz purr + **embedded 220–520 Hz voiced harmonic peak** | Rhythmic pulsing, louder exhale phase | **McComb et al. (2009, *Current Biology*):** Cats requesting breakfast embed a high-frequency cry matching a human infant's distress pitch inside an otherwise soothing purr; even non-cat-owners rate it significantly more urgent! |
| **Trill / Chirrup ("brrrp?")** | Murmur (nasal rolled) | **$F_0 \approx 350\text{–}550\text{ Hz}$** (mean ~455 Hz, Fermo et al., 2019; ~533 Hz, Schötz, 2012) | **0.30–0.55 s**, distinct **rising intonation contour** | Closed-mouth rolled throat vibration; descended from mother-calling-kittens. The quintessential joyful greeting upon waking, spotting you, or jumping onto your desk! |
| **Bird Chatter ("ekekek") & Chirp** | Strained / Staccato | **$F_0 \approx 400\text{–}600\text{ Hz}$** (chatter); **500–1,500+ Hz** (chirp) | **0.7–1.1 s** rapid machine-gun jaw pulses (5–10 clicks/s) | Triggered while locked onto unreachable prey (birds, squirrels, insects) outside a window—reflecting intense predatory arousal and a motor rehearsal of the killing neck-bite. |
| **Meow (Greeting / Squeak)** | Vowel (open → close) | **$F_0 \approx 400\text{–}800\text{ Hz}$** (squeak mean ~440–510 Hz; Schötz range **221–1,185 Hz**) | **0.25–0.45 s**, bright rising or arched pitch | Friendly human-directed request, hello, or playful check-in; **silent meow** (open-mouth breathy whisper) is an ultra-charming bonded-cat variant. |
| **Meow (Impatient Demand)** | Vowel (sustained) | $F_0 \approx 300\text{–}900\text{ Hz}$, flatter/falling end contour | **0.60–1.20 s**, repeated at 3–8 s intervals | Learned mealtime or closed-door demand; lower/longer contours are perceived by humans as more urgent (Nicastro & Owren, 2003; Schötz & van de Weijer, 2014). |
| **Yowl / Howl** | Strained Vowel | $F_0 \approx 200\text{–}700\text{ Hz}$, slow wavering pitch | 1.0–3.0+ s sustained | Territorial/mating/disorientation distress call. **Omitted in cozy gameplay** (avoiding real-life 3 AM annoyance). |
| **Hiss / Spit** | Strained Unvoiced | Broadband turbulent noise (**1,000–5,000+ Hz**) | 0.3–1.0 s sharp burst | Open-mouth defensive warning mimicking snake strike; strictly reserved for extreme startle/boundary breach—almost never heard in cozy bonding play. |
| **Growl** | Strained Low | Low guttural **$F_0 \approx 50\text{–}600\text{ Hz}$** | 0.5–2.0+ s continuous | Low-level defensive warning; unused in gentle companion loop unless explicitly harassed. |
| **Sigh / Nasal Snort** | Unvoiced Exhale | Soft low-mid airflow puff (~200–1,200 Hz) | 0.2–0.5 s subtle puff | **Ultra-real micro-audio:** soft satisfied sigh when flopping into a warm nap; tiny crisp nasal "huff/snort" if mildly annoyed or clearing dust. |

### 5.3 Touch Consent Map & The Overstimulation Warning Ladder

Why do cats famously seem to "suddenly snap" during petting? **They almost never snap out of nowhere**—non-cat-owners simply miss 4–5 clear micro-warnings that precede disengagement!

Research by **Ellis, Thompson, Guijarro, & Zulch (2015, *Applied Animal Behaviour Science*)** and **Haywood, Ripari, Puzzo, Foreman-Worsley, & Finka (2021, *Frontiers in Veterinary Science*, $n=100$ cats, 535 interaction sessions)** established the evidence-based **"CAT" Consent Framework**:
- **C — Choice & Control:** Let the cat initiate contact (offer a stationary hand/cursor to sniff & cheek-rub before stroking; never chase a retreating cat).
- **A — Attention to Body Language:** Pause every 3–5 seconds to check whether she leans *in* for more or freezes/swivels ears.
- **T — Touch Preferred Zones:** Focus stroking on scent-gland facial areas rather than vulnerable flanks/caudal zones. *(Haywood et al. proved humans given brief CAT guidance elicited dramatically more affiliative behavior and significantly less aggression and conflict!)*

#### Feline Body-Zone Touch Map (Grounded in Ellis et al., 2015 & Haywood et al., 2021)

| Consent Tier | Anatomical Zones | Biological Rationale | Simulation Touch Response (`valence` / `stimulation_load`) |
|---|---|---|---|
| **Tier 1: Bliss Zones (Universal Favorites)** | **Temples** (between eye & ear), **cheeks & perioral chin**, **behind/base of ears**, **forehead bridge** | Dense `F3`/`F4` facial scent glands + prime sites of feline allogrooming (cannot reach own head/chin easily). | High positive valence (`+1.0`), strong purr trigger, very slow `stimulation_load` buildup; she actively presses her cheek/chin *into* the cursor! |
| **Tier 2: Neutral / Context-Dependent** | **Dorsal neck**, **shoulders**, **upper/mid-back** (stroked gently *with* fur grain only) | Tolerated when relaxed and bonded; long rapid full-body strokes build static/tactile arousal faster than facial scratches. | Moderate valence (`+0.5`), moderate `stimulation_load` buildup; backward strokes against coat grain cause immediate annoyance. |
| **Tier 3: High-Sensitivity / Polarizing** | **Caudal lower back & tail base** (Ellis et al., 2015 found caudal stroking triggered the most negative responses overall), **flanks** | Rich spinal/pelvic nerve density + caudal scent glands; binary individual split (some cats arch into "elevator butt," many spike straight into overstimulation). | Personality-gated (`agreeableness` + quirk tag): high-arousal zone with **2.5× faster** `stimulation_load` accumulation. |
| **Tier 4: Aversive / Vulnerability Zones** | **Belly** (even when rolled belly-up!), **paws/toes**, **tail tip**, **mystacial whiskers** | Vital organ exposure (belly), escape/traction hardware (paws), and hyper-sensitive proprioceptors (whiskers). | Immediate negative valence unless peak Trust (`>0.88`) + High Agreeableness; otherwise triggers rapid gentle paw-tuck, roll-away, or instant escalation on the warning ladder. |

#### The 6-Stage Overstimulation Warning Cascade (Petting-Induced Arousal)

Every cat has a finite sensory saturation bucket (`stimulation_load ∈ [0, 1]`, decaying with half-life ~45–90 s when untouched). Pushing past comfort produces this exact real-world ladder:

1. **Stage 0 — Blissful Engagement (`load 0.00–0.45`):** Steady purring, leaning into hand, soft closed eyes, occasional gentle head-bunt or kneading.
2. **Stage 1 — Subtle Cool-Down (`load 0.45–0.62`):** **Purr abruptly pauses or softens**; she stops leaning into the hand and holds still; eyelids open slightly. *(Best moment to stop—yields a massive trust bonus!)*
3. **Stage 2 — Sensory Tension (`load 0.62–0.75`):** **Ears rotate subtly outward/sideways** (early "airplane ears"); pupils widen slightly; jaw tightens; slight shift of head away from touch.
4. **Stage 3 — Cutaneous Twitch (`load 0.75–0.86`):** Signature unmistakable feline tell—**rapid dorsal skin ripple (`cutaneous trunci` reflex)** shivering across her lower back; tail tip begins crisp rhythmic **taps/thumps** against the surface.
5. **Stage 4 — Direct Look-Back Warning (`load 0.86–0.95`):** Full airplane ears, firm tail slap, **head snaps smoothly around to stare directly at the player's hand/cursor** (sometimes a soft closed-mouth huff or tiny chirrup complaint).
6. **Stage 5 — Cozy-Softened Disengagement (`load ≥ 0.95`):** Instead of a bloody real-life bite/scratch, she gives one **gentle, claws-sheathed paw push** against the cursor, hops cleanly ~1.5 meters away, sits down, and performs a 10-second **displacement flank-lick** to reset her nervous system!

> **Design Callout (Why This Teaches Real Cat Love):** Non-cat-owners initially wonder why petting non-stop makes her leave. By giving crisp visual/audio feedback across Stages 1–4—and rewarding the player with a warm slow blink + trust gain whenever they *pause* at Stage 1–2—the game intuitively teaches consent-based feline bonding without a single tutorial popup!

---

## 6. Relationship Arc, Personality Science & The "Good vs. Bad" Product Filter

### 6.1 Attachment Science & Multi-Week Bonding Progression

Contrary to pop-culture stereotypes of aloof cats, **Vitale, Behnke, & Udell (2019, *Current Biology*)** ran the classic Ainsworth Secure Base Test on domestic cats and discovered that **64.3% of kittens ($n=70$) and 65.8% of adult cats ($n=38$) form secure attachment bonds with their caregivers**—statistically indistinguishable from human infants (~65%) and dogs! Furthermore, **Vitale Shreve et al. (2017, *Behavioural Processes*)** found that when offered free choice among human social interaction, food, toys, and scent, **50% of cats chose human social interaction first** (ahead of food at 37%).

To make this bond feel earned rather than instantaneous, progression unfolds across four natural real-world phases:

| Bonding Phase | Time Horizon & `trust` Band | Dominant Behavior & Spatial Comfort | Player-Visible Unlocks & Rituals |
|---|---|---|---|
| **Phase 1: Cautious Arrival** | **Days 1–2** (`trust 0.00–0.25`) | Hugs room edges, high perches, and sheltered corners; retreats if cursor lunges fast; eats primarily when player is still/away. | Observes player from safe distance with wide alert pupils; accepts food placed gently; sniffs a stationary offered cursor without fleeing. |
| **Phase 2: Tentative Trust** | **Days 3–7** (`trust 0.25–0.55`) | Explores center rug & afternoon sunbeams openly; sleeps in **Loaf / Croissant** in full view; engages enthusiastically with wand/string toys. | Allows brief **Tier 1 chin/cheek scratches** with soft purring; returns occasional **slow blinks** from across the room; begins marking desk corners (`F3` cheek-rubs). |
| **Phase 3: Bonded Companion** | **Weeks 2–3** (`trust 0.55–0.80`) | Actively chooses proximity near camera/desk edge; sleeps in relaxed **Shrimp / Side-Sprawl** with visible REM dream twitches. | Greets player on app launch with **vertical "?" tail + cheerful trill**; initiates **head-bunting** (`F4` bonding), soft blanket **kneading**, and brings plush toy "gifts"; waits near bowl 20–30 min before *your* learned feeding hours. |
| **Phase 4: Secure Base & Shared Rituals** | **Week 4+** (`trust 0.80–1.00`) | Complete vulnerability and synchrony; naps **belly-up** in your sunbeam; mirrors your real-world work/evening schedule via circadian entrainment. | **Initiates** slow-blink conversations unprompted; gentle grooming licks on stationary cursor/hand; deeply individualized favorite perches, snacks, and nighttime quiet companionship beside your active desktop window. |

### 6.2 Individual Personality: The "Feline Five" (Litchfield et al., 2017)

In the largest scientific personality study of pet cats to date (**Litchfield et al., 2017, *PLOS ONE*, $n=2,802$ cats** across South Australia and New Zealand, principal axis factor analysis across 48 validated traits), five reliable dimensions emerged. Each factor maps cleanly to continuous `[0.0, 1.0]` simulation weights:

| Feline Five Factor | Reliability ($\alpha$) & Top Loading Traits (Litchfield et al., 2017) | High-Score Phenotype (`> 0.7`) | Low-Score Phenotype (`< 0.3`) | Direct Simulation Parameter Weights |
|---|---|---|---|---|
| **1. Neuroticism** | $\alpha = 0.90$ — *Insecure (.81), anxious (.77), fearful of people (.73), suspicious (.71), shy (.70) vs. trusting (-.69), calm (-.68)* | Shy, cautious around sudden cursor velocity, treasures high shelves & covered boxes, slower Phase 1→2 ramp (extra rewarding to win over!). | Bold, chill, unfazed by fast clicks or room sounds, sprawls immediately in open floor center. | `startle_threshold`, `cursor_speed_tolerance`, `shelter_anchor_bonus`, `trust_gain_rate` (slower early, deeply sticky once earned). |
| **2. Extraversion** | $\alpha = 0.80$ — *Decisive (.62), smart (.60), curious (.59), inventive (.56), active (.53), inquisitive (.53), vigilant (.48)* | Curious explorer, loves wand toys, inspects moved bowls/fountains, watches window wildlife intently, higher daily active ratio (~38–42%). | Serene "couch potato," loves long 16-hr sunbeam naps, calm slow strolls, lower play urgency. | `predatory_energy_rate`, `novelty_curiosity_weight`, `window_watch_utility`, `daily_sleep_target` (12.5 h vs. 16 h). |
| **3. Dominance** | $\alpha = 0.80$ — *Bullying (.79), dominant (.70), jealous (.59), defiant (.56), greedy (.45) vs. submissive (-.46)* | Assertive, bold about claiming the highest perch or center of your screen, vocal & persistent about meal times (`solicitation_purr` + bowl staring). | Easygoing, polite patient waiter, yields space gently, quiet soft requests. | `begging_onset_lead_min` (45 min vs. 15 min), `perch_elevation_bias`, `solicitation_purr_prob`, `food_opinion_strength`. |
| **4. Impulsiveness** | $\alpha = 0.72$ — *Impulsive (.60), erratic (.60), reckless (.55), distractible (.48) vs. predictable (-.48), constrained (-.47)* | Spontaneous **zoomies**, playful mid-walk pivots to bat a dust mote, quirky bursts of energy, unpredictable nap spots. | Creature of deeply comforting clockwork routine—same sunbeam, same evening stretch, same grooming rhythm. | `decision_softmax_temp` ($\tau$), `zoomie_trigger_prob`, `action_hysteresis_bonus` (lower = more spontaneous). |
| **5. Agreeableness** | $\alpha = 0.78$ — *Affectionate (.61), friendly to people (.52), gentle (.49), playful (.47) vs. solitary (-.44), irritable (-.43)* | Snuggly, generous petting threshold (`stimulation_load` fills slowly), frequent trills, slow blinks, kneading, and cheek rubs. | Selectively affectionate, crisp personal boundaries, independent observer whose rare head-bunts feel extra precious. | `social_need_rate`, `petting_saturation_rate` (0.6× to 1.6×), `tier3_tailbase_tolerance`, `greeting_trill_prob`. |

*(Cozy Tuning Guardrail: Clamp extreme negative poles during character generation—e.g., keep `Agreeableness ≥ 0.30` and `Neuroticism ≤ 0.80`—so even a shy, independent cat remains a warm, endearing companion rather than permanently hiding or chronically irritable.)*

#### Orthogonal Behavioral Quirk Tags (Roll 2–3 Per Cat)

Layering 2–3 discrete quirks onto the Feline Five makes every individual cat immediately memorable to a non-cat-owner:

- **Sunbeam Connoisseur:** `+40%` utility weight for sunlit polygons; migrates dramatically across the room as shadows shift.
- **Fountain Snob:** Strongly prefers moving fountain water (`+50%` drink satisfaction); taps still bowl water with paw before sipping.
- **Box Magnet:** Compulsively inspects and curls inside any cardboard box, tray, or framed rectangle on the desk/floor.
- **Window Bird-Chatterer:** High probability of emitting rapid `"ekekek"` jaw-chatter whenever birds, squirrels, or moths pass the window.
- **Biscuit-Maker:** Frequently performs 15–30 s rhythmic **kneading** with purring on soft blankets/pillows before curling up to sleep.
- **Phantom Food-Burier:** Regularly scrapes the floor around leftover wet food with her forepaw after meals.
- **Chatty Greeter:** Double baseline rate of rising `"brrrp?"` trills, chirps, and soft silent-meows on player return or eye contact.
- **Elevator-Butt Enthusiast:** Reverses the default caudal sensitivity—actively arches hindquarters upward with joy during gentle tail-base scratches!

### 6.3 The "Realism vs. Real-Life Annoyance" Product Filter

The guiding ethos of this project is **selective authenticity**: preserve the biological truth, subtle agency, and sensory charm of a real cat while deliberately engineering away every financial, hygienic, destructive, and guilt-inducing hardship of real ownership.

| Real-Cat Trait / Reality | Real-Life Downside ("Bad Things About Cats") | Design Treatment | Concrete Desktop Gameplay Replacement |
|---|---|---|---|
| **1. Independent agency & selective attention** | Feels aloof if expecting dog-like instant obedience | **KEEP & AMPLIFY** | She sometimes merely swivels an ear when called, then chooses 20 minutes later to curl warmly beside your work—making affection feel genuine. |
| **2. Petting saturation & body boundaries** | Sudden painful scratches or bites drawing blood | **KEEP CUES, SOFTEN OUTCOME** | Full 6-stage warning cascade (purr drop → airplane ears → skin ripple → tail thump → look-back), capped at a **gentle claws-sheathed paw push** and a dignified 1.5 m hop-away to groom. Zero blood, zero hostility. |
| **3. Wet/dry nutrition, warm aroma & bowl quirks** | Expensive wasted cans, kidney/urinary vet crises, picky stress | **KEEP AS COZY DISCOVERY** | Wet food boosts hydration + enthusiasm; shallow bowls & fountains earn extra purrs/drinking. Suboptimal setup simply yields subtle preference tells—**never illness or crisis**. |
| **4. Crepuscular energy & zoomies (FRAPs)** | 3–4 AM face-stomping, loud hallway yowling, ruined sleep | **KEEP RHYTHM, MUTE NUISANCE** | Lively dusk/dawn wand play & adorable 2–5 min zoomies; serene, low-volume nighttime prowling/window-watching. **Never** nagging OS notifications or loud 3 AM demands. |
| **5. Vertical scratching & claw conditioning** | Destroyed couches, shredded curtains, scratched woodwork | **SOFTEN TO CHARM** | Happily performs full-spine stretch scratching on sisal posts or cardboard scratchers (great tactile audio foley & visual joy); zero ruined room furniture. |
| **6. Object-batting curiosity ("knocking stuff off")** | Shattered coffee mugs, broken electronics | **SOFTEN TO HARMLESS PLAY** | Playfully nudges lightweight safe props (pen, coaster, toy mouse, ping-pong ball) along the desk/floor—never breaks decor or blocks real Windows work! |
| **7. Litter box & elimination** | Foul odor, daily dusty scooping, carpet/bed accidents | **COZY-ABSTRACT** | Zero smell, zero graphic waste, zero accidents. Optional ultra-clean 1-click "refresh tidy tray" (or sleek automatic box) grants a gentle comfort/post-box zoomie boost; ignoring it never punishes. |
| **8. Grooming, shedding & hairballs** | Allergies (`Fel d 1` dander), fur-covered clothes, 2 AM retching/vomit | **ELIMINATE VOMIT; TURN INTO BONDING** | Zero hairballs, zero vomit, zero allergies. Keep relaxing self-grooming animations; replace shedding chores with optional **soothing brushing** that triggers deep purring and subtle coat-gloss sheen. |
| **9. Fleas, parasites & outdoor dangers** | Itching, home infestations, traffic/predator trauma | **ELIMINATE COMPLETELY** | Safe, sunlit indoor sanctuary; wildlife stays safely outside the window pane for thrilling bird-chattering! |
| **10. Veterinary bills, chronic illness & aging/death** | Severe financial stress, medical anxiety, heartbreaking grief | **ELIMINATE COMPLETELY** | Permanently healthy, ageless adult companion. Zero sickness, zero vet costs, zero permadeath. |
| **11. Busy life / forgetting to open the app for days** | Tamagotchi starvation guilt, dead pet, destroyed streak | **ZERO-GUILT SAFETY FLOOR** | After ~18–24 h away, a silent cozy fallback (auto-feeder / neighbor stop-in) clamps hunger/thirst at mild levels and caps trust dip at a tiny recoverable margin (`-0.05`, never permanent). Returning triggers an expressive dramatic trill-meow and extra head-bunts once fed! |
| **12. Vocal persistence / solicitation purrs** | Endless grating yowling while on work calls | **AUDIO-POLITE & CONTEXT-AWARE** | Soft, musical trills, warm purrs, and gentle short meows; respects a one-click "Focus / Quiet Mode" (silences vocals while keeping cozy visual sleeping/window-watching alive). |
| **13. Scent-marking (`F3`/`F4`) vs. urine spraying** | Terrifying territorial urine spraying on walls | **KEEP AFFECTIONATE, ELIMINATE SPRAYING** | Keep heartwarming cheek-rubbing on furniture (`F3`) and head-bunting on you (`F4`); completely eliminate urine marking/spraying. |
| **14. Keyboard-sitting / screen-blocking** | Accidentally deleting emails or crashing spreadsheets | **DESKTOP-RESPECTFUL PROXIMITY** | On a Windows desktop, she curls neatly along the **taskbar, window titlebar edge, or corner pad**—gazing at your cursor curiously without ever stealing accidental clicks or typing garbage! |

---

## 7. Non-Cat-Owner Quick Cheat Sheet: 8 Common Myths vs. Biological Reality

1. **"A wagging tail means she's happy."** → **False.** Rapid tail-slapping or lashing means rising irritation or overstimulation. Happy greetings use an **upright tail with a soft `?` hook** (or gentle quiver).
2. **"She rolled onto her back so I should rub her belly."** → **Usually false.** Belly-up exposure is a **visual trust compliment**, not petting consent; scratching cheeks/chin instead keeps the bliss going.
3. **"Cats are nocturnal."** → **False.** Cats are **crepuscular** (dawn/dusk peaks) and entrain closely to their human's daytime schedule when kept indoors (Piccione et al., 2013).
4. **"She's pawing the floor around her food because she hates it."** → **False.** Phantom burying is an ancestral **food-caching / scent-hiding instinct**—she is safeguarding leftovers from imaginary scavengers.
5. **"Cats love a saucer of cow's milk or sweet treats."** → **False.** Cats genetically **cannot taste sugar** (`Tas1r2` pseudogene; Li et al., 2005) and most adults are lactose intolerant. Fresh water + warm meat/umami nucleotides win every time.
6. **"Cats don't bond with people; they only care about food."** → **False.** ~65% of cats show **secure attachment** to their owners (Vitale et al., 2019), and half choose human interaction over food in free-choice tests (Vitale Shreve et al., 2017).
7. **"Purring always means pure joy, and meowing is how cats talk to each other."** → **Nuanced.** Purring mostly signals contentment/bonding (occasionally urgent food solicitation via an embedded 220–520 Hz cry; McComb et al., 2009), while adult meowing is an almost exclusively **human-directed** learned vocabulary.
8. **"She's clumsy because she couldn't see the treat right in front of her nose."** → **False.** Cats have a **~25–30 cm near-focus optical limit**—their vision is optimized for 2–6 m ambush leaps, relying on smell and whiskers inside 25 cm.

---

## 8. Key Scientific References

- **Bálint, A., Reicher, V., Csibra, B., & Gácsi, M. (2024).** Noninvasive EEG measurement of sleep in the family cat and comparison with the dog. *Journal of Mammalogy*, 105(2), 300–311.
- **Banks, M. S., Sprague, W. W., Schmoll, J., Parnell, J. A. Q., & Love, G. D. (2015).** Why do animal eyes have pupils of different shapes? *Science Advances*, 1(7), e1500391.
- **Bishop, K. L., Pai, A. K., & Schmitt, D. (2008).** Whole body mechanics of stealthy walking in cats. *PLOS ONE*, 3(11), e3808.
- **Bradshaw, J. W. S. (2006).** The evolutionary basis for the feeding behavior of domestic dogs (*Canis familiaris*) and cats (*Felis catus*). *Journal of Nutrition*, 136(7), 1927S–1931S.
- **Bradshaw, J. W. S., & Cameron-Beaumont, C. (2000).** The signalling repertoire of the domestic cat and its undomesticated relatives. In *The Domestic Cat: The Biology of Its Behaviour* (2nd ed., pp. 67–93). Cambridge University Press.
- **Bryant, H. N., Russell, A. P., Laroiya, R., & Powell, G. L. (1996).** Claw retraction and protraction in the Carnivora: Skeletal microvariation in the phalanges of the Felidae. *Journal of Morphology*, 229(3), 289–308.
- **Buckley, C. M. F., Hawthorne, A., Colyer, A., & Stevenson, A. E. (2011).** Effect of dietary water intake on urinary output, specific gravity and relative supersaturation for calcium oxalate and struvite in the cat. *British Journal of Nutrition*, 106(S1), S128–S130.
- **Caeiro, C. C., Burrows, A. M., & Waller, B. M. (2017).** Development and application of CatFACS: Are human cat adopters influenced by cat facial expressions? *Applied Animal Behaviour Science*, 189, 66–78.
- **Delgado, M., & Dantas, L. M. S. (2020).** Feeding cats for optimal mental and behavioral well-being. *Veterinary Clinics of North America: Small Animal Practice*, 50(5), 939–953. *(And Delgado et al., 2020, JFMS whisker-friendly bowl trial, $n=38$.)*
- **Driscoll, C. A., et al. (2007).** The Near Eastern origin of cat domestication. *Science*, 317(5837), 519–523.
- **Edney, A. T. B. (1973).** Observations on the effects of feeding a dry commercial cat food. *Journal of Small Animal Practice*, 14, 397–405. *(And feline temperature palatability peak near 37–40°C.)*
- **Ellis, S. L. H. (2018).** Recognising and assessing feline emotions during the consultation: History, body language and behaviour. *Journal of Feline Medicine and Surgery*, 20(5), 445–456.
- **Ellis, S. L. H., Rodan, I., Carney, H. C., Heath, S., Rochlitz, I., Shearburn, L. D., Sundahl, E., & Westropp, J. L. (2013).** AAFP and ISFM Feline Environmental Needs Guidelines. *Journal of Feline Medicine and Surgery*, 15(3), 219–230.
- **Ellis, S. L. H., Thompson, H., Guijarro, C., & Zulch, H. E. (2015).** The influence of body region, handler familiarity and order of region handled on the domestic cat's response to being stroked. *Applied Animal Behaviour Science*, 173, 60–67.
- **Eyre, R., Trehiou, M., Marshall, E., Carvell-Miller, L., Goyon, A., & McGrane, S. (2022).** Aging cats prefer warm food. *Journal of Veterinary Behavior*, 47, 86–92.
- **Fermo, J. L., Schnaider, M. A., Silva, A. H. P., & Molento, C. F. M. (2019).** Only when it feels good: Specific cat vocalizations other than meowing. *Animals*, 9(11), 878.
- **Foerster, M. H., van de Grind, W. A., & Grüsser, O.-J. (1977).** Frequency transfer properties of three distinct types of cat horizontal cells. *Experimental Brain Research*, 29(3–4), 347–366.
- **Harris, M. A., & Steudel, K. (2002).** The relationship between maximum jumping performance and hind limb morphology/physiology in domestic cats (*Felis silvestris catus*). *Journal of Experimental Biology*, 205(24), 3877–3889.
- **Haywood, C., Ripari, L., Puzzo, J., Foreman-Worsley, R., & Finka, L. R. (2021).** Providing humans with practical, best practice handling guidelines during human–cat interactions increases cats' affiliative behaviour and reduces aggression and signs of conflict. *Frontiers in Veterinary Science*, 8, 714143.
- **Heffner, R. S., & Heffner, H. E. (1985).** Hearing range of the domestic cat. *Hearing Research*, 19(1), 85–88.
- **Herbst, C. T., Prigge, T., Garcia, M., Hampala, V., Hofer, R., Weissengruber, G. E., Svec, J. G., & Fitch, W. T. (2023).** Domestic cat larynges can produce purring frequencies without neural input. *Current Biology*, 33(21), 4727–4732.
- **Humphrey, T., Proops, L., Forman, J., Spooner, R., & McComb, K. (2020).** The role of cat eye narrowing movements in cat–human communication. *Scientific Reports*, 10, 16503.
- **Kane, T. R., & Scher, M. P. (1969).** A dynamical explanation of the falling cat phenomenon. *International Journal of Solids and Structures*, 5(7), 663–670.
- **Li, X., Li, W., Wang, H., Cao, J., Maehashi, K., Huang, L., Bachmanov, A. A., Reed, D. R., Legrand-Defretin, V., Beauchamp, G. K., & Brand, J. G. (2005).** Pseudogenization of a sweet-receptor gene accounts for cats' indifference toward sugar. *PLOS Genetics*, 1(1), e3.
- **Litchfield, C. A., Quinton, G., Tindle, H., Chiera, B., Kikillus, K. H., & Roetman, P. (2017).** The 'Feline Five': An exploration of personality in pet cats (*Felis catus*). *PLOS ONE*, 12(8), e0183455.
- **Loop, M. S., & Berkley, M. A. (1975).** Temporal modulation sensitivity of the cat—I. Behavioral measures. *Vision Research*, 15(5), 555–561.
- **Loop, M. S., Millican, C. L., & Thomas, S. R. (1987).** Photopic spectral sensitivity of the cat. *Journal of Physiology*, 382, 537–553.
- **Macpherson, J. M., & Ye, Y. (1998).** The cat vertebral column: Stance configuration and range of motion. *Experimental Brain Research*, 119(3), 324–332.
- **McComb, K., Taylor, A. M., Wilson, C., & Charlton, B. D. (2009).** The cry embedded within the purr. *Current Biology*, 19(13), R507–R508.
- **McGrane, S. J., Gibbs, M., Hernangomez de Alvaro, C., Dunlop, N., Winnig, M., Klebansky, B., & Waller, D. (2023).** Umami taste perception and preferences of the domestic cat (*Felis catus*), an obligate carnivore. *Chemical Senses*, 48, bjad026.
- **Moelk, M. (1944).** Vocalizing in the house-cat: A phonetic and functional study. *American Journal of Psychology*, 57(2), 184–205.
- **Montague, M. J., et al. (2014).** Comparative analysis of the domestic cat genome reveals genetic signatures underlying feline biology and domestication. *PNAS*, 111(48), 17230–17235.
- **National Research Council (NRC). (2006).** *Nutrient Requirements of Dogs and Cats.* National Academies Press. *(Thermoneutral zone 30–38°C & energy equations.)*
- **Nicastro, N., & Owren, M. J. (2003).** Classification of domestic cat (*Felis catus*) vocalizations by naive and experienced human listeners. *Journal of Comparative Psychology*, 117(1), 44–52.
- **Ottoni, C., et al. (2017).** The palaeogenetics of cat dispersal in the ancient world. *Nature Ecology & Evolution*, 1, 0139.
- **Pageat, P., & Gaultier, E. (2003).** Current research in canine and feline pheromones. *Veterinary Clinics of North America: Small Animal Practice*, 33(2), 187–211.
- **Piccione, G., Marafioti, S., Giannetto, C., Panzera, M., & Fazio, F. (2013).** Daily rhythm of total activity pattern in domestic cats (*Felis silvestris catus*) maintained in two different housing conditions. *Journal of Veterinary Behavior*, 8(4), 189–194.
- **Reis, P. M., Jung, S., Aristoff, J. M., & Stocker, R. (2010).** How cats lap: Water uptake by *Felis catus*. *Science*, 330(6008), 1231–1234.
- **Schötz, S. (2012).** A phonetic pilot study of vocalisations in three cats. *Proceedings of Fonetik 2012*, 45–48.
- **Schötz, S., & van de Weijer, J. (2014).** A study of human perception of intonation in domestic cat meows. *Proceedings of Speech Prosody 2014*, 874–878.
- **Schötz, S., van de Weijer, J., & Eklund, R. (2017).** Phonetic characteristics of domestic cat vocalisations. *Proceedings of VIHAR 2017 (Meowsic Project)*, 5–6.
- **Stanton, L. A., Sullivan, M. S., & Fazio, J. M. (2015).** A standardized ethogram for the Felidae: A tool for behavioral researchers. *Applied Animal Behaviour Science*, 173, 3–16.
- **Stella, J. L., & Croney, C. C. (2016).** Environmental aspects of domestic cat care and management: Implications for cat welfare. *The Scientific World Journal*, 2016, 6296315.
- **Sterman, M. B., Knauss, T., Lehmann, D., & Clemente, C. D. (1965).** Circadian sleep and waking patterns in the laboratory cat. *Electroencephalography and Clinical Neurophysiology*, 19(5), 509–517.
- **Ursin, R. (1968).** The two stages of slow wave sleep in the cat and their relation to REM sleep. *Brain Research*, 11(2), 347–356.
- **Ursin, R., & Sterman, M. B. (1981).** *A Manual for Standardized Scoring of Sleep and Waking States in the Adult Cat.* Brain Information Service, University of California, Los Angeles.
- **Vigne, J.-D., Guilaine, J., Debue, K., Haye, L., & Gérard, P. (2004).** Early taming of the cat in Cyprus. *Science*, 304(5668), 259.
- **Vitale, K. R., Behnke, A. C., & Udell, M. A. R. (2019).** Attachment bonds between domestic cats and humans. *Current Biology*, 29(18), R864–R865.
- **Vitale Shreve, K. R., Mehrkam, L. R., & Udell, M. A. R. (2017).** Social interaction, food, scent or toys? A formal assessment of domestic pet and shelter cat (*Felis silvestris catus*) preferences. *Behavioural Processes*, 141, 322–328.
- **Wu, Z., Jiang, J., Lischka, F. W., & Zhao, K. (2023).** Domestic cat nose functions as a highly efficient coiled parallel gas chromatograph. *PLOS Computational Biology*, 19(6), e1011119.
- **Zoran, D. L. (2002).** The carnivore connection to nutrition in cats. *Journal of the American Veterinary Medical Association*, 221(11), 1559–1567.
