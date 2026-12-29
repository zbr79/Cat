#![forbid(unsafe_code)]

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
use crate::save::{MAX_OFFLINE_CATCHUP_SECS, SaveError, SavePayload};
use crate::types::{
    ActionClip, AudioSnapshot, BreedArchetypeId, BreedBehaviorProfile, BreedSnapshot,
    CatVisualGenome, FoleyKind, FoodKind, FrameSnapshot, IntentionKind, PetZone, PostureState,
    RecapSnapshot, Rng64, RoomAnchorId, SensoryInput, SleepStage, TimeSnapshot, VocalKind,
};

const MAX_LIVE_DT_SECS: f32 = 0.25;
const OFFLINE_BUCKET_SECS: u64 = 300;
const OFFLINE_BUCKET_SECS_F32: f32 = 300.0;
const ZERO_GUILT_THRESHOLD_SECS: u64 = 64_800;
const OFFLINE_SETTLE_STEPS: u32 = 240;
const OFFLINE_SETTLE_DT_SECS: f32 = 0.25;
const SECS_PER_DAY: u64 = 86_400;
const MS_PER_SEC: u64 = 1_000;
const MS_PER_DAY_U64: u64 = 86_400_000;
const MS_PER_DAY_I64: i64 = 86_400_000;
const MS_PER_MIN_I64: i64 = 60_000;
const SUNBEAM_ANCHOR_WARMTH: f32 = 0.25;

#[derive(Debug, Clone, Copy, Default)]
struct PendingCues {
    food_just_served: bool,
    slow_blink: bool,
    brush_boost: bool,
}

#[derive(Debug, Clone, Copy, Default)]
struct OfflineActivityLog {
    sunbeam_naps: u32,
    cozy_naps: u32,
    ate_kibble: u32,
    ate_wet: u32,
    ate_treat: u32,
    drank_fountain: u32,
    drank_still: u32,
    window_watches: u32,
    grooms: u32,
    scratches: u32,
    plays: u32,
    box_visits: u32,
}

struct StationaryRefs<'a> {
    profile: &'a BreedBehaviorProfile,
    visual: &'a CatVisualGenome,
    room: &'a RoomState,
    physiology: &'a PhysiologyState,
    brain: &'a BrainState,
    sensory: &'a SensoryInput,
}

struct StationaryMeta<'a> {
    local_hour: f32,
    solar: SolarState,
    days_together: u32,
    vocal_seq: u32,
    foley_seq: u32,
    offline_summary: &'a str,
}

/// Complete deterministic feline companion simulation integrating genome, room, physiology, brain, biomechanics, and persistence.
#[derive(Debug, Clone)]
pub struct CatSimulation {
    profile: BreedBehaviorProfile,
    visual: CatVisualGenome,
    room: RoomState,
    physiology: PhysiologyState,
    brain: BrainState,
    biomech: BiomechState,
    sensory: SensoryInput,
    rng: Rng64,
    last_utc_ms: u64,
    tz_offset_min: i16,
    clock_override_hour: Option<f32>,
    total_sim_secs: u64,
    sub_sec_accum: f32,
    days_together: u32,
    idle_user_secs: f32,
    vocal_seq: u32,
    foley_seq: u32,
    offline_summary: String,
    pending: PendingCues,
    snapshot: FrameSnapshot,
}

