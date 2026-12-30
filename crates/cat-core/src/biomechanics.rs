use std::f32::consts::{PI, TAU};

use crate::types::{
    ActionClip, BlinkMode, CatVisualSnapshot, FurStroke, IntentionKind, MAX_FUR_STROKES, PetZone,
    PostureState, Rng64, RoomAnchorId, SensoryInput, SleepStage, VocalKind,
};

const MAX_SPRING_DT_SECS: f32 = 0.25;
const NATURAL_BLINK_DURATION_SECS: f32 = 0.20;
const SLOW_BLINK_DURATION_SECS: f32 = 1.60;
const REM_TWITCH_DURATION_SECS: f32 = 0.40;
const FUR_STROKE_MAX_AGE_SECS: f32 = 3.50;
const FUR_STROKE_DECAY_TAU_SECS: f32 = 1.25;
const FUR_STROKE_SAMPLE_INTERVAL_SECS: f32 = 0.06;
const SKIN_RIPPLE_DURATION_SECS: f32 = 0.55;
const EAR_FLICK_DURATION_SECS: f32 = 0.14;
const TAIL_FLICK_DURATION_SECS: f32 = 0.75;
const PUPIL_MIN: f32 = 0.18;
const PUPIL_MAX: f32 = 0.92;

/// Exact analytic critically damped second-order spring (`zeta = 1.0`).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DampedSpring {
    pub pos: f32,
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

    /// Advances the spring analytically toward `target` with angular stiffness `omega` over `dt`.
    pub fn step(&mut self, target: f32, omega: f32, dt: f32) {
        if !target.is_finite() || !omega.is_finite() || !dt.is_finite() || dt <= 0.0 || omega <= 0.0
        {
            return;
        }
        let clamped_dt = dt.min(MAX_SPRING_DT_SECS);
        let diff = self.pos - target;
        let decay = (-omega * clamped_dt).exp();
        let coeff = self.vel + omega * diff;
        let next_pos = target + (diff + coeff * clamped_dt) * decay;
        let next_vel = (self.vel - omega * coeff * clamped_dt) * decay;
        if next_pos.is_finite() && next_vel.is_finite() {
            self.pos = next_pos;
            self.vel = next_vel;
        } else {
            self.pos = target;
            self.vel = 0.0;
        }
    }

    /// Immediately resets position to `value` and zeroes velocity.
    pub fn snap(&mut self, value: f32) {
        if value.is_finite() {
            self.pos = value;
        }
        self.vel = 0.0;
    }
}

/// Per-tick world, brain, physiological, and sensory inputs consumed by [`BiomechState::step`].
// ALLOW-GATE: BiomechInput mirrors the four independent boolean flags passed from CatSimulation.
#[allow(clippy::struct_excessive_bools)]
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
    pub grooming_need: f32,
    pub social_need: f32,
    pub sleep_pressure: f32,
    pub target_x: f32,
    pub target_y: f32,
    pub look_target_x: f32,
    pub look_target_y: f32,
    pub telegraph_s: f32,
    pub move_speed: f32,
    pub action_phase: f32,
    pub vocal_event: VocalKind,
    pub sulk_timer_s: f32,
    pub welcome_home_active: bool,
    pub sensory: SensoryInput,
    pub slow_blink_trigger: bool,
    pub brush_boost: bool,
}

/// Per-tick visual snapshot and synchronized continuous audio parameters produced by [`BiomechState::step`].
#[derive(Debug, Clone, PartialEq)]
pub struct BiomechOutput {
    pub cat: CatVisualSnapshot,
    pub purr_intensity: f32,
    pub solicitation_weight: f32,
    pub breathing_phase: f32,
}

/// Persistent procedural biomechanics, 8-channel `MicroLifeScheduler`, and tactile fur memory.
#[derive(Debug, Clone, PartialEq)]
pub struct BiomechState {
    pupil_dilation: DampedSpring,
    eyelid_up_l: DampedSpring,
    eyelid_up_r: DampedSpring,
    eyelid_lo_l: DampedSpring,
    eyelid_lo_r: DampedSpring,
    gaze_x: DampedSpring,
    gaze_y: DampedSpring,
    eye_yaw: DampedSpring,
    eye_pitch: DampedSpring,
    head_yaw: DampedSpring,
    head_pitch: DampedSpring,
    head_roll: DampedSpring,
    ear_left_angle: DampedSpring,
    ear_right_angle: DampedSpring,
    ear_l_yaw: DampedSpring,
    ear_l_pitch: DampedSpring,
    ear_r_yaw: DampedSpring,
    ear_r_pitch: DampedSpring,
    ear_flatten: DampedSpring,
    whisker_spread: DampedSpring,
    tail_elevation: DampedSpring,
    tail_curl: DampedSpring,
    tail_hook: DampedSpring,
    tail_tuck: DampedSpring,
    tail_puff: DampedSpring,
    tail_sway: DampedSpring,
    breathing_bpm: DampedSpring,
    coat_gloss: DampedSpring,
    body_tension: DampedSpring,
    purr_intensity: DampedSpring,
    solicitation_weight: DampedSpring,
    jaw_open: DampedSpring,
    breathing_phase: f32,
    breath_period_mul: f32,
    sigh_timer_s: f32,
    sigh_active: bool,
    tail_sway_phase: f32,
    tail_flick_timer_s: f32,
    tail_flick_elapsed_s: f32,
    tail_flick_dir: f32,
    blink_mode: BlinkMode,
    blink_elapsed_s: f32,
    blink_duration_s: f32,
    next_blink_in_s: f32,
    fixation_hold_s: f32,
    fixation_yaw: f32,
    fixation_pitch: f32,
    fixation_roll: f32,
    head_delay_s: f32,
    queued_head_yaw: f32,
    queued_head_pitch: f32,
    queued_head_roll: f32,
    ambient_sound_timer_s: f32,
    orient_pulse: f32,
    orient_az: f32,
    ear_flick_timer_l: f32,
    ear_flick_timer_r: f32,
    ear_flick_elapsed_l: f32,
    ear_flick_elapsed_r: f32,
    rem_twitch_timer_s: f32,
    rem_twitch_elapsed_s: f32,
    rem_twitch_phase: f32,
    rem_bpm_jitter: f32,
    skin_ripple_elapsed_s: f32,
    skin_ripple_cooldown_s: f32,
    spontaneous_ripple_timer_s: f32,
    prev_overstim_stage: u8,
    vocal_jaw_timer_s: f32,
    vocal_jaw_peak: f32,
    groom_side_right: bool,
    fur_strokes: Vec<FurStroke>,
    fur_stroke_cooldown_s: f32,
    prev_pointer_x: f32,
    prev_pointer_y: f32,
    pointer_idle_s: f32,
    prev_petting: bool,
}

impl Default for BiomechState {
    fn default() -> Self {
        Self::new()
    }
}

