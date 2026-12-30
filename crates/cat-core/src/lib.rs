#![forbid(unsafe_code)]

//! Core biological simulation engine for a virtual cat companion.
//!
//! `cat-core` is deterministic, pure Rust with zero external crate dependencies. It couples
//! breed morphology and temperament ([`genome`]), homeostatic drives and Borbély sleep cycles
//! ([`physiology`]), an IAUS utility-AI + ritual HFSM mind ([`brain`]), critically damped
//! procedural biomechanics and 8-channel micro-life ([`biomechanics`]), circadian room solar
//! geometry ([`room`]), and `CAT0` binary save / JSON snapshot serialization ([`save`]).

pub mod biomechanics;
pub mod brain;
pub mod genome;
pub mod physiology;
pub mod room;
pub mod save;
pub mod types;

use std::fmt::Write as _;
use std::mem;

use crate::biomechanics::{BiomechInput, BiomechOutput, BiomechState};
use crate::brain::{BrainInput, BrainOutput, BrainState};
use crate::physiology::{PhysioStepCtx, PhysiologyState};
use crate::room::{RoomState, SolarState};
use crate::save::{SaveError, SavePayload, decode_cat0, encode_cat0, safe_offline_delta_secs};
use crate::types::{
    ActionClip, AudioEvent, AudioEventKind, AudioSnapshot, BreedArchetypeId, BreedBehaviorProfile,
    BreedSnapshot, CatVisualGenome, FoleyKind, FoodKind, FrameSnapshot, IntentionKind,
    MAX_AUDIO_EVENTS, PetZone, PostureState, RecapSnapshot, Rng64, RoomAnchorId, SensoryInput,
    SleepStage, SurfaceKind, TimeSnapshot, VocalKind,
};

const MS_PER_SEC: u64 = 1_000;
const SECS_PER_DAY: u64 = 86_400;
const MS_PER_DAY_U64: u64 = 86_400_000;
const MS_PER_MIN_I32: i32 = 60_000;
const MAX_LIVE_DT_SECS: f32 = 0.25;
const OFFLINE_BUCKET_SECS: u64 = 300;
const OFFLINE_BUCKET_SECS_F32: f32 = 300.0;
const OFFLINE_SETTLE_STEPS: u8 = 60;
const OFFLINE_SETTLE_DT_SECS: f32 = 0.1;
const SUNBEAM_ANCHOR_WARMTH: f32 = 0.30;
const WELCOME_HOME_MIN_ABSENCE_SECS: u64 = 300;

const CUE_FOOD_SERVED: u8 = 1 << 0;
const CUE_SLOW_BLINK: u8 = 1 << 1;
const CUE_BRUSH_BOOST: u8 = 1 << 2;
const CUE_WELCOME_HOME: u8 = 1 << 3;

#[derive(Debug, Clone, Copy, Default)]
struct PendingCues {
    flags: u8,
    call_target: Option<(f32, f32)>,
}

impl PendingCues {
    const fn set(&mut self, bit: u8) {
        self.flags |= bit;
    }

    const fn has(self, bit: u8) -> bool {
        (self.flags & bit) != 0
    }
}

#[derive(Debug, Clone, Copy, Default)]
struct OfflineActivityLog {
    sunbeam_naps: u16,
    cozy_naps: u16,
    ate_wet: u16,
    ate_kibble: u16,
    ate_treat: u16,
    drank_fountain: u16,
    drank_still: u16,
    window_watches: u16,
    grooms: u16,
    scratches: u16,
    plays: u16,
    box_visits: u16,
}

struct StationaryRefs<'a> {
    profile: &'a BreedBehaviorProfile,
    visual: &'a CatVisualGenome,
    physiology: &'a PhysiologyState,
    brain: &'a BrainState,
    room: &'a RoomState,
    sensory: &'a SensoryInput,
}

struct StationaryMeta<'a> {
    local_hour: f32,
    solar: &'a SolarState,
    days_together: u32,
    vocal_seq: u32,
    foley_seq: u32,
    audio_events: [AudioEvent; MAX_AUDIO_EVENTS],
    audio_event_count: u8,
    offline_summary: &'a str,
}

/// Top-level deterministic cat companion simulation engine.
#[derive(Debug, Clone)]
pub struct CatSimulation {
    adoption_seed: u64,
    rng: Rng64,
    profile: BreedBehaviorProfile,
    visual: CatVisualGenome,
    physiology: PhysiologyState,
    brain: BrainState,
    biomech: BiomechState,
    room: RoomState,
    sensory: SensoryInput,
    pending: PendingCues,
    last_utc_ms: u64,
    tz_offset_min: i16,
    total_sim_secs: u64,
    sim_frac_secs: f32,
    days_together: u32,
    clock_override_hour: Option<f32>,
    idle_user_secs: f32,
    vocal_seq: u32,
    foley_seq: u32,
    audio_event_seq: u32,
    audio_events: [AudioEvent; MAX_AUDIO_EVENTS],
    audio_event_count: u8,
    offline_summary: String,
    snapshot: FrameSnapshot,
}

impl CatSimulation {
    /// Creates a new newly-adopted cat simulation seeded deterministically from `seed`.
    #[must_use]
    pub fn new(breed: BreedArchetypeId, now_utc_ms: u64, tz_offset_min: i16, seed: u64) -> Self {
        let mut rng = Rng64::new(seed);
        let profile = genome::adopt_profile(breed, &mut rng);
        let visual = genome::breed_visual(breed);
        let physiology = PhysiologyState::new_adopted(&profile);
        let room = RoomState::new_default();
        let local_hour = local_hour_from_utc(now_utc_ms, tz_offset_min);
        let solar = room.compute_solar(local_hour);
        let start_anchor = initial_anchor(&solar);
        let start_pos = room.anchor_pos(start_anchor, &solar);
        let brain = BrainState::new_at(start_anchor, start_pos);
        let mut biomech = BiomechState::new();
        let sensory = SensoryInput::default();
        let audio_events = [AudioEvent::default(); MAX_AUDIO_EVENTS];

        let refs = StationaryRefs {
            profile: &profile,
            visual: &visual,
            physiology: &physiology,
            brain: &brain,
            room: &room,
            sensory: &sensory,
        };
        let meta = StationaryMeta {
            local_hour,
            solar: &solar,
            days_together: 1,
            vocal_seq: 0,
            foley_seq: 0,
            audio_events,
            audio_event_count: 0,
            offline_summary: "",
        };
        let snapshot = build_stationary_snapshot(&refs, &mut biomech, &mut rng, &meta);

        Self {
            adoption_seed: seed,
            rng,
            profile,
            visual,
            physiology,
            brain,
            biomech,
            room,
            sensory,
            pending: PendingCues::default(),
            last_utc_ms: now_utc_ms,
            tz_offset_min,
            total_sim_secs: 0,
            sim_frac_secs: 0.0,
            days_together: 1,
            clock_override_hour: None,
            idle_user_secs: 0.0,
            vocal_seq: 0,
            foley_seq: 0,
            audio_event_seq: 0,
            audio_events,
            audio_event_count: 0,
            offline_summary: String::new(),
            snapshot,
        }
    }

    /// Returns the adopted immutable behavioral profile for this cat.
    #[must_use]
    pub const fn behavior_profile(&self) -> BreedBehaviorProfile {
        self.profile
    }

    /// Switches the active cat breed immediately while preserving room time and session context.
    pub fn set_breed(&mut self, breed: BreedArchetypeId) {
        let mut adopt_rng = Rng64::new(self.adoption_seed);
        self.profile = genome::adopt_profile(breed, &mut adopt_rng);
        self.visual = genome::breed_visual(breed);
        self.physiology.stimulation_load = 0.0;
        self.physiology.overstim_stage_latched = 0;
        self.physiology.wariness = 0.0;
        self.physiology.sulk_timer_s = 0.0;
        self.physiology.sleep_stage = SleepStage::Awake;
        self.physiology.sleep_cycle_secs = 0.0;

        let local_hour = self.effective_local_hour(self.last_utc_ms);
        let solar = self.room.compute_solar(local_hour);
        let anchor = initial_anchor(&solar);
        let pos = self.room.anchor_pos(anchor, &solar);
        self.brain = BrainState::new_at(anchor, pos);
        self.biomech = BiomechState::new();
        self.pending = PendingCues::default();
        self.idle_user_secs = 0.0;

        let refs = StationaryRefs {
            profile: &self.profile,
            visual: &self.visual,
            physiology: &self.physiology,
            brain: &self.brain,
            room: &self.room,
            sensory: &self.sensory,
        };
        let meta = StationaryMeta {
            local_hour,
            solar: &solar,
            days_together: self.days_together,
            vocal_seq: self.vocal_seq,
            foley_seq: self.foley_seq,
            audio_events: self.audio_events,
            audio_event_count: self.audio_event_count,
            offline_summary: &self.offline_summary,
        };
        self.snapshot = build_stationary_snapshot(&refs, &mut self.biomech, &mut self.rng, &meta);
    }

