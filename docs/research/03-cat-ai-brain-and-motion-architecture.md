# 03 — Cat AI Brain, Neural/Procedural Motion & Simulation Systems Architecture

> **Scope:** Deep R&D technical specification for the pure-Rust simulation mind (`cat-core`), biomechanical motion & tactile interaction math, zero-server real-time day/night persistence, and an honest systems evaluation of where neural/ML models help versus where deterministic game AI + analytical biomechanics win for a **lightweight, ultra-realistic native Windows desktop digital cat companion** (strictly **zero Python** in the shipped executable, zero database server, shipped & updated via GitHub Releases).
>
> **Companion Dossiers:** Integrates biological ground truth from [`02-feline-ethology-and-behavior-bible.md`](./02-feline-ethology-and-behavior-bible.md), offline asset/motion extraction pipelines from [`01-realistic-cat-model-and-ai-pipeline.md`](./01-realistic-cat-model-and-ai-pipeline.md), Windows DX12/Vulkan rendering & audio from [`04-windows-rust-engine-and-graphics.md`](./04-windows-rust-engine-and-graphics.md), and Windows packaging/storage isolation from [`05-windows-packaging-github-updates-and-toolchain.md`](./05-windows-packaging-github-updates-and-toolchain.md).

---

## Executive Architectural Summary

Making a digital cat feel genuinely alive on a Windows desktop requires solving **two fundamentally different engineering problems** that are frequently conflated under the buzzword "AI":

1. **The Feline Mind (Decision-Making, Rhythm, Bond & Autonomy):** Deciding *what* the cat wants to do right now (curl in the afternoon sunbeam, stalk a dust mote, anticipate your 19:00 dinner hour, lean into chin scratches, or thump her tail when overstimulated) and simulating elapsed hours deterministically while the app is closed.
2. **The Feline Body (Locomotion, Posture, Gaze & Tactile Physics):** Translating that intention into unmistakable *Felis catus* physicality — digitigrade spring-loaded hindlimbs, floating shoulder blades, liquid lumbar spine curvature, staged eye-neck-torso gaze, and framerate-invariant secondary physics across 60 / 30 / 15 FPS power states.

**Core Verdict:** Large Language Models (LLMs) are the wrong abstraction for both layers. Conversely, **tiny neural locomotion networks** (2–15 MB MLP/ONNX weights executing in `< 0.3 ms/frame` on CPU in pure Rust) *are* genuinely lightweight and viable — **but** they are severely bottlenecked by domestic-cat motion-capture scarcity and are unnecessary for Phase 1–2 shipping quality. The optimal production architecture is a **Three-Layer Hybrid Brain**:

- **Layer 1 — Pure-Rust Symbolic/Continuous Mind (`cat-core`, `~0.05 ms/tick`):** Coupled homeostatic physiology ODEs (Borbély two-process polyphasic sleep, moisture-coupled hydration, crepuscular rhythm), Russell Valence–Arousal affect, Feline Five personality modifiers, circular-time online habit learning (von Mises KDE), and an anti-robotic Utility AI + 3-tier Interrupt + Ritual HFSM engine.
- **Layer 2 — Deterministic Biomechanical Pose & Secondary Physics (`~0.15 ms/frame`):** Closed-form 3-bone digitigrade leg IK with foot-locking, Hermite/Catmull-Rom spine curvature, floating scapula elevation, staged gaze, analytical critically-damped springs (`SO(3)` + Euclidean, unconditionally stable down to 15 FPS), and $O(1)$ bone-capsule petting physics.
- **Layer 3 — Optional Phase 3+ Neural Locomotion Refiner (`2–8 MB` FP16, `< 0.25 ms/frame`):** Kinematic Mode-Adaptive Neural Network (MANN) or Learned Motion Matching (LMM) decompressor compiled to pure-Rust SIMD (`rten` / `tract` / custom AVX2 GEMV), activated **only** once clean domestic-cat reference motion clips are assembled via the pipeline in `01`.

```mermaid
flowchart LR
    subgraph Core["cat-core (Pure Rust, Zero GPU/OS Deps, Deterministic)"]
        RM["RoomManifest + NOAA Solar Projection"]
        BIO["Coupled Physiology ODEs\n(Hunger, Moisture-Thirst, Borbely S/C, Stim)"]
        HAB["Online Circular KDE\n(48-bin von Mises Habit Memory)"]
        UTIL["Utility AI + Hysteresis + Top-K Softmax\n+ 3-Tier Interrupts + Ritual HFSM"]
        MICRO["Parallel Micro-Oscillators\n(Blinks, Ear Scans, Saccades, REM Twitches)"]
        SAVE[".cat Save Engine\n(CAT0 + BLAKE3 + postcard)"]
        RM --> UTIL
        BIO --> UTIL
        HAB --> BIO
        HAB --> UTIL
        UTIL --> MICRO
        BIO <--> SAVE
        HAB <--> SAVE
    end

    subgraph Body["Motion & Interaction Layer (Pure Rust / Engine Bridge)"]
        IK["3-Bone Digitigrade IK + Foot-Lock\n+ Spine Spline + Floating Scapula"]
        SPR["Analytical Critically-Damped Springs\n(Tail, Neck, Ears, Whiskers, Breath)"]
        CAP["12 Bone-Parented Petting Capsules\n+ Fur Stroke Ring Buffer"]
        NN["[Optional Phase 3+] Tiny Neural\nLocomotion Refiner (2-8 MB FP16)"]
    end

    subgraph Win["Native Windows Renderer & Audio (Godot gdext / Bevy / wgpu)"]
        GFX["DX12/Vulkan Fur, Optical Eyes,\nSynced Window Sunbeam"]
        AUD["WASAPI / Kira Audio\n(Breath-Coupled Purr + Foley)"]
        INP["Mouse / Pointer / Window Focus\n+ Adaptive 60/30/15/0 FPS Governor"]
    end

    INP -->|"SensoryInput"| CAP
    CAP -->|"Zone + Velocity"| BIO
    MICRO -->|"FrameSnapshot (Zero-Alloc POD)"| IK
    MICRO -->|"FrameSnapshot"| SPR
    MICRO -->|"AudioFrameState"| AUD
    RM -->|"RoomVisualState (Sun Dir/Lux)"| GFX
    IK --> GFX
    SPR --> GFX
    CAP -->|"StrokeImpulse[16]"| GFX
    NN -.->|"Phase 3 Locomotion Blend"| IK
```

---

## 1. Honest AI Taxonomy: Where Real ML Helps vs. Where Classic AI + Biomechanical Math Win

A serious desktop companion must separate marketing hype ("AI-powered pet!") from computational reality on a mainstream Windows laptop (e.g., 15W Intel/AMD CPU, integrated GPU, 8–16 GB RAM, `< 120 MB` total installer budget). Below is an objective engineering comparison across four distinct AI paradigms.

### 1.1 Four-Paradigm Systems Comparison Matrix

| Paradigm | Believability for a Non-Verbal Cat | Runtime Cost (CPU / RAM / Disk) | Offline Training Data Requirement | Determinism & 24h Catch-Up | Debuggability & Tuning | Recommended Role |
|---|---|---|---|---|---|---|
| **1. Bundled or Cloud LLM / VLM** (e.g., 3B–8B GGUF or REST API) | **Low–Wrong Abstraction.** Produces anthropomorphic, verbose, overly eager "assistant" behavior; cats don't speak English or reason in prose. | **Severe.** Local 4B Q4: `2.5–3.5 GB` disk, `3.5–5 GB` RAM/VRAM, `50–400 ms` latency. Cloud API breaks zero-server & offline play. | None (pre-trained), but prompt-brittle. | **Non-deterministic** across hardware/temps; unusable for 288-tick offline catch-up. | **Poor.** Prompt drift, JSON parse failures, hidden latency spikes. | **REJECT inside game.** Use VLMs strictly offline during dev QC (`01`, `05`). |
| **2. Physics-Based Deep RL Imitation** (AMP, ASE, MaskedMimic, ProtoMotions) | **High for dynamic locomotion & jumps**; **poor for delicate intimacy** (slow blinks, loafing, purring, kneading, licking whiskers). | **Moderate.** Policy MLP is small (`3–12 MB` FP16, `0.2–0.8 ms` CPU), **but** requires a 60–240 Hz articulated rigid-body physics engine + PD servos (`1.5–4 ms` CPU). | **Extreme.** Requires 30+ min clean 3D domestic-cat mocap + Isaac Lab GPU cluster training (sim-years of RL). | **Fragile.** Physics divergence across step sizes; impossible to fast-forward 24h offline. | **Hard.** Reward hacking, subtle foot jitter, brittle fall recovery on custom furniture. | **Defer / Research-only.** Overkill for an indoor cozy companion with authored perches. |
| **3. Kinematic Neural Motion Controllers** (MANN, DeepPhase, Learned Motion Matching) | **Very High for continuous locomotion** (walk↔trot↔turn↔crouch transitions with organic stride asymmetry and path adaptation). | **Tiny.** `2–15 MB` weights (FP16/INT16), **`0.08–0.30 ms/frame`** on 1 x86_64 CPU core in pure Rust, zero physics engine needed. | **High.** Needs 15–60 min clean, retargeted *feline* (not canine!) skeletal motion clips. | **Deterministic** per-frame kinematics; still skipped during headless 24h catch-up. | **Moderate.** LMM preserves nearest-neighbor artist control; MANN can blur rare poses. | **Optional Phase 3+ Upgrade** strictly for locomotion blending once cat motion library matures. |
| **4. Homeostatic Utility AI + Ritual HFSM + Procedural Biomechanics** | **Gold Standard for animal cognition & intimacy.** Uncanny feline autonomy, genuine routine learning, micro-body-language, crisp tactile feedback. | **Negligible.** `< 50 KB` code/tables, `< 1 MB` RAM, **`~0.05 ms/tick`** mind + **`~0.15 ms/frame`** procedural IK/springs. | **Zero ML training data.** Grounded directly in peer-reviewed veterinary ethology & biomechanics. | **100% Bit-Exact Deterministic.** 24h catch-up (288 × 5-min ticks) runs in `< 0.2 ms`. | **Excellent.** Every utility score, curve, and transition is inspectable live in a debug HUD. | **PRIMARY ARCHITECTURE (Phases 1–3+ Mind & Phase 1–2 Body).** |

### 1.2 Why Bundling an LLM Inside a Cat Game Is an Architectural Trap

Shipping a quantized small language model (e.g., Llama-3 / Qwen / Phi 3B–7B via `llama.cpp` or `mistral.rs`) inside a desktop cat companion fails on **four independent axes**:

1. **Footprint Explosion:** Even a heavily quantized 3B Q4_K_M model consumes `~2.0 GB` on disk and `~2.8–4.0 GB` of unified RAM/VRAM — violating our lightweight Windows app budget (`50–120 MB` total download, `< 400 MB` RAM) by **20×**.
2. **Thermal & Latency Penalty:** Continuous LLM polling spikes CPU/GPU wattage on laptops, killing the "quietly lives on your desktop all day" requirement, while `200–1500 ms` token-generation latency destroys reflexive feline timing (a real cat swivels its ear in `< 60 ms` and initiates an eye saccade in `< 50 ms`).
3. **Wrong Cognitive Abstraction:** Domestic cats (*Felis catus*) are non-verbal, homeostatic, associative, sensory-driven ambush predators. Translating continuous physiology (`hunger = 0.64`, `sunbeam_warmth = 0.85`, `stim_load = 0.78`) into English text prompts and asking a text-prediction transformer to output JSON action tags discards continuous numerical gradients and introduces non-deterministic behavioral noise.
4. **The Anthropomorphism Failure Mode:** LLMs are RLHF-trained to be helpful, compliant human conversationalists. Even with prompt engineering, they bias toward overly responsive, dog-like, or cartoony behavior — destroying the quiet, consent-based autonomy that makes real cats emotionally compelling.

