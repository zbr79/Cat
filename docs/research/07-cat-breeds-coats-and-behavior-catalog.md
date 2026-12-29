# Cat Breeds, Coat Patterns & Behavior Catalog: "What Looks Like What — And What It Actually Does"

> **Purpose:** Citation-backed behavioral and genetic encyclopedia answering a foundational product question for a non-cat-owner creator: *"If a cat looks a certain way (coat color, markings, or breed), how does it actually behave—and how much is real science versus charming folklore?"* Covers **16 iconic feline archetypes** across two release tiers and translates every archetype directly into concrete `cat-core` Rust simulation parameters (fully aligned with [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md), [`03-cat-ai-brain-and-motion-architecture.md`](./03-cat-ai-brain-and-motion-architecture.md), and [`08-breed-visual-morphology-and-coat-presets.md`](./08-breed-visual-morphology-and-coat-presets.md)).

---

## 1. Breed Behavior Science vs. Coat-Color Folklore (Honest Evidence Breakdown)

If you have never lived with a cat, internet cat lore can feel bewildering: people swear orange cats share "one brain cell," tortoiseshells carry fiery "tortitude," Siamese cats never stop talking, and Bengals behave like miniature leopards. **Which of those claims are real biology, and which are human storytelling?**

Peer-reviewed veterinary genetics and large-scale feline ethology separate feline behavioral variation into **three distinct layers**:

### 1.1 Real Heritable Breed Differences (Strong Peer-Reviewed Evidence)

Unlike random-bred Domestic Shorthairs (DSH), pedigree breeds were intentionally selected over decades—or centuries—from distinct regional landraces (or, for Bengals, wild Asian leopard cat hybrids). Large multi-thousand-cat datasets prove that **pedigree breeds genuinely diverge in behavior, and roughly half of that variation is genetically heritable**:

- **Salonen et al. (2019, *Scientific Reports*, $n = 5{,}726$ cats across 19 breed groups):** Even after controlling for weaning age, sex, age, outdoor access, and multi-cat homes, breeds differed significantly across **all 10 behavior traits** (activity, contact to people, shyness toward strangers and novel objects, aggression to family/strangers/cats, wool-sucking, excessive grooming, and owner-evaluated behavior problems). Bayesian pedigree modeling yielded the first feline narrow-sense behavioral heritability estimates: **$h^2 = 0.40\text{–}0.53$** across Ragdolls, Maine Coons, and Turkish Vans. Cluster analysis revealed distinct behavioral clusters—notably a **Placid/Low-Activity cluster** (*British Shorthair, Ragdoll, Persian/Exotic, Birman, Norwegian Forest*) contrasting sharply with **High-Activity/High-Contact** lines (*Bengal, Abyssinian, Oriental/Siamese, Cornish Rex, Korat*).
- **Mikkola, Salonen, Hakanen, Sulkama, & Lohi (2021, *Animals*, $n = 4{,}316$ cats across 26 breed groups):** Validated seven robust feline personality and behavior factors (*fearfulness, activity/playfulness, aggression toward humans, sociability toward humans, sociability toward cats, excessive grooming, litterbox issues*; mean test–retest $r = 0.83$, inter-rater $\text{ICC} = 0.83$) and confirmed significant breed differences across all seven ($p < 0.0001$). Key rankings:
  - **Sociability toward humans** (explicitly loading `"talks to people"`, `"reacts by vocalizing"`, `"purrs"`, and `"seeks physical contact"`): **Siamese & Balinese ranked #1**; Persian/Exotic ranked lowest.
  - **Activity / playfulness:** **Bengal ranked #1**, followed closely by **Abyssinian**, Cornish Rex, and Korat; **Persian/Exotic, Ragdoll, and British Shorthair** ranked lowest.
  - **Fearfulness / stranger shyness:** **Russian Blue ranked #1 highest** (alongside shorthair landrace/house cats); **Abyssinian ranked #1 boldest (lowest fearfulness)**.
  - *(Follow-up studies from the same Helsinki group showed inadequate kitten socialization independently drives higher adult fearfulness—**Mikkola et al., 2022, *iScience*, $n = 3{,}255$**—and lower feline human-sociability associates with avoidant owner attachment—**Salonen et al., 2023, *iScience***.)*
- **Independent Veterinary Ratings Converge:** Both **Hart & Hart (2013, *Your Ideal Cat*)** in the US and **Takeuchi & Mori (2009)** in Japan surveyed practicing veterinarians independently and recovered strikingly similar breed profiles (Siamese top in vocalization and affection demand; Bengal and Abyssinian top in activity; Ragdoll, British Shorthair, and Persian calmest; Russian Blue reserved/nervous with strangers).
- **Breed vs. Coat Confounding (Wilhelmy et al., 2016, *J. Vet. Behav.*, $n = 394$ single-breed cats):** Analyzing Fe-BARQ scores across 12 breeds and dozens of coat phenotypes proved that **nearly all apparent links between coat color and behavior disappeared once breed ancestry was controlled for**. Only subtle breed-independent signals persisted: elevated prey interest in red/orange cats, decreased stranger-directed aggression in piebald (bicolor) cats, and heightened separation sensitivity in Siamese/Tonkinese colorpoint lines.

### 1.2 Coat-Color Folklore vs. Real Pigment Genetics (Subtle Effects + Sex Math)

For random-bred Domestic Shorthairs (the ~90% of household cats without a pedigree), **coat color is NOT a breed**, and pigment genes rarely rewrite brain circuits directly. Yet four concrete biological and psychological forces make coat-color personalities feel intensely real to cat owners:

1. **Human Expectation Bias Is Measurable (Delgado, Munera, & Reevy, 2012, *Anthrozoös*, $n = 189$):** People strongly attribute distinct traits to coat colors—rating **orange cats as "friendly"**, **tricolor/tortoiseshell cats as "intolerant" and "aloof"**, **white cats as "shy, calm, and less active"**, and giving black cats neutral or negative adoption bias ("Black Cat Syndrome"). Notably, respondents rated *all* coat colors equally "stubborn."
2. **Modest Owner-Reported "Tortitude" Signal (Stelow, Bain, & Kass, 2016, *J. Appl. Anim. Welf. Sci.*, $n = 1{,}274$ cats):** Tortoiseshell, calico, and torbie females scored slightly higher in everyday human-challenge/handling reactivity than other females (mean `2.5` vs. `2.0`, $p = 0.001$), and black-and-white males scored slightly higher than other males (`2.0` vs. `1.5`, $p = 0.008$). Crucially, the effect size was modest and **dwarfed by individual temperament and early socialization**.
3. **The 2025 Orange-Cat Genetic Breakthrough (`ARHGAP36`):** In back-to-back May 2025 *Current Biology* studies, **Kaelin et al. (2025, Stanford)** and **Toh / Sasaki et al. (2025, Kyushu University)** identified the long-sought sex-linked Orange (`O`) mutation: a feline-unique **~5.1 kb intronic deletion** on the X chromosome causing ectopic, ~13-fold overexpression of **`ARHGAP36`** specifically inside pigment cells (melanocytes), suppressing dark eumelanin and switching hair pigment to orange pheomelanin.
   - **Chromosome Math Explains Sex Ratios:** Because `ARHGAP36` sits on the X chromosome, males (`XY`) need only **one** copy to be solid orange (~75–80% of orange cats are male), whereas females (`XX`) need **two** copies. Heterozygous females (`X^O X^o`) undergo random embryonic **X-inactivation (Lyonization)**, producing **~99.9% female tortoiseshell and calico mosaics** (rare male calicos, ~1 in 3,000, are typically sterile `XXY` or chimeras).
   - **Brain Expression Check:** Kaelin et al. specifically tested `ARHGAP36` expression in feline **brain tissue** and found **no difference** between orange and non-orange cats—suggesting the lovable "goofy/chaotic orange boy" legend is most likely driven by the **~80% male sex ratio** (males scored bolder and higher in human sociability in Mikkola et al., 2021) combined with human confirmation bias!