    /// Steps the live simulation forward by `dt_secs` advancing the internal UTC clock automatically.
    pub fn step(&mut self, dt_secs: f32) {
        let dt = sanitize_live_dt(dt_secs);
        let delta_ms = dt_secs_to_ms(dt);
        let next_utc_ms = self.last_utc_ms.saturating_add(delta_ms);
        self.tick(dt, next_utc_ms);
    }

    /// Steps the live simulation forward by `dt_secs` at wall-clock timestamp `now_utc_ms`.
    pub fn tick(&mut self, dt_secs: f32, now_utc_ms: u64) {
        let dt = sanitize_live_dt(dt_secs);
        if now_utc_ms >= self.last_utc_ms {
            self.last_utc_ms = now_utc_ms;
        }
        if dt > 0.0 {
            self.sim_frac_secs += dt;
            while self.sim_frac_secs >= 1.0 {
                self.sim_frac_secs -= 1.0;
                self.total_sim_secs = self.total_sim_secs.saturating_add(1);
            }
            self.days_together = self
                .days_together
                .max(days_from_sim_secs(self.total_sim_secs));
            if self.sensory.petting || self.sensory.toy_active || self.sensory.pointer_speed > 0.01
            {
                self.idle_user_secs = 0.0;
            } else {
                self.idle_user_secs = (self.idle_user_secs + dt).min(3_600.0);
            }
        }

        let local_hour = self.effective_local_hour(self.last_utc_ms);
        self.step_live_core(dt, local_hour);
    }

    /// Fast-forwards the simulation offline by `elapsed_secs`, applying Zero-Guilt beyond 18h and welcome-home beyond 5m.
    pub fn advance_offline_secs(&mut self, elapsed_secs: u64) {
        if elapsed_secs == 0 {
            return;
        }
        let now_ms = self
            .last_utc_ms
            .saturating_add(elapsed_secs.saturating_mul(MS_PER_SEC));
        let (clamped_secs, zero_guilt) = safe_offline_delta_secs(self.last_utc_ms, now_ms);
        self.run_offline_catchup(elapsed_secs, clamped_secs, zero_guilt);
        if elapsed_secs >= WELCOME_HOME_MIN_ABSENCE_SECS {
            self.pending.set(CUE_WELCOME_HOME);
        }
    }

    /// Overrides the circadian clock hour (`0.0..24.0`), or clears the override when `< 0.0`.
    pub fn set_clock_hour(&mut self, hour_or_neg1: f32) {
        self.idle_user_secs = 0.0;
        if !hour_or_neg1.is_finite() || hour_or_neg1 < 0.0 {
            self.clock_override_hour = None;
        } else {
            self.clock_override_hour = Some(wrap_hour(hour_or_neg1));
        }
        self.refresh_snapshot_lightweight();
    }

    /// Serves food of `kind`, refilling the bowl and waking the cat on the next live tick.
    pub fn serve_food(&mut self, kind: FoodKind) {
        self.idle_user_secs = 0.0;
        self.room.serve_food(kind);
        if kind != FoodKind::None {
            self.pending.set(CUE_FOOD_SERVED);
        }
        self.refresh_snapshot_lightweight();
    }

    /// Refills the water station and enables the quiet fountain pump.
    pub fn refresh_water(&mut self) {
        self.idle_user_secs = 0.0;
        self.room.refresh_water();
        self.refresh_snapshot_lightweight();
    }

    /// Toggles water bowl separation from the food mat.
    pub fn toggle_water_placement(&mut self) {
        self.idle_user_secs = 0.0;
        self.room.toggle_water_placement();
        self.refresh_snapshot_lightweight();
    }

    /// Toggles between whisker-friendly shallow dish and deep bowl.
    pub fn toggle_bowl_style(&mut self) {
        self.idle_user_secs = 0.0;
        self.room.toggle_bowl_style();
        self.refresh_snapshot_lightweight();
    }

    /// Cycles the room lamp between `Auto`, `ForceOn`, and `ForceOff`.
    pub fn toggle_lamp(&mut self) {
        self.idle_user_secs = 0.0;
        self.room.toggle_lamp();
        self.refresh_snapshot_lightweight();
    }

    /// Sends a caregiver slow-blink cue, lifting trust/valence and triggering reciprocity.
    pub fn slow_blink(&mut self) {
        self.idle_user_secs = 0.0;
        self.physiology.apply_slow_blink(&self.profile);
        self.pending.set(CUE_SLOW_BLINK);
        self.refresh_snapshot_lightweight();
    }

    /// Applies a gentle coat brush stroke, smoothing grooming need and boosting coat gloss.
    pub fn brush_stroke(&mut self) {
        self.idle_user_secs = 0.0;
        self.physiology.apply_brush();
        self.pending.set(CUE_BRUSH_BOOST);
        self.refresh_snapshot_lightweight();
    }

    /// Cleans the litter/tidy corner back to fresh state.
    pub fn tidy_tray(&mut self) {
        self.idle_user_secs = 0.0;
        self.room.tidy_tray();
        self.refresh_snapshot_lightweight();
    }

    /// Updates feather-wand toy activity, normalized room coordinates, and velocity.
    pub fn set_toy(&mut self, active: bool, x: f32, y: f32, speed: f32) {
        if active {
            self.idle_user_secs = 0.0;
        }
        self.sensory.toy_active = active;
        self.sensory.toy_x = clamp_unit_or_default(x, self.sensory.toy_x);
        self.sensory.toy_y = clamp_unit_or_default(y, self.sensory.toy_y);
        self.sensory.toy_speed = sanitize_nonneg(speed);
        self.refresh_snapshot_lightweight();
    }

    /// Updates 2D pointer position, speed, petting flag, and hit-tested anatomical zone.
    pub fn set_pointer(&mut self, x: f32, y: f32, speed: f32, petting: bool, zone: PetZone) {
        let clamped_x = clamp_unit_or_default(x, self.sensory.pointer_x);
        let clamped_y = clamp_unit_or_default(y, self.sensory.pointer_y);
        let clean_speed = sanitize_nonneg(speed);
        if petting
            || clean_speed > 0.01
            || (clamped_x - self.sensory.pointer_x).abs() > 1.0e-4
            || (clamped_y - self.sensory.pointer_y).abs() > 1.0e-4
        {
            self.idle_user_secs = 0.0;
        }
        self.sensory.pointer_x = clamped_x;
        self.sensory.pointer_y = clamped_y;
        self.sensory.pointer_speed = clean_speed;
        self.sensory.pointer_valid = true;
        self.sensory.petting = petting;
        self.sensory.pet_zone = if petting { zone } else { PetZone::None };
        self.sensory.pet_dir_dot = 1.0;
    }

    /// Updates 3D drag-petting zone, stroke speed, fur-grain direction dot (`-1..=1`), and active state.
    pub fn set_pet_zone(&mut self, zone: PetZone, speed: f32, dir_dot: f32, active: bool) {
        let clean_speed = sanitize_nonneg(speed);
        let clean_dot = if dir_dot.is_finite() {
            dir_dot.clamp(-1.0, 1.0)
        } else {
            1.0
        };
        if active {
            self.idle_user_secs = 0.0;
        }
        self.sensory.petting = active && zone != PetZone::None;
        self.sensory.pet_zone = if active { zone } else { PetZone::None };
        self.sensory.pointer_speed = clean_speed;
        self.sensory.pet_dir_dot = clean_dot;
    }

    /// Calls the cat toward normalized room coordinates `(x, y)` with pre-move telegraphing (respects sulk/retreat).
    pub fn call_to(&mut self, x: f32, y: f32) {
        if !x.is_finite() || !y.is_finite() {
            return;
        }
        self.idle_user_secs = 0.0;
        self.pending.call_target = Some((x.clamp(0.08, 0.92), y.clamp(0.32, 0.90)));
        self.refresh_snapshot_lightweight();
    }

    /// Updates the live 3D world-space pointer coordinates `(x, y, z)` and visibility flag for eye-before-head gaze.
    pub fn set_pointer_3d(&mut self, x: f32, y: f32, z: f32, visible: bool) {
        if visible && x.is_finite() && y.is_finite() && z.is_finite() {
            self.idle_user_secs = 0.0;
            self.sensory.pointer_3d = Some([x, y, z]);
            self.sensory.pointer_valid = true;
            self.sensory.pointer_x = (0.5 + x * 0.35).clamp(0.0, 1.0);
            self.sensory.pointer_y = (0.68 - (y - 0.24) * 0.45).clamp(0.0, 1.0);
        } else {
            self.sensory.pointer_3d = None;
            if !self.sensory.petting {
                self.sensory.pointer_valid = false;
            }
        }
    }

