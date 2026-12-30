use std::f32::consts::{LN_2, TAU};

use crate::types::{BreedBehaviorProfile, DrivesSnapshot, FoodKind, PetZone, QuirkTag, SleepStage};

const ROUTINE_BIN_COUNT: usize = 48;
const ROUTINE_BIN_COUNT_F32: f32 = 48.0;
const ROUTINE_UNIFORM_INIT: f32 = 1.0 / ROUTINE_BIN_COUNT_F32;
const ROUTINE_KAPPA: f32 = 18.0;
const ROUTINE_TAU_SECS: f32 = 14.0 * 86_400.0;
const ROUTINE_LEAD_HOURS: f32 = 25.0 / 60.0;

const R_KCAL_PER_SEC: f32 = 225.0 / 86_400.0;
const D_REF_KCAL: f32 = 160.0;
const TAU_DIG_SECS: f32 = 600.0;

const R_H2O_ML_PER_SEC: f32 = 200.0 / 86_400.0;
const D_H2O_REF_ML: f32 = 180.0;

const SLEEP_U_A: f32 = 1.0;
const SLEEP_L_A: f32 = 0.05;
const SLEEP_TAU_RISE_SECS: f32 = 7_920.0;
const SLEEP_TAU_NREM_SECS: f32 = 9_200.0;
const SLEEP_TAU_REM_SECS: f32 = 32_000.0;
const NREM_DURATION_SECS: f32 = 1_500.0;
const REM_DURATION_SECS: f32 = 360.0;
const SLEEP_CYCLE_TOTAL_SECS: f32 = NREM_DURATION_SECS + REM_DURATION_SECS;

const K_PRED_BASE: f32 = 0.04 / 3_600.0;
const K_PRED_CREP: f32 = 0.22 / 3_600.0;
const K_PLAY_DECAY: f32 = 1.0 / 240.0;

const K_SOCIAL_BUILD: f32 = 0.14 / 3_600.0;
const K_SOCIAL_SATISFY: f32 = 1.0 / 180.0;

const K_GROOM_BUILD: f32 = 0.10 / 3_600.0;
const K_GROOM_LICK: f32 = 1.0 / 120.0;

const STIM_HALF_LIFE_SECS: f32 = 55.0;
const TAU_AFFECT_SECS: f32 = 6.0;

const WET_HYDRATION_DECAY: f32 = 1.203_972_8;
const DRY_HYDRATION_DECAY: f32 = 0.029_6;
const TREAT_HYDRATION_DECAY: f32 = 0.22;

const BASE_PET_STIM_RATE: f32 = 0.075;
const HIGH_TRUST_SENSITIVE_GATE: f32 = 0.85;

const ZERO_GUILT_MAX_HUNGER: f32 = 0.72;
const ZERO_GUILT_MAX_THIRST: f32 = 0.65;
const ZERO_GUILT_MIN_TRUST: f32 = 0.15;

const ENTER_OVERSTIM_THRESHOLDS: [f32; 6] = [0.45, 0.58, 0.68, 0.78, 0.87, 0.94];
const EXIT_OVERSTIM_THRESHOLDS: [f32; 6] = [0.40, 0.53, 0.63, 0.73, 0.82, 0.89];
const WARINESS_TAU_SECS: f32 = 300.0;

/// Per-tick environmental and behavioral context passed into [`PhysiologyState::step`].
// ALLOW-GATE: PhysioStepCtx mirrors the required six boolean step flags in the physiology API contract.
#[allow(clippy::struct_excessive_bools)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PhysioStepCtx {
    pub dt_secs: f32,
    pub local_hour: f32,
    pub is_sleeping: bool,
    pub is_grooming: bool,
    pub is_playing: bool,
    pub is_social: bool,
    pub sunbeam_warmth: f32,
    pub water_separated: bool,
    pub bowl_shallow: bool,
    pub tray_tidy: f32,
}

/// Homeostatic drives, affective circumplex, bond, sleep cycle, gut lag, sulk/wariness, and learned meal routine.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PhysiologyState {
    pub hunger: f32,
    pub thirst: f32,
    pub sleep_pressure: f32,
    pub predatory_energy: f32,
    pub social_need: f32,
    pub grooming_need: f32,
    pub stimulation_load: f32,
    pub valence: f32,
    pub arousal: f32,
    pub trust: f32,
    pub affection: f32,
    pub sleep_stage: SleepStage,
    pub sleep_cycle_secs: f32,
    pub gut_buffer_kcal: f32,
    pub routine_bins: [f32; ROUTINE_BIN_COUNT],
    pub wariness: f32,
    pub sulk_timer_s: f32,
    pub overstim_stage_latched: u8,
}

impl PhysiologyState {
    /// Initializes a healthy newly adopted cat calibrated to `profile`.
    #[must_use]
    pub fn new_adopted(profile: &BreedBehaviorProfile) -> Self {
        let agreeableness = clamp_unit(profile.agreeableness);
        let neuroticism = clamp_unit(profile.neuroticism);
        let extraversion = clamp_unit(profile.extraversion);
        let init_trust = clamp_finite(profile.init_trust, 0.15, 0.55, 0.28);

        Self {
            hunger: 0.35,
            thirst: 0.25,
            sleep_pressure: 0.30,
            predatory_energy: (0.22 + 0.16 * extraversion).clamp(0.0, 1.0),
            social_need: (0.18 + 0.14 * agreeableness).clamp(0.0, 1.0),
            grooming_need: 0.20,
            stimulation_load: 0.0,
            valence: (0.18 + 0.10 * (agreeableness - neuroticism)).clamp(-1.0, 1.0),
            arousal: (0.28 + 0.12 * extraversion + 0.06 * neuroticism).clamp(0.0, 1.0),
            trust: init_trust,
            affection: (0.22 + 0.03 * (agreeableness - 0.5)).clamp(0.18, 0.26),
            sleep_stage: SleepStage::Awake,
            sleep_cycle_secs: 0.0,
            gut_buffer_kcal: 0.0,
            routine_bins: [ROUTINE_UNIFORM_INIT; ROUTINE_BIN_COUNT],
            wariness: 0.0,
            sulk_timer_s: 0.0,
            overstim_stage_latched: 0,
        }
    }

    /// Computes bimodal dawn (~06:30) and dusk (~19:30) crepuscular drive blended with learned meal peaks.
    #[must_use]
    pub fn crepuscular_drive(local_hour: f32, routine_bins: &[f32; 48]) -> f32 {
        let hour = wrap_hour(local_hour);
        let theta = hour * (TAU / 24.0);
        let phi_dawn = 6.5 * (TAU / 24.0);
        let phi_dusk = 19.5 * (TAU / 24.0);

        let dawn_lobe = (3.2 * ((theta - phi_dawn).cos() - 1.0)).exp();
        let dusk_lobe = (2.8 * ((theta - phi_dusk).cos() - 1.0)).exp();
        let base_wave = 0.08 + 0.68 * dawn_lobe + 0.74 * dusk_lobe;

        let routine_boost = sample_routine_boost(hour, routine_bins);
        (base_wave + 0.24 * routine_boost).clamp(0.0, 1.0)
    }

    /// Computes meal anticipation (`0.0..=1.0`) wired to learned `routine_bins` with a gentle dawn/dusk fallback prior.
    #[must_use]
    pub fn meal_window_anticipation(
        local_hour: f32,
        routine_bins: &[f32; 48],
        food_clock: bool,
    ) -> f32 {
        let hour = wrap_hour(local_hour);
        let dawn_dist = circular_hour_distance(hour, 7.5);
        let dusk_dist = circular_hour_distance(hour, 19.0);
        let nearest = dawn_dist.min(dusk_dist);
        let width = if food_clock { 2.1 } else { 1.4 };
        let bell = (-(nearest * nearest) / (2.0 * width * width)).exp();
        let prior_floor = if food_clock { 0.34 } else { 0.24 };
        let fallback_prior = (prior_floor + (1.0 - prior_floor) * bell).clamp(0.0, 1.0);

        let mut excess_mass = 0.0_f32;
        for &bin in routine_bins {
            if bin.is_finite() && bin > ROUTINE_UNIFORM_INIT {
                excess_mass += bin - ROUTINE_UNIFORM_INIT;
            }
        }
        let learned_weight = (excess_mass / 0.85).clamp(0.0, 1.0);
        if learned_weight <= 1.0e-4 {
            return fallback_prior;
        }

        let lead_hours = if food_clock { 0.65 } else { ROUTINE_LEAD_HOURS };
        let total: f32 = routine_bins
            .iter()
            .copied()
            .filter(|v| v.is_finite() && *v > 0.0)
            .sum();
        let learned_score = if total <= 1.0e-6 {
            0.0
        } else {
            let mean = total / ROUTINE_BIN_COUNT_F32;
            let now_density = sample_circular_bins(routine_bins, hour);
            let lead_density = sample_circular_bins(routine_bins, hour + lead_hours);
            let blended = 0.45 * now_density + 0.55 * lead_density;
            let ratio_above = ((blended / mean) - 0.85).max(0.0);
            let floor = if food_clock { 0.16 } else { 0.08 };
            (floor + (1.0 - floor) * (ratio_above / 3.2).clamp(0.0, 1.0)).clamp(0.0, 1.0)
        };

        (fallback_prior * (1.0 - learned_weight) + learned_score * learned_weight).clamp(0.0, 1.0)
    }

