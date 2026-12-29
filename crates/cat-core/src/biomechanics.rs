use std::f32::consts::{PI, TAU};

use crate::types::{
    ActionClip, BlinkMode, CatVisualSnapshot, FurStroke, IntentionKind, MAX_FUR_STROKES, PetZone,
    PostureState, Rng64, RoomAnchorId, SensoryInput, SleepStage,
};

const SLOW_BLINK_DURATION_SECS: f32 = 1.6;
const FUR_STROKE_LIFETIME_SECS: f32 = 3.5;
const FUR_STROKE_DECAY_RATE: f32 = 0.95;
const FUR_STROKE_MIN_STRENGTH: f32 = 0.02;
const FUR_STROKE_COOLDOWN_SECS: f32 = 0.12;
const BASELINE_COAT_GLOSS: f32 = 0.55;

/// Timestep-independent analytical critically-damped scalar spring.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct DampedSpring {
    /// Current spring position.
    pub pos: f32,
    /// Current spring velocity in units per second.
    pub vel: f32,
}

impl DampedSpring {
    /// Creates a spring resting at `initial` with zero velocity.
    #[must_use]
    pub const fn new(initial: f32) -> Self {
        Self {
            pos: initial,
            vel: 0.0,
        }
    }

    /// Advances the spring analytically toward `target` with angular frequency `omega` over `dt_secs`.
    pub fn step(&mut self, target: f32, omega: f32, dt_secs: f32) {
        if !target.is_finite()
            || !omega.is_finite()
            || !dt_secs.is_finite()
            || omega <= 0.0
            || dt_secs <= 0.0
        {
            return;
        }
        let offset = self.pos - target;
        let coeff = self.vel + omega * offset;
        let decay = (-omega * dt_secs).exp();
        self.pos = decay * (offset + coeff * dt_secs) + target;
        self.vel = decay * (self.vel - omega * coeff * dt_secs);
    }

    /// Immediately resets position to `value` with zero velocity.
    pub fn snap(&mut self, value: f32) {
        if value.is_finite() {
            self.pos = value;
            self.vel = 0.0;
        }
    }
}

/// Per-frame behavioral, lighting, affective, and sensory inputs for feline biomechanics.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BiomechInput {
    pub dt_secs: f32,
    pub cat_x: f32,
    pub cat_y: f32,
    pub facing_right: bool,
    pub vx: f32,
    pub vy: f32,
    pub anchor: RoomAnchorId,
    pub posture: PostureState,
    pub sleep_stage: SleepStage,
    pub action: ActionClip,
    pub intention: IntentionKind,
    pub overstim_stage: u8,
    pub ambient_lux: f32,
    pub arousal: f32,
    pub valence: f32,
    pub trust: f32,
    pub hunger: f32,
    pub sensory: SensoryInput,
    pub slow_blink_trigger: bool,
    pub brush_boost: bool,
}

/// Visual and continuous audio-coupling outputs produced by a single biomechanical step.
#[derive(Debug, Clone, PartialEq)]
pub struct BiomechOutput {
    pub cat: CatVisualSnapshot,
    pub purr_intensity: f32,
    pub solicitation_weight: f32,
    pub breathing_phase: f32,
}

/// Persistent spring, micro-oscillator, and tactile fur-stroke state for a cat.
#[derive(Debug, Clone, PartialEq)]
pub struct BiomechState {
    pupil_dilation: DampedSpring,
    eyelid_open: DampedSpring,
    gaze_x: DampedSpring,
    gaze_y: DampedSpring,
    ear_left: DampedSpring,
    ear_right: DampedSpring,
    ear_flatten: DampedSpring,
    whisker_spread: DampedSpring,
    tail_elevation: DampedSpring,
    tail_curl: DampedSpring,
    tail_puff: DampedSpring,
    tail_sway_amp: DampedSpring,
    body_tension: DampedSpring,
    breathing_bpm: DampedSpring,
    purr_intensity: DampedSpring,
    solicitation_weight: DampedSpring,
    breathing_phase: f32,
    tail_phase: f32,
    blink_timer_s: f32,
    blink_duration_s: f32,
    blink_elapsed_s: f32,
    blink_mode: BlinkMode,
    rem_twitch_timer_s: f32,
    rem_twitch_burst_s: f32,
    rem_twitch_phase: f32,
    rem_twitch: f32,
    back_skin_ripple: f32,
    ripple_phase: f32,
    coat_gloss: f32,
    ear_scan_timer_s: f32,
    ear_scan_left: f32,
    ear_scan_right: f32,
    saccade_timer_s: f32,
    saccade_x: f32,
    saccade_y: f32,
    prev_pointer_x: f32,
    prev_pointer_y: f32,
    prev_petting: bool,
    prev_overstim_stage: u8,
    fur_stroke_cooldown_s: f32,
    fur_strokes: Vec<FurStroke>,
}

impl Default for BiomechState {
    fn default() -> Self {
        Self::new()
    }
}

impl BiomechState {
    /// Initializes calm neutral springs, oscillators, and an empty fur-stroke buffer.
    #[must_use]
    pub fn new() -> Self {
        Self {
            pupil_dilation: DampedSpring::new(0.45),
            eyelid_open: DampedSpring::new(0.88),
            gaze_x: DampedSpring::new(0.50),
            gaze_y: DampedSpring::new(0.55),
            ear_left: DampedSpring::new(0.0),
            ear_right: DampedSpring::new(0.0),
            ear_flatten: DampedSpring::new(0.0),
            whisker_spread: DampedSpring::new(0.05),
            tail_elevation: DampedSpring::new(0.55),
            tail_curl: DampedSpring::new(0.40),
            tail_puff: DampedSpring::new(0.02),
            tail_sway_amp: DampedSpring::new(0.14),
            body_tension: DampedSpring::new(0.35),
            breathing_bpm: DampedSpring::new(28.0),
            purr_intensity: DampedSpring::new(0.0),
            solicitation_weight: DampedSpring::new(0.0),
            breathing_phase: 0.0,
            tail_phase: 0.0,
            blink_timer_s: 5.5,
            blink_duration_s: 0.0,
            blink_elapsed_s: 0.0,
            blink_mode: BlinkMode::Normal,
            rem_twitch_timer_s: 2.2,
            rem_twitch_burst_s: 0.0,
            rem_twitch_phase: 0.0,
            rem_twitch: 0.0,
            back_skin_ripple: 0.0,
            ripple_phase: 0.0,
            coat_gloss: BASELINE_COAT_GLOSS,
            ear_scan_timer_s: 2.0,
            ear_scan_left: 0.0,
            ear_scan_right: 0.0,
            saccade_timer_s: 1.4,
            saccade_x: 0.0,
            saccade_y: 0.0,
            prev_pointer_x: 0.0,
            prev_pointer_y: 0.0,
            prev_petting: false,
            prev_overstim_stage: 0,
            fur_stroke_cooldown_s: 0.0,
            fur_strokes: Vec::with_capacity(MAX_FUR_STROKES),
        }
    }