4. **True Pleiotropic Coat-Linked Physiology:** Three coat genes *do* directly reshape sensory or thermal experience:
   - **Dominant White (`KIT`, David et al., 2014) → Hearing:** Disrupted neural-crest melanocyte migration into the inner ear causes Scheibe-type congenital sensorineural deafness in **~65–85%** of two-blue-eyed white cats, **~40%** of odd-eyed white cats, and **~17–22%** of non-blue-eyed white cats (Geigy et al., 2007; Strain, 2015).
   - **Hairlessness (`KRT71`, Gandolfi et al., 2010) → Thermoregulation:** Near-zero fur insulation shifts perceived room cold dramatically upward, turning Sphynx cats into relentless sunbeam and warm-lap heat-seekers.
   - **Colorpoint (`TYR`, Lyons et al., 2005) → Oriental Heritage:** Temperature-sensitive tyrosinase colorpoint coats strongly co-travel with hyper-vocal, velcro-bonded Siamese ancestry.

### 1.3 Individual Variation Still Dominates (The Feline Five)

Even within the most behaviorally distinct pedigree breed, **individual differences across the Feline Five** (Litchfield et al., 2017, $n = 2{,}802$) and kitten socialization remain massive. Two Ragdolls or two Orange Tabbies will never act like identical robots.

### 1.4 Evidence Summary Matrix: What Actually Drives Cat Behavior?

| Driver of Behavior | Peer-Reviewed Strength | Biological Mechanism | How Our Desktop Companion App Uses It |
|---|---|---|---|
| **Pedigree Breed Heritage** | **Strong** ($h^2 = 0.40\text{–}0.53$; Salonen 2019; Mikkola 2021) | Multi-decade selective breeding from regional landraces or wild hybrids (*P. bengalensis*) | Sets meaningful **Feline Five baseline priors** + vocal/perch/water scalars (e.g., Siamese `2.2×` vocal, Bengal `+0.45` perch, British Shorthair low activity). |
| **Pleiotropic Coat/Skin Genes** | **Strong** (`KIT`, `KRT71`, `TYR`) | Direct physiological side effects on inner ear melanocytes or thermal insulation | Drives Sphynx `1.7×` sunbeam heat-seeking; inspires optional respectful `VisualOrient` quirk for blue/odd-eyed white cats. |
| **Sex-Linked Coat Skew** | **Indirect / Moderate** (Kaelin 2025; Toh 2025; Mikkola 2021) | X-linked `ARHGAP36` makes orange ~80% male (bolder/social) and tortie/calico ~99.9% female | Gently colors Orange Tabby boldness and Calico/Tortie selectivity without hard-locking gender or caricaturing biology. |
| **Owner-Reported Coat Trends** | **Modest** (Stelow 2016; Wilhelmy 2016) | Slight handling/reactivity shifts in tortie/calico & bicolor surveys; red prey interest | Gives Torties/Calicos crisp, expressive petting boundaries that teach consent—never hostile or aggressive. |
| **Cultural Coat Folklore** | **Expectation Only** (Delgado 2012) | Human confirmation bias ("orange brain cell," "tuxedo sophistication") | Light, affectionate quirk seasoning (e.g., goofy Orange distraction, Tuxedo box inspection) that delights players without breaking realism. |
| **Individuality & Socialization** | **Dominant** (Litchfield 2017; Mikkola 2022) | Individual genetics + early life + learned bond with *you* | Adds clamped Gaussian jitter ($\sigma = 0.08$) per adoption + 4-phase trust progression so **your** cat becomes uniquely yours. |

---

## 2. Encyclopedia of 16 Iconic Cat Types: "What It Looks Like → What It Actually Does"

### Group A — Classic Domestic Shorthair (DSH) Coat Archetypes (Core V1 Launch Roster)

*All 8 Group A cats share our single ~14 MB realistic DSH base mesh + 64-joint skeleton (`08` **Visual Tier A — Zero Extra Geometry**), powered purely by our 32-byte procedural `CoatGenome` + iris color—unlocking 8 instantly recognizable cats with zero asset bloat.*

#### 1. Orange / Ginger Mackerel Tabby ("Marmalade / One Shared Brain Cell")
- **Visual & Genetic Signature *(Visual Tier A)*:** Warm apricot-to-ginger striped coat, forehead `"M"`, pink nose leather (often gaining harmless dark age freckles called *lentigo*), and amber, gold, or green eyes. Because X-linked `ARHGAP36` orange is epistatic over solid black, **every orange cat shows tabby stripes, swirls, or ticking**, and **~75–80% are male** (Kaelin et al., 2025; Toh et al., 2025).
- **Science vs. Folklore:** No brain `ARHGAP36` difference was found in Stanford tissue assays, yet humans strongly perceive orange cats as friendliest (Delgado et al., 2012), Wilhelmy et al. (2016) found elevated prey interest in red coats, and the ~80% male ratio overlaps with higher male boldness/sociability (Mikkola et al., 2021).
- **What It Actually Does:** Sunny, bold, food-motivated extrovert. Skips prolonged Day-1 hiding, flops belly-up right in the center of the rug, chases wand toys with exuberant (slightly goofy) enthusiasm, and reliably starts patrolling his bowl 35–40 minutes before dinner with upbeat chirrups.
- **Desktop Signature Moment:** Mid-stalk, he pauses with a serious dilated-pupil stare, gets hilariously distracted by a floating dust mote, does a tiny hop-pivoting bat, then plops onto his side in the sunbeam for an unbothered nap.

#### 2. Brown / Classic ("Standard Issue") Tabby
- **Visual & Genetic Signature *(Visual Tier A)*:** The ancestral *Felis lybica* camouflage coat—warm tawny-brown agouti ticked fur banded with charcoal-black vertical mackerel stripes (`Taqpep` wild-type) or marbled classic bullseye whorls (`Taqpep` recessive; Kaelin et al., 2012), crisp forehead `"M"`, dark eyeliner rings, brick-pink nose outlined in black, and green or hazel-gold eyes.
- **Science vs. Folklore:** Represents the unmodified wild-type domestic cat baseline (Salonen et al., 2019 *house cat / shorthair landrace*)—balanced activity, natural alertness, and authentic predator-companion equilibrium.
- **What It Actually Does:** Resourceful, observant, quintessential everyday cat. Balances crisp stealth stalks during dusk play with calm sunbeam loafing, methodical perimeter patrols, and intense window bird-watching—earning deep reciprocal trust steadily over 2–3 weeks.
- **Desktop Signature Moment:** Textbook silent direct-register stroll along the window ledge, freezing into a low-belly crouch to emit crisp `"ekekek"` bird chatter before turning to give you a warm slow blink.