impl BiomechState {
    /// Initializes calm awake biomechanics and the 8-channel `MicroLifeScheduler`.
    #[must_use]
    pub fn new() -> Self {
        Self {
            pupil_dilation: DampedSpring::new(0.45),
            eyelid_up_l: DampedSpring::new(0.88),
            eyelid_up_r: DampedSpring::new(0.88),
            eyelid_lo_l: DampedSpring::new(0.0),
            eyelid_lo_r: DampedSpring::new(0.0),
            gaze_x: DampedSpring::new(0.50),
            gaze_y: DampedSpring::new(0.60),
            eye_yaw: DampedSpring::new(0.0),
            eye_pitch: DampedSpring::new(0.0),
            head_yaw: DampedSpring::new(0.0),
            head_pitch: DampedSpring::new(0.0),
            head_roll: DampedSpring::new(0.0),
            ear_left_angle: DampedSpring::new(0.0),
            ear_right_angle: DampedSpring::new(0.0),
            ear_l_yaw: DampedSpring::new(0.18),
            ear_l_pitch: DampedSpring::new(0.05),
            ear_r_yaw: DampedSpring::new(0.18),
            ear_r_pitch: DampedSpring::new(0.05),
            ear_flatten: DampedSpring::new(0.0),
            whisker_spread: DampedSpring::new(0.12),
            tail_elevation: DampedSpring::new(0.52),
            tail_curl: DampedSpring::new(0.35),
            tail_hook: DampedSpring::new(0.30),
            tail_tuck: DampedSpring::new(0.0),
            tail_puff: DampedSpring::new(0.02),
            tail_sway: DampedSpring::new(0.0),
            breathing_bpm: DampedSpring::new(28.0),
            coat_gloss: DampedSpring::new(0.72),
            body_tension: DampedSpring::new(0.28),
            purr_intensity: DampedSpring::new(0.0),
            solicitation_weight: DampedSpring::new(0.0),
            jaw_open: DampedSpring::new(0.0),
            breathing_phase: 0.0,
            breath_period_mul: 1.0,
            sigh_timer_s: 52.0,
            sigh_active: false,
            tail_sway_phase: 0.0,
            tail_flick_timer_s: 4.2,
            tail_flick_elapsed_s: -1.0,
            tail_flick_dir: 1.0,
            blink_mode: BlinkMode::Normal,
            blink_elapsed_s: -1.0,
            blink_duration_s: NATURAL_BLINK_DURATION_SECS,
            next_blink_in_s: 4.5,
            fixation_hold_s: 2.4,
            fixation_yaw: 0.0,
            fixation_pitch: 0.0,
            fixation_roll: 0.0,
            head_delay_s: 0.0,
            queued_head_yaw: 0.0,
            queued_head_pitch: 0.0,
            queued_head_roll: 0.0,
            ambient_sound_timer_s: 16.0,
            orient_pulse: 0.0,
            orient_az: 0.0,
            ear_flick_timer_l: 7.5,
            ear_flick_timer_r: 10.5,
            ear_flick_elapsed_l: -1.0,
            ear_flick_elapsed_r: -1.0,
            rem_twitch_timer_s: 2.5,
            rem_twitch_elapsed_s: -1.0,
            rem_twitch_phase: 0.0,
            rem_bpm_jitter: 0.0,
            skin_ripple_elapsed_s: -1.0,
            skin_ripple_cooldown_s: 0.0,
            spontaneous_ripple_timer_s: 48.0,
            prev_overstim_stage: 0,
            vocal_jaw_timer_s: 0.0,
            vocal_jaw_peak: 0.0,
            groom_side_right: true,
            fur_strokes: Vec::with_capacity(MAX_FUR_STROKES),
            fur_stroke_cooldown_s: 0.0,
            prev_pointer_x: 0.0,
            prev_pointer_y: 0.0,
            pointer_idle_s: 10.0,
            prev_petting: false,
        }
    }

    /// Steps all procedural springs, 8-channel `MicroLifeScheduler`, and tactile fur strokes.
    #[must_use]
    pub fn step(&mut self, input: &BiomechInput, rng: &mut Rng64) -> BiomechOutput {
        let dt = sanitize_dt(input.dt_secs);
        let pointer_delta = (input.sensory.pointer_x - self.prev_pointer_x).abs()
            + (input.sensory.pointer_y - self.prev_pointer_y).abs();
        let pointer_moved =
            pointer_delta > 1.0e-4 || input.sensory.pointer_speed > 0.01 || input.sensory.petting;
        if pointer_moved || input.sensory.pointer_valid {
            if pointer_moved {
                self.pointer_idle_s = 0.0;
            } else {
                self.pointer_idle_s += dt;
            }
        } else {
            self.pointer_idle_s = (self.pointer_idle_s + dt).min(30.0);
        }

        let rem_twitch = self.step_rem_twitch(dt, input, rng);
        let breath_expand = self.step_breathing(dt, input, rng);
        self.step_acoustic_orient(dt, input, rng);
        self.step_gaze_and_head(dt, input, rng);
        self.step_pupil(dt, input);
        self.step_eyelids(dt, input, rem_twitch, rng);
        self.step_ears(dt, input, rem_twitch, rng);
        self.step_whiskers(dt, input, rem_twitch);
        let tail_tip_flick = self.step_tail(dt, input, rem_twitch, rng);
        let back_skin_ripple = self.step_skin_ripple(dt, input, rng);
        self.step_jaw(dt, input);
        self.step_body_tension(dt, input);
        self.step_purr(dt, input);
        self.step_coat_and_fur_strokes(dt, input);

        self.prev_overstim_stage = input.overstim_stage;
        self.prev_pointer_x = input.sensory.pointer_x;
        self.prev_pointer_y = input.sensory.pointer_y;
        self.prev_petting = input.sensory.petting;

        let cat = self.build_cat_snapshot(
            input,
            rem_twitch,
            breath_expand,
            tail_tip_flick,
            back_skin_ripple,
        );

        BiomechOutput {
            cat,
            purr_intensity: clamp_unit(self.purr_intensity.pos),
            solicitation_weight: clamp_unit(self.solicitation_weight.pos),
            breathing_phase: self.breathing_phase,
        }
    }

    fn build_cat_snapshot(
        &self,
        input: &BiomechInput,
        rem_twitch: f32,
        breath_expand: f32,
        tail_tip_flick: f32,
        back_skin_ripple: f32,
    ) -> CatVisualSnapshot {
        let eyelid_up_l = clamp_unit(self.eyelid_up_l.pos);
        let eyelid_up_r = clamp_unit(self.eyelid_up_r.pos);
        let eyelid_open = clamp_unit(f32::midpoint(eyelid_up_l, eyelid_up_r));

        CatVisualSnapshot {
            x: clamp_unit(input.cat_x),
            y: clamp_unit(input.cat_y),
            facing_right: input.facing_right,
            vx: if input.vx.is_finite() { input.vx } else { 0.0 },
            vy: if input.vy.is_finite() { input.vy } else { 0.0 },
            anchor: input.anchor,
            posture: input.posture,
            sleep_stage: input.sleep_stage,
            action: input.action,
            intention: input.intention,
            pupil_dilation: self.pupil_dilation.pos.clamp(PUPIL_MIN, PUPIL_MAX),
            eyelid_open,
            blink_mode: self.blink_mode,
            gaze_x: clamp_unit(self.gaze_x.pos),
            gaze_y: clamp_unit(self.gaze_y.pos),
            ear_left_angle: self.ear_left_angle.pos.clamp(-1.0, 1.0),
            ear_right_angle: self.ear_right_angle.pos.clamp(-1.0, 1.0),
            ear_flatten: clamp_unit(self.ear_flatten.pos),
            whisker_spread: self.whisker_spread.pos.clamp(-1.0, 1.0),
            tail_elevation: clamp_unit(self.tail_elevation.pos),
            tail_sway: self.tail_sway.pos.clamp(-1.0, 1.0),
            tail_curl: clamp_unit(self.tail_curl.pos),
            tail_puff: clamp_unit(self.tail_puff.pos),
            breathing_phase: self.breathing_phase,
            breathing_bpm: self.breathing_bpm.pos.clamp(16.0, 48.0),
            rem_twitch,
            back_skin_ripple,
            coat_gloss: clamp_unit(self.coat_gloss.pos),
            body_tension: clamp_unit(self.body_tension.pos),
            overstim_stage: input.overstim_stage.min(6),
            fur_strokes: self.fur_strokes.clone(),
            eye_yaw: self.eye_yaw.pos.clamp(-0.42, 0.42),
            eye_pitch: self.eye_pitch.pos.clamp(-0.35, 0.30),
            head_yaw: self.head_yaw.pos.clamp(-1.35, 1.35),
            head_pitch: self.head_pitch.pos.clamp(-0.55, 0.48),
            head_roll: self.head_roll.pos.clamp(-0.32, 0.32),
            ear_l_yaw: self.ear_l_yaw.pos.clamp(-0.25, 1.0),
            ear_l_pitch: self.ear_l_pitch.pos.clamp(-1.0, 1.0),
            ear_r_yaw: self.ear_r_yaw.pos.clamp(-0.25, 1.0),
            ear_r_pitch: self.ear_r_pitch.pos.clamp(-1.0, 1.0),
            eyelid_up_l,
            eyelid_up_r,
            eyelid_lo_l: clamp_unit(self.eyelid_lo_l.pos),
            eyelid_lo_r: clamp_unit(self.eyelid_lo_r.pos),
            tail_hook: clamp_unit(self.tail_hook.pos),
            tail_tip_flick: tail_tip_flick.clamp(-1.0, 1.0),
            tail_tuck: clamp_unit(self.tail_tuck.pos),
            breath_expand: clamp_unit(breath_expand),
            jaw_open: clamp_unit(self.jaw_open.pos),
            skin_ripple: back_skin_ripple,
            target_x: clamp_unit(input.target_x),
            target_y: clamp_unit(input.target_y),
            look_target_x: clamp_unit(input.look_target_x),
            look_target_y: clamp_unit(input.look_target_y),
            telegraph_s: if input.telegraph_s.is_finite() {
                input.telegraph_s.max(0.0)
            } else {
                0.0
            },
            move_speed: if input.move_speed.is_finite() {
                input.move_speed.max(0.0)
            } else {
                0.0
            },
            action_phase: clamp_unit(input.action_phase),
            sulk_timer_s: if input.sulk_timer_s.is_finite() {
                input.sulk_timer_s.max(0.0)
            } else {
                0.0
            },
            welcome_home_active: input.welcome_home_active,
        }
    }

