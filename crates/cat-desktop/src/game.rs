use cat_core::CatSimulation;
use cat_core::types::{BreedArchetypeId, FoodKind, PetZone, PostureState, RoomAnchorId};
use glam::{Mat4, Vec3};

use crate::assets::{BREED_SPECS, BreedSpec};
use crate::num::u64_to_u32_lo;
use crate::skeleton::SkeletonPlayer;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CameraPreset {
    HeroThreeQuarter,
    FaceCloseUp,
    FullRoom,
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
            Self::Morning => 9.5,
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

#[derive(Debug)]
pub struct GameWorld {
    pub sim: CatSimulation,
    pub skeleton: SkeletonPlayer,
    pub breed_index: usize,
    pub cat_pos: Vec3,
    pub cat_yaw: f32,
    pub target_pos: Vec3,
    pub walking_override: bool,
    pub purr_timer: f32,
    petting_active: bool,
    manual_pose_timer: f32,
    pub food_fill: f32,
    pub water_fill: f32,
    pub time_of_day: TimeOfDay,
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

        let mut world = Self {
            sim,
            skeleton: SkeletonPlayer::new("Idle_Breathe"),
            breed_index: idx,
            cat_pos: Vec3::new(0.0, 0.011, 0.04),
            cat_yaw: 0.25,
            target_pos: Vec3::new(0.0, 0.011, 0.04),
            walking_override: false,
            purr_timer: 0.0,
            petting_active: false,
            manual_pose_timer: 0.0,
            food_fill: initial_food,
            water_fill: initial_water,
            time_of_day: TimeOfDay::Morning,
            lamp_on: initial_lamp,
            cam_preset: CameraPreset::HeroThreeQuarter,
            cam_yaw: 0.62,
            cam_pitch: 0.28,
            cam_distance: 1.08,
            cam_target: Vec3::new(0.02, 0.24, 0.03),
            elapsed_secs: 0.0,
            sim_utc_ms: start_ms,
        };
        world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
        world
    }

    #[must_use]
    pub fn current_breed(&self) -> &'static BreedSpec {
        BREED_SPECS.get(self.breed_index).unwrap_or(&BREED_SPECS[0])
    }

    pub fn select_breed(&mut self, index: usize) {
        let clamped = index.min(BREED_SPECS.len() - 1);
        self.breed_index = clamped;
        self.sim.set_breed(breed_from_index(clamped));
    }

    fn stop_petting_pointer(&mut self) {
        if self.petting_active {
            self.sim.set_pointer(0.5, 0.5, 0.0, false, PetZone::None);
            self.petting_active = false;
        }
        self.purr_timer = 0.0;
    }

    #[must_use]
    pub fn is_petting_active(&self) -> bool {
        self.petting_active
    }

    pub fn serve_food(&mut self) {
        self.stop_petting_pointer();
        self.manual_pose_timer = 0.0;
        self.sim.serve_food(FoodKind::Wet);
        self.food_fill = 1.0;
        self.target_pos = Vec3::new(0.38, 0.011, 0.28);
        self.walking_override = true;
        self.skeleton.transition_to("Walk", 0.22);
    }

    pub fn refresh_water(&mut self) {
        self.stop_petting_pointer();
        self.manual_pose_timer = 0.0;
        self.sim.refresh_water();
        self.water_fill = 1.0;
        self.target_pos = Vec3::new(-0.44, 0.011, 0.28);
        self.walking_override = true;
        self.skeleton.transition_to("Walk", 0.22);
    }

    pub fn pet_cat(&mut self) {
        self.manual_pose_timer = 0.0;
        self.sim.brush_stroke();
        self.sim.slow_blink();
        self.sim.set_pointer(0.5, 0.5, 0.25, true, PetZone::Cheek);
        self.petting_active = true;
        self.purr_timer = 3.2;
        self.walking_override = false;
        self.skeleton.transition_to("Happy_Purr", 0.20);
    }

    pub fn toggle_sit_or_nap(&mut self) {
        self.stop_petting_pointer();
        self.walking_override = false;
        self.manual_pose_timer = 18.0;
        let next = match self.skeleton.active_clip() {
            "Sit_Loaf" => "Flop_Melt",
            "Flop_Melt" => "Idle_Breathe",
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

    pub fn cycle_camera_preset(&mut self) {
        let next = match self.cam_preset {
            CameraPreset::HeroThreeQuarter => CameraPreset::FaceCloseUp,
            CameraPreset::FaceCloseUp => CameraPreset::FullRoom,
            CameraPreset::FullRoom => CameraPreset::HeroThreeQuarter,
        };
        self.apply_camera_preset(next);
    }

    pub fn apply_camera_preset(&mut self, preset: CameraPreset) {
        self.cam_preset = preset;
        match preset {
            CameraPreset::HeroThreeQuarter => {
                self.cam_yaw = 0.62;
                self.cam_pitch = 0.24;
                self.cam_distance = 1.04;
                self.cam_target = self.cat_pos + Vec3::new(0.0, 0.22, 0.0);
            }
            CameraPreset::FaceCloseUp => {
                self.cam_yaw = self.cat_yaw + 0.18;
                self.cam_pitch = 0.10;
                self.cam_distance = 0.46;
                let fwd = Vec3::new(self.cat_yaw.sin(), 0.0, self.cat_yaw.cos());
                self.cam_target = self.cat_pos + fwd * 0.16 + Vec3::new(0.0, 0.33, 0.0);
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
        self.cam_pitch = (self.cam_pitch + delta_pitch).clamp(0.05, 1.15);
    }

    pub fn zoom_camera(&mut self, delta: f32) {
        self.cam_distance = (self.cam_distance - delta).clamp(0.32, 2.85);
    }

    #[must_use]
    pub fn camera_position(&self) -> Vec3 {
        let cp = self.cam_pitch.cos();
        let offset = Vec3::new(
            self.cam_yaw.sin() * cp,
            self.cam_pitch.sin(),
            self.cam_yaw.cos() * cp,
        ) * self.cam_distance;
        self.cam_target + offset
    }

    #[must_use]
    pub fn view_proj(&self, aspect: f32) -> Mat4 {
        let eye = self.camera_position();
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
        let lamp_i = if self.lamp_on {
            match self.time_of_day {
                TimeOfDay::CozyNight => 2.25,
                TimeOfDay::GoldenSunset => 0.75,
                TimeOfDay::Morning => 0.12,
            }
        } else {
            0.0
        };
        match self.time_of_day {
            TimeOfDay::Morning => LightingParams {
                sun_dir: Vec3::new(0.62, 0.92, 0.56).normalize(),
                sun_color: Vec3::new(1.52, 1.42, 1.26),
                sky_color: Vec3::new(0.64, 0.74, 0.88),
                ground_color: Vec3::new(0.46, 0.34, 0.24),
                rim_dir: Vec3::new(-0.72, 0.58, -0.68).normalize(),
                rim_color: Vec3::new(1.18, 1.00, 0.80),
                lamp_pos: Vec3::new(-1.54, 1.26, -1.16),
                lamp_intensity: lamp_i,
                exposure: 0.92,
                sunbeam_strength: 0.65,
                clear_color: [0.58, 0.53, 0.47, 1.0],
            },
            TimeOfDay::GoldenSunset => LightingParams {
                sun_dir: Vec3::new(0.86, 0.54, 0.44).normalize(),
                sun_color: Vec3::new(1.78, 1.10, 0.66),
                sky_color: Vec3::new(0.58, 0.46, 0.52),
                ground_color: Vec3::new(0.44, 0.26, 0.17),
                rim_dir: Vec3::new(-0.65, 0.45, -0.70).normalize(),
                rim_color: Vec3::new(1.35, 0.86, 0.48),
                lamp_pos: Vec3::new(-1.54, 1.26, -1.16),
                lamp_intensity: lamp_i,
                exposure: 0.90,
                sunbeam_strength: 0.88,
                clear_color: [0.42, 0.31, 0.26, 1.0],
            },
            TimeOfDay::CozyNight => LightingParams {
                sun_dir: Vec3::new(0.35, 0.85, 0.55).normalize(),
                sun_color: Vec3::new(0.42, 0.54, 0.82),
                sky_color: Vec3::new(0.22, 0.28, 0.44),
                ground_color: Vec3::new(0.20, 0.15, 0.12),
                rim_dir: Vec3::new(-0.68, 0.52, -0.58).normalize(),
                rim_color: Vec3::new(0.95, 0.72, 0.45),
                lamp_pos: Vec3::new(-1.54, 1.26, -1.16),
                lamp_intensity: lamp_i,
                exposure: 0.96,
                sunbeam_strength: 0.10,
                clear_color: [0.12, 0.13, 0.18, 1.0],
            },
        }
    }

    pub fn tick(&mut self, dt_secs: f32) {
        let dt = dt_secs.clamp(0.001, 0.05);
        self.elapsed_secs += dt;
        self.sim_utc_ms = self
            .sim_utc_ms
            .saturating_add(crate::num::dt_secs_to_ms(dt).max(1));
        self.sim.tick(dt, self.sim_utc_ms);

        let (snap_anchor, snap_posture) = {
            let snap = self.sim.snapshot();
            self.lamp_on = snap.time.lamp_on;
            self.food_fill = snap.room.food_fill.clamp(0.0, 1.0);
            self.water_fill = snap.room.water_fill.clamp(0.0, 1.0);
            (snap.cat.anchor, snap.cat.posture)
        };

        if self.purr_timer > 0.0 {
            self.purr_timer = (self.purr_timer - dt).max(0.0);
            if self.purr_timer <= 0.0 {
                self.stop_petting_pointer();
                if self.skeleton.active_clip() == "Happy_Purr" {
                    self.skeleton.transition_to("Idle_Breathe", 0.35);
                }
            }
        }
        if self.manual_pose_timer > 0.0 {
            self.manual_pose_timer = (self.manual_pose_timer - dt).max(0.0);
        }

        if !self.walking_override && self.purr_timer <= 0.0 && self.manual_pose_timer <= 0.0 {
            let desired = anchor_to_world_pos(snap_anchor);
            if desired.distance(self.target_pos) > 0.18 {
                self.target_pos = desired;
            }
        }

        let delta = Vec3::new(
            self.target_pos.x - self.cat_pos.x,
            0.0,
            self.target_pos.z - self.cat_pos.z,
        );
        let dist = delta.length();
        if dist > 0.04 {
            let desired_yaw = delta.x.atan2(delta.z);
            let diff = wrap_angle(desired_yaw - self.cat_yaw);
            self.cat_yaw = wrap_angle(self.cat_yaw + diff * (dt * 4.5).min(1.0));
            let speed = 0.28;
            let step = (speed * dt).min(dist);
            self.cat_pos += delta.normalize_or_zero() * step;
            self.skeleton.transition_to("Walk", 0.22);
        } else if self.walking_override {
            self.walking_override = false;
            self.skeleton.transition_to("Idle_Breathe", 0.30);
        } else if self.purr_timer <= 0.0 && self.manual_pose_timer <= 0.0 {
            let desired_clip = match snap_posture {
                PostureState::CurledBall | PostureState::SideSprawl | PostureState::BellyUp => {
                    "Flop_Melt"
                }
                PostureState::Sit | PostureState::Loaf => "Sit_Loaf",
                _ => "Idle_Breathe",
            };
            if self.skeleton.active_clip() != desired_clip {
                self.skeleton.transition_to(desired_clip, 0.32);
            }
        }

        self.skeleton.advance(dt);

        if self.cam_preset == CameraPreset::HeroThreeQuarter {
            let goal = self.cat_pos + Vec3::new(0.0, 0.22, 0.0);
            self.cam_target = self.cam_target.lerp(goal, (dt * 4.0).min(1.0));
        }
    }

    #[must_use]
    pub fn hit_test_cat(&self, ndc_x: f32, ndc_y: f32, aspect: f32) -> bool {
        let inv_vp = self.view_proj(aspect).inverse();
        let near = inv_vp.project_point3(Vec3::new(ndc_x, ndc_y, 0.0));
        let far = inv_vp.project_point3(Vec3::new(ndc_x, ndc_y, 1.0));
        let ray_dir = (far - near).normalize_or_zero();
        let sphere_center = self.cat_pos + Vec3::new(0.0, 0.22, 0.0);
        let oc = near - sphere_center;
        let b = oc.dot(ray_dir);
        let c = oc.dot(oc) - 0.26 * 0.26;
        let disc = b * b - c;
        disc >= 0.0 && (-b + disc.sqrt()) >= 0.0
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
        format!(
            "Sunbeam Cats 3D | {} | {} | Fed {}% | Trust {}% | [1-9] Cat [F] Feed [W] Water [P] Pet [S] Pose [T] Time [C] Cam",
            self.current_breed().display_name,
            self.time_of_day.label(),
            food_pct,
            trust_pct
        )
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

fn breed_from_index(idx: usize) -> BreedArchetypeId {
    let core_idx = BREED_SPECS.get(idx).map_or(0, |b| b.core_breed_idx);
    match core_idx {
        1 => BreedArchetypeId::OrangeMackerelTabby,
        2 => BreedArchetypeId::BritishShorthair,
        _ => BreedArchetypeId::Siamese,
    }
}

fn anchor_to_world_pos(anchor: RoomAnchorId) -> Vec3 {
    match anchor {
        RoomAnchorId::SunbeamRug | RoomAnchorId::RoomCenter => Vec3::new(0.0, 0.011, 0.04),
        RoomAnchorId::FoodMat => Vec3::new(0.38, 0.011, 0.28),
        RoomAnchorId::WaterStation => Vec3::new(-0.44, 0.011, 0.28),
        RoomAnchorId::Armchair => Vec3::new(-0.72, 0.011, -0.45),
        RoomAnchorId::WindowPerch => Vec3::new(-0.15, 0.011, -0.82),
        RoomAnchorId::ScratchPost => Vec3::new(0.68, 0.011, -0.58),
        RoomAnchorId::CardboardBox => Vec3::new(0.45, 0.011, -0.25),
        RoomAnchorId::TidyCorner => Vec3::new(-0.85, 0.011, -0.15),
    }
}
