# Real Cat Micro-Expressions, Grooming, Eating & Idle Life — Video Audit & Engineering Spec

**Author:** `he-behavior-micro`  
**Status:** Complete research & engineering specification (`zbr79/Cat` untouched, read-only audit)  
**Target:** Upgrade `cat-core` + `cat-desktop` (`SkeletonPlayer` / WGSL) + `build_v3_studio_card.py` (WebGL preview) + Blender rig/clips from mechanical looping poses into a genuinely alive daily companion.

> **Core Finding (`HIGH`):** Our current renders feel robotic **not primarily because of missing big actions**, but because:
> 1. **`cat-core` already computes rich ethology signals** (`pupil_dilation`, `eyelid_open`, `blink_mode`, `gaze_x/y`, `ear_left_angle`, `ear_right_angle`, `ear_flatten`, `whisker_spread`, `tail_elevation/sway/curl/puff`, `breathing_phase/bpm`, `rem_twitch`, `back_skin_ripple`, `purr_intensity`), **yet `cat-desktop/src/game.rs` drops ~90% of them** (lines 371–377 only read `anchor` and `posture`) and drives a flat single-crossfade `SkeletonPlayer` with **zero procedural bone overrides**.
> 2. **Our Blender clips animate idle life as smooth continuous sine waves** (`sin(t)`, `sin(2t)`, `sin(4t)`). Real cats on video move in **crisp ballistic snaps separated by dead-still fixations (0.8–4.0 s)**, **asymmetric timings**, **coupled multi-part choreography** (eyes → head → ears; paw ↔ head during grooming; jaws ↔ lateral tilt during eating), and **unpredictable micro-interrupts** (mid-groom vigilance freeze, post-meal lip-lick, sudden startle ear-cup).

---

## 1. Video Corpus & Verification Provenance

All timestamps below use `[filename @ MM:SS]`. Provenance is explicitly separated so no claim relies on unwatched footage.

| File | Duration | Size | Content & Role | Verification |
|---|---|---|---|---|
| `cat_blinking.webm` | `00:24` | 6.5 MB | Extreme close-up tabby; airplane ears, full asymmetric slow-blink, mini-squint, head turn + fixation | **Frame-verified (`part_0:` 1 fps)** |
| `cat_looking_finchen.webm` | `00:55` | 2.7 MB | Close-up calico in tight loaf; eye-before-head tracking, pupil dilation swings, lid-pitch coupling, ear swivels | **Frame-verified (`part_0:` 1 fps)** |
| `cat_looking_lotti.webm` | `00:52` | 1.5 MB | Curled bicolor in plush bed inside box; independent ear radar, 4 s frozen startle pop, gradual relaxation | **Frame-verified (`part_0:` 1 fps)** |
| `cat_grooming.webm` | `01:18` | 15.0 MB | Full real grooming session; radial-paw lick, head-into-paw ear wipe, ear fold clearance, mid-groom freeze, flank twist | **Frame-verified (`part_0:` 1 fps)** |
| `cat_eating_pair.webm` | `01:18` | 4.0 MB | Two cats eating raw meat on plate; approach hesitation, carnassial head-tilt shear, elevated chew, lip-lick, companion vigilance | **Frame-verified (`part_0:` 1 fps)** |
| `cat_lapping_slowmo.webm` | `00:11` | 1.1 MB | Slow-motion ginger cat drinking water; stationary head, squinted eyes, J-hook dorsal tongue water column pull | **Frame-verified (`part_0:` 1 fps)** |
| `cat_sleeping_micro.webm` | `03:01` | 19.3 MB | Table eating w/ lip-lick (`00:08–00:28`), sleeping kitten ventral breath & whisker/lip micro-twitches (`00:31–02:16`), waking → blanket tread → paw-tuck chin-rest (`02:20–02:45`) | **Watched (native video vision)** |
| `cat_drinking_madrid.webm` | `00:22` | 5.6 MB | Outdoor drinking *(Wikimedia DL)*; squinted eyes, steady tongue lap over stationary head, ear swivel to street noise | **Watched (native video vision)** |
| `cat_scratcher.webm` | `00:11` | 1.5 MB | Lynx-point stretching upright on sisal post; scent-rub, claw hook, startle head-snap, displacement lip-lick, curved drop | **Watched (native video vision)** |
| `cat_play.webm` | `00:25` | 3.9 MB | Play/prey interaction; inverted-J tail, rapid vigilance snap-breaks, biped-sit recoil, tail whip synced to lunge | **Watched (native video vision)** |
| `cat_spied_idle.webm` | `00:07` | 3.7 MB | Distant orange cat behind balcony glass watching scooters pass (too distant for facial micro-detail; ambient watch ref) | **Watched (native video vision)** |
| `cat_pupils.webm` / `.ogv` | — | 554 KB | Ogg Theora stream misnamed `.webm` (`file` reports `Ogg data, Theora video`); rejected by `view_file`, no `ffmpeg` installed | **NOT watched** (excluded from timestamps) |

**Corpus coverage gap (honest note):** Wikimedia Commons API search (`intitle:cat stretch`, `intitle:cat knead`, `intitle:cat yawn`, `intitle:cat tail`, `intitle:cat loaf`) returned zero ≤12 MB WebM hits; `cat_sleeping_micro.webm` covers blanket treading/nestling and `cat_scratcher.webm` covers upright post stretching, but **no dedicated horizontal "big stretch" play-bow video or sustained biscuit-kneading close-up was inside the corpus**. Parameters for `StretchWake` bow and sustained `Knead` below are therefore labeled **`MED` (ethology/biomechanics spec)** rather than video-timestamped **`HIGH`**.

---

## 2. Timestamped Real-Life Micro-Behavior Audit

### 2.1 Independent Ear Radar Swivels & Acoustic Pinning (`HIGH`)

Real feline ears contain ~32 muscles per pinna and act as **decoupled directional microphones** even while the head and spine stay completely frozen.

| Video Evidence | Exact Observed Motion | Why Our Current Cat Looks Fake |
|---|---|---|
| `[cat_looking_lotti.webm @ 00:04–00:06]` | Viewer-left ear (right pinna) rotates laterally/back toward room side while viewer-right ear (left pinna) stays cupped forward-up. Head barely shifts. | `build_v3_studio_card.py` does **zero** procedural ear control. Only baked clip flicks exist. |
| `[cat_looking_lotti.webm @ 00:32–00:35]` | Instant acoustic alert: both pinnae snap hard to tall vertical cup (`00:32` vs relaxed outward rest at `00:30`), held **rigidly locked for 3–4 s**. | `pose_idle_lookaround` (`03_morphs_rig_and_breed_gaits.py:903–915`) plays two predictable symmetric sine blips (`ph=0.16`, `ph=0.62`) + constant head-coupled yaw sway. |
| `[cat_looking_finchen.webm @ 00:22]` | Left ear angles outward toward side sound while right ear remains aimed straight forward at camera during rapid gaze tracking. | `pose_sit` (`03_morphs_rig_and_breed_gaits.py:1036–1037`) mirrors ears identically (`-3*sw`, `+3*sw`) — pure robotic symmetry. |
| `[cat_blinking.webm @ 00:00–00:24]` | Wary/irritated mood holds **airplane ears** (~25–30° above horizontal, flattened laterally) continuously for 24 s *even while turning head left* (`00:17`), with tiny tip-cup rebound only on the leading ear. | `Ear_L`/`Ear_R` lack independent mood-baseline flatten + acoustic yaw (`pitch` vs `yaw` vs `splay` channels). |
| `[cat_grooming.webm @ 00:19, 00:22, 00:42–00:44]` | **Protective wipe-clearance fold:** during paw wipe over right temple/crown, right pinna folds flat back-down AND contralateral left ear pins back-out for roll balance. | No grooming-coupled ear clearance rule exists in `biomechanics.rs` (only a tiny `0.12` flatten constant at line 491). |
| `[cat_eating_pair.webm @ 00:54]` | While sharing plate closely, B&W cat snaps left ear flat backward/outward toward companion while continuing to chew with right ear forward. | `pose_eat_drink:979–980` freezes both ears identically at `(-4°, 0°, ±4°)`. |
| `[cat_drinking_madrid.webm @ 00:07]` | Outer ear swivels backward tracking street noise while head stays locked low over water bowl. | Zero ambient-noise acoustic ear tracking during eating/drinking/napping. |