    /// Triggers a high-level user-requested action code (`0..=9`), returning `false` for unknown codes.
    pub fn trigger_action(&mut self, code: u32) -> bool {
        self.idle_user_secs = 0.0;
        let local_hour = self.effective_local_hour(self.last_utc_ms);
        let solar = self.room.compute_solar(local_hour);
        match code {
            0 => {
                let target = self.room.anchor_pos(RoomAnchorId::RoomCenter, &solar);
                self.brain.request_intention(
                    IntentionKind::Patrol,
                    RoomAnchorId::RoomCenter,
                    target,
                    &mut self.rng,
                );
            }
            1 => {
                self.slow_blink();
                return true;
            }
            2 => {
                self.brush_stroke();
                return true;
            }
            3 => self.brain.trigger_micro_action(ActionClip::GroomFace, 3.5),
            4 => self
                .brain
                .trigger_micro_action(ActionClip::StretchWake, 2.2),
            5 => {
                let anchor = if solar.sunbeam_warmth > 0.30 {
                    RoomAnchorId::SunbeamRug
                } else {
                    RoomAnchorId::Armchair
                };
                let intent = if anchor == RoomAnchorId::SunbeamRug {
                    IntentionKind::SunbeamNap
                } else {
                    IntentionKind::Sleep
                };
                let target = self.room.anchor_pos(anchor, &solar);
                self.brain
                    .request_intention(intent, anchor, target, &mut self.rng);
            }
            6 => self
                .brain
                .trigger_micro_action(ActionClip::CuriosityFreeze, 2.2),
            7 => {
                let target = self.room.anchor_pos(RoomAnchorId::RoomCenter, &solar);
                self.brain.request_intention(
                    IntentionKind::Zoomies,
                    RoomAnchorId::RoomCenter,
                    target,
                    &mut self.rng,
                );
            }
            8 => {
                let target = self.room.anchor_pos(RoomAnchorId::ScratchPost, &solar);
                self.brain.request_intention(
                    IntentionKind::ScratchPost,
                    RoomAnchorId::ScratchPost,
                    target,
                    &mut self.rng,
                );
            }
            9 => {
                let target = self.room.anchor_pos(RoomAnchorId::WindowPerch, &solar);
                self.brain.request_intention(
                    IntentionKind::WindowWatch,
                    RoomAnchorId::WindowPerch,
                    target,
                    &mut self.rng,
                );
            }
            _ => return false,
        }
        self.refresh_snapshot_lightweight();
        true
    }

    /// Returns the most recently computed frame snapshot.
    #[must_use]
    pub const fn snapshot(&self) -> &FrameSnapshot {
        &self.snapshot
    }

    /// Serializes the current frame snapshot into the WASM wire JSON object.
    #[must_use]
    pub fn snapshot_json(&self) -> String {
        save::snapshot_to_json(&self.snapshot)
    }

    /// Serializes the persistent companion state into a CRC32-protected `CAT0` v2 byte buffer.
    #[must_use]
    pub fn export_save_bytes(&self) -> Vec<u8> {
        let payload = SavePayload {
            breed_id: self.profile.id,
            adoption_seed: self.adoption_seed,
            rng_seed: self.rng.state(),
            last_utc_ms: self.last_utc_ms,
            tz_offset_min: self.tz_offset_min,
            total_sim_secs: self.total_sim_secs,
            days_together: self.days_together,
            drives: self.physiology.to_snapshot(),
            sleep_stage: self.physiology.sleep_stage,
            posture: self.brain.posture,
            anchor: self.brain.anchor,
            intention: self.brain.intention,
            cat_x: self.brain.x,
            cat_y: self.brain.y,
            food_kind: self.room.food_kind,
            food_fill: self.room.food_fill,
            food_freshness: self.room.food_freshness,
            bowl_shallow: self.room.bowl_shallow,
            water_fill: self.room.water_fill,
            water_separated: self.room.water_separated,
            fountain_active: self.room.fountain_active,
            lamp_mode: self.room.lamp_mode,
            tray_tidy: self.room.tray_tidy,
            routine_bins: self.physiology.routine_bins,
            gut_buffer_kcal: self.physiology.gut_buffer_kcal,
            wariness: self.physiology.wariness,
            sulk_timer_s: self.physiology.sulk_timer_s,
        };
        encode_cat0(&payload)
    }

    /// Restores a companion from `CAT0` bytes (`v1` or `v2`), preserving immutable personality and catching up offline time.
    pub fn import_save_bytes(bytes: &[u8], now_utc_ms: u64) -> Result<Self, SaveError> {
        let payload = decode_cat0(bytes)?;
        let (profile, visual, physiology, room, brain) = restore_components_from_payload(&payload);
        let mut rng = Rng64::new(payload.rng_seed);
        let mut biomech = BiomechState::new();
        let sensory = SensoryInput::default();
        let local_hour = local_hour_from_utc(payload.last_utc_ms, payload.tz_offset_min);
        let solar = room.compute_solar(local_hour);
        let days_together = payload
            .days_together
            .max(days_from_sim_secs(payload.total_sim_secs));
        let audio_events = [AudioEvent::default(); MAX_AUDIO_EVENTS];

        let refs = StationaryRefs {
            profile: &profile,
            visual: &visual,
            physiology: &physiology,
            brain: &brain,
            room: &room,
            sensory: &sensory,
        };
        let meta = StationaryMeta {
            local_hour,
            solar: &solar,
            days_together,
            vocal_seq: 0,
            foley_seq: 0,
            audio_events,
            audio_event_count: 0,
            offline_summary: "",
        };
        let snapshot = build_stationary_snapshot(&refs, &mut biomech, &mut rng, &meta);

        let mut sim = Self {
            adoption_seed: payload.adoption_seed,
            rng,
            profile,
            visual,
            physiology,
            brain,
            biomech,
            room,
            sensory,
            pending: PendingCues::default(),
            last_utc_ms: payload.last_utc_ms,
            tz_offset_min: payload.tz_offset_min,
            total_sim_secs: payload.total_sim_secs,
            sim_frac_secs: 0.0,
            days_together,
            clock_override_hour: None,
            idle_user_secs: 0.0,
            vocal_seq: 0,
            foley_seq: 0,
            audio_event_seq: 0,
            audio_events,
            audio_event_count: 0,
            offline_summary: String::new(),
            snapshot,
        };

        let raw_delta_secs = now_utc_ms.saturating_sub(payload.last_utc_ms) / MS_PER_SEC;
        let (clamped_secs, zero_guilt) = safe_offline_delta_secs(payload.last_utc_ms, now_utc_ms);
        if raw_delta_secs > 0 {
            sim.run_offline_catchup(raw_delta_secs, clamped_secs, zero_guilt);
            if raw_delta_secs >= WELCOME_HOME_MIN_ABSENCE_SECS {
                sim.pending.set(CUE_WELCOME_HOME);
            }
        }
        if now_utc_ms > sim.last_utc_ms {
            sim.last_utc_ms = now_utc_ms;
        }
        Ok(sim)
    }

    fn effective_local_hour(&self, utc_ms: u64) -> f32 {
        match self.clock_override_hour {
            Some(hour) => wrap_hour(hour),
            None => local_hour_from_utc(utc_ms, self.tz_offset_min),
        }
    }

    fn push_audio_event(&mut self, kind: AudioEventKind, surface: SurfaceKind, intensity: f32) {
        self.audio_event_seq = self.audio_event_seq.wrapping_add(1).max(1);
        let pitch_base = match kind {
            AudioEventKind::Vocal(_) => self.profile.voice_pitch_mul,
            AudioEventKind::Foley(_) => 1.0,
        };
        let jitter = 0.94 + 0.12 * self.rng.next_f32();
        let pitch_mul = (pitch_base * jitter).clamp(0.70, 1.50);
        let ev = AudioEvent {
            seq: self.audio_event_seq,
            kind,
            surface,
            intensity: intensity.clamp(0.05, 1.0),
            pitch_mul,
        };

        let count = usize::from(self.audio_event_count);
        if count < MAX_AUDIO_EVENTS {
            if let Some(slot) = self.audio_events.get_mut(count) {
                *slot = ev;
                self.audio_event_count = self.audio_event_count.saturating_add(1);
            }
        } else {
            self.audio_events.copy_within(1..MAX_AUDIO_EVENTS, 0);
            if let Some(last) = self.audio_events.last_mut() {
                *last = ev;
            }
        }
    }

    fn step_live_core(&mut self, dt: f32, local_hour: f32) {
        self.room.step(dt);
        let solar = self.room.compute_solar(local_hour);

        if self.sensory.petting && self.sensory.pet_zone != PetZone::None && dt > 0.0 {
            let _ = self.physiology.apply_pet_directed(
                dt,
                self.sensory.pet_zone,
                self.sensory.pointer_speed,
                self.sensory.pet_dir_dot,
                &self.profile,
            );
        }

        let cues = mem::take(&mut self.pending);
        let brain_out = self.step_brain_live(dt, local_hour, &solar, cues);
        self.apply_live_consumption(&brain_out, local_hour);

        let affiliative_pet = self.sensory.petting
            && self
                .physiology
                .is_affiliative_pet_zone(self.sensory.pet_zone, &self.profile)
            && self.sensory.pet_dir_dot >= -0.25;

        let physio_ctx = PhysioStepCtx {
            dt_secs: dt,
            local_hour,
            is_sleeping: brain_out.is_sleeping,
            is_grooming: brain_out.is_grooming,
            is_playing: brain_out.is_playing,
            is_social: brain_out.is_social || affiliative_pet,
            sunbeam_warmth: effective_sunbeam_warmth(brain_out.anchor, solar.sunbeam_warmth),
            water_separated: self.room.water_separated,
            bowl_shallow: self.room.bowl_shallow,
            tray_tidy: self.room.tray_tidy,
        };
        self.physiology.step(&physio_ctx, &self.profile);

        let biomech_out = self.step_biomech_live(dt, &solar, &brain_out, cues);
        self.commit_live_snapshot(local_hour, &solar, &brain_out, biomech_out);
    }

