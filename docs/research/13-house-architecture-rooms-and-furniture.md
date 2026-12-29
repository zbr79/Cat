# Cozy Cat Home Architecture, Feline Catification Gameplay, Interactive Decorating & Multi-Room Streaming

> **Plain-English Bottom Line:** A realistic cat needs a home that feels genuinely *lived in* — not a sterile showroom and not a flat 2D backdrop. We start players in a **warm, sunlit Japandi Studio Apartment (V1)** with drifting real-time sunbeams, hardwood planks, a cozy reading nook, kitchenette feeding counter, and five atmospheric exterior weather moods (bright sun, soft rain on window glass, snow, golden sunset, starry night). As players settle in and upgrade, the home expands smoothly into a **full 4-Room House (V2)**: **Living Room**, **Kitchen & Pantry**, **Cozy Bedroom**, and **Enclosed Sunroom / "Catio" Balcony**.
>
> Crucially, decorating is not mere cosmetics: real veterinary science (**AAFP/ISFM Five Pillars**, **Jackson Galaxy Catification**, and peer-reviewed feline welfare studies) drives `cat-core` directly. Adding a high **Cat Superhighway** with two-way escape routes, placing a tall sisal scratching post near doorways, tucking a cardboard hiding box into a quiet corner, and separating food, water, and litter across rooms measurably makes your cat **calmer, bolder, better hydrated, and more playful**. And by rendering **exactly 1 active room at a time** over shared CC0 PBR trim sheets while keeping all 4 rooms simulated in pure-Rust `cat-core` (`~0.08 ms/tick`), the entire 4-room photorealistic home fits in **~48–56 MB total art on disk** and **~170–244 MB active VRAM** — running cool and whisper-quiet on standard Windows office laptops.

---

## 1. Architectural Vision: Warm, Lived-In Home Progression (V1 → V2)

### 1.1 Aesthetic & Lighting Direction: "Warm Japandi + Lived-In Sunlit Realism"
Photorealistic indoor scenes fail when walls are sterile `#FFFFFF` hospital white or lighting mixes harsh 5000K office LEDs with cartoon shadows. Interior lighting and Japandi color-architecture guidelines converge on a tight **5-layer warm natural palette** that makes every cat coat — from black "void" cats to cream Ragdolls and ginger tabbies — read clearly with natural contrast and zero visual clutter:

| Architectural Layer | Material & Tone Specification | Reference Hex / PBR Values | Why It Works for Cats & Rendering |
| :--- | :--- | :--- | :--- |
| **Walls & Plaster** | Matte limewash / warm off-white plaster (yellow undertone, never blue-cold) | `#F4EEE2`, `ROUGHNESS 0.86–0.92`, subtle micro-trowel normal | Bounces soft golden daylight into shadowed fur; prevents clinical glare. |
| **Hardwood & Floors** | Lightly washed white-oak / driftwood planks; matte kitchen cork/stone tile | `#C9B295` oak, `ROUGHNESS 0.34–0.46`, subtle `CLEARCOAT 0.18` | Grounding horizontal mid-tone; catches grazing window sunbeam highlights & paw reflections. |
| **Large Soft Textiles** | Oat wool woven rug, washed stone-linen sofa & duvet, bouclé armchair | `#DDD5C7` / `#C4B9A8`, `ROUGHNESS 0.90–0.96`, soft sheen | High `base_softness` (`0.85–1.00`) surfaces that visually invite curling and paw kneading. |
| **Structural Contrast** | Smoked walnut trim, matte sumi-iron lamp stems, dark window mullions | `#3D342E` / `#2A2927`, `METALLIC 0.0` (wood) or `0.85` (iron) | Anchors room silhouettes and frames the exterior sky without visual noise. |
| **10% Tactile Accent** | Hand-thrown terracotta pots, stoneware ceramic bowls, sage-green cat-safe foliage, brushed brass pulls | `#B96B4B` clay, `#7D8C75` sage, `#C9A461` satin brass | Warm human-scale focal points that signal interactive care stations cleanly. |

**Physically Grounded Color Temperatures (Kelvin Discipline):**
- **Midday Sunbeam (`5400–5800K`) + Sky Fill (`7500–9000K`):** Crisp warm-neutral sun polygon across the floor balanced by cool sky bounce from the window `AreaLight3D` (Godot 4.8).
- **Golden Sunset (`2900–3400K`):** Elongated low-angle amber window muntin shafts across rugs and bed duvets; triggers peak basking pull for cats.
- **Living & Bedroom Practical Lamps (`2700K`, ~450–600 lm equivalent):** Classic incandescent-warm glow through pleated linen/paper shades (`BACKLIGHT` + subtle SSS), turning night sessions into an ultra-cozy sanctuary.
- **Kitchen Meal-Prep Task Lighting (`3000K`):** Slightly crisper under-cabinet warm light so poached chicken, wet-food pâté, broth, and ceramic bowls look appetizing and distinct.
- **Moonlit Night Sky (`6500K` low-intensity):** Cool silver-blue window sheen contrasting gently against the 2700K reading lamp, triggering the cat's dilated saucer pupils and *tapetum lucidum* glint (`04` §2.3).

---

### 1.2 Starter Home (V1): The Sunlit Studio Apartment (`4.8 m × 4.2 m × 2.75 m`)
Every player begins in an inviting, manageable **~20 m² (215 sq ft) Sunlit Studio Apartment** designed specifically so the entire daily care loop works smoothly within one cozy camera framing — and also collapses cleanly into **Compact Corner / Focus Mode** (`06`, `04` §4.2) while the user works.

```text
  North Wall (y = 2.75 m ceiling) — South/SW Window on Left Wall (x = 0.0 m)
  ┌──────────────────────────┬──────────────────────┬──────────────────────────┐
  │ [Window Bay & Perch]     │  Warm Oak Bookshelf  │  [Kitchenette Counter]   │
  │  Tall Mullioned Window   │  + Framed Cat Art    │  Mini-Fridge + Prep Mat  │
  │  (1.8m W × 1.9m H)       │                      │  (Warm Wet Food / Bowls) │
  │  Quilted Window Sill     │                      │                          │
  │                          │                      │      [FoodMat]           │
  │  [Plush Reading Corner]  │    Drifting NOAA     │   Wide Shallow Ceramic   │
  │  Deep Bouclé Armchair    │  Sunbeam on Oat Wool │      (x=3.5, z=1.1)      │
  │  + Knit Throw Blanket    │   Rug (2.0m × 1.4m)  │                          │
  │  + 2700K Floor Lamp      │   [SunbeamRug]       │   >= 1.6 m separation    │
  │                          │                      │                          │
  │                          │     [RoomCenter]     │   [WaterStation]         │
  │                          │    Wand Play Zone    │   Ceramic Fountain Nook  │
  │                          │                      │      (x=3.9, z=2.8)      │
  ├──────────────────────────┤                      ├──────────────────────────┤
  │ [Tall Sisal Post >=95cm] │  [Cardboard Delivery │  [Discreet Tidy Alcove]  │
  │  Entryway Signpost       │   Box Hideout Cave]  │   Low-Odor Privacy Tray  │
  │  + Entry Door Mat        │   (Unpacked Parcel!) │   (Far From Food/Water)  │
  └──────────────────────────┴──────────────────────┴──────────────────────────┘
   x = 0.0 m                                                              x = 4.8 m
```

#### Seamless Continuity With Prototype 0 (`crates/cat-core/src/room.rs`)
Our existing Prototype 0 Rust implementation (`crates/cat-core/src/room.rs`) already ships 9 canonical `RoomAnchorId` slots with normalized 2D coordinates `(0..1, 0..1)` and analytic solar projection. The V1 Studio Apartment maps all 9 anchors 1-to-1 into exact 3D metric coordinates (`x ∈ [0, 4.8]`, `y` elevation, `z ∈ [0, 4.2]`) so **zero brain logic is thrown away** when upgrading from Prototype 0 (WASM) to Prototype 2 (Godot 4.8 D3D12):

| Proto-0 `RoomAnchorId` | V1 Studio 3D Position `(x, y, z)` m | Surface & Thermal Profile | Architectural Role & Cat Behavior |
| :--- | :---: | :--- | :--- |
| `WindowPerch` | `(0.35, 0.82, 1.05)` | Quilted linen cushion (`softness 0.82`, `insulation 0.85`) | Tall mullioned window vantage; exterior bird/rain/snow watching (`"ekekek"` trigger). |
| `Armchair` | `(0.85, 0.46, 2.55)` | Bouclé cushion + knit throw (`softness 0.94`, `insulation 0.95`) | Plush reading corner beside 2700K brass floor lamp; kneading & deep evening loafing. |
| `SunbeamRug` | Dynamic NOAA centroid `(x, 0.02, z)` | Woven oat wool rug (`softness 0.72`, `insulation 0.80`) | Tracks real-time projected sunbeam polygon (`03` §4.1); cat migrates across rug as sun arcs. |
| `RoomCenter` | `(2.35, 0.00, 2.20)` | Warm white-oak planks (`softness 0.15`, `insulation 0.35`) | Open `2.2 m × 2.0 m` floor clearance for feather-wand stalking, pouncing, and belly flops. |
| `FoodMat` | `(3.55, 0.01, 1.15)` | Cork mat + wide shallow stoneware dish (`Ø 17 cm × 3.5 cm`) | Kitchenette feeding station; audio chime of can/pouch opening draws cat immediately. |
| `WaterStation` | `(3.90, 0.01, 2.85)` *(separated)* | Ceramic whisper fountain (`≥ 1.7 m` from `FoodMat`) | Physically separated running-water nook; boosts hydration utility score over side-by-side bowls. |
| `ScratchPost` | `(0.95, 0.00, 3.65)` | `96 cm` upright woven sisal column + heavy oak base | Near entry/armchair transition zone; full dorsal spine stretch + scent-signpost marking. |
| `CardboardBox` | `(2.45, 0.02, 3.60)` | Corrugated shipping parcel (`42 × 32 × 24 cm`, open top/side) | Floor-level "bush-dweller" sanctuary; newly spawned/refreshed on online deliveries (`12`). |
| `TidyCorner` | `(4.25, 0.00, 3.70)` | Concealed ventilated oak-slat alcove (`≥ 2.5 m` from food) | Respects AAFP Pillar 2 separation even inside a 20 m² studio; clean abstraction (zero odor/gore). |

