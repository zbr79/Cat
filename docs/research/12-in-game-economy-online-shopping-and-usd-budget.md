# In-Game Economy, Online Pet Store & Realistic USD Budget Architecture

> **Purpose:** Deep-research economic, behavioral, UX, and pure-Rust systems dossier designing the complete offline solo economy for our realistic cat companion game. Establishes **verified 2026 US cat ownership cost benchmarks**, proves why **virtual US Dollars (`$USD`)** beat opaque fantasy coins/gems, balances **three player-selectable anti-grind economy modes** with an ironclad **zero-starvation pantry fallback**, specifies a warm **Chewy/PetSmart-inspired in-game Online Pet Store with doorstep parcel delivery and the science-backed "Empty Cardboard Box" event**, and delivers a **zero-dependency Rust 2024 economy state schema (`i64` integer cents) + `CAT0` `.cat` save-file binary extension** compatible with `crates/cat-core/src/save.rs`.
>
> **Evidence Bar:** Retail benchmarks and behavioral/ethology findings are labeled `HIGH` (2025–2026 primary retail listings, national surveys, or peer-reviewed studies), `MED` (cross-industry syntheses or extrapolated game-economy telemetry), or `LOW`/`GUESS` (initial balance tuning parameters subject to playtest iteration). Aligned with [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md), [`03-cat-ai-brain-and-motion-architecture.md`](./03-cat-ai-brain-and-motion-architecture.md), [`06-similar-apps-teardown-and-ideas.md`](./06-similar-apps-teardown-and-ideas.md), [`10-cat-food-recipes-and-real-prices.md`](./10-cat-food-recipes-and-real-prices.md), [`11-cat-apparel-collars-and-accessories.md`](./11-cat-apparel-collars-and-accessories.md), [`13-house-architecture-rooms-and-furniture.md`](./13-house-architecture-rooms-and-furniture.md), and [`15-full-owner-interactions-and-daily-life-loop.md`](./15-full-owner-interactions-and-daily-life-loop.md).

---

## Executive Summary