    fn step_brain_live(
        &mut self,
        dt: f32,
        local_hour: f32,
        solar: &SolarState,
        cues: PendingCues,
    ) -> BrainOutput {
        let anchor_positions = build_anchor_positions(&self.room, solar);
        let crepuscular =
            PhysiologyState::crepuscular_drive(local_hour, &self.physiology.routine_bins);
        let room_snap = self.room.to_snapshot(
            self.sensory.toy_active,
            self.sensory.toy_x,
            self.sensory.toy_y,
        );
        let brain_input = BrainInput {
            dt_secs: dt,
            local_hour,
            crepuscular,
            drives: self.physiology.to_snapshot(),
            sleep_stage: self.physiology.sleep_stage,
            overstim_stage: self.physiology.overstim_stage(),
            room: room_snap,
            sunbeam_warmth: solar.sunbeam_warmth,
            sunbeam_pos: (solar.sunbeam_x, solar.sunbeam_y),
            food_pos: self.room.anchor_pos(RoomAnchorId::FoodMat, solar),
            water_pos: self.room.anchor_pos(RoomAnchorId::WaterStation, solar),
            anchor_positions,
            sensory: self.sensory,
            food_just_served: cues.has(CUE_FOOD_SERVED),
            slow_blink_received: cues.has(CUE_SLOW_BLINK),
            idle_user_secs: self.idle_user_secs,
            routine_bins: self.physiology.routine_bins,
            sulk_timer_s: self.physiology.sulk_timer_s,
            welcome_home_trigger: cues.has(CUE_WELCOME_HOME),
            call_target: cues.call_target,
        };
        self.brain.step(&brain_input, &self.profile, &mut self.rng)
    }

    fn apply_live_consumption(&mut self, brain_out: &BrainOutput, local_hour: f32) {
        if brain_out.ate_portion > 0.0 {
            let (kind, actual_ate) = self.room.consume_food(brain_out.ate_portion);
            if actual_ate > 0.0 {
                self.physiology
                    .apply_meal(kind, actual_ate, self.room.bowl_shallow, local_hour);
            }
        }
        if brain_out.drank_portion > 0.0 {
            let actual_drank = self.room.consume_water(brain_out.drank_portion);
            if actual_drank > 0.0 {
                self.physiology.apply_drink(
                    actual_drank,
                    self.room.water_separated,
                    self.room.fountain_active,
                );
            }
        }
    }

    fn step_biomech_live(
        &mut self,
        dt: f32,
        solar: &SolarState,
        brain_out: &BrainOutput,
        cues: PendingCues,
    ) -> BiomechOutput {
        let biomech_input = BiomechInput {
            dt_secs: dt,
            cat_x: brain_out.x,
            cat_y: brain_out.y,
            facing_right: brain_out.facing_right,
            vx: brain_out.vx,
            vy: brain_out.vy,
            anchor: brain_out.anchor,
            posture: brain_out.posture,
            sleep_stage: self.physiology.sleep_stage,
            action: brain_out.action,
            intention: brain_out.intention,
            overstim_stage: self.physiology.overstim_stage(),
            ambient_lux: solar.ambient_lux,
            arousal: self.physiology.arousal,
            valence: self.physiology.valence,
            trust: self.physiology.trust,
            hunger: self.physiology.hunger,
            grooming_need: self.physiology.grooming_need,
            social_need: self.physiology.social_need,
            sleep_pressure: self.physiology.sleep_pressure,
            target_x: brain_out.target_x,
            target_y: brain_out.target_y,
            look_target_x: brain_out.look_target_x,
            look_target_y: brain_out.look_target_y,
            telegraph_s: brain_out.telegraph_s,
            move_speed: brain_out.move_speed,
            action_phase: brain_out.action_phase,
            vocal_event: brain_out.vocal_event,
            sulk_timer_s: self.physiology.sulk_timer_s,
            welcome_home_active: brain_out.welcome_home_active,
            sensory: self.sensory,
            slow_blink_trigger: cues.has(CUE_SLOW_BLINK),
            brush_boost: cues.has(CUE_BRUSH_BOOST),
        };
        self.biomech.step(&biomech_input, &mut self.rng)
    }

    fn commit_live_snapshot(
        &mut self,
        local_hour: f32,
        solar: &SolarState,
        brain_out: &BrainOutput,
        biomech_out: BiomechOutput,
    ) {
        let base_surface = surface_for_position(brain_out.anchor, brain_out.x, brain_out.y);
        if brain_out.extra_vocal_event != VocalKind::None {
            self.vocal_seq = self.vocal_seq.saturating_add(1);
            let intensity = vocal_intensity(
                brain_out.extra_vocal_event,
                self.physiology.hunger,
                self.physiology.arousal,
            );
            self.push_audio_event(
                AudioEventKind::Vocal(brain_out.extra_vocal_event),
                base_surface,
                intensity,
            );
        }
        if brain_out.vocal_event != VocalKind::None {
            self.vocal_seq = self.vocal_seq.saturating_add(1);
            let intensity = vocal_intensity(
                brain_out.vocal_event,
                self.physiology.hunger,
                self.physiology.arousal,
            );
            self.push_audio_event(
                AudioEventKind::Vocal(brain_out.vocal_event),
                base_surface,
                intensity,
            );
        }
        if brain_out.foley_event != FoleyKind::None {
            self.foley_seq = self.foley_seq.saturating_add(1);
            let surface = surface_for_foley(brain_out.foley_event, base_surface);
            let intensity = foley_intensity(brain_out.foley_event, brain_out.move_speed);
            self.push_audio_event(
                AudioEventKind::Foley(brain_out.foley_event),
                surface,
                intensity,
            );
        }

        let status_line = BrainState::human_status_line(
            brain_out.intention,
            brain_out.posture,
            self.physiology.sleep_stage,
            brain_out.action,
            brain_out.anchor,
        );

        self.snapshot = FrameSnapshot {
            time: TimeSnapshot {
                local_hour,
                sun_elevation_deg: solar.sun_elevation_deg,
                sunbeam_x: solar.sunbeam_x,
                sunbeam_y: solar.sunbeam_y,
                sunbeam_w: solar.sunbeam_w,
                sunbeam_h: solar.sunbeam_h,
                sunbeam_warmth: solar.sunbeam_warmth,
                ambient_lux: solar.ambient_lux,
                lamp_on: solar.lamp_on,
                target_fps: brain_out.target_fps,
                days_together: self.days_together,
            },
            breed: BreedSnapshot::from_profile_and_genome(&self.profile, &self.visual),
            cat: biomech_out.cat,
            drives: self.physiology.to_snapshot(),
            room: self.room.to_snapshot(
                self.sensory.toy_active,
                self.sensory.toy_x,
                self.sensory.toy_y,
            ),
            audio: AudioSnapshot {
                purr_intensity: biomech_out.purr_intensity,
                solicitation_weight: biomech_out.solicitation_weight,
                breathing_phase: biomech_out.breathing_phase,
                vocal_event: brain_out.vocal_event,
                vocal_seq: self.vocal_seq,
                foley_event: brain_out.foley_event,
                foley_seq: self.foley_seq,
                audio_events: self.audio_events,
                audio_event_count: self.audio_event_count,
            },
            recap: RecapSnapshot {
                status_line,
                offline_summary: self.offline_summary.clone(),
                warning_cue: String::from(self.physiology.warning_cue()),
            },
        };
    }

    fn run_offline_catchup(
        &mut self,
        raw_elapsed_secs: u64,
        simulated_secs: u64,
        zero_guilt: bool,
    ) {
        let start_hour = self.effective_local_hour(self.last_utc_ms);
        let mut activity = OfflineActivityLog::default();
        let mut remaining = simulated_secs;
        let mut offset_secs = 0_u64;

        while remaining > 0 {
            let step_u64 = remaining.min(OFFLINE_BUCKET_SECS);
            let bucket_hour = wrap_hour(start_hour + secs_to_hours_mod24(offset_secs));
            self.step_single_offline_bucket(step_u64, bucket_hour, &mut activity);
            offset_secs = offset_secs.saturating_add(step_u64);
            remaining -= step_u64;
        }

        self.last_utc_ms = self
            .last_utc_ms
            .saturating_add(raw_elapsed_secs.saturating_mul(MS_PER_SEC));
        self.total_sim_secs = self.total_sim_secs.saturating_add(raw_elapsed_secs);
        self.days_together = self
            .days_together
            .max(days_from_sim_secs(self.total_sim_secs));

        let final_hour = if self.clock_override_hour.is_some() {
            let shifted = wrap_hour(start_hour + secs_to_hours_mod24(raw_elapsed_secs));
            self.clock_override_hour = Some(shifted);
            shifted
        } else {
            local_hour_from_utc(self.last_utc_ms, self.tz_offset_min)
        };

        if zero_guilt {
            self.physiology.apply_zero_guilt_floor();
        }

        self.offline_summary = format_offline_summary(raw_elapsed_secs, zero_guilt, &activity);
        self.settle_after_offline(final_hour, zero_guilt);
    }