---

### 1.3 Exterior Sky & Weather Atmosphere System (5 Live Window Moods)
Because an indoor cat spends **hours watching the window** ("Cat TV"), the outside world visible through the studio's tall mullioned glass and the V2 sunroom transforms the entire room's emotional tone without needing heavy outdoor open-world geometry (built from a lightweight procedural sky dome + 2.5D layered exterior tree/rooftop parallax cards = **<2.2 MB disk, <0.4 ms GPU**):

| Weather Mode | Exterior & Window Visual Spec | Interior Lighting & Thermal Effect (`cat-core`) | Authentic Cat Behavioral Response |
| :--- | :--- | :--- | :--- |
| **1. Bright Sun** | Crisp procedural Rayleigh/Mie sky (`ProceduralSkyMaterial`), gentle animated tree-leaf shadow gobo (`light_projector`) | High `sunbeam_warmth` (`0.75–1.00`), warm oak bounce, crisp moving sunbeam rectangle on rug/bed | Stretched side-sprawl & belly-up sun-basking; follows sun patch 30–60 cm every hour. |
| **2. Soft Rain on Glass** | **Procedural heightmap raindrop glass shader** (static micro-droplets + meandering gravity rivulets + screen-space refraction + subtle exterior blur, **0 particles**, `~0.22 ms` GPU) + soft rain-on-pane spatial foley | Diffused overcast blue-grey sky (`ambient_lux 0.42–0.55`, `sunbeam_warmth 0.0`), soft `AreaLight3D` window wash, auto-warm lamp earlier | Curious nose-press against glass tracking falling drops; retreats sooner to cozy cave/armchair throw. |
| **3. Quiet Snowfall** | Cool pale-slate sky, slow-drifting low-count GPU snow cards outside pane, frosty lower-corner glass rim mask | Crisp cool-blue exterior contrast (`7200K`) vs. glowing indoor hearth/radiator & 2700K lamps | Mesmerized paw-swats at drifting flakes on the window; strong pull toward radiator/fireplace/duvet warmth. |
| **4. Golden Sunset** | Deep amber-apricot horizon gradient, long stretched window-muntin shadows reaching far across the back wall | Low-elevation `2900K` directional beam, backlit rose-pink SSS glowing brightly through cat's ear pinnae (`04` §2.4) | Crepuscular **dusk zoomie peak** (`02`); heightened feather-wand prey drive followed by deep grooming. |
| **5. Starry Night** | Deep indigo zenith with subtle twinkling star-field shader + distant warm neighborhood bokeh lights + silver crescent moon | `ambient_lux ~0.08–0.28`, `6500K` dim moonlight + cozy **2700K practical table/nightstand lamp** pools | Wide dilated saucer pupils with emerald/ruby *tapetum* glint; quiet night patrol and bedside curling. |

