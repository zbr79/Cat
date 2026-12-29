# 14 — Trust Curve, Relationship Memory & Daily Companion Feel Audit

> **Scope:** Read-only forensic audit of `crates/cat-core/src/{brain.rs,physiology.rs,save.rs,lib.rs,biomechanics.rs,genome.rs,room.rs,types.rs}`, `crates/cat-core/tests/soak_30_days.rs`, downstream consumers (`cat-desktop/src/game.rs`, `cat-wasm/web/{app.js,index.html}`), against research dossiers `15-full-owner-interactions-and-daily-life-loop.md` and `19-adoption-journey-onboarding-and-emotional-progression.md`.
>
> **Evidence Labels:** `HIGH` = verified directly from cited code line / math; `MED` = synthesized UX impact or timing budget; `LOW` = proposed tuning constant subject to playtesting. Zero files under `<REPO_ROOT>` were edited.

---

## Executive Summary — Why Long-Term Companionship Feels Shallow

`cat-core` already has solid mathematical bones (homeostatic hunger/thirst ODEs, Borbély ultradian sleep cycles, 6-stage petting overstimulation thresholds, 48-bin circular KDE array, deterministic `CAT0` CRC32 saves, and Zero-Guilt offline safety clamping). **Yet from a player's lived perspective, the cat behaves like a stateless vending machine with a one-way progress bar**, not a remembering feline roommate:

| Gap # | Failure Mode | Severity | Primary Root Cause (Code-Cited) |
| :---: | :--- | :---: | :--- |
| **G1** | **Monotonic, exploitable, amnesia-ridden trust curve** | **Critical** | Zero code path anywhere lowers `trust`/`affection`; 18–25 `slow_blink()` clicks max `trust = 1.00` in `< 2 s`; zero daily saturation; zero boundary-respect reward (`physiology.rs:175-330`, `lib.rs:281-294`). |
| **G2** | **Zero episodic or negative-handling memory** | **Critical** | `stimulation_load` halves every `55 s`, `valence`/`arousal` reset with `τ = 6 s`, `disengage_timer_s` is `14–18 s` (and dropped on save!) (`physiology.rs:38-39,557,614`, `brain.rs:371-375`, `save.rs:52-76`). |
| **G3** | **Zero "Welcome Home" reunion behavior after absence** | **Critical** | `import_save_bytes` computes `raw_delta_secs`, writes a text string claiming *"and is happy to see you"*, then silently runs `240` calm biomech ticks with `vx=0`, `VocalKind::None`, and no brain greeting (`lib.rs:468-478,786-888,1229`). |
| **G4** | **Zero shy-stranger → cautious-sniff → bonded-headbunt arc** | **Critical** | All 8 breeds start tightly clustered at `trust ∈ [0.275, 0.299]`; `step_seek_player` unconditionally executes `HeadBunt` at any trust; Chin petting purrs at `0.86` even at `trust = 0.00`; `slow_blink` lacks trust gate & cognitive beat (`physiology.rs:107-108`, `brain.rs:433-453,1119-1135`, `biomechanics.rs:677-678`). |
| **G5** | **Broken meal-routine anticipation (KDE disconnected from AI)** | **High** | `meal_window_anticipation` **hardcodes `07:30` and `19:00`** and completely ignores `routine_bins`; `step_beg_at_bowl` sits frozen with zero pacing or owner-glance alternation (`brain.rs:1015-1039,1380-1389`, `physiology.rs:118-130,752-767`). |
| **G6** | **Zero sulking, gaze aversion, or turning-back behavior** | **High** | `facing_right` is a 1-bit `bool` updated only while walking; `Retreat` finishes with 4 s `GroomFace` then wipes clean; `ambient_gaze_target` stares forward even during `Retreat` (`brain.rs:583-585,1147-1191`, `biomechanics.rs:449-474,1006-1022`). |
| **G7** | **Personality traits re-roll on EVERY save reload** | **High** | `export_save_bytes` saves mutated `self.rng.state()` (`lib.rs:356`); `import_save_bytes` passes it to `adopt_profile`, re-jittering all 9 traits `±0.06` (`lib.rs:386-387`, `genome.rs:340-351`). |
| **G8** | **Zero `idle_user_secs` reunion/attention dynamics** | **Medium** | `idle_user_secs` only toggles a binary `180 s` flag and `target_fps`; returning after 2 h idle triggers zero head-snap, zero meow, zero approach (`lib.rs:212-216`, `brain.rs:491,2018-2028`). |
| **G9** | **Dead `affection` stat + exposed HUD bars + missing memory persistence** | **Medium** | `affection` is read in only 1 formula (`0.20 * affection` in `comfort_bonus`); `CAT0` v1 rejects extra bytes (`save.rs:179-181`); `game.rs:521` & `index.html:147-152` leak raw `Trust %` / `Affection %` bars; prose hardcodes `"she"/"her"`. |
| **G10** | **Blind soak tests verify clamping, not companionship** | **High** | `soak_30_days.rs` asserts ranges, bit-exactness, and `"Welcome back"` substring — never testing custom-hour meal anticipation, post-absence greeting action, rough-handling memory, Day-1 shyness, or trait persistence (`soak_30_days.rs:173-468,859-934`). |

---

## Part 1 — Code-Cited Gap Audit

### 1.1 Existing Strengths Worth Preserving (`HIGH`)
- **Zero-Guilt Safety Floor (`physiology.rs:333-338`, `save.rs:197-206`):** At `18 h+` absence, clamps `hunger <= 0.72`, `thirst <= 0.65`, `trust >= 0.15`, `valence >= -0.20`. This aligns directly with `15` §2.1 Law 2 and `19` §5 #4/#8 and **must remain intact** — real-world busy weeks should never cause guilt or permanent harm.
- **6-Stage Overstimulation Thresholds & Zone Gating (`physiology.rs:245-305,342-366,640-653`):** Clean separation of `Chin/Cheek/Forehead` vs. `Back/TailBase` vs. `Belly/Paws` scaled by `HIGH_TRUST_SENSITIVE_GATE = 0.85`.
- **Existing Trust Gates in Brain & Biomechanics:**
  - `startle_hit` disabled at `trust >= 0.80` (`brain.rs:358`).
  - `choose_sleep_posture` gates `SideSprawl` (`trust >= 0.42 && warmth >= 0.50`) and `BellyUp` (`trust >= 0.72 && warmth >= 0.58 && arousal < 0.35`) (`brain.rs:1747-1750`).
  - `step_seek_player` relaxes `Sit → Loaf` after `8 s` when `trust > 0.55` (`brain.rs:1137`).
  - Autonomous `SlowBlink` unlocked at `trust >= 0.45` (`biomechanics.rs:377`).
  - Purr gated on `Back/TailBase` (`>= 0.30`), ambient bliss (`>= 0.35`), and hungry greeting (`>= 0.25`) (`biomechanics.rs:682-704`).
