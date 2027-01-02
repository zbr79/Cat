use glam::{Mat4, Quat, Vec3};

use crate::assets::{AnimClip, AnimInterpolation, AnimValues, CatRigAsset, MAX_BONES};

const RUG_CENTER_X: f32 = 0.0;
const RUG_CENTER_Z: f32 = 0.04;
const RUG_TOP_Y: f32 = 0.011;
const RUG_INNER_RADIUS: f32 = 0.72;
const RUG_OUTER_RADIUS: f32 = 0.76;
const TAIL_FLOOR_CLEARANCE: f32 = 0.015;
const EYELID_UP_MIN_RAD: f32 = -1.25;
const EYELID_UP_MAX_RAD: f32 = 0.12;
const EYELID_LO_MIN_RAD: f32 = -0.12;
const EYELID_LO_MAX_RAD: f32 = 0.50;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LoopMode {
    Loop,
    OnceHoldLast,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct TailChainParams {
    pub elevation: f32,
    pub sway: f32,
    pub curl: f32,
    pub tip_flick: f32,
    pub tuck: f32,
    pub floor_y: f32,
    pub cat_root_y: f32,
    pub dt_secs: f32,
}

impl Default for TailChainParams {
    fn default() -> Self {
        Self {
            elevation: 0.45,
            sway: 0.0,
            curl: 0.25,
            tip_flick: 0.0,
            tuck: 0.0,
            floor_y: 0.0,
            cat_root_y: 0.0,
            dt_secs: 1.0 / 60.0,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BreathJawParams {
    pub breath_phase: f32,
    pub breath_expand: f32,
    pub breath_amp: f32,
    pub jaw_open: f32,
    pub skin_ripple: f32,
    pub rem_twitch: f32,
    pub ear_scale: f32,
}

impl Default for BreathJawParams {
    fn default() -> Self {
        Self {
            breath_phase: 0.0,
            breath_expand: 0.35,
            breath_amp: 1.0,
            jaw_open: 0.0,
            skin_ripple: 0.0,
            rem_twitch: 0.0,
            ear_scale: 1.0,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PoseOverlay {
    pub spine_curve_yaw: f32,
    pub spine_bank_roll: f32,
    pub spine_arch_pitch: f32,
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
    pub eyelid_up_l: f32,
    pub eyelid_up_r: f32,
    pub eyelid_lo_l: f32,
    pub eyelid_lo_r: f32,
    pub tail_elevation: f32,
    pub tail_sway: f32,
    pub tail_curl: f32,
    pub tail_tip_flick: f32,
    pub tail_tuck: f32,
    pub breath_phase: f32,
    pub breath_expand: f32,
    pub breath_amp: f32,
    pub jaw_open: f32,
    pub skin_ripple: f32,
    pub rem_twitch: f32,
    pub ear_scale: f32,
    pub floor_y: f32,
    pub cat_root_y: f32,
}

impl Default for PoseOverlay {
    fn default() -> Self {
        Self {
            spine_curve_yaw: 0.0,
            spine_bank_roll: 0.0,
            spine_arch_pitch: 0.0,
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
            eyelid_up_l: -0.28,
            eyelid_up_r: -0.28,
            eyelid_lo_l: 0.05,
            eyelid_lo_r: 0.05,
            tail_elevation: 0.50,
            tail_sway: 0.0,
            tail_curl: 0.25,
            tail_tip_flick: 0.0,
            tail_tuck: 0.0,
            breath_phase: 0.0,
            breath_expand: 0.35,
            breath_amp: 1.0,
            jaw_open: 0.0,
            skin_ripple: 0.0,
            rem_twitch: 0.0,
            ear_scale: 1.0,
            floor_y: RUG_TOP_Y,
            cat_root_y: RUG_TOP_Y,
        }
    }
}

#[must_use]
pub fn sample_ground_y(x: f32, z: f32) -> f32 {
    let dist = (x - RUG_CENTER_X).hypot(z - RUG_CENTER_Z);
    let t = ((RUG_OUTER_RADIUS - dist) / (RUG_OUTER_RADIUS - RUG_INNER_RADIUS)).clamp(0.0, 1.0);
    let smooth = t * t * (3.0 - 2.0 * t);
    RUG_TOP_Y * smooth
}

#[must_use]
pub fn is_on_rug(x: f32, z: f32) -> bool {
    (x - RUG_CENTER_X).hypot(z - RUG_CENTER_Z) <= RUG_OUTER_RADIUS
}

#[must_use]
pub fn quat_normalize_or_id(q: Quat) -> Quat {
    let len_sq = q.length_squared();
    if len_sq > 1e-10 && len_sq.is_finite() {
        q * len_sq.sqrt().recip()
    } else {
        Quat::IDENTITY
    }
}

fn quat_hemisphere_pos(q: Quat) -> Quat {
    if q.w < 0.0 { -q } else { q }
}

fn quat_to_rotvec(q: Quat) -> Vec3 {
    let qn = quat_hemisphere_pos(quat_normalize_or_id(q));
    let v = Vec3::new(qn.x, qn.y, qn.z);
    let sin_half = v.length();
    if sin_half < 1e-6 {
        return v * 2.0;
    }
    let half_angle = sin_half.atan2(qn.w.max(0.0));
    v * (2.0 * half_angle / sin_half)
}

fn quat_from_rotvec(rv: Vec3) -> Quat {
    let angle = rv.length();
    if angle < 1e-6 || !angle.is_finite() {
        return Quat::IDENTITY;
    }
    Quat::from_axis_angle(rv / angle, angle)
}

fn step_critically_damped_vec3(pos: &mut Vec3, vel: &mut Vec3, omega: f32, dt: f32) {
    let decay = (-omega * dt).exp();
    let coeff = *vel + *pos * omega;
    let new_pos = (*pos + coeff * dt) * decay;
    let new_vel = (*vel - coeff * (omega * dt)) * decay;
    *pos = new_pos;
    *vel = new_vel;
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum InertialState {
    Idle,
    PendingCapture,
    Active,
}

#[derive(Debug, Clone)]
pub struct PoseGraphPlayer {
    current_clip: String,
    previous_clip: String,
    has_previous_clip: bool,
    time: f32,
    prev_time: f32,
    loop_mode: LoopMode,
    prev_loop_mode: LoopMode,
    blend_alpha: f32,
    blend_duration: f32,
    speed_scale: f32,
    prev_speed_scale: f32,
    last_dt: f32,
    inertial_half_life: f32,
    inertial_state: InertialState,
    has_last_eval: bool,
    cur_t: Vec<Vec3>,
    cur_r: Vec<Quat>,
    cur_s: Vec<Vec3>,
    prev_t: Vec<Vec3>,
    prev_r: Vec<Quat>,
    prev_s: Vec<Vec3>,
    last_eval_t: Vec<Vec3>,
    last_eval_r: Vec<Quat>,
    last_vel_t: Vec<Vec3>,
    last_vel_r: Vec<Vec3>,
    inertial_t: Vec<Vec3>,
    inertial_vt: Vec<Vec3>,
    inertial_r: Vec<Vec3>,
    inertial_vr: Vec<Vec3>,
    locals: Vec<Mat4>,
    globals: Vec<Mat4>,
    tail_pos: [f32; 7],
    tail_vel: [f32; 7],
    last_contact_points: [Vec3; 5],
}

impl PoseGraphPlayer {
    #[must_use]
    pub fn new(initial_clip: &str) -> Self {
        let mut current_clip = String::with_capacity(48);
        current_clip.push_str(initial_clip);
        let previous_clip = String::with_capacity(48);
        let cap = MAX_BONES;
        Self {
            current_clip,
            previous_clip,
            has_previous_clip: false,
            time: 0.0,
            prev_time: 0.0,
            loop_mode: LoopMode::Loop,
            prev_loop_mode: LoopMode::Loop,
            blend_alpha: 1.0,
            blend_duration: 0.28,
            speed_scale: 1.0,
            prev_speed_scale: 1.0,
            last_dt: 1.0 / 60.0,
            inertial_half_life: 0.20,
            inertial_state: InertialState::Idle,
            has_last_eval: false,
            cur_t: vec![Vec3::ZERO; cap],
            cur_r: vec![Quat::IDENTITY; cap],
            cur_s: vec![Vec3::ONE; cap],
            prev_t: vec![Vec3::ZERO; cap],
            prev_r: vec![Quat::IDENTITY; cap],
            prev_s: vec![Vec3::ONE; cap],
            last_eval_t: vec![Vec3::ZERO; cap],
            last_eval_r: vec![Quat::IDENTITY; cap],
            last_vel_t: vec![Vec3::ZERO; cap],
            last_vel_r: vec![Vec3::ZERO; cap],
            inertial_t: vec![Vec3::ZERO; cap],
            inertial_vt: vec![Vec3::ZERO; cap],
            inertial_r: vec![Vec3::ZERO; cap],
            inertial_vr: vec![Vec3::ZERO; cap],
            locals: vec![Mat4::IDENTITY; cap],
            globals: vec![Mat4::IDENTITY; cap],
            tail_pos: [0.0; 7],
            tail_vel: [0.0; 7],
            last_contact_points: [
                Vec3::new(-0.06, 0.011, 0.14),
                Vec3::new(0.06, 0.011, 0.14),
                Vec3::new(-0.06, 0.011, -0.14),
                Vec3::new(0.06, 0.011, -0.14),
                Vec3::new(0.0, 0.12, 0.0),
            ],
        }
    }

    pub fn ensure_capacity(&mut self, node_count: usize) {
        if self.cur_t.len() < node_count {
            self.cur_t.resize(node_count, Vec3::ZERO);
            self.cur_r.resize(node_count, Quat::IDENTITY);
            self.cur_s.resize(node_count, Vec3::ONE);
            self.prev_t.resize(node_count, Vec3::ZERO);
            self.prev_r.resize(node_count, Quat::IDENTITY);
            self.prev_s.resize(node_count, Vec3::ONE);
            self.last_eval_t.resize(node_count, Vec3::ZERO);
            self.last_eval_r.resize(node_count, Quat::IDENTITY);
            self.last_vel_t.resize(node_count, Vec3::ZERO);
            self.last_vel_r.resize(node_count, Vec3::ZERO);
            self.inertial_t.resize(node_count, Vec3::ZERO);
            self.inertial_vt.resize(node_count, Vec3::ZERO);
            self.inertial_r.resize(node_count, Vec3::ZERO);
            self.inertial_vr.resize(node_count, Vec3::ZERO);
            self.locals.resize(node_count, Mat4::IDENTITY);
            self.globals.resize(node_count, Mat4::IDENTITY);
        }
    }

    pub fn set_speed_scale(&mut self, scale: f32) {
        self.speed_scale = if scale.is_finite() {
            scale.clamp(0.10, 2.6)
        } else {
            1.0
        };
    }

    #[must_use]
    pub fn speed_scale(&self) -> f32 {
        self.speed_scale
    }

    #[must_use]
    pub fn prev_speed_scale(&self) -> f32 {
        self.prev_speed_scale
    }

    #[must_use]
    pub fn prev_time(&self) -> f32 {
        self.prev_time
    }

    #[must_use]
    pub fn current_time(&self) -> f32 {
        self.time
    }

    #[must_use]
    pub fn active_clip(&self) -> &str {
        &self.current_clip
    }

    #[must_use]
    pub fn last_contact_points(&self) -> [Vec3; 5] {
        self.last_contact_points
    }

    pub fn reset(&mut self, clip_name: &str) {
        self.current_clip.clear();
        self.current_clip.push_str(clip_name);
        self.previous_clip.clear();
        self.has_previous_clip = false;
        self.time = 0.0;
        self.prev_time = 0.0;
        self.loop_mode = LoopMode::Loop;
        self.prev_loop_mode = LoopMode::Loop;
        self.blend_alpha = 1.0;
        self.speed_scale = 1.0;
        self.prev_speed_scale = 1.0;
        self.inertial_state = InertialState::Idle;
        self.has_last_eval = false;
        self.inertial_t.fill(Vec3::ZERO);
        self.inertial_vt.fill(Vec3::ZERO);
        self.inertial_r.fill(Vec3::ZERO);
        self.inertial_vr.fill(Vec3::ZERO);
        self.tail_pos = [0.0; 7];
        self.tail_vel = [0.0; 7];
    }

    pub fn transition_to(&mut self, clip_name: &str, fade_secs: f32) {
        self.transition_to_ex(clip_name, fade_secs, LoopMode::Loop);
    }

    pub fn transition_to_ex(&mut self, clip_name: &str, fade_secs: f32, loop_mode: LoopMode) {
        if self.current_clip == clip_name && self.loop_mode == loop_mode {
            return;
        }
        let preserve_phase = is_walk_family(&self.current_clip) && is_walk_family(clip_name);
        self.previous_clip.clear();
        self.previous_clip.push_str(&self.current_clip);
        self.has_previous_clip = true;
        self.prev_time = self.time;
        self.prev_speed_scale = self.speed_scale;
        self.prev_loop_mode = self.loop_mode;

        self.current_clip.clear();
        self.current_clip.push_str(clip_name);
        self.loop_mode = loop_mode;
        if !preserve_phase {
            self.time = 0.0;
        }
        let clamped_fade = fade_secs.clamp(0.02, 1.0);
        self.blend_duration = clamped_fade;
        self.blend_alpha = 0.0;
        self.inertial_half_life = clamped_fade.clamp(0.05, 0.65);
        if self.has_last_eval {
            self.inertial_state = InertialState::PendingCapture;
        }
    }

    pub fn advance(&mut self, dt_secs: f32) {
        if !dt_secs.is_finite() || dt_secs <= 0.0 {
            return;
        }
        let dt = dt_secs.min(3600.0);
        self.last_dt = dt.min(0.25);
        match self.loop_mode {
            LoopMode::Loop => {
                self.time = (self.time + dt * self.speed_scale).rem_euclid(3600.0);
            }
            LoopMode::OnceHoldLast => {
                self.time = (self.time + dt * self.speed_scale).min(3600.0);
            }
        }
        match self.prev_loop_mode {
            LoopMode::Loop => {
                self.prev_time = (self.prev_time + dt * self.prev_speed_scale).rem_euclid(3600.0);
            }
            LoopMode::OnceHoldLast => {
                self.prev_time = (self.prev_time + dt * self.prev_speed_scale).min(3600.0);
            }
        }
        if self.blend_alpha < 1.0 {
            self.blend_alpha = (self.blend_alpha + dt / self.blend_duration).min(1.0);
            if self.blend_alpha >= 1.0 {
                self.has_previous_clip = false;
            }
        }
        if self.inertial_state == InertialState::Active {
            let omega = 4.0 / self.inertial_half_life.max(0.04);
            let mut max_err = 0.0_f32;
            for i in 0..self.inertial_t.len() {
                if let (Some(pt), Some(vt)) =
                    (self.inertial_t.get_mut(i), self.inertial_vt.get_mut(i))
                {
                    step_critically_damped_vec3(pt, vt, omega, dt);
                    max_err = max_err.max(pt.length_squared());
                }
                if let (Some(pr), Some(vr)) =
                    (self.inertial_r.get_mut(i), self.inertial_vr.get_mut(i))
                {
                    step_critically_damped_vec3(pr, vr, omega, dt);
                    max_err = max_err.max(pr.length_squared());
                }
            }
            if max_err < 1e-8 {
                self.inertial_t.fill(Vec3::ZERO);
                self.inertial_vt.fill(Vec3::ZERO);
                self.inertial_r.fill(Vec3::ZERO);
                self.inertial_vr.fill(Vec3::ZERO);
                self.inertial_state = InertialState::Idle;
            }
        }
    }

    pub fn stage_sample_base(&mut self, rig: &CatRigAsset) {
        let n = rig.nodes.len();
        self.ensure_capacity(n);
        for (i, node) in rig.nodes.iter().enumerate() {
            if let Some(dst) = self.cur_t.get_mut(i) {
                *dst = node.translation;
            }
            if let Some(dst) = self.cur_r.get_mut(i) {
                *dst = node.rotation;
            }
            if let Some(dst) = self.cur_s.get_mut(i) {
                *dst = node.scale;
            }
        }

        if let Some(clip) = resolve_clip(rig, &self.current_clip) {
            sample_clip(
                clip,
                self.time,
                self.loop_mode,
                &mut self.cur_t,
                &mut self.cur_r,
                &mut self.cur_s,
            );
        }

        self.blend_or_capture_inertial(rig, n);
        self.apply_active_inertial(n);
        self.record_last_eval_velocity(n);
    }

    fn blend_or_capture_inertial(&mut self, rig: &CatRigAsset, n: usize) {
        if self.inertial_state == InertialState::PendingCapture && self.has_last_eval {
            for i in 0..n {
                let prev_t = self.last_eval_t.get(i).copied().unwrap_or(Vec3::ZERO);
                let prev_r = self.last_eval_r.get(i).copied().unwrap_or(Quat::IDENTITY);
                let cur_t = self.cur_t.get(i).copied().unwrap_or(Vec3::ZERO);
                let cur_r = self.cur_r.get(i).copied().unwrap_or(Quat::IDENTITY);
                let vt = self.last_vel_t.get(i).copied().unwrap_or(Vec3::ZERO);
                let vr = self.last_vel_r.get(i).copied().unwrap_or(Vec3::ZERO);
                if let Some(dst) = self.inertial_t.get_mut(i) {
                    *dst = prev_t - cur_t;
                }
                if let Some(dst) = self.inertial_vt.get_mut(i) {
                    *dst = vt.clamp_length_max(4.0);
                }
                if let Some(dst) = self.inertial_r.get_mut(i) {
                    *dst = quat_to_rotvec(prev_r * cur_r.conjugate());
                }
                if let Some(dst) = self.inertial_vr.get_mut(i) {
                    *dst = vr.clamp_length_max(16.0);
                }
            }
            self.inertial_state = InertialState::Active;
            self.has_previous_clip = false;
        } else if self.has_previous_clip
            && self.blend_alpha < 0.999
            && let Some(prev_clip) = resolve_clip(rig, &self.previous_clip)
        {
            for (i, node) in rig.nodes.iter().enumerate() {
                if let Some(dst) = self.prev_t.get_mut(i) {
                    *dst = node.translation;
                }
                if let Some(dst) = self.prev_r.get_mut(i) {
                    *dst = node.rotation;
                }
                if let Some(dst) = self.prev_s.get_mut(i) {
                    *dst = node.scale;
                }
            }
            sample_clip(
                prev_clip,
                self.prev_time,
                self.prev_loop_mode,
                &mut self.prev_t,
                &mut self.prev_r,
                &mut self.prev_s,
            );
            let u = self.blend_alpha.clamp(0.0, 1.0);
            let a = u * u * (3.0 - 2.0 * u);
            for i in 0..n {
                if let (Some(ct), Some(&pt)) = (self.cur_t.get_mut(i), self.prev_t.get(i)) {
                    *ct = pt.lerp(*ct, a);
                }
                if let (Some(cr), Some(&pr)) = (self.cur_r.get_mut(i), self.prev_r.get(i)) {
                    *cr = quat_normalize_or_id(pr.slerp(*cr, a));
                }
                if let (Some(cs), Some(&ps)) = (self.cur_s.get_mut(i), self.prev_s.get(i)) {
                    *cs = ps.lerp(*cs, a);
                }
            }
        }
    }

    fn apply_active_inertial(&mut self, n: usize) {
        if self.inertial_state != InertialState::Active {
            return;
        }
        for i in 0..n {
            let it = self.inertial_t.get(i).copied().unwrap_or(Vec3::ZERO);
            let ir = self.inertial_r.get(i).copied().unwrap_or(Vec3::ZERO);
            if let Some(ct) = self.cur_t.get_mut(i) {
                *ct += it;
            }
            if let Some(cr) = self.cur_r.get_mut(i) {
                *cr = quat_normalize_or_id(quat_from_rotvec(ir) * *cr);
            }
        }
    }

    fn record_last_eval_velocity(&mut self, n: usize) {
        let inv_dt = self.last_dt.max(0.004).recip();
        for i in 0..n {
            let ct = self.cur_t.get(i).copied().unwrap_or(Vec3::ZERO);
            let cr = self.cur_r.get(i).copied().unwrap_or(Quat::IDENTITY);
            if self.has_last_eval {
                let pt = self.last_eval_t.get(i).copied().unwrap_or(ct);
                let pr = self.last_eval_r.get(i).copied().unwrap_or(cr);
                if let Some(vt) = self.last_vel_t.get_mut(i) {
                    *vt = ((ct - pt) * inv_dt).clamp_length_max(4.0);
                }
                if let Some(vr) = self.last_vel_r.get_mut(i) {
                    *vr = (quat_to_rotvec(cr * pr.conjugate()) * inv_dt).clamp_length_max(16.0);
                }
            }
            if let Some(lt) = self.last_eval_t.get_mut(i) {
                *lt = ct;
            }
            if let Some(lr) = self.last_eval_r.get_mut(i) {
                *lr = cr;
            }
        }
        self.has_last_eval = true;
    }

    pub fn apply_spine_curve(
        &mut self,
        rig: &CatRigAsset,
        curve_yaw: f32,
        bank_roll: f32,
        arch_pitch: f32,
    ) {
        let yaw = curve_yaw.clamp(-0.85, 0.85);
        let roll = bank_roll.clamp(-0.28, 0.28);
        let pitch = arch_pitch.clamp(-0.45, 0.45);
        if yaw.abs() < 1e-4 && roll.abs() < 1e-4 && pitch.abs() < 1e-4 {
            return;
        }
        let chain: [(&str, f32, f32, f32); 6] = [
            ("Pelvis", 0.14, 0.45, 0.15),
            ("Spine1", 0.22, 0.25, 0.30),
            ("Spine2", 0.24, 0.15, 0.30),
            ("Spine3", 0.18, 0.10, 0.15),
            ("Chest", 0.22, 0.05, 0.10),
            ("Neck1", 0.12, 0.00, 0.00),
        ];
        for (name, wy, wr, wp) in chain {
            if let Some(idx) = rig.bone_node(name) {
                let delta = Quat::from_axis_angle(Vec3::Y, yaw * wy)
                    * Quat::from_axis_angle(Vec3::Z, roll * wr)
                    * Quat::from_axis_angle(Vec3::X, pitch * wp);
                self.apply_world_axis_delta(rig, idx, delta);
            }
        }
    }

    pub fn apply_eye_head_aim(
        &mut self,
        rig: &CatRigAsset,
        eye_yaw: f32,
        eye_pitch: f32,
        head_yaw: f32,
        head_pitch: f32,
        head_roll: f32,
    ) {
        let hy = head_yaw.clamp(-1.15, 1.15);
        let hp = head_pitch.clamp(-0.68, 0.58);
        let hr = head_roll.clamp(-0.28, 0.28);
        let ey = eye_yaw.clamp(-0.36, 0.36);
        let ep = eye_pitch.clamp(-0.26, 0.26);

        let neck_head: [(&str, f32, f32, f32); 4] = [
            ("Chest", 0.08, 0.05, 0.0),
            ("Neck1", 0.16, 0.15, 0.0),
            ("Neck2", 0.24, 0.20, 0.15),
            ("Head", 0.52, 0.60, 0.85),
        ];
        for (name, wy, wp, wr) in neck_head {
            if let Some(idx) = rig.bone_node(name) {
                let delta = Quat::from_axis_angle(Vec3::Y, hy * wy)
                    * Quat::from_axis_angle(Vec3::X, hp * wp)
                    * Quat::from_axis_angle(Vec3::Z, hr * wr);
                self.apply_world_axis_delta(rig, idx, delta);
            }
        }

        let eye_delta = Quat::from_axis_angle(Vec3::Y, ey) * Quat::from_axis_angle(Vec3::X, ep);
        for name in ["Eye_L", "Eye_R"] {
            if let Some(idx) = rig.bone_node(name) {
                self.apply_world_axis_delta(rig, idx, eye_delta);
            }
        }
    }

    pub fn apply_ear_angles(
        &mut self,
        rig: &CatRigAsset,
        left_yaw: f32,
        left_pitch: f32,
        right_yaw: f32,
        right_pitch: f32,
        flatten: f32,
    ) {
        let flat = flatten.clamp(0.0, 1.0);
        if let Some(idx) = rig.bone_node("Ear_L") {
            let yaw = left_yaw.clamp(-0.65, 0.65);
            let pitch = left_pitch.clamp(-0.55, 0.55) - flat * 0.32;
            let roll = -flat * 0.88;
            let delta = Quat::from_axis_angle(Vec3::Y, yaw)
                * Quat::from_axis_angle(Vec3::Z, roll)
                * Quat::from_axis_angle(Vec3::X, pitch);
            self.apply_world_axis_delta(rig, idx, delta);
        }
        if let Some(idx) = rig.bone_node("Ear_R") {
            let yaw = right_yaw.clamp(-0.65, 0.65);
            let pitch = right_pitch.clamp(-0.55, 0.55) - flat * 0.32;
            let roll = flat * 0.88;
            let delta = Quat::from_axis_angle(Vec3::Y, yaw)
                * Quat::from_axis_angle(Vec3::Z, roll)
                * Quat::from_axis_angle(Vec3::X, pitch);
            self.apply_world_axis_delta(rig, idx, delta);
        }
    }

    pub fn apply_eyelids_abs(
        &mut self,
        rig: &CatRigAsset,
        up_l: f32,
        up_r: f32,
        lo_l: f32,
        lo_r: f32,
    ) {
        let cl_up_l = up_l.clamp(EYELID_UP_MIN_RAD, EYELID_UP_MAX_RAD);
        let cl_up_r = up_r.clamp(EYELID_UP_MIN_RAD, EYELID_UP_MAX_RAD);
        let cl_lo_l = lo_l.clamp(EYELID_LO_MIN_RAD, EYELID_LO_MAX_RAD);
        let cl_lo_r = lo_r.clamp(EYELID_LO_MIN_RAD, EYELID_LO_MAX_RAD);

        let pairs: [(&str, f32); 4] = [
            ("Eyelid_Up_L", cl_up_l),
            ("Eyelid_Up_R", cl_up_r),
            ("Eyelid_Lo_L", cl_lo_l),
            ("Eyelid_Lo_R", cl_lo_r),
        ];
        let mut applied_split = false;
        for (name, angle) in pairs {
            if let Some(idx) = rig.bone_node(name) {
                applied_split = true;
                self.set_local_rot_offset_from_rest(rig, idx, Quat::from_rotation_x(angle));
            }
        }
        if !applied_split {
            if let Some(idx) = rig.bone_node("Eyelid_L") {
                self.set_local_rot_offset_from_rest(rig, idx, Quat::from_rotation_x(cl_up_l));
            }
            if let Some(idx) = rig.bone_node("Eyelid_R") {
                self.set_local_rot_offset_from_rest(rig, idx, Quat::from_rotation_x(cl_up_r));
            }
        }
    }

    pub fn apply_tail_chain(&mut self, rig: &CatRigAsset, params: TailChainParams) {
        let dt = params.dt_secs.clamp(0.001, 0.05);
        let elev = params.elevation.clamp(0.0, 1.0);
        let curl = params.curl.clamp(0.0, 1.0);
        let tuck = params.tuck.clamp(0.0, 1.0);
        let target_sway = params.sway.clamp(-1.0, 1.0);

        let stiffness = 42.0_f32;
        let damping = 11.0_f32;
        for seg in 0..7_usize {
            let lead = if seg == 0 {
                target_sway
            } else {
                self.tail_pos.get(seg - 1).copied().unwrap_or(target_sway) * 0.92
                    + target_sway * 0.08
            };
            if let (Some(p), Some(v)) = (self.tail_pos.get_mut(seg), self.tail_vel.get_mut(seg)) {
                let accel = (lead - *p) * stiffness - *v * damping;
                *v = (*v + accel * dt).clamp(-12.0, 12.0);
                *p = (*p + *v * dt).clamp(-1.2, 1.2);
            }
        }

        let elev_weights: [f32; 7] = [0.36, 0.24, 0.14, 0.08, 0.05, 0.03, 0.02];
        let curl_weights: [f32; 7] = [0.0, 0.04, 0.08, 0.14, 0.18, 0.18, 0.14];
        let sway_weights: [f32; 7] = [0.16, 0.20, 0.24, 0.26, 0.28, 0.30, 0.32];
        let flick_weights: [f32; 7] = [0.0, 0.0, 0.0, 0.06, 0.18, 0.34, 0.42];
        let names = [
            "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7",
        ];

        let elev_rad = (elev - 0.52) * 0.58 - tuck * 0.72;
        let curl_rad = (curl - 0.30) * 0.42;
        let flick_rad = params.tip_flick.clamp(-1.0, 1.0) * 0.72;

        for (seg, &name) in names.iter().enumerate() {
            let Some(idx) = rig.bone_node(name) else {
                continue;
            };
            let ew = elev_weights.get(seg).copied().unwrap_or(0.0);
            let cw = curl_weights.get(seg).copied().unwrap_or(0.0);
            let sw = sway_weights.get(seg).copied().unwrap_or(0.2);
            let fw = flick_weights.get(seg).copied().unwrap_or(0.0);
            let seg_sway = self.tail_pos.get(seg).copied().unwrap_or(0.0);
            let pitch = -(elev_rad * ew + curl_rad * cw);
            let yaw = seg_sway * sw + flick_rad * fw;
            let delta = Quat::from_axis_angle(Vec3::Y, yaw) * Quat::from_axis_angle(Vec3::X, pitch);
            self.apply_world_axis_delta(rig, idx, delta);
        }

        let min_world_y = params.floor_y + TAIL_FLOOR_CLEARANCE;
        for _ in 0..2 {
            self.compute_fk_only(rig);
            let mut clamped_any = false;
            for &name in &names {
                let Some(idx) = rig.bone_node(name) else {
                    continue;
                };
                let world_y = params.cat_root_y + self.globals.get(idx).map_or(0.2, |m| m.w_axis.y);
                if world_y < min_world_y {
                    let deficit = (min_world_y - world_y).clamp(0.0, 0.20);
                    let lift_rad = -(deficit * 4.2).clamp(0.0, 0.75);
                    let target_bone = rig.nodes.get(idx).and_then(|n| n.parent).unwrap_or(idx);
                    self.apply_world_axis_delta(
                        rig,
                        target_bone,
                        Quat::from_axis_angle(Vec3::X, lift_rad),
                    );
                    clamped_any = true;
                }
            }
            if !clamped_any {
                break;
            }
        }
    }

    pub fn apply_breath_and_jaw(&mut self, rig: &CatRigAsset, params: BreathJawParams) {
        let wave = if params.breath_expand.is_finite() && params.breath_expand >= 0.0 {
            (params.breath_expand.clamp(0.0, 1.0) - 0.35) * 1.54
        } else {
            (params.breath_phase * std::f32::consts::TAU).sin()
        };
        let amp = params.breath_amp.clamp(0.0, 2.0);
        if let Some(idx) = rig.bone_node("Ribcage_Breath") {
            let expand = 1.0 + wave * 0.032 * amp;
            if let Some(s) = self.cur_s.get_mut(idx) {
                *s = Vec3::new(s.x * expand, s.y * (1.0 + wave * 0.022 * amp), s.z);
            }
        } else {
            let pitch = wave * 0.024 * amp;
            for name in ["Chest", "Spine2"] {
                if let Some(idx) = rig.bone_node(name) {
                    self.apply_world_axis_delta(rig, idx, Quat::from_axis_angle(Vec3::X, pitch));
                }
            }
        }

        if let Some(idx) = rig.bone_node("Belly_Pouch") {
            let drop = wave * 0.004 * amp;
            if let Some(t) = self.cur_t.get_mut(idx) {
                t.y += drop;
            }
        }

        let jaw = params.jaw_open.clamp(0.0, 1.0);
        if jaw > 1e-4
            && let Some(idx) = rig.bone_node("Jaw")
        {
            self.apply_world_axis_delta(rig, idx, Quat::from_axis_angle(Vec3::X, jaw * 0.42));
        }

        let ripple = params.skin_ripple.clamp(0.0, 1.0);
        if ripple > 0.01 {
            let w1 = (params.breath_phase * 28.0).sin() * 0.038 * ripple;
            let w2 = (params.breath_phase * 28.0 - 1.1).sin() * 0.038 * ripple;
            if let Some(idx) = rig.bone_node("Spine1") {
                self.apply_world_axis_delta(rig, idx, Quat::from_axis_angle(Vec3::Z, w1));
            }
            if let Some(idx) = rig.bone_node("Spine2") {
                self.apply_world_axis_delta(rig, idx, Quat::from_axis_angle(Vec3::Z, w2));
            }
        }

        let twitch = params.rem_twitch.clamp(0.0, 1.0);
        if twitch > 0.02 {
            let imp = (params.breath_phase * 47.0).sin() * 0.09 * twitch;
            for name in ["Ear_L", "ForeDigits_L", "Paw_FL"] {
                if let Some(idx) = rig.bone_node(name) {
                    self.apply_world_axis_delta(rig, idx, Quat::from_axis_angle(Vec3::X, imp));
                }
            }
        }

        let es = params.ear_scale.clamp(0.78, 1.28);
        if (es - 1.0).abs() > 1e-3 {
            for name in ["Ear_L", "Ear_R"] {
                if let Some(idx) = rig.bone_node(name)
                    && let Some(s) = self.cur_s.get_mut(idx)
                {
                    *s *= es;
                }
            }
        }
    }

    pub fn evaluate_full_pose(
        &mut self,
        rig: &CatRigAsset,
        overlay: &PoseOverlay,
        cat_model: Mat4,
        dt_secs: f32,
    ) -> [[[f32; 4]; 4]; MAX_BONES] {
        self.stage_sample_base(rig);
        self.apply_spine_curve(
            rig,
            overlay.spine_curve_yaw,
            overlay.spine_bank_roll,
            overlay.spine_arch_pitch,
        );
        self.apply_eye_head_aim(
            rig,
            overlay.eye_yaw,
            overlay.eye_pitch,
            overlay.head_yaw,
            overlay.head_pitch,
            overlay.head_roll,
        );
        self.apply_ear_angles(
            rig,
            overlay.ear_left_yaw,
            overlay.ear_left_pitch,
            overlay.ear_right_yaw,
            overlay.ear_right_pitch,
            overlay.ear_flatten,
        );
        self.apply_eyelids_abs(
            rig,
            overlay.eyelid_up_l,
            overlay.eyelid_up_r,
            overlay.eyelid_lo_l,
            overlay.eyelid_lo_r,
        );
        self.apply_tail_chain(
            rig,
            TailChainParams {
                elevation: overlay.tail_elevation,
                sway: overlay.tail_sway,
                curl: overlay.tail_curl,
                tip_flick: overlay.tail_tip_flick,
                tuck: overlay.tail_tuck,
                floor_y: overlay.floor_y,
                cat_root_y: overlay.cat_root_y,
                dt_secs,
            },
        );
        self.apply_breath_and_jaw(
            rig,
            BreathJawParams {
                breath_phase: overlay.breath_phase,
                breath_expand: overlay.breath_expand,
                breath_amp: overlay.breath_amp,
                jaw_open: overlay.jaw_open,
                skin_ripple: overlay.skin_ripple,
                rem_twitch: overlay.rem_twitch,
                ear_scale: overlay.ear_scale,
            },
        );
        self.compute_fk_only(rig);
        self.refresh_contact_points(rig, cat_model);
        self.pack_skin_matrices(rig)
    }

    pub fn compute_skin_matrices(&mut self, rig: &CatRigAsset) -> [[[f32; 4]; 4]; MAX_BONES] {
        self.stage_sample_base(rig);
        self.compute_fk_only(rig);
        self.pack_skin_matrices(rig)
    }

    fn set_local_rot_offset_from_rest(&mut self, rig: &CatRigAsset, idx: usize, local_delta: Quat) {
        let rest_r = rig.nodes.get(idx).map_or(Quat::IDENTITY, |n| n.rotation);
        if let Some(slot) = self.cur_r.get_mut(idx) {
            *slot = quat_normalize_or_id(rest_r * local_delta);
        }
    }

    fn parent_world_rot(&self, rig: &CatRigAsset, idx: usize) -> Quat {
        let mut chain = [0_usize; 32];
        let mut len = 0_usize;
        let mut cur = rig.nodes.get(idx).and_then(|n| n.parent);
        while let Some(p) = cur {
            if len >= chain.len() {
                break;
            }
            if let Some(slot) = chain.get_mut(len) {
                *slot = p;
                len += 1;
            }
            let next = rig.nodes.get(p).and_then(|n| n.parent);
            if next == Some(p) {
                break;
            }
            cur = next;
        }
        let mut q = Quat::IDENTITY;
        for rev_i in (0..len).rev() {
            if let Some(&node_i) = chain.get(rev_i) {
                let r = self.cur_r.get(node_i).copied().unwrap_or(Quat::IDENTITY);
                q = quat_normalize_or_id(q * r);
            }
        }
        q
    }

    fn apply_world_axis_delta(&mut self, rig: &CatRigAsset, idx: usize, world_delta: Quat) {
        let q_parent_w = self.parent_world_rot(rig, idx);
        let q_local = self.cur_r.get(idx).copied().unwrap_or(Quat::IDENTITY);
        let q_bone_w = quat_normalize_or_id(q_parent_w * q_local);
        let q_new_w = quat_normalize_or_id(world_delta * q_bone_w);
        if let Some(slot) = self.cur_r.get_mut(idx) {
            *slot = quat_normalize_or_id(q_parent_w.conjugate() * q_new_w);
        }
    }

    fn compute_fk_only(&mut self, rig: &CatRigAsset) {
        let n = rig.nodes.len();
        self.ensure_capacity(n);
        for i in 0..n {
            let t = self.cur_t.get(i).copied().unwrap_or(Vec3::ZERO);
            let r = self.cur_r.get(i).copied().unwrap_or(Quat::IDENTITY);
            let s = self.cur_s.get(i).copied().unwrap_or(Vec3::ONE);
            if let Some(loc) = self.locals.get_mut(i) {
                *loc = Mat4::from_scale_rotation_translation(s, r, t);
            }
        }
        for &idx in &rig.topo_order {
            let local = self.locals.get(idx).copied().unwrap_or(Mat4::IDENTITY);
            let world = match rig.nodes.get(idx).and_then(|node| node.parent) {
                Some(pidx) if pidx != idx => {
                    let parent_m = self.globals.get(pidx).copied().unwrap_or(Mat4::IDENTITY);
                    parent_m * local
                }
                _ => local,
            };
            if let Some(g) = self.globals.get_mut(idx) {
                *g = world;
            }
        }
    }

    fn refresh_contact_points(&mut self, rig: &CatRigAsset, cat_model: Mat4) {
        let lookup = |candidates: &[&str], fallback: Vec3| -> Vec3 {
            if let Some(node_idx) = rig.first_bone_node(candidates)
                && let Some(m) = self.globals.get(node_idx)
            {
                let world = cat_model * *m;
                return world.w_axis.truncate();
            }
            cat_model.transform_point3(fallback)
        };
        self.last_contact_points = [
            lookup(
                &["ForeDigits_L", "Carpus_L", "Paw_FL"],
                Vec3::new(-0.055, 0.015, 0.13),
            ),
            lookup(
                &["ForeDigits_R", "Carpus_R", "Paw_FR"],
                Vec3::new(0.055, 0.015, 0.13),
            ),
            lookup(
                &["HindDigits_L", "Hock_L", "Paw_BL"],
                Vec3::new(-0.055, 0.015, -0.14),
            ),
            lookup(
                &["HindDigits_R", "Hock_R", "Paw_BR"],
                Vec3::new(0.055, 0.015, -0.14),
            ),
            lookup(
                &["Belly_Pouch", "Spine1", "Pelvis"],
                Vec3::new(0.0, 0.14, 0.0),
            ),
        ];
    }

    fn pack_skin_matrices(&self, rig: &CatRigAsset) -> [[[f32; 4]; 4]; MAX_BONES] {
        let identity = Mat4::IDENTITY.to_cols_array_2d();
        let mut out = [identity; MAX_BONES];
        for (ji, &node_idx) in rig.joint_nodes.iter().enumerate() {
            if ji >= MAX_BONES {
                break;
            }
            let world = self
                .globals
                .get(node_idx)
                .copied()
                .unwrap_or(Mat4::IDENTITY);
            let ibm = rig
                .inverse_bind_mats
                .get(ji)
                .copied()
                .unwrap_or(Mat4::IDENTITY);
            if let Some(slot) = out.get_mut(ji) {
                *slot = (world * ibm).to_cols_array_2d();
            }
        }
        out
    }

    #[must_use]
    pub fn scratch_ptrs(&self) -> (usize, usize, usize, usize, usize) {
        (
            self.cur_t.as_ptr().addr(),
            self.cur_r.as_ptr().addr(),
            self.locals.as_ptr().addr(),
            self.globals.as_ptr().addr(),
            self.inertial_t.as_ptr().addr(),
        )
    }
}

fn is_walk_family(name: &str) -> bool {
    name.starts_with("Walk") || name.starts_with("Trot")
}

#[must_use]
pub fn resolve_clip<'a>(rig: &'a CatRigAsset, requested: &str) -> Option<&'a AnimClip> {
    if let Some(clip) = rig.clips.get(requested) {
        return Some(clip);
    }
    let fallbacks: &[&str] = match requested {
        "Walk" => &["Walk_Plush", "Walk_Cobby", "Walk_Brisk"],
        "Walk_Plush" => &["Walk", "Walk_Cobby", "Walk_Brisk"],
        "Walk_Cobby" => &["Walk_Plush", "Walk", "Walk_Brisk"],
        "Walk_Brisk" | "Trot_Play" => &["Walk_Plush", "Walk", "Walk_Cobby"],
        "Idle_Breathe" => &["Idle_Stand", "Idle_LookAround"],
        "Idle_Stand" | "Idle_LookAround" => &["Idle_LookAround", "Idle_Stand", "Idle_Breathe"],
        "Eat_Drink" => &["Eat_Kibble", "Drink_Lap"],
        "Eat_Kibble" => &["Eat_Drink", "Drink_Lap"],
        "Drink_Lap" => &["Eat_Drink", "Eat_Kibble"],
        "Sit_Loaf" | "Loaf_Rest" => &["Loaf_Rest", "Sit_Loaf", "Sit_Alert"],
        "Sit_Alert" | "Stand_To_Sit" | "Sit_To_Loaf" => &["Sit_Loaf", "Loaf_Rest", "Idle_Stand"],
        "Flop_Melt" | "Sleep_Curl" | "Loaf_To_Sleep" => {
            &["Sleep_Curl", "Flop_Melt", "Loaf_Rest", "Sit_Loaf"]
        }
        "Turn_Left_90" | "Turn_Right_90" | "Turn_Step" => &[
            "Turn_Step",
            "Turn_Left_90",
            "Turn_Right_90",
            "Idle_Stand",
            "Idle_Breathe",
        ],
        "Wake_Stretch" | "Groom_Face" | "Play_Pounce" => &[
            "Happy_Purr",
            "Idle_Stand",
            "Idle_LookAround",
            "Idle_Breathe",
        ],
        _ => &["Idle_Stand", "Idle_LookAround", "Idle_Breathe"],
    };
    for &alt in fallbacks {
        if let Some(clip) = rig.clips.get(alt) {
            return Some(clip);
        }
    }
    rig.clips.values().next()
}

fn find_keyframe_pair(times: &[f32], t: f32) -> (usize, usize, f32) {
    if times.len() <= 1 {
        return (0, 0, 0.0);
    }
    let first = times.first().copied().unwrap_or(0.0);
    if t <= first {
        return (0, 0, 0.0);
    }
    let last_idx = times.len() - 1;
    let last = times.get(last_idx).copied().unwrap_or(first);
    if t >= last {
        return (last_idx, last_idx, 0.0);
    }
    let mut lo = 0_usize;
    let mut hi = last_idx;
    while lo + 1 < hi {
        let mid = usize::midpoint(lo, hi);
        if times.get(mid).copied().unwrap_or(last) <= t {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    let t0 = times.get(lo).copied().unwrap_or(0.0);
    let t1 = times.get(hi).copied().unwrap_or(t0);
    let span = (t1 - t0).max(1e-5);
    let alpha = ((t - t0) / span).clamp(0.0, 1.0);
    (lo, hi, alpha)
}

fn sample_clip(
    clip: &AnimClip,
    raw_time: f32,
    loop_mode: LoopMode,
    out_t: &mut [Vec3],
    out_r: &mut [Quat],
    out_s: &mut [Vec3],
) {
    let sample_t = if clip.duration <= 1e-4 {
        0.0
    } else {
        match loop_mode {
            LoopMode::Loop => raw_time.rem_euclid(clip.duration),
            LoopMode::OnceHoldLast => raw_time.clamp(0.0, clip.duration),
        }
    };
    for ch in &clip.channels {
        let (i0, i1, raw_alpha) = find_keyframe_pair(&ch.times, sample_t);
        let alpha = match ch.interpolation {
            AnimInterpolation::Step => 0.0,
            AnimInterpolation::Linear | AnimInterpolation::CubicSpline => raw_alpha,
        };
        match &ch.values {
            AnimValues::Translations(vals) => {
                if let (Some(&v0), Some(&v1), Some(dst)) =
                    (vals.get(i0), vals.get(i1), out_t.get_mut(ch.node_index))
                {
                    *dst = v0.lerp(v1, alpha);
                }
            }
            AnimValues::Rotations(vals) => {
                if let (Some(&q0), Some(&q1), Some(dst)) =
                    (vals.get(i0), vals.get(i1), out_r.get_mut(ch.node_index))
                {
                    *dst = quat_normalize_or_id(q0.slerp(q1, alpha));
                }
            }
            AnimValues::Scales(vals) => {
                if let (Some(&s0), Some(&s1), Some(dst)) =
                    (vals.get(i0), vals.get(i1), out_s.get_mut(ch.node_index))
                {
                    *dst = s0.lerp(s1, alpha);
                }
            }
            AnimValues::MorphWeights(_) => {}
        }
    }
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use glam::{Mat4, Quat, Vec3};

    use super::{
        BreathJawParams, LoopMode, PoseGraphPlayer, PoseOverlay, TailChainParams, resolve_clip,
        sample_ground_y,
    };
    use crate::assets::{
        AnimChannel, AnimClip, AnimInterpolation, AnimValues, CANONICAL_V4_BONES, CatRigAsset,
        NodeRest, compute_topo_order,
    };

    fn v4_parent_name(name: &str) -> Option<&'static str> {
        match name {
            "Root" => None,
            "Spine1" | "Tail1" => Some("Pelvis"),
            "Spine2" => Some("Spine1"),
            "Spine3" | "Ribcage_Breath" | "Belly_Pouch" => Some("Spine2"),
            "Chest" => Some("Spine3"),
            "Neck1" => Some("Chest"),
            "Neck2" => Some("Neck1"),
            "Head" => Some("Neck2"),
            "Jaw" | "Eye_L" | "Eye_R" | "Eyelid_Up_L" | "Eyelid_Up_R" | "Eyelid_Lo_L"
            | "Eyelid_Lo_R" | "Ear_L" | "Ear_R" => Some("Head"),
            "Tail2" => Some("Tail1"),
            "Tail3" => Some("Tail2"),
            "Tail4" => Some("Tail3"),
            "Tail5" => Some("Tail4"),
            "Tail6" => Some("Tail5"),
            "Tail7" => Some("Tail6"),
            _ => Some("Root"),
        }
    }

    fn build_v4_test_clips(head_idx: usize, lid_idx: usize) -> BTreeMap<String, AnimClip> {
        let mut clips = BTreeMap::new();
        clips.insert(
            "Idle_Stand".to_owned(),
            AnimClip {
                name: "Idle_Stand".to_owned(),
                duration: 1.0,
                channels: vec![
                    AnimChannel {
                        node_index: head_idx,
                        interpolation: AnimInterpolation::Step,
                        times: vec![0.0, 0.5, 1.0],
                        values: AnimValues::Translations(vec![
                            Vec3::new(0.0, 0.06, 0.05),
                            Vec3::new(0.0, 0.16, 0.05),
                            Vec3::new(0.0, 0.26, 0.05),
                        ]),
                    },
                    AnimChannel {
                        node_index: lid_idx,
                        interpolation: AnimInterpolation::Linear,
                        times: vec![0.0, 1.0],
                        values: AnimValues::Rotations(vec![
                            Quat::from_rotation_x(-1.29),
                            Quat::from_rotation_x(-1.29),
                        ]),
                    },
                ],
            },
        );
        clips.insert(
            "Walk_Plush".to_owned(),
            AnimClip {
                name: "Walk_Plush".to_owned(),
                duration: 1.4,
                channels: vec![AnimChannel {
                    node_index: head_idx,
                    interpolation: AnimInterpolation::Linear,
                    times: vec![0.0, 1.4],
                    values: AnimValues::Translations(vec![
                        Vec3::new(0.0, 0.06, 0.05),
                        Vec3::new(0.0, 0.10, 0.05),
                    ]),
                }],
            },
        );
        clips.insert(
            "Wake_Stretch".to_owned(),
            AnimClip {
                name: "Wake_Stretch".to_owned(),
                duration: 0.8,
                channels: vec![AnimChannel {
                    node_index: head_idx,
                    interpolation: AnimInterpolation::Linear,
                    times: vec![0.0, 0.8],
                    values: AnimValues::Translations(vec![
                        Vec3::new(0.0, 0.06, 0.05),
                        Vec3::new(0.0, 0.22, 0.05),
                    ]),
                }],
            },
        );
        clips
    }

    fn build_v4_test_rig() -> CatRigAsset {
        let mut nodes = Vec::new();
        let mut bone_map = BTreeMap::new();
        for (i, &name) in CANONICAL_V4_BONES.iter().enumerate() {
            bone_map.insert(name.to_owned(), i);
        }
        for &name in &CANONICAL_V4_BONES {
            let parent = v4_parent_name(name).and_then(|p| bone_map.get(p).copied());
            let translation = match name {
                "Root" => Vec3::new(0.0, 0.22, 0.0),
                "Tail1" => Vec3::new(0.0, -0.02, -0.14),
                "Tail2" | "Tail3" | "Tail4" | "Tail5" | "Tail6" | "Tail7" => {
                    Vec3::new(0.0, -0.04, -0.04)
                }
                "Neck2" => Vec3::new(0.0, 0.05, 0.04),
                "Head" => Vec3::new(0.0, 0.06, 0.05),
                _ => Vec3::new(0.0, 0.02, 0.02),
            };
            let rotation = if name == "Neck2" {
                Quat::from_rotation_x(0.99)
            } else {
                Quat::IDENTITY
            };
            nodes.push(NodeRest {
                name: name.to_owned(),
                parent,
                translation,
                rotation,
                scale: Vec3::ONE,
            });
        }

        let topo_order = compute_topo_order(&nodes);
        let joint_nodes: Vec<usize> = (0..nodes.len()).collect();
        let inverse_bind_mats = vec![Mat4::IDENTITY; nodes.len()];
        let head_idx = bone_map.get("Head").copied().unwrap_or(0);
        let lid_idx = bone_map.get("Eyelid_Up_L").copied().unwrap_or(0);
        let clips = build_v4_test_clips(head_idx, lid_idx);

        CatRigAsset {
            submeshes: Vec::new(),
            nodes,
            bone_map,
            topo_order,
            joint_nodes,
            inverse_bind_mats,
            clips,
        }
    }

    fn build_v2_test_rig() -> CatRigAsset {
        let mut nodes = Vec::new();
        let mut bone_map = BTreeMap::new();
        for (i, name) in ["Root", "Head", "Eyelid_L", "Eyelid_R"].iter().enumerate() {
            bone_map.insert((*name).to_owned(), i);
            nodes.push(NodeRest {
                name: (*name).to_owned(),
                parent: if i == 0 { None } else { Some(0) },
                translation: Vec3::ZERO,
                rotation: Quat::IDENTITY,
                scale: Vec3::ONE,
            });
        }
        let mut clips = BTreeMap::new();
        for clip_name in ["Idle_Breathe", "Walk", "Eat_Drink", "Sit_Loaf", "Flop_Melt"] {
            clips.insert(
                clip_name.to_owned(),
                AnimClip {
                    name: clip_name.to_owned(),
                    duration: 1.0,
                    channels: Vec::new(),
                },
            );
        }
        CatRigAsset {
            submeshes: Vec::new(),
            topo_order: compute_topo_order(&nodes),
            joint_nodes: vec![0, 1, 2, 3],
            inverse_bind_mats: vec![Mat4::IDENTITY; 4],
            nodes,
            bone_map,
            clips,
        }
    }

    #[test]
    fn zero_per_frame_allocations_after_warmup() {
        let rig = build_v4_test_rig();
        let mut player = PoseGraphPlayer::new("Idle_Stand");
        let overlay = PoseOverlay::default();
        let _ = player.evaluate_full_pose(&rig, &overlay, Mat4::IDENTITY, 1.0 / 60.0);
        let ptrs_before = player.scratch_ptrs();

        for frame in 0..120_u32 {
            if frame == 30 {
                player.transition_to("Walk_Plush", 0.25);
            } else if frame == 60 {
                player.transition_to("Idle_Stand", 0.25);
            }
            player.advance(1.0 / 60.0);
            let _ = player.evaluate_full_pose(&rig, &overlay, Mat4::IDENTITY, 1.0 / 60.0);
        }
        assert_eq!(
            player.scratch_ptrs(),
            ptrs_before,
            "PoseGraphPlayer must never reallocate scratch Vec buffers during per-frame evaluation"
        );
    }

    #[test]
    fn prev_time_preserves_outgoing_speed_scale_and_oneshot_clamps() {
        let rig = build_v4_test_rig();
        let mut player = PoseGraphPlayer::new("Walk_Plush");
        player.set_speed_scale(1.8);
        player.advance(0.25);
        let time_before_switch = player.current_time();
        assert!((time_before_switch - 0.45).abs() < 1e-5);

        player.transition_to("Idle_Stand", 0.30);
        player.set_speed_scale(1.0);
        assert!((player.prev_speed_scale() - 1.8).abs() < 1e-5);
        player.advance(0.10);
        assert!(
            (player.prev_time() - (time_before_switch + 0.18)).abs() < 1e-5,
            "prev_time must advance by outgoing speed_scale (1.8x), not 1.0x"
        );

        player.transition_to_ex("Wake_Stretch", 0.10, LoopMode::OnceHoldLast);
        player.advance(5.0);
        player.stage_sample_base(&rig);
        let head_idx = rig.bone_node("Head").unwrap_or(0);
        let head_y = player.cur_t.get(head_idx).map_or(0.0, |v| v.y);
        assert!(
            (head_y - 0.22).abs() < 1e-3,
            "OnceHoldLast clip must hold its final keyframe (0.22) instead of looping"
        );
    }

    #[test]
    fn step_interpolation_holds_keyframe_until_next_boundary() {
        let rig = build_v4_test_rig();
        let mut player = PoseGraphPlayer::new("Idle_Stand");
        player.advance(0.42);
        player.stage_sample_base(&rig);
        let head_idx = rig.bone_node("Head").unwrap_or(0);
        let y_before = player.cur_t.get(head_idx).map_or(0.0, |v| v.y);
        assert!(
            (y_before - 0.06).abs() < 1e-5,
            "STEP channel at t=0.42 must hold k0=0.06, got {y_before}"
        );

        player.advance(0.20);
        player.stage_sample_base(&rig);
        let y_after = player.cur_t.get(head_idx).map_or(0.0, |v| v.y);
        assert!(
            (y_after - 0.16).abs() < 1e-5,
            "STEP channel at t=0.62 must jump to k1=0.16, got {y_after}"
        );
    }

    #[test]
    fn eyelids_abs_never_double_stacks_over_baked_closed_clip() {
        let rig = build_v4_test_rig();
        let mut player = PoseGraphPlayer::new("Idle_Stand");
        player.stage_sample_base(&rig);
        player.apply_eyelids_abs(&rig, -2.5, -1.18, 0.9, 0.35);

        let lid_idx = rig.bone_node("Eyelid_Up_L").unwrap_or(0);
        let rot = player.cur_r.get(lid_idx).copied().unwrap_or(Quat::IDENTITY);
        let angle = 2.0 * rot.w.abs().clamp(0.0, 1.0).acos();
        assert!(
            angle <= 1.26,
            "absolute eyelid clamp must prevent double-blink inversion (got {angle} rad)"
        );

        let lo_idx = rig.bone_node("Eyelid_Lo_L").unwrap_or(0);
        let lo_rot = player.cur_r.get(lo_idx).copied().unwrap_or(Quat::IDENTITY);
        let lo_angle = 2.0 * lo_rot.w.abs().clamp(0.0, 1.0).acos();
        assert!(
            lo_angle <= 0.51,
            "lower eyelid must remain bounded (got {lo_angle} rad)"
        );
    }

    #[test]
    fn world_axis_head_aim_introduces_zero_roll_on_pitched_neck() {
        let rig = build_v4_test_rig();
        let mut player = PoseGraphPlayer::new("Idle_Stand");
        player.stage_sample_base(&rig);
        player.apply_eye_head_aim(&rig, 0.0, 0.0, 0.60, 0.0, 0.0);
        player.compute_fk_only(&rig);

        let head_idx = rig.bone_node("Head").unwrap_or(0);
        let head_m = player
            .globals
            .get(head_idx)
            .copied()
            .unwrap_or(Mat4::IDENTITY);
        let head_right = head_m.x_axis.truncate().normalize_or_zero();
        assert!(
            head_right.y.abs() < 1e-3,
            "pure yaw aim must not tilt head right-axis vertically (y={})",
            head_right.y
        );
    }

    #[test]
    fn tail_chain_respects_floor_clamp_and_breath_jaw_moves_bones() {
        let rig = build_v4_test_rig();
        let mut player = PoseGraphPlayer::new("Idle_Stand");
        player.stage_sample_base(&rig);
        player.apply_tail_chain(
            &rig,
            TailChainParams {
                elevation: 0.0,
                sway: 0.6,
                curl: 0.0,
                tip_flick: 0.45,
                tuck: 1.0,
                floor_y: 0.011,
                cat_root_y: 0.011,
                dt_secs: 1.0 / 60.0,
            },
        );
        player.compute_fk_only(&rig);
        let tail7 = rig.bone_node("Tail7").unwrap_or(0);
        let tip_y = 0.011 + player.globals.get(tail7).map_or(0.0, |m| m.w_axis.y);
        assert!(
            tip_y >= 0.015,
            "tail tip must stay clamped above floor (got {tip_y})"
        );

        player.apply_breath_and_jaw(
            &rig,
            BreathJawParams {
                breath_phase: 0.25,
                breath_expand: 0.95,
                breath_amp: 1.0,
                jaw_open: 0.75,
                skin_ripple: 0.5,
                rem_twitch: 0.4,
                ear_scale: 1.12,
            },
        );
        let rib_idx = rig.bone_node("Ribcage_Breath").unwrap_or(0);
        let rib_scale_x = player.cur_s.get(rib_idx).map_or(1.0, |s| s.x);
        assert!(
            rib_scale_x > 1.01,
            "breath_expand=0.95 must expand Ribcage_Breath (got {rib_scale_x})"
        );
        let jaw_idx = rig.bone_node("Jaw").unwrap_or(0);
        let jaw_rot = player.cur_r.get(jaw_idx).copied().unwrap_or(Quat::IDENTITY);
        assert!(
            (jaw_rot.w - 1.0).abs() > 1e-3,
            "jaw_open must rotate Jaw bone"
        );
    }

    #[test]
    fn ground_height_and_v2_v4_clip_resolution_are_backward_compatible() {
        assert!((sample_ground_y(0.0, 0.04) - 0.011).abs() < 1e-6);
        assert!(sample_ground_y(0.95, 0.04).abs() < 1e-6);
        let rim = sample_ground_y(0.74, 0.04);
        assert!(rim > 0.0 && rim < 0.011);

        let v2 = build_v2_test_rig();
        let v4 = build_v4_test_rig();
        assert_eq!(
            resolve_clip(&v2, "Walk_Plush").map(|c| c.name.as_str()),
            Some("Walk")
        );
        assert_eq!(
            resolve_clip(&v2, "Idle_Stand").map(|c| c.name.as_str()),
            Some("Idle_Breathe")
        );
        assert_eq!(
            resolve_clip(&v4, "Walk").map(|c| c.name.as_str()),
            Some("Walk_Plush")
        );
        assert_eq!(
            resolve_clip(&v4, "Idle_Breathe").map(|c| c.name.as_str()),
            Some("Idle_Stand")
        );
    }
}