    /// Advances all biomechanical springs, oscillators, and tactile buffers by `input.dt_secs`.
    pub fn step(&mut self, input: &BiomechInput, rng: &mut Rng64) -> BiomechOutput {
        let dt = sanitize_dt(input.dt_secs);

        self.step_breathing_and_rem(input, dt, rng);
        self.step_pupil(input, dt);
        self.step_blink_and_eyelid(input, dt, rng);
        self.step_gaze(input, dt, rng);
        self.step_ears(input, dt, rng);
        self.step_whiskers(input, dt);
        let tail_sway = self.step_tail(input, dt);
        self.step_body_tension(input, dt);
        self.step_purr_and_solicitation(input, dt);
        self.step_fur_strokes_and_coat(input, dt);

        self.prev_pointer_x = input.sensory.pointer_x;
        self.prev_pointer_y = input.sensory.pointer_y;
        self.prev_petting = input.sensory.petting;
        self.prev_overstim_stage = input.overstim_stage;

        let purr_intensity = self.purr_intensity.pos.clamp(0.0, 1.0);
        let solicitation_weight = self.solicitation_weight.pos.clamp(0.0, 1.0);

        let cat = CatVisualSnapshot {
            x: input.cat_x,
            y: input.cat_y,
            facing_right: input.facing_right,
            vx: input.vx,
            vy: input.vy,
            anchor: input.anchor,
            posture: input.posture,
            sleep_stage: input.sleep_stage,
            action: input.action,
            intention: input.intention,
            pupil_dilation: self.pupil_dilation.pos.clamp(0.08, 0.98),
            eyelid_open: self.eyelid_open.pos.clamp(0.0, 1.0),
            blink_mode: self.blink_mode,
            gaze_x: self.gaze_x.pos.clamp(0.0, 1.0),
            gaze_y: self.gaze_y.pos.clamp(0.0, 1.0),
            ear_left_angle: self.ear_left.pos.clamp(-1.0, 1.0),
            ear_right_angle: self.ear_right.pos.clamp(-1.0, 1.0),
            ear_flatten: self.ear_flatten.pos.clamp(0.0, 1.0),
            whisker_spread: self.whisker_spread.pos.clamp(-1.0, 1.0),
            tail_elevation: self.tail_elevation.pos.clamp(0.0, 1.0),
            tail_sway: tail_sway.clamp(-1.0, 1.0),
            tail_curl: self.tail_curl.pos.clamp(0.0, 1.0),
            tail_puff: self.tail_puff.pos.clamp(0.0, 1.0),
            breathing_phase: self.breathing_phase,
            breathing_bpm: self.breathing_bpm.pos.clamp(14.0, 48.0),
            rem_twitch: self.rem_twitch.clamp(0.0, 1.0),
            back_skin_ripple: self.back_skin_ripple.clamp(0.0, 1.0),
            coat_gloss: self.coat_gloss.clamp(0.0, 1.0),
            body_tension: self.body_tension.pos.clamp(0.0, 1.0),
            overstim_stage: input.overstim_stage,
            fur_strokes: self.fur_strokes.clone(),
        };

        BiomechOutput {
            cat,
            purr_intensity,
            solicitation_weight,
            breathing_phase: self.breathing_phase,
        }
    }

    fn step_breathing_and_rem(&mut self, input: &BiomechInput, dt: f32, rng: &mut Rng64) {
        let arousal = clamp_unit(input.arousal);
        if input.sleep_stage == SleepStage::DeepRem {
            if self.rem_twitch_burst_s > 0.0 {
                self.rem_twitch_burst_s = (self.rem_twitch_burst_s - dt).max(0.0);
                self.rem_twitch_phase = (self.rem_twitch_phase + dt * 4.8).rem_euclid(1.0);
                let base_pulse = (self.rem_twitch_phase * TAU).sin().max(0.0);
                let harmonic = 0.65 + 0.35 * (self.rem_twitch_phase * 2.7 * TAU).sin().abs();
                self.rem_twitch = (base_pulse * base_pulse * harmonic).clamp(0.0, 1.0);
            } else {
                self.rem_twitch *= (-10.0 * dt).exp();
                if self.rem_twitch < 0.005 {
                    self.rem_twitch = 0.0;
                }
                self.rem_twitch_timer_s -= dt;
                if self.rem_twitch_timer_s <= 0.0 {
                    self.rem_twitch_burst_s = 0.75 + rng.next_f32() * 0.85;
                    self.rem_twitch_timer_s = 3.0 + rng.next_f32() * 5.5;
                    self.rem_twitch_phase = 0.12;
                    self.rem_twitch = 0.45;
                }
            }
        } else {
            self.rem_twitch_burst_s = 0.0;
            self.rem_twitch *= (-12.0 * dt).exp();
            if self.rem_twitch < 0.005 {
                self.rem_twitch = 0.0;
            }
        }

        let target_bpm = match input.sleep_stage {
            SleepStage::LightNrem => 18.5 + 2.5 * arousal,
            SleepStage::DeepRem => {
                let irregularity = 0.5 + 0.5 * (self.rem_twitch_phase * TAU).sin();
                19.0 + 2.8 * irregularity
            }
            SleepStage::Drowsy => 22.0 + 3.5 * arousal,
            SleepStage::Awake => {
                if arousal <= 0.50 {
                    26.0 + 12.0 * arousal
                } else {
                    32.0 + 16.0 * (arousal - 0.50)
                }
            }
        };

        self.breathing_bpm.step(target_bpm, 2.8, dt);
        let cycles_per_sec = self.breathing_bpm.pos.clamp(14.0, 48.0) / 60.0;
        self.breathing_phase = (self.breathing_phase + dt * cycles_per_sec).rem_euclid(1.0);
    }

    fn step_pupil(&mut self, input: &BiomechInput, dt: f32) {
        let lux = clamp_unit(input.ambient_lux);
        let arousal = clamp_unit(input.arousal);
        let optical_base = 0.93 - 0.83 * lux.powf(1.25);

        let target = if is_asleep(input.sleep_stage) {
            (optical_base * 0.85).clamp(0.10, 0.72)
        } else {
            let sympathetic = ((arousal - 0.25).max(0.0) / 0.60).clamp(0.0, 1.0);
            let mut boost = 0.0_f32;
            if matches!(
                input.intention,
                IntentionKind::PlayStalk | IntentionKind::Zoomies | IntentionKind::Retreat
            ) || input.posture == PostureState::CrouchStalk
                || input.action == ActionClip::BatToy
            {
                boost += 0.50;
            }
            if input.sensory.toy_active {
                boost += 0.25;
            }
            if input.overstim_stage >= 2 {
                let stage_above = input.overstim_stage.saturating_sub(1).min(4);
                boost += 0.12 * f32::from(stage_above);
            }
            let override_weight = (sympathetic * 0.92 + boost).clamp(0.0, 1.0);
            (optical_base + (0.94 - optical_base) * override_weight).clamp(0.10, 0.95)
        };

        let omega = if target > self.pupil_dilation.pos {
            9.5
        } else {
            7.0
        };
        self.pupil_dilation.step(target, omega, dt);
    }