    fn step_rem_twitch(&mut self, dt: f32, input: &BiomechInput, rng: &mut Rng64) -> f32 {
        if input.sleep_stage != SleepStage::DeepRem {
            self.rem_twitch_elapsed_s = -1.0;
            self.rem_twitch_timer_s = self.rem_twitch_timer_s.min(2.5);
            return 0.0;
        }

        if self.rem_twitch_elapsed_s >= 0.0 {
            self.rem_twitch_elapsed_s += dt;
            self.rem_twitch_phase += dt * 11.0;
            if self.rem_twitch_elapsed_s >= REM_TWITCH_DURATION_SECS {
                self.rem_twitch_elapsed_s = -1.0;
                self.rem_twitch_timer_s = 1.6 + rng.next_f32() * 3.4;
                return 0.0;
            }
            let progress = self.rem_twitch_elapsed_s / REM_TWITCH_DURATION_SECS;
            let envelope = (PI * progress).sin().max(0.0);
            let burst = 0.65 + 0.35 * (self.rem_twitch_phase * TAU * 0.45).sin().abs();
            return (envelope * burst).clamp(0.0, 1.0);
        }

        self.rem_twitch_timer_s -= dt;
        if self.rem_twitch_timer_s <= 0.0 {
            self.rem_twitch_elapsed_s = 0.0;
            self.rem_twitch_phase = rng.next_f32() * TAU;
            return 0.35;
        }
        0.0
    }

    fn step_breathing(&mut self, dt: f32, input: &BiomechInput, rng: &mut Rng64) -> f32 {
        let arousal = clamp_unit(input.arousal);
        let speed = input.vx.hypot(input.vy);
        let alert_override = is_alert_override(input);

        if input.sleep_stage == SleepStage::DeepRem {
            self.rem_bpm_jitter = (self.rem_bpm_jitter * (-dt * 1.4).exp()
                + (rng.next_f32() - 0.5) * 1.6 * dt)
                .clamp(-1.0, 1.0);
        } else {
            self.rem_bpm_jitter *= (-dt * 2.0).exp();
        }

        let target_bpm = if alert_override {
            (32.0 + 10.0 * arousal + (speed * 18.0).min(8.0)).clamp(28.0, 46.0)
        } else {
            match input.sleep_stage {
                SleepStage::LightNrem => 18.5 + 2.5 * arousal,
                SleepStage::DeepRem => {
                    (19.5 + 2.2 * arousal + 1.1 * self.rem_bpm_jitter).clamp(18.0, 22.4)
                }
                SleepStage::Drowsy => 23.0 + 3.0 * arousal,
                SleepStage::Awake => {
                    let play_lift = if matches!(
                        input.intention,
                        IntentionKind::PlayStalk | IntentionKind::Zoomies
                    ) {
                        8.0
                    } else {
                        0.0
                    };
                    (26.5 + 5.5 * arousal + play_lift + (speed * 16.0).min(7.0)).clamp(25.0, 45.0)
                }
            }
        };

        self.breathing_bpm.step(target_bpm, 2.6, dt);

        self.sigh_timer_s -= dt;
        let cycle_rate = (self.breathing_bpm.pos / 60.0) / self.breath_period_mul.clamp(0.84, 1.24);
        let prev_phase = self.breathing_phase;
        self.breathing_phase = (self.breathing_phase + dt * cycle_rate).rem_euclid(1.0);
        if self.breathing_phase < prev_phase {
            if self.sigh_timer_s <= 0.0 && !alert_override {
                self.sigh_active = true;
                self.breath_period_mul = 1.22;
                self.sigh_timer_s = 45.0 + rng.next_f32() * 45.0;
            } else {
                self.sigh_active = false;
                let jitter = (rng.next_f32() - rng.next_f32()) * 0.14;
                self.breath_period_mul = (1.0 + jitter).clamp(0.88, 1.16);
            }
        }

        let u = self.breathing_phase;
        let shape = if u < 0.34 {
            0.5 - 0.5 * (PI * (u / 0.34)).cos()
        } else if u < 0.78 {
            (-3.4 * ((u - 0.34) / 0.44)).exp()
        } else {
            0.02 * (1.0 - (u - 0.78) / 0.22)
        };
        let depth_scale = if self.sigh_active { 1.32 } else { 1.0 };
        (shape * depth_scale).clamp(0.0, 1.0)
    }

    fn step_acoustic_orient(&mut self, dt: f32, input: &BiomechInput, rng: &mut Rng64) {
        self.orient_pulse = (self.orient_pulse * (-dt / 1.9).exp()).clamp(0.0, 1.0);
        if is_asleep(input.sleep_stage) {
            return;
        }
        if input.action == ActionClip::CuriosityFreeze && self.orient_pulse < 0.25 {
            self.orient_pulse = 0.42;
            self.orient_az = ((input.look_target_x - input.cat_x) * 2.2).clamp(-1.0, 1.0);
            return;
        }
        self.ambient_sound_timer_s -= dt;
        if self.ambient_sound_timer_s <= 0.0 && input.overstim_stage == 0 {
            self.ambient_sound_timer_s = 14.0 + rng.next_f32() * 20.0;
            self.orient_az = (rng.next_f32() * 2.0 - 1.0).clamp(-1.0, 1.0);
            self.orient_pulse = 0.32;
        }
    }

    fn step_pupil(&mut self, dt: f32, input: &BiomechInput) {
        let lux = clamp_unit(input.ambient_lux);
        let arousal = clamp_unit(input.arousal);
        let is_play = matches!(
            input.intention,
            IntentionKind::PlayStalk | IntentionKind::Zoomies
        ) || input.posture == PostureState::CrouchStalk
            || input.action == ActionClip::BatToy;

        let light_target = (0.91 - 0.78 * lux.powf(1.22)).clamp(0.172, 0.90);
        let arousal_boost = (arousal - 0.25).max(0.0) * 0.72;
        let orient_boost = self.orient_pulse * 0.22;
        let overstim_boost = f32::from(input.overstim_stage) * 0.09;

        let raw_target = if is_play {
            (0.86 + 0.06 * arousal).clamp(0.86, PUPIL_MAX)
        } else {
            (light_target + arousal_boost + orient_boost + overstim_boost).clamp(0.172, PUPIL_MAX)
        };
        let target = if is_asleep(input.sleep_stage) && !is_alert_override(input) {
            (raw_target * 0.72).clamp(PUPIL_MIN, 0.55)
        } else {
            raw_target
        };

        let omega = if self.orient_pulse > 0.15 && target > self.pupil_dilation.pos {
            12.0
        } else if target < self.pupil_dilation.pos {
            9.0
        } else {
            3.2
        };
        self.pupil_dilation.step(target, omega, dt);
    }

    fn step_eyelids(&mut self, dt: f32, input: &BiomechInput, rem_twitch: f32, rng: &mut Rng64) {
        let alert_override = is_alert_override(input);
        let is_stalking = input.posture == PostureState::CrouchStalk
            || input.intention == IntentionKind::PlayStalk;

        if is_asleep(input.sleep_stage) && !alert_override {
            self.step_sleeping_eyelids(dt, input.sleep_stage, rem_twitch);
            return;
        }

        if input.slow_blink_trigger && input.overstim_stage < 2 && !is_stalking {
            self.blink_mode = BlinkMode::SlowBlink;
            self.blink_elapsed_s = 0.0;
            self.blink_duration_s = SLOW_BLINK_DURATION_SECS;
        }

        let lid_pitch_mult = (1.0 + self.eye_pitch.pos * 0.85).clamp(0.65, 1.08);
        let resting_open =
            (resting_eyelid_aperture(input, is_stalking) * lid_pitch_mult).clamp(0.18, 0.98);
        let mut lower_target: f32 = if input.sensory.petting
            && is_loved_zone(input.sensory.pet_zone)
            && input.overstim_stage == 0
        {
            0.28
        } else {
            0.04
        };

        self.advance_blink_timer(dt, input, is_stalking, alert_override, rng);

        let (target_l, target_r, omega) = if self.blink_elapsed_s >= 0.0 {
            let p_l = (self.blink_elapsed_s / self.blink_duration_s).clamp(0.0, 1.0);
            let p_r =
                ((self.blink_elapsed_s - 0.015).max(0.0) / self.blink_duration_s).clamp(0.0, 1.0);
            match self.blink_mode {
                BlinkMode::SlowBlink => {
                    let c_l = slow_blink_closure(p_l);
                    let c_r = slow_blink_closure(p_r);
                    lower_target = lower_target.max(0.32 * c_l);
                    (
                        (resting_open * (1.0 - 0.96 * c_l)).max(0.02),
                        (resting_open * (1.0 - 0.96 * c_r)).max(0.02),
                        16.0,
                    )
                }
                BlinkMode::Normal | BlinkMode::RemFlutter => {
                    let c_l = (PI * p_l).sin().max(0.0);
                    let c_r = (PI * p_r).sin().max(0.0);
                    lower_target = lower_target.max(0.14 * c_l);
                    (
                        (resting_open * (1.0 - 0.95 * c_l)).max(0.02),
                        (resting_open * (1.0 - 0.95 * c_r)).max(0.02),
                        42.0,
                    )
                }
            }
        } else {
            (resting_open, resting_open, 12.0)
        };

        self.eyelid_up_l.step(target_l, omega, dt);
        self.eyelid_up_r.step(target_r, omega * 0.96, dt);
        self.eyelid_lo_l.step(lower_target, 14.0, dt);
        self.eyelid_lo_r.step(lower_target, 13.5, dt);
    }