*(Note: Multimodal Vision-Language Models **are** enormously valuable offline during development — inspecting automated multi-angle render sheets to catch uncanny eyes, broken paws, or fur-shell alpha halos, as specified in `01` and `05` — with zero bytes shipped to players.)*

### 1.3 Deep Dive: Neural Motion Control Literature (Real Sizes, Speeds & the Cat Data Wall)

Where neural networks *genuinely* shine in character animation is **low-level continuous motor synthesis**, not high-level symbolic reasoning. Research from 2018 through 2026 demonstrates that production neural motion controllers are **astonishingly small** compared to LLMs:

1. **MANN — Mode-Adaptive Neural Networks for Quadruped Motion Control** (*Zhang, Starke, Komura & Saito, SIGGRAPH 2018, ACM TOG 37(4)*):
   - **Architecture:** A weight-blended Mixture-of-Experts consisting of a **Gating Network** (typically 2–3 hidden layers of 32 ELU units) that computes dynamic blending weights over $K = 4\text{–}8$ expert weight tensors for a **Motion Prediction Network** (2–3 hidden layers of `512` ELU units). Unlike earlier Phase-Functioned Neural Networks (*Holden et al., SIGGRAPH 2017*), MANN discovers quadruped gait transitions (walk ↔ trot ↔ pace ↔ canter ↔ sit ↔ jump) end-to-end without manual phase labeling.
   - **Real Footprint & Speed:** With $K=4$ experts and `[512, 512]` hidden layers, total weights are ~`1.8M–3.5M` parameters (**`7–14 MB` FP32**, **`3.5–7 MB` FP16**). Active blended forward pass requires only `~0.6M–1.0M` MACs (`~1.2M–2.0M` FLOPs) — taking **`< 0.25 ms/frame`** on a single AVX2 x86_64 CPU core!
   - **Subsequent Kinematic Lineage (Starke et al.):** *Neural State Machine* (SIGGRAPH Asia 2019, scene-object interaction), *Local Motion Phases* (SIGGRAPH 2020, multi-contact), *DeepPhase* (SIGGRAPH 2022, periodic autoencoders discovering frequency/amplitude phase manifolds), and *Categorical Codebook Matching* (SIGGRAPH 2024, discrete latent motion tokens).
2. **Motion Matching & Learned Motion Matching (LMM)** (*Holden, Kanoun, Perepichka & Popa, Ubisoft La Forge, SIGGRAPH 2020, ACM TOG 39(4)*):
   - **Architecture:** Classical Motion Matching (*Clavet 2016; Büttner 2019*) searches an unstructured pose database every $N$ frames for the best trajectory/foot-velocity match, preserving exact mocap quality but scaling memory linearly with dataset size. LMM replaces the entire database with three tiny runtime MLPs: a **Projector** (emulating nearest-neighbor query into feature+latent space every $N$ frames), a **Stepper** (advancing feature+latent state frame-to-frame), and a **Decompressor** (decoding compact `(x, z)` vectors into joint transforms + binary foot-contact labels for IK foot-locking).
   - **Verified Numbers:** Ubisoft compressed a **590 MB** production Motion Matching controller into **16.8 MB (FP32)** and **8.5 MB (16-bit quantized)** — a **70× memory reduction** with constant $O(1)$ CPU inference well under `0.5 ms/frame` while retaining artist-controllable feature matching.
3. **Physics-Based Deep RL Imitation — AMP, ASE, MaskedMimic & ProtoMotions (2021–2026):**
   - **AMP** (*Peng et al., SIGGRAPH 2021*): Replaces hand-crafted reward shaping with a GAN-like style discriminator $D(s_t, s_{t+1})$ matching state-transition distributions from unstructured clips.
   - **ASE** (*Peng et al., SIGGRAPH 2022, ACM TOG 41(4)*): Combines AMP with unsupervised mutual-information skill discovery on a bounded unit hypersphere $\mathcal{Z} = \{z : \|z\| = 1\}$ using a von Mises–Fisher skill encoder. The runtime low-level policy $\pi(a \mid s, z)$ is a 3-hidden-layer ReLU MLP of **`[1024, 1024, 512]`** units (~`1.8M` params ≈ **`7.2 MB` FP32 / `3.6 MB` FP16**), trained via massively parallel GPU simulation (equivalent to ~10 years of simulated experience in Isaac Gym).
   - **MaskedMimic** (*Tessler et al., SIGGRAPH Asia 2024*) & **NVlabs ProtoMotions** (open-source GPU physics animation suite implementing AMP, ASE, **ADD** — Adversarial Differential Discriminators 2025, and MaskedMimic/GPC 2025–2026): Formulates whole-body physical control as masked motion inpainting from sparse future joint/object constraints via a teacher-student DAgger distillation pipeline.
   - **MotionBricks** (*NVIDIA GEAR, SIGGRAPH 2026*): Multi-head discrete latent tokenizer + coarse-to-fine autoregressive root/pose generation achieving `2 ms` GPU latency and bridging game engines and robots — still trained on massive humanoid corpora (hundreds of hours).

#### The Honest Catch: The Domestic-Cat Motion Data Wall

Why shouldn't we build Phase 1–2 locomotion directly on MANN, LMM, or ProtoMotions? **Not because of runtime cost — because of training data scarcity for *Felis catus*.**

- Humanoid animation benefits from hundreds of hours of optical mocap (AMASS, HumanML3D, LaFAN1).
- Public quadruped datasets are **overwhelmingly canine** — *Zhang et al. (2018)* (~30 min dog optical mocap), *RGBD-Dog* (*Kearney et al., 2020*), *DogMo* (2025, 220 min multi-view RGB-D dogs), and *QuadFM* (2026, dog mocap + robot teleoperation) — plus wild sprinting cheetahs (*AcinoSet*, *Joska et al., 2021*) or static/2D-fitted *Animal3D* (*Xu et al., 2023*).
- **Real domestic cats are notoriously impossible in optical mocap domes:** they are tiny (high marker occlusion), hyper-flexible (skin slides centimeters over the skeleton, invalidating rigid marker clusters), and refuse verbal cues.
- **Retargeting dog mocap onto a cat immediately triggers the uncanny valley:** dogs have stiffer lumbar spines, heavier vertical bounce at a trot, minimal floating-scapula glide, and completely lack feline loafing, kneading, face-wash grooming, stalking slink, and agile perch leaps.
- Furthermore, physics-based RL controllers (AMP/ASE/MaskedMimic) require shipping and tuning a continuous articulated physics solver (`60–240 Hz`), which wastes battery on a cozy desktop companion whose primary charm is *delicate, slow, close-up resting, grooming, and petting* rather than parkour ragdoll impacts.

**Engineering Conclusion:** Ship Phases 1–2 on **high-craft authored/video-extracted feline clips + procedural biomechanical IK & springs** (`01`, Section 3 below). Keep the architecture cleanly pluggable so a tiny **2–8 MB FP16 kinematic neural locomotion refiner** (MANN or LMM Decompressor) can drop into Layer 3 in Phase 3 once we curate 15–30 minutes of verified domestic-cat locomotion data.

### 1.4 Zero-Python Rust Neural Inference Options (Verified Late-2026)

If Phase 3 introduces a tiny neural locomotion or vocal-envelope model, **offline training** happens in Python/PyTorch and exports frozen weights (`.onnx` or `.safetensors`), while the **shipped Windows `.exe` contains strictly zero Python**.

| Rust Inference Option (Late-2026) | Implementation | Added Windows Binary Size | CPU Latency (`[512, 512]` MLP, Batch=1) | Pros & Cons for a Lightweight Desktop Cat |
|---|---|---|---|---|
| **Custom Pure-Rust SIMD GEMV** (`std::arch` AVX2/FMA or `wide`) | ~120–200 LoC pure Rust + raw FP16/FP32 weight blob | **`< 20 KB`** | **`~0.08–0.20 ms`** | **Best for pure MLPs (MANN / LMM).** Zero external DLLs, 100% deterministic, zero allocations, weights stay L3-cache-resident (`2–8 MB`). |
| **`rten`** (pure-Rust ONNX runtime) | Pure Rust (AVX2/AVX-512/NEON SIMD, CPU-only) | `~1.5–3 MB` | `~0.15–0.35 ms` | Clean ONNX loader without C++ dependencies; narrower op coverage than `ort` (more than enough for MLPs/Conv1D). |
| **`tract`** (`tract-onnx`, Sonos) | Pure Rust (production edge wake-word engine) | `~2.5–4.5 MB` | `~0.20–0.45 ms` | Battle-tested on embedded devices; zero C++ DLLs; supports ONNX/NNEF/TFLite. |
| **`burn` (`0.22.x`) + `burn-onnx`** | Compiles ONNX → native Rust code (`NdArray`/`Flex`/`wgpu`) | `~2–5 MB` | `~0.15–0.40 ms` | Strong static typing & kernel fusion; fast-moving pre-1.0 API. |
| **`ort` (`2.0.0-rc.15`)** | Safe Rust bindings to Microsoft ONNX Runtime (`onnxruntime.dll`) | **`+15–20 MB`** DLL | `~0.15–0.30 ms` | Widest op & DirectML GPU reach, but shipping a 15 MB C++ DLL for a 4 MB MLP bloats our lightweight Windows installer unnecessarily. |

**First-Principles Bandwidth Verification:** A 1.0M-parameter MLP stored in FP16 occupies `2.0 MB` — fitting entirely inside the L3 cache (`8–32 MB`) of every modern Windows laptop CPU. At conservative L3 read bandwidth (`100 GB/s`), streaming weights takes `~20 µs`; executing `2.0M` FLOPs on a single AVX2+FMA core (`~48 GFLOP/s` at 3 GHz) takes `~42 µs`. Even with activation math and memory layout overhead, single-threaded inference finishes comfortably in **`0.08–0.25 ms/frame`** — under 1.5% of a 16.67 ms 60 FPS frame budget.

---

## 2. Complete Mathematical Specification of `cat-core` (Pure Rust Mind)

`cat-core` is a deterministic, zero-GPU, zero-I/O simulation crate stepped at a fixed **10 Hz** logical tick (`dt = 0.1 s`) during live play and **5-minute (`300 s`) macro-ticks** during offline catch-up. All internal homeostatic drives are normalized to $[0, 1]$ (where `0.0 = fully satisfied`, `1.0 = peak urgency`), derived from physically grounded physiological units so feeding, hydration, and sleep durations remain biologically authentic across weeks of continuous play.

### 2.1 Coupled Homeostatic Physiology ODEs (4.2 kg Adult Indoor *Felis catus*)

#### A. Caloric Hunger $H(t)$ with Digestive Absorption Lag

Using the veterinary Resting Energy Requirement $\text{RER} = 70 \cdot m_{\text{kg}}^{0.75} \approx 205\text{ kcal/day}$ for a $4.2\text{ kg}$ cat and indoor Maintenance Energy Requirement $\text{MER} \approx 1.1 \times \text{RER} \approx 225\text{ kcal/day}$ (basal average $r_{\text{kcal}} = 225 / 86400 \approx 0.002604\text{ kcal/s}$):

Let $D_{\text{kcal}}(t) \in [0, 260]$ be caloric deficit (kcal) and $G_{\text{gut}}(t) \ge 0$ be ingested calories currently absorbing in the stomach ($\tau_{\text{dig}} = 600\text{ s}$ so satiety builds organically over ~10–15 minutes rather than snapping instantaneously):

$$\frac{dG_{\text{gut}}}{dt} = \dot{E}_{\text{eat}}(t) - \frac{G_{\text{gut}}}{\tau_{\text{dig}}}$$