    fn step_blink_and_eyelid(&mut self, input: &BiomechInput, dt: f32, rng: &mut Rng64) {
        if is_asleep(input.sleep_stage) {
            self.blink_duration_s = 0.0;
            self.blink_elapsed_s = 0.0;
            let sleep_target = if input.sleep_stage == SleepStage::DeepRem && self.rem_twitch > 0.15
            {
                self.blink_mode = BlinkMode::RemFlutter;
                0.04 + 0.12 * self.rem_twitch
            } else {
                self.blink_mode = BlinkMode::Normal;
                0.04
            };
            self.eyelid_open.step(sleep_target, 10.0, dt);
            return;
        }

        let is_stalking = input.posture == PostureState::CrouchStalk
            || input.intention == IntentionKind::PlayStalk;
        let resting_open = resting_eyelid_aperture(input, is_stalking);

        if input.slow_blink_trigger && self.blink_mode != BlinkMode::SlowBlink {
            self.blink_mode = BlinkMode::SlowBlink;
            self.blink_duration_s = SLOW_BLINK_DURATION_SECS;
            self.blink_elapsed_s = 0.0;
            self.blink_timer_s = 5.0 + rng.next_f32() * 4.0;
        } else if self.blink_duration_s <= 0.0 {
            let rate = if is_stalking { 0.20 } else { 1.0 };
            self.blink_timer_s -= dt * rate;
            if self.blink_timer_s <= 0.0 {
                let bonded_relaxed = input.trust >= 0.45
                    && input.valence >= 0.25
                    && input.arousal <= 0.45
                    && input.overstim_stage == 0
                    && !is_stalking;
                if bonded_relaxed && rng.next_f32() < 0.38 {
                    self.blink_mode = BlinkMode::SlowBlink;
                    self.blink_duration_s = SLOW_BLINK_DURATION_SECS;
                } else {
                    self.blink_mode = BlinkMode::Normal;
                    self.blink_duration_s = 0.20 + rng.next_f32() * 0.06;
                }
                self.blink_elapsed_s = 0.0;
                self.blink_timer_s = 4.0 + rng.next_f32() * 5.0;
            }
        }

        let (target_open, omega) = if self.blink_duration_s > 0.0 {
            self.blink_elapsed_s += dt;
            if self.blink_elapsed_s >= self.blink_duration_s {
                self.blink_duration_s = 0.0;
                self.blink_elapsed_s = 0.0;
                self.blink_mode = BlinkMode::Normal;
                (resting_open, 12.0)
            } else {
                let progress = (self.blink_elapsed_s / self.blink_duration_s).clamp(0.0, 1.0);
                match self.blink_mode {
                    BlinkMode::SlowBlink => {
                        let closure = slow_blink_closure(progress);
                        let target = resting_open * (1.0 - closure) + 0.05 * closure;
                        (target, 10.5)
                    }
                    BlinkMode::Normal | BlinkMode::RemFlutter => {
                        let closure = (PI * progress).sin().clamp(0.0, 1.0);
                        let target = resting_open * (1.0 - closure) + 0.02 * closure;
                        (target, 28.0)
                    }
                }
            }
        } else {
            self.blink_mode = BlinkMode::Normal;
            (resting_open, 9.0)
        };

        self.eyelid_open.step(target_open, omega, dt);
    }

    fn step_gaze(&mut self, input: &BiomechInput, dt: f32, rng: &mut Rng64) {
        let head_x = (input.cat_x + if input.facing_right { 0.04 } else { -0.04 }).clamp(0.0, 1.0);
        let head_y = (input.cat_y - 0.05).clamp(0.0, 1.0);

        if is_asleep(input.sleep_stage) {
            self.gaze_x.step(head_x, 4.0, dt);
            self.gaze_y.step((head_y + 0.06).clamp(0.0, 1.0), 4.0, dt);
            return;
        }

        self.saccade_timer_s -= dt;
        if self.saccade_timer_s <= 0.0 {
            self.saccade_timer_s = 0.8 + rng.next_f32() * 1.7;
            self.saccade_x = (rng.next_f32() - 0.5) * 0.06;
            self.saccade_y = (rng.next_f32() - 0.5) * 0.04;
        }

        let ptr_horiz = input.sensory.pointer_x - head_x;
        let ptr_vert = input.sensory.pointer_y - head_y;
        let pointer_dist = ptr_horiz.hypot(ptr_vert);
        let pointer_present = input.sensory.petting
            || input.sensory.pointer_speed > 0.01
            || input.sensory.pointer_x > 0.001
            || input.sensory.pointer_y > 0.001;

        let (target_x, target_y, omega) = if input.overstim_stage >= 4 && pointer_present {
            (
                clamp_unit(input.sensory.pointer_x),
                clamp_unit(input.sensory.pointer_y),
                24.0,
            )
        } else if input.sensory.toy_active {
            (
                clamp_unit(input.sensory.toy_x),
                clamp_unit(input.sensory.toy_y),
                26.0,
            )
        } else if pointer_present && (input.sensory.petting || pointer_dist < 0.38) {
            (
                (clamp_unit(input.sensory.pointer_x) + self.saccade_x * 0.35).clamp(0.0, 1.0),
                (clamp_unit(input.sensory.pointer_y) + self.saccade_y * 0.35).clamp(0.0, 1.0),
                16.0,
            )
        } else {
            let (base_x, base_y) = ambient_gaze_target(input, head_x, head_y);
            (
                (base_x + self.saccade_x).clamp(0.0, 1.0),
                (base_y + self.saccade_y).clamp(0.0, 1.0),
                9.5,
            )
        };

        self.gaze_x.step(target_x, omega, dt);
        self.gaze_y.step(target_y, omega, dt);
    }

    fn step_ears(&mut self, input: &BiomechInput, dt: f32, rng: &mut Rng64) {
        let valence = input.valence.clamp(-1.0, 1.0);
        let flatten_target = match input.overstim_stage {
            0 => {
                if input.intention == IntentionKind::Retreat {
                    0.68
                } else if valence < -0.25 {
                    ((-valence - 0.25) * 0.65).clamp(0.0, 0.60)
                } else if input.posture == PostureState::CrouchStalk {
                    0.14
                } else if input.action == ActionClip::GroomFace {
                    0.12
                } else {
                    0.0
                }
            }
            1 => 0.10,
            2 => 0.40,
            3 => 0.60,
            4 => 0.78,
            5 => 0.88,
            _ => 0.96,
        };
        self.ear_flatten.step(flatten_target, 16.0, dt);

        if input.sleep_stage == SleepStage::DeepRem {
            let left_rem = self.rem_twitch * 0.24;
            let right_rem = -self.rem_twitch * 0.20;
            self.ear_left.step(left_rem, 18.0, dt);
            self.ear_right.step(right_rem, 18.0, dt);
            return;
        }

        self.ear_scan_timer_s -= dt;
        if self.ear_scan_timer_s <= 0.0 {
            self.ear_scan_timer_s = 2.0 + rng.next_f32() * 3.5;
            let scan_amp = if input.sleep_stage == SleepStage::LightNrem {
                0.24
            } else {
                0.32
            };
            self.ear_scan_left = (rng.next_f32() - 0.5) * 2.0 * scan_amp;
            self.ear_scan_right = (rng.next_f32() - 0.5) * 2.0 * scan_amp;
        }

        let (mut left_target, mut right_target) =
            if input.sensory.toy_active && input.sleep_stage != SleepStage::LightNrem {
                let az = ((input.sensory.toy_x - input.cat_x) / 0.30).clamp(-1.0, 1.0);
                (az * 0.75, az * 0.75)
            } else {
                let ptr_horiz = input.sensory.pointer_x - input.cat_x;
                let ptr_vert = input.sensory.pointer_y - input.cat_y;
                let pointer_dist = ptr_horiz.hypot(ptr_vert);
                let pointer_audible = input.sensory.pointer_speed > 0.02
                    || input.sensory.petting
                    || (pointer_dist < 0.45
                        && (input.sensory.pointer_x > 0.001 || input.sensory.pointer_y > 0.001));
                if pointer_audible {
                    let az = (ptr_horiz / 0.35).clamp(-1.0, 1.0);
                    let gain = if input.sleep_stage == SleepStage::LightNrem {
                        0.50
                    } else {
                        0.85
                    };
                    if az >= 0.0 {
                        (
                            az * 0.32 * gain + self.ear_scan_left * 0.4,
                            az * 0.80 * gain + self.ear_scan_right * 0.25,
                        )
                    } else {
                        (
                            az * 0.80 * gain + self.ear_scan_left * 0.25,
                            az * 0.32 * gain + self.ear_scan_right * 0.4,
                        )
                    }
                } else {
                    (self.ear_scan_left, self.ear_scan_right)
                }
            };

        let splay = 0.35 * self.ear_flatten.pos;
        left_target = (left_target - splay).clamp(-1.0, 1.0);
        right_target = (right_target + splay).clamp(-1.0, 1.0);

        self.ear_left.step(left_target, 26.0, dt);
        self.ear_right.step(right_target, 26.0, dt);
    }

