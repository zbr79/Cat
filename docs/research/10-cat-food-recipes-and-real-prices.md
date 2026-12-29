# Cat Food, Kitchen Meal-Prep Recipes, Toxic Hazards & Real 2026 US Prices

> **Purpose:** Evidence-backed culinary, nutritional, toxicology, and US retail pricing encyclopedia for our desktop cat companion — answering three core design questions for non-cat-owners and engineers alike: *(1) What do real cats actually love to eat, and what does it genuinely cost in 2026 US dollars? (2) How do we turn homemade cat toppers, warming rituals, and kitchen safety into cozy, educational gameplay without ever encouraging harmful DIY diets? (3) How do individual cats develop texture/protein preferences, flavor fatigue, and meal rituals — expressed as a compile-ready pure-Rust `cat-core` catalog schema?*
>
> **Alignment:** Fully reconciled with [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md) (§4 feeding & hydration), [`03-cat-ai-brain-and-motion-architecture.md`](./03-cat-ai-brain-and-motion-architecture.md) (4.2 kg adult indoor baseline: `225 kcal/day`, `200 mL/day` moisture-coupled ODE), [`07-cat-breeds-coats-and-behavior-catalog.md`](./07-cat-breeds-coats-and-behavior-catalog.md) (launch breed profiles & `QuirkTag`s), and the virtual `$USD` integer-cents economy designed in `12-in-game-economy-online-shopping-and-usd-budget.md`.
>
> **Evidence Discipline:** Every scientific and retail pricing claim carries an explicit confidence tag: **`HIGH`** (peer-reviewed feline study, official veterinary/FDA/ASPCA/AAFCO standard, or verified December 2026 US retail listing), **`MED`** (replicated veterinary consensus or multi-retailer range synthesis), or **`LOW`** (plausible game-design calibration where controlled feline trials remain sparse).

---

## 1. Feline Taste & Nutrition Science: Why Cats Love What They Love

If you have never lived with a cat, feline eating habits can seem baffling: she will ignore a warm frosted cupcake on the counter, race across three rooms at the soft *click* of a tuna can pull-tab, reject cold pâté straight from the refrigerator, and politely scrape the bare floor beside leftovers as if burying treasure. Every one of those quirks stems directly from **obligate carnivore biochemistry** (*Felis catus* descended from desert ambush-predators *Felis lybica*).

### 1.1 Five Sensory & Metabolic Laws That Govern Feline Appetite

| Biological Law | Evidence | Peer-Reviewed Mechanism | Gameplay Consequence |
| :--- | :---: | :--- | :--- |
| **1. Genetic Sweet-Taste Blindness** | `HIGH` | **Li et al. (2005, *PLOS Genetics*)** proved feline `Tas1r2` carries a 247-bp exon-3 microdeletion and premature stop codons — an unexpressed pseudogene. Cats literally **cannot taste sugar**. *(If a cat licks ice cream or yogurt, she is tasting fat and amino acids, not sweetness.)* | Sweet human pastries have `0.0` feline appeal; dairy triggers lactose-safety education instead of delight. |
| **2. Tuna-Tuned Umami Receptors** | `HIGH` | **McGrane et al. (2023, *Chemical Senses*, 48:bjad026)** showed cats express a functional `Tas1r1/Tas1r3` umami heterodimer with a uniquely inverted binding mechanism: **purine nucleotides** (especially **inosine monophosphate, IMP**) activate the receptor *first*, and amino acids like **L-histidine** strongly amplify it. Tuna and fresh animal tissues are extraordinarily rich in both IMP and L-histidine. | Explains why tuna, sardines, salmon, organ meats, and Churu-style meat purees score at the very top of feline palatability. |
| **3. Prey-Warm Temperature Peak (`37–38°C`)** | `HIGH` | **Eyre et al. (2022, *J. Vet. Behav.*, 47:86–92)** offered cats wet food at **6°C (chilled), 21°C (room temp), and 37°C (fresh prey body temp)**. Cats overwhelmingly preferred **`37°C > 21°C > 6°C`**; gas chromatography confirmed warming shifted **11 of 15 volatile aroma classes** (palatability drops again above `40°C`; Edney, 1973). | Warming wet pâté or adding warm bone broth to `37–38°C` blooms aroma and flips reluctant sniffing into eager purr-eating! |
| **4. Instinctive Carnivore Macronutrient Target** | `HIGH` | **Hewson-Hughes et al. (2011, *J. Exp. Biol.*, 214:1039–1051; 2013)** let adult domestic cats self-select across macronutrient ratios and found a tight biological target of **~52% protein, ~36% fat, and ~12% carbohydrate** (by energy), closely mirroring feral whole-prey diets. | High-meat wet foods, organ-rich shreds, and high-protein kibbles naturally score higher in sustained satiety and palatability. |
| **5. Desert-Predator Hydration Deficit on Dry Food** | `HIGH` | **Buckley et al. (2011, *Br. J. Nutr.*)** proved cats fed dry kibble (`~6–10%` moisture) have too weak a free-drinking thirst drive to match the total hydration of cats eating wet food (`~73–82%` moisture). | Directly powers `cat-core`'s moisture-coupled ODE (`03` §1.2B): wet food supplies `~75–95%` of daily water automatically, while dry kibble makes a clean water fountain essential. |

### 1.2 Obligate Nutrient Minimums (AAFCO Adult Maintenance vs. Homemade Risk)

Unlike omnivorous humans and dogs, cats permanently lack enzymatic pathways to synthesize several vital nutrients from plant precursors (**Zoran, 2002, *JAVMA*; Merck Veterinary Manual, 2024; AAFCO Cat Food Nutrient Profiles** [`HIGH`]):

| Essential Nutrient | AAFCO Adult Maintenance Min *(Dry Matter)* | Why Cats Cannot Live Without It | Real-World Failure Risk in Unbalanced DIY Food |
| :--- | :--- | :--- | :--- |
| **Crude Protein** | **26.0% DM** *(30% growth)* | Permanently active hepatic gluconeogenesis burns protein continuously for glucose. | Muscle wasting, dull coat, lethargy. |
| **Crude Fat & Arachidonic Acid** | **9.0% DM** *(0.02% arachidonic)* | Cats lack delta-6-desaturase to convert plant linoleic acid into animal arachidonic acid. | Reproductive/skin inflammation and poor coat luster. |
| **Taurine** *(Dry vs. Canned!)* | **0.10% DM** *(extruded dry)* / **0.20% DM** *(canned wet)* | Mandatory for bile-acid conjugation, retinal photoreceptors, and heart muscle. **Canning doubles the requirement** because Maillard heat-browning and gut-microbial degradation reduce bioavailable taurine. | **Dilated cardiomyopathy (DCM)** and irreversible **feline central retinal degeneration (blindness)**. |
| **Calcium & Phosphorus** | **0.60% Ca / 0.50% P DM** *(ideal Ca:P ≈ `1.1:1–1.4:1`)* | Skeletal density, nerve signaling, and kidney mineral balance. Plain boneless meat has a severe **1:15 to 1:20 Ca:P inversion**! | **Nutritional secondary hyperparathyroidism** (rubber jaw, fragile/fracturing bones). |
| **Preformed Vitamin A & Niacin** | **3,332 IU/kg Vit A** / **60 mg/kg Niacin DM** | Cats cannot convert plant β-carotene into Vitamin A or tryptophan into niacin — yet excess liver causes Vitamin A toxicity! | Blindness/skin lesions (too little) or painful spinal bone fusion (too much liver). |
| **Thiamine (Vitamin B1)** | **5.6 mg/kg DM** | Heat-labile vitamin destroyed by overcooking, sulfite preservatives, or raw-fish **thiaminase**. | Acute neurological collapse, ventroflexion of neck, seizures. |
| **Choline** | **240 mg/100 g DM** *(AAFCO 2025; NRC 204)* | Liver lipid transport and neurotransmitter synthesis; **#1 most deficient nutrient** (`89.7%`) in homemade cat recipes (Wilson et al., 2019). | Hepatic lipidosis risk and impaired fat metabolism. |

### 1.3 Our Reference Adult Indoor Cat Daily Energy & Water Budget (`cat-core` Unified Baseline)

Aligned directly with `02` (§4.2) and `03` (§1.2) using **NRC (2006) / WSAVA (2020) / AAHA** veterinary equations [`HIGH`]:
- **Reference Cat:** Healthy neutered adult indoor cat, **`4.2 kg` (~9.25 lb)** (adult typical range `4.0–4.5 kg`).
- **Resting Energy Requirement:** $\text{RER} = 70 \times 4.2^{0.75} \approx \mathbf{205\text{ kcal/day}}$.
- **Indoor Maintenance Energy Requirement:** $\text{MER} \approx 1.1 \times \text{RER} = \mathbf{225\text{ kcal/day}}$ *(scales across `198–260 kcal/day` for `4.0–4.5 kg` sedentary-to-active indoor adults)*.
- **Daily Water Requirement:** **`~200 mL/day`** (`~45–55 mL/kg/day`, roughly `1 mL` water per `1 kcal` ME).
- **Daily Treat & Topper Cap (WSAVA / Tufts Cummings Veterinary Nutrition):** Strictly **`≤ 10%` of daily calories** — i.e., **`≤ 22 kcal/day`** — so unbalanced treats or homemade toppers never dilute essential vitamins, taurine, or mineral ratios.

---

## 2. What Cats Actually Love to Eat: Complete Commercial Catalog & Real 2026 US Prices

All retail prices below were verified against live **December 2026 US online pet retail listings** (Chewy, Walmart, Target, and Petco [`HIGH`]) and converted into exact per-can, per-pouch, per-pound, and per-day USD costs for a single `225 kcal/day` adult indoor cat. In-game store items use original cozy brand names inspired directly by these real-world tiers and price points so players experience an authentic US household pet budget.

### 2.1 Commercial Wet Food Catalog (Real 2026 US Retail Prices)

Wet food is the centerpiece of feline mealtime joy because it combines **prey-like `75–86%` moisture**, intense meat/fish aroma, and distinct textures that real cats form passionate lifelong opinions about:
- **Classic Pâté (Smooth Loaf):** Calorie-dense (`~85–110 kcal / 3 oz`), low-carb, ideal for warming with a splash of warm water or bone broth into a velvety "pâté soup."
- **Shredded / Flaked in Broth or Consommé:** Visually recognizable real muscle fibers (chicken breast, tuna flakes, sardine cutlets) in clear hydrating broth (`82–86%` moisture; lighter calories `~55–75 kcal / 3 oz`).
- **Minced / Cuts / Morsels in Gravy:** Tender bite-sized meat morsels coated in savory sauce — favorite of "gravy lickers" who often lick the sauce clean first and return for the chunks later!
- **Velvet Mousse / Puree:** Ultra-silky whipped texture beloved by gentle lickers and senior cats.
- **Supplemental Broths / Bisques:** Hydrating 1.4-oz lickable pouches (`~88–90%` moisture, `~16–20 kcal`) — **labeled "for supplemental feeding only"** (never a complete sole diet!).