    fn step_sleeping_eyelids(&mut self, dt: f32, sleep_stage: SleepStage, rem_twitch: f32) {
        self.blink_elapsed_s = -1.0;
        if sleep_stage == SleepStage::DeepRem && rem_twitch > 0.20 {
            self.blink_mode = BlinkMode::RemFlutter;
            let flutter = 0.04 + 0.10 * rem_twitch;
            self.eyelid_up_l.step(flutter, 22.0, dt);
            self.eyelid_up_r.step((flutter * 0.94).max(0.02), 20.0, dt);
            self.eyelid_lo_l.step(0.18, 12.0, dt);
            self.eyelid_lo_r.step(0.18, 12.0, dt);
        } else {
            self.blink_mode = BlinkMode::Normal;
            self.eyelid_up_l.step(0.04, 14.0, dt);
            self.eyelid_up_r.step(0.04, 14.0, dt);
            self.eyelid_lo_l.step(0.20, 10.0, dt);
            self.eyelid_lo_r.step(0.20, 10.0, dt);
        }
    }

    fn advance_blink_timer(
        &mut self,
        dt: f32,
        input: &BiomechInput,
        is_stalking: bool,
        alert_override: bool,
        rng: &mut Rng64,
    ) {
        if self.blink_elapsed_s >= 0.0 {
            self.blink_elapsed_s += dt;
            if self.blink_elapsed_s >= self.blink_duration_s {
                self.blink_elapsed_s = -1.0;
                self.blink_mode = BlinkMode::Normal;
                self.next_blink_in_s = 4.0 + rng.next_f32() * 4.5;
            }
            return;
        }
        self.blink_mode = BlinkMode::Normal;
        let rate = if is_stalking || alert_override {
            0.25
        } else {
            1.0
        };
        self.next_blink_in_s -= dt * rate;
        if self.next_blink_in_s <= 0.0 {
            let want_slow = input.valence >= 0.55
                && input.trust >= 0.60
                && input.overstim_stage == 0
                && !is_stalking
                && rng.next_f32() < 0.20;
            if want_slow {
                self.blink_mode = BlinkMode::SlowBlink;
                self.blink_duration_s = SLOW_BLINK_DURATION_SECS;
            } else {
                self.blink_mode = BlinkMode::Normal;
                self.blink_duration_s = NATURAL_BLINK_DURATION_SECS;
            }
            self.blink_elapsed_s = 0.0;
        }
    }

    fn step_gaze_and_head(&mut self, dt: f32, input: &BiomechInput, rng: &mut Rng64) {
        let head_x = clamp_unit(input.cat_x);
        let head_y = (clamp_unit(input.cat_y) - 0.06).clamp(0.0, 1.0);
        if is_asleep(input.sleep_stage) && !is_alert_override(input) {
            let dir = if input.facing_right { 1.0 } else { -1.0 };
            self.gaze_x
                .step((head_x + dir * 0.12).clamp(0.0, 1.0), 4.0, dt);
            self.gaze_y.step((head_y + 0.04).clamp(0.0, 1.0), 4.0, dt);
            self.eye_yaw.step(0.0, 6.0, dt);
            self.eye_pitch.step(-0.08, 6.0, dt);
            self.head_yaw.step(0.0, 4.0, dt);
            self.head_pitch.step(-0.18, 4.0, dt);
            self.head_roll.step(0.0, 4.0, dt);
            return;
        }

        let goal = self.resolve_gaze_head_goal(dt, input, head_x, head_y, rng);
        let gaze_omega = if input.sensory.toy_active { 26.0 } else { 15.0 };
        self.gaze_x.step(goal.gaze_x, gaze_omega, dt);
        self.gaze_y.step(goal.gaze_y, gaze_omega, dt);

        let target_head_yaw = (goal.yaw * 0.72).clamp(-1.20, 1.20);
        let target_head_pitch = (goal.pitch * 0.72).clamp(-0.48, 0.42);
        let target_head_roll = goal.roll.clamp(-0.28, 0.28);

        if (target_head_yaw - self.queued_head_yaw).abs() > 0.18 && self.head_delay_s <= 0.0 {
            self.queued_head_yaw = target_head_yaw;
            self.queued_head_pitch = target_head_pitch;
            self.queued_head_roll = target_head_roll;
            self.head_delay_s = 0.070;
        }

        let slow_blink_dip =
            if self.blink_mode == BlinkMode::SlowBlink && self.blink_elapsed_s >= 0.0 {
                let p = (self.blink_elapsed_s / self.blink_duration_s).clamp(0.0, 1.0);
                -0.07 * slow_blink_closure(p)
            } else {
                0.0
            };

        if self.head_delay_s > 0.0 {
            self.head_delay_s = (self.head_delay_s - dt).max(0.0);
        } else {
            self.head_yaw.step(target_head_yaw, goal.head_omega, dt);
            self.head_pitch
                .step(target_head_pitch + slow_blink_dip, goal.head_omega, dt);
            self.head_roll.step(target_head_roll, 9.0, dt);
        }

        let residual_eye_yaw = (goal.yaw - self.head_yaw.pos).clamp(-0.38, 0.38);
        let residual_eye_pitch = (goal.pitch - self.head_pitch.pos).clamp(-0.30, 0.26);
        self.eye_yaw.step(residual_eye_yaw, goal.eye_omega, dt);
        self.eye_pitch.step(residual_eye_pitch, goal.eye_omega, dt);
    }

    fn resolve_gaze_head_goal(
        &mut self,
        dt: f32,
        input: &BiomechInput,
        head_x: f32,
        head_y: f32,
        rng: &mut Rng64,
    ) -> GazeHeadGoal {
        let ptr_x = clamp_unit(input.sensory.pointer_x);
        let ptr_y = clamp_unit(input.sensory.pointer_y);
        let ptr_dist = (ptr_x - head_x).hypot(ptr_y - head_y);
        let ptr_active = input.sensory.petting
            || ((input.sensory.pointer_valid
                || input.sensory.pointer_speed > 0.01
                || ptr_x > 0.001
                || ptr_y > 0.001)
                && self.pointer_idle_s < 3.5
                && ptr_dist < 0.48);
        let sulking_avert = input.sulk_timer_s > 0.0 && input.overstim_stage < 4;

        if input.telegraph_s > 0.0 || input.action == ActionClip::OrientLook {
            let lx = clamp_unit(input.look_target_x);
            let ly = clamp_unit(input.look_target_y);
            let (yaw, pitch) = room_delta_to_angles(lx - head_x, ly - head_y, input.facing_right);
            return GazeHeadGoal::new(lx, ly, yaw, pitch, 0.0, 48.0, 18.0);
        }
        if input.sensory.toy_active {
            let tx = clamp_unit(input.sensory.toy_x);
            let ty = clamp_unit(input.sensory.toy_y);
            let (yaw, pitch) = room_delta_to_angles(tx - head_x, ty - head_y, input.facing_right);
            return GazeHeadGoal::new(tx, ty, yaw, pitch, 0.08 * yaw.signum(), 52.0, 20.0);
        }
        if let Some([px, py, pz]) = input.sensory.pointer_3d {
            let yaw = px.atan2(pz.abs().max(0.25)).clamp(-1.15, 1.15);
            let pitch = ((py - 0.24) / px.hypot(pz).max(0.25))
                .atan()
                .clamp(-0.45, 0.40);
            let roll = if self.orient_pulse > 0.15 {
                0.16 * yaw.signum()
            } else {
                0.0
            };
            return GazeHeadGoal::new(
                (0.5 + px * 0.35).clamp(0.0, 1.0),
                (0.65 - (py - 0.25) * 0.45).clamp(0.0, 1.0),
                yaw,
                pitch,
                roll,
                44.0,
                15.0,
            );
        }
        if ptr_active && !sulking_avert {
            let (yaw, pitch) =
                room_delta_to_angles(ptr_x - head_x, ptr_y - head_y, input.facing_right);
            let roll = if input.sensory.petting && input.sensory.pet_zone == PetZone::Cheek {
                0.18 * if ptr_x >= head_x { 1.0 } else { -1.0 }
            } else {
                0.0
            };
            let pitch_adj = if input.sensory.petting && input.sensory.pet_zone == PetZone::Chin {
                (pitch + 0.24).clamp(-0.45, 0.45)
            } else {
                pitch
            };
            return GazeHeadGoal::new(ptr_x, ptr_y, yaw, pitch_adj, roll, 38.0, 15.0);
        }
        if input.action == ActionClip::CuriosityFreeze {
            let lx = clamp_unit(input.look_target_x);
            let ly = clamp_unit(input.look_target_y);
            let (yaw, pitch) = room_delta_to_angles(lx - head_x, ly - head_y, input.facing_right);
            let roll = 0.20 * if yaw >= 0.0 { 1.0 } else { -1.0 };
            return GazeHeadGoal::new(lx, ly, yaw, pitch, roll, 48.0, 19.0);
        }
        self.step_punctuated_fixation(dt, input, head_x, head_y, sulking_avert, rng)
    }