    fn step_whiskers(&mut self, input: &BiomechInput, dt: f32) {
        let mut target = if input.overstim_stage >= 4 || input.intention == IntentionKind::Retreat {
            -0.80
        } else if input.overstim_stage >= 2 {
            -0.38
        } else if is_asleep(input.sleep_stage) {
            0.0
        } else if input.posture == PostureState::CrouchStalk
            || input.intention == IntentionKind::PlayStalk
            || input.action == ActionClip::BatToy
            || input.action == ActionClip::Sniff
            || input.sensory.toy_active
        {
            0.85
        } else if matches!(
            input.intention,
            IntentionKind::WindowWatch | IntentionKind::Zoomies | IntentionKind::SeekPlayer
        ) {
            0.35
        } else {
            0.08
        };

        if input.sleep_stage == SleepStage::DeepRem {
            target += self.rem_twitch * 0.35;
        }

        self.whisker_spread.step(target.clamp(-1.0, 1.0), 14.0, dt);
    }

    fn step_tail(&mut self, input: &BiomechInput, dt: f32) -> f32 {
        let targets = compute_tail_targets(input);

        self.tail_elevation.step(targets.elevation, 8.0, dt);
        self.tail_curl.step(targets.curl, 8.0, dt);
        self.tail_puff.step(targets.puff, 10.0, dt);
        self.tail_sway_amp.step(targets.sway_amp, 12.0, dt);

        self.tail_phase = (self.tail_phase + dt * targets.sway_hz).rem_euclid(1.0);
        let raw_sin = (self.tail_phase * TAU).sin();
        let wave = if input.overstim_stage >= 4 {
            (1.6 * raw_sin).tanh() / 1.6_f32.tanh()
        } else {
            raw_sin
        };

        let rem_flick = if input.sleep_stage == SleepStage::DeepRem {
            self.rem_twitch * 0.22 * (self.rem_twitch_phase * TAU).sin()
        } else {
            0.0
        };

        self.tail_sway_amp.pos * wave + rem_flick
    }

    fn step_body_tension(&mut self, input: &BiomechInput, dt: f32) {
        let base = if input.sleep_stage == SleepStage::DeepRem
            || matches!(
                input.posture,
                PostureState::SideSprawl | PostureState::BellyUp
            ) {
            0.08
        } else if input.sleep_stage == SleepStage::LightNrem
            || input.posture == PostureState::CurledBall
        {
            0.16
        } else if input.sleep_stage == SleepStage::Drowsy || input.posture == PostureState::Loaf {
            0.26
        } else if input.intention == IntentionKind::Retreat {
            0.90
        } else if input.posture == PostureState::CrouchStalk
            || input.intention == IntentionKind::PlayStalk
        {
            0.86
        } else if input.intention == IntentionKind::Zoomies || input.action == ActionClip::BatToy {
            0.82
        } else if matches!(
            input.posture,
            PostureState::StretchBow | PostureState::ScratchUpright
        ) {
            0.66
        } else {
            0.34 + 0.20 * clamp_unit(input.arousal)
        };

        let overstim_add = 0.12 * f32::from(input.overstim_stage.min(6));
        let target = (base + overstim_add).clamp(0.05, 1.0);
        self.body_tension.step(target, 6.5, dt);
    }

    fn step_purr_and_solicitation(&mut self, input: &BiomechInput, dt: f32) {
        if input.overstim_stage >= 1 {
            self.purr_intensity.snap(0.0);
            self.solicitation_weight.snap(0.0);
            return;
        }

        let suppressed = input.sleep_stage == SleepStage::DeepRem
            || matches!(
                input.intention,
                IntentionKind::PlayStalk
                    | IntentionKind::Zoomies
                    | IntentionKind::Retreat
                    | IntentionKind::Eat
                    | IntentionKind::Drink
            );

        let mut target_purr = 0.0_f32;
        if !suppressed {
            if input.sensory.petting && is_loved_zone(input.sensory.pet_zone) {
                target_purr = target_purr.max(0.86 + 0.10 * clamp_unit(input.trust));
            } else if input.sensory.petting
                && matches!(input.sensory.pet_zone, PetZone::Back | PetZone::TailBase)
                && input.valence > 0.05
                && input.trust >= 0.30
            {
                target_purr = target_purr.max(0.58 + 0.16 * clamp_unit(input.trust));
            }

            if input.brush_boost {
                target_purr = target_purr.max(0.82);
            }

            if matches!(input.action, ActionClip::Knead | ActionClip::HeadBunt) {
                target_purr = target_purr.max(0.78);
            }

            if input.valence >= 0.50 && input.arousal <= 0.50 && input.trust >= 0.35 {
                let bliss = ((input.valence - 0.50) / 0.50).clamp(0.0, 1.0);
                target_purr = target_purr.max(0.36 + 0.44 * bliss);
            }

            if matches!(
                input.intention,
                IntentionKind::SeekPlayer | IntentionKind::BegAtBowl
            ) && input.hunger >= 0.45
                && input.trust >= 0.25
                && input.valence >= -0.05
            {
                let hunger_pull = ((input.hunger - 0.45) / 0.55).clamp(0.0, 1.0);
                target_purr = target_purr.max(0.45 + 0.30 * hunger_pull);
            }
        }

        let target_solicitation = if is_asleep(input.sleep_stage) || input.hunger < 0.40 {
            0.0
        } else {
            let hunger_factor = ((input.hunger - 0.40) / 0.50).clamp(0.0, 1.0);
            let context_weight = match input.intention {
                IntentionKind::BegAtBowl => 1.0,
                IntentionKind::SeekPlayer => 0.85,
                _ if input.sensory.petting && input.hunger >= 0.55 => 0.50,
                _ => 0.0,
            };
            (hunger_factor * context_weight).clamp(0.0, 1.0)
        };

        self.purr_intensity.step(target_purr, 3.2, dt);
        self.solicitation_weight.step(target_solicitation, 3.8, dt);
    }

