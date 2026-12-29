# 18 — Multi-Cat Households, Feline Social Ethology & Office-PC Multi-Cat Scaling

> **Purpose:** Authoritative ethological, architectural, and real-time rendering blueprint for adopting and living with **2, 3, or 4 realistic cats simultaneously** inside one cozy home. Translates peer-reviewed feline sociality science (2013 AAFP/ISFM Five Pillars, 2024 AAFP Intercat Tension Guidelines, 2025–2026 multi-cat observational studies) into a compact, allocation-free **pure-Rust `cat-core` social graph (`< 100 bytes`)** and a calibrated **Intel Iris Xe `< 6.5 ms` GPU shell-sharing pipeline**.
>
> **Evidence Bar:** Veterinary/ethological claims are backed by verified peer-reviewed literature (`HIGH` confidence where directly established by guidelines or replicated multi-thousand-cat studies; `MED` where extrapolated from laboratory/colony populations to home game design; calibrated GPU/CPU estimates are derived directly from `04` §2.2 and marked `MED` pending Phase-0 Windows profiler verification).
>
> **Strict Cross-Dossier Alignment:** Builds directly on [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md), [`03-cat-ai-brain-and-motion-architecture.md`](./03-cat-ai-brain-and-motion-architecture.md), [`04-windows-rust-engine-and-graphics.md`](./04-windows-rust-engine-and-graphics.md), [`07-cat-breeds-coats-and-behavior-catalog.md`](./07-cat-breeds-coats-and-behavior-catalog.md), [`08-breed-visual-morphology-and-coat-presets.md`](./08-breed-visual-morphology-and-coat-presets.md), and the live crate `crates/cat-core/src/types.rs`, while connecting cleanly to the expanded home, USD shop, 54-breed catalog, and onboarding dossiers (`12`, `13`, `14`, `15`, `17`, `19`).

---

## 0. Executive Mental Model: Why 2–4 Cats Transform the Home

When a player who wants *"many cat types"* adopts a second, third, or fourth cat, naively running four isolated single-cat state machines in the same room feels lifeless—four robots ignoring each other until they clip through the same food bowl. Conversely, copying dog-pack clichés ("alpha vs. beta" dominance fights) violates feline biology and destroys the cozy sanctuary tone.

Real domestic cats (*Felis catus*) are **facultatively social** (`HIGH` — Crowell-Davis et al., 2004; Bradshaw, 2016; Rodan et al., 2024): they are neither rigid pack animals nor strictly solitary hermits. Around abundant, well-distributed indoor resources, cats build nuanced, individualized **dyadic relationships**—turning a multi-cat house into a living ecosystem of quiet negotiations, morning chase bursts, synchronized bird-watching at the window, and afternoon sunbeam "cuddle puddles."

| Multi-Cat Myth | Biological Reality (`HIGH`) | Game-Design Consequence |
|---|---|---|
| **"Cats form a strict alpha/dominance pecking order."** | **False.** Feline social groups lack rigid linear hierarchies; "dominant" cats are usually just bolder/more active, and tension comes from **resource bottlenecks**, not status battles (Rodan et al., 2024). | Never model a global "alpha rank." Model **pairwise symmetric `CatBond`** affinity plus spatial resource congestion. |
| **"Cats who don't cuddle hate each other."** | **False.** Peaceful **toleration** and **spatial time-sharing** (taking turns on the sunny chair) are healthy, low-stress multi-cat outcomes (Bernstein & Strack, 1996; Rodan et al., 2024). | Reward both **Bonded Cuddle Puddles** and dignified **Respectful Roommates**—especially for independent breeds like British Shorthairs. |
| **"Multi-cat homes are automatically stressful."** | **False.** Fecal cortisol/glucocorticoid studies across 1, 2, and 3–4 cat homes show **no inherent stress increase from cat count alone**; resource layout and human handling drive welfare (Ramos et al., 2013; Finka & Foreman-Worsley, 2022). | Give the player intuitive **$N + 1$ home-design tools** (extra bowls, wall shelves, perches) that visibly turn cautious newcomers into relaxed housemates. |
| **"Just drop the new cat in the living room to work it out."** | **Harmful.** In surveys of 2,492 multi-cat homes, **73.3%** of tension started at introduction, and early fighting predicts conflict up to a year later (Levine et al., 2005; Elzerman et al., 2020). | Ship a warm, zero-violence **Day 1 → Week 2+ Introduction Arc** (carrier sniff → parallel feeding → cautious chase → ear-washing & cuddles). |
| **"4 realistic fur-shell cats will melt an office laptop."** | **Solvable via budget sharing.** Only 1 cat fills close-up screen area at once; sharing **16 / 10 / 8 / 8** shells across depth tiers keeps 4 cats in one room under **`< 6.5 ms` GPU on Intel Iris Xe** (`MED`). | Dynamic screen-coverage LOD + shared 64-joint rig + shared `cat_anatomy_mask.ktx2` keeps 4 cats smooth and cool on integrated graphics. |

---

## 1. Real Multi-Cat Ethology (Citation-Backed Science)

### 1.1 Facultative Sociality, Colony Structure & Scent-Group Identity

Unlike their solitary wildcat ancestor (*Felis lybica*), domestic cats evolved the capacity to form cohesive social groups during Neolithic commensal self-domestication around permanent, clumped food supplies (Bradshaw, 2016). In free-ranging colonies, the social core consists of cooperative, related females ("matriarchies"), yet indoor studies prove that **unrelated, neutered housemates also form genuine affiliative friendships as familiarity accumulates over weeks and months** (`HIGH` — Barry & Crowell-Davis, 1999; Curtis, Knowles, & Crowell-Davis, 2003).

The glue holding a multi-cat household together is **olfactory group identity ("colony odor")**:
1. **Territorial Anchoring (`F3` Facial Pheromone):** Cats rub their cheek and perioral glands on furniture corners, doorways, and scratching posts to mark safe core territory (`02` §5.3).
2. **Social Scent-Blending (`F4` Allorubbing & Saliva Transfer):** Cats belonging to the same social group greet one another by approaching with a **vertical tail-up (`?` hook)**, touching noses briefly, and rubbing cheeks, flanks, and intertwined tails together (**allorubbing**) while purring—sometimes for several minutes (Crowell-Davis et al., 2004). Combined with **allogrooming** (depositing saliva and mingling sebum around the head and neck), these rituals mix individual odors into a shared household **colony scent profile**.
3. **Why Strangers Trigger Immediate Caution:** Any cat lacking the household colony scent—including a newly adopted newcomer or even a resident cat returning from a clinic with unfamiliar odors—is initially recognized as an outsider until scent-swapping and calm co-presence weave their odor into the shared scent signature (Rodan et al., 2024).

### 1.2 The Three Real-World Relationship Tiers

The **2024 AAFP Intercat Tension Guidelines** (Rodan et al., 2024, *JFMS* 26(7)) and large-scale caregiver surveys (Elzerman et al., 2020, $n = 2,492$ 2–4 cat homes; Khoddami et al., 2024, $n = 6,529$ two-cat homes) classify every feline dyad along a clear three-band spectrum (`HIGH`):

| Relationship Tier | Ethological Signature | Real-World Prevalence & Evidence | Role in Our Simulation |
|---|---|---|---|
| **1. Affiliative Bond ("Preferred Associates")** | Mutual **nose-touching**, **allorubbing** with upright tails, symmetric **head/ear allogrooming**, **sleep-touching / intertwined huddling**, and reciprocal silent **social play**. | Physical contact observed at least daily in **~50%** of multi-cat homes; strongest positive correlation with household harmony is **sleep-touching** ($r_s = 0.39$) and **allogrooming** ($r_s = 0.38$, $p < 0.001$; Elzerman et al., 2020). | Unlocked naturally as `CatBond.warmth >= 0.65` and `familiarity >= 0.70` (or Day 1 for adopted littermates). Drives `CuddlePuddle`, `AlloGroom`, and `AlloRubGreet`. |
| **2. Peaceful Toleration & Time-Sharing** | Cats share the same room calmly with relaxed posture (`1–2 m` spacing), never hiss or block each other, and **time-share** prime sunbeams, perches, and armchairs in predictable shifts. | Classic indoor study of 14 house cats (Bernstein & Strack, 1996) demonstrated stable low-aggression coexistence via **spatial time-sharing**; explicitly endorsed as a healthy outcome by Rodan et al. (2024). | Healthy steady-state for independent breed pairings (e.g., British Shorthair + Russian Blue) when `warmth ∈ [0.35, 0.65)`: calm `ParallelEat`, shared `WatchWindowTogether`, polite sunbeam turns. |
| **3. Subtle / Silent Intercat Tension** | **No loud fights required!** Expressed via **fixed unblinking staring**, **passive blocking** of doorways/hallways/litter routes, **displacement self-grooming**, rushing meals, or quietly avoiding shared rooms. | Elzerman et al. (2020) found **87.7%** of homes observed at least occasional conflict signs—with **staring** most common (**44.9%** at least daily, vs. hissing at **18%**). Caregivers frequently miss passive blocking (Khoddami et al., 2024; Rodan et al., 2024). | **Soft, non-punishing diagnostic signal** when the player under-provisions `N + 1` resources or crowds two bowls side-by-side—never escalates into injury, screaming, or medical distress! |

### 1.3 Core Multi-Cat Ethogram: Affiliative, Play & Silent Resource Guarding

A major scientific breakthrough from 2023–2026 is that **surface actions alone are ambiguous without postural context**—giving our animation and AI teams crisp, evidence-backed visual grammar so a non-cat-owner can immediately read what two cats feel:

1. **Dual-Context Allogrooming (Van Belle et al., 2026; van den Bos, 1998):**
   - Cats predominantly lick another cat's **head, ears, and back of the neck**—regions the recipient cannot easily reach while autogrooming (van den Bos, 1998; Crowell-Davis et al., 2004).
   - While van den Bos (1998) famously noted that 35% of confined laboratory grooming bouts ended in brief agonism, a landmark video-based observational study by **Van Belle, Moons, Mills, Broeckx, Tuyttens, & Gajdoš-Kmecová (2026, *Applied Animal Behaviour Science* 301:107038)** resolved the paradox (`HIGH`): allogrooming serves **two visually separable functions**:
     - *Context A — True Affiliative Bonding:* Both cats show **postural synchrony** (both lying curled or huddled side-by-side), relaxed forward ears, slow-blinking eyes, prolonged contact, and either peaceful co-sleeping or gentle pre-play wrestling afterward.
     - *Context B — Tension / Appeasement:* **Asymmetric posture** (groomer leaning stiffly over a crouched recipient), ears rotated backward, and displacement lip-licking or head-shaking.
   - *Design payoff:* Our bonded `AlloGroom` animation strictly uses **Context A postural synchrony** (both cats relaxed on the same plane, gentle ear-wash rhythm, purring duet, soft reciprocal swap), making feline friendship unmistakably tender.