*(Technical Note on Rain-on-Glass Shader: Following the established procedural multi-layer droplet heightmap method popularized by Art of Code's "Heartfelt" technique and modern Godot 4 spatial glass shaders, we compute 2 layers of procedural static mist drops + 1 layer of gravity-sliding trails in UV space, derive surface normals via finite differences `dFdx/dFdy` on the droplet heightfield, and perturb `SCREEN_TEXTURE` refraction + specular sky catchlights — requiring **zero texture memory** and **zero CPU particle ticks**, scaling smoothly down to 15 FPS Eco mode.)*

---

### 1.4 Home Upgrades: The Full 4-Room Cozy House (V2)
Once a player upgrades from the Starter Studio (unlocking rooms progressively with virtual USD milestones per `12`, or toggling everything open immediately in **Sandbox Free-Buy Mode**), the Studio seamlessly expands into a **4-Room Single-Story Sunlit House** connected by an intuitive doorway portal graph (no stair climbing clutter, keeping camera framing and 1-room streaming effortless):

```mermaid
flowchart LR
    LR["1. Living Room (Hub)\n5.0m x 4.4m\nBay Window + Fireplace +\nCat Tree + Superhighway"]
    KP["2. Kitchen & Pantry\n4.0m x 3.4m\nMeal-Prep Counter + Fridge +\nBowls + Fountain Nook"]
    BR["3. Cozy Bedroom\n4.4m x 3.8m\nSunlit Duvet Bed +\nWardrobe/Collars + Hideout"]
    SR["4. Enclosed Sunroom / Catio\n3.8m x 2.8m\nFloor-to-Ceiling Glass +\nCat Grass + Bird Feeder"]

    LR <-->|"Wide Open Archway\n(Can-Open Audio Carries!)"| KP
    LR <-->|"Hallway Doorway\n(Quiet Acoustic Buffer)"| BR
    LR <-->|"French Glass Doors\n(Sun & Bird Sightline)"| SR
    KP -.->|"Pass-Through Window\n(Visual Scent Cue)"| SR
```

#### Room-by-Room Architectural & Gameplay Blueprint (V2)

| Room | Dimensions & Orientation | Signature Architectural Features & Hero Furniture | Core Gameplay & Daily Life Loops (`10`, `11`, `15`) |
| :--- | :--- | :--- | :--- |
| **1. Living Room** *(Heart of the House & Default Hub)* | `5.0 m × 4.4 m × 2.80 m` (South-facing bay window) | - **Bay Window Perch** (`1.8 m` wide built-in bench + quilted oat pad)<br>- **Low Linen Sofa** (`2.2 m`) + draped knit blanket<br>- **Fireplace / Cast-Iron Radiator** (radiant `34–38 °C` warmth cone in cool/rain/snow weather!)<br>- **Tall Solid-Wood Cat Tree** (`1.65 m`, 3 tiers + woven condo cave)<br>- **Wall-Mounted "Cat Superhighway"** (staggered oak shelves + sisal bridge linking tree → sofa back → bay window with **2 exit routes**)<br>- **Front Entryway Mat & Tall Sisal Post** (`96 cm`) where online delivery boxes arrive (`12`) | Primary hangout & interactive wand-play arena; delivery-box unpacking ritual; high-altitude superhighway zoomies & vertical confidence building; Focus/Corner Mode anchor. |
| **2. Kitchen & Pantry** *(Culinary Rituals & Hydration)* | `4.0 m × 3.4 m × 2.80 m` (East morning window) | - **Butcher-Block Meal-Prep Counter** (`0.90 m` H): ceramic prep bowl, warm water bath / kettle (warms wet food to **`37–38 °C`** mouse-body aroma bloom per `10`!), cutting board for steamed chicken/salmon toppers<br>- **Matte Cream Refrigerator & Open Pantry Shelves** (shows actual stocked cans, kibble bag, Churu tubes & freeze-dried jars!)<br>- **Ceramic Feeding Mat** (wide `17 cm` shallow bowls on cork/slate floor)<br>- **Separated Water Fountain Nook** (`≥ 1.9 m` away across the doorway corner — quiet ceramic bubbler)<br>- **Windowsill Herb & Safe-Food Guide** (educational toxic-food boundary: onions, garlic, grapes, xylitol kept strictly locked out of recipes per `10`) | Hands-on meal preparation (`5–25 s` cozy rituals); **cross-room audio pull** (popping a wet-food can pull-tab wakes the cat in the Living Room/Bedroom and triggers an eager sprint + `"brrrp?"` trill!); daily bowl rinse & fountain filter care. |
| **3. Cozy Bedroom** *(Intimacy, Morning Rituals & Wardrobe)* | `4.4 m × 3.8 m × 2.75 m` (Southeast morning sun) | - **Sunlit Platform Bed & Fluffy Linen Duvet** (`1.8 m × 2.0 m`, `0.55 m` H, `softness 1.00`): angled to catch morning golden sunbeams right across the foot of the bed!<br>- **Nightstand & Pleated 2700K Lamp** (warm evening bedtime glow)<br>- **Solid-Oak Wardrobe / Dresser & Vanity Mirror**: open top rail & lined drawer displaying owned **breakaway collars, bowties, bandanas, and knitted sweaters** (`11`)<br>- **Under-Bed Sanctuary Cave** (`28 cm` clearance with folded blanket — prime shy/bush-dweller refuge!)<br>- **Quiet Hallway-Adjacent Tidy-Tray Niche** (fully separated from kitchen food/water and out of the main bedroom sightline) | Morning wake-up stretches, purring bedside check-ins, and rhythmic **duvet kneading ("making biscuits")** leaving subtle paw-gland territory comfort; trying on collars/sweaters in front of the mirror (`11` comfort system); calm evening wind-down. |
| **4. Enclosed Sunroom / "Catio" Balcony** *(Sensory Paradise & "Cat TV")* | `3.8 m × 2.8 m × 2.65 m` (270° South/West floor-to-ceiling glass + timber framing) | - **Wraparound Mullioned Glazing** (full-height panoramic weather showcase: golden sun shafts, heavy rain streaks, snow flurries)<br>- **ASPCA-Vetted Cat-Safe Botanical Bench**: growable potted **wheatgrass/oat cat grass** (`10`/`15`), spider plant (*Chlorophytum comosum*), parlor palm (*Chamaedorea elegans*), calathea, and Boston fern — with a cozy plant-care info card explaining why toxic true lilies, sago palms, and pothos are banned!<br>- **Cedar Catio Perch Tower & Suction/Bracket Window Hammock**<br>- **Outdoor Window Bird Feeder** mounted **`≤ 0.5 m` (1.5 ft)** outside the glass (preventing fatal high-speed bird window-strikes per wildlife safety rules!) attracting seasonal chickadees, finches, and drifting butterflies/moths | Ultimate daytime sensory enrichment: live bird arrivals trigger authentic **`"ekekek"` rapid jaw chattering**, dilated pupils, and twitching tail-tips; nibbling fresh cat grass; high-luminance Polaroid photo backdrop (`15`); rainy-day storm listening nook. |

---

## 2. Real Feline "Catification" Science as Gameplay (Jackson Galaxy & AAFP/ISFM Principles)

If you have never lived with a cat, it is easy to assume a cat tree is just decorative furniture and a cardboard box is trash. Peer-reviewed veterinary ethology and clinical behaviorists prove the exact opposite: **spatial architecture directly governs feline cortisol, confidence, hydration, and playfulness.**

### 2.1 The Verified Scientific Foundation (5 Pillars + Catification)
Our room mechanics translate the **AAFP & ISFM Feline Environmental Needs Guidelines** (Ellis et al., 2013, *Journal of Feline Medicine and Surgery* 15(3):219–230), **Multimodal Environmental Modification (MEMO)** (Buffington et al., 2006, *JFMS* 8:261–268; Herron & Buffington, 2010), and **Jackson Galaxy's Catification architecture** (*Catify to Satisfy* / *Total Cat Mojo*) into clean, legible systems:

1. **Vertical Territory & The "Cat Superhighway" (Tree Dwellers vs. Bush Dwellers):**
   - *Evidence:* Domestic cats (*Felis catus*) are both ambush predators and small prey; vertical elevation lets them survey their territory without vulnerability. **Rochlitz (2005, *Appl. Anim. Behav. Sci.* 93:97–109)** and **Foreman-Worsley & Farnworth (2019, *Appl. Anim. Behav. Sci.* 220:104841)** identify elevated vantage perches as one of the clearest predictors of lower indoor stress. Jackson Galaxy distinguishes **Tree Dwellers** (leopard-like climbers seeking tops of shelves/trees), **Bush Dwellers** (bobcat-like cats preferring low caves, tunnels, and under-bed hides), and **Beach Dwellers** (confident open-rug sprawlers).
   - *The Anti-Dead-End Rule:* A high shelf with only **one** way up and down becomes a cornered trap (especially for anxious cats or multi-cat expansion). A true **Cat Superhighway** connects at least **3 elevated nodes with ≥ 2 distinct ingress/egress paths** so the cat can traverse a wall from floor → cat tree → floating oak shelves → bay window bench without hitting a cul-de-sac.
   - *Verified Feline Ergonomic Dimensions:* Wall shelves should be **`25–30 cm` (`10–12 in`) deep**, spaced **`30–45 cm` (`12–18 in`) vertically** and **`30–40 cm` (`12–16 in`) horizontally** (tightened to `20–30 cm` for cobby breeds like British Shorthair/Persian or senior mobility), topped with non-slip felt/sisal traction.

2. **Hiding Caves & Delivery Boxes (Measurable Stress Recovery):**
   - *Evidence:* In a landmark randomized controlled trial, **Vinke, Godijn, & van der Leij (2014, *Appl. Anim. Behav. Sci.* 160:86–93)** showed newly housed cats given a simple hiding box scored significantly lower on the Kessler & Turner Cat-Stress-Score on Days 3–4 (`p < 0.01`) and reached Day-14 recovery **by Day 3**. A follow-up RCT (**van der Leij et al., 2019, *PLoS ONE***, $n = 23$) confirmed box-group cats reached stable low stress **7 days earlier** than controls. **Ellis, Stryhn, & Cockram (2021, *Appl. Anim. Behav. Sci.*)** further demonstrated that hiding boxes significantly lowered physiological **faecal glucocorticoid metabolites (FGM)** and boosted food intake — with the largest gain in **shy-temperament cats**. A 2025 critical appraisal (**Veterinary Evidence / `PMC13011049`**) confirmed moderate RCT evidence across 4 of 5 trials. Even illusory square outlines on the floor attract cats (**Smith et al., 2021**, *"If I fits I sits"*), while snug cardboard walls simultaneously conserve body heat near the cat's **`30–38 °C` thermoneutral zone** (NRC 2006; EFSA 2023 `PMC10500269`; Seavers 2023).
   - *Gameplay Translation:* Every newly adopted or shy cat (like a Russian Blue or Persian) uses floor-level hiding caves and fresh **online-delivery cardboard boxes** (`12`) to decompress rapidly; paradoxically, giving a shy cat a safe place to hide makes her **come out and approach you sooner**!

3. **Scratching Posts as Territorial "Social Signposts":**
   - *Evidence:* Scratching is not mere claw sharpening — interdigital glands between a cat's toes deposit chemical pheromones alongside visible shredded fibers, creating territorial "signposts" (Jackson Galaxy's *Base Camp* / *Scent Soakers*). In a massive owner survey (**Wilson et al., 2016, *JFMS* 18(10):791–797, $n = 4{,}331$, `PMC11112215`**; complemented by **DePorter & Elzerman, 2019** and **Zhang & McGlone, 2019/2020**), the optimal scratching post preventing sofa damage is: **upright vertical**, **`≥ 90 cm` (`3 ft+`) tall** so the cat achieves full dorsal spine stretch, **heavy/wobble-free base** (`30–90 cm`), wrapped in **woven sisal rope** (preferred by adult cats ≤ 9 yrs; carpet favored by older cats ≥ 10 yrs; horizontal corrugated cardboard preferred by floor-scratchers), and placed in **socially significant locations** (near room doorways, beside the sofa, and adjacent to favorite waking spots — never hidden in an isolated closet!).
   - *Gameplay Translation:* Placing a `≥ 90 cm` sisal post within `1.5 m` of an entryway or sleeping spot unlocks satisfied full-body stretch animations, boosts `territory_security`, and teaches non-cat-owners *why* real cats scratch sofas when posts are too short or tucked out of sight.

4. **Physical Separation of Food, Water & Litter (Plus Whisker-Friendly Geometry):**
   - *Evidence:* **AAFP/ISFM Pillar 2 (Ellis et al., 2013)** explicitly mandates placing toileting areas, feeding stations, water sources, scratching areas, and resting areas in **physically separate locations**. While peer-reviewed nutrition reviews note that controlled lab proof for food-water separation and "whisker stress/fatigue" remains ongoing (**Delgado & Dantas, 2020, `PMC7415653`**), veterinary clinics and International Cat Care consistently observe stronger hydration when:
     1. Water sits **away from food** (`≥ 1.5–2.0 m` or another corner/room — reducing food-odor cross-contamination and mimicking wild carcass-away-from-stream instincts),
     2. Both food and water sit **far from the litter tray** (`≥ 2.5 m` or a separate room),
     3. Dishes are **wide and shallow** (`15–20 cm` diameter, `≤ 4–5 cm` rim height) in non-porous **ceramic or stainless steel** (avoiding plastic micro-scratches that harbor bacteria linked to feline chin acne), and
     4. Moving water is offered via a **whisper-quiet ceramic fountain**.
   - *Gameplay Translation:* In both V1 and V2, `cat-core` measures actual Euclidean/portal distances between `FoodMat`, `WaterStation`, and `TidyCorner` (and dish depth/material). Separating them visibly raises spontaneous hydration visits and calm eating postures; crowding them together never "punishes" with illness (preserving our Zero-Guilt rule!), but produces realistic subtle feline cues (e.g., tentative paw-dipping at the water bowl, sniffing and walking away earlier, or preferring the fountain in another room).

5. **Window "Cat TV" & Safe Bird-Feeder Placement:**
   - *Evidence:* Window perches overlooking moving wildlife stimulate the solitary hunter's visual vigilance (**AAFP Pillar 3 & 5**), triggering rapid tooth-clacking **`"ekekek"` chattering** (hypothesized as predatory excitement/frustration, killing-bite jaw rehearsal, or vocal prey mimicry). Crucially, wildlife safety guidelines (**WildCare / bird-window-collision standards**) prove bird feeders must sit **`≤ 0.5 m` (`1.5 ft`) from window glass** (or `≥ 9 m` away) so startled birds cannot build lethal impact velocity against panes. Furthermore, behaviorists recommend following intense window-chatter sessions with a short **interactive wand-play catch** so hunting adrenaline resolves cleanly!
   - *Gameplay Translation:* Refilling the sunroom's close-mounted bird feeder schedules realistic morning/afternoon bird visits, spawns `"ekekek"` chatter moments, and spikes `play_drive` slightly afterward — inviting the player to wave the feather wand for a joyful finish.

---

### 2.2 Translating Catification Into Quantitative `cat-core` Gameplay (Zero Nagging HUD)
Instead of flashing harsh red "BAD ROOM!" meters, `cat-core` computes a clean, deterministic **`HouseCatificationMetrics`** struct whenever furniture is placed or moved, feeding subtly into the Utility AI (`03` §2) and unlocking optional plain-English **"Feline Architect Notes"** inside the journal:

| Catification Dimension | Exact Geometric Formula in `cat-core` | Measured Effect on Cat Mind & Visible Behavior |
| :--- | :--- | :--- |
| **`vertical_coverage`** `[0..1]` | Count & height spread of reachable perches with `y ≥ 0.75 m` (`0.4` for 1 window/tree perch, `1.0` for ≥ 3 distinct heights up to `≥ 1.5 m`) | Lowers baseline `vigilance_stress` by up to **−28%**; unlocks proud elevated lounging & high-altitude bird/room surveying. |
| **`superhighway_score`** `[0..1]` | Longest connected subgraph of `JumpEdge`s at `y ≥ 0.70 m` with **cycle/multi-exit degree ≥ 2** (dead-end shelves score `0.35×` vs. looped routes `1.0×`) | Unlocks dramatic **Cat Superhighway zoomie traverses** across shelves/trees/windows; boosts bold exploration rate by **+35%**. |
| **`refuge_safety`** `[0..1]` | Presence of ≥ 1 enclosed floor/low hideout (`CardboardBox`, cat condo cave, under-bed nest) in low-traffic zone + ≥ 1 elevated hideout | Accelerates shy-cat trust recovery & adaptation (**1.6× faster** Day 1–7 settling, directly mirroring Vinke 2014 / Ellis 2021!). |
| **`signpost_coverage`** `[0..1]` | Tall (`≥ 0.90 m`) wobble-free sisal post within `1.8 m` of doorway/sofa/bed + optional horizontal cardboard scratcher | Triggers joyful full-stretch morning claw-strops & cheek-rub bunting (`+20%` `territory_security`, zero furniture wear anxiety). |
| **`resource_separation`** `[0..1]` | Portal-aware distance `d(Food, Water) ≥ 1.6 m` (`+0.35`), `d(Food/Water, TidyTray) ≥ 2.5 m` or different room (`+0.40`), wide shallow ceramic bowls + fountain (`+0.25`) | Increases voluntary drinking frequency by **+25–40%**; encourages relaxed, unhurried meals and calmer digestion naps. |
| **`thermal_gradient`** `[0..1]` | Availability of ≥ 1 warm basking zone (`sunbeam_warmth > 0.4` or fireplace/radiator `34–38 °C`) AND ≥ 1 cool tile/shaded hardwood zone | Allows authentic feline thermoregulation across weather/seasons (tight bagel curl in cool air → full belly-up sprawl in sunbeam/hearth). |

#### Breed & Temperament Synergy With Room Architecture (Integrating `07` & `14`)
Because every cat carries a `BreedBehaviorProfile` (`07`) and Feline Five traits, the **same room** organically invites different favorites depending on who lives with you:

| Cat Archetype (Examples from `07` / `14`) | Spatial Preference Bias | What You Actually Watch Them Do in Your House |
| :--- | :--- | :--- |
| **Tree Dwellers / Athletic Explorers** *(Bengal, Abyssinian, Savannah, Siamese, Oriental)* | `1.5×` Utility weight on `y ≥ 1.3 m` perches & `Superhighway` edges; high bird-feeder curiosity | Sprints straight up the cat tree onto wall shelves, patrols above your head, chatters loudly at sunroom birds, splashes at the kitchen fountain. |
| **Bush Dwellers / Gentle Introverts** *(Russian Blue, Persian, Exotic Shorthair, Shy DSH)* | `1.6×` Utility weight on enclosed caves (`CardboardBox`, under-bed nest, cat-tree condo); tight jump-step preference (`≤ 0.85 m`) | Settles inside the fresh delivery box on Day 1, observes quietly through the cutout, then gradually claims mid-height cozy cushions as trust grows. |
| **Heat Seekers / Thin-Coated** *(Sphynx, Peterbald, Devon Rex, Cornish Rex)* | `1.7×` thermal pull toward `34–38 °C` sunbeams, fireplace/radiator hearth, sunlit bedroom duvet, and knitted sweaters (`11`) | Migrates with centimeter precision across the rug sunbeam, burrows directly under the bedroom duvet edge, and parks near the radiator during snow. |
| **Gentle Giants / Heavy Plush** *(Maine Coon, Ragdoll, British Shorthair, Siberian)* | Prefers wide platforms (`width ≥ 0.48 m`, `softness ≥ 0.80`), sturdy low-to-mid jumps, bay-window bench, and ceramic water fountains | Stretches full-length across the `1.8 m` bay window bench; Maine Coons happily paw at kitchen fountain ripples; British Shorthairs loaf serenely beside the armchair. |

---

## 3. Interactive Decorating & Dynamic `cat-core` Graph Updates

### 3.1 Cozy, Frictionless Decorating UX (Grid/Snap + Free-Rotate + Cat Reach Overlay)
Decorating a cozy cat house should feel effortless like *The Sims* / *Unpacking* — never like CAD software. Players toggle **Decorate Mode** (`Tab` or toolbar icon) inside the active room and manipulate owned furniture directly in 3D:

1. **Four Context-Aware Placement Modes (Automatic by Item Category):**
   - **Floor Grid + Soft Snap (`0.10 m` grid):** Rugs, sofas, armchairs, cat trees, scratching posts, bowls, fountains, cardboard boxes, planters. Holding `Shift` disables grid snap for micro-placement (`0.01 m` continuous).
   - **Wall-Mount Stud Snap (`0.15 m` H/V grid, auto-aligned to wall inward normal):** Floating Cat Superhighway shelves, rope bridges, wall condos, framed prints, wall lamps. Automatically prevents clipping into window glass, doors, or ceilings (`clearance ≥ 0.35 m` below ceiling so a cat can actually sit upright!).
   - **Surface-Mount Snap:** Ceramic food bowls, water fountains, small cat-grass pots, table lamps, and books snap cleanly onto tabletops, kitchen counters, windowsills, or shelves (`surface_socket` metadata).
   - **Rotation Ergonomics:** `Q`/`E` or mouse wheel snaps in clean **`15°` increments**; holding `Alt` + drag gives **smooth `1°` free-rotation** (vital for angling a cozy reading chair toward the fireplace or tucking a cardboard box casually at `23°` so the room feels organically lived-in!).

2. **Live "Cat's-Eye Reachability" Visualization (Only Visible in Decorate Mode):**
   - While dragging a cat tree, sofa, or wall shelf, Godot renders faint, tasteful **warm-amber parabolic jump arcs** directly from `cat-core`'s live `VerticalJumpGraph` recomputation (`< 0.35 ms` per drag event!):
     - **Solid Amber Arc:** Comfortable jump for your cat (`Δy ≤ 1.10 m` up / `≤ 1.50 m` down, horizontal span `≤ 1.30 m`).
     - **Soft Green Halo Loop:** Appears briefly when a newly placed wall shelf completes a **connected multi-exit Cat Superhighway** (instant tactile reward with a soft wooden chime!).
     - **Dotted Muted Grey Warning:** Shelf is unreachable (gap too tall or blocked headroom `< 0.32 m`) or forms a single-exit dead end.
     - **Gentle Resource Distance Ribbon:** When placing a water fountain or food mat, a subtle ring indicates ideal separation (`≥ 1.6 m` from food, `≥ 2.5 m` from tidy tray).

---

### 3.2 Extending `RoomManifest` to Dynamic Multi-Room `HouseManifest` in Pure Rust (`cat-core`)
In `03` §4.1, `cat-core` defined a single static `RoomManifest` with fixed arrays (`anchors: [RoomAnchor; 16]`, `sun_surfaces: [SunSurface; 4]`). Supporting a **4-room decoratable house** without sacrificing determinism, WASM portability, or sub-millisecond performance requires a clean, flat, zero-Godot-dependency evolution: **`HouseManifest`**.

Crucially, **we do NOT run heavy Recast/Detour `NavigationMesh` rebakes in Godot every time a player slides a chair!** A domestic room is only `3.8–5.0 m` wide. A pure-Rust **`0.10 m` 2D walkable clearance grid** (`50 × 44 = 2,200 bytes` per room!) paired with an analytic **3D `VerticalJumpGraph`** rebuilds in **`< 0.35 ms`** on a single CPU core, uses zero heap fragmentation, runs identically in WASM/Windows/offline catch-up, and dynamically injects furniture surfaces into `cat-core`'s NOAA sunbeam polygon clipper!