    fn step_punctuated_fixation(
        &mut self,
        dt: f32,
        input: &BiomechInput,
        head_x: f32,
        head_y: f32,
        sulking_avert: bool,
        rng: &mut Rng64,
    ) -> GazeHeadGoal {
        self.fixation_hold_s -= dt;
        let (amb_x, amb_y) = ambient_gaze_target(input, head_x, head_y);
        if self.fixation_hold_s <= 0.0 {
            self.fixation_hold_s = 1.4 + 4.1 * rng.next_f32().powf(1.4);
            let dir = if input.facing_right { 1.0 } else { -1.0 };
            let (base_yaw, base_pitch) =
                room_delta_to_angles(amb_x - head_x, amb_y - head_y, input.facing_right);
            let jitter_yaw = if sulking_avert {
                -dir * (0.45 + 0.35 * rng.next_f32())
            } else {
                (rng.next_f32() * 2.0 - 1.0) * 0.46
            };
            let jitter_pitch = (rng.next_f32() * 2.0 - 1.0) * 0.22;
            let new_yaw = (base_yaw + jitter_yaw).clamp(-0.95, 0.95);
            let new_pitch = (base_pitch + jitter_pitch).clamp(-0.38, 0.30);
            let new_roll = if (new_yaw - self.fixation_yaw).abs() > 0.32 && rng.next_f32() < 0.35 {
                0.15 * new_yaw.signum()
            } else {
                0.0
            };
            self.fixation_yaw = new_yaw;
            self.fixation_pitch = new_pitch;
            self.fixation_roll = new_roll;
            self.queued_head_yaw = new_yaw * 0.72;
            self.queued_head_pitch = new_pitch * 0.70;
            self.queued_head_roll = new_roll;
            self.head_delay_s = 0.075;
        }
        GazeHeadGoal::new(
            (amb_x + 0.14 * self.fixation_yaw).clamp(0.0, 1.0),
            (amb_y - 0.12 * self.fixation_pitch).clamp(0.0, 1.0),
            self.fixation_yaw,
            self.fixation_pitch,
            self.fixation_roll,
            46.0,
            17.5,
        )
    }

    fn step_ears(&mut self, dt: f32, input: &BiomechInput, rem_twitch: f32, rng: &mut Rng64) {
        let flatten_target = ear_flatten_target(input);
        let flat_omega = if flatten_target > self.ear_flatten.pos {
            24.0
        } else {
            5.0
        };
        self.ear_flatten.step(flatten_target, flat_omega, dt);

        if input.action == ActionClip::GroomFace
            && self.prev_overstim_stage == input.overstim_stage
            && rng.next_f32() < dt * 0.25
        {
            self.groom_side_right = !self.groom_side_right;
        }

        let (mut left_target, mut right_target) = self.ear_radar_angles(input);
        let (flick_l, flick_r) = self.step_unilateral_ear_flicks(dt, input, rng);

        if input.sleep_stage == SleepStage::DeepRem && rem_twitch > 0.0 {
            let flutter = 0.32 * rem_twitch * (self.rem_twitch_phase * 1.9).sin();
            left_target += flutter;
            right_target -= flutter * 0.85;
        }

        let base_pitch = ear_base_pitch(input, flatten_target);
        let mut l_yaw_t =
            (0.14 + flatten_target * 0.78 + left_target.abs() * 0.60 + flick_l * 0.35)
                .clamp(0.0, 1.0);
        let mut r_yaw_t =
            (0.14 + flatten_target * 0.78 + right_target.abs() * 0.60 + flick_r * 0.35)
                .clamp(0.0, 1.0);
        let mut l_pitch_t = (base_pitch - flick_l * 0.55).clamp(-1.0, 1.0);
        let mut r_pitch_t = (base_pitch - flick_r * 0.55).clamp(-1.0, 1.0);

        if input.action == ActionClip::GroomFace {
            if self.groom_side_right {
                r_yaw_t = 0.75;
                r_pitch_t = -0.78;
            } else {
                l_yaw_t = 0.75;
                l_pitch_t = -0.78;
            }
        }

        let l_omega = if l_yaw_t > self.ear_l_yaw.pos || l_pitch_t > self.ear_l_pitch.pos {
            26.0
        } else {
            4.5
        };
        let r_omega = if r_yaw_t > self.ear_r_yaw.pos || r_pitch_t > self.ear_r_pitch.pos {
            26.0
        } else {
            4.5
        };
        self.ear_l_yaw.step(l_yaw_t, l_omega, dt);
        self.ear_l_pitch.step(l_pitch_t, l_omega, dt);
        self.ear_r_yaw.step(r_yaw_t, r_omega, dt);
        self.ear_r_pitch.step(r_pitch_t, r_omega, dt);
        self.ear_left_angle
            .step(left_target.clamp(-1.0, 1.0), l_omega, dt);
        self.ear_right_angle
            .step(right_target.clamp(-1.0, 1.0), r_omega, dt);
    }

    fn ear_radar_angles(&self, input: &BiomechInput) -> (f32, f32) {
        let stim_x = if input.telegraph_s > 0.0 || input.action == ActionClip::OrientLook {
            Some(clamp_unit(input.look_target_x))
        } else if input.sensory.toy_active {
            Some(clamp_unit(input.sensory.toy_x))
        } else if input.sensory.pointer_speed > 0.04
            || input.sensory.petting
            || (input.sensory.pointer_valid && self.pointer_idle_s < 2.2)
        {
            Some(clamp_unit(input.sensory.pointer_x))
        } else {
            None
        };

        let radar_gain = if input.sleep_stage == SleepStage::DeepRem && !is_alert_override(input) {
            0.0
        } else if input.sleep_stage == SleepStage::LightNrem {
            0.78
        } else {
            1.0
        };

        if let Some(sx) = stim_x {
            let rel = ((sx - clamp_unit(input.cat_x)) * 2.4).clamp(-1.0, 1.0);
            if rel >= 0.0 {
                (rel * 0.25 * radar_gain, rel * 0.95 * radar_gain)
            } else {
                (rel * 0.95 * radar_gain, rel * 0.25 * radar_gain)
            }
        } else if self.orient_pulse > 0.12 {
            let rel = self.orient_az;
            if rel >= 0.0 {
                (rel * 0.20, rel * 0.85)
            } else {
                (rel * 0.85, rel * 0.20)
            }
        } else {
            (0.0, 0.0)
        }
    }

    fn step_unilateral_ear_flicks(
        &mut self,
        dt: f32,
        input: &BiomechInput,
        rng: &mut Rng64,
    ) -> (f32, f32) {
        if is_asleep(input.sleep_stage) {
            return (0.0, 0.0);
        }
        let mut flick_l = 0.0_f32;
        let mut flick_r = 0.0_f32;
        self.ear_flick_timer_l -= dt;
        self.ear_flick_timer_r -= dt;

        if self.ear_flick_elapsed_l >= 0.0 {
            self.ear_flick_elapsed_l += dt;
            if self.ear_flick_elapsed_l >= EAR_FLICK_DURATION_SECS {
                self.ear_flick_elapsed_l = -1.0;
                self.ear_flick_timer_l = 6.0 + rng.next_f32() * 11.0;
            } else {
                flick_l = (PI * self.ear_flick_elapsed_l / EAR_FLICK_DURATION_SECS)
                    .sin()
                    .max(0.0);
            }
        } else if self.ear_flick_timer_l <= 0.0
            || (input.sensory.petting && input.sensory.pet_zone == PetZone::Ears)
        {
            self.ear_flick_elapsed_l = 0.0;
        }

        if self.ear_flick_elapsed_r >= 0.0 {
            self.ear_flick_elapsed_r += dt;
            if self.ear_flick_elapsed_r >= EAR_FLICK_DURATION_SECS {
                self.ear_flick_elapsed_r = -1.0;
                self.ear_flick_timer_r = 6.0 + rng.next_f32() * 11.0;
            } else {
                flick_r = (PI * self.ear_flick_elapsed_r / EAR_FLICK_DURATION_SECS)
                    .sin()
                    .max(0.0);
            }
        } else if self.ear_flick_timer_r <= 0.0 {
            self.ear_flick_elapsed_r = 0.0;
        }
        (flick_l, flick_r)
    }