    fn step_fur_strokes_and_coat(&mut self, input: &BiomechInput, dt: f32) {
        let decay = (-dt * FUR_STROKE_DECAY_RATE).exp();
        for stroke in &mut self.fur_strokes {
            stroke.age_secs += dt;
            stroke.strength *= decay;
        }
        self.fur_strokes.retain(|stroke| {
            stroke.age_secs < FUR_STROKE_LIFETIME_SECS && stroke.strength >= FUR_STROKE_MIN_STRENGTH
        });

        self.fur_stroke_cooldown_s = (self.fur_stroke_cooldown_s - dt).max(0.0);

        if input.sensory.petting && input.sensory.pet_zone != PetZone::None {
            if self.fur_stroke_cooldown_s <= 0.0 || input.brush_boost {
                let (dx, dy) = self.compute_stroke_direction(input);
                let speed_boost = (input.sensory.pointer_speed * 0.8).clamp(0.0, 1.0);
                let mut strength = (0.55 + 0.45 * speed_boost).clamp(0.45, 1.0);
                if input.brush_boost {
                    strength = strength.max(0.88);
                }
                self.push_fur_stroke(FurStroke {
                    zone: input.sensory.pet_zone.as_u8(),
                    dx,
                    dy,
                    strength,
                    age_secs: 0.0,
                });
                self.fur_stroke_cooldown_s = FUR_STROKE_COOLDOWN_SECS;
            }
        } else {
            self.fur_stroke_cooldown_s = 0.0;
            if input.brush_boost {
                let grain_dx = if input.facing_right { -0.92 } else { 0.92 };
                self.push_fur_stroke(FurStroke {
                    zone: PetZone::Back.as_u8(),
                    dx: grain_dx,
                    dy: 0.22,
                    strength: 0.88,
                    age_secs: 0.0,
                });
            }
        }

        if input.overstim_stage == 3 {
            if self.prev_overstim_stage == 3 {
                self.ripple_phase = (self.ripple_phase + dt * 1.4).rem_euclid(1.0);
                let wave = (self.ripple_phase * TAU).sin().abs();
                self.back_skin_ripple = (0.30 + 0.60 * wave * wave).clamp(0.0, 1.0);
            } else {
                self.ripple_phase = 0.20;
                self.back_skin_ripple = 0.85;
            }
        } else if input.overstim_stage == 4 && input.sensory.petting {
            self.ripple_phase = (self.ripple_phase + dt * 1.8).rem_euclid(1.0);
            self.back_skin_ripple =
                (0.20 + 0.28 * (self.ripple_phase * TAU).sin().abs()).clamp(0.0, 1.0);
        } else {
            self.back_skin_ripple *= (-8.0 * dt).exp();
            if self.back_skin_ripple < 0.005 {
                self.back_skin_ripple = 0.0;
            }
        }

        if input.brush_boost {
            self.coat_gloss = (self.coat_gloss + 0.22).min(1.0);
        } else if input.action == ActionClip::GroomFace || input.intention == IntentionKind::Groom {
            self.coat_gloss = (self.coat_gloss + 0.04 * dt).min(0.84);
        } else {
            let relax = 1.0 - (-dt * 0.005).exp();
            self.coat_gloss += (BASELINE_COAT_GLOSS - self.coat_gloss) * relax;
        }
    }

    fn compute_stroke_direction(&self, input: &BiomechInput) -> (f32, f32) {
        if self.prev_petting {
            let delta_horiz = input.sensory.pointer_x - self.prev_pointer_x;
            let delta_vert = input.sensory.pointer_y - self.prev_pointer_y;
            let mag = delta_horiz.hypot(delta_vert);
            if mag > 0.0005 {
                return (delta_horiz / mag, delta_vert / mag);
            }
        }
        let grain_dx = if input.facing_right { -0.88 } else { 0.88 };
        (grain_dx, 0.25)
    }

    fn push_fur_stroke(&mut self, stroke: FurStroke) {
        self.fur_strokes.push(stroke);
        if self.fur_strokes.len() > MAX_FUR_STROKES {
            let excess = self.fur_strokes.len() - MAX_FUR_STROKES;
            self.fur_strokes.drain(..excess);
        }
    }
}

struct TailTargets {
    elevation: f32,
    curl: f32,
    puff: f32,
    sway_hz: f32,
    sway_amp: f32,
}

fn compute_tail_targets(input: &BiomechInput) -> TailTargets {
    let sleeping_posture = matches!(
        input.posture,
        PostureState::CurledBall | PostureState::SideSprawl | PostureState::BellyUp
    );
    let happy_greeting = !is_asleep(input.sleep_stage)
        && !sleeping_posture
        && input.overstim_stage == 0
        && (matches!(
            input.intention,
            IntentionKind::SeekPlayer | IntentionKind::BegAtBowl
        ) || input.action == ActionClip::HeadBunt
            || (input.valence >= 0.45 && input.posture != PostureState::CrouchStalk));

    let elevation = if is_asleep(input.sleep_stage) || sleeping_posture {
        0.08
    } else if input.posture == PostureState::Loaf {
        0.14
    } else if input.intention == IntentionKind::Retreat {
        0.18
    } else if input.overstim_stage >= 4 {
        0.22
    } else if input.overstim_stage >= 2 {
        0.38
    } else if input.posture == PostureState::CrouchStalk
        || input.intention == IntentionKind::PlayStalk
    {
        0.24
    } else if happy_greeting {
        0.86
    } else if matches!(
        input.posture,
        PostureState::StretchBow | PostureState::ScratchUpright
    ) {
        0.78
    } else if input.intention == IntentionKind::Zoomies {
        0.55
    } else {
        (0.50 + 0.24 * input.valence.clamp(-0.5, 1.0)).clamp(0.15, 0.85)
    };

    let curl = if is_asleep(input.sleep_stage)
        || matches!(input.posture, PostureState::CurledBall | PostureState::Loaf)
    {
        0.88
    } else if matches!(
        input.posture,
        PostureState::SideSprawl | PostureState::BellyUp
    ) {
        0.56
    } else if input.overstim_stage >= 4 {
        0.12
    } else if input.posture == PostureState::CrouchStalk
        || input.intention == IntentionKind::PlayStalk
    {
        0.22
    } else if input.intention == IntentionKind::Zoomies {
        0.16
    } else if happy_greeting {
        0.65
    } else {
        0.36
    };

    let puff = if input.intention == IntentionKind::Retreat {
        0.76
    } else if input.overstim_stage >= 5 {
        0.55
    } else if input.overstim_stage == 4 {
        0.28
    } else if input.intention == IntentionKind::Zoomies {
        0.34
    } else if input.arousal > 0.72 && input.valence < -0.20 {
        0.48
    } else {
        0.02
    };

    let (sway_hz, sway_amp) = tail_sway_params(input, happy_greeting);

    TailTargets {
        elevation,
        curl,
        puff,
        sway_hz,
        sway_amp,
    }
}

