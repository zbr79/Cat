use crate::physiology::PhysiologyState;
use crate::types::{
    ActionClip, BreedBehaviorProfile, DrivesSnapshot, FoleyKind, FoodKind, IntentionKind, PetZone,
    PostureState, QuirkTag, Rng64, RoomAnchorId, RoomSnapshot, SensoryInput, SleepStage, VocalKind,
};

const WALK_SPEED: f32 = 0.16;
const STALK_SPEED: f32 = 0.12;
const LUNGE_SPEED: f32 = 0.28;
const RETREAT_SPEED: f32 = 0.34;
const ZOOMIES_SPEED: f32 = 0.44;
const ARRIVAL_EPS: f32 = 0.025;
const WATER_LAP_PERIOD_SECS: f32 = 1.0 / 3.5;
const INTENTION_COUNT: usize = 13;

/// Per-tick world, physiological, and sensory inputs consumed by [`BrainState::step`].
// ALLOW-GATE: BrainInput mirrors the explicit live cue flags passed from CatSimulation.
#[allow(clippy::struct_excessive_bools)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BrainInput {
    pub dt_secs: f32,
    pub local_hour: f32,
    pub crepuscular: f32,
    pub drives: DrivesSnapshot,
    pub sleep_stage: SleepStage,
    pub overstim_stage: u8,
    pub room: RoomSnapshot,
    pub sunbeam_warmth: f32,
    pub sunbeam_pos: (f32, f32),
    pub food_pos: (f32, f32),
    pub water_pos: (f32, f32),
    pub anchor_positions: [(RoomAnchorId, (f32, f32)); 9],
    pub sensory: SensoryInput,
    pub food_just_served: bool,
    pub slow_blink_received: bool,
    pub idle_user_secs: f32,
    pub routine_bins: [f32; 48],
    pub sulk_timer_s: f32,
    pub welcome_home_trigger: bool,
    pub call_target: Option<(f32, f32)>,
}

/// Per-tick locomotion, telegraphing, ritual, audio, consumption, and power-FPS outputs from [`BrainState::step`].
// ALLOW-GATE: BrainOutput exposes the boolean activity and reunion flags mandated by the brain contract.
#[allow(clippy::struct_excessive_bools)]
#[derive(Debug, Clone, PartialEq)]
pub struct BrainOutput {
    pub x: f32,
    pub y: f32,
    pub facing_right: bool,
    pub vx: f32,
    pub vy: f32,
    pub anchor: RoomAnchorId,
    pub posture: PostureState,
    pub sleep_stage: SleepStage,
    pub action: ActionClip,
    pub intention: IntentionKind,
    pub status_line: String,
    pub vocal_event: VocalKind,
    pub extra_vocal_event: VocalKind,
    pub foley_event: FoleyKind,
    pub ate_portion: f32,
    pub drank_portion: f32,
    pub is_sleeping: bool,
    pub is_grooming: bool,
    pub is_playing: bool,
    pub is_social: bool,
    pub target_fps: u32,
    pub target_x: f32,
    pub target_y: f32,
    pub look_target_x: f32,
    pub look_target_y: f32,
    pub telegraph_s: f32,
    pub move_speed: f32,
    pub action_phase: f32,
    pub welcome_home_active: bool,
}

/// Outcome of a deterministic 5-minute offline macro-tick evaluated by [`BrainState::step_offline_bucket`].
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct OfflineBucketOutcome {
    pub intention: IntentionKind,
    pub anchor: RoomAnchorId,
    pub posture: PostureState,
    pub slept: bool,
    pub ate_portion: f32,
    pub drank_portion: f32,
    pub groomed: bool,
    pub played: bool,
}

/// Persistent autonomous AI mind state combining IAUS Utility AI, cooldowns, telegraphing, and ritual HFSM.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BrainState {
    pub x: f32,
    pub y: f32,
    pub facing_right: bool,
    pub anchor: RoomAnchorId,
    pub posture: PostureState,
    pub intention: IntentionKind,
    pub action: ActionClip,
    pub ritual_phase: u8,
    pub ritual_timer_s: f32,
    pub dwell_secs: f32,
    pub vocal_cooldown_s: f32,
    pub foley_timer_s: f32,
    pub paw_step_accum: f32,
    pub disengage_timer_s: f32,
    pub pending_intention: Option<IntentionKind>,
    pub cooldown_s: [f32; INTENTION_COUNT],
    pub last_completed: [Option<IntentionKind>; 3],
    pub scratch_need: f32,
    pub boredom: f32,
    pub target_x: f32,
    pub target_y: f32,
    pub look_target_x: f32,
    pub look_target_y: f32,
    pub telegraph_s: f32,
    pub cur_speed: f32,
    pub action_phase: f32,
    pub window_bout_s: f32,
    pub drink_will_tap: bool,
    pub custom_target: Option<(f32, f32)>,
    pub welcome_home_secs: f32,
    pub micro_action_timer_s: f32,
    pub micro_action_remaining_s: f32,
    pub micro_action_clip: ActionClip,
    pub heard_food_pending: bool,
}

struct UtilityContext<'a> {
    local_hour: f32,
    crepuscular: f32,
    drives: &'a DrivesSnapshot,
    sleep_stage: SleepStage,
    overstim_stage: u8,
    room: &'a RoomSnapshot,
    sunbeam_warmth: f32,
    user_present: bool,
    disengage_timer_s: f32,
    sulk_timer_s: f32,
    scratch_need: f32,
    boredom: f32,
    routine_bins: &'a [f32; 48],
    cooldown_s: &'a [f32; INTENTION_COUNT],
    last_completed: [Option<IntentionKind>; 3],
    offline: bool,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum ActivityMode {
    Idle,
    Sleeping,
    Grooming,
    Playing,
    Social,
}

struct RitualFrame {
    vx: f32,
    vy: f32,
    sleep_stage: SleepStage,
    vocal_event: VocalKind,
    foley_event: FoleyKind,
    ate_portion: f32,
    drank_portion: f32,
    activity: ActivityMode,
    completed: bool,
    action_phase: f32,
}

impl BrainState {
    /// Initializes a calm, alert cat mind positioned at `anchor` and normalized coordinates `pos`.
    #[must_use]
    pub const fn new_at(anchor: RoomAnchorId, pos: (f32, f32)) -> Self {
        Self {
            x: pos.0,
            y: pos.1,
            facing_right: true,
            anchor,
            posture: PostureState::Sit,
            intention: IntentionKind::Patrol,
            action: ActionClip::None,
            ritual_phase: 1,
            ritual_timer_s: 0.0,
            dwell_secs: 0.0,
            vocal_cooldown_s: 0.0,
            foley_timer_s: 0.0,
            paw_step_accum: 0.0,
            disengage_timer_s: 0.0,
            pending_intention: None,
            cooldown_s: [0.0; INTENTION_COUNT],
            last_completed: [None; 3],
            scratch_need: 0.35,
            boredom: 0.15,
            target_x: pos.0,
            target_y: pos.1,
            look_target_x: pos.0,
            look_target_y: pos.1,
            telegraph_s: 0.0,
            cur_speed: 0.0,
            action_phase: 0.0,
            window_bout_s: 55.0,
            drink_will_tap: true,
            custom_target: None,
            welcome_home_secs: 0.0,
            micro_action_timer_s: 16.0,
            micro_action_remaining_s: 0.0,
            micro_action_clip: ActionClip::None,
            heard_food_pending: false,
        }
    }

    /// Requests a specific high-level intention cleanly (used by `trigger_action`), respecting retreat safety.
    pub fn request_intention(
        &mut self,
        intention: IntentionKind,
        anchor: RoomAnchorId,
        target: (f32, f32),
        rng: &mut Rng64,
    ) {
        if self.intention == IntentionKind::Retreat {
            return;
        }
        self.intention = intention;
        self.anchor = anchor;
        self.custom_target = None;
        self.dwell_secs = 0.0;
        self.ritual_phase = 0;
        self.ritual_timer_s = 0.0;
        self.pending_intention = None;
        self.micro_action_remaining_s = 0.0;
        self.micro_action_clip = ActionClip::None;
        self.target_x = target.0;
        self.target_y = target.1;
        self.look_target_x = target.0;
        self.look_target_y = target.1;
        let dist = distance((self.x, self.y), target);
        self.telegraph_s = if dist > ARRIVAL_EPS * 2.0 {
            0.38 + rng.next_f32() * 0.22
        } else {
            0.0
        };
        self.action = if self.telegraph_s > 0.0 {
            ActionClip::OrientLook
        } else {
            ActionClip::None
        };
        if matches!(intention, IntentionKind::PlayStalk) {
            self.posture = PostureState::CrouchStalk;
        } else if self.telegraph_s <= 0.0 {
            self.posture = PostureState::Stand;
        }
    }

    /// Triggers an immediate brief in-place micro-action (`CuriosityFreeze`, `StretchWake`, `GroomFace`).
    pub fn trigger_micro_action(&mut self, clip: ActionClip, duration_s: f32) {
        if self.intention == IntentionKind::Retreat {
            return;
        }
        self.micro_action_clip = clip;
        self.micro_action_remaining_s = duration_s.clamp(0.5, 6.0);
        self.action = clip;
        if clip == ActionClip::StretchWake {
            self.posture = PostureState::StretchBow;
        } else if clip == ActionClip::GroomFace {
            self.posture = PostureState::Sit;
        }
    }

    fn tick_timers_and_drives(&mut self, dt: f32, input: &BrainInput) {
        self.vocal_cooldown_s = (self.vocal_cooldown_s - dt).max(0.0);
        self.foley_timer_s = (self.foley_timer_s - dt).max(0.0);
        self.disengage_timer_s = (self.disengage_timer_s - dt).max(0.0);
        self.welcome_home_secs = (self.welcome_home_secs - dt).max(0.0);
        self.dwell_secs += dt;
        self.ritual_timer_s += dt;
        for cd in &mut self.cooldown_s {
            *cd = (*cd - dt).max(0.0);
        }

        let awake_now = !matches!(
            self.intention,
            IntentionKind::Sleep | IntentionKind::SunbeamNap
        );
        if awake_now {
            self.scratch_need = (self.scratch_need + dt * 0.0016).clamp(0.0, 1.0);
            if self.cur_speed < 0.01 {
                self.boredom = (self.boredom + dt * 0.0045).clamp(0.0, 1.0);
            }
        }

        if input.food_just_served && has_edible_food(&input.room) {
            self.heard_food_pending = true;
        }
    }