    fn step_whiskers(&mut self, dt: f32, input: &BiomechInput, rem_twitch: f32) {
        let mut target = if input.overstim_stage >= 4 || input.intention == IntentionKind::Retreat {
            -0.82
        } else if input.overstim_stage >= 2 {
            -0.42
        } else if matches!(
            input.action,
            ActionClip::Sniff | ActionClip::BatToy | ActionClip::CuriosityFreeze
        ) || input.posture == PostureState::CrouchStalk
            || input.intention == IntentionKind::PlayStalk
        {
            0.84
        } else if is_asleep(input.sleep_stage) {
            -0.18
        } else if input.sensory.toy_active || input.telegraph_s > 0.0 {
            0.62
        } else {
            0.12 + 0.18 * clamp_unit(input.arousal)
        };

        if input.sleep_stage == SleepStage::DeepRem && rem_twitch > 0.0 {
            target += 0.28 * rem_twitch * (self.rem_twitch_phase * 2.3).cos();
        }
        self.whisker_spread.step(target.clamp(-1.0, 1.0), 16.0, dt);
    }

    fn step_tail(
        &mut self,
        dt: f32,
        input: &BiomechInput,
        rem_twitch: f32,
        rng: &mut Rng64,
    ) -> f32 {
        let targets = compute_tail_targets(input);
        self.tail_elevation.step(targets.elevation, 7.5, dt);
        self.tail_curl.step(targets.curl, 7.5, dt);
        self.tail_hook.step(targets.hook, 7.5, dt);
        self.tail_tuck.step(targets.tuck, 9.0, dt);
        self.tail_puff.step(targets.puff, 10.0, dt);

        self.tail_sway_phase = (self.tail_sway_phase + dt * targets.sway_hz).rem_euclid(1.0);
        let raw_wave = if input.overstim_stage >= 3 {
            (TAU * self.tail_sway_phase).sin().mul_add(1.85, 0.0).tanh()
        } else {
            (TAU * self.tail_sway_phase).sin()
        };
        let mut sway_target = (raw_wave * targets.sway_amp).clamp(-1.0, 1.0);
        if input.sleep_stage == SleepStage::DeepRem && rem_twitch > 0.0 {
            sway_target = (sway_target + 0.18 * rem_twitch * (self.rem_twitch_phase * 1.6).sin())
                .clamp(-1.0, 1.0);
        }

        let sway_omega = if input.overstim_stage >= 4 {
            38.0
        } else {
            11.0
        };
        self.tail_sway.step(sway_target, sway_omega, dt);

        let mut tip_flick = 0.0_f32;
        if input.overstim_stage >= 2 {
            tip_flick = sway_target;
        } else if self.tail_flick_elapsed_s >= 0.0 {
            self.tail_flick_elapsed_s += dt;
            if self.tail_flick_elapsed_s >= TAIL_FLICK_DURATION_SECS {
                self.tail_flick_elapsed_s = -1.0;
                self.tail_flick_timer_s = if is_asleep(input.sleep_stage) {
                    12.0 + rng.next_f32() * 18.0
                } else {
                    3.5 + rng.next_f32() * 5.5
                };
            } else {
                let u = self.tail_flick_elapsed_s / TAIL_FLICK_DURATION_SECS;
                let wave = if u < 0.22 {
                    (PI * 0.5 * (u / 0.22)).sin()
                } else {
                    (-3.6 * (u - 0.22)).exp() * (PI * 2.2 * (u - 0.22)).cos()
                };
                tip_flick = (self.tail_flick_dir * 0.72 * wave).clamp(-1.0, 1.0);
            }
        } else {
            self.tail_flick_timer_s -= dt;
            if self.tail_flick_timer_s <= 0.0 {
                self.tail_flick_elapsed_s = 0.0;
                self.tail_flick_dir = if rng.next_f32() < 0.5 { 1.0 } else { -1.0 };
            }
        }

        if input.sleep_stage == SleepStage::DeepRem && rem_twitch > 0.2 {
            tip_flick = (tip_flick + 0.45 * rem_twitch * (self.rem_twitch_phase * 2.1).sin())
                .clamp(-1.0, 1.0);
        }

        tip_flick
    }

    fn step_skin_ripple(&mut self, dt: f32, input: &BiomechInput, rng: &mut Rng64) -> f32 {
        self.skin_ripple_cooldown_s = (self.skin_ripple_cooldown_s - dt).max(0.0);

        let against_fur_back = input.sensory.petting
            && matches!(input.sensory.pet_zone, PetZone::Back | PetZone::TailBase)
            && input.sensory.pet_dir_dot < -0.25;

        let entered_stage3 = input.overstim_stage == 3 && self.prev_overstim_stage != 3;
        let sustained_stage3 = input.overstim_stage == 3 && self.skin_ripple_cooldown_s <= 0.0;
        let stage2_pulse = input.overstim_stage == 2 && self.skin_ripple_cooldown_s <= 0.0;

        self.spontaneous_ripple_timer_s -= dt;
        let spontaneous_hit = self.spontaneous_ripple_timer_s <= 0.0
            && input.overstim_stage == 0
            && !is_asleep(input.sleep_stage);
        if spontaneous_hit {
            self.spontaneous_ripple_timer_s = 36.0 + rng.next_f32() * 44.0;
        }

        if entered_stage3 || sustained_stage3 || against_fur_back {
            self.skin_ripple_elapsed_s = 0.0;
            self.skin_ripple_cooldown_s = 0.90;
            return 0.95;
        }
        if stage2_pulse || spontaneous_hit {
            self.skin_ripple_elapsed_s = 0.0;
            self.skin_ripple_cooldown_s = 1.60;
            return if stage2_pulse { 0.58 } else { 0.42 };
        }

        if self.skin_ripple_elapsed_s >= 0.0 {
            self.skin_ripple_elapsed_s += dt;
            if self.skin_ripple_elapsed_s >= SKIN_RIPPLE_DURATION_SECS {
                self.skin_ripple_elapsed_s = -1.0;
                return 0.0;
            }
            let progress = self.skin_ripple_elapsed_s / SKIN_RIPPLE_DURATION_SECS;
            return ((PI * progress).sin().max(0.0) * (1.0 - 0.35 * progress)).clamp(0.0, 1.0);
        }

        0.0
    }

    fn step_jaw(&mut self, dt: f32, input: &BiomechInput) {
        if input.vocal_event != VocalKind::None {
            let (dur, peak) = match input.vocal_event {
                VocalKind::None => (0.0, 0.0),
                VocalKind::TrillGreet => (0.34, 0.08),
                VocalKind::MeowSoft => (0.38, 0.46),
                VocalKind::MeowDemand => (0.62, 0.78),
                VocalKind::BirdChatter => (0.55, 0.50),
                VocalKind::YawnSqueak => (1.45, 0.95),
                VocalKind::HissSoft => (0.48, 0.86),
            };
            self.vocal_jaw_timer_s = dur;
            self.vocal_jaw_peak = peak;
        }

        let target = if self.vocal_jaw_timer_s > 0.0 {
            self.vocal_jaw_timer_s = (self.vocal_jaw_timer_s - dt).max(0.0);
            self.vocal_jaw_peak
        } else {
            match input.action {
                ActionClip::ChewDry | ActionClip::LickWet | ActionClip::LapWater => {
                    0.26 + 0.12 * (TAU * self.breathing_phase * 4.0).sin().abs()
                }
                ActionClip::GroomFace => 0.24,
                ActionClip::StretchWake => {
                    0.35 * (PI * clamp_unit(input.action_phase)).sin().max(0.0)
                }
                _ => {
                    if input.sleep_stage == SleepStage::DeepRem {
                        0.10
                    } else {
                        0.0
                    }
                }
            }
        };
        self.jaw_open.step(target.clamp(0.0, 1.0), 22.0, dt);
    }