fn tail_sway_params(input: &BiomechInput, happy_greeting: bool) -> (f32, f32) {
    if input.overstim_stage >= 5 {
        (2.8, 0.94)
    } else if input.overstim_stage == 4 {
        (2.4, 0.86)
    } else if input.overstim_stage == 3 {
        (1.6, 0.54)
    } else if input.overstim_stage == 2 {
        (1.1, 0.30)
    } else if is_asleep(input.sleep_stage) {
        (0.15, 0.03)
    } else if input.posture == PostureState::CrouchStalk
        || input.intention == IntentionKind::PlayStalk
    {
        (0.55, 0.46)
    } else if input.intention == IntentionKind::Zoomies || input.action == ActionClip::BatToy {
        (1.75, 0.62)
    } else if happy_greeting {
        (0.75, 0.22)
    } else {
        (0.40, 0.14)
    }
}

fn resting_eyelid_aperture(input: &BiomechInput, is_stalking: bool) -> f32 {
    if input.sleep_stage == SleepStage::Drowsy {
        return 0.44;
    }
    if input.action == ActionClip::GroomFace {
        return 0.36;
    }
    if is_stalking
        || matches!(
            input.intention,
            IntentionKind::Zoomies | IntentionKind::Retreat
        )
        || input.overstim_stage >= 2
    {
        return 0.96;
    }
    if input.sensory.petting && is_loved_zone(input.sensory.pet_zone) && input.overstim_stage == 0 {
        return 0.28;
    }
    if input.valence >= 0.45 && input.arousal <= 0.35 && input.overstim_stage == 0 {
        return 0.72;
    }
    0.88
}

fn sanitize_dt(dt_secs: f32) -> f32 {
    if dt_secs.is_finite() && dt_secs > 0.0 {
        dt_secs
    } else {
        0.0
    }
}

fn clamp_unit(val: f32) -> f32 {
    if val.is_finite() {
        val.clamp(0.0, 1.0)
    } else {
        0.0
    }
}

const fn is_asleep(stage: SleepStage) -> bool {
    matches!(stage, SleepStage::LightNrem | SleepStage::DeepRem)
}

const fn is_loved_zone(zone: PetZone) -> bool {
    matches!(zone, PetZone::Chin | PetZone::Cheek | PetZone::Forehead)
}

fn slow_blink_closure(progress: f32) -> f32 {
    if progress < 0.25 {
        let ramp = (progress / 0.25).clamp(0.0, 1.0);
        0.5 - 0.5 * (PI * ramp).cos()
    } else if progress <= 0.70 {
        1.0
    } else {
        let ramp = ((progress - 0.70) / 0.30).clamp(0.0, 1.0);
        0.5 + 0.5 * (PI * ramp).cos()
    }
}