    /// Advances all homeostatic ODEs, ultradian sleep cycling, sulk/wariness decay, and affective tracking by `ctx.dt_secs`.
    pub fn step(&mut self, ctx: &PhysioStepCtx, profile: &BreedBehaviorProfile) {
        if !ctx.dt_secs.is_finite() || ctx.dt_secs <= 0.0 {
            return;
        }
        let dt = ctx.dt_secs;
        let hour = wrap_hour(ctx.local_hour);
        let sunbeam_warmth = clamp_unit(ctx.sunbeam_warmth);
        let tray_tidy = clamp_unit(ctx.tray_tidy);
        let agreeableness = clamp_unit(profile.agreeableness);
        let extraversion = clamp_unit(profile.extraversion);
        let groom_mul = clamp_finite(profile.grooming_freq_mul, 0.75, 2.0, 1.0);

        let crepuscular = Self::crepuscular_drive(hour, &self.routine_bins);
        let circ_c = ((crepuscular - 0.43) * 1.8).clamp(-1.0, 1.0);

        self.step_caloric_hunger(dt, ctx);
        self.step_thirst(dt, ctx, sunbeam_warmth);
        self.step_stimulation_and_routine(dt, ctx.is_grooming);
        self.step_sleep(dt, ctx, sunbeam_warmth, extraversion, circ_c);
        self.step_secondary_drives(
            dt,
            ctx,
            crepuscular,
            extraversion,
            agreeableness,
            groom_mul,
            tray_tidy,
        );
        self.step_affect(dt, ctx, profile, crepuscular, sunbeam_warmth, tray_tidy);
    }

    /// Applies a meal or treat with diet moisture coupling, gut lag buffering, bowl ergonomics, and KDE routine logging.
    pub fn apply_meal(
        &mut self,
        kind: FoodKind,
        portion: f32,
        bowl_shallow: bool,
        local_hour: f32,
    ) {
        if matches!(kind, FoodKind::None) || !portion.is_finite() || portion <= 0.0 {
            return;
        }
        let p = portion.clamp(0.0, 2.0);
        let hour = wrap_hour(local_hour);

        match kind {
            FoodKind::None => {}
            FoodKind::Wet => {
                self.hunger = (self.hunger - 0.28 * p).clamp(0.0, 1.0);
                self.gut_buffer_kcal = (self.gut_buffer_kcal + 75.2 * p).min(320.0);
                self.thirst = (self.thirst * (-WET_HYDRATION_DECAY * p).exp()).clamp(0.0, 1.0);
                self.trust = (self.trust + 0.015 * p).clamp(0.0, 1.0);
                self.affection = (self.affection + 0.012 * p).clamp(0.0, 1.0);
                self.grooming_need = (self.grooming_need + 0.28 * p).clamp(0.0, 1.0);
                self.apply_bowl_ergonomics(bowl_shallow, p, 1.0);
                deposit_routine_kde(&mut self.routine_bins, hour, p);
            }
            FoodKind::DryKibble => {
                self.hunger = (self.hunger - 0.28 * p).clamp(0.0, 1.0);
                self.gut_buffer_kcal = (self.gut_buffer_kcal + 75.2 * p).min(320.0);
                self.thirst = (self.thirst * (-DRY_HYDRATION_DECAY * p).exp()).clamp(0.0, 1.0);
                self.trust = (self.trust + 0.015 * p).clamp(0.0, 1.0);
                self.affection = (self.affection + 0.012 * p).clamp(0.0, 1.0);
                self.grooming_need = (self.grooming_need + 0.28 * p).clamp(0.0, 1.0);
                self.apply_bowl_ergonomics(bowl_shallow, p, 1.0);
                deposit_routine_kde(&mut self.routine_bins, hour, p);
            }
            FoodKind::Treat => {
                self.hunger = (self.hunger - 0.06 * p).clamp(0.0, 1.0);
                self.gut_buffer_kcal = (self.gut_buffer_kcal + 10.0 * p).min(320.0);
                self.thirst = (self.thirst * (-TREAT_HYDRATION_DECAY * p).exp()).clamp(0.0, 1.0);
                self.trust = (self.trust + 0.045 * p).clamp(0.0, 1.0);
                self.affection = (self.affection + 0.065 * p).clamp(0.0, 1.0);
                self.valence = (self.valence + 0.16 * p).clamp(-1.0, 1.0);
                self.grooming_need = (self.grooming_need + 0.10 * p).clamp(0.0, 1.0);
                self.wariness = (self.wariness * 0.65).clamp(0.0, 1.0);
                self.sulk_timer_s = (self.sulk_timer_s * 0.50).max(0.0);
                self.apply_bowl_ergonomics(bowl_shallow, p, 0.35);
                deposit_routine_kde(&mut self.routine_bins, hour, 0.4 * p);
            }
        }
    }

    /// Drains thirst with higher satisfaction when water is separated from food or flowing via a fountain.
    pub fn apply_drink(&mut self, amount: f32, water_separated: bool, fountain_active: bool) {
        if !amount.is_finite() || amount <= 0.0 {
            return;
        }
        let amt = amount.clamp(0.0, 2.0);
        let sep_mult = if water_separated { 1.00 } else { 0.62 };
        let flow_mult = if fountain_active { 1.25 } else { 1.00 };
        let drain = 0.55 * amt * sep_mult * flow_mult;
        self.thirst = (self.thirst - drain).clamp(0.0, 1.0);

        let valence_delta = match (water_separated, fountain_active) {
            (true, true) => 0.06 * amt,
            (true, false) | (false, true) => 0.03 * amt,
            (false, false) => -0.01 * amt,
        };
        self.valence = (self.valence + valence_delta).clamp(-1.0, 1.0);
    }

    /// Applies tactile petting at `zone` and `speed` assuming with-fur stroke alignment (`dir_dot = 1.0`).
    pub fn apply_pet(
        &mut self,
        dt_secs: f32,
        zone: PetZone,
        speed: f32,
        profile: &BreedBehaviorProfile,
    ) -> u8 {
        self.apply_pet_directed(dt_secs, zone, speed, 1.0, profile)
    }

    /// Applies tactile petting across all 10 anatomical zones with stroke direction alignment (`dir_dot` in `-1..=1`).
    pub fn apply_pet_directed(
        &mut self,
        dt_secs: f32,
        zone: PetZone,
        speed: f32,
        dir_dot: f32,
        profile: &BreedBehaviorProfile,
    ) -> u8 {
        if !dt_secs.is_finite() || dt_secs <= 0.0 || matches!(zone, PetZone::None) {
            return self.overstim_stage();
        }
        let dt = dt_secs.clamp(0.0, 10.0);
        let spd = if speed.is_finite() && speed > 0.0 {
            speed
        } else {
            0.0
        };
        let align = if dir_dot.is_finite() {
            dir_dot.clamp(-1.0, 1.0)
        } else {
            1.0
        };
        let agreeableness = clamp_unit(profile.agreeableness);
        let neuroticism = clamp_unit(profile.neuroticism);
        let prev_stage = self.overstim_stage();
        let belly_gate = clamp_finite(
            profile.belly_trust_gate,
            0.45,
            0.95,
            HIGH_TRUST_SENSITIVE_GATE,
        );
        let overstim_breed_mul = clamp_finite(profile.overstim_rate_mul, 0.45, 1.45, 1.0);
        let trust_breed_mul = clamp_finite(profile.trust_gain_mul, 0.60, 1.40, 1.0);

        let has_gentle_boundary = profile.quirks.contains(&QuirkTag::GentleBoundary);
        let boundary_mult = if has_gentle_boundary { 1.15 } else { 1.0 };
        let stim_personality = (1.35 - 0.65 * agreeableness) * boundary_mult * overstim_breed_mul;
        let trust_personality = (1.20 - 0.50 * neuroticism) * trust_breed_mul;

        let excess_speed = (spd - 0.35).max(0.0);
        let speed_mult = (1.0 + 1.8 * excess_speed * excess_speed).min(8.0);
        let against_fur = align < -0.25 && spd > 0.08;
        let grain_mult = if against_fur {
            if zone == PetZone::Chin { 1.15 } else { 2.35 }
        } else if align < 0.30 && spd > 0.08 {
            1.30
        } else {
            1.0
        };
        let zone_gain = zone_stim_gain(zone, self.trust, belly_gate, spd);

        let stim_delta =
            BASE_PET_STIM_RATE * zone_gain * stim_personality * speed_mult * grain_mult * dt;
        self.stimulation_load = (self.stimulation_load + stim_delta).clamp(0.0, 1.0);

        let stage = self.refresh_overstim_stage();
        let gentle_stroke = spd <= 0.85 && !against_fur;
        self.apply_pet_zone_affect(
            zone,
            dt,
            spd,
            stage,
            gentle_stroke,
            against_fur,
            trust_personality,
            agreeableness,
            belly_gate,
        );

        if prev_stage < 6 && stage == 6 {
            self.grooming_need = (self.grooming_need + 0.40).clamp(0.0, 1.0);
            self.valence = (self.valence - 0.18).clamp(-1.0, 1.0);
            self.wariness = (self.wariness + 0.32).clamp(0.0, 1.0);
            let sulk_dur = (24.0 + 22.0 * neuroticism).clamp(18.0, 180.0);
            self.sulk_timer_s = self.sulk_timer_s.max(sulk_dur);
        }

        stage
    }