impl CatSimulation {
    /// Creates a new companion simulation for `breed_id` anchored to `now_utc_ms`, `tz_offset_min`, and deterministic `seed`.
    #[must_use]
    pub fn new(breed_id: BreedArchetypeId, now_utc_ms: u64, tz_offset_min: i16, seed: u64) -> Self {
        let mut rng = Rng64::new(seed);
        let profile = genome::adopt_profile(breed_id, &mut rng);
        let visual = genome::breed_visual(breed_id);
        let room = RoomState::new_default();
        let physiology = PhysiologyState::new_adopted(&profile);
        let local_hour = local_hour_from_utc(now_utc_ms, tz_offset_min);
        let solar = room.compute_solar(local_hour);
        let start_anchor = initial_anchor(&solar);
        let start_pos = room.anchor_pos(start_anchor, &solar);
        let brain = BrainState::new_at(start_anchor, start_pos);
        let mut biomech = BiomechState::new();
        let sensory = SensoryInput::default();
        let refs = StationaryRefs {
            profile: &profile,
            visual: &visual,
            room: &room,
            physiology: &physiology,
            brain: &brain,
            sensory: &sensory,
        };
        let meta = StationaryMeta {
            local_hour,
            solar,
            days_together: 1,
            vocal_seq: 0,
            foley_seq: 0,
            offline_summary: "",
        };
        let snapshot = build_stationary_snapshot(&refs, &mut biomech, &mut rng, &meta);

        Self {
            profile,
            visual,
            room,
            physiology,
            brain,
            biomech,
            sensory,
            rng,
            last_utc_ms: now_utc_ms,
            tz_offset_min,
            clock_override_hour: None,
            total_sim_secs: 0,
            sub_sec_accum: 0.0,
            days_together: 1,
            idle_user_secs: 0.0,
            vocal_seq: 0,
            foley_seq: 0,
            offline_summary: String::new(),
            pending: PendingCues::default(),
            snapshot,
        }
    }

    /// Switches the active companion to `breed_id`, updating behavior and coat genomes and resetting posture and status cleanly.
    pub fn set_breed(&mut self, breed_id: BreedArchetypeId) {
        self.profile = genome::adopt_profile(breed_id, &mut self.rng);
        self.visual = genome::breed_visual(breed_id);
        self.physiology.stimulation_load = 0.0;
        self.physiology.sleep_stage = SleepStage::Awake;
        self.physiology.sleep_cycle_secs = 0.0;
        self.pending = PendingCues::default();

        let local_hour = self.effective_local_hour(self.last_utc_ms);
        let solar = self.room.compute_solar(local_hour);
        let anchor = initial_anchor(&solar);
        let pos = self.room.anchor_pos(anchor, &solar);
        self.brain = BrainState::new_at(anchor, pos);
        self.biomech = BiomechState::new();
        self.idle_user_secs = 0.0;

        let refs = StationaryRefs {
            profile: &self.profile,
            visual: &self.visual,
            room: &self.room,
            physiology: &self.physiology,
            brain: &self.brain,
            sensory: &self.sensory,
        };
        let meta = StationaryMeta {
            local_hour,
            solar,
            days_together: self.days_together,
            vocal_seq: self.vocal_seq,
            foley_seq: self.foley_seq,
            offline_summary: &self.offline_summary,
        };
        self.snapshot = build_stationary_snapshot(&refs, &mut self.biomech, &mut self.rng, &meta);
    }

    /// Advances the live simulation by `dt_secs` at wall-clock timestamp `now_utc_ms` and refreshes the cached `FrameSnapshot`.
    pub fn tick(&mut self, dt_secs: f32, now_utc_ms: u64) {
        self.last_utc_ms = now_utc_ms;
        let dt = sanitize_live_dt(dt_secs);

        self.sub_sec_accum += dt;
        while self.sub_sec_accum >= 1.0 {
            self.sub_sec_accum -= 1.0;
            self.total_sim_secs = self.total_sim_secs.saturating_add(1);
        }
        self.days_together = self
            .days_together
            .max(days_from_sim_secs(self.total_sim_secs));

        if self.sensory.petting || self.sensory.toy_active || self.sensory.pointer_speed > 0.01 {
            self.idle_user_secs = 0.0;
        } else {
            self.idle_user_secs = (self.idle_user_secs + dt).min(86_400.0);
        }

        let local_hour = self.effective_local_hour(now_utc_ms);
        self.step_live_core(dt, local_hour);
    }