fn ambient_gaze_target(input: &BiomechInput, head_x: f32, head_y: f32) -> (f32, f32) {
    let dir = if input.facing_right { 1.0 } else { -1.0 };
    match input.intention {
        IntentionKind::WindowWatch => (0.18, 0.28),
        IntentionKind::Eat => (0.30, 0.87),
        IntentionKind::Drink => (0.63, 0.86),
        IntentionKind::SeekPlayer | IntentionKind::BegAtBowl => (
            (head_x + dir * 0.14).clamp(0.0, 1.0),
            (head_y - 0.12).clamp(0.0, 1.0),
        ),
        IntentionKind::Groom => (
            (head_x + dir * 0.06).clamp(0.0, 1.0),
            (head_y + 0.14).clamp(0.0, 1.0),
        ),
        _ => ((head_x + dir * 0.18).clamp(0.0, 1.0), head_y),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn calm_awake_input(dt_secs: f32) -> BiomechInput {
        BiomechInput {
            dt_secs,
            cat_x: 0.48,
            cat_y: 0.70,
            facing_right: true,
            vx: 0.0,
            vy: 0.0,
            anchor: RoomAnchorId::SunbeamRug,
            posture: PostureState::Sit,
            sleep_stage: SleepStage::Awake,
            action: ActionClip::None,
            intention: IntentionKind::Patrol,
            overstim_stage: 0,
            ambient_lux: 0.50,
            arousal: 0.20,
            valence: 0.25,
            trust: 0.60,
            hunger: 0.20,
            sensory: SensoryInput::default(),
            slow_blink_trigger: false,
            brush_boost: false,
        }
    }

    #[test]
    fn critically_damped_spring_is_timestep_independent_across_60_30_15_fps() {
        let omega = 28.0_f32;
        let target = 1.0_f32;

        let mut s60 = DampedSpring::new(0.0);
        let mut s30 = DampedSpring::new(0.0);
        let mut s15 = DampedSpring::new(0.0);

        for _ in 0..60 {
            s60.step(target, omega, 1.0 / 60.0);
            assert!(s60.pos.is_finite() && s60.vel.is_finite());
            assert!(
                s60.pos <= target + 1e-5,
                "critically damped spring overshot at 60 FPS: {}",
                s60.pos
            );
        }
        for _ in 0..30 {
            s30.step(target, omega, 1.0 / 30.0);
            assert!(s30.pos.is_finite() && s30.vel.is_finite());
            assert!(
                s30.pos <= target + 1e-5,
                "critically damped spring overshot at 30 FPS: {}",
                s30.pos
            );
        }
        for _ in 0..15 {
            s15.step(target, omega, 1.0 / 15.0);
            assert!(s15.pos.is_finite() && s15.vel.is_finite());
            assert!(
                s15.pos <= target + 1e-5,
                "critically damped spring overshot at 15 FPS: {}",
                s15.pos
            );
        }

        assert!(
            (s60.pos - s15.pos).abs() < 1e-4,
            "60 FPS ({}) vs 15 FPS ({}) pos diverged",
            s60.pos,
            s15.pos
        );
        assert!(
            (s60.pos - s30.pos).abs() < 1e-4,
            "60 FPS ({}) vs 30 FPS ({}) pos diverged",
            s60.pos,
            s30.pos
        );
        assert!(
            (s60.vel - s15.vel).abs() < 1e-3,
            "60 FPS ({}) vs 15 FPS ({}) vel diverged",
            s60.vel,
            s15.vel
        );

        let mut mid60 = DampedSpring::new(0.0);
        let mut mid15 = DampedSpring::new(0.0);
        for _ in 0..4 {
            mid60.step(1.0, 12.0, 1.0 / 60.0);
        }
        mid15.step(1.0, 12.0, 1.0 / 15.0);
        assert!(
            (mid60.pos - mid15.pos).abs() < 1e-5,
            "transient 4x(1/60)={} vs 1x(1/15)={} mismatch",
            mid60.pos,
            mid15.pos
        );
        assert!(
            (mid60.vel - mid15.vel).abs() < 1e-4,
            "transient velocity mismatch: {} vs {}",
            mid60.vel,
            mid15.vel
        );

        let mut extreme = DampedSpring::new(0.0);
        extreme.step(1.0, 60.0, 2.0);
        assert!(extreme.pos.is_finite() && (extreme.pos - 1.0).abs() < 1e-5);
    }

    #[test]
    fn pupil_narrows_to_slit_in_bright_sun_and_widens_in_dark_or_play() {
        let mut rng = Rng64::new(101);
        let mut state = BiomechState::new();

        let mut sun_input = calm_awake_input(1.0 / 30.0);
        sun_input.ambient_lux = 0.95;
        sun_input.arousal = 0.15;
        let mut out = state.step(&sun_input, &mut rng);
        for _ in 0..90 {
            out = state.step(&sun_input, &mut rng);
        }
        assert!(
            (0.10..=0.18).contains(&out.cat.pupil_dilation),
            "bright sun pupil should narrow to 0.10..=0.18, got {}",
            out.cat.pupil_dilation
        );

        let mut night_input = calm_awake_input(1.0 / 30.0);
        night_input.ambient_lux = 0.08;
        night_input.arousal = 0.15;
        for _ in 0..90 {
            out = state.step(&night_input, &mut rng);
        }
        assert!(
            (0.85..=0.95).contains(&out.cat.pupil_dilation),
            "dim night pupil should widen to 0.85..=0.95, got {}",
            out.cat.pupil_dilation
        );

        for _ in 0..90 {
            out = state.step(&sun_input, &mut rng);
        }
        let mut play_in_sun = sun_input;
        play_in_sun.arousal = 0.88;
        play_in_sun.intention = IntentionKind::PlayStalk;
        play_in_sun.posture = PostureState::CrouchStalk;
        play_in_sun.sensory.toy_active = true;
        play_in_sun.sensory.toy_x = 0.75;
        play_in_sun.sensory.toy_y = 0.65;
        for _ in 0..90 {
            out = state.step(&play_in_sun, &mut rng);
        }
        assert!(
            (0.85..=0.95).contains(&out.cat.pupil_dilation),
            "play/stalk pupil should widen to 0.85..=0.95 even in bright sun, got {}",
            out.cat.pupil_dilation
        );
    }

    #[test]
    fn purr_rises_during_loved_petting_and_pauses_immediately_on_overstim() {
        let mut rng = Rng64::new(202);
        let mut state = BiomechState::new();

        let mut pet_input = calm_awake_input(1.0 / 30.0);
        pet_input.valence = 0.75;
        pet_input.trust = 0.75;
        pet_input.sensory.petting = true;
        pet_input.sensory.pet_zone = PetZone::Chin;
        pet_input.sensory.pointer_x = 0.50;
        pet_input.sensory.pointer_y = 0.66;

        let mut out = state.step(&pet_input, &mut rng);
        for _ in 0..90 {
            out = state.step(&pet_input, &mut rng);
        }
        assert!(
            out.purr_intensity > 0.75,
            "loved chin petting should swell purr, got {}",
            out.purr_intensity
        );

        let mut overstim_input = pet_input;
        overstim_input.overstim_stage = 1;
        out = state.step(&overstim_input, &mut rng);
        assert!(
            out.purr_intensity < 0.001,
            "purr must pause immediately at overstim_stage >= 1, got {}",
            out.purr_intensity
        );

        let mut hungry_seek = calm_awake_input(1.0 / 30.0);
        hungry_seek.hunger = 0.88;
        hungry_seek.intention = IntentionKind::SeekPlayer;
        hungry_seek.overstim_stage = 0;
        for _ in 0..90 {
            out = state.step(&hungry_seek, &mut rng);
        }
        assert!(
            out.solicitation_weight > 0.65,
            "hungry SeekPlayer should raise solicitation_weight, got {}",
            out.solicitation_weight
        );
        assert!(
            out.purr_intensity > 0.45,
            "hungry SeekPlayer should emit solicitation purr, got {}",
            out.purr_intensity
        );
    }

    #[test]
    fn slow_blink_reciprocity_and_rem_sleep_behavior_match_ethology() {
        let mut rng = Rng64::new(303);
        let mut state = BiomechState::new();

        let mut blink_input = calm_awake_input(1.0 / 30.0);
        blink_input.slow_blink_trigger = true;
        let first = state.step(&blink_input, &mut rng);
        assert_eq!(first.cat.blink_mode, BlinkMode::SlowBlink);

        blink_input.slow_blink_trigger = false;
        let mut min_lid = 1.0_f32;
        for _ in 0..24 {
            let step_out = state.step(&blink_input, &mut rng);
            min_lid = min_lid.min(step_out.cat.eyelid_open);
        }
        assert!(
            min_lid < 0.18,
            "slow blink should softly close eyelids mid-cycle, min_lid={min_lid}"
        );

        let mut after_blink = first;
        for _ in 0..35 {
            after_blink = state.step(&blink_input, &mut rng);
        }
        assert_eq!(after_blink.cat.blink_mode, BlinkMode::Normal);
        assert!(
            after_blink.cat.eyelid_open > 0.65,
            "eyelids should reopen after 1.6s slow blink, got {}",
            after_blink.cat.eyelid_open
        );

        let mut rem_input = calm_awake_input(1.0 / 30.0);
        rem_input.sleep_stage = SleepStage::DeepRem;
        rem_input.posture = PostureState::CurledBall;
        rem_input.intention = IntentionKind::Sleep;
        rem_input.arousal = 0.08;

        let mut saw_flutter = false;
        let mut max_twitch = 0.0_f32;
        let mut last_rem = after_blink;
        for _ in 0..300 {
            last_rem = state.step(&rem_input, &mut rng);
            if last_rem.cat.blink_mode == BlinkMode::RemFlutter {
                saw_flutter = true;
            }
            max_twitch = max_twitch.max(last_rem.cat.rem_twitch);
        }
        assert!(saw_flutter, "DeepRem should trigger RemFlutter bursts");
        assert!(
            max_twitch > 0.30,
            "DeepRem should trigger micro-twitches, max_twitch={max_twitch}"
        );
        assert!(
            (18.0..=22.5).contains(&last_rem.cat.breathing_bpm),
            "sleep breathing should settle in 18..22 BPM, got {}",
            last_rem.cat.breathing_bpm
        );
        assert!(
            last_rem.cat.eyelid_open < 0.20,
            "sleeping eyelids must remain closed/fluttering low, got {}",
            last_rem.cat.eyelid_open
        );
    }

    #[test]
    fn gaze_priority_ear_radar_tail_cascade_and_skin_ripple_respond_accurately() {
        let mut rng = Rng64::new(404);
        let mut state = BiomechState::new();

        let mut toy_and_pointer = calm_awake_input(1.0 / 30.0);
        toy_and_pointer.sensory.toy_active = true;
        toy_and_pointer.sensory.toy_x = 0.88;
        toy_and_pointer.sensory.toy_y = 0.55;
        toy_and_pointer.sensory.pointer_x = 0.12;
        toy_and_pointer.sensory.pointer_y = 0.70;
        let mut out = state.step(&toy_and_pointer, &mut rng);
        for _ in 0..30 {
            out = state.step(&toy_and_pointer, &mut rng);
        }
        assert!(
            (out.cat.gaze_x - 0.88).abs() < 0.05 && (out.cat.gaze_y - 0.55).abs() < 0.05,
            "active toy on right must take gaze priority over pointer on left, gaze=({}, {})",
            out.cat.gaze_x,
            out.cat.gaze_y
        );

        let mut pointer_only = toy_and_pointer;
        pointer_only.sensory.toy_active = false;
        pointer_only.sensory.pointer_x = 0.24;
        pointer_only.sensory.pointer_y = 0.68;
        for _ in 0..45 {
            out = state.step(&pointer_only, &mut rng);
        }
        assert!(
            (out.cat.gaze_x - 0.24).abs() < 0.06 && out.cat.gaze_x < pointer_only.cat_x,
            "nearby pointer on left should draw gaze when toy inactive, gaze_x={}",
            out.cat.gaze_x
        );

        let mut happy_greet = calm_awake_input(1.0 / 30.0);
        happy_greet.intention = IntentionKind::SeekPlayer;
        happy_greet.valence = 0.80;
        for _ in 0..90 {
            out = state.step(&happy_greet, &mut rng);
        }
        assert!(
            (0.80..=0.92).contains(&out.cat.tail_elevation),
            "greeting tail should stand upright near 0.85, got {}",
            out.cat.tail_elevation
        );
        assert!(
            (0.58..=0.72).contains(&out.cat.tail_curl),
            "greeting tail should form ?-hook near 0.65, got {}",
            out.cat.tail_curl
        );

        let mut stage3 = calm_awake_input(1.0 / 30.0);
        stage3.overstim_stage = 3;
        out = state.step(&stage3, &mut rng);
        assert!(
            out.cat.back_skin_ripple > 0.50,
            "overstim_stage == 3 must fire back_skin_ripple, got {}",
            out.cat.back_skin_ripple
        );
        for _ in 0..30 {
            out = state.step(&stage3, &mut rng);
        }
        assert!(
            out.cat.ear_flatten > 0.45,
            "overstim_stage >= 2 must rotate ears sideways, ear_flatten={}",
            out.cat.ear_flatten
        );

        let mut stage4 = calm_awake_input(1.0 / 30.0);
        stage4.overstim_stage = 4;
        let mut max_abs_sway = 0.0_f32;
        for _ in 0..45 {
            out = state.step(&stage4, &mut rng);
            max_abs_sway = max_abs_sway.max(out.cat.tail_sway.abs());
        }
        assert!(
            max_abs_sway > 0.70,
            "overstim_stage >= 4 must drive rapid high-amplitude tail slap, max={max_abs_sway}"
        );
    }

    #[test]
    fn fur_strokes_cap_at_sixteen_and_decay_cleanly_over_three_and_a_half_seconds() {
        let mut rng = Rng64::new(505);
        let mut state = BiomechState::new();

        let mut pet_input = calm_awake_input(1.0 / 15.0);
        pet_input.sensory.petting = true;
        pet_input.sensory.pet_zone = PetZone::Back;
        pet_input.sensory.pointer_speed = 0.65;

        let mut out = state.step(&pet_input, &mut rng);
        for step_idx in 0..60_u16 {
            let offset = f32::from(step_idx) * 0.004;
            pet_input.sensory.pointer_x = 0.42 + offset;
            pet_input.sensory.pointer_y = 0.68;
            out = state.step(&pet_input, &mut rng);
            assert!(
                out.cat.fur_strokes.len() <= MAX_FUR_STROKES,
                "fur_strokes exceeded MAX_FUR_STROKES: {}",
                out.cat.fur_strokes.len()
            );
        }
        assert_eq!(out.cat.fur_strokes.len(), MAX_FUR_STROKES);
        let newest = out
            .cat
            .fur_strokes
            .last()
            .expect("active petting must populate fur strokes");
        assert_eq!(newest.zone, PetZone::Back.as_u8());
        let initial_newest_strength = newest.strength;

        let mut idle_input = calm_awake_input(1.0 / 15.0);
        idle_input.brush_boost = false;
        for _ in 0..15 {
            out = state.step(&idle_input, &mut rng);
        }
        let after_one_sec = out
            .cat
            .fur_strokes
            .last()
            .expect("fur strokes should still linger at 1s");
        assert!(
            after_one_sec.strength < initial_newest_strength * 0.55,
            "fur stroke strength should decay smoothly: initial={initial_newest_strength}, after_1s={}",
            after_one_sec.strength
        );

        for _ in 0..45 {
            out = state.step(&idle_input, &mut rng);
        }
        assert!(
            out.cat.fur_strokes.is_empty(),
            "all fur strokes should decay away after >3.5s, remaining={}",
            out.cat.fur_strokes.len()
        );

        let gloss_before = out.cat.coat_gloss;
        let mut brush_input = calm_awake_input(1.0 / 30.0);
        brush_input.brush_boost = true;
        let brushed = state.step(&brush_input, &mut rng);
        assert!(
            brushed.cat.coat_gloss > gloss_before + 0.15,
            "brush_boost should lift coat_gloss: before={gloss_before}, after={}",
            brushed.cat.coat_gloss
        );
        assert!(
            !brushed.cat.fur_strokes.is_empty(),
            "brush_boost should emit a directional fur stroke"
        );
    }

    #[test]
    fn light_nrem_catnap_tracks_ears_while_shut_and_awake_blinks_and_breathes_in_band() {
        let mut rng = Rng64::new(606);
        let mut state = BiomechState::new();

        let mut nap_input = calm_awake_input(1.0 / 30.0);
        nap_input.sleep_stage = SleepStage::LightNrem;
        nap_input.posture = PostureState::Loaf;
        nap_input.intention = IntentionKind::Sleep;
        nap_input.arousal = 0.10;
        nap_input.sensory.pointer_x = 0.85;
        nap_input.sensory.pointer_y = 0.65;
        nap_input.sensory.pointer_speed = 0.40;

        let mut out = state.step(&nap_input, &mut rng);
        for _ in 0..90 {
            out = state.step(&nap_input, &mut rng);
            assert!(
                (0.0..1.0).contains(&out.breathing_phase),
                "breathing_phase must stay in [0, 1), got {}",
                out.breathing_phase
            );
            assert!(
                (out.breathing_phase - out.cat.breathing_phase).abs() < 1e-6,
                "output and snapshot breathing_phase must stay synchronized"
            );
        }
        assert!(
            (0.02..=0.07).contains(&out.cat.eyelid_open),
            "LightNrem eyelids should rest near 0.04, got {}",
            out.cat.eyelid_open
        );
        assert!(
            (18.0..=22.0).contains(&out.cat.breathing_bpm),
            "LightNrem breathing should stay in 18..22 BPM, got {}",
            out.cat.breathing_bpm
        );
        assert!(
            out.cat.ear_right_angle > 0.20 && out.cat.ear_right_angle > out.cat.ear_left_angle,
            "LightNrem right ear should swivel more toward right-side stimulus: L={}, R={}",
            out.cat.ear_left_angle,
            out.cat.ear_right_angle
        );

        let awake_input = calm_awake_input(1.0 / 30.0);
        let mut min_awake_lid = 1.0_f32;
        for _ in 0..330 {
            out = state.step(&awake_input, &mut rng);
            if out.cat.eyelid_open < min_awake_lid {
                min_awake_lid = out.cat.eyelid_open;
            }
        }
        assert!(
            (26.0..=32.0).contains(&out.cat.breathing_bpm),
            "calm awake breathing should settle in 26..32 BPM, got {}",
            out.cat.breathing_bpm
        );
        assert!(
            min_awake_lid < 0.35,
            "natural stochastic blink should fire within 11s awake, min_lid={min_awake_lid}"
        );
    }
}