2. **Playful vs. Intermediate vs. Agonistic Close Contact (Gajdoš-Kmecová et al., 2023):**
   - Analyzing 105 multi-cat videos (210 cats, *Scientific Reports* 13:92), Gajdoš-Kmecová et al. (2023) established three statistical clusters (`HIGH`):
     - **Playful (40% cluster):** Reciprocal role-reversal (chaser becomes chased), inhibited paw-cuffing (claws sheathed), gentle wrestling, **near-zero vocalization**, and **frequent brief pauses** where both cats check the room calmly.
     - **Intermediate (28% cluster):** Prolonged bouts with longer pauses and mutual checking (boundary calibration—often misread by owners as either pure play or fighting).
     - **Agonistic (32% cluster):** Prolonged motionless standoffs, sustained staring, one-sided chasing, and vocalizations (growling, hissing, yowling).
   - *Design payoff:* Our `PlayChase` and gentle play-wrestle states embed **mandatory 1.2–2.0 s playful pauses**, **50/50 chaser-runner role swaps**, silent/soft chirp acoustics, and visible room-check glances—teaching players how real healthy cat play looks!
3. **Silent Resource Guarding (AAFP 2024; International Cat Care):**
   - Real indoor cats rarely stage Hollywood brawls over a food bowl; instead, a bolder cat simply **loafs quietly in a hallway choke point, doorway, or directly in front of the single food dish or litter box**, casting a calm, unblinking stare while the shyer housemate quietly turns away or performs a 3-second **displacement shoulder lick** to defuse tension (Rodan et al., 2024).
   - In our simulation, this gentle, silent visual tell is *far* more authentic—and far cozier—than angry screeching!

| Multi-Cat Behavior | Visual & Postural Cluster | Acoustic Signature | Bond / Resource Trigger |
|---|---|---|---|
| **Tail-Up Nose-Boop (`AlloRubGreet`)** | Vertical tail with soft `?` tip, relaxed whiskers, brief 0.8 s nose-touch → cheek-to-cheek & flank rub. | Soft rising `"brrrp?"` trill (amplified on Siamese/Orientals) + quiet purr. | Bonded pair reuniting after >15 min apart or waking in same room (`warmth >= 0.50`). |
| **Symmetric Head/Ear Wash (`AlloGroom`)** | Both cats lying symmetrically on same elevation; gentle rhythmic tongue strokes on crown/ears; recipient tilts head, eyes half-closed. | Quiet sandpaper `GroomLick` foley + synchronized soft dual purr. | High trust & warmth (`warmth >= 0.65`, `familiarity >= 0.60`); boosts warmth & blends colony scent. |
| **Sunbeam Cuddle Puddle (`CuddlePuddle`)** | 2–4 cats curled in concentric/intertwined arcs inside live sunbeam or duvet; paws/chins draped across flanks; synchronized breathing. | Layered warm chest-rumble purr fading into synchronized soft sleep exhale. | High warmth (`>= 0.72` pairwise avg) + shared warm anchor (`sunbeam_warmth > 0.35` or evening duvet). |
| **Reciprocal Play-Chase (`PlayChase`)** | Crouched stalk wiggle → rapid silent sprint across rug & cat-superhighway shelves → 1.5 s pause → **role swap**! Claws strictly sheathed. | Muffled rug paw-thumps, light wood leaps, rare excited chirp (zero growls/screams). | `play_chemistry >= 0.45`, crepuscular/awake energy, both cats consent. |
| **Synchronized Window Watch (`WatchWindowTogether`)** | 2–4 cats seated elbow-to-elbow on bay windowsill/sunroom ledge; heads & ears track the exact same outdoor bird or butterfly. | Contagious `"ekekek"` jaw-chatter (one `BirdChatterer` cat can trigger a curious housemate!). | Available even at **Toleration** tier (`warmth >= 0.30`); shared external stimulus builds calm familiarity! |
| **Polite Resource Queue / Silent Yield** *(Soft Bottleneck Tell)* | Bolder cat sits near single crowded bowl or narrow doorway; shyer cat pauses 1.5 m back, performs brief 2 s displacement shoulder-lick, waits turn or shifts rooms. | Complete silence (authentic "silent standoff" without hostility or panic). | Triggered gently when `N + 1` resource count or `>= 1.2 m` separation is unmet. |

### 1.4 The Multi-Cat Cozy Product Filter (Selective Authenticity)

Extending the core product filter from [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md) §6.3, every multi-cat mechanic preserves biological truth while eliminating real-life heartbreak and stress:

| Real-World Multi-Cat Reality | Real-Life Pain / Distress | Cozy Design Treatment |
|---|---|---|
| **Gradual newcomer caution & scent-blending** | Weeks of frantic hissing, door-scratching, or lifelong estrangement | **KEEP & SOFTEN:** Authentic 4-phase Day 1 → Week 2+ arc; max tension is a brief cautious ear-tilt, wide-eyed stare, or tiny soft puff-hiss—never lunging, biting, fur-flying, or blood. |
| **Resource competition & passive blocking** | Stress-induced cystitis (FIC), house-soiling outside litter box, weight loss | **KEEP AS GENTLE HOME-DESIGN CUE:** Zero illness, zero litter accidents, zero starvation. Under-provisioned setups simply show polite turn-taking and delay `CuddlePuddle` unlocks until you add extra bowls/perches. |
| **Allogrooming overstimulation** (van den Bos, 1998) | Sudden bite/scuffle mid-grooming | **SOFTEN TO CHARM:** If the recipient's `stimulation_load` rises during long ear-washing, she simply gives a soft claws-sheathed paw tap on her friend's forehead, hops half a meter away, and curls up peacefully. |
| **Incompatible breed temperaments** | Relinquishment/rehoming of a cat to a shelter | **GUARANTEED COZY FLOOR:** Even the most opposite pair (e.g., serene Russian Blue + hyper Bengal, or proud Turkish Van + sassy Calico) is guaranteed to progress smoothly to **Peaceful Toleration** or **Warm Friendship** once `N + 1` home spaces are provided. |
| **Food-bowl stealing & diet stress** | Expensive microchip feeders, chronic GI vomiting | **SIMPLIFY GRACEFULLY:** Cats politely prefer their own separated bowl; serving wet food into `N` bowls triggers simultaneous happy `ParallelEat` without bullying or diet crises. |

---

## 2. The Real-World `N + 1` Resource Rule as Non-Punishing Home-Design Gameplay

### 2.1 The AAFP/ISFM Five Pillars Adapted for Multi-Cat Homes

The **AAFP and ISFM Feline Environmental Needs Guidelines** (Ellis et al., 2013, *JFMS* 15:219–230) and the **2024 AAFP Intercat Tension Guidelines** (Rodan et al., 2024) establish **Five Pillars of a Healthy Multi-Cat Environment** (`HIGH`):
1. **Pillar 1 — Safe Places:** Elevated perches, enclosed hiding caves, and delivery boxes with clear sightlines so every cat can retreat voluntarily without feeling cornered.
2. **Pillar 2 — Multiple & Separated Key Resources (`N + 1` Rule):** Every essential resource should exist in at least **`N + 1`** spatially separated locations (where `N` = number of cats—or number of distinct social subgroups—in the home) so no cat must cross another cat's core territory to eat, drink, scratch, rest, or use a tidy tray.
3. **Pillar 3 — Play & Predatory Outlets:** Individual interactive wand play + solo toys so high-energy cats (Bengals, Abyssinians) burn predatory drive on feathers rather than ambushing sleepy housemates.
4. **Pillar 4 — Predictable Human Social Interaction:** Respecting each cat's unique preference (petting vs. play vs. quiet company) and avoiding "greeting bottlenecks" at one single floor spot.
5. **Pillar 5 — Respect for the Olfactory Environment:** Preserving familiar `F3`/`F4` cheek-rub zones, avoiding harsh abrupt scent resets, and facilitating calm scent exchange during introductions.

#### Concrete `N + 1` Resource Matrix (1 to 4 Cats)

| Resource Category *(Shop & House Sync: `12`, `13`, `17`)* | 1 Cat (`N=1`) | 2 Cats (`N=2`) | 3 Cats (`N=3`) | 4 Cats (`N=4`) | Spatial Separation & Geometry Rule (`cat-core` Evaluated) |
|---|---|---|---|---|---|
| **Food Bowls / Feeding Stations** | 1 *(2 ideal)* | **2–3** | **3–4** | **4–5** | Separated by **`>= 1.2 m`** horizontally, separated by a visual barrier, or placed at different heights/rooms (Ellis et al., 2013; Rodan et al., 2024). Side-by-side bowls within `0.8 m` count as **1 cluster**! |
| **Water Stations / Fountains** | 2 *(1 fountain + 1 bowl)* | **3** | **4** | **5** | Separated **`>= 1.2 m`** from food bowls AND from tidy trays; at least 1 recirculating fountain per 2 cats grants the hydration delight bonus (`02` §4.3). |
| **High Perches / Cat Superhighway** | 2 *(window + tree)* | **3** | **4** | **5** | Elevation **`y >= 0.80 m`** with **`>= 2` unobstructed exit paths** (floor + adjacent shelf/sofa) so no cat can trap a housemate on a single-exit dead-end tower! |
| **Scratching Posts / Horizontal Pads** | 2 | **3** | **4** | **5** | Placed near room thresholds, doorways, and primary nap zones (vertical sisal posts + horizontal corrugated scratchers for mixed breed preferences). |
| **Quiet Nap Zones / Hiding Caves** | 2 | **3** | **4** | **5** | Mix of open sunlit rugs, plush armchair/duvet spots, and semi-enclosed caves or unpacked **online delivery cardboard boxes** (`12`) across rooms. |
| **Tidy Litter Trays** *(Cozy-Abstracted)* | 2 *(1 acceptable in Starter Studio)* | **3** | **4** | **5** | Distributed across distinct corners/rooms with open sightlines and two exits (never tucked inside a narrow dead-end closet); zero odor/waste graphic chores (`02` §6.3). |

### 2.2 Spatial Separation & Anti-Bottleneck Geometry in `RoomManifest`

A crucial insight from feline veterinary behaviorists (Ellis et al., 2013; Rodan et al., 2024; Khoddami et al., 2024) is that **quantity without spatial separation fails**: three food bowls lined up shoulder-to-shoulder on one mat act as **one single contested feeding zone** because one assertive cat visually dominates the entire cluster.