```rust
use glam::{Vec2, Vec3};

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[repr(u8)]
pub enum RoomId {
    StudioOrLiving = 0, // V1 Studio seamlessly upgrades into V2 Living Room
    KitchenPantry = 1,
    CozyBedroom = 2,
    EnclosedSunroom = 3,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[repr(u8)]
pub enum MountKind {
    Floor,
    Wall,
    SurfaceTop,
    WindowGlass,
    ExteriorWindowMount, // e.g., bird feeder <= 0.5 m outside glass
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[repr(u8)]
pub enum CatFunctionTag {
    FloorRug,
    ElevatedPerch,
    HidingCave,
    VerticalScratcher,
    HorizontalScratcher,
    FoodStation,
    WaterFountain,
    TidyTray,
    RadiantHeater,    // Fireplace / radiator (34-38 C thermal cone)
    DuvetBed,         // High-softness kneading & morning wake-up
    WardrobeMirror,   // Collar / sweater try-on station (Doc 11)
    CatGrassPot,      // Safe nibbling botanical
    BirdFeederLure,   // Triggers "ekekek" chatter at nearby window anchors
    DeliveryBox,      // Temporary high-novelty cardboard hideout (Doc 12)
}

/// Persisted inside `.cat` save (~48 bytes per placed item; 64 items <= 3.1 KB!).
#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct PlacedFurniture {
    pub instance_id: u32,
    pub sku_id: u16,              // Matches catalog mesh/material & price SKU (Doc 12)
    pub room: RoomId,
    pub mount: MountKind,
    pub pos: Vec3,                // Room-local meters
    pub yaw_rad: f32,             // 15-deg snap or 1-deg free-rotate
    pub tint_variant: u8,         // Selects oak/walnut/oat/sage palette without new textures
    pub state_flags: u8,          // Bit 0: lamp_on, Bit 1: heater_on, Bit 2: feeder_filled
}

/// Static doorway/archway connecting two rooms in the House Portal Graph.
#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct RoomPortal {
    pub portal_id: u8,
    pub room_a: RoomId,
    pub pos_a: Vec3,              // Approach & exit coordinate in Room A
    pub room_b: RoomId,
    pub pos_b: Vec3,              // Corresponding coordinate in Room B
    pub acoustic_transmittance: f32, // 0.90 open kitchen arch (can-open wakes cat!), 0.45 hallway
    pub transit_time_s: f32,      // ~1.4-2.2 s realistic stroll across threshold
}

/// Dynamically rebuilt in <0.35 ms whenever a furniture item is placed, rotated, or removed.
#[derive(Clone, Copy, Debug)]
pub struct JumpEdge {
    pub from_anchor: u16,
    pub to_anchor: u16,
    pub apex_y: f32,              // Parabolic arc height for Godot IK launch & Decorate preview
    pub horizontal_m: f32,
    pub delta_y_m: f32,
    pub min_agility: f32,         // 0.2 easy step (<=0.55m), 0.5 standard (<=1.1m), 0.85 athletic (<=1.45m)
    pub bidirectional: bool,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct CatificationScores {
    pub vertical_coverage: f32,
    pub superhighway_score: f32,
    pub refuge_safety: f32,
    pub signpost_coverage: f32,
    pub resource_separation: f32,
    pub thermal_gradient: f32,
    pub dead_end_count: u8,
}

#[derive(Clone, Debug)]
pub struct DynamicRoomGraph {
    pub room: RoomId,
    pub dims_xz: Vec2,            // e.g., (5.0, 4.4)
    pub grid_res_m: f32,          // 0.10 m cells (50 x 44 = 2,200 cells)
    pub walkable_mask: Vec<u8>,   // Bit 0: walkable floor, Bit 1: under-furniture crouch-walk (e.g. bed)
    pub anchors: Vec<RoomAnchor>, // Base architectural anchors + all placed-furniture sockets
    pub sun_surfaces: Vec<SunSurface>, // Floor + placed rugs + sofa/bed/perch top planes!
    pub jump_edges: Vec<JumpEdge>,
    pub catification: CatificationScores,
}

#[derive(Clone, Debug)]
pub struct HouseManifest {
    pub unlocked_rooms_mask: u8,  // Bit 0: Studio/Living, Bit 1: Kitchen, Bit 2: Bedroom, Bit 3: Sunroom
    pub active_camera_room: RoomId,
    pub rooms: [DynamicRoomGraph; 4],
    pub portals: [RoomPortal; 6],
    pub placed_furniture: Vec<PlacedFurniture>,
    pub house_catification: CatificationScores,
}
```

#### Exact 4-Step Incremental Rebuild Pipeline (`on_furniture_changed(room)`)
Whenever the player drops, rotates, or deletes a piece of furniture inside the active room, `cat-core` runs this deterministic 4-step pass in **`0.18–0.34 ms`**:
1. **Rasterize 2D Footprint (`~0.04 ms`):** Clear the room's `2,200`-byte `walkable_mask`, stamp architectural walls/counters, then stamp each `PlacedFurniture`'s oriented bounding box (OBB) using its catalog `footprint_xz` and `yaw_rad`. Items with `under_clearance_m >= 0.24` (beds, armchairs, high tables) set `Bit 1` (crouch-walkable refuge) instead of hard-blocking!
2. **Collect Nav Anchors & Dynamic `SunSurface`s (`~0.03 ms`):** Combine permanent architectural anchors (windowsill, fireplace hearth, doorways) with each placed item's local-space anchor sockets transformed by `(pos, yaw_rad)`. Any placed rug, sofa seat, bed duvet, or elevated perch (`top_area_m2 >= 0.12`) appends its world AABB to `sun_surfaces` so `cat-core`'s NOAA Sutherland–Hodgman sunbeam clipper immediately recalculates exact sunbeam overlap on the newly moved bed or cat tree!
3. **Synthesize Analytic `JumpEdge` Graph & Dead-End Check (`~0.14 ms`):** For every pair of anchors `(a, b)` where `|a.y - b.y| > 0.12 m` or either anchor is elevated (`y > 0.20 m`), test jump envelopes (`Δy_up <= 1.35 m`, `Δy_down <= 1.85 m`, `horizontal <= 1.55 m`), verify ceiling headroom (`apex_y + 0.32 m <= ceiling_y`), and run a 2D line-of-sight clearance check against tall solid blockers (bookshelves/walls). Run a tiny BFS/Tarjan bridge check over elevated nodes (`y >= 0.70 m`) to compute exact `superhighway_score` and tag single-exit cul-de-sacs!
4. **Recompute `CatificationScores` & Notify Renderer (`~0.05 ms`):** Compute all 6 spatial harmony metrics (`vertical_coverage`, `superhighway_score`, `refuge_safety`, `signpost_coverage`, `resource_separation`, `thermal_gradient`), invalidate any cat path targeting a moved anchor cleanly (triggering a polite curious sniff of the newly moved furniture!), and send the updated `JumpEdge` arcs + `RoomVisualState` to `cat-godot`.

---

## 4. Lightweight 4-Room Streaming & Rendering on Normal Windows Office PCs

A 4-room photorealistic home can easily spiral into **1.5 GB of disk assets and 1.2 GB of VRAM** if built naively with per-object 4K PBR maps and all 4 rooms kept live in the scene tree. Below is our verified, engineering-disciplined architecture that hits **both** hard ceilings with generous safety margins: **Active VRAM `< 250 MB`** and **Total 4-Room Art Footprint `< 60 MB`**.

### 4.1 The Core Principle: 1 Active 3D Room Rendered + 4-Room Pure-Rust Background Sim

```mermaid
flowchart TB
    subgraph RustCore["Pure-Rust cat-core (Always Simulating All 4 Rooms — ~0.08 ms/tick, ~16 KB RAM)"]
        HM["HouseManifest (4 Rooms + 6 Portals)\nNOAA Sunbeams + Weather + Bowl Freshness +\nBird Feeder Timers + Radiator Warmth"]
        BRAIN["Cat Mind & Cross-Room Utility AI\nChooses Best Room Anchor Across Whole House\n(e.g., Sprints Bedroom -> Kitchen on Can-Open!)"]
        HM <--> BRAIN
    end

    subgraph GodotRuntime["Godot 4.8 Forward+ D3D12 (Exactly 1 Active 3D Room Resident in VRAM)"]
        PERM["Permanently Resident Core (~38 MB VRAM)\nHero Cat (64-Joint Rig + Masks) +\n8 Shared PBR Trim Sheets + UI + Sky Shader"]
        ACTIVE["Active Room Slot (~24-38 MB VRAM)\nCurrent Room Shell + Placed Props +\n3x BC6H Room Lightmaps + 2x 256² IBL Probes"]
        STREAM["Background Threaded Loader\nResourceLoader.load_threaded_request()\nEvicts Outgoing Room -> Streams Incoming Room\n(180-320 ms Smooth Architectural Crossfade)"]
        PERM --- ACTIVE
        STREAM -.->|"Swap Only on Room Change"| ACTIVE
    end

    BRAIN -->|"Active Room FrameSnapshot (60/15 Hz)"| ACTIVE
    BRAIN -->|"Off-Screen Room Events\n(Distant Meow, Pawsteps, Bird Chatter)"| PERM
```

