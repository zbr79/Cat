# Realistic Windows Desktop Cat — Master Executive Blueprint & Research Library

> **Plain-English Bottom Line:** Yes — we can build an ultra-realistic, lightweight **native Windows desktop cat companion** shipped and auto-updated from a **single GitHub Releases link** at **\$0 server cost**, with **zero human 3D artist hiring**, **zero Python inside the shipped app**, and **zero nagging Tamagotchi chores**.
>
> You do **not** need to install coding tools, game engines, or gigabytes of AI weights on your Windows PC — and **nothing gets pushed to GitHub until you explicitly say go**. Using our remote Linux VM, we can hand you a clickable interactive cat running our real Rust brain **right inside this chat on Day 1 (Prototype 0)**, render 4K close-up 3D cat sheets for your vision model **(Prototype 1)**, cross-compile a real private Windows `.exe` directly from Linux **(Prototype 2)**, and turn on 1-click GitHub Releases auto-updates **(Prototype 3)** whenever you are ready.

---

## 1. Plain-English Answer: Yes, Here Is How We Build It

### 1.1 How We Create an Ultra-Realistic 3D Cat Without Hiring Artists
Modern 2025–2026 open-weights 3D AI models (`Hi3DGen`, `TRELLIS.2`, `TripoSG`) can turn a single cat photo into an impressive static *statue* — but **every single-shot 3D AI fails at close-up life**. They generate fused mitten paws, flat painted eyes (killing corneal reflections and slit pupils), sealed solid mouths (impossible to lap water or yawn), thick clay ears, and messy triangle soup that pinches violently when a cat curls up to sleep.

Instead of hoping one AI button solves everything, we run a clean **offline creation factory** (which never ships to players) that pairs AI with precision code and your vision model:
1. **AI Sculpt Guide + Code-Authored Clean Anatomy:** A commercially clean MIT 3D generator (`Hi3DGen` or `TripoSG`) builds an organic high-resolution feline sculpt capturing real soft-tissue cheek, ribcage, and haunch curves. Headless **Blender 5.2 LTS** Python scripts shrinkwrap a precision-engineered, 4-part quad cat cage onto that sculpt — preserving real **two-layer refractive eyes**, **thin backlit rose-pink ears with Henry's pocket**, **separated 4+1 front / 4 hind toes** for kneading, **4-row whiskers**, and a **3-joint tongue** for real 3.5–4 Hz water lapping.
2. **Automated Rigging & Real Cat Movement:** We bind the mesh to a fixed **64-deform-joint feline skeleton + 14 facial morph targets** (including free-floating shoulder blades that visibly rise above the spine when stalking), assign weights with commercially clean **`UniRig` Stage 2 (MIT)** + deterministic eye/ear/mouth/paw weights, and source ~30 short clips from 2-camera markerless video tracking (`SLEAP` + `Anipose`, BSD) plus veterinary biomechanical pose curves — blended at runtime with pure-Rust 3-bone leg IK and smooth tail/ear springs.
3. **Closed-Loop Vision-Model Critique:** Both Blender and our engine render a standardized **4K 8-panel diagnostic contact sheet** (`P1`–`P8`) showing silhouette ratios, macro bright/dim eyes, curled-sleep fur sorting, paw contact shadows, eating/scapula articulation, and backlit ears. Your frontier vision-capable AI model grades every panel against veterinary anatomy metrics and hands back exact parameter fixes until every uncanny flaw disappears.

### 1.2 Why She Feels Unmistakably Feline — Without Real-Life Cat Pain
If you have never owned a cat, the golden rule of feline realism is simple: **a cat is not a small, quiet dog.** Dogs evolved as obedient pack runners; domestic cats (*Felis catus*) descended from solitary desert ambush-predators (*Felis lybica*) who chose to live alongside humans on equal terms.

| Real-Cat Magic We **Keep & Amplify** | Real-Life Cat Pain We **Filter Out Completely** |
| :--- | :--- |
| **Quiet independent autonomy:** She chooses when to stroll over, slow-blink at you, or curl up in your afternoon sunbeam — making affection feel genuinely earned. | **Zero Tamagotchi guilt or permadeath:** Busy for 3 days or 3 weeks? A silent cozy caretaker floor keeps her safe, healthy, and ready to greet you with an eager trill when you return. |
| **Consent-based tactile petting:** Slow chin/cheek scratches trigger deep breathing-synced purring; over-petting plays a real 6-stage feline warning ladder (purr pause → airplane ears → back-skin ripple → tail thump → gentle claws-sheathed paw nudge). | **Zero bites, scratches, or shredded furniture:** She stretches happily on her sisal post and bats harmless toys — never ruining your room, never drawing blood, and never stealing mouse clicks while you work. |
| **Desert-predator biology:** 12–16 hrs of polyphasic naps with REM dream twitches, sunbeam chasing (cats love 30–38 °C warmth), eyes-only cursor tracking, 3.5–4 Hz J-scoop water lapping, and eating dry kibble vs. warm wet food. | **Zero vet bills, litter odor, allergies, or 3 AM yowling:** Permanently healthy adult cat, zero hairballs/vomit, clean optional tidy-tray abstraction, and polite low-volume acoustics with 1-click Focus Mode. |