    fn step_single_offline_bucket(
        &mut self,
        step_u64: u64,
        bucket_hour: f32,
        activity: &mut OfflineActivityLog,
    ) {
        let step_secs = secs_u64_to_f32_small(step_u64);
        self.room.step(step_secs);
        let solar = self.room.compute_solar(bucket_hour);
        let crepuscular =
            PhysiologyState::crepuscular_drive(bucket_hour, &self.physiology.routine_bins);
        let room_snap = self
            .room
            .to_snapshot(false, self.sensory.toy_x, self.sensory.toy_y);
        let outcome = self.brain.step_offline_bucket(
            bucket_hour,
            crepuscular,
            &self.physiology.to_snapshot(),
            &room_snap,
            solar.sunbeam_warmth,
            &self.profile,
            &mut self.rng,
        );

        let scale = step_secs / OFFLINE_BUCKET_SECS_F32;
        let req_food = outcome.ate_portion * scale;
        if req_food > 0.0 {
            let (kind, actual_ate) = self.room.consume_food(req_food);
            if actual_ate > 0.0 {
                self.physiology
                    .apply_meal(kind, actual_ate, self.room.bowl_shallow, bucket_hour);
                record_food_activity(activity, kind);
            }
        }

        let req_water = outcome.drank_portion * scale;
        if req_water > 0.0 {
            let fountain_was_active = self.room.fountain_active;
            let actual_drank = self.room.consume_water(req_water);
            if actual_drank > 0.0 {
                self.physiology.apply_drink(
                    actual_drank,
                    self.room.water_separated,
                    fountain_was_active,
                );
                if fountain_was_active {
                    activity.drank_fountain = activity.drank_fountain.saturating_add(1);
                } else {
                    activity.drank_still = activity.drank_still.saturating_add(1);
                }
            }
        }

        let physio_ctx = PhysioStepCtx {
            dt_secs: step_secs,
            local_hour: bucket_hour,
            is_sleeping: outcome.slept,
            is_grooming: outcome.groomed,
            is_playing: outcome.played,
            is_social: false,
            sunbeam_warmth: effective_sunbeam_warmth(outcome.anchor, solar.sunbeam_warmth),
            water_separated: self.room.water_separated,
            bowl_shallow: self.room.bowl_shallow,
            tray_tidy: self.room.tray_tidy,
        };
        self.physiology.step(&physio_ctx, &self.profile);
        record_bucket_activity(activity, &outcome);
    }

    fn settle_after_offline(&mut self, final_hour: f32, zero_guilt: bool) {
        if zero_guilt {
            self.physiology.apply_zero_guilt_floor();
        }

        let final_solar = self.room.compute_solar(final_hour);
        let anchor_pos = self.room.anchor_pos(self.brain.anchor, &final_solar);
        self.brain.x = anchor_pos.0;
        self.brain.y = anchor_pos.1;
        self.brain.target_x = anchor_pos.0;
        self.brain.target_y = anchor_pos.1;
        self.brain.look_target_x = anchor_pos.0;
        self.brain.look_target_y = anchor_pos.1;
        self.brain.action = ActionClip::None;
        self.pending = PendingCues::default();

        let biomech_input = self.build_offline_settle_input(&final_solar);
        let mut last_out = self.biomech.step(&biomech_input, &mut self.rng);
        for _ in 1..OFFLINE_SETTLE_STEPS {
            last_out = self.biomech.step(&biomech_input, &mut self.rng);
        }

        let status_line = BrainState::human_status_line(
            self.brain.intention,
            self.brain.posture,
            self.physiology.sleep_stage,
            self.brain.action,
            self.brain.anchor,
        );

        self.snapshot = FrameSnapshot {
            time: TimeSnapshot {
                local_hour: final_hour,
                sun_elevation_deg: final_solar.sun_elevation_deg,
                sunbeam_x: final_solar.sunbeam_x,
                sunbeam_y: final_solar.sunbeam_y,
                sunbeam_w: final_solar.sunbeam_w,
                sunbeam_h: final_solar.sunbeam_h,
                sunbeam_warmth: final_solar.sunbeam_warmth,
                ambient_lux: final_solar.ambient_lux,
                lamp_on: final_solar.lamp_on,
                target_fps: default_target_fps(
                    self.physiology.sleep_stage,
                    self.brain.posture,
                    self.brain.action,
                ),
                days_together: self.days_together,
            },
            breed: BreedSnapshot::from_profile_and_genome(&self.profile, &self.visual),
            cat: last_out.cat,
            drives: self.physiology.to_snapshot(),
            room: self.room.to_snapshot(
                self.sensory.toy_active,
                self.sensory.toy_x,
                self.sensory.toy_y,
            ),
            audio: AudioSnapshot {
                purr_intensity: last_out.purr_intensity,
                solicitation_weight: last_out.solicitation_weight,
                breathing_phase: last_out.breathing_phase,
                vocal_event: VocalKind::None,
                vocal_seq: self.vocal_seq,
                foley_event: FoleyKind::None,
                foley_seq: self.foley_seq,
                audio_events: self.audio_events,
                audio_event_count: self.audio_event_count,
            },
            recap: RecapSnapshot {
                status_line,
                offline_summary: self.offline_summary.clone(),
                warning_cue: String::from(self.physiology.warning_cue()),
            },
        };
        self.idle_user_secs = 0.0;
    }

    fn build_offline_settle_input(&self, final_solar: &SolarState) -> BiomechInput {
        let calm_sensory = SensoryInput {
            pointer_x: self.sensory.pointer_x,
            pointer_y: self.sensory.pointer_y,
            pointer_speed: 0.0,
            pointer_valid: false,
            pointer_3d: None,
            petting: false,
            pet_zone: PetZone::None,
            pet_dir_dot: 1.0,
            toy_active: false,
            toy_x: self.sensory.toy_x,
            toy_y: self.sensory.toy_y,
            toy_speed: 0.0,
        };
        BiomechInput {
            dt_secs: OFFLINE_SETTLE_DT_SECS,
            cat_x: self.brain.x,
            cat_y: self.brain.y,
            facing_right: self.brain.facing_right,
            vx: 0.0,
            vy: 0.0,
            anchor: self.brain.anchor,
            posture: self.brain.posture,
            sleep_stage: self.physiology.sleep_stage,
            action: self.brain.action,
            intention: self.brain.intention,
            overstim_stage: self.physiology.overstim_stage(),
            ambient_lux: final_solar.ambient_lux,
            arousal: self.physiology.arousal,
            valence: self.physiology.valence,
            trust: self.physiology.trust,
            hunger: self.physiology.hunger,
            grooming_need: self.physiology.grooming_need,
            social_need: self.physiology.social_need,
            sleep_pressure: self.physiology.sleep_pressure,
            target_x: self.brain.target_x,
            target_y: self.brain.target_y,
            look_target_x: self.brain.look_target_x,
            look_target_y: self.brain.look_target_y,
            telegraph_s: 0.0,
            move_speed: 0.0,
            action_phase: 0.0,
            vocal_event: VocalKind::None,
            sulk_timer_s: self.physiology.sulk_timer_s,
            welcome_home_active: false,
            sensory: calm_sensory,
            slow_blink_trigger: false,
            brush_boost: false,
        }
    }

    fn refresh_snapshot_lightweight(&mut self) {
        let local_hour = self.effective_local_hour(self.last_utc_ms);
        let solar = self.room.compute_solar(local_hour);
        self.snapshot.time = TimeSnapshot {
            local_hour,
            sun_elevation_deg: solar.sun_elevation_deg,
            sunbeam_x: solar.sunbeam_x,
            sunbeam_y: solar.sunbeam_y,
            sunbeam_w: solar.sunbeam_w,
            sunbeam_h: solar.sunbeam_h,
            sunbeam_warmth: solar.sunbeam_warmth,
            ambient_lux: solar.ambient_lux,
            lamp_on: solar.lamp_on,
            target_fps: self.snapshot.time.target_fps,
            days_together: self.days_together,
        };
        self.snapshot.breed = BreedSnapshot::from_profile_and_genome(&self.profile, &self.visual);
        self.snapshot.drives = self.physiology.to_snapshot();
        self.snapshot.room = self.room.to_snapshot(
            self.sensory.toy_active,
            self.sensory.toy_x,
            self.sensory.toy_y,
        );
        self.snapshot.cat.target_x = self.brain.target_x;
        self.snapshot.cat.target_y = self.brain.target_y;
        self.snapshot.cat.look_target_x = self.brain.look_target_x;
        self.snapshot.cat.look_target_y = self.brain.look_target_y;
        self.snapshot.cat.telegraph_s = self.brain.telegraph_s;
        self.snapshot.cat.sulk_timer_s = self.physiology.sulk_timer_s;
        self.snapshot.recap.warning_cue = String::from(self.physiology.warning_cue());
        self.snapshot.recap.offline_summary = self.offline_summary.clone();
    }
}