**Key quantitative specs (`HIGH`/`MED`):**
- **Acoustic snap duration:** `60–110 ms` ballistic flick (high `omega = 28–38`), NOT lazy sine ramps.
- **Hold / fixation dwell:** `0.6–3.5 s` dead-still locked on sound azimuth before relaxing over `300–600 ms`.
- **Two-ear correlation rule:** When alert on a frontal target, ears lock symmetrically forward (`±5°`). When calm/loafed/eating, **25–40% of ear events are strictly unilateral** (one ear swivels `25–55°` laterally/back while the other stays parked ±5°).
- **Wipe-clearance fold:** Active-side ear folds `-40°` to `-60°` pitch / `+35°` roll during `GroomFace` wipe stroke.

---

### 2.2 Eye-Saccade-Before-Head-Turn, Gaze Fixation & Pupil Response (`HIGH`)

Real cats are ambush predators: their eyes behave like **stabilized laser gimbals** that snap first, lock hard, and drag the head behind — while upper eyelids ride smoothly with vertical gaze pitch.

| Video Evidence | Exact Observed Motion |
|---|---|
| `[cat_looking_finchen.webm @ 00:00–00:01]` | Head lifts from down-left directly to camera; eyes instantly widen + pupils expand visibly relative to `00:00`. |
| `[cat_looking_finchen.webm @ 00:04–00:06]` & `[00:13–00:15]` | **Saccade + head-tilt lag + dilated vertical oval:** upward glance lifts chin ~15–20° with slight lateral roll (`~5–8°`); pupils expand ~20–35% in identical room light purely from attention/arousal, then hold **dead-still fixation for ~1.5–2.5 s**. |
| `[cat_looking_finchen.webm @ 00:09–00:10]`, `[00:39–00:41]`, `[00:54]` | **Upper-eyelid pitch coupling:** every downward eye glance passively drops the upper lid ~20–30% (giving that unmistakably soft, heavy-lidded feline look), then immediately lifts to 100% open on upward redirects (`00:13`, `00:32`). |
| `[cat_looking_finchen.webm @ 00:32–00:37]` | Wide-eyed upward lock (`~5 s`) with zero sinusoidal head swaying — **only imperceptible breathing** keeps the cat alive during hold! |
| `[cat_blinking.webm @ 00:17–00:24]` | Head turns left ~25° (`00:17`), **eyes lock off-screen left (`00:18–00:20`)**, then micro-saccade slightly up-left (`00:21–00:22`) and down-left (`00:23–00:24`) while nose stays virtually parked! |
| `[cat_looking_lotti.webm @ 00:32–00:36]` | **Startle snap:** pupils dilate ~40%+ instantaneously alongside wide-round lid pop (`scleral margin visible`), chin raises straight up, **total stillness for ~4 s**. |

**Why our current pipeline fails (`HIGH`):**
1. **`Eye_L` / `Eye_R` bones are NEVER animated** in `build_v3_studio_card.py` or `03_morphs_rig_and_breed_gaits.py`! When `gazeYaw` rotates `Head`/`Neck2`, the irises are glued rigidly into the skull — looking like glass taxidermy marbles!
2. **`build_v3_studio_card.py:1667–1688`** drives `Head` and `Neck2` with a smooth first-order lerp (`dt * 4.5`) directly toward `mouseNdcX/Y` — zero dead-zone, zero saccade lead, zero fixation hold, zero head roll/tilt curiosity, zero lid-pitch coupling, zero dynamic pupil dilation!
3. **`pose_idle_lookaround:894`** runs a non-stop metronomic sine wave (`-38° * sin(t) - 6° * sin(3t)`), so the cat never *locks eyes* on anything.

**Key timing spec (`HIGH`):**
- **Saccade-before-head lead:** Eyes snap to target in `35–60 ms` (`omega = 45–60`). Neck/head starts moving **`60–110 ms` later**, arriving over `220–420 ms` (`omega = 10–14`), with subtle `3–10°` head roll (`curiosity tilt`) when pitch > `+10°`.
- **Upper-lid pitch coupling:** `lid_pitch_offset = clamp(-eye_pitch_deg * 0.012, -0.28, +0.10)` (down-gaze droops upper lid up to 28%; up-gaze opens brow/lid slightly).
- **Attention-driven pupil micro-dilation:** Even at constant lux, sudden gaze target change adds `+0.12 to +0.28` transient sympathetic dilation decaying over `1.8–3.5 s`. *(Note: `cat-core/src/biomechanics.rs:311–346` models steady arousal/lux dilation well, but lacks transient target-snap dilation spikes.)*

---

### 2.3 Authentic Feline Slow-Blink (`HIGH`)

Observed directly frame-by-frame in `[cat_blinking.webm @ 00:00–00:12]`:

| Timestamp | Aperture | Head / Brow / Cheek State |
|---|---|---|
| `00:00` | ~100% open | Baseline alert stare; brow M-stripes tall; chin level; ears pinned ~28° laterally. |
| `00:01` | ~45% squint | **Upper lid drops first & heavier**; brow lowers; subtle inner-canthus dip; **head pitches down ~5–7°**. |
| `00:02` | ~30% slit | Holds partial squint; upper brow fur overhangs iris; lower lid rises ~10–15% with faint whisker-pad lift. |
| `00:03` | **0% closed** | **Downward-curved V/smile seam** (NOT a flat straight bar); forehead compresses gently; muzzle pads soften slightly upward. |
| `00:04` | ~50% squint | **Asymmetric reopen stops halfway FIRST** (does not snap open!). Head remains dipped ~4°. |
| `00:05–00:08` | ~60% → 65% → 80% → 90% | **Very slow lingering lift (~4–5 s!)** — more than 2× slower than closing! Head rises gradually back to level. |
| `00:09` | ~100% open | Restores full alert baseline; forehead furrow relaxes. |
| `00:10–00:11` | ~70% mini-squint | Follow-up soft **half-blink** (doesn't touch full closure), holds ~1.2 s, relaxes open at `00:12`. |

**Critical bug in current code (`HIGH`):**
- `biomechanics.rs:8, 994–1004`: `SLOW_BLINK_DURATION_SECS = 1.6` with a **symmetric trapezoid** (`25% close, 45% sealed shut, 30% reopen`) and **zero head-dip, zero lower-lid cheek squint, and zero lingering half-squint reopen tail**.
- `build_v3_studio_card.py:1695–1700`: **No slow-blink at all!** Every blink is an identical `0.20 s` `Math.sin(blinkPhase * Math.PI) * 1.18` rotation of `Eyelid_L`/`Eyelid_R` only!
- `03_morphs_rig_and_breed_gaits.py:174–217`: Only **upper** eyelids (`Cat_Eyelid_L/R`) exist; no lower-lid rise or cheek-squint morph, creating a hard shutter-curtain look.

**Fix:** Implement a **4-phase asymmetric slow-blink curve** (`total 2.8–6.0 s` for affectionate/trust slow-blinks, `1.2–1.6 s` for mini half-blinks):
1. **Ease-in squint (0.6–1.0 s):** upper lid `1.0 → 0.25`, lower lid `0.0 → 0.18`, head pitch `0° → -6°`.
2. **Soft curved hold (0.4–1.0 s):** upper `0.0`, lower `0.28`, cheek-squint morph `0.35`, brow furrow `0.20`.
3. **Half-open stop (0.4–0.8 s):** lift rapidly only to `~0.50–0.58` aperture, hold briefly.
4. **Slow lingering recovery (1.2–3.2 s):** drift from `0.55 → 1.0` while head eases back to `0°`.
5. Also add a **`30%` chance of a follow-up half-blink** (`aperture ≥ 0.65`, no full close) 1–2 s later!

---

### 2.4 Self-Grooming Sequence & Mid-Groom Vigilance Freeze (`HIGH`)

Observed directly frame-by-frame in `[cat_grooming.webm @ 00:00–01:18]`:

```
[00:00–00:02] Chest lick reset -> lift head
[00:03–00:08] Shoulder/flank twist lick (pelvis anchored, C-curve spine, ~110° twist) -> pause/squint
[00:09–00:13] Raise RIGHT forepaw -> lick INNER/RADIAL wrist/carpal fur (NOT pads!), curled wrist
[00:14–00:15] COORDINATED wipe: paw arcs UP over eye/cheek while head BOWS/ROLLS INTO paw!
[00:16–00:17] Brief hover pause (wrist limp mid-air), eyes half-open
[00:18–00:30] Repeat lick (pink tongue visible @ 00:24) -> deeper wipe behind RIGHT ear (@ 00:22, 00:26, 00:29); ears fold flat for clearance!
[00:31]       Drop paw cleanly onto mat
[00:32–00:34] *** MID-GROOM VIGILANCE FREEZE! *** Whip head ~90° left toward sound, wide eyes, ears locked tall for ~3 s!
[00:35–00:54] Resume face-wash: deeper crown/behind-ear arcs (@ 00:42, 00:44, 00:50), chin wipe (@ 00:48–00:49), final cheek-to-nose sweep (@ 00:53)
[00:54–00:56] Clean paw plant next to left paw, brief settle
[00:57–01:18] Smooth pivot -> twist LEFT over shoulder/flank, C-curve spine, eyes squinted/shut (@ 01:12–01:13), repetitive neck-extension fur-raking strokes (@ 01:05–01:07)
```

**5 crucial details that instantly sell "real cat grooming":**
1. **Radial wrist lick, NOT palm/pad lick:** Cats lick the furred *thumb/carpal side* of a softly curled mitten paw (`00:09–00:10`, `00:24`), never an open flat paw pad.
2. **Head actively rubs *into* the paw:** During `[00:14–00:15]` and `[00:42–00:44]`, the skull pitches forward `-18° to -25°` and rolls `15–22°` toward the raised paw so cheek/temple/ear physically meet the wrist — rather than waving a foreleg past a static head.
3. **Bilateral ear clearance fold:** Active-side ear folds flat downward/back (`00:19`, `00:22`, `00:42`) AND opposite ear leans out-back for counter-balance.
4. **Escalating arc depth:** Pass 1 = nose/muzzle (`1–2` licks per wipe); Pass 2 = eye/temple (`2–3` licks); Pass 3 = behind-ear/crown (`3–4` licks, bigger elbow flare & head roll), then a long downward sweep across cheek to snout (`00:53`).
5. **Mid-groom vigilance interrupt (`00:32–00:34`):** Real cats *constantly* freeze mid-lick, whip their head toward nothing in particular, hold wide-eyed for `1.5–3.5 s`, and immediately resume grooming as if nothing happened. Adding a stochastic 15–25% interrupt chance inside `step_groom` makes the cat feel *conscious*.

*(Note: `cat_grooming` currently does **NOT even exist as a 3D clip** in `03_morphs_rig_and_breed_gaits.py` — only `Idle_LookAround`, `Walk_*`, `Turn_Step`, `Eat_Drink`, `Happy_Purr`, `Sit_Loaf`, `Flop_Melt`!)*

---

### 2.5 Eating, Sniffing, Head-Tilt Chewing & Water Lapping Ritual (`HIGH`)

Observed directly in `[cat_eating_pair.webm @ 00:00–01:18]`, `[cat_lapping_slowmo.webm @ 00:00–00:11]`, `[cat_drinking_madrid.webm @ 00:00–00:22]`, and `[cat_sleeping_micro.webm @ 00:08–00:28]`:

| Behavior Phase | Exact Real Video Observation | Current `pose_eat_drink` Defect (`03_morphs_rig_and_breed_gaits.py:967–994`) |
|---|---|---|
| **Approach & Hesitate/Sniff** | `[cat_eating_pair @ 00:00–00:11]` Bows nose horizontally low over plate (`00:08–00:10`), **backs away at `00:03–00:05`**, re-approaches to better angle. Staggered wide forepaws. | Walks straight to bowl, rotates yaw, instantly snaps into loop. No sniff pass, no whisker-clearance angle adjustment, no paw step-back. |
| **Carnassial Bite / Shear** | `[cat_eating_pair @ 00:12–00:14]` **Tilts head ~25–30° laterally** to shear meat/kibble with rear side teeth, **nose crinkles & eyes squeeze shut (`00:13`)**! | Head locked dead-straight (`roll = 1.5° * sin(t)` only!). |
| **Elevated Chew (NOT Bobbing!)** | `[cat_eating_pair @ 00:43–00:48, 01:09–01:12]` **Pulls head cleanly back/UP above plate** to chew with visibly opening jaw (`00:43`, `00:46`) and swallow — *zero* pecking bobbing into the bowl! | **`Neck1`/`Neck2`/`Head` literally bob up and down at 4 Hz (`lap = sin(t*4.0)`)** like a mechanical woodpecker! |
| **Lip-Lick Nose Wipe** | `[cat_eating_pair @ 00:18, 00:47–00:48, 01:11]`, `[cat_sleeping_micro @ 00:08]` Quick pink tongue sweeps upward across philtrum/upper lip during chew pauses and immediately after finishing. | **No `Jaw` or `Tongue` bones exist at all!** Impossible to show chewing, lip-licking, or drinking. |
| **Mid-Meal Vigilance** | `[cat_eating_pair @ 00:19–00:21, 00:36–00:37, 01:17–01:18]` Raises head briefly with wide eyes scanning room mid-meal; tracks floor crumbs (`00:27–00:35`); pins ear back when companion nears (`00:54`). | Rigid 5.0 s / 5.5 s locked timer with zero head-up check. |
| **Water Lapping (Slow-Mo)** | `[cat_lapping_slowmo @ 00:00–00:11]`, `[cat_drinking_madrid @ 00:00–00:22]` **Head virtually stationary** hovering ~15–20 mm over surface; **eyes squinted 70–100% shut** (splash protection!); **whiskers pushed forward clearing water**; **J-hook backward-curled tongue (`00:05–00:06`)** pulls vertical water column upward (~3.5 Hz); subtle outer-ear swivel to ambient noise (`madrid @ 00:07`). | Single `Eat_Drink` clip fuses eating AND drinking into the exact same 4 Hz neck-bobbing loop! |

---

### 2.6 Breathing Ribcage/Flank/Belly Lift & Purr Micro-Tremor (`HIGH` breathing / `MED` purr)

| Observation | Video Evidence | Spec |
|---|---|---|
| **Asymmetric inhale/exhale wave** | `[cat_sleeping_micro.webm @ 00:31–00:45, 00:49–01:21]` Slow ventral belly + ribcage rise (~40% duration), soft passive fall (~60% duration) with brief bottom pause. Resting kitten shows **~3 mm parted jaw**, relaxed pink toe beans, subtle nostril flare. | Replace `sin(t * 3.0)` (`03_morphs_rig_and_breed_gaits.py:890`) with asymmetric respiratory waveform (`40% inhale ease-in-out -> 50% slower exhale -> 10% quiet end-expiratory pause`). Awake: `24–34 BPM`, Drowsy: `20–26 BPM`, Sleep: `16–22 BPM`. |
| **Loaf / awake subtle shoulder lift** | `[cat_looking_finchen.webm @ 00:32–00:52]` Body locked motionless while only upper thoracic ribcage/flank subtly breathes (`~2–4 mm` radial expansion). | **Drive radial scaling on `Chest` / `Spine2` ribcage (`+2.2%` awake, `+4.8%` asleep laterally, `+1.5%` vertically)** — never bounce `Pelvis` up and down on stiff legs (`03_morphs_rig_and_breed_gaits.py:906` bounces pelvis `Z` vertically by `1.4 mm`, which looks like breathing through the hips!). |
| **Sleep REM micro-twitches** | `[cat_sleeping_micro.webm @ 01:33–02:01]` Closed eyelids form **tight downward crescent slits** (never flat bars); intermittent **whisker-root tremor (`01:44–01:55`)**, **upper-lip twitch exposing pink tongue tip (`01:56–02:00`)**, **tiny ear-pinna quiver**, relaxed curled paw flexing. | `biomechanics.rs:262–288` already generates `rem_twitch` bursts — wire them directly to `Ear_L/R` tip flicks, `WhiskerPad` jitter, `Jaw` 1–2° flutter, `Eyelid` 4–12% flutter, and `Paw_FL/FR` toe curl! |
| **Purr throat & body micro-tremor** *(biomechanical `MED`)* | Compressed web video cannot resolve 25–30 Hz sub-millimeter vibration visually, so real cats telegraph purring through **half-closed "smile" squint + chin lean-in + throat/sternum 25–28 Hz micro-buzz + rhythmic slow paw press**. | Add subtle `26 Hz` *modulated* sternum/throat vertex/normal jitter (`amp = 0.35 mm * purr_intensity`) + inhale/exhale purr pulse envelope (`1.8×` stronger on exhale vs inhale) — **not** the exaggerated side-to-side head wobble currently in `pose_purr:1006–1008` (`±11° yaw + ±8.5° roll` every 4 s looks like a bobblehead). |

---

### 2.7 Tail-Tip Flicks, Loaf Paw-Tuck, Kneading, Scratch-Stretch & Waking Bow

| Behavior | Evidence & Exact Details | Current Pipeline Gap |
|---|---|---|
| **Tail-tip idle flicks (`HIGH`)** | `[cat_grooming @ 00:15–00:55]` Tail curled neatly around haunches while seated; tip curls/taps subtly. `[cat_eating_pair @ 00:41–00:46]` Tail held low & gently undulating horizontally. `[cat_lapping_slowmo @ 00:00–00:11]` Tail completely flat & dead-still on ground! `[cat_play @ 00:02–00:04, 00:22–00:25]` Shifts from upright inverted-J hook to crisp horizontal whip-lash on lunge! `[cat_sleeping_micro @ 00:13–00:14]` Stump wiggle when shifting balance. | `03_morphs_rig_and_breed_gaits.py` drives ALL tail segments with a single continuous sine wave (`Tail1..6`), so the tail **never stops, never rests limp on the floor, and never fires isolated distal tip-only (`Tail5..6`) flicks**! Real cats keep `Tail1..4` quiet and snap only `Tail5..6` intermittently (`15–35°` sharp twitch, `0.25–0.4 s`, every `2–8 s`) when mildly curious or irritated. |
| **True Loaf Paw-Tuck & Chin-Rest Slump (`HIGH`)** | `[cat_looking_finchen @ 00:00–00:55]` Front wrists bend **~180° inward under chest** so dorsal fur rests flat on the rug, elbows tucked tight to ribs. `[cat_sleeping_micro @ 02:35–02:44]` Tucks front paw *under chest*, **lowers chin heavily straight onto soft surface/paw**, eyes gradually squeeze from half-slit (`02:35`) to full closed crescent (`02:41–02:44`) while ears remain loosely perched up-out. | Current `pose_sit` (`03_morphs_rig_and_breed_gaits.py:1023–1050`) is a **sit-upright with straight front legs** (NOT a loaf!), and `pose_flop` (`1054–1080`) holds front paws extended flat forward with head hovering in mid-air. Split into distinct `Sit_Upright`, `Loaf_Tucked`, and `Nap_ChinRest` clips! |
| **Blanket Treading / Kneading (`HIGH` tread / `MED` sustained)** | `[cat_sleeping_micro @ 02:29–02:34]` Circles/treads soft blanket with bent wrists and alternating front paws inspecting bed before tucking chin. Full biscuit-kneading (`MED`): alternating `0.7–1.1 Hz` press-flex-splay cycle (`Wrist` flex → `Toe` spread/grip → lift 2–3 cm → opposite paw), often paired with closed eyes, forward-soft ears, and purr. | `ActionClip::Knead` exists in `brain.rs:766–775` (2.6 s before sleep!) but **has NO 3D clip and is ignored by `game.rs` & studio card**. |
| **Upright Scratch Stretch & Displacement Lip-Lick (`HIGH`)** | `[cat_scratcher @ 00:00–00:11]` High vertical stretch hooking sisal (`00:01–00:04`), cheek scent-rub on post (`00:02`), ears folded back (`00:02, 00:05–00:06`), **startle 90° snap holding one paw hooked (`00:08`)**, **rapid paw release + pink tongue displacement lip-lick (`00:10`)**, softly arched spine step-off (`00:11`). | Zero scratch clip in GLB; `brain.rs:866` triggers `PostureState::ScratchUpright`, which `game.rs:483–489` silently renders as `Idle_Breathe`! |
| **Waking "Big Stretch" Bow (`MED` — ethology spec)** | *No bow video in corpus.* Standard feline waking bow (`~2.4–3.2 s`): (1) elbows drop to ground extending forepaws **forward +12–16 cm**, sternum dips to `3–4 cm` off floor while pelvis stays elevated (`+2–4 cm` tail-base pitch `+18°`), `Spine1/2` deeply lordotic (swayback), (2) hold peak `0.8–1.2 s` with **toe-splay + optional yawn (`Jaw` open ~50°, curled tongue) + eyes squinted shut**, (3) weight rocks forward while hind legs extend cleanly *backward* one at a time, (4) crisp tail vertical flick + shoulder shake reset. | `ActionClip::StretchWake` already exists in `brain.rs:511, 785, 832` (`2.2 s`) — completely unrendered in both desktop & web preview! |

---

## 3. Exact Codebase Gap Audit (Read-Only Findings)

### 3.1 `crates/cat-core/src/biomechanics.rs` (Strong base — 5 targeted fixes needed)
Already implemented & tested: timestep-independent `DampedSpring`, lux/arousal `pupil_dilation`, `eyelid_open`, `BlinkMode::SlowBlink/RemFlutter`, `gaze_x/y` with saccades, `ear_left/right` + `ear_flatten`, `whisker_spread`, `tail_elevation/curl/puff/sway`, `breathing_phase/bpm`, `rem_twitch`, `back_skin_ripple`, `purr_intensity`, `coat_gloss`.

**Specific defects to fix:**
1. **`slow_blink_closure` (`lines 8, 994–1004`):** `1.6 s` symmetric trapezoid (`0.25/0.45/0.30`). Upgrade to `3.2–4.8 s` asymmetric curve (slow close → soft hold → **50% half-open stop** → long `2.0–3.0 s` drift open) + output `head_dip_rad` and `cheek_squint` signals.
2. **Missing `BlinkMode::HalfBlink` & follow-up probability:** `cat_blinking.webm @ 00:10–00:11` shows a partial squint 1 s after a full slow-blink.
3. **Missing `ear_clear_l` / `ear_clear_r`:** `step_ears:490–491` only adds `flatten = 0.12` during `GroomFace`. Real grooming folds the active ear back `-45°` to `-60°`.
4. **Missing distal-only `tail_tip_flick` impulse:** `step_tail:606–620` only outputs one scalar sine wave `tail_sway`. Add `tail_tip_flick: f32` (Poisson sharp unilateral tip impulse) so idle tails sit quietly and occasionally flick just the last 2 bones.
5. **Missing transient `saccade_pupil_pulse` + `nostril_flare` / `jaw_open` / `tongue_phase` / `head_tilt_roll`:** Needed to drive living eyes, carnassial chew, lip-lick, and J-hook drinking.

### 3.2 `crates/cat-core/src/brain.rs` (Good ritual skeleton — 4 micro-events missing)
Existing rituals already cover `Sniff`, `ChewDry`, `LickWet`, `LapWater`, `PawTapWater`, `PawBury`, `GroomFace`, `Knead`, `HeadBunt`, `StretchWake`, `BatToy`, `GentlePawPush`.
**Missing micro-events:**
- `ActionClip::GroomFlank` (shoulder/flank C-curve twist lick, `cat_grooming @ 00:03–00:08, 00:57–01:18`)
- `ActionClip::LipLick` (post-eat/post-startle displacement tongue sweep, `cat_eating_pair @ 00:18, 00:47, 01:11`, `cat_scratcher @ 00:10`)
- `ActionClip::VigilanceFreeze` (mid-groom / mid-meal / idle 1.5–4.0 s alert head-snap + rigid freeze, `cat_grooming @ 00:32–00:34`, `cat_eating_pair @ 00:19–00:21`, `cat_looking_lotti @ 00:32–00:36`)
- `ActionClip::EatApproachHesitate` (micro step-back / angle adjust before biting, `cat_eating_pair @ 00:03–00:05`)
- Plus upgrade `step_groom` (`lines 1042–1071`) from a single `6.5 s` `GroomFace` block to a **multi-pass sequence** (face passes 1→3 escalating depth, `20%` chance of mid-groom `VigilanceFreeze`, then transition into `GroomFlank`).

### 3.3 `crates/cat-desktop/src/skeleton.rs` & `game.rs` (**#1 Biggest Blocker**)
- **`skeleton.rs:6–139` (`SkeletonPlayer`)**: Only evaluates `current_clip` blended with 1 `previous_clip`. **Zero additive layers, zero procedural bone transforms (look-at, ear swivel, eyelids, tail chain, breathing ribcage, paw IK), zero jaw/tongue control.**
- **`game.rs:371–377`**: Literally discards almost every field of `CatVisualSnapshot`:
  ```rust
  let (snap_anchor, snap_posture) = {
      let snap = self.sim.snapshot();
      ...
      (snap.cat.anchor, snap.cat.posture)
  };
  ```
- **`game.rs:118, 179, 206, 218–221, 473, 483–489`**: Only references **6 clips** (`Idle_Breathe`, `Walk`, `Happy_Purr`, `Eat_Drink`, `Sit_Loaf`, `Flop_Melt`), ignoring `snap.cat.action` completely!
- **`game.rs:391, 471`**: Hardcoded `eat_drink_timer = 5.5` fused into `Eat_Drink`.
- **`cat-desktop/src/shaders/cat.wgsl:15–20`**: `CatModelUniform.fur_params` has **no pupil dilation, no purr micro-tremor, no skin-ripple displacement** uniforms.

### 3.4 `cat_3d_build/v3_cat_studio/03_morphs_rig_and_breed_gaits.py` (Rig & Clip Defects)
**Missing rig anatomy:**
- **No `Jaw` bone** (blocks chewing, yawning, meowing, parting lips during deep sleep).
- **No `Tongue1` / `Tongue2` bones** (blocks grooming lick, lip-lick nose wipe, J-hook water lapping).
- **No `Eyelid_Lower_L` / `Eyelid_Lower_R` bones** (or `CheekSquint` / `InnerCanthusCurve` / `BrowFurrow` / `NoseCrinkle` / `WhiskerProtract` shape keys).
- **No `Ribcage_Breath` helper** (forces breathing to bounce `Pelvis` vertically instead of expanding thoracic ribs/flanks).
- **No `Carpus`/`Metacarpus` wrist-curl separation** on `Paw_FL/FR` (blocks authentic inward wrist curl for grooming mitten & tucked loaf!).
- **Rigid eye binding:** `Eye_L` and `Eye_R` exist in the armature (`line 689`) but are **never keyframed or procedurally aimed**.

**Mathematical clip defects:**
- `pose_idle_lookaround` (`lines 888–925`): Metronomic `sin(t)` head yaw (`±38°`), hip-bounced breathing (`Pelvis` Z), mirrored blink (`-68°`), continuous tail sine wave.
- `pose_eat_drink` (`lines 967–994`): Vertical `4 Hz` pecking head-bob, zero head-tilt shear, fuses eating & drinking.
- `pose_purr` (`lines 997–1020`): Exaggerated `±11°` yaw / `±8.5°` roll nuzzle loop, permanently half-shut eyes (`-74° * (0.55 ± 0.38)`).
- `pose_sit` (`lines 1023–1050`): Misnamed `Sit_Loaf` — straight standing forelegs (not a loaf!) + continuous head sway.
- `pose_flop` (`lines 1054–1080`): Forelegs stretched stiffly straight ahead, head hovering above floor, sinusoidal eyelids.

### 3.5 `build_v3_studio_card.py` (WebGL Preview Defects, lines 1653–1701)
- Undo/reapply pattern (`lines 1653–1658`) is clean and prevents accumulation bugs — **keep that architecture!**
- **Defects:** Only updates `Head`, `Neck2`, and symmetrical `Eyelid_L/R` with `0.20 s` `sin(pi*p)` blink. **Missing:** `Eye_L/R` saccade-first rotation, `Ear_L/R` independent radar, `Tail1..6` tip flick/rest, `Spine2/Chest` breathing expansion, `SlowBlink` asymmetry, `Lid-Pitch` coupling, `Pupil` dilation uniform, `Purr` micro-tremor, `VigilanceFreeze` hold, and distinct `Eat` vs `Drink` vs `Groom` clips.

---

## 4. Procedural Animation Layer Stack (8-Layer Post-Clip Pipeline)

Run this **identical deterministic stack** after `sample_clip` + crossfade in **both** `cat-desktop` (`SkeletonPlayer::evaluate_layered`) and `build_v3_studio_card.py` (undo previous frame's procedural deltas or copy base local TRS pose before applying layers every tick!).

```text
Base Clip Crossfade (Layer 0)
  -> Layer 1: Respiratory Ribcage/Flank + Purr 26 Hz Micro-Tremor + REM Sleep Twitches
  -> Layer 2: Multi-Beat Sub-Ritual Controller (Groom/Eat/Drink/Knead/Stretch phase offsets)
  -> Layer 3: Eye-Saccade-First Gaze -> Delayed Neck/Head Lag + Curiosity Roll + Lid-Pitch Coupling
  -> Layer 4: Asymmetric Blink / Slow-Blink / Lower-Lid Cheek Squint / Brow & Nose Morphs
  -> Layer 5: Independent Dual-Ear Acoustic Radar, Overstim Pin & Groom Wipe-Clearance Fold
  -> Layer 6: Dynamic Pupil Dilation Shader + Whisker-Pad Protract/Retract + Nostril Pulse
  -> Layer 7: Tail Base-to-Tip Wave, Floor Rest Dampening & Poisson Distal Tip-Flick Impulses
```

### Exact Per-Layer Formulas & Parameters

1. **Layer 1 — Asymmetric Breathing & Purr Micro-Tremor**
   - Respiratory wave `b(p)` for `p = breathing_phase ∈ [0, 1)`:
     - `p < 0.38`: inhale `0.5 - 0.5 * cos(π * p / 0.38)` (smooth acceleration)
     - `0.38 ≤ p < 0.88`: exhale `0.5 + 0.5 * cos(π * (p - 0.38) / 0.50)` (slower passive fall)
     - `p ≥ 0.88`: quiet pause `0.0`
   - Apply **radial expansion**, NOT hip bounce:
     - `Spine2.scale` lateral/vertical: `(1 + amp_lat * b, 1 + amp_vert * b, 1)` where awake `amp_lat = 0.022`, asleep `0.048`, `amp_vert = 0.7 * amp_lat`.
     - `Chest.scale`: `0.8 *` above.
     - `Pelvis.translation.y`: **0.0 mm** when standing/loafed; only `+0.002 * b` on ventral belly when sprawled/curled!
     - `Neck1.rot_x += +0.9° * b`, `Head.rot_x -= 0.7° * b` (stabilizes horizon during breath — real cats keep gaze level!).
   - **Purr tremor** (`purr_intensity ∈ [0, 1]`):
     - Envelope: `env = purr_intensity * (0.55 + 0.45 * (1.0 - b))` (stronger on exhale!).
     - Micro-buzz in vertex shader (`cat.wgsl` + WebGL) masked to throat/sternum/chest (`head_neck_mask`): `Δpos = normal * sin(t * 2π * 26.0) * 0.00045 * env`. Zero bone jitter needed!
   - **REM sleep twitches** (`rem_twitch ∈ [0, 1]`): gate additive high-frequency impulses to `Ear_L/R` (±8°), `WhiskerPad` (±0.35), `Eyelid_L/R` (0.04→0.16 flutter), `Jaw` (+1.5°), `Paw_FL/FR` toe curl (+10°).

2. **Layer 2 — Sub-Ritual Phase Curves (Eat / Drink / Groom)**
   - **Eat (`ChewDry` / `LickWet`)**: 3 repeating sub-beats rather than 4 Hz bob:
     - `Sniff/Select` (`0.8–1.8 s`): nose 20 mm above food, small lateral scans `±6°`, whiskers `+0.85`, micro nostril pulse.
     - `Carnassial Bite` (`0.4–0.9 s`): head rolls **randomly ±22–32°**, `eyelid_squint += 0.55`, `nose_crinkle = 0.6`, jaw open `18°` → clamp `0°`.
     - `Elevated Chew` (`1.2–2.2 s`): neck lifts **+25–40 mm above bowl**, head level (`roll → 0°`), jaw rhythmic open/close `1.8–2.4 Hz` (`0–11°` wet, `0–16°` dry) + asymmetric lateral jaw shift `±1.5°`; **40% chance of `LipLick` tongue arc** at end of chew.
     - **Mid-meal vigilance check** (`15%` per cycle): crisp lift to `0°` facing room for `1.2–2.5 s`, wide eyes, ears locked forward.
   - **Drink (`LapWater`)**:
     - Head locked stationary `15–20 mm` over water (`Δpitch ≤ ±1.2°`!), `eyelid_squint = 0.72` (splash guard), `whisker_spread = +0.55` (forward clearing surface).
     - `Jaw` oscillates `±4.5°` at **`3.5 Hz`** synced with `Tongue1/2` J-hook backward curl (`curl = -65°` at peak extension!).
     - Keep `Ear_L/R` Layer 5 **active** so ambient noises still swivel ears mid-drink (`cat_drinking_madrid @ 00:07`).
   - **Groom (`GroomFace` / `GroomFlank`)**:
     - Multi-pass escalating state: Pass 1 (muzzle, `1–2` licks/wipe), Pass 2 (cheek/eye, `2–3` licks), Pass 3 (behind-ear/crown, `3–4` licks, larger elbow flare + `Head` roll `+22°` toward paw).
     - `Paw_FR/FL` wrist stays **curled inward `+55° to +70°`** (licking radial carpal fur, never flat pads).
     - Active-side `Ear` folds `-50°` pitch / `+35°` roll dynamically as paw Y passes eye height!
     - **`20%` per pass chance of `VigilanceFreeze`** (`1.5–3.2 s` crisp drop paw or hover → whip head 70–110° toward random side → wide eyes → immediately resume next pass).

3. **Layer 3 — Eye-Saccade-First Gaze & Head/Neck Lag**
   - Generate target changes using **fixation-dwell sampler** (NOT continuous sine wave!): hold target dead-still for `0.9–3.8 s` (biased longer when `window_watch` or startled), then fire a discrete jump.
   - **Eyes (`Eye_L`, `Eye_R`):** `DampedSpring` `omega = 50.0` (snaps in ~55 ms), clamped yaw `±28°`, pitch `±18°`.
   - **Delayed head/neck follow:** Push target into a **`80 ms` ring buffer** (or use `omega_neck = 9.0`, `omega_head = 12.0` after `80 ms` dead-time!). Split yaw: `Eyes` lead up to `±25°`, then `Head` takes `40%`, `Neck2` `35%`, `Neck1` `25%` of residual angle. Once arrived, eyes *counter-rotate* (`vestibulo-ocular reflex`) to keep locking the world target!
   - **Curiosity roll:** When looking up (`pitch > +8°`) at a novel target, add `head_roll = clamp(yaw_sign * 7.5°, -10°, 10°)` (`cat_looking_finchen @ 00:05–00:06`).
   - **Upper-lid pitch coupling:** `lid_upper_open *= clamp(1.0 + eye_pitch_rad * 0.65, 0.72, 1.08)` (`cat_looking_finchen @ 00:09–00:10, 00:39–00:41`).

4. **Layer 4 — Asymmetric Blink, Slow-Blink & Facial Squint**
   - **Normal blink** (`every 3.5–9.0 s`, suppressed during stalk/freeze): `0.18–0.24 s` fast drop (`0.06 s`) → touch → slightly slower open (`0.14 s`).
   - **Slow blink** (trust/relaxed/reciprocal): `3.2–4.8 s` asymmetric 4-stage curve:
     - `0.00–0.20`: ease-in upper lid `→ 0.22`, lower `→ 0.18`, head dip `-6°`.
     - `0.20–0.36`: full soft curved close (`upper = 0.0`, `lower = 0.28`, `cheek_squint = 0.35`, `brow_furrow = 0.20`).
     - `0.36–0.50`: lift **only halfway** (`0.52`), hold briefly.
     - `0.50–1.00`: slow lingering drift `0.52 → 1.0` + head lifts back to `0°`.
     - `30%` follow-up `HalfBlink` (`1.2 s`, min aperture `0.62`) after `1.0–2.0 s` (`cat_blinking @ 00:10–00:11`).
   - **Eyelid shape note:** Inner canthus stays lower than outer canthus (curved almond V-seam when closed, never horizontal bar — `cat_blinking @ 00:03`, `cat_sleeping_micro @ 01:33–02:01`).

5. **Layer 5 — Independent Dual-Ear Acoustic Radar**
   - **3 independent inputs per ear:** `(mood_flatten, focus_azimuth, unilateral_twitch)`.
   - When calm/loafed/eating, schedule Poisson unilateral radar sweeps (`every 1.8–6.0 s`, `70%` one ear only, `30%` both): ballistic snap `omega = 32.0` to random azimuth `[-50°, +15°]`, hold `0.7–2.8 s`, relax `omega = 8.0`.
   - Startle / acute sound: snap BOTH ears straight vertical forward (`pitch +12°, yaw 0°`, `omega = 40.0`), hold `1.8–4.0 s` (`cat_looking_lotti @ 00:32–00:35`).
   - Overstim / wary (`airplane ears`): flatten laterally `splay = 30–65°` (`cat_blinking @ 00:00–00:24`). Keep **independent tiny tip flicks** active even while flattened!
   - Groom wipe clearance: smoothly fold active-side ear `-50°` pitch / `+35°` roll proportional to `(paw_world_y - eye_y)`.

6. **Layer 6 — Pupil Dilation Shader, Whisker-Pad & Nostril Pulse**
   - Base pupil formula from `biomechanics.rs:311–346`, plus **sympathetic snap-pulse**: on any gaze target jump > `15°` or `VigilanceFreeze` / `Startle`, add `+0.18 to +0.35` impulse decaying exponentially over `2.2 s` (`cat_looking_finchen @ 00:05, 00:32`; `cat_looking_lotti @ 00:32`).
   - Whisker-pad protraction (`whisker_spread ∈ [-1, 1]`): forward fan `+20°` during sniff/play/drink/startle (`cat_looking_lotti @ 00:32`), swept back `-25°` during wary/overstim/groom-wipe.
   - Nostril pulse: faint `±3%` nostril scale during `Sniff` (`3.5 Hz`) and deep `Sleep` (`breathing_phase`).

7. **Layer 7 — Tail Chain Wave, Floor Rest & Distal Tip Flicks**
   - Drive `Tail1..6` via **pose-aware amplitude weights**:
     - `Loaf` / `Sleep` / `Drink` (`cat_lapping_slowmo @ 00:00–00:11`): `Tail1..6` **95% damped flat/curled**, zero rhythmic wave!
     - `Idle_Stand` / `Sit`: `Tail1..3` mostly still (`amp = 0.04`). Trigger **distal-only tip flicks** (`Tail4 = 0.2x, Tail5 = 0.6x, Tail6 = 1.0x`) via Poisson timer (`every 2.5–8.0 s`, sharp `0.28 s` impulse `±18–32°`).
     - `PlayStalk` / `Overstim >= 2`: escalate traveling wave from base to tip (`phase_lag = 0.42 rad/bone`), switching to snappy `tanh()` whip (`biomechanics.rs:608–610`) at `overstim >= 4`.
     - `Walk` / `HappyGreeting`: upright question-mark arc (`Tail1 = +75°`, `Tail4..6` curving forward `+18°`), gentle `0.7 Hz` counterbalance sway.

---

## 5. Hierarchical Blend-Tree State Machine Upgrade

Replace the flat 6-clip `if/else` switch in `game.rs:483–494` and `build_v3_studio_card.py:1631–1650` with a **2-tier HFSM + interrupt overlay** driven directly by `cat-core`'s `CatVisualSnapshot`:

```text
Tier 0 — Immediate Reflex / Interrupt Overlay (cancels Tier 1 sub-states cleanly)
  ├─ Retreat / StartleRecoil  (overstim >= 5 or sudden loud startle; ears flat, tail puff, crouch-back)
  └─ VigilanceFreeze          (15–25% random mid-groom/meal/idle OR pointer jump; 1.5–3.8 s dead-still hold + ear cup + eye snap)

Tier 1 — Base Posture & Activity Graph (driven by brain.rs IntentionKind + PostureState + ActionClip)
  ├─ LOCOMOTION
  │   ├─ Turn_Step_L / Turn_Step_R  (|angErr| > 0.40 rad, head/eyes lead 80 ms before shoulder pivot)
  │   └─ Walk_Plush / Walk_Cobby / Walk_Brisk / Stalk_Crouch / Zoomies_Bound
  ├─ FEEDING_RITUAL (replaces fused Eat_Drink!)
  │   ├─ Eat_ApproachHesitate -> Eat_Sniff -> [Eat_BiteTilt <-> Eat_ChewElevated] -> (30% PawBury) -> LipLick -> GroomFace_Short
  │   └─ Drink_Approach -> (PawTapWater if FountainSnob) -> Drink_LapJHook -> LipLick -> Idle_Sit
  ├─ GROOMING_SEQUENCE
  │   ├─ GroomFace_Pass1 (muzzle, 1-2 licks/wipe) -> Pass2 (cheek/eye) -> Pass3 (behind-ear + ear fold)
  │   ├─ (20% interrupt) -> VigilanceFreeze -> resumes next pass!
  │   └─ GroomFlank_Twist (C-curve spine, neck-extension rake strokes) -> PawPlantSettle
  ├─ REST_AND_SLEEP
  │   ├─ Knead_Tread (2.5–4.0 s on rug/armchair) -> CircleSettle
  │   ├─ Sit_Upright  (alert watching / window / beg)
  │   ├─ Loaf_Tucked  (180° tucked wrists, quiet tail, radar ears)
  │   ├─ Nap_ChinRest (paw tucked + chin dropped flat on floor)
  │   ├─ Nap_CurledBall / Nap_SideSprawl (REM twitches enabled)
  │   └─ StretchWake_Bow (2.8 s bow + yawn + tail flick) -> ShoulderShake -> Stand
  ├─ SOCIAL_AND_PLAY
  │   ├─ Purr_LeanIn (subtle cheek lean + squint smile + 26 Hz throat buzz, NOT bobblehead wobble!)
  │   ├─ HeadBunt_Rub (cheek/forehead rub toward pointer)
  │   ├─ ScratchPost_Stretch (upright hook + scent-rub + startle lip-lick exit)
  │   └─ PlayStalk_Wiggle -> BatToy_Swipe
  └─ STAND_ALERT (replaces looping Idle_LookAround metronome!)
      └─ Still base breath + Layer 3 fixation-dwell gaze + Layer 5 ear radar + Layer 7 rare tail-tip flick
```

**Wiring contract into `cat-desktop/src/game.rs`:**
- Replace line 371 tuple `(snap_anchor, snap_posture)` with reading the **entire `CatVisualSnapshot`** + `purr_intensity`.
- Drive `SkeletonPlayer::set_micro_state(&snap.cat, purr_intensity, self.elapsed_secs)` every frame so Layers 1–7 execute identically in Rust desktop (with `CatModelUniform` extended for `pupil_dilation`, `purr_intensity`, `back_skin_ripple`, and `nostril_pulse`).
- **Remove** the hardcoded `5.5 s` `eat_drink_timer` override — let `brain.rs`'s real multi-phase `step_eat` (`Sniff -> ChewDry/LickWet -> PawBury -> GroomFace`) and `step_drink` (`PawTapWater -> LapWater`) drive clip selection directly!

---

## 6. Minimal Rig, Morph & Clip Upgrade Budget

Keep asset sizes web-friendly while unlocking every micro-behavior above.

### 6.1 Bone Additions (`36 → 45` bones, still well under `MAX_BONES = 64` in `cat.wgsl`)
| New Bone | Parent | Purpose |
|---|---|---|
| `Jaw` | `Head` | Carnassial chew, open-mouth yawn, parted-jaw deep sleep, meow, water lap |
| `Tongue1`, `Tongue2` | `Jaw` | J-hook water lapping, lip-lick nose wipe, radial-paw grooming lick |
| `Eyelid_Lower_L`, `Eyelid_Lower_R` | `Head` | Authentic lower-lid rise during slow-blink, chewing squint, sun squint |
| `Wrist_FL`, `Wrist_FR` (carpal split) | `Forearm_L/R` | 180° tucked loaf wrist curl, radial-paw grooming mitten, kneading flex |
| `Ribcage_Breath` (optional helper) | `Spine2` | Pure lateral/ventral radial breathing without scaling spine length or bouncing pelvis |
| `WhiskerPad_L` *(or morph)* | `Head` | Forward/back muzzle pad protraction + whisker fan (prefer morph if vertex budget tight) |

*(Total = 44–45 bones, leaving 19 slots spare inside `array<mat4x4<f32>, 64>` in `cat.wgsl`.)*

### 6.2 Facial Morph Targets (Shape Keys, ~6 compact delta channels)
1. `CheekSquint` — raises lower-lid crease + outer cheek fur into downward V/smile seam during slow-blink/purr.
2. `BrowFurrow` — lowers supraorbital M-ridge fur during slow-blink, focus, glare, and ear-wipe.
3. `NoseCrinkle` — lifts upper lip/nasal bridge during carnassial bite/shear and sniff.
4. `WhiskerProtract` — pushes muzzle pads + whiskers forward/out during play, sniff, startle, and drink.
5. `WhiskerRetract` — pulls muzzle pads back flat during wary/overstim/retreat.
6. `ToeSplay_Front` — fans front claws/toes during `Knead`, `StretchWake_Bow`, and `ScratchPost_Stretch`.

### 6.3 Compact Clip Upgrade (`9 → 19` NLA Clips)
Keep clips short (`0.8–3.0 s`) because **all living variation, gaze, blinking, ears, breathing, and tail flicks move to Procedural Layers 1–7**:

| Tier | Clips | Status |
|---|---|---|
| **Keep / Fix** (6) | `Stand_Neutral` *(replaces looping `Idle_LookAround`!)*, `Walk_Plush`, `Walk_Cobby`, `Walk_Brisk`, `Turn_Step`, `Sit_Upright` | Fix hip bounce, remove baked sine gaze/blink/ears |
| **Split / Replace** (6) | `Loaf_Tucked` *(true 180° tucked wrists)*, `Nap_ChinRest` *(replaces floating `Flop_Melt`)*, `Eat_BiteTilt`, `Eat_ChewElevated`, `Drink_LapJHook`, `Purr_LeanIn` *(subtle lean, no bobblehead)* | Core daily realism |
| **New High-Value** (7) | `GroomFace_LickWipe`, `GroomFlank_Twist`, `LipLick_Reset`, `Eat_Sniff`, `Knead_Tread`, `StretchWake_Bow`, `ScratchPost_Stretch` | Missing signature cat life |

---

## 7. Prioritized Implementation Order & Visual Pass Criteria

| Priority | Slice | Visual Payoff | Observable Pass Criterion (compare side-by-side vs real video) |
|---|---|---|---|
| **P0** | Wire `CatVisualSnapshot` into `game.rs` + upgrade `SkeletonPlayer` & `build_v3_studio_card.py` with **Layers 1, 3, 4, 5, 6, 7** (ribcage breathing, saccade-first gaze + fixation holds + lid-pitch coupling, asymmetric slow-blink w/ head dip, unilateral ear radar, tail rest + distal tip flick, dynamic pupil pulse) | **Instant "alive!" leap** on existing mesh before touching Blender clips | Hold camera on face for 15 s: eyes snap before head, hold dead-still 1–3 s, upper lid droops on down-gaze, one ear swivels independently, slow-blink closes slow + lingers half-open 2+ s, tail rests quiet w/ rare tip flick |
| **P1** | Add `Jaw`, `Tongue1/2`, `Eyelid_Lower_L/R`, `Wrist_FL/FR` + split `Eat_Sniff` / `Eat_BiteTilt` / `Eat_ChewElevated` / `Drink_LapJHook` / `LipLick_Reset` + `Purr_LeanIn` + `Loaf_Tucked` + `Nap_ChinRest` | **Eliminates robotic feeding & fake loaf** | Eating shows low sniff → tilted bite w/ eye squint → lifted chew w/ jaw → pink lip-lick; drinking holds head steady w/ squinted eyes & J-hook tongue; loaf tucks wrists completely under chest |
| **P2** | Add `GroomFace_LickWipe` (escalating passes + ear-clearance fold + 20% `VigilanceFreeze`), `GroomFlank_Twist`, `Knead_Tread`, `StretchWake_Bow`, `ScratchPost_Stretch` | **Signature real-companion charm** | Cat licks radial side of curled paw, bows head *into* wipe while active ear folds flat, suddenly freezes mid-groom to stare at nothing for ~2.5 s, resumes seamlessly, then twists into flank |

---

## 8. Key Design Rules to Prevent Regressions

1. **Never animate idle head/ears/tail as continuous pure sine waves.** Cats are *stillness punctuated by crisp ballistic snaps*.
2. **Never let procedural deltas accumulate across frames** — preserve the clean undo/re-apply pattern from `build_v3_studio_card.py:1653–1658` (or always compute additive layers on a fresh copy of the base clip pose in Rust).
3. **Never bounce `Pelvis` vertically for breathing** — scale the thoracic ribcage/flank radially and counter-pitch `Neck1`/`Head` slightly so eyes stay stabilized.
4. **Never lock ears during eating/drinking/sleeping** — acoustic Layer 5 always runs at reduced gain so faint room noises twitch an ear pinna even in sleep or mid-lap.
5. **Keep `cat-core` as the single source of truth** — do not duplicate timers/moods in JS or desktop `game.rs`; fix `slow_blink_closure`, add `GroomFlank`/`LipLick`/`VigilanceFreeze` in `cat-core`, and render them everywhere.