    /// Advances the 3-tier interrupt hierarchy, IAUS Utility AI, telegraphing, and ritual HFSM by `input.dt_secs`.
    #[must_use]
    pub fn step(
        &mut self,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> BrainOutput {
        let dt = sanitize_dt(input.dt_secs);
        let prev_dwell = self.dwell_secs;
        self.tick_timers_and_drives(dt, input);

        let mut interrupt_vocal = VocalKind::None;
        let tier0_fired = self.check_tier0_interrupt(input, profile, &mut interrupt_vocal);
        let mut replanned_this_tick = false;
        if !tier0_fired {
            let tier1_fired = self.check_tier1_interrupt(input, profile, rng, &mut interrupt_vocal);
            if !tier1_fired {
                replanned_this_tick =
                    self.maybe_replan_live(input, profile, rng, prev_dwell, false);
            }
        }

        let mut frame = self.step_ritual(dt, input, profile, rng);
        self.step_spontaneous_micro_action(dt, input, &mut frame, rng);

        let mut extra_vocal_event = VocalKind::None;
        if frame.vocal_event == VocalKind::None {
            frame.vocal_event = interrupt_vocal;
        } else if interrupt_vocal != VocalKind::None {
            extra_vocal_event = interrupt_vocal;
        }

        if frame.completed && !tier0_fired {
            self.record_completed(self.intention, input);
            if let Some(pending) = self.pending_intention.take() {
                self.enter_intention(pending, input, profile, rng);
            } else if !replanned_this_tick {
                let _ = self.maybe_replan_live(input, profile, rng, prev_dwell, true);
            }
        }

        let is_sleeping = frame.activity == ActivityMode::Sleeping;
        let is_grooming = frame.activity == ActivityMode::Grooming;
        let is_playing = frame.activity == ActivityMode::Playing;
        let is_social = frame.activity == ActivityMode::Social;
        let move_speed = frame.vx.hypot(frame.vy);
        self.cur_speed = move_speed;
        self.action_phase = frame.action_phase.clamp(0.0, 1.0);
        let is_moving = move_speed > 0.003;
        let target_fps = compute_target_fps(
            input,
            is_moving,
            is_sleeping,
            is_playing,
            self.posture,
            self.action,
        );
        let status_line = human_status_line(
            self.intention,
            self.posture,
            frame.sleep_stage,
            self.action,
            self.anchor,
        );

        BrainOutput {
            x: self.x,
            y: self.y,
            facing_right: self.facing_right,
            vx: frame.vx,
            vy: frame.vy,
            anchor: self.anchor,
            posture: self.posture,
            sleep_stage: frame.sleep_stage,
            action: self.action,
            intention: self.intention,
            status_line,
            vocal_event: frame.vocal_event,
            extra_vocal_event,
            foley_event: frame.foley_event,
            ate_portion: frame.ate_portion,
            drank_portion: frame.drank_portion,
            is_sleeping,
            is_grooming,
            is_playing,
            is_social,
            target_fps,
            target_x: self.target_x,
            target_y: self.target_y,
            look_target_x: self.look_target_x,
            look_target_y: self.look_target_y,
            telegraph_s: self.telegraph_s,
            move_speed,
            action_phase: self.action_phase,
            welcome_home_active: self.welcome_home_secs > 0.0,
        }
    }

    /// Evaluates one deterministic 5-minute offline macro-tick using the shared IAUS Utility AI.
    // ALLOW-GATE: Parameter list is fixed by the Wave B2 brain offline-bucket API contract.
    #[allow(clippy::too_many_arguments)]
    #[must_use]
    pub fn step_offline_bucket(
        &mut self,
        local_hour: f32,
        crepuscular: f32,
        drives: &DrivesSnapshot,
        room: &RoomSnapshot,
        sunbeam_warmth: f32,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> OfflineBucketOutcome {
        for cd in &mut self.cooldown_s {
            *cd = (*cd - 300.0).max(0.0);
        }
        let sleep_stage = if matches!(
            self.intention,
            IntentionKind::Sleep | IntentionKind::SunbeamNap
        ) {
            SleepStage::LightNrem
        } else {
            SleepStage::Awake
        };
        if sleep_stage == SleepStage::Awake {
            self.scratch_need = (self.scratch_need + 0.18).clamp(0.0, 1.0);
        }
        let uniform_bins = [1.0 / 48.0; 48];
        let ctx = UtilityContext {
            local_hour,
            crepuscular: clamp01(crepuscular),
            drives,
            sleep_stage,
            overstim_stage: 0,
            room,
            sunbeam_warmth: clamp01(sunbeam_warmth),
            user_present: false,
            disengage_timer_s: 0.0,
            sulk_timer_s: 0.0,
            scratch_need: self.scratch_need,
            boredom: self.boredom,
            routine_bins: &uniform_bins,
            cooldown_s: &self.cooldown_s,
            last_completed: self.last_completed,
            offline: true,
        };
        let chosen = select_intention(&ctx, self.intention, self.dwell_secs, profile, rng);
        if chosen == self.intention {
            self.dwell_secs += 300.0;
        } else {
            self.intention = chosen;
            self.dwell_secs = 0.0;
        }
        if chosen == IntentionKind::ScratchPost {
            self.scratch_need = 0.0;
        }

        let anchor = choose_offline_anchor(chosen, sunbeam_warmth, profile, rng);
        let warmth = if anchor == RoomAnchorId::SunbeamRug {
            clamp01(sunbeam_warmth)
        } else {
            0.45
        };
        let posture = match chosen {
            IntentionKind::Sleep | IntentionKind::SunbeamNap => choose_sleep_posture(
                drives.trust,
                warmth,
                SleepStage::LightNrem,
                drives.arousal,
                profile,
            ),
            IntentionKind::Eat | IntentionKind::Drink => PostureState::CrouchEat,
            IntentionKind::PlayStalk => PostureState::CrouchStalk,
            IntentionKind::ScratchPost => PostureState::ScratchUpright,
            IntentionKind::Groom
            | IntentionKind::WindowWatch
            | IntentionKind::BegAtBowl
            | IntentionKind::SeekPlayer => PostureState::Sit,
            IntentionKind::Patrol | IntentionKind::Zoomies | IntentionKind::Retreat => {
                PostureState::Stand
            }
        };

        let slept = matches!(chosen, IntentionKind::Sleep | IntentionKind::SunbeamNap);
        let ate_portion = if chosen == IntentionKind::Eat && has_edible_food(room) {
            room.food_fill.min(0.28 + 0.12 * clamp01(drives.hunger))
        } else {
            0.0
        };
        let drank_portion = if chosen == IntentionKind::Drink && room.water_fill > 0.02 {
            room.water_fill.min(0.18 + 0.10 * clamp01(drives.thirst))
        } else {
            0.0
        };
        let groomed = chosen == IntentionKind::Groom || ate_portion > 0.0;
        let played = matches!(
            chosen,
            IntentionKind::PlayStalk | IntentionKind::Zoomies | IntentionKind::ScratchPost
        );

        self.anchor = anchor;
        self.posture = posture;
        self.action = ActionClip::None;
        self.ritual_phase = if slept { 2 } else { 1 };
        self.ritual_timer_s = 0.0;
        self.telegraph_s = 0.0;

        OfflineBucketOutcome {
            intention: chosen,
            anchor,
            posture,
            slept,
            ate_portion,
            drank_portion,
            groomed,
            played,
        }
    }

    /// Formats a warm plain-English status line describing what the cat is doing right now.
    #[must_use]
    pub fn human_status_line(
        intention: IntentionKind,
        posture: PostureState,
        sleep_stage: SleepStage,
        action: ActionClip,
        anchor: RoomAnchorId,
    ) -> String {
        human_status_line(intention, posture, sleep_stage, action, anchor)
    }

    fn record_completed(&mut self, done: IntentionKind, input: &BrainInput) {
        self.last_completed = [Some(done), self.last_completed[0], self.last_completed[1]];
        let cd = match done {
            IntentionKind::Sleep | IntentionKind::SunbeamNap => {
                if let Some(s) = self
                    .cooldown_s
                    .get_mut(usize::from(IntentionKind::Sleep.as_u8()))
                {
                    *s = 300.0;
                }
                if let Some(s) = self
                    .cooldown_s
                    .get_mut(usize::from(IntentionKind::SunbeamNap.as_u8()))
                {
                    *s = 300.0;
                }
                300.0
            }
            IntentionKind::ScratchPost => {
                self.scratch_need = 0.0;
                210.0
            }
            IntentionKind::Eat => {
                if input.drives.hunger < 0.65 {
                    180.0
                } else {
                    20.0
                }
            }
            IntentionKind::Drink => {
                if input.drives.thirst < 0.65 {
                    150.0
                } else {
                    20.0
                }
            }
            IntentionKind::Groom => 120.0,
            IntentionKind::WindowWatch | IntentionKind::BegAtBowl => 90.0,
            IntentionKind::Patrol => {
                self.boredom = (self.boredom - 0.35).max(0.0);
                45.0
            }
            IntentionKind::PlayStalk => {
                self.boredom = (self.boredom - 0.45).max(0.0);
                45.0
            }
            IntentionKind::Zoomies => {
                self.boredom = 0.0;
                240.0
            }
            IntentionKind::SeekPlayer => {
                self.custom_target = None;
                55.0
            }
            IntentionKind::Retreat => 12.0,
        };
        if let Some(slot) = self.cooldown_s.get_mut(usize::from(done.as_u8())) {
            *slot = cd;
        }
    }

    fn check_tier0_interrupt(
        &mut self,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        vocal_out: &mut VocalKind,
    ) -> bool {
        let overstim_hit = input.overstim_stage >= 6;
        let boundary_bias = if has_quirk(profile, QuirkTag::GentleBoundary) {
            0.25
        } else {
            0.0
        };
        let startle_speed = (2.6 - 0.9 * clamp01(profile.neuroticism) - boundary_bias).max(1.35);
        let pointer_dist = distance(
            (self.x, self.y),
            (input.sensory.pointer_x, input.sensory.pointer_y),
        );
        let startle_hit = !input.sensory.toy_active
            && input.sensory.pointer_speed > startle_speed
            && pointer_dist < 0.22
            && input.drives.trust < 0.80;

        if !(overstim_hit || startle_hit) || self.intention == IntentionKind::Retreat {
            return false;
        }

        self.intention = IntentionKind::Retreat;
        self.anchor = choose_retreat_anchor(self.x, self.y, input, profile);
        let safe_pos = anchor_position(self.anchor, input);
        self.target_x = safe_pos.0;
        self.target_y = safe_pos.1;
        self.look_target_x = safe_pos.0;
        self.look_target_y = safe_pos.1;
        self.telegraph_s = 0.0;
        self.custom_target = None;
        self.pending_intention = None;
        self.micro_action_remaining_s = 0.0;
        self.micro_action_clip = ActionClip::None;
        self.posture = PostureState::Stand;
        self.action = ActionClip::GentlePawPush;
        self.ritual_phase = 0;
        self.ritual_timer_s = 0.0;
        self.dwell_secs = 0.0;
        self.disengage_timer_s = if has_quirk(profile, QuirkTag::GentleBoundary) {
            18.0
        } else {
            14.0
        };

        let sensitive_zone = matches!(
            input.sensory.pet_zone,
            PetZone::Belly | PetZone::Paws | PetZone::TailShaft
        );
        let hiss_on_overstim = overstim_hit
            && (profile.neuroticism > 0.40
                || has_quirk(profile, QuirkTag::GentleBoundary)
                || sensitive_zone);
        let hiss_on_startle = startle_hit && !overstim_hit && profile.neuroticism > 0.60;
        if (hiss_on_startle || hiss_on_overstim) && self.vocal_cooldown_s <= 0.0 {
            *vocal_out = VocalKind::HissSoft;
            self.vocal_cooldown_s = 8.0;
        }
        true
    }

    fn wake_or_seek_player(
        &mut self,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) {
        if matches!(
            self.intention,
            IntentionKind::Sleep | IntentionKind::SunbeamNap
        ) && self.ritual_phase == 2
        {
            self.pending_intention = Some(IntentionKind::SeekPlayer);
            self.ritual_phase = 3;
            self.ritual_timer_s = 0.0;
            self.posture = PostureState::StretchBow;
            self.action = ActionClip::StretchWake;
        } else {
            self.enter_intention(IntentionKind::SeekPlayer, input, profile, rng);
        }
    }

    fn check_tier1_interrupt(
        &mut self,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
        vocal_out: &mut VocalKind,
    ) -> bool {
        if self.intention == IntentionKind::Retreat {
            return false;
        }

        if input.welcome_home_trigger {
            self.welcome_home_secs = 12.0;
            self.wake_or_seek_player(input, profile, rng);
            *vocal_out = if has_quirk(profile, QuirkTag::QuietCompanion)
                && profile.vocal_chattiness < 0.30
            {
                VocalKind::MeowSoft
            } else {
                VocalKind::TrillGreet
            };
            self.vocal_cooldown_s = vocal_cooldown_for(5.0, profile);
            return true;
        }

        if let Some((cx, cy)) = input.call_target
            && input.overstim_stage < 3
            && self.disengage_timer_s <= 0.0
            && input.sulk_timer_s <= 0.0
            && input.sleep_stage != SleepStage::DeepRem
        {
            self.custom_target = Some((cx.clamp(0.08, 0.92), cy.clamp(0.32, 0.90)));
            self.wake_or_seek_player(input, profile, rng);
            return true;
        }

        if (input.food_just_served || self.heard_food_pending) && has_edible_food(&input.room) {
            let can_wake = match input.sleep_stage {
                SleepStage::Awake | SleepStage::Drowsy => true,
                SleepStage::LightNrem => input.drives.hunger > 0.20,
                SleepStage::DeepRem => input.drives.hunger > 0.70,
            };
            let willing = input.room.food_kind == FoodKind::Treat || input.drives.hunger >= 0.14;
            if can_wake && willing {
                self.heard_food_pending = false;
                self.enter_intention(IntentionKind::Eat, input, profile, rng);
                let trill_prob = vocal_probability(0.45, profile, true);
                if rng.next_f32() < trill_prob {
                    *vocal_out = VocalKind::TrillGreet;
                    self.vocal_cooldown_s = vocal_cooldown_for(4.0, profile);
                }
                return true;
            }
            if !willing {
                self.heard_food_pending = false;
            }
        }

        let awake_or_drowsy = matches!(input.sleep_stage, SleepStage::Awake | SleepStage::Drowsy);
        if input.sensory.toy_active
            && awake_or_drowsy
            && self.disengage_timer_s <= 0.0
            && input.overstim_stage < 3
            && input.drives.sleep_pressure < 0.85
            && self.intention != IntentionKind::PlayStalk
            && (self.intention != IntentionKind::Eat || input.drives.hunger < 0.55)
        {
            let toy_interesting = input.sensory.toy_speed > 0.02
                || input.drives.predatory_energy > 0.15
                || profile.extraversion > 0.35;
            if toy_interesting {
                self.enter_intention(IntentionKind::PlayStalk, input, profile, rng);
                return true;
            }
        }

        if input.slow_blink_received
            && awake_or_drowsy
            && self.disengage_timer_s <= 0.0
            && input.overstim_stage < 2
            && input.sulk_timer_s <= 0.0
            && !matches!(self.intention, IntentionKind::Eat | IntentionKind::Drink)
        {
            self.enter_intention(IntentionKind::SeekPlayer, input, profile, rng);
            if self.vocal_cooldown_s <= 0.0
                && rng.next_f32() < vocal_probability(0.35, profile, true)
            {
                *vocal_out = if has_quirk(profile, QuirkTag::ChattyGreeter)
                    || profile.vocal_chattiness > 0.65
                {
                    VocalKind::TrillGreet
                } else {
                    VocalKind::MeowSoft
                };
                self.vocal_cooldown_s = vocal_cooldown_for(5.5, profile);
            }
            return true;
        }

        false
    }

    fn maybe_replan_live(
        &mut self,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
        prev_dwell: f32,
        ritual_completed: bool,
    ) -> bool {
        let invalid = intention_invalid(self.intention, input, self.disengage_timer_s);
        let min_dwell = min_dwell_secs(self.intention, self.ritual_phase, profile);
        let interval = if matches!(
            self.intention,
            IntentionKind::Sleep | IntentionKind::SunbeamNap
        ) {
            10.0
        } else {
            4.0
        };
        let crossed_cadence = self.dwell_secs >= min_dwell
            && (self.dwell_secs / interval).floor() > (prev_dwell / interval).floor();

        if !ritual_completed && !invalid && !crossed_cadence {
            return false;
        }

        let ctx = UtilityContext {
            local_hour: input.local_hour,
            crepuscular: clamp01(input.crepuscular),
            drives: &input.drives,
            sleep_stage: input.sleep_stage,
            overstim_stage: input.overstim_stage,
            room: &input.room,
            sunbeam_warmth: clamp01(input.sunbeam_warmth),
            user_present: input.idle_user_secs < 180.0,
            disengage_timer_s: self.disengage_timer_s,
            sulk_timer_s: input.sulk_timer_s,
            scratch_need: self.scratch_need,
            boredom: self.boredom,
            routine_bins: &input.routine_bins,
            cooldown_s: &self.cooldown_s,
            last_completed: self.last_completed,
            offline: false,
        };
        let hysteresis_dwell = if ritual_completed || invalid {
            900.0
        } else {
            self.dwell_secs
        };
        let chosen = select_intention(&ctx, self.intention, hysteresis_dwell, profile, rng);
        if chosen != self.intention || ritual_completed || invalid {
            if matches!(
                self.intention,
                IntentionKind::Sleep | IntentionKind::SunbeamNap
            ) && self.ritual_phase == 2
                && !matches!(chosen, IntentionKind::Sleep | IntentionKind::SunbeamNap)
                && !ritual_completed
            {
                self.pending_intention = Some(chosen);
                self.ritual_phase = 3;
                self.ritual_timer_s = 0.0;
                self.posture = PostureState::StretchBow;
                self.action = ActionClip::StretchWake;
                return true;
            }
            self.enter_intention(chosen, input, profile, rng);
            return true;
        }
        false
    }

    fn enter_intention(
        &mut self,
        intention: IntentionKind,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) {
        let prev_anchor = self.anchor;
        self.intention = intention;
        self.dwell_secs = 0.0;
        self.ritual_phase = 0;
        self.ritual_timer_s = 0.0;
        self.micro_action_remaining_s = 0.0;
        self.micro_action_clip = ActionClip::None;
        if intention != IntentionKind::SeekPlayer {
            self.custom_target = None;
        }
        self.anchor = choose_live_anchor(intention, prev_anchor, input, profile, rng);
        if intention == IntentionKind::WindowWatch {
            self.window_bout_s = 35.0 + rng.next_f32() * 45.0;
        }
        if intention == IntentionKind::Drink {
            let tap_prob =
                if has_quirk(profile, QuirkTag::FountainSnob) && !input.room.fountain_active {
                    0.85
                } else {
                    (0.20 + 0.50 * clamp01(profile.water_curiosity)).clamp(0.18, 0.72)
                };
            self.drink_will_tap = rng.next_f32() < tap_prob;
        }

        let target = if intention == IntentionKind::SeekPlayer {
            self.custom_target
                .unwrap_or_else(|| anchor_position(self.anchor, input))
        } else if intention == IntentionKind::PlayStalk && input.sensory.toy_active {
            (
                input.sensory.toy_x.clamp(0.12, 0.88),
                input.sensory.toy_y.clamp(0.42, 0.88),
            )
        } else {
            anchor_position(self.anchor, input)
        };
        self.target_x = target.0;
        self.target_y = target.1;
        self.look_target_x = target.0;
        self.look_target_y = target.1;

        let dist = distance((self.x, self.y), target);
        self.telegraph_s = if intention != IntentionKind::Retreat && dist > ARRIVAL_EPS * 2.0 {
            if intention == IntentionKind::PlayStalk {
                0.35 + rng.next_f32() * 0.12
            } else {
                0.38 + rng.next_f32() * 0.24
            }
        } else {
            0.0
        };

        if self.telegraph_s > 0.0 {
            self.action = ActionClip::OrientLook;
            if (target.0 - self.x).abs() > 0.01 {
                self.facing_right = target.0 > self.x;
            }
        } else {
            self.action = ActionClip::None;
        }

        if matches!(intention, IntentionKind::PlayStalk) {
            self.posture = PostureState::CrouchStalk;
        } else if self.telegraph_s <= 0.0 {
            self.posture = PostureState::Stand;
        }
    }

    fn step_spontaneous_micro_action(
        &mut self,
        dt: f32,
        input: &BrainInput,
        frame: &mut RitualFrame,
        rng: &mut Rng64,
    ) {
        let moving = frame.vx.hypot(frame.vy) > 0.005;
        if self.micro_action_remaining_s > 0.0 {
            if moving
                || matches!(
                    self.intention,
                    IntentionKind::Retreat | IntentionKind::Eat | IntentionKind::Drink
                )
            {
                self.micro_action_remaining_s = 0.0;
                self.micro_action_clip = ActionClip::None;
                return;
            }
            self.micro_action_remaining_s = (self.micro_action_remaining_s - dt).max(0.0);
            self.action = self.micro_action_clip;
            if self.micro_action_clip == ActionClip::GroomFace {
                frame.activity = ActivityMode::Grooming;
            } else if self.micro_action_clip == ActionClip::StretchWake {
                self.posture = PostureState::StretchBow;
            }
            if self.micro_action_remaining_s <= 0.0 {
                self.micro_action_clip = ActionClip::None;
                if self.action == ActionClip::CuriosityFreeze
                    || self.action == ActionClip::StretchWake
                {
                    self.action = ActionClip::None;
                }
            }
            return;
        }

        let calm_stationary = !moving
            && self.telegraph_s <= 0.0
            && self.action == ActionClip::None
            && input.overstim_stage == 0
            && matches!(
                self.intention,
                IntentionKind::WindowWatch | IntentionKind::Patrol | IntentionKind::SeekPlayer
            );
        if !calm_stationary {
            return;
        }

        self.micro_action_timer_s -= dt;
        if self.micro_action_timer_s <= 0.0 {
            self.micro_action_timer_s = 14.0 + rng.next_f32() * 18.0;
            let roll = rng.next_f32();
            if roll < 0.45 {
                self.micro_action_clip = ActionClip::CuriosityFreeze;
                self.micro_action_remaining_s = 1.6 + rng.next_f32() * 1.2;
                self.look_target_x = (0.15 + rng.next_f32() * 0.70).clamp(0.10, 0.90);
                self.look_target_y = (0.28 + rng.next_f32() * 0.42).clamp(0.20, 0.85);
                self.action = ActionClip::CuriosityFreeze;
            } else if roll < 0.78 && input.drives.grooming_need > 0.18 {
                self.micro_action_clip = ActionClip::GroomFace;
                self.micro_action_remaining_s = 2.6 + rng.next_f32() * 1.4;
                self.posture = PostureState::Sit;
                self.action = ActionClip::GroomFace;
                frame.activity = ActivityMode::Grooming;
            } else if self.dwell_secs > 18.0 {
                self.micro_action_clip = ActionClip::StretchWake;
                self.micro_action_remaining_s = 1.9;
                self.posture = PostureState::StretchBow;
                self.action = ActionClip::StretchWake;
            }
        }
    }

    fn step_ritual(
        &mut self,
        dt: f32,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> RitualFrame {
        if self.ritual_phase == 0
            && self.telegraph_s > 0.0
            && self.intention != IntentionKind::Retreat
        {
            self.telegraph_s = (self.telegraph_s - dt).max(0.0);
            self.action = ActionClip::OrientLook;
            if (self.look_target_x - self.x).abs() > 0.008 {
                self.facing_right = self.look_target_x > self.x;
            }
            let mut frame = empty_frame(SleepStage::Awake);
            frame.activity = match self.intention {
                IntentionKind::PlayStalk | IntentionKind::Zoomies => ActivityMode::Playing,
                IntentionKind::SeekPlayer | IntentionKind::BegAtBowl => ActivityMode::Social,
                _ => ActivityMode::Idle,
            };
            frame.action_phase = (1.0 - self.telegraph_s / 0.65).clamp(0.0, 1.0);
            if self.telegraph_s <= 0.0 {
                self.action = ActionClip::None;
                if self.intention != IntentionKind::PlayStalk {
                    self.posture = PostureState::Stand;
                }
            }
            return frame;
        }

        let gait_mul = profile.gait_speed_mul.clamp(0.68, 1.45);
        match self.intention {
            IntentionKind::Eat => self.step_eat(dt, gait_mul, input, rng),
            IntentionKind::Drink => self.step_drink(dt, gait_mul, input, profile),
            IntentionKind::Sleep | IntentionKind::SunbeamNap => {
                self.step_sleep(dt, gait_mul, input, profile, rng)
            }
            IntentionKind::ScratchPost => self.step_scratch(dt, gait_mul, input),
            IntentionKind::WindowWatch => self.step_window_watch(dt, gait_mul, input, profile, rng),
            IntentionKind::PlayStalk => self.step_play_stalk(dt, gait_mul, input),
            IntentionKind::Zoomies => self.step_zoomies(dt, gait_mul, input),
            IntentionKind::BegAtBowl => self.step_beg_at_bowl(dt, gait_mul, input, profile, rng),
            IntentionKind::Groom => self.step_groom(dt, gait_mul, input),
            IntentionKind::Patrol => self.step_patrol(dt, gait_mul, input),
            IntentionKind::SeekPlayer => self.step_seek_player(dt, gait_mul, input, profile, rng),
            IntentionKind::Retreat => self.step_retreat(dt, gait_mul, input),
        }
    }

    fn move_toward(
        &mut self,
        target: (f32, f32),
        speed: f32,
        dt: f32,
    ) -> (f32, f32, bool, FoleyKind) {
        self.target_x = target.0;
        self.target_y = target.1;
        self.look_target_x = target.0;
        self.look_target_y = target.1;
        let dx = target.0 - self.x;
        let dy = target.1 - self.y;
        let dist = (dx * dx + dy * dy).sqrt();
        if dist <= ARRIVAL_EPS || dt <= 0.0 {
            self.x = target.0;
            self.y = target.1;
            return (0.0, 0.0, true, FoleyKind::None);
        }

        let decel_scale = (dist / 0.12).clamp(0.45, 1.0);
        let eff_speed = speed * decel_scale;
        let step_dist = (eff_speed * dt).min(dist);
        let nx = dx / dist;
        let ny = dy / dist;
        self.x += nx * step_dist;
        self.y += ny * step_dist;
        if dx.abs() > 0.004 {
            self.facing_right = dx > 0.0;
        }

        let vx = (nx * step_dist) / dt;
        let vy = (ny * step_dist) / dt;
        let arrived = (dist - step_dist) <= ARRIVAL_EPS;

        let stride = if speed > 0.30 { 0.055 } else { 0.068 };
        self.paw_step_accum += step_dist;
        let foley = if self.paw_step_accum >= stride {
            self.paw_step_accum -= stride;
            FoleyKind::PawStep
        } else {
            FoleyKind::None
        };
        (vx, vy, arrived, foley)
    }

    fn step_eat(
        &mut self,
        dt: f32,
        gait_mul: f32,
        input: &BrainInput,
        rng: &mut Rng64,
    ) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        self.anchor = RoomAnchorId::FoodMat;
        match self.ritual_phase {
            0 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::None;
                let (vx, vy, arrived, foley) =
                    self.move_toward(input.food_pos, WALK_SPEED * gait_mul, dt);
                frame.vx = vx;
                frame.vy = vy;
                frame.foley_event = foley;
                if arrived {
                    self.ritual_phase = 1;
                    self.ritual_timer_s = 0.0;
                    self.action = ActionClip::Sniff;
                }
            }
            1 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::Sniff;
                frame.action_phase = (self.ritual_timer_s / 1.5).clamp(0.0, 1.0);
                if self.ritual_timer_s >= 1.5 {
                    self.ritual_phase = 2;
                    self.ritual_timer_s = 0.0;
                    self.foley_timer_s = 0.0;
                }
            }
            2 => {
                self.posture = PostureState::CrouchEat;
                let is_dry = input.room.food_kind == FoodKind::DryKibble;
                self.action = if is_dry {
                    ActionClip::ChewDry
                } else {
                    ActionClip::LickWet
                };
                frame.action_phase = (self.ritual_timer_s / 5.5).clamp(0.0, 1.0);
                if input.room.food_fill > 0.01 && input.room.food_kind != FoodKind::None {
                    frame.ate_portion = (dt * 0.065).min(input.room.food_fill);
                    if self.foley_timer_s <= 0.0 {
                        frame.foley_event = if is_dry {
                            FoleyKind::KibbleCrunch
                        } else {
                            FoleyKind::WetLick
                        };
                        self.foley_timer_s = 0.42;
                    }
                }
                if self.ritual_timer_s >= 5.5
                    || input.room.food_fill <= 0.02
                    || input.drives.hunger <= 0.14
                {
                    let bury_chance = if input.room.food_fill > 0.10 {
                        0.30
                    } else {
                        0.15
                    };
                    self.ritual_phase = if rng.next_f32() < bury_chance { 3 } else { 4 };
                    self.ritual_timer_s = 0.0;
                }
            }
            3 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::PawBury;
                frame.action_phase = (self.ritual_timer_s / 2.0).clamp(0.0, 1.0);
                if self.ritual_timer_s >= 2.0 {
                    self.ritual_phase = 4;
                    self.ritual_timer_s = 0.0;
                }
            }
            _ => {
                self.posture = PostureState::Sit;
                self.action = ActionClip::GroomFace;
                frame.activity = ActivityMode::Grooming;
                frame.action_phase = (self.ritual_timer_s / 2.8).clamp(0.0, 1.0);
                if self.foley_timer_s <= 0.0 {
                    frame.foley_event = FoleyKind::GroomLick;
                    self.foley_timer_s = 0.85;
                }
                if self.ritual_timer_s >= 2.8 {
                    frame.completed = true;
                }
            }
        }
        frame
    }

    fn step_drink(
        &mut self,
        dt: f32,
        gait_mul: f32,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
    ) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        self.anchor = RoomAnchorId::WaterStation;
        match self.ritual_phase {
            0 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::None;
                let (vx, vy, arrived, foley) =
                    self.move_toward(input.water_pos, WALK_SPEED * gait_mul, dt);
                frame.vx = vx;
                frame.vy = vy;
                frame.foley_event = foley;
                if arrived {
                    self.ritual_timer_s = 0.0;
                    self.foley_timer_s = 0.0;
                    if self.drink_will_tap {
                        self.ritual_phase = 1;
                        self.posture = PostureState::Sit;
                        self.action = ActionClip::PawTapWater;
                    } else {
                        self.ritual_phase = 2;
                        self.posture = PostureState::CrouchEat;
                        self.action = ActionClip::LapWater;
                    }
                }
            }
            1 => {
                self.posture = PostureState::Sit;
                self.action = ActionClip::PawTapWater;
                let tap_secs =
                    if has_quirk(profile, QuirkTag::FountainSnob) && !input.room.fountain_active {
                        1.4
                    } else {
                        1.0
                    };
                frame.action_phase = (self.ritual_timer_s / tap_secs).clamp(0.0, 1.0);
                if self.ritual_timer_s >= tap_secs {
                    self.ritual_phase = 2;
                    self.ritual_timer_s = 0.0;
                    self.foley_timer_s = 0.0;
                }
            }
            _ => {
                self.posture = PostureState::CrouchEat;
                self.action = ActionClip::LapWater;
                frame.action_phase = (self.ritual_timer_s / 4.5).clamp(0.0, 1.0);
                if input.room.water_fill > 0.01 {
                    frame.drank_portion = (dt * 0.055).min(input.room.water_fill);
                    if self.foley_timer_s <= 0.0 {
                        frame.foley_event = FoleyKind::WaterLap;
                        self.foley_timer_s = WATER_LAP_PERIOD_SECS;
                    }
                }
                if self.ritual_timer_s >= 4.5
                    || input.room.water_fill <= 0.02
                    || input.drives.thirst <= 0.12
                {
                    frame.completed = true;
                }
            }
        }
        frame
    }

    fn step_sleep(
        &mut self,
        dt: f32,
        gait_mul: f32,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        if self.intention == IntentionKind::SunbeamNap {
            self.anchor = RoomAnchorId::SunbeamRug;
        }
        let target = anchor_position(self.anchor, input);
        match self.ritual_phase {
            0 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::None;
                let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
                frame.vx = vx;
                frame.vy = vy;
                frame.foley_event = foley;
                if arrived {
                    self.ritual_phase = 1;
                    self.ritual_timer_s = 0.0;
                    self.action = ActionClip::Knead;
                }
            }
            1 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::Knead;
                let knead_secs = match self.anchor {
                    RoomAnchorId::SunbeamRug | RoomAnchorId::Armchair => {
                        if has_quirk(profile, QuirkTag::BiscuitMaker) {
                            3.2
                        } else {
                            2.6
                        }
                    }
                    _ => 1.0,
                };
                frame.action_phase = (self.ritual_timer_s / knead_secs).clamp(0.0, 1.0);
                if self.ritual_timer_s >= knead_secs {
                    self.ritual_phase = 2;
                    self.ritual_timer_s = 0.0;
                    self.action = ActionClip::None;
                }
            }
            2 => self.step_sleep_resting(input, profile, rng, &mut frame),
            _ => {
                self.posture = PostureState::StretchBow;
                self.action = ActionClip::StretchWake;
                frame.activity = ActivityMode::Idle;
                frame.sleep_stage = SleepStage::Awake;
                frame.action_phase = (self.ritual_timer_s / 2.2).clamp(0.0, 1.0);
                if self.ritual_timer_s >= 2.2 {
                    self.action = ActionClip::None;
                    frame.completed = true;
                }
            }
        }
        frame
    }

    fn step_sleep_resting(
        &mut self,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
        frame: &mut RitualFrame,
    ) {
        frame.activity = ActivityMode::Sleeping;
        frame.sleep_stage = if input.sleep_stage == SleepStage::Awake {
            SleepStage::Drowsy
        } else {
            input.sleep_stage
        };
        self.action = ActionClip::None;
        let warmth = if self.anchor == RoomAnchorId::SunbeamRug {
            clamp01(input.sunbeam_warmth)
        } else {
            0.45
        };
        self.posture = choose_sleep_posture(
            input.drives.trust,
            warmth,
            frame.sleep_stage,
            input.drives.arousal,
            profile,
        );
        let wake_thresh = 0.26 + 0.08 * clamp01(input.crepuscular);
        let sunbeam_gone = self.intention == IntentionKind::SunbeamNap
            && input.sunbeam_warmth < 0.12
            && self.ritual_timer_s >= 10.0;
        if (input.drives.sleep_pressure <= wake_thresh && self.ritual_timer_s >= 14.0)
            || sunbeam_gone
        {
            self.ritual_phase = 3;
            self.ritual_timer_s = 0.0;
            self.posture = PostureState::StretchBow;
            self.action = ActionClip::StretchWake;
            frame.activity = ActivityMode::Idle;
            frame.sleep_stage = SleepStage::Awake;
            if self.vocal_cooldown_s <= 0.0
                && rng.next_f32() < vocal_probability(0.40, profile, true)
            {
                frame.vocal_event = if has_quirk(profile, QuirkTag::ChattyGreeter) {
                    VocalKind::TrillGreet
                } else {
                    VocalKind::YawnSqueak
                };
                self.vocal_cooldown_s = vocal_cooldown_for(7.0, profile);
            }
        }
    }

    fn step_scratch(&mut self, dt: f32, gait_mul: f32, input: &BrainInput) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        self.anchor = RoomAnchorId::ScratchPost;
        let target = anchor_position(RoomAnchorId::ScratchPost, input);
        if self.ritual_phase == 0 {
            self.posture = PostureState::Stand;
            self.action = ActionClip::None;
            let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if arrived {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.foley_timer_s = 0.0;
                self.posture = PostureState::ScratchUpright;
            }
        } else {
            self.posture = PostureState::ScratchUpright;
            self.action = ActionClip::None;
            frame.action_phase = (self.ritual_timer_s / 4.5).clamp(0.0, 1.0);
            if self.foley_timer_s <= 0.0 {
                frame.foley_event = FoleyKind::ScratchSisal;
                self.foley_timer_s = 0.48;
            }
            if self.ritual_timer_s >= 4.5 {
                self.scratch_need = 0.0;
                frame.completed = true;
            }
        }
        frame
    }

    fn step_window_watch(
        &mut self,
        dt: f32,
        gait_mul: f32,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        self.anchor = RoomAnchorId::WindowPerch;
        let target = anchor_position(RoomAnchorId::WindowPerch, input);
        if self.ritual_phase == 0 {
            self.posture = PostureState::Stand;
            self.action = ActionClip::None;
            let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if arrived {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.posture = PostureState::Sit;
            }
        } else {
            self.posture = PostureState::Sit;
            self.action = ActionClip::None;
            let bout = self.window_bout_s.clamp(30.0, 90.0);
            frame.action_phase = (self.ritual_timer_s / bout).clamp(0.0, 1.0);
            if self.vocal_cooldown_s <= 0.0 {
                let chatter_rate = if has_quirk(profile, QuirkTag::BirdChatterer) {
                    0.32
                } else {
                    0.025 + 0.055 * clamp01(profile.vocal_chattiness)
                };
                if rng.next_f32() < (chatter_rate * dt).min(0.65) {
                    frame.vocal_event = VocalKind::BirdChatter;
                    self.vocal_cooldown_s = if has_quirk(profile, QuirkTag::BirdChatterer) {
                        5.5
                    } else {
                        11.0
                    };
                }
            }
            if self.ritual_timer_s >= bout {
                frame.completed = true;
            }
        }
        frame
    }

    fn step_play_stalk(&mut self, dt: f32, gait_mul: f32, input: &BrainInput) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        frame.activity = ActivityMode::Playing;
        let toy_target = if input.sensory.toy_active {
            (
                input.sensory.toy_x.clamp(0.12, 0.88),
                input.sensory.toy_y.clamp(0.42, 0.88),
            )
        } else if input.room.toy_active {
            (
                input.room.toy_x.clamp(0.12, 0.88),
                input.room.toy_y.clamp(0.42, 0.88),
            )
        } else {
            self.action = ActionClip::None;
            self.posture = PostureState::Stand;
            frame.completed = true;
            return frame;
        };
        let dist = distance((self.x, self.y), toy_target);

        if self.ritual_phase == 0 {
            self.posture = PostureState::CrouchStalk;
            self.action = ActionClip::None;
            let base_speed = if dist < 0.22 {
                LUNGE_SPEED
            } else {
                STALK_SPEED
            };
            let (vx, vy, _, foley) = self.move_toward(toy_target, base_speed * gait_mul, dt);
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if dist <= 0.095 {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.action = ActionClip::BatToy;
            }
        } else {
            self.posture = PostureState::CrouchStalk;
            self.action = ActionClip::BatToy;
            frame.action_phase = (self.ritual_timer_s / 0.95).clamp(0.0, 1.0);
            if dist > 0.16 || self.ritual_timer_s >= 0.95 {
                self.ritual_phase = 0;
                self.ritual_timer_s = 0.0;
                self.action = ActionClip::None;
            }
        }
        frame
    }

    fn step_zoomies(&mut self, dt: f32, gait_mul: f32, input: &BrainInput) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        frame.activity = ActivityMode::Playing;
        let waypoint_anchor = match self.ritual_phase {
            0 => RoomAnchorId::RoomCenter,
            1 => RoomAnchorId::Armchair,
            2 => RoomAnchorId::ScratchPost,
            _ => RoomAnchorId::SunbeamRug,
        };
        self.anchor = waypoint_anchor;
        let target = anchor_position(waypoint_anchor, input);
        self.posture = PostureState::Stand;
        let (vx, vy, arrived, foley) =
            self.move_toward(target, ZOOMIES_SPEED * gait_mul.max(0.85), dt);
        frame.vx = vx;
        frame.vy = vy;
        frame.foley_event = foley;
        self.action = ActionClip::None;
        frame.action_phase = (f32::from(self.ritual_phase) / 4.0).clamp(0.0, 1.0);
        if arrived {
            if self.ritual_phase >= 3 {
                frame.completed = true;
            } else {
                self.ritual_phase += 1;
                self.ritual_timer_s = 0.0;
            }
        }
        frame
    }

    fn step_beg_at_bowl(
        &mut self,
        dt: f32,
        gait_mul: f32,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        frame.activity = ActivityMode::Social;
        self.anchor = RoomAnchorId::FoodMat;
        let target = input.food_pos;
        if self.ritual_phase == 0 {
            self.posture = PostureState::Stand;
            self.action = ActionClip::None;
            let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if arrived {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.posture = PostureState::Sit;
            }
        } else {
            self.posture = PostureState::Sit;
            self.action = ActionClip::None;
            frame.action_phase = (self.ritual_timer_s / 65.0).clamp(0.0, 1.0);
            if self.vocal_cooldown_s <= 0.0 {
                let demand_rate = vocal_probability(0.28, profile, false);
                if rng.next_f32() < (demand_rate * dt * 1.4).min(0.85) {
                    frame.vocal_event = VocalKind::MeowDemand;
                    self.vocal_cooldown_s = vocal_cooldown_for(5.5, profile);
                }
            }
            if self.ritual_timer_s >= 65.0 && input.drives.hunger < 0.78 {
                frame.completed = true;
            }
        }
        frame
    }

    fn step_groom(&mut self, dt: f32, gait_mul: f32, input: &BrainInput) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        let target = anchor_position(self.anchor, input);
        if self.ritual_phase == 0 {
            let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
            self.posture = PostureState::Stand;
            self.action = ActionClip::None;
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if arrived {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.foley_timer_s = 0.0;
            }
        } else {
            self.posture = PostureState::Sit;
            self.action = ActionClip::GroomFace;
            frame.activity = ActivityMode::Grooming;
            frame.action_phase = (self.ritual_timer_s / 6.5).clamp(0.0, 1.0);
            if self.foley_timer_s <= 0.0 {
                frame.foley_event = FoleyKind::GroomLick;
                self.foley_timer_s = 0.90;
            }
            if self.ritual_timer_s >= 6.5 {
                self.action = ActionClip::None;
                frame.completed = true;
            }
        }
        frame
    }

    fn step_patrol(&mut self, dt: f32, gait_mul: f32, input: &BrainInput) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        let target = anchor_position(self.anchor, input);
        if self.ritual_phase == 0 {
            self.posture = PostureState::Stand;
            self.action = ActionClip::None;
            let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if arrived {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.action = ActionClip::Sniff;
            }
        } else {
            self.posture = PostureState::Stand;
            self.action = ActionClip::Sniff;
            frame.action_phase = (self.ritual_timer_s / 2.4).clamp(0.0, 1.0);
            if self.ritual_timer_s >= 2.4 {
                self.action = ActionClip::None;
                frame.completed = true;
            }
        }
        frame
    }

    fn step_seek_player(
        &mut self,
        dt: f32,
        gait_mul: f32,
        input: &BrainInput,
        profile: &BreedBehaviorProfile,
        rng: &mut Rng64,
    ) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        frame.activity = ActivityMode::Social;
        let target = self
            .custom_target
            .unwrap_or_else(|| anchor_position(self.anchor, input));
        if self.ritual_phase == 0 {
            self.posture = PostureState::Stand;
            self.action = ActionClip::None;
            let (vx, vy, arrived, foley) = self.move_toward(target, WALK_SPEED * gait_mul, dt);
            frame.vx = vx;
            frame.vy = vy;
            frame.foley_event = foley;
            if arrived {
                self.ritual_phase = 1;
                self.ritual_timer_s = 0.0;
                self.action = if input.drives.trust >= 0.25 {
                    ActionClip::HeadBunt
                } else {
                    ActionClip::Sniff
                };
                if self.vocal_cooldown_s <= 0.0
                    && rng.next_f32() < vocal_probability(0.42, profile, true)
                {
                    frame.vocal_event = if has_quirk(profile, QuirkTag::ChattyGreeter)
                        || profile.vocal_chattiness > 0.65
                    {
                        VocalKind::TrillGreet
                    } else {
                        VocalKind::MeowSoft
                    };
                    self.vocal_cooldown_s = vocal_cooldown_for(6.0, profile);
                }
            }
        } else if self.ritual_timer_s < 1.4 {
            self.posture = PostureState::Stand;
            self.action = if input.drives.trust >= 0.25 {
                ActionClip::HeadBunt
            } else {
                ActionClip::Sniff
            };
            frame.action_phase = (self.ritual_timer_s / 1.4).clamp(0.0, 1.0);
        } else {
            self.posture = if (input.drives.trust > 0.55 || profile.lap_flop_tendency > 0.78)
                && self.dwell_secs > 8.0
            {
                PostureState::Loaf
            } else {
                PostureState::Sit
            };
            self.action = ActionClip::None;
            frame.action_phase = (self.ritual_timer_s / 38.0).clamp(0.0, 1.0);
            if self.ritual_timer_s >= 38.0 && !input.sensory.petting {
                frame.completed = true;
            }
        }
        frame
    }

    fn step_retreat(&mut self, dt: f32, gait_mul: f32, input: &BrainInput) -> RitualFrame {
        let mut frame = empty_frame(SleepStage::Awake);
        let safe_target = anchor_position(self.anchor, input);
        match self.ritual_phase {
            0 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::GentlePawPush;
                frame.action_phase = (self.ritual_timer_s / 0.55).clamp(0.0, 1.0);
                if self.ritual_timer_s >= 0.55 {
                    self.ritual_phase = 1;
                    self.ritual_timer_s = 0.0;
                    self.action = ActionClip::None;
                }
            }
            1 => {
                self.posture = PostureState::Stand;
                self.action = ActionClip::None;
                let (vx, vy, arrived, foley) =
                    self.move_toward(safe_target, RETREAT_SPEED * gait_mul.max(0.90), dt);
                frame.vx = vx;
                frame.vy = vy;
                frame.foley_event = foley;
                if arrived || self.ritual_timer_s >= 3.5 {
                    self.ritual_phase = 2;
                    self.ritual_timer_s = 0.0;
                    self.foley_timer_s = 0.0;
                    self.posture = PostureState::Sit;
                    self.action = ActionClip::GroomFace;
                    frame.activity = ActivityMode::Grooming;
                }
            }
            _ => {
                self.posture = PostureState::Sit;
                self.action = ActionClip::GroomFace;
                frame.activity = ActivityMode::Grooming;
                frame.action_phase = (self.ritual_timer_s / 4.0).clamp(0.0, 1.0);
                if self.foley_timer_s <= 0.0 {
                    frame.foley_event = FoleyKind::GroomLick;
                    self.foley_timer_s = 0.90;
                }
                if self.ritual_timer_s >= 4.0 {
                    self.action = ActionClip::None;
                    frame.completed = true;
                }
            }
        }
        frame
    }
}