| Design Pillar | Core Decision | Evidence Basis |
| :--- | :--- | :--- |
| **Currency Unit** | **Virtual US Dollars (`$USD`)**, strictly offline play money, **\$0 real-money IAP**, zero currency conversion, zero loot boxes. | `HIGH` — Prelec & Loewenstein (1998) payment coupling; Kahneman & Tversky (1979) reference anchoring; Weyrdlets 2.0 (Mar 2026) backlash-driven exit from F2P premium gems. |
| **Real-World Calibration** | Startup non-medical kit calibrated to **\$150–\$400 USD**; recurring monthly food, litter, treats, and filters calibrated to **\$65–\$130 USD** (vet/insurance excluded because our cat stays healthy). | `HIGH` — Rover *Cost of Cat Parenthood* (May 2026), PawListed US Cost Guide (Nov 2026), Synchrony (2025), ASPCA, CPG Scout (Oct 2026), live 2026 Chewy/Walmart/Target SKUs. |
| **Anti-Grind Modes** | **3 switchable modes** (zero save loss): **Realistic Household Budget** (`$95/wk` stipend + cozy bonuses), **Relaxed Cozy** (`$220/wk` + free shipping), and **Sandbox Free-Buy** (unlimited `$USD`). | `MED` — 12-week deterministic cashflow model verified in §2.3; guarantees a `$180` oak cat tree takes ~1.5–2 weeks of cozy play, never chore grinding. |
| **Zero-Starvation Safety** | **Automatic Pantry Staple Fallback**: hitting `$0.00` NEVER starves or punishes the cat; free cupboard kibble, tap water, and basic clay litter remain infinitely available. | `HIGH` — Matches project zero-guilt floor in `crates/cat-core/src/save.rs` (`ZERO_GUILT_THRESHOLD_SECS`) and cozy-sim anti-punishment retention principles (`06`). |
| **Online Store & Delivery** | **PurrPost / WhiskerCart** in-game desktop browser app across **7 categories**, cat-humor reviews, `$49` free-shipping bundle cue, **3–8 min real-time courier drop**, and **Empty Cardboard Box Event**. | `HIGH` — MeasuringU 2025 pet e-commerce UX study (Chewy #1 at 94th pct SUPR-Q, 57% NPS, 83.3% Autoship); Vinke et al. (2014) & Smith et al. (2021) feline box science. |
| **Rust State & `.cat` Save** | Newtype `UsdCents(i64)` with checked/saturating arithmetic (zero floats), deterministic `BTreeMap`/sorted arrays, and `CAT0` v2 TLV chunk appended cleanly after the 300-byte V1 body with IEEE CRC32. | `HIGH` — Verified directly against `Cargo.toml` (`edition = "2024"`, `#![forbid(unsafe_code)]`, `unwrap_used = "deny"`, `as_conversions = "deny"`) and `crates/cat-core/src/save.rs`. |

---

## 1. Virtual US Dollars (`$USD`): 2026 US Cost Benchmarks & Psychology

### 1.1 Verified 2026 US Cat Ownership Cost Benchmarks (`HIGH`)

To make virtual cat parenthood feel unmistakably real—especially for players who have never owned a cat and are curious what living with one actually costs—every price tag in our store is anchored to **verified 2025–2026 US national surveys and live retail shelf prices**.

According to the **American Pet Products Association (APPA, March 2026)**, US pet spending reached **$158 billion** in 2025 as cat-owning households rose 5% to **53 million**. Meanwhile, **CPG Scout (October 2026)** documented that retail US pet food and treat shelf prices rose **25%** between January 2020 and August 2026 (with manufacturer list prices up 34%), and **Rover's May 2026 survey** of 1,000 US pet parents found **83%** experienced rising pet costs over the prior 12 months. Using 2026 figures—rather than stale pre-2020 estimates—keeps the catalog immediately recognizable to modern shoppers.

#### A. Non-Medical Startup Kit Benchmark (One-Time Setup Gear)

In real life, veterinary onboarding (spay/neuter, kitten vaccine series, microchip) and apartment pet deposits push Year-1 totals to `$1,100–$3,600` (PawListed Nov 2026; Rover May 2026). Because our companion is a **permanently healthy indoor adult cat** (zero vet bills, zero illness anxiety, zero landlord pet rent), the relevant real-world anchor is **non-medical household gear**:

| Startup Category | Real 2026 Budget Floor | Real 2026 Mid-Range Sweet Spot | Real 2026 Premium / Designer Tier | Verified 2025–2026 US Sources |
| :--- | :---: | :---: | :---: | :--- |
| **Food & Water Bowls** | `$10` (2× basic steel) | `$18–$40` (raised ceramic / whisker-safe) | `$45–$85` (porcelain set + mat) | Rover (2026): `$10–$85`; PawListed (2026): `$15–$40` |
| **Water Fountain *(Optional)*** | `$18–$28` (basic corded plastic) | `$40–$80` (ceramic / stainless / Petlibro Dockstream 2 `$79.99`) | `$90–$150` (cordless UV-C steel) | Chewy (2026): `$39.99`; Dataintelo (2026): plastic `$18–$55`, steel `$40–$150` |
| **Litter Box + Metal Scoop** | `$15–$25` (basic pan + scoop) | `$33–$60` (XL high-sided `$23.99` + metal scoop `$8.99` / stainless steel pan) | `$250–$699` (Meowant `$249.99–$449.99`; Litter-Robot 4 `$699`) | Chewy (2026); Rover (2026); PawListed (2026): `$20–$60` standard |
| **Scratching Post / Starter Tree** | `$15–$25` (cardboard lounge / 20-in Frisco `$22.49`) | `$45–$125` (42–68-in Frisco/Globlazer sisal tree `$45–$126`) | `$180–$350+` (solid birch/oak modern tower / wall shelves) | Chewy (2026); Ri-son (2025): `$100–$300` mid-wood; Data Insights (2026) |
| **Cat Bed / Throw Blanket** | `$10–$15` (self-warming mat `$10.55`, suede bolster `$14.20`) | `$21–$55` (faux-fur donut `$20.73`, plush orthopedic `$52.07`) | `$90–$140` (large designer orthopedic chaise `$89.63–$125.09`) | Chewy (2026); PawListed (2026): `$20–$50` (*"optional; cats pick a box"*) |
| **Starter Toys & Wand** | `$12–$20` (Cat Dancer `$3.99` + Frisco wand `$6.99` + balls) | `$25–$50` (wands, felt balls `$9.99`, puzzle ball `$11.99`, catnip kickers) | `$60–$140` (electronic concealers `$32.99`, tunnels, feeder boards) | Chewy (2026); Rover (2026): `$15–$140`; PawListed (2026): `$20–$50` |
| **Carrier & Grooming Tools** | `$25–$40` (hard carrier `$25` + slicker brush `$10`) | `$45–$95` (top-load carrier `$45` + brush & trimmers `$25`) | `$110–$220` (airline soft-shell + deshedding kit) | Rover (2026): carrier `$15–$320`, grooming `$10–$85`; PawListed (2026) |
| **Breakaway Collar + Tag** | `$6–$10` (nylon breakaway) | `$12–$20` (cotton/bandana breakaway `$14.99–$19.99`) | `$25–$35` (velvet / AirTag holder / embroidered) | Chewy (2026); Rover (2026): `$5–$30` |
| **TOTAL STARTUP KIT** | **~\$111–\$173** | **~\$239–\$480** *(Core game target: **\$150–\$400**)* | **\$670–\$1,700+** *(aspirational luxury upgrades)* | PawListed non-med gear: **`$145–$460`**; Rover supplies floor: **`$100`** |

> **Calibration Fit (`HIGH`):** Giving the player a starting studio equipped with bare-minimum essentials (basic shallow bowl, water dish, tidy tray, and small cardboard scratcher) plus **`$280.00` virtual USD** in Realistic Budget Mode mirrors the exact real-world US startup kit window (`$150–$400`)—letting a new cat parent immediately experience the delight of ordering their cat's first proper fountain, raised ceramic bowl, feather wand, cozy bed, and first week of salmon pate online!

#### B. Recurring Monthly Consumables Benchmark (Healthy Indoor Adult Cat, Excl. Vet/Insurance)

Real-world total monthly ownership averages `$156–$250/mo` in the **Synchrony 2025 Pet Lifetime of Care Study** and `$70–$305/mo` in **Rover (2026)** *when* amortized vet exams, dental cleanings, parasite preventives, and pet insurance (`$30–$65/mo`) are included. Stripping out medical expenses leaves the **pure household consumables & care budget** that maps 1:1 into our game:

| Monthly Recurring Line | Thrift Dry-Heavy (`$/mo`) | Balanced Wet + Dry (`$/mo`) | Gourmet Wet + Natural (`$/mo`) | Verified 2026 US Unit Price Anchors |
| :--- | :---: | :---: | :---: | :--- |
| **Daily Food (Meals)** | `$22–$30` | `$42–$65` | `$75–$105` | Purina Cat Chow 20 lb `$17.99` (`$1.20/lb`); Hill's Indoor 7 lb `$34.99`; Fancy Feast 3 oz 24-pk `$30.48` (`$1.27/can`); Tiki Cat After Dark 12-pk `$24.99–$26.11` (`$2.08–$2.18/can`). Rover 2026 annual food: `$225–$1,920/yr` (`$19–$160/mo`). |
| **Cat Litter** | `$10–$14` | `$16–$24` | `$28–$38` | Chewy Made clay 40 lb `$18.99` (`$0.48/lb`); Dr. Elsey's 40 lb `$22.99`; Arm & Hammer Slide 38 lb `$26.79`; World's Best Corn 28 lb `$36.76` (`$1.32/lb`); Pine Pellet 40 lb `$19.99`. Rover 2026: `$10–$48/mo`. |
| **Treats, Broths & Cat Grass** | `$4–$7` | `$9–$15` | `$18–$28` | Inaba Churu 20-ct `$11.49` Target / `$13.99` PetSmart (`$0.57–$0.70/tube`); Temptations Lickable 24-ct `$11.79`; Chewy Broths 16-pk `$16.99` (`$1.06/pouch`); Wellness Kittles `$2.49`. PawListed 2026: `$5–$15/mo`. |
| **Filters, Toys & Scratcher Wear** | `$4–$6` | `$8–$14` | `$15–$22` | Fountain carbon filters (`~$4–$6/mo`), Litter Genie refill (`~$4/mo`, 4-mo refill `$15.70`), replacement wand feathers (`$10.95/7-pk`), amortized cardboard scratcher. PawListed 2026: `$5–$10/mo`. |
| **TOTAL MONTHLY CARE (No Vet)** | **\$40–\$57** | **\$75–\$118** *(Core target: **\$65–\$130/mo**)* | **\$136–\$193** | PawListed 2026 non-medical subtotal: **`$50–$120/mo`** (`$65–$145/mo` incl. flea/tick). |

---

### 1.2 Why Virtual US Dollars (`$USD`) Dramatically Outperform Fake "Cat Coins / Gems" (`HIGH`)

Most mobile and desktop pet games invent whimsical scrip—*"Paw Coins," "Golden Fish," "Jellystars," "Meow Gems,"* or dual-currency ladders (soft coins + hard diamonds). Behavioral economics and 2026 player sentiment prove that **realistic virtual `$USD` is a decisive product advantage** for a grounded companion simulation:

1. **Instant Value Legibility via Real-World Anchoring (Kahneman & Tversky, 1979):** Humans do not evaluate prices in absolute numbers; we compare them against internalized reference points. When a player sees **`1,450 Paw Coins`** for a bowl and **`18,000 Paw Coins`** for a cat tree, the numbers carry zero intuitive meaning—the brain must learn an arbitrary exchange table before feeling whether an item is an everyday staple or a splurge. When the store shows **`$1.35` for a 3 oz can of Salmon Pate**, **`$11.99` for a 20-pack of Creamy Lickable Tubes**, and **`$185.00` for a Solid Oak 4-Tier Cat Tree**, **zero tutorial is needed**. A non-cat-owner immediately grasps the real rhythm of pet ownership: *"Whoa, a good solid-wood cat tree really is almost two hundred bucks, while a Churu pack is twelve bucks!"*
2. **Eliminating "Monetary Obfuscation" & F2P Dark-Pattern Fatigue (`HIGH`):** Behavioral finance research on **payment decoupling and the "pain of paying"** (Prelec & Loewenstein, 1998, *Marketing Science*; Gourville & Soman, 1998; Raghubir & Srivastava, 2008) shows that converting real money into abstract tokens (casino chips, gift scrip, mobile gems) systematically dulls price perception. Consumer-protection literature (UK CMA Online Choice Architecture Review, 2022; Packin et al., 2025; *Research Journal for Social Affairs*, 2026) classifies multi-tier virtual currencies, mismatched gem bundles ("leftover orphaned coins"), and artificial scarcity clocks as manipulative dark patterns. Even in an offline game with zero IAP, fake "gems" trigger conditioned **F2P skepticism** in PC players.
   - **2026 Industry Proof Point:** On **March 17, 2026**, the popular Steam desktop-pet game ***Weyrdlets*** officially abandoned its free-to-play model and abolished its premium currency (*Jellystars*) specifically because desktop-companion players strongly rejected F2P monetization and seasonal FOMO hoarding—pivoting instead to a transparent buy-once economy where every item is cleanly purchasable without timed exclusivity.
3. **Genuine Real-World Educational Empathy:** Because our player base explicitly includes non-cat-owners imagining life with a real cat, realistic `$USD` quietly builds real-life pet literacy: learning why wet food costs more than dry kibble (`$1.30–$2.20/can` vs. `$0.35/day` dry), why a `$49` free-shipping cart rewards stocking up on litter + cans together, and why buying a `$120` plush bed only to watch your cat worship the `$0.00` shipping carton is the universal comedy of cat ownership.
4. **Strict Visual Boundary Against Real-Money Confusion:** Because `$` is a real-world symbol, the UI must make it **100% impossible** for any user (or parent, or store reviewer) to mistake virtual `$USD` for real credit-card billing:
   - The wallet pill always displays a soft pastel house icon + **"Household Budget"** tooltip (`"Play money only — 100% offline, never linked to real money or payments"`).
   - Checkout button reads **"Place Order (Virtual Budget)"**, never "Buy Now with USD".
   - Architectural guarantee: **zero** network sockets, **zero** store/IAP SDKs, **zero** payment fields anywhere in `cat-core` or the app binary.

---

## 2. Cozy Income & Anti-Grind Balance (Solo Offline, Zero Pay-to-Win)

### 2.1 Lessons From Cozy Companion Economies (`HIGH`)

Analyzing successful low-stress economies (*Neko Atsume*, *Animal Crossing: New Horizons*, *Stardew Valley*, *Unpacking*, *Little Kitty, Big City*, *Spirit City: Lofi Sessions*, and *Weyrdlets 2.0*) reveals **four iron laws** for a desktop companion that lives beside your work day and night:

1. **Never Gate Bonding Behind Grinding:** If players must perform 40 repetitive clicks to afford basic cat food, the companion turns into a chore spreadsheet. *Neko Atsume*'s zero-fail-state design (`Thrifty Bitz` always free) proves that a free safety floor eliminates anxiety without removing the desire to buy fancier treats.
2. **Respect Real-World Time Without Punishing Absence:** Unlike *Animal Crossing*'s weeds/cockroaches or mobile streak penalties, a desktop companion for busy adults must reward showing up **without punishing skipping a busy week**.
3. **Let Players Choose Their Own Economic Texture:** Just as *The Sims* players split cleanly between realistic household-budget storytelling and `motherlode` pure interior design, our audience spans people who love saving up for a `$180` oak cat tree and people who simply want to decorate a sunroom on Day 1.
4. **Reward *Living With the Cat*, Not Exploiting Loops:** Income bonuses must trigger from **authentic pet moments** (capturing a cute photo, trying a new warm kitchen recipe, hitting a trust milestone, finishing a quiet co-working focus block)—with **soft daily/weekly caps** so grinding the same button never beats simply enjoying your cat naturally.

### 2.2 Three Player-Selectable Economy Modes (Switchable Anytime!)

Players pick their preferred style during adoption and can **switch freely anytime in Settings** without resetting their cat, trust phase, house, or inventory:

| Parameter | Mode A: **Realistic Household Budget** *(Default)* | Mode B: **Relaxed Cozy Mode** | Mode C: **Sandbox Free-Buy Mode** |
| :--- | :--- | :--- | :--- |
| **Target Player Vibe** | Authentic real-cat budgeting: food is always easy, big furniture & room upgrades feel genuinely earned. | Breezy cozy progression with minimal saving wait while still enjoying paydays & receipts. | Pure zen decorating, recipe experimenting, wardrobe styling, and photography with zero budget limits. |
| **Starting Household Budget** | **`$280.00`** *(covers full mid-range startup kit)* | **`$600.00`** *(immediate tree + fountain + full pantry)* | **`∞` (Unlimited Virtual USD)** *(real price tags remain visible as educational labels!)* |
| **Weekly Virtual Payday** | **`$95.00 / week`** *(`~$412/month`, paid every Monday local time or 7-day adoption anniversary)* | **`$220.00 / week`** *(`~$953/month`)* | `N/A` *(deductions = `$0.00`)* |
| **Cozy Activity Bonuses** | **`1.0×`** *(up to `~$40/wk` natural play; hard anti-grind cap `$60/wk`)* | **`1.5×`** *(up to `~$60/wk`; cap `$90/wk`)* | Still awards Scrapbook badges & milestone celebrations (no cash needed). |
| **Online Store Shipping** | **`$4.95`** under `$49.00`; **FREE** at `$49.00+` *(mirrors Chewy's real `$49` rule!)* | **Always FREE (`$0.00`)** | **Always FREE (`$0.00`)** |
| **Offline Catch-Up Paydays** | Accumulates up to **3 missed weeks (`$285.00` cap)** so returning from vacation feels welcoming, not broken. | Accumulates up to **3 missed weeks (`$660.00` cap)**. | `N/A` |
| **Pantry Staple Fallback** | **Always Active** (free cupboard kibble, tap water, basic clay). | **Always Active** | **Always Active** |

### 2.3 Cozy Income Sources & Anti-Grind Caps (`MED` / `GUESS` Tuning)

In **Realistic Household Budget Mode**, income has two clean pillars: **guaranteed weekly household stipend** (~70% of total cashflow, so even a busy player who only checks in 5 minutes a day never falls behind) plus **delightful life bonuses** (~30% of cashflow) that celebrate real-cat moments:

| Income Source | Realistic Mode Payout | Trigger Condition | Anti-Grind / Anti-Exploit Cap |
| :--- | :---: | :--- | :--- |
| **Weekly Household Pet Stipend** | **`$95.00`** | Automatic every 7 local calendar days (deposited with a cozy paycheck toast: *"Weekly pet budget refreshed: +$95.00"*). | 1× per 7 calendar days; monotonic wall-clock guard blocks system-clock rollback exploits; max 3 missed weeks banked on return. |
| **Photo Memory Scrapbook** | **`$6.00`** *(rare pose/box snub: **`$8.00`**)* | Snapping a local Polaroid photo capturing a distinct daily moment (e.g., *Sunbeam Loaf*, *REM Ear Twitch*, *Ignored Expensive Bed for Box*, *Window Bird Chatter*). | Max **2 paid photos/day** (unlimited free photography always!), unique pose tag cooldown 24h so spamming clicks on one pose yields `$0`. |
| **Kitchen Recipe Discovery** | **`$10.00`** *(first craft)* / **`$3.00`** *(repeat favorite)* | Preparing a homemade safe topper or warmed meal combo (`10-cat-food-recipes-and-real-prices.md`), e.g., *Warm Poached Chicken Shreds + Unsalted Broth*. | First-time bonus once per unique recipe; repeat bonus max **1×/day**. |
| **Care & Trust Milestones** | **`$15.00–$35.00`** | One-time organic life milestones: *First Slow-Blink Conversation (`$15`)*, *First Kneading Purr Session (`$15`)*, *Trust Phase II/III/IV Unlocked (`$25/$30/$35`)*, *First Delivery Box Nap (`$15`)*, *7-Day Routine Sync (`$20`)*. | Strictly one-time per milestone ID in save state. |
| **Quiet Co-Working Focus Bonus** | **`$4.00`** | Running Focus / Compact Corner Mode while you genuinely work/study for a 25-minute Pomodoro block (cat naps peacefully beside your tasks). | Max **3 blocks/day (`$12/day`)**, capped inside the weekly `$60.00` bonus ceiling; zero penalty if skipped. |
| **Weekly Companion Journal** | **`$15.00`** | Reading your automatic Sunday evening "Week With `<CatName>`" recap card (favorite nap spot, favorite flavor, total purr minutes). | 1× per calendar week. |

#### Mathematical Cashflow Proof (12-Week Realistic Mode Simulation, `HIGH` Arithmetic / `MED` Pacing)

Assume a typical realistic player feeds a **Balanced Wet + Dry** diet (`~$85/month` = **`~$20/week`** in food, litter, treats, and fountain filters) and plays casually 10–15 minutes per day, earning **`$95/week` stipend + `~$35/week` cozy bonuses = `$130/week` gross income** (`~$563/month`), leaving **`+$110/week` net discretionary savings**:

| Timeline | Cumulative Gross Income | Cumulative Care Spend (~`$20/wk`) | Net Available for Gear & Home | Concrete Real-Feeling Player Milestones Unlocked |
| :--- | :---: | :---: | :---: | :--- |
| **Day 1** | `$280.00` *(starting budget)* | `$38.00` *(first week wet cans + dry + Churu + litter)* | **`$242.00`** | Immediately orders Startup Upgrade Cart: Ceramic Raised Bowl (`$24`), Ceramic Fountain (`$42`), Feather Wand (`$7`), Plush Donut Bed (`$28`), XL High-Sided Box (`$24`), Breakaway Collar (`$15`), Starter Scratcher (`$35`) → **`$175` spent** (`$67` saved!). |
| **Week 2** | `$280 + $260 = $540` | `$78.00` | **`$287.00`** *(after Day-1 gear)* | Comfortably saves up and orders the coveted **`$185.00` Solid Oak 4-Tier Cat Tree** + **`$32.00` Window Hammock** + **`$24.00` Knitted Winter Sweater** — feels meaningfully earned in ~1.5–2 weeks! |
| **Week 4 (Month 1)** | `$280 + $520 = $800` | `$118.00` | **`$266.00`** *(remaining)* | Adds **`$120.00` Velvet Orthopedic Cloud Bed** (triggers iconic Box Snub Event!) + **`$68.00` Wall Cat Superhighway Shelves** + Gourmet Tiki Cat Variety Case. |
| **Week 8 (Month 2)** | `$280 + $1,040 = $1,320` | `$198.00` | **`$460.00+`** *(saved)* | Unlocks first major **V2 Room Upgrade — Cozy Bedroom (`$380.00`)** or **Enclosed Sunroom / Catio (`$450.00`)**! |
| **Week 12 (Month 3)** | `$280 + $1,560 = $1,840` | `$278.00` | **`$620.00+`** *(cumulative surplus)* | Fully furnished 4-room cat-paradise home, smart cordless steel fountain (`$89.99`), seasonal wardrobe, full recipe pantry, zero grind fatigue! |

> **Why This Curve Works:** Everyday care (`~$20/week`, ~15% of gross income) is **never stressful**, mirroring how a comfortable US pet household budgets. Yet a **`$185` solid-wood cat tree** (~1.5 weeks) or **`$450` sunroom remodel** (~3.5–4 weeks) carries genuine anticipation and pride—making every doorstep delivery feel like a real event!

### 2.4 Zero-Starvation Guarantee: Automatic Pantry Staple Fallback (`HIGH`)

What happens if a player in Realistic Budget Mode gets carried away buying a `$185` oak cat tree, three cute bowties, and a potted spider plant—and drops their wallet to **`$0.00`** with zero wet-food cans left?

**Hard Product Invariant:** *Our cat NEVER starves, NEVER loses health, NEVER runs away, and NEVER guilt-trips the player.*

1. **Always-Stocked Household Cupboard (Free Baseline):**
   - **Pantry Staple Dry Kibble (`SKU_STAPLE_KIBBLE`, `$0.00`, `∞` servings):** Plain, nutritionally complete everyday kibble always available in the kitchen cupboard whenever paid wet/dry stocks reach `0`.
   - **Fresh Tap Water Pitcher (`$0.00`, `∞` refills):** Refilling bowls or the fountain with clean water always costs `$0.00` (optional replacement carbon filters add a subtle *"Crisp Filtered Flow"* bonus, never gating water!).
   - **Basic Unscented Scoop Clay (`$0.00`, `∞` fallback):** Keeps the litter tray clean even if premium corn/pine litter runs dry.
2. **Gentle, Charming Feline Feedback (Zero Shame):**
   - Eating Pantry Staple Kibble keeps `hunger`, `energy`, and `mood` 100% healthy and content—just without the extra **Aroma Bloom (`+15%` delight)**, **Hydration Bonus** (from wet cans/broths), or **Novelty Purr** of specialty recipes (`10-cat-food-recipes-and-real-prices.md`).
   - Flavor cue in the subtle kitchen tooltip: *"Serving House Cupboard Kibble (free pantry backup) — `<CatName>` crunches happily, though she glanced meaningfully at the salmon shelf."*
3. **Optional "Friendly Refund / Return Box" Safety Valve:**
   - Mirroring **Chewy's famous 365-day return policy**, any unopened consumable or gently used durable furniture can be returned through PurrPost for **80% virtual store credit** (or **100%** within 24 hours of delivery), so buyer's remorse never traps a player.

---

## 3. The Online Pet Store ("PurrPost") & Doorstep Delivery Experience

### 3.1 Real-World Pet E-Commerce UX Lessons Applied (`HIGH`)

In **MeasuringU's August 2025 UX & NPS Benchmark of US Pet Websites** (comparing Chewy, PetSmart, Petco, and PetMeds across standardized SUPR-Q scores), **Chewy dominated the category**:
- **94th percentile SUPR-Q** overall web quality (vs. 82nd for Petco), **97th percentile Loyalty**, and **57% Net Promoter Score** (vs. 28% for PetSmart and `-6%` cross-industry average).
- **Autoship trust:** In FY2025 (reported March 2026), Chewy hit **$12.60 billion** net sales with **83.3% of revenue flowing through Autoship**—driven by predictable repeat deliveries and heartfelt emotional touches (personalized pet profiles, handwritten-style notes, surprise portraits).
- **Top Two Real-World UX Complaints to Eliminate:** MeasuringU verbatim analysis identified **(1) Out-of-stock frustration** and **(2) Cluttered, overwhelming SKU walls** as the #1–#2 user pain points across all four real pet retailers.

Our in-game desktop store—**PurrPost** *(opened cleanly via a warm browser-tab overlay inside the app, styled like a refined, uncluttered Chewy/PetSmart storefront)*—captures every ounce of Chewy's cozy warmth while eliminating real-world e-commerce annoyances:
- **Never Out of Stock:** Every unlocked catalog SKU is always cleanly in stock.
- **Curated, Non-Overwhelming Catalog:** 8–24 thoughtfully distinct items per category (~125 total SKUs across V1→V2) instead of 4,000 near-duplicate dropshipped listings.
- **Personalized Pet Profile Header:** Shows `<CatName>`'s portrait, breed, known flavor likes/dislikes (*"Loves Salmon & Poultry Pate • Mildly Skeptical of Hats"*), and one-click **"Reorder Favorites"**.
- **Optional Cozy Autoship Toggle:** Players can toggle *"Auto-Restock Weekly Essentials"* on 1–3 pantry staples (e.g., 12-pack wet food + litter bag, 5% virtual Autoship discount!) so busy players enjoy realistic doorstep restock boxes without manual grocery chores.
- **Educational "Feline Suitability Badges":** Every product card carries 1–2 concise real-cat science tags teaching non-cat-owners *why* good cat gear matters (e.g., `Whisker-Friendly Rim`, `Silent Breakaway Clasp`, `ASPCA Cat-Safe Plant`, `Body-Temp Aroma Boost`, `No Artificial Fragrance`).

### 3.2 Complete 7-Category In-Game Store Catalog (Real 2026 USD Pricing)

```mermaid
flowchart TB
    Shop["PurrPost Online Pet Store\n(In-Game Desktop App — Virtual $USD)"]
    Shop --> C1["1. Food & Pantry\n$2.48 - $44.00\nWet, Dry, Broths, Churu, Prep"]
    Shop --> C2["2. Kitchen & Bowls\n$11.99 - $139.00\nShallow Ceramic, Raised, Mats"]
    Shop --> C3["3. Fountains & Hydration\n$29.99 - $94.99\nCeramic, Cordless Steel, Filters"]
    Shop --> C4["4. Cat Trees & Furniture\n$19.99 - $315.00\nScratchers, Beds, Oak Trees, Litter"]
    Shop --> C5["5. Toys & Enrichment\n$3.99 - $39.99\nWands, Catnip, Puzzles, Bird Feeder"]
    Shop --> C6["6. Clothes & Collars\n$8.99 - $38.00\nBreakaway, Bowties, Sweaters"]
    Shop --> C7["7. Home Decor & Rooms\n$14.99 - $450.00\nRugs, Lamps, Safe Plants, Sunroom"]

    C1 & C2 & C3 & C4 & C5 & C6 & C7 --> Cart["Shopping Cart\nFree Shipping >= $49.00\n(Else $4.95 in Realistic Mode)"]
    Cart --> Courier["Local Courier Timer\n(3-8 Min Live or Next Session)"]
    Courier --> Door["Front Doorstep Parcel Drop\nSoft Doorbell + Sized Carton"]
    Door --> Unpack["Player Slices Tape & Unpacks\nItem Placed + Surprise Postcard"]
    Unpack --> Box["EMPTY CARDBOARD BOX EVENT!\nCat Ignores $120 Bed for 15-25 Min\nTo Loaf Smugly Inside Free Box"]
```

| # | Store Category | Representative SKUs (2026 USD Benchmarked) | Price Band (USD) | Functional Gameplay & Cat-Core Hook |
| :-: | :--- | :--- | :---: | :--- |
| **1** | **Food & Pantry** *(Cross-ref `10`)* | Everyday Poultry Pate 12-pk (`$14.99`), Gourmet Wild Salmon & Gravy 12-pk (`$25.99`), High-Protein Indoor Dry 7 lb (`$31.99`), Tuna & Shrimp Broth Pouches 16-pk (`$16.99`), Creamy Lickable Puree 20-tubes (`$11.99`), Freeze-Dried Minnows (`$8.99`), Fresh Kitchen Poaching Pack (`$9.49`), Windowsill Oat Grass Kit (`$7.99`), Unscented Clumping Clay 40 lb (`$19.99`), Natural Corn Litter 28 lb (`$34.99`) | **`$2.49 – $43.99`** | Replenishes `PantryInventory` servings; drives flavor preference discovery, hydration bonus, kitchen warming/mixing ritual, and tray odor freshness. |
| **2** | **Kitchen & Bowls** | Stainless Shallow Whisker Saucer (`$11.99`), Glazed Ceramic Wide Dish (`$16.99`), Elevated Tilted Porcelain Double Set (`$28.99`), Silicone Spill-Catch Mat (`$13.99`), Slow-Feeder Silicone Lick Mat (`$14.99`), Smart Timed Kibble Feeder (`$129.99`) | **`$11.99 – $129.99`** | Upgrades `RoomState::bowl_shallow` (prevents whisker stress!), slows gulping, enables scheduled auto-dispense when away, updates kitchen visuals. |
| **3** | **Fountains & Hydration** | Compact Petal Plastic Fountain (`$29.99`), Quiet Glazed Ceramic Raindrop Fountain (`$44.99`), Pumpless MagDrive Stainless Fountain (`$69.95`), Cordless Battery Stainless UV-C Fountain (`$89.99`), Replacement Carbon Filter 4-Pack (`$11.99`) | **`$11.99 – $89.99`** | Enables `RoomState::fountain_active`, triggers ceramic water trickle audio in `audio.js`, satisfies `QuirkTag::FountainSnob` (paw-dipping play!). |
| **4** | **Cat Trees & Furniture** *(Cross-ref `13`)* | Corrugated Wave Lounger Scratcher (`$19.99`), Tall 32-in Sisal Post (`$34.99`), Window Suction Sunbeam Hammock (`$32.99`), Plush Faux-Fur Donut Bed (`$24.99`), **Velvet Orthopedic Cloud Bed (`$119.99`)**, 52-in Plush Multi-Level Tower (`$64.99`), **Solid Oak 4-Tier Modern Cat Tree (`$184.99`)**, Walnut Wall Cat Superhighway 4-Pc (`$139.99`), XL Stainless Steel Litter Box (`$54.99`), Sealed Litter Disposal Pail (`$34.99`) | **`$19.99 – $315.00`** | Dynamically registers elevated `RoomAnchorId` perches & nav jump links; boosts vertical security (`PerchKing`), hides (`BoxObsessive`), and sleep comfort. |
| **5** | **Toys & Enrichment** | Springy Wire & Cardboard Dancer (`$3.99`), Natural Turkey-Feather Teaser Wand (`$7.99`), 12-Pack Coil Springs (`$5.99`), Felted Wool Chase Balls 6-pk (`$9.99`), Organic Catnip Banana Kicker (`$8.49`), Silvervine Matatabi Chew Sticks (`$9.99`), Rolling Kibble Puzzle Ball (`$12.99`), Concealed Feather Motion Dome (`$32.99`), Clear Window Suction Bird-Feeder (`$24.99`) | **`$3.99 – $39.99`** | Unlocks interactive play modes in `15`, satisfies hunt-catch-eat instinct, slows dry snacking via puzzles, and triggers `"ekekek"` bird chatter at the window! |
| **6** | **Clothes & Collars** *(Cross-ref `11`)* | Silent Cotton Breakaway Collar (`$10.99`), Velvet Bowtie Breakaway Collar (`$14.99`), Plaid Cotton Bandana Collar (`$16.99`), Soft Merino Knit Winter Sweater (`$26.99`), Breathable Sphynx Fleece Pullover (`$28.99`), Escape-Proof H-Vest Walking Harness (`$24.99`), Plush Daisy Soft Collar (`$15.99`) | **`$8.99 – $38.00`** | Equips onto 64-joint cat rig sockets with fur-shell suppression mask; respects breed apparel tolerance (Sphynx warms happily; proud cats give hilarious side-eye). |
| **7** | **Home Decor & Rooms** *(Cross-ref `13`)* | Woven Sunbeam Wool Rug (`$49.99`), Warm Amber Linen Floor Lamp (`$64.99`), Cat-Safe Potted Spider Plant / Parlor Palm (`$22.99`), Chunky Knit Throw Blanket (`$34.99`), Polaroid Wall Gallery Frame (`$19.99`), **V2 Kitchenette Remodel (`$260.00`)**, **V2 Cozy Bedroom Unlock (`$380.00`)**, **V2 Enclosed Sunroom / Catio Upgrade (`$450.00`)** | **`$14.99 – $450.00`** | Expands living space, lighting ambiance, thermal sunbeam nap spots, and room-roaming territory while showcasing 100% ASPCA cat-safe greenery. |

### 3.3 Cat-Humor Product Reviews (Authentic Store Charm)

Every item page displays **2–3 short, hand-crafted "Verified Cat Parent" reviews** that blend laugh-out-loud feline truth with genuinely helpful tips for non-cat-owners:

- **Velvet Orthopedic Cloud Bed (`$119.99`) — `4.9 ★ (1,842 reviews)`**
  - *`5★ — Barnaby's Human (Verified)`*: "Exquisite memory foam, washable linen cover, looks straight out of an architecture magazine. My Tuxedo inspected it for 4 seconds and has now slept exclusively inside the brown shipping box it arrived in for 9 days. 10/10 box, bed looks great empty."
  - *`5★ — MochiMom`*: "Pro tip: set one worn t-shirt on top for a day so it stops smelling like a warehouse. Once she realized it sits in the 3 PM sunbeam, she melted into a liquid."
- **Solid Oak 4-Tier Modern Cat Tree (`$184.99`) — `4.8 ★ (614 reviews)`**
  - *`5★ — TallCatClub`*: "Zero wobble even when my 14 lb Maine Coon launches onto the top perch at Mach 2. He now judges my spreadsheets from six feet up."
- **Creamy Lickable Tuna & Chicken Puree, 20-Count (`$11.99`) — `5.0 ★ (9,410 reviews)`**
  - *`5★ — FormerSkeptic`*: "I barely crinkled the foil wrapper in the kitchen and my British Shorthair teleported from a deep REM nap upstairs in 1.4 seconds. Basically feline currency."
- **Silent Velvet Bowtie Breakaway Collar (`$14.99`) — `4.8 ★ (1,129 reviews)`**
  - *`5★ — GentleEars`*: "Thank you for removing the noisy jingle bell! Breakaway clasp snapped cleanly the one time he hooked a cabinet knob. Looks extremely distinguished during Zoom calls."
- **Clear Window Suction Bird-Feeder (`$24.99`) — `4.9 ★ (2,035 reviews)`**
  - *`5★ — EkEkEkDaily`*: "Best $25 Cat TV subscription on Earth. Two chickadees landed outside and my Brown Tabby delivered a 4-minute TED talk in pure chattering clicks."

### 3.4 Doorstep Delivery Flow & Realistic Non-Tedious Timing

Waiting 3 real-world days for a virtual pet bowl would kill cozy momentum, while teleporting items instantaneously into inventory erases the unmistakable joy of **getting a Chewy box on your doorstep**. We hit the exact middle ground:

| Delivery Tier | Cost (Realistic Mode) | Cost (Relaxed / Sandbox) | Arrival Timing | World Presentation |
| :--- | :---: | :---: | :--- | :--- |
| **Standard Local Courier** | **`$4.95`** (orders `< $49.00`) / **FREE** (`>= $49.00`) | **FREE (`$0.00`)** | **4–8 real minutes** of live sim time *(or instantly waiting at the door if you return after closing the app for `>= 8` min!)* | Soft warm doorbell chime (`DeliveryChime` foley, muted cleanly in Focus Mode) + subtle door mat parcel icon. |
| **Same-Hour Express Drop** | **`$2.99`** *(optional speed-up for virtual convenience)* | **FREE (`$0.00`)** | **45–90 seconds** of live sim time. | Same physical parcel drop with bright `"EXPRESS — HANDLE WITH TREATS"` sticker! |
| **Room Renovation Contractor** *(V2 Rooms)* | Included in permit price | Included | Unlocks immediately upon signing the cozy blueprint clipboard (or optional next-morning reveal). | Plays a gentle celebratory sweep + fresh sunlight reveal in the new room. |

**Parcel Sizing & Unpacking Tactility:**
- Orders group into **1 realistic corrugated cardboard parcel** scaled to the largest item in the cart:
  - `SmallMailer` (`26 × 20 × 10 cm`): treats, collars, wand toys, filters.
  - `MediumCarton` (`42 × 32 × 28 cm`): wet food cases, bowls, ceramic fountains, sweaters, litter bags.
  - `LargeFreight` (`64 × 48 × 44 cm`): orthopedic beds, cat trees, stainless litter boxes, wall shelves.
  - `FlatLid` (`36 × 28 × 7 cm`): shallow tray lid from 24-can wet food flats—a notorious real-cat loaf magnet!
- **Doorstep Arrival:** The courier drops the brown kraft box with crisp `"PurrPost"` paw-tape and a tiny label reading **`ATTN: <CatName>`** inside the entryway (`EntryMat` / `CardboardBox` zone).
- **Tactile Unpacking (3–5 seconds):** Clicking the box plays a crisp tape-peel + cardboard-flap fold sound (`BoxOpen` foley). Consumables neatly glide into the kitchen pantry shelves; durable furniture opens placement mode (or drops cleanly onto an open room slot); and every **6th order** pops out a surprise Chewy-inspired keepsake (*hand-drawn pastel postcard of your cat's breed* or *1 bonus sample Churu tube*).
- **Crucially:** The **empty corrugated shipping box stays right there on the floor**—triggering our signature mechanic!

---

### 3.5 Signature Real-Cat Mechanic: The Empty Delivery Box Event (`HIGH` Science)

Every cat owner on Earth knows the punchline: you spend `$120` on an ergonomic velvet cat bed, unpack it with love, and your cat immediately snubs the bed to sit triumphantly inside the free shipping box. Rather than treating this as a random gag, we build it directly on **three peer-reviewed feline ethology findings**:

1. **Stress Reduction & Ambush Security (Vinke, Godijn, & van der Leij, 2014, *Applied Animal Behaviour Science*, 160: 86–93; Veterinary Evidence 2025 Review, PMC13011049):** In controlled trials, cats provided with hiding boxes showed significantly lower Kessler–Turner Cat-Stress Scores (`p = 0.002`), spent ~45% of observed time *inside* rather than on top (`p < 0.001`), and adapted markedly faster to novel stimuli. Four cardboard walls protect a solitary ambush-predator's flanks while leaving an unobstructed forward view.
2. **Innate Contour & Enclosure Pull — Even for 2D Squares (Smith, Chouinard, & Byosiere, 2021, *Applied Animal Behaviour Science*, "If I fits I sits"):** Citizen-science trials proved domestic cats actively choose to sit inside *illusory* Kanizsa square contours taped to a floor just like real 3D boxes—confirming a deep visual-tactile attraction to crisp rectangular boundaries.
3. **Thermal Insulation & the 30–38 °C Thermoneutral Zone (NRC 2006; Stella & Croney, 2016/2019):** A domestic cat's thermoneutral zone is **30–38 °C (86–100 °F)**—roughly **8–16 °C warmer** than a typical 20–22 °C human room! Corrugated cardboard's fluted air pockets trap body heat far faster than an open flat mattress, turning a snug delivery carton into a personal micro-sauna.

#### Exact State Machine & `cat-core` Utility AI Integration

When the player unpacks any `PendingDelivery` containing at least one durable or bulky item (especially beds, trees, fountains, or toys), `EconomyState` spawns an `ActiveCardboardBox` linked to the `RoomAnchorId::CardboardBox` anchor (already defined in `crates/cat-core/src/types.rs`!):

| Phase | Elapsed Time (Live Sim) | Utility AI Scoring Modifier (`cat-core::brain`) | Visible Cat Behavior & Audio |
| :--- | :---: | :--- | :--- |
| **1. Suspicious Sniff** | `0 – 45 sec` | New expensive item (`overshadowed_sku_id`): **`-0.22`** (*"unfamiliar factory/shipping scent"*). Empty shipping box: **`+0.62`** (*novelty + enclosure + corrugated aroma*). | Cat trots straight past the shiny `$120` plush bed, pauses for one dramatic 2-second sniff of the plush cushion, flicks one ear dismissively, and pivots directly to the brown cardboard box. |
| **2. "If I Fits, I Sits" Claim** | `45 sec – 20 min` *(scaled `1.35×` for `QuirkTag::BoxObsessive` or Tuxedo/Tabby; `0.85×` for aloof/sleepy moods)* | Empty box holds **`+0.55 → +0.25`** exponential decay utility bonus; `stress` drops faster (`-15%` decay multiplier), `thermal_comfort` gains **`+0.18`**. | Sniffs all 4 cardboard corners with fanned whiskers, steps in paw-by-paw (even squeezing hilariously into a slightly tight `SmallMailer` or `FlatLid`!), turns 2–3 circles, tucks paws into a smug tight **Loaf**, slow-blinks at you, and purrs softly. |
| **3. Photo Memory & Headline Toast** | Any time during Phase 2 | Unlocks special Scrapbook tag **`BoxOverLuxury`** if `overshadowed_price_cents >= 4_000` (`$40+`). | Taking a Polaroid snaps a hilarious auto-caption: *"Spent $119.99 on memory foam. Chose the $0.00 cardboard box."* Awards one-time milestone **`$15.00`** + photo bonus **`$8.00`**. |
| **4. Acclimation & Box Retirement** | `> 20 min` (persists until player recycles!) | Box novelty settles to gentle baseline **`+0.12`** (permanently usable cozy hideout!). New bed's unfamiliar-scent penalty fades to **`0.0`**, unlocking its full **`+0.30` comfort/sunbeam** score. | Cat stretches out of the box, finally steps onto the `$120` velvet cloud bed, kneads it approvingly for 15 seconds, and curls up in bliss. Player can click **"Fold & Recycle Box"** anytime once empty (if cat is inside, clicking gently pops a tooltip: *"Occupied by management — wait until she steps out to recycle!"*). |

**Cardboard Wear Detail (`MED` Polish):** If a player keeps a favorite box out for several days, occasional light chewing/scratching increments `chew_wear` (`0..=3`), subtly swapping the box flap decal from *Crisp Tape* → *Bent Corner* → *Tiny Fang Punctures* → *Well-Loved Throne*—a zero-bloat texture-mask detail cat owners instantly adore.

---

## 4. Pure-Rust Local Economy State Schema & `.cat` Save Extension

### 4.1 Hard Engineering Constraints Verified Against Workspace (`HIGH`)

Inspecting `Cargo.toml`, `crates/cat-core/Cargo.toml`, `crates/cat-core/src/types.rs`, and `crates/cat-core/src/save.rs` confirms strict compile-time rules that our economy module (`crates/cat-core/src/economy.rs`) MUST satisfy verbatim:

1. **Zero External Dependencies in `cat-core`:** `crates/cat-core/Cargo.toml` has **zero `[dependencies]`**—pure Rust `std` (Edition `2024`) so `cat-core` compiles identically to native Windows (`gdext`) and `wasm32-unknown-unknown` with tiny binary size.
2. **Forbidden / Denied Lints (`Cargo.toml`):**
   - `unsafe_code = "forbid"`
   - `unwrap_used = "deny"`, `expect_used = "deny"`, `panic = "deny"`
   - `indexing_slicing = "deny"` (use `.get()`, iterators, or `split_at_checked`)
   - `as_conversions = "deny"`, `cast_possible_truncation = "deny"`, `cast_sign_loss = "deny"` (use `i64::from()`, `u64::try_from()`, checked arithmetic)
   - `float_cmp = "deny"`
   - `missing_debug_implementations = "warn"` (derive `Debug` on every `pub` type)
   - **Deterministic Collections Only:** Use `BTreeMap` or sorted bounded `Vec` (never `HashMap`/`HashSet`) so save serialization, simulation replays, and unit tests are 100% bit-for-bit deterministic.

### 4.2 Why `UsdCents(i64)` Newtype (Zero Floating-Point Money Bugs!) (`HIGH`)

IEEE-754 binary floats (`f32`/`f64`) cannot represent base-10 decimal fractions like `$0.10` or `$0.20` exactly (`0.1_f64 + 0.2_f64 == 0.30000000000000004`), causing phantom penny drift, broken `"Can I afford $49.00?"` comparisons (`48.99999999999999 < 49.00`), and `float_cmp` lint rejections.

Wrapping signed integer cents in a dedicated transparent newtype **`UsdCents(i64)`** solves every failure mode cleanly:
- **Exact Base-10 Arithmetic:** `$1.00 == UsdCents(100)`, `$184.99 == UsdCents(18_499)`.
- **Overflow-Safe:** `i64` holds up to `±$92,233,720,368,547,758.07`, and every arithmetic helper uses `checked_add` / `checked_sub` / `checked_mul` returning `Result<UsdCents, EconomyError>`.
- **Signed Support for Ledger Deltas:** Using `i64` (instead of `u64`) lets `LedgerEntry::delta_cents` represent both credits (`+9_500` for `+$95.00` payday) and debits (`-18_499` for `-$184.99` oak cat tree) with the exact same type while enforcing `wallet_cents >= 0` as a strict domain invariant!
- **Float-Free Formatting:** `fmt::Display` splits `abs / 100` and `abs % 100` using pure integer division—producing exact `$184.99` or `-$12.50` strings with zero locale drift or float rounding.

### 4.3 Pure-Rust Data Structures (`crates/cat-core/src/economy.rs`)

```rust
use std::collections::BTreeMap;
use std::fmt;

use crate::types::{FoodKind, RoomAnchorId};

/// Exact US currency amount stored as signed integer cents (`$1.00 == 100`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub struct UsdCents(pub i64);

impl UsdCents {
    pub const ZERO: Self = Self(0);
    pub const FREE_SHIPPING_THRESHOLD: Self = Self(4_900);
    pub const STANDARD_SHIPPING_FEE: Self = Self(495);
    pub const EXPRESS_SHIPPING_FEE: Self = Self(299);
    pub const REALISTIC_START_BALANCE: Self = Self(28_000);
    pub const REALISTIC_WEEKLY_STIPEND: Self = Self(9_500);
    pub const REALISTIC_WEEKLY_BONUS_CAP: Self = Self(6_000);
    pub const RELAXED_START_BALANCE: Self = Self(60_000);
    pub const RELAXED_WEEKLY_STIPEND: Self = Self(22_000);
    pub const RELAXED_WEEKLY_BONUS_CAP: Self = Self(9_000);

    #[must_use]
    pub const fn from_cents(cents: i64) -> Self {
        Self(cents)
    }

    #[must_use]
    pub const fn raw(self) -> i64 {
        self.0
    }

    pub fn checked_add(self, rhs: Self) -> Result<Self, EconomyError> {
        self.0
            .checked_add(rhs.0)
            .map(Self)
            .ok_or(EconomyError::ArithmeticOverflow)
    }

    pub fn checked_sub(self, rhs: Self) -> Result<Self, EconomyError> {
        self.0
            .checked_sub(rhs.0)
            .map(Self)
            .ok_or(EconomyError::ArithmeticOverflow)
    }

    pub fn checked_mul_qty(self, qty: u16) -> Result<Self, EconomyError> {
        self.0
            .checked_mul(i64::from(qty))
            .map(Self)
            .ok_or(EconomyError::ArithmeticOverflow)
    }

    /// Computes an integer basis-point discount (`bps = 500` -> `5.00%` off, rounded half-up).
    pub fn apply_discount_bps(self, bps: u16) -> Result<Self, EconomyError> {
        if bps > 10_000 || self.0 < 0 {
            return Err(EconomyError::InvalidDiscount);
        }
        let keep_bps = i64::from(10_000_u16.saturating_sub(bps));
        let scaled = self
            .0
            .checked_mul(keep_bps)
            .ok_or(EconomyError::ArithmeticOverflow)?;
        let rounded = scaled
            .checked_add(5_000)
            .ok_or(EconomyError::ArithmeticOverflow)?
            / 10_000;
        Ok(Self(rounded))
    }
}

impl fmt::Display for UsdCents {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let negative = self.0 < 0;
        let abs = self.0.unsigned_abs();
        let dollars = abs / 100;
        let cents = abs % 100;
        if negative {
            write!(f, "-${dollars}.{cents:02}")
        } else {
            write!(f, "${dollars}.{cents:02}")
        }
    }
}

/// Typed, panic-free errors returned by economy transactions and catalog lookups.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EconomyError {
    UnknownSku,
    InvalidQuantity,
    InvalidDiscount,
    InsufficientFunds { required: UsdCents, available: UsdCents },
    ArithmeticOverflow,
    CapacityExceeded,
    BoxCurrentlyOccupied,
    AlreadyOwnedUnique,
}

/// Player-selectable offline economy style (switchable anytime in Settings).
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum EconomyMode {
    #[default]
    RealisticBudget = 0,
    RelaxedCozy = 1,
    SandboxFreeBuy = 2,
}

/// Seven storefront departments in the PurrPost Online Pet Shop.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum ShopCategory {
    FoodAndPantry = 0,
    KitchenAndBowls = 1,
    FountainsAndHydration = 2,
    CatTreesAndFurniture = 3,
    ToysAndEnrichment = 4,
    ClothesAndCollars = 5,
    HomeDecorAndRooms = 6,
}

/// Shipping parcel size determining visual doorstep box & cat-box fit animation.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum BoxSize {
    SmallMailer = 0,
    MediumCarton = 1,
    LargeFreight = 2,
    FlatLid = 3,
}

/// Delivery speed selected at PurrPost checkout.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeliverySpeed {
    StandardCourier = 0,
    ExpressDrop = 1,
}

/// Stable numeric SKU identifier persisted in `.cat` saves (never renumbered!).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct SkuId(pub u32);

/// Bitflags communicating feline-science badges in the shop UI.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct SuitabilityFlags(pub u16);

impl SuitabilityFlags {
    pub const WHISKER_FRIENDLY: u16 = 1 << 0;
    pub const BREAKAWAY_NO_BELL: u16 = 1 << 1;
    pub const ASPCA_CAT_SAFE: u16 = 1 << 2;
    pub const HIGH_HYDRATION: u16 = 1 << 3;
    pub const WARM_AROMA_COMPATIBLE: u16 = 1 << 4;
    pub const BOX_SNUB_ELIGIBLE: u16 = 1 << 5;
    pub const AUTOSHIP_ELIGIBLE: u16 = 1 << 6;
}

/// Static compile-time product record (zero heap allocations, immutable baseline catalog).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct CatalogEntry {
    pub sku: SkuId,
    pub category: ShopCategory,
    pub name: &'static str,
    pub brand: &'static str,
    pub price_cents: UsdCents,
    pub is_consumable: bool,
    pub is_unique_unlock: bool,
    pub servings_per_pack: u16,
    pub food_kind: Option<FoodKind>,
    pub box_size: BoxSize,
    pub suitability: SuitabilityFlags,
}

/// Pantry inventory lot tracking remaining consumable servings for a SKU.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PantrySlot {
    pub sku: SkuId,
    /// Sealed + open servings remaining (e.g., 12-pack wet cans = 12 servings).
    pub servings_remaining: u32,
    /// Servings left in the currently opened bag/can (for realism & aroma UI).
    pub open_pack_servings: u16,
    /// True if player enabled cozy weekly Autoship (5% virtual discount).
    pub autoship_enabled: bool,
}

/// Durable owned gear, furniture, apparel, or room upgrade.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OwnedDurable {
    pub instance_id: u32,
    pub sku: SkuId,
    pub placed_anchor: Option<RoomAnchorId>,
    pub room_id: u8,
    pub purchased_utc_ms: u64,
    /// Wear/filter life counter (`100` = brand new; `0` = suggest free wash or filter swap).
    pub condition_pct: u8,
    pub equipped: bool,
}

/// Line item inside a cart or in-transit doorstep parcel.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OrderLine {
    pub sku: SkuId,
    pub qty: u16,
    pub unit_price_cents: UsdCents,
}

/// Pending online order moving from checkout to the player's front doorstep.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PendingDelivery {
    pub order_id: u32,
    pub speed: DeliverySpeed,
    pub box_size: BoxSize,
    pub ordered_utc_ms: u64,
    /// Remaining live-sim seconds before courier chime (`0` = arrived on doorstep!).
    pub eta_sim_secs: u32,
    pub arrived: bool,
    pub has_surprise_gift: bool,
    pub total_paid_cents: UsdCents,
    pub lines: Vec<OrderLine>,
}

/// Unpacked corrugated shipping box currently sitting in the room.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ActiveCardboardBox {
    pub box_id: u32,
    pub size: BoxSize,
    pub room_id: u8,
    /// Normalized anchor coordinate in thousandths (`0..=1000`) to avoid floats in economy state.
    pub pos_x_milli: u16,
    pub pos_y_milli: u16,
    /// Remaining novelty honeymoon timer (`1200` secs = 20 min peak box-over-bed draw).
    pub novelty_remaining_secs: u32,
    /// Most expensive item unpacked from this box (powers the smug-snub photo caption!).
    pub overshadowed_sku: Option<SkuId>,
    pub overshadowed_price_cents: UsdCents,
    /// `0` = crisp tape, `1` = bent flaps, `2` = fang-nibbled corners, `3` = beloved throne.
    pub chew_wear: u8,
    pub cat_currently_inside: bool,
    pub snub_photo_captured: bool,
}

/// Reason tag for a household ledger transaction row.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LedgerReason {
    InitialBudget = 0,
    WeeklyPayday = 1,
    PhotoMemoryBonus = 2,
    RecipeBonus = 3,
    CareMilestone = 4,
    FocusSessionBonus = 5,
    WeeklyJournalBonus = 6,
    PurrPostOrder = 7,
    PurrPostRefund = 8,
    AutoshipOrder = 9,
}

/// Single immutable receipt line stored in a bounded 64-entry ring buffer.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LedgerEntry {
    pub timestamp_utc_ms: u64,
    pub reason: LedgerReason,
    pub delta_cents: UsdCents,
    pub balance_after_cents: UsdCents,
    pub ref_id: u32,
}

/// Complete offline local economy state saved inside `active.cat`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EconomyState {
    pub mode: EconomyMode,
    pub wallet_cents: UsdCents,
    pub last_payday_utc_ms: u64,
    pub week_bonus_earned_cents: UsdCents,
    pub bonus_week_epoch: u32,
    pub today_photo_bonuses: u8,
    pub today_focus_bonuses: u8,
    pub today_recipe_repeats: u8,
    pub last_daily_reset_day: u32,
    pub total_orders_placed: u32,
    pub next_order_id: u32,
    pub next_instance_id: u32,
    pub next_box_id: u32,
    /// Bitset of up to 64 one-time care/trust milestone payouts already claimed.
    pub claimed_milestones_mask: u64,
    /// Deterministic pantry inventory keyed by `SkuId`.
    pub pantry: BTreeMap<SkuId, PantrySlot>,
    /// Owned durable items (bowls, fountains, trees, clothes, rooms), bounded <= 256.
    pub durables: Vec<OwnedDurable>,
    /// Active deliveries in transit or sitting unopened at the door, bounded <= 16.
    pub pending_deliveries: Vec<PendingDelivery>,
    /// Unpacked cardboard boxes currently kept in the home, bounded <= 4.
    pub active_boxes: Vec<ActiveCardboardBox>,
    /// Bounded 64-entry household receipt log for the in-game Monthly Budget tab.
    pub ledger: Vec<LedgerEntry>,
}
```

#### Automatic Pantry Staple Fallback Method (Zero-Starvation Guarantee in Code)

```rust
/// Result returned when serving a meal from kitchen pantry into `RoomState`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ServeOutcome {
    /// Consumed 1 serving from paid pantry stock (`aroma_bonus` & flavor intact).
    ServedFromPantry { sku: SkuId, remaining: u32 },
    /// Paid pantry was empty; served unlimited free Household Cupboard Kibble!
    ServedFreeStapleFallback,
}

impl EconomyState {
    /// Serves `requested_sku` if stocked; otherwise falls back seamlessly to free staple kibble.
    pub fn consume_meal_or_fallback(&mut self, requested_sku: SkuId) -> ServeOutcome {
        if let Some(slot) = self.pantry.get_mut(&requested_sku)
            && slot.servings_remaining > 0
        {
            slot.servings_remaining = slot.servings_remaining.saturating_sub(1);
            slot.open_pack_servings = slot.open_pack_servings.saturating_sub(1);
            return ServeOutcome::ServedFromPantry {
                sku: requested_sku,
                remaining: slot.servings_remaining,
            };
        }
        ServeOutcome::ServedFreeStapleFallback
    }
}
```

### 4.4 Binary `.cat` (`CAT0`) Save-File Extension & Zero-Loss Migration (`HIGH`)

Inspecting `crates/cat-core/src/save.rs` reveals that V1 saves already use a clean, self-verifying little-endian binary format:
- **Bytes `0..4`:** `SAVE_MAGIC = *b"CAT0"`
- **Bytes `4..6`:** `version: u16` (`1` in current `save.rs`)
- **Bytes `6..8`:** `flags: u16` (currently `0`, read by `decode_cat0`!)
- **Bytes `8..12`:** `checksum: u32` (IEEE 802.3 CRC32 over the entire body)
- **Bytes `12..312`:** Fixed 300-byte V1 core body (`SavePayload`: breed, RNG seed, timestamps, drives, posture, room state, 48 routine bins).

To store our economy, pantry, pending deliveries, and active cardboard boxes cleanly inside the **exact same single portable `.cat` file** (stored locally under `C:\Users\<user>\AppData\Roaming\<AppName>\saves\active.cat` on Windows or IndexedDB/OPFS export on Web) without breaking a single existing V1 save:

| Offset | Field | Type / Size | Exact Encoding & Compatibility Rule |
| :--- | :--- | :---: | :--- |
| `0..4` | `magic` | `[u8; 4]` | `*b"CAT0"` (unchanged) |
| `4..6` | `version` | `u16` LE | **`2`** when economy chunks are present (`decode_cat` accepts both `1` and `2`!) |
| `6..8` | `flags` | `u16` LE | Bit `0` (`0x0001`): `FLAG_HAS_TLV_CHUNKS` |
| `8..12` | `crc32` | `u32` LE | IEEE 802.3 CRC32 computed over **all bytes from offset `12` to EOF** (core body + all TLV chunks) |
| `12..312` | `core_body_v1` | `[u8; 300]` | Byte-identical V1 `SavePayload` (zero regressions for physiology/brain/room fields!) |
| `312..EOF` | `tlv_chunks[]` | Repeated `[tag: u16][len: u32][payload: u8; len]` | Forward-compatible tagged sections. Unknown chunk tags skip safely using `len` (`split_at_checked`), enabling V3 multi-room or photo-album chunks later! |

#### Economy TLV Chunk Tags (`tag: u16`)

| Tag | Name | Bounded Max Items | Typical Encoded Size | Key Contents |
| :-: | :--- | :---: | :---: | :--- |
| `0x0101` | `ECON_HEADER` | 1 fixed block | **60 bytes** | `mode: u8`, `wallet_cents: i64`, `last_payday_utc_ms: u64`, `week_bonus_earned_cents: i64`, `bonus_week_epoch: u32`, daily counters (`3 × u8`), `last_daily_reset_day: u32`, `total_orders_placed: u32`, next IDs (`3 × u32`), `claimed_milestones_mask: u64`. |
| `0x0102` | `ECON_PANTRY` | `<= 128` entries | **~160–400 bytes** | `count: u16` + repeated `(sku: u32, servings_remaining: u32, open_pack_servings: u16, autoship: u8)` (11 B/entry). |
| `0x0103` | `ECON_DURABLES` | `<= 256` entries | **~300–1,400 bytes** | `count: u16` + repeated `(instance_id: u32, sku: u32, anchor: u8 [0xFF=None], room_id: u8, purchased_utc_ms: u64, condition_pct: u8, equipped: u8)` (20 B/entry). |
| `0x0104` | `ECON_DELIVERIES` | `<= 16` orders (`<= 32` lines each) | **~0–350 bytes** | `count: u8` + order header `(order_id, speed, box_size, ordered_utc_ms, eta_sim_secs, flags, total_paid_cents)` + line items `(sku: u32, qty: u16, unit_price_cents: i64)`. |
| `0x0105` | `ECON_BOXES` | `<= 4` active boxes | **~0–140 bytes** | `count: u8` + `(box_id, size, room_id, pos_x_milli, pos_y_milli, novelty_remaining_secs, overshadowed_sku [0=None], overshadowed_price_cents, chew_wear, flags)`. |
| `0x0106` | `ECON_LEDGER` | `<= 64` receipts | **~400–1,857 bytes** | `count: u8` + ring buffer `(timestamp_utc_ms: u64, reason: u8, delta_cents: i64, balance_after_cents: i64, ref_id: u32)` (29 B/entry). |

#### Total `.cat` Save Footprint & Security Invariants
- **Compact Size:** Even a rich late-game 4-room house with 60 owned items, 25 pantry foods, 2 active deliveries, 2 cardboard boxes, and a full 64-entry receipt history serializes to **~3.8 KB** total (instant atomic write via NTFS `ReplaceFileW`, zero noticeable disk or IndexedDB overhead!).
- **Automatic V1 → V2 Migration:** When `decode_cat` encounters a V1 (`version == 1`) `.cat` file, it cleanly loads the 300-byte core body and initializes a fresh `EconomyState::new_default(EconomyMode::RealisticBudget)` (`$280.00` starting budget + starter pantry) so existing prototype saves upgrade seamlessly with zero data loss.
- **Anti-Corruption & Anti-OOM Bounds:** Every TLV length and collection count is validated against strict compile-time constants (`MAX_PANTRY = 128`, `MAX_DURABLES = 256`, `MAX_DELIVERIES = 16`, `MAX_BOXES = 4`, `MAX_LEDGER = 64`) before allocating a single byte, and `wallet_cents < 0` is rejected with `SaveError::InvalidField`—preventing malformed saves from crashing or panicking `cat-core`.
- **Offline Clock-Jump Guard (Aligned with `save.rs`):** On startup catch-up, if `now_utc_ms < last_payday_utc_ms` (user set system clock backward), payday accrual pauses safely without deducting money or resetting timers; if `now_utc_ms` jumps forward by months, missed paydays clamp cleanly to **`MAX_OFFLINE_PAYDAYS = 3`** and pending delivery `eta_sim_secs` resolves directly to `arrived = true` so your doorstep package is waiting joyfully when you return!

---

## 5. Verification & Unit-Test Blueprint (For Implementation Wave)

When implementing `crates/cat-core/src/economy.rs` and extending `crates/cat-core/src/save.rs`, the following deterministic test matrix verifies every economic invariant with zero external dependencies:

1. **Exact Integer Cents Math:** Verify `$0.10 + $0.20 == $0.30` (`UsdCents(10).checked_add(UsdCents(20)) == Ok(UsdCents(30))`), negative display formatting (`-$4.95`), 5% Autoship basis-point rounding, and `i64::MAX` overflow returning `Err(EconomyError::ArithmeticOverflow)` (never panicking!).
2. **Checkout & Shipping Threshold:** Cart at `$48.99` adds `$4.95` shipping in `RealisticBudget`; cart at `$49.00` charges `$0.00` shipping; `RelaxedCozy` always charges `$0.00` shipping; `SandboxFreeBuy` deducts `$0.00` while still creating a real `PendingDelivery` parcel so Sandbox players still get doorstep boxes!
3. **Zero-Starvation Fallback Invariant:** Spend wallet down to `$0.00` with empty pantry → `consume_meal_or_fallback()` returns `ServeOutcome::ServedFreeStapleFallback` cleanly, never errors, and feeds `RoomState` properly.
4. **Delivery Box Snub Event Lifecycle:** Unpacking a `$119.99` bed spawns an `ActiveCardboardBox` with `novelty_remaining_secs == 1_200`, `overshadowed_price_cents == UsdCents(11_999)`; trying to recycle while `cat_currently_inside == true` returns `Err(EconomyError::BoxCurrentlyOccupied)`; advancing `1_200` sim seconds decays novelty smoothly to baseline.
5. **Mode Switching Without Loss:** Switching `RealisticBudget -> SandboxFreeBuy -> RealisticBudget` preserves exact `wallet_cents`, pantry, durables, and ledger history.
6. **CAT0 V1 → V2 & Round-Trip Fuzz:** Validating that every existing V1 312-byte buffer decodes cleanly with default `$280.00` economy state, that V2 round-trip encode→decode is bit-exact, and that 1-bit corruption anywhere in TLV chunks fails with `SaveError::ChecksumMismatch`.

---

## 6. Verified Sources & Citations

1. **Rover.com (May 2026):** *The Cost of Cat Parenthood in 2026* (national survey of 1,000 US pet parents; upfront gear `$100–$3,220`, annual food `$225–$1,920`, litter `$125–$580`, toys `$20–$350`, lifetime `$10,785–$54,270`). `HIGH`
2. **PawListed Editors (updated Nov 6, 2026):** *Cat Cost Guide: First-Year and Annual Costs (2026)* (synthesizing Rover 2026, ASPCA, Synchrony 2025, NAPHIA 2026; non-medical one-time gear `$145–$460`, recurring monthly `$65–$145` / `$50–$120` excl. parasite preventives). `HIGH`
3. **Synchrony (2025) / APPA (March 2026) / CPG Scout (Oct 2026):** Synchrony *Pet Lifetime of Care Study* (`$20,073–$47,106` lifetime, `$156–$250/mo` incl. vet/insurance); APPA 2025 US pet spend `$158B` and 53M cat households; CPG Scout +25% retail pet food/treat inflation (Jan 2020–Aug 2026). `HIGH`
4. **Live 2025–2026 US Retail Shelf Benchmarks:** Chewy.com (FY2025 `$12.60B` net sales, 83.3% Autoship, `$49` free shipping; Frisco cat trees `$22.49–$129.00`, beds `$10.55–$125.09`, Dr. Elsey's 40 lb `$22.99`, World's Best 28 lb `$36.76`, Tiki Cat 12-pk `$24.99–$26.11`, Cat Dancer `$3.99`, Frisco wand `$6.99`); Walmart/Target/PetSmart (Inaba Churu 20-ct `$11.49–$13.99`, Fancy Feast 24-pk `$30.48`, Hill's 7 lb `$34.99`); Dataintelo (2026) Pet Water Fountain & Smart Fountain Reports (`$18–$55` plastic, `$40–$150` stainless, PetSafe Outlast `$69.95`, Petlibro Dockstream 2 `$79.99–$89.99`); Data Insights Reports (Sep 2026) Global Cat Tree Market. `HIGH`
5. **MeasuringU (Aug 12, 2025):** *UX and NPS Benchmarks of Pet Websites (2025)* — SUPR-Q 94th percentile & 57% NPS for Chewy vs. top UX failures (out-of-stock frustration & SKU clutter). `HIGH`
6. **Behavioral Economics & Virtual Currency Research:** Kahneman & Tversky (1979), *Prospect Theory* (reference-point valuation); Prelec & Loewenstein (1998), *The Red and the Black: Mental Accounting of Savings and Debt* (*Marketing Science*, payment coupling & pain of paying); Raghubir & Srivastava (2008, *J. Exp. Psychol.: Appl.*, scrip/"Monopoly money" effect); UK CMA (2022) *Online Choice Architecture Evidence Review*; Packin et al. (2025) & *Research Journal for Social Affairs* (Aug 2026) on virtual currency obfuscation; *Weyrdlets 2.0* Steam transition (Mar 2026) retiring F2P premium currency. `HIGH`
7. **Feline Cardboard Box Ethology & Thermoregulation:** Vinke, C. M., Godijn, L. M., & van der Leij, W. J. R. (2014), *"Will a hiding box provide stress reduction for shelter cats?"*, *Applied Animal Behaviour Science*, 160, 86–93; *Veterinary Evidence* systematic review (2025, PMC13011049); Smith, G. E., Chouinard, P. A., & Byosiere, S.-E. (2021), *"If I fits I sits: A citizen science investigation into illusory contour susceptibility in domestic cats"*, *Applied Animal Behaviour Science*; National Research Council (2006) & Stella, J. L. & Croney, C. C. (2016/2019) on the 30–38 °C domestic feline thermoneutral zone. `HIGH`
8. **Repository Ground Truth:** `Cargo.toml` (Rust 2024 lints), `crates/cat-core/Cargo.toml` (zero-dependency core), `crates/cat-core/src/types.rs` (`RoomAnchorId::CardboardBox`, `QuirkTag::BoxObsessive`, `FoodKind`), `crates/cat-core/src/room.rs`, and `crates/cat-core/src/save.rs` (`CAT0` v1 binary framing & IEEE CRC32). `HIGH`