#### 3. Tuxedo (Bicolor Black & White)
- **Visual & Genetic Signature *(Visual Tier A)*:** Sleek jet-black "formal coat" paired with a crisp white chest bib, white toes/socks, and often an asymmetric white chin or cheek splash—driven by partial `KIT` white-spotting alleles slowing embryonic melanocyte migration toward the ventral midline and paws (David et al., 2014). Bright chartreuse or golden-green eyes.
- **Science vs. Folklore:** Bicolor/piebald cats showed decreased stranger-directed aggression in Wilhelmy et al. (2016), slightly higher spiritedness in male handling surveys (Stelow et al., 2016), and hold massive cultural acclaim as clever, inquisitive, slightly dramatic characters.
- **What It Actually Does:** Clever, outspoken, highly curious investigator. Immediately inspects moved bowls, newly placed cardboard boxes, or lively cursor trails, chats back with snappy rising chirrups, and alternates playful evening zoomies with formal Sphinx-pose supervision near your workspace.
- **Desktop Signature Moment:** The instant a box or new prop appears in the room, he trots straight over, sniffs all four corners with whiskers fanned wide, steps inside neatly with white paws tucked, and chirps proudly.

#### 4. Calico & Tortoiseshell ("Tortie")
- **Visual & Genetic Signature *(Visual Tier A)*:** **~99.9% female** pigment mosaics born from random embryonic X-chromosome inactivation (Lyonization) across heterozygous `ARHGAP36` alleles: **Tortoiseshell** weaves brindled swirls of jet black and glowing ember-orange/gold; **Calico** adds `KIT` white-spotting, separating the black and orange into bold tri-color blocks over white (Kaelin et al., 2025). Vivid amber, copper, or green eyes.
- **Science vs. Folklore:** "Tortitude" has both strong cultural attribution (Delgado et al., 2012) and a modest statistical echo in UC Davis survey data (Stelow et al., 2016: slightly higher handling/everyday challenge scores in tortie/calico/torbie females, $p = 0.001$).
- **What It Actually Does:** Expressive, fiercely devoted one-person companion with **unmistakable personal boundaries**. She loves Tier 1 chin/cheek scratches deeply, yet signals Stage 2–3 overstimulation (`airplane ears`, `cutaneous trunci` back-skin ripple, brisk tail slap) more crisply than a Ragdoll—teaching non-cat-owners real feline consent, then rewarding respectful pauses with loyal shadowing and intense slow blinks.
- **Desktop Signature Moment:** Sniffs stale leftover food, briskly performs "phantom floor burying" beside the dish with a tiny dissatisfied huff, then leaps onto the highest perch to stare meaningfully until fresh warm food arrives.

#### 5. Solid Black ("Void" / Bombay-Like)
- **Visual & Genetic Signature *(Visual Tier A)*:** Liquid-gloss obsidian coat caused by a recessive deletion in **`ASIP`** (agouti signaling protein; Eizirik et al., 2003) that fills every hair shaft with rich eumelanin—while faintly revealing hidden "ghost tabby stripes" only when direct golden sunlight hits the fur! Luminous gold, amber, or copper eyes.
- **Science vs. Folklore:** Despite centuries of folklore and shelter "Black Cat Syndrome" (Delgado et al., 2012), science shows **zero negative behavioral link** to black coats; in fact, owners and sleek Bombay breed profiles prize black cats as calm, silky, deeply affectionate "velcro shadows."
- **What It Actually Does:** Serene, velvet-quiet, deeply bonded shadow companion. Pads noiselessly up to settle right beside your desk edge, delivers rich low-frequency purrs on gentle temple scratches, and contrasts dramatically with glowing amber eyes in cozy dusk lighting.
- **Desktop Signature Moment:** Curls silently in a warm golden sunbeam where faint phantom stripes shimmer across her glossy flank, blinking slowly with luminous amber eyes every time your cursor drifts near.

#### 6. Solid White (Blue, Amber, or Odd-Eyed Heterochromia)
- **Visual & Genetic Signature *(Visual Tier A)*:** Pure snow-white coat masking all other pigment loci via the dominant **`KIT`** retroviral insertion (`W`; David et al., 2014), with delicate pink nose leather, pink toe beans, and glowing backlit pink ears. Eyes appear sapphire blue, luminous amber/gold, or striking **odd-eyed heterochromia** (one blue, one gold).
- **Science & Welfare Nuance:** Delgado et al. (2012) found humans perceive white cats as calmer and shyer. Biologically, Dominant White (`W`) blocks melanocyte migration into the cochlear stria vascularis, causing congenital sensorineural deafness in **~65–85%** of two-blue-eyed white cats, **~40%** of odd-eyed white cats, and **~17–22%** of non-blue-eyed white cats (Geigy et al., 2007; Strain, 2015).
- **What It Actually Does:** Tranquil, graceful, sun-loving presence. Slightly cautious on Day 1–2 before warming into a gentle, peaceful lap and windowsill companion. *Respectful Ethical Design:* Never simulate frustrating medical handicaps; by default she responds normally, with an optional warm **`VisualOrient` quirk** for blue/odd-eyed white cats where she reacts extra expressively to visual waves, floor sunbeams, and cursor light motion while staying peacefully unbothered by sudden off-screen noises!
- **Desktop Signature Moment:** Stretches luxuriously along the bright afternoon windowsill with soft pink sunlight glowing translucently through her ears, lifting her chin eagerly toward a gentle visual hand-wave.

#### 7. Grey / Blue Solid (DSH Blue & Russian Blue Archetype)
- **Visual & Genetic Signature *(Visual Tier A coat; optional Tier B Russian Blue morph)*:** Velvety slate-to-pewter blue coat produced by a recessive 1-bp deletion in **`MLPH`** (melanophilin `d/d`; Ishida et al., 2006) clumping dark melanin granules; Russian Blue lines add translucent silver hair-tip sheen and striking emerald-green eyes.
- **Science vs. Folklore:** One of the clearest replicated findings in feline behavior science: across **both** Salonen et al. (2019) and Mikkola et al. (2021), **Russian Blues ranked #1 in shyness toward strangers and novel objects**, *while* ranking high in **contact-seeking with their bonded human** and lowest in compulsive wool-sucking!
- **What It Actually Does:** The quintessential **"slow-burn introvert who bonds for life."** Watches fast cursor motions cautiously from elevated shelves on Days 1–3, treasures clockwork predictable daily routines (low impulsiveness), prefers spotless wide bowls and fresh fountain water, and—once Phase 3–4 trust is earned—delivers whisper-soft chirps and quiet, unwavering devotion to *you* alone.
- **Desktop Signature Moment:** After days of watching quietly from the bookshelf, she finally steps softly onto your desk corner at your exact evening break time, gently touches your cursor with a velvet paw, and closes her emerald eyes in a deep slow blink.