fn surface_for_position(anchor: RoomAnchorId, x: f32, y: f32) -> SurfaceKind {
    match anchor {
        RoomAnchorId::SunbeamRug => SurfaceKind::WovenRug,
        RoomAnchorId::Armchair => SurfaceKind::Cloth,
        RoomAnchorId::CardboardBox => SurfaceKind::Cardboard,
        RoomAnchorId::ScratchPost => SurfaceKind::Sisal,
        RoomAnchorId::FoodMat | RoomAnchorId::WaterStation => SurfaceKind::Ceramic,
        _ => {
            if (x - 0.50).hypot(y - 0.68) <= 0.22 {
                SurfaceKind::WovenRug
            } else {
                SurfaceKind::Wood
            }
        }
    }
}

const fn surface_for_foley(foley: FoleyKind, fallback: SurfaceKind) -> SurfaceKind {
    match foley {
        FoleyKind::KibbleCrunch | FoleyKind::WetLick | FoleyKind::WaterLap => SurfaceKind::Ceramic,
        FoleyKind::ScratchSisal => SurfaceKind::Sisal,
        FoleyKind::GroomLick => SurfaceKind::Cloth,
        FoleyKind::PawStep | FoleyKind::None => fallback,
    }
}

fn vocal_intensity(vocal: VocalKind, hunger: f32, arousal: f32) -> f32 {
    match vocal {
        VocalKind::None => 0.0,
        VocalKind::MeowDemand => (0.68 + 0.30 * hunger.clamp(0.0, 1.0)).clamp(0.55, 1.0),
        VocalKind::HissSoft => (0.62 + 0.32 * arousal.clamp(0.0, 1.0)).clamp(0.50, 1.0),
        VocalKind::TrillGreet => 0.72,
        VocalKind::BirdChatter => 0.65,
        VocalKind::YawnSqueak => 0.48,
        VocalKind::MeowSoft => 0.55,
    }
}

fn foley_intensity(foley: FoleyKind, move_speed: f32) -> f32 {
    match foley {
        FoleyKind::None => 0.0,
        FoleyKind::PawStep => (0.24 + move_speed * 1.65).clamp(0.20, 1.0),
        FoleyKind::ScratchSisal => 0.74,
        FoleyKind::KibbleCrunch => 0.70,
        FoleyKind::WaterLap => 0.56,
        FoleyKind::WetLick => 0.52,
        FoleyKind::GroomLick => 0.42,
    }
}

fn build_anchor_positions(room: &RoomState, solar: &SolarState) -> [(RoomAnchorId, (f32, f32)); 9] {
    [
        (
            RoomAnchorId::SunbeamRug,
            room.anchor_pos(RoomAnchorId::SunbeamRug, solar),
        ),
        (
            RoomAnchorId::WindowPerch,
            room.anchor_pos(RoomAnchorId::WindowPerch, solar),
        ),
        (
            RoomAnchorId::Armchair,
            room.anchor_pos(RoomAnchorId::Armchair, solar),
        ),
        (
            RoomAnchorId::FoodMat,
            room.anchor_pos(RoomAnchorId::FoodMat, solar),
        ),
        (
            RoomAnchorId::WaterStation,
            room.anchor_pos(RoomAnchorId::WaterStation, solar),
        ),
        (
            RoomAnchorId::ScratchPost,
            room.anchor_pos(RoomAnchorId::ScratchPost, solar),
        ),
        (
            RoomAnchorId::CardboardBox,
            room.anchor_pos(RoomAnchorId::CardboardBox, solar),
        ),
        (
            RoomAnchorId::RoomCenter,
            room.anchor_pos(RoomAnchorId::RoomCenter, solar),
        ),
        (
            RoomAnchorId::TidyCorner,
            room.anchor_pos(RoomAnchorId::TidyCorner, solar),
        ),
    ]
}

fn build_stationary_snapshot(
    refs: &StationaryRefs<'_>,
    biomech: &mut BiomechState,
    rng: &mut Rng64,
    meta: &StationaryMeta<'_>,
) -> FrameSnapshot {
    let biomech_input = BiomechInput {
        dt_secs: 0.0,
        cat_x: refs.brain.x,
        cat_y: refs.brain.y,
        facing_right: refs.brain.facing_right,
        vx: 0.0,
        vy: 0.0,
        anchor: refs.brain.anchor,
        posture: refs.brain.posture,
        sleep_stage: refs.physiology.sleep_stage,
        action: refs.brain.action,
        intention: refs.brain.intention,
        overstim_stage: refs.physiology.overstim_stage(),
        ambient_lux: meta.solar.ambient_lux,
        arousal: refs.physiology.arousal,
        valence: refs.physiology.valence,
        trust: refs.physiology.trust,
        hunger: refs.physiology.hunger,
        grooming_need: refs.physiology.grooming_need,
        social_need: refs.physiology.social_need,
        sleep_pressure: refs.physiology.sleep_pressure,
        target_x: refs.brain.target_x,
        target_y: refs.brain.target_y,
        look_target_x: refs.brain.look_target_x,
        look_target_y: refs.brain.look_target_y,
        telegraph_s: refs.brain.telegraph_s,
        move_speed: 0.0,
        action_phase: 0.0,
        vocal_event: VocalKind::None,
        sulk_timer_s: refs.physiology.sulk_timer_s,
        welcome_home_active: refs.brain.welcome_home_secs > 0.0,
        sensory: *refs.sensory,
        slow_blink_trigger: false,
        brush_boost: false,
    };
    let biomech_out = biomech.step(&biomech_input, rng);
    let status_line = BrainState::human_status_line(
        refs.brain.intention,
        refs.brain.posture,
        refs.physiology.sleep_stage,
        refs.brain.action,
        refs.brain.anchor,
    );

    FrameSnapshot {
        time: TimeSnapshot {
            local_hour: meta.local_hour,
            sun_elevation_deg: meta.solar.sun_elevation_deg,
            sunbeam_x: meta.solar.sunbeam_x,
            sunbeam_y: meta.solar.sunbeam_y,
            sunbeam_w: meta.solar.sunbeam_w,
            sunbeam_h: meta.solar.sunbeam_h,
            sunbeam_warmth: meta.solar.sunbeam_warmth,
            ambient_lux: meta.solar.ambient_lux,
            lamp_on: meta.solar.lamp_on,
            target_fps: default_target_fps(
                refs.physiology.sleep_stage,
                refs.brain.posture,
                refs.brain.action,
            ),
            days_together: meta.days_together,
        },
        breed: BreedSnapshot::from_profile_and_genome(refs.profile, refs.visual),
        cat: biomech_out.cat,
        drives: refs.physiology.to_snapshot(),
        room: refs.room.to_snapshot(
            refs.sensory.toy_active,
            refs.sensory.toy_x,
            refs.sensory.toy_y,
        ),
        audio: AudioSnapshot {
            purr_intensity: biomech_out.purr_intensity,
            solicitation_weight: biomech_out.solicitation_weight,
            breathing_phase: biomech_out.breathing_phase,
            vocal_event: VocalKind::None,
            vocal_seq: meta.vocal_seq,
            foley_event: FoleyKind::None,
            foley_seq: meta.foley_seq,
            audio_events: meta.audio_events,
            audio_event_count: meta.audio_event_count,
        },
        recap: RecapSnapshot {
            status_line,
            offline_summary: String::from(meta.offline_summary),
            warning_cue: String::from(refs.physiology.warning_cue()),
        },
    }
}