- **48-Bin Circular von Mises KDE (`physiology.rs:691-767`):** Correctly wraps across midnight (`23:51` + `00:09`) and supports bimodal peaks with a 14-day exponential forgetting constant (`ROUTINE_TAU_SECS = 14 * 86_400`, `physiology.rs:9`).

### 1.2 Detailed Forensic Gap Breakdown

#### G1. One-Way Trust Curve, Instant Max-Out, Zero Consent Reward (`HIGH`)
- **Zero downward path:** An exhaustive grep of `.(trust|affection)` across `crates/cat-core/src/` confirms **every write adds positively** (`physiology.rs:175,176,185,186,195,196,264,265,277,278,289,290,315,316,324,325,536`), with the single exception of the floor clamp at `physiology.rs:336`. Even Stage-6 overstimulation (`physiology.rs:299-302`) only adds `grooming_need += 0.40` and `valence -= 0.12` — **never touching `trust`, `affection`, or any memory state**.
- **2-second exploit to lifelong devotion (`physiology.rs:308-320`, `lib.rs:281-286`):** `slow_blink()` has zero cooldown, zero daily diminishing return, and zero cognitive beat. Starting values across all 8 breeds sit in `[0.2752, 0.2992]`:
  - Orange Tabby (`agree=0.82, neuro=0.18`): `trust_gain = 0.032 * 1.16 * 1.087 = +0.04035` per call → **18 clicks reach `trust = 1.00`** (vs. `19` §3.1 target of **Months 2–3**).
  - Russian Blue (`agree=0.58, neuro=0.74`): `trust_gain = 0.032 * 1.04 * 0.891 = +0.02965` per call → **25 clicks reach `trust = 1.00`**.
- **Unbounded `brush_stroke()` (`physiology.rs:323-330`, `lib.rs:289-294`):** Zero cooldown, zero grain-direction check, zero zone check (`+0.035 affection`, `+0.012 trust`, `+0.03 stim`). **23 clicks max `affection`** regardless of trust level (`15` `II-03` requires `trust >= 0.35` and penalizes brushing against the grain!).
- **Missing #1 consent reward (`15` `II-01`, `19` `W08`):** Stopping petting during `overstim_stage == 1` or `2` awards **0 trust**, **0 slow blink**, and **no record** that the caregiver respected a boundary (`physiology.rs:225-305`).
- **Missing `startle` / belly-grab penalty:** Grabbing belly/paws at `trust = 0.25` only applies transient `valence -= 0.14 * dt` (`physiology.rs:293`), which vanishes in ~18 seconds (`3 * TAU_AFFECT_SECS`).

#### G2. Complete Relationship Amnesia (`HIGH`)
- **All negative/boundary state is ephemeral (< 1 minute):**
  - `stimulation_load` decays purely with `STIM_HALF_LIFE_SECS = 55.0` (`physiology.rs:38,557`).
  - `valence` and `arousal` relax exponentially with `TAU_AFFECT_SECS = 6.0` (`physiology.rs:39,614`).
  - `disengage_timer_s` is `14.0 s` (`18.0 s` for `GentleBoundary`, `brain.rs:371-375`) and **is not saved** (`save.rs:52-76`), so closing and reopening clears disengagement instantly.
- **No episodic memory of owner actions:** The cat has no memory of:
  - Repeated rough/fast petting (`pointer_speed > 0.85`) or unwanted belly grabs.
  - Consecutive Stage-6 overstimulation events or startle hisses (`VocalKind::HissSoft`, `brain.rs:382`).
  - Consecutive stale-wet-food / empty-bowl disappointments (`BegAtBowl` going unanswered) or neglected dirty tray (`tray_tidy < 0.35`).
  - Deep-bowl whisker stress (`bowl_shallow == false`) or unseparated still water (`water_separated == false && !fountain_active`).
  - Positive memories: last cherished treat, favorite food kind/flavor, last respected boundary pause, or last slow-blink reciprocity exchange (`19` §3.4 `PositiveMemoryLedger`).
- **Unpersisted runtime state (`save.rs:52-76`, `lib.rs:401-418`):** `gut_buffer_kcal`, `dwell_secs`, `ritual_timer_s`, `disengage_timer_s`, `vocal_cooldown_s`, and `facing_right` are all dropped on save/restore. Saving right after a meal destroys the entire 10-minute gut-buffer satiety curve!

#### G3. Missing "Welcome Home" Reunion Reaction After Real-Time Absence (`HIGH`)
- **Claim vs. reality contradiction:** When `raw_delta_secs >= 64_800` (18 h+), `format_offline_summary` writes `"Welcome back! While you were away ({duration}), she stayed cozy on her own — {joined}, and is happy to see you."` (`lib.rs:1227-1230`).
- **What actually runs (`lib.rs:468-474,786-888`):**
  1. `run_offline_catchup` runs 5-min macro buckets, then calls `settle_after_offline(final_hour, zero_guilt)`.
  2. `settle_after_offline` runs **240 ticks of `biomech.step`** with `vx: 0.0, vy: 0.0`, `calm_sensory`, `slow_blink_trigger: false` (`lib.rs:798-836`).
  3. **`BrainState::step` is never notified of `raw_delta_secs`**, `PendingCues` is wiped (`lib.rs:796`), and `audio.vocal_event` is hardcoded to `VocalKind::None` (`lib.rs:876`).
  4. There is no `absence_secs` field on `BrainInput`, `BiomechInput`, or `FrameSnapshot`! A cat returning from 5 days away sits inertly at whatever offline sleep anchor the last bucket picked.