    // ALLOW-GATE: Internal zone-affect helper accepts precomputed petting kinematics and trait scalars.
    #[allow(clippy::too_many_arguments)]
    fn apply_pet_zone_affect(
        &mut self,
        zone: PetZone,
        dt: f32,
        spd: f32,
        stage: u8,
        gentle_stroke: bool,
        against_fur: bool,
        trust_personality: f32,
        agreeableness: f32,
        belly_gate: f32,
    ) {
        match zone {
            PetZone::None => {}
            PetZone::Chin | PetZone::Cheek | PetZone::Forehead => {
                if stage <= 1 && gentle_stroke {
                    self.trust = (self.trust + 0.012 * trust_personality * dt).clamp(0.0, 1.0);
                    self.affection = (self.affection + 0.018 * (0.65 + 0.55 * agreeableness) * dt)
                        .clamp(0.0, 1.0);
                    self.valence = (self.valence + 0.12 * dt).clamp(-1.0, 1.0);
                    self.social_need = (self.social_need - 0.035 * dt).clamp(0.0, 1.0);
                    self.arousal = (self.arousal - 0.03 * dt).clamp(0.0, 1.0);
                } else if stage == 2 {
                    self.valence = (self.valence - 0.025 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.035 * dt).clamp(0.0, 1.0);
                } else if stage >= 3 || against_fur {
                    self.valence = (self.valence - 0.07 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.08 * dt).clamp(0.0, 1.0);
                }
            }
            PetZone::NeckChest => {
                if self.trust >= 0.28 && stage <= 1 && gentle_stroke {
                    self.trust = (self.trust + 0.010 * trust_personality * dt).clamp(0.0, 1.0);
                    self.affection = (self.affection + 0.016 * (0.65 + 0.55 * agreeableness) * dt)
                        .clamp(0.0, 1.0);
                    self.valence = (self.valence + 0.10 * dt).clamp(-1.0, 1.0);
                    self.social_need = (self.social_need - 0.030 * dt).clamp(0.0, 1.0);
                    self.arousal = (self.arousal - 0.02 * dt).clamp(0.0, 1.0);
                } else if stage >= 2 || against_fur {
                    self.valence = (self.valence - 0.06 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.07 * dt).clamp(0.0, 1.0);
                }
            }
            PetZone::Ears => {
                if self.trust >= 0.40 && stage <= 1 && spd <= 0.45 && !against_fur {
                    self.trust = (self.trust + 0.005 * trust_personality * dt).clamp(0.0, 1.0);
                    self.affection = (self.affection + 0.008 * dt).clamp(0.0, 1.0);
                    self.valence = (self.valence + 0.04 * dt).clamp(-1.0, 1.0);
                } else {
                    self.valence = (self.valence - 0.09 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.11 * dt).clamp(0.0, 1.0);
                }
            }
            PetZone::Back | PetZone::TailBase => {
                if stage <= 1 && gentle_stroke {
                    self.trust = (self.trust + 0.006 * trust_personality * dt).clamp(0.0, 1.0);
                    self.affection = (self.affection + 0.009 * (0.65 + 0.55 * agreeableness) * dt)
                        .clamp(0.0, 1.0);
                    self.valence = (self.valence + 0.06 * dt).clamp(-1.0, 1.0);
                    self.social_need = (self.social_need - 0.020 * dt).clamp(0.0, 1.0);
                } else if stage == 2 && !against_fur {
                    self.valence = (self.valence - 0.03 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.04 * dt).clamp(0.0, 1.0);
                } else {
                    self.valence = (self.valence - 0.11 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.11 * dt).clamp(0.0, 1.0);
                }
            }
            PetZone::Belly | PetZone::Paws => {
                if self.trust >= belly_gate && stage <= 1 && spd <= 0.65 && !against_fur {
                    self.trust = (self.trust + 0.004 * trust_personality * dt).clamp(0.0, 1.0);
                    self.affection = (self.affection + 0.008 * dt).clamp(0.0, 1.0);
                    self.valence = (self.valence + 0.05 * dt).clamp(-1.0, 1.0);
                } else {
                    self.valence = (self.valence - 0.16 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.18 * dt).clamp(0.0, 1.0);
                    self.wariness = (self.wariness + 0.12 * dt).clamp(0.0, 1.0);
                }
            }
            PetZone::TailShaft => {
                if self.trust >= (belly_gate + 0.06).min(0.95)
                    && stage == 0
                    && spd <= 0.35
                    && !against_fur
                {
                    self.valence = (self.valence + 0.01 * dt).clamp(-1.0, 1.0);
                } else {
                    self.valence = (self.valence - 0.15 * dt).clamp(-1.0, 1.0);
                    self.arousal = (self.arousal + 0.16 * dt).clamp(0.0, 1.0);
                    self.wariness = (self.wariness + 0.10 * dt).clamp(0.0, 1.0);
                }
            }
        }
    }

    /// Returns whether petting `zone` at the current trust and overstimulation state is genuinely affiliative.
    #[must_use]
    pub fn is_affiliative_pet_zone(&self, zone: PetZone, profile: &BreedBehaviorProfile) -> bool {
        if self.overstim_stage() >= 2 {
            return false;
        }
        let belly_gate = clamp_finite(
            profile.belly_trust_gate,
            0.45,
            0.95,
            HIGH_TRUST_SENSITIVE_GATE,
        );
        match zone {
            PetZone::Chin | PetZone::Cheek | PetZone::Forehead => true,
            PetZone::NeckChest => self.trust >= 0.28,
            PetZone::Back | PetZone::TailBase => self.overstim_stage() == 0,
            PetZone::Ears => self.trust >= 0.40 && self.overstim_stage() == 0,
            PetZone::Belly | PetZone::Paws => {
                self.trust >= belly_gate && self.overstim_stage() == 0
            }
            PetZone::None | PetZone::TailShaft => false,
        }
    }

    /// Applies an affiliative slow-blink cue from the caregiver, warmly lifting trust and valence.
    pub fn apply_slow_blink(&mut self, profile: &BreedBehaviorProfile) {
        let agreeableness = clamp_unit(profile.agreeableness);
        let neuroticism = clamp_unit(profile.neuroticism);
        let trust_mul = clamp_finite(profile.trust_gain_mul, 0.60, 1.40, 1.0);
        let trust_gain =
            0.032 * (0.75 + 0.50 * agreeableness) * (1.15 - 0.35 * neuroticism) * trust_mul;
        let affection_gain = 0.022 * (0.70 + 0.60 * agreeableness);
        let valence_gain = 0.14 + 0.06 * agreeableness;

        self.trust = (self.trust + trust_gain).clamp(0.0, 1.0);
        self.affection = (self.affection + affection_gain).clamp(0.0, 1.0);
        self.valence = (self.valence + valence_gain).clamp(-1.0, 1.0);
        self.arousal = (self.arousal - 0.06).clamp(0.0, 1.0);
        self.stimulation_load = (self.stimulation_load - 0.04).clamp(0.0, 1.0);
        if self.overstim_stage() < 2 {
            self.wariness = (self.wariness * 0.72).clamp(0.0, 1.0);
            self.sulk_timer_s = (self.sulk_timer_s * 0.65).max(0.0);
        }
        let _ = self.refresh_overstim_stage();
    }

    /// Applies a gentle grooming brush stroke, boosting affection, draining grooming need, and lifting valence.
    pub fn apply_brush(&mut self) {
        self.affection = (self.affection + 0.035).clamp(0.0, 1.0);
        self.trust = (self.trust + 0.012).clamp(0.0, 1.0);
        self.grooming_need = (self.grooming_need - 0.32).clamp(0.0, 1.0);
        self.valence = (self.valence + 0.10).clamp(-1.0, 1.0);
        self.arousal = (self.arousal - 0.05).clamp(0.0, 1.0);
        self.stimulation_load = (self.stimulation_load + 0.03).clamp(0.0, 1.0);
        let _ = self.refresh_overstim_stage();
    }

    /// Enforces the cozy zero-guilt floor (`hunger <= 0.72`, `thirst <= 0.65`, `trust >= 0.15`).
    pub fn apply_zero_guilt_floor(&mut self) {
        self.hunger = clamp_finite(self.hunger, 0.0, ZERO_GUILT_MAX_HUNGER, 0.35);
        self.thirst = clamp_finite(self.thirst, 0.0, ZERO_GUILT_MAX_THIRST, 0.25);
        self.trust = clamp_finite(self.trust, ZERO_GUILT_MIN_TRUST, 1.0, 0.28);
        self.valence = clamp_finite(self.valence, -0.20, 1.0, 0.10);
        self.wariness = (self.wariness * 0.25).clamp(0.0, 1.0);
        self.sulk_timer_s = 0.0;
    }

