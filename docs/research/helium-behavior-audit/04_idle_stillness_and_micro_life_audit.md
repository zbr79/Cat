# 04 — Idle Stillness, Breathing, Micro-Shifts & Living Presence Audit

**Author:** `he20-idle-micro-life` | **Confidence:** `HIGH` (all video frames & code lines inspected directly; sub-second timings < 1 s labeled `MED`/`GUESS` where 1 fps frame sampling cannot resolve waveform edges)
**Target complaint:** *"Our cat looks like a model that doesn't do anything. It doesn't feel like a real cat."*
**Scope:** Seconds 0–30 standing, sitting, and sleeping presence across `cat_3d_build/v3_cat_studio/03_morphs_rig_and_breed_gaits.py`, `build_v3_studio_card.py`, `crates/cat-core/src/biomechanics.rs`, `crates/cat-core/src/types.rs`, and `crates/cat-desktop/src/game.rs`. **Zero edits made to `<REPO_ROOT>`.**

---

## Executive Verdict (`HIGH`)

Our idle cat reads as a dead mannequin in seconds 0–30 for **two compounding structural reasons**:

1. **Inverted motion physics (continuous sine waves instead of punctuated stillness):** Real cats spend **~80–85% of awake idle time dead-still in locked fixations** punctuated by **< 0.5 s ballistic snaps** (eyes -> ears -> head -> pupil spike), heavy-lidded drowsy drifts, chin/paw micro-shifts, and irregular breathing pauses. Our Blender clips (`Idle_LookAround`, `Sit_Loaf`, `Flop_Melt`) **never stop moving**—running endless symmetric sine pendulums (`±33°` yaw, figure-8 neck/head loops, 30.00 BPM rigid pelvis bobbing, constant tail waves, pulsing sleeping eyelids).
2. **Total signal-drop chasm + unguarded clip/procedural double-stacking:** `crates/cat-core/src/biomechanics.rs` already computes pupil dilation, gaze, independent ears, whisker spread, tail posture, breathing BPM, REM twitches, and skin ripple—yet **both** `cat-desktop/src/game.rs:371-377` **and** `build_v3_studio_card.py:1546-1556` throw away **100% of those visual fields**. Worse, `build_v3_studio_card.py:1697-1701` **adds** a `-67.6°` procedural blink straight onto clips already keyed at `-68°` to `-74°`, slamming eyelids to **`-135.6°`..`-141.6°`**, while completely lacking nostril flare, whisker twitch, jaw/lip-lick/swallow, paw weight-shift, ribcage expansion, calm flank ripple, drowsy lid drift, and acoustic freeze-and-orient.

---

## 1. Timestamped Real-Cat Video Evidence (`HIGH`)

All four reference WebMs were watched natively via `view_file` (1 fps sampled frames; exact durations noted).

### 1.1 `cat_blinking.webm` (00:00–00:24, adult tabby sitting/crouched, close-up)
| Timestamp | Observed Real-Cat Behavior | Key Quantitative Detail |
|---|---|---|
| `00:00` | Alert front lock, narrow vertical slit pupils, ears flattened outward-sideways (cautious). | Eyes ~90% open; body completely still. |
| `00:01` | Asymmetric slow-blink onset: upper lid drops ~55%, lower cheek/lid lifts ~20%, slight **head pitch-down dip**. | Ears motionless; muzzle pads bunch upward. |
| `00:02` | Narrowed curved eye slits (~15% open), strong lower-lid squint lift. | Zero lateral head sway during blink. |
| `00:03` | Full **curved downward V/crescent seal** (not a straight bar); whisker pads soften forward; deepest head dip. | Peak closure held across >= 1 s frame window. |
| `00:04` | Reopens smoothly to ~80% (mild lingering outer-corner heaviness), head rises back up. | Total slow blink **~3.0–3.5 s** (vs our `0.20 s` / `1.60 s`). |
| `00:05–00:09` | **5 s locked stillness hold.** Eyes wide (~85–90%), micro-gaze drift down-left (`00:08` -> `00:09`). | Back hump rises/falls **~1–2 mm** only; **0° pendulum yaw**. |
| `00:10–00:11` | **Drowsy eye-heavy droop / mini half-blink:** upper lids sink to ~55% open and **hold 2 full seconds** without sealing. | Head stays level; no jaw/body shift. |
| `00:12` | Eyes snap back wide (~90%), tiny head reset. | Crisp recovery contrast vs `00:10–00:11`. |
| `00:13–00:15` | **3 s quiet hold**, slight 1–2 mm vertical posture settle (`00:13` vs `00:14`). | Ears still; zero tail/body oscillation. |
| `00:16–00:17` | **Ballistic orient turn** to cat's right (~22–28° yaw). Gaze shifts first; right ear tips slightly more erect (`00:17`). | Move completes inside ~1 s; spine/back completely anchored. |
| `00:18–00:24` | **7 s dead-still fixation** on off-camera target; subtle lid relaxation (`00:19–00:21`), slow dorsal breath rise (`00:23–00:24`). | **1 slow blink + 1 droop hold + 1 snap-and-lock in 24 s.** |