$$\frac{dD_{\text{kcal}}}{dt} = r_{\text{kcal}} \cdot m_{\text{act}}(a) - \frac{G_{\text{gut}}}{\tau_{\text{dig}}}, \qquad H(t) = \operatorname{clamp}\!\left(\frac{D_{\text{kcal}}(t)}{D_{\text{ref}}},\, 0,\, 1\right)$$

where $D_{\text{ref}} = 160\text{ kcal}$ (reaching $H \approx 0.72$ after ~12–13 hours without food), and metabolic activity multiplier $m_{\text{act}}(a) \in \{0.80\text{ sleep},\, 1.00\text{ idle/groom},\, 1.45\text{ patrol},\, 2.60\text{ play/zoomies}\}$. On an exact discrete step $\Delta t$, integrate $G_{\text{gut}}$ analytically via $e^{-\Delta t/\tau_{\text{dig}}}$ so 0.1 s ticks and 300 s macro-ticks remain numerically invariant!

#### B. Diet-Moisture-Coupled Thirst $W(t)$

An adult $4.2\text{ kg}$ cat requires $\approx 200\text{ mL/day}$ total water ($r_{\text{H2O}} = 200 / 86400 \approx 0.002315\text{ mL/s}$). Because desert-evolved felines obtain most water from prey, **food moisture directly couples to hydration**:

- **Wet Food** (`~80 kcal / 100 g`, `78%` moisture): delivers $\mu_{\text{wet}} = 0.975\text{ mL/kcal}$. Eating `200 kcal/day` of wet food supplies `~195 mL` of water automatically.
- **Dry Kibble** (`~380 kcal / 100 g`, `9%` moisture): delivers $\mu_{\text{dry}} = 0.024\text{ mL/kcal}$. Eating `200 kcal/day` of kibble supplies only `~4.8 mL`, leaving ~95% of hydration dependent on bowl/fountain drinking.
- **Lickable Puree Treat** (`~85%` moisture): delivers $\mu_{\text{puree}} \approx 1.6\text{ mL/kcal}$ plus a trust boost.

During drinking, feline inertia-column J-scoop lapping (*Reis et al., Science 2010*) ingests $\dot{V}_{\text{lap}} \approx 3.7\text{ laps/s} \times 0.10\text{ mL/lap} = 0.37\text{ mL/s}$:

$$\frac{dD_{\text{H2O}}}{dt} = r_{\text{H2O}} \cdot m_{\text{evap}}(a) - \eta_{\text{abs}} \cdot \mu_{\text{food}} \cdot \frac{G_{\text{gut}}}{\tau_{\text{dig}}} - \dot{V}_{\text{lap}}(t), \qquad W(t) = \operatorname{clamp}\!\left(\frac{D_{\text{H2O}}(t)}{180\text{ mL}},\, 0,\, 1\right)$$

with $\eta_{\text{abs}} = 0.85$ (accounting for metabolic/digestive efficiency). Critically, the **Drinking Utility Affordance** applies authentic feline instincts:
- **Water-away-from-food/litter bonus:** $A_{\text{sep}} = 1.00$ if water source distance $> 1.2\text{ m}$ from food & litter, dropping smoothly to $0.55$ if placed adjacent (`< 0.4 m`).
- **Running water bonus:** $A_{\text{flow}} = 1.25$ for a gentle fountain versus $1.00$ for a still bowl (amplified to `1.45` for cats with the `FountainSnob` quirk).

#### C. Two-Process Borbély Sleep Model $S(t)$ & Crepuscular Rhythm $C(\theta)$

Classic sleep chronobiology (*Borbély 1982; Daan, Beersma & Borbély 1984*) models mammalian sleep via saturating exponential **Process S** ($S \in [0, 1]$) interacting with circadian **Process C**. Unlike monophasic humans ($\tau_i \approx 18.2\text{ h},\, \tau_d \approx 4.2\text{ h}$), cats are **polyphasic crepuscular sleepers** accumulating **12–16 hours/day** across ~45–90 minute sleep bouts (*Franken et al. 1991* confirmed Process S rises during both wake and REM, discharging exclusively during NREM slow-wave sleep):

$$S(t + \Delta t) = \begin{cases} U_A - \big(U_A - S(t)\big)\, e^{-\Delta t / \tau_i}, & \text{if Awake or Deep REM} \\ L_A + \big(S(t) - L_A\big)\, e^{-\Delta t / \tau_d}, & \text{if Light NREM (SWS)} \end{cases}$$

**Calibrated Feline Constants:** $U_A = 1.00$, $L_A = 0.05$, $\tau_i = 2.2\text{ h}\;(7920\text{ s})$, $\tau_d = 3.0\text{ h}\;(10800\text{ s})$, mean sleep-onset threshold $\bar{H}_u = 0.58$, mean wake threshold $\bar{H}_l = 0.40$. Analytical verification of steady-state natural bout lengths without circadian forcing:

$$T_{\text{wake}} = \tau_i \ln\!\left(\frac{U_A - \bar{H}_l}{U_A - \bar{H}_u}\right) = 2.2 \ln\!\left(\frac{0.60}{0.42}\right) \approx 0.78\text{ h (47 min)}, \qquad T_{\text{sleep}} = \tau_d \ln\!\left(\frac{\bar{H}_u - L_A}{\bar{H}_l - L_A}\right) = 3.0 \ln\!\left(\frac{0.53}{0.35}\right) \approx 1.24\text{ h (75 min)}$$

This yields a baseline sleep fraction of $\frac{1.24}{0.78 + 1.24} = 61.4\% \approx \mathbf{14.7\text{ hours/day}}$ before personality/circadian modulation!

**Crepuscular Bimodal Modulator $C(\theta)$:** Let $\theta = 2\pi \cdot h_{\text{circ}} / 24$ be local circadian phase in radians. A second harmonic centered at dawn (`06:30`) and dusk (`18:30`) plus a dusk-biasing fundamental and player-habit pull creates authentic crepuscular wakefulness:

$$C(\theta) = \underbrace{0.55 \cos\!\big(2(\theta - \phi_{\text{crep}})\big)}_{\text{Dawn (06:30) + Dusk (18:30) peaks}} + \underbrace{0.20 \cos(\theta - \phi_{\text{dusk}})}_{\text{Stronger evening, deeper 02:00 sleep}} + \underbrace{0.25\,\tilde{p}_{\text{habit}}(\theta)}_{\text{Entrained to player routine}}$$

where $\phi_{\text{crep}} = \frac{2\pi \cdot 6.5}{24}$, $\phi_{\text{dusk}} = \frac{2\pi \cdot 19.5}{24}$, and $\tilde{p}_{\text{habit}}(\theta) \in [-1, 1]$ is the zero-mean normalized player activity/feeding density (Section 2.3). Dynamic thresholds shift as:

$$H_u(\theta) = \bar{H}_u + 0.14\, C(\theta), \qquad H_l(\theta) = \bar{H}_l + 0.12\, C(\theta)$$

During dawn/dusk peaks ($C > 0$), thresholds rise — extending active hunting/play windows; during midday (`13:00–16:00`) and deep night (`01:00–04:30`) ($C < 0$), thresholds drop — producing long afternoon sunbeam naps and quiet overnight rest.

**Ultradian NREM ↔ REM Sub-Oscillator:** Inside any active `Sleep` bout, an internal timer tracks stage transitions:
- Enters **`LightNREM`** (alert ears still respond to ambient sounds; slow regular breathing `18–24 BPM`).
- After $T_{\text{NREM}} \sim \mathcal{U}(18, 28)\text{ min}$ (requires room safety/comfort $> 0.45$ and `trust > 0.25` for deep relaxation), transitions to **`DeepREM`** for $T_{\text{REM}} \sim \mathcal{U}(5, 7.5)\text{ min}$ (ear radar suppressed, irregular breathing, whisker/paw/eyelid twitch bursts, $S(t)$ drainage pauses), then returns to `LightNREM` until $S(t) \le H_l(\theta)$ or a Tier-1 stimulus wakes her.

#### D. Predatory Energy, Social Need, Grooming & Fast Petting Stimulation Load

| Drive | Continuous Update Equation | Typical Timescale & Coupling |
|---|---|---|
| **Predatory Energy $P(t)$** | $\frac{dP}{dt} = \big(k_{p0} + k_{p1}\max(0, C(\theta))\big)(1 - P) - k_{\text{play}} u_{\text{play}} - k_{\text{zoom}} u_{\text{zoom}} + \Delta P_{\text{litter}}$ | Builds fastest at dawn/dusk (`+0.08–0.14/h`); `+0.22` impulse right after tidy-tray visit; discharges sharply during wand play or 2–5 min FRAP zoomies. |
| **Social Need $O(t)$** | $\frac{dO}{dt} = k_{o} \cdot (0.4 + 0.9\,\text{agreeableness}) \cdot \text{trust} \cdot (1 - O) - k_{\text{soc}} u_{\text{contact}}$ | Scales with earned `trust` (Day 1 cats rarely solicit; Week 4 cats actively seek greetings & lap proximity). |
| **Grooming Need $G_{\text{rm}}(t)$** | $\frac{dG_{\text{rm}}}{dt} = k_{g}(1 - G_{\text{rm}}) - k_{\text{lick}} u_{\text{groom}} + \Delta G_{\text{meal}} + \Delta G_{\text{stress}}$ | Ambient drift targets 15–25% of waking time; `+0.35` impulse after eating; `+0.45` displacement-grooming impulse after a startle or petting disengage. |
| **Petting Stimulation Load $L_{\text{stim}}(t)$** | $\frac{dL_{\text{stim}}}{dt} = -\frac{\ln 2}{\tau_{\text{stim}}}\, L_{\text{stim}} + \gamma_{\text{zone}}(z) \cdot \psi(v_{\text{stroke}}) \cdot u_{\text{touch}}$ | **Fast-decaying sensory saturation:** half-life $\tau_{\text{stim}} \in [45\text{ s}, 90\text{ s}]$. Zone gain $\gamma_{\text{zone}}$ (per *Ellis et al., 2015*): Chin/Cheeks `0.35`, Forehead `0.45`, Back `0.85`, Tail Base `1.10`, Paws `2.40`, Belly `3.20 · (1.2 - trust)`. Fast rough strokes amplify $\psi(v) = 1 + 1.8\max(0, v - 0.35\text{ m/s})^2$. |

**Overstimulation Cascade Driven Purely by $L_{\text{stim}}$:**
- `[0.00, 0.55)`: Lean into hand, purr active, soft half-closed eyes, occasional slow blink.
- `[0.55, 0.72)`: **Warning 1** — Purr amplitude drops 70%, ears rotate outward `15–25°`, tail tip begins slow twitch.
- `[0.72, 0.88)`: **Warning 2** — Purr stops, `back_skin_ripple` fires along dorsal fur, ears hit `"airplane"` (`45°`), tail thumps rapidly (`1.8–2.5 Hz`), gaze snaps to hand.
- `>= 0.88`: **Gentle Disengage** — Soft clawless `gentle_paw_push` (zero blood/rage!), hops `~1.5 m` away, triggers `+0.45` `grooming_need` (classic feline displacement reset), and grants `+trust` if player *paused* during Warning 1–2 instead of pushing to `0.88`.

### 2.2 Affective Circumplex & Feline Five Personality Modifiers

Rather than hardcoding discrete "mood enums" that pop unnaturally, continuous **Circumplex Affect** (*Russell, 1980*) derives smoothly from drives, bond, and live events via critically-damped tracking ($\tau_{\text{aff}} \approx 4\text{–}12\text{ s}$):

- **Valence $V \in [-1, +1]$** (irritated/cautious $\leftrightarrow$ neutral $\leftrightarrow$ blissful):
  $$V^* = \tanh\!\Big(0.65\,\text{warmth}_{\text{comfort}} + 0.70\,u_{\text{good\_pet}} + 0.45\,\text{trust} - 0.85\max(0, H - 0.65) - 1.20\max(0, L_{\text{stim}} - 0.55) - 1.50\,\text{startle}\Big)$$
