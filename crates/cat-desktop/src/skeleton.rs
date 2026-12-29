use glam::{Mat4, Quat, Vec3};

use crate::assets::{AnimClip, AnimValues, CatRigAsset, MAX_BONES};

#[derive(Debug, Clone)]
pub struct SkeletonPlayer {
    current_clip: String,
    previous_clip: Option<String>,
    time: f32,
    prev_time: f32,
    blend_alpha: f32,
    blend_duration: f32,
    speed_scale: f32,
}

impl SkeletonPlayer {
    #[must_use]
    pub fn new(initial_clip: &str) -> Self {
        Self {
            current_clip: initial_clip.to_owned(),
            previous_clip: None,
            time: 0.0,
            prev_time: 0.0,
            blend_alpha: 1.0,
            blend_duration: 0.30,
            speed_scale: 1.0,
        }
    }

    pub fn set_speed_scale(&mut self, scale: f32) {
        self.speed_scale = if scale.is_finite() {
            scale.clamp(0.25, 2.5)
        } else {
            1.0
        };
    }

    pub fn transition_to(&mut self, clip_name: &str, fade_secs: f32) {
        if self.current_clip == clip_name {
            return;
        }
        self.previous_clip = Some(self.current_clip.clone());
        self.prev_time = self.time;
        clip_name.clone_into(&mut self.current_clip);
        self.time = 0.0;
        self.blend_duration = fade_secs.max(0.02);
        self.blend_alpha = 0.0;
    }

    pub fn advance(&mut self, dt_secs: f32) {
        if !dt_secs.is_finite() || dt_secs <= 0.0 {
            return;
        }
        self.time = (self.time + dt_secs * self.speed_scale).rem_euclid(3600.0);
        self.prev_time = (self.prev_time + dt_secs).rem_euclid(3600.0);
        if self.blend_alpha < 1.0 {
            self.blend_alpha = (self.blend_alpha + dt_secs / self.blend_duration).min(1.0);
            if self.blend_alpha >= 1.0 {
                self.previous_clip = None;
            }
        }
    }

    #[must_use]
    pub fn active_clip(&self) -> &str {
        &self.current_clip
    }

    #[must_use]
    pub fn compute_skin_matrices(&self, rig: &CatRigAsset) -> [[[f32; 4]; 4]; MAX_BONES] {
        let mut cur_t: Vec<Vec3> = rig.nodes.iter().map(|n| n.translation).collect();
        let mut cur_r: Vec<Quat> = rig.nodes.iter().map(|n| n.rotation).collect();
        let mut cur_s: Vec<Vec3> = rig.nodes.iter().map(|n| n.scale).collect();

        if let Some(clip) = rig.clips.get(&self.current_clip) {
            sample_clip(clip, self.time, &mut cur_t, &mut cur_r, &mut cur_s);
        }

        if let Some(prev_name) = self.previous_clip.as_deref()
            && self.blend_alpha < 0.999
            && let Some(prev_clip) = rig.clips.get(prev_name)
        {
            let mut prev_t: Vec<Vec3> = rig.nodes.iter().map(|n| n.translation).collect();
            let mut prev_r: Vec<Quat> = rig.nodes.iter().map(|n| n.rotation).collect();
            let mut prev_s: Vec<Vec3> = rig.nodes.iter().map(|n| n.scale).collect();
            sample_clip(
                prev_clip,
                self.prev_time,
                &mut prev_t,
                &mut prev_r,
                &mut prev_s,
            );
            let a = self.blend_alpha;
            for idx in 0..rig.nodes.len() {
                if let (Some(ct), Some(pt)) = (cur_t.get_mut(idx), prev_t.get(idx)) {
                    *ct = pt.lerp(*ct, a);
                }
                if let (Some(cr), Some(pr)) = (cur_r.get_mut(idx), prev_r.get(idx)) {
                    *cr = pr.slerp(*cr, a).normalize();
                }
                if let (Some(cs), Some(ps)) = (cur_s.get_mut(idx), prev_s.get(idx)) {
                    *cs = ps.lerp(*cs, a);
                }
            }
        }

        let mut locals = Vec::with_capacity(rig.nodes.len());
        for idx in 0..rig.nodes.len() {
            let t = cur_t.get(idx).copied().unwrap_or(Vec3::ZERO);
            let r = cur_r.get(idx).copied().unwrap_or(Quat::IDENTITY);
            let s = cur_s.get(idx).copied().unwrap_or(Vec3::ONE);
            locals.push(Mat4::from_scale_rotation_translation(s, r, t));
        }

        let mut globals = vec![Mat4::IDENTITY; rig.nodes.len()];
        let mut states = vec![0_u8; rig.nodes.len()];
        for idx in 0..rig.nodes.len() {
            compute_world_matrix(idx, rig, &locals, &mut globals, &mut states);
        }

        let identity = Mat4::IDENTITY.to_cols_array_2d();
        let mut out = [identity; MAX_BONES];
        for (ji, &node_idx) in rig.joint_nodes.iter().enumerate() {
            if ji >= MAX_BONES {
                break;
            }
            let world = globals.get(node_idx).copied().unwrap_or(Mat4::IDENTITY);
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
}

fn compute_world_matrix(
    idx: usize,
    rig: &CatRigAsset,
    locals: &[Mat4],
    globals: &mut [Mat4],
    states: &mut [u8],
) -> Mat4 {
    match states.get(idx).copied().unwrap_or(2) {
        2 => return globals.get(idx).copied().unwrap_or(Mat4::IDENTITY),
        1 => return locals.get(idx).copied().unwrap_or(Mat4::IDENTITY),
        _ => {}
    }
    if let Some(s) = states.get_mut(idx) {
        *s = 1;
    }
    let local = locals.get(idx).copied().unwrap_or(Mat4::IDENTITY);
    let world = match rig.nodes.get(idx).and_then(|n| n.parent) {
        Some(pidx) if pidx != idx => {
            let parent_m = compute_world_matrix(pidx, rig, locals, globals, states);
            parent_m * local
        }
        _ => local,
    };
    if let Some(g) = globals.get_mut(idx) {
        *g = world;
    }
    if let Some(s) = states.get_mut(idx) {
        *s = 2;
    }
    world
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
    out_t: &mut [Vec3],
    out_r: &mut [Quat],
    out_s: &mut [Vec3],
) {
    let wrapped = if clip.duration > 1e-4 {
        raw_time.rem_euclid(clip.duration)
    } else {
        0.0
    };
    for ch in &clip.channels {
        let (i0, i1, alpha) = find_keyframe_pair(&ch.times, wrapped);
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
                    *dst = q0.slerp(q1, alpha).normalize();
                }
            }
            AnimValues::Scales(vals) => {
                if let (Some(&s0), Some(&s1), Some(dst)) =
                    (vals.get(i0), vals.get(i1), out_s.get_mut(ch.node_index))
                {
                    *dst = s0.lerp(s1, alpha);
                }
            }
        }
    }
}