/// Formats a warm, vivid one-line plain-English status describing the cat's current behavior.
#[must_use]
pub fn human_status_line(
    intention: IntentionKind,
    posture: PostureState,
    sleep_stage: SleepStage,
    action: ActionClip,
    anchor: RoomAnchorId,
) -> String {
    let text = match action {
        ActionClip::GentlePawPush => "Gently nudging your hand away for a little breathing room.",
        ActionClip::StretchWake => "Stretching out into a long, slow wake-up bow.",
        ActionClip::Knead => "Softly kneading paws into the spot before curling up.",
        ActionClip::Sniff if intention == IntentionKind::Eat => {
            "Sniffing the bowl to inspect her meal."
        }
        ActionClip::Sniff => "Sniffing around the room with quiet curiosity.",
        ActionClip::LickWet => "Enjoying her meal with slow, contented licks.",
        ActionClip::ChewDry => "Crunching steadily through her kibble at the mat.",
        ActionClip::PawTapWater => "Testing the water surface gently with one paw.",
        ActionClip::LapWater => "Lapping cool water in a steady rhythm.",
        ActionClip::PawBury => "Tidily pawing the floor beside her dish.",
        ActionClip::GroomFace if intention == IntentionKind::Retreat => {
            "Cooling off with a quiet face wash."
        }
        ActionClip::GroomFace => "Washing her cheeks and whiskers neatly.",
        ActionClip::HeadBunt => "Bunting her forehead warmly against you.",
        ActionClip::BatToy => "Batting playfully at the feather wand.",
        ActionClip::CuriosityFreeze => "Frozen mid-thought, ears cupped toward a quiet sound.",
        ActionClip::OrientLook => "Glancing toward her next spot with perked ears.",
        ActionClip::None => status_without_action(intention, posture, sleep_stage, anchor),
    };
    String::from(text)
}