    /// Evaluates the 6-stage ethological petting overstimulation cascade (`0..=6`) with Schmitt-trigger hysteresis.
    #[must_use]
    pub fn overstim_stage(&self) -> u8 {
        let load = self.stimulation_load;
        let raw_enter = raw_enter_overstim_stage(load);
        if raw_enter >= self.overstim_stage_latched {
            return raw_enter;
        }
        let mut held = self.overstim_stage_latched.min(6);
        while held > raw_enter {
            let idx = usize::from(held - 1);
            let exit_thresh = EXIT_OVERSTIM_THRESHOLDS.get(idx).copied().unwrap_or(0.40);
            if load >= exit_thresh {
                break;
            }
            held -= 1;
        }
        held
    }

    fn refresh_overstim_stage(&mut self) -> u8 {
        let stage = self.overstim_stage();
        self.overstim_stage_latched = stage;
        stage
    }

    /// Returns a crisp human-readable behavioral warning cue for overstimulation stages `1..=6`, or `""` for `0`.
    #[must_use]
    pub fn warning_cue(&self) -> &'static str {
        match self.overstim_stage() {
            1 => "Purr softens to a quiet pause",
            2 => "Ears angle slightly outward",
            3 => "Back fur ripples along the spine",
            4 => "Tail tip gives a brisk thump",
            5 => "Glances back toward your hand",
            6 => "Gentle paw nudge — time for space",
            _ => "",
        }
    }

    /// Exports the 11 drive, affect, and bond values into a wire [`DrivesSnapshot`].
    #[must_use]
    pub const fn to_snapshot(&self) -> DrivesSnapshot {
        DrivesSnapshot {
            hunger: self.hunger,
            thirst: self.thirst,
            sleep_pressure: self.sleep_pressure,
            predatory_energy: self.predatory_energy,
            social_need: self.social_need,
            grooming_need: self.grooming_need,
            stimulation_load: self.stimulation_load,
            valence: self.valence,
            arousal: self.arousal,
            trust: self.trust,
            affection: self.affection,
        }
    }

    /// Reconstructs a sanitized [`PhysiologyState`] from a persisted [`DrivesSnapshot`], `sleep_stage`, and `routine_bins`.
    #[must_use]
    pub fn from_snapshot(
        snap: &DrivesSnapshot,
        sleep_stage: SleepStage,
        routine_bins: [f32; 48],
    ) -> Self {
        let mut clean_bins = [0.0_f32; ROUTINE_BIN_COUNT];
        for (dst, &src) in clean_bins.iter_mut().zip(routine_bins.iter()) {
            *dst = if src.is_finite() && src >= 0.0 {
                src
            } else {
                0.0
            };
        }
        let sleep_cycle_secs = match sleep_stage {
            SleepStage::DeepRem => NREM_DURATION_SECS,
            SleepStage::Awake | SleepStage::Drowsy | SleepStage::LightNrem => 0.0,
        };
        let stimulation_load = clamp_finite(snap.stimulation_load, 0.0, 1.0, 0.0);

        Self {
            hunger: clamp_finite(snap.hunger, 0.0, 1.0, 0.35),
            thirst: clamp_finite(snap.thirst, 0.0, 1.0, 0.25),
            sleep_pressure: clamp_finite(snap.sleep_pressure, 0.0, 1.0, 0.30),
            predatory_energy: clamp_finite(snap.predatory_energy, 0.0, 1.0, 0.25),
            social_need: clamp_finite(snap.social_need, 0.0, 1.0, 0.20),
            grooming_need: clamp_finite(snap.grooming_need, 0.0, 1.0, 0.20),
            stimulation_load,
            valence: clamp_finite(snap.valence, -1.0, 1.0, 0.15),
            arousal: clamp_finite(snap.arousal, 0.0, 1.0, 0.30),
            trust: clamp_finite(snap.trust, 0.0, 1.0, 0.28),
            affection: clamp_finite(snap.affection, 0.0, 1.0, 0.22),
            sleep_stage,
            sleep_cycle_secs,
            gut_buffer_kcal: 0.0,
            routine_bins: clean_bins,
            wariness: 0.0,
            sulk_timer_s: 0.0,
            overstim_stage_latched: raw_enter_overstim_stage(stimulation_load),
        }
    }

    fn apply_bowl_ergonomics(&mut self, bowl_shallow: bool, portion: f32, weight: f32) {
        let scaled = portion * weight;
        if bowl_shallow {
            self.valence = (self.valence + 0.08 * scaled).clamp(-1.0, 1.0);
        } else {
            self.valence = (self.valence - 0.05 * scaled).clamp(-1.0, 1.0);
            self.stimulation_load = (self.stimulation_load + 0.04 * scaled).clamp(0.0, 1.0);
        }
    }

    fn step_caloric_hunger(&mut self, dt: f32, ctx: &PhysioStepCtx) {
        let m_act = if ctx.is_sleeping {
            0.80
        } else if ctx.is_playing {
            2.60
        } else if ctx.is_grooming || ctx.is_social {
            1.00
        } else {
            1.10
        };

        let dig_decay = (-dt / TAU_DIG_SECS).exp();
        let gut_before = if self.gut_buffer_kcal.is_finite() && self.gut_buffer_kcal > 0.0 {
            self.gut_buffer_kcal
        } else {
            0.0
        };
        let absorbed_kcal = gut_before * (1.0 - dig_decay);
        let gut_after = gut_before * dig_decay;
        self.gut_buffer_kcal = if gut_after < 1.0e-4 { 0.0 } else { gut_after };

        let burned_kcal = R_KCAL_PER_SEC * m_act * dt;
        let d_kcal = self.hunger * D_REF_KCAL + burned_kcal - absorbed_kcal;
        self.hunger = (d_kcal / D_REF_KCAL).clamp(0.0, 1.0);
    }

    fn step_thirst(&mut self, dt: f32, ctx: &PhysioStepCtx, sunbeam_warmth: f32) {
        let m_evap = if ctx.is_sleeping {
            0.85
        } else if ctx.is_playing {
            1.75
        } else {
            1.00
        } + 0.10 * sunbeam_warmth;
        let lost_ml = R_H2O_ML_PER_SEC * m_evap * dt;
        self.thirst = (self.thirst + lost_ml / D_H2O_REF_ML).clamp(0.0, 1.0);
    }

    fn step_sleep(
        &mut self,
        dt: f32,
        ctx: &PhysioStepCtx,
        sunbeam_warmth: f32,
        extraversion: f32,
        circ_c: f32,
    ) {
        let overstim_alert = self.overstim_stage() >= 2 || self.stimulation_load >= 0.58;
        if ctx.is_sleeping && !overstim_alert {
            let start_phase = match self.sleep_stage {
                SleepStage::LightNrem | SleepStage::DeepRem => self.sleep_cycle_secs,
                SleepStage::Awake | SleepStage::Drowsy => 0.0,
            };
            let (nrem_dt, rem_dt, end_phase) = split_sleep_durations(start_phase, dt);
            let nrem_tau = SLEEP_TAU_NREM_SECS * (1.0 - 0.08 * sunbeam_warmth);
            let decay_factor = (-(nrem_dt / nrem_tau + rem_dt / SLEEP_TAU_REM_SECS)).exp();
            self.sleep_pressure =
                (SLEEP_L_A + (self.sleep_pressure - SLEEP_L_A) * decay_factor).clamp(0.0, 1.0);
            self.sleep_cycle_secs = end_phase;
            self.sleep_stage = if end_phase < NREM_DURATION_SECS {
                SleepStage::LightNrem
            } else {
                SleepStage::DeepRem
            };
        } else {
            let tau_rise = SLEEP_TAU_RISE_SECS * (0.92 + 0.16 * extraversion);
            let rise_factor = (-dt / tau_rise).exp();
            self.sleep_pressure =
                (SLEEP_U_A - (SLEEP_U_A - self.sleep_pressure) * rise_factor).clamp(0.0, 1.0);
            self.sleep_cycle_secs = 0.0;

            let sleep_onset = (0.58 + 0.14 * circ_c + 0.04 * extraversion).clamp(0.42, 0.78);
            let alert_override = ctx.is_playing || overstim_alert || self.arousal >= 0.68;
            self.sleep_stage = if !alert_override && self.sleep_pressure >= sleep_onset - 0.06 {
                SleepStage::Drowsy
            } else {
                SleepStage::Awake
            };
        }
    }

    // ALLOW-GATE: Internal secondary-drive helper takes independent homeostatic context scalars.
    #[allow(clippy::too_many_arguments)]
    fn step_secondary_drives(
        &mut self,
        dt: f32,
        ctx: &PhysioStepCtx,
        crepuscular: f32,
        extraversion: f32,
        agreeableness: f32,
        groom_mul: f32,
        tray_tidy: f32,
    ) {
        if ctx.is_playing {
            self.predatory_energy =
                (self.predatory_energy * (-K_PLAY_DECAY * dt).exp()).clamp(0.0, 1.0);
        } else {
            let sleep_mod = if ctx.is_sleeping { 0.35 } else { 1.0 };
            let extraversion_scale = 0.70 + 0.70 * extraversion;
            let build_rate =
                (K_PRED_BASE + K_PRED_CREP * crepuscular) * extraversion_scale * sleep_mod;
            self.predatory_energy =
                (1.0 - (1.0 - self.predatory_energy) * (-build_rate * dt).exp()).clamp(0.0, 1.0);
        }

        if ctx.is_social {
            self.social_need = (self.social_need * (-K_SOCIAL_SATISFY * dt).exp()).clamp(0.0, 1.0);
            self.affection = (self.affection + 0.000_35 * dt).clamp(0.0, 1.0);
        } else {
            let sleep_mod = if ctx.is_sleeping { 0.30 } else { 1.0 };
            let social_rate =
                K_SOCIAL_BUILD * (0.40 + 0.90 * agreeableness) * self.trust * sleep_mod;
            self.social_need =
                (1.0 - (1.0 - self.social_need) * (-social_rate * dt).exp()).clamp(0.0, 1.0);
        }

        if ctx.is_grooming {
            self.grooming_need = (self.grooming_need * (-K_GROOM_LICK * dt).exp()).clamp(0.0, 1.0);
        } else {
            let sleep_mod = if ctx.is_sleeping { 0.25 } else { 1.0 };
            let tidy_penalty = 1.0 + 0.45 * (0.50 - tray_tidy).max(0.0);
            let groom_rate = K_GROOM_BUILD * sleep_mod * tidy_penalty * groom_mul;
            self.grooming_need =
                (1.0 - (1.0 - self.grooming_need) * (-groom_rate * dt).exp()).clamp(0.0, 1.0);
        }
    }

    fn step_stimulation_and_routine(&mut self, dt: f32, is_grooming: bool) {
        let groom_cool_mul = if is_grooming { 2.0 } else { 1.0 };
        let stim_decay = (-LN_2 * dt * groom_cool_mul / STIM_HALF_LIFE_SECS).exp();
        self.stimulation_load = (self.stimulation_load * stim_decay).clamp(0.0, 1.0);
        let _ = self.refresh_overstim_stage();

        let wariness_decay = (-dt / WARINESS_TAU_SECS).exp();
        self.wariness = (self.wariness * wariness_decay).clamp(0.0, 1.0);
        let sulk_rate = if is_grooming { 1.6 } else { 1.0 };
        self.sulk_timer_s = (self.sulk_timer_s - dt * sulk_rate).max(0.0);

        let forget = (-dt / ROUTINE_TAU_SECS).exp();
        for bin in &mut self.routine_bins {
            let clean = if bin.is_finite() && *bin >= 0.0 {
                *bin
            } else {
                ROUTINE_UNIFORM_INIT
            };
            *bin = ROUTINE_UNIFORM_INIT + (clean - ROUTINE_UNIFORM_INIT) * forget;
        }
    }

    fn step_affect(
        &mut self,
        dt: f32,
        ctx: &PhysioStepCtx,
        profile: &BreedBehaviorProfile,
        crepuscular: f32,
        sunbeam_warmth: f32,
        tray_tidy: f32,
    ) {
        let thermal_pref = 0.65 + 0.50 * clamp_unit(profile.thermal_sunbeam);
        let neuroticism = clamp_unit(profile.neuroticism);

        let discomfort_penalty = 0.95 * (self.hunger - 0.65).max(0.0)
            + 0.80 * (self.thirst - 0.60).max(0.0)
            + 1.65 * (self.stimulation_load - 0.45).max(0.0)
            + 0.50 * (0.50 - tray_tidy).max(0.0)
            + 0.35 * self.wariness;

        let distress_damp = (1.0 - discomfort_penalty * 0.55).clamp(0.20, 1.0);
        let comfort_bonus = (0.55 * sunbeam_warmth * thermal_pref
            + 0.45 * self.trust
            + 0.20 * self.affection
            + if ctx.is_social { 0.22 } else { 0.0 }
            + if ctx.is_sleeping { 0.14 } else { 0.0 }
            + if ctx.is_playing { 0.10 } else { 0.0 }
            + if ctx.water_separated { 0.06 } else { 0.0 }
            + if ctx.bowl_shallow { 0.05 } else { -0.04 })
            * distress_damp;

        let v_target = (comfort_bonus - discomfort_penalty).tanh().clamp(-1.0, 1.0);

        let sleep_damp = match self.sleep_stage {
            SleepStage::Awake => 0.0,
            SleepStage::Drowsy => 0.25,
            SleepStage::LightNrem => 0.62,
            SleepStage::DeepRem => 0.50,
        };
        let a_target = (0.16
            + 0.38 * self.predatory_energy
            + 0.28 * crepuscular
            + 0.35 * self.stimulation_load
            + 0.18 * self.wariness
            + if ctx.is_playing { 0.28 } else { 0.0 }
            + 0.10 * neuroticism
            - sleep_damp)
            .clamp(0.0, 1.0);

        let alpha = 1.0 - (-dt / TAU_AFFECT_SECS).exp();
        self.valence = (self.valence + (v_target - self.valence) * alpha).clamp(-1.0, 1.0);
        self.arousal = (self.arousal + (a_target - self.arousal) * alpha).clamp(0.0, 1.0);
    }
}