### 1.2 `cat_looking_finchen.webm` (00:00–00:55, adult calico loafed, paws tucked)
| Timestamp | Observed Real-Cat Behavior | Key Quantitative Detail |
|---|---|---|
| `00:00 -> 00:01` | Snaps from down-left (`yaw ~+35°`, `pitch ~-25°`) straight to camera (< 1 s). | Ears pop erect & cup forward; pupils expand moderately. |
| `00:01–00:04` | Quiet hold on lens with minor micro-drift left (`00:02–00:03`) and subtle ~8° curious head tilt (`00:04`). | Tucked front paws and torso 100% stationary. |
| `00:05–00:06` | **Upward alert snap (+15° pitch):** instant **~1.4–1.6× pupil area dilation** (dark wide orbs) + forward-cupped ears. | Held frozen **~2 s**. |
| `00:07–00:08` | Drops to lens level, tiny gaze drift downward. | Pupils shrink slightly toward neutral. |
| `00:09–00:10` | **Downward floor gaze (-25° pitch):** **automatic upper-eyelid droop (~55% open)** + narrower pupils + left ear rotated slightly outward. | Clear `gaze_y -> eyelid_open` coupling (`HIGH`). |
| `00:11–00:12` | Snaps back up to lens, tiny tilt (`00:12`). | Instant crisp transition. |
| `00:13–00:15` | Second **upward acoustic orient** — **3 s frozen hold**, wide dilated pupils, rigid cupped ears. | Zero pendulum sway. |
| `00:16–00:19` | Down-left **3 s hold** with heavy hooded upper lids; tiny ~2 mm cheek/head settle (`00:18` -> `00:19`). | Pupils visibly tighter than `00:14–00:15`. |
| `00:20–00:25` | Discrete target-to-target snaps: UP (`00:20`, 1 s) -> down-left (`00:21`, 1 s) -> right (`00:22`, independent ear swivel) -> UP (`00:23`, 1 s) -> down-left (`00:24–00:25`, 2 s). | **Discrete step-and-hold**, never smooth sinusoidal sweep. |
| `00:26–00:30` | **5 s calm forward-left hold**, subtle dorsal flank rise across tabby saddle. | Body stays anchored. |
| `00:31–00:38` | **7 s acoustic freeze-and-orient UP-right:** maximum pupil dilation (`00:32`), body petrified; drifts ~3–5° toward lens at `00:36` while holding ear cup. | Longest stillness lock in clip (`00:32–00:38`). |
| `00:39–00:43` | Down-left **5 s hold**, heavy upper lids, slight right-ear lateral roll (`00:42`). | Subtle dorsal breath only. |
| `00:44–00:49` | **6 s bright camera lock**, micro-glance left at `00:49`. | Alert stillness. |
| `00:50–00:55` | UP-left (`00:50–00:52`, 3 s) -> slight half-close relax (`00:53`) -> heavy hooded down-left (`00:54`, ~40% open) -> camera (`00:55`). | **0 full blinks in 55 full seconds!** |

### 1.3 `cat_looking_lotti.webm` (00:00–00:52, adult bicolor curled in cardboard box)
| Timestamp | Observed Real-Cat Behavior | Key Quantitative Detail |
|---|---|---|
| `00:00–00:04` | Head down watching floor. Another cat enters bottom-right (`00:04`) — **body remains 100% motionless**, focus locks. | Zero startle jump on minor visual cue. |
| `00:05–00:09` | Slow attentive head raise (~15°) tracking target, pupils expand, front paw resting curled on bed. | Smooth tracking only when following live target. |
| `00:10–00:15` | **Chin-on-paw micro-repositioning:** lowers chin directly behind/onto white wrist (changes contact from beside paw `00:08–00:09` to tucked behind `00:10, 00:14`), peering intently over paw. | Classic small postural comfort/concealment shift (`HIGH`). |
| `00:16–00:23` | Raises head slightly -> **7 s near-total freeze** tracking small movements (`00:21` slight right shift, `00:22` down). | Zero periodic oscillation. |
| `00:24–00:31` | Alternates chin-on-paw tuck (`00:24–00:26`, 3 s; `00:30–00:31`, 2 s) and upright watch (`00:27–00:29`, 3 s). | Organic irregular dwell lengths (`2–7 s`). |
| `00:32–00:36` | **Textbook acoustic freeze-and-orient:** snaps straight UP, **ears tightly cupped forward like radar dishes**, **pupils explode wide round**, neck extended vertically, **petrified 5 s lock**. | `0°` drift for 5 consecutive frames. |
| `00:37–00:41` | Drops down-left (`00:37–00:39`, 3 s), relaxes ears slightly, checks center (`00:40–00:41`). | Fast recovery back to neutral scan. |
| `00:42–00:47` | **Second acoustic freeze-and-orient** (`00:42–00:43` UP -> `00:44–00:47` slow micro-pan left with locked forward ears & wide pupils). | **6 s high-vigilance lock.** |
| `00:48–00:52` | Lowers chin back to paw/bed, calm watchful hold (**5 s**). | **0 full blinks in 52 full seconds!** |