fn status_without_action(
    intention: IntentionKind,
    posture: PostureState,
    sleep_stage: SleepStage,
    anchor: RoomAnchorId,
) -> &'static str {
    match intention {
        IntentionKind::Sleep | IntentionKind::SunbeamNap => match sleep_stage {
            SleepStage::DeepRem => match anchor {
                RoomAnchorId::SunbeamRug => "Dreaming deeply inside the warm sunbeam.",
                _ => "Dreaming deeply with tiny whisker twitches.",
            },
            SleepStage::LightNrem => match posture {
                PostureState::BellyUp => "Sprawled belly-up in complete trust.",
                PostureState::SideSprawl => match anchor {
                    RoomAnchorId::SunbeamRug => "Melted sideways across the warm sunbeam.",
                    _ => "Resting stretched out on her side.",
                },
                PostureState::CurledBall => match anchor {
                    RoomAnchorId::CardboardBox => "Curled into a snug ball inside the box.",
                    RoomAnchorId::Armchair => "Curled up asleep on the cozy armchair.",
                    RoomAnchorId::WindowPerch => "Curled up peacefully on the window perch.",
                    RoomAnchorId::SunbeamRug => "Curled up warm in the afternoon sunbeam.",
                    _ => "Curled into a quiet sleeping ball.",
                },
                _ => "Dozing lightly in a tidy loaf.",
            },
            SleepStage::Drowsy => match anchor {
                RoomAnchorId::SunbeamRug => "Settling drowsily into the warm sun patch.",
                _ => "Growing drowsy with slow, heavy blinks.",
            },
            SleepStage::Awake => "Padding over to find a cozy nap spot.",
        },
        IntentionKind::Eat => "Trotting over to the food mat.",
        IntentionKind::Drink => "Wandering over to the water station.",
        IntentionKind::Groom => "Settling down to tidy her coat.",
        IntentionKind::WindowWatch => "Perched by the window watching the world outside.",
        IntentionKind::PlayStalk => "Crouched low in a focused predatory stalk.",
        IntentionKind::Zoomies => "Dashing across the room in a joyful burst of zoomies.",
        IntentionKind::SeekPlayer => "Keeping close company nearby.",
        IntentionKind::BegAtBowl => "Sitting beside her dish, hoping for dinner soon.",
        IntentionKind::ScratchPost => match posture {
            PostureState::ScratchUpright => {
                "Having a satisfying stretch and scratch at the sisal post."
            }
            _ => "Heading over to the scratching post.",
        },
        IntentionKind::Retreat => "Hopping to a quiet spot for a moment of space.",
        IntentionKind::Patrol => match anchor {
            RoomAnchorId::CardboardBox => "Inspecting the cardboard box with serious focus.",
            RoomAnchorId::WindowPerch => "Checking the view from the window perch.",
            _ => "Taking a quiet patrol around the room.",
        },
    }
}