| Tier & Format | Real 2026 US Reference Product | Texture & Protein(s) | Pack Size & Verified Dec 2026 US Price | Exact Unit Price (USD) | Est. kcal / Unit | Moisture % | Hydration Ratio (`mL/kcal`) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Everyday** *(5.5-oz can)* | **Friskies Classic Pâté / Extra Gravy / Indoor** | Pâté or shreds in gravy *(Chicken, Turkey, Ocean Whitefish, Salmon)* | 24-pack **\$19.97–\$19.98**; 40-pack **\$32.76** *(Chewy)* | **\$0.82–\$0.83** | 155–185 *(pâté)* / 120–145 *(gravy)* | 78–82% | 0.72–1.02 |
| **Everyday** *(3-oz can)* | **Fancy Feast Classic Pâté / Grilled** | Smooth pâté or grilled cuts *(Chicken & Liver, Savory Salmon, Beef, Turkey)* | 24-pack **\$22.86–\$23.04** *(Chewy)*; single **\$0.86–\$0.96** *(Walmart)*; 30-pack Grain-Free **\$33.88** | **\$0.86–\$1.13** *(typical \$0.95)* | **88–91** *(pâté)* / 68–75 *(grilled)* | 78–80% | 0.74–0.96 |
| **Everyday** *(1.4-oz pouch)* | **Fancy Feast Broths** *(Supplemental Topper)* | Clear or creamy broth *(Wild Salmon & Whitefish, Tuna, Chicken)* | 16-pack **\$16.99–\$20.43**; 12-pack **\$13.29** *(Chewy)* | **\$1.06–\$1.28** | 16–20 *(topper only)* | 88–90% | ~2.00 |
| **Everyday** *(2.6-oz twin tray)* | **Sheba Perfect Portions** *(two 1.3-oz snap halves)* | Smooth pâté or cuts in gravy *(Salmon, Trout, Tuna, Chicken, Turkey, Beef)* | 12-pack **\$14.46**; 24-pack **\$27.96–\$30.56** *(Chewy)* | **\$1.17–\$1.27** *(\$0.60/half)* | 65–76 *(twin)* / 33–38 *(half)* | 78–82% | 0.82–0.92 |
| **Mid-Tier** *(3-oz can)* | **Weruva Classic Paw Lickin' Chicken** | Hand-shredded white chicken in light gravy | 24-pack **\$34.43** *(Chewy)* | **\$1.43** | 62 | 84% | 1.15 |
| **Mid-Tier** *(2.8-oz can)* | **Tiki Cat Aloha Friends** | Flaked tuna with pumpkin / calamari / shrimp in broth | 12-pack **\$18.13** *(Chewy)* | **\$1.51** | 58–64 | 83% | 1.07 |
| **Mid-Tier** *(2.8-oz pouch)* | **Weruva B.F.F. OMG! Gravy Pouches** | Minced shreds in rich gravy *(Tuna, Salmon, Chicken, Duck)* | 12-pack **\$18.64–\$20.99** *(Chewy)* | **\$1.55–\$1.75** | 55–68 | 84% | 1.05 |
| **Mid-Tier** *(3-oz can)* | **Wellness Complete Health Tasty Textures** | Pâté / minced / sliced *(Salmon, Tuna & Chicken)* | 12-pack **\$19.99** *(Chewy)* | **\$1.67** | 75–92 | 78–82% | 0.80 |
| **Mid-Tier** *(2.8-oz / 6-oz can)* | **Tiki Cat Grill Sardine Cutlets** | Whole flaked **sardine** cutlets in fish consommé | 2.8-oz 12-pack **\$20.40**; 6-oz 8-pack **\$20.32** *(Chewy)* | **\$1.70** *(2.8 oz)* / **\$2.54** *(6 oz)* | 72 *(2.8 oz)* / 154 *(6 oz)* | 82% | 0.91 |
| **Mid-Tier** *(3-oz can)* | **Purina Pro Plan Complete Essentials** | Classic pâté or chunks in gravy *(Chicken, Turkey, Ocean Whitefish & Tuna)* | 24-pack **\$42.72** *(Chewy)* | **\$1.78** | 85–98 | 78–80% | 0.74 |
| **Mid-Tier** *(3-oz can)* | **Instinct Flaked Duck / Chicken in Gravy** | Flaked real **duck** or chicken morsels in gravy | Chicken 24-pack **\$34.99**; Duck 24-pack **\$42.99** *(Chewy)* | **\$1.46–\$1.79** | 72–82 | 82% | 0.90 |
| **Mid-Tier** *(2.8-oz can / pouch)* | **Tiki Cat Luau / Velvet Mousse** | Shredded chicken/egg consommé or silky **velvet mousse** | 12-pack cans **\$24.97**; 24-pack mousse pouches **\$49.93** *(Chewy)* | **\$2.08** | 60–74 | 81–84% | 0.95 |
| **Mid-Tier** *(2.8-oz / 5.5-oz can)* | **Tiki Cat After Dark** *(Shredded & Pâté+)* | Finely shredded or pâté + **real chicken/duck organ meats** *(heart, liver, gizzard)* | 2.8-oz 12-pack **\$25.70**; 5.5-oz 8-pack **\$27.66** *(Chewy)* | **\$2.14** *(2.8 oz)* / **\$3.46** *(5.5 oz)* | **59–66** *(2.8 oz)* / **116–128** *(5.5 oz)* | 82–84% | 1.05 |
| **Mid-Tier** *(3-oz can)* | **Royal Canin Indoor Adult Morsels in Gravy** | Precision-textured soft morsels in savory gravy | 24-pack **\$52.56** *(Chewy)* | **\$2.19** | 76–82 | 80% | 0.86 |
| **Premium** *(3-oz / 5.5-oz can)* | **Wellness CORE Grain-Free Pâté** | High-protein smooth pâté *(**Turkey & Duck**, Salmon/Herring, Indoor Chicken)* | 3-oz 12-pack **\$28.32**; 5.5-oz 24-pack **\$47.76–\$82.15** *(Chewy)* | **\$2.36** *(3 oz)* / **\$1.99–\$3.42** *(5.5 oz)* | 96–112 *(3 oz)* / 176–205 *(5.5 oz)* | 78% | 0.65 |
| **Premium** *(5.5-oz can)* | **KOHA Limited Ingredient Duck Pâté** | Single-protein **duck** pâté *(no gums/carbs)* | 24-pack **\$71.76** *(Chewy)* | **\$2.99** *(5.5 oz)* | 170–185 | 78% | 0.68 |
| **Premium** *(3-oz / 6.5-oz can)* | **ZIWI Peak Air-Dried / Peak-Meat Pâté** | Ultra-dense ~92% meat/organs/green-lipped mussel *(Lamb, Venison, Chicken, Beef, Mackerel)* | 3-oz 6-pack **\$16.36–\$19.98**; 6.5-oz 12-pack **\$64.98–\$70.75** *(Chewy)* | **\$2.73–\$3.33** *(3 oz)* / **\$5.42–\$5.90** *(6.5 oz)* | **91–102** *(3 oz)* / **185–222** *(6.5 oz)* | 78% | 0.70 |
| **Premium Novel** *(5.5-oz can)* | **Instinct LID Real Rabbit / KOHA Rabbit** | Hypoallergenic single-protein **rabbit** pâté | Instinct 12-pack **\$49.08**; KOHA 24-pack **\$96.76** *(Chewy)* | **\$4.03–\$4.09** *(5.5 oz; ~\$2.25/3 oz)* | 165–180 | 78% | 0.70 |

> **Pricing Band Verification (`HIGH`):** Real December 2026 3-oz single-can/pouch averages land squarely at **Everyday \$0.85–\$1.30**, **Mid-Tier \$1.45–\$2.20**, and **Premium \$2.30–\$3.45** (with larger 5.5-oz to 6.5-oz gourmet and novel-protein rabbit/venison cans spanning **\$2.99–\$5.90**, typically split cleanly into two meals!). Notice also that **Sheba twin trays** (\$0.60 per 1.3-oz snap half) and **Friskies 5.5-oz cans** (\$0.82/can) represent the two opposite extremes of real-world household convenience vs. budget efficiency.

### 2.2 Commercial Dry Kibble Catalog (Real 2026 US Bag Sizes & Daily Cost)

Dry kibble (`8–10%` moisture, `~3,450–4,160 kcal/kg`) stays crisp in a bowl for 12–24 hours, enabling authentic **10–20 tiny mouse-sized grazing nibbles per day** (`~15–30 kcal` each; Bradshaw, 2006) — while placing nearly all hydration demand on the cat's water bowl or ceramic fountain (`03` §1.2B).