fn restore_components_from_payload(
    payload: &SavePayload,
) -> (
    BreedBehaviorProfile,
    CatVisualGenome,
    PhysiologyState,
    RoomState,
    BrainState,
) {
    let mut adopt_rng = Rng64::new(payload.adoption_seed);
    let profile = genome::adopt_profile(payload.breed_id, &mut adopt_rng);
    let visual = genome::breed_visual(payload.breed_id);
    let mut physiology =
        PhysiologyState::from_snapshot(&payload.drives, payload.sleep_stage, payload.routine_bins);
    physiology.gut_buffer_kcal = if payload.gut_buffer_kcal.is_finite() {
        payload.gut_buffer_kcal.clamp(0.0, 320.0)
    } else {
        0.0
    };
    physiology.wariness = if payload.wariness.is_finite() {
        payload.wariness.clamp(0.0, 1.0)
    } else {
        0.0
    };
    physiology.sulk_timer_s = if payload.sulk_timer_s.is_finite() {
        payload.sulk_timer_s.clamp(0.0, 180.0)
    } else {
        0.0
    };

    let room = RoomState {
        food_kind: payload.food_kind,
        food_fill: clamp_unit_or_default(payload.food_fill, 0.0),
        food_freshness: clamp_unit_or_default(payload.food_freshness, 0.0),
        bowl_shallow: payload.bowl_shallow,
        water_fill: clamp_unit_or_default(payload.water_fill, 0.8),
        water_separated: payload.water_separated,
        fountain_active: payload.fountain_active,
        lamp_mode: payload.lamp_mode,
        tray_tidy: clamp_unit_or_default(payload.tray_tidy, 0.9),
    };

    let mut brain = BrainState::new_at(
        payload.anchor,
        (
            clamp_unit_or_default(payload.cat_x, 0.50),
            clamp_unit_or_default(payload.cat_y, 0.68),
        ),
    );
    brain.posture = payload.posture;
    brain.intention = payload.intention;
    brain.ritual_phase = if matches!(
        payload.intention,
        IntentionKind::Sleep | IntentionKind::SunbeamNap
    ) {
        2
    } else {
        1
    };

    (profile, visual, physiology, room, brain)
}