fn empty_frame(sleep_stage: SleepStage) -> RitualFrame {
    RitualFrame {
        vx: 0.0,
        vy: 0.0,
        sleep_stage,
        vocal_event: VocalKind::None,
        foley_event: FoleyKind::None,
        ate_portion: 0.0,
        drank_portion: 0.0,
        activity: ActivityMode::Idle,
        completed: false,
        action_phase: 0.0,
    }
}

fn sanitize_dt(dt_secs: f32) -> f32 {
    if dt_secs.is_finite() && dt_secs > 0.0 {
        dt_secs.min(0.25)
    } else {
        0.0
    }
}

fn clamp01(value: f32) -> f32 {
    if value.is_finite() {
        value.clamp(0.0, 1.0)
    } else {
        0.0
    }
}

fn has_quirk(profile: &BreedBehaviorProfile, quirk: QuirkTag) -> bool {
    profile.quirks.contains(&quirk)
}

fn has_edible_food(room: &RoomSnapshot) -> bool {
    match room.food_kind {
        FoodKind::None => false,
        FoodKind::Wet => room.food_fill > 0.02 && room.food_freshness > 0.15,
        FoodKind::DryKibble | FoodKind::Treat => room.food_fill > 0.02,
    }
}

fn logistic(x: f32, k: f32, x0: f32) -> f32 {
    1.0 / (1.0 + (-k * (x - x0)).exp())
}

fn pow_ramp(x: f32, power: f32) -> f32 {
    clamp01(x).powf(power)
}

fn iaus_compensate(product: f32, count: u8) -> f32 {
    let raw = clamp01(product);
    if count <= 1 {
        return raw;
    }
    let mod_factor = 1.0 - (1.0 / f32::from(count));
    clamp01(raw + (1.0 - raw) * mod_factor * raw)
}

fn distance(a: (f32, f32), b: (f32, f32)) -> f32 {
    let dx = a.0 - b.0;
    let dy = a.1 - b.1;
    (dx * dx + dy * dy).sqrt()
}

fn vocal_probability(base: f32, profile: &BreedBehaviorProfile, greeting: bool) -> f32 {
    let chat = clamp01(profile.vocal_chattiness);
    let quirk_bonus = if greeting && has_quirk(profile, QuirkTag::ChattyGreeter) {
        0.25
    } else if has_quirk(profile, QuirkTag::ChattyGreeter) {
        0.18
    } else {
        0.0
    };
    let quiet_penalty = if has_quirk(profile, QuirkTag::QuietCompanion) {
        0.24
    } else {
        0.0
    };
    (base * (0.30 + 1.35 * chat) + quirk_bonus - quiet_penalty).clamp(0.05, 0.98)
}

fn vocal_cooldown_for(base_secs: f32, profile: &BreedBehaviorProfile) -> f32 {
    let chat = clamp01(profile.vocal_chattiness);
    let chatty_scale = if has_quirk(profile, QuirkTag::ChattyGreeter) {
        0.72
    } else {
        1.0
    };
    let quiet_scale = if has_quirk(profile, QuirkTag::QuietCompanion) {
        1.55
    } else {
        1.0
    };
    (base_secs * (1.45 - 0.85 * chat) * chatty_scale * quiet_scale).clamp(2.5, 20.0)
}

fn score_intention(
    intention: IntentionKind,
    ctx: &UtilityContext<'_>,
    profile: &BreedBehaviorProfile,
) -> f32 {
    let d = ctx.drives;
    let raw = match intention {
        IntentionKind::Sleep => score_sleep(ctx, profile),
        IntentionKind::SunbeamNap => score_sunbeam_nap(ctx, profile),
        IntentionKind::Eat => score_eat(ctx),
        IntentionKind::Drink => score_drink(ctx, profile),
        IntentionKind::Groom => {
            let urge = pow_ramp(d.grooming_need, 1.25);
            let awake = clamp01(1.0 - 0.65 * logistic(d.sleep_pressure, 10.0, 0.75));
            let tidy = clamp01(0.60 + 0.40 * clamp01(ctx.room.tray_tidy));
            iaus_compensate(urge * awake * tidy, 3) * 0.90
        }
        IntentionKind::Patrol => {
            let curious = clamp01(
                0.32 + 0.42 * profile.extraversion
                    + 0.20 * ctx.crepuscular
                    + 0.22 * clamp01(ctx.boredom),
            );
            let energy = clamp01(1.0 - d.sleep_pressure * 0.85);
            let box_bonus = if has_quirk(profile, QuirkTag::BoxObsessive) {
                0.15
            } else {
                0.0
            };
            let perch_bonus = if has_quirk(profile, QuirkTag::PerchKing) {
                0.10
            } else {
                0.0
            };
            let novelty = clamp01(
                0.55 + 0.25 * d.predatory_energy
                    + 0.20 * clamp01(ctx.boredom)
                    + box_bonus
                    + perch_bonus,
            );
            iaus_compensate(curious * energy * novelty, 3) * 0.78
        }
        IntentionKind::WindowWatch => score_window_watch(ctx, profile),
        IntentionKind::PlayStalk => score_play_stalk(ctx, profile),
        IntentionKind::Zoomies => {
            let burst = logistic(
                d.predatory_energy.max(ctx.boredom * 0.85),
                11.0,
                0.70 - 0.16 * clamp01(profile.impulsiveness),
            );
            let crep = clamp01(0.35 + 0.65 * ctx.crepuscular);
            let alert = clamp01(1.0 - logistic(d.sleep_pressure, 12.0, 0.62));
            let trait_drive = clamp01(
                0.22 + 0.45 * clamp01(profile.extraversion) + 0.35 * clamp01(profile.impulsiveness),
            );
            iaus_compensate(burst * crep * alert * trait_drive, 4)
        }
        IntentionKind::SeekPlayer => score_seek_player(ctx, profile),
        IntentionKind::BegAtBowl => score_beg_at_bowl(ctx, profile),
        IntentionKind::ScratchPost => {
            let need = pow_ramp(ctx.scratch_need, 1.15);
            if need <= 0.04 {
                0.0
            } else {
                let energy = clamp01(
                    0.35 + 0.35 * d.predatory_energy + 0.25 * ctx.crepuscular + 0.15 * d.arousal,
                );
                let awake = clamp01(1.0 - logistic(d.sleep_pressure, 10.0, 0.68));
                let appeal = clamp01(0.40 + 0.35 * profile.dominance + 0.25 * profile.extraversion);
                iaus_compensate(need * energy * awake * appeal, 4) * 0.72
            }
        }
        IntentionKind::Retreat => {
            if ctx.overstim_stage >= 4 || d.stimulation_load > 0.80 || d.valence < -0.55 {
                clamp01(0.45 + 0.55 * d.stimulation_load + 0.20 * profile.neuroticism)
            } else {
                0.0
            }
        }
    };

    if ctx.offline || intention == IntentionKind::Retreat {
        return raw;
    }

    let urgent_override = (intention == IntentionKind::Eat && d.hunger > 0.75)
        || (intention == IntentionKind::Drink && d.thirst > 0.75)
        || (intention == IntentionKind::PlayStalk && ctx.room.toy_active);
    if urgent_override {
        return raw;
    }

    let cd = ctx
        .cooldown_s
        .get(usize::from(intention.as_u8()))
        .copied()
        .unwrap_or(0.0);
    let mut attenuated = if cd > 0.0 { raw * 0.18 } else { raw };

    if ctx.last_completed[0] == Some(intention) {
        attenuated *= 0.52;
    } else if ctx.last_completed[1] == Some(intention) {
        attenuated *= 0.76;
    } else if ctx.last_completed[2] == Some(intention) {
        attenuated *= 0.90;
    }
    attenuated
}

fn score_sleep(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    let d = ctx.drives;
    let thresh = 0.48 + 0.10 * ctx.crepuscular + 0.10 * clamp01(profile.extraversion);
    let urgency = logistic(d.sleep_pressure, 9.0, thresh);
    let calm = clamp01(1.0 - 0.55 * d.predatory_energy);
    let quiet_bonus = if has_quirk(profile, QuirkTag::QuietCompanion) {
        0.14
    } else {
        0.0
    };
    let box_bonus = if has_quirk(profile, QuirkTag::BoxObsessive) {
        0.08
    } else {
        0.0
    };
    let comfort =
        clamp01(0.62 + 0.24 * (1.0 - clamp01(profile.extraversion)) + quiet_bonus + box_bonus);
    let mut score = iaus_compensate(urgency * calm * comfort, 3);
    if ctx.sleep_stage != SleepStage::Awake && d.sleep_pressure > 0.32 {
        score = clamp01(score + 0.16);
    }
    if ctx.sunbeam_warmth > 0.45 {
        score *= 0.85;
    }
    score
}

fn score_sunbeam_nap(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    if ctx.sunbeam_warmth <= 0.22 {
        return 0.0;
    }
    let d = ctx.drives;
    let extra = clamp01(profile.extraversion);
    let nap_gate = 0.38 + 0.12 * extra;
    if !ctx.offline && ctx.sleep_stage == SleepStage::Awake && d.sleep_pressure < nap_gate {
        return 0.0;
    }
    let urgency = logistic(
        d.sleep_pressure,
        8.5,
        0.40 + 0.08 * ctx.crepuscular + 0.10 * extra,
    );
    let thermal = clamp01(profile.thermal_sunbeam);
    let sun_quality = clamp01(ctx.sunbeam_warmth * (0.65 + 0.35 * thermal));
    let chaser = if has_quirk(profile, QuirkTag::SunbeamChaser) {
        0.18
    } else {
        0.0
    };
    let affinity = clamp01(0.55 + 0.35 * thermal + chaser);
    let mut score = iaus_compensate(urgency * sun_quality * affinity, 3);
    if has_quirk(profile, QuirkTag::SunbeamChaser) {
        score = clamp01(score + 0.10 * urgency * sun_quality);
    }
    if ctx.sleep_stage != SleepStage::Awake && d.sleep_pressure > 0.32 {
        score = clamp01(score + 0.16);
    }
    score
}

fn score_eat(ctx: &UtilityContext<'_>) -> f32 {
    if !has_edible_food(ctx.room) {
        return 0.0;
    }
    let urgency = logistic(ctx.drives.hunger, 10.5, 0.48);
    let freshness = match ctx.room.food_kind {
        FoodKind::Treat => 1.0,
        FoodKind::Wet => clamp01(0.25 + 0.75 * ctx.room.food_freshness),
        FoodKind::DryKibble => clamp01(0.45 + 0.55 * ctx.room.food_freshness),
        FoodKind::None => 0.0,
    };
    let whisker_comfort = if ctx.room.bowl_shallow { 1.0 } else { 0.82 };
    let base = iaus_compensate(urgency * freshness * whisker_comfort, 3);
    if ctx.room.food_kind == FoodKind::Treat && ctx.drives.hunger > 0.15 {
        clamp01(base + 0.18)
    } else {
        base
    }
}

fn score_drink(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    if ctx.room.water_fill <= 0.02 {
        return 0.0;
    }
    let urgency = logistic(ctx.drives.thirst, 10.5, 0.40);
    let sep_bonus = if ctx.room.water_separated { 1.0 } else { 0.58 };
    let snob = has_quirk(profile, QuirkTag::FountainSnob);
    let flow_bonus = match (ctx.room.fountain_active, snob) {
        (true, true) => 1.0,
        (true, false) => 0.92,
        (false, true) => 0.60,
        (false, false) => 0.78,
    };
    let curiosity = clamp01(0.70 + 0.30 * clamp01(profile.water_curiosity));
    iaus_compensate(urgency * sep_bonus * flow_bonus * curiosity, 4)
}

fn score_window_watch(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    let daylight = clamp01(0.06 + 0.64 * ctx.sunbeam_warmth + 0.24 * ctx.crepuscular);
    let perch = clamp01(
        0.35 + 0.40 * clamp01(profile.extraversion) + 0.30 * clamp01(profile.perch_elevation),
    );
    let alert = clamp01(1.0 - ctx.drives.sleep_pressure * 0.75);
    let chatter_bonus = if has_quirk(profile, QuirkTag::BirdChatterer) {
        0.14 * daylight
    } else {
        0.0
    };
    let perch_bonus = if has_quirk(profile, QuirkTag::PerchKing) {
        0.08 * daylight
    } else {
        0.0
    };
    clamp01(iaus_compensate(daylight * perch * alert, 3) * 0.80 + chatter_bonus + perch_bonus)
}