    fn step_body_tension(&mut self, dt: f32, input: &BiomechInput) {
        let arousal = clamp_unit(input.arousal);
        let speed = input.vx.hypot(input.vy);
        let alert_override = is_alert_override(input);

        let target = if input.overstim_stage >= 4 || input.intention == IntentionKind::Retreat {
            (0.74 + 0.05 * f32::from(input.overstim_stage)).clamp(0.74, 0.98)
        } else if input.posture == PostureState::CrouchStalk
            || input.intention == IntentionKind::PlayStalk
        {
            0.84
        } else if input.intention == IntentionKind::Zoomies {
            0.78
        } else if input.overstim_stage >= 2 {
            0.54 + 0.10 * f32::from(input.overstim_stage - 2)
        } else if is_asleep(input.sleep_stage) && !alert_override {
            match input.posture {
                PostureState::BellyUp | PostureState::SideSprawl => 0.06,
                _ => 0.12,
            }
        } else if input.sleep_stage == SleepStage::Drowsy {
            0.26
        } else if input.posture == PostureState::Loaf {
            0.22
        } else {
            (0.28 + 0.34 * arousal + (speed * 0.85).min(0.25)).clamp(0.15, 0.85)
        };
        self.body_tension.step(target, 9.0, dt);
    }

    fn step_purr(&mut self, dt: f32, input: &BiomechInput) {
        if input.overstim_stage >= 1 {
            self.purr_intensity.snap(0.0);
            self.solicitation_weight.snap(0.0);
            return;
        }

        let is_hunting = input.posture == PostureState::CrouchStalk
            || matches!(
                input.intention,
                IntentionKind::PlayStalk | IntentionKind::Zoomies | IntentionKind::Retreat
            );
        if is_hunting {
            self.purr_intensity.step(0.0, 12.0, dt);
            self.solicitation_weight.step(0.0, 10.0, dt);
            return;
        }

        let valence = input.valence.clamp(-1.0, 1.0);
        let trust = clamp_unit(input.trust);
        let hunger = clamp_unit(input.hunger);
        let social_need = clamp_unit(input.social_need);
        let loved_pet = input.sensory.petting && is_loved_zone(input.sensory.pet_zone);
        let soliciting = matches!(
            input.intention,
            IntentionKind::SeekPlayer | IntentionKind::BegAtBowl
        ) && (hunger >= 0.40 || social_need >= 0.50);

        let mut purr_target = 0.0_f32;
        if loved_pet {
            purr_target = purr_target.max((0.68 + 0.28 * valence.max(0.0)).clamp(0.60, 0.98));
        } else if input.sensory.petting
            && matches!(
                input.sensory.pet_zone,
                PetZone::Back | PetZone::TailBase | PetZone::NeckChest
            )
            && input.sensory.pet_dir_dot >= -0.25
        {
            purr_target = purr_target.max((0.46 + 0.24 * valence.max(0.0)).clamp(0.35, 0.78));
        }
        if input.action == ActionClip::Knead || input.action == ActionClip::HeadBunt {
            purr_target = purr_target.max(0.76);
        }
        if input.welcome_home_active && trust >= 0.30 {
            purr_target = purr_target.max(0.68);
        }
        if input.brush_boost {
            purr_target = purr_target.max(0.84);
        }
        if soliciting {
            let solic_strength = ((hunger - 0.35).max(social_need - 0.45) / 0.55).clamp(0.0, 1.0);
            purr_target = purr_target.max(0.38 + 0.44 * solic_strength);
        }
        if valence >= 0.50 && trust >= 0.55 && !is_asleep(input.sleep_stage) {
            purr_target = purr_target.max((0.28 + 0.35 * (valence - 0.50) * 2.0).clamp(0.20, 0.65));
        }
        if is_asleep(input.sleep_stage)
            && input.sleep_stage == SleepStage::LightNrem
            && valence >= 0.60
        {
            purr_target = purr_target.max(0.24);
        }

        let solicitation_target = if soliciting {
            let hunger_term = ((hunger - 0.35) / 0.55).clamp(0.0, 1.0);
            let social_term = ((social_need - 0.45) / 0.50).clamp(0.0, 1.0) * 0.65;
            hunger_term.max(social_term).clamp(0.0, 1.0)
        } else if hunger >= 0.70 && loved_pet {
            0.35
        } else {
            0.0
        };

        let purr_omega = if purr_target > self.purr_intensity.pos {
            3.2
        } else {
            4.5
        };
        self.purr_intensity.step(purr_target, purr_omega, dt);
        self.solicitation_weight.step(solicitation_target, 3.6, dt);
    }