#### 8. Siamese / Colorpoint
- **Visual & Genetic Signature *(Visual Tier A coat; optional Tier B Oriental wedge morph)*:** Pale cream torso contrasting with dark seal, chocolate, or blue "points" across the face mask, ears, paws, and tail, plus vivid sapphire-blue eyes—caused by a **temperature-sensitive missense mutation (`p.Gly302Arg`) in tyrosinase (`TYR`)** (Lyons et al., 2005) that only synthesizes melanin on cooler body extremities (< ~34°C).
- **Science vs. Folklore:** Universally verified across **Mikkola et al. (2021)** (#1 highest *sociability toward humans*, explicitly loading `"talks to people"`, `"reacts by vocalizing"`, and `"vocalizes when left alone"`), **Salonen et al. (2019)** (top human contact-seeking), **Hart & Hart (2013)** (#1 vocalization & affection demand), and **Wilhelmy et al. (2016)** (heightened separation sensitivity in Siamese/Tonkinese lines).
- **What It Actually Does:** The **hyper-vocal, dog-like velcro conversationalist**. Launches lively musical trill-and-meow dialogues every time you open the app, answers back when petted or clicked, follows your active window side-to-side, hates being ignored, and curls warmly against your workspace. *(Automatically honors Focus/Quiet Mode so she switches to silent expressive gaze and slow blinks during meetings!)*
- **Desktop Signature Moment:** The second you launch the app after work, she trots straight to the screen edge with a quivering vertical `"?"` tail and delivers an expressive three-note rising `"mrrp-mrow-brrrp!"` welcome conversation.

---

### Group B — Distinct Iconic Pedigree Archetypes (V1.5 / Phase 2–3 Expansion Roster)

*These 8 beloved pedigree breeds combine parametric morph targets (`08` **Visual Tier B**) or dedicated semi-longhair/hairless surface extensions (`08` **Visual Tier C**) with deeply distinct, empirically measured breed temperaments.*

#### 9. British Shorthair
- **Visual & Genetic Signature *(Visual Tier B — Cobby Morph)*:** Stocky, dense muscular torso, broad rounded cheeks/jowls ("teddy-bear grin"), small rounded ears, ultra-plush short double coat (iconic British Blue, silver tabby, or cream), and huge round copper-amber eyes.
- **Science vs. Folklore:** **Salonen et al. (2019)** ranked British Shorthairs **lowest in activity level**, **highest in independent/decreased constant contact-seeking**, **lowest in aggression**, and **lowest in behavior problems**—anchoring the Placid cluster (replicated in Mikkola et al., 2021).
- **What It Actually Does:** **Dignified, zen "alongside-you" companion.** Never frantic, rarely climbs tall perches, and prefers loafing politely *beside* you rather than demanding to sit *on* you. Logs serene 15.5–16 hr nap days, enjoys brief respectful chin scratches, and radiates calm, unbothered British dignity.
- **Desktop Signature Moment:** Settles into a mathematically round plush loaf at the quiet corner of your desk for two hours straight, occasionally offering one dignified copper-eyed slow blink as you work.

#### 10. Ragdoll
- **Visual & Genetic Signature *(Visual Tier C — Semi-Longhair Cards + Shells)*:** Large, silky semi-longhair with Siamese-derived `TYR` colorpoint markings (seal, blue, bicolor, or white-mitted paws), feathered neck ruff, plumed tail, and large bright blue eyes.
- **Science vs. Folklore:** **Salonen et al. (2019)** and **Mikkola et al. (2021)** confirmed Ragdolls sit near the bottom in activity/climbing and aggression, while Hart & Hart (2013) document their celebrated placid, gentle "puppy-cat" handling tolerance. Salonen et al. also uncovered a genetic correlation showing selection for ultra-calm inactivity produces an easygoing, non-demanding presence.
- **What It Actually Does:** **Low-altitude, ultra-docile plush melter.** Skips tall vertical climbs in favor of soft floor rugs and low cushions; goes visibly heavy and limp ("ragdoll melt") under gentle strokes with the slowest petting overstimulation buildup of any archetype; follows you gently from spot to spot and greets with soft airy trills.
- **Desktop Signature Moment:** You stroke her cheeks twice and she slowly rolls sideways into a plush half-moon puddle, limbs completely relaxed, purring smoothly for minutes without a single tail twitch.

#### 11. Maine Coon
- **Visual & Genetic Signature *(Visual Tier C — Semi-Longhair + Lynx-Tip Tufts)*:** Majestic "gentle giant"—large muscular rectangular frame, sculpted square muzzle, tall ears crowned with wild **lynx-tip tufts**, lion-like neck ruff, bushy plumed tail, and shaggy water-resistant coat (classic brown or silver tabby).
- **Science vs. Folklore:** **Salonen et al. (2019)** and **Mikkola et al. (2021)** confirmed strong human contact-seeking and sustained adult playfulness alongside sturdy confidence (with mild touch sensitivity near the caudal back—so she strongly favors head/chin/ruff scratches!). Widely documented for communicating in **tiny musical chirps and trills** rather than loud meows, plus an iconic fascination with running water.
- **What It Actually Does:** **Chirpy, water-loving gentle giant.** Speaks almost exclusively in high-pitched musical `"brrrp?"` trills that hilariously contrast with her impressive size, paddles curiously at the water fountain with big tufted paws, stays enthusiastically playful into adulthood, and sprawls like a regal lion across the afternoon rug.
- **Desktop Signature Moment:** Lingers beside the desktop water fountain, gently dipping a huge furry paw into the stream, shaking off two droplets, and chirping softly up at you.

#### 12. Bengal
- **Visual & Genetic Signature *(Visual Tier B — Athletic Morph + Rosette Glitter Shader)*:** Sleek, muscular athlete with small rounded ears, long hind legs, and a shimmering "glitter" coat patterned with high-contrast **two-tone leopard rosettes** or marbled swirls—created by crossing domestic cats with the wild Asian leopard cat (*Prionailurus bengalensis*) and backcrossing 4+ generations.
- **Science vs. Folklore:** Across **Salonen et al. (2019)**, **Mikkola et al. (2021)**, and **Wilhelmy et al. (2016)**, Bengals ranked **#1 in activity/playfulness and predatory drive**, paired with heightened novelty alertness (clustering with Russian Blues in Salonen's high-extraversion/alert cluster) and legendary love for interactive water play.
- **What It Actually Does:** **High-octane vertical parkour athlete.** Burns predatory energy fastest of all 16 types, leaps effortlessly to the **highest vertical perch** in the room, splashes enthusiastically at moving water, chatters intensely at window birds, and launches dazzling dusk zoomies before crashing into twitchy REM sleep.
- **Desktop Signature Moment:** Coils into a laser-focused crouch, launches in one fluid spring onto the tallest shelf in the room, surveys her kingdom with glowing saucer eyes, and chirps boldly for the feather wand.

#### 13. Abyssinian
- **Visual & Genetic Signature *(Visual Tier B — Foreign/Slender Morph)*:** Lithe, streamlined mini-cougar silhouette with large cupped alert ears, almond green/gold eyes, and a warm ruddy/cinnamon **ticked agouti coat**—where variants in **`Dkk4`** (Kaelin et al., 2021, *Nature Communications*) erase body stripes while preserving 4–6 shimmering pigment bands along every single hair shaft.
- **Science vs. Folklore:** **Mikkola et al. (2021)** ranked Abyssinians **#1 boldest (lowest fearfulness of all 26 breed groups!)** and near the very top in both **activity/playfulness** and **sociability toward humans** (replicated across Salonen et al., 2019 and Wilhelmy et al., 2016).
- **What It Actually Does:** **Fearless, tireless vertical explorer.** Zero stranger shyness from Minute 1—trots straight over to audit every click, cursor sweep, and new room object, hops between elevated vantage points throughout the day, and balances high curiosity with warm, interactive social play.
- **Desktop Signature Moment:** Walks right across the top perch peering intently down at your moving cursor like a tiny scientist, chirping a crisp bell-like trill whenever you wiggle a toy nearby.

#### 14. American Shorthair (Silver Classic Tabby)
- **Visual & Genetic Signature *(Visual Tier B — Mild Sturdy Morph)*:** Balanced, sturdy "working ship/farm cat" build (athletic yet solid, less extreme than the British Shorthair) famous for crisp **silver-and-charcoal classic marbled swirls** (`Taqpep` blotched + silver inhibitor) and bright emerald-green eyes.
- **Science vs. Folklore:** Bred from hardy North American working mouser lines for calm, adaptable family companionship—aligning with **Hart & Hart (2013)** and Salonen et al.'s (2019) European Shorthair analog (low behavior problems, steady moderate energy, easygoing friendliness).
- **What It Actually Does:** **Steady, unfussy, adaptable all-rounder.** Enjoys a brisk dusk toy-mouse chase, grazes politely without frantic begging, entrains smoothly to shifting work or gaming schedules, and shifts cleanly between lively interactive play and calm self-sufficient rest.
- **Desktop Signature Moment:** Smoothly finishes a 5-minute evening mouse-toy hunt, grooms her silver marbled paws neatly for 30 seconds, and curls up in the warm lamp pool as you wind down.

#### 15. Scottish Fold *(With Transparent Veterinary Welfare Note)*
- **Visual & Genetic Signature *(Visual Tier B — Round Morph + Folded Ear Tips)*:** Owl-round head, huge luminous circular eyes, plush short coat, and distinctive forward-folded ear tips.
- **Real-World Genetics & Ethical Welfare Note (Essential for Non-Cat-Owners):** The ear fold is caused by a dominant missense mutation in **`TRPV4` (`c.1024G>T`, `p.V342F`; Gandolfi et al., 2016, *Osteoarthritis and Cartilage*)**, causing **osteochondrodysplasia**—systemic abnormal cartilage and bone growth leading to progressive, painful joint and skeletal deformities in *all* homozygous folds and varying degrees of lifelong arthritis in *every* heterozygous fold. Because of this welfare burden, major feline welfare bodies and registries (including UK GCCF, FIFe, and several European nations) ban or refuse to register Fold breeding.
- **What It Actually Does (Ethical Digital Framing):** Renowned for a quiet, sweet, gentle, low-jumping disposition and relaxed cushion sitting ("Buddha sit"). *Product Ethics Rule:* Our digital companion is 100% healthy and pain-free, **and** any optional Phase 2–3 Fold preset displays a warm 2-sentence veterinary transparency card explaining `TRPV4` so players never impulse-buy real-life Folds, while spotlighting healthy upright-eared **British Shorthair / Scottish Straight** as the natural round-faced equivalent!
- **Desktop Signature Moment:** Tucks neatly onto a soft low floor cushion in an adorable relaxed sit, blinking wide owl-round eyes softly as she purrs at whisper volume.

#### 16. Sphynx
- **Visual & Genetic Signature *(Visual Tier C — Hairless Suede Shader, 0 Fur Shells)*:** Hairless velvety suede skin (covered only in microscopic peach-fuzz down) with sculptural brow, neck, and belly wrinkles, huge bat-like ears, lemon-shaped eyes, and warm visible skin translucency—caused by a recessive mutation in **`KRT71`** (Gandolfi et al., 2010, *Mammalian Genome*), closely related to the curly-coated Devon Rex.
- **Science vs. Folklore:** In **Mikkola et al. (2021)** (grouped with closely related Devon Rex) and harmonized cross-cohort personality analyses, Sphynx lines stand out for **extraordinarily low fearfulness/Neuroticism**, **very high Agreeableness**, and **top human contact-seeking** (Hart & Hart, 2013 similarly place Sphynx at the peak of affection and attention-seeking). With zero insulating coat, standard 21°C rooms sit far below thermal comfort—creating genuine biological heat-seeking!
- **What It Actually Does:** **Fearless, clownish living hot-water bottle.** Zero shyness from Hour 1; practically throws himself into warm sunbeams (`1.7×` thermal pull), tunnels under fleece blankets, eats heartily to fuel high thermoregulatory metabolism, begs eagerly for warm hand contact, and erupts into a loud motorboat purr the moment you stroke his warm brow.
- **Desktop Signature Moment:** Tracks the afternoon sunbeam polygon centimeter-by-centimeter across the rug like a solar panel, wrinkling his forehead in pure bliss as warm golden light hits his velvety belly.

---

## 3. Master "Look → Behavior" Comparison Matrix (All 16 Archetypes)

| # | Archetype *(Release / Visual Tier)* | Visual Signature | Energy / Play | Vocal Style | Affection / Lap Style | Stranger Shyness | Water / Food Quirks | Signature Daily Micro-Behavior | Ideal Player Match |
|---|---|---|---|---|---|---|---|---|---|
| **1** | **Orange Tabby** *(V1 / Tier A)* | Warm ginger stripes, `"M"`, pink nose | Med–High (goofy bursts) | Friendly chirps, mealtime meows | Bold, belly-up rug flopper | Very Low | **Food-motivated**; early bowl patrol | Distracted mid-pounce; theatrical open-floor sprawls | Players wanting sunny, silly comic relief |
| **2** | **Brown Tabby** *(V1 / Tier A)* | Wild-type brown/black stripes or swirls | Balanced Medium | Textbook balanced mix | Warm, reciprocal, earned | Low–Med | Classic small grazes + hunting play | Textbook stealth stalk → sunbeam nap → patrol | Non-cat-owners wanting quintessential cat |
| **3** | **Tuxedo** *(V1 / Tier A)* | Glossy black + white bib & socks | Med–High (curious) | Expressive chirps & rising meows | Social desk supervisor | Low | Curious taster; paws stray kibbles | Immediately audits new boxes & moved items | Players who love clever, interactive curiosity |
| **4** | **Calico / Tortie** *(V1 / Tier A)* | Tri-color / brindled black-orange (~99.9% F) | Medium (spirited) | Opinionated trills, crisp huffs | **Fiercely loyal to 1 person**; crisp limits | Medium | Picky about stale wet food / deep bowls | Teaches consent petting; dramatic slow blinks | Players who savor winning a sassy soul |
| **5** | **Solid Black** *(V1 / Tier A)* | Liquid obsidian + amber/gold eyes | Medium | Soft melodic purrs, quiet meows | Devoted "velcro shadow" | Low–Med | Polite eater; loves warm wet aroma | Ghost-stripes gleam in sunbeam; melts beside desk | Cozy minimalists & quiet focus companions |
| **6** | **Solid White** *(V1 / Tier A)* | Pure white, pink ears, blue/gold/odd eyes | Low–Med | Soft delicate chirps | Serene, gentle lap-warmer | Med–Low | Prefers wide spotless dish & fountain | Backlit pink ears; optional visual-cue orienting | Players seeking tranquil, ethereal calm |
| **7** | **Grey / Russian Blue** *(V1 / Tier A–B)* | Silvery-blue plush coat, emerald eyes | Medium (routine) | Quiet, polite, rare soft meows | **Slow-burn deep 1-person loyalty** | **High** (Days 1–3) | Routine clockwork eater; tidy & fussy | High-perch observer early → devoted desk buddy | Introverts & routine-lovers who prize earned trust |
| **8** | **Siamese** *(V1 / Tier A–B)* | Cream torso, dark points, sapphire eyes | High (mental) | **#1 Most Vocal** — musical trills & talks back | **Velcro companion**; seeks active gaze | Low | Loves warm fragrant meals; vocal reminder | Holds full back-and-forth trill chats on launch | Players wanting lively, chatty warmth |
| **9** | **British Shorthair** *(V1.5 / Tier B)* | Cobby plush teddy, broad cheeks, copper eyes | **Lowest** (zen) | Rare, soft, understated | **Sits *beside* you**, not on lap | Low–Med | Calm steady grazer; zero frantic begging | Solemn loaf supervision from desk corner (16h naps) | Deep-work pros wanting calm, zero-drama presence |
| **10** | **Ragdoll** *(V1.5 / Tier C)* | Large silky colorpoint, vivid blue eyes | Low (floor-level) | Soft airy trills & tiny mews | **Goes limp/melts** under petting; follows | Very Low | Gentle eater; prefers low-altitude bowls | Flops heavily beside you; lowest overstimulation | Players wanting maximum gentle stress relief |
| **11** | **Maine Coon** *(V2 / Tier C)* | Giant tufted lynx-ears, ruff, plumed tail | Med–High (playful adult) | **Musical chirps & trills** (rarely loud meow) | Friendly companion beside/near you | Low | **Water-fascinated**; dips paw in fountain | Chirrups on approach; playful fountain splashing | Players who love majestic, charismatic giants |
| **12** | **Bengal** *(V1.5 / Tier B)* | Sleek athletic glitter coat, leopard rosettes | **#1 Highest** (parkour) | Bold, energetic chirps & chatters | Play-bonded interactive partner | Med (novelty-alert) | **Obsessed with running water** & prey play | Claims highest perch; intense bird-chatter & zoomies | Players wanting active wand play & wild elegance |
| **13** | **Abyssinian** *(V1.5 / Tier B)* | Sleek ruddy ticked agouti, huge alert ears | **Very High** (explorer) | Soft bright bell-like chirrups | Interactive, curious desk-inspector | **Lowest (#1 boldest)** | Eats quickly to return to exploring | Inspects every corner, shelf, and cursor sweep | Players who love lively, bold, curious explorers |
| **14** | **American Shorthair** *(V1.5 / Tier B)* | Sturdy classic silver-swirl tabby, green eyes | Balanced Medium | Mild, polite, occasional trill | Easygoing, friendly all-rounder | Low | Unfussy steady eater; loves toy-mouse play | Clockwork dusk play burst → cozy rug curl | Players wanting classic, low-maintenance balance |
| **15** | **Scottish Fold** *(V2\* / Tier B)* | Owl-round face, folded ear tips, plush | Low (gentle) | Quiet tiny squeaks & soft purr | Sweet, gentle, quiet cushion companion | Low | Calm polite eater; prefers soft low spots | Relaxed cushion sit; soft gentle slow blinks | Cozy aesthetic fans *(paired w/ welfare info card)* |
| **16** | **Sphynx** *(V2 / Tier C)* | Wrinkled suede hairless skin, huge ears | High (clownish) | Expressive warm purrs & cheerful calls | **Ultra-extroverted heat-seeking cuddler** | **Very Low** | High metabolic appetite; eats heartily | Relentless sunbeam & warm-surface magnet; loud purr | Players wanting maximum quirky, snuggly warmth |

*\*Scottish Fold (V2) ships with a transparent `TRPV4` veterinary welfare note while promoting healthy British Shorthair / Scottish Straight alternatives.*

---

## 4. Direct Translation into `cat-core` Rust Simulation Parameters

To keep `cat-core` cleanly data-driven and free of fragile `if breed == Siamese` branching (extending [`03-cat-ai-brain-and-motion-architecture.md`](./03-cat-ai-brain-and-motion-architecture.md) §2.2), every breed or coat archetype compiles into a tiny **40-byte zero-padding `BreedBehaviorProfile`** paired directly with `08`'s 80-byte `CatVisualGenome` (120 bytes combined per complete breed preset). At adoption, `cat-core` applies clamped Gaussian individual jitter ($\sigma = 0.08$, keeping cozy guardrails $N \in [0.08, 0.80]$ and $G \in [0.30, 0.96]$) so **breed heritage unmistakably shapes daily life while every adopted cat stays one-of-a-kind**.

### 4.1 Pure-Rust `BreedBehaviorProfile` Struct

```rust
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct BreedBehaviorProfile {
    pub id: BreedArchetypeId,  // #[repr(u8)] = 1 B
    pub quirks: [QuirkTag; 3], // #[repr(u8)] x 3 = 3 B (3rd slot has 30% random swap on roll)
    /// Feline Five baseline means in [0.0, 1.0] (Litchfield et al., 2017; applied in cat-core §2.2)
    pub neuroticism: f32,      // N: startle sensitivity, stranger shyness, shelter preference
    pub extraversion: f32,     // E: predatory energy build, curiosity, window-watch, awake ratio
    pub dominance: f32,        // D: meal-begging lead/insistence, high-perch claim
    pub impulsiveness: f32,    // I: decision softmax temp tau, zoomie rate, spontaneity
    pub agreeableness: f32,    // G: petting saturation resistance, social need, slow-blink rate
    /// Archetype sensory & behavioral multipliers (1.0 = neutral DSH baseline)
    pub vocal_chattiness: f32, // Scales trill/meow/reply frequency (0.55 quiet .. 2.20 Siamese)
    pub thermal_sunbeam: f32,  // Scales sunbeam/warm-anchor utility weight (0.90 .. 1.70 Sphynx)
    pub water_curiosity: f32,  // Scales fountain bonus A_flow & paw-dip play probability
    pub perch_elevation: f32,  // Vertical perch utility bias (-0.30 Ragdoll .. +0.45 Bengal)
} // Exact size: 4 B + 9 * 4 B = 40 bytes (zero padding)
```

### 4.2 Ready-to-Code Parameter Matrix for All 16 Archetypes

| Archetype | $N$ (Neur) | $E$ (Extr) | $D$ (Dom) | $I$ (Imp) | $G$ (Agr) | `vocal` | `thermal` | `water` | `perch` | Signature Quirk Tags (`[QuirkTag; 3]`) |
|---|---|---|---|---|---|---|---|---|---|---|
| **1. Orange Tabby** | `0.18` | `0.68` | `0.55` | `0.78` | `0.82` | `1.25` | `1.05` | `1.00` | `+0.05` | `FoodGourmand`, `BiscuitMaker`, `SunbeamChaser` |
| **2. Brown Tabby** | `0.35` | `0.60` | `0.48` | `0.50` | `0.65` | `1.00` | `1.00` | `1.00` | `+0.15` | `BirdChatterer`, `BoxObsessive`, `SunbeamChaser` |
| **3. Tuxedo** | `0.25` | `0.72` | `0.58` | `0.62` | `0.70` | `1.35` | `1.00` | `1.05` | `+0.15` | `BoxObsessive`, `ChattyGreeter`, `BirdChatterer` |
| **4. Calico / Tortie** | `0.42` | `0.58` | `0.72` | `0.56` | `0.48` | `1.20` | `1.05` | `1.00` | `+0.20` | `PhantomBurier`, `ChattyGreeter`, `PerchKing` |
| **5. Solid Black** | `0.30` | `0.55` | `0.42` | `0.45` | `0.78` | `0.90` | `1.15` | `1.00` | `+0.10` | `SunbeamChaser`, `VelcroShadow`, `BiscuitMaker` |
| **6. Solid White** | `0.45` | `0.44` | `0.38` | `0.36` | `0.72` | `0.80` | `1.20` | `1.10` | `+0.05` | `SunbeamChaser`, `FountainSnob`, `VisualOrient`\* |
| **7. Grey / Russian Blue** | `0.72` | `0.54` | `0.46` | `0.22` | `0.58` | `0.70` | `1.05` | `1.15` | `+0.25` | `PerchKing`, `FountainSnob`, `PhantomBurier` |
| **8. Siamese** | `0.32` | `0.82` | `0.70` | `0.60` | `0.84` | **`2.20`** | `1.20` | `1.05` | `+0.20` | `ChattyGreeter`, `VelcroShadow`, `BirdChatterer` |
| **9. British Shorthair** | `0.28` | `0.26` | `0.45` | `0.20` | `0.52` | `0.55` | `0.95` | `1.00` | `-0.10` | `BoxObsessive`, `SunbeamChaser`, `FoodGourmand` |
| **10. Ragdoll** | `0.22` | `0.32` | `0.25` | `0.24` | **`0.92`** | `0.85` | `1.05` | `1.00` | **`-0.30`** | `LapMelter`, `VelcroShadow`, `BiscuitMaker` |
| **11. Maine Coon** | `0.24` | `0.70` | `0.50` | `0.45` | `0.76` | `1.30`† | `0.90` | **`1.65`** | `+0.15` | `WaterPaddler`, `ChattyGreeter`, `BirdChatterer` |
| **12. Bengal** | `0.48` | **`0.94`** | `0.74` | **`0.82`** | `0.62` | `1.55` | `1.05` | **`1.75`** | **`+0.45`** | `PerchKing`, `WaterPaddler`, `BirdChatterer` |
| **13. Abyssinian** | **`0.12`** | **`0.90`** | `0.58` | `0.68` | `0.78` | `1.15` | `1.10` | `1.20` | **`+0.40`** | `PerchKing`, `BoxObsessive`, `BirdChatterer` |
| **14. American Shorthair** | `0.26` | `0.56` | `0.44` | `0.40` | `0.72` | `0.85` | `1.00` | `1.00` | `+0.05` | `BirdChatterer`, `SunbeamChaser`, `BoxObsessive` |
| **15. Scottish Fold** | `0.30` | `0.34` | `0.30` | `0.26` | `0.82` | `0.65` | `1.05` | `1.00` | `-0.25` | `LapMelter`, `BiscuitMaker`, `SunbeamChaser` |
| **16. Sphynx** | **`0.14`** | `0.86` | `0.52` | `0.74` | **`0.90`** | `1.45` | **`1.70`** | `1.10` | `+0.15` | `SunbeamChaser`, `VelcroShadow`, `FoodGourmand` |

*\*`VisualOrient` activates optionally on blue/odd-eyed Solid White cats. †Maine Coon's `vocal = 1.30` routes **85%** of vocal one-shots to musical rolled trills/chirrups (`350–550 Hz`) instead of long meows.*

### 4.3 Quirk Tag Registry & Exact `cat-core` Utility Hooks

Every `QuirkTag` cleanly modifies a single continuous weight or ritual branch inside `cat-core` (`03` §2.4):

| `QuirkTag` | Exact Mathematical Hook in `cat-core` | Player-Visible Charm |
|---|---|---|
| `SunbeamChaser` | `+0.18` utility bonus to `SunbeamNap`; re-evaluates sunbeam anchor drift every `12 min` | Physically shifts across the rug hour-by-hour to stay centered in sunlight. |
| `FountainSnob` | Elevates running-water multiplier $A_{\text{flow}}$ from `1.25` → `1.45`; adds paw-tap check on still bowls | Visibly prefers fountains and gingerly taps still water surfaces first. |
| `BoxObsessive` | `+0.25` utility bonus for enclosed `Box`/`Tray` anchors during `Patrol` & `Sleep` | Drops everything to audit and curl snugly inside any cardboard box or desk tray. |
| `BirdChatterer` | `2.0×` probability of emitting `ekekek` jaw-chatter one-shots during `WindowWatch` | Performs rapid animated jaw-clicking whenever birds or moths pass outside. |
| `ChattyGreeter` | `1.8×` probability of rising `"brrrp?"` trill on app launch, wake-up, or gaze lock | Replies audibly whenever you click near her or return from a break. |
| `BiscuitMaker` | `70%` chance (vs. `25%` base) of inserting 10–20 s rhythmic kneading before `Sleep` on soft fabric | Kneads blankets/cushions slowly with loud purring before curling up. |
| `PhantomBurier` | `60%` chance (vs. `15%` base) of 4 s floor-scraping animation after leaving leftover wet food | Authentically mimics ancestral food-caching scent-hiding after meals. |
| `FoodGourmand` | Extends `WaitLead` anticipation from `25 min` → `40 min` before learned mealtime; `+20%` wet-food valence | Shamelessly escorts you toward the food dish ahead of schedule with bright eyes. |
| `VelcroShadow` | `+0.22` proximity weight for anchors nearest the active player cursor / desktop edge | Quietly relocates to stay near your active window corner throughout the day. |
| `PerchKing` | Adds `+0.25` elevation score when `RoomAnchor.pos.y > 0.8 m` (or `RoomAnchor.elevation_safety >= 0.80`) during `Patrol` & `Sleep` | Claims the tallest bookshelf or window perch as a royal watchtower. |
| `LapMelter` | Cuts petting `stimulation_load` buildup $\gamma_{\text{zone}}$ by `0.70×` & triggers relaxed side-roll animation | Goes blissfully limp under strokes and enjoys marathon calm petting sessions. |
| `WaterPaddler` | Unlocks 15 s playful paw-dipping micro-ritual beside running water fountains | Dips a curious paw into the fountain stream and flicks tiny droplets playfully. |
| `VisualOrient` | Boosts cursor/light-flash orient salience `1.5×`; attenuates off-screen audio startle `0.35×` | Respectfully reflects deaf/visual-first white cats with extra-keen visual attention. |

### 4.4 Non-Cat-Owner Quick-Match Guide ("Which Cat Vibe Should You Pick First?")

| What You Want on Your Desktop | Best V1 Launch Pick *(Tier A)* | Best Expansion Pick *(Tier B/C)* | Why It Feels Instantly Right |
|---|---|---|---|
| **Quintessential real-cat experience** | **Brown Tabby** | **American Shorthair** | Pure balanced feline rhythm—curious, dignified, warm, zero extremes. |
| **Silly, sunny, bold mood-booster** | **Orange Tabby** | **Sphynx** | Immediate zero-shyness friendliness, goofy antics, shameless food/sunbeam love. |
| **Chatty interactive best friend** | **Siamese** | **Maine Coon** | Talks back with musical trills, greets every launch, tracks your work actively. |
| **Peaceful, zero-drama deep-work buddy** | **Solid Black** or **Solid White** | **British Shorthair** or **Ragdoll** | Soft purrs, quiet companionship beside your desk, serene long naps. |
| **Rewarding slow-burn earned trust** | **Grey / Russian Blue** or **Calico/Tortie** | **Bengal** | Cautious or fiercely selective at first—making Week 3–4 head-bunts unforgettable. |
| **High-energy play & parkour spectacle** | **Tuxedo** | **Bengal** or **Abyssinian** | Athletic vertical leaps, intense window chattering, and thrilling dusk zoomies. |

---

## 5. Key Scientific References

- **David, V. A., Menotti-Raymond, M., Wallace, A. C., Roelke, M., Kehler, J., Leighty, R., Eizirik, E., Hannah, S. S., Nelson, G., Schäffer, A. A., Connelly, C. J., O'Brien, S. J., & Ryugo, D. K. (2014).** Endogenous retrovirus insertion in the *KIT* oncogene determines white and white spotting in domestic cats. *G3: Genes|Genomes|Genetics*, 4(10), 1881–1891.
- **Delgado, M. M., Munera, J. D., & Reevy, G. M. (2012).** Human perceptions of coat color as an indicator of domestic cat personality. *Anthrozoös*, 25(4), 427–440.
- **Eizirik, E., Yuhki, N., Johnson, W. E., Menotti-Raymond, M., Hannah, S. S., & O'Brien, S. J. (2003).** Molecular genetics and evolution of melanism in the cat family. *Current Biology*, 13(5), 448–453.
- **Gandolfi, B., Outerbridge, C. A., Beresford, L. G., Myers, J. A., Pimentel, M., Alhaddad, H., Grahn, J. C., Grahn, R. A., & Lyons, L. A. (2010).** The naked truth: Sphynx and Devon Rex cat breed mutations in *KRT71*. *Mammalian Genome*, 21(9–10), 509–515.
- **Gandolfi, B., Alamri, S., Darby, W. G., Adhikari, B., Lattimer, J. C., Malik, R., Wade, C. M., Lyons, L. A., Cheng, J., Bateman, J. F., McIntyre, P., Lamandé, S. R., & Haase, B. (2016).** A dominant *TRPV4* variant underlies osteochondrodysplasia in Scottish Fold cats. *Osteoarthritis and Cartilage*, 24(8), 1441–1450.
- **Geigy, C. A., Heid, S., Steffen, F., Danielson, K., Jaggy, A., & Gaillard, C. (2007).** Does a pleiotropic gene explain deafness and blue irises in white cats? *The Veterinary Journal*, 173(3), 548–553.
- **Hart, B. L., & Hart, L. A. (2013).** *Your Ideal Cat: Insights into Breed and Gender Differences in Cat Behavior.* Purdue University Press.
- **Ishida, Y., David, V. A., Eizirik, E., Schäffer, A. A., Neelam, B. A., Roelke, M. E., Hannah, S. S., O'Brien, S. J., & Menotti-Raymond, M. (2006).** A homozygous single-base deletion in *MLPH* causes the dilute coat color phenotype in the domestic cat. *Genomics*, 88(6), 698–705.
- **Kaelin, C. B., Xu, X., Hong, L. Z., David, V. A., McGowan, K. A., Schmidt-Küntzel, A., Roelke, M. E., Pino, J., Pontius, J., Cooper, G. M., Manuel, H., Swanson, W. F., Marker, L., Harper, C. K., van Dyk, A., Yue, B., Mullikin, J. C., Warren, W. C., Eizirik, E., Kos, L., O'Brien, S. J., Barsh, G. S., & Menotti-Raymond, M. (2012).** Specifying and sustaining pigmentation patterns in domestic and wild cats. *Science*, 337(6101), 1536–1541.
- **Kaelin, C. B., McGowan, K. A., & Barsh, G. S. (2021).** Developmental genetics of color pattern establishment in cats. *Nature Communications*, 12, 5127.
- **Kaelin, C. B., McGowan, K. A., Trotman, J. C., Koroma, D. C., David, V. A., Menotti-Raymond, M., Graff, E. C., Schmidt-Küntzel, A., Oancea, E., & Barsh, G. S. (2025).** Molecular and genetic characterization of sex-linked orange coat color in the domestic cat. *Current Biology*, 35(12), 2826–2836.e5.
- **Litchfield, C. A., Quinton, G., Tindle, H., Chiera, B., Kikillus, K. H., & Roetman, P. (2017).** The 'Feline Five': An exploration of personality in pet cats (*Felis catus*). *PLOS ONE*, 12(8), e0183455.
- **Lyons, L. A., Imes, D. L., Rah, H. C., & Grahn, R. A. (2005).** Tyrosinase mutations associated with Siamese and Burmese patterns in the domestic cat (*Felis catus*). *Animal Genetics*, 36(2), 119–126.
- **Mikkola, S., Salonen, M., Hakanen, E., Sulkama, S., & Lohi, H. (2021).** Reliability and validity of seven feline behavior and personality traits. *Animals*, 11(7), 1991.
- **Mikkola, S., Salonen, M., Hakanen, E., & Lohi, H. (2022).** Fearfulness associates with problematic behaviors and poor socialization in cats. *iScience*, 25(10), 105265.
- **Salonen, M., Vapalahti, K., Tiira, K., Mäki-Tanila, A., & Lohi, H. (2019).** Breed differences of heritable behaviour traits in cats. *Scientific Reports*, 9, 7949.
- **Salonen, M., Mikkola, S., Hakanen, E., Sulkama, S., Puurunen, J., & Lohi, H. (2023).** Pet and owner personality and mental wellbeing associate with attachment to cats and dogs. *iScience*, 26(12), 108423.
- **Stelow, E. A., Bain, M. J., & Kass, P. H. (2016).** The relationship between coat color and aggressive behaviors in the domestic cat. *Journal of Applied Animal Welfare Science*, 19(1), 1–15.
- **Strain, G. M. (2015).** The genetics of deafness in domestic animals. *Frontiers in Veterinary Science*, 2, 29.
- **Takeuchi, Y., & Mori, Y. (2009).** Behavioral profiles of feline breeds in Japan. *Journal of Veterinary Medical Science*, 71(8), 1053–1057.
- **Toh, H., Au Yeung, W. K., Unoki, M., Matsumoto, Y., Miki, Y., Matsumura, Y., Baba, Y., Sado, T., Nakamura, Y., Matsuda, M., & Sasaki, H. (2025).** A deletion at the X-linked *ARHGAP36* gene locus is associated with the orange coloration of tortoiseshell and calico cats. *Current Biology*, 35(12), 2816–2825.e3.
- **Wilhelmy, J., Serpell, J., Brown, D., & Siracusa, C. (2016).** Behavioral associations with breed, coat type, and eye color in single-breed cats. *Journal of Veterinary Behavior*, 13, 80–87.