fn score_play_stalk(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    if !ctx.room.toy_active {
        return 0.0;
    }
    let predatory = pow_ramp(ctx.drives.predatory_energy, 1.35);
    let awake = clamp01(1.0 - logistic(ctx.drives.sleep_pressure, 10.0, 0.72));
    let base = iaus_compensate(predatory * awake, 2);
    clamp01(base + 0.22 * (0.4 + 0.6 * clamp01(profile.extraversion)))
}

fn score_seek_player(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    if ctx.overstim_stage >= 3
        || ctx.disengage_timer_s > 0.0
        || ctx.sulk_timer_s > 0.0
        || ctx.drives.stimulation_load > 0.72
        || !ctx.user_present
    {
        return 0.0;
    }
    let social = pow_ramp(ctx.drives.social_need, 1.15);
    let bond = clamp01(
        0.18 + 0.50 * clamp01(ctx.drives.trust)
            + 0.35 * clamp01(profile.agreeableness)
            + 0.22 * clamp01(profile.extraversion),
    );
    let calm = clamp01(1.0 - ctx.drives.stimulation_load);
    let velcro = if has_quirk(profile, QuirkTag::VelcroShadow) {
        0.16 * social
    } else {
        0.0
    };
    let chatty = if has_quirk(profile, QuirkTag::ChattyGreeter) {
        0.08 * social
    } else {
        0.0
    };
    let quiet = if has_quirk(profile, QuirkTag::QuietCompanion) {
        0.08
    } else {
        0.0
    };
    clamp01(iaus_compensate(social * bond * calm, 3) + velcro + chatty - quiet)
}

fn score_beg_at_bowl(ctx: &UtilityContext<'_>, profile: &BreedBehaviorProfile) -> f32 {
    if has_edible_food(ctx.room) || !ctx.user_present {
        return 0.0;
    }
    let hunger = logistic(ctx.drives.hunger, 9.0, 0.48);
    let meal_lead = PhysiologyState::meal_window_anticipation(
        ctx.local_hour,
        ctx.routine_bins,
        has_quirk(profile, QuirkTag::FoodClock),
    );
    let chatty = if has_quirk(profile, QuirkTag::ChattyGreeter) {
        0.16
    } else {
        0.0
    };
    let quiet = if has_quirk(profile, QuirkTag::QuietCompanion) {
        0.16
    } else {
        0.0
    };
    let voice = clamp01(
        0.30 + 0.35 * clamp01(profile.dominance)
            + 0.38 * clamp01(profile.vocal_chattiness)
            + chatty
            - quiet,
    );
    iaus_compensate(hunger * meal_lead * voice, 3)
}

fn select_intention(
    ctx: &UtilityContext<'_>,
    current: IntentionKind,
    dwell_secs: f32,
    profile: &BreedBehaviorProfile,
    rng: &mut Rng64,
) -> IntentionKind {
    let impulsiveness = clamp01(profile.impulsiveness);
    let hysteresis_scale = 1.15 - 0.35 * impulsiveness;
    let hysteresis_bonus = 0.20 * (-dwell_secs / 45.0).exp() * hysteresis_scale;

    let mut top0 = (IntentionKind::Patrol, -1.0_f32);
    let mut top1 = (IntentionKind::Patrol, -1.0_f32);
    let mut top2 = (IntentionKind::Patrol, -1.0_f32);

    for candidate in IntentionKind::ALL {
        let base = score_intention(candidate, ctx, profile);
        let adjusted = if candidate == current && base > 0.05 {
            base + hysteresis_bonus
        } else {
            base
        };
        if adjusted > top0.1 {
            top2 = top1;
            top1 = top0;
            top0 = (candidate, adjusted);
        } else if adjusted > top1.1 {
            top2 = top1;
            top1 = (candidate, adjusted);
        } else if adjusted > top2.1 {
            top2 = (candidate, adjusted);
        }
    }

    if top0.1 <= 0.01 {
        return if ctx.drives.sleep_pressure > 0.50 {
            IntentionKind::Sleep
        } else {
            IntentionKind::Patrol
        };
    }

    let tau = (0.05 + 0.14 * impulsiveness).max(0.03);
    let w0 = 1.0_f32;
    let w1 = if top1.1 > 0.01 && (top0.1 - top1.1) <= 0.18 {
        ((top1.1 - top0.1) / tau).exp()
    } else {
        0.0
    };
    let w2 = if top2.1 > 0.01 && (top0.1 - top2.1) <= 0.18 {
        ((top2.1 - top0.1) / tau).exp()
    } else {
        0.0
    };
    let total = w0 + w1 + w2;
    let pick = rng.next_f32() * total;
    if pick <= w0 {
        top0.0
    } else if pick <= w0 + w1 {
        top1.0
    } else {
        top2.0
    }
}

fn min_dwell_secs(intention: IntentionKind, phase: u8, profile: &BreedBehaviorProfile) -> f32 {
    let impulse_scale = 1.15 - 0.35 * clamp01(profile.impulsiveness);
    match intention {
        IntentionKind::Eat
        | IntentionKind::Drink
        | IntentionKind::ScratchPost
        | IntentionKind::Retreat => 22.0,
        IntentionKind::Sleep | IntentionKind::SunbeamNap => {
            if phase == 3 {
                2.5
            } else {
                28.0 * impulse_scale
            }
        }
        IntentionKind::Zoomies => 14.0,
        _ => (10.0 * impulse_scale).max(7.0),
    }
}

fn intention_invalid(intention: IntentionKind, input: &BrainInput, disengage_timer_s: f32) -> bool {
    match intention {
        IntentionKind::Eat => !has_edible_food(&input.room),
        IntentionKind::Drink => input.room.water_fill <= 0.02,
        IntentionKind::BegAtBowl => has_edible_food(&input.room),
        IntentionKind::SunbeamNap => input.sunbeam_warmth <= 0.12,
        IntentionKind::PlayStalk => !input.sensory.toy_active && !input.room.toy_active,
        IntentionKind::SeekPlayer => {
            input.overstim_stage >= 3
                || input.drives.stimulation_load > 0.72
                || disengage_timer_s > 0.0
                || input.sulk_timer_s > 0.0
        }
        _ => false,
    }
}

fn choose_sleep_posture(
    trust: f32,
    warmth: f32,
    sleep_stage: SleepStage,
    arousal: f32,
    profile: &BreedBehaviorProfile,
) -> PostureState {
    let flop_bias = (clamp01(profile.lap_flop_tendency) - 0.50) * 0.24;
    let belly_thresh = (0.72 - flop_bias).clamp(0.46, 0.88);
    let sprawl_thresh = (0.42 - flop_bias * 0.7).clamp(0.25, 0.62);
    if trust >= belly_thresh && warmth >= 0.58 && arousal < 0.35 {
        PostureState::BellyUp
    } else if warmth >= 0.50 && trust >= sprawl_thresh {
        PostureState::SideSprawl
    } else if matches!(sleep_stage, SleepStage::LightNrem | SleepStage::DeepRem) {
        PostureState::CurledBall
    } else {
        PostureState::Loaf
    }
}

fn anchor_position(anchor: RoomAnchorId, input: &BrainInput) -> (f32, f32) {
    match anchor {
        RoomAnchorId::FoodMat => input.food_pos,
        RoomAnchorId::WaterStation => input.water_pos,
        RoomAnchorId::SunbeamRug if input.sunbeam_warmth > 0.22 => input.sunbeam_pos,
        _ => {
            for &(id, pos) in &input.anchor_positions {
                if id == anchor {
                    return pos;
                }
            }
            default_anchor_pos(anchor)
        }
    }
}

const fn default_anchor_pos(anchor: RoomAnchorId) -> (f32, f32) {
    match anchor {
        RoomAnchorId::SunbeamRug => (0.48, 0.70),
        RoomAnchorId::WindowPerch => (0.21, 0.39),
        RoomAnchorId::Armchair => (0.14, 0.65),
        RoomAnchorId::FoodMat => (0.34, 0.85),
        RoomAnchorId::WaterStation => (0.63, 0.85),
        RoomAnchorId::ScratchPost => (0.74, 0.57),
        RoomAnchorId::CardboardBox => (0.84, 0.70),
        RoomAnchorId::RoomCenter => (0.50, 0.68),
        RoomAnchorId::TidyCorner => (0.88, 0.56),
    }
}

fn choose_rest_anchor(
    sunbeam_warmth: f32,
    profile: &BreedBehaviorProfile,
    rng: &mut Rng64,
) -> RoomAnchorId {
    let candidates = [
        RoomAnchorId::SunbeamRug,
        RoomAnchorId::Armchair,
        RoomAnchorId::CardboardBox,
        RoomAnchorId::WindowPerch,
    ];
    let mut best = RoomAnchorId::Armchair;
    let mut best_score = -1.0_f32;
    for anchor in candidates {
        let mut score = 0.25 + 0.16 * rng.next_f32();
        match anchor {
            RoomAnchorId::SunbeamRug => {
                score += clamp01(sunbeam_warmth) * (0.45 + 0.35 * clamp01(profile.thermal_sunbeam));
                if has_quirk(profile, QuirkTag::SunbeamChaser) && sunbeam_warmth > 0.25 {
                    score += 0.22;
                }
            }
            RoomAnchorId::Armchair => {
                score += 0.35 + 0.15 * (1.0 - clamp01(profile.perch_elevation));
            }
            RoomAnchorId::CardboardBox => {
                score += 0.28 + 0.18 * clamp01(profile.neuroticism);
                if has_quirk(profile, QuirkTag::BoxObsessive) {
                    score += 0.36;
                }
            }
            RoomAnchorId::WindowPerch => {
                score += 0.18
                    + 0.42 * clamp01(profile.perch_elevation)
                    + 0.15 * clamp01(profile.neuroticism);
                if has_quirk(profile, QuirkTag::PerchKing) {
                    score += 0.32;
                }
            }
            _ => {}
        }
        if score > best_score {
            best_score = score;
            best = anchor;
        }
    }
    best
}

fn choose_live_anchor(
    intention: IntentionKind,
    prev_anchor: RoomAnchorId,
    input: &BrainInput,
    profile: &BreedBehaviorProfile,
    rng: &mut Rng64,
) -> RoomAnchorId {
    match intention {
        IntentionKind::SunbeamNap => RoomAnchorId::SunbeamRug,
        IntentionKind::Sleep => choose_rest_anchor(input.sunbeam_warmth, profile, rng),
        IntentionKind::Eat | IntentionKind::BegAtBowl => RoomAnchorId::FoodMat,
        IntentionKind::Drink => RoomAnchorId::WaterStation,
        IntentionKind::WindowWatch => RoomAnchorId::WindowPerch,
        IntentionKind::ScratchPost => RoomAnchorId::ScratchPost,
        IntentionKind::PlayStalk | IntentionKind::Zoomies => RoomAnchorId::RoomCenter,
        IntentionKind::Retreat => {
            let origin = anchor_position(prev_anchor, input);
            choose_retreat_anchor(origin.0, origin.1, input, profile)
        }
        IntentionKind::SeekPlayer => choose_social_anchor(input, profile),
        IntentionKind::Groom => {
            if input.sunbeam_warmth > 0.40 && rng.next_f32() < 0.65 {
                RoomAnchorId::SunbeamRug
            } else {
                choose_rest_anchor(input.sunbeam_warmth, profile, rng)
            }
        }
        IntentionKind::Patrol => {
            choose_patrol_anchor(Some(prev_anchor), input.sunbeam_warmth, profile, rng)
        }
    }
}

fn choose_offline_anchor(
    intention: IntentionKind,
    sunbeam_warmth: f32,
    profile: &BreedBehaviorProfile,
    rng: &mut Rng64,
) -> RoomAnchorId {
    match intention {
        IntentionKind::SunbeamNap => RoomAnchorId::SunbeamRug,
        IntentionKind::Sleep => choose_rest_anchor(sunbeam_warmth, profile, rng),
        IntentionKind::Eat | IntentionKind::BegAtBowl => RoomAnchorId::FoodMat,
        IntentionKind::Drink => RoomAnchorId::WaterStation,
        IntentionKind::WindowWatch => RoomAnchorId::WindowPerch,
        IntentionKind::ScratchPost => RoomAnchorId::ScratchPost,
        IntentionKind::PlayStalk | IntentionKind::Zoomies | IntentionKind::SeekPlayer => {
            RoomAnchorId::RoomCenter
        }
        IntentionKind::Retreat => {
            if has_quirk(profile, QuirkTag::PerchKing) || profile.perch_elevation > 0.65 {
                RoomAnchorId::WindowPerch
            } else if has_quirk(profile, QuirkTag::BoxObsessive) {
                RoomAnchorId::CardboardBox
            } else {
                RoomAnchorId::Armchair
            }
        }
        IntentionKind::Groom => {
            if sunbeam_warmth > 0.40 {
                RoomAnchorId::SunbeamRug
            } else {
                RoomAnchorId::Armchair
            }
        }
        IntentionKind::Patrol => choose_patrol_anchor(None, sunbeam_warmth, profile, rng),
    }
}

fn choose_patrol_anchor(
    exclude: Option<RoomAnchorId>,
    sunbeam_warmth: f32,
    profile: &BreedBehaviorProfile,
    rng: &mut Rng64,
) -> RoomAnchorId {
    let spots = [
        RoomAnchorId::RoomCenter,
        RoomAnchorId::WindowPerch,
        RoomAnchorId::CardboardBox,
        RoomAnchorId::SunbeamRug,
        RoomAnchorId::Armchair,
        RoomAnchorId::ScratchPost,
        RoomAnchorId::TidyCorner,
    ];
    let mut best = RoomAnchorId::RoomCenter;
    let mut best_score = -1.0_f32;
    for anchor in spots {
        if exclude == Some(anchor) {
            continue;
        }
        let mut score = 0.25 + 0.45 * rng.next_f32();
        if anchor == RoomAnchorId::CardboardBox && has_quirk(profile, QuirkTag::BoxObsessive) {
            score += 0.30;
        }
        if anchor == RoomAnchorId::WindowPerch && has_quirk(profile, QuirkTag::PerchKing) {
            score += 0.25;
        }
        if anchor == RoomAnchorId::SunbeamRug && sunbeam_warmth > 0.35 {
            score += 0.20 * clamp01(profile.thermal_sunbeam);
        }
        if score > best_score {
            best_score = score;
            best = anchor;
        }
    }
    best
}

fn choose_social_anchor(input: &BrainInput, profile: &BreedBehaviorProfile) -> RoomAnchorId {
    let candidates = [
        RoomAnchorId::RoomCenter,
        RoomAnchorId::SunbeamRug,
        RoomAnchorId::Armchair,
    ];
    let pointer = (input.sensory.pointer_x, input.sensory.pointer_y);
    let mut best = RoomAnchorId::RoomCenter;
    let mut best_score = -10.0_f32;
    for anchor in candidates {
        let pos = anchor_position(anchor, input);
        let dist = distance(pos, pointer);
        let closeness = (1.0 - dist).max(0.0);
        let velcro_weight = if has_quirk(profile, QuirkTag::VelcroShadow) {
            1.4
        } else {
            0.8
        };
        let sun_bonus = if anchor == RoomAnchorId::SunbeamRug && input.sunbeam_warmth > 0.35 {
            0.15
        } else {
            0.0
        };
        let score = closeness * velcro_weight + sun_bonus;
        if score > best_score {
            best_score = score;
            best = anchor;
        }
    }
    best
}