When the player places or moves furniture in the studio or multi-room house (`13-house-architecture-rooms-and-furniture.md`), `cat-core` recomputes a tiny **effective cluster count** (on furniture edit only—**zero per-frame cost**):

1. **Cluster Merging Radius (`R_cluster = 1.20 m` in same room without visual blocker):** Any two resources of the same kind in the same room with horizontal distance `< 1.20 m` and unbroken line-of-sight collapse into `1.0` effective station (or `1.35` if separated by an opaque sofa/divider or `>= 0.75 m` height delta). Placing resources in different rooms (Kitchen + Living Room + Sunroom) always counts as fully independent (`+1.0` each).
2. **Exit-Degree Check (`exit_paths >= 2`):** Every elevated perch, cat tree deck, and tidy tray node on the navigation graph records its outgoing navigable edge count (`exit_degree: u8`). Perches connected to a wall-mounted **Cat Superhighway** shelf chain (`exit_degree >= 2`) earn a **`+0.15` safety multiplier**, eliminating dead-end hesitation even when an energetic Bengal sprints past!
3. **Doorway / Hallway Choke-Point Bypass:** Adding a wall shelf above a doorway between the Living Room and Kitchen (`13`) creates a second vertical thoroughfare—letting a shy cat glide calmly overhead while another cat naps in the doorway below.

### 2.3 Turning `N + 1` into Warm, Non-Punishing Feedback

To preserve the game's zero-guilt cozy philosophy, failing `N + 1` **never** triggers red warning bars, health penalties, angry popups, or ruined furniture. Instead, the house itself gently communicates through authentic feline body language and optional warm observations:

| Home-Design State | Ethological Comfort Score (`C_res ∈ [0, 1]`) | What the Player Actually *Sees* in the Room | Optional "Cat Whisper" Journal Insight (`19`) |
|---|---|---|---|
| **Tight Setup** *(e.g., 1 bowl & 1 perch for 2–3 cats)* | `0.45–0.65` | Cats stay healthy and calm, but take polite turns at the single bowl (`30 s` wait), time-share the one high window perch in shifts, and bond slightly slower (`0.70×` warmth rate). | *"Notice how Luna waits patiently until Mochi finishes eating? Cats feel much safer with their own bowl across the room—try picking up a second ceramic dish in the Pet Shop!"* |
| **Balanced `N` Setup** *(1 separated spot per cat)* | `0.75–0.88` | Smooth simultaneous **`ParallelEat`** across the room; zero queuing; full Day 1 → Week 2+ introduction progression; calm coexistence & regular play. | *"Everyone has their own dining corner now—no waiting in line, just peaceful synchronized dinner!"* |
| **Optimal `N + 1` Sanctuary** *(extra choices + vertical superhighway)* | `0.92–1.00` | Peak serenity (`1.35×` warmth gain, zero doorway hesitations); cats invent joyful vertical chase routes, curl into spontaneous **`CuddlePuddle`** sunbeam naps, and initiate frequent **`AlloGroom`** ear-washing! | *"Your home has extra perches, bowls, and quiet nooks—every cat feels total choice and control, which is why they're curling up together in the sunbeam!"* |

---

## 3. Realistic New-Cat Introduction Arc (Day 1 → Week 2+, Zero Harsh Fights)

### 3.1 Evidence Base for Gradual Multi-Sensory Introduction

Empirical surveys underline why introduction pacing is the single highest-leverage design moment in a multi-cat household:
- **Levine, Perry, Scarlett, & Houpt (2005, *Appl. Anim. Behav. Sci.* 90:325–336; $n = 128$ multi-cat homes):** Roughly half of owners dropped a newly adopted cat straight into the resident cat's room; **50%** experienced fighting at first meeting, and early biting/scratching significantly predicted ongoing fighting 2–12 months later (`HIGH`).
- **Elzerman et al. (2020; $n = 2,492$):** Among households reporting tension, **73.3%** observed it from the very first introduction (`HIGH`).
- **Hoff, Czycholl, Lund, Mills, Serpell, & Sandøe (2025, *Appl. Anim. Behav. Sci.* 293:106855):** Representative Danish survey demonstrating that for mature/adult cats (`5+` years), structured barriers, shared-room play, and additional resources are positively associated with affiliative outcomes, whereas younger cats often integrate faster (`HIGH`).
- **AAFP 2024 & International Cat Care (ISFM) Protocol:** Recommends progressive sensory desensitization in strict order: **Base Camp Separation → Scent Swapping (smell) → Visual Contact Across Barrier + Positive Reinforcement (sight) → Supervised Shared Activity (play/parallel treats) → Full Integration** (`HIGH`).

### 3.2 The 4-Phase Cozy Introduction Arc

In our game, adopting Cat #2, #3, or #4 from the sunlit Adoption Center (`19`) triggers a heartwarming, readable **4-Phase Introduction Arc**—compressed gently from real-world 2–6 week timelines into a rewarding **~10–14 real-world day arc** (modulated by breed chemistry and `N + 1` readiness, with zero harsh violence!):

```mermaid
stateDiagram-v2
    [*] --> BaseCampSniff : "Adopt new cat (Carrier arrives)"
    BaseCampSniff --> ParallelDistance : "Day 2 / familiarity >= 0.25 (Scent-swap + calm carrier sniffs)"
    ParallelDistance --> SharedPlay : "Days 4-7 / familiarity >= 0.50 (Calm ParallelEat + soft visual blinks)"
    SharedPlay --> BondedColony : "Week 2+ / familiarity >= 0.75 & warmth >= 0.65 (Reciprocal PlayChase + WindowWatch)"
    SharedPlay --> PeacefulToleration : "Week 2+ / familiarity >= 0.75 & warmth in [0.35, 0.65) (Independent breeds)"
    PeacefulToleration --> BondedColony : "Slow-burn warmth >= 0.65 (Shared sunbeams + N+1 comfort)"
```

| Intro Phase | Typical Real-Time Window *(Breed-Modulated)* | `CatBond` Gate | What Happens Live On-Screen (Zero Violence!) | Player Care Actions That Gently Accelerate Bonding |
|---|---|---|---|---|
| **Phase 0: Safe Base Camp & Carrier/Door Sniffing** (`BaseCampSniff`) | **Day 1** *(Hours 0–24)* | `familiarity: 0.00–0.25` | Newcomer arrives in a cozy woven/plastic carrier (or settles into the Bedroom/Sunroom base camp in the multi-room house). Resident cat pads over with curious forward whiskers, sniffs the carrier mesh or doorway crack (`CarrierDoorSniff`), occasionally gives a brief puzzled tail-flick or tiny gentle puff-hiss, then trots to her favorite high perch to observe safely. | Click the carrier latch gently when both cats look relaxed; brush/pet Cat A then Cat B (**automatic hand scent-swap!**); place a soft blanket from Cat A's nap spot near Cat B (sets `SCENT_SWAPPED_TODAY`, `+0.10 familiarity`). |
| **Phase 1: Scent Blending & Parallel Feeding** (`ParallelDistance`) | **Days 2–3** *(Days 2–5 for shy Russian Blue)* | `familiarity: 0.25–0.50` | Both cats explore the shared room at a respectful `>= 1.8 m` buffer. When you serve two separated bowls of warm wet food across the room (or opposite sides of a cozy doorway), they perform synchronized **`ParallelEat`**—glancing up softly between licks and pairing each other's scent with culinary bliss! Occasional quiet **mutual slow blinks** across the rug. | Serve fragrant warmed wet food (`10`) in **`>= N` separated bowls (`>= 1.2 m` apart)**; offer simultaneous Churu-style treat spoons; avoid crowding bowls together! |
| **Phase 2: Shared Territory & Cautious Play-Chase** (`SharedPlay`) | **Days 4–7 (Week 1)** | `familiarity: 0.50–0.75` | Tension melts into playful curiosity! They sit side-by-side at the window tracking passing sparrows (**`WatchWindowTogether`**), perform brief 0.8 s **nose-to-nose boops**, and initiate short, cautious **`PlayChase`** loops around the rug and cat tree—pausing every few seconds to check each other politely, claws strictly sheathed (Gajdoš-Kmecová et al., 2023). | Wave a feather wand (`15`) near *both* cats (or toss two crinkle springs so each chases without crowding); add a wall shelf/cat tree for 3D vertical chase joy! |
| **Phase 3A: Bonded Colony Harmony** (`BondedColony`) | **Week 2+** *(Days 10–14+)* | `familiarity >= 0.75` & `warmth >= 0.65` | Full colony scent fusion! Greeting each other on wake-up with upright `?` tails and **`AlloRubGreet`** cheek rubs; symmetric, relaxed head-and-ear **`AlloGroom`** washing sessions (Van Belle et al., 2026); and iconic **2-, 3-, or 4-cat sunlit `CuddlePuddle`** naps curled intertwined on the rug or bedroom duvet! | Enjoy Polaroid photo moments (`15`, `19`); keep `N + 1` resources refreshed; enjoy warm synchronized morning greetings at the kitchen counter! |
| **Phase 3B: Respectful Roommates** (`PeacefulToleration`) | **Week 2+** *(Naturally independent duos)* | `familiarity >= 0.75` & `warmth ∈ [0.35, 0.65)` | Calm, affectionate-at-a-distance coexistence: synchronized **`ParallelEat`**, shared **`WatchWindowTogether`**, polite sunbeam time-sharing (Bernstein & Strack, 1996), and rare, deeply earned ear-grooming moments (`warmth` can still climb gradually past `0.65` over Weeks 3–6!). | Respect each cat's individual style (e.g., quiet side-by-side desk company for British Shorthair while playing wand-chase with Bengal—AAFP Myth 6!). |

### 3.3 Littermates, Adding Cat #3 & #4, and Cozy Pacing Settings