fn raw_enter_overstim_stage(load: f32) -> u8 {
    let mut stage = 0_u8;
    for threshold in ENTER_OVERSTIM_THRESHOLDS {
        if load >= threshold {
            stage += 1;
        }
    }
    stage
}

fn circular_hour_distance(a: f32, b: f32) -> f32 {
    let diff = (a - b).abs();
    diff.min(24.0 - diff)
}

fn clamp_unit(v: f32) -> f32 {
    clamp_finite(v, 0.0, 1.0, 0.5)
}

fn clamp_finite(v: f32, lo: f32, hi: f32, fallback: f32) -> f32 {
    if v.is_finite() {
        v.clamp(lo, hi)
    } else {
        fallback.clamp(lo, hi)
    }
}

fn wrap_hour(local_hour: f32) -> f32 {
    if local_hour.is_finite() {
        local_hour.rem_euclid(24.0)
    } else {
        12.0
    }
}

fn zone_stim_gain(zone: PetZone, trust: f32, belly_gate: f32, speed: f32) -> f32 {
    let t = clamp_unit(trust);
    let gate = belly_gate.clamp(0.45, 0.95);
    let guard = ((gate - t) / gate).clamp(0.0, 1.0);
    match zone {
        PetZone::None => 0.0,
        PetZone::Chin => 0.32,
        PetZone::Cheek => 0.35,
        PetZone::Forehead => 0.42,
        PetZone::NeckChest => 0.46,
        PetZone::Ears => {
            if speed > 0.45 {
                1.45
            } else {
                0.62
            }
        }
        PetZone::Back => 0.85,
        PetZone::TailBase => 1.15,
        PetZone::Paws => 0.62 + 1.85 * guard,
        PetZone::Belly => 0.55 + 2.65 * guard,
        PetZone::TailShaft => 0.90 + 1.65 * guard,
    }
}

fn split_sleep_durations(start_phase: f32, dt: f32) -> (f32, f32, f32) {
    let phase = if start_phase.is_finite() {
        start_phase.rem_euclid(SLEEP_CYCLE_TOTAL_SECS)
    } else {
        0.0
    };
    let full_cycles = (dt / SLEEP_CYCLE_TOTAL_SECS).floor();
    let mut nrem = full_cycles * NREM_DURATION_SECS;
    let mut rem = full_cycles * REM_DURATION_SECS;
    let mut remaining = (dt - full_cycles * SLEEP_CYCLE_TOTAL_SECS).max(0.0);
    let mut cursor = phase;

    for _ in 0..3 {
        if remaining <= 0.0 {
            break;
        }
        if cursor < NREM_DURATION_SECS {
            let chunk = remaining.min(NREM_DURATION_SECS - cursor);
            nrem += chunk;
            cursor += chunk;
            remaining -= chunk;
        } else {
            let chunk = remaining.min(SLEEP_CYCLE_TOTAL_SECS - cursor);
            rem += chunk;
            cursor += chunk;
            remaining -= chunk;
            if cursor >= SLEEP_CYCLE_TOTAL_SECS {
                cursor = 0.0;
            }
        }
    }

    let end_phase = (phase + dt).rem_euclid(SLEEP_CYCLE_TOTAL_SECS);
    (nrem, rem, end_phase)
}

fn deposit_routine_kde(routine_bins: &mut [f32; 48], local_hour: f32, weight: f32) {
    let theta_e = local_hour * (TAU / 24.0);
    let mut kernel = [0.0_f32; ROUTINE_BIN_COUNT];
    let mut norm_sum = 0.0_f32;

    for (idx, slot) in (0_u8..48_u8).zip(kernel.iter_mut()) {
        let theta_k = (f32::from(idx) + 0.5) * (TAU / ROUTINE_BIN_COUNT_F32);
        let k_val = (ROUTINE_KAPPA * ((theta_k - theta_e).cos() - 1.0)).exp();
        *slot = k_val;
        norm_sum += k_val;
    }

    if norm_sum <= 1.0e-6 {
        return;
    }
    let scale = weight / norm_sum;
    for (bin, &k_val) in routine_bins.iter_mut().zip(kernel.iter()) {
        let base = if bin.is_finite() && *bin >= 0.0 {
            *bin
        } else {
            0.0
        };
        *bin = base + k_val * scale;
    }
}