fn choose_retreat_anchor(
    cat_x: f32,
    cat_y: f32,
    input: &BrainInput,
    profile: &BreedBehaviorProfile,
) -> RoomAnchorId {
    let candidates = [
        RoomAnchorId::WindowPerch,
        RoomAnchorId::Armchair,
        RoomAnchorId::CardboardBox,
        RoomAnchorId::SunbeamRug,
    ];
    let pointer = (input.sensory.pointer_x, input.sensory.pointer_y);
    let mut best = RoomAnchorId::WindowPerch;
    let mut best_score = -10.0_f32;
    for anchor in candidates {
        let pos = anchor_position(anchor, input);
        let away_from_hand = distance(pos, pointer);
        let away_from_here = distance(pos, (cat_x, cat_y));
        let mut score = away_from_hand * 1.1 + away_from_here * 0.45;
        if anchor == RoomAnchorId::WindowPerch {
            score += 0.35 * clamp01(profile.perch_elevation);
            if has_quirk(profile, QuirkTag::PerchKing) {
                score += 0.25;
            }
        }
        if anchor == RoomAnchorId::CardboardBox && has_quirk(profile, QuirkTag::BoxObsessive) {
            score += 0.25;
        }
        if score > best_score {
            best_score = score;
            best = anchor;
        }
    }
    best
}