**The Calorie-Density Surprise (`HIGH`):** Budget kibbles cost far less per pound, yet high-protein premium kibbles pack **20–30% more calories per gram** (`4,120–4,160 kcal/kg` for ORIJEN vs. `3,515 kcal/kg` for Hill's Indoor), so a cat eats *less* by weight every day — compressing the real daily cost gap!

| Kibble Tier | Real 2026 US Reference Product | Bag Size & Verified Dec 2026 Price *(Chewy)* | Price / lb (USD) | Verified Calorie Density | Grams / Day *(for 225 kcal)* | Exact Cost / Day *(100% Dry)* | Bag Longevity *(1 Cat)* |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Everyday Value** | **Friskies Tender & Crunchy / Surfin' & Turfin'** | 16-lb bag **\$15.58** | **\$0.97/lb** | ~3,450 kcal/kg *(~360 kcal/cup)* | ~65 g *(0.144 lb)* | **\$0.14/day** | ~111 days |
| **Everyday Value** | **Purina Cat Chow Complete** | 20-lb bag **\$24.38** | **\$1.22/lb** | ~3,650 kcal/kg *(~390 kcal/cup)* | ~62 g *(0.136 lb)* | **\$0.17/day** | ~147 days |
| **Everyday-Mid Indoor** | **Purina ONE +Plus Indoor Advantage** *(Turkey / Salmon)* | 7-lb **\$17.97**; 16-lb **\$34.48** | **\$2.16–\$2.57/lb** | ~3,750–3,980 kcal/kg *(~380–414 kcal/cup)* | ~59 g *(0.130 lb)* | **\$0.28–\$0.33/day** | 54–123 days |
| **Vet-Formulated Indoor** | **Hill's Science Diet Adult Indoor Chicken** | 15.5-lb **\$63.99** *(Senior 7+ \$64.99)* | **\$4.13/lb** | **3,515 kcal/kg** (**319 kcal/cup**) | ~64 g *(0.141 lb)* | **\$0.58/day** | ~110 days |
| **Vet-Formulated Indoor** | **Royal Canin Indoor Adult** | 3-lb **\$23.99**; 15-lb **\$67.99** | **\$4.53–\$8.00/lb** | ~3,750 kcal/kg *(~340 kcal/cup)* | ~60 g *(0.132 lb)* | **\$0.60–\$1.06/day** | 23–114 days |
| **Functional Allergen-Safe** | **Purina Pro Plan LiveClear** *(Anti-Fel d 1 IgY)* | 7-lb **\$39.58** | **\$5.65/lb** | ~4,000 kcal/kg *(~425 kcal/cup)* | ~56 g *(0.124 lb)* | **\$0.70/day** | ~56 days |
| **Freeze-Dried Raw-Coated** | **Stella & Chewy's Raw Coated** *(Chicken / Salmon)* | 5-lb **\$27.99**; 10-lb **\$37.97–\$39.97** | **\$3.80–\$5.60/lb** | ~4,050 kcal/kg *(~455 kcal/cup)* | ~56 g *(0.122 lb)* | **\$0.47–\$0.69/day** | 41–82 days |
| **High-Protein Grain-Free** | **ORIJEN Original Cat** *(85% animal ingredients)* | 4-lb **\$32.99**; 12-lb **\$75.99** | **\$6.33–\$8.25/lb** | **4,120–4,160 kcal/kg** (**515–541 kcal/cup**) | ~54 g *(0.120 lb)* | **\$0.76–\$0.99/day** | 33–100 days |

> **Freshness Tip for Non-Cat-Owners (`MED`):** Although a 16-lb bag looks cheapest per pound, a single adult cat eating a mixed diet takes **4–6 months** to finish 16 lbs — during which open kibble fats oxidize and go stale! Real cat owners with one cat usually buy **3–7 lb bags** (`~4–8 weeks` fresh) and store them inside an airtight container inside the original lined bag.

### 2.3 High-Value Treats, Hydration Toppers & Botanical Enrichment (2026 US Prices)

Treats are **social-bonding and enrichment rocket fuel** — used to reward trust milestones, coax a shy Russian Blue down from a bookshelf, or dust over a picky cat's meal — always governed by the veterinary **`≤ 10%` daily calorie rule (`≤ 22 kcal/day`)**.

| Treat / Enrichment Class | Real 2026 US Reference Product | Verified Dec 2026 US Price | Exact Unit / Serving Cost | kcal & Moisture / Serving | Science-Backed Cat Delight Mechanism |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Lickable Puree Tubes** *(Gold-Standard Bonding Treat!)* | **Inaba Churu** *(0.5-oz / 14 g tube — Tuna, Chicken, Salmon, Scallop)* | 20-ct **\$10.98**; 50-ct tub **\$34.67–\$36.99** *(Chewy)*; Caru 4-ct **\$2.99** | **\$0.55–\$0.75 / tube** | **6 kcal** · **91% moisture** (`~12.7 mL` water!) | Extreme IMP/L-histidine umami hit + hand-fed eye contact + zero guilt (`6 kcal` = `<3%` daily kcal!). |
| **Freeze-Dried Whole Minnows** | **Vital Essentials Minnows** *(single-ingredient raw freeze-dried)* | 0.5-oz **\$6.47**; 1-oz **\$10.99** *(Chewy)* | **\$0.24–\$0.31 / minnow** | ~3–4 kcal · <5% moisture | Crisp whole-prey crunch + potent marine scent; easily crumbled into **"magic topper dust."** |
| **Freeze-Dried Chicken Hearts** | **Vital Essentials Chicken Hearts** *(single-ingredient organ)* | 0.8-oz **\$6.47–\$7.99** *(Chewy)* | **\$0.30–\$0.45 / heart** | ~6–8 kcal · <5% moisture | Naturally dense in **taurine** & iron; dense chewy-crunchy texture cats bat like prey before eating. |
| **Freeze-Dried Meat / Salmon Cubes** | **PureBites** *(Chicken Breast or Wild Salmon)* | Chicken 1.09-oz **\$5.99** / 2.3-oz **\$12.99**; Salmon 2-oz **\$12.99**; Topper 2.4-oz **\$9.99** | **\$0.15–\$0.25 / serving** *(3 cubes)* | ~5–8 kcal · <5% moisture | Zero fillers; lightweight cubes ideal for treat-tossing chase play or crumbling over warmed pâté. |
| **Crunchy Pocket Treats** | **Temptations Classic** *(Chicken, Salmon, Catnip Fever)* | 16-oz tub **\$7.96–\$7.97**; 30-oz **\$14.96** *(Chewy)* | **\$0.05–\$0.07 / serving** *(5 treats)* | **<2 kcal / treat** (~10 kcal/5 pcs) | Hard crunchy shell + soft savory center; legendary acoustic **"shaken tub recall"** cue! |
| **Crunchy Dental Treats** | **Feline Greenies Dental** *(VOHC-accepted tartar control)* | 4.6-oz **\$5.48**; 9.75-oz tub **\$10.98–\$10.99** *(Chewy/Target)*; 21-oz **\$22.98** | **\$0.10–\$0.14 / serving** *(6 treats)* | **<2 kcal / treat** (~1.4 kcal each) | Porous kibble geometry mechanically scrapes plaque off carnassial teeth during sideways chewing. |
| **Pet-Safe Bone Broth Topper** | **Caru Chicken/Beef Bone Broth** / **Brutus Broth** *(No Onion/Garlic/Salt)* | Caru 17.6-oz **\$5.49–\$6.99** *(Chicken)* / **\$11.99** *(Beef)*; Brutus 16-oz **\$5.99** / 32-oz **\$9.99** | **\$0.35–\$0.55 / 1-oz splash** | ~4–6 kcal · **96% moisture** (`~29 mL` water!) | Warmed to `37°C`, turns dry kibble or cold pâté into a fragrant hydrating soup with collagen/glycine aroma. |
| **Fresh Cat Grass** *(Wheat / Oat / Barley)* | **Oat Garden Kit / Chewy Made Kit / Pet Greens Live Pot** | Grow kit **\$4.39–\$8.49** *(Chewy)*; 8-oz seed refill **\$8.99**; Ceramic kit **\$24.99**; Live pot **\$5–\$10** | **\$4.50–\$8.50 / pot** *(lasts 2–3 weeks)* | ~1–2 kcal *(insoluble fiber)* | **Hart et al. (2021, *Animals*, $n=1{,}021$)** [`HIGH`]: `71%` of healthy cats eat grass normally (ancestral gut-motility/parasite reflex, *not* because they feel sick!). |
| **Organic Catnip & Silvervine** | **Yeowww! Organic Catnip (1 oz)** / **Silvervine Chew Sticks** | Catnip 1-oz **\$5.27**; Banana toy **\$6.84–\$7.93**; Silvervine 3–6 ct **\$7.19–\$8.99**; 30-ct **\$13.99** | **\$0.20 / pinch** *(catnip)*; **\$0.47–\$1.50 / stick** | `0 kcal` *(olfactory enrichment)* | **Bol et al. (2017, *BMC Vet. Res.*, $n=100$)** [`HIGH`]: **`68%`** respond to catnip vs. **`79–80%`** to silvervine! **Uenoyama et al. (2021, *Sci. Adv.*)** proved iridoids (`nepetalactol`) activate mu-opioid euphoria *and* repel mosquitoes! |

### 2.4 Realistic Monthly & Annual US Food Cost Breakdown (1 Adult Indoor Cat, 2026 USD)

To keep our in-game virtual `$USD` wallet (`12`) completely grounded in reality, here is the exact bottom-up cost of feeding **one `4.2 kg` adult indoor cat (`225 kcal/day`)** in the United States in 2026, benchmarked against the **American Pet Products Association (APPA) 2026 Cat Report** [`HIGH`], which recorded a national average US cat-food spend of **\$337.53/year** (~**\$28.13/month**, blended across dry-heavy and mixed feeders):

| Household Feeding Profile | Daily Menu Example (`~225 kcal/day`) | Base Food / Day | Base Food / Month | Treats & Enrichment / Month | **Total Monthly USD** | **Total Annual USD** | Hydration Quality |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1. Budget Dry-Only** *(Pantry Minimum)* | ~62–65 g Friskies / Cat Chow dry + clean fountain | \$0.14–\$0.17 | \$4.25–\$5.15 | \$4.00–\$6.00 *(Temptations + catnip)* | **\$8.25–\$11.15** | **\$99–\$134** | Low dietary water *(fountain critical)* |
| **2. Everyday Mixed *(Cozy Game Default)*** | **1 × 3-oz Fancy Feast Classic Pâté** (~90 kcal, \$0.95) + **35 g Purina ONE Indoor dry** (~135 kcal, \$0.19) | \$1.14 | \$34.20 | \$8.00–\$12.00 *(3× Churu/wk + Greenies + grass)* | **\$42.20–\$46.20** | **\$506–\$554** | Balanced *(cozy meal ritual + daytime grazing)* |
| **3. Mid-Tier Mixed** *(Health-Conscious)* | **1 × 3-oz Purina Pro Plan or Weruva** (~75–90 kcal, \$1.45–\$1.78) + **38 g Hill's / Stella Raw-Coated dry** (~140 kcal, \$0.35) | \$1.80–\$2.13 | \$54.00–\$63.90 | \$12.00–\$16.00 *(Churu + freeze-dried + broth)* | **\$66.00–\$79.90** | **\$792–\$959** | High *(diverse proteins + broth boosts)* |
| **4. All-Wet Everyday** *(Max Value Hydration)* | **1.4 × 5.5-oz Friskies Pâté** (\$1.17) OR **2.5 × 3-oz Fancy Feast Pâté** (\$2.38) | \$1.17–\$2.38 | \$35.10–\$71.40 | \$8.00–\$12.00 | **\$43.10–\$83.40** | **\$517–\$1,001** | Optimal (`~78%` moisture every meal) |
| **5. Gourmet All-Wet + Toppers** *(Splurge Tier)* | **2.5–3 × 2.8-oz Tiki Cat After Dark** (\$5.35–\$6.42) OR **1.2 × 6.5-oz ZIWI Peak** (\$6.50) OR **1.3 × 5.5-oz Wellness CORE / Rabbit** (\$4.10–\$5.30) | \$4.10–\$6.50 | \$123.00–\$195.00 | \$18.00–\$25.00 *(minnows, hearts, broth, grass)* | **\$141.00–\$220.00** | **\$1,692–\$2,640** | Optimal + peak umami novelty |

> **Economy Design Link (`12`):** The **Everyday Mixed** diet (**~\$42–\$46/mo**) plus treats sits right inside a cozy, realistic US budget — letting players effortlessly keep their cat well-fed on a realistic weekly virtual stipend while making a gourmet **\$5.42 ZIWI Peak feast** or **\$4.09 novel-protein rabbit pâté** feel like a genuine, earned Sunday-dinner celebration!

---

## 3. Making Food at Home: Interactive Kitchen Meal-Prep Gameplay & Toxicology Guide

One of the deepest joys of living with a cat is stepping into the kitchen — warming her breakfast pâté so the aroma blooms, splashing warm chicken bone broth over shreds, poaching a bite of unseasoned salmon while she weaves around your ankles, or crumbling a freeze-dried minnow like "cat parmesan" over dinner. At the same time, **real-world feline nutrition is unforgiving of amateur homemade diets and common human kitchen ingredients**. Our Kitchen Meal-Prep system turns both truths into tactile, cozy, scientifically accurate gameplay.

### 3.1 Interactive Kitchen Flow (Zero-Grind 15–45 Second Cozy Rituals)

```mermaid
flowchart LR
    Pantry["Pantry and Fridge\nCommercial Cans, Pouches,\nDry Kibble, Raw Groceries"] --> Safety{"Cat-Safe Kitchen Guard\nAllium, Chocolate, Lily,\nGrape, Dairy, Raw Check"}
    Safety -->|"Toxic Item Inspected"| Edu["Cozy Educational Card\nReal Vet Toxicology Fact\nZero Harm to Cat + Badge"]
    Safety -->|"Cat-Safe Ingredient"| Prep["Interactive Kitchen Station\n1. Warm Pate (37-38 C)\n2. Poach / Steam Unseasoned\n3. Pour Warm Bone Broth\n4. Crumble Freeze-Dried Dust\n5. Vet-Balanced Completer"]
    Prep --> Bowl["Wide Shallow Ceramic Dish\nTemp, Moisture mL, Aroma,\nComplete-Nutrition Check"]
    Bowl --> Cat["Cat Sniff-Audit and Eating\nPalate Match + Novelty +\nTemp Bloom -> Purr & Satiety"]
```

### 3.2 Five Playable Safe Kitchen Rituals (Authentic Real-World Prep Physics)

All five rituals follow **USDA safe cooking temperatures** and the **WSAVA `≤ 10%` topper cap** [`HIGH`]:

| # | In-Game Kitchen Ritual | Step-by-Step Real-World Prep Mechanics | Target Temp & Timing | Gameplay Effect (`cat-core`) | Educational Takeaway for Non-Cat-Owners |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Prey-Warm Pâté Bath** *(Daily Staple)* | Spoon chilled or room-temp wet pâté onto a wide ceramic dish → swirl in `1 tbsp` (`15 mL`) hot-tap water OR warm gently in a hot-water bowl bath (5–10 s) → **stir thoroughly & finger-test** (eliminating microwave hot spots!). | **37–38°C** (`98.6–100°F`) · *Penalty if >41°C ("too hot — wait to cool!")* | Aroma **`+0.35`** (Eyre et al., 2022); hydration **`+15 mL`**; eliminates chilled-food sniff rejection. | Fresh mice are `~38°C`. Fridge-cold wet food locks volatile aroma molecules inside cold fat! |
| **2** | **Gentle Poach / Steam Topper** *(Weekend Treat)* | Place a small bite (`15–25 g`, `~20 kcal`) of **boneless, skinless, 100% unseasoned** chicken breast, turkey thigh, or wild salmon fillet into simmering plain water (zero oil, zero salt, zero onion/garlic!) → cook to USDA safe core temp → shred fine & cool to `37°C`. | Poultry **74°C (165°F)**; Fish **63°C (145°F)**; serve cooled to **37–38°C** | Adds **`+20 kcal`** high-value topper (`≤10%` rule); triggers eager kitchen ankle-weaving + loud welcome trill! | Cooking eliminates *Salmonella*, *Toxoplasma*, and **2025–2026 H5N1 bird flu** while preserving meaty umami. |
| **3** | **Warm Unsalted Bone Broth Pour** *(Hydration Spa)* | Pour `1–2 tbsp` (`15–30 mL`) pet-safe unsalted chicken or turkey bone broth (or simmer plain poultry bones with water + splash of apple cider vinegar, strain meticulously so **zero bone fragments remain**, skim fat, zero onion/garlic/salt) → warm to `37°C` → drizzle over wet food or dry kibble. | Serve at **37–38°C** *(never >40°C)* | Hydration **`+28 mL`** per oz; aroma **`+0.25`**; turns dry kibble into a hydrating feast *(Note: wetted kibble shelf life drops from `18 h` to **`2 h`**!)*. | Human grocery broths almost always hide **onion powder, garlic powder, and heavy sodium** — always read labels or use pet-safe broth! |
| **4** | **Freeze-Dried "Magic Dust" Crumble** *(Picky-Cat Hack)* | Pinch 1 freeze-dried minnow, chicken heart, or salmon cube between fingers over the served dish → fine savory powder coats the top layer. | Ambient (`21°C`) · `5 s` quick gesture | Instant **`+0.30` aroma/umami spike**; rescues a cat experiencing mild flavor fatigue or new-food hesitation! | Real cat owners & shelter behaviorists swear by freeze-dried liver/fish crumble to coax finicky eaters without changing their balanced base diet. |
| **5** | **Windowsill Cat Grass & Herb Bar** *(Botanical Ritual)* | Water a sunlit organic wheat/oat/barley grass planter (sprouts in 4–7 in-game days) OR crumble a fresh pinch of organic catnip / set out a silvervine stick for 10 minutes after evening play. | Ambient sunlit sill | Triggers authentic grass-nibbling micro-animation (`Hart 2021`); catnip/silvervine triggers playful chin-rubbing & happy floor rolls (`Bol 2017`; `Uenoyama 2021`). | Gives indoor cats a safe green chew outlet so they leave houseplants alone — and proves silvervine delights `~80%` of cats even if catnip doesn't! |

### 3.3 Complete Vet-Formulated Homemade Meals (And the Mandatory Taurine/Calcium Warning!)

Can a player cook a **100% homemade main meal** (not just a ≤10% topper) in our kitchen? **Yes — ONLY with a veterinary-balanced recipe card and a measured feline mineral/taurine completer!** This is a crucial real-world safety line:

- **The UC Davis Benchmark Proof (`HIGH` — Wilson, Villaverde, Fascetti, & Larsen, 2019, *JAVMA*, 254(10):1172–1179):** Veterinary nutritionists evaluated **114 published home-prepared maintenance diet (HPMD) recipes for cats** from books and websites (94 had enough detail for nutrient modeling). **Zero out of 94 recipes met all NRC Recommended Allowances!** The most pervasive deficiencies were **choline (`89.7%`), iron (`76.6%`), thiamine (`62.8%`), zinc (`61.7%`), manganese (`57.4%`), vitamin E (`57.4%`), and copper (`45.7%`)** — and even the **5 veterinarian-authored recipes** fell short on choline (with unconfirmable taurine in 2). Nearly every recipe (`113/114`) also had vague cooking instructions.
- **2025–2026 Raw-Food & H5N1 Avian Influenza Alert (`HIGH` — FDA CVM Jan/Sep/Nov 2025; AVMA 2025):** Following confirmed domestic cat fatalities linked to **Highly Pathogenic Avian Influenza A (H5N1)** in contaminated raw poultry pet food (including voluntary recalls such as RAWR raw chicken lots in Sep 2025) and unpasteurized cow's milk, the **FDA required pet food makers using uncooked poultry/dairy to address H5N1 in food safety plans**. Accordingly, our kitchen **always gently cooks homemade meats** (74°C poultry / 63°C fish) and explicitly educates players against raw poultry or unpasteurized milk.
- **How Our Game Makes Full Homemade Cooking Both Fun and 100% Responsible:**
  1. Players can unlock **"Vet-Formulated Home Kitchen Cards"** (modeled on board-certified DACVIM-Nutrition / Balance.it workflows, e.g., *Poached Chicken Thigh & Egg Yolk Medley*, *Steamed Wild Salmon & Turkey Supper*).
  2. Each complete recipe visibly requires **three real pillars** on the prep counter:
     - **Weighed cooked animal protein + healthy omega-3 oil** (e.g., salmon/fish oil drop for EPA/DHA),
     - **Exact Calcium Source** (calibrated eggshell-calcium / calcium carbonate ratio hitting `Ca:P ≈ 1.2:1`), and
     - **Post-Cook Taurine & Feline Vitamin-Mineral Completer Packet** — explicitly stirred in **after cooling below 45°C** so boiling heat never degrades thiamine or leaches water-soluble taurine into discarded cooking water!
  3. If a player tries to plate plain poached chicken *without* the completer packet as a full meal, the UI cheerfully labels it **"Delicious Topper (`≤ 10%` snack — missing taurine & calcium for a full meal!)"** and pairs it automatically beside a balanced wet or dry base. Players absorb real feline nutrition intuition effortlessly!

### 3.4 Real-World Toxic Foods & Kitchen Safety Guide (Educational Gameplay for Non-Cat-Owners)

Non-cat-owners routinely assume "if it's healthy for humans — or safe for dogs — a tiny taste is fine for a cat." **Cats have a uniquely fragile glucuronidation liver pathway (`UGT1A6` pseudogene; Court & Greenblatt, 2000) and uniquely sensitive red blood cells and kidneys.** Every hazard below is verified against **ASPCA Animal Poison Control Center (APCC), Pet Poison Helpline, Merck Veterinary Manual, and FDA/AVMA advisories** [`HIGH`]:

| Toxic Food / Kitchen Hazard | Primary Toxic Agent | Feline Biological Mechanism & Real Threshold | Hidden Real-World Traps | In-Game Educational Safety Behavior *(Zero Harm!)* |
| :--- | :--- | :--- | :--- | :--- |
| **Onions, Garlic, Chives, Leeks, Scallions** (all *Allium* spp.) | **N-propyl disulfide & organosulfoxides** *(thiosulfates)* | Oxidizes feline hemoglobin (which has 8 reactive sulfhydryl groups vs. 4 in dogs!) → **Heinz body hemolytic anemia** (destroys red blood cells). **Cats are the most sensitive species:** as little as **`5 g/kg` raw onion (~21 g for a 4.2 kg cat)** or **`<1 tsp` cooked onion** triggers toxicosis; **garlic & onion powders are 3–5× more concentrated** (Cope, 2005; Merck Vet Manual, 2024). | Human chicken broth, meat baby food (historically caused feline Heinz-body outbreaks!), deli rotisserie chicken skin, gravy packets. | Inspecting human broth/garlic chicken shows **"Hidden Allium Alert!"** card explaining why our pet-safe broth uses zero onion/garlic. |
| **True Lilies** (Easter, Tiger, Asiatic, Stargazer, Oriental, Daylilies — *Lilium* & *Hemerocallis*) | **Water-soluble nephrotoxin** *(exact compound still under study)* | **Cat-specific lethal acute kidney injury (AKI)** within 12–72 hours. **1–2 petals, a single leaf nibble, grooming yellow pollen off fur, or drinking vase water** can be fatal! *(Dogs are unaffected — making this the #1 deadly surprise for new cat owners!)* | Grocery-store mixed bouquets placed on dining tables or windowsills. | Decorating the room with flowers only stocks **cat-safe blooms** (roses, orchids, spider plants, cat grass); clicking a locked lily icon opens the **#1 Cat Owner Safety Card**! |
| **Chocolate, Cocoa & Caffeine** | **Methylxanthines** (*theobromine* & *caffeine*) | CNS overstimulation, tachycardia, arrhythmias, vomiting, tremors, seizures. Cats lack sweet taste so ingest less often than dogs, **yet are equally or more sensitive by weight** (`~20 mg/kg` mild signs, `~40 mg/kg` cardiotoxicity, `~60 mg/kg` seizures; Merck Vet Manual, 2026). Baking/dark chocolate & cocoa powder are far more dangerous than milk chocolate. | Unattended iced coffee/matcha mugs, dark chocolate baked goods, cocoa mulch. | Inspecting player's desk coffee mug or chocolate bar triggers a cute **nose-scrunch recoil** + methylxanthine safety card. |
| **Grapes, Raisins, Currants & Tamarind** | **Tartaric acid & potassium bitartrate** *(Wegenast et al., 2022, JVECC)* | Idiosyncratic proximal renal tubular necrosis → **acute kidney injury (AKI)**. Best characterized in dogs, with confirmed/suspected veterinary reports in cats — **strict zero-tolerance precaution** across ASPCA APCC & Pet Poison Helpline. | Trail mix, raisin bread, cream of tartar baking mixes, dropped table grapes. | Pantry inspector flags grapes/raisins/cream of tartar with the 2022 tartaric-acid discovery card. |
| **Xylitol (Birch Sugar)** *(Nuanced Species Science!)* | **Pentitol sugar alcohol** | **Lethal hypoglycemia & hepatic necrosis in dogs** via massive insulin surge. In controlled feline dosing (**Jerzsele et al., 2018, *JVPT*, 41:409–414**), cats did *not* show the canine insulin spike or hypoglycemia — **HOWEVER**, ASPCA & Pet Poison Helpline still strictly ban xylitol from cat households due to GI distress, limited high-dose feline data, and fatal risk in multi-pet homes! | Sugar-free peanut butter, gum, mints, baked goods, toothpaste labeled **"birch sugar."** | Shows honest, high-trust nuance: *"Deadly to dogs; unsafe/untested at high doses for cats — keep all sugar-free snacks sealed!"* |
| **Raw Yeast Bread Dough** | **Live *Saccharomyces* ethanol + $\text{CO}_2$ gas** | Warm stomach (`38.5°C`) turns into a proofing oven: expanding dough causes painful **gastric dilation**, while yeast ferments sugars into **ethanol toxicosis** (ataxia, metabolic acidosis, respiratory depression; Pet Poison Helpline, 2022). | Rising pizza or sourdough bowls left warm on kitchen counters (cats love warm dough bowls!). | Kitchen baking prop always displays a **covered proofing lid** + tooltip explaining the warm-stomach fermentation double hazard. |
| **Cow's Milk & Heavy Dairy** *(Myth-Buster!)* | **Lactose** *(+ H5N1 if unpasteurized!)* | Cartoon kittens drink saucers of milk, but **most adult cats lose intestinal lactase after weaning** → undigested lactose ferments in the colon, causing **osmotic diarrhea, gas, and cramping**. Additionally, **unpasteurized raw cow's milk** caused lethal feline **H5N1 bird flu** cases in 2024–2025 (FDA/AVMA, 2025). | Leftover cereal bowls, whipping cream, raw farm milk. | Replaces the cartoon milk myth with **warm unsalted bone broth** or **cat-safe lactose-free milk splash** + friendly myth-buster card! |
| **Raw Poultry/Fish/Eggs & Cooked Bones** | **H5N1 / *Salmonella* / *Toxoplasma*; Thiaminase; Avidin; Splinters** | **Raw poultry:** H5N1 avian influenza & bacterial pathogens (FDA, 2025). **Raw fish:** **thiaminase** enzyme destroys Vitamin B1. **Raw egg whites:** **avidin** binds biotin (cooked egg white + yolk is completely safe!). **Cooked poultry/fish bones:** brittle needle splinters perforate esophagus/gut. **Alcohol / high salt:** rapid CNS depression & hypernatremia. | Feeding sashimi trimmings, raw chicken scraps while cooking dinner, or roasted chicken wing bones. | Reinforces why every in-game homemade topper uses **gently poached/steamed boneless meat**! |

> **Cozy Zero-Harm Design Rule (`02` §9 Alignment):** Our virtual cat **can NEVER be poisoned, sickened, or harmed** — the player cannot actually feed a toxic item into her bowl. Instead, clicking any human kitchen item (a mug of coffee, a bowl of grapes, a garlic pan, a flower bouquet) opens an authentic **"Curious: Is This Cat-Safe?"** discovery card (earning *"Cat-Safe Kitchen"* collection stamps!) while the cat gives a charming, disdainful sniff-and-backstep animation.

---

## 4. Individual Cat Taste Preferences, Flavor Fatigue & Feeding Dynamics

Why does one real cat sprint for silky salmon pâté while her littermate refuses fish altogether and demands crunchy poultry kibble? Modeling **individual palates, flavor fatigue, neophobia, and bowl-freshness physics** turns feeding from a flat meter refill into a lively relationship where you genuinely *get to know your specific cat*.

### 4.1 How Real Cats Develop Food Preferences (`HIGH`)

1. **Texture & Mouthfeel First (Often Stronger Than Flavor!):** Because cats shear food with vertical carnassial blades (`30` teeth, no grinding molars; `02` §4.4) and groom/scoop with barbed filiform tongue papillae, early weaning textures imprint deeply (**Stasiak, 2002; Bradshaw et al., 2000**). Many real cats are staunch **"Pâté Loyalists," "Gravy-Licking Shred Fans," "Velvet Mousse Lovers,"** or **"Crunchy Kibble Monks"** who reject their favorite protein if served in the "wrong" texture!
2. **Protein Affinity & Early Imprinting:** **Bradshaw et al. (2000, *Appl. Anim. Behav. Sci.*, $n = 64$ cats)** demonstrated sharp individual and background differences in food preference (pet cats raised on commercial poultry/fish diets often show distinct poultry vs. fish vs. meat leanings compared to free-ranging cats). Notice also the **umami-vs.-habit split**: while tuna/sardines trigger peak `Tas1r1/Tas1r3` umami firing (`McGrane 2023`), cats raised primarily on poultry often prefer chicken/turkey/duck as daily staples and treat fish as an exciting highlight.
3. **Novelty Boost vs. Monotony Effect (Flavor Fatigue) (`HIGH`):**
   - **Bradshaw (1991, *Proc. Nutr. Soc.*; 2006) & Church et al. (1996)** documented a dual dynamic in domestic cats:
     - **Monotony Effect (Flavor Fatigue):** When offered the exact same food continuously for days, healthy household cats show a gradual **novelty preference** for a contrasting flavor/texture — walking away after half a bowl of Day-5 chicken pâté yet devouring turkey shreds or salmon mousse enthusiastically.
     - **Neophobia (Cautiousness Toward Unfamiliar Foods):** Conversely, cats who are stressed, shy, or rigidly conditioned to one dry kibble often display **initial neophobia** — sniffing a brand-new food warily for 3–6 seconds, taking one tentative lick, or retreating before trying again.
   - **Mere Exposure & the Veterinary 7–10 Day Slow Transition (`HIGH`):** **Bradshaw (1986)** proved mere olfactory exposure reduces feline neophobia, and veterinary nutritionists (WSAVA / AAHA) universally recommend transitioning unfamiliar diets gradually over **7–10 days** (`75% familiar / 25% new` → `50/50` → `25/75` → `100% new`) to prevent both neophobic refusal and GI upset. In-game, we condense this into a satisfying **3-Meal Mix-In Transition** (`Mix Familiar + New` option in the kitchen!) that smoothly eliminates neophobia for shy breeds!

### 4.2 Breed & Personality Palate Priors (Aligned With `crates/cat-core/src/genome.rs`)

Because **individuality dominates** (`07` §1.3), every adopted cat rolls a deterministic personal **`CatPalateProfile`** from `Rng64` — gently tinted by her breed's real behavioral priors from `07` and `genome.rs` (zero rigid stereotypes!):

| Launch Breed (`BreedArchetypeId`) | Real Ethological Bias (`07` / `genome.rs`) | Authentic Feeding & Palate Flavor *(Subtle Prior + Individual Jitter)* |
| :--- | :--- | :--- |
| **`OrangeMackerelTabby`** | Bold (`neuroticism 0.18`), **`FoodClock`** quirk | Lowest neophobia (`0.12`), eager food-anticipatory bowl patrol 40 min early, enthusiastic about hearty pâtés & warm toppers. |
| **`ClassicBrownTabby`** | Ancestral *F. lybica* equilibrium | Balanced generalist-carnivore palate; loves shredded prey-like textures (chicken/rabbit/duck) & freeze-dried whole minnows. |
| **`Tuxedo`** | High curiosity, **`BoxObsessive`** | High novelty-seeking (`+0.15` novelty bonus); loves rotating flavors and immediately investigates freshly opened cans & delivery boxes. |
| **`Calico`** | Crisp boundaries (`dominance 0.76`, **`GentleBoundary`**) | Strongest **flavor-fatigue sensitivity** & temperature critic — sniffs chilled or 3-hour-old pâté with an iconic dissatisfied paw-scrape, yet purrs loudly for fresh `37°C` warmed meals! |
| **`SolidBlack`** | Calm velvet shadow | Steady, unhurried diner; appreciates quiet, uninterrupted mealtimes and silky velvet mousses or smooth pâtés. |
| **`RussianBlue`** | Highest shyness/routine loyalty (`neuroticism 0.74`, **`FountainSnob`**) | Highest **initial neophobia (`0.62`)** — rewards the **Mix-In Transition**, clockwork feeding times, spotless wide ceramic bowls, and warm bone-broth hydration! |
| **`Siamese`** | #1 most vocal & social (`vocal_chattiness 0.92`, **`ChattyGreeter`**) | Musical mealtime narration (`"mrrp-mrow!"` while you prep in the kitchen!), strong social-eating bonus (eats eagerly when you linger nearby), loves aromatic warm broths & tuna/salmon umami. |
| **`BritishShorthair`** | Calmest, plush cobby teddy (`extraversion 0.26`, **`QuietCompanion`**) | Prefers wide, shallow whisker-friendly dishes (broad cobby muzzle!), savoring rich, calorie-dense pâtés and crunchy dental treats at a dignified unhurried pace. |

### 4.3 Bowl Freshness, Temperature Cooling & Safe Shelf-Life Physics (`HIGH`)

In real life, **wet food and dry kibble obey completely different bowl timers** — and real cats can smell oxidation and bacterial drift hours before humans notice anything!

| Food Format in Bowl | Starting Temp | Cooling Curve to Room (`21°C`) | Safe Room-Temp Shelf Life *(Vet/FDA Standard)* | Freshness & Aroma Decay Behavior in `cat-core` |
| :--- | :---: | :---: | :---: | :--- |
| **Warmed Wet Food / Homemade Topper** | `37–38°C` | Exponential cool ($\tau \approx 18\text{ min}$); stays `>30°C` for ~12 min | **2.0 hours** optimal *(4.0 h absolute max; **1.0 h** if bowl sits in direct `>30°C` sunbeam!)* | `0–20 min`: peak steam & aroma bloom (`1.0×`). `20–120 min`: aroma fades gently (`0.75×`). `>2.0 h`: crusted rim visual + stale flag (`0.35×` appeal; finicky cats perform phantom floor-burying!). |
| **Room-Temp Wet Can / Pouch / Broth** | `21°C` | Already ambient | **2.0–4.0 hours** *(refrigerate opened leftovers covered, use within 3 days)* | Starts at moderate aroma (`0.78×` vs. warmed); crusts visibly past `2.0 h`. |
| **Chilled Wet Food** *(Straight From Fridge)* | `4–6°C` | Warms slowly to `21°C` (~25–35 min) | **2.0 hours** once warmed | Suppressed volatile aroma (`0.52×` — Eyre et al., 2022); many cats sniff once and wait until it warms up unless the player warms it! |
| **Wetted Kibble** *(Dry + Broth/Water)* | `35–37°C` | Cools in ~15 min | **2.0 hours** *(moisture reactivates microbial growth!)* | High short-term aroma & hydration boost, then softens/spoils on the wet-food timer. |
| **Dry Kibble** *(Plain in Ceramic Dish)* | `21°C` | Ambient | **18–24 hours** crispness window *(replace daily to prevent lipid rancidity & bowl biofilm)* | Stays crisp for 10–20 tiny grazing bouts all day; past `24 h`, stale-oil penalty drops appeal smoothly. |
| **Lickable Puree Tube** *(Hand-Fed / Dish)* | `21–30°C` *(hand-warmed)* | Eaten in `30–60 s` | **0.5 hours** if plated | Almost never left over; extreme hand-feeding bond & hydration spike! |

---

## 5. Pure-Rust `cat-core` Food Catalog, Kitchen Prep & Taste Schema

Designed strictly to match `crates/cat-core/src/types.rs` (`#![forbid(unsafe_code)]`, zero `HashMap`/`HashSet`, zero floating-point money bugs via `i64` integer USD cents shared with `12`, bit-exact deterministic math across WASM and Windows D3D12, and zero-allocation hot-loop evaluation).

### 5.1 Rust Data Types (Extends Existing `FoodKind` in `crates/cat-core/src/types.rs`)

```rust
/// Stable compile-time SKU identifier for commercial foods, treats, and kitchen ingredients.
#[repr(u16)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum FoodSkuId {
    // Everyday Wet ($0.82 - $1.27)
    FriskiesPatePoultry55 = 100,
    FancyFeastPateChicken3 = 101,
    FancyFeastPateSalmon3 = 102,
    FancyFeastBrothSalmon14 = 103,
    ShebaTwinPateTurkey26 = 104,
    // Mid-Tier Wet ($1.43 - $2.19)
    WeruvaShredsChicken3 = 200,
    WeruvaBffGravyTunaPouch28 = 201,
    TikiGrillSardineCutlets28 = 202,
    ProPlanPateChicken3 = 203,
    InstinctFlakedDuck3 = 204,
    TikiVelvetMousseChicken28 = 205,
    TikiAfterDarkOrganShreds28 = 206,
    RoyalCaninIndoorMorsels3 = 207,
    // Premium & Novel-Protein Wet ($2.36 - $5.42)
    WellnessCoreTurkeyDuck3 = 300,
    ZiwiPeakLambVenison3 = 301,
    InstinctLidRabbitPate55 = 302,
    // Dry Kibble (per-serving reference + bag pricing)
    FriskiesDryEveryday16Lb = 400,
    PurinaOneIndoorTurkey7Lb = 401,
    HillsScienceIndoor155Lb = 402,
    StellaRawCoatedChicken5Lb = 403,
    OrijenOriginalHighProtein4Lb = 404,
    // Treats, Toppers & Botanicals
    ChuruTunaPureeTube = 500,
    ChuruChickenPureeTube = 501,
    VitalFreezeDriedMinnows = 502,
    VitalFreezeDriedChickenHearts = 503,
    PureBitesFreezeDriedSalmon = 504,
    TemptationsCrunchyChicken = 505,
    GreeniesDentalChicken = 506,
    CaruUnsaltedChickenBroth = 507,
    OrganicCatGrassPot = 508,
    OrganicCatnipSilvervine = 509,
    // Homemade Kitchen Dishes (cooked unseasoned toppers & vet-balanced meals)
    HomemadePoachedChickenTopper = 600,
    HomemadeSteamedSalmonTopper = 601,
    HomemadeVetBalancedTurkeyMeal = 602,
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum FoodCategory {
    WetComplete = 0,
    WetBrothTopper = 1,
    DryKibble = 2,
    LickablePuree = 3,
    FreezeDriedTreat = 4,
    CrunchyDentalTreat = 5,
    BotanicalEnrichment = 6,
    HomemadeTopper = 7,
    HomemadeVetBalanced = 8,
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum FoodTexture {
    Pate = 0,
    ShreddedBroth = 1,
    MincedGravy = 2,
    VelvetMousse = 3,
    CrunchyKibble = 4,
    LickablePuree = 5,
    FreezeDriedCrisp = 6,
    LiquidBroth = 7,
    FreshGrassHerb = 8,
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum ProteinFamily {
    Chicken = 0,
    Turkey = 1,
    Duck = 2,
    Rabbit = 3,
    Salmon = 4,
    Tuna = 5,
    Sardine = 6,
    BeefLambVenison = 7,
    OrganRichPoultry = 8,
    Botanical = 9,
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum PrepStep {
    OpenAndPlate = 0,
    ScoopMeasuredCup = 1,
    WarmWaterBath37C = 2,
    StirAndFingerTest = 3,
    PoachOrSteamSafeTemp = 4,
    CoolToBodyTemp37C = 5,
    PourWarmUnsaltedBroth = 6,
    CrumbleFreezeDriedDust = 7,
    StirPostCookTaurineCalcium = 8,
    MixInTransitionBlend = 9,
    HandFeedSqueezeTube = 10,
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum DelightTrigger {
    BodyWarmAromaBloom = 0,   // 35.5 - 39.0 C serving window (Eyre 2022)
    HighUmamiImpHit = 1,      // Tuna / sardine / organ IMP + L-histidine (McGrane 2023)
    NoveltyRotationBoost = 2, // Distinct protein/texture vs. recent 4 meals
    HandFedBondBonus = 3,     // Direct Churu tube or gentle hand-offered treat
    BrothHydrationSpa = 4,    // Warm unsalted bone broth splash
    FreezeDriedMagicDust = 5, // Crumbled freeze-dried minnow/heart/salmon topper
    DentalCrunchSatisfy = 6,  // Carnassial shearing crunch (Greenies / kibble)
    BotanicalEuphoria = 7,    // Catnip / silvervine iridoids or fresh cat grass
    WhiskerWideDishBonus = 8, // Served in >=14 cm shallow ceramic dish (Delgado 2020)
}

/// Static immutable catalog entry for one food/treat/recipe SKU (zero heap allocation).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct FoodCatalogEntry {
    pub sku: FoodSkuId,
    pub display_name: &'static str,
    pub category: FoodCategory,
    pub texture: FoodTexture,
    pub protein: ProteinFamily,
    pub is_complete_balanced: bool,     // false => capped at <=10% daily kcal (topper/treat)
    pub serving_grams: f32,             // standard 1-meal or 1-treat portion weight
    pub kcal_per_serving: f32,          // feeds directly into cat-core D_kcal ODE (03)
    pub moisture_pct: f32,              // 0.0..=100.0; drives hydration ODE via water_ml()
    pub base_aroma_score: f32,          // 0.0..=1.0 at room temp (21 C)
    pub optimal_temp_c: f32,            // 37.5 C wet/homemade, 21.0 C dry/crunchy
    pub prep_steps: &'static [PrepStep],
    pub unit_price_cents: i64,          // exact 1-serving or 1-can price in USD cents (i64!)
    pub pack_count: u16,                // units per store pack (e.g., 24 cans, 20 tubes, 52 dry servings)
    pub pack_price_cents: i64,          // exact 2026 retail pack price in USD cents (i64!)
    pub bowl_shelf_life_hours: f32,     // 2.0 wet/wetted, 18.0-24.0 dry, 0.5 puree
    pub delight_triggers: &'static [DelightTrigger],
}

impl FoodCatalogEntry {
    /// Dietary water (mL) delivered by one full serving, coupled directly to cat-core hydration ODE (03).
    #[must_use]
    pub fn dietary_water_ml(&self) -> f32 {
        self.serving_grams * (self.moisture_pct * 0.01)
    }

    /// Exact mu_food (mL/kcal) used by cat-core's hydration ODE in 03-cat-ai-brain-and-motion-architecture.md.
    #[must_use]
    pub fn water_ml_per_kcal(&self) -> f32 {
        if self.kcal_per_serving <= 0.1 {
            0.0
        } else {
            self.dietary_water_ml() / self.kcal_per_serving
        }
    }
}

/// Active dish state sitting on RoomAnchorId::FoodMat (persisted inside active.cat).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PreparedMealState {
    pub base_sku: FoodSkuId,
    pub topper_sku: Option<FoodSkuId>,
    pub broth_ml_added: f32,
    pub serving_temp_c: f32,          // cools exponentially toward room ambient (~21 C)
    pub age_seconds: f32,             // triggers crust/staleness past shelf_life_hours
    pub remaining_fraction: f32,      // 1.0 = full bowl, 0.0 = licked clean
    pub mix_in_familiar_ratio: f32,   // 0.0..=0.75 for 3-meal gentle diet transition
    pub wide_shallow_dish: bool,      // true => Delgado (2020) whisker comfort bonus
    pub vet_completer_added: bool,    // required true for HomemadeVetBalanced completeness
}

/// Compact per-cat taste genome & recent meal memory (fixed-size, zero-alloc, saved in .cat).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CatPalateProfile {
    pub texture_affinity: [f32; 9],   // indexed by FoodTexture as usize, range [0.55, 1.35]
    pub protein_affinity: [f32; 10],  // indexed by ProteinFamily as usize, range [0.60, 1.35]
    pub neophobia: f32,               // 0.10 (bold Orange) .. 0.70 (shy Russian Blue)
    pub fatigue_sensitivity: f32,     // 0.40 .. 1.00 (highest in Calico / Tuxedo)
    pub catnip_responder: bool,       // ~68% true on adoption (Bol et al., 2017)
    pub silvervine_responder: bool,   // ~80% true on adoption (Bol et al., 2017)
    pub recent_proteins: [u8; 8],     // 8-meal ring buffer of ProteinFamily IDs
    pub recent_textures: [u8; 8],     // 8-meal ring buffer of FoodTexture IDs
    pub recent_cursor: u8,
}
```

### 5.2 Deterministic Palatability & Aroma Scoring Function (Pure Arithmetic)

When a cat walks to `RoomAnchorId::FoodMat` and executes her 1–3 second **Sniff-Audit**, `cat-core` computes a bounded `palatability` score (`0.0..=1.50`) that organically governs approach speed, purr intensity, eating duration, or polite sniff-and-walk-away behavior:

$$P_{\text{meal}} = \operatorname{clamp}\!\Big(A_{\text{temp}}(T) \cdot F_{\text{fresh}}(t_{\text{age}}) \cdot \big(0.45\,w_{\text{tex}} + 0.55\,w_{\text{prot}}\big) \cdot M_{\text{novelty}} \cdot M_{\text{neophobia}} + B_{\text{topper}} + B_{\text{dish}},\; 0.0,\; 1.50\Big)$$

- **Temperature Aroma Multiplier $A_{\text{temp}}(T)$ (Eyre et al., 2022):**
  - Wet / homemade foods: `0.62` at `6°C` (chilled) → `0.85` at `21°C` (ambient) → peak **`1.18`** across **`36–38.5°C`** → drops sharply to `0.35` if `>41°C` (safety cool-down wait!). Dry kibble stays flat at `1.00` at ambient.
- **Bowl Freshness Decay $F_{\text{fresh}}(t_{\text{age}})$:**
  - `1.00` while $t_{\text{age}} \le 0.75\,L_{\text{shelf}}$ (`≤ 1.5 h` for wet; `≤ 13.5 h` for dry); decays linearly to `0.45` at $L_{\text{shelf}}$ (`2.0 h` wet / `18–24 h` dry) and `0.15` past $1.5\,L_{\text{shelf}}$ (triggering sniff-recoil or phantom floor-burying!).
- **Novelty vs. Flavor Fatigue Multiplier $M_{\text{novelty}}$:**
  - Count how many of the last 4 meals shared the exact same `ProteinFamily` ($n_p$) and `FoodTexture` ($n_t$):
    - If $n_p = 0$ and $n_t = 0$ (fresh rotation on an already-familiar food): **`+14%`** Novelty Boost (`1.14`).
    - If $n_p \ge 3$ and $n_t \ge 3$ (Day-4 monotony): **`-6%` to `-20%`** Flavor Fatigue scaled by `fatigue_sensitivity` (gentle — never causes starvation!).
- **Neophobia & Mix-In Relief $M_{\text{neophobia}}$:**
  - First time tasting an unfamiliar protein/texture: $1.0 - 0.35 \cdot \text{neophobia} \cdot (1.0 - \text{mix\_in\_familiar\_ratio})$. Mixing `50%` familiar food or dusting freeze-dried topper (`B_topper = +0.18`) cuts refusal probability dramatically and teaches the real slow-transition habit!
- **Cozy Safety Floor (`02` §9 / `03`):** When physiological hunger $H(t) > 0.65$, palatability thresholds relax smoothly so a hungry cat never refuses safe, fresh complete food — preserving realistic quirks without ever creating stressful fail-states.

### 5.3 Launch Catalog Snapshot (28 Representative SKUs Ready for Engine Data Tables)

Every price below maps directly to our verified December 2026 US retail table (§2.1–§2.3), stored in exact **`i64` USD cents**:

| SKU (`FoodSkuId`) | Category | Texture | Protein | kcal / Srv | Moist % | Aroma | Prep Steps | Unit Price | Pack Price *(Qty)* | Bowl Shelf | Delight Triggers |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :--- |
| `FriskiesPatePoultry55` | `WetComplete` | `Pate` | `Chicken` | 90 *(½ can)* | 78% | 0.68 | Open, Warm | \$0.42 *(½ can)* | \$19.98 *(24×5.5 oz)* | 2.0 h | `BodyWarmAromaBloom` |
| `FancyFeastPateChicken3` | `WetComplete` | `Pate` | `Chicken` | 91 | 78% | 0.74 | Open, Warm | \$0.95 | \$22.86 *(24×3 oz)* | 2.0 h | `BodyWarmAromaBloom` |
| `FancyFeastPateSalmon3` | `WetComplete` | `Pate` | `Salmon` | 88 | 78% | 0.80 | Open, Warm | \$0.95 | \$22.86 *(24×3 oz)* | 2.0 h | `BodyWarmAromaBloom`, `HighUmamiImpHit` |
| `FancyFeastBrothSalmon14` | `WetBrothTopper` | `LiquidBroth` | `Salmon` | 18 | 89% | 0.86 | Open, Pour | \$1.11 | \$17.72 *(16×1.4 oz)* | 2.0 h | `BrothHydrationSpa`, `HighUmamiImpHit` |
| `ShebaTwinPateTurkey26` | `WetComplete` | `Pate` | `Turkey` | 36 *(1 half)* | 79% | 0.76 | Open *(no cold leftovers!)* | \$0.58 *(½ twin)* | \$27.96 *(24 twin)* | 2.0 h | `NoveltyRotationBoost` |
| `WeruvaShredsChicken3` | `WetComplete` | `ShreddedBroth` | `Chicken` | 62 | 84% | 0.80 | Open, Warm | \$1.43 | \$34.43 *(24×3 oz)* | 2.0 h | `BodyWarmAromaBloom`, `BrothHydrationSpa` |
| `WeruvaBffGravyTunaPouch28` | `WetComplete` | `MincedGravy` | `Tuna` | 60 | 84% | 0.88 | Open, Warm | \$1.75 | \$20.99 *(12×2.8 oz)* | 2.0 h | `HighUmamiImpHit` |
| `TikiGrillSardineCutlets28` | `WetComplete` | `ShreddedBroth` | `Sardine` | 72 | 82% | 0.92 | Open, Warm | \$1.70 | \$20.40 *(12×2.8 oz)* | 2.0 h | `HighUmamiImpHit`, `NoveltyRotationBoost` |
| `ProPlanPateChicken3` | `WetComplete` | `Pate` | `Chicken` | 94 | 78% | 0.78 | Open, Warm | \$1.78 | \$42.72 *(24×3 oz)* | 2.0 h | `BodyWarmAromaBloom` |
| `InstinctFlakedDuck3` | `WetComplete` | `MincedGravy` | `Duck` | 78 | 82% | 0.84 | Open, Warm | \$1.79 | \$42.99 *(24×3 oz)* | 2.0 h | `NoveltyRotationBoost` |
| `TikiVelvetMousseChicken28` | `WetComplete` | `VelvetMousse` | `Chicken` | 68 | 82% | 0.84 | Open, Warm | \$2.08 | \$49.93 *(24×2.8 oz)* | 2.0 h | `BodyWarmAromaBloom` |
| `TikiAfterDarkOrganShreds28` | `WetComplete` | `ShreddedBroth` | `OrganRichPoultry` | 66 | 83% | 0.90 | Open, Warm | \$2.14 | \$25.70 *(12×2.8 oz)* | 2.0 h | `HighUmamiImpHit`, `NoveltyRotationBoost` |
| `WellnessCoreTurkeyDuck3` | `WetComplete` | `Pate` | `Duck` | 102 | 78% | 0.85 | Open, Warm | \$2.36 | \$28.32 *(12×3 oz)* | 2.0 h | `BodyWarmAromaBloom`, `NoveltyRotationBoost` |
| `ZiwiPeakLambVenison3` | `WetComplete` | `Pate` | `BeefLambVenison` | 96 | 78% | 0.91 | Open, Warm | \$3.33 | \$19.98 *(6×3 oz)* | 2.0 h | `HighUmamiImpHit`, `NoveltyRotationBoost` |
| `InstinctLidRabbitPate55` | `WetComplete` | `Pate` | `Rabbit` | 88 *(½ can)* | 78% | 0.88 | Open, Warm | \$2.05 *(½ can)* | \$49.08 *(12×5.5 oz)* | 2.0 h | `NoveltyRotationBoost` |
| `PurinaOneIndoorTurkey7Lb` | `DryKibble` | `CrunchyKibble` | `Turkey` | 115 *(30 g)* | 9% | 0.62 | Scoop | \$0.17 *(30 g)* | \$17.97 *(7-lb bag)* | 20.0 h | `DentalCrunchSatisfy`, `WhiskerWideDishBonus` |
| `HillsScienceIndoor155Lb` | `DryKibble` | `CrunchyKibble` | `Chicken` | 112 *(32 g)* | 8% | 0.64 | Scoop | \$0.29 *(32 g)* | \$63.99 *(15.5-lb bag)* | 20.0 h | `DentalCrunchSatisfy`, `WhiskerWideDishBonus` |
| `StellaRawCoatedChicken5Lb` | `DryKibble` | `CrunchyKibble` | `Chicken` | 122 *(30 g)* | 9% | 0.78 | Scoop | \$0.37 *(30 g)* | \$27.99 *(5-lb bag)* | 18.0 h | `FreezeDriedMagicDust`, `DentalCrunchSatisfy` |
| `OrijenOriginalHighProtein4Lb` | `DryKibble` | `CrunchyKibble` | `OrganRichPoultry` | 125 *(30 g)* | 9% | 0.80 | Scoop | \$0.55 *(30 g)* | \$32.99 *(4-lb bag)* | 18.0 h | `HighUmamiImpHit`, `DentalCrunchSatisfy` |
| `ChuruTunaPureeTube` | `LickablePuree` | `LickablePuree` | `Tuna` | 6 | 91% | 0.98 | Hand-Feed | \$0.55 | \$10.98 *(20 tubes)* | 0.5 h | `HandFedBondBonus`, `HighUmamiImpHit` |
| `VitalFreezeDriedMinnows` | `FreezeDriedTreat` | `FreezeDriedCrisp` | `Sardine` | 4 *(1 fish)* | 4% | 0.94 | Toss or Crumble | \$0.28 | \$10.99 *(1-oz bag)* | 12.0 h | `FreezeDriedMagicDust`, `HighUmamiImpHit` |
| `VitalFreezeDriedChickenHearts` | `FreezeDriedTreat` | `FreezeDriedCrisp` | `OrganRichPoultry` | 7 *(1 heart)* | 4% | 0.90 | Toss or Crumble | \$0.36 | \$7.49 *(0.8-oz bag)* | 12.0 h | `FreezeDriedMagicDust`, `HighUmamiImpHit` |
| `GreeniesDentalChicken` | `CrunchyDentalTreat` | `CrunchyKibble` | `Chicken` | 9 *(6 pcs)* | 9% | 0.75 | Hand-Offer | \$0.12 | \$10.98 *(9.75-oz tub)* | 18.0 h | `DentalCrunchSatisfy` |
| `CaruUnsaltedChickenBroth` | `WetBrothTopper` | `LiquidBroth` | `Chicken` | 5 *(1 oz)* | 96% | 0.84 | Warm & Pour | \$0.31 | \$5.49 *(17.6-oz box)* | 2.0 h | `BrothHydrationSpa`, `BodyWarmAromaBloom` |
| `OrganicCatGrassPot` | `BotanicalEnrichment` | `FreshGrassHerb` | `Botanical` | 1 | 82% | 0.70 | Water & Sun | \$6.49 *(pot)* | \$6.49 *(2–3 wk pot)* | 336.0 h | `BotanicalEuphoria` |
| `OrganicCatnipSilvervine` | `BotanicalEnrichment` | `FreshGrassHerb` | `Botanical` | 0 | 10% | 0.95 | Pinch / Stick | \$0.50 *(session)* | \$7.99 *(bundle)* | 1.0 h | `BotanicalEuphoria` |
| `HomemadePoachedChickenTopper` | `HomemadeTopper` | `ShreddedBroth` | `Chicken` | 22 *(15 g)* | 74% | 0.92 | Poach 74°C, Cool 37°C | \$0.22 *(grocery)* | \$4.99 *(1-lb breast)* | 2.0 h | `BodyWarmAromaBloom`, `NoveltyRotationBoost` |
| `HomemadeVetBalancedTurkeyMeal` | `HomemadeVetBalanced` | `MincedGravy` | `Turkey` | 115 *(100 g)* | 76% | 0.95 | Poach 74°C, Cool, +Completer | \$1.45 *(w/ completer)* | \$14.50 *(10-meal batch)* | 2.0 h | `BodyWarmAromaBloom`, `BrothHydrationSpa`, `NoveltyRotationBoost` |

---

## 6. Evidence Quality Summary & Primary Sources

| Research Domain | Confidence | Key Primary Verification |
| :--- | :---: | :--- |
| **Feline Taste, Aroma & Macronutrient Science** | **`HIGH`** | Li et al. (2005, *PLOS Genet.*); McGrane et al. (2023, *Chem. Senses*); Eyre et al. (2022, *J. Vet. Behav.*); Hewson-Hughes et al. (2011, *J. Exp. Biol.*); Buckley et al. (2011, *Br. J. Nutr.*); Zoran (2002, *JAVMA*). |
| **AAFCO Minimums & Homemade Diet Deficiencies** | **`HIGH`** | Wilson et al. (2019, *JAVMA* 254:1172–1179 — 0/94 recipes met all NRC RAs); Merck Veterinary Manual (2024); AAFCO Cat Food Nutrient Profiles; WSAVA Global Nutrition Guidelines (2020). |
| **Feline Toxicology & 2025–2026 H5N1 Advisories** | **`HIGH`** | ASPCA APCC; Pet Poison Helpline; Merck Veterinary Manual (2024/2026 *Allium* & chocolate); Cope (2005); Wegenast et al. (2022, *JVECC* tartaric acid); Jerzsele et al. (2018, *JVPT* xylitol in cats); FDA CVM & AVMA H5N1 Raw Pet Food / Raw Milk Advisories (Jan–Nov 2025). |
| **Botanical Enrichment (Grass, Catnip, Silvervine)** | **`HIGH`** | Hart et al. (2021, *Animals*, $n=1{,}021$); Bol et al. (2017, *BMC Vet. Res.*, $n=100$); Uenoyama et al. (2021, *Science Advances*). |
| **2026 US Retail Pet Food & Treat Pricing** | **`HIGH`** | Live December 2026 Chewy, Walmart, Target, and Petco retail listings across 25+ SKUs; APPA 2026 Cat Report (**\$337.53/yr** US average cat-food spend, reported Nov 2026). |
| **Game Palatability Weights & Transition Tuning** | **`MED`** | Grounded in Bradshaw (1986, 1991, 2000, 2006) & Delgado et al. (2020, *JFMS*); exact numeric game multipliers (`±14–20%`) calibrated for cozy zero-guilt pacing. |

### Primary Reference List
1. **Li, X., Li, W., Wang, H., Cao, J., Maehashi, K., Huang, L., Bachmanov, A. A., Reed, D. R., Legrand-Defretin, V., Beauchamp, G. K., & Brand, J. G. (2005).** Pseudogenization of a sweet-receptor gene accounts for cats' indifference toward sugar. *PLOS Genetics*, 1(1), e3.
2. **McGrane, S. J., Gibbs, M., Hernangomez de Alvaro, C., Dunlop, N., Winnig, M., Klebansky, B., & Waller, D. (2023).** Umami taste perception and preferences of the domestic cat (*Felis catus*), an obligate carnivore. *Chemical Senses*, 48, bjad026.
3. **Eyre, R., Trehiou, M., Marshall, E., Carvell-Miller, L., Goyon, A., & McGrane, S. (2022).** Aging cats prefer warm food. *Journal of Veterinary Behavior*, 47, 86–92.
4. **Hewson-Hughes, A. K., Hewson-Hughes, V. L., Miller, A. T., Hall, S. R., Simpson, S. J., & Raubenheimer, D. (2011).** Geometric analysis of macronutrient selection in the adult domestic cat, *Felis catus*. *Journal of Experimental Biology*, 214(6), 1039–1051. *(And Hewson-Hughes et al., 2013, consistent proportional macronutrient intake.)*
5. **Buckley, C. M. F., Hawthorne, A., Colyer, A., & Stevenson, A. E. (2011).** Effect of dietary water intake on urinary output, specific gravity and relative supersaturation for calcium oxalate and struvite in the cat. *British Journal of Nutrition*, 106(S1), S128–S130.
6. **Wilson, S. A., Villaverde, C., Fascetti, A. J., & Larsen, J. A. (2019).** Evaluation of the nutritional adequacy of recipes for home-prepared maintenance diets for cats. *Journal of the American Veterinary Medical Association (JAVMA)*, 254(10), 1172–1179.
7. **Zoran, D. L. (2002).** The carnivore connection to nutrition in cats. *JAVMA*, 221(11), 1559–1567.
8. **WSAVA Global Nutrition Committee (2020) & NRC (2006).** *Calorie Needs for Healthy Adult Cats* & *Nutrient Requirements of Dogs and Cats*.
9. **Bradshaw, J. W. S. (1986; 1991; 2006) & Bradshaw, J. W. S., Healey, L. M., Thorne, C. J., Macdonald, D. W., & Arden-Clark, C. (2000).** Mere exposure reduces cats' neophobia to unfamiliar food; Sensory and experiential factors in the design of foods for domestic dogs and cats (*Proc. Nutr. Soc.* 50:99–106); Differences in food preferences between individuals and populations of domestic cats (*Appl. Anim. Behav. Sci.*, 68:257–268).
10. **Delgado, M., Bain, M., & Buffington, C. A. T. (2020).** Does whisker stress exist in cats? *Journal of Feline Medicine and Surgery (JFMS)*, 22(10), 969–975.
11. **Bol, S., Caspers, J., Buckingham, L., Anderson-Shelton, G. D., Ridgway, C., Buffington, C. A. T., Schulz, S., & Bunnik, E. M. (2017).** Responsiveness of cats (*Felidae*) to silver vine (*Actinidia polygama*), Tatarian honeysuckle, valerian, and catnip (*Nepeta cataria*). *BMC Veterinary Research*, 13(1), 70.
12. **Uenoyama, R., Miyazaki, T., Hurst, J. L., Beynon, R. J., Adachi, M., Murooka, T., Onoda, I., Miyazawa, Y., Katayama, R., Yamashita, T., Kaneko, S., Nishikawa, T., & Miyazaki, M. (2021).** The characteristic response of domestic cats to plant iridoids allows them to gain chemical defense against mosquitoes. *Science Advances*, 7(4), eabd9135.
13. **Hart, B. L., Hart, L. A., Thigpen, A. P., & Willits, N. H. (2021).** Characteristics of plant eating in domestic cats. *Animals*, 11(7), 1853.
14. **Cope, R. B. (2005) & Merck Veterinary Manual (2024, 2026).** *Allium* species poisoning in dogs and cats (*Veterinary Medicine*, 100:562–566); Garlic and Onion (*Allium* spp.) Toxicosis; Chocolate Toxicosis in Animals.
15. **Wegenast, C. A., Meadows, I. D., Anderson, R. E., Southard, T., González Barrientos, C. R., & Wismer, T. A. (2022).** Acute kidney injury in dogs following ingestion of cream of tartar and tamarinds and the connection to tartaric acid as the proposed toxic principle in grapes and raisins. *Journal of Veterinary Emergency and Critical Care*, 32(6), 812–816.
16. **Jerzsele, Á., Karancsi, Z., Pászti-Gere, E., Sterczer, Á., Bersényi, A., Fekete, S. G., & Nagy, G. (2018).** Effects of p.o. administered xylitol in cats. *Journal of Veterinary Pharmacology and Therapeutics*, 41(3), 409–414.
17. **U.S. FDA Center for Veterinary Medicine & AVMA (Jan / Sep / Nov 2025).** *Cat & Dog Food Manufacturers Required to Consider H5N1 in Food Safety Plans*; *FDA Notifies Pet Owners of H5N1 in Raw Cat Food Lots*; *Raw Ingredients & Unpasteurized Milk H5N1 Advisory for Cats*.
18. **American Pet Products Association (APPA) 2026 Cat Report** (via AAWA, Nov 2026) & live **December 2026 US retail pricing** (Chewy, Walmart, Target, Petco).