1. **Bonded Littermate Adoption (`LITTERMATE` Flag):** Reflecting Curtis et al. (2003) and AAFP/ISFM (2013) evidence that siblings show significantly higher proximity and allogrooming from day one, the Adoption Center (`19`) occasionally highlights **bonded sibling pairs** (or lets players adopt two cats together as littermates). Littermates initialize at `familiarity = 0.85, warmth = 0.78, intro_stage = BondedColony`—unlocking immediate Day-1 cuddle puddles while preserving the multi-week arc for later unrelated additions!
2. **Triads & Quartets (Adding Cat #3 or #4):** When a 3rd or 4th cat joins an established bonded duo, each existing resident develops an **independent pairwise `CatBond`** with the newcomer (`C(3, 2) = 3` pairs; `C(4, 2) = 6` pairs). This produces remarkably lifelike social stories: e.g., your extroverted Siamese befriends the new Orange Tabby by Day 3 while your reserved Russian Blue watches suspiciously from the top bookshelf until Day 9, only to become the Tabby's favorite sunbeam pillow by Week 3!
3. **Player-Selectable Introduction Pacing (Respecting Both Realism & Sandbox Players):**
   - **Authentic Pace *(Default)*:** Full Day 1 → Week 2+ arc (~7–14 days depending on breed chemistry & `N + 1` layout; works seamlessly across offline wall-clock days!).
   - **Cozy Gentle Pace:** Accelerated `2.5×` familiarity gain (~3–5 days from carrier sniff to cuddle puddles) for players who check in briefly a few times a week.
   - **Instant Harmony *(Sandbox Toggle)*:** Starts new adoptions at `SharedPlay` (`familiarity = 0.60, warmth = 0.60`) so pure-decorating players can stage 4-cat photo scenes rapidly.

---

## 4. Pairwise Social Graph & Synchronized Interactions in Pure-Rust `cat-core`

All types below follow the exact workspace discipline verified in `crates/cat-core/src/types.rs` and `03` §5: **`#![forbid(unsafe_code)]`, zero `.unwrap()`, zero `as` casts, zero `HashMap`/`HashSet`, zero unchecked slice indexing, deterministic `Rng64`, and zero heap allocations per frame.**

### 4.1 Exact Compact Rust Data Structures (`96 Bytes` for the Entire 4-Cat Bond Matrix!)

For up to `MAX_HOUSEHOLD_CATS = 4` cats, an undirected symmetric social graph has exactly $\binom{4}{2} = 6$ unique dyadic edges: `(0,1), (0,2), (0,3), (1,2), (1,3), (2,3)`. Storing only the upper triangle in a flat `#[repr(C)]` array guarantees **perfect symmetry** (`bond(a, b) == bond(b, a)` by construction) and fits all 6 pairs in **96 bytes** (`< 100 bytes`, 1.5 L1 cache lines!):

```rust
/// Hard cap on simultaneous household cats (tuned for cozy clarity & < 6.5 ms Iris Xe GPU budget).
pub const MAX_HOUSEHOLD_CATS: usize = 4;
/// Exact number of unique unordered pairs for up to 4 cats: C(4, 2) = 6.
pub const MAX_SOCIAL_PAIRS: usize = 6;
/// Maximum concurrent joint behavioral sessions (e.g., two dyads or one 4-cat CuddlePuddle).
pub const MAX_JOINT_SESSIONS: usize = 2;

/// Type-safe household cat slot (0..=3), preventing out-of-bounds indexing without `as` casts.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum CatSlot {
    Slot0 = 0,
    Slot1 = 1,
    Slot2 = 2,
    Slot3 = 3,
}

impl CatSlot {
    /// Canonical bitmask (`1 << slot`) for O(1) multi-cat participation sets.
    #[must_use]
    pub const fn bit(self) -> u8 {
        match self {
            Self::Slot0 => 1 << 0,
            Self::Slot1 => 1 << 1,
            Self::Slot2 => 1 << 2,
            Self::Slot3 => 1 << 3,
        }
    }
}

/// Real-world gradual introduction stage for a specific cat-cat dyad.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum IntroStage {
    #[default]
    BaseCampSniff = 0,       // Day 1: carrier / doorway scent curiosity
    ParallelDistance = 1,    // Days 2-3: scent blended, calm distant ParallelEat
    SharedPlay = 2,          // Week 1: WindowWatch together & cautious reciprocal PlayChase
    PeacefulToleration = 3,  // Week 2+ independent equilibrium: calm time-sharing & parallel calm
    BondedColony = 4,        // Week 2+ bonded equilibrium: AlloRub, AlloGroom, CuddlePuddle
}

/// Compact bitflags for dyad history and daily anti-spam pacing.
pub mod bond_flags {
    pub const LITTERMATE: u8 = 1 << 0;
    pub const SCENT_SWAPPED_TODAY: u8 = 1 << 1;
    pub const PARALLEL_ATE_TODAY: u8 = 1 << 2;
    pub const ALLOGROOMED_TODAY: u8 = 1 << 3;
    pub const CUDDLED_TODAY: u8 = 1 << 4;
}

/// Pairwise relationship state between two household cats.
/// Exact memory layout: 3 * 4 B + 1 B + 1 B + 2 B = 16 bytes (zero padding).
#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CatBond {
    /// Accumulated cohabitation & scent-group recognition in [0.0, 1.0] (Curtis et al., 2003).
    pub familiarity: f32,
    /// Affiliative bond strength in [0.0, 1.0] (0.35..0.65 Toleration, >= 0.65 Bonded).
    pub warmth: f32,
    /// Reciprocal play compatibility in [0.0, 1.0] (activity alignment + breed synergy).
    pub play_chemistry: f32,
    /// Current introduction progression stage for this dyad.
    pub intro_stage: IntroStage,
    /// Bitmask using `bond_flags::*` constants.
    pub flags: u8,
    /// Shared-interaction cooldown in whole seconds (prevents back-to-back grooming spam).
    pub cooldown_secs: u16,
}

/// Symmetric pairwise social graph for up to 4 cats (6 pairs).
/// Exact size: 6 * 16 bytes = 96 bytes (< 100 bytes total!).
#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SocialGraph {
    pub pairs: [CatBond; MAX_SOCIAL_PAIRS],
}

impl SocialGraph {
    /// Maps any distinct pair of cat slots symmetrically to `0..6` (zero `as` casts).
    #[must_use]
    pub const fn pair_index(a: CatSlot, b: CatSlot) -> Option<usize> {
        match (a, b) {
            (CatSlot::Slot0, CatSlot::Slot1) | (CatSlot::Slot1, CatSlot::Slot0) => Some(0),
            (CatSlot::Slot0, CatSlot::Slot2) | (CatSlot::Slot2, CatSlot::Slot0) => Some(1),
            (CatSlot::Slot0, CatSlot::Slot3) | (CatSlot::Slot3, CatSlot::Slot0) => Some(2),
            (CatSlot::Slot1, CatSlot::Slot2) | (CatSlot::Slot2, CatSlot::Slot1) => Some(3),
            (CatSlot::Slot1, CatSlot::Slot3) | (CatSlot::Slot3, CatSlot::Slot1) => Some(4),
            (CatSlot::Slot2, CatSlot::Slot3) | (CatSlot::Slot3, CatSlot::Slot2) => Some(5),
            _ => None,
        }
    }

    /// Returns a shared reference to the symmetric bond between `a` and `b`.
    #[must_use]
    pub fn get(&self, a: CatSlot, b: CatSlot) -> Option<&CatBond> {
        let idx = Self::pair_index(a, b)?;
        self.pairs.get(idx)
    }

    /// Returns a mutable reference to the symmetric bond between `a` and `b`.
    #[must_use]
    pub fn get_mut(&mut self, a: CatSlot, b: CatSlot) -> Option<&mut CatBond> {
        let idx = Self::pair_index(a, b)?;
        self.pairs.get_mut(idx)
    }
}

/// Coordinated multi-cat behavioral states extending single-cat `IntentionKind`.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum JointBehaviorKind {
    None = 0,
    CarrierDoorSniff = 1,     // Day 1: cautious curiosity at carrier mesh / base-camp door
    ParallelEat = 2,          // Days 2+: calm synchronized eating across separated bowls
    WatchWindowTogether = 3,  // Days 4+: side-by-side bird/rain tracking + contagious chatter
    PlayChase = 4,            // Week 1+: reciprocal chase with pauses & role-swaps (claws in)
    AlloRubGreet = 5,         // Week 1+: upright `?` tail approach, nose-boop & F4 cheek rub
    AlloGroom = 6,            // Week 2+: symmetric relaxed head/ear washing (Van Belle 2026)
    CuddlePuddle = 7,         // Week 2+: 2-4 cats curled intertwined in sunbeam or duvet
}

/// Active coordinated session binding 2..=4 cats cleanly without deadlocks (32 bytes).
#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ActiveJointSession {
    pub kind: JointBehaviorKind,  // 1 B
    pub participant_mask: u8,     // 1 B (bitmask of CatSlot::bit() for 2..=4 cats)
    pub lead_slot: CatSlot,       // 1 B (initiator / groomer / current chaser)
    pub phase: u8,                // 1 B (0=Approach, 1=Active, 2=RoleSwap/Pause, 3=WindDown)
    pub room_id: u8,              // 1 B (0=Studio/Living, 1=Kitchen, 2=Bedroom, 3=Sunroom)
    pub anchor_id: u8,            // 1 B (RoomAnchorId wire ID)
    pub _pad: [u8; 2],            // 2 B explicit alignment
    pub focus_world_xz: [f32; 2], // 8 B (shared sunbeam centroid, window bird target, etc.)
    pub elapsed_secs: f32,        // 4 B
    pub target_duration_secs: f32,// 4 B
    pub phase_timer_secs: f32,    // 4 B (tracks PlayChase 1.5s pauses / AlloGroom swaps)
    pub sync_breath_rad: f32,     // 4 B (shared slow breathing/purr phase for CuddlePuddle)
}

/// Cached N+1 resource audit recomputed only when furniture/bowls change (24 bytes).
#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct HouseholdResourceAudit {
    pub cat_count: u8,
    pub effective_food_clusters: u8,    // Bowls separated >= 1.2 m or across rooms
    pub effective_water_clusters: u8,   // Fountains/bowls separated from food & trays
    pub effective_high_perches: u8,     // Perches y >= 0.80 m with exit_degree >= 2
    pub effective_scratch_zones: u8,
    pub effective_nap_zones: u8,
    pub effective_tidy_trays: u8,
    pub vertical_bypass_count: u8,      // Wall shelves bridging room doorways
    pub overall_comfort: f32,           // Normalized [0.45, 1.00] (never punishing < 0.45!)
    pub bottleneck_hint_mask: u32,      // Bitmask driving gentle optional Cat Whisper tips
    pub colony_scent_cohesion: f32,     // Mean familiarity across active pairs [0.0, 1.0]
    pub _reserved: u32,
}
```

**Exact Memory Footprint Verification (Compile-Time Assertable via `const { assert!(...) }`):**
- `SocialGraph`: **`96 bytes`** (strictly `< 100 bytes` for all 6 pairs of up to 4 cats!).
- `ActiveJointSession × 2`: **`64 bytes`**.
- `HouseholdResourceAudit`: **`24 bytes`**.
- **Entire Multi-Cat Social Engine State:** **`184 bytes` total**—serialized cleanly inside the binary `.cat` save (`postcard` + `BLAKE3`, `03` §4.4) with zero heap allocations!

### 4.2 Continuous Bond ODEs & Event-Driven Warmth Updates

Each pairwise `CatBond` evolves smoothly during both live play and 5-minute offline catch-up buckets (`step_offline_bucket`), grounded in Curtis et al. (2003) (cohabitation duration raises familiarity monotonically) and Rodan et al. (2024) (resource comfort modulates harmony):

1. **Passive Cohabitation Familiarity (`dt_hours`):**
   $$\Delta f_{\text{passive}} = 0.0085 \cdot C_{\text{res}} \cdot \mu_{\text{pace}} \cdot \mu_{\text{breed\_intro}} \cdot (1 - f) \cdot \Delta t_{\text{hr}}$$
   - With balanced `N + 1` resources ($C_{\text{res}} = 1.0$) and neutral breed pacing ($\mu_{\text{breed\_intro}} = 1.0$), passive cohabitation alone moves `familiarity` from `0.05 → 0.25` in ~28 h, `0.50` by ~3.5 days, and `0.75` by ~7–9 days; active player care (scent-swapping, parallel wet-food meals, shared wand play) accelerates this smoothly to **~2 days → ~5 days → ~10–12 days**!
2. **Event-Driven Bond Deltas (Bounded by Daily Flags & Cooldowns to Prevent Grind Exploits):**
   - **Player Scent-Swap (pet/brush Cat A → Cat B within 90 s, or swap blanket):** `familiarity += 0.08`, `warmth += 0.04` (once per day per pair).
   - **Calm `ParallelEat` (`distance >= 1.2 m`, warm wet food):** `familiarity += 0.05`, `warmth += 0.06` (strongest early counter-conditioning cue!).
   - **`WatchWindowTogether` (`>= 45 s`):** `familiarity += 0.03`, `warmth += 0.04` (works across all personalities, even shy breeds!).
   - **Reciprocal `PlayChase` (completed without overstimulation):** `warmth += 0.05`, `play_chemistry = lerp(play_chemistry, 0.95, 0.08)`.
   - **`AlloRubGreet` / `AlloGroom` / `CuddlePuddle`:** `warmth += 0.03..0.07`, reinforcing sticky long-term affinity (`warmth` never decays below `0.85 × peak_warmth` during offline absences—zero guilt!).
3. **Equilibrium Warmth Target (`w_eq`):**
   - Every pair has a soft breed-and-resource equilibrium target $w_{\text{eq}} = \text{clamp}(0.48 + 0.34 \cdot S_{\text{pair}} + 0.16 \cdot (C_{\text{res}} - 0.5) - 0.14 \cdot |\Delta E|, \; 0.42, \; 0.96)$, where $S_{\text{pair}}$ is mean cat-sociability and $|\Delta E|$ is the Extraversion/energy gap.
   - Note the cozy floor **`w_eq >= 0.42`**: even two aloof, mismatched cats naturally stabilize in **Peaceful Toleration** (`0.42–0.60`), and player-guided shared moments + full `N + 1` resources gently lift them over the `0.65` threshold into **Bonded Colony** warmth!

### 4.3 Joint Behavioral States & Deadlock-Free Arbitration (`Propose → Consent → Sync`)

Integrating multi-cat behaviors into `cat-core`'s existing 3-Tier Interrupt + IAUS Utility AI (`crates/cat-core/src/brain.rs`, `03` §2.4) uses a deterministic, single-pass **3-Step Arbitration Protocol** each simulation tick:

1. **Step 1 — Individual Utility Scoring (Per Cat `i ∈ 0..cat_count`):** Each cat scores its 13 individual `IntentionKind`s plus up to 5 eligible `JointBehaviorKind` proposals (filtered strictly by `IntroStage` gate, `cooldown_secs == 0`, same-room reachability, and available spatial slots).
2. **Step 2 — Deterministic Proposal & Autonomous Consent (Fixed Order `Slot0 → Slot3`):**
   - If Cat $A$ selects a `JointBehaviorKind` targeting Cat $B$ (or a shared anchor like `SunbeamRug`), Cat $B$ evaluates an **autonomous consent score** `U_consent(B, kind)`:
     - Checks Tier-0 safety (`B.overstim_stage < 3`, not currently eating/using tidy tray, not in `DeepRem` unless joining a gentle `CuddlePuddle`).
     - Checks drive compatibility (e.g., for `PlayChase`, `B.predatory_energy >= 0.30` and `B.sleep_pressure <= 0.72`; for `CuddlePuddle`, `B.sleep_pressure >= 0.35` or `sunbeam_warmth >= 0.45`).
     - If `U_consent < 0.45`, Cat $B$ **politely declines** (subtle 0.6 s ear-flick toward Cat $A$, zero hostility), sets a `90 s` pair proposal cooldown, and Cat $A$ smoothly falls back to her second-highest solo utility (e.g., chasing a solo spring toy or curling up beside the sunbeam).
   - *Deadlock guarantee:* Because slots are evaluated in strict ascending order `Slot0 → Slot3` and any cat already bound in `ActiveJointSession.participant_mask` skips new proposals, circular wait (`A` waiting on `B` while `B` waits on `A`) is mathematically impossible!
3. **Step 3 — Synchronized Spatial & Animation Choreography:**

| Joint State | Participants & Anchor | Spatial Geometry & Procedural Rig Alignment | Rhythmic Phases & Graceful Exit |
|---|---|---|---|
| **`AlloGroom`** | **2 cats** (`lead` = groomer, `partner` = recipient) at `SunbeamRug`, `Armchair`, `BedroomDuvet`, or wide `CatTreeDeck` | Both cats on identical floor/deck elevation (`|Δy| < 0.04 m` — enforces **Van Belle et al., 2026** symmetric bonding posture!). Groomer positioned at `0.28 m` offset facing recipient's cranial/ear-base bone; procedural gaze + tongue-lick IK targets `partner.head_top` / `ear_base_L/R`! | `Approach (2 s)` → `LickCycle (18–40 s)` → `35% chance ReciprocalSwap (15–25 s)` → transitions smoothly into **`CuddlePuddle`** (`60%`) or calm separate loaf. If recipient `stimulation_load > 0.72`, executes soft claws-sheathed forehead tap and hops `0.8 m` away cleanly. |
| **`CuddlePuddle`** | **2, 3, or 4 cats** inside `SunbeamRug`, `BedroomDuvet`, or wide `WindowBench` | Analytic **concentric curl-packing** around `focus_world_xz`: Cat 0 anchors centroid (`0.00 m`); Cat 1 nests in concave belly arc (`0.22 m`, rotated `145°` for classic yin-yang donut!); Cat 2 drapes dorsal-to-flank (`0.34 m`, `260°`); Cat 3 curls along warm outer rim (`0.42 m`, `45°`). Soft bone-capsule distance clamp (`>= 0.16 m` torso center separation) prevents fur-shell interpenetration! | `Approach & Circle-Knead (4 s)` → `Intertwined Curl` → **`sync_breath_rad`** gently entrains breathing cycles (`±15%` frequency pull so ribcages rise & fall in serene visual harmony!) → `30–90 min` nap until sunbeam drifts or mealtime wakes one cat gently. |
| **`PlayChase`** | **2 cats** *(optional 3rd joiner if `play_chemistry >= 0.60`)* across `RoomCenter`, rugs & Cat Superhighway shelves | Trail-pursuit spline: Chaser tracks Runner's historical position buffer (`0.35 s` lag, enforcing `>= 0.45 m` separation so meshes never clip). Uses `CatSuperhighway` jump-links for exhilarating table → sofa → wall-shelf arcs! | `CrouchStalk & Butt-Wiggle (2.5 s)` → `SprintBurst (4–7 s)` → **Mandatory Gajdoš-Kmecová `FriendlyPause (1.5 s)`** (ears forward, quick room glance) → **`50%` RoleSwap** (`lead_slot` flips!) → finishes after 3–5 bursts with synchronized `Drink` or `Groom` cooldown. |
| **`ParallelEat`** | **2–4 cats** across separated `FoodMat` / `KitchenCounter` bowls (`>= 1.2 m` apart, or `>= 1.8 m` during `ParallelDistance` intro) | Each cat claims the closest unoccupied bowl with outward-or-diagonal body yaw (`±35°` sightline comfort so neither cat stares head-on into another's bowl!). | `TrillApproach (2 s)` → `Sniff (1.2 s)` → `Synchronized LickWet / ChewDry (20–45 s)` with brief calm cross-room glances → individual `GroomFace`. Boosts `familiarity` & `warmth` every calm meal! |
| **`WatchWindowTogether`** | **2–4 cats** along `WindowPerch` / `SunroomLedge` (`>= 0.90 m` wide) | Linear shoulder-spacing along window sill (`0.26 m` lateral spacing if bonded, `0.42 m` if tolerating). All participants share the exact `focus_world_xz` outdoor bird/butterfly/leaf vector so **every pair of ears and eyes tracks in lockstep!** | `PerchHop` → `Synchronized Sit/Loaf Watch (2–12 min)`. If any cat with `BirdChatterer` emits `"ekekek"`, nearby housemates have a `45%` chance to turn an ear and join with a soft chirp (`+0.03 warmth`). |

### 4.4 Data-Driven Breed-Pairing Chemistry (Scaling Cleanly Across All 54 Breeds!)

Large-scale Finnish genomic/behavioral studies by **Salonen et al. (2019, *Sci. Rep.* 9:7949; $n = 5,726$)** and **Mikkola, Salonen, Hakanen, Sulkama, & Lohi (2021, *Animals* 11(7):1991; $n = 4,316$, 56 breeds)** provide direct empirical grounding for inter-cat sociability differences (`HIGH`):
- **Highest `sociability toward cats`:** **Oriental (Shorthair & Longhair)**, **Burmese**, and **Korat** (closely joined by **Siamese / Balinese** and **Tonkinese** in Asian-origin social clusters).
- **Highest `fearfulness / shyness toward strangers`:** **Russian Blue** and random-bred house cats (boldest: **Abyssinian**, **Burmese**, **Cornish Rex**, **Sphynx**).
- **Highest `activity / playfulness`:** **Bengal**, **Cornish Rex**, **Korat**, and **Abyssinian** (calmest: **British Shorthair**, **Persian / Exotic**, **Ragdoll**).
- **Lowest `sociability toward cats` / highest territoriality:** **Turkish Van** (and selectively assertive **Calico/Tortie** lines).

Rather than hand-authoring a brittle $54 \times 54 = 2,916$-cell compatibility table, `cat-core` adds **one single `f32` field (`cat_sociability: f32` in `[0.35, 0.95]`)** (or derives it from the 6 breed families in `14-complete-50-cat-breed-and-coat-encyclopedia.md` + `BreedBehaviorProfile`) and computes pairwise chemistry deterministically at adoption:

```rust
/// Derived chemistry seed for a newly paired duo (zero lookup table explosion across 54 breeds).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PairChemistrySeed {
    pub initial_familiarity: f32,
    pub initial_warmth: f32,
    pub play_chemistry: f32,
    pub intro_speed_mult: f32, // 0.60 (slow cautious burn) .. 1.65 (instant chatty buddies)
}

/// Computes ethologically grounded pairwise chemistry from two `BreedBehaviorProfile`s + `cat_sociability`.
#[must_use]
pub fn compute_pair_chemistry(
    a: &BreedBehaviorProfile,
    cat_soc_a: f32,
    b: &BreedBehaviorProfile,
    cat_soc_b: f32,
    same_family_vocal_bond: bool,
    is_littermate: bool,
) -> PairChemistrySeed {
    let mean_soc = 0.5 * (cat_soc_a + cat_soc_b);
    let mean_agr = 0.5 * (a.agreeableness + b.agreeableness);
    let max_neur = a.neuroticism.max(b.neuroticism);
    let energy_gap = (a.extraversion - b.extraversion).abs();
    let mean_energy = 0.5 * (a.extraversion + b.extraversion);
    let dom_clash = (a.dominance * b.dominance - 0.30).max(0.0);

    // Thermal cuddle bonus (e.g., Sphynx drawn to plush/longhair warmth!)
    let thermal_pull = ((a.thermal_sunbeam.max(b.thermal_sunbeam) - 1.25).max(0.0)) * 0.25;
    let vocal_synergy = if same_family_vocal_bond { 0.16 } else { 0.0 };

    // Play chemistry rewards matching energy (both energetic OR both gently playful) and low clash.
    let play_chemistry = (0.20 + 0.65 * mean_energy - 0.45 * energy_gap + 0.15 * mean_agr - 0.20 * dom_clash)
        .clamp(0.18, 0.96);

    // Introduction speed slows authentically when a shy breed (Russian Blue) meets an intense extrovert (Bengal).
    let intro_speed_mult = (0.68 + 0.72 * mean_soc + vocal_synergy - 0.45 * max_neur - 0.30 * energy_gap - 0.40 * dom_clash)
        .clamp(0.55, 1.65);

    if is_littermate {
        return PairChemistrySeed {
            initial_familiarity: 0.85,
            initial_warmth: (0.76 + thermal_pull).clamp(0.70, 0.94),
            play_chemistry: (play_chemistry + 0.12).clamp(0.25, 0.98),
            intro_speed_mult: 1.50,
        };
    }

    PairChemistrySeed {
        initial_familiarity: (0.04 + 0.08 * mean_soc + vocal_synergy).clamp(0.03, 0.22),
        initial_warmth: (0.14 + 0.18 * mean_soc + thermal_pull - 0.10 * dom_clash).clamp(0.10, 0.42),
        play_chemistry,
        intro_speed_mult,
    }
}
```

#### Baseline `cat_sociability` Across All 6 Breed Families (`14` Alignment)

| Breed Family (`14` Encyclopedia — 54 Total Types) | Empirical `cat_sociability` Range | Multi-Cat Behavioral Flavor |
|---|---|---|
| **Family 1 — Classic Domestic Shorthairs/Mediumhairs (12)** *(Orange Tabby, Brown Tabby, Tuxedo, Calico, Black, White, etc.)* | `0.58–0.78` *(Calico `0.52`, Orange `0.78`)* | Versatile, relatable housemates; Orange & Tuxedo make fast playful pals, while Calico sets crisp early boundaries before warming deeply. |
| **Family 2 — Plush, Round & Calm Breeds (8)** *(British Shorthair, Exotic, Persian, Chartreux, Scottish Straight, etc.)* | `0.55–0.70` | Low-drama zen roommates; prefer calm parallel lounging and polite sunbeam sharing over wild parkour chases. |
| **Family 3 — Vocal, Sleek & Athletic Orientals (10)** *(Siamese, Oriental Shorthair, Balinese, Burmese, Tonkinese, Korat, Abyssinian, Russian Blue, etc.)* | **`0.82–0.95`** *(Exception: **Russian Blue** `0.54` + high stranger shyness `0.72`)* | **#1 Most Cat-Social lineage** (Mikkola et al., 2021): Siamese/Oriental/Burmese crave feline company, pile into warm sleeping heaps quickly, and hold musical trill conversations! Russian Blue needs extra quiet days first. |
| **Family 4 — Wild-Spotted & High-Energy Explorers (7)** *(Bengal, Savannah, Ocicat, Egyptian Mau, Toyger, etc.)* | `0.56–0.74` | High-octane play athletes (`E = 0.85–0.94`); bond best via `PlayChase` and vertical superhighways; need active play outlets so they don't overwhelm calm breeds. |
| **Family 5 — Gentle Giants & Fluffy Semi-Longhairs (10)** *(Maine Coon, Ragdoll, Ragamuffin, Siberian, Norwegian Forest, Birman, Turkish Van, etc.)* | `0.68–0.84` *(Exception: **Turkish Van** `0.38`)* | Big-hearted, easygoing companions (Maine Coon & Ragdoll welcome newcomers warmly); **Turkish Van** is the textbook proud soloist who shines under optimal `N + 1` vertical design (Mikkola et al., 2021). |
| **Family 6 — Unique Silhouettes & Rare Textures (7)** *(Sphynx, Peterbald, Devon Rex, Cornish Rex, Japanese Bobtail, etc.)* | **`0.80–0.92`** | Ultra-social, affectionate heat-seekers! Sphynx & Rex breeds actively seek furry housemates as living heated blankets (`thermal_sunbeam = 1.70`)! |

#### Iconic Pairing Chemistry Showcase (Exact `compute_pair_chemistry` Outputs from `07` §4.2 Baselines)

| Pairing Example | `intro_speed_mult` | `play_chemistry` | Days to `BondedColony` *(w/ `N+1`)* | Player-Visible Emergent Story |
|---|---|---|---|---|
| **Siamese + Oriental Shorthair** | **`1.30×`** | `0.83` | **~4–5 days** | Instant chatty soulmates: musical back-and-forth trills by Day 2, intertwined sunbeam naps and enthusiastic ear-washing by Day 5! |
| **Sphynx + Maine Coon / Siberian** | **`1.14×`** | `0.76` | **~5–6 days** | Thermal-magnet comedy: bold hairless Sphynx shamelessly burrows under the gentle giant's fluffy tail every winter afternoon. |
| **Orange Tabby + Tuxedo** | **`1.09×`** | `0.75` | **~6–7 days** | Joyful comic duo: frantic shared audits of every delivered cardboard box (`12`) and hilarious dusk zoomie relays. |
| **British Shorthair + Ragdoll** | **`1.05×`** | `0.47` | **~7–9 days** | Peak serene office peace: minimal chases, effortless `ParallelEat`, marathon synchronized armchair/rug loafing at 15 FPS idle! |
| **Russian Blue + Bengal** | **`0.64×`** *(Slow burn!)* | `0.58` | **~12–16 days** | Authentic introvert-meets-extrovert arc: Russian Blue observes from the highest shelf Days 1–6 while Bengal sprints; adding wall shelves + feather-wand play unlocks a deeply rewarding Week 2–3 friendship! |
| **Turkish Van + Calico** | **`0.66×`** *(Respectful!)* | `0.57` | **~10 days → `PeacefulToleration`** *(Week 4+ Bond)* | Showcases the **`N + 1` Rule**: starts with dignified room-splitting and polite sunbeam time-sharing; upgrading to separated bowls & twin tall perches earns rare, unforgettable Week 4 head-bunts! |

### 4.5 Multi-Cat 30-Day Headless Monte Carlo Soak Assertions

Extend `cat-core`'s automated CI soak suite (`03` §5.3) with `cargo test --release --test soak_multicat_30d` running **100 seeds × 4 household compositions** (2-cat Siamese+Oriental, 2-cat Russian Blue+Bengal, 3-cat mixed, 4-cat quartet with tight vs. `N + 1` layouts; completing in **`< 2.5 seconds`**):

1. **Zero Deadlocks & Zero Simultaneous Slot Collisions:** Across 864,000 5-minute macro-ticks and 48h fine `0.1 s` live ticks, zero overlapping torso positions `< 0.16 m`, zero stuck `ActiveJointSession` timers exceeding `target_duration_secs + 5.0 s`, zero `NaN`/`Inf`.
2. **Authentic Introduction Progression:** `Siamese + Oriental` reaches `BondedColony` in `3–7 days` (`>= 95%` of seeds); `Russian Blue + Bengal` takes strictly longer (`>= 1.8×` median days) yet converges smoothly to `>= PeacefulToleration` with `N + 1` resources (`100%` of seeds).
3. **`N + 1` Measurable Behavioral Lift:** 4-cat households meeting `N + 1` produce **`>= 2.0×` more `CuddlePuddle`/`AlloGroom` events** and **`<= 15%` polite-queue events** compared to cramped 1-bowl/1-perch layouts—while cramped layouts still maintain zero illness/starvation (`hunger <= 0.72`, `warmth >= 0.30`).
4. **Bit-Exact Determinism & Compact Save:** `size_of::<SocialGraph>() == 96`, bit-identical `BLAKE3` save roundtrips across 10 mid-session checkpoints with active `CuddlePuddle` and `PlayChase` states.

---

## 5. Office-PC Performance Budget for 2–4 Realistic Cats Simultaneously

The non-negotiable engineering bar across [`04-windows-rust-engine-and-graphics.md`](./04-windows-rust-engine-and-graphics.md) and [`13-house-architecture-rooms-and-furniture.md`](./13-house-architecture-rooms-and-furniture.md) is **effortless 60 FPS on a normal Windows office laptop (Intel Iris Xe 96 EU, no dedicated GPU, `< 250 MB` VRAM, `< 6.5 ms` total GPU frame time)** even when **3–4 realistic fur-shell cats share the exact same sunlit room**.

### 5.1 Dynamic Fur-Shell LOD Budget Sharing (Calibrated Intel Iris Xe Math)

From `04` §2.2, our calibrated single-cat **Eco / Laptop iGPU** baseline on **Intel Iris Xe (96 EU)** at **1080p @ 85% render scale (`1632 × 918 = 1.498M px`, 2× MSAA A2C)** is:
- **Room view (1 cat, ~25% viewport = `375k px`, 12 shells):** `2.2 ms` cat (`~1.58 ms` shells + `~0.62 ms` skinning/base/eyes/cards) + `1.9 ms` room/shadows/post = **`4.1 ms` total**.
- **Close-up petting (1 cat, ~45% viewport = `674k px`, 16 shells):** `3.8 ms` cat (`~3.45 ms` shells + `~0.35 ms` base/eyes) + `1.9 ms` room = **`5.7 ms` total** (implying **`~0.32 ms` per 1.0M raw shell fragments** at 2× MSAA A2C with 3 compressed BC7/BC5/BC4 lookups + dual-lobe Marschner shading!).

#### Why 4 Cats Fit Under `< 6.5 ms` Without Looking Blurry

Rendering 4 cats at 16 shells each blindly wastes GPU bandwidth on tiny distant silhouettes. Instead, Godot 4.8's `MultiCatLodGovernor` (driven by exact camera distance + projected screen bounding-box area `screen_cov_i` each frame) assigns each visible cat a **discrete shell tier** and **body mesh LOD** under a hard **Global Shell-Fragment Budget (`<= 10.5M` raw shell-frags/frame on Eco Iris Xe)**:

| LOD Tier | Camera Distance / Role | Body Mesh (`Cat_BodyFur`) | Fur Shells *(Eco Iris Xe)* | Fur Shells *(Balanced 780M)* | Fur Shells *(Ultra RTX 4060/5060)* | Facial Morphs & Skinning Rate |
|---|---|---|---|---|---|---|
| **LOD 0 — Focal Hero** | `< 1.5 m` *(petted / inspected / clicked cat; max 1 cat)* | `14,000 tris` | **16 shells** + cards | **24 shells** + cards | **32 shells** *(or 90k Tier-2 strands)* | Full 14 facial morphs, **60 Hz** skinning |
| **LOD 1 — Midground Active** | `1.5–2.6 m` *(room-view cat or front cuddle-puddle cat)* | `9,500 tris` | **10–12 shells** + cards | **16 shells** + cards | **24 shells** | Full 14 morphs, **60 Hz** awake / **20 Hz** curled |
| **LOD 2 — Background / Distant** | `2.6–4.5 m` *(napping across room / high cat-tree perch)* | `5,200 tris` | **8 shells** *(6 if curled asleep)* | **10–12 shells** | **16 shells** | Blink + ear morphs only; **15–20 Hz** cached breathing skin |
| **LOD 3 — Off-Screen / Other Room** | In another room (`13` multi-room home) or frustum-culled | **Not drawn** | **0 shells (0.00 ms GPU)** | **0 shells** | **0 shells** | **0 Hz** GPU; pure-Rust `cat-core` **1 Hz** logic (`< 0.008 ms` CPU) |

#### Exact Worst-Case Frame-Time Proofs on Intel Iris Xe (96 EU, 1080p 85% Scale, 2× MSAA A2C) (`MED`)

| Multi-Cat Scene Scenario | Visible Cats & Shell Assignment | Projected Coverage & Effective Shell-Frags | Total Cat GPU Cost *(Shells + Base/Skin/Eyes)* | Room + Multi-Cat Shadows + Contact AO + Post | **Total Frame GPU Time** | **Headroom vs. `< 6.5 ms` Target** |
|---|---|---|---|---|---|---|
| **1. Focal Petting + 3 Cats in Same Sunlit Room** *(Worst-Case Active)* | Cat 0: **16 shells** (focal `30%` VP)<br>Cat 1: **10 shells** (mid `8%` VP)<br>Cat 2: **8 shells** (bg nap `5%` VP)<br>Cat 3: **8 shells** (perch nap `4%` VP) | Cat 0: `450k × 16 = 7.20M`<br>Cat 1: `120k × 10 = 1.20M`<br>Cat 2: `75k × 8 = 0.60M`<br>Cat 3: `60k × 8 = 0.48M`<br>**Sum: `9.48M` frags** | `2.52 + 0.56 + 0.33 + 0.29`<br>= **`3.70 ms`** | `1.90 ms` base room + `0.28 ms` (3 extra LOD1 depth-only shadow casters @ `1024²`) + `0.06 ms` contact AO<br>= **`2.24 ms`** | **`5.94 ms`** | **PASS** (`-0.56 ms` under `6.5 ms`; **2.8×** 60 FPS margin!) |
| **2. 4-Cat Sunbeam "Cuddle Puddle"** *(All 4 Framed Together @ ~1.9 m)* | Cat 0–1 (front): **12 / 12 shells** (`13% / 12%` VP)<br>Cat 2–3 (rear, **25–30% Hi-Z occluded**): **10 / 8 shells** (`9% / 8%` VP) | Front: `2.34M + 2.16M`<br>Rear (post-Hi-Z): `1.01M + 0.67M`<br>**Sum: `6.18M` eff. frags** | `0.95 + 0.89 + 0.48 + 0.36`<br>= **`2.68 ms`** | `2.24 ms` *(drops to `1.88 ms` when shadows throttle to 1 Hz while curled asleep!)* | **`4.92 ms`** *(Active)* → **`4.56 ms`** *(Sleep 15 FPS)* | **PASS** (`-1.58 ms` under `6.5 ms`; `< 5%` iGPU at 15 FPS!) |
| **3. 3-Cat `PlayChase` + Window Watch** *(Lively Room View)* | Cat 0–1 (chasing): **10 / 10 shells** (`11% / 10%` VP)<br>Cat 2 (window): **8 shells** (`7%` VP) | `1.65M + 1.50M + 0.84M`<br>**Sum: `3.99M` frags** | `0.73 + 0.68 + 0.41`<br>= **`1.82 ms`** | `2.14 ms` *(60 Hz dynamic shadows for 2 runners)* | **`3.96 ms`** | **PASS** (`-2.54 ms` under `6.5 ms`; ultra-smooth 60 FPS!) |
| **4. 4-Cat Multi-Room House** *(2 Visible + 2 in Kitchen/Sunroom)* | Cat 0–1: **12 / 10 shells** (`16% / 10%` VP)<br>Cat 2–3: **0 shells** (off-screen rooms) | `2.88M + 1.50M`<br>**Sum: `4.38M` frags** | `1.12 + 0.68`<br>= **`1.80 ms`** | `2.04 ms` *(only active room rendered per `13`)* | **`3.84 ms`** | **PASS** (`-2.66 ms` under `6.5 ms`!) |

> **Key Architectural Safeguard — Automatic Smooth Shell Hysteresis:** If a player orbits the camera tightly around all 4 cats simultaneously so raw projected coverage exceeds `10.5M` shell-frags on Eco iGPU, the `MultiCatLodGovernor` smoothly scales background cats down by 2 shells (`10 → 8 → 6`, with a `0.4 s` hysteresis debounce so shells never flicker!) to hold total GPU frame time rigidly **`<= 6.2 ms`**. Notice also that **Sphynx / Rex breeds (`0` or `4` shells)** actively *save* ~0.4–1.8 ms whenever present in a 4-cat quartet!

### 5.2 Hardware Preset Scaling Across Windows GPUs (1 to 4 Cats in Same Sunlit Room)

| Windows GPU Tier & Preset | 1 Cat *(Room / Close-Up)* | 2 Cats *(Focal + Bg)* | 3 Cats *(Focal + 2 Bg)* | **4 Cats *(Focal + 3 Bg, Same Room)*** | Headroom @ 60 FPS (`16.67 ms`) |
|---|---|---|---|---|---|
| **Intel Iris Xe (96 EU)** — *Eco / Office Laptop* (`1080p 85%`, `2× MSAA`) | `4.1 / 5.7 ms` | `4.8 / 5.4 ms` | `5.3 / 5.7 ms` | **`5.94 ms`** *(16 / 10 / 8 / 8 shells)* | **2.8× margin** (`< 6.5 ms` met!) |
| **AMD Radeon 780M / Intel Arc 140V** — *Balanced* (`1080p native`, `4× MSAA`) | `4.0 / 5.5 ms` | `4.6 / 5.2 ms` | `5.1 / 5.5 ms` | **`5.80 ms`** *(24 / 14 / 10 / 10 shells)* | **2.9× margin** |
| **NVIDIA RTX 4060 / 5060** — *High* (`1440p native`, `4× MSAA`, compute-skinned) | `2.2 / 2.9 ms` | `2.6 / 3.1 ms` | `2.9 / 3.3 ms` | **`3.45 ms`** *(32 / 20 / 16 / 16 shells)* | **4.8× margin** |
| **NVIDIA RTX 4060 / 5060** — *Ultra Groom Ph. 3* (Tier-2 Strands on Focal + Tier-1 Shells on Bg) | `3.4 / 4.2 ms` | `3.9 / 4.6 ms` | `4.3 / 5.0 ms` | **`5.35 ms`** *(90k strands on Focal + 20/16/16 shells on Bg)* | **3.1× margin** |

*(Critical Ultra-Groom Insight: Running 90k Tier-2 compute strands on all 4 cats simultaneously would burn `4 × 14 MB = 56 MB` SSBOs and `~6.5 ms` on RTX 4060; running **Tier-2 compute strands on the 1 focal close-up cat + 16–20 Tier-1 shells on background cats** preserves identical visual magic at half the GPU and VRAM cost!)*

### 5.3 Five Zero-Waste Multi-Cat Optimizations (VRAM, RAM, CPU & Audio)

1. **Near-Zero Incremental VRAM (`+2.2 to +2.8 MB` per Additional Cat):**
   - All 4 cats share **one single GPU texture set** (`cat_anatomy_mask.ktx2` 1.33 MB, comb/length/eye/noise maps ~11 MB, room CC0 material atlas from `17`) and **one single PSO / shader pipeline**.
   - Each extra cat allocates only:
     - Pre-skinned vertex SSBO (`672 KB` for LOD 0 focal cat, `456 KB` for LOD 1, `250 KB` for LOD 2 background cats).
     - Skeleton bone palette + breed morph weights + 16-stroke petting ring buffer (`~16 KB` UBO).
     - Optional Tier-C longhair card mesh buffer if a Maine Coon / Ragdoll is present (`~1.2 MB`, shared if two longhairs exist!).
   - **Total 4-Cat Eco Laptop VRAM:** `158 MB` (1-cat baseline from `04` §2.2) + `~8.5 MB` (3 extra cats + morph buffers) + `~18 MB` (expanded CC0 prop/house atlas from `17`) = **`~185 MB` total VRAM** — staying **`65 MB` below the `< 250 MB` office-laptop VRAM ceiling**!
2. **Front-to-Back Cuddle-Puddle Draw Ordering (`Hi-Z` Free Culling):**
   - Because our fur shell shader uses `render_mode depth_draw_opaque, cull_back` (`04` §2.2), sorting visible cats **front-to-back by camera distance** writes the closest cat's opaque base + dense inner shells to hardware `Hi-Z` first—automatically early-Z rejecting **20–35%** of overlapping rear-cat fur shell pixels during intertwined `CuddlePuddle` and `AlloGroom` poses!
3. **Depth-Only Silhouette Shadows (Zero Fur Shells in Shadow Pass):**
   - Cats cast sunbeam shadows using their **LOD 2 opaque base mesh (~5,200 tris, 0 fur shells)** into the single shared `1024²` (Eco) or `2048²` (Balanced) directional shadow map. Three extra cats add only `15.6k` depth-only triangles (`~0.28 ms` on Iris Xe when moving, **`0.00 ms`** on 59 of 60 frames when throttled to 1 Hz during naps!).
4. **Pure-Rust `cat-core` CPU Scaling (`~0.21 ms` for 4 Cats at 60 Hz):**
   - Per-cat physiology ODEs + IAUS Utility AI + 3-bone analytical digitigrade IK + critically-damped tail/ear springs: `~45 µs` (`0.045 ms`).
   - 4 cats (`180 µs`) + 6-pair `SocialGraph` tick (`8 µs`) + `Propose → Consent → Sync` arbitration (`12 µs`) + pairwise soft collision-avoidance steering (`10 µs`) = **`~210 µs` (`0.21 ms`) per frame** (~1.26% of a 16.67 ms CPU budget on an office laptop Core i5/Ryzen 5, with zero GC pauses and zero heap allocations!).
   - 24-hour offline catch-up (`288` 5-minute macro-ticks × 4 cats + 6 pairs): **`< 0.65 ms`** on app restore.
5. **Adaptive Power Governor & Multi-Cat Spatial Purr Mixing:**
   - **Multi-Cat FPS Governor Extension (`04` §4.2):** Drops to **30 FPS** when no user input `> 10 s` and cats are calmly walking/grooming; drops to **15 FPS (`< 4.5%` Iris Xe GPU, ~1.1–1.5 W)** once **all visible cats** are loafed/sleeping (e.g., an entire 4-cat afternoon cuddle puddle!); drops to **0 FPS (`0.0%` GPU, Windows EcoQoS)** when minimized or occluded.
   - **Anti-Muddy Multi-Cat Purr Bus (`04` §3.2):** Summing 4 independent 26 Hz purr oscillators phase-collides and rattles thin laptop speakers. Instead, cap simultaneous **Rust DSP Purr oscillators** at **2 nearest/focal streams** (detuned naturally by each cat's unique `purr_fundamental_hz ∈ [24.5, 30.5]` Hz, e.g., `26.0 Hz` + `27.8 Hz` creating a cozy stereo chest-warmth shimmer during a `CuddlePuddle`, summed through a single shared 35 Hz HPF + gentle soft-knee bus limiter). Foley & vocal one-shots share the `MAX_AUDIO_ONESHOTS = 8` priority queue (`TrillGreet` / `BirdChatter` > `WaterLap` / `KibbleCrunch` > distant `PawStep`).

---

## 6. Cross-Dossier Integration Handoffs

1. **Core Simulation (`03`, `crates/cat-core`):** Add `crates/cat-core/src/social.rs` exporting `CatSlot`, `IntroStage`, `CatBond` (`16 B`), `SocialGraph` (`96 B`), `JointBehaviorKind`, `ActiveJointSession` (`32 B`), `HouseholdResourceAudit` (`24 B`), and `compute_pair_chemistry()`, integrated directly with `BrainState` and `step_offline_bucket`.
2. **Breed Catalog & Visuals (`07`, `08`, `14`):** Attach one normalized `cat_sociability: f32` value per breed preset (54 types across 6 families) derived from Mikkola et al. (2021) & Salonen et al. (2019); reuse the single shared 64-joint rig + `cat_anatomy_mask.ktx2` so 4 simultaneous breeds add `< 9 MB` VRAM.
3. **House Architecture & `N + 1` Economy (`12`, `13`, `17`):** Furniture placement in the Studio and 4-room House (`Living Room`, `Kitchen`, `Bedroom`, `Sunroom/Catio`) updates `HouseholdResourceAudit` automatically; the Online Pet Shop (`12`) tags multi-cat essentials (twin ceramic bowls, fountains, wall-mounted Cat Superhighway shelves, twin-deck cat trees) with clear plain-English comfort notes, and unpacked cardboard delivery boxes automatically count as bonus temporary hiding/nap zones!
4. **Daily Activities & Onboarding (`15`, `19`):** Adopting Cat #2–#4 through the sunlit Adoption Center (`19`) offers optional **bonded littermate** pairs, triggers the Day-1 carrier homecoming moment, and unlocks warm **Cat Whisper** journal insights (*"They're washing each other's ears symmetrically—that means they share one colony scent now!"*, *"Your Russian Blue took a week to trust your Bengal, and now they're watching sparrows side-by-side!"*).

---

## 7. Verified Scientific & Veterinary References

- **Barry, K. J., & Crowell-Davis, S. L. (1999).** Gender differences in the social behavior of the neutered indoor-only domestic cat. *Applied Animal Behaviour Science*, 64(3), 193–211.
- **Bernstein, P. L., & Strack, M. (1996).** A game of cat and house: Spatial patterns and behavior of 14 domestic cats (*Felis catus*) in the home. *Anthrozoös*, 9(1), 25–39.
- **Bradshaw, J. W. S. (2016).** Sociality in cats: A comparative review. *Journal of Veterinary Behavior*, 11, 113–124. DOI: `10.1016/j.jveb.2015.09.004`.
- **Croney, C., Udell, M., Delgado, M., Ekenstedt, K., & Shoveller, A. K. (2023).** CATastrophic Myths Part 1: Common misconceptions about the social behavior of domestic cats and implications for their health, welfare, and management. *The Veterinary Journal* (PMC10841747).
- **Crowell-Davis, S. L., Curtis, T. M., & Knowles, R. J. (2004).** Social organization in the cat: A modern understanding. *Journal of Feline Medicine and Surgery*, 6(1), 19–28. DOI: `10.1016/j.jfms.2003.09.013` (PMC10822437).
- **Curtis, T. M., Knowles, R. J., & Crowell-Davis, S. L. (2003).** Influence of familiarity and relatedness on proximity and allogrooming in domestic cats (*Felis catus*). *American Journal of Veterinary Research*, 64(9), 1151–1154. DOI: `10.2460/ajvr.2003.64.1151`.
- **Ellis, S. L. H., Rodan, I., Carney, H. C., Heath, S., Rochlitz, I., Shearburn, L. D., Sundahl, E., & Westropp, J. L. (2013).** AAFP and ISFM Feline Environmental Needs Guidelines. *Journal of Feline Medicine and Surgery*, 15(3), 219–230. DOI: `10.1177/1098612X13477537` (PMC11383066).
- **Elzerman, A. L., DePorter, T. L., Beck, A., & Collin, J.-F. (2020).** Conflict and affiliative behavior frequency between cats in multi-cat households: A survey-based study. *Journal of Feline Medicine and Surgery*, 22(8), 705–717 (PMC7383420; $n = 2,492$ households).
- **Finka, L. R., & Foreman-Worsley, R. (2022).** Are multi-cat homes more stressful? A critical review of the evidence associated with cat group size and wellbeing. *Journal of Feline Medicine and Surgery*, 24(2), 65–76. DOI: `10.1177/1098612X211013741` (PMC8807997).
- **Gajdoš-Kmecová, N., Peťková, B., Kottferová, J., Halls, V., Haddon, C., de Assis, L. S., & Mills, D. S. (2023).** An ethological analysis of close-contact inter-cat interactions determining if cats are playing, fighting, or something in between. *Scientific Reports*, 13(1), 92. DOI: `10.1038/s41598-022-26121-1` (PMC9879969).
- **Hoff, A., Czycholl, I., Lund, T. B., Mills, D., Serpell, J., & Sandøe, P. (2025).** Introducing new cats to multi-cat households: Results of a representative survey of Danish cat owners. *Applied Animal Behaviour Science*, 293, 106855. DOI: `10.1016/j.applanim.2025.106855`.
- **Khoddami, S., Kiser, M. C., & Moody, C. M. (2024).** US and Canadian cat caregiver's ratings of cat-cat interactions: A video-based survey. *Animal Welfare*, 33. DOI: `10.1017/awf.2024.58` (PMC11704566; $n = 6,529$ two-cat households).
- **Levine, E., Perry, P., Scarlett, J., & Houpt, K. A. (2005).** Intercat aggression in households following the introduction of a new cat. *Applied Animal Behaviour Science*, 90(3–4), 325–336. DOI: `10.1016/j.applanim.2004.07.006`.
- **Litchfield, C. A., Quinton, G., Tindle, H., Chiera, B., Kikillus, K. H., & Roetman, P. (2017).** The 'Feline Five': An exploration of personality in pet cats (*Felis catus*). *PLOS ONE*, 12(8), e0183455 ($n = 2,802$).
- **Mikkola, S., Salonen, M., Hakanen, E., Sulkama, S., & Lohi, H. (2021).** Reliability and validity of seven feline behavior and personality traits. *Animals*, 11(7), 1991 (PMC8300181; $n = 4,316$, 56 breeds).
- **Ramos, D., Reche-Junior, A., Fragoso, P. L., Palme, R., Yanasse, N. K., Gouvêa, V. R., Beck, A., & Mills, D. S. (2013).** Are cats (*Felis catus*) from multi-cat households more stressed? Evidence from assessment of fecal glucocorticoid metabolite analysis. *Physiology & Behavior*, 122, 72–75. DOI: `10.1016/j.physbeh.2013.08.028`.
- **Rodan, I., Ramos, D., Carney, H., DePorter, T., Horwitz, D. F., Mills, D., & Vitale, K. (2024).** 2024 AAFP Intercat Tension Guidelines: Recognition, Prevention and Management. *Journal of Feline Medicine and Surgery*, 26(7), 1098612X241263465 (pp. 1–30). DOI: `10.1177/1098612X241263465` (PMC11292941).
- **Salonen, M., Vapalahti, K., Tiira, K., Mäki-Tanila, A., & Lohi, H. (2019).** Breed differences of heritable behaviour traits in cats. *Scientific Reports*, 9, 7949. DOI: `10.1038/s41598-019-44324-x` ($n = 5,726$).
- **Van Belle, M. J. R., Moons, C. P. H., Mills, D. S., Broeckx, B. J. G., Tuyttens, F. A. M., & Gajdoš-Kmecová, N. (2026).** Unravelling feline social dynamics – A video-based observational study on allogrooming in domestic cats. *Applied Animal Behaviour Science*, 301, 107038. DOI: `10.1016/j.applanim.2026.107038`.
- **van den Bos, R. (1998).** The function of allogrooming in domestic cats (*Felis silvestris catus*): A study in a group of cats living in confinement. *Journal of Ethology*, 16, 1–13.