fn compute_target_fps(
    input: &BrainInput,
    is_moving: bool,
    is_sleeping: bool,
    is_playing: bool,
    posture: PostureState,
    action: ActionClip,
) -> u32 {
    let active_interaction = input.sensory.petting
        || input.sensory.toy_active
        || input.sensory.pointer_speed > 0.05
        || input.food_just_served
        || input.slow_blink_received;
    let active_motion = is_moving || is_playing || action != ActionClip::None;

    if active_interaction || active_motion || input.idle_user_secs <= 10.0 {
        60
    } else if (is_sleeping
        || matches!(
            posture,
            PostureState::Loaf
                | PostureState::CurledBall
                | PostureState::SideSprawl
                | PostureState::BellyUp
        ))
        && input.idle_user_secs > 15.0
    {
        15
    } else {
        30
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::BreedArchetypeId;

    fn standard_anchors() -> [(RoomAnchorId, (f32, f32)); 9] {
        [
            (RoomAnchorId::SunbeamRug, (0.48, 0.70)),
            (RoomAnchorId::WindowPerch, (0.21, 0.39)),
            (RoomAnchorId::Armchair, (0.14, 0.65)),
            (RoomAnchorId::FoodMat, (0.34, 0.85)),
            (RoomAnchorId::WaterStation, (0.63, 0.85)),
            (RoomAnchorId::ScratchPost, (0.74, 0.57)),
            (RoomAnchorId::CardboardBox, (0.84, 0.70)),
            (RoomAnchorId::RoomCenter, (0.50, 0.68)),
            (RoomAnchorId::TidyCorner, (0.88, 0.56)),
        ]
    }

    fn siamese_profile() -> BreedBehaviorProfile {
        BreedBehaviorProfile {
            id: BreedArchetypeId::Siamese,
            name: "Siamese",
            short_tagline: "Vocal shadow",
            quirks: [
                QuirkTag::ChattyGreeter,
                QuirkTag::VelcroShadow,
                QuirkTag::BirdChatterer,
            ],
            neuroticism: 0.34,
            extraversion: 0.88,
            dominance: 0.72,
            impulsiveness: 0.62,
            agreeableness: 0.84,
            vocal_chattiness: 0.95,
            thermal_sunbeam: 0.78,
            water_curiosity: 0.55,
            perch_elevation: 0.82,
            gait_speed_mul: 1.25,
            voice_pitch_mul: 1.12,
            voice_breathiness: 0.26,
            purr_hz: 26.8,
            init_trust: 0.38,
            trust_gain_mul: 1.15,
            belly_trust_gate: 0.72,
            overstim_rate_mul: 0.92,
            lap_flop_tendency: 0.72,
            personal_space: 0.12,
            grooming_freq_mul: 0.95,
        }
    }

    fn british_shorthair_profile() -> BreedBehaviorProfile {
        BreedBehaviorProfile {
            id: BreedArchetypeId::BritishShorthair,
            name: "British Shorthair",
            short_tagline: "Calm plush loaf",
            quirks: [
                QuirkTag::BoxObsessive,
                QuirkTag::SunbeamChaser,
                QuirkTag::QuietCompanion,
            ],
            neuroticism: 0.28,
            extraversion: 0.24,
            dominance: 0.42,
            impulsiveness: 0.20,
            agreeableness: 0.52,
            vocal_chattiness: 0.20,
            thermal_sunbeam: 0.72,
            water_curiosity: 0.40,
            perch_elevation: 0.22,
            gait_speed_mul: 0.80,
            voice_pitch_mul: 0.82,
            voice_breathiness: 0.38,
            purr_hz: 25.0,
            init_trust: 0.26,
            trust_gain_mul: 0.85,
            belly_trust_gate: 0.90,
            overstim_rate_mul: 1.05,
            lap_flop_tendency: 0.30,
            personal_space: 0.46,
            grooming_freq_mul: 0.90,
        }
    }

    fn base_room() -> RoomSnapshot {
        RoomSnapshot {
            food_kind: FoodKind::Wet,
            food_fill: 0.80,
            food_freshness: 0.95,
            bowl_shallow: true,
            water_fill: 0.90,
            water_separated: true,
            fountain_active: true,
            toy_active: false,
            toy_x: 0.50,
            toy_y: 0.68,
            tray_tidy: 0.92,
        }
    }

    fn base_drives() -> DrivesSnapshot {
        DrivesSnapshot {
            hunger: 0.35,
            thirst: 0.28,
            sleep_pressure: 0.40,
            predatory_energy: 0.42,
            social_need: 0.45,
            grooming_need: 0.35,
            stimulation_load: 0.05,
            valence: 0.40,
            arousal: 0.35,
            trust: 0.65,
            affection: 0.55,
        }
    }

    fn base_input() -> BrainInput {
        BrainInput {
            dt_secs: 0.1,
            local_hour: 14.5,
            crepuscular: 0.35,
            drives: base_drives(),
            sleep_stage: SleepStage::Awake,
            overstim_stage: 0,
            room: base_room(),
            sunbeam_warmth: 0.75,
            sunbeam_pos: (0.48, 0.70),
            food_pos: (0.34, 0.85),
            water_pos: (0.63, 0.85),
            anchor_positions: standard_anchors(),
            sensory: SensoryInput::default(),
            food_just_served: false,
            slow_blink_received: false,
            idle_user_secs: 2.0,
            routine_bins: [1.0 / 48.0; 48],
            sulk_timer_s: 0.0,
            welcome_home_trigger: false,
            call_target: None,
        }
    }

    #[test]
    fn hysteresis_prevents_rapid_ping_pong_between_close_drives() {
        let profile = siamese_profile();
        let mut brain = BrainState::new_at(RoomAnchorId::RoomCenter, (0.50, 0.68));
        let mut rng = Rng64::new(2026);
        let mut input = base_input();
        input.drives.sleep_pressure = 0.56;
        input.drives.grooming_need = 0.56;
        input.drives.social_need = 0.58;
        input.drives.predatory_energy = 0.54;
        input.room.food_kind = FoodKind::None;
        input.room.food_fill = 0.0;

        let mut last_intention = brain.intention;
        let mut last_switch_tick = 0_u32;
        let mut switches = 0_u32;
        let mut rapid_reversals = 0_u32;
        let mut prev_before_switch = brain.intention;

        for tick in 1_u32..=1200 {
            let out = brain.step(&input, &profile, &mut rng);
            if out.intention != last_intention {
                if out.intention == prev_before_switch && tick.saturating_sub(last_switch_tick) < 60
                {
                    rapid_reversals += 1;
                }
                prev_before_switch = last_intention;
                last_intention = out.intention;
                last_switch_tick = tick;
                switches += 1;
            }
        }

        assert_eq!(
            rapid_reversals, 0,
            "expected zero rapid A->B->A ping-pong reversals within 6s"
        );
        assert!(
            switches <= 18,
            "too many intention switches over 120s: {switches}"
        );
    }

    #[test]
    fn siamese_and_british_shorthair_diverge_in_offline_activity_and_anchors() {
        let siamese = siamese_profile();
        let british = british_shorthair_profile();

        let mut sia_sleep_buckets = 0_u32;
        let mut bsh_sleep_buckets = 0_u32;
        let mut sia_active_buckets = 0_u32;
        let mut bsh_active_buckets = 0_u32;
        let mut bsh_box_or_sun = 0_u32;
        let mut sia_perch = 0_u32;

        let mut sia_brain = BrainState::new_at(RoomAnchorId::RoomCenter, (0.50, 0.68));
        let mut bsh_brain = BrainState::new_at(RoomAnchorId::RoomCenter, (0.50, 0.68));
        let mut sia_rng = Rng64::new(777);
        let mut bsh_rng = Rng64::new(777);

        let room = base_room();
        let drives = DrivesSnapshot {
            hunger: 0.25,
            thirst: 0.20,
            sleep_pressure: 0.54,
            predatory_energy: 0.62,
            social_need: 0.65,
            grooming_need: 0.28,
            stimulation_load: 0.0,
            valence: 0.50,
            arousal: 0.45,
            trust: 0.70,
            affection: 0.60,
        };

        for idx in 0_u32..240 {
            let hour = f32::from(u8::try_from(idx % 24).expect("mod 24 fits u8"));
            let crep = if (8.0..=17.0).contains(&hour) {
                0.25
            } else {
                0.75
            };
            let warmth = if (10.0..=16.0).contains(&hour) {
                0.80
            } else {
                0.0
            };

            let so = sia_brain.step_offline_bucket(
                hour,
                crep,
                &drives,
                &room,
                warmth,
                &siamese,
                &mut sia_rng,
            );
            let bo = bsh_brain.step_offline_bucket(
                hour,
                crep,
                &drives,
                &room,
                warmth,
                &british,
                &mut bsh_rng,
            );

            if so.slept {
                sia_sleep_buckets += 1;
            }
            if bo.slept {
                bsh_sleep_buckets += 1;
            }
            if so.played
                || matches!(
                    so.intention,
                    IntentionKind::WindowWatch | IntentionKind::Patrol
                )
            {
                sia_active_buckets += 1;
            }
            if bo.played
                || matches!(
                    bo.intention,
                    IntentionKind::WindowWatch | IntentionKind::Patrol
                )
            {
                bsh_active_buckets += 1;
            }
            if matches!(
                bo.anchor,
                RoomAnchorId::CardboardBox | RoomAnchorId::SunbeamRug
            ) {
                bsh_box_or_sun += 1;
            }
            if so.anchor == RoomAnchorId::WindowPerch {
                sia_perch += 1;
            }
        }

        assert!(
            bsh_sleep_buckets > sia_sleep_buckets,
            "British Shorthair ({bsh_sleep_buckets}) should sleep more than Siamese ({sia_sleep_buckets})"
        );
        assert!(
            sia_active_buckets > bsh_active_buckets,
            "Siamese ({sia_active_buckets}) should be more active than British Shorthair ({bsh_active_buckets})"
        );
        assert!(
            bsh_box_or_sun > 0 && sia_perch > 0,
            "expected quirk-aligned anchors: bsh_box_or_sun={bsh_box_or_sun}, sia_perch={sia_perch}"
        );
    }

    #[test]
    fn siamese_vocalizes_more_than_british_shorthair_at_bowl() {
        let siamese = siamese_profile();
        let british = british_shorthair_profile();
        let mut sia_live = BrainState::new_at(RoomAnchorId::FoodMat, (0.34, 0.85));
        let mut bsh_live = BrainState::new_at(RoomAnchorId::FoodMat, (0.34, 0.85));
        sia_live.intention = IntentionKind::BegAtBowl;
        bsh_live.intention = IntentionKind::BegAtBowl;
        sia_live.ritual_phase = 1;
        bsh_live.ritual_phase = 1;
        let mut beg_input = base_input();
        beg_input.room.food_kind = FoodKind::None;
        beg_input.room.food_fill = 0.0;
        beg_input.drives.hunger = 0.85;
        beg_input.local_hour = 19.0;

        let mut sia_vocals = 0_u32;
        let mut bsh_vocals = 0_u32;
        let mut vrng_a = Rng64::new(9001);
        let mut vrng_b = Rng64::new(9001);
        for _ in 0..600 {
            if sia_live.step(&beg_input, &siamese, &mut vrng_a).vocal_event != VocalKind::None {
                sia_vocals += 1;
            }
            if bsh_live.step(&beg_input, &british, &mut vrng_b).vocal_event != VocalKind::None {
                bsh_vocals += 1;
            }
        }
        assert!(
            sia_vocals > bsh_vocals,
            "Siamese ({sia_vocals}) should vocalize more than British Shorthair ({bsh_vocals})"
        );
    }

    #[test]
    fn offline_buckets_are_bit_deterministic_over_24_hours() {
        let profile = british_shorthair_profile();
        let mut brain_a = BrainState::new_at(RoomAnchorId::Armchair, (0.14, 0.65));
        let mut brain_b = BrainState::new_at(RoomAnchorId::Armchair, (0.14, 0.65));
        let mut rng_a = Rng64::new(4242);
        let mut rng_b = Rng64::new(4242);
        let room = base_room();
        let mut drives = base_drives();

        let mut slept_count = 0_u32;
        for step_idx in 0_u16..288 {
            let hour = (f32::from(step_idx) * 5.0 / 60.0).rem_euclid(24.0);
            let crep = if (5.5..=8.5).contains(&hour) || (18.0..=21.0).contains(&hour) {
                0.85
            } else {
                0.20
            };
            let warmth = if (10.0..=16.5).contains(&hour) {
                0.75
            } else {
                0.0
            };
            drives.sleep_pressure = if (1.0..=5.0).contains(&hour) || (12.0..=15.0).contains(&hour)
            {
                0.78
            } else {
                0.30
            };

            let out_a = brain_a
                .step_offline_bucket(hour, crep, &drives, &room, warmth, &profile, &mut rng_a);
            let out_b = brain_b
                .step_offline_bucket(hour, crep, &drives, &room, warmth, &profile, &mut rng_b);
            assert_eq!(out_a, out_b, "divergence at offline bucket {step_idx}");
            assert_eq!(brain_a, brain_b);
            if out_a.slept {
                slept_count += 1;
            }
        }
        assert!(
            slept_count > 40,
            "expected substantial offline sleep, got {slept_count}"
        );
    }

    #[test]
    fn overstimulation_stage_6_triggers_gentle_paw_push_retreat_and_groom_reset() {
        let profile = siamese_profile();
        let mut brain = BrainState::new_at(RoomAnchorId::RoomCenter, (0.50, 0.68));
        let mut rng = Rng64::new(1337);
        let mut input = base_input();
        input.overstim_stage = 6;
        input.sensory.petting = true;
        input.sensory.pointer_x = 0.50;
        input.sensory.pointer_y = 0.68;

        let first = brain.step(&input, &profile, &mut rng);
        assert_eq!(first.intention, IntentionKind::Retreat);
        assert_eq!(first.action, ActionClip::GentlePawPush);
        assert_ne!(first.vocal_event, VocalKind::HissSoft);

        input.overstim_stage = 0;
        input.sensory.petting = false;
        let mut saw_movement = false;
        let mut saw_groom_reset = false;
        for _ in 0..120 {
            let out = brain.step(&input, &profile, &mut rng);
            if (out.vx * out.vx + out.vy * out.vy) > 1.0e-4 {
                saw_movement = true;
            }
            if out.intention == IntentionKind::Retreat && out.action == ActionClip::GroomFace {
                saw_groom_reset = true;
                assert!(out.is_grooming);
                break;
            }
        }
        assert!(
            saw_movement,
            "expected cat to hop away toward a safe anchor"
        );
        assert!(
            saw_groom_reset,
            "expected retreat to end with calming GroomFace reset"
        );
    }

    #[test]
    fn food_served_and_drink_rituals_emit_expected_clips_portions_and_foley() {
        let profile = siamese_profile();
        let mut brain = BrainState::new_at(RoomAnchorId::FoodMat, (0.34, 0.85));
        let mut rng = Rng64::new(55);
        let mut input = base_input();
        input.food_just_served = true;
        input.drives.hunger = 0.80;

        let greet = brain.step(&input, &profile, &mut rng);
        assert_eq!(greet.intention, IntentionKind::Eat);
        assert_eq!(greet.vocal_event, VocalKind::TrillGreet);

        input.food_just_served = false;
        let mut saw_sniff = false;
        let mut saw_lick_wet = false;
        let mut saw_wet_foley = false;
        let mut total_ate = 0.0_f32;
        for _ in 0..100 {
            let out = brain.step(&input, &profile, &mut rng);
            if out.action == ActionClip::Sniff {
                saw_sniff = true;
            }
            if out.action == ActionClip::LickWet {
                saw_lick_wet = true;
            }
            if out.foley_event == FoleyKind::WetLick {
                saw_wet_foley = true;
            }
            total_ate += out.ate_portion;
        }
        assert!(saw_sniff, "Eat ritual must sniff before eating");
        assert!(saw_lick_wet, "Wet food Eat ritual must play LickWet");
        assert!(saw_wet_foley, "Wet food Eat ritual must emit WetLick foley");
        assert!(
            total_ate > 0.10,
            "Eat ritual must emit positive ate_portion"
        );

        let mut drink_brain = BrainState::new_at(RoomAnchorId::WaterStation, (0.63, 0.85));
        drink_brain.intention = IntentionKind::Drink;
        drink_brain.ritual_phase = 0;
        let mut drink_input = base_input();
        drink_input.drives.thirst = 0.85;
        let mut saw_paw_tap = false;
        let mut saw_water_lap = false;
        let mut lap_foley_count = 0_u32;
        let mut total_drank = 0.0_f32;
        for _ in 0..60 {
            let out = drink_brain.step(&drink_input, &profile, &mut rng);
            if out.action == ActionClip::PawTapWater {
                saw_paw_tap = true;
            }
            if out.action == ActionClip::LapWater {
                saw_water_lap = true;
            }
            if out.foley_event == FoleyKind::WaterLap {
                lap_foley_count += 1;
            }
            total_drank += out.drank_portion;
        }
        assert!(saw_paw_tap, "Drink ritual must perform PawTapWater");
        assert!(saw_water_lap, "Drink ritual must transition to LapWater");
        assert!(
            lap_foley_count >= 10,
            "expected ~3.5 Hz WaterLap foley bursts, got {lap_foley_count}"
        );
        assert!(
            total_drank > 0.10,
            "Drink ritual must emit positive drank_portion"
        );
    }

    #[test]
    fn toy_slow_blink_sleep_knead_and_scratch_rituals_progress_cleanly() {
        let profile = siamese_profile();
        let mut rng = Rng64::new(314);

        let mut toy_brain = BrainState::new_at(RoomAnchorId::RoomCenter, (0.50, 0.68));
        let mut toy_input = base_input();
        toy_input.sensory.toy_active = true;
        toy_input.sensory.toy_x = 0.60;
        toy_input.sensory.toy_y = 0.68;
        toy_input.sensory.toy_speed = 0.4;
        let mut saw_bat = false;
        for _ in 0..30 {
            let out = toy_brain.step(&toy_input, &profile, &mut rng);
            assert_eq!(out.intention, IntentionKind::PlayStalk);
            assert!(out.is_playing);
            if out.action == ActionClip::BatToy {
                saw_bat = true;
                break;
            }
        }
        assert!(
            saw_bat,
            "PlayStalk should reach BatToy pounce on active toy"
        );

        let mut blink_brain = BrainState::new_at(RoomAnchorId::Armchair, (0.14, 0.65));
        let mut blink_input = base_input();
        blink_input.slow_blink_received = true;
        let blink_out = blink_brain.step(&blink_input, &profile, &mut rng);
        assert_eq!(blink_out.intention, IntentionKind::SeekPlayer);
        assert!(blink_out.is_social);

        let mut nap_brain = BrainState::new_at(RoomAnchorId::SunbeamRug, (0.48, 0.70));
        nap_brain.intention = IntentionKind::SunbeamNap;
        nap_brain.ritual_phase = 0;
        let mut nap_input = base_input();
        nap_input.drives.trust = 0.85;
        nap_input.drives.arousal = 0.15;
        nap_input.drives.sleep_pressure = 0.75;
        nap_input.sunbeam_warmth = 0.85;
        let mut saw_knead = false;
        let mut saw_belly_up = false;
        for _ in 0..50 {
            let out = nap_brain.step(&nap_input, &profile, &mut rng);
            if out.action == ActionClip::Knead {
                saw_knead = true;
            }
            if out.posture == PostureState::BellyUp && out.is_sleeping {
                saw_belly_up = true;
            }
        }
        assert!(saw_knead, "SunbeamNap should knead before settling");
        assert!(
            saw_belly_up,
            "high trust + warm sunbeam should unlock BellyUp"
        );
    }

    #[test]
    fn adaptive_power_fps_tracks_active_ambient_and_sleeping_tiers() {
        let profile = british_shorthair_profile();
        let mut rng = Rng64::new(88);

        let mut active_brain = BrainState::new_at(RoomAnchorId::WindowPerch, (0.21, 0.39));
        active_brain.intention = IntentionKind::WindowWatch;
        active_brain.ritual_phase = 1;
        let mut input = base_input();
        input.idle_user_secs = 2.0;
        assert_eq!(active_brain.step(&input, &profile, &mut rng).target_fps, 60);

        input.idle_user_secs = 12.0;
        assert_eq!(active_brain.step(&input, &profile, &mut rng).target_fps, 30);

        let mut sleep_brain = BrainState::new_at(RoomAnchorId::SunbeamRug, (0.48, 0.70));
        sleep_brain.intention = IntentionKind::SunbeamNap;
        sleep_brain.ritual_phase = 2;
        sleep_brain.posture = PostureState::SideSprawl;
        input.idle_user_secs = 20.0;
        input.drives.sleep_pressure = 0.75;
        input.sleep_stage = SleepStage::LightNrem;
        let sleep_out = sleep_brain.step(&input, &profile, &mut rng);
        assert_eq!(sleep_out.target_fps, 15);
        assert_ne!(sleep_out.status_line, "");
        assert_eq!(
            BrainState::human_status_line(
                IntentionKind::SunbeamNap,
                PostureState::SideSprawl,
                SleepStage::LightNrem,
                ActionClip::None,
                RoomAnchorId::SunbeamRug,
            ),
            "Melted sideways across the warm sunbeam."
        );
    }

    #[test]
    fn scratch_window_zoomies_and_wake_stretch_rituals_work() {
        let profile = siamese_profile();
        let mut rng = Rng64::new(606);
        let input = base_input();

        let mut scratch_brain = BrainState::new_at(RoomAnchorId::ScratchPost, (0.74, 0.57));
        scratch_brain.intention = IntentionKind::ScratchPost;
        scratch_brain.ritual_phase = 0;
        let mut saw_sisal = false;
        for _ in 0..20 {
            let out = scratch_brain.step(&input, &profile, &mut rng);
            if out.posture == PostureState::ScratchUpright
                && out.foley_event == FoleyKind::ScratchSisal
            {
                saw_sisal = true;
                break;
            }
        }
        assert!(
            saw_sisal,
            "ScratchPost should emit ScratchSisal while ScratchUpright"
        );

        let mut window_brain = BrainState::new_at(RoomAnchorId::WindowPerch, (0.21, 0.39));
        window_brain.intention = IntentionKind::WindowWatch;
        window_brain.ritual_phase = 1;
        let mut window_input = base_input();
        window_input.drives.sleep_pressure = 0.20;
        window_input.drives.hunger = 0.15;
        let mut saw_chatter = false;
        for _ in 0..180 {
            if window_brain
                .step(&window_input, &profile, &mut rng)
                .vocal_event
                == VocalKind::BirdChatter
            {
                saw_chatter = true;
                break;
            }
        }
        assert!(
            saw_chatter,
            "BirdChatterer should emit BirdChatter during WindowWatch"
        );

        let mut zoom_brain = BrainState::new_at(RoomAnchorId::FoodMat, (0.34, 0.85));
        zoom_brain.intention = IntentionKind::Zoomies;
        zoom_brain.ritual_phase = 0;
        let mut saw_paw_step = false;
        for _ in 0..40 {
            let out = zoom_brain.step(&input, &profile, &mut rng);
            assert!(out.is_playing);
            if out.foley_event == FoleyKind::PawStep {
                saw_paw_step = true;
                break;
            }
        }
        assert!(saw_paw_step, "Zoomies sprint should emit PawStep foley");

        let mut wake_brain = BrainState::new_at(RoomAnchorId::Armchair, (0.14, 0.65));
        wake_brain.intention = IntentionKind::Sleep;
        wake_brain.ritual_phase = 2;
        wake_brain.ritual_timer_s = 15.0;
        let mut wake_input = base_input();
        wake_input.drives.sleep_pressure = 0.15;
        wake_input.sleep_stage = SleepStage::LightNrem;
        let wake_out = wake_brain.step(&wake_input, &profile, &mut rng);
        assert_eq!(wake_out.posture, PostureState::StretchBow);
        assert_eq!(wake_out.action, ActionClip::StretchWake);
    }

    #[test]
    fn v4_telegraph_cooldowns_night_window_toy_guard_welcome_home_and_probabilistic_drink_work() {
        let profile = siamese_profile();
        let mut rng = Rng64::new(7777);

        let mut tele_brain = BrainState::new_at(RoomAnchorId::Armchair, (0.14, 0.65));
        let mut call_input = base_input();
        call_input.call_target = Some((0.76, 0.72));
        let first = tele_brain.step(&call_input, &profile, &mut rng);
        assert!(
            first.telegraph_s > 0.20,
            "entering distant call_to must telegraph before walking, got {}",
            first.telegraph_s
        );
        assert!(
            first.move_speed < 1.0e-5,
            "cat must not move during pre-move telegraph"
        );
        assert_eq!(first.action, ActionClip::OrientLook);
        assert!((first.look_target_x - 0.76).abs() < 1.0e-3);

        call_input.call_target = None;
        let mut started_moving = false;
        for _ in 0..20 {
            let out = tele_brain.step(&call_input, &profile, &mut rng);
            if out.move_speed > 0.01 {
                started_moving = true;
                break;
            }
        }
        assert!(
            started_moving,
            "cat must begin walking after telegraph finishes"
        );

        let mut night_input = base_input();
        night_input.local_hour = 23.0;
        night_input.sunbeam_warmth = 0.0;
        night_input.crepuscular = 0.12;
        night_input.room.toy_active = false;
        let night_ctx = UtilityContext {
            local_hour: night_input.local_hour,
            crepuscular: night_input.crepuscular,
            drives: &night_input.drives,
            sleep_stage: SleepStage::Awake,
            overstim_stage: 0,
            room: &night_input.room,
            sunbeam_warmth: 0.0,
            user_present: true,
            disengage_timer_s: 0.0,
            sulk_timer_s: 0.0,
            scratch_need: 0.0,
            boredom: 0.2,
            routine_bins: &night_input.routine_bins,
            cooldown_s: &[0.0; INTENTION_COUNT],
            last_completed: [None; 3],
            offline: false,
        };
        assert_eq!(
            score_play_stalk(&night_ctx, &profile),
            0.0,
            "PlayStalk must score 0.0 without an active toy"
        );
        assert_eq!(
            score_intention(IntentionKind::ScratchPost, &night_ctx, &profile),
            0.0,
            "ScratchPost must score 0.0 when scratch_need is depleted"
        );
        let night_win = score_window_watch(&night_ctx, &profile);
        assert!(
            night_win < 0.28,
            "night WindowWatch must stay low without daylight, got {night_win}"
        );

        let mut reunion_brain = BrainState::new_at(RoomAnchorId::SunbeamRug, (0.48, 0.70));
        reunion_brain.intention = IntentionKind::Sleep;
        reunion_brain.ritual_phase = 2;
        let mut reunion_input = base_input();
        reunion_input.welcome_home_trigger = true;
        reunion_input.sleep_stage = SleepStage::LightNrem;
        let reunion_out = reunion_brain.step(&reunion_input, &profile, &mut rng);
        assert!(reunion_out.welcome_home_active);
        assert_eq!(reunion_out.action, ActionClip::StretchWake);
        assert_eq!(reunion_out.vocal_event, VocalKind::TrillGreet);
        assert_eq!(
            reunion_brain.pending_intention,
            Some(IntentionKind::SeekPlayer)
        );

        let mut tapped = 0_u32;
        let mut skipped_tap = 0_u32;
        let bsh = british_shorthair_profile();
        let drink_input = base_input();
        for seed in 1_u64..=30 {
            let mut db = BrainState::new_at(RoomAnchorId::WaterStation, (0.63, 0.85));
            let mut drng = Rng64::new(seed * 17);
            db.enter_intention(IntentionKind::Drink, &drink_input, &bsh, &mut drng);
            if db.drink_will_tap {
                tapped += 1;
            } else {
                skipped_tap += 1;
            }
        }
        assert!(
            tapped > 0 && skipped_tap > 0,
            "PawTapWater must be probabilistic, not 100% forced: tapped={tapped}, skipped={skipped_tap}"
        );
    }
}