#### How Cross-Room Living Feels Magical (Even With Only 1 Room Rendered!)
1. **Zero "Frozen Rooms":** Because `cat-core` simulates all 4 rooms continuously in `~0.08 ms/tick` (`~16 KB` RAM), wet food cools and dries realistically in the kitchen while you watch rain in the sunroom; sunbeams drift across the bedroom duvet in real time; birds land on the sunroom feeder on schedule; and your cat freely decides to leave the living room to drink at the kitchen fountain or nap on the bedroom duvet!
2. **Believable Room Transitions & Audio Presence:**
   - When the cat chooses an anchor in another room, she walks naturally to the active room's `RoomPortal` doorway, glances back once if trust is high, and disappears cleanly around the doorframe.
   - While she is in another room, `cat-core` continues stepping her pathing and routines along that room's `DynamicRoomGraph`. Soft, low-pass-filtered **distant spatial audio** (`AudioServer` muffled bus: faint `"brrrp?"` trill, distant kibble crunch, or `"ekekek"` bird chatter from the sunroom) lets you *hear* her living her life in the house!
   - A tiny, calm **Room Switcher Pill** (4 minimal architectural icons with a subtle paw dot showing which room she's currently in) lets you click to follow her — or stay in the kitchen and pop open a wet-food can to summon her running right back through the archway!
3. **Zero-Stutter Room Swap Pipeline (`180–320 ms` Smooth Transition):**
   - **Step 1 (Pre-Warm on Hover / Click):** Clicking another room starts a gentle `160 ms` warm-cream vignette/camera-slide fade while calling Godot 4.8's **`ResourceLoader.load_threaded_request()`** on `res://rooms/<room_id>.scn` (loading the tiny Meshopt geometry + room-unique BC6H lightmap & reflection probes off the main thread).
   - **Step 2 (Deterministic VRAM Eviction):** At peak fade (`t = 160 ms`), `cat-godot` calls `queue_free()` on the outgoing room root node, drops all Rust `Gd<PackedScene>` / `Gd<Texture2D>` handles for that room's lightmaps and unique props, and flushes freed RIDs — guaranteeing **two rooms' lightmaps and meshes NEVER accumulate in VRAM**.
   - **Step 3 (Instantiate & Hydrate):** Retrieve the threaded `PackedScene` via `load_threaded_get()`, instantiate only the placed furniture SKUs currently located in that room (sharing the already-resident PBR trim sheets so **0 ms shader compilation & 0 MB redundant material upload**!), bind the room's `LightmapGI` + `ReflectionProbe` pair, and fade in cleanly with the cat already posed identically to `cat-core`'s live simulation!
   - **Bonus Godot 4.8 Feature (`StreamedTexture2D`):** Enabling Godot 4.8's native dynamic mipmap streaming (`StreamedTexture2D` / `.stex` mip-on-demand) automatically keeps any peripheral or small prop textures at compact mip levels in Eco/Laptop mode while instantly sharpening close-up wood/linen/ceramic textures whenever the camera zooms in!

---

### 4.2 Dynamic Furniture Lighting Without Runtime Lightmap Baking
A classic trap in decoratable 3D rooms is: *"If we use baked `LightmapGI` for photorealistic cozy bounce light, won't moving a sofa or cat tree leave a fake dark shadow stain baked onto the floor?"*

We solve this cleanly with **Layered Static-Shell + Dynamic-Furniture Lighting** (zero Lumen/SDFGI cost, 100% Intel Iris Xe friendly):
1. **Bake `LightmapGI` ONLY on Permanent Architectural Shells (Walls, Floors, Ceilings, Window Frames, Fixed Kitchen Cabinetry):**
   - Each room bakes **3 compact `1024²` BC6H HDR indirect-only lightmaps** (**Bright Midday**, **Golden Sunset**, **Warm Night Lamp**, `~1.33 MB` VRAM each → **`4.0 MB` VRAM active per room**), using Godot 4.8's indirect-only baking mode so direct sunlight and shadows remain 100% real-time!
   - Because sofas, armchairs, rugs, cat trees, and boxes are excluded from the static bake, moving them **never leaves ghost stains on the hardwood**.
2. **Real-Time Sunbeam & Practical Lamp Shadows (`1–2` Active Lights Max):**
   - One tightly frustum-fitted `DirectionalLight3D` (`1024²` Eco / `2048²` Balanced) casts crisp real-time sunbeams and dynamic furniture shadows through the window muntin gobo — throttled to **1 Hz** whenever the cat is sleeping and furniture isn't moving (`04` §3.1)!
   - One soft `AreaLight3D` window sky-fill (Balanced/Ultra; baked ambient probe on Eco) + 1–2 local `OmniLight3D` practical lamps (`2700K` table/floor lamp or fireplace flicker, shadow-casting only on the active hero lamp).
3. **Zero-Cost Analytical Contact AO Decals Under Every Movable Furniture Piece:**
   - Every placeable furniture `.glb` carries a tiny pre-baked **planar soft contact-shadow quad (`128²` BC4 alpha mask, shared atlas `< 80 KB`)** hovering `2 mm` above the floor or wall mount, modulated by `ambient_lux`. Moving a sofa, box, or wall shelf instantaneously moves its soft ambient-occlusion grounding shadow with it (`< 0.05 ms` GPU), matching the exact visual solidity of baked GI!
4. **Dynamic Indirect Tint on Movable Furniture:**
   - Godot 4.8's `LightmapGI` tetrahedral probe grid (`LightmapProbe` volume automatically placed at `~1.0 m` spacing inside each room, `< 40 KB` per room) smoothly shades dynamic furniture and the cat with accurate room bounce color as they move between sunlit windows and warm lamp corners — preventing the "plastic lit dynamic prop" look!

---

### 4.3 Exact Disk Budget Proof: All 4 Photorealistic Rooms Under `< 60 MB`
The secret to AAA cozy visual fidelity inside a tiny download is **Trim-Sheet & Shared PBR Master Material Architecture** (proven across modern indie/architectural pipelines) paired with **`gltfpack` Meshopt quantization** and **native Windows BC7/BC5/BC4/BC6H KTX2** textures (sourced legally for \$0 from **Poly Haven CC0** & **ambientCG CC0** via headless **Blender 5.2 LTS**, aligning with `16`):

| Asset Category (Entire 4-Room House) | Concrete Composition & Compression Format | Triangle / Instance Spec | **Compressed Disk Size** |
| :--- | :--- | :--- | :---: |
| **1. Architectural Shells (4 Rooms)** | Studio/Living, Kitchen, Bedroom, Sunroom walls, oak floors, bay window, French doors, ceiling moldings (`gltfpack -cc`, shared trim UVs) | ~18k–24k tris per room shell | **3.6 MB** |
| **2. Shared PBR Master Trim Sheets (8 Material Kits)** | 8 shared CC0 PBR kits (`2048²` Albedo BC7 + Normal BC5 + Packed ORM BC4, Zstd-packed in `.pck`):<br>• `wood_trim` (White Oak, Walnut, Cedar, Birch)<br>• `fabric_trim` (Oat Linen, Knit Wool, Bouclé, Quilted Cushion, Curtain)<br>• `plaster_tile_trim` (Warm Plaster, Kitchen Tile, Stone Paver, Brick)<br>• `cat_surfaces_trim` (Sisal Rope, Cardboard, Cork, Rattan)<br>• `ceramic_metal_trim` (Stoneware, Brass, Sumi Iron, Appliance Enamel)<br>• `botanical_atlas` (Cat Grass, Spider Plant, Palm, Calathea, Fern, Outdoor Trees)<br>• `props_atlas` (Books, Food Cans, Bags, Toys, Framed Art, Rug Patterns)<br>• `contact_ao_and_gobos` (Soft furniture AO decals + window leaf/muntin cookies) | Drives **100% of all 4 rooms + 120 furniture pieces** via vertex/instance tinting & UV tiling! | **25.8 MB** |
| **3. Modular Furniture & Catification Catalog (~120 SKUs)** | Sofas, armchairs, rugs, 4 cat trees, 10 superhighway shelves/bridges, beds, kitchen appliances, bowls, 3 fountains, boxes, scratchers, plants, wardrobe items (`gltfpack` Meshopt `.glb`, ~95 KB avg) | ~400–3,200 tris per prop; 35k–65k visible tris/room | **11.4 MB** |
| **4. 4-Room Baked Lighting (12 Lightmaps + 8 IBL Probes)** | 4 rooms × 3 states (Midday / Sunset / Night) `1024²` **BC6H** HDR lightmaps (~0.68 MB Zstd-compressed on disk each) + 4 rooms × 2 `256²` HDR reflection cubemaps + tetra probes | Only 1 room's set (`~4.0 MB` VRAM) loaded at a time! | **9.8 MB** |
| **5. Exterior Weather, Birds & Environmental Audio** | 2.5D layered exterior tree/rooftop parallax cards (BC7), 3 low-poly songbirds (chickadee/finch/sparrow + butterfly, ~900 tris each), procedural rain/snow shaders, + 48 kHz Opus ambient loops (rain on glass, soft fireplace crackle, distant bird song, kitchen prep foley) | Procedural rain glass = `0 KB` textures! | **4.6 MB** |
| **TOTAL 4-ROOM HOUSE ART FOOTPRINT** | **Complete V1 Studio + V2 4-Room House (120 Props, 5 Weathers, 12 Lightmaps)** | **Strictly under `< 60 MB` ceiling!** | **55.2 MB** |

*(Note: Adding our `55.2 MB` 4-room house to the `04` / `14` baseline — ~24 MB stripped Godot 4.8 `.exe` + ~6 MB `cat_gdext.dll` + ~18–22 MB 54-breed cat rig/fur/anims + ~8 MB cat foley + ~4 MB UI/shaders — gives a complete V2 whole-house unpacked footprint of **~115–119 MB**, compressing to **~78–96 MB** in our Velopack Zstd `Setup.exe`, and shipping **~2–12 MB** Zstd room-expansion deltas!)*

---

### 4.4 Exact Active VRAM Budget Proof: Staying Strictly `< 250 MB` on Office PCs
Because only **1 active room** is ever instantiated in Godot 4.8's `RenderingDevice` (while the other 3 rooms live purely as ~16 KB Rust structs in CPU RAM), active VRAM in a full 4-room V2 house matches our single-room `04` §2.2 laptop budget almost identically:

| Active VRAM Category (1 Active Room Live) | **Eco / Office Laptop iGPU** *(Intel Iris Xe, 1080p 85% / 2× MSAA)* | **Balanced Laptop / Desktop** *(Radeon 780M / Arc / GTX, 1080p / 4× MSAA)* | **Hard Office-PC Ceiling** | How Streaming Enforces the Cap |
| :--- | :---: | :---: | :---: | :--- |
| **Resident Hero Cat** (Masks, Comb, Eye, Skin, 12–24 Shells) | 12 MB | 18 MB | ≤ 20 MB | 1 shared 64-joint rig + 80 B `CatVisualGenome` (`08`, `14`) |
| **Shared PBR Trim Sheets** (8 Master Kits, `StreamedTexture2D`) | 24 MB *(mip-streamed)* | 38 MB *(full 2K)* | ≤ 42 MB | Shared across all 4 rooms — **0 MB duplicated** per room! |
| **Active Room Unique Props & Exterior Cards** | 6 MB | 10 MB | ≤ 12 MB | Evicted cleanly via `queue_free()` on room switch |
| **Active Room Tri-State Lightmaps + 2 IBL Cubemaps** | 5.5 MB | 6.5 MB | ≤ 8 MB | 1 room (`3× 1024² BC6H` + `2× 256² PMREM`) resident at once |
| **Active Meshes, Skinning & Instance Buffers** | 7.5 MB | 11.5 MB | ≤ 14 MB | Active room ~45–65k tris + cat ~21k tris |
| **Shadow Maps** (Sunbeam + Active Practical Lamp) | 6 MB (`1024²`) | 18 MB (`2048²`) | ≤ 20 MB | 1 Hz throttled update during sleep/loafing |
| **Swapchain + MSAA Render Targets + SSS/Post** | 68 MB | 110 MB | ≤ 115 MB | 1080p HDR RGBA16F + Depth32F |
| **D3D12 Driver / PSO / Staging Ring Overhead** | ~30 MB | ~32 MB | ≤ 35 MB | Shared trim materials keep PSO count tiny (<90 pipelines!) |
| **TOTAL ACTIVE VRAM (Full 4-Room V2 Game)** | **~159 MB** | **~244 MB** | **< 250 MB** | **Passes `< 250 MB` office-PC ceiling with zero compromise!** |

---

## 5. Starter & Upgrade Furniture Catalog (2026 USD Benchmarks & Catification Specs)

To integrate tightly with our realistic virtual-USD in-game economy (`12`), below are 24 flagship architectural & catification items anchored to real 2026 US retail prices, exact metric footprints, and `cat-core` behaviors:

| SKU | Item Name | Room Fit | 2026 US Price (USD) | Metric Size `(W × D × H)` m | Primary `CatFunctionTag` & Gameplay Bonus | Trim Sheet & Poly Budget |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| `FURN_01` | **Wide Shallow Ceramic Bowl** | Studio / Kitchen | \$14 | `0.17 × 0.17 × 0.04` | `FoodStation` (whisker-friendly `+0.12` comfort; zero chin-acne penalty) | `ceramic_metal`, 420 tris |
| `FURN_02` | **Whisper Ceramic Water Fountain** | Studio / Kitchen | \$42 | `0.22 × 0.22 × 0.14` | `WaterFountain` (flowing-water lure `+30%` hydration visits; gentle trickle foley) | `ceramic_metal`, 860 tris |
| `FURN_03` | **Tall Solid-Oak Sisal Scratcher** | Studio / Living | \$48 | `0.42 × 0.42 × 0.96` | `VerticalScratcher` (Wilson 2016 `≥90 cm` full-stretch signpost!) | `wood` + `cat_surfaces`, 740 tris |
| `FURN_04` | **Corrugated Wave Lounge Scratcher** | Any Floor | \$19 | `0.52 × 0.24 × 0.11` | `HorizontalScratcher` (satisfies floor-scratching preference + quick loaf pad) | `cat_surfaces`, 380 tris |
| `FURN_05` | **Fresh Delivery Cardboard Box** | Any Floor | \$0 *(Free w/ order!)* | `0.42 × 0.32 × 0.24` | `DeliveryBox` / `HidingCave` (high-novelty 20-min priority magnet; Vinke stress drop) | `cat_surfaces`, 280 tris |
| `FURN_06` | **Quilted Window-Sill Cushion** | Studio / Living / Bed | \$28 | `0.65 × 0.30 × 0.06` | `ElevatedPerch` (`softness 0.85`; adds window-perch `SunSurface`) | `fabric_trim`, 520 tris |
| `FURN_07` | **Heavy-Duty Window Hammock** | Studio / Sunroom | \$34 | `0.56 × 0.32 × 0.08` | `ElevatedPerch` (suction/bracket glass mount; high `elevation_safety 0.88`) | `wood` + `fabric_trim`, 780 tris |
| `FURN_08` | **Woven Oat Wool Area Rug** | Studio / Living | \$85 | `2.00 × 1.40 × 0.02` | `FloorRug` (`insulation 0.80`; primary drifting NOAA sunbeam baking canvas) | `fabric_trim`, 180 tris |
| `FURN_09` | **Bouclé Reading Armchair + Throw** | Studio / Living | \$210 | `0.86 × 0.88 × 0.84` | `ElevatedPerch` (`softness 0.94`; Focus-Mode corner perch + kneading) | `fabric_trim` + `wood`, 2,400 tris |
| `FURN_10` | **Pleated Linen Floor Lamp (2700K)** | Studio / Living | \$68 | `0.38 × 0.38 × 1.52` | Practical `2700K` `OmniLight3D` + backlit fabric SSS; auto-dusk switch | `fabric_trim` + `ceramic_metal`, 920 tris |
| `FURN_11` | **Concealed Oak-Slat Tidy Cabinet** | Studio / Bed Hall | \$115 | `0.78 × 0.50 × 0.56` | `TidyTray` (double-compartment privacy + clean top shelf; zero odor) | `wood_trim`, 1,100 tris |
| `FURN_12` | **Solid-Wood 3-Tier Cat Tree (1.65 m)** | Living / Sunroom | \$165 | `0.62 × 0.62 × 1.65` | `ElevatedPerch` + `HidingCave` + `VerticalScratcher` (3 height tiers + condo!) | `wood` + `cat_surfaces` + `fabric`, 2,850 tris |
| `FURN_13` | **Floating Oak Cat Shelf (Single)** | Living / Bed Wall | \$29 | `0.48 × 0.28 × 0.05` | `ElevatedPerch` (`28 cm` ergonomic depth, felt non-slip top; Superhighway node) | `wood` + `fabric_trim`, 360 tris |
| `FURN_14` | **6-Piece Cat Superhighway Wall Set** | Living Wall | \$119 | Modular (`3.0 m` span) | 3 steps + rope bridge + wall hammock + wall condo (instant multi-exit highway!) | `wood` + `cat_surfaces` + `fabric`, 2,900 tris |
| `FURN_15` | **Low Japandi Linen Sofa (3-Seater)** | Living Room | \$340 | `2.20 × 0.92 × 0.78` | `ElevatedPerch` (`3` seat cushions + backrest jump node + throw kneading) | `fabric_trim` + `wood`, 3,100 tris |
| `FURN_16` | **Cast-Iron Radiant Hearth / Fireplace** | Living Room | \$220 | `1.10 × 0.45 × 1.05` | `RadiantHeater` (`34–38 °C` cone; soft crackle foley; winter/rain magnet) | `plaster_tile` + `ceramic_metal`, 1,850 tris |
| `FURN_17` | **Butcher-Block Prep Station & Warmer** | Kitchen & Pantry | \$145 | `1.20 × 0.65 × 0.90` | Interactive meal-prep counter (`37–38 °C` wet-food warming + topper mixing) | `wood` + `ceramic_metal`, 1,650 tris |
| `FURN_18` | **Sunlit Platform Bed + Linen Duvet** | Cozy Bedroom | \$380 | `1.80 × 2.05 × 0.55` | `DuvetBed` (`softness 1.00`, morning wake-up kneading + `28 cm` under-bed cave!) | `wood` + `fabric_trim`, 2,950 tris |
| `FURN_19` | **Oak Wardrobe & Cat Apparel Vanity** | Cozy Bedroom | \$195 | `1.15 × 0.55 × 1.85` | `WardrobeMirror` (displays owned collars/bandanas/sweaters; try-on mirror cam) | `wood` + `ceramic_metal`, 1,920 tris |
| `FURN_20` | **Potted Wheatgrass Cat-Grass Planter** | Kitchen / Sunroom | \$14 | `0.18 × 0.18 × 0.22` | `CatGrassPot` (ASPCA-safe nibbling interaction; regrows over 5 days!) | `ceramic_metal` + `botanical`, 680 tris |
| `FURN_21` | **Cat-Safe Botanical Stand (3-Plant)** | Living / Sunroom | \$54 | `0.45 × 0.45 × 0.85` | Spider plant + Parlor palm + Calathea (100% ASPCA non-toxic aesthetic warmth) | `wood` + `botanical`, 1,640 tris |
| `FURN_22` | **Close-Mount Window Bird Feeder** | Sunroom Glass | \$26 | `0.24 × 0.16 × 0.20` | `BirdFeederLure` (mounted `≤ 0.5 m` outside glass — bird-safe `"ekekek"` trigger!) | `wood` + `ceramic_metal`, 620 tris |
| `FURN_23` | **Cedar Catio Sun-Bench & Rattan Rug** | Enclosed Sunroom | \$125 | `1.50 × 0.55 × 0.48` | `ElevatedPerch` + `FloorRug` (panoramic sun-basking + rain-watching deck) | `wood` + `cat_surfaces`, 1,240 tris |
| `FURN_24` | **Room Expansion Permits (V2 Unlocks)** | House Upgrades | \$450–\$750 *(or \$0 Sandbox)* | Unlocks Kitchen → Bedroom → Sunroom | Expands `HouseManifest` portal graph cleanly (`12` realistic saving goals!) | Unlocks room `.scn` & lightmaps |

---

## 6. Automated Architecture QC & Engineering Verification Gates

Extending our established 4K Vision-Model Critique Loop (`01`, `05`, `09`) to the multi-room house guarantees zero floating furniture, zero sunbeam misalignment, zero broken cat jumps, and zero VRAM leaks before anything ships to a player's Windows PC:

### 6.1 Pure-Rust `cat-core` Deterministic Unit & Property Tests (CI-Enforced)
1. **Dynamic Sunbeam Re-Clip Test:** Move `SunbeamRug` and `Armchair` to arbitrary `(x, z, yaw)` positions across 24 solar hours (`06:00`–`20:00`); assert that `RoomManifest` updates `SunSurface` overlap in `< 0.5 ms` and that the cat's chosen nap centroid lies strictly inside the visible window sunbeam polygon (`error < 0.02 m`).
2. **Cat Superhighway & Dead-End Graph Test:** Place 4 floating shelves at valid ergonomic steps (`Δy = 0.38 m`, `Δx = 0.34 m`) bridging `CatTree` to `WindowBench` → assert `superhighway_score >= 0.85` and `dead_end_count == 0`. Remove the exit shelf → assert dead-end detection flags cleanly and `superhighway_score` drops deterministically. Test cobby/senior breed agility filter rejects `Δy = 1.25 m` jumps while allowing Bengal/Abyssinian.
3. **Resource Separation & Catification Invariant Test:** Slide `WaterStation` next to `FoodMat` (`d = 0.25 m`) vs. across room (`d = 2.10 m`) vs. `TidyCorner` in separate room (`RoomId::CozyBedroom`); assert monotonic `resource_separation` increase and measurable hydration utility gain without ever triggering punishment/illness states.
4. **Cross-Room Portal & Offline Catch-Up Parity Test:** Run 72-hour offline 5-minute macro-ticks across all 4 rooms (`< 0.6 ms` total); verify the cat roams organically across portals (e.g., Bedroom morning wake-up → Kitchen breakfast → Sunroom midday bird chatter → Living Room golden-hour hearth), wet food decays in the Kitchen regardless of active room, and save size stays `<= 8 KB` inside `"CAT0"` + `BLAKE3` (`%APPDATA%\CatCompanion\saves\active.cat`).

### 6.2 Headless 4K House Visual QC Sheet (`--capture-house-qc`, `H1`–`H6`)
Rendered headlessly via Blender `5.2 LTS` Cycles & Godot `4.8` Mesa Lavapipe (`3840×2160`, 3×2 grid of `1280×1080` panels):
- **`H1` Starter Studio — Bright Afternoon:** Verifies warm `#F4EEE2` plaster, white-oak floor speculars, exact NOAA sunbeam alignment with the lounging cat, and contact AO grounding on every leg/bowl.
- **`H2` Starter Studio — Soft Rain + 2700K Night Lamp:** Audits procedural raindrop glass refraction, warm lamp SSS shade glow, and zero blown-out exposure.
- **`H3` Living Room — Decorate Mode Superhighway Overlay:** Verifies crisp amber jump arcs, green loop highlight, fireplace radiant glow, and bay-window framing.
- **`H4` Kitchen & Pantry — Meal-Prep & Separation:** Audits 3000K counter lighting, ceramic bowl scale relative to cat muzzle/whiskers, and visible separation to the fountain nook.
- **`H5` Cozy Bedroom — Morning Duvet & Wardrobe:** Audits morning golden sunbeam on linen duvet, under-bed hideout readability, and collar/sweater display clarity.
- **`H6` Enclosed Sunroom — Cat Grass & Bird Feeder:** Audits wraparound glass reflections, safe botanical readability, outdoor bird-feeder distance (`≤ 0.5 m`), and `"ekekek"` sightline.
- **Automated VRAM Eviction Soak (`--soak-room-swaps 40`):** Cycles `Living → Kitchen → Bedroom → Sunroom` 10× continuously under Godot 4.8 D3D12/Vulkan and asserts **peak active VRAM `< 250 MB`** and **post-swap VRAM drift `≤ 2 MB`** (proving zero leaked room lightmaps or orphaned `PackedScene` textures).

---

## 7. Primary Research & Technical References (Verified)

### Feline Ethology, Veterinary Welfare & Catification Science
1. **Ellis, S. L. H., Rodan, I., Carney, H. C., et al. (2013).** *AAFP and ISFM Feline Environmental Needs Guidelines.* Journal of Feline Medicine and Surgery, 15(3), 219–230 (`PMC11383066`). *(Five Pillars framework: safe places, multiple/separated key resources, predatory play, predictable human interaction, olfactory/sensory respect.)*
2. **Vinke, C. M., Godijn, L. M., & van der Leij, W. J. R. (2014).** *Will a hiding box provide stress reduction for shelter cats?* Applied Animal Behaviour Science, 160, 86–93. *(Randomized trial showing `p < 0.01` Cat-Stress-Score reduction on Days 3–4 and 11-day faster recovery.)*
3. **van der Leij, W. J. R., Selman, L. D. A. M., Vernooij, J. C. M., & Vinke, C. M. (2019).** *The effect of a hiding box on stress levels and body weight in Dutch shelter cats: a randomized controlled trial.* PLoS ONE, 14(10), e0223492 (`PMID: 31609987`). *(Hiding-box group reached low CSS steady state 7 days earlier.)*
4. **Ellis, J. J., Stryhn, H., & Cockram, M. S. (2021).** *Effects of the provision of a hiding box or shelf on the behaviour and faecal glucocorticoid metabolites of bold and shy cats housed in single cages.* Applied Animal Behaviour Science, 236, 105232. *(Lower FGM stress hormones + higher food intake with hiding boxes, strongest benefit in shy cats.)*
5. **Veterinary Evidence (2025).** *Thinking inside the box: do hiding boxes reduce the fear and stress of hospitalised cats?* (`PMC13011049`). *(Critical appraisal of 5 RCTs confirming moderate evidence of reduced CSS.)*
6. **Wilson, C., Bain, M., DePorter, T., Beck, A., Grassi, V., & Landsberg, G. (2016).** *Owner observations regarding cat scratching behavior: an internet-based survey.* Journal of Feline Medicine and Surgery, 18(10), 791–797 (`PMC11112215`, $n = 4{,}331$). *(Ideal upright post: woven rope/sisal, `≥ 3 ft / 90 cm` tall, multi-level, stable `1–3 ft` base.)*
7. **DePorter, T. L., & Elzerman, A. L. (2019).** *Common feline problem behaviors: Destructive scratching.* Journal of Feline Medicine and Surgery, 21(3), 235–243; **Zhang, L., & McGlone, J. J. (2019/2020)** on vertical vs. horizontal cardboard scratching substrate preferences.
8. **Rochlitz, I. (2005).** *A review of the housing requirements of domestic cats (Felis silvestris catus) kept in the home.* Applied Animal Behaviour Science, 93(1–2), 97–109. *(Vertical territory, elevated perches, hiding spaces, and spatial quality.)*
9. **Buffington, C. A. T., Westropp, J. L., Chew, D. J., & Bolus, R. R. (2006).** *Clinical evaluation of multimodal environmental modification (MEMO) in the management of cats with idiopathic cystitis.* JFMS, 8(4), 261–268; **Herron, M. E., & Buffington, C. A. T. (2010).** *Environmental enrichment for indoor cats.* Compendium, 32, E1–E5.
10. **Foreman-Worsley, R., & Farnworth, M. J. (2019).** *A systematic review of social and environmental factors and their implications for indoor cat welfare.* Applied Animal Behaviour Science, 220, 104841.
11. **Delgado, M., & Dantas, L. M. S. (2020).** *Feeding Cats for Optimal Mental and Behavioral Well-Being.* Veterinary Clinics of North America: Small Animal Practice (`PMC7415653`). *(Honest clinical nuance on bowl geometry, "whisker stress", and food/water separation choices.)*
12. **EFSA AHAW Panel (2023).** *Scientific and technical assistance on welfare aspects related to housing and health of cats and dogs* (`PMC10500269`) & **National Research Council (2006)** confirming feline thermoneutral zone **`30–38 °C`**.
13. **Smith, G. E., Chouinard, P. A., Lin, I., Tsoi, K. T., & Howell, T. J. (2021).** *"If I fits I sits": A citizen science investigation into illusory contour susceptibility in domestic cats.* Applied Animal Behaviour Science, 240, 105338.
14. **Galaxy, J., & Benjamin, K. (2014–2026).** *Catification* / *Catify to Satisfy* / *Total Cat Mojo* principles (Tree/Bush/Beach Dwellers, Cat Superhighway multi-exit routing, Base Camp & Territorial Signposts).
15. **ASPCA Animal Poison Control Center Plant Database (2026)** (Non-toxic indoor list: wheatgrass/oat cat grass, *Chlorophytum comosum* spider plant, *Chamaedorea elegans* parlor palm, *Calathea/Goeppertia*, *Nephrolepis exaltata* Boston fern; strictly excluding fatal true lilies *Lilium/Hemerocallis*, sago palms, and calcium-oxalate pothos/peace lilies) & **WildCare Bird-Window Collision Safety Guidelines** (feeders `≤ 0.5 m / 1.5 ft` or `≥ 9 m / 30 ft` from glass).

### Interior Architecture, Lighting & Godot 4.8 Technical Standards
16. **Godot Engine `4.8-stable` Official Documentation (Dec 2026):** `LightmapGI` indirect-only baking, `ReflectionProbe` blending, `AreaLight3D` rectangular window fill, `StreamedTexture2D` dynamic mipmap streaming (`.stex`), and `ResourceLoader.load_threaded_request()` asynchronous scene streaming (`docs.godotengine.org/en/4.8/`).
17. **Internal Project Architecture Specifications:** `03-cat-ai-brain-and-motion-architecture.md` (`RoomManifest`, NOAA/Spencer solar projection, 5-min macro-tick catch-up), `04-windows-rust-engine-and-graphics.md` (Godot `4.8` + `gdext v0.5.6` VRAM & power governor, tri-state BC6H lightmaps, purr DSP), `07`/`08` (Breed behavior & visual genomes), and `crates/cat-core/src/room.rs` (Prototype-0 `RoomAnchorId` & `SolarState` contract).
18. **Cozy Interior & Real-Time Shader Standards:** Japandi 5-layer warm neutral palette & `2700K`/`3000K` residential lighting guides; glTF 2.0 `gltfpack` Meshopt + KTX2 UASTC/BC7 trim-sheet memory budgeting; procedural UV heightfield raindrop glass shaders for Godot 4.