### 1.4 `cat_sleeping_micro.webm` (00:00–03:01, Kitten Academy; sleeping micro-life at `00:31–02:56`)
*(Honest note: `00:00–00:07` is logo/static; `00:08–00:28` is two calicos eating [bonus: lip-lick clearly visible at `00:08`]; `00:31–02:56` features **kittens**, whose respiratory rate ~30–35 BPM is faster than adult cats' 18–22 BPM, and 1 fps sampling cannot resolve < 500 ms nostril-flare or whisker-dart waveforms directly — those micro-timings are flagged `MED`/`GUESS` below.)*

| Timestamp | Observed Real-Cat Behavior | Key Quantitative Detail |
|---|---|---|
| `00:31–00:45` | Ginger/white kitten asleep on back/side. **Soft parted slack jaw** showing pink lower lip edge; **belly/flank rises unevenly** (rib/abdomen phase lag); paw pads totally limp. | Kitten breathing ~30–35 BPM (`MED`); adult rest target is 18–22 BPM (`HIGH`, matching `biomechanics.rs`). |
| `00:46–01:21` | **35 s extreme nose/nostril/mouth/whisker macro.** Subtle **nasal-ala flare & philtrum darkening/widening on inhale** (`00:50, 00:56, 01:02, 01:10`); **whisker-pad puff** subtly expands; **1–2 mm slack-mouth gap modulation**; eyelids sealed in **curved smile-slit** with tiny inner-corner REM tension flickers (`00:52, 00:58, 01:14`); whisker-pad micro-twitches (`00:56–01:00`, `01:08–01:12`). | Sub-second flutter timing `MED` (requires >= 30 fps ref for exact ms curve). |
| `01:22–01:26` | Pull-back reveals relaxed toe-bean paw and slow flank heave. | Zero rhythmic rigid pelvis bounce. |
| `01:30–02:01` | Second sleeping kitten macro (`01:34–02:01`): damp pink asymmetric nostrils; **ear-tip subtle twitch/fold** (`01:35 -> 01:39 -> 01:47 -> 01:55`); philtrum/upper-lip breathing micro-pulse (`01:43–01:59`); single whisker micro-twitch. | Independent ear & whisker micro-life persists *during sleep*. |
| `02:02–02:17` | Pan to sibling sleeping head-back with **closed relaxed mouth** (shows state contrast: closed vs slack-open jaw). | Subtle nose/flank breathing only. |
| `02:18–02:28` | **Spontaneous wake & reposition:** opens **heavy drowsy half-eyes (~40–50%)**, lifts head, twists spine, steps over sibling. | Heavy-eyed groggy wake (not instant 100% open pop!). |
| `02:29–02:36` | **Paw-test & progressive droop re-sleep:** plants wide front paw kneading fleece (`02:31`), lowers chin, eyelids droop progressively **`02:34` (~45%) -> `02:35` (~25%) -> `02:36` (sealed!)**. | Smooth ~2.5 s eye-heavy sleep closure curve. |
| `02:37–02:46` | Brief micro-check (`02:39–02:40`, half-open eyes) -> seals shut (`02:41–02:44`) & **tucks front paw neatly under chin**. | Classic two-stage settle & tuck. |

### 1.5 Real-Cat vs Current `v3` Quantitative Comparison (`HIGH`)
| Metric | Real Cat (4 Videos) | Current `v3` Studio (`Idle` / `Sit` / `Nap`) | Verdict |
|---|---|---|---|
| Head stillness duty cycle | **~80–85%** dead-still (`1.0–7.0 s` holds) | **0%** (continuous `sin`/`cos` every frame) | **P0 FAIL** |
| Head turn profile | `< 0.5–1.0 s` snap + gaze-lead + hold | Endless `6.0 s` (`Idle`) / `4.0 s` (`Sit`) figure-8 sine | **P0 FAIL** |
| Full blinks / min (alert) | **0–2.5 / min** (`0` in 55 s `finchen`, `0` in 52 s `lotti`) | **~29–39 / min** (`20` clip + `~9–19` JS stacked!) | **P0 FAIL** |
| Slow-blink duration & shape | **~3.0–3.5 s**, curved V-seam, lower-lid lift, head dip | `0.20 s` JS `sin` (upper only, **stacks to `-135.6°`!**) | **P0 FAIL** |
| Drowsy eye-heavy droop | Holds `40–55%` for `2–5 s`; progressive wake/sleep | Static `0.44` in `biomechanics.rs`; **0% rendered** | **P0 FAIL** |
| Breathing rate (awake / nap) | Variable + pause + sighs; **18–22 BPM** adult nap | Exact **30.00 BPM** metronome in **ALL 3 clips** | **P0 FAIL** |
| Breathing deformation | Ribcage/abdomen expansion + nostril/pad puff | Rigid `Pelvis` Z shift (`±1.4..2.5 mm`); `0` rib expansion | **P1 FAIL** |
| Paw / chin micro-shifts | Shifts wrist/chin/paw (`lotti @ 00:10`, `sleep @ 02:31, 02:41`) | **0** (all 4 IK targets hardcoded constants forever) | **P1 FAIL** |
| Acoustic freeze-and-orient | `0.15 s` snap, radar ears, wide pupils, `5–7 s` lock | **0** (random ping-pong ear flicks every 6.0 s) | **P0 FAIL** |
| Flank/skin ripple, swallow, lip-lick | Present in calm/eating/sleep (`eating @ 00:08`, macro) | **0** (`back_skin_ripple` locked to `overstim == 3`) | **P1 FAIL** |

---

## 2. Seconds 0–30 "Dead Mannequin" Diagnosis (`HIGH`)

What a user actually sees during the **first 30 seconds** in `sunbeam_cats_3d_live.html` (`build_v3_studio_card.py`):

| Time Window | Standing (`Idle_LookAround`) | Sitting (`Sit_Loaf`) | Sleeping (`Flop_Melt`) |
|---|---|---|---|
| **0–6 s** | Starts inside `wanderCountdown = 7.5 s` (`:889`). Plays 1 exact `6.0 s` sinusoidal head pendulum (`±33°`), **0.0 mm** paw shift, **3** rigid 30.0 BPM pelvis bobs, **1** left + **1** right identical ear flick (`ph=0.16, 0.62`), **2** clip blinks (`-68°`) + **1–2** JS blinks (`-67.6°` stacking to **`-135.6°`**!). | `4.0 s` clip plays 1.5×. **Continuous Lissajous figure-8 head weave** (`Neck` `sin` vs `Head` `cos`, `:1033-1035`). Frozen wide paws. Rigid 30.0 BPM bob. Double-stacked blinks (`-78°..-135.6°`!). | **Pant-like 30.0 BPM** breathing (40–65% too fast for sleep!). **Eyelids rhythmically pulse open/closed** (`-62° ↔ -74°` sine `:1068-1069`), **PLUS unguarded JS blink slams them to `-141.6°`!** Zero nostril/lip/paw/ear twitch. |
| **6–12 s** | Identical **2nd** pendulum cycle begins (`6.0–12.0 s`). Around `7.5 s` (`:889`), cat spontaneously turns & walks away — **unless user is in Head Macro (`camMode === 1`, `:1582`), which freezes the cat in this exact 6 s loop forever!** | Cycles 1.5–3.0 identical to 0–6 s. Zero weight shift, zero tail stillness (continuous `sin(t)` sway `:1050`), zero acoustic reaction to room silence, zero drowsy lid drift. | Cycles 1.5–3.0 identical. Zero REM flutter, zero jaw slack/sigh, zero ear-tip twitch, zero side/belly rib heave. |
| **12–30 s** | Repeats identical `6.0 s` loop **5 full times** (or interrupts with `8.5–13.5 s` wander `:1585`). Zero curiosity sniff, zero swallow, zero lip-lick, zero flank shiver, zero pupil dilation change (`iris` emissive static `:1339`), zero `Eye_L/R` eyeball saccade (`0` keyframes in `03_morphs...py`). | Repeats identical `4.0 s` loop **7.5 full times**. Moving the mouse only pushes head `±10.2°` (`mouseNdcX * 0.24 * 0.74`, `:1674, 1680-1686`). Zero spontaneous alert snap or drowsy blink-to-nap drift. | Repeats identical `4.0 s` loop **7.5 full times**. Mouse tracking disabled (`:1679`), yet JS blinks STILL run (`:1690-1701`). Completely dead statue gently bobbing `±2.5 mm` at 30.0 BPM. |

**Why it feels lifeless even before you notice bugs:** Your visual cortex expects *zero-derivative stillness broken by fast organic events* (and tiny breathing/nostril/whisker signs that a warm body is inside the fur). Continuous `sin(t)` motion + constant 30 BPM bounce + static pupils/eyes/nostrils/whiskers instantly triggers the **"screensaver animatronic"** uncanny valley within **2–3 seconds**.

---

## 3. Code-Cited Defect Report (P0 / P1 / P2)

### D1 — **P0:** Sinusoidal Pendulum Head-Sway & Lissajous Figure-8 Loop
- **`03_morphs_rig_and_breed_gaits.py:894-896, 910-913`** (`Idle_LookAround`):
  `look_yaw = -38.0 * sin(t) - 6.0 * sin(3t)` (flat-ish double-bumped ±32–34° oscillation with 0.9° wobble, never zero-velocity hold), `look_pitch = 4.5 * sin(2t + 0.4)`, `look_tilt = 7.5 * sin(t + 0.5)`. Distributed `0.10` Chest / `0.28` Neck1 / `0.32` Neck2 / `0.30` Head. Loops identically every `6.0 s` (`180` frames / `30` fps).
- **`03_morphs_rig_and_breed_gaits.py:1033-1035`** (`Sit_Loaf`):
  `Neck1 = 7 * sin(t)`, `Neck2 = 9 * sin(t)`, `Head = 10 * cos(t)` — `sin` vs `cos` 90° phase offset forces the head to draw a **non-stop figure-8 loop (`18.9°` peak yaw)** every `4.0 s`.
- **`03_morphs_rig_and_breed_gaits.py:1065`** (`Flop_Melt`):
  Sleeping head continuously rocks roll `7.0 - 2.0 * sin(t)` every `4.0 s` (zero rest stillness).
- **Evidence vs reality:** `cat_blinking.webm @ 00:05–00:15, 00:18–00:24`, `cat_looking_finchen.webm @ 00:05–00:06, 00:13–00:15, 00:32–00:38, 00:44–00:49`, `cat_looking_lotti.webm @ 00:17–00:23, 00:32–00:36` all show **1–7 s zero-velocity locked holds**.

### D2 — **P0:** Uniform Metronomic 30.00 BPM Breathing + Rigid Stone Bob + JS Mismatch
- **`03_morphs_rig_and_breed_gaits.py:890, 1025, 1056`**:
  - `Idle_LookAround` (`6.0 s`): `br = sin(t * 3.0)` → **exact 30.00 BPM** (`2.00 s` symmetric sine).
  - `Sit_Loaf` (`4.0 s`): `br = sin(t * 2.0)` → **exact 30.00 BPM**.
  - `Flop_Melt` (`4.0 s`): `br = sin(t * 2.0)` → **exact 30.00 BPM while sleeping** (real adult nap = 18–22 BPM; **40–65% too fast**!).
- **Rigid pelvis shift, zero ribcage deformation (`:906, 1028, 1058`):** Only translates `Pelvis.z` by `±1.4 mm` (`Idle`), `±2.0 mm` (`Sit`), `±2.5 mm` (`Flop`) + tiny spine pitch. **No `Ribs`, `Flank`, `Sternum`, or `Belly` bone (`ALL_BONES:687-695`)**, no breathing morph target, no shader inflation vertex offset.
- **`crates/cat-core/src/biomechanics.rs:290-308`**: Linear phase ramp (`breathing_phase += dt * cps`, zero waveform asymmetry, zero post-expiratory rest pause, zero breath-to-breath amplitude/period jitter, zero periodic deep sigh, zero posture coupling). **Bug in `DeepRem` (`:265, 292-294`):** `irregularity` reads `self.rem_twitch_phase`, which **freezes at a constant value** during the `3.0–8.5 s` gaps between bursts (`:277`), collapsing REM breathing back into a flat metronome!
- **`build_v3_studio_card.py:837`**: JS fallback mirror hardcodes `breath_phase += dt * 0.35` (**21.0 BPM**), desynced from the 30.0 BPM clip, and `audio.update(snap)` receives phase while visuals ignore it completely.

### D3 — **P0:** Unguarded Eyelid Double-Stacking (`-135.6°` to `-141.6°`!) + Upper-Only Lid Shell
- **`03_morphs_rig_and_breed_gaits.py:916-917, 1038-1039, 1068-1069`** keyframe `Eyelid_L/R.rotation_euler.x` down to **`-68°`** (`Idle` twice every 6 s + `Sit` once every 4 s) and **pulsing `-62°..-74°`** every 4 s in `Flop_Melt` (sleeping eyelids literally throb!).
- **`build_v3_studio_card.py:1656-1657, 1690-1701`**: Adds `appliedBlink = -Math.sin(blinkPhase * Math.PI) * 1.18` rad (**`-67.6°`**) **unconditionally on top of the mixer pose** every `3.2–6.7 s` (`:1692`) — even during `Flop_Melt`, `Eat_Drink`, and clip-keyed blinks! Peak combined rotation hits **`-135.6°` (`Idle`/`Sit`)** and **`-141.6°` (`Flop_Melt`)**, plunging eyelids straight through the eye/cheek mesh! Note also variable misnomer `slowBlinkDur = 0.20` (`:894, 1695`) — it is a fast symmetric `sin`, never a slow blink.
- **`03_morphs_rig_and_breed_gaits.py:174-217`**: `Cat_Eyelid_L/R` is **upper-lid only** (0% lower-lid lift), impossible to produce the crescent V-seam seen in `cat_blinking.webm @ 00:02–00:03` or curved smile-slit in `cat_sleeping_micro.webm @ 00:50–01:20`.
- **`crates/cat-core/src/biomechanics.rs:8, 994-1004`**: `slow_blink_closure` is a symmetric-ish flat-top trapezoid (`0.40 s` close / `0.72 s` flat 1.0 hold / `0.48 s` open = `1.60 s`), lacking real ~3.0–3.5 s cadence, head-dip coupling, and curved reopen linger (`cat_blinking.webm @ 00:04`).

### D4 — **P0:** Zero Drowsy Eye-Heavy Droop, Down-Gaze Lid Tracking & Alert Suppression
- **`crates/cat-core/src/biomechanics.rs:945-968`**: `resting_eyelid_aperture` returns flat constants (`0.44` for `Drowsy`, `0.72` calm, `0.88` default). Zero slow heavy-lid drift/nod oscillator (`0.88 -> 0.50 -> 0.35 -> 0.85`), zero mini half-blink hold (`cat_blinking.webm @ 00:10–00:11`), **zero `gaze_y` coupling** (real down-gaze drops upper lid to ~45–55%, `finchen @ 00:09–00:10, 00:39–00:41, 00:54`), and blink suppression only checks `is_stalking` (`:374`) — NOT acoustic freeze or alert target fixation (`0` blinks in 55 s `finchen` and 52 s `lotti`).
- **`build_v3_studio_card.py:1546-1556`**: Ignores `eyelid_open` and `blink_mode` entirely; calling `wasm.cat_slow_blink()` inside `doPet()` (`:1005`) produces **zero visual blink**.

### D5 — **P1:** Zero Paw Weight-Repositioning & Bolted-to-Floor Stances
- **`03_morphs_rig_and_breed_gaits.py:922-925, 1045-1048, 1075-1078`**: All 4 leg IK targets are hardcoded immutable constants across `Idle_LookAround`, `Sit_Loaf`, and `Flop_Melt`, with `curl = 0.0` and `Pelvis.x = 0.0` (`:906, 1028, 1058`).
- **Missing micro-shifts:** Zero standing forepaw weight-transfer (left/right hip/chest CoM shift), zero paw lift/toe-reset, zero sit-to-tuck forepaw slide, zero loaf chin-on-paw repositioning (`lotti @ 00:10, 00:24, 00:30`), zero waking paw-test/tuck (`sleeping_micro @ 02:31, 02:41`).

### D6 — **P1:** Zero Nostril Flare, Whisker Micro-Twitch, Jaw Slack, Swallow & Lip-Lick
- **`03_morphs_rig_and_breed_gaits.py:552, 687-695`**: `ALL_BONES` has **NO `Jaw`, `Tongue`, `Nostril`, `WhiskerPad`, or `LowerLip`**. `whiskers` mesh is rigidly bound 100% to `Head` (`:552`).
- **`crates/cat-core/src/biomechanics.rs:568-596`**: `whisker_spread` is a single slow scalar frozen at `0.08` (calm awake, `:588`) and `0.0` (sleeping `LightNrem`, `:574`), moving only in `DeepRem` (`:592`). Zero sniff-burst oscillation (4–7 Hz), zero breath-coupled micro-puff, zero unilateral L/R twitch, zero nostril channel, zero swallow/throat bob, zero lip-lick, zero deep-sleep slack jaw (`sleeping_micro @ 00:31–01:21`).
- **`types.rs:852-884`**: `CatVisualSnapshot` lacks any fields for `nostril_flare`, `jaw_open`, `lip_lick_phase`, `swallow_phase`, `whisker_twitch_l/r`, or `drowsy_droop`.

### D7 — **P1:** Zero Spontaneous Skin / Flank Ripple (`panniculus`)
- **`crates/cat-core/src/biomechanics.rs:772-790`**: `back_skin_ripple` is **strictly gated on `overstim_stage == 3` (`:772`) or `overstim_stage == 4 && petting` (`:781`)**. For normal idle (`overstim_stage == 0`), it decays to and locks at **`0.0` forever** (`:786-788`).
- **Missing:** Rare spontaneous calm dorsal/flank muscle ripple (`panniculus` twitch, ~1–2% chance/10 s or ear-tickle/dust trigger), plus zero vertex-shader wave ripple in `build_v3_studio_card.py:1390-1427`.

### D8 — **P0:** Zero Acoustic Freeze-and-Orient Reflex + Dead `Eye_L/R` + Ping-Pong Ears
- **`03_morphs_rig_and_breed_gaits.py:689, 548-550`**: `Eye_L` and `Eye_R` bones exist and carry iris/cornea, **yet receive ZERO keyframes in all 1209 lines** (0 eye-lead-head saccades).
- **`03_morphs_rig_and_breed_gaits.py:903-904, 914-915`**: Ears perform deterministic mirror-symmetric flicks at `ph=0.16` (left) and `ph=0.62` (right) every `6.0 s` forever.
- **`crates/cat-core/src/biomechanics.rs:513-558`**: `ear_scan_timer_s` (`2.0–5.5 s`, `:515`) randomizes **both** ears simultaneously rather than discrete unilateral swivels; only listens to `pointer` (`:530-555`) or `toy_active` (`:526`) — **zero ambient room sound stimulus**, **zero freeze-and-orient state** (`startle -> body freeze -> radar ear cup -> ballistic head snap -> pupil spike -> 3–7 s lock`).
- **Subtle `step_gaze` bug (`biomechanics.rs:444-447, 461`):** `pointer_x > 0.001 || pointer_y > 0.001` marks a parked cursor as "present" whenever `pointer_dist < 0.38`, silently overriding ambient idle gaze even when the user isn't moving the mouse!

### D9 — **P1:** Continuous Base-to-Tip Tail Sine Pendulum
- **`03_morphs_rig_and_breed_gaits.py:919, 1050, 1080`**: All 6 tail bones (`Tail1..6`) oscillate endlessly in `sin(t - 0.45 * i)` across `Idle`, `Sit`, and `Flop`.
- **`crates/cat-core/src/biomechanics.rs:606-620, 931, 941`**: Outputs continuous `(tail_phase * TAU).sin()` at `0.40 Hz, amp 0.14` (calm awake) and `0.15 Hz, amp 0.03` (asleep). Zero intermittent rest stillness with isolated **distal-tip flicks (`Tail4..6` only)**.

### D10 — **P0:** Total Engine-to-Renderer Signal Drop + Weak Pointer Gaze + Head-Macro Trap
- **`crates/cat-desktop/src/game.rs:371-377`**: Extracts **only** `snap.cat.anchor` and `snap.cat.posture` (plus `lamp_on`, `food_fill`, `water_fill`). **19 biomechanical visual signals dropped.**
- **`build_v3_studio_card.py:1546-1556`**: Reads **only** `drives.hunger/thirst/trust` + `audio`. **All `snap.cat.*` pose/face/pupil/ear/whisker/tail/ripple fields dropped.**
- **`build_v3_studio_card.py:1666-1688`**: Pointer gaze cap is only `±10.2°` (`mouseNdcX * 0.24 * (0.44 + 0.30)`), suppressed in `Flop_Melt` (`:1679`), and layered weakly over the `±33°` sine pendulum.
- **`build_v3_studio_card.py:1582`**: Head Macro (`camMode === 1`) disables `wanderCountdown`, stranding close-up inspection in an endless 6 s mannequin loop.
- **`build_v3_studio_card.py:1089-1098, 1333-1341`**: Static iris textures with `emissiveIntensity: 0.20` and **zero pupil dilation shader**.

---

## 4. Exact Micro-Life Scheduler Spec (Drop-In Rust + Renderer)

### 4.1 Single-Source-of-Truth Layer Contract
1. **Strip baked micro-motion from base idle clips:** `Idle_LookAround` (split into neutral `Idle_Stand_Neutral`), `Sit_Loaf`, and `Flop_Melt` become **pure neutral posture foundations** — **0°** baked yaw sweep, **0°** baked eyelid blink/pulse, **0°** baked ear flicks, **0 mm** baked pelvis breath bob, **0°** baked tail sine.
2. **All living presence runs deterministically in `cat-core` (`MicroLifeScheduler` inside `biomechanics.rs`)**, serialized in `CatVisualSnapshot`, and **actually applied** in BOTH `cat-desktop` (`wgpu`/WGSL) and WebGL2 studio card (`build_v3_studio_card.py`). Never stack mixer clips on top of procedural eyelids/head/ears.

### 4.2 `CatVisualSnapshot` Delta (Zero Heap Allocations, +52 Bytes)
Add to `CatVisualSnapshot` (`crates/cat-core/src/types.rs:852-884`):
```rust
// Gaze & Punctuated Head Orient (offsets relative to neutral posture, radians)
pub head_yaw_rad: f32,          // [-1.40, +1.40], ballistic snap + locked hold
pub head_pitch_rad: f32,        // [-0.55, +0.48], up/down orient
pub head_roll_rad: f32,         // [-0.28, +0.28], curious tilt
pub eye_yaw_rad: f32,           // [-0.26, +0.26], leads head by 70–110 ms
pub eye_pitch_rad: f32,         // [-0.22, +0.22], drives upper-lid droop
// Multi-channel Eyelids & Drowsiness
pub eyelid_upper_l: f32,        // [0.0..1.0], 1=open, 0=sealed
pub eyelid_upper_r: f32,        // [0.0..1.0], slight L/R async (<=25 ms)
pub eyelid_lower_squint: f32,   // [0.0..1.0], 0.25–0.35 on slow blink / smile
// Respiration & Flank/Skin
pub breath_chest_amp: f32,      // [0.0..1.0], shaped inhale/exhale/pause waveform
pub breath_belly_amp: f32,      // [0.0..1.0], phase-lagged +0.08..0.12 cycles
pub skin_ripple_u: f32,         // [0.0..1.0], travel wave head->rump when back_skin_ripple > 0
// Facial Micro-Life
pub nostril_flare: f32,         // [0.0..1.0], breath-coupled + 4–7 Hz sniff bursts
pub whisker_twitch_l: f32,      // [-1.0..1.0], independent L pad micro-dart
pub whisker_twitch_r: f32,      // [-1.0..1.0], independent R pad micro-dart
pub jaw_open: f32,              // [0.0..1.0], slack sleep (0.08–0.18), lip-lick (0.28), yawn (1.0)
pub tongue_out: f32,            // [0.0..1.0], lip-lick/mlem & yawn curl
pub swallow_pulse: f32,         // [0.0..1.0], throat/chin dip-and-swallow wave
// Posture Micro-Shifts & Tail Tip
pub com_shift_x_m: f32,         // [-0.014, +0.014], weight shift across forepaws/hips
pub paw_shift_leg: u8,          // 0=none, 1=FL, 2=FR, 3=BL, 4=BR, 5=chin_on_paw
pub paw_shift_phase: f32,       // [0.0..1.0], lift/re-plant or tuck envelope
pub tail_tip_flick: f32,        // [-1.0..1.0], distal Tail4..6 only (base stationary)
pub orient_alert_active: bool,  // true during acoustic freeze-and-orient lock
```

### 4.3 Exact 8-Channel Stochastic Scheduler Math (`cat-core`, `SplitMix64`)

Use **fixed-dt critically damped springs** (`DampedSpring::step`, existing in `biomechanics.rs:35`) for muscle execution, driven by **stochastic discrete event generators** (never pure periodic `sin(t)`):

| # | Channel | Event Distribution / Waveform | Target Params & Exact Coupling |
|---|---|---|---|
| **1** | **Punctuated Fixation & Ballistic Orient** | Hold timer `T_hold = 1.4 + 5.6 * u^1.6` s (`1.4–7.0 s`, skewed toward `2–4.5 s`). Pick target `POI` (window, floor spot, ceiling shadow, cursor, user). **3-stage onset:** (a) `t=0 ms`: `eye_yaw/pitch` snap (`ω=42`); (b) `t=70–110 ms`: `head_yaw/pitch/roll` ballistic spring (`ω=18` alert / `10` calm, slight overshoot allowed); (c) `hold`: velocity ≈ 0 (`±0.4°` drift OU noise only). | **80–85%** stillness duty cycle. Upward look (`pitch > +0.18 rad`): `+0.22` pupil boost, `ear_cup` forward. Downward look (`pitch < -0.15 rad`): upper lid droops `-0.35 * (-pitch / 0.45)`. |
| **2** | **Organic Respiration Engine** | Per-breath period `P_n = P_base * exp(clamp(ou_noise, -0.14, +0.18))` (`CV >= 8%`). Asymmetric **3-segment shape** on `u ∈ [0,1)`: **inhale** `0..0.34` (`0.5 - 0.5*cos(pi*u/0.34)`), **passive exhale** `0.34..0.78` (`exp(-3.4*(u-0.34)/0.44)` smooth fall to `0`), **rest pause** `0.78..1.00` (flat `0.00–0.04`). **Deep sigh:** every `45–90 s` (calm/drowsy/sleep), next breath scales **`1.55×` amp, `1.45×` period**, audible subtle exhale. | **Posture BPM:** Awake alert `26–34`, Awake calm `22–28`, Loaf/Drowsy `19–24`, LightNrem `17–21`, DeepRem `18–25` (decoupled from `rem_twitch_phase` freeze bug using continuous OU jitter!). **Deformation:** `breath_belly_amp` lags chest by `+0.10` cycle; drives ribcage lateral scale `+2.5–4.5%`, dorsal spine `+3–6 mm` (NOT whole-pelvis rigid bounce!). |
| **3** | **Multi-Mode Blink & Drowsy Droop** | Refractory inter-blink `T_blk`: Alert `18–55 s` (`0.15×` rate during `orient_alert_active` or `CrouchStalk`), Calm `6–16 s`, Drowsy `3–8 s`. **4 modes:** (a) *Normal* `0.18–0.24 s` (`70%` upper / `30%` lower, `15 ms` L/R lag); (b) *Slow Blink* `2.4–3.4 s` (`0.8 s` eased close + `0.9–1.3 s` V-seam hold w/ `-0.10 rad` head dip + `0.7–1.3 s` slow reopen w/ `0.25 s` linger at `0.75` open); (c) *Mini Half-Blink* (`cat_blinking @ 00:10–00:11`): drops to `0.50–0.58`, holds `1.2–2.4 s`, snaps back; (d) *Drowsy Heavy-Lid Drift*: OU wave lowers ceiling from `0.85 -> 0.42 -> 0.25 -> snap 0.78` over `3–6 s` when `sleep_pressure > 0.55` or `Drowsy`. | **Guard:** Base animation clips contain **0°** eyelid tracks. Sleeping (`LightNrem`): sealed `0.00–0.02` + curved smile-squint `0.18`. `DeepRem`: sealed + flutter burst `0.03–0.16` during `rem_twitch > 0.2`. |
| **4** | **Acoustic Freeze-and-Orient** | Ambient micro-sound Poisson stream (`λ = 1 / 22 s` calm indoor: distant bird, wood creak, fridge hum, user click/keystroke/fast cursor). **4-stage reflex:** (1) `0–120 ms` **Freeze** (cancel tail/paw/blink/gaze drift, lock CoM); (2) `40–180 ms` **Radar Ear Cup** (`ear_l/r` snap symmetrically forward/side toward azimuth `az` in `[-1,1]`); (3) `100–260 ms` **Ballistic Head Snap + Pupil Spike** (`+0.30` dilation, `ω=18`); (4) `2.5–6.5 s` **Locked Vigilance Hold** (`0°` sway, blinks suppressed), then slow ear relax + resume. | Directly reproduces `cat_looking_lotti.webm @ 00:32–00:36, 00:42–00:47` & `finchen @ 00:05, 00:32–00:38`. |
| **5** | **Weight-Shift & Paw Micro-Reposition** | Timer `T_shift = 14–32 s` (awake stand/sit) or `25–55 s` (loaf/sleep). **Stand:** slow CoM drift `±10–14 mm` lateral over `0.8 s` -> quick single forepaw unload/lift (`+16 mm` Z, `12°` toe curl, `0.38 s`) -> re-plant `±8 mm` offset. **Sit:** forepaw tuck/shuffle (`0.42 s`). **Loaf:** chin drops onto/behind wrist (`paw_shift_leg=5`, `head_pitch -0.14 rad`) for `2.5–6 s` (`lotti @ 00:10, 00:24`). **Sleep:** rare limb tuck/roll check (`45–90 s`). | Never fires during `orient_alert_active`. Zero foot-sliding while planted (world-space IK lock). |
| **6** | **Oral / Facial Micro-Life** | **Sniff burst** (`T = 18–45 s` idle, forced on `Sniff` / new bowl): `2–4` cycles at `4.5–6.5 Hz` (`nostril_flare 0.2->0.95`, `whisker_spread +0.28`, `+2°` nose pitch). **Swallow** (`T = 22–50 s`): `0.55 s` chin dip `-4°` + `swallow_pulse` throat bulge. **Lip-lick (`mlem`)** (`T = 35–80 s`, or `0.8 s` post-eat/groom): `0.65 s` (`jaw_open 0.28`, `tongue_out 0.9` lateral sweep). **Sleep jaw slack**: `jaw_open 0.08–0.16` slowly drifts in `DeepRem` (`sleeping_micro @ 00:31–01:21`). **Yawn** (`T = 120–240 s` / wake-up): `2.8 s` curve w/ squint shut + ear flatten + tongue curl. | Requires `Jaw` + `Tongue1/2` + `Nostril` morphs/bones (`he-behavior-micro` #126 agrees `36 -> 45+` bones fits under `MAX_BONES = 64`). |
| **7** | **Whisker, Ear-Tip & Flank Ripple** | **Unilateral ear flicks:** independent L/R timers (`T_L, T_R = 4.5–14 s`, refractory `1.5 s`), `0.18–0.28 s` fast flick (`ω=34`) or `2–4 s` hold-swivel (`lotti @ 00:04`). **Whisker micro-twitch:** `nostril_flare * 0.12` breath-puff + rare isolated L/R twitch (`T = 5–15 s` awake, bursts in `DeepRem`). **Calm flank/panniculus ripple:** remove `overstim_stage == 3` exclusivity! Add rare spontaneous idle ripple (`T = 40–95 s`, `0.65 s` wave sweeping `skin_ripple_u = 0 -> 1` shoulder-to-rump, `3–5 mm` vertex-normal lift). | `overstim_stage == 3` still forces high-amplitude rapid ripples (`1.4 Hz`), preserving existing gameplay tests! |
| **8** | **Intermittent Tail-Tip State Machine** | Default idle/sit/sleep state = **`Still` (`70–85%` of time!)**, base bones `Tail1..3` locked smoothly. Trigger **Tip Flick** every `3.5–11 s` awake (`12–35 s` `LightNrem`, `DeepRem` burst-coupled): single damped asymmetric impulse (`+0.35 -> -0.18 -> 0`, `0.65–1.1 s`) weighting `Tail4: 0.25, Tail5: 0.65, Tail6: 1.0`. Higher `overstim_stage >= 2` / `PlayStalk` smoothly ramps continuous whip/swish as before. | Kills robotic base-to-tip metronome forever. |

### 4.4 Per-Posture Idle Tuning Matrix
| Posture / Stage | Breathing BPM (CV) | Head Stillness % | Blink Interval | Acoustic Orient | Paw / Chin Shift | Tail State |
|---|---|---|---|---|---|---|
| **Stand Alert** | `26–34` (`9%`) | `82%` (`1.5–6 s` holds) | `18–50 s` (low!) | High (`λ=1/18 s`) | `14–28 s` CoM+paw | `Still` + tip flick `4–9 s` |
| **Stand Calm** | `22–28` (`10%`) | `78%` (`2.0–6 s` holds) | `7–16 s` + slow | Med (`λ=1/26 s`) | `18–35 s` CoM+paw | `Still` + tip flick `5–11 s` |
| **Sit / Loaf** | `19–25` (`11%`) | `85%` (`2.0–7 s` holds) | `8–20 s` + mini-half | Med (`λ=1/24 s`) | `22–45 s` tuck/chin | `Still` 85% + tip curl |
| **Drowsy** | `18–23` (`12%`) | `90%` (`3.5–8 s` holds) | `3–8 s` + heavy drift | Soft ear-only `60%` | Rare chin lower | `Still` 92% |
| **LightNrem** | `17–21` (`10%`) | `96%` | Sealed (`0.01`) | Ear swivel only | `45–90 s` shift | `Still` 95% + sigh |
| **DeepRem** | `18–25` (`16%`) | `94%` (+ tiny bob) | Sealed + flutter | Suppressed | Burst paw twitches | Burst tip twitches |

### 4.5 Concrete Runtime Wiring & Bug Fixes Checklist
1. **`crates/cat-core/src/biomechanics.rs`**:
   - Fix `DeepRem` frozen `rem_twitch_phase` (`:265, 292-294`) using an independent continuous OU oscillator.
   - Fix `step_gaze` (`:444-447`): require `pointer_speed > 0.01 || petting || pointer_moved_recently_s > 0` instead of `pointer_x > 0.001`.
   - Add `MicroLifeScheduler` (all 8 channels above) + expand `CatVisualSnapshot` (`types.rs:852-884`).
   - Decouple `back_skin_ripple` so calm idle emits rare panniculus ripples while `overstim_stage == 3` keeps full rapid ripple (unit tests stay green).
2. **`03_morphs_rig_and_breed_gaits.py`**:
   - Strip baked yaw sine, eyelid blinks/pulses, pelvis breath bob, ear flicks, and tail sine from `Idle_LookAround`, `Sit_Loaf`, and `Flop_Melt`.
   - Add `Ribs_Expand` & `Belly_Expand` morph keys (or `Ribcage_L/R` + `Belly` bones), `Eyelid_Lower_L/R`, `Jaw`, `Tongue1/2`, and separate `WhiskerPad_L/R` skinning (aligned with `he-behavior-micro` #126 / `he-gait-motion` #123).
3. **`build_v3_studio_card.py` & `crates/cat-desktop/src/game.rs`**:
   - **Delete** unconditional `appliedBlink` add (`build_v3_studio_card.py:1656-1657, 1690-1701`) and dead `createCspSafeCatBrain()` `breath_phase += dt * 0.35` mismatch (`:837`).
   - Consume **every** `snap.cat.*` field (head/eye/eyelid-upper-lower/pupil-shader/ears/whiskers/jaw/tongue/nostril/breath-morph/ripple/CoM/tail-tip) in BOTH WebGL2 and `wgpu`!
   - Keep micro-life running inside **Head Macro (`camMode === 1`)** — only pause *walking away* (`:1582`), NEVER pause breathing, orient snaps, blinks, nostrils, whiskers, or swallows!
   - Add WGSL/GLSL vertex hook for `skin_ripple_u` (`3–5 mm` traveling Gaussian wave along body Y axis, masked off head/legs) + dynamic iris pupil SDF uniform.

### 4.6 Acceptance Criteria (Automated 0–60 s Headless & Visual Checks)
- **Zero pendulum periodicity:** FFT of `head_yaw_rad` over 60 s calm idle has **no dominant single spike > 35%** of total spectral power; **>= 65%** of frames have `|d(head_yaw)/dt| < 2°/s` (dead-still holds).
- **Zero eyelid over-rotation:** `min(eyelid_upper_l, eyelid_upper_r) >= 0.0` (hard-clamped; `-135°` impossible); alert mode yields `<= 4` full blinks in 55 s; slow blink lasts `2.4–3.4 s` with `eyelid_lower_squint >= 0.25`.
- **Organic respiration:** Breath period `CV >= 8%`, `post_expiratory_pause >= 12%` of cycle, `Flop_Melt` mean BPM inside **`17–22 BPM`**, >= 1 deep sigh per 90 s.
- **Living reflexes:** Synthetic sound event triggers ear-cup within **`<= 180 ms`**, head snap + pupil spike within **`<= 260 ms`**, and `>= 2.5 s` locked hold. Over 60 s idle soak, witness `>= 1` paw/chin shift, `>= 1` sniff/swallow/lip-lick, and `>= 1` distal tail-tip flick while base tail stays still.

---

## 5. Verification
- Read/watched directly: `cat_blinking.webm` (24 s), `cat_looking_finchen.webm` (55 s), `cat_looking_lotti.webm` (52 s), `cat_sleeping_micro.webm` (181 s); `03_morphs_rig_and_breed_gaits.py` (1209 lines), `build_v3_studio_card.py` (1786 lines), `biomechanics.rs` (1515 lines), `types.rs` (targeted), `game.rs:320-561`.
- Zero writes or edits inside `<REPO_ROOT>`.