### 1.3 Cat Types & Breeds: What Looks Like X → Acts Like Y (`07` & `08`)
Large peer-reviewed studies (**Salonen et al., 2019**, $n = 5{,}726$; **Mikkola, Salonen et al., 2021**, $n = 4{,}316$) prove **pedigree cat breeds genuinely diverge in behavior** (heritability $h^2 = 0.40\text{–}0.53$), whereas for random-bred Domestic Shorthairs, **coat color is mostly sex-linked math + charming folklore** (May 2025 *Current Biology* studies by **Kaelin et al.** and **Toh/Sasaki et al.** mapped X-linked orange to an **`ARHGAP36`** melanocyte deletion with *no* brain expression shift — meaning the "chaotic friendly orange boy" vibe stems from ~80% male sex ratio + expectation bias, while ~99.9% female tortoiseshell/calico "tortitude" shows only a modest handling signal in **Stelow et al., 2016**).

Rather than bloating the app with 16 separate sculpted models, **one compact ~6–12 MB hero rig** scales cleanly to **16 iconic cats across 3 visual tiers** driven by just **120 bytes per breed preset** (an **80-byte `CatVisualGenome`** + **40-byte `BreedBehaviorProfile`**):

| Iconic Cat Type *(Tier)* | Visual Signature | Science-Backed Behavior & Desktop Vibe |
| :--- | :--- | :--- |
| **Orange Mackerel Tabby** *(V1 / Tier A — 0 extra bytes)* | Warm ginger stripes (`ARHGAP36` — never solid!), forehead `"M"`, pink nose | Sunny, bold, food-motivated goofball (~80% male); skips Day-1 hiding, belly-up rug flopper, early bowl patroller. |
| **Calico & Tortoiseshell** *(V1 / Tier A — 0 extra bytes)* | ~99.9% female X-inactivation mosaic (fine brindled tortie vs. broad calico blocks) | Spirited, fiercely devoted to one person, signals petting boundaries crisply ("tortitude" teaches consent!). |
| **Siamese / Colorpoint** *(V1–V1.5 / Tier A–B)* | Pale cream torso + temperature-sensitive dark points (`TYR`), sapphire eyes (ruby night *tapetum*!) | **#1 most vocal & human-social breed** (Mikkola 2021); lively trill conversations, velcro desk follower (respects Focus Mode). |
| **British Shorthair** *(V1.5 / Tier B — morphs)* | Cobby teddy-bear cheeks, small rounded ears, upright plush blue double coat, copper eyes | **Calmest, lowest-activity zen companion** (Salonen 2019); 16-hr naps, sits *beside* you rather than demanding your lap. |
| **Bengal** *(V1.5 / Tier B — morphs + glitter)* | Sleek muscular athlete, two-tone leopard rosettes + `Fgfr2` gold-dust glitter sheen | **#1 highest activity & play drive**; claims the tallest vertical perch, splashes at running water, intense dusk zoomies. |
| **Plus 11 More Mapped (`07`/`08`):** | **V1 Tier A:** Brown Classic Tabby, Tuxedo, Solid Black ("Void"), Solid White *(blue/amber/odd-eye)*, Grey/Russian Blue *(shy introvert, lifelong loyalty)*. **Phase 2–3 Tier B/C:** Abyssinian *(#1 boldest vertical explorer)*, American Shorthair, Ragdoll *(limp lap-melter, semi-longhair cards)*, Maine Coon *(chirpy water-paddling giant)*, Sphynx *(0-shell suede skin, 1.7× sunbeam heat-seeker)*, and ethical Scottish Fold policy. | **Welfare Guardrails Built In:** Solid White optionally models visual-first orienting (`KIT` deafness biology) without frustrating handicaps; Scottish Fold (`TRPV4` osteochondrodysplasia, Gandolfi 2016) is omitted by default (or welfare-capped with a transparent info card spotlighting healthy British Shorthair / Scottish Straight). |

### 1.4 Why This Fills a Huge Empty Niche & What a Day Feels Like
Analyzing 16 major pet apps (`06`) exposes an empty upper-right quadrant: *Stray* is a 10 GB linear game; *Nintendogs + Cats* is trapped on 2011 3DS hardware; *Bongo Cat*, *Rusty's Retirement*, and *Neko Atsume* are 2D sprites; *Desktop Mate* / *MateEngine* are anime VRMs; *Spirit City* spins up laptop fans; and Niantic shut down *Peridot*'s mobile servers on August 31, 2026.

- **08:15 AM (Morning Coffee):** Golden light slants across the hardwood; having learned your routine, she is waiting near her mat and responds to a wet-food pouch with a rising `"brrrp?"` trill.
- **10:30 AM (Deep Work):** Collapse to **Compact Corner Mode + Focus Mode** at **15 FPS (<5% laptop iGPU, fans silent)** as she grooms and curls into a croissant.
- **03:15 PM (Afternoon Sunbeam):** With zero popups, she shifts two feet right to sprawl across the drifting warm sunbeam on the rug, whiskers twitching in a 6-minute REM dream.
- **07:45 PM (Evening Unwind):** Expand the room for 90 seconds of feather-wand stalking, refresh her water fountain, enjoy breathing-synced chest purrs under chin scratches, and close safely with crash-proof local `.cat` backups.

---

## 2. Our Single Recommended Blueprint (Locked & Unified Specs)

```mermaid
flowchart LR
    subgraph Factory["Offline AI Creation Factory (Never Shipped)"]
        AI["AI Sculpt and Motion\nHi3DGen or TripoSG (MIT)\nSLEAP + Anipose (BSD)"]
        BL["Headless Blender 5.2 LTS\n64-Joint Rig + 14 Morphs\nUniRig Skin + Map Bake"]
        QC["4K 8-Panel QC Sheet\nVision-Model Critique Loop\n(Gate >= 8.5 of 10)"]
        OPT["Asset Export\ngltfpack (.glb) +\nktx create (.ktx2) <= 12 MB"]
        AI --> BL --> QC --> OPT
    end

    subgraph Core["Pure-Rust cat-core (Shared Across WASM and Windows)"]
        MIND["Homeostatic Mind (~0.05 ms)\nBorbely Sleep, Hydration ODE,\n16 Breeds (07), Utility AI"]
        POSE["Biomechanics (~0.15 ms)\n3-Bone Digitigrade IK,\nSO(3) Springs, 12 Pet Capsules"]
        SOL["RoomManifest + NOAA Sun\n5-Min Offline Catch-Up (<0.2 ms)\n+ Zero-Guilt Safety Floor"]
        MIND --> POSE
        SOL --> MIND
    end

    subgraph App["Native Windows App (Godot 4.8 + gdext 0.5.6)"]
        GFX["Direct3D 12 Renderer\n12-32 MSAA A2C Fur Shells,\n80 B VisualGenome (08), IOR 1.38 Eyes"]
        AUD["Rust Purr DSP + Spatial Foley\n25-30 Hz Breath-Coupled Purr\n+ 48 kHz Opus Foley"]
        PWR["4-State Power Governor\n60 / 30 / 15 / 0 FPS\nDXGI Occlusion + Win11 EcoQoS"]
    end

    subgraph Ship["GitHub Releases and Local Persistence (Zero Server Cost)"]
        GH["GitHub Actions CI + Velopack\nSetup.exe (65-110 MB) +\nEd25519 CDN Feed (2-12 MB Deltas)"]
        SAVE["Sacred AppData Roaming Saves\nactive.cat (CAT0 + BLAKE3)\n+ 10 Rolling / 30 Daily Backups"]
    end

    OPT -->|"Compiled Assets"| GFX
    POSE -->|"Zero-Alloc FrameSnapshot"| GFX
    MIND -->|"AudioFrameState"| AUD
    SOL -->|"Sunbeam Vector and Lux"| GFX
    App -->|"Packaged in CI"| GH
    MIND <-->|"NTFS Atomic ReplaceFileW"| SAVE
```

### 2.1 Unified Master Technical Specification (Reconciled Across Docs `01`–`09`)

| Architecture Pillar | Locked Production Spec | Source Docs |
| :--- | :--- | :---: |
| **Engine & Language** | **Godot `4.8-stable`** (Forward+, Windows **Direct3D 12** default + Vulkan fallback, custom SCons-stripped Windows template) + **`godot-rust` (`gdext` `v0.5.6`)** compiling pure-Rust crates (`cat-core`, `cat-audio-dsp`, `cat-win32`, `cat-godot`) into `cat_gdext.dll`. **Zero GDScript, zero Python** in the shipped app. *(Licenses: Godot MIT + `gdext` MPL-2.0 — \$0 forever.)* | `04`, `05`, `09` |
| **Cat Rig, Sub-Meshes & Breed Scaling** | **64 deform joints + 14 facial morph targets** (explicit `scapula_L/R`, 9-bone tail `tail_01..09`, 3-joint tongue, independent dual ears, 4+1/4 toes). 4 sub-meshes sharing 1 `Skeleton3D`: **`Cat_BodyFur`** (~14k tris, 0–1 breathing morph), **`Cat_FaceMorph`** (~3.5k tris, 14 morphs + inner mouth/tongue isolated from fur shells), **`Cat_Eyes`** (~1.2k tris), **`Cat_AccentCards`** (~2.5k tris). **3-Tier Multi-Breed Scaling:** Tier A (0 extra bytes, 10+ coats), Tier B (+1.2–1.8 MB sparse morphs on same 64-joint rig), Tier C (Maine Coon/Ragdoll +4.3 MB groom cards; Sphynx 0-shell suede +0.6 MB wrinkle normal). | `01`, `04`, `08` |
| **Fur, Eyes & Coat Shaders** | **Tier 1 (V1):** Dual-lobe Kajiya-Kay/Marschner base + **12–32 micro-shells** using **4× MSAA Hardware Alpha-to-Coverage + `depth_draw_opaque`** + 12 petting capsules & **16-slot fur-deflection ring buffer (`512 B`)**. **Optical eyes:** `IOR 1.38` corneal parallax, vertical-slit-to-saucer pupil, *tapetum lucidum* (emerald-gold or ruby-violet on `cs/cs` blue eyes), wet tear meniscus, odd-eye heterochromia. **Visual Genome:** `CatVisualGenome` (**80 B**: `CoatGenome` 32 B + `EyeGenetics` 16 B + `BreedMorphs` 32 B) + one `1024²` BC7 `cat_anatomy_mask.ktx2` (~200 KB). **Tier 2 (Post-`v1.0` Ultra dGPU):** 60k–120k GPU compute ribbons (~14 MB VRAM, 0 MB disk). | `01`, `04`, `08` |
| **Offline AI Asset Factory** | `FLUX.1-schnell` (Apache-2.0) ortho refs → **`Hi3DGen` / `TripoSG` (MIT)** sculpt oracle (skipping EU/UK/SK-banned `Hunyuan3D-2.1`) → headless **Blender `5.2 LTS`** modular quad shrinkwrap + Cycles bake → **`UniRig` Stage 2 (MIT)** + Blender Heat/Voxel + analytic facial/eye/paw weights (`SkinTokens --use_skeleton` gated on Phase-0 check per `#12`) → **`SLEAP` + `Anipose` (BSD)** commercial mocap + parametric curves → `gltfpack` Meshopt `.glb` + `ktx create` UASTC/BC7 `.ktx2` (**≤12 MB** cat payload). | `01`, `05`, `08` |
| **AI Mind, Breeds & Catch-Up** | Pure-Rust **`cat-core`** (`#![forbid(unsafe_code)]`, `~0.05 ms/tick`, **no in-game LLM**, compiles identically to both **WASM** for Prototype 0 and **Win64 MSVC** for `cat_gdext.dll`): Borbély polyphasic sleep (~14.7 h/day, ~25m NREM / ~6m REM), moisture-coupled wet/dry hydration ODE, Feline Five + **40-byte `BreedBehaviorProfile`** (16 breeds + 13 `QuirkTag` hooks), 48-bin circular von Mises KDE habit learning, IAUS Utility AI + 3-tier interrupts + Ritual HFSM. Single-source-of-truth `RoomManifest` + NOAA solar math; **5-min macro-tick catch-up** (`<0.2 ms`/24h) + **>18h Zero-Guilt Safety Floor**. | `02`, `03`, `07`, `09` |
| **Biomechanics & Tactile Audio** | Closed-form `O(1)` **3-bone digitigrade leg IK** with hysteretic foot-locking, Catmull-Rom spine spline, weight-driven floating scapula rise, staged eye→head→spine gaze, exact **analytical critically-damped `SO(3)` springs** (stable down to 15 FPS). **Audio:** Lock-free Rust **breathing-coupled purr DSP** (25–30 Hz + laptop-audible 52–84 / 120–260 Hz harmonics) + surface-aware 48 kHz Opus foley (~8 MB). | `02`, `03`, `04` |
| **Footprint, Power & Saves** | **Download (`Setup.exe`):** **~65–110 MB**; **Zstd Deltas:** **~2–12 MB** typical (`embed_pck=false`). **RAM:** 180–390 MB active / 80–160 MB tray. **VRAM:** ~158 MB Eco / ~248 MB Balanced / ~418 MB Ultra. **Idle Power:** **<5% laptop iGPU** at 15 FPS sleep; **0.0% GPU** minimized/occluded (`DXGI_STATUS_OCCLUDED` + Win11 EcoQoS). **Packaging:** **Velopack `1.2.161+`** + thin Rust launcher (`Cat.exe`), Ed25519-signed CDN feed (0 API calls), 30s crash-loop rollback; Phase-1 signing via **SignPath Foundation** (\$0 OSS) or **Azure Artifact Signing** (\$9.99/mo). **Saves:** `%APPDATA%\CatCompanion\saves\active.cat` (`"CAT0"` + `BLAKE3` + `postcard`, NTFS `sync_all()` + `ReplaceFileW`, `active.cat.prev` + 10 rolling / 30 daily backups + 1-click `.cat` Export/Import), strictly isolated from `%LOCALAPPDATA%\CatCompanion\`. | `03`, `04`, `05` |

### 2.2 Unified 4K 8-Panel Visual QC Sheet (`--capture-qc-sheet`)
Both headless Blender (`01`/`08`) and Godot `4.8` on Lavapipe or Windows D3D12 (`05`/`09`) emit the exact same **`3840×2160` (4×2 of `960×1080`) lossless PNG + `qc-sheet.json`** for your vision model:

| Panel | Shot & Lighting | What Your Vision Model Audits |
| :---: | :--- | :--- |
| **P1** | **Full Side Profile** (85mm, 10 cm metric grid, neutral daylight) | `HLL/FLL ≈ 1.38`, ~135° flexed elbow/stifle/hock, cranial index (`08` §5), primordial pouch, tail taper. |
| **P2** | **Front Portrait** (85mm eye-level, soft window key + bounce) | Breed wedge vs. cobby cheeks, binocular spacing, symmetrical ears, crisp 4-row whiskers, zero muzzle fur seam. |
| **P3** | **Macro Eye — Bright Sun** (120mm, high lux) | Thin vertical slit pupil, `IOR 1.38` corneal parallax refraction & catchlight, damp pebble nose leather. |
| **P4** | **Macro Eye — Dim Night** (120mm, low lux + warm lamp) | Wide dilated saucer pupil, emerald-gold (or ruby-violet `cs/cs`) *tapetum lucidum* glint, wet tear meniscus. |
| **P5** | **Curled Sleep Donut Stress Test** (45° elevated + grazing rim) | **#1 Fur Killer:** 4× MSAA A2C depth-sorting (zero x-ray back-limb bleed), smooth spine curl, eyelid seal. |
| **P6** | **Paw & Floor Contact Macro** (floor-level across rug/hardwood) | Digitigrade elevation, separated 4+1/4 toes, mottled/coordinated toe beans, soft contact shadow (zero hover). |
| **P7** | **Eating Crouch & Dynamic Walk / Scapula Articulation** | Visible dorsal floating-scapula rise, open jaw/tongue clearance, axilla/groin skinning, whisker-bowl scale. |
| **P8** | **Backlit Ear SSS & Petting Fur Deflection** (3/4 rear rim + stroke) | Subtle warm rose ear pinna SSS (never neon wax), visible **Henry's pocket**, comb flow & petting furrow. |

---

## 3. How We Build & Deliver Prototypes From Our Remote Linux VM (`09`)

A practical question is: **we work inside a remote Ubuntu 24.04 Linux VM (`devbox`, 4 Xeon AVX-512 cores, 15 GiB RAM, 85 GB free disk, no hardware GPU) and do NOT have access to your Windows PC — plus we are keeping `zbr79/Cat` strictly local (unpushed to GitHub) for now. How do we build, visually verify, and let you test real prototypes without waiting weeks?**

We audited this exact VM (already equipped with `rustc 1.100.0`, `node v22.23.5`, Playwright Chromium, `.NET 8 & 10 SDKs`, and live `Xvfb :99`) and designed **three zero-throwaway delivery mechanisms** all powered by the **exact same pure-Rust `cat-core` brain**:

1. **Mechanism 1 — Instant Clickable Prototypes Right Inside This Chat (Prototype 0, 0 Downloads):**
   - We compile our actual Rust `cat-core` crate to `wasm32-unknown-unknown` (~45–120 KB), base64-inline it into **one 100% self-contained `.html` artifact** (zero `localhost`, zero external CDNs) with an articulated room/cat canvas and Web Audio breathing-synced purr synthesizer.
   - Before showing it to you, we run automated **Playwright Chromium** tests on this VM's `Xvfb :99` (checking zero JS/WASM errors across feeding, 24h sunbeam scrubbing, belly over-petting, and breed switching) — then open it directly in your chat pane so you can play immediately!
2. **Mechanism 2 — Headless Linux 4K Visual QC Sheets for Your Vision Model (Prototype 1–2):**
   - **Blender `5.2 LTS` CPU Cycles** (AVX-512 denoised) and **Godot `4.8-stable` Forward+ on Mesa Lavapipe software Vulkan** (`Xvfb` + `lvp_icd.x86_64.json`, bypassing Godot `--headless`'s null viewport trap) render byte-deterministic **4K 8-panel PNG QC sheets (`P1`–`P8`)** right on this Linux VM and surface them as viewable PNGs for your frontier vision model.
3. **Mechanism 3 — Real Native Windows `.exe` Cross-Builds Directly From Linux (Prototype 2 → 3):**
   - Because `gdext v0.5.6` eliminated LLVM/`bindgen` and this VM already has `.NET 8/10`, we cross-compile real MSVC Windows binaries **`cat_gdext.dll` + `Cat.exe`** via **`cargo-xwin` (`x86_64-pc-windows-msvc` + `lld`)**, export **`CatEngine.exe` + separate `Cat.pck`** headlessly via Linux Godot `4.8`, and package a portable `.zip` or Velopack `Setup.exe` via **`vpk [win] pack`** — verifying PE/DLL exports on Linux via `llvm-objdump`!
   - Everything stays **strictly local** (private test handoff via your connected Google Drive only when you ask); the moment you later approve pushing to GitHub, the exact same repo flips seamlessly to GitHub Actions (`windows-latest`) and 1-click GitHub Releases auto-updates!

---

## 4. Plain-English "What You Need to Download" Guide

### Part A — To Use & Test the App (End User)

Download **exactly ONE file** (from our private Prototype 2 test handoff, or later from `https://github.com/zbr79/Cat/releases/latest`):

| Download | Size | What Happens Next |
| :--- | :---: | :--- |
| **`CatCompanion-win-Setup.exe`** | **~65–110 MB** | Double-click once → installs quietly in ~3 seconds (no Admin UAC prompt) → creates **Cat** Desktop & Start Menu shortcuts → runs 100% offline → quietly downloads tiny **~2–12 MB** background updates from GitHub once published. |

- **Zero extras required:** **NO** Python, **NO** Rust, **NO** Godot, **NO** Blender, **NO** .NET, **NO** CUDA drivers, **NO** account sign-up, **NO** cloud server.
- **Minimum Windows PC:** Windows 10 (64-bit, 22H2+) or Windows 11, any DirectX 12 GPU (standard laptop Intel Iris Xe / AMD Radeon integrated graphics or NVIDIA/AMD GPU), 8 GB RAM, ~300 MB free disk space.
- **Early Alpha SmartScreen Note:** Before Phase-1 code signing is active, Windows SmartScreen shows a one-time blue *"Windows protected your PC"* box on brand-new EXEs (click **More info → Run anyway**). Once SignPath Foundation or Azure Artifact Signing is enabled in Prototype 3 / `v1.0`, signed releases build persistent trust cleanly.

### Part B — To Build & Generate the Cat (Development Options)

| Path | What You Install on Your PC | Disk / GPU Needed | Plain-English Verdict |
| :--- | :--- | :--- | :--- |
| **Option 0: Zero-Install Remote-VM & Cloud-Built Path *(Recommended)*** | **Nothing!** Play Prototype 0 right in chat, review Prototype 1 PNGs in chat, and double-click our Windows `.exe` for Prototypes 2–3. | **0 GB dev tools on your PC.** Our VM handles Rust, WASM, Blender `5.2 LTS`, Godot Lavapipe QC, and Win64 cross-builds (~4.2 GB out of 85 GB free here). Optional one-time AI soft-tissue sculpt upgrade uses a rented cloud RTX 4090/L40S for 2–4 hrs (**<\$5 total**). | **Best path for you.** Keeps your Windows PC completely clean while still giving you day-one interactive prototypes and real Windows builds. |
| **Option 1: Optional Local Windows Build Setup** | Git for Windows, Visual Studio Build Tools (C++ workload), Rust (`1.100+` / `1.101+`), Godot `4.8-stable` + templates, Blender `5.2 LTS`, and tiny CLIs (`gltfpack`, `KTX-Software 4.4.2`, `opusenc`). | **~7–9 GB** disk space; works on any standard Windows 10/11 PC (no big GPU needed). | Install **only** if you personally want to compile code locally or open the 3D room in the Godot editor. |
| **Option 2: Optional Local AI 3D Weight Generation** | Python 3.11 + `uv` + PyTorch/CUDA + commercially clean MIT weights (`Hi3DGen` or `TripoSG`, optional `TRELLIS.2-4B`, `UniRig` / `SkinTokens`, `FLUX.1-schnell`). *(Skip `Hunyuan3D-2.1` due to EU/UK/SK license bans.)* | **+25–45 GB** disk space + **NVIDIA RTX GPU with 12–24 GB VRAM** (8 GB min with `TripoSG` + `UniRig`). | **Skip locally** unless you own a 16–24 GB RTX desktop and want offline AI experimentation instead of the <\$5 cloud pass. |

---

## 5. Research Library Index (All 9 Verified Dossiers)

| Dossier | Plain-English Summary of What It Answers |
| :--- | :--- |
| [**`01-realistic-cat-model-and-ai-pipeline.md`**](./01-realistic-cat-model-and-ai-pipeline.md) | **How we build the 3D cat without hiring artists:** Audits 2025–2026 open-weights 3D AI (`Hi3DGen`, `TRELLIS.2`, `TripoSG`, `BvhMesh`), license traps (`SMAL`, `Hunyuan3D-2.1`, `PhysFauna`), neural skinning (`UniRig` vs. `SkinTokens`), 2-cam `SLEAP+Anipose` cat mocap, veterinary DSH anatomy ratios, and the 4K Vision-Model Critique Loop. |
| [**`02-feline-ethology-and-behavior-bible.md`**](./02-feline-ethology-and-behavior-bible.md) | **How real cats actually work (written for non-cat-owners):** 51 peer-reviewed studies covering stealth gait, floating scapulae, slit-pupil optics, 85 kHz hearing, 30–38 °C sunbeam seeking, polyphasic sleep & REM dreams, wet vs. dry hydration math, 3.5–4 Hz water lapping, slow blinks, consent touch zones, Feline Five personality, and our 14-row "good vs. bad" realism filter. |
| [**`03-cat-ai-brain-and-motion-architecture.md`**](./03-cat-ai-brain-and-motion-architecture.md) | **How the cat thinks and moves in pure Rust:** Explains why LLMs fail for pets, specifies `cat-core` (coupled physiology ODEs, Borbély sleep, 48-bin circular habit KDE, IAUS Utility AI, 3-tier interrupts), closed-form 3-bone digitigrade IK, framerate-safe `SO(3)` springs, NOAA sunbeam projection, 5-min offline catch-up, `"CAT0"` saves, and 30-day Monte Carlo CI soak tests. |
| [**`04-windows-rust-engine-and-graphics.md`**](./04-windows-rust-engine-and-graphics.md) | **How it looks photorealistic yet runs silently on Windows laptops:** Compares Godot 4.8 + `gdext` vs. Bevy 0.20, Fyrox 1.0, custom `wgpu`, Unity 6, and UE 5.9; details 12–32 MSAA A2C fur shells + Phase-3 90k compute strands, `IOR 1.38` optical eyes, backlit ear SSS, ~200 KB Coat Genome, breathing-coupled Rust purr DSP, VRAM/frame-time budgets, and the 4-state Windows power governor. |
| [**`05-windows-packaging-github-updates-and-toolchain.md`**](./05-windows-packaging-github-updates-and-toolchain.md) | **How it ships and updates via GitHub without losing saves:** Designs Velopack `1.2.161+` + thin Rust launcher (`Cat.exe`), zero-API-limit Ed25519 CDN update feeds, crash-loop rollback, May 2026 SmartScreen & Windows 11 signing realities (SignPath / Azure Artifact Signing), NTFS crash-proof saves, 6-stage GitHub Actions CI/CD, and the `--capture-qc-sheet` harness. |
| [**`06-similar-apps-teardown-and-ideas.md`**](./06-similar-apps-teardown-and-ideas.md) | **What existing pet apps got right — and why users uninstall them:** Evidence-backed teardown of 16 benchmarks (*Stray*, *Nintendogs + Cats*, *Catz/Petz*, *Bongo Cat*, *Rusty's Retirement*, *Spirit City*, *Weyrdlets 2.0*, *Desktop Mate*, *MateEngine*, *Neko Atsume*, *Peridot*) + 19 stealable mechanics and 12 hard "3-day uninstall" anti-patterns. |
| [**`07-cat-breeds-coats-and-behavior-catalog.md`**](./07-cat-breeds-coats-and-behavior-catalog.md) | **What cat type looks like X → actually does Y:** Separates peer-reviewed breed heritability (`Salonen 2019`, `Mikkola 2021`) from coat folklore (`ARHGAP36` May 2025, `Stelow 2016`, `Delgado 2012`); profiles 16 iconic cats (8 V1 DSH coats + 8 pedigrees) with ethical White/Scottish Fold policies and exact 40-byte Rust `BreedBehaviorProfile` + 13 `QuirkTag` hooks. |
| [**`08-breed-visual-morphology-and-coat-presets.md`**](./08-breed-visual-morphology-and-coat-presets.md) | **How 1 compact ~12 MB rig visually renders 16+ realistic breeds:** 3-tier visual scaling (Tier A 0-byte procedural GLSL coat shaders, Tier B +1.5 MB parametric conformation morphs, Tier C Maine Coon/Ragdoll groom cards & Sphynx 0-shell velvet suede), 4-archetype morphometric ground truth, and ready-to-code 80-byte `CatVisualGenome` with 13 concrete presets. |
| [**`09-vm-implementation-and-prototype-plan.md`**](./09-vm-implementation-and-prototype-plan.md) | **How we build & deliver from this Linux VM without touching your PC:** Empirical audit of this exact Ubuntu 24.04 VM, staged ~4.2 GB out-of-tree toolchain setup, and 3 shared-core mechanisms (`cat-core` WASM chat sandbox, Blender/Lavapipe 4K QC sheets, and `cargo-xwin` + Godot Win64 + `vpk [win]` local Windows builds). |

---

## 6. Step-by-Step Prototype Roadmap (`Prototype 0` → `Prototype 3`, Aligned With `09`)

| Stage | Built Where? | What **We** Build & Verify | **Your Checkpoint** *(Zero Git Push Until Stage 3)* |
| :--- | :--- | :--- | :--- |
| **Prototype 0: Living Cat Brain & Breed Sandbox** *(1–2 sessions)* | **This Linux VM** (0 Windows PC, 0 cloud GPU, \$0) | Build real pure-Rust `cat-core` + 30-day Monte Carlo soak tests + 4 launch breeds (**Orange Tabby, Siamese, Calico, British Shorthair**) → compile to `wasm32` + bundle 100% self-contained `cat_proto0_sandbox.html` verified in Playwright Chromium (`Xvfb :99`). | **Click right inside this chat!** Scrub 24h sunbeam, feed wet vs. dry food, pet chin vs. belly to trigger the 6-stage warning cascade, audition purr audio, and switch breeds live. |
| **Prototype 1: First Realistic 3D Cat & 4K Vision QC** *(2–3 sessions)* | **This Linux VM** *(+ optional <\$5 cloud GPU)* | Install static **Blender `5.2 LTS`**, `gltfpack`, `ktx create` out-of-tree → build 4-sub-mesh 64-joint DSH master + `CatVisualGenome` coats (Tier 1A scripted, optional Tier 1B `Hi3DGen`/`UniRig` AI sculpt) → render denoised Cycles **4K 8-panel QC sheet (`P1`–`P8`)**. | **Paste `qc-sheet.png` + `qc-sheet.json` into your frontier vision model**, send us its structured critique, and iterate until **all 8 panels score ≥ 8.5/10** with 0 blockers. |
| **Prototype 2: First Playable Native Windows `.exe` (`v0.1`)** *(3–5 sessions)* | **This Linux VM** (`cargo-xwin` + Godot `4.8` + Lavapipe) | Wire unchanged `cat-core` into `gdext v0.5.6` (`cat_gdext.dll`, zero GDScript), 12–32 MSAA A2C fur shells, optical eyes, sunlit room, purr DSP, and NTFS `active.cat` saves → verify Lavapipe 4K QC → cross-compile native Windows `CatEngine.exe` + `Cat.pck` + `cat_gdext.dll` + `Cat.exe` (`.zip` / `vpk [win]` `Setup.exe`). | **First real Windows PC test (still private, unpushed):** Double-click our private build (e.g., via your Google Drive folder), verify real D3D12 fur, laptop fan silence (`<5%` / `0%` occluded), purr audio, and `.cat` save survival. |
| **Prototype 3: GitHub Auto-Updating Companion (`v1.0` & Beyond)** *(4–6 wks + post-`v1.0`)* | **GitHub Actions (`windows-latest`)** | **Only after you approve pushing to GitHub:** Turn on 6-stage CI + Velopack `Setup.exe` + Ed25519 CDN deltas (~2–12 MB) + Dual-Mode **Compact Corner Perch & Focus Mode** + full ~30-clip library + 4-week trust arc + keepsakes/Polaroid album + Phase-1 Code Signing (**SignPath** \$0 / **Azure Artifact Signing** \$9.99/mo). *Post-`v1.0` Phase 3:* optional 90k GPU compute fur strands & 2–8 MB Rust locomotion refiner. | **1-click install from GitHub Releases**, verify seamless background Zstd delta update leaves your `.cat` save untouched, and enjoy an all-day silent companion on your desktop. |

---

## 7. Cross-File Verification & Reconciliation Log (`01`–`09`)

### 7.1 Key 2025–2026 Technical & Scientific Facts Verified Against Primary Sources
- **Engines, Rust & Packaging:** `Godot 4.8-stable` (Dec 10, 2026; Makima, `AnimationNodeObservers`, `BoneSpaceAdjuster3D`, Windows D3D12 default); `godot-rust`/`gdext v0.5.6` (Nov 22, 2026, **MPL-2.0**, JSON workflow removing LLVM/`bindgen`); `Rust 1.101.0` upstream / **`rustc 1.100.0` empirically verified on this VM** (plus `.NET 8.0.134 & 10.0.115`, live `Xvfb :99`, `85 GB` free); `Velopack 1.2.161` (Zstd-only deltas since `1.2.158`, official Linux→Windows `vpk [win]` cross-packing); `Blender 5.2 LTS` (Jul 2026); `KTX-Software 4.4.2` (`toktx` → `ktx create`, removed in `5.0.0-rc1`); `wgpu 31.0.1`; `Bevy 0.20`; `Fyrox 1.0.0` (OpenGL default + Aug 2026 opt-in `fyrox-graphics-wgpu`); Microsoft May 5, 2026 SmartScreen docs (EV certs no longer bypass SmartScreen) & **Azure Artifact Signing** (\$9.99/mo) / **SignPath Foundation** (\$0 OSS).
- **3D AI, Prior Art & Feline Genetics/Ethology:** `Hi3DGen` (MIT, NVIDIA NC libs stripped), `TRELLIS.2-4B` (`arXiv:2512.14692`), `Hunyuan3D-2.1` (EU/UK/SK license exclusion), `BvhMesh` (`arXiv:2612.33031`), `PhysFauna` (`arXiv:2612.39975`, CC BY-NC-SA weights), `SkinTokens#12` (custom-rig weight-scrambling caveat); *Bongo Cat* (222,794 peak Dec 2026), *Weyrdlets 2.0* (Mar 2026 premium pivot), *Peridot* (Aug 31, 2026 mobile sunset), *MateEngine* (Dec 2026 archive after 182+ DMCA takedowns); **Salonen et al. (2019, *Sci. Rep.*, $n = 5{,}726$, $h^2 = 0.40\text{–}0.53$)**, **Mikkola, Salonen et al. (2021, *Animals*, $n = 4{,}316$, 26 breed groups)**, **Stelow et al. (2016, $n = 1{,}274$)**, **Kaelin et al. (2024, *Curr. Biol.*, `Fgfr2` glitter & domestic-cat Bengal selection)**, **Kaelin et al. (`2826–2836`) & Toh/Sasaki et al. (`2816–2825`, May 2025 *Curr. Biol.*, X-linked `ARHGAP36`)**, **Lyons et al. (2005, `TYR` `G302R`)**, **Gandolfi et al. (2016, `TRPV4` `p.V342F`)**, and **Huizing, Sparkes, & Dennis (2016/2017, `PMC11110983`)**.

### 7.2 Cross-File Contradictions Reconciled Across All 9 Dossiers

| Spec Area | Original Discrepancy Caught | Locked Unified Resolution Across `01`–`09` |
| :--- | :--- | :--- |
| **Custom-Rig Skinning** (`01`) | `01` assumed `SkinTokens --use_skeleton` handled arbitrary feline rigs cleanly; upstream `SkinTokens#12` documents weight scrambling off 52-joint Mixamo/VRoid templates. | Elevated **`UniRig` Stage 2 (`generate_skin.sh`, MIT)** + Blender Heat/Voxel + analytic weights as primary path; gated `SkinTokens --use_skeleton` on Phase-0 cat-rig testing. |
| **Rig, Sub-Meshes & Strokes** (`01`, `03`, `04`, `08`) | `01` double-counted 14 morphs as "78 joints"; `04` said `~76 Bones`; `03` had 8 tail bones & 8 fur strokes (`384 B`); `01` lacked `Cat_FaceMorph` split. | Locked **`64 deform joints + 14 facial morph targets`** (9-bone tail `tail_01..09`), 4 sub-meshes (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`), and **`MAX_FUR_STROKES = 16`** (`512 B`). |
| **Engine, License & Zero GDScript** (`03`, `04`, `05`, `09`) | `03` cited `Godot 4.7`; `05` cited `gdext 0.5.5`, `cat_core.dll`, and `-s tools/capture_qc.gd`; `04` listed pure MIT & missed Fyrox's Aug 2026 `wgpu` backend. | Locked **`Godot 4.8-stable` + `gdext v0.5.6`** (`MIT` + `MPL-2.0`), unified DLL to **`cat_gdext.dll`**, eliminated all `.gd` scripts, updated `wgpu 31.0.1` & Fyrox `wgpu` note. |
| **Saves, Paths & Installer** (`03`, `04`, `05`) | `03` used `cat.save`/3 backups; `05` mixed `%APPDATA%\Cat\` & `"CATS"` magic; `04` suggested Inno Setup + EV / "Azure Trusted Signing". | Locked **`%APPDATA%\CatCompanion\saves\active.cat`** (`"CAT0"` + `BLAKE3` + `ReplaceFileW`, `active.cat.prev` + 10 rolling / 30 daily backups), `%LOCALAPPDATA%\CatCompanion\`, and **Velopack `1.2.161+` + SignPath / Azure Artifact Signing**. |
| **Breed Structs & Genetics** (`07`, `08`, `09`) | `07` labeled `BreedBehaviorProfile` 64 B and cited `RoomAnchor.elevation_m`; `08` misattributed `PMC11110983` (`Schmidt`/`Rusbridge`), over-attributed Bengal rosettes to wild `Asip`, and merged 2025 `ARHGAP36` page ranges; `09` had `\$` inside backticks, relative export path on line 146, and `BreedMorphPreset` naming drift. | Packed `BreedBehaviorProfile` to exact **40 B** (pairing with `08`'s **80 B `CatVisualGenome`** = **120 B/preset**) + `RoomAnchor.pos.y` / `elevation_safety`; corrected `PMC11110983` to **Huizing, Sparkes, & Dennis (2016/2017)**, fixed Kaelin 2024 Bengal genetics & 2025 `ARHGAP36` page ranges; fixed `09` backticks, absolute export path, and struct names. |
| **Unified 4K QC Sheet & Overstimulation** (`01`, `02`, `03`, `05`, `09`) | `01` used `2048×1024` with a different `P5`–`P8` order; `02` defined 6 warning stages vs. `03`'s 4 shader bands. | Locked **4K (`3840×2160`) `P1`–`P8`** identically across `01`, `05`, `08`, `09`; all 6 ethological warning cues from `02` map cleanly onto `cat-core`'s `stimulation_load` table. |

### 7.3 Open Engineering Risks Actively Monitored in Prototypes 0–2
1. **Custom-Rig Skinning (`SkinTokens#12` vs. `UniRig`):** Benchmark `UniRig` Stage 2 + Blender Heat/Voxel vs. `SkinTokens --use_skeleton` directly on our 64-joint feline rig in Prototype 1.
2. **Curled-Donut Fur Sorting on Real Intel Iris Xe D3D12:** Prototype 2 verifies shader logic byte-deterministically on Mesa Lavapipe first, then validates real-GPU 4× MSAA A2C + EcoQoS on your Windows PC before Prototype 3.
3. **`gdext v0.5.6` `api-4-8` & SCons Size Gate:** Confirm `gdext` (`api-custom-json` or `api-4-8`) builds cleanly with `cargo-xwin` (`x86_64-pc-windows-msvc`) and our stripped Godot `4.8` template (`≤ 32 MB` uncompressed `.exe + .dll`).
4. **Alpha SmartScreen & Defender Hygiene:** Stamp full PE `VersionInfo`, link via MSVC (`cargo-xwin`, avoiding MinGW false positives), publish `SHA256SUMS.txt`, and prepare SignPath / Azure Artifact Signing for `v1.0`.