fn dt_secs_to_ms(dt_secs: f32) -> u64 {
    let target = (dt_secs * 1_000.0).clamp(0.0, 250.0);
    let mut lo = 0_u16;
    let mut hi = 250_u16;
    while lo < hi {
        let mid = u16::midpoint(lo, hi);
        if f32::from(mid) + 0.5 <= target {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    u64::from(lo)
}

fn initial_anchor(solar: &SolarState) -> RoomAnchorId {
    if solar.sunbeam_warmth > SUNBEAM_ANCHOR_WARMTH {
        RoomAnchorId::SunbeamRug
    } else {
        RoomAnchorId::RoomCenter
    }
}

fn default_target_fps(stage: SleepStage, posture: PostureState, action: ActionClip) -> u32 {
    if matches!(stage, SleepStage::LightNrem | SleepStage::DeepRem) {
        15
    } else if action == ActionClip::None
        && matches!(posture, PostureState::Sit | PostureState::Loaf)
    {
        30
    } else {
        60
    }
}

fn effective_sunbeam_warmth(anchor: RoomAnchorId, solar_warmth: f32) -> f32 {
    if anchor == RoomAnchorId::SunbeamRug {
        solar_warmth
    } else {
        solar_warmth * 0.25
    }
}

fn sanitize_live_dt(dt_secs: f32) -> f32 {
    if dt_secs.is_finite() && dt_secs > 0.0 {
        dt_secs.min(MAX_LIVE_DT_SECS)
    } else {
        0.0
    }
}

fn sanitize_nonneg(value: f32) -> f32 {
    if value.is_finite() && value > 0.0 {
        value
    } else {
        0.0
    }
}

fn clamp_unit_or_default(value: f32, fallback: f32) -> f32 {
    if value.is_finite() {
        value.clamp(0.0, 1.0)
    } else if fallback.is_finite() {
        fallback.clamp(0.0, 1.0)
    } else {
        0.0
    }
}

fn wrap_hour(local_hour: f32) -> f32 {
    if !local_hour.is_finite() {
        return 12.0;
    }
    let wrapped = local_hour.rem_euclid(24.0);
    if wrapped >= 24.0 { 0.0 } else { wrapped }
}

fn local_hour_from_utc(now_utc_ms: u64, tz_offset_min: i16) -> f32 {
    const MS_PER_DAY_I32: i32 = 86_400_000;
    let utc_ms_in_day = i32::try_from(now_utc_ms % MS_PER_DAY_U64).unwrap_or_default();
    let clamped_tz = i32::from(tz_offset_min).clamp(-840, 840);
    let offset_ms = clamped_tz * MS_PER_MIN_I32;
    let local_ms_in_day = (utc_ms_in_day + offset_ms).rem_euclid(MS_PER_DAY_I32);
    let local_secs_in_day = u32::try_from(local_ms_in_day / 1_000).unwrap_or_default();
    let local_rem_ms = u16::try_from(local_ms_in_day % 1_000).unwrap_or_default();
    let hours_u16 = u16::try_from(local_secs_in_day / 3_600).unwrap_or_default();
    let rem_secs_u16 = u16::try_from(local_secs_in_day % 3_600).unwrap_or_default();
    wrap_hour(
        f32::from(hours_u16)
            + (f32::from(rem_secs_u16) + f32::from(local_rem_ms) / 1_000.0) / 3_600.0,
    )
}

fn secs_u64_to_f32_small(secs: u64) -> f32 {
    u16::try_from(secs).map_or(OFFLINE_BUCKET_SECS_F32, f32::from)
}

fn secs_to_hours_mod24(secs: u64) -> f32 {
    let mod_day = secs % SECS_PER_DAY;
    let hours_u16 = u16::try_from(mod_day / 3_600).unwrap_or_default();
    let rem_secs_u16 = u16::try_from(mod_day % 3_600).unwrap_or_default();
    f32::from(hours_u16) + f32::from(rem_secs_u16) / 3_600.0
}

fn days_from_sim_secs(total_sim_secs: u64) -> u32 {
    u32::try_from(total_sim_secs / SECS_PER_DAY).map_or(u32::MAX, |days| days.saturating_add(1))
}

fn record_food_activity(log: &mut OfflineActivityLog, kind: FoodKind) {
    match kind {
        FoodKind::DryKibble => log.ate_kibble = log.ate_kibble.saturating_add(1),
        FoodKind::Wet => log.ate_wet = log.ate_wet.saturating_add(1),
        FoodKind::Treat => log.ate_treat = log.ate_treat.saturating_add(1),
        FoodKind::None => {}
    }
}

fn record_bucket_activity(log: &mut OfflineActivityLog, outcome: &brain::OfflineBucketOutcome) {
    if outcome.intention == IntentionKind::SunbeamNap
        || (outcome.slept && outcome.anchor == RoomAnchorId::SunbeamRug)
    {
        log.sunbeam_naps = log.sunbeam_naps.saturating_add(1);
    } else if outcome.slept {
        log.cozy_naps = log.cozy_naps.saturating_add(1);
    }

    if outcome.intention == IntentionKind::WindowWatch {
        log.window_watches = log.window_watches.saturating_add(1);
    }
    if outcome.intention == IntentionKind::Groom {
        log.grooms = log.grooms.saturating_add(1);
    }
    if outcome.intention == IntentionKind::ScratchPost {
        log.scratches = log.scratches.saturating_add(1);
    } else if outcome.played {
        log.plays = log.plays.saturating_add(1);
    }
    if outcome.anchor == RoomAnchorId::CardboardBox {
        log.box_visits = log.box_visits.saturating_add(1);
    }
}

fn format_duration_label(elapsed_secs: u64) -> String {
    let mut out = String::new();
    if elapsed_secs >= SECS_PER_DAY {
        let days = elapsed_secs / SECS_PER_DAY;
        let rem_hours = (elapsed_secs % SECS_PER_DAY) / 3_600;
        if rem_hours > 0 {
            if write!(out, "{days}d {rem_hours}h").is_ok() {}
        } else if write!(out, "{days}d").is_ok() {
        }
    } else if elapsed_secs >= 3_600 {
        let hours = elapsed_secs / 3_600;
        if write!(out, "{hours}h").is_ok() {}
    } else if elapsed_secs >= 60 {
        let mins = elapsed_secs / 60;
        if write!(out, "{mins}m").is_ok() {}
    } else if write!(out, "{elapsed_secs}s").is_ok() {
    }
    out
}

fn format_offline_summary(elapsed_secs: u64, zero_guilt: bool, log: &OfflineActivityLog) -> String {
    let mut highlights: Vec<&'static str> = Vec::with_capacity(4);

    if log.sunbeam_naps > 0 {
        highlights.push("napped in the sunbeam");
    } else if log.cozy_naps > 0 {
        highlights.push("curled up for cozy naps");
    }

    if log.ate_kibble >= log.ate_wet && log.ate_kibble > 0 {
        highlights.push("nibbled kibble");
    } else if log.ate_wet > 0 {
        highlights.push("enjoyed her meal");
    } else if log.ate_treat > 0 {
        highlights.push("savored a treat");
    } else if log.drank_fountain > 0 {
        highlights.push("sipped from the fountain");
    } else if log.drank_still > 0 {
        highlights.push("drank cool water");
    }

    if highlights.len() < 3 && log.window_watches > 0 {
        highlights.push("watched the window");
    }
    if highlights.len() < 3 && log.box_visits > 0 {
        highlights.push("lounged in her cardboard box");
    }
    if highlights.len() < 3 && log.scratches > 0 {
        highlights.push("stretched at the scratching post");
    }
    if highlights.len() < 3 && log.grooms > 0 {
        highlights.push("tidied her coat");
    }
    if highlights.len() < 3 && log.plays > 0 {
        highlights.push("pounced around the room");
    }
    if highlights.is_empty() {
        highlights.push("rested calmly around the room");
    }

    let joined = highlights.join(", ");
    let duration = format_duration_label(elapsed_secs);

    if zero_guilt {
        format!(
            "Welcome back! While you were away ({duration}), she stayed cozy on her own — {joined}, and is happy to see you."
        )
    } else {
        format!("While you were away ({duration}): {joined}.")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const BASE_UTC_MS: u64 = 1_767_000_000_000;

    #[test]
    fn clock_override_and_actions_refresh_snapshot_immediately() {
        let mut sim = CatSimulation::new(BreedArchetypeId::OrangeMackerelTabby, BASE_UTC_MS, 0, 7);

        sim.set_clock_hour(13.0);
        let noon = sim.snapshot().time;
        assert!((noon.local_hour - 13.0).abs() < 1.0e-3);
        assert!(noon.sunbeam_warmth > 0.80);

        sim.set_clock_hour(2.0);
        let night = sim.snapshot().time;
        assert!((night.local_hour - 2.0).abs() < 1.0e-3);
        assert!(night.sunbeam_warmth < 0.01);
        assert!(night.lamp_on);

        sim.toggle_lamp();
        assert!(sim.snapshot().time.lamp_on);
        sim.toggle_lamp();
        assert!(!sim.snapshot().time.lamp_on);
        sim.toggle_lamp();
        assert!(sim.snapshot().time.lamp_on);

        sim.set_clock_hour(-1.0);
        let expected_live = local_hour_from_utc(BASE_UTC_MS, 0);
        assert!((sim.snapshot().time.local_hour - expected_live).abs() < 1.0e-3);

        sim.serve_food(FoodKind::DryKibble);
        assert_eq!(sim.snapshot().room.food_kind, FoodKind::DryKibble);
        assert!((sim.snapshot().room.food_fill - 1.0).abs() < 1.0e-5);

        let before_trust = sim.snapshot().drives.trust;
        sim.slow_blink();
        assert!(sim.snapshot().drives.trust > before_trust);

        let before_affection = sim.snapshot().drives.affection;
        sim.brush_stroke();
        assert!(sim.snapshot().drives.affection > before_affection);

        sim.toggle_water_placement();
        assert!(!sim.snapshot().room.water_separated);
        sim.toggle_bowl_style();
        assert!(!sim.snapshot().room.bowl_shallow);

        sim.set_toy(true, 0.55, 0.62, 0.40);
        assert!(sim.snapshot().room.toy_active);
        assert!((sim.snapshot().room.toy_x - 0.55).abs() < 1.0e-5);

        sim.set_breed(BreedArchetypeId::Siamese);
        assert_eq!(sim.snapshot().breed.id, BreedArchetypeId::Siamese);
        assert_eq!(sim.snapshot().cat.posture, PostureState::Sit);
    }

    #[test]
    fn live_ticks_advance_monotonic_audio_sequences_and_consume_resources() {
        let mut sim = CatSimulation::new(BreedArchetypeId::Siamese, BASE_UTC_MS, -480, 42);
        sim.set_clock_hour(7.5);
        sim.serve_food(FoodKind::Wet);
        let initial_food = sim.snapshot().room.food_fill;

        let mut prev_vocal_seq = 0_u32;
        let mut prev_foley_seq = 0_u32;

        for step in 0_u64..240 {
            let now_ms = BASE_UTC_MS + step * 100;
            sim.tick(0.1, now_ms);
            let audio = sim.snapshot().audio;
            assert!(audio.vocal_seq >= prev_vocal_seq);
            assert!(audio.foley_seq >= prev_foley_seq);
            if audio.vocal_event != VocalKind::None {
                assert!(audio.vocal_seq > prev_vocal_seq);
            }
            if audio.foley_event != FoleyKind::None {
                assert!(audio.foley_seq > prev_foley_seq);
            }
            prev_vocal_seq = audio.vocal_seq;
            prev_foley_seq = audio.foley_seq;
        }

        assert!(
            sim.snapshot().room.food_fill < initial_food,
            "cat should eat served food during live ticks"
        );
        assert!(
            prev_foley_seq > 0,
            "live walking and eating should emit sequenced foley events"
        );
        assert!(
            !sim.snapshot().audio.active_audio_events().is_empty(),
            "8-slot audio_events ring buffer must retain emitted events"
        );
    }

    #[test]
    fn pointer_petting_resets_idle_and_builds_overstimulation_on_belly() {
        let mut sim = CatSimulation::new(BreedArchetypeId::Calico, BASE_UTC_MS, 0, 99);
        sim.set_clock_hour(14.0);

        for step in 0_u64..80 {
            let now_ms = BASE_UTC_MS + step * 100;
            sim.set_pointer(0.50, 0.70, 1.4, true, PetZone::Belly);
            sim.tick(0.1, now_ms);
        }

        assert!(
            sim.snapshot().cat.overstim_stage >= 2,
            "fast belly petting should trigger warning stages"
        );
        assert!(
            !sim.snapshot().recap.warning_cue.is_empty(),
            "overstimulation should surface a non-empty warning cue"
        );
    }

    #[test]
    fn personality_never_rerolls_across_save_reload_and_welcome_home_triggers_after_absence() {
        let mut sim = CatSimulation::new(BreedArchetypeId::Ragdoll, BASE_UTC_MS, 0, 123_456);
        let original_profile = sim.behavior_profile();

        for _ in 0..120 {
            sim.step(0.1);
        }
        let saved = sim.export_save_bytes();
        let mut reloaded =
            CatSimulation::import_save_bytes(&saved, BASE_UTC_MS + 600_000).expect("reload save");
        let reloaded_profile = reloaded.behavior_profile();

        assert_eq!(
            original_profile.neuroticism.to_bits(),
            reloaded_profile.neuroticism.to_bits()
        );
        assert_eq!(
            original_profile.extraversion.to_bits(),
            reloaded_profile.extraversion.to_bits()
        );
        assert_eq!(
            original_profile.agreeableness.to_bits(),
            reloaded_profile.agreeableness.to_bits()
        );

        reloaded.step(0.1);
        assert!(
            reloaded.snapshot().cat.welcome_home_active,
            "absence > 5 min must trigger live welcome_home reunion"
        );
    }

    #[test]
    fn aversive_belly_petting_does_not_satisfy_social_need_and_v4_controls_work() {
        let mut sim = CatSimulation::new(BreedArchetypeId::SilverChinchilla, BASE_UTC_MS, 0, 777);
        sim.set_clock_hour(14.0);
        let social_start = sim.snapshot().drives.social_need;

        sim.set_pet_zone(PetZone::Belly, 0.50, -0.8, true);
        for _ in 0..30 {
            sim.step(0.1);
        }
        assert!(
            sim.snapshot().drives.social_need >= social_start - 1.0e-4,
            "aversive low-trust belly petting must not drop social_need"
        );
        sim.set_pet_zone(PetZone::None, 0.0, 1.0, false);

        sim.set_pointer_3d(0.45, 0.35, 0.80, true);
        sim.step(0.1);
        assert!(sim.snapshot().cat.eye_yaw.is_finite());

        assert!(sim.trigger_action(6));
        assert!(!sim.trigger_action(99));
        sim.call_to(0.75, 0.72);
        sim.step(0.1);
        assert!(sim.snapshot().cat.target_x.is_finite());
    }

    #[test]
    fn live_multi_hour_session_avoids_sunbeam_scratch_and_night_window_loops() {
        use std::collections::BTreeSet;

        let mut sim =
            CatSimulation::new(BreedArchetypeId::OrangeMackerelTabby, BASE_UTC_MS, 0, 2026);
        sim.set_clock_hour(13.0);
        sim.serve_food(FoodKind::DryKibble);

        let mut seen = BTreeSet::new();
        let mut sunbeam_entries = 0_u32;
        let mut scratch_entries = 0_u32;
        let mut prev_intent = sim.snapshot().cat.intention;
        for _ in 0..7_200 {
            sim.step(0.25);
            let cur = sim.snapshot().cat.intention;
            seen.insert(cur);
            if cur != prev_intent {
                if cur == IntentionKind::SunbeamNap {
                    sunbeam_entries += 1;
                }
                if cur == IntentionKind::ScratchPost {
                    scratch_entries += 1;
                }
                prev_intent = cur;
            }
        }
        assert!(
            sunbeam_entries <= 6,
            "30-min sunny live session must not loop SunbeamNap, got {sunbeam_entries}"
        );
        assert!(
            scratch_entries <= 6,
            "30-min live session must not spam ScratchPost, got {scratch_entries}"
        );
        assert!(
            seen.len() >= 3,
            "30-min live session should exhibit diverse intentions, saw {seen:?}"
        );

        sim.set_clock_hour(23.5);
        let mut night_window_ticks = 0_u32;
        for _ in 0..1_200 {
            sim.step(0.25);
            if sim.snapshot().cat.intention == IntentionKind::WindowWatch {
                night_window_ticks += 1;
            }
        }
        assert!(
            night_window_ticks < 600,
            "night WindowWatch must not trap cat at 23:30, ticks={night_window_ticks}"
        );
    }
}