- **Arousal $A \in [0, 1]$** (deep sleep $\leftrightarrow$ calm alert $\leftrightarrow$ hunting/zoomies/startle):
  $$A^* = \operatorname{clamp}\!\Big(0.15 + 0.45\,P + 0.35\,C_+(\theta) + 0.55\,\text{stimulus\_salience} + 0.80\,\text{startle} - 0.65\,S_{\text{sleep\_mask}},\, 0,\, 1\Big)$$

Continuous $(V, A)$ directly modulates expressive visual/audio parameters: e.g., baseline pupil aperture adds $+0.35\,A$ on top of ambient-lux constriction; ear flatten scales with $\max(0, -V)$; purr gain requires $V > 0.20$ and $A < 0.55$; breathing BPM maps linearly across `16–44 BPM` with $A$.

**Feline Five Personality Mapping (*Litchfield et al., 2017*, $n = 2{,}802$ cats):** Each cat initializes five persistent floats $\in [0, 1]$ (plus 2–3 discrete quirks like `SunbeamChaser`, `FountainSnob`, `BoxObsessive`, `BirdChatterer`, `ChattyGreeter`) that algebraically scale simulation equations rather than adding branching `if` spaghetti:

| Feline Five Trait | Mathematical Modifiers in `cat-core` | Observable Behavioral Signature |
|---|---|---|
| **`neuroticism`** ($N$) | Startle sensitivity $\times (0.6 + 1.0 N)$; retreat radius $+0.6 N\text{ m}$; high-perch safety weight $+0.30 N$; trust gain rate $\times (1.2 - 0.5 N)$ | Shy cats hug high perches and startle at fast cursor sweeps; bold cats stroll into the open room on Day 2. |
| **`extraversion`** ($E$) | Predatory energy build $\times (0.7 + 0.7 E)$; `WindowWatch` & `Patrol` weights $+0.25 E$; sleep upper threshold $+0.05 E$ | Curious, playful explorers vs. serene loafing couch-potatoes. |
| **`dominance`** ($D$) | `BegAtBowl` vocal insistence $\times (0.6 + 0.9 D)$; `WaitLead` anticipation strength $+0.25 D$; elevated perch preference $+0.20 D$ | Bossy mealtime chirrup-demands and throne-claiming vs. polite quiet waiting. |
| **`impulsiveness`** ($I$) | Softmax temperature $\tau = 0.05 + 0.14 I$; FRAP zoomie trigger threshold $-0.15 I$; hysteresis inertia $\times (1.15 - 0.4 I)$ | Spontaneous dusk parkour pivots and playful whims vs. steady, Zen predictability. |
| **`agreeableness`** ($G$) | Petting stimulation gain $\gamma_{\text{zone}} \times (1.35 - 0.65 G)$; social need rate $\times (0.5 + 0.9 G)$; slow-blink reciprocity probability $+0.30 G$ | Snuggly chin-leaners with long petting stamina vs. selective, independent dignity. |

### 2.3 Online Routine Learning: Circular Time KDE with Exponential Forgetting

Real indoor cats anticipate their owner's actual schedule within ~2 weeks (*Kowalski & Tobler; feline food-anticipatory activity*). Computing a naive arithmetic average of feeding or Windows-login timestamps fails catastrophically across midnight (averaging `23:30` and `00:30` produces `12:00` noon!) and collapses bimodal schedules (e.g., `08:00` breakfast + `19:00` dinner averages to `13:30`!).

`cat-core` solves both cleanly using a **48-bin Circular Exponential-Decay Kernel Density Estimator** over the circle $S^1$ (`30 min` per bin = `192 bytes` per histogram in `.cat` save; we maintain two: `meal_routine` and `player_presence_routine`):

1. **Exponential Forgetting on Elapsed Time:** Before depositing a new observation at local time angle $\theta_e = 2\pi\, t_{\text{local}} / 86400$ after $\Delta t_{\text{days}}$ since the last update, decay all 48 bins with memory time constant $\tau_{\text{mem}} = 14.0\text{ days}$:
   $$h_k \leftarrow h_k \cdot e^{-\Delta t_{\text{days}} / \tau_{\text{mem}}}, \qquad k \in \{0, \dots, 47\}$$
2. **Von Mises Kernel Deposition:** Add a smooth circular Gaussian (von Mises) kernel centered at $\theta_e$ with concentration $\kappa = 18.0$ (effective angular standard deviation $\sigma \approx 1/\sqrt{\kappa} \approx 0.236\text{ rad} \approx 54\text{ min}$):
   $$h_k \leftarrow h_k + \exp\!\Big(\kappa \big(\cos(\theta_k - \theta_e) - 1\big)\Big), \qquad \theta_k = \frac{2\pi (k + 0.5)}{48}$$