- **No minimum offline threshold (`lib.rs:471`):** Closing and reopening after **1 second** runs an offline bucket (`While you were away (1s): rested calmly around the room.`), overwriting any previous real absence summary.
- **Missing reunion choreography (`15` §2.2.C, `19` §5 #8):** Should trigger wake-from-nap ear snap → `StretchWake` → brisk walk/trot toward front/camera with vertical `?`-hook tail → double `TrillGreet` (`"brrrp?"`) / `MeowSoft` → `HeadBunt` (if bonded) or cautious nose-sniff (if Day 1–3) → extra-loud welcome-back purr, scaled smoothly by absence duration (`< 15 m`: subtle ear flick; `15 m–2 h`: soft glance/blink; `2–12 h`: rise + approach + trill; `12 h+`: full stretch + brisk trot + double trill + brief food-mat check if hungry).

#### G4. Zero Shy-Stranger → Cautious-Sniff → Bonded-Headbunt Progression (`HIGH`)
- **Flat Day-1 baseline (`physiology.rs:107-108`):** Every breed starts in `trust ∈ [0.2752, 0.2992]` — a spread of only `0.024` despite `clamp(0.20, 0.36)`. A shy Russian Blue (`neuro=0.74`) starts at `0.275`, virtually identical to a sunny Orange Tabby (`0.299`), and **far above** `19` §3.1's cautious `0.00–0.28` Day-1 window.
- **Instant premature affection in brain & biomechanics:**
  - `step_seek_player` (`brain.rs:1119,1135`) triggers **`ActionClip::HeadBunt` unconditionally on arrival**, regardless of trust (`0.15` or `1.00`).
  - `check_tier1_interrupt` for `slow_blink_received` (`brain.rs:433-453`) has **zero `trust >= 0.20` gate**, **zero `valence > 0.05` gate**, and **zero `0.8–2.0 s` cognitive beat** (`15` `II-02`). It forces an instant `SeekPlayer → HeadBunt` on a stranger.
  - `step_sleep` (`brain.rs:766-771`) executes **`ActionClip::Knead` unconditionally** (vs. `19` `W04`: `trust >= 0.55`).
  - `step_purr_and_solicitation` (`biomechanics.rs:677-678`): touching `Chin`/`Cheek`/`Forehead` purrs at **`0.86 + 0.10 * trust` even at `trust = 0.00`**.
  - `step_blink_and_eyelid` (`biomechanics.rs:368-372`): `slow_blink_trigger` immediately starts `SlowBlink` with zero trust/valence gate and zero `0.8–2.0 s` pause.
- **No Homecoming or Bond Stage state machine:** Neither `HomecomingStage` (`CarrierClosed → NosePoke → PerimeterSniff → FirstSafePerch → LivingTogether`, `19` §1.5) nor `BondStage` (`WaryNewcomer → CautiousAcquaintance → FamiliarRoommate → TrustedFriend → Soulmate`, with distinct approach distance, sniff-before-rub ritual, paw-allowance, and vocal warmth) exists in `cat-core`.
- **Missing cautious hand-offer (`15` `II-01`):** Hovering gently near nose/cheek does not trigger `Sniff` inspection before contact — only `petting == true` activates touch logic (`lib.rs:494`).

#### G5. Broken Routine Anticipation — `routine_bins` Disconnected from Food Seeking (`HIGH`)
- **Hardcoded clock bug (`brain.rs:1380-1389`):**
  ```rust
  fn meal_window_anticipation(local_hour: f32, food_clock: bool) -> f32 {
      let hour = local_hour.rem_euclid(24.0);
      let dawn_dist = circular_hour_distance(hour, 7.5);
      let dusk_dist = circular_hour_distance(hour, 19.0);
      ...
  ```
  `score_beg_at_bowl` (`brain.rs:1623-1624`) **completely ignores the learned 48-bin `routine_bins` KDE**! If a player feeds their cat every day at `12:30` and `22:00`, the cat still begs around `07:30` and `19:00` instead of learning their real schedule.
- **Weak downstream coupling (`physiology.rs:128-129`):** `routine_bins` only adds `+0.24 * routine_boost` into `crepuscular` (clamped to `1.0`), which gently nudges `predatory_energy`, `Zoomies`, `Patrol`, and `sleep_onset` — never `BegAtBowl`, never `FoodMat` pacing, never `solicitation_weight`, and never exposing `meal_anticipation` in `BrainInput` or `FrameSnapshot`!
- **Static `BegAtBowl` ritual (`brain.rs:1015-1039`):** After arriving at `FoodMat`, the cat enters `PostureState::Sit` with `ActionClip::None` indefinitely. There is:
  - Zero **anticipatory pacing** (walking short figure-eights / mat ↔ center ↔ mat).
  - Zero **bowl ↔ owner alternating gaze** (classic feline referential gazing — looking at empty bowl, then up at human face, then back at bowl!).
  - Zero **anticipatory transition before mealtime when `dry kibble` sits out** (a wet-food routine learner anticipates `19:00` dinner even with old kibble in the dish).
  - Zero **pre-meal ear-perking / wake-up** `25 min` before learned hour (`15` `I-01` target).
  - Note also `routine_bins` forgets over `14 d` (`physiology.rs:9`), yet `apply_meal` (`physiology.rs:179,189,200`) deposits into it **even during `step_offline_bucket` (`lib.rs:747`)** whenever the cat autonomously nibbles leftover food! So autonomous grazing smears the owner's actual feeding schedule into flat noise!

#### G6. Zero Sulking, Turning-Back, or Cold-Shoulder Behavior (`HIGH`)
- **Geometry limitation (`brain.rs:80,583-585`):** Facing direction is a 1-bit `bool facing_right` mutated **only when moving horizontally (`dx.abs() > 0.004`)**. A stationary cat cannot turn her body or head away from the owner/cursor (`yaw_rad` / `turn_away_bias` does not exist in `CatVisualSnapshot`).
- **Gaze actively cancels avoidance (`biomechanics.rs:449-474,1006-1022`):**
  - During `IntentionKind::Retreat` with `overstim_stage < 4`, `ambient_gaze_target` falls into `_ => (head_x + dir * 0.18, head_y)` — looking straight ahead calmly instead of averting eyes!
  - Worse, if the cursor is within `0.38`, `step_gaze` locks eyes straight onto the cursor (`biomechanics.rs:461-466`) even while retreating or sulking!
- **Retreat resets cleanly with zero grudge/cooling-off arc (`brain.rs:1147-1191`):**
  1. `0.55 s` `GentlePawPush` → run to retreat anchor → `4.0 s` `GroomFace` → `completed = true`.
  2. There is no **`Sulking` / `ColdShoulder` / `CoolingOff`** phase: sitting at the far perch/box with her back angled away, ears slightly sideways (`0.18–0.30`), tail tip giving occasional slow thumps (`0.35 Hz`), ignoring a casual cursor hover for `20–90 s` (or until gently offered space / slow blink / treat), and peeking back once over her shoulder (`peek_back` gaze).
- **Zero ignored-while-awake arc (`brain.rs:491`, `lib.rs:212-216`):** Leaving the app open while ignoring an awake, social cat produces zero escalation: no gentle cheek-rub/trill solicitation, no disappointed tail-drop / walk-to-window-perch-back-turned sulk, and no alert ear-flick/head-turn when the user finally moves the mouse again after `45 min` idle!

#### G7. Personality Drift Across Every Save/Load (`HIGH`)
- `lib.rs:356`: `export_save_bytes` writes `rng_seed: self.rng.state()` (the live, constantly advancing PRNG state).
- `lib.rs:386-387`: `import_save_bytes` seeds `profile_rng` with `payload.rng_seed` and calls `genome::adopt_profile(payload.breed_id, &mut profile_rng)`.
- `genome.rs:341-349`: `adopt_profile` re-jitters all **9 traits** (`neuroticism`, `extraversion`, `dominance`, `impulsiveness`, `agreeableness`, `vocal_chattiness`, `thermal_sunbeam`, `water_curiosity`, `perch_elevation`) by `±0.06`.
- **Impact:** Every save → reload silently turns your cat into a slightly different individual! (e.g., `neuroticism` shifts by up to `0.12` across two reloads, altering startle thresholds, sleep, and vocal probabilities.) Needs an immutable `identity_seed: u64` saved once at adoption.

#### G8. Dead `affection` Stat, Hardcoded Pronouns, & Exposed Stat Bars (`MEDIUM`)
- **`affection` barely matters:** Across all of `cat-core/src/`, `affection` is read in **exactly one behavioral formula** (`+ 0.20 * self.affection` inside `step_affect` at `physiology.rs:585`). It drives zero posture, zero purr, zero vocal, zero `HeadBunt`, zero greeting, and zero approach rules.
- **No `CAT0` forward-extensibility (`save.rs:20-22,176-181`):** `decode_cat0` enforces exact `BODY_LEN = 300`, rejecting longer buffers with `SaveError::InvalidField` — preventing backward-compatible TLV memory chunks without bumping `SAVE_VERSION` to `2` + migration loader.
- **Raw stat bars violate the zero-HUD rule (`15` §3.1, `19` §5 #3):** `crates/cat-desktop/src/game.rs:521` puts `Fed XX% | Trust XX%` in the window title, and `crates/cat-wasm/web/index.html:147-152` displays numeric `Trust` / `Affection` meters.
- **Hardcoded feminine pronouns (`lib.rs:1219,1229,1233`, `brain.rs:1208-1274`):** Cannot customize cat name or pronoun (`she/he/they`) per `19` §1.3.
- **Minor logic flaw (`brain.rs:1060` vs `1178`):** `step_groom` sets `frame.activity = ActivityMode::Grooming` cleanly, and `step_retreat` resets `posture` to `Sit`, so displacement grooming works — but `step_retreat` skips `social_need`/trust effects and `GroomFace` overwrites `ear_flatten` down to `0.12` (`biomechanics.rs:490-491`), prematurely erasing the annoyed airplane-ear expression before the cat has actually cooled off!

#### G9. Test Coverage Blind Spots in `soak_30_days.rs` (`HIGH`)
| Test in `soak_30_days.rs` | What It Proves | Critical Blind Spot |
| :--- | :--- | :--- |
| `soak_30_days_bounded_deterministic_and_free_of_lockups` (`:174`) | No NaN/OOB, `>=3` intentions, `>=2` anchors, bit-exact determinism | Never inspects `trust`/`affection` curve, never checks relationship stages, never tests rough petting |
| `soak_30_days_sleep_hours_stay_within_feline_ethology_range` (`:217`) | 10–18 h/day sleep average | Uses offline macro-buckets only; zero live anticipation/routine check |
| `zero_guilt_five_day_absence_engages_safety_floor_and_warm_summary` (`:286`) | Safety clamps `H<=0.72, T<=0.65, trust>=0.15`, `"Welcome back"` text | **Never checks cat action/vocal/intention on return** (passes with frozen silent sleeping cat!) |
| `breed_behavioral_divergence_siamese_exceeds_british_shorthair` (`:429`) | Siamese vocals/activity > BSH | **Hardcodes meal test windows `(7.5, 19.0)`** matching hardcoded `meal_window_anticipation` — hides the disconnected `routine_bins` bug! |
| `cat0_binary_save_restore_and_json_schema_across_all_eight_breeds` (`:860`) | Save roundtrip bit-exact & JSON schema keys | **Compares `rest.drives` before any tick**, never asserts `profile` traits match after reload (hides G7 RNG re-roll bug!) |

---

## Part 2 — Companion Memory & Relationship Arc Specification

All types below remain **`#![forbid(unsafe_code)]`**, **zero-alloc inline POD (`Copy`)**, deterministic across platforms, and strictly honor **Zero-Guilt** (never permanent cruelty or punishment for real-life absence).

### 2.1 Dual-Axis Relationship Model (`trust` vs. `affection` vs. `wariness`)

Separate what our current code conflates into distinct, orthogonal variables with real behavioral jobs:

| Axis | Range | Timescale | Meaning & Real-Cat Grounding | Primary Drivers |
| :--- | :---: | :---: | :--- | :--- |
| **`trust`** | `0.0..=1.0` | **Days → Months** (slow, earned) | Perceived safety & predictability with this human | Daily calm feeding, respected Stage 1–2 pauses (`+bonus`), slow blinks (rate-limited), gentle hand-sniffs; *gentle recoverable dip* (`<= -0.04/event`, floor `0.15`) on repeated rough handling / belly grabs / startles **within short window** (never from offline absence!) |
| **`affection`** | `0.0..=1.0` | **Hours → Weeks** (warmth/mood bond) | Active social craving & physical closeness warmth | Treats, brushing *with grain*, wand play catches, co-presence, kneading, welcome-back reunions; gently decays toward `0.5 * trust` baseline over days of ignoring |
| **`wariness`** *(new)* | `0.0..=1.0` | **Minutes → Hours** (`τ ≈ 600 s`, up to `2 h` if stacked) | Short-term situational caution after startling/pushy handling or unmet meal distress | Spikes on `Stage 6` (`+0.35`), forced `Belly/Paws` at low trust (`+0.25`), `startle_hit` (`+0.30`), fast rough drag (`+0.08/s`). Decays passively **and** drops quickly on calm space (`idle_hand`), slow blink, or high-value treat |
| **`sulk_timer_s`** *(new)* | `0.0..=180.0` | **Seconds → 3 min** | Active cold-shoulder / turned-back cooldown | Triggered by `overstim_stage == 6`, repeated `startle_hit`, unrequited `BegAtBowl` past meal window, or prolonged ignored awake solicitation |

#### Breed-Differentiated Starting Baseline & Non-Linear Trust Curve (`LOW` tuning)
Replace the cramped `[0.275, 0.299]` init (`physiology.rs:107`) and unbounded additive steps with **soft diminishing returns + daily session budget** so the **3-3-3 arc** (`19` §3.1) feels genuinely earned:

- **Init `trust_0`:** `(0.14 + 0.14 * agreeableness - 0.16 * neuroticism).clamp(0.06, 0.34)`
  - Russian Blue (`agree=0.58, neuro=0.74`): **`0.103`** (genuinely wary newcomer!)
  - Calico (`agree=0.46, neuro=0.42`): **`0.137`** (independent, crisp boundaries)
  - British Shorthair (`agree=0.52, neuro=0.28`): **`0.168`** (calm observer)
  - Siamese (`agree=0.84, neuro=0.32`): **`0.206`** (socially curious)
  - Orange Tabby (`agree=0.82, neuro=0.18`): **`0.226`** (cheerful, quickest to warm up)
- **Daily / Session Saturation (`trust_gain_today`):**
  - Per-action cooldowns: `slow_blink` cognitive cooldown `8.0 s` (`+0.008` first 3/day, decaying `×0.5` thereafter — **no 2-second exploit!**); `brush_stroke` cooldown `0.6 s` with grain check (against-grain adds `2× stim`, `0 trust`); `treat` bonus decays after `2/day` (satiety cap, `15` `I-05`).
  - **Soft daily trust ceiling:** `daily_trust_budget` caps full-efficiency gain at `~0.045/day` (Busy Workday 60 s/day = `~+0.03/day` → hits `trust >= 0.75` around Day 22–28, satisfying `15` §4.1 CI invariant; Pampered 10 min/day hits `0.75` around Day 16–20; **impossible** to rush to `1.00` in 1 session!).
  - **Consent Pause Bonus (`19` `W08`):** When `petting` transitions `true → false` while `overstim_stage ∈ {1, 2}` (player noticed the purr pause / ear angle and stopped voluntarily), award **`+0.010 trust`** (scaled by budget), **`wariness *= 0.6`**, and queue a reciprocal `SlowBlink`!

### 2.2 Five Relationship Stages (`BondStage`) — Concrete Behavioral Unlocks

Computed purely from `(trust, affection, wariness, homecoming_stage)` and exposed in `FrameSnapshot.cat`:

| Stage | Threshold (`effective_trust = trust - 0.35 * wariness`) | Approach & Greeting Behavior | Touch, Purr & Sleep Unlocks | Vocal & Gaze Style |
| :--- | :---: | :--- | :--- | :--- |
| **`0: WaryNewcomer`** | `< 0.20` | Stays near perimeter/box/perch; **refuses `HeadBunt`**; slow blink triggers ear-flick + cautious watch (no instant approach) | Chin purr capped at `0.15` (nervous silence until calm); sleeps only `CurledBall` / `Loaf`; `Knead` locked | Wide pupils, frequent ear radar, averts direct stare after `1.5 s` |
| **`1: CautiousSniff`** | `0.20 .. 0.38` | Approaches to `0.18 m` buffer, performs **`Sniff` offered hand** (`1.5–3 s`) before accepting cheek stroke | Soft quiet purr (`0.35–0.55`) on `Chin/Cheek`; `SlowBlink` reciprocated after **`1.2–2.0 s` beat**; `SideSprawl` stays locked | Soft rare `MeowSoft`; brief sideways eye glances |
| **`2: FamiliarRoommate`** | `0.38 .. 0.58` | Walks up cleanly for gentle **`HeadBunt`** after brief sniff; follows across anchors when `user_present` | Full `Chin/Cheek` purr (`0.70–0.85`); `SideSprawl` in sunbeam; autonomous `SlowBlink`; `Back` petting purr unlocked | Warm `TrillGreet` on meals & returns (`2 h+`) |
| **`3: TrustedFriend`** | `0.58 .. 0.80` | Greets at launch/return with vertical **`?`-hook tail** + double `TrillGreet` + figure-8 weave; drops plush mouse gift (`19` `W05`) | **`Knead` biscuits unlocked** (`trust >= 0.55`); `BellyUp` sunbeam naps (`>= 0.72`); `Loaf` beside pointer; calm `Cradle` prep (`>= 0.65`) | Expressive chatter & chirps; tracks owner warmly across room |
| **`4: Soulmate`** | `>= 0.80` | Instant calm recognition; unprompted slow-blink conversations; eager return celebrations; zero `startle_hit` on calm speed | `Belly/Paws` soft tolerance (`>= 0.85`); deep `0.95` chest purr; effortless `SideSprawl`/`BellyUp`; recovers from minor accidents rapidly | Unhurried soft trills, relaxed half-lidded bliss gaze (`0.72`) |

### 2.3 Compact Episodic Memory Ring Buffer (`~192 bytes`, Zero-Alloc)

Add `CompanionMemory` inline in `CatSimulation` (serialized inside `CAT0` v2):

```rust
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum MemoryEventKind {
    #[default]
    None = 0,
    GentleChinSession = 1,      // sustained gentle face petting
    ConsentPauseRespected = 2,  // stopped petting at Stage 1-2
    SlowBlinkReciprocated = 3,  // mutual slow-blink exchange
    WarmMealServed = 4,         // fresh wet meal served near routine window
    FavoriteTreatShared = 5,    // treat offered calmly
    OverstimStage6 = 6,         // pushed past Stage 5 -> gentle paw nudge
    BellyOrPawGrabLowTrust = 7, // invasive touch before trust >= 0.85
    StartledByFastHand = 8,     // cursor lunge startled cat
    EmptyBowlDisappointment = 9,// waited through routine meal window unfed
    StaleFoodRefused = 10,      // sniffed spoiled wet food & walked off
    DirtyTrayNoticed = 11,      // visited tray while tray_tidy < 0.35
    WarmReunionGreeted = 12,    // returned after >= 2h real-time absence
    IgnoredAwakeSulk = 13,      // sought owner awake with zero response
}

#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct MemoryEvent {
    pub kind: MemoryEventKind,  // 1 B
    pub zone_or_food: u8,       // 1 B (PetZone or FoodKind tag)
    pub severity: u8,           // 1 B (0..=255 scaled intensity)
    pub _pad: u8,               // 1 B
    pub sim_secs_at_event: u64, // 8 B (monotonic sim time for exact decay)
} // 12 B * 12 = 144 B ring buffer

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CompanionMemory {
    pub ring: [MemoryEvent; 12],
    pub write_idx: u8,
    pub wariness: f32,                 // 0..=1 situational caution (decays tau=600s)
    pub sulk_timer_s: f32,             // 0..=180 cold-shoulder duration
    pub sulk_reason: MemoryEventKind,  // drives specific body language & gaze
    pub pending_reunion_tier: u8,      // 0=none, 1=glance, 2=approach, 3=big_reunion
    pub pending_reunion_secs: u64,     // raw absence duration for greeting intensity
    pub daily_trust_gain_accum: f32,   // resets smoothly when local day rolls over
    pub last_trust_day_index: u32,
    pub slow_blink_cooldown_s: f32,
    pub slow_blink_pending_s: f32,     // 0.8..2.0s human->cat cognitive beat!
    pub last_pet_zone: u8,             // for zone-specific wariness ("remembers belly grab")
    pub zone_grudge: [f32; 8],         // per-PetZone sensitivity multiplier memory (tau=1800s)
    pub recent_stage6_count: u8,       // escalates wariness & sulk duration within 1h
    pub last_stage6_sim_secs: u64,
    pub food_affinity_wet: f32,        // -0.2..+0.5 learned preference
    pub food_affinity_dry: f32,
    pub positive_ledger: PositiveLedger, // zero-guilt counters (meals, blinks, reunions, pauses)
}
```

**Why `zone_grudge[8]` + `recent_stage6_count` matter (`HIGH` impact):**
- Grab her belly once at low trust → for the next ~30 minutes, merely *hovering* near her belly flattens her ears slightly and doubles `stimulation_load` gain — she literally remembers *"you grabbed my tummy earlier!"* Meanwhile, offering your hand politely near her chin earns faster trust recovery (`zone_grudge[Belly]` melts away smoothly once she sees you respect her space!).
- Push her to Stage 6 three times in an hour → escalates `sulk_timer_s` (`25 s → 65 s → 140 s`), raises `wariness` (`0.35 → 0.65 → 0.90`), applies a gentle recoverable `-0.025` trust dip (clamped above `0.15`), and triggers genuine turned-back sulking — zero cruelty, 100% authentic feline memory!

### 2.4 Real-Time Absence "Welcome Home" State Machine

Trigger **only** on real absences `raw_delta_secs >= 300` (fix the 1-second overwrite bug in `lib.rs:471`!). Store `pending_reunion_tier` and `pending_reunion_secs` in `CompanionMemory` so the **live** `BrainState::step` executes a multi-beat reunion once the user actually watches the frame:

| Absence Duration | Tier | Live `BrainState` Reunion Sequence | Vocal / Tail / Posture Payoff | Zero-Guilt Guarantee |
| :--- | :---: | :--- | :--- | :--- |
| `< 5 min` | `0` | None (preserves previous `offline_summary` intact!) | Normal continuation | No noisy recap churn |
| `5–30 min` | `1` | Head-snap ear swivel → look toward camera → if awake & bonded, `SlowBlink` | Subtle soft blink, zero interruption of deep nap | Seamless desktop switch |
| `30 min – 4 h` | `2` | Wakes from `LightNrem`/`Drowsy` → `StretchWake` → glances at owner → strolls closer (if `BondStage >= 2`) | Single `TrillGreet` (or `MeowSoft` if quiet breed), tail `0.72` | Never guilt-trips |
| `4 h – 18 h` | `3` | Wakes even from `DeepRem` → `StretchWake` → brisk walk (`0.22`) toward owner → `Sniff` / `HeadBunt` (trust-gated) → optional glance at bowl if `hunger > 0.50` | Double `TrillGreet` (spaced `1.4 s`), vertical **`?`-hook tail (`0.90`)**, `purr` boost `+0.25` for `20 s` | Warm greeting; normal food request |
| `>= 18 h` (Zero-Guilt!) | `3` (+flag) | Same Tier 3 reunion + **2× welcome-back `affection` & `trust` recovery** during first meal & chin scratch (`15` Law 2) + warm summary string (`"While you were away..."`) | Unmistakable glad-you're-home energy; respects `BondStage` (Day-1 shy cat peeks cautiously from perch instead of instant `HeadBunt`!) | Safety floor clamps `H<=0.72, T<=0.65, trust>=0.15, V>=-0.20` |

Also trigger a mini **Tier-1 / Tier-2 "Oh, You're Back!"** transition when `idle_user_secs` drops from `>= 1800 s` (30 min idle while app remained open) back to `0` on real pointer motion or key action!

### 2.5 True Learned Routine Anticipation (Fixing `routine_bins`!)

1. **Separate owner-served meals from autonomous grazing (`lib.rs:566,747`):**
   - Pass `owner_served_recently: bool` (true when fed by player via `serve_food()` or consumed within `20 min` of serving, **false** during autonomous offline kibble nibbling). Deposit KDE peaks **strictly** on owner-initiated meal times (`15` `I-01`) so background grazing never flattens the learned schedule!
2. **Replace hardcoded `7.5` / `19.0` in `brain.rs:1380-1389`:**
   - Compute `learned_anticipation(local_hour, &routine_bins, food_clock)`:
     - When `routine_bins` has total excess mass `< 0.08` (Days 1–2, before enough meals logged), softly blend `70%` default crepuscular `(7.5, 19.0)` + `30%` learned.
     - Once learned peaks emerge (`>= 3` owner-served meals), drive `meal_window_anticipation` **100% from `sample_circular_bins(hour + lead)`** with `lead = 0.42 h` (`25 min`) — peaking right before *this player's real breakfast/lunch/dinner hour*, even at `13:00` or `23:30`!
3. **Add `AnticipateMeal` behavior inside `step_beg_at_bowl` (`brain.rs:1005-1040`):**
   - Fires when `meal_anticipation >= 0.55` AND (`!has_edible_food` OR `food_kind == DryKibble` when wet-food routine peak is active) AND `hunger >= 0.32`.
   - **3-Phase Live Choreography:**
     - Phase 0: brisk walk to `FoodMat`, ear swivel forward.
     - Phase 1 (**Expectant Pacing**): alternates gentle `1.8–3.5 s` sit-and-glance-up-at-owner (`gaze -> owner_cam`), short `2.0 s` figure-8 pace (`FoodMat ↔ RoomCenter offset`), rising `TrillGreet → MeowSoft → MeowDemand` cadence (respecting breed `vocal_chattiness` & `FoodClock`).
     - Phase 2 (**Disappointed Sulk** if meal window passes `+45 min` unserved while `user_present`): logs `EmptyBowlDisappointment`, triggers mild `15 s` sulk back-turn near bowl (never cruel — vanishes instantly on feeding!).
   - Expose `meal_anticipation: f32` and `next_meal_eta_mins: f32` inside `FrameSnapshot.cat` for optional `CatWhisper` journal text (*"She's lingering by her dish — dinner is usually around 7 PM."*).

### 2.6 Authentic Sulking, Gaze Aversion & Body-Orientation Spec

Replace binary `facing_right: bool` with continuous heading & social-orientation outputs in `BrainOutput` and `CatVisualSnapshot`:
- `body_yaw_rad: f32` (continuous `-PI..=PI`, keeping `facing_right = cos(yaw) >= 0` for legacy 2D consumers!)
- `head_yaw_offset_rad: f32` (`-1.2..=1.2`, independent head turn — enables **looking back coldly over shoulder** while body stays turned away!)
- `gaze_aversion: f32` (`0.0..=1.0`, suppresses cursor lock in `biomechanics.rs:461-466` during `WaryNewcomer`, `Retreat`, and `Sulking`!)

**`IntentionKind::Sulk` (or `Retreat` Phase 3 + `Sulk` Intention, `brain.rs:1147-1191`):**
- **Triggers:**
  1. Post-`Retreat` (after `GentlePawPush` + hop to `WindowPerch`/`CardboardBox`/`Armchair`) when `wariness >= 0.25`.
  2. Repeated `EmptyBowlDisappointment` while `user_present`.
  3. High-`social_need` (`> 0.72`) + `BondStage >= 2` + `idle_user_secs` ignored for `> 10 min` after `SeekPlayer` went unanswered (`sulk_reason = IgnoredAwakeSulk`).
- **Observable Expression:**
  - Positions at safe perch/box edge (or rug facing window), sets **`body_yaw_rad` facing away from the cursor/camera** (`145°–180°` back turned!).
  - Ears angled mildly out/back (`ear_flatten = 0.22–0.38`, **NOT** overwritten by `GroomFace`!).
  - Tail low (`0.14–0.24`), slow annoyed tip flick (`0.40 Hz`, amp `0.32`).
  - `gaze_aversion = 0.85`: refuses eye contact, staring intently at the wall/window; once every `8–16 s`, performs a crisp **0.9 s peek-back** (`head_yaw_offset_rad` turns toward pointer/camera) to check if the human is still hovering or offering space!
- **Warm Exit Conditions (No Punishment Lock):**
  - Passive timer expires (`20–140 s`, scaled by `recent_stage6_count`), OR
  - Player gives calm space (cursor stops moving / stays far `> 0.45 m`) → halves decay rate timer, OR
  - Player sends gentle `SlowBlink` (after `wariness < 0.65`) or serves favorite treat → smooth ear soften → slow head-turn → cautious return!

### 2.7 Bug Fixes & `CAT0` v2 Persistence Migration

1. **Fix personality re-roll (`G7`):** Store immutable **`adoption_seed: u64`** separately from mutable `rng_state: u64` in `SavePayload`. `import_save_bytes` seeds `adopt_profile` exclusively from `adoption_seed` (for v1 saves, derive `adoption_seed` once on migration and freeze it forever).
2. **Persist missing live state:** Add `gut_buffer_kcal`, `dwell_secs`, `ritual_timer_s`, `disengage_timer_s`, `vocal_cooldown_s`, `body_yaw_rad`, and `CompanionMemory` into **`CAT0` v2** (keep `decode_cat0` supporting `version == 1` transparently by upgrading v1 bytes to v2 defaults: `BondStage` inferred from existing `trust`, `adoption_seed = payload.rng_seed`, empty memory ring, `HomecomingStage::LivingTogether` so existing saves never regress!).
3. **Add `name_utf8: [u8; 32]` + `pronoun: Pronoun` (`She`/`He`/`They`)** to `SavePayload` v2 and replace hardcoded `"she"/"her"` templates in `lib.rs:1219-1233` and `brain.rs:1208-1274`.
4. **Remove raw HUD percentage leaks:** Strip `Trust XX%` from `crates/cat-desktop/src/game.rs:521` (replace with crisp plain-English mood/bond whisper when hovered or inside journal, e.g., *"Warming up"* / *"Trusted friend"*), and gate `index.html:147-152` debug meters behind a dev-only toggle.
5. **Preserve `affection` & `trust` distinct outputs:** Drive purr warmth, `HeadBunt` vigor, greeting duration, and `SeekPlayer` proximity from `affection`, while gating belly/paw access, startle threshold, `BellyUp` posture, `Cradle`, and recovery speed from `trust`.

---

## Part 3 — Automated Relationship & Memory Proof Gates (Headless `cat-core`)

Add a dedicated `crates/cat-core/tests/companion_memory_arc.rs` suite to close every blind spot in `soak_30_days.rs`:

| Test Gate | Exact Scenario | Pass Assertion |
| :--- | :--- | :--- |
| **`personality_immutable_across_save_reload`** | Tick 500 frames (mutating RNG), export save, import save | All 9 `BreedBehaviorProfile` traits match **bit-for-bit** (`to_bits()`) |
| **`no_slow_blink_speedrun_exploit`** | Newly adopted Russian Blue; call `slow_blink()` 30 times in 3 s | `trust < 0.25` (cooldown + daily cap blocks instant max-out); reciprocation delayed `>= 0.8 s` |
| **`day1_shy_stranger_refuses_headbunt_and_loud_purr`** | `RussianBlue` Day 1 (`trust < 0.20`), trigger `SeekPlayer` + Chin pet | Zero `HeadBunt`, Chin `purr_intensity <= 0.20`, `Knead` blocked, `SlowBlink` not instant |
| **`consent_pause_at_stage1_beats_pushing_to_stage6`** | A: stop petting at Stage 1; B: push to Stage 6 three times | A gains higher `trust` + reciprocal `SlowBlink`; B builds `wariness >= 0.65`, `zone_grudge[Belly] > 0.3`, `sulk_timer_s >= 60.0` |
| **`sulk_turns_back_averts_gaze_and_peeks`** | Trigger Stage-6 retreat → sulk phase with pointer near cat | `body_yaw_rad` faces away from pointer (`|angle_to_ptr| > 2.2 rad`), `gaze_aversion >= 0.7`, ears remain angled (`>= 0.20`), at least 1 brief peek-back over 20 s |
| **`absence_reunion_fires_live_greeting_and_preserves_short_gap`** | (a) Restore save `+1 s`: `offline_summary` unchanged; (b) Restore save `+10 h` awake; (c) Restore save `+5 d` | (b) & (c) emit live `StretchWake` → approach → `TrillGreet` (`vocal_seq` increments) + `?`-tail (`>= 0.85`); (c) respects Zero-Guilt floor (`H<=0.72, T<=0.65, trust>=0.15`) |
| **`custom_meal_schedule_shifts_anticipation`** | Feed wet food at **`13:00` daily for 14 d** (no `07:30`/`19:00` meals) | At `12:40` (empty bowl, `hunger=0.55`): `BegAtBowl` scores higher than at `07:15` & `18:45`, pacing + owner-glance transitions emit |
| **`busy_workday_vs_pampered_30d_arc`** | Run `15` §4.1 Busy Workday (`60 s/d`) vs. Pampered (`10 min/d`) for 28 d | Both progress smoothly `WaryNewcomer → CautiousSniff → FamiliarRoommate → TrustedFriend` (`trust >= 0.75` by Day 28) with zero instant jumps |
| **`cat0_v1_migrates_cleanly_to_v2`** | Decode frozen `CAT0` v1 byte fixture | Loads without error, preserves drives/room/days, sets `adoption_seed`, keeps `HomecomingStage::LivingTogether` |
| **`gut_buffer_and_disengage_survive_reload`** | Feed wet meal → trigger Stage 6 → save → reload `+0 s` | `gut_buffer_kcal`, `wariness`, `sulk_timer_s`, and `disengage_timer_s` survive bit-exact |

---

## Key Code Citations Quick Index
- `crates/cat-core/src/lib.rs`: `107-160` (`new`), `212-216` (`idle_user_secs`), `281-294` (`slow_blink`/`brush_stroke` no cooldown), `353-380` (`export_save_bytes`, mutated `rng_seed`), `383-481` (`import_save_bytes`, trait re-roll, `1 s` offline bug), `786-888` (`settle_after_offline`, silent reunion), `1184-1234` (`format_offline_summary`, hardcoded `"she"` & false greeting claim).
- `crates/cat-core/src/physiology.rs`: `9` (`ROUTINE_TAU_SECS`), `38-39` (`55 s` stim half-life, `6 s` affect tau), `107-108` (`[0.275, 0.299]` flat init), `118-130` (`crepuscular_drive`), `175-200` (one-way meal trust + unconditional KDE deposit), `225-330` (`apply_pet`, `apply_slow_blink`, `apply_brush` — zero downward trust, zero cooldown, zero consent pause bonus), `333-338` (`apply_zero_guilt_floor`), `584-585` (only read of `affection`), `640-653` (`zone_stim_gain`), `691-767` (von Mises KDE).
- `crates/cat-core/src/brain.rs`: `338-386` (Tier-0 startle/overstim, `14–18 s` disengage), `433-453` (un-gated instant `slow_blink`), `583-585` (`facing_right: bool`), `766-771` (un-gated `Knead`), `1005-1040` (`step_beg_at_bowl` frozen sit), `1099-1145` (un-gated `HeadBunt`), `1147-1191` (`step_retreat` wipes clean in `4 s`), `1380-1389` (hardcoded `7.5`/`19.0` meal bell!), `1587-1642` (`score_seek_player`, `score_beg_at_bowl`), `1741-1756` (`choose_sleep_posture`).
- `crates/cat-core/src/biomechanics.rs`: `368-391` (instant `SlowBlink` trigger, `trust >= 0.45` autonomous), `449-474` (`step_gaze` locks pointer during retreat), `490-491` (`GroomFace` resets `ear_flatten`), `677-704` (`0.86` Chin purr even at `trust = 0.0`), `1006-1022` (`ambient_gaze_target` lacks sulk/aversion).
- `crates/cat-core/src/genome.rs`: `9-167` (breed traits), `340-351` (`adopt_profile` jitters all 9 traits).
- `crates/cat-core/src/save.rs`: `20-22` (`BODY_LEN = 300`), `52-76` (`SavePayload` omits memory/sulk/gut_buffer/adoption_seed), `176-181` (strict byte-length rejection).
- `crates/cat-core/tests/soak_30_days.rs`: `174-468` (range/sleep/hardcoded-hour tests), `859-934` (roundtrip without post-reload trait check).
- Downstream leaks: `crates/cat-desktop/src/game.rs:514-526` (`Trust XX%` title bar), `crates/cat-wasm/web/index.html:147-152` & `app.js:631-632` (raw `Trust`/`Affection` meters).