    /// Advances offline elapsed time in deterministic 5-minute macro-ticks, enforces the Zero-Guilt floor at 18h+, settles for 60s, and writes an `offline_summary`.
    pub fn advance_offline_secs(&mut self, elapsed_secs: u64) {
        if elapsed_secs == 0 {
            return;
        }
        let simulated_secs = elapsed_secs.min(MAX_OFFLINE_CATCHUP_SECS);
        let zero_guilt = elapsed_secs >= ZERO_GUILT_THRESHOLD_SECS;
        self.run_offline_catchup(elapsed_secs, simulated_secs, zero_guilt);
    }

    /// Locks the circadian clock to `hour_0_to_24` when `>= 0.0`, or restores live wall-clock time when `< 0.0`, immediately refreshing the snapshot.
    pub fn set_clock_hour(&mut self, hour_0_to_24: f32) {
        if !hour_0_to_24.is_finite() || hour_0_to_24 < 0.0 {
            self.clock_override_hour = None;
        } else {
            self.clock_override_hour = Some(wrap_hour(hour_0_to_24));
        }
        self.refresh_snapshot_lightweight();
    }

    /// Serves a fresh bowl of `kind` and alerts the companion when edible food is offered.
    pub fn serve_food(&mut self, kind: FoodKind) {
        self.room.serve_food(kind);
        if kind != FoodKind::None {
            self.pending.food_just_served = true;
        }
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Refills the water station to full capacity and restores fountain flow.
    pub fn refresh_water(&mut self) {
        self.room.refresh_water();
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Toggles the water station between separated placement and beside the food mat.
    pub fn toggle_water_placement(&mut self) {
        self.room.toggle_water_placement();
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Toggles the food dish between whisker-friendly shallow and deep styles.
    pub fn toggle_bowl_style(&mut self) {
        self.room.toggle_bowl_style();
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Cycles the table lamp through `Auto`, `ForceOn`, and `ForceOff`.
    pub fn toggle_lamp(&mut self) {
        self.room.toggle_lamp();
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Sends an affiliative caregiver slow-blink cue to lift trust and invite a warm response.
    pub fn slow_blink(&mut self) {
        self.physiology.apply_slow_blink(&self.profile);
        self.pending.slow_blink = true;
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Applies a gentle coat-brushing stroke to boost affection, gloss, and relaxation.
    pub fn brush_stroke(&mut self) {
        self.physiology.apply_brush();
        self.pending.brush_boost = true;
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Cleans the litter tray back to full tidiness.
    pub fn tidy_tray(&mut self) {
        self.room.tidy_tray();
        self.idle_user_secs = 0.0;
        self.refresh_snapshot_lightweight();
    }

    /// Updates feather-wand toy activity, normalized coordinates, and movement speed.
    pub fn set_toy(&mut self, active: bool, x_norm: f32, y_norm: f32, speed: f32) {
        self.sensory.toy_active = active;
        self.sensory.toy_x = clamp_unit_or_default(x_norm, self.sensory.toy_x);
        self.sensory.toy_y = clamp_unit_or_default(y_norm, self.sensory.toy_y);
        self.sensory.toy_speed = sanitize_nonneg(speed);
        if active || self.sensory.toy_speed > 0.01 {
            self.idle_user_secs = 0.0;
        }
        self.refresh_snapshot_lightweight();
    }

    /// Updates pointer position, speed, petting state, and target anatomical `PetZone`.
    pub fn set_pointer(
        &mut self,
        x_norm: f32,
        y_norm: f32,
        speed: f32,
        petting: bool,
        zone: PetZone,
    ) {
        let nx = clamp_unit_or_default(x_norm, self.sensory.pointer_x);
        let ny = clamp_unit_or_default(y_norm, self.sensory.pointer_y);
        let spd = sanitize_nonneg(speed);
        let moved = (nx - self.sensory.pointer_x).abs() > 1.0e-4
            || (ny - self.sensory.pointer_y).abs() > 1.0e-4;
        if moved || spd > 0.01 || petting {
            self.idle_user_secs = 0.0;
        }
        self.sensory.pointer_x = nx;
        self.sensory.pointer_y = ny;
        self.sensory.pointer_speed = spd;
        self.sensory.petting = petting;
        self.sensory.pet_zone = zone;
    }

    /// Returns the latest cached `FrameSnapshot`.
    #[must_use]
    pub const fn snapshot(&self) -> &FrameSnapshot {
        &self.snapshot
    }

    /// Serializes the latest cached `FrameSnapshot` to UTF-8 JSON.
    #[must_use]
    pub fn snapshot_json(&self) -> String {
        save::snapshot_to_json(&self.snapshot)
    }

    /// Encodes the full persistent companion state into the `CAT0` binary save format.
    #[must_use]
    pub fn export_save_bytes(&self) -> Vec<u8> {
        let payload = SavePayload {
            breed_id: self.profile.id,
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
        };
        save::encode_cat0(&payload)
    }

    /// Decodes a `CAT0` binary save, restores simulation state, and automatically runs offline catch-up to `now_utc_ms`.
    pub fn import_save_bytes(bytes: &[u8], now_utc_ms: u64) -> Result<Self, SaveError> {
        let payload = save::decode_cat0(bytes)?;
        let mut rng = Rng64::new(payload.rng_seed);
        let mut profile_rng = Rng64::new(payload.rng_seed);
        let profile = genome::adopt_profile(payload.breed_id, &mut profile_rng);
        let visual = genome::breed_visual(payload.breed_id);

        let room = RoomState {
            food_kind: payload.food_kind,
            food_fill: clamp_unit_or_default(payload.food_fill, 0.0),
            food_freshness: clamp_unit_or_default(payload.food_freshness, 0.0),
            bowl_shallow: payload.bowl_shallow,
            water_fill: clamp_unit_or_default(payload.water_fill, 0.0),
            water_separated: payload.water_separated,
            fountain_active: payload.fountain_active,
            lamp_mode: payload.lamp_mode,
            tray_tidy: clamp_unit_or_default(payload.tray_tidy, 0.92),
        };
        let physiology = PhysiologyState::from_snapshot(
            &payload.drives,
            payload.sleep_stage,
            payload.routine_bins,
        );
        let cat_x = clamp_unit_or_default(payload.cat_x, 0.48);
        let cat_y = clamp_unit_or_default(payload.cat_y, 0.70);
        let mut brain = BrainState::new_at(payload.anchor, (cat_x, cat_y));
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
        let mut biomech = BiomechState::new();
        let sensory = SensoryInput::default();
        let days_together = payload
            .days_together
            .max(days_from_sim_secs(payload.total_sim_secs));

        let restore_hour = local_hour_from_utc(payload.last_utc_ms, payload.tz_offset_min);
        let restore_solar = room.compute_solar(restore_hour);
        let refs = StationaryRefs {
            profile: &profile,
            visual: &visual,
            room: &room,
            physiology: &physiology,
            brain: &brain,
            sensory: &sensory,
        };
        let meta = StationaryMeta {
            local_hour: restore_hour,
            solar: restore_solar,
            days_together,
            vocal_seq: 0,
            foley_seq: 0,
            offline_summary: "",
        };
        let snapshot = build_stationary_snapshot(&refs, &mut biomech, &mut rng, &meta);

        let mut sim = Self {
            profile,
            visual,
            room,
            physiology,
            brain,
            biomech,
            sensory,
            rng,
            last_utc_ms: payload.last_utc_ms,
            tz_offset_min: payload.tz_offset_min,
            clock_override_hour: None,
            total_sim_secs: payload.total_sim_secs,
            sub_sec_accum: 0.0,
            days_together,
            idle_user_secs: 0.0,
            vocal_seq: 0,
            foley_seq: 0,
            offline_summary: String::new(),
            pending: PendingCues::default(),
            snapshot,
        };

        let (clamped_secs, triggered_zero_guilt) =
            save::safe_offline_delta_secs(payload.last_utc_ms, now_utc_ms);
        let raw_delta_secs = now_utc_ms.saturating_sub(payload.last_utc_ms) / MS_PER_SEC;
        if clamped_secs > 0 {
            sim.run_offline_catchup(raw_delta_secs, clamped_secs, triggered_zero_guilt);
            sim.last_utc_ms = now_utc_ms;
            sim.refresh_snapshot_lightweight();
        } else if now_utc_ms > sim.last_utc_ms {
            sim.last_utc_ms = now_utc_ms;
            sim.refresh_snapshot_lightweight();
        }

        Ok(sim)
    }

    fn effective_local_hour(&self, utc_ms: u64) -> f32 {
        match self.clock_override_hour {
            Some(hour) => wrap_hour(hour),
            None => local_hour_from_utc(utc_ms, self.tz_offset_min),
        }
    }

    fn step_live_core(&mut self, dt: f32, local_hour: f32) {
        self.room.step(dt);
        let solar = self.room.compute_solar(local_hour);

        if self.sensory.petting && self.sensory.pet_zone != PetZone::None && dt > 0.0 {
            let _ = self.physiology.apply_pet(
                dt,
                self.sensory.pet_zone,
                self.sensory.pointer_speed,
                &self.profile,
            );
        }

        let cues = mem::take(&mut self.pending);
        let brain_out = self.step_brain_live(dt, local_hour, &solar, cues);
        self.apply_live_consumption(&brain_out, local_hour);

        let physio_ctx = PhysioStepCtx {
            dt_secs: dt,
            local_hour,
            is_sleeping: brain_out.is_sleeping,
            is_grooming: brain_out.is_grooming,
            is_playing: brain_out.is_playing,
            is_social: brain_out.is_social || self.sensory.petting,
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
            food_just_served: cues.food_just_served,
            slow_blink_received: cues.slow_blink,
            idle_user_secs: self.idle_user_secs,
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
            sensory: self.sensory,
            slow_blink_trigger: cues.slow_blink,
            brush_boost: cues.brush_boost,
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
        if brain_out.vocal_event != VocalKind::None {
            self.vocal_seq = self.vocal_seq.saturating_add(1);
        }
        if brain_out.foley_event != FoleyKind::None {
            self.foley_seq = self.foley_seq.saturating_add(1);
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
        self.brain.action = ActionClip::None;
        self.pending = PendingCues::default();

        let calm_sensory = SensoryInput {
            pointer_x: self.sensory.pointer_x,
            pointer_y: self.sensory.pointer_y,
            pointer_speed: 0.0,
            petting: false,
            pet_zone: PetZone::None,
            toy_active: false,
            toy_x: self.sensory.toy_x,
            toy_y: self.sensory.toy_y,
            toy_speed: 0.0,
        };

        let biomech_input = BiomechInput {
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
            sensory: calm_sensory,
            slow_blink_trigger: false,
            brush_boost: false,
        };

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
            },
            recap: RecapSnapshot {
                status_line,
                offline_summary: self.offline_summary.clone(),
                warning_cue: String::from(self.physiology.warning_cue()),
            },
        };
        self.idle_user_secs = 0.0;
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
        self.snapshot.recap.warning_cue = String::from(self.physiology.warning_cue());
        self.snapshot.recap.offline_summary = self.offline_summary.clone();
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
        },
        recap: RecapSnapshot {
            status_line,
            offline_summary: String::from(meta.offline_summary),
            warning_cue: String::from(refs.physiology.warning_cue()),
        },
    }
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
    let utc_ms_in_day = i64::try_from(now_utc_ms % MS_PER_DAY_U64).unwrap_or_default();
    let offset_ms = i64::from(tz_offset_min).saturating_mul(MS_PER_MIN_I64);
    let local_ms_in_day = (utc_ms_in_day + offset_ms).rem_euclid(MS_PER_DAY_I64);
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
}