fn sample_circular_bins(routine_bins: &[f32; 48], local_hour: f32) -> f32 {
    let wrapped_pos = (wrap_hour(local_hour) * 2.0 - 0.5).rem_euclid(ROUTINE_BIN_COUNT_F32);
    let mut lower_idx: u8 = 0;
    let mut lower_f: f32 = 0.0;

    for idx in 0_u8..48_u8 {
        let f = f32::from(idx);
        if f <= wrapped_pos {
            lower_idx = idx;
            lower_f = f;
        }
    }

    let upper_idx = if lower_idx == 47 { 0 } else { lower_idx + 1 };
    let frac = (wrapped_pos - lower_f).clamp(0.0, 1.0);
    let mut v0 = 0.0_f32;
    let mut v1 = 0.0_f32;

    for (idx, &val) in (0_u8..48_u8).zip(routine_bins.iter()) {
        let clean = if val.is_finite() && val > 0.0 {
            val
        } else {
            0.0
        };
        if idx == lower_idx {
            v0 = clean;
        }
        if idx == upper_idx {
            v1 = clean;
        }
    }

    v0 + (v1 - v0) * frac
}

fn sample_routine_boost(local_hour: f32, routine_bins: &[f32; 48]) -> f32 {
    let total: f32 = routine_bins
        .iter()
        .copied()
        .filter(|v| v.is_finite() && *v > 0.0)
        .sum();
    if total <= 1.0e-6 {
        return 0.0;
    }
    let mean = total / ROUTINE_BIN_COUNT_F32;
    let now_density = sample_circular_bins(routine_bins, local_hour);
    let lead_density = sample_circular_bins(routine_bins, local_hour + ROUTINE_LEAD_HOURS);
    let blended = 0.65 * now_density + 0.35 * lead_density;
    let excess = ((blended / mean) - 1.0).max(0.0);
    (excess / 8.0).clamp(0.0, 1.0)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::BreedArchetypeId;

    fn sample_profile() -> BreedBehaviorProfile {
        BreedBehaviorProfile {
            id: BreedArchetypeId::OrangeMackerelTabby,
            name: "Orange Mackerel Tabby",
            short_tagline: "Warm sunlit lounger",
            quirks: [
                QuirkTag::SunbeamChaser,
                QuirkTag::FoodClock,
                QuirkTag::ChattyGreeter,
            ],
            neuroticism: 0.35,
            extraversion: 0.60,
            dominance: 0.45,
            impulsiveness: 0.50,
            agreeableness: 0.72,
            vocal_chattiness: 0.65,
            thermal_sunbeam: 0.85,
            water_curiosity: 0.45,
            perch_elevation: 0.55,
            gait_speed_mul: 1.0,
            voice_pitch_mul: 1.0,
            voice_breathiness: 0.35,
            purr_hz: 26.5,
            init_trust: 0.28,
            trust_gain_mul: 1.0,
            belly_trust_gate: HIGH_TRUST_SENSITIVE_GATE,
            overstim_rate_mul: 1.0,
            lap_flop_tendency: 0.65,
            personal_space: 0.25,
            grooming_freq_mul: 1.0,
        }
    }

    fn base_ctx(dt_secs: f32, local_hour: f32) -> PhysioStepCtx {
        PhysioStepCtx {
            dt_secs,
            local_hour,
            is_sleeping: false,
            is_grooming: false,
            is_playing: false,
            is_social: false,
            sunbeam_warmth: 0.0,
            water_separated: true,
            bowl_shallow: true,
            tray_tidy: 0.90,
        }
    }

    #[test]
    fn adopted_state_starts_healthy_with_uniform_routine_bins() {
        let profile = sample_profile();
        let state = PhysiologyState::new_adopted(&profile);

        assert!(
            (state.hunger - 0.35).abs() < 1.0e-5,
            "hunger={}",
            state.hunger
        );
        assert!(
            (state.thirst - 0.25).abs() < 1.0e-5,
            "thirst={}",
            state.thirst
        );
        assert!(
            (state.sleep_pressure - 0.30).abs() < 1.0e-5,
            "sleep_pressure={}",
            state.sleep_pressure
        );
        assert!(
            (state.trust - 0.28).abs() < 0.04,
            "trust={} should start near 0.28",
            state.trust
        );
        assert!(
            (state.affection - 0.22).abs() < 0.04,
            "affection={} should start near 0.22",
            state.affection
        );
        assert!(state.stimulation_load < 1.0e-6);
        assert_eq!(state.sleep_stage, SleepStage::Awake);
        assert_eq!(state.overstim_stage(), 0);
        assert_eq!(state.warning_cue(), "");

        let sum: f32 = state.routine_bins.iter().copied().sum();
        assert!((sum - 1.0).abs() < 1.0e-4, "routine sum={sum}");
        for &bin in &state.routine_bins {
            assert!(
                (bin - ROUTINE_UNIFORM_INIT).abs() < 1.0e-6,
                "bin={bin} should match uniform baseline"
            );
        }
    }

    #[test]
    fn crepuscular_drive_peaks_at_dawn_and_dusk_and_wraps_cleanly() {
        let uniform = [ROUTINE_UNIFORM_INIT; 48];
        let dawn = PhysiologyState::crepuscular_drive(6.5, &uniform);
        let dusk = PhysiologyState::crepuscular_drive(19.5, &uniform);
        let midday = PhysiologyState::crepuscular_drive(13.0, &uniform);
        let deep_night = PhysiologyState::crepuscular_drive(1.5, &uniform);

        assert!((0.0..=1.0).contains(&dawn));
        assert!((0.0..=1.0).contains(&dusk));
        assert!(
            dawn > midday + 0.45,
            "dawn ({dawn}) should exceed midday ({midday})"
        );
        assert!(
            dusk > midday + 0.50,
            "dusk ({dusk}) should exceed midday ({midday})"
        );
        assert!(
            dawn > deep_night + 0.40,
            "dawn ({dawn}) should exceed deep night ({deep_night})"
        );
        assert!(
            dusk > dawn,
            "evening dusk ({dusk}) should slightly exceed dawn ({dawn})"
        );

        let wrapped_neg = PhysiologyState::crepuscular_drive(-4.5, &uniform);
        let wrapped_pos = PhysiologyState::crepuscular_drive(43.5, &uniform);
        assert!((wrapped_neg - dusk).abs() < 1.0e-5);
        assert!((wrapped_pos - dusk).abs() < 1.0e-5);
    }

    #[test]
    fn wet_food_couples_moisture_to_thirst_while_dry_kibble_hydrates_minimally() {
        let profile = sample_profile();
        let mut wet_cat = PhysiologyState::new_adopted(&profile);
        wet_cat.hunger = 0.82;
        wet_cat.thirst = 0.80;
        let mut dry_cat = wet_cat;
        let mut deep_bowl_cat = wet_cat;

        wet_cat.apply_meal(FoodKind::Wet, 1.0, true, 18.5);
        dry_cat.apply_meal(FoodKind::DryKibble, 1.0, true, 18.5);
        deep_bowl_cat.apply_meal(FoodKind::Wet, 1.0, false, 18.5);

        assert!(wet_cat.hunger < 0.60, "wet hunger={}", wet_cat.hunger);
        assert!(dry_cat.hunger < 0.60, "dry hunger={}", dry_cat.hunger);
        assert!(
            wet_cat.gut_buffer_kcal > 60.0,
            "gut_buffer_kcal={} should carry remaining calories for lag settling",
            wet_cat.gut_buffer_kcal
        );

        let wet_thirst_drop_ratio = (0.80 - wet_cat.thirst) / 0.80;
        let dry_thirst_drop_ratio = (0.80 - dry_cat.thirst) / 0.80;
        assert!(
            (0.65..=0.75).contains(&wet_thirst_drop_ratio),
            "wet food should drop ~70% of thirst, got {wet_thirst_drop_ratio}"
        );
        assert!(
            dry_thirst_drop_ratio < 0.05,
            "dry kibble should give minimal hydration, got {dry_thirst_drop_ratio}"
        );
        assert!(
            wet_cat.valence > deep_bowl_cat.valence + 0.05,
            "shallow bowl valence ({}) should exceed deep bowl ({})",
            wet_cat.valence,
            deep_bowl_cat.valence
        );

        let hunger_right_after_meal = wet_cat.hunger;
        wet_cat.step(&base_ctx(600.0, 18.7), &profile);
        assert!(
            wet_cat.hunger < hunger_right_after_meal - 0.15,
            "10-min gut lag should settle hunger further: before={hunger_right_after_meal}, after={}",
            wet_cat.hunger
        );

        let mut treat_cat = PhysiologyState::new_adopted(&profile);
        let trust_before = treat_cat.trust;
        let affection_before = treat_cat.affection;
        treat_cat.apply_meal(FoodKind::Treat, 1.0, true, 15.0);
        assert!(treat_cat.trust > trust_before + 0.03);
        assert!(treat_cat.affection > affection_before + 0.05);
    }

    #[test]
    fn drinking_rewards_separated_water_and_active_fountain() {
        let profile = sample_profile();
        let mut adj_still = PhysiologyState::new_adopted(&profile);
        adj_still.thirst = 0.85;
        let mut sep_still = adj_still;
        let mut adj_fountain = adj_still;
        let mut sep_fountain = adj_still;

        adj_still.apply_drink(0.6, false, false);
        sep_still.apply_drink(0.6, true, false);
        adj_fountain.apply_drink(0.6, false, true);
        sep_fountain.apply_drink(0.6, true, true);

        assert!(
            sep_still.thirst < adj_still.thirst,
            "separated water ({}) should hydrate more than adjacent ({})",
            sep_still.thirst,
            adj_still.thirst
        );
        assert!(
            adj_fountain.thirst < adj_still.thirst,
            "fountain ({}) should hydrate more than still ({})",
            adj_fountain.thirst,
            adj_still.thirst
        );
        assert!(
            sep_fountain.thirst < sep_still.thirst,
            "separated fountain ({}) should hydrate best",
            sep_fountain.thirst
        );
        assert!(sep_fountain.valence > adj_still.valence);
    }

    #[test]
    fn hunger_timescale_and_step_size_invariance_hold() {
        let profile = sample_profile();
        let mut fast_ticks = PhysiologyState::new_adopted(&profile);
        fast_ticks.hunger = 0.0;
        fast_ticks.gut_buffer_kcal = 80.0;
        let mut macro_ticks = fast_ticks;

        for _ in 0..6_000 {
            fast_ticks.step(&base_ctx(0.1, 14.0), &profile);
        }
        for _ in 0..2 {
            macro_ticks.step(&base_ctx(300.0, 14.0), &profile);
        }

        assert!(
            (fast_ticks.gut_buffer_kcal - macro_ticks.gut_buffer_kcal).abs() < 1.0e-3,
            "gut lag mismatch: {} vs {}",
            fast_ticks.gut_buffer_kcal,
            macro_ticks.gut_buffer_kcal
        );
        assert!(
            (fast_ticks.hunger - macro_ticks.hunger).abs() < 1.0e-3,
            "hunger mismatch: {} vs {}",
            fast_ticks.hunger,
            macro_ticks.hunger
        );

        let mut unfed = PhysiologyState::new_adopted(&profile);
        unfed.hunger = 0.0;
        unfed.gut_buffer_kcal = 0.0;
        unfed.step(&base_ctx(14.0 * 3_600.0, 14.0), &profile);
        assert!(
            (0.75..=1.0).contains(&unfed.hunger),
            "14h unfed hunger should reach high urgency, got {}",
            unfed.hunger
        );
    }

    #[test]
    fn borbely_sleep_cycles_nrem_rem_and_accumulates_realistic_daily_sleep() {
        let profile = sample_profile();
        let mut cat = PhysiologyState::new_adopted(&profile);
        cat.sleep_pressure = 0.72;

        let mut sleep_ctx = base_ctx(60.0, 14.0);
        sleep_ctx.is_sleeping = true;
        sleep_ctx.sunbeam_warmth = 0.6;

        cat.step(&sleep_ctx, &profile);
        assert_eq!(cat.sleep_stage, SleepStage::LightNrem);

        let pressure_after_1m = cat.sleep_pressure;
        for _ in 0..25 {
            cat.step(&sleep_ctx, &profile);
        }
        assert_eq!(
            cat.sleep_stage,
            SleepStage::DeepRem,
            "should enter DeepRem after 25 min of LightNrem (cycle={})",
            cat.sleep_cycle_secs
        );
        assert!(cat.sleep_pressure < pressure_after_1m);

        for _ in 0..6 {
            cat.step(&sleep_ctx, &profile);
        }
        assert_eq!(
            cat.sleep_stage,
            SleepStage::LightNrem,
            "should return to LightNrem after 6 min of DeepRem (cycle={})",
            cat.sleep_cycle_secs
        );

        let mut daily = PhysiologyState::new_adopted(&profile);
        let mut sleeping = false;
        let mut sleep_minutes: f32 = 0.0;
        let step_secs: f32 = 60.0;
        for minute in 0_u16..1_440_u16 {
            let hour = f32::from(minute) / 60.0;
            let crep = PhysiologyState::crepuscular_drive(hour, &daily.routine_bins);
            let circ_c = ((crep - 0.43) * 1.8).clamp(-1.0, 1.0);
            let h_u = 0.58 + 0.14 * circ_c;
            let h_l = 0.40 + 0.12 * circ_c;
            if !sleeping && daily.sleep_pressure >= h_u {
                sleeping = true;
            } else if sleeping && daily.sleep_pressure <= h_l {
                sleeping = false;
            }
            let mut ctx = base_ctx(step_secs, hour);
            ctx.is_sleeping = sleeping;
            daily.step(&ctx, &profile);
            if sleeping {
                sleep_minutes += 1.0;
            }
        }
        let sleep_hours = sleep_minutes / 60.0;
        assert!(
            (12.5..=15.8).contains(&sleep_hours),
            "Borbely sleep hours/day should target ~13-15h, got {sleep_hours}"
        );

        let mut dusk_pred = PhysiologyState::new_adopted(&profile);
        dusk_pred.predatory_energy = 0.20;
        let mut midday_pred = dusk_pred;
        dusk_pred.step(&base_ctx(3_600.0, 19.5), &profile);
        midday_pred.step(&base_ctx(3_600.0, 13.0), &profile);
        assert!(
            dusk_pred.predatory_energy > midday_pred.predatory_energy + 0.05,
            "predatory energy should build faster at dusk ({}) than midday ({})",
            dusk_pred.predatory_energy,
            midday_pred.predatory_energy
        );
    }

    #[test]
    fn petting_escalates_through_six_stages_respects_zones_trust_speed_and_decays() {
        let profile = sample_profile();

        let mut chin = PhysiologyState::new_adopted(&profile);
        let trust_before = chin.trust;
        let affection_before = chin.affection;
        let stage_chin = chin.apply_pet(2.0, PetZone::Chin, 0.20, &profile);
        assert_eq!(stage_chin, 0);
        assert!(chin.trust > trust_before);
        assert!(chin.affection > affection_before);

        let mut back = PhysiologyState::new_adopted(&profile);
        back.apply_pet(2.0, PetZone::Back, 0.20, &profile);
        assert!(
            back.stimulation_load > chin.stimulation_load * 1.8,
            "back ({}) should accumulate faster than chin ({})",
            back.stimulation_load,
            chin.stimulation_load
        );

        let mut belly_low_trust = PhysiologyState::new_adopted(&profile);
        belly_low_trust.trust = 0.25;
        let mut belly_high_trust = PhysiologyState::new_adopted(&profile);
        belly_high_trust.trust = 0.92;
        belly_low_trust.apply_pet(2.0, PetZone::Belly, 0.20, &profile);
        belly_high_trust.apply_pet(2.0, PetZone::Belly, 0.20, &profile);
        assert!(
            belly_low_trust.stimulation_load > belly_high_trust.stimulation_load * 3.0,
            "low-trust belly ({}) should spike much faster than high-trust belly ({})",
            belly_low_trust.stimulation_load,
            belly_high_trust.stimulation_load
        );

        let mut fast_back = PhysiologyState::new_adopted(&profile);
        fast_back.apply_pet(2.0, PetZone::Back, 1.50, &profile);
        assert!(
            fast_back.stimulation_load > back.stimulation_load * 2.5,
            "fast rough strokes ({}) should spike faster than gentle ({})",
            fast_back.stimulation_load,
            back.stimulation_load
        );

        let mut cascade = PhysiologyState::new_adopted(&profile);
        let probes = [
            (0.44_f32, 0_u8),
            (0.45, 1),
            (0.58, 2),
            (0.68, 3),
            (0.78, 4),
            (0.87, 5),
            (0.94, 6),
        ];
        for (load, expected_stage) in probes {
            cascade.stimulation_load = load;
            assert_eq!(
                cascade.overstim_stage(),
                expected_stage,
                "load {load} should map to stage {expected_stage}"
            );
            let cue = cascade.warning_cue();
            if expected_stage == 0 {
                assert!(cue.is_empty(), "stage 0 cue should be empty");
            } else {
                assert!(
                    !cue.is_empty(),
                    "stage {expected_stage} cue should be non-empty"
                );
            }
        }

        let mut continuous = PhysiologyState::new_adopted(&profile);
        let mut max_stage = 0_u8;
        for _ in 0..16 {
            let st = continuous.apply_pet(0.5, PetZone::Belly, 0.50, &profile);
            max_stage = max_stage.max(st);
        }
        assert_eq!(
            max_stage, 6,
            "sustained belly petting at low trust should reach stage 6"
        );

        let mut decay_cat = PhysiologyState::new_adopted(&profile);
        decay_cat.stimulation_load = 0.80;
        decay_cat.step(&base_ctx(55.0, 15.0), &profile);
        assert!(
            (decay_cat.stimulation_load - 0.40).abs() < 1.0e-3,
            "55s half-life should halve 0.80 to 0.40, got {}",
            decay_cat.stimulation_load
        );
    }

    #[test]
    fn routine_kde_wraps_cleanly_across_midnight_and_supports_bimodal_schedules() {
        let profile = sample_profile();
        let uniform = [ROUTINE_UNIFORM_INIT; 48];
        let mut night_owl = PhysiologyState::new_adopted(&profile);

        for _ in 0..4 {
            night_owl.apply_meal(FoodKind::Wet, 1.0, true, 23.85);
            night_owl.apply_meal(FoodKind::Wet, 1.0, true, 0.15);
        }

        let bin_47 = night_owl
            .routine_bins
            .get(47)
            .copied()
            .expect("bin 47 exists");
        let bin_0 = night_owl
            .routine_bins
            .first()
            .copied()
            .expect("bin 0 exists");
        let bin_24 = night_owl
            .routine_bins
            .get(24)
            .copied()
            .expect("bin 24 exists");

        assert!(
            bin_47 > bin_24 * 10.0 && bin_0 > bin_24 * 10.0,
            "midnight bins (47={bin_47}, 0={bin_0}) must peak strongly over noon (24={bin_24})"
        );

        let midnight_uniform = PhysiologyState::crepuscular_drive(0.0, &uniform);
        let midnight_learned = PhysiologyState::crepuscular_drive(0.0, &night_owl.routine_bins);
        assert!(
            midnight_learned > midnight_uniform + 0.12,
            "learned midnight drive ({midnight_learned}) should exceed baseline ({midnight_uniform})"
        );

        let mut bimodal = PhysiologyState::new_adopted(&profile);
        for _ in 0..5 {
            bimodal.apply_meal(FoodKind::Wet, 1.0, true, 8.0);
            bimodal.apply_meal(FoodKind::Wet, 1.0, true, 19.0);
        }
        let morning_bin = bimodal
            .routine_bins
            .get(16)
            .copied()
            .expect("bin 16 exists");
        let evening_bin = bimodal
            .routine_bins
            .get(38)
            .copied()
            .expect("bin 38 exists");
        let midpoint_bin = bimodal
            .routine_bins
            .get(27)
            .copied()
            .expect("bin 27 exists");

        assert!(
            morning_bin > midpoint_bin * 5.0 && evening_bin > midpoint_bin * 5.0,
            "bimodal peaks (08:00={morning_bin}, 19:00={evening_bin}) must not collapse to 13:30 ({midpoint_bin})"
        );
    }

    #[test]
    fn zero_guilt_floor_care_actions_and_snapshot_round_trip_work_cleanly() {
        let profile = sample_profile();
        let mut away_cat = PhysiologyState::new_adopted(&profile);
        away_cat.hunger = 0.99;
        away_cat.thirst = 0.96;
        away_cat.trust = 0.02;
        away_cat.valence = -0.85;
        away_cat.apply_zero_guilt_floor();

        assert!((away_cat.hunger - 0.72).abs() < 1.0e-5);
        assert!((away_cat.thirst - 0.65).abs() < 1.0e-5);
        assert!((away_cat.trust - 0.15).abs() < 1.0e-5);
        assert!(away_cat.valence >= -0.20);

        let mut healthy = PhysiologyState::new_adopted(&profile);
        healthy.hunger = 0.30;
        healthy.thirst = 0.20;
        healthy.trust = 0.75;
        healthy.apply_zero_guilt_floor();
        assert!((healthy.hunger - 0.30).abs() < 1.0e-5);
        assert!((healthy.thirst - 0.20).abs() < 1.0e-5);
        assert!((healthy.trust - 0.75).abs() < 1.0e-5);

        let mut bonded = PhysiologyState::new_adopted(&profile);
        let t0 = bonded.trust;
        let v0 = bonded.valence;
        bonded.apply_slow_blink(&profile);
        assert!(bonded.trust > t0);
        assert!(bonded.valence > v0);

        bonded.grooming_need = 0.70;
        let a0 = bonded.affection;
        let v1 = bonded.valence;
        bonded.apply_brush();
        assert!(bonded.affection > a0);
        assert!(bonded.grooming_need < 0.45);
        assert!(bonded.valence > v1);

        let snap = bonded.to_snapshot();
        let restored =
            PhysiologyState::from_snapshot(&snap, SleepStage::DeepRem, bonded.routine_bins);
        assert!((restored.hunger - bonded.hunger).abs() < 1.0e-6);
        assert!((restored.thirst - bonded.thirst).abs() < 1.0e-6);
        assert!((restored.trust - bonded.trust).abs() < 1.0e-6);
        assert!((restored.affection - bonded.affection).abs() < 1.0e-6);
        assert_eq!(restored.sleep_stage, SleepStage::DeepRem);
        assert!((restored.sleep_cycle_secs - NREM_DURATION_SECS).abs() < 1.0e-5);

        let bad_snap = DrivesSnapshot {
            hunger: f32::NAN,
            thirst: -5.0,
            sleep_pressure: 3.0,
            predatory_energy: f32::INFINITY,
            social_need: 0.5,
            grooming_need: 0.5,
            stimulation_load: -1.0,
            valence: -9.0,
            arousal: 9.0,
            trust: f32::NAN,
            affection: 0.4,
        };
        let sanitized =
            PhysiologyState::from_snapshot(&bad_snap, SleepStage::Awake, [f32::NAN; 48]);
        assert!((0.0..=1.0).contains(&sanitized.hunger));
        assert!((0.0..=1.0).contains(&sanitized.thirst));
        assert!((0.0..=1.0).contains(&sanitized.sleep_pressure));
        assert!((-1.0..=1.0).contains(&sanitized.valence));
        assert!((0.0..=1.0).contains(&sanitized.trust));
    }

    #[test]
    fn overstim_hysteresis_ten_zones_against_fur_sulk_and_drowsy_precedence_hold() {
        let profile = sample_profile();

        let mut hyst = PhysiologyState::new_adopted(&profile);
        hyst.stimulation_load = 0.60;
        assert_eq!(hyst.refresh_overstim_stage(), 2);
        hyst.stimulation_load = 0.55;
        assert_eq!(
            hyst.overstim_stage(),
            2,
            "stage 2 must hold inside 0.53..0.58 hysteresis band"
        );
        hyst.stimulation_load = 0.51;
        assert_eq!(
            hyst.overstim_stage(),
            1,
            "stage 2 must release below 0.53 exit threshold"
        );

        let mut with_fur = PhysiologyState::new_adopted(&profile);
        let mut against_fur = PhysiologyState::new_adopted(&profile);
        with_fur.apply_pet_directed(1.5, PetZone::Back, 0.25, 0.9, &profile);
        against_fur.apply_pet_directed(1.5, PetZone::Back, 0.25, -0.9, &profile);
        assert!(
            against_fur.stimulation_load > with_fur.stimulation_load * 2.0,
            "against-fur back stroke ({}) must spike >2x with-fur ({})",
            against_fur.stimulation_load,
            with_fur.stimulation_load
        );
        assert!(against_fur.valence < with_fur.valence);

        let mut neck = PhysiologyState::new_adopted(&profile);
        neck.trust = 0.50;
        let neck_val0 = neck.valence;
        neck.apply_pet_directed(1.0, PetZone::NeckChest, 0.20, 1.0, &profile);
        assert!(neck.valence > neck_val0);
        assert!(neck.is_affiliative_pet_zone(PetZone::NeckChest, &profile));
        assert!(!neck.is_affiliative_pet_zone(PetZone::TailShaft, &profile));
        assert!(!neck.is_affiliative_pet_zone(PetZone::Belly, &profile));

        let mut overstim_drowsy = PhysiologyState::new_adopted(&profile);
        overstim_drowsy.sleep_pressure = 0.85;
        overstim_drowsy.stimulation_load = 0.72;
        overstim_drowsy.overstim_stage_latched = 3;
        overstim_drowsy.step(&base_ctx(0.5, 13.0), &profile);
        assert_eq!(
            overstim_drowsy.sleep_stage,
            SleepStage::Awake,
            "overstim stage >= 2 must override Drowsy"
        );

        let mut sulk_cat = PhysiologyState::new_adopted(&profile);
        for _ in 0..20 {
            sulk_cat.apply_pet_directed(0.5, PetZone::Belly, 0.6, -0.5, &profile);
        }
        assert_eq!(sulk_cat.overstim_stage(), 6);
        assert!(sulk_cat.sulk_timer_s >= 20.0);
        let sulk0 = sulk_cat.sulk_timer_s;
        sulk_cat.step(&base_ctx(10.0, 14.0), &profile);
        assert!(sulk_cat.sulk_timer_s < sulk0);
    }

    #[test]
    fn meal_window_anticipation_shifts_to_learned_routine_bins() {
        let profile = sample_profile();
        let mut custom = PhysiologyState::new_adopted(&profile);
        let prior_19 = PhysiologyState::meal_window_anticipation(19.0, &custom.routine_bins, false);
        let prior_13 = PhysiologyState::meal_window_anticipation(13.0, &custom.routine_bins, false);
        assert!(
            prior_19 > prior_13 + 0.30,
            "before meals, fallback prior should favor 19:00 ({prior_19}) over 13:00 ({prior_13})"
        );

        for _ in 0..6 {
            custom.apply_meal(FoodKind::Wet, 1.0, true, 13.0);
        }
        let learned_1240 =
            PhysiologyState::meal_window_anticipation(12.67, &custom.routine_bins, false);
        let learned_1900 =
            PhysiologyState::meal_window_anticipation(19.0, &custom.routine_bins, false);
        assert!(
            learned_1240 > learned_1900 + 0.25,
            "after consistent 13:00 meals, 12:40 anticipation ({learned_1240}) must beat 19:00 ({learned_1900})"
        );
    }
}
