use cat_core::CatSimulation;
use cat_core::types::{
    ActionClip, BlinkMode, BreedArchetypeId, FoodKind, IntentionKind, PetZone, PostureState,
    RoomAnchorId, RoomSnapshot, SleepStage, TimeSnapshot, VocalKind,
};
use glam::{Mat4, Vec3};

use crate::assets::{BREED_SPECS, BreedSpec};
use crate::num::{srgb_to_linear_f32, u64_to_u32_lo};
use crate::pose::{LoopMode, PoseGraphPlayer, PoseOverlay, sample_ground_y};
use crate::room_3d::{
    CARDBOARD_BOX_WORLD_POS, FOOD_BOWL_WORLD_POS, LITTER_TRAY_WORLD_POS,
    WATER_BOWL_BESIDE_FOOD_POS, WATER_BOWL_SEPARATED_POS,
};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CameraPreset {
    HeroThreeQuarter,
    FaceCloseUp,
    SideProfile,
    FullRoom,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SceneMode {
    LivingRoom,
    PhotoStudio,
}

impl SceneMode {
    #[must_use]
    pub const fn toggle(self) -> Self {
        match self {
            Self::LivingRoom => Self::PhotoStudio,
            Self::PhotoStudio => Self::LivingRoom,
        }
    }

    #[must_use]
    pub const fn label(self) -> &'static str {
        match self {
            Self::LivingRoom => "Living Room",
            Self::PhotoStudio => "Photo Studio",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TimeOfDay {
    Morning,
    GoldenSunset,
    CozyNight,
}

impl TimeOfDay {
    #[must_use]
    pub const fn next(self) -> Self {
        match self {
            Self::Morning => Self::GoldenSunset,
            Self::GoldenSunset => Self::CozyNight,
            Self::CozyNight => Self::Morning,
        }
    }

    #[must_use]
    pub const fn clock_hour(self) -> f32 {
        match self {
            Self::Morning => 10.5,
            Self::GoldenSunset => 17.5,
            Self::CozyNight => 21.5,
        }
    }

    #[must_use]
    pub const fn label(self) -> &'static str {
        match self {
            Self::Morning => "Morning",
            Self::GoldenSunset => "Golden Sunset",
            Self::CozyNight => "Cozy Night",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DesktopPetZone {
    None,
    Forehead,
    Chin,
    Cheek,
    NeckChest,
    Back,
    TailBase,
    Belly,
    Paws,
    TailShaft,
    Ears,
}

impl DesktopPetZone {
    #[must_use]
    pub const fn to_core_zone(self) -> PetZone {
        match self {
            Self::None => PetZone::None,
            Self::Forehead => PetZone::Forehead,
            Self::Chin => PetZone::Chin,
            Self::Cheek => PetZone::Cheek,
            Self::NeckChest => PetZone::NeckChest,
            Self::Back => PetZone::Back,
            Self::TailBase => PetZone::TailBase,
            Self::Belly => PetZone::Belly,
            Self::Paws => PetZone::Paws,
            Self::TailShaft => PetZone::TailShaft,
            Self::Ears => PetZone::Ears,
        }
    }

    #[must_use]
    pub const fn is_aversive(self) -> bool {
        matches!(self, Self::Belly | Self::Paws | Self::TailShaft)
    }

    #[must_use]
    pub const fn label(self) -> &'static str {
        match self {
            Self::None => "None",
            Self::Forehead => "Forehead",
            Self::Chin => "Chin",
            Self::Cheek => "Cheek",
            Self::NeckChest => "Neck/Chest",
            Self::Back => "Back",
            Self::TailBase => "Tail Base",
            Self::Belly => "Belly",
            Self::Paws => "Paws",
            Self::TailShaft => "Tail",
            Self::Ears => "Ears",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DragPetInput {
    pub zone: DesktopPetZone,
    pub ndc_x: f32,
    pub ndc_y: f32,
    pub aspect: f32,
    pub speed: f32,
    pub dir_dot: f32,
}

#[derive(Debug, Clone, Copy)]
pub struct LightingParams {
    pub sun_dir: Vec3,
    pub sun_color: Vec3,
    pub sky_color: Vec3,
    pub ground_color: Vec3,
    pub rim_dir: Vec3,
    pub rim_color: Vec3,
    pub lamp_pos: Vec3,
    pub lamp_intensity: f32,
    pub exposure: f32,
    pub sunbeam_strength: f32,
    pub clear_color: [f64; 4],
}

#[derive(Debug, Clone)]
pub struct CatVisualRenderState {
    pub eyelid_open: f32,
    pub eyelid_up_l: f32,
    pub eyelid_up_r: f32,
    pub eyelid_lo_l: f32,
    pub eyelid_lo_r: f32,
    pub blink_mode: BlinkMode,
    pub pupil_dilation: f32,
    pub gaze_x: f32,
    pub gaze_y: f32,
    pub eye_yaw: f32,
    pub eye_pitch: f32,
    pub head_yaw: f32,
    pub head_pitch: f32,
    pub head_roll: f32,
    pub ear_left_yaw: f32,
    pub ear_left_pitch: f32,
    pub ear_right_yaw: f32,
    pub ear_right_pitch: f32,
    pub ear_flatten: f32,
    pub tail_elevation: f32,
    pub tail_hook: f32,
    pub tail_sway: f32,
    pub tail_tip_flick: f32,
    pub tail_curl: f32,
    pub tail_tuck: f32,
    pub tail_puff: f32,
    pub breathing_phase: f32,
    pub breathing_bpm: f32,
    pub breath_expand: f32,
    pub jaw_open: f32,
    pub rem_twitch: f32,
    pub back_skin_ripple: f32,
    pub skin_ripple: f32,
    pub whisker_spread: f32,
    pub coat_gloss: f32,
    pub body_tension: f32,
    pub overstim_stage: u8,
    pub ear_scale: f32,
    pub posture: PostureState,
    pub sleep_stage: SleepStage,
    pub action: ActionClip,
    pub intention: IntentionKind,
    pub target_x: f32,
    pub target_y: f32,
    pub look_target_x: f32,
    pub look_target_y: f32,
    pub telegraph_s: f32,
    pub move_speed: f32,
    pub action_phase: f32,
    pub sulk_timer_s: f32,
    pub welcome_home_active: bool,
    pub spine_curve_yaw: f32,
    pub spine_bank_roll: f32,
    pub spine_arch_pitch: f32,
    pub fur_inertia_world: Vec3,
    pub nose_wetness: f32,
    pub sunbeam_world_rect: [f32; 4],
    pub sunbeam_warmth: f32,
    pub ambient_lux: f32,
    pub target_fps: u32,
    pub days_together: u32,
    pub room: RoomSnapshot,
    pub toy_world_pos: Vec3,
    pub status_line: String,
    pub warning_cue: String,
}

impl Default for CatVisualRenderState {
    fn default() -> Self {
        Self {
            eyelid_open: 0.99,
            eyelid_up_l: -0.01,
            eyelid_up_r: -0.01,
            eyelid_lo_l: 0.02,
            eyelid_lo_r: 0.02,
            blink_mode: BlinkMode::Normal,
            pupil_dilation: 0.38,
            gaze_x: 0.5,
            gaze_y: 0.5,
            eye_yaw: 0.0,
            eye_pitch: 0.0,
            head_yaw: 0.0,
            head_pitch: 0.0,
            head_roll: 0.0,
            ear_left_yaw: 0.0,
            ear_left_pitch: 0.0,
            ear_right_yaw: 0.0,
            ear_right_pitch: 0.0,
            ear_flatten: 0.0,
            tail_elevation: 0.55,
            tail_hook: 0.30,
            tail_sway: 0.0,
            tail_tip_flick: 0.0,
            tail_curl: 0.30,
            tail_tuck: 0.0,
            tail_puff: 0.0,
            breathing_phase: 0.0,
            breathing_bpm: 24.0,
            breath_expand: 0.35,
            jaw_open: 0.0,
            rem_twitch: 0.0,
            back_skin_ripple: 0.0,
            skin_ripple: 0.0,
            whisker_spread: 0.0,
            coat_gloss: 0.55,
            body_tension: 0.20,
            overstim_stage: 0,
            ear_scale: 1.0,
            posture: PostureState::Stand,
            sleep_stage: SleepStage::Awake,
            action: ActionClip::None,
            intention: IntentionKind::Patrol,
            target_x: 0.50,
            target_y: 0.68,
            look_target_x: 0.50,
            look_target_y: 0.68,
            telegraph_s: 0.0,
            move_speed: 0.0,
            action_phase: 0.0,
            sulk_timer_s: 0.0,
            welcome_home_active: false,
            spine_curve_yaw: 0.0,
            spine_bank_roll: 0.0,
            spine_arch_pitch: 0.0,
            fur_inertia_world: Vec3::ZERO,
            nose_wetness: 0.72,
            sunbeam_world_rect: [0.02, 0.06, 0.55, 0.42],
            sunbeam_warmth: 0.65,
            ambient_lux: 0.75,
            target_fps: 60,
            days_together: 1,
            room: RoomSnapshot {
                food_kind: FoodKind::Wet,
                food_fill: 0.75,
                food_freshness: 1.0,
                bowl_shallow: true,
                water_fill: 0.90,
                water_separated: true,
                fountain_active: true,
                toy_active: false,
                toy_x: 0.5,
                toy_y: 0.5,
                tray_tidy: 0.92,
            },
            toy_world_pos: Vec3::new(0.0, -2.0, 0.0),
            status_line: String::new(),
            warning_cue: String::new(),
        }
    }
}

#[must_use]
pub fn room_norm_to_world(nx: f32, ny: f32) -> Vec3 {
    let x = ((nx.clamp(0.0, 1.0) - 0.50) * 2.80).clamp(-1.38, 1.55);
    let z = ((ny.clamp(0.0, 1.0) - 0.68) * 2.10 + 0.04).clamp(-1.05, 1.12);
    Vec3::new(x, sample_ground_y(x, z), z)
}

#[must_use]
pub fn world_to_room_norm(pos: Vec3) -> (f32, f32) {
    let nx = (pos.x / 2.80 + 0.50).clamp(0.0, 1.0);
    let ny = ((pos.z - 0.04) / 2.10 + 0.68).clamp(0.0, 1.0);
    (nx, ny)
}

const ROOM_WALK_MIN_X: f32 = -1.35;
const ROOM_WALK_MAX_X: f32 = 1.55;
const ROOM_WALK_MIN_Z: f32 = -1.05;
const ROOM_WALK_MAX_Z: f32 = 1.15;

const CAM_MIN_X: f32 = -1.72;
const CAM_MAX_X: f32 = 2.02;
const CAM_MIN_Y: f32 = 0.08;
const CAM_MAX_Y: f32 = 2.40;
const CAM_MIN_Z: f32 = -1.42;
const CAM_MAX_Z: f32 = 2.65;

#[derive(Debug)]
pub struct GameWorld {
    pub sim: CatSimulation,
    pub skeleton: PoseGraphPlayer,
    pub visual: CatVisualRenderState,
    pub breed_index: usize,
    pub cat_pos: Vec3,
    pub cat_yaw: f32,
    pub target_pos: Vec3,
    pub walking_override: bool,
    move_speed: f32,
    yaw_velocity: f32,
    fur_spring_vel: Vec3,
    pending_bowl_target: Option<Vec3>,
    pending_food_clip: &'static str,
    eat_drink_timer: f32,
    pub purr_timer: f32,
    petting_active: bool,
    active_pet_zone: DesktopPetZone,
    manual_pose_timer: f32,
    telegraph_timer: f32,
    cursor_gaze_world: Option<Vec3>,
    cursor_idle_secs: f32,
    last_vocal_seq: u32,
    vocal_jaw_timer: f32,
    pub food_fill: f32,
    pub water_fill: f32,
    pub time_of_day: TimeOfDay,
    pub scene_mode: SceneMode,
    pub lamp_on: bool,
    pub cam_preset: CameraPreset,
    pub cam_yaw: f32,
    pub cam_pitch: f32,
    pub cam_distance: f32,
    pub cam_target: Vec3,
    pub elapsed_secs: f32,
    sim_utc_ms: u64,
}

impl GameWorld {
    #[must_use]
    pub fn new(initial_breed_index: usize) -> Self {
        let idx = initial_breed_index.min(BREED_SPECS.len() - 1);
        let core_breed = breed_from_index(idx);
        let start_ms: u64 = 1_767_000_000_000;
        let mut sim = CatSimulation::new(core_breed, start_ms, -480, 4242);
        sim.set_clock_hour(TimeOfDay::Morning.clock_hour());
        let (initial_lamp, initial_food, initial_water) = {
            let s = sim.snapshot();
            (
                s.time.lamp_on,
                s.room.food_fill.clamp(0.0, 1.0),
                s.room.water_fill.clamp(0.0, 1.0),
            )
        };
        let start_pos = Vec3::new(0.0, sample_ground_y(0.0, 0.04), 0.04);

        let mut world = Self {
            sim,
            skeleton: PoseGraphPlayer::new("Idle_Breathe"),
            visual: CatVisualRenderState::default(),
            breed_index: idx,
            cat_pos: start_pos,
            cat_yaw: 0.25,
            target_pos: start_pos,
            walking_override: false,
            move_speed: 0.0,
            yaw_velocity: 0.0,
            fur_spring_vel: Vec3::ZERO,
            pending_bowl_target: None,
            pending_food_clip: "Eat_Drink",
            eat_drink_timer: 0.0,
            purr_timer: 0.0,
            petting_active: false,
            active_pet_zone: DesktopPetZone::None,
            manual_pose_timer: 0.0,
            telegraph_timer: 0.0,
            cursor_gaze_world: None,
            cursor_idle_secs: 10.0,
            last_vocal_seq: 0,
            vocal_jaw_timer: 0.0,
            food_fill: initial_food,
            water_fill: initial_water,
            time_of_day: TimeOfDay::Morning,
            scene_mode: SceneMode::LivingRoom,
            lamp_on: initial_lamp,
            cam_preset: CameraPreset::HeroThreeQuarter,
            cam_yaw: 0.62,
            cam_pitch: 0.24,
            cam_distance: 1.04,
            cam_target: start_pos + Vec3::new(0.0, 0.22, 0.0),
            elapsed_secs: 0.0,
            sim_utc_ms: start_ms,
        };
        world.sync_visual_from_snapshot(1.0 / 60.0);
        world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
        world
    }

    #[must_use]
    pub fn current_breed(&self) -> &'static BreedSpec {
        BREED_SPECS.get(self.breed_index).unwrap_or(&BREED_SPECS[0])
    }

    pub fn select_breed(&mut self, index: usize) {
        let clamped = index.min(BREED_SPECS.len() - 1);
        self.stop_petting_pointer();
        self.breed_index = clamped;
        self.sim.set_breed(breed_from_index(clamped));
        self.walking_override = false;
        self.pending_bowl_target = None;
        self.eat_drink_timer = 0.0;
        self.purr_timer = 0.0;
        self.manual_pose_timer = 1.6;
        self.telegraph_timer = 0.0;
        self.move_speed = 0.0;
        self.yaw_velocity = 0.0;
        self.fur_spring_vel = Vec3::ZERO;
        self.visual.fur_inertia_world = Vec3::ZERO;
        self.visual.spine_curve_yaw = 0.0;
        self.visual.spine_bank_roll = 0.0;
        let reset_pos = Vec3::new(0.0, self.ground_y(0.0, 0.04), 0.04);
        self.cat_pos = reset_pos;
        self.target_pos = reset_pos;
        self.cat_yaw = 0.25;
        self.skeleton.reset("Idle_Stand");
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn stop_petting_pointer(&mut self) {
        if self.petting_active {
            self.sim.set_pet_zone(PetZone::None, 0.0, 1.0, false);
            self.sim.set_pointer(0.0, 0.0, 0.0, false, PetZone::None);
            self.petting_active = false;
            self.active_pet_zone = DesktopPetZone::None;
        }
        self.purr_timer = 0.0;
    }

    #[must_use]
    pub fn is_petting_active(&self) -> bool {
        self.petting_active
    }

    #[must_use]
    pub fn active_pet_zone(&self) -> DesktopPetZone {
        self.active_pet_zone
    }

    pub fn serve_food(&mut self) {
        self.serve_food_kind(FoodKind::Wet);
    }

    pub fn serve_food_kind(&mut self, kind: FoodKind) {
        self.stop_petting_pointer();
        self.manual_pose_timer = 0.0;
        self.eat_drink_timer = 0.0;
        self.telegraph_timer = 0.0;
        self.sim.serve_food(kind);
        self.food_fill = 1.0;
        let standoff = bowl_standoff_pos(FOOD_BOWL_WORLD_POS);
        self.target_pos = standoff;
        self.pending_bowl_target = Some(FOOD_BOWL_WORLD_POS);
        self.pending_food_clip = "Eat_Drink";
        self.walking_override = true;
        self.skeleton.transition_to("Walk", 0.22);
    }

    pub fn refresh_water(&mut self) {
        self.stop_petting_pointer();
        self.manual_pose_timer = 0.0;
        self.eat_drink_timer = 0.0;
        self.telegraph_timer = 0.0;
        self.sim.refresh_water();
        self.water_fill = 1.0;
        let water_pos = self.water_bowl_world_pos();
        self.target_pos = bowl_standoff_pos(water_pos);
        self.pending_bowl_target = Some(water_pos);
        self.pending_food_clip = "Eat_Drink";
        self.walking_override = true;
        self.skeleton.transition_to("Walk", 0.22);
    }

    #[must_use]
    pub fn water_bowl_world_pos(&self) -> Vec3 {
        if self.sim.snapshot().room.water_separated {
            WATER_BOWL_SEPARATED_POS
        } else {
            WATER_BOWL_BESIDE_FOOD_POS
        }
    }

    pub fn toggle_water_placement(&mut self) {
        self.sim.toggle_water_placement();
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn toggle_bowl_style(&mut self) {
        self.sim.toggle_bowl_style();
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn tidy_tray(&mut self) {
        self.sim.tidy_tray();
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn send_slow_blink(&mut self) {
        self.sim.slow_blink();
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn brush_coat(&mut self) {
        self.sim.brush_stroke();
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn trigger_action(&mut self, code: u32) -> bool {
        let accepted = self.sim.trigger_action(code);
        if accepted {
            self.sync_visual_from_snapshot(1.0 / 60.0);
        }
        accepted
    }

    pub fn toggle_toy(&mut self) {
        let active = !self.sim.snapshot().room.toy_active;
        let (nx, ny) = world_to_room_norm(Vec3::new(0.28, 0.0, 0.36));
        self.sim
            .set_toy(active, nx, ny, if active { 0.45 } else { 0.0 });
        self.sync_visual_from_snapshot(1.0 / 60.0);
    }

    pub fn pet_cat(&mut self) {
        self.pet_zone_click(DesktopPetZone::Cheek);
    }

    pub fn pet_zone_click(&mut self, zone: DesktopPetZone) {
        if zone == DesktopPetZone::None {
            return;
        }
        self.manual_pose_timer = 0.0;
        self.eat_drink_timer = 0.0;
        self.pending_bowl_target = None;
        self.target_pos = self.cat_pos;
        let (nx, ny) = world_to_room_norm(self.cat_pos);
        if !zone.is_aversive() {
            self.sim.brush_stroke();
            self.sim.slow_blink();
        }
        self.sim
            .set_pointer(nx, ny, 0.28, true, zone.to_core_zone());
        self.sim.set_pet_zone(zone.to_core_zone(), 0.28, 1.0, true);
        self.petting_active = true;
        self.active_pet_zone = zone;
        self.purr_timer = 3.2;
        self.walking_override = false;
        self.skeleton.set_speed_scale(1.0);
        self.skeleton.transition_to("Happy_Purr", 0.20);
    }

    pub fn pet_zone_drag(&mut self, input: DragPetInput) {
        let hit_zone = if input.zone == DesktopPetZone::None {
            self.pick_pet_zone(input.ndc_x, input.ndc_y, input.aspect)
        } else {
            input.zone
        };
        if hit_zone == DesktopPetZone::None {
            return;
        }
        let world_pt = self
            .raycast_floor(input.ndc_x, input.ndc_y, input.aspect)
            .unwrap_or(self.cat_pos);
        let (nx, ny) = world_to_room_norm(world_pt);
        let local_ptr = self
            .cat_model_matrix()
            .inverse()
            .transform_point3(world_pt + Vec3::new(0.0, 0.24, 0.0));
        self.cursor_gaze_world = Some(world_pt + Vec3::new(0.0, 0.22, 0.0));
        self.cursor_idle_secs = 0.0;
        self.manual_pose_timer = 0.0;
        self.eat_drink_timer = 0.0;
        self.pending_bowl_target = None;
        self.target_pos = self.cat_pos;
        self.walking_override = false;
        self.active_pet_zone = hit_zone;
        self.petting_active = true;
        self.purr_timer = 1.6;
        let clamped_spd = input.speed.clamp(0.08, 2.5);
        self.sim
            .set_pointer(nx, ny, clamped_spd, true, hit_zone.to_core_zone());
        self.sim.set_pet_zone(
            hit_zone.to_core_zone(),
            clamped_spd,
            input.dir_dot.clamp(-1.0, 1.0),
            true,
        );
        self.sim
            .set_pointer_3d(local_ptr.x, local_ptr.y, local_ptr.z, true);
        if !hit_zone.is_aversive() && self.visual.overstim_stage < 4 {
            self.skeleton.set_speed_scale(1.0);
            self.skeleton.transition_to("Happy_Purr", 0.20);
        }
    }

    pub fn update_cursor_hover(&mut self, ndc_x: f32, ndc_y: f32, aspect: f32, speed: f32) {
        if let Some(floor_pt) = self.raycast_floor(ndc_x, ndc_y, aspect) {
            let gaze_pt = floor_pt + Vec3::new(0.0, 0.18, 0.0);
            self.cursor_gaze_world = Some(gaze_pt);
            self.cursor_idle_secs = 0.0;
            let (nx, ny) = world_to_room_norm(floor_pt);
            let local_ptr = self.cat_model_matrix().inverse().transform_point3(gaze_pt);
            self.sim
                .set_pointer_3d(local_ptr.x, local_ptr.y, local_ptr.z, true);
            if !self.petting_active {
                self.sim
                    .set_pointer(nx, ny, speed.clamp(0.0, 2.0), false, PetZone::None);
            }
            if self.sim.snapshot().room.toy_active {
                self.sim.set_toy(true, nx, ny, speed.clamp(0.05, 2.5));
            }
        }
    }

    pub fn clear_cursor_hover(&mut self) {
        self.cursor_gaze_world = None;
        self.sim.set_pointer_3d(0.0, 0.0, 0.0, false);
    }

    pub fn call_cat_to(&mut self, world_pos: Vec3) {
        let clamped_x = world_pos.x.clamp(ROOM_WALK_MIN_X, ROOM_WALK_MAX_X);
        let clamped_z = world_pos.z.clamp(ROOM_WALK_MIN_Z, ROOM_WALK_MAX_Z);
        let dest = Vec3::new(clamped_x, self.ground_y(clamped_x, clamped_z), clamped_z);
        if dest.distance(self.cat_pos) < 0.06 {
            return;
        }
        self.stop_petting_pointer();
        let (nx, ny) = world_to_room_norm(dest);
        self.sim.call_to(nx, ny);
        if self.sim.snapshot().cat.sulk_timer_s > 0.0 {
            self.sync_visual_from_snapshot(1.0 / 60.0);
            return;
        }
        self.manual_pose_timer = 0.0;
        self.eat_drink_timer = 0.0;
        self.pending_bowl_target = None;
        self.target_pos = dest;
        self.cursor_gaze_world = Some(dest + Vec3::new(0.0, 0.12, 0.0));
        self.cursor_idle_secs = 0.0;
        self.telegraph_timer = self.sim.snapshot().cat.telegraph_s.clamp(0.28, 0.65);
        self.walking_override = true;
    }

    pub fn toggle_sit_or_nap(&mut self) {
        self.stop_petting_pointer();
        self.walking_override = false;
        self.pending_bowl_target = None;
        self.eat_drink_timer = 0.0;
        self.target_pos = self.cat_pos;
        self.manual_pose_timer = 18.0;
        self.skeleton.set_speed_scale(1.0);
        let next = match self.skeleton.active_clip() {
            "Sit_Loaf" | "Loaf_Rest" => "Flop_Melt",
            "Flop_Melt" | "Sleep_Curl" => "Idle_Breathe",
            _ => "Sit_Loaf",
        };
        self.skeleton.transition_to(next, 0.30);
    }

    pub fn cycle_time_of_day(&mut self) {
        self.time_of_day = self.time_of_day.next();
        self.sim.set_clock_hour(self.time_of_day.clock_hour());
        self.lamp_on = self.sim.snapshot().time.lamp_on;
    }

    pub fn set_time_of_day(&mut self, tod: TimeOfDay) {
        self.time_of_day = tod;
        self.sim.set_clock_hour(tod.clock_hour());
        self.lamp_on = self.sim.snapshot().time.lamp_on;
    }

    pub fn toggle_lamp(&mut self) {
        self.sim.toggle_lamp();
        self.lamp_on = self.sim.snapshot().time.lamp_on;
    }

    #[must_use]
    pub fn ground_y(&self, x: f32, z: f32) -> f32 {
        match self.scene_mode {
            SceneMode::LivingRoom => sample_ground_y(x, z),
            SceneMode::PhotoStudio => 0.0,
        }
    }

    pub fn toggle_scene_mode(&mut self) {
        self.scene_mode = self.scene_mode.toggle();
        self.cat_pos.y = self.ground_y(self.cat_pos.x, self.cat_pos.z);
    }

    pub fn cycle_camera_preset(&mut self) {
        let next = match self.cam_preset {
            CameraPreset::HeroThreeQuarter => CameraPreset::FaceCloseUp,
            CameraPreset::FaceCloseUp => CameraPreset::SideProfile,
            CameraPreset::SideProfile => CameraPreset::FullRoom,
            CameraPreset::FullRoom => CameraPreset::HeroThreeQuarter,
        };
        self.apply_camera_preset(next);
    }

    pub fn apply_camera_preset(&mut self, preset: CameraPreset) {
        self.cam_preset = preset;
        match preset {
            CameraPreset::HeroThreeQuarter => {
                self.cam_yaw = self.cat_yaw + 0.56;
                self.cam_pitch = 0.21;
                self.cam_distance = 1.06;
                self.cam_target = self.cat_pos + Vec3::new(0.0, 0.225, 0.0);
            }
            CameraPreset::FaceCloseUp => {
                self.cam_yaw = self.cat_yaw;
                self.cam_pitch = 0.015;
                self.cam_distance = 0.44;
                let fwd = Vec3::new(self.cat_yaw.sin(), 0.0, self.cat_yaw.cos());
                self.cam_target = self.cat_pos + fwd * 0.21 + Vec3::new(0.0, 0.352, 0.0);
            }
            CameraPreset::SideProfile => {
                self.cam_yaw = self.cat_yaw + std::f32::consts::FRAC_PI_2;
                self.cam_pitch = 0.025;
                self.cam_distance = 1.32;
                self.cam_target = self.cat_pos + Vec3::new(0.0, 0.22, 0.0);
            }
            CameraPreset::FullRoom => {
                self.cam_yaw = 0.36;
                self.cam_pitch = 0.36;
                self.cam_distance = 2.05;
                self.cam_target = Vec3::new(0.0, 0.34, -0.20);
            }
        }
    }

    pub fn orbit_camera(&mut self, delta_yaw: f32, delta_pitch: f32) {
        self.cam_yaw += delta_yaw;
        self.cam_pitch = (self.cam_pitch + delta_pitch).clamp(0.01, 1.15);
    }

    pub fn zoom_camera(&mut self, delta: f32) {
        self.cam_distance = (self.cam_distance - delta).clamp(0.32, 2.85);
    }

    #[must_use]
    pub fn fit_distance_for_aspect(&self, aspect: f32) -> f32 {
        if self.cam_preset == CameraPreset::FullRoom {
            return self.cam_distance;
        }
        let safe_aspect = aspect.max(0.35);
        let narrow_scale = (1.25 / safe_aspect).max(1.0);
        (self.cam_distance * narrow_scale).min(2.85)
    }

    #[must_use]
    pub fn camera_position(&self) -> Vec3 {
        self.camera_position_for_aspect(16.0 / 9.0)
    }

    #[must_use]
    pub fn camera_position_for_aspect(&self, aspect: f32) -> Vec3 {
        let cp = self.cam_pitch.cos();
        let dist = self.fit_distance_for_aspect(aspect);
        let raw_offset = Vec3::new(
            self.cam_yaw.sin() * cp,
            self.cam_pitch.sin(),
            self.cam_yaw.cos() * cp,
        ) * dist;
        if self.scene_mode == SceneMode::PhotoStudio {
            self.cam_target + raw_offset
        } else {
            clamp_camera_inside_room(self.cam_target, raw_offset)
        }
    }

    #[must_use]
    pub fn view_proj(&self, aspect: f32) -> Mat4 {
        let eye = self.camera_position_for_aspect(aspect);
        let view = Mat4::look_at_rh(eye, self.cam_target, Vec3::Y);
        let proj = Mat4::perspective_rh(34.0_f32.to_radians(), aspect.max(0.1), 0.04, 18.0);
        proj * view
    }

    #[must_use]
    pub fn cat_model_matrix(&self) -> Mat4 {
        Mat4::from_translation(self.cat_pos) * Mat4::from_rotation_y(self.cat_yaw)
    }

    #[must_use]
    pub fn lighting(&self) -> LightingParams {
        if self.scene_mode == SceneMode::PhotoStudio {
            return LightingParams {
                sun_dir: Vec3::new(1.55, 2.35, 1.45).normalize(),
                sun_color: Vec3::new(2.08, 2.04, 2.00),
                sky_color: Vec3::new(0.76, 0.78, 0.82),
                ground_color: Vec3::new(0.62, 0.60, 0.58),
                rim_dir: Vec3::new(-1.85, 1.35, -1.35).normalize(),
                rim_color: Vec3::new(0.76, 0.79, 0.84),
                lamp_pos: Vec3::new(2.32, 1.26, -2.18),
                lamp_intensity: 0.0,
                exposure: 0.96,
                sunbeam_strength: 0.0,
                clear_color: linear_clear_rgba([0.706, 0.690, 0.671]),
            };
        }
        let lamp_i = if self.lamp_on {
            match self.time_of_day {
                TimeOfDay::CozyNight => 2.10,
                TimeOfDay::GoldenSunset => 0.72,
                TimeOfDay::Morning => 0.10,
            }
        } else {
            0.0
        };
        let sunbeam = self.visual.sunbeam_warmth;
        match self.time_of_day {
            TimeOfDay::Morning => LightingParams {
                sun_dir: Vec3::new(2.15, 2.05, 1.15).normalize(),
                sun_color: Vec3::new(2.26, 2.16, 2.00),
                sky_color: Vec3::new(0.80, 0.88, 0.98),
                ground_color: Vec3::new(0.84, 0.78, 0.70),
                rim_dir: Vec3::new(-1.85, 1.35, -1.35).normalize(),
                rim_color: Vec3::new(0.80, 0.88, 1.00),
                lamp_pos: Vec3::new(2.32, 1.26, -2.18),
                lamp_intensity: lamp_i,
                exposure: 0.98,
                sunbeam_strength: sunbeam.max(0.60),
                clear_color: linear_clear_rgba([0.74, 0.70, 0.66]),
            },
            TimeOfDay::GoldenSunset => LightingParams {
                sun_dir: Vec3::new(2.85, 1.10, 0.85).normalize(),
                sun_color: Vec3::new(2.78, 1.72, 0.98),
                sky_color: Vec3::new(0.54, 0.60, 0.76),
                ground_color: Vec3::new(0.68, 0.50, 0.36),
                rim_dir: Vec3::new(-2.10, 1.15, -1.45).normalize(),
                rim_color: Vec3::new(1.18, 0.90, 0.60),
                lamp_pos: Vec3::new(2.32, 1.26, -2.18),
                lamp_intensity: lamp_i,
                exposure: 0.95,
                sunbeam_strength: sunbeam.max(0.85),
                clear_color: linear_clear_rgba([0.52, 0.42, 0.34]),
            },
            TimeOfDay::CozyNight => LightingParams {
                sun_dir: Vec3::new(1.55, 1.65, 1.25).normalize(),
                sun_color: Vec3::new(1.55, 1.18, 0.76),
                sky_color: Vec3::new(0.20, 0.26, 0.40),
                ground_color: Vec3::new(0.32, 0.25, 0.20),
                rim_dir: Vec3::new(-1.75, 1.50, -1.30).normalize(),
                rim_color: Vec3::new(0.58, 0.74, 0.98),
                lamp_pos: Vec3::new(2.32, 1.26, -2.18),
                lamp_intensity: lamp_i,
                exposure: 0.94,
                sunbeam_strength: 0.0,
                clear_color: linear_clear_rgba([0.13, 0.15, 0.21]),
            },
        }
    }

    #[must_use]
    pub fn pose_overlay(&self) -> PoseOverlay {
        let v = &self.visual;
        let breath_amp = match v.sleep_stage {
            SleepStage::LightNrem | SleepStage::DeepRem => 1.38,
            SleepStage::Drowsy => 1.15,
            SleepStage::Awake => 1.0 - v.body_tension * 0.25,
        };
        PoseOverlay {
            spine_curve_yaw: v.spine_curve_yaw,
            spine_bank_roll: v.spine_bank_roll,
            spine_arch_pitch: v.spine_arch_pitch,
            eye_yaw: v.eye_yaw,
            eye_pitch: -v.eye_pitch,
            head_yaw: v.head_yaw,
            head_pitch: -v.head_pitch,
            head_roll: v.head_roll,
            ear_left_yaw: v.ear_left_yaw,
            ear_left_pitch: v.ear_left_pitch,
            ear_right_yaw: v.ear_right_yaw,
            ear_right_pitch: v.ear_right_pitch,
            ear_flatten: v.ear_flatten,
            eyelid_up_l: v.eyelid_up_l,
            eyelid_up_r: v.eyelid_up_r,
            eyelid_lo_l: v.eyelid_lo_l,
            eyelid_lo_r: v.eyelid_lo_r,
            tail_elevation: v.tail_elevation,
            tail_sway: v.tail_sway,
            tail_curl: v.tail_hook.max(v.tail_curl),
            tail_tip_flick: v.tail_tip_flick,
            tail_tuck: v.tail_tuck,
            breath_phase: v.breathing_phase,
            breath_expand: v.breath_expand,
            breath_amp,
            jaw_open: v.jaw_open,
            skin_ripple: v.skin_ripple.max(v.back_skin_ripple),
            rem_twitch: v.rem_twitch,
            ear_scale: v.ear_scale,
            floor_y: self.ground_y(self.cat_pos.x, self.cat_pos.z),
            cat_root_y: self.cat_pos.y,
        }
    }

    pub fn tick(&mut self, dt_secs: f32) {
        let dt = dt_secs.clamp(0.001, 0.05);
        self.elapsed_secs += dt;
        self.cursor_idle_secs = (self.cursor_idle_secs + dt).min(60.0);
        self.sim_utc_ms = self
            .sim_utc_ms
            .saturating_add(crate::num::dt_secs_to_ms(dt).max(1));
        self.sim.tick(dt, self.sim_utc_ms);

        let step_ctx = {
            let snap = self.sim.snapshot();
            self.lamp_on = snap.time.lamp_on;
            self.food_fill = snap.room.food_fill.clamp(0.0, 1.0);
            self.water_fill = snap.room.water_fill.clamp(0.0, 1.0);
            LocomotionSnap {
                anchor: snap.cat.anchor,
                posture: snap.cat.posture,
                action: snap.cat.action,
                intention: snap.cat.intention,
                overstim_stage: snap.cat.overstim_stage,
                telegraph_s: snap.cat.telegraph_s,
                target_x: snap.cat.target_x,
                target_y: snap.cat.target_y,
                time: snap.time,
                room: snap.room,
            }
        };

        if step_ctx.overstim_stage >= 5 && self.petting_active {
            self.stop_petting_pointer();
        }
        if self.purr_timer > 0.0 {
            self.purr_timer = (self.purr_timer - dt).max(0.0);
            if self.purr_timer <= 0.0 {
                self.stop_petting_pointer();
            }
        }
        if self.eat_drink_timer > 0.0 {
            self.eat_drink_timer = (self.eat_drink_timer - dt).max(0.0);
        }
        if self.manual_pose_timer > 0.0 {
            self.manual_pose_timer = (self.manual_pose_timer - dt).max(0.0);
        }
        if self.telegraph_timer > 0.0 {
            self.telegraph_timer = (self.telegraph_timer - dt).max(0.0);
        }

        if !self.walking_override {
            self.pending_bowl_target = None;
        }
        if !self.walking_override
            && self.eat_drink_timer <= 0.0
            && self.purr_timer <= 0.0
            && self.manual_pose_timer <= 0.0
        {
            let desired = resolve_autonomous_target(&step_ctx);
            if desired.distance(self.target_pos) > 0.08 {
                self.target_pos = desired;
            }
        }

        let prev_pos = self.cat_pos;
        let prev_yaw = self.cat_yaw;
        let desired_clip = self.update_locomotion(dt, &step_ctx);
        if let Some((clip_name, fade_secs, loop_mode, speed_scale)) = desired_clip {
            self.skeleton.set_speed_scale(speed_scale);
            self.skeleton
                .transition_to_ex(clip_name, fade_secs, loop_mode);
        }

        let vel_world = (self.cat_pos - prev_pos) / dt;
        self.yaw_velocity = wrap_angle(self.cat_yaw - prev_yaw) / dt;
        self.step_fur_inertia_spring(vel_world, dt);
        self.sync_visual_from_snapshot(dt);
        self.skeleton.advance(dt);
        self.update_camera_follow(dt);
    }

    fn update_locomotion(
        &mut self,
        dt: f32,
        ctx: &LocomotionSnap,
    ) -> Option<(&'static str, f32, LoopMode, f32)> {
        let base_walk_spd = self.current_breed().walk_speed;
        let breed_walk_spd = base_walk_spd.max(0.11);
        let delta = Vec3::new(
            self.target_pos.x - self.cat_pos.x,
            0.0,
            self.target_pos.z - self.cat_pos.z,
        );
        let dist = delta.length();

        if dist > 0.045 {
            let core_telegraph = !self.walking_override
                && (ctx.telegraph_s > 0.0 || ctx.action == ActionClip::OrientLook);
            if self.telegraph_timer > 0.0 || core_telegraph {
                let desired_yaw = delta.x.atan2(delta.z);
                let ang_err = wrap_angle(desired_yaw - self.cat_yaw);
                self.visual.spine_curve_yaw = (ang_err * 0.35).clamp(-0.45, 0.45);
                return Some(("Idle_Stand", 0.25, LoopMode::Loop, 1.0));
            }
            let desired_yaw = delta.x.atan2(delta.z);
            let ang_err = wrap_angle(desired_yaw - self.cat_yaw);
            let max_turn_rate = 3.8_f32;
            let turn_step = ang_err.signum() * ang_err.abs().min(max_turn_rate * dt);
            self.cat_yaw = wrap_angle(self.cat_yaw + turn_step);

            let sharp_turn = ang_err.abs() > 1.35;
            let align = ang_err.cos().max(0.55);
            let arrive_factor = (dist / 0.20).clamp(0.40, 1.0);
            let zoom_boost = if ctx.intention == IntentionKind::Zoomies {
                1.48
            } else {
                1.0
            };
            let desired_speed = breed_walk_spd * 1.12 * zoom_boost * align * arrive_factor;
            self.move_speed += (desired_speed - self.move_speed) * (dt * 11.0).min(1.0);

            let step = (self.move_speed * dt).min(dist);
            self.cat_pos.x = (self.cat_pos.x + self.cat_yaw.sin() * step)
                .clamp(ROOM_WALK_MIN_X, ROOM_WALK_MAX_X);
            self.cat_pos.z = (self.cat_pos.z + self.cat_yaw.cos() * step)
                .clamp(ROOM_WALK_MIN_Z, ROOM_WALK_MAX_Z);
            self.cat_pos.y = self.ground_y(self.cat_pos.x, self.cat_pos.z);

            let target_curve = (ang_err * 0.55).clamp(-0.65, 0.65);
            self.visual.spine_curve_yaw +=
                (target_curve - self.visual.spine_curve_yaw) * (dt * 8.0).min(1.0);
            let target_bank =
                (-ang_err.clamp(-1.0, 1.0) * 0.14 * (self.move_speed / breed_walk_spd))
                    .clamp(-0.18, 0.18);
            self.visual.spine_bank_roll +=
                (target_bank - self.visual.spine_bank_roll) * (dt * 8.0).min(1.0);

            let speed_scale = (self.move_speed / base_walk_spd).clamp(0.34, 1.95);
            if sharp_turn && self.move_speed < breed_walk_spd * 0.45 {
                let turn_clip = if ang_err >= 0.0 {
                    "Turn_Left_90"
                } else {
                    "Turn_Right_90"
                };
                return Some((turn_clip, 0.18, LoopMode::Loop, speed_scale.max(0.55)));
            }
            let clip_name = if self.walking_override && self.pending_bowl_target.is_some() {
                "Walk"
            } else if ctx.intention == IntentionKind::Zoomies {
                "Trot_Play"
            } else {
                self.current_breed().walk_clip
            };
            return Some((clip_name, 0.22, LoopMode::Loop, speed_scale));
        }

        self.move_speed += (0.0 - self.move_speed) * (dt * 10.0).min(1.0);
        self.cat_pos.y = self.ground_y(self.cat_pos.x, self.cat_pos.z);
        self.visual.spine_curve_yaw *= (1.0 - dt * 6.0).max(0.0);
        self.visual.spine_bank_roll *= (1.0 - dt * 6.0).max(0.0);
        self.step_settled_state(dt, ctx)
    }

    fn step_settled_state(
        &mut self,
        dt: f32,
        ctx: &LocomotionSnap,
    ) -> Option<(&'static str, f32, LoopMode, f32)> {
        if let Some(bowl_pos) = self.pending_bowl_target {
            let b_delta = Vec3::new(
                bowl_pos.x - self.cat_pos.x,
                0.0,
                bowl_pos.z - self.cat_pos.z,
            );
            let bowl_yaw = b_delta.x.atan2(b_delta.z);
            let b_err = wrap_angle(bowl_yaw - self.cat_yaw);
            if b_err.abs() > 0.08 {
                let step = b_err.signum() * b_err.abs().min(3.4 * dt);
                self.cat_yaw = wrap_angle(self.cat_yaw + step);
                self.visual.spine_curve_yaw = (b_err * 0.45).clamp(-0.5, 0.5);
                let turn_clip = if b_err >= 0.0 {
                    "Turn_Left_90"
                } else {
                    "Turn_Right_90"
                };
                return Some((turn_clip, 0.18, LoopMode::Loop, 0.85));
            }
            self.pending_bowl_target = None;
            self.walking_override = false;
            self.eat_drink_timer = 6.0;
            return Some((self.pending_food_clip, 0.30, LoopMode::Loop, 1.0));
        }

        if self.eat_drink_timer > 0.0 {
            return Some((self.pending_food_clip, 0.28, LoopMode::Loop, 1.0));
        }
        if self.purr_timer > 0.0 {
            return Some(("Happy_Purr", 0.20, LoopMode::Loop, 1.0));
        }
        if self.manual_pose_timer > 0.0 {
            return None;
        }
        if self.walking_override {
            self.walking_override = false;
            self.manual_pose_timer = 10.0;
            return Some(("Idle_Stand", 0.28, LoopMode::Loop, 1.0));
        }

        let (clip, mode) = clip_for_posture_and_action(ctx.posture, ctx.action);
        Some((clip, 0.32, mode, 1.0))
    }

    fn step_fur_inertia_spring(&mut self, vel_world: Vec3, dt: f32) {
        let breed = self.current_breed();
        let plush = ((breed.fur_scale - 0.75) / 0.65).clamp(0.0, 1.0);
        let k_spring = 130.0 - 72.0 * plush;
        let c_damp = 20.0 - 9.2 * plush;
        let fwd = Vec3::new(self.cat_yaw.sin(), 0.0, self.cat_yaw.cos());
        let right = Vec3::new(self.cat_yaw.cos(), 0.0, -self.cat_yaw.sin());
        let turn_lag = right * (self.yaw_velocity * 0.16) - fwd * (self.yaw_velocity.abs() * 0.04);
        let target = (-vel_world * 0.22 + turn_lag).clamp_length_max(0.42);
        let disp = self.visual.fur_inertia_world;
        let accel = (target - disp) * k_spring - self.fur_spring_vel * c_damp;
        self.fur_spring_vel = (self.fur_spring_vel + accel * dt).clamp_length_max(4.0);
        self.visual.fur_inertia_world = (disp + self.fur_spring_vel * dt).clamp_length_max(0.45);
    }

    fn sync_visual_from_snapshot(&mut self, dt: f32) {
        let snap = self.sim.snapshot();
        if snap.audio.vocal_seq > self.last_vocal_seq && snap.audio.vocal_event != VocalKind::None {
            self.last_vocal_seq = snap.audio.vocal_seq;
            self.vocal_jaw_timer = match snap.audio.vocal_event {
                VocalKind::YawnSqueak => 0.85,
                VocalKind::MeowDemand => 0.55,
                _ => 0.35,
            };
        }
        self.vocal_jaw_timer = (self.vocal_jaw_timer - dt).max(0.0);
        self.visual.pupil_dilation = snap.cat.pupil_dilation.clamp(0.08, 0.96);

        self.sync_gaze_and_lids(dt);
        self.sync_ears_tail_and_room(dt);
    }

    fn sync_gaze_and_lids(&mut self, dt: f32) {
        let cat = &self.sim.snapshot().cat;
        let eat_scale = if self.eat_drink_timer > 0.0 {
            0.28
        } else {
            1.0
        };
        self.visual.eye_yaw = cat.eye_yaw * eat_scale;
        self.visual.eye_pitch = cat.eye_pitch * eat_scale;
        self.visual.head_yaw = cat.head_yaw * eat_scale;
        self.visual.head_pitch = cat.head_pitch * eat_scale;

        let pet_roll = match self.active_pet_zone {
            DesktopPetZone::Cheek if self.petting_active => 0.16,
            DesktopPetZone::Chin if self.petting_active => -0.08,
            _ => cat.head_roll,
        };
        self.visual.head_roll += (pet_roll - self.visual.head_roll) * (dt * 12.0).min(1.0);

        let calm_scale = if cat.overstim_stage >= 2
            || cat.action == ActionClip::CuriosityFreeze
            || cat.posture == PostureState::CrouchStalk
        {
            1.0
        } else {
            0.96
        };
        let left_lid_open = (cat.eyelid_up_l.clamp(0.0, 1.0) * calm_scale).clamp(0.0, 1.0);
        let right_lid_open = (cat.eyelid_up_r.clamp(0.0, 1.0) * calm_scale).clamp(0.0, 1.0);
        self.visual.eyelid_open = (cat.eyelid_open.clamp(0.0, 1.0) * calm_scale).clamp(0.0, 1.0);
        self.visual.eyelid_up_l = (-0.02 - 1.12 * (1.0 - left_lid_open)).clamp(-1.22, 0.06);
        self.visual.eyelid_up_r = (-0.02 - 1.12 * (1.0 - right_lid_open)).clamp(-1.22, 0.06);
        self.visual.eyelid_lo_l = (cat.eyelid_lo_l * 1.15).clamp(0.03, 0.46);
        self.visual.eyelid_lo_r = (cat.eyelid_lo_r * 1.15).clamp(0.03, 0.46);
        self.visual.blink_mode = cat.blink_mode;
    }

    fn sync_ears_tail_and_room(&mut self, dt: f32) {
        let snap = self.sim.snapshot();
        let cat = &snap.cat;
        let time = &snap.time;
        let room = &snap.room;

        self.visual.ear_left_yaw = (cat.ear_l_yaw - 0.14) * 0.65;
        self.visual.ear_right_yaw = -(cat.ear_r_yaw - 0.14) * 0.65;
        self.visual.ear_left_pitch = cat.ear_l_pitch * 0.45;
        self.visual.ear_right_pitch = cat.ear_r_pitch * 0.45;
        let aversive_flat = if self.petting_active && self.active_pet_zone.is_aversive() {
            0.45
        } else {
            0.0
        };
        self.visual.ear_flatten = cat.ear_flatten.max(aversive_flat).clamp(0.0, 1.0);

        self.visual.tail_elevation = cat.tail_elevation;
        self.visual.tail_hook = cat.tail_hook;
        self.visual.tail_sway = cat.tail_sway;
        self.visual.tail_tip_flick = cat.tail_tip_flick;
        self.visual.tail_curl = cat.tail_curl;
        self.visual.tail_tuck = cat.tail_tuck;
        self.visual.tail_puff = cat.tail_puff;

        self.visual.breathing_phase = cat.breathing_phase;
        self.visual.breathing_bpm = cat.breathing_bpm;
        self.visual.breath_expand = cat.breath_expand;
        let chew_jaw = if self.eat_drink_timer > 0.0 {
            ((self.elapsed_secs * 9.5).sin() * 0.5 + 0.5) * 0.36
        } else {
            0.0
        };
        self.visual.jaw_open = cat
            .jaw_open
            .max(chew_jaw)
            .max((self.vocal_jaw_timer * 2.2).clamp(0.0, 0.85));

        let arch_target = match (cat.posture, self.active_pet_zone, self.petting_active) {
            (_, DesktopPetZone::TailBase, true) => 0.24,
            (PostureState::CrouchStalk, _, _) => -0.22,
            (PostureState::StretchBow, _, _) => -0.32,
            _ if cat.overstim_stage >= 3 => 0.18,
            _ => 0.0,
        };
        self.visual.spine_arch_pitch +=
            (arch_target - self.visual.spine_arch_pitch) * (dt * 6.0).min(1.0);

        self.visual.gaze_x = cat.gaze_x;
        self.visual.gaze_y = cat.gaze_y;
        self.visual.rem_twitch = cat.rem_twitch;
        self.visual.back_skin_ripple = cat.back_skin_ripple;
        self.visual.skin_ripple = cat.skin_ripple;
        self.visual.whisker_spread = cat.whisker_spread;
        self.visual.coat_gloss = cat.coat_gloss;
        self.visual.body_tension = cat.body_tension;
        self.visual.overstim_stage = cat.overstim_stage;
        self.visual.ear_scale = snap.breed.ear_scale;
        self.visual.posture = cat.posture;
        self.visual.sleep_stage = cat.sleep_stage;
        self.visual.action = cat.action;
        self.visual.intention = cat.intention;
        self.visual.target_x = cat.target_x;
        self.visual.target_y = cat.target_y;
        self.visual.look_target_x = cat.look_target_x;
        self.visual.look_target_y = cat.look_target_y;
        self.visual.telegraph_s = cat.telegraph_s;
        self.visual.move_speed = cat.move_speed;
        self.visual.action_phase = cat.action_phase;
        self.visual.sulk_timer_s = cat.sulk_timer_s;
        self.visual.welcome_home_active = cat.welcome_home_active;

        let target_wetness = if matches!(cat.action, ActionClip::LapWater | ActionClip::GroomFace)
            || self.eat_drink_timer > 0.0
        {
            0.94
        } else if cat.sleep_stage != SleepStage::Awake {
            0.46
        } else {
            0.74
        };
        self.visual.nose_wetness +=
            (target_wetness - self.visual.nose_wetness) * (dt * 1.5).min(1.0);

        let beam_c = room_norm_to_world(time.sunbeam_x, time.sunbeam_y);
        self.visual.sunbeam_world_rect = [
            beam_c.x,
            beam_c.z,
            (time.sunbeam_w * 2.2).clamp(0.32, 0.85),
            (time.sunbeam_h * 2.4).clamp(0.26, 0.72),
        ];
        self.visual.sunbeam_warmth = time.sunbeam_warmth;
        self.visual.ambient_lux = time.ambient_lux;
        self.visual.target_fps = time.target_fps.max(15);
        self.visual.days_together = time.days_together;

        self.visual.room = *room;
        self.visual.toy_world_pos = if room.toy_active {
            room_norm_to_world(room.toy_x, room.toy_y)
        } else {
            Vec3::new(0.0, -2.0, 0.0)
        };
        snap.recap
            .status_line
            .clone_into(&mut self.visual.status_line);
        snap.recap
            .warning_cue
            .clone_into(&mut self.visual.warning_cue);
    }

    fn update_camera_follow(&mut self, dt: f32) {
        let rate = (dt * 4.5).min(1.0);
        match self.cam_preset {
            CameraPreset::HeroThreeQuarter => {
                let goal = self.cat_pos + Vec3::new(0.0, 0.23, 0.0);
                self.cam_target = self.cam_target.lerp(goal, rate);
            }
            CameraPreset::FaceCloseUp => {
                let fwd = Vec3::new(self.cat_yaw.sin(), 0.0, self.cat_yaw.cos());
                let goal = self.cat_pos + fwd * 0.20 + Vec3::new(0.0, 0.345, 0.0);
                self.cam_target = self.cam_target.lerp(goal, rate);
            }
            CameraPreset::SideProfile => {
                let goal = self.cat_pos + Vec3::new(0.0, 0.22, -0.02);
                self.cam_target = self.cam_target.lerp(goal, rate);
            }
            CameraPreset::FullRoom => {}
        }
    }

    #[must_use]
    pub fn raycast_floor(&self, ndc_x: f32, ndc_y: f32, aspect: f32) -> Option<Vec3> {
        let (near, ray_dir) = self.camera_ray(ndc_x, ndc_y, aspect);
        if ray_dir.y >= -1e-4 {
            return None;
        }
        let plane_y = if self.scene_mode == SceneMode::PhotoStudio {
            0.0
        } else {
            0.008
        };
        let t = (plane_y - near.y) / ray_dir.y;
        if t <= 0.0 || t > 14.0 {
            return None;
        }
        let hit = near + ray_dir * t;
        let cx = hit.x.clamp(ROOM_WALK_MIN_X, ROOM_WALK_MAX_X);
        let cz = hit.z.clamp(ROOM_WALK_MIN_Z, ROOM_WALK_MAX_Z);
        Some(Vec3::new(cx, self.ground_y(cx, cz), cz))
    }

    #[must_use]
    pub fn pick_pet_zone(&self, ndc_x: f32, ndc_y: f32, aspect: f32) -> DesktopPetZone {
        let (near, ray_dir) = self.camera_ray(ndc_x, ndc_y, aspect);
        let inv_model = self.cat_model_matrix().inverse();
        let local_orig = inv_model.transform_point3(near);
        let local_dir = inv_model.transform_vector3(ray_dir).normalize_or_zero();

        let zones: [(DesktopPetZone, Vec3, f32); 12] = [
            (DesktopPetZone::Ears, Vec3::new(-0.055, 0.38, 0.15), 0.055),
            (DesktopPetZone::Ears, Vec3::new(0.055, 0.38, 0.15), 0.055),
            (DesktopPetZone::Forehead, Vec3::new(0.0, 0.34, 0.20), 0.068),
            (DesktopPetZone::Chin, Vec3::new(0.0, 0.23, 0.22), 0.058),
            (DesktopPetZone::Cheek, Vec3::new(-0.065, 0.28, 0.19), 0.062),
            (DesktopPetZone::Cheek, Vec3::new(0.065, 0.28, 0.19), 0.062),
            (DesktopPetZone::NeckChest, Vec3::new(0.0, 0.22, 0.11), 0.095),
            (DesktopPetZone::Back, Vec3::new(0.0, 0.26, -0.02), 0.115),
            (DesktopPetZone::Belly, Vec3::new(0.0, 0.14, -0.01), 0.105),
            (DesktopPetZone::TailBase, Vec3::new(0.0, 0.23, -0.17), 0.085),
            (
                DesktopPetZone::TailShaft,
                Vec3::new(0.0, 0.26, -0.29),
                0.095,
            ),
            (DesktopPetZone::Paws, Vec3::new(0.0, 0.05, 0.02), 0.115),
        ];

        let mut best_t = f32::INFINITY;
        let mut best_zone = DesktopPetZone::None;
        for (zone, center, radius) in zones {
            if let Some(t) = ray_sphere_hit(local_orig, local_dir, center, radius)
                && t < best_t
            {
                best_t = t;
                best_zone = zone;
            }
        }
        best_zone
    }

    #[must_use]
    pub fn hit_test_cat(&self, ndc_x: f32, ndc_y: f32, aspect: f32) -> bool {
        self.pick_pet_zone(ndc_x, ndc_y, aspect) != DesktopPetZone::None
    }

    fn camera_ray(&self, ndc_x: f32, ndc_y: f32, aspect: f32) -> (Vec3, Vec3) {
        let inv_vp = self.view_proj(aspect).inverse();
        let near = inv_vp.project_point3(Vec3::new(ndc_x, ndc_y, 0.0));
        let far = inv_vp.project_point3(Vec3::new(ndc_x, ndc_y, 1.0));
        (near, (far - near).normalize_or_zero())
    }

    #[must_use]
    pub fn window_title(&self) -> String {
        let snap = self.sim.snapshot();
        let trust_pct =
            u64_to_u32_lo(u64::from(crate::num::unit_f32_to_u8(snap.drives.trust))) * 100 / 255;
        let food_pct = u64_to_u32_lo(u64::from(crate::num::unit_f32_to_u8(
            1.0 - snap.drives.hunger,
        ))) * 100
            / 255;
        let water_pct = u64_to_u32_lo(u64::from(crate::num::unit_f32_to_u8(
            1.0 - snap.drives.thirst,
        ))) * 100
            / 255;
        let cue = if !self.visual.warning_cue.is_empty() {
            self.visual.warning_cue.as_str()
        } else if self.visual.welcome_home_active {
            "Welcome home!"
        } else if self.visual.sulk_timer_s > 0.0 {
            "Needs space"
        } else {
            self.visual.status_line.as_str()
        };
        format!(
            "Sunbeam Cats 3D | {} | {} | {} | {} | Fed {}% | Water {}% | Trust {}% | [1-9] Cat [O] Scene [F/K/E] Food [W] Water [P/Drag] Pet [B] Brush [G] Blink [Y] Toy [S] Pose [T] Time [C] Cam",
            self.current_breed().display_name,
            self.scene_mode.label(),
            self.time_of_day.label(),
            cue,
            food_pct,
            water_pct,
            trust_pct
        )
    }
}

struct LocomotionSnap {
    anchor: RoomAnchorId,
    posture: PostureState,
    action: ActionClip,
    intention: IntentionKind,
    overstim_stage: u8,
    telegraph_s: f32,
    target_x: f32,
    target_y: f32,
    time: TimeSnapshot,
    room: RoomSnapshot,
}

fn resolve_autonomous_target(ctx: &LocomotionSnap) -> Vec3 {
    match ctx.anchor {
        RoomAnchorId::FoodMat
        | RoomAnchorId::WaterStation
        | RoomAnchorId::CardboardBox
        | RoomAnchorId::TidyCorner => anchor_to_world_pos(ctx.anchor, &ctx.time, &ctx.room),
        _ => {
            if ctx.target_x.is_finite()
                && ctx.target_y.is_finite()
                && (ctx.target_x > 0.001 || ctx.target_y > 0.001)
            {
                room_norm_to_world(ctx.target_x, ctx.target_y)
            } else {
                anchor_to_world_pos(ctx.anchor, &ctx.time, &ctx.room)
            }
        }
    }
}

fn ray_sphere_hit(orig: Vec3, dir: Vec3, center: Vec3, radius: f32) -> Option<f32> {
    let oc = orig - center;
    let b = oc.dot(dir);
    let c = oc.dot(oc) - radius * radius;
    let disc = b * b - c;
    if disc < 0.0 {
        return None;
    }
    let sqrt_d = disc.sqrt();
    let t_near = -b - sqrt_d;
    let t_far = -b + sqrt_d;
    if t_near >= 0.0 {
        Some(t_near)
    } else if t_far >= 0.0 {
        Some(t_far)
    } else {
        None
    }
}

fn clamp_camera_inside_room(target: Vec3, offset: Vec3) -> Vec3 {
    let mut t_max = 1.0_f32;
    let axes = [
        (target.x, offset.x, CAM_MIN_X, CAM_MAX_X),
        (target.y, offset.y, CAM_MIN_Y, CAM_MAX_Y),
        (target.z, offset.z, CAM_MIN_Z, CAM_MAX_Z),
    ];
    for (origin, delta, min_b, max_b) in axes {
        if delta > 1e-5 {
            let t = (max_b - origin) / delta;
            if t >= 0.0 {
                t_max = t_max.min(t);
            }
        } else if delta < -1e-5 {
            let t = (min_b - origin) / delta;
            if t >= 0.0 {
                t_max = t_max.min(t);
            }
        }
    }
    let clamped_eye = target + offset * t_max.clamp(0.15, 1.0);
    Vec3::new(
        clamped_eye.x.clamp(CAM_MIN_X, CAM_MAX_X),
        clamped_eye.y.clamp(CAM_MIN_Y, CAM_MAX_Y),
        clamped_eye.z.clamp(CAM_MIN_Z, CAM_MAX_Z),
    )
}

fn linear_clear_rgba(srgb: [f32; 3]) -> [f64; 4] {
    [
        f64::from(srgb_to_linear_f32(srgb[0])),
        f64::from(srgb_to_linear_f32(srgb[1])),
        f64::from(srgb_to_linear_f32(srgb[2])),
        1.0,
    ]
}

fn bowl_standoff_pos(bowl_pos: Vec3) -> Vec3 {
    let dir_to_center = Vec3::new(-bowl_pos.x, 0.0, 0.04 - bowl_pos.z).normalize_or_zero();
    let standoff = bowl_pos + dir_to_center * 0.24;
    Vec3::new(
        standoff.x,
        sample_ground_y(standoff.x, standoff.z),
        standoff.z,
    )
}

#[must_use]
pub fn clip_for_posture_and_action(
    posture: PostureState,
    action: ActionClip,
) -> (&'static str, LoopMode) {
    match action {
        ActionClip::ChewDry | ActionClip::LickWet | ActionClip::Sniff => {
            return ("Eat_Kibble", LoopMode::Loop);
        }
        ActionClip::LapWater | ActionClip::PawTapWater => {
            return ("Drink_Lap", LoopMode::Loop);
        }
        ActionClip::GroomFace => return ("Groom_Face", LoopMode::Loop),
        ActionClip::StretchWake => return ("Wake_Stretch", LoopMode::OnceHoldLast),
        ActionClip::BatToy | ActionClip::GentlePawPush => {
            return ("Play_Pounce", LoopMode::Loop);
        }
        ActionClip::Knead | ActionClip::HeadBunt => return ("Happy_Purr", LoopMode::Loop),
        ActionClip::CuriosityFreeze | ActionClip::OrientLook => {
            return ("Idle_Stand", LoopMode::Loop);
        }
        ActionClip::None | ActionClip::PawBury => {}
    }
    match posture {
        PostureState::CurledBall | PostureState::SideSprawl | PostureState::BellyUp => {
            ("Sleep_Curl", LoopMode::Loop)
        }
        PostureState::Sit => ("Sit_Alert", LoopMode::Loop),
        PostureState::Loaf => ("Loaf_Rest", LoopMode::Loop),
        PostureState::CrouchEat => ("Eat_Kibble", LoopMode::Loop),
        PostureState::StretchBow => ("Wake_Stretch", LoopMode::OnceHoldLast),
        PostureState::CrouchStalk => ("Play_Pounce", LoopMode::Loop),
        PostureState::Stand | PostureState::ScratchUpright => ("Idle_Stand", LoopMode::Loop),
    }
}

fn wrap_angle(mut a: f32) -> f32 {
    while a > std::f32::consts::PI {
        a -= std::f32::consts::TAU;
    }
    while a < -std::f32::consts::PI {
        a += std::f32::consts::TAU;
    }
    a
}

#[must_use]
pub fn breed_from_index(idx: usize) -> BreedArchetypeId {
    let core_idx = BREED_SPECS.get(idx).map_or(0, |b| b.core_breed_idx);
    BreedArchetypeId::from_u8(core_idx).unwrap_or(BreedArchetypeId::Ragdoll)
}

fn anchor_to_world_pos(anchor: RoomAnchorId, time: &TimeSnapshot, room: &RoomSnapshot) -> Vec3 {
    match anchor {
        RoomAnchorId::SunbeamRug => {
            if time.sunbeam_warmth > 0.20 {
                room_norm_to_world(time.sunbeam_x, time.sunbeam_y)
            } else {
                Vec3::new(-0.08, sample_ground_y(-0.08, 0.06), 0.06)
            }
        }
        RoomAnchorId::RoomCenter => Vec3::new(0.0, sample_ground_y(0.0, 0.04), 0.04),
        RoomAnchorId::FoodMat => bowl_standoff_pos(FOOD_BOWL_WORLD_POS),
        RoomAnchorId::WaterStation => {
            let water_pos = if room.water_separated {
                WATER_BOWL_SEPARATED_POS
            } else {
                WATER_BOWL_BESIDE_FOOD_POS
            };
            bowl_standoff_pos(water_pos)
        }
        RoomAnchorId::Armchair => Vec3::new(-0.68, sample_ground_y(-0.68, -0.45), -0.45),
        RoomAnchorId::WindowPerch => Vec3::new(-0.15, sample_ground_y(-0.15, -0.92), -0.92),
        RoomAnchorId::ScratchPost => Vec3::new(0.62, sample_ground_y(0.62, -0.62), -0.62),
        RoomAnchorId::CardboardBox => Vec3::new(
            CARDBOARD_BOX_WORLD_POS.x - 0.28,
            sample_ground_y(CARDBOARD_BOX_WORLD_POS.x - 0.28, CARDBOARD_BOX_WORLD_POS.z),
            CARDBOARD_BOX_WORLD_POS.z,
        ),
        RoomAnchorId::TidyCorner => Vec3::new(
            LITTER_TRAY_WORLD_POS.x - 0.28,
            sample_ground_y(LITTER_TRAY_WORLD_POS.x - 0.28, LITTER_TRAY_WORLD_POS.z),
            LITTER_TRAY_WORLD_POS.z,
        ),
    }
}