3. **Anticipatory Lead Query:** Normalize $p(\theta)$ by linearly interpolating adjacent bins and dividing by $\sum_k h_k + \epsilon_{\text{prior}}$ (where $\epsilon_{\text{prior}} = 4.0$ ensures Day 1–3 cats don't overfit a single random meal!). Query **25 minutes ahead** ($\Delta\theta_{\text{lead}} = 2\pi \cdot \frac{25}{1440}$):
   $$A_{\text{meal}}(\theta) = \operatorname{clamp}\!\Big(48 \cdot p_{\text{meal}}(\theta + \Delta\theta_{\text{lead}}) - 1.0,\; 0,\; 1\Big)$$

**Result:** After ~7–14 days of feeding around `08:00` and `19:00` (or `00:15` for a night-owl gamer!), $A_{\text{meal}}(\theta)$ peaks cleanly at `07:35` and `18:35` (or `23:50`), pulling the cat toward the bowl and gently entraining $C(\theta)$ — automatically adapting within two weeks if the player changes jobs or work hours, with **zero heap allocation** and **$O(48)$ math**.

### 2.4 Anti-Robotic Decision Engine: IAUS Utility AI + 3-Tier Interrupts + Ritual HFSM

Following *Dave Mark (Behavioral Mathematics for Game AI, 2009)*, *Mark & Lewis (GDC 2015, Infinite Axis Utility System)*, and *Richard Evans (The Sims 3 Boltzmann selection)*, every candidate **Intention** $a \in \mathcal{A}$ (`Sleep`, `SunbeamNap`, `Eat`, `Drink`, `Groom`, `Patrol`, `WindowWatch`, `PlayStalk`, `Zoomies`, `SeekPlayer`, `BegAtBowl`, `ScratchPost`, `Retreat`) combines $n_a$ normalized considerations $u_i = f_i(x_i) \in [0, 1]$ using the **IAUS Modification Factor** $m_a = 1 - \frac{1}{n_a}$ so multi-axis intentions are not unfairly penalized relative to 2-axis intentions while preserving hard zero vetoes:

$$U_{\text{raw}}(a) = \prod_{i=1}^{n_a} u_i, \qquad U_{\text{comp}}(a) = U_{\text{raw}}(a) + \big(1 - U_{\text{raw}}(a)\big) \cdot \left(1 - \frac{1}{n_a}\right) \cdot U_{\text{raw}}(a)$$

Standard parameterized response curves $f_i(x)$:
- **Logistic urgency** (hunger, thirst, sleep onset): $f_{\text{sig}}(x; k, x_0) = \frac{1}{1 + e^{-k(x - x_0)}}$
- **Polynomial ramp** (grooming, predatory buildup): $f_{\text{pow}}(x; p) = \operatorname{clamp}(x, 0, 1)^p$
- **Bell comfort curve** (thermal sunbeam sweet spot ~32°C): $f_{\text{bell}}(x; \mu, \sigma) = \exp\!\left(-\frac{(x-\mu)^2}{2\sigma^2}\right)$

| Intention | Primary Considerations ($u_1 \times u_2 \times \dots$) | Key Veto / Personality Coupling |
|---|---|---|
| `SunbeamNap` | $f_{\text{sig}}(S; 10, H_u(\theta)-0.08) \times f_{\text{bell}}(T_{\text{anchor}}; 32^\circ\text{C}, 6^\circ) \times W_{\text{sun}}$ | Vetoed if `sunbeam_area < 0.08 m²`; boosted `+0.18` by `SunbeamChaser` quirk. |
| `Eat` | $f_{\text{sig}}(H; 10, 0.45) \times \text{bowl\_has\_food} \times (0.3 + 0.7\,\text{freshness}) \times A_{\text{whisker\_bowl}}$ | Vetoed if bowl empty; wet food freshness $< 0.25$ strongly suppresses eating. |
| `Drink` | $f_{\text{sig}}(W; 11, 0.42) \times \text{water\_avail} \times A_{\text{sep}} \times A_{\text{flow}}$ | Low-thirst desert curve; rises sharply on dry kibble diets (`Section 2.1.B`). |
| `BegAtBowl` | $f_{\text{sig}}(H; 8, 0.52) \times (0.35 + 0.65\,A_{\text{meal}}(\theta)) \times \text{player\_present}$ | Scaled by `dominance` + learned `meal_routine` anticipation lead. |
| `Zoomies` | $f_{\text{pow}}(P; 2.2) \times (0.4 + 0.6\,C_+(\theta)) \times (1 - f_{\text{sig}}(S; 12, 0.70))$ | Trigger threshold lowered by `impulsiveness`; boosted after tidy-tray visit. |
| `SeekPlayer` | $f_{\text{pow}}(O; 1.4) \times \text{trust} \times (1 - L_{\text{stim}}) \times \text{player\_present}$ | Vetoed while `L_stim > 0.72` or during post-disengage cooldown. |

#### Four Anti-Robotic Safeguards

1. **Decaying Hysteresis & Minimum Dwell Time:** To prevent robotic A↔B flip-flopping when two drives cross near `0.62`, the active intention $a_{\text{cur}}$ receives a decaying inertia bonus $B_{\text{inert}}(t_{\text{dwell}}) = 0.22\, e^{-t_{\text{dwell}} / 45\text{ s}} + 0.06$, plus a hard non-interruptible minimum dwell (`8–20 s` depending on ritual phase, bypassed only by Tier-0 reflexes).
2. **Top-K Softmax (Boltzmann) Selection:** Instead of deterministic `argmax` (which makes every cat mechanically identical), keep the top $K = 3$ intentions within $\Delta U \le 0.18$ of the leader and sample probabilistically with personality-scaled temperature $\tau = 0.05 + 0.14 \cdot \text{impulsiveness}$:
   $$P(a_j) = \frac{\exp(U(a_j) / \tau)}{\sum_{m=1}^{K} \exp(U(a_m) / \tau)}$$
3. **Three-Tier Interrupt Hierarchy:**
   - **Tier 0 — Sub-50 ms Reflexes:** Fast pointer lunge (`v > 2.2 m/s` toward face when `trust < 0.7`) or loud room cue → immediate ear-pin, pupil spike, brief flinch/hop-back (`Retreat` or alert crouch), overriding all normal dwell locks.
   - **Tier 1 — Sensory Orientation & Gated Wake:** Food pour sound, slow-blink signal from player, moving wand toy, or window bird → immediate **parallel** ear swivel + eye saccade; whether it interrupts the current state depends smoothly on depth (during `LightNREM` with $H > 0.55$, food pour triggers wake-stretch; during `DeepREM` with $H < 0.35$, only an ear twitches!).
   - **Tier 2 — Multi-Phase Ritual HFSM:** Winning utility intentions expand into grounded multi-step animal rituals rather than single looped clips:
     - **`Eat`:** `NavigateToBowl → SniffInspect (1.5–3 s: checks freshness & temperature) → CrouchEat (discrete chew/lick bouts) → LipLick → [Optional 25% PawBury] → Trigger PostMealGroom`
     - **`Drink`:** `NavigateToWater → [Optional 35% PawTapSurface] → CrouchLap (3.5–4 Hz J-scoop bursts) → ChinShake → LipLick`
     - **`Sleep`:** `SelectWarmSafeAnchor (sunbeam/perch) → [Circle/Knead 3–6 s if soft] → PostureSelect (thermal × trust: Loaf / Curl / SideSprawl / BellyUp) → LightNREM ↔ DeepREM → WakeStretchBow`
     - **`Petting`:** `LeanIntoZone + Purr → Warn1 → Warn2 → GentlePawPush + Hop1.5m + DisplacementGroom`
4. **Parallel Micro-Behavior Oscillators (Always Active):** Independent stochastic generators run *underneath* every posture so the cat never freezes like a mannequin:
   - **Blinks & Slow Blinks:** Normal blink Poisson rate $\lambda_{\text{blink}} = 0.12\text{ s}^{-1}$ (suppressed during hard prey-lock stalk); when gazing at player with `trust > 0.35` and `V > 0.25`, triggers an authentic **1.6 s slow blink** (*Humphrey et al., Scientific Reports 2020*), with elevated probability immediately after the player sends a slow-blink cue.
   - **Ambient Ear Radar:** Independent L/R micro-swivels (`±12°` Poisson impulses every `2.5–7 s`) even during `LightNREM`.
   - **Eye Micro-Saccades & Gaze Drift:** Subtle `1–3°` fixation shifts every `0.8–2.5 s` so eyes look focused and alive rather than taxidermy-glazed.
   - **REM Dream Twitch Generator:** Clustered Poisson bursts (`3–6 Hz` mini-twitches for `0.6–1.5 s` every `12–30 s` during `DeepREM`) modulating whiskers, ears, eyelids, and paw tips.

---

## 3. Biomechanical Motion, Procedural Animation & Tactile Interaction Math

Even a flawless AI mind fails the uncanny-valley test within three seconds if the cat slides across hardwood, bends like a small dog, or explodes into jitter at 15 FPS idle mode. This section specifies the exact analytical motion stack runnable in pure Rust (`cat-pose`) or mirrored cleanly via engine skeleton modifiers.

### 3.1 3-Bone Digitigrade Feline Leg IK & Anti-Skating Foot-Locking

**Why Standard 2-Bone Human IK Breaks Cat Anatomy:** Humans are *plantigrade* (heel on ground; two articulated segments above the ankle: femur + tibia). Domestic cats are **digitigrade** (walking on toes/phalanges with an elevated heel). Each hindlimb forms a **3-bone Z-fold chain** above the paw pad:

1. **Femur** ($L_1$, Hip $P_0 \to$ Stifle/Knee $P_1$, angling *forward-down*)
2. **Tibia/Fibula** ($L_2$, Stifle $P_1 \to$ Hock/Tarsus $P_2$, angling *backward-down* — the "backward joint" is the ankle, not the knee!)
3. **Metatarsus** ($L_3$, Hock $P_2 \to$ Metatarsophalangeal paw joint $P_3$, angling *forward-down* roughly parallel to the femur in neutral stance)

*(Forelimbs follow an analogous 3-segment functional chain beneath the floating scapula: Humerus $L_1 \to$ backward-pointing Elbow $P_1 \to$ Radius/Ulna $L_2 \to$ Carpus/Wrist $P_2 \to$ Metacarpus $L_3 \to$ Paw $P_3$.)* Applying a 2-bone human solver directly from hip to paw collapses the hock, causes hyperextension pops, and destroys the coiled-spring feline crouch and vertical leap posture.

#### Closed-Form Two-Stage Analytical 3-Bone Solver ($O(1)$, Zero Iteration)

Given hip world position $P_0$, target paw-joint position $P_3$, limb sagittal plane orthonormal basis $(\hat{u}, \hat{f}_{\perp})$ where $\hat{u} = \frac{P_3 - P_0}{\|P_3 - P_0\|}$ and $\hat{f}_{\perp}$ points along the limb's forward anatomical pole (projected orthogonal to $\hat{u}$), bone lengths $(L_1, L_2, L_3)$, and the animation clip's reference metatarsal angle $\theta_3^{\text{ref}}$:

1. **Soft Extension Clamping ($C^1$ Knee-Pop Prevention):** Let $d_{\text{raw}} = \|P_3 - P_0\|$, $L_{\text{tot}} = L_1 + L_2 + L_3$, $d_{\max} = 0.995\, L_{\text{tot}}$, and soft knee start $d_{\text{soft}} = 0.92\, L_{\text{tot}}$. For $d_{\text{raw}} > d_{\text{soft}}$, compress asymptotically so legs never snap rigidly straight:
   $$d = d_{\text{soft}} + (d_{\max} - d_{\text{soft}})\left(1 - \exp\!\left(-\frac{d_{\text{raw}} - d_{\text{soft}}}{d_{\max} - d_{\text{soft}}}\right)\right)$$
2. **Posture-Coupled Hock Placement ($P_2$):** Compute compression ratio $r = \operatorname{clamp}(d / L_{\text{tot}},\, 0.25,\, 1.0)$. Blend the animator's authored metatarsal pitch $\theta_3^{\text{ref}}$ with an anatomical compression fold (keeping femur and metatarsus near-parallel during crouches and landings):
   $$\theta_3 = \theta_3^{\text{ref}} + k_{\text{fold}}\,(1 - r)^{1.6}, \qquad P_2^{\text{cand}} = P_3 - L_3 \big(\cos\theta_3\,\hat{u} + s_{\text{hock}}\sin\theta_3\,\hat{f}_{\perp}\big)$$
   where $s_{\text{hock}} = +1$ for hindlimbs (placing the hock **posterior** to the hip–paw axis along $-\hat{f}_{\perp}$) and $s_{\text{hock}} = -1$ for forelimbs (placing the carpus/wrist slightly **anterior** along $+\hat{f}_{\perp}$).
3. **Analytical Reach Feasibility Correction:** Let $d_{02} = \|P_2^{\text{cand}} - P_0\|$. The upper pair $(L_1, L_2)$ can reach $P_2$ if and only if $d_{02} \in [|L_1 - L_2| + \epsilon,\; 0.998(L_1 + L_2)]$. If $d_{02}$ exceeds the upper reach bound (e.g., during a jump push-off or morning stretch), analytically rotate the metatarsus vector around $P_3$ toward $P_0$ to the exact circle-circle intersection of radius $R_{\text{up}} = 0.998(L_1 + L_2)$ centered at $P_0$ and radius $L_3$ centered at $P_3$:
   $$\cos\beta = \frac{d^2 + L_3^2 - R_{\text{up}}^2}{2\, d\, L_3}, \qquad P_2 = P_3 - L_3\big(\cos\beta\,\hat{u} + s_{\text{hock}}\sin\beta\,\hat{f}_{\perp}\big)$$
   This guarantees graceful unfolding into a full stretch with **zero iterative solver stalls and zero frame-to-frame popping**.
4. **Inner 2-Bone Law of Cosines ($P_1$ — Stifle/Elbow):** With guaranteed-feasible chord $c = \|P_2 - P_0\|$ and unit chord $\hat{w} = (P_2 - P_0)/c$:
   $$\cos\alpha_1 = \operatorname{clamp}\!\left(\frac{L_1^2 + c^2 - L_2^2}{2 L_1 c},\, -1,\, 1\right), \qquad P_1 = P_0 + L_1\big(\cos\alpha_1\,\hat{w} + s_{\text{pole}}\sin\alpha_1\,\hat{w}_{\perp}\big)$$
   where $s_{\text{pole}} = +1$ (forward stifle) for hindlimbs and $s_{\text{pole}} = -1$ (backward elbow) for forelimbs. Total cost for all 4 legs: `~160 FLOPs` (`< 1 µs/frame`).

**Anti-Skating Foot-Locking:** Each paw carries a contact probability $c_i \in [0, 1]$ (baked into clip metadata or derived from root-relative paw speed $< 0.04\text{ m/s}$ and height $< 1.5\text{ cm}$). Apply a **Schmitt-trigger hysteresis latch**: lock world contact coordinate $P_{\text{lock}, i}$ when $c_i > 0.75$, release when $c_i < 0.25$ or if hip-to-lock stretch exceeds $0.98\,L_{\text{tot}}$. On release, blend out the residual offset $P_{\text{lock}, i} - P_{\text{anim}, i}$ over a critically-damped `0.06 s` half-life so liftoff is seamless.

### 3.2 Flexible Spine & Floating Scapula Biomechanical Drivers

Domestic cats have **13 thoracic + 7 lumbar vertebrae** (vs. 12 + 5 in humans) connected by elastic intervertebral discs and muscular slings rather than rigid ligaments, plus **vestigial free-floating clavicles** unattached to the sternum (*Macpherson & Ye, 1998; Cat Vertebral Column Biomechanics*). Two lightweight procedural passes capture 80% of this unmistakable feline silhouette:

1. **Path-Curvature Spine Spline (5-Joint Thoracic/Lumbar Chain):**
   Maintain a compact ring buffer of the cat's recent root locomotion trail (`16` samples spaced every `4 cm`, covering `~0.64 m` ≈ full torso length). During locomotion (`speed > 0.03 m/s`), evaluate a uniform **Catmull-Rom spline** at arc-length offsets $s_j \in \{0,\; -0.25 L_{\text{torso}},\; -0.50 L_{\text{torso}},\; -0.75 L_{\text{torso}},\; -1.0 L_{\text{torso}}\}$ behind the shoulders. Compute local tangent yaw differences $\Delta\psi_j$ between consecutive spine segments, clamp per-vertebra yaw to anatomical limits (`±18°` lumbar, `±10°` thoracic), and add them cleanly atop the animation pose. When turning sharply around a chair leg, the pelvis and ribcage curve organically along the arc instead of pivoting like a rigid plank.
2. **Weight-Driven Floating Scapula Elevation:**
   During feline stance, the dorsal border of each scapula physically rises above the thoracic spinous ridge (T3–T5) as body weight transfers onto that forelimb (most iconic during the slow stalking slink!). Driven directly from forelimb contact state $c_{\text{FL/FR}} \in [0, 1]$, crouch factor $k_{\text{crouch}} \in [0, 1]$, and vertical paw compression $\delta_y$:
   $$\Delta y_{\text{scap}, i} = \operatorname{damp}_{\text{crit}}\!\Big(\big(0.014 + 0.022\, k_{\text{crouch}}\big) \cdot c_i \cdot \operatorname{clamp}(\delta_{y,i} / 0.04,\, 0.3,\, 1.3),\; h = 0.055\text{ s}\Big)$$
   Apply $\Delta y_{\text{scap}, i}$ (in meters, i.e., `1.4–3.6 cm` dorsal rise) plus a subtle `4–8°` medial roll to the left/right scapula bones. This single equation eliminates the "stiff toy robot shoulder" tell instantly.

### 3.3 Staged Gaze, Dual-Ear Tracking & Framerate-Invariant Analytical Springs

#### A. Staged Eye → Head → Spine Gaze Cascade
Real predators never rotate eyeballs, neck, and ribs in lockstep. Given world gaze target $T_{\text{gaze}}$:
1. **Eyes (Lead `50–80 ms`):** Saccade immediately toward $T_{\text{gaze}}$ with critically-damped half-life `h = 0.022 s`, clamped to `±28°` yaw / `±20°` pitch in skull space.
2. **Neck & Head:** Follows with `h = 0.13 s` (faster `0.06 s` on Tier-0/1 startle or fast toy), absorbing up to `75%` of total yaw (`±65°`) and pitch (`±40°`), plus subtle **curiosity head roll** ($\phi_{\text{roll}} \in [-14^\circ, +14^\circ]$ when inspecting a novel sound/cursor at high curiosity).
3. **Upper Thoracic Spine:** Absorbs remaining `25%` (`±20°` yaw) with `h = 0.25 s`, suppressed during curled sleep so a drowsy cat only cracks an eye or tilts her head slightly.
4. **Independent Dual-Ear Pinna Tracking:** Left and right ears independently track high-salience azimuths (cursor/sound/window bird) within `[-70°, +110°]` yaw via `h = 0.045 s` springs, blended multiplicatively with emotional `ear_flatten` (`0 = alert upright`, `0.5 = airplane sideways`, `1.0 = defensive pinned flat`).

#### B. Exact Analytical Critically-Damped Springs (60 / 30 / 15 FPS Unconditionally Stable)
Our Windows Adaptive Frame Governor drops idle sleeping frames to **15–20 FPS** (`dt = 66.7 ms`) to achieve `< 5%` GPU usage (`04`). Naive semi-implicit Euler springs (`v += dt * (k*(g-x) - d*v)`) **explode or ring** at `dt = 66.7 ms` for stiff tail/ear constants!

Instead, every secondary chain (9-bone tail `tail_01..09`, whiskers, neck, ears, breathing ribcage, fur deflection) uses the **exact closed-form solution** to the critically-damped harmonic oscillator $\ddot{x} + 2y\dot{x} + y^2(x - g) = 0$ (*Daniel Holden, "Spring-It-On", 2021*), parameterized intuitively by **half-life** $h$ (seconds until error halves; exact critical root satisfies $(1 + yh)e^{-yh} = \frac{1}{2} \implies y = \frac{1.678347}{h + \epsilon}$, or Holden's fast convention $y = \frac{2\ln 2}{h + \epsilon}$):

$$j_0 = x_t - g, \qquad j_1 = v_t + y\, j_0, \qquad e = e^{-y\,\Delta t}$$

$$x_{t+\Delta t} = e\,\big(j_0 + j_1\,\Delta t\big) + g, \qquad v_{t+\Delta t} = e\,\big(v_t - y\, j_1\,\Delta t\big)$$

**Unconditional Stability Proof:** For any $\Delta t > 0$ and $y > 0$, $e^{-y\Delta t} \in (0, 1)$ strictly bounds both position and velocity; stepping once with $\Delta t = 66.7\text{ ms}$ (15 FPS) produces the **exact identical mathematical state** (to IEEE-754 rounding) as stepping four times with $\Delta t = 16.67\text{ ms}$ (60 FPS) when $g$ is stationary!

**Quaternion `SO(3)` Extension (Tail Chain, Ears, Neck):** For unit quaternion orientation $q_t$ tracking target $q_g$ with angular velocity $\omega_t \in \mathbb{R}^3$:
1. Enforce shortest-arc hemisphere: if $\operatorname{dot}(q_t, q_g) < 0$, negate $q_g$.
2. Map rotational error to the Lie algebra $\mathfrak{so}(3)$: $\Delta\theta = 2 \log(q_t \cdot q_g^{-1}) \in \mathbb{R}^3$.
3. Apply the scalar critically-damped spring above to each component of $(\Delta\theta, \omega_t)$ toward target `0`.
4. Project back onto $S^3$: $q_{t+\Delta t} = \exp\!\big(\tfrac{1}{2}\Delta\theta_{t+\Delta t}\big) \cdot q_g$.

**Expressive Tail Procedural Layer:** The 9-bone tail (`tail_01..09`) combines the base emotional pose (`elevation`, `tip_curl` for greeting `"?"` hook) with a traveling sinusoidal wave $\theta_{\text{sway}, i}(t) = A_{\text{sway}} \cdot (i/8)^{1.4} \sin(2\pi f_{\text{sway}} t - 0.45\, i)$ ($i \in \{0,\dots,8\}$) fed as the goal into the `SO(3)` critically-damped spring chain (with progressive half-lives from `h = 0.08 s` at tail base to `h = 0.19 s` at tip for authentic whipping inertia), plus a high-frequency `12–16 Hz` micro-quiver when thrilled at mealtime!

### 3.4 Fast Tactile Petting Physics & Bone-Local Fur Deflection

Raycasting a deforming 18k-triangle skinned mesh on the CPU every frame wastes `2–6 ms` and triggers unnecessary allocations. Instead, bind **12 analytical capsules** directly to skeleton joints in `cat-core` / engine rig:

| Capsule Group | Parent Bone | Petting Zone Enum | Default Sensitivity $\gamma_{\text{zone}}$ | Special Interactive Behavior |
|---|---|---|---|---|
| `chin`, `cheek_l`, `cheek_r` | `head` | `Chin`, `Cheek` | `0.35` (Loved) | Triggers **Affectionate Lean IK**: neck/head tilts `8–16°` *into* the cursor vector, eyes close smoothly (`eyelid = 0.15`), purr swells. |
| `forehead`, `ear_base_l/r` | `head` | `Forehead` | `0.45` (Loved) | Subtle brow squint, slight head drop into hand. |
| `neck_scruff`, `upper_back`, `mid_back` | `neck`, `spine_2`, `spine_3` | `Back` | `0.85` (Moderate) | Long smooth strokes lower `arousal`; rapid back-and-forth raises `stimulation_load` and triggers `back_skin_ripple`. |
| `tail_base` | `pelvis` | `TailBase` | `1.10` (Quirk-dependent) | Triggers iconic feline **"elevator butt"** procedural pelvis lift (`+2–4 cm`) when `trust > 0.5` and `L_stim < 0.6`. |
| `flank_l`, `flank_r`, `belly`, `paws` | `spine_1`, `foot_*` | `Belly`, `Paws` | `2.40–3.20` (Sensitive) | Rapidly spikes `stimulation_load`; paws reflexively tuck away (`paw_tuck`); belly triggers Warning 2 unless `trust > 0.85`. |

**$O(1)$ Ray-Capsule Picking + Fur Deflection Ring Buffer:** Each frame with active pointer contact, analytically intersect the camera ray against all 12 capsules (`< 5 µs` total), record world contact point, convert into the hit bone's **local space** `(local_pos, local_stroke_dir, intensity)`, and append into a fixed 16-slot ring buffer `StrokeImpulse[16]`. Each slot's `intensity` decays analytically with half-life `2.5 s` (relaxed fur rebound) and packs cleanly into 2 `vec4`s (`32 B` × 16 = **`512-byte`** uniform buffer) uploaded directly to the Windows fur shader (`04`) — producing silky, directional petting trails that move seamlessly with the cat's skeleton at zero dynamic render-target cost.

---

## 4. Zero-Server Real-Time Clock, Shared `RoomManifest` & Offline Catch-Up Engine

Because there is **no server**, the cat lives strictly on the player's Windows PC — advancing authentically through sunbeams, meals, catnaps, and night prowls between launches without drift, clock-glitch corruption, or renderer mismatch.

### 4.1 Single-Source-of-Truth `RoomManifest` & NOAA/Spencer Analytic Solar Math

If offline headless catch-up guesses "afternoon = warm" while the Windows DX12/Vulkan directional light actually casts a sunbeam 60 cm to the left, the cat will spawn napping in shadow! Both systems therefore consume the **exact same pure-Rust `RoomManifest` and analytic solar projection**:

```rust
use glam::{Vec2, Vec3};

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct RoomManifest {
    pub room_id: u32,
    /// Angle (radians) rotating world +North into room-local +Z.
    pub room_north_yaw_rad: f32,
    /// Canonical latitude in degrees (default 40.0 N; user-configurable, no GPS required).
    pub latitude_deg: f32,
    pub windows: [WindowAperture; 2],
    pub window_count: u8,
    pub sun_surfaces: [SunSurface; 4], // Floor y=0, rug, sofa seat, cat-tree perch
    pub surface_count: u8,
    pub anchors: [RoomAnchor; 16],     // Nap spots, bowls, water, window perch, box, scratch post
    pub anchor_count: u8,
}

#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct WindowAperture {
    /// Four corners of the clear glass opening in room-local space (CCW from inside).
    pub corners: [Vec3; 4],
    /// Outward-facing unit normal of the window wall.
    pub outward_normal: Vec3,
    pub transmittance: f32, // e.g., 0.85 clear glass, 0.55 sheer curtain
}

#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct SunSurface {
    pub height_y: f32,
    pub bounds_min_xz: Vec2,
    pub bounds_max_xz: Vec2,
    pub thermal_insulation: f32, // 0.35 hardwood, 0.80 woven rug, 1.00 fleece blanket
}

#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct RoomAnchor {
    pub id: u16,
    pub kind: AnchorKind,
    pub pos: Vec3,
    pub radius_m: f32,
    pub surface_idx: u8,
    pub elevation_safety: f32,   // 0.2 floor, 0.6 sofa, 0.95 high cat-tree perch
    pub base_softness: f32,      // drives kneading & sleep depth
}
```

#### Exact Pure-Rust Solar Vector (NOAA / Spencer 1971 Equations, Accuracy `< 0.5°`)

Given day-of-year $d \in [1, 366]$, local solar clock minutes $m_{\text{local}} \in [0, 1440)$, latitude $\phi$ (radians), and canonical longitude $\lambda_{\text{deg}} = 15^\circ \cdot \Delta_{\text{UTC}}$ (aligning solar noon cleanly with local clock noon without requesting Windows location permissions!):

1. **Fractional Year $\gamma$:**
   $$\gamma = \frac{2\pi}{N_{\text{days}}}\left(d - 1 + \frac{h_{\text{local}} - 12}{24}\right)$$
2. **Equation of Time (minutes) & Solar Declination $\delta$ (radians):**
   $$\text{EoT} = 229.18\big(0.000075 + 0.001868\cos\gamma - 0.032077\sin\gamma - 0.014615\cos 2\gamma - 0.040849\sin 2\gamma\big)$$
   $$\delta = 0.006918 - 0.399912\cos\gamma + 0.070257\sin\gamma - 0.006758\cos 2\gamma + 0.000907\sin 2\gamma - 0.002697\cos 3\gamma + 0.00148\sin 3\gamma$$
3. **Hour Angle $\omega$, Solar Elevation $\alpha$, and Quadrant-Safe Azimuth $\psi$ (clockwise from North):** Because canonical longitude $\lambda_{\text{deg}} = 15^\circ \cdot \Delta_{\text{UTC}}$ satisfies $4\lambda_{\text{deg}} - 60\Delta_{\text{UTC}} = 0$, NOAA True Solar Time reduces cleanly to $\text{TST} = m_{\text{local}} + \text{EoT}$:
   $$\omega = \operatorname{rad}\!\left(\frac{m_{\text{local}} + \text{EoT}}{4} - 180^\circ\right)$$
   $$\alpha = \arcsin\!\big(\sin\phi\sin\delta + \cos\phi\cos\delta\cos\omega\big)$$
   $$\psi = \operatorname{atan2}\!\big(-\cos\delta\sin\omega,\;\; \sin\delta\cos\phi - \cos\delta\sin\phi\cos\omega\big)$$
4. **Room-Local Sun Vector & Sunbeam Polygon Projection:**
   Rotate horizontal unit vector $(\sin\psi\cos\alpha,\; \sin\alpha,\; \cos\psi\cos\alpha)$ by `room_north_yaw_rad` into $\hat{s}_{\text{room}}$. Whenever $\alpha > 3^\circ$ and $\hat{s}_{\text{room}} \cdot \hat{n}_{\text{window}} > 0.05$, project each of the 4 window corners $C_k$ onto each `SunSurface` plane $y = y_s$ along $-\hat{s}_{\text{room}}$:
   $$Q_k = C_k - \frac{C_{k,y} - y_s}{s_y}\,\hat{s}_{\text{room}}$$
   Clip the resulting 2D quad against `[bounds_min_xz, bounds_max_xz]` via Sutherland–Hodgman (`<= 8` vertices, stack-allocated, `< 2 µs`). For each `RoomAnchor` on that surface, compute exact overlap/signed distance to the sunbeam quad to yield live **sunbeam warmth** $W_{\text{sun}}(a) \in [0, 1]$ (with a 15-minute thermal lag on rugs/wood so sun patches stay warm briefly after clouds/sunset). `cat-core` emits the exact same `sun_dir_room`, `sun_color_rgb`, and `ambient_lux` inside `RoomVisualState` to drive the Windows `DirectionalLight3D` — guaranteeing **centimeter-exact sunbeam alignment** live and offline!

### 4.2 Resilient Timekeeping (DST, Travel, Windows Sleep/Hibernate & Clock Glitches)

Persisted time fields in `.cat`:
- `last_utc_ms: i64` — Authoritative UTC epoch milliseconds (immune to Daylight Saving Time jumps and timezone edits for computing elapsed duration).
- `local_circadian_offset_min: f32` — Smoothly adapting circadian timezone offset (minutes from UTC). If the player flies across time zones or hits a DST spring-forward, `cat-core` pulls `local_circadian_offset_min` toward the OS timezone at a biological jet-lag rate of **at most `60 min/day`**, preventing instant jarring shifts in learned meal routines.
- `total_sim_seconds: u64` — Strictly monotonic lifetime age counter.
- **In-Session Monotonicity:** Once running, frame deltas come exclusively from `std::time::Instant::now()` (Windows `QueryPerformanceCounter`), never wall-clock `SystemTime::now()`.
- **Windows Modern Standby / Hibernate Resume Detection:** Compare elapsed `Instant` vs. `SystemTime` every 5 seconds; if a Windows sleep/resume jump (`> 120 s`) is detected while the window stays open, invoke the exact same deterministic catch-up routine transparently instead of feeding a giant `dt` into physics.
- **Clock-Sanity Guards:**
  - `raw_dt_s < 0` (NTP rollback or manual Windows clock rewind): clamp `effective_dt_s = 0`, emit a quiet non-destructive diagnostic log, and resume cleanly without panicking or rewinding trust/age.
  - `raw_dt_s > 86_400` (`> 24 h` away, or CMOS battery reset to year 2099): cap full-fidelity catch-up at **`24 hours`** (`86,400 s`), engage the Zero-Guilt Safety Floor beyond `18 h`, and advance room lighting directly to current local time-of-day.

### 4.3 Deterministic 5-Minute Macro-Tick Catch-Up & Zero-Guilt Safety Floor

Running **5-minute (`300 s`) macro-ticks** (reconciled over naive 15-minute buckets so 6-minute `DeepREM` episodes are never aliased) executes a full 24-hour simulation in `288` deterministic steps (`< 0.2 ms` in release Rust):

1. **Macro-Tick Loop (`step_offline(effective_dt_s)`):**
   - Advances UTC & circadian clock by `300 s`, recomputes exact NOAA sunbeams & wet-food freshness decay (wet food aroma/freshness drops over `3–4 h`, dry kibble stays fresh).
   - Evaluates the **exact same Utility AI** (skipping 3D navmesh steering and 60 Hz animation springs), advances drives analytically, deducts bowl kcal/water proportionally during `Eat`/`Drink` buckets, cycles NREM/REM sleep pressure, and records notable milestones (`SunbeamNap`, `WindowBirdWatch`, `DuskZoomies`, `MealEaten`) into a 4-slot `ActivityMemory` ring buffer.
   - Advances a seeded `ChaCha8Rng` deterministically so identical save + elapsed time yields bit-identical outcomes.
2. **Zero-Guilt Safety Floor (`effective_dt_s > 64_800 s` / 18 hours):**
   - Product North Star (`02`): *Zero Tamagotchi guilt, zero starvation, zero permanent punishment for busy real life.*
   - Past 18 hours away, if food/water bowls are depleted, a silent cozy fallback ("auto-feeder / kind neighbor stop-in") clamps drives cleanly at **`hunger <= 0.72`**, **`thirst <= 0.65`**, and caps trust decay to **`trust >= max(0.15, trust_before - 0.05)`** with `2×` welcome-back trust recovery on the next meal/greeting.
3. **Startup Settling (`60–120 s` Fine-Tick Pass):**
   - After the macro-ticks reach `now - 90 s`, `cat-core` snaps the cat to the world anchor matching her current intention (e.g., sprawled inside the active `15:30` floor sunbeam, watching dusk birds at the window, or sitting expectantly beside the bowl at `18:45`), and runs `900` fine `0.1 s` ticks (`~0.04 ms`) to warm up springs, breathing phase, and micro-oscillators.
   - If the player opens the app while she is in `LightNREM`, she awakens organically (ear swivel → blink → yawn/stretch bow → trill greeting); if in `DeepREM`, the player briefly catches her dreaming whiskers twitching before she stirs.

### 4.4 Crash-Proof Portable `.cat` Binary Save Format

All persistent state for one cat (genome seed, Feline Five traits, quirks, physiological state, bond, food affinities, two 48-bin circular routine histograms, room layout/bowls, time anchor, 4 activity memories, RNG state) serializes to **`~1.5–4.0 KB`**.

```text
Offset  Size   Field             Description
------  -----  ----------------  -------------------------------------------------------
0x00    4 B    magic             ASCII "CAT0" (0x43, 0x41, 0x54, 0x30)
0x04    2 B    schema_version    Little-endian u16 (starts at 1; strict forward-only migrations)
0x06    2 B    flags             Bit 0: reserved/compressed, Bit 1: migrated-backup marker
0x08    4 B    payload_len       Little-endian u32 (validated <= 1_048_576 bytes before alloc)
0x0C   32 B    blake3_digest     BLAKE3-256 over [magic || schema_version || flags || payload_len || payload]
0x2C    N B    payload           Deterministic `postcard` binary encoding of `CatSaveV{schema_version}`
```

**Windows Crash-Safety & Isolation Protocol:**
- **Save Location (`directories::ProjectDirs`):** `%APPDATA%\CatCompanion\saves\active.cat` — completely separated from `%LOCALAPPDATA%\CatCompanion\` disposable binaries so GitHub Releases auto-updates (`05`) **never touch or overwrite the user's cat**.
- **Atomic Commit & Rolling/Daily Backups:** Under a named mutex (`Local\CatCompanionSaveLock`), write serialized bytes to `active.cat.tmp` → `file.sync_all()` (`FlushFileBuffers` on Win32) → atomic swap onto `active.cat` via `ReplaceFileW` (preserving `active.cat.prev`), while maintaining **10 rolling session snapshots** and **30 daily backups** under `%APPDATA%\CatCompanion\saves\backups\`. On startup, if `active.cat` fails `"CAT0"` magic or BLAKE3 integrity verification (e.g., sudden Windows power cut), `cat-core` quarantines the corrupt file, transparently recovers from `active.cat.prev` or the newest valid rolling/daily backup, and notifies cleanly.
- **Forward-Only Schema Migrations:** Old saves (`v1`) deserialize into `CatSaveV1` and upgrade explicitly through `fn migrate_v1_to_v2(v1: CatSaveV1) -> CatSaveV2` inside `cat-core`, preserving a multi-year companion across every future release.

---

## 5. Pure-Rust `cat-core` Crate & Zero-Allocation Engine Bridge Contract

### 5.1 Crate Dependency Budget (`#![forbid(unsafe_code)]`)

| Crate | Purpose | Notes |
|---|---|---|
| `glam` | `Vec2`, `Vec3`, `Quat`, `Mat4` SIMD math | Zero-overhead; matches Bevy & `gdext` math cleanly. |
| `serde` + `postcard` | Deterministic binary `.cat` serialization | `no_std`-friendly varint binary encoding; tiny footprint. |
| `blake3` | Save file integrity hashing | Single-pass cryptographic checksum (`> 3 GB/s` AVX2). |
| `rand_core` + `rand_chacha` | `ChaCha8Rng` deterministic simulation PRNG | Portable bit-exact replay across Windows x64/ARM64 & Linux CI. |
| *(Optional Phase 3 feature)* | `rten` or custom SIMD GEMV module | Behind `--features neural-locomotion`; default build has **zero ML deps**. |

### 5.2 Zero-Allocation Per-Frame Interface Contract

The engine shell (Godot 4.8 via `gdext`, Bevy, or custom `wgpu`) owns a pre-allocated `FrameSnapshot` and calls `sim.step(&input, &mut snapshot)` — **zero heap allocations (`Vec`/`String`/`Box`) occur in the hot frame loop**:

```rust
use glam::{Quat, Vec2, Vec3};

pub const MAX_FUR_STROKES: usize = 16;
pub const MAX_AUDIO_ONESHOTS: usize = 8;
pub const MAX_SUNBEAM_VERTS: usize = 8;

/// Reverse input passed from Windows engine -> `cat-core` each tick.
#[derive(Clone, Copy, Debug, Default)]
pub struct SensoryInput {
    pub dt_s: f32,                      // Monotonic frame dt (clamped <= 0.1s live)
    pub now_utc_ms: i64,                // Wall-clock UTC anchor for sleep/resume checks
    pub os_tz_offset_min: i16,          // Current OS local UTC offset (minutes)
    pub window_focused: bool,
    pub hand: HandTouchInput,
    pub toy_active: bool,
    pub toy_world_pos: Vec3,
    pub toy_world_vel: Vec3,
    pub player_event: PlayerEvent,      // None, SlowBlink, ServeFood{..}, RefreshWater, Brush, etc.
}

#[derive(Clone, Copy, Debug, Default)]
pub struct HandTouchInput {
    pub pointer_valid: bool,
    pub world_pos: Vec3,
    pub velocity_mps: Vec3,
    pub touching: bool,
    pub zone: PetZone,                  // None, Chin, Cheek, Forehead, Back, TailBase, Belly, Paws
    pub hit_bone_idx: u8,
    pub local_hit_pos: Vec3,
    pub local_stroke_dir: Vec3,
    pub dwell_s: f32,
}

/// Read-only flat output published from `cat-core` -> Renderer & Audio (zero alloc).
#[derive(Clone, Copy, Debug)]
pub struct FrameSnapshot {
    pub sim_time_s: f64,
    pub cat: CatVisualState,
    pub room: RoomVisualState,
    pub audio: AudioFrameState,
    pub suggested_fps_tier: FpsTier,    // Active60, Ambient30, SleepIdle15, Hidden0
}

#[derive(Clone, Copy, Debug)]
pub struct CatVisualState {
    pub root_pos: Vec3,
    pub root_rot: Quat,
    pub velocity_mps: Vec3,
    pub path_curvature_inv_m: f32,      // Drives procedural spine bend
    pub posture: PostureKind,           // Stand, Sit, Loaf, CurledBall, SideSprawl, BellyUp, CrouchEat, CrouchStalk, StretchBow, ScratchPost, HideTucked
    pub sleep_stage: SleepStage,        // Awake, Drowsy, LightNrem, DeepRem
    pub gait: GaitKind,                 // Idle, Creep, Walk, Trot, SprintZoomie, JumpArc
    pub action_clip: ActionClipKind,    // None, Sniff, ChewDry, LickWet, LapWater, PawTap, PawBury, GroomFace, GroomFlank, Knead, HeadBunt, StretchWake, GentlePawPush
    pub action_norm_time: f32,          // [0..1] phase within active action clip
    // Continuous damped expressive channels:
    pub pupil_dilation: f32,            // [0..1] 0=sunlit vertical slit, 1=wide dark/aroused
    pub eyelid_openness: f32,           // [0..1]
    pub blink_mode: BlinkMode,          // Normal, SlowBlink, RemFlutter
    pub ear_left: EarPose,              // { pitch: -1..1, yaw: -1..1, flatten: 0..1 }
    pub ear_right: EarPose,
    pub whisker_spread: f32,            // [-1..+1] pulled back -> fanned forward
    pub gaze_world_target: Vec3,
    pub gaze_weights: [f32; 3],         // [eye, head, upper_spine]
    pub head_lean_offset: Vec3,         // Petting chin/cheek lean IK target offset
    pub tail: TailPoseParams,           // { elevation, tip_curl, sway_hz, sway_amp, puff, quiver }
    pub breath_phase_rad: f32,          // Continuous phase [0..2pi) synced to ribcage & purr audio
    pub breath_depth: f32,              // [0..1]
    pub body_tension: f32,              // [0..1] limp sprawl -> coiled stalk
    pub back_skin_ripple: f32,          // [0..1] dorsal fur overstimulation twitch wave
    pub coat_gloss: f32,                // [0..1] brushing/wellness anisotropic roughness hint
    pub fur_strokes: [StrokeImpulse; MAX_FUR_STROKES],
    pub fur_stroke_count: u8,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct StrokeImpulse {
    pub bone_idx: u8,
    pub local_pos: Vec3,
    pub local_dir: Vec3,
    pub intensity: f32,                 // Decays analytically with halflife = 2.5s
}

#[derive(Clone, Copy, Debug)]
pub struct RoomVisualState {
    pub sun_dir_room: Vec3,             // Single source of truth for DirectionalLight3D
    pub sun_color_rgb: [f32; 3],
    pub sun_illuminance_lux: f32,
    pub ambient_lux: f32,
    pub lamp_warmth_factor: f32,        // [0..1] dusk/night cozy lamp crossfade
    pub sunbeam_centroid_xz: Vec2,
    pub sunbeam_area_m2: f32,
    pub food_bowl_fill: f32,            // [0..1]
    pub food_bowl_kind: FoodKind,       // Empty, Wet, Dry
    pub food_freshness: f32,            // [0..1] wet food visual sheen/aroma decay
    pub water_fill: f32,                // [0..1]
    pub fountain_running: bool,
}

#[derive(Clone, Copy, Debug)]
pub struct AudioFrameState {
    pub purr_intensity: f32,            // [0..1] phase-modulated by `cat.breath_phase_rad`
    pub purr_fundamental_hz: f32,       // 24.0..32.0 Hz cat-specific vocal timbre
    pub sleep_breath_gain: f32,         // [0..1] soft audible exhalation in deep sleep
    pub oneshots: [AudioOneShot; MAX_AUDIO_ONESHOTS],
    pub oneshot_count: u8,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct AudioOneShot {
    pub kind: FoleyOrVocalKind,         // TrillGreet, MeowSoft, MeowDemand, BirdChatter, YawnSqueak, KibbleCrunch, WetLick, WaterLap, GroomLick, ScratchSisal, PawStepWood, PawStepRug, JumpThump
    pub intensity: f32,
    pub pitch_offset: f32,              // Cat-unique voice offset [-0.15..+0.15]
    pub world_pos: Vec3,
}
```

### 5.3 30-Day Headless Monte Carlo Soak-Test Harness (Automated CI Gate)

Because `cat-core` compiles standalone with zero graphics or OS windowing dependencies, every pull request runs an automated **30-day headless Monte Carlo soak suite** (`cargo test --release --test soak_30d`) simulating **`N = 200` randomized seeds × 6 owner/diet profiles** (`8,640` 5-minute ticks per 30-day run ≈ `1.73M` total macro-ticks, completing in **`< 3 seconds`** on a GitHub Actions `windows-latest` runner):

| CI Soak Scenario | Simulated Conditions (30 Days) | Quantitative Pass/Fail Assertions |
|---|---|---|
| **1. Baseline Daily Care** | Mixed wet/dry meals at `08:00` & `19:00`, evening petting, 15 min wand play | Daily sleep $\in [11.8, 17.2]\text{ h/day}$; REM $\in [15\%, 30\%]$ of sleep; `hunger` & `thirst` mean $< 0.45$; `NaN`/`Inf` count `== 0`. |
| **2. Dry-Only vs. Wet-Only Hydration Coupling** | Identical seeds split between 100% wet food vs. 100% dry kibble, water far vs. adjacent | Dry-only cats trigger $\ge 2.5\times$ more `Drink` bouts than wet-only cats; separating water $> 1.2\text{ m}$ from food increases daily water intake by $\ge 25\%$. |
| **3. Anti-Oscillation & Stability Audit** | Fine `0.1 s` ticks over 48 simulated hours across all Feline Five extremes (`impulsiveness = 0.0..1.0`) | Mean awake intention switches `< 6.0 / hour`; zero `A → B → A` ping-pong reversals within `20 s`; all spring states finite at mixed `dt ∈ {16.7, 33.3, 66.7, 250} ms`. |
| **4. Habit Entrainment Convergence** | Consistent meals at `07:30` & `20:30` (plus midnight-wrap `23:45` stress test!) for 21 days | By Day 14, `A_meal` peaks within `±30 min` of true meal hours (including `23:45` wraparound!) and triggers pre-meal bowl anticipation on $\ge 70\%$ of days. |
| **5. Zero-Guilt Vacation Absence** | 7-day sudden offline gap + clock rollback (`-3600 s`) + DST jump + `+365 day` CMOS glitch | Zero panics; `hunger <= 0.72`, `thirst <= 0.65`, `trust >= max(0.15, prev - 0.05)`; 24h catch-up executes in **`< 0.5 ms`**. |
| **6. Bit-Exact Determinism & Save Roundtrip** | Replay identical input stream across fresh run vs. 10 mid-stream `.cat` save/reload checkpoints | Final `BLAKE3(postcard_bytes)` is **bit-identical**; `v1 → v2` migration test preserves every drive, trait, and routine bin. |

---

## 6. Key Architectural Decisions & Cross-Dossier Handoffs

1. **Pure-Rust `cat-core` Remains Engine-Agnostic:** Whether `04-windows-rust-engine-and-graphics.md` targets Godot 4.8 + `gdext` or Bevy/wgpu, `cat-core` compiles identically with zero graphics dependencies and publishes the exact `FrameSnapshot` POD struct above.
2. **Clip-Tier Gating Prevents Broken Actions:** `cat-core` loads a capability bitmask (`ClipInventoryFlags`) from the engine so the Utility AI never picks an intention (e.g., `BellyUp` or `PawBury`) whose Tier-2 animation clip has not yet been authored/extracted via `01-realistic-cat-model-and-ai-pipeline.md`.
3. **Single Source of Truth for Sunbeams & Fur Strokes:** `RoomManifest` + `StrokeImpulse[16]` live in `cat-core` so `04`'s DX12/Vulkan directional light, sunbeam gobo, and directional fur-deflection shader stay mathematically locked to the cat's mind.
4. **Save/Binary Separation:** `.cat` saves (`active.cat` + `active.cat.prev` + 10 rolling / 30 daily backups, `"CAT0"` magic + BLAKE3) live in `%APPDATA%\CatCompanion\saves\` while GitHub Releases updates touch only `%LOCALAPPDATA%\CatCompanion\` (`05-windows-packaging-github-updates-and-toolchain.md`).

---

## 7. Primary Technical References & Literature

- **Zhang, H., Starke, S., Komura, T., & Saito, J. (2018).** *Mode-Adaptive Neural Networks for Quadruped Motion Control.* ACM Transactions on Graphics (SIGGRAPH 2018), 37(4), Article 145. [AI4Animation Repo](https://github.com/sebastianstarke/ai4animation)
- **Holden, D., Kanoun, O., Perepichka, M., & Popa, T. (2020).** *Learned Motion Matching.* ACM Transactions on Graphics (SIGGRAPH 2020), 39(4), Article 1. [Paper PDF](https://theorangeduck.com/media/uploads/other_stuff/Learned_Motion_Matching.pdf)
- **Starke, S., Mason, I., & Komura, T. (2022) / Starke et al. (2024).** *DeepPhase: Periodic Autoencoders for Learning Motion Phase Manifolds* (SIGGRAPH 2022) & *Categorical Codebook Matching for Embodied Character Controllers* (SIGGRAPH 2024).
- **Peng, X. B., Ma, Z., Abbeel, P., Levine, S., & Kanazawa, A. (2021).** *AMP: Adversarial Motion Priors for Stylized Physics-Based Character Control.* ACM TOG (SIGGRAPH 2021).
- **Peng, X. B., Guo, Y., Halper, L., Levine, S., & Fidler, S. (2022).** *ASE: Large-Scale Reusable Adversarial Skill Embeddings for Physically Simulated Characters.* ACM TOG (SIGGRAPH 2022), 41(4), Article 94. [arXiv:2205.01906](https://arxiv.org/html/2205.01906v2)
- **Tessler, C. et al. (2024) & NVlabs ProtoMotions (2024–2026).** *MaskedMimic: Unified Physics-Based Character Control Through Masked Motion Inpainting* (SIGGRAPH Asia 2024). [arXiv:2409.14393](https://arxiv.org/html/2409.14393v1) | [NVlabs/ProtoMotions](https://github.com/NVlabs/ProtoMotions)
- **NVIDIA GEAR (2026).** *MotionBricks: Scalable Real-Time Motions with Modular Latent Primitives* (SIGGRAPH 2026). [arXiv:2604.24833](https://arxiv.org/html/2604.24833v1)
- **Quadruped Dataset Surveys:** *AcinoSet* (Joska et al., 2021); *Animal3D* (Xu et al., ICCV 2023); *DogMo* ([arXiv:2510.24117](https://arxiv.org/html/2510.24117v1), 2025); *QuadFM* ([arXiv:2603.24021](https://arxiv.org/html/2603.24021v1), 2026).
- **Mark, D. (2009) & Mark, D., Lewis, M. (2015).** *Behavioral Mathematics for Game AI* & *Building a Better Centaur: AI at Massive Scale* (GDC 2015 IAUS).
- **Holden, D. (2021).** *Spring-It-On: The Game Developer's Spring-Roll-Call* (exact analytical dampers & critically-damped springs). [theorangeduck.com](https://theorangeduck.com/page/spring-roll-call)
- **Borbély, A. A. (1982) & Daan, S., Beersma, D. G. M., & Borbély, A. A. (1984).** *A two process model of sleep regulation* / *Timing of human sleep: recovery process gated by a circadian pacemaker.*
- **Litchfield, C. A. et al. (2017).** *The 'Feline Five': An exploration of personality in pet cats (Felis catus).* PLoS ONE 12(8): e0183455. [PMC5568325](https://pmc.ncbi.nlm.nih.gov/articles/PMC5568325/)
- **Reis, P. M., Jung, S., Aristoff, J. M., & Stocker, R. (2010).** *How Cats Lap: Water Uptake by Felis catus.* Science, 330(6008), 1231–1234.
- **Humphrey, T. et al. (2020) & Ellis, S. L. H. et al. (2015).** *The role of cat eye narrowing movements in cat–human communication* (Scientific Reports) & *Does previous handling influence cat reactions to petting?*
- **Macpherson, J. M., & Ye, Y. (1998).** *The cat vertebral column: stance configuration and range of motion.* Experimental Brain Research, 119, 324–332. [PubMed 9551833](https://pubmed.ncbi.nlm.nih.gov/9551833/)
- **NOAA Global Monitoring Laboratory.** *General Solar Position Calculations (Spencer 1971).* [solareqns.PDF](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)
- **Rust ML & Systems Ecosystem (Late-2026):** [`ort`](https://www.arewelearningyet.com/inference/), [`tract`](https://www.arewelearningyet.com/inference/), [`rten`](https://www.arewelearningyet.com/inference/), [`burn` 0.22.x](https://docs.rs/crate/burn/latest), `glam`, `postcard`, `blake3`.