    fn step_coat_and_fur_strokes(&mut self, dt: f32, input: &BiomechInput) {
        self.fur_stroke_cooldown_s = (self.fur_stroke_cooldown_s - dt).max(0.0);

        let decay_factor = (-dt / FUR_STROKE_DECAY_TAU_SECS).exp();
        for stroke in &mut self.fur_strokes {
            stroke.age_secs += dt;
            stroke.strength = (stroke.strength * decay_factor).clamp(0.0, 1.0);
        }
        self.fur_strokes
            .retain(|s| s.age_secs <= FUR_STROKE_MAX_AGE_SECS && s.strength > 0.02);

        if input.sensory.petting && input.sensory.pet_zone != PetZone::None {
            if self.fur_stroke_cooldown_s <= 0.0 || !self.prev_petting {
                let (dx, dy) = self.compute_stroke_direction(input);
                let speed_boost = (input.sensory.pointer_speed * 0.35).clamp(0.0, 0.30);
                let strength = (0.68 + speed_boost).clamp(0.40, 1.0);
                self.push_fur_stroke(FurStroke {
                    zone: input.sensory.pet_zone.as_u8(),
                    dx,
                    dy,
                    strength,
                    age_secs: 0.0,
                });
                self.fur_stroke_cooldown_s = FUR_STROKE_SAMPLE_INTERVAL_SECS;
            }
        } else if input.brush_boost {
            let grain_dx = if input.facing_right { -0.92 } else { 0.92 };
            self.push_fur_stroke(FurStroke {
                zone: PetZone::Back.as_u8(),
                dx: grain_dx,
                dy: 0.18,
                strength: 0.95,
                age_secs: 0.0,
            });
            self.fur_stroke_cooldown_s = FUR_STROKE_SAMPLE_INTERVAL_SECS;
        }

        let grooming_need = clamp_unit(input.grooming_need);
        let gloss_baseline = (0.84 - 0.56 * grooming_need).clamp(0.24, 0.88);
        if input.brush_boost {
            let lifted = (self.coat_gloss.pos + 0.28).clamp(0.75, 1.0);
            self.coat_gloss.snap(lifted);
        } else if input.action == ActionClip::GroomFace {
            self.coat_gloss.step(0.86, 1.8, dt);
        } else if input.sensory.petting
            && input.overstim_stage == 0
            && input.sensory.pet_dir_dot >= 0.0
        {
            self.coat_gloss
                .step((gloss_baseline + 0.16).min(0.94), 1.4, dt);
        } else {
            self.coat_gloss.step(gloss_baseline, 0.45, dt);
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
    hook: f32,
    tuck: f32,
    puff: f32,
    sway_hz: f32,
    sway_amp: f32,
}

struct GazeHeadGoal {
    gaze_x: f32,
    gaze_y: f32,
    yaw: f32,
    pitch: f32,
    roll: f32,
    eye_omega: f32,
    head_omega: f32,
}

impl GazeHeadGoal {
    const fn new(
        gaze_x: f32,
        gaze_y: f32,
        yaw: f32,
        pitch: f32,
        roll: f32,
        eye_omega: f32,
        head_omega: f32,
    ) -> Self {
        Self {
            gaze_x,
            gaze_y,
            yaw,
            pitch,
            roll,
            eye_omega,
            head_omega,
        }
    }
}

fn ear_flatten_target(input: &BiomechInput) -> f32 {
    let mut flatten = match input.overstim_stage {
        0 => {
            if input.intention == IntentionKind::Retreat {
                0.85
            } else if input.sulk_timer_s > 0.0 {
                0.26
            } else if input.valence < -0.25 {
                ((-input.valence - 0.25) * 0.70).clamp(0.0, 0.50)
            } else {
                0.0
            }
        }
        1 => 0.14,
        2 => 0.38,
        3 => 0.60,
        4 => 0.80,
        5 => 0.90,
        _ => 0.96,
    };
    if input.action == ActionClip::GentlePawPush {
        flatten = flatten.max(0.82);
    }
    flatten
}

fn ear_base_pitch(input: &BiomechInput, flatten_target: f32) -> f32 {
    let alert_v = input.intention == IntentionKind::PlayStalk
        || input.action == ActionClip::CuriosityFreeze
        || input.telegraph_s > 0.0;
    if flatten_target > 0.12 {
        -flatten_target * 0.85
    } else if alert_v {
        0.65
    } else if input.sensory.petting
        && is_loved_zone(input.sensory.pet_zone)
        && input.overstim_stage == 0
    {
        -0.12
    } else {
        0.06
    }
}

fn tail_elevation_target(
    input: &BiomechInput,
    sleeping_posture: bool,
    happy_greeting: bool,
) -> f32 {
    if is_asleep(input.sleep_stage) || sleeping_posture {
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
    } else if input.sensory.petting && input.sensory.pet_zone == PetZone::TailBase {
        0.95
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
    }
}

fn tail_curl_target(input: &BiomechInput, happy_greeting: bool) -> f32 {
    if is_asleep(input.sleep_stage)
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
    }
}

fn compute_tail_targets(input: &BiomechInput) -> TailTargets {
    let sleeping_posture = matches!(
        input.posture,
        PostureState::CurledBall | PostureState::SideSprawl | PostureState::BellyUp
    );
    let happy_greeting = !is_asleep(input.sleep_stage)
        && !sleeping_posture
        && input.overstim_stage == 0
        && (input.welcome_home_active
            || matches!(
                input.intention,
                IntentionKind::SeekPlayer | IntentionKind::BegAtBowl
            )
            || input.action == ActionClip::HeadBunt
            || (input.valence >= 0.45 && input.posture != PostureState::CrouchStalk));

    let elevation = tail_elevation_target(input, sleeping_posture, happy_greeting);
    let curl = tail_curl_target(input, happy_greeting);

    let hook = if happy_greeting {
        if input.welcome_home_active {
            0.88
        } else {
            0.72
        }
    } else if input.sensory.petting
        && is_loved_zone(input.sensory.pet_zone)
        && input.overstim_stage == 0
    {
        0.64
    } else if input.overstim_stage >= 2 || input.intention == IntentionKind::Retreat {
        0.0
    } else {
        0.20
    };

    let tuck = if input.intention == IntentionKind::Retreat {
        0.86
    } else if input.overstim_stage >= 5 {
        0.52
    } else if input.sulk_timer_s > 0.0 {
        0.35
    } else {
        0.0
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
        hook,
        tuck,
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
        (0.12, 0.02)
    } else if input.posture == PostureState::CrouchStalk
        || input.intention == IntentionKind::PlayStalk
    {
        (0.55, 0.46)
    } else if input.intention == IntentionKind::Zoomies || input.action == ActionClip::BatToy {
        (1.75, 0.62)
    } else if happy_greeting {
        (0.65, 0.16)
    } else {
        (0.25, 0.04)
    }
}

fn resting_eyelid_aperture(input: &BiomechInput, is_stalking: bool) -> f32 {
    if is_stalking
        || matches!(
            input.intention,
            IntentionKind::Zoomies | IntentionKind::Retreat
        )
        || input.overstim_stage >= 2
        || input.action == ActionClip::CuriosityFreeze
    {
        return 0.96;
    }
    if input.sleep_stage == SleepStage::Drowsy {
        return 0.44;
    }
    if input.action == ActionClip::GroomFace {
        return 0.36;
    }
    if input.sensory.petting && is_loved_zone(input.sensory.pet_zone) && input.overstim_stage == 0 {
        return 0.28;
    }
    let drowsy_ramp = ((clamp_unit(input.sleep_pressure) - 0.50) * 0.45).clamp(0.0, 0.24);
    if input.valence >= 0.45 && input.arousal <= 0.35 && input.overstim_stage == 0 {
        return (0.72 - drowsy_ramp).clamp(0.45, 0.78);
    }
    (0.88 - drowsy_ramp).clamp(0.54, 0.92)
}

fn is_alert_override(input: &BiomechInput) -> bool {
    input.overstim_stage >= 2
        || matches!(
            input.intention,
            IntentionKind::Retreat | IntentionKind::PlayStalk | IntentionKind::Zoomies
        )
        || input.posture == PostureState::CrouchStalk
        || input.action == ActionClip::GentlePawPush
}

fn room_delta_to_angles(dx: f32, dy: f32, facing_right: bool) -> (f32, f32) {
    let forward = if facing_right { 1.0 } else { -1.0 };
    let lateral = dx * forward;
    let yaw = (lateral * 2.2).clamp(-1.15, 1.15);
    let pitch = (-dy * 1.4).clamp(-0.42, 0.36);
    (yaw, pitch)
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
    matches!(
        zone,
        PetZone::Chin | PetZone::Cheek | PetZone::Forehead | PetZone::NeckChest
    )
}

fn slow_blink_closure(progress: f32) -> f32 {
    if progress < 0.22 {
        let ramp = (progress / 0.22).clamp(0.0, 1.0);
        0.5 - 0.5 * (PI * ramp).cos()
    } else if progress <= 0.46 {
        1.0
    } else {
        let ramp = ((progress - 0.46) / 0.54).clamp(0.0, 1.0);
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
            grooming_need: 0.20,
            social_need: 0.25,
            sleep_pressure: 0.30,
            target_x: 0.48,
            target_y: 0.70,
            look_target_x: 0.48,
            look_target_y: 0.70,
            telegraph_s: 0.0,
            move_speed: 0.0,
            action_phase: 0.0,
            vocal_event: VocalKind::None,
            sulk_timer_s: 0.0,
            welcome_home_active: false,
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
        let mut max_lower = 0.0_f32;
        for _ in 0..24 {
            let step_out = state.step(&blink_input, &mut rng);
            min_lid = min_lid.min(step_out.cat.eyelid_open);
            max_lower = max_lower.max(step_out.cat.eyelid_lo_l);
        }
        assert!(
            min_lid < 0.18,
            "slow blink should softly close eyelids mid-cycle, min_lid={min_lid}"
        );
        assert!(
            max_lower >= 0.24,
            "slow blink should lift lower eyelid smile squint, max_lower={max_lower}"
        );

        let mut after_blink = first;
        for _ in 0..42 {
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

        let mut dirty_input = calm_awake_input(1.0 / 15.0);
        dirty_input.grooming_need = 0.90;
        for _ in 0..45 {
            out = state.step(&dirty_input, &mut rng);
        }
        let gloss_before = out.cat.coat_gloss;
        let mut brush_input = dirty_input;
        brush_input.dt_secs = 1.0 / 30.0;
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

    #[test]
    fn microlife_fixation_stillness_drowsy_retreat_override_and_tail_flick_hold() {
        let mut rng = Rng64::new(808);
        let mut state = BiomechState::new();
        let input = calm_awake_input(1.0 / 30.0);

        let mut still_frames = 0_u32;
        let mut prev_yaw = 0.0_f32;
        let mut saw_tip_flick = false;
        let mut saw_breath_expand = false;
        for idx in 0_u32..900 {
            let out = state.step(&input, &mut rng);
            let dyaw_per_sec = (out.cat.head_yaw - prev_yaw).abs() * 30.0;
            if idx > 5 && dyaw_per_sec < 0.06 {
                still_frames += 1;
            }
            prev_yaw = out.cat.head_yaw;
            if out.cat.tail_tip_flick.abs() > 0.20 {
                saw_tip_flick = true;
            }
            if out.cat.breath_expand > 0.70 {
                saw_breath_expand = true;
            }
        }
        let still_ratio = f64::from(still_frames) / 894.0;
        assert!(
            still_ratio >= 0.70,
            "punctuated fixations must stay >= 70% dead still, got {still_ratio:.2}"
        );
        assert!(
            saw_tip_flick,
            "calm idle must emit intermittent distal tail_tip_flick"
        );
        assert!(
            saw_breath_expand,
            "organic respiration must emit breath_expand peaks"
        );

        let mut retreat_drowsy = calm_awake_input(1.0 / 30.0);
        retreat_drowsy.sleep_stage = SleepStage::Drowsy;
        retreat_drowsy.intention = IntentionKind::Retreat;
        retreat_drowsy.overstim_stage = 6;
        let mut out = state.step(&retreat_drowsy, &mut rng);
        for _ in 0..30 {
            out = state.step(&retreat_drowsy, &mut rng);
        }
        assert!(
            out.cat.eyelid_open > 0.85,
            "Retreat must override Drowsy eyelids, got {}",
            out.cat.eyelid_open
        );
        assert!(
            out.cat.body_tension > 0.70,
            "Retreat must override Drowsy body_tension, got {}",
            out.cat.body_tension
        );
        assert!(
            out.cat.tail_tuck > 0.60,
            "Retreat must tuck tail, got {}",
            out.cat.tail_tuck
        );
    }
}
