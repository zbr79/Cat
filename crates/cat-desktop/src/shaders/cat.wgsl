struct FrameUniform {
    view_proj: mat4x4<f32>,
    light_view_proj: mat4x4<f32>,
    camera_pos: vec4<f32>,
    sun_dir: vec4<f32>,
    sun_color: vec4<f32>,
    sky_color: vec4<f32>,
    ground_color: vec4<f32>,
    rim_dir: vec4<f32>,
    rim_color: vec4<f32>,
    lamp_pos_intensity: vec4<f32>,
    exposure_and_sunbeam: vec4<f32>,
    sunbeam_size_and_lux: vec4<f32>,
    contact_paws: array<vec4<f32>, 5>,
};

struct CatModelUniform {
    model: mat4x4<f32>,
    tint_roughness: vec4<f32>,
    fur_params: vec4<f32>,
    fur_motion_world: vec4<f32>,
    eye_and_bio: vec4<f32>,
    breed_optics: vec4<f32>,
};

struct BoneMatrices {
    mats: array<mat4x4<f32>, 64>,
};

@group(0) @binding(0) var<uniform> u_frame: FrameUniform;
@group(0) @binding(1) var t_shadow: texture_depth_2d;
@group(0) @binding(2) var s_shadow: sampler_comparison;
@group(1) @binding(0) var<uniform> u_bones: BoneMatrices;
@group(2) @binding(0) var<uniform> u_cat: CatModelUniform;
@group(2) @binding(1) var t_albedo: texture_2d<f32>;
@group(2) @binding(2) var t_normal: texture_2d<f32>;
@group(2) @binding(3) var t_flow_len: texture_2d<f32>;
@group(2) @binding(4) var t_root_ao: texture_2d<f32>;
@group(2) @binding(5) var t_fur_cards: texture_2d<f32>;
@group(2) @binding(6) var s_linear: sampler;
@group(2) @binding(7) var s_clamp: sampler;

struct CatVertexIn {
    @location(0) position: vec3<f32>,
    @location(1) normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) uv1: vec2<f32>,
    @location(4) fur_attr: vec3<f32>,
    @location(5) card_zone: vec3<f32>,
    @location(6) joints: vec4<u32>,
    @location(7) weights: vec4<f32>,
};

struct CatVertexOut {
    @builtin(position) clip_pos: vec4<f32>,
    @location(0) world_pos: vec3<f32>,
    @location(1) world_normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) uv1: vec2<f32>,
    @location(4) fur_attr: vec3<f32>,
    @location(5) card_zone: vec3<f32>,
    @location(6) light_clip: vec4<f32>,
    @location(7) eye_local_pos: vec3<f32>,
};

const MODE_BODY: f32 = 0.0;
const MODE_IRIS: f32 = 1.0;
const MODE_CORNEA: f32 = 2.0;
const MODE_EYELID: f32 = 3.0;
const MODE_EYERIM: f32 = 4.0;
const MODE_WHISKERS: f32 = 5.0;
const MODE_FURCARDS: f32 = 6.0;

const LINEAR_SRGB_TO_REC2020 = mat3x3<f32>(
    vec3<f32>(0.6274, 0.0691, 0.0164),
    vec3<f32>(0.3293, 0.9195, 0.0880),
    vec3<f32>(0.0433, 0.0113, 0.8956),
);
const LINEAR_REC2020_TO_SRGB = mat3x3<f32>(
    vec3<f32>( 1.6605, -0.1246, -0.0182),
    vec3<f32>(-0.5876,  1.1329, -0.1006),
    vec3<f32>(-0.0728, -0.0083,  1.1187),
);
const AGX_INSET = mat3x3<f32>(
    vec3<f32>(0.856627153315983,  0.137318972929847,  0.11189821299995),
    vec3<f32>(0.0951212405381588, 0.761241990602591,  0.0767994186031903),
    vec3<f32>(0.0482516061458583, 0.101439036467562,  0.811302368396859),
);
const AGX_OUTSET = mat3x3<f32>(
    vec3<f32>( 1.1271005818144368, -0.1413297634984383,  -0.14132976349843826),
    vec3<f32>(-0.11060664309660323, 1.157823702216272,   -0.11060664309660294),
    vec3<f32>(-0.016493938717834573,-0.016493938717834257, 1.2519364065950405),
);

const POISSON_12 = array<vec2<f32>, 12>(
    vec2<f32>(-0.326, -0.406),
    vec2<f32>(-0.840, -0.074),
    vec2<f32>(-0.696,  0.457),
    vec2<f32>(-0.203,  0.621),
    vec2<f32>( 0.962, -0.195),
    vec2<f32>( 0.473, -0.480),
    vec2<f32>( 0.519,  0.767),
    vec2<f32>( 0.185, -0.893),
    vec2<f32>( 0.507,  0.064),
    vec2<f32>( 0.896,  0.412),
    vec2<f32>(-0.322, -0.933),
    vec2<f32>(-0.792, -0.598),
);

fn compute_skin(v: CatVertexIn) -> mat4x4<f32> {
    let w = v.weights;
    return u_bones.mats[v.joints.x] * w.x
         + u_bones.mats[v.joints.y] * w.y
         + u_bones.mats[v.joints.z] * w.z
         + u_bones.mats[v.joints.w] * w.w;
}

@vertex
fn vs_cat(v: CatVertexIn) -> CatVertexOut {
    var out: CatVertexOut;
    let skin = compute_skin(v);
    var local_pos = v.position;
    let mode = u_cat.fur_params.z;
    if (abs(mode - MODE_WHISKERS) < 0.5) {
        let whisker_spread = u_cat.eye_and_bio.w;
        local_pos.z = local_pos.z + abs(local_pos.x) * whisker_spread * 0.22;
    }

    let skinned_pos = (skin * vec4<f32>(local_pos, 1.0)).xyz;
    let skinned_nrm = normalize((skin * vec4<f32>(v.normal, 0.0)).xyz);

    let shell_h = u_cat.fur_params.x;
    let fur_scale = u_cat.fur_params.y;
    let time_s = u_cat.fur_params.w;
    let fur_len = clamp(v.fur_attr.x, 0.0, 1.0);
    let tail_puff = clamp(u_cat.fur_motion_world.w, 0.0, 1.0);
    let skin_ripple = clamp(u_cat.eye_and_bio.z, 0.0, 1.0);

    var wp = (u_cat.model * vec4<f32>(skinned_pos, 1.0)).xyz;
    let wn = normalize((u_cat.model * vec4<f32>(skinned_nrm, 0.0)).xyz);

    if (skin_ripple > 0.01 && abs(mode - MODE_BODY) < 0.5) {
        let dorsal = smoothstep(0.35, 0.85, wn.y);
        let wave = sin(time_s * 34.0 + v.uv.y * 24.0) * 0.0022 * skin_ripple * dorsal;
        wp = wp + wn * wave;
    }

    let tail_weight_boost = 1.0 + tail_puff * 1.15 * v.card_zone.z;
    if (shell_h > 0.001) {
        let ear_velvet = 1.0 - smoothstep(0.02, 0.16, clamp(v.fur_attr.y, 0.0, 1.0)) * 0.96;
        let max_h = 0.0132 * fur_scale * fur_len * tail_weight_boost * ear_velvet;
        let g_world = vec3<f32>(0.0, -0.26 * shell_h, 0.0);
        let inertia_w = u_cat.fur_motion_world.xyz * (shell_h * shell_h);
        let breeze = vec3<f32>(sin(time_s * 3.1 + v.uv.x * 12.0) * 0.015, 0.0, 0.0)
            * length(u_cat.fur_motion_world.xyz) * (shell_h * shell_h);
        let sway = g_world + inertia_w + breeze;
        let sway_tan = sway - wn * dot(sway, wn);
        let raw_dir = wn + sway_tan;
        let final_dir = raw_dir / max(length(raw_dir), 1e-4);
        wp = wp + final_dir * (shell_h * max_h);
        wp.y = max(wp.y, u_frame.sunbeam_size_and_lux.w + 0.0005);
    } else if (abs(mode - MODE_FURCARDS) < 0.5) {
        let tip = clamp(1.0 - v.uv.y, 0.0, 1.0);
        let sway = vec3<f32>(0.0, -0.0024, 0.0) + u_cat.fur_motion_world.xyz * 0.0045;
        let sway_tan = sway - wn * dot(sway, wn);
        wp = wp + sway_tan * (tip * tip * fur_scale);
        wp.y = max(wp.y, u_frame.sunbeam_size_and_lux.w + 0.0005);
    }

    out.world_pos = wp;
    out.world_normal = wn;
    out.uv = v.uv;
    out.uv1 = v.uv1;
    out.fur_attr = v.fur_attr;
    out.card_zone = v.card_zone;
    out.clip_pos = u_frame.view_proj * vec4<f32>(wp, 1.0);
    out.light_clip = u_frame.light_view_proj * vec4<f32>(wp, 1.0);
    out.eye_local_pos = v.position;
    return out;
}

fn agx_default_contrast(x: vec3<f32>) -> vec3<f32> {
    let x2 = x * x;
    let x4 = x2 * x2;
    return 15.5 * x4 * x2
         - 40.14 * x4 * x
         + 31.96 * x4
         - 6.868 * x2 * x
         + 0.4298 * x2
         + 0.1191 * x
         - vec3<f32>(0.00232);
}

fn agx_tonemap(linear_srgb: vec3<f32>, exposure: f32) -> vec3<f32> {
    let min_ev: f32 = -12.47393;
    let max_ev: f32 = 4.026069;
    var c = max(linear_srgb * exposure, vec3<f32>(0.0));
    c = LINEAR_SRGB_TO_REC2020 * c;
    c = AGX_INSET * c;
    c = max(c, vec3<f32>(1e-10));
    c = clamp((log2(c) - vec3<f32>(min_ev)) / (max_ev - min_ev), vec3<f32>(0.0), vec3<f32>(1.0));
    c = agx_default_contrast(c);
    c = AGX_OUTSET * c;
    c = pow(max(c, vec3<f32>(0.0)), vec3<f32>(2.2));
    var v = pow(max(c, vec3<f32>(0.0)), vec3<f32>(1.22));
    let luma = dot(v, vec3<f32>(0.2126, 0.7152, 0.0722));
    v = clamp(vec3<f32>(luma) + 1.20 * (v - vec3<f32>(luma)), vec3<f32>(0.0), vec3<f32>(1.0));
    return clamp(LINEAR_REC2020_TO_SRGB * v, vec3<f32>(0.0), vec3<f32>(1.0));
}

fn ign_angle(frag_xy: vec2<f32>) -> f32 {
    let n = fract(52.9829189 * fract(dot(frag_xy, vec2<f32>(0.06711056, 0.00583715))));
    return n * 6.2831853;
}

fn sample_shadow_pcf(light_clip: vec4<f32>, n_dot_l: f32, frag_xy: vec2<f32>) -> f32 {
    let proj = light_clip.xyz / max(light_clip.w, 0.0001);
    let uv = vec2<f32>(proj.x * 0.5 + 0.5, 0.5 - proj.y * 0.5);
    let border = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
    let in_bounds = border > 0.005 && proj.z >= 0.0 && proj.z <= 1.0;
    let edge_fade = smoothstep(0.005, 0.055, border);
    let bias = max(0.00055 * (1.0 - n_dot_l), 0.00015);
    let depth = clamp(proj.z - bias, 0.0, 1.0);
    let texel = 1.45 / 2048.0;
    let ang = ign_angle(frag_xy);
    let ca = cos(ang);
    let sa = sin(ang);
    var acc = 0.0;
    var poisson = POISSON_12;
    for (var i = 0; i < 12; i = i + 1) {
        let p = poisson[i];
        let rot_p = vec2<f32>(p.x * ca - p.y * sa, p.x * sa + p.y * ca);
        let sample_uv = clamp(uv + rot_p * texel, vec2<f32>(0.0), vec2<f32>(1.0));
        acc = acc + textureSampleCompareLevel(t_shadow, s_shadow, sample_uv, depth);
    }
    return select(1.0, mix(1.0, acc / 12.0, edge_fade), in_bounds);
}

fn window_rect_mask(dir: vec3<f32>, center_dir: vec3<f32>, half_size: vec2<f32>, blur: f32, with_mullions: bool) -> f32 {
    let fwd = normalize(center_dir);
    let up_ref = select(vec3<f32>(0.0, 1.0, 0.0), vec3<f32>(1.0, 0.0, 0.0), abs(fwd.y) > 0.95);
    let right = normalize(cross(up_ref, fwd));
    let up = cross(fwd, right);
    let facing = dot(dir, fwd);
    if (facing <= 0.15) {
        return 0.0;
    }
    let proj = vec2<f32>(dot(dir, right), dot(dir, up)) / max(facing, 0.15);
    let edge_x = 1.0 - smoothstep(half_size.x - blur, half_size.x + blur, abs(proj.x));
    let edge_y = 1.0 - smoothstep(half_size.y - blur, half_size.y + blur, abs(proj.y));
    var mask = edge_x * edge_y;
    if (with_mullions && mask > 0.001) {
        let bar_w = 0.022 + blur * 0.35;
        let v_bar = smoothstep(bar_w * 0.5, bar_w * 1.4, abs(proj.x));
        let h_bar = smoothstep(bar_w * 0.5, bar_w * 1.4, abs(proj.y));
        mask = mask * mix(0.18, 1.0, v_bar * h_bar);
    }
    return mask;
}

fn sample_room_window_ibl(dir: vec3<f32>, roughness: f32) -> vec3<f32> {
    let d = normalize(dir);
    let blur = clamp(roughness * 0.45 + 0.018, 0.018, 0.55);

    let floor_col = u_frame.ground_color.rgb * 0.24;
    let wall_col = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, 0.45) * 0.14;
    let ceil_col = u_frame.sky_color.rgb * 0.18;
    var env = mix(floor_col, wall_col, smoothstep(-0.18, 0.08, d.y));
    env = mix(env, ceil_col, smoothstep(0.32, 0.85, d.y));

    let key_win_dir = normalize(u_frame.sun_dir.xyz * vec3<f32>(1.0, 0.82, 1.0) + vec3<f32>(0.0, 0.18, 0.0));
    let win1 = window_rect_mask(d, key_win_dir, vec2<f32>(0.34, 0.44), blur, true);
    let win1_col = (u_frame.sun_color.rgb * 0.72 + u_frame.sky_color.rgb * 0.55) * 3.8;

    let fill_win_dir = normalize(vec3<f32>(-key_win_dir.x, 0.42, 0.72));
    let win2 = window_rect_mask(d, fill_win_dir, vec2<f32>(0.42, 0.30), blur * 1.6, false);
    let win2_col = u_frame.sky_color.rgb * 1.25;

    let back_win_dir = normalize(vec3<f32>(-0.20, 0.45, -0.88));
    let win3 = window_rect_mask(d, back_win_dir, vec2<f32>(0.45, 0.36), blur * 1.2, true);
    let win3_col = (u_frame.rim_color.rgb * 0.60 + u_frame.sky_color.rgb * 0.45) * 1.65;

    let lamp_dir = normalize(vec3<f32>(-0.76, 0.44, -0.48));
    let lamp_spot = pow(max(dot(d, lamp_dir), 0.0), mix(48.0, 6.0, roughness));
    let lamp_col = vec3<f32>(1.0, 0.74, 0.40) * u_frame.lamp_pos_intensity.w * 0.95;

    return env + win1_col * win1 + win2_col * win2 + win3_col * win3 + lamp_col * lamp_spot;
}

fn hash21(p: vec2<f32>) -> f32 {
    var p3 = fract(vec3<f32>(p.x, p.y, p.x) * 0.1031);
    p3 = p3 + dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

fn hash22(p: vec2<f32>) -> vec2<f32> {
    let n = vec2<f32>(dot(p, vec2<f32>(127.1, 311.7)), dot(p, vec2<f32>(269.5, 183.3)));
    return fract(sin(n) * 43758.5453);
}

fn cobblestone_nose(uv: vec2<f32>) -> vec3<f32> {
    let p = uv * 190.0;
    let i_p = floor(p);
    let f_p = fract(p);
    var d1 = 8.0;
    var d2 = 8.0;
    var best_off = vec2<f32>(0.0);
    for (var y = -1; y <= 1; y = y + 1) {
        for (var x = -1; x <= 1; x = x + 1) {
            let g = vec2<f32>(f32(x), f32(y));
            let o = hash22(i_p + g) * 0.78 + vec2<f32>(0.11);
            let r = g + o - f_p;
            let dist = dot(r, r);
            if (dist < d1) {
                d2 = d1;
                d1 = dist;
                best_off = r;
            } else if (dist < d2) {
                d2 = dist;
            }
        }
    }
    let edge = clamp((sqrt(d2) - sqrt(d1)) * 2.4, 0.0, 1.0);
    let dome_h = pow(edge, 0.55);
    let grad = clamp(-best_off * 2.1, vec2<f32>(-1.0), vec2<f32>(1.0)) * dome_h;
    return vec3<f32>(grad.x, grad.y, dome_h);
}

fn eval_feline_thin_sss(
    n: vec3<f32>,
    v: vec3<f32>,
    l: vec3<f32>,
    light_color: vec3<f32>,
    key_shadow: f32,
    inv_thickness: f32,
    melanin_atten: f32,
) -> vec3<f32> {
    if (inv_thickness < 0.01) {
        return vec3<f32>(0.0);
    }
    let sss_tint = vec3<f32>(0.74, 0.44, 0.36);
    let h_t = normalize(l + n * 0.28);
    let v_dot_neg_h = clamp(dot(v, -h_t), 1e-4, 1.0);
    let back_trans = pow(v_dot_neg_h, 4.5) * 0.34 * inv_thickness * mix(0.35, 1.0, key_shadow);
    return light_color * sss_tint * back_trans * melanin_atten;
}

fn feline_pupil_sdf(p: vec2<f32>, dilation: f32) -> vec2<f32> {
    let d = clamp(dilation, 0.0, 1.0);
    let w = mix(0.035, 0.74, pow(d, 1.18));
    let h = mix(0.76, 0.74, d) - 0.20 * sin(d * 3.1415926);
    let pinch = mix(0.82, 0.0, smoothstep(0.0, 0.82, d));
    let ny = clamp(abs(p.y) / h, 0.0, 1.0);
    let round_cap = sqrt(max(1.0 - ny * ny, 0.0));
    let slit_cap = pow(max(1.0 - pow(ny, 1.65), 0.0), 1.0 + 0.55 * pinch);
    let half_w = w * mix(round_cap, slit_cap, pinch);
    let sd = select(length(vec2<f32>(abs(p.x), abs(p.y) - h)), abs(p.x) - half_w, abs(p.y) <= h);
    return vec2<f32>(sd, half_w);
}

fn ggx_spec(n: vec3<f32>, v: vec3<f32>, l: vec3<f32>, roughness: f32) -> f32 {
    let h = normalize(l + v);
    let ndh = max(dot(n, h), 0.0);
    let ndl = max(dot(n, l), 0.0);
    let ndv = max(dot(n, v), 1e-4);
    let a = max(roughness * roughness, 0.002);
    let a2 = a * a;
    let denom = ndh * ndh * (a2 - 1.0) + 1.0;
    let d_term = a2 / (3.1415926 * denom * denom);
    let k = (roughness + 1.0) * (roughness + 1.0) * 0.125;
    let g_v = ndv / (ndv * (1.0 - k) + k);
    let g_l = ndl / (ndl * (1.0 - k) + k);
    return (d_term * g_v * g_l) / max(4.0 * ndv * ndl, 1e-4) * ndl;
}

fn kajiya_kay_lobe(t_shift: vec3<f32>, h: vec3<f32>, power: f32) -> f32 {
    let t_dot_h = dot(t_shift, h);
    let sin_th = sqrt(max(1.0 - t_dot_h * t_dot_h, 0.0));
    return pow(sin_th, power) * ((power + 2.0) / 25.13274);
}

fn build_tangent_frame(n_base: vec3<f32>, dp1: vec3<f32>, dp2: vec3<f32>, duv1: vec2<f32>, duv2: vec2<f32>) -> mat3x3<f32> {
    let dp2perp = cross(dp2, n_base);
    let dp1perp = cross(n_base, dp1);
    let t_raw = dp2perp * duv1.x + dp1perp * duv2.x;
    let b_raw = dp2perp * duv1.y + dp1perp * duv2.y;
    let max_sq = max(dot(t_raw, t_raw), dot(b_raw, b_raw));
    if (max_sq < 1e-8) {
        let up_ref = select(vec3<f32>(0.0, 1.0, 0.0), vec3<f32>(1.0, 0.0, 0.0), abs(n_base.y) > 0.92);
        let t_fb = normalize(cross(up_ref, n_base));
        let b_fb = normalize(cross(n_base, t_fb));
        return mat3x3<f32>(t_fb, b_fb, n_base);
    }
    let inv_max = inverseSqrt(max_sq);
    let t_vec = normalize(t_raw * inv_max);
    let b_vec = normalize(b_raw * inv_max);
    return mat3x3<f32>(t_vec, b_vec, n_base);
}

@fragment
fn fs_cat_solid(in: CatVertexOut, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    let dp1 = dpdx(in.world_pos);
    let dp2 = dpdy(in.world_pos);
    let duv1 = dpdx(in.uv);
    let duv2 = dpdy(in.uv);

    let tex_albedo = textureSample(t_albedo, s_linear, in.uv).rgb;
    let coat_uv1 = textureSample(t_albedo, s_linear, in.uv1).rgb;
    let n_sample_raw = textureSample(t_normal, s_linear, in.uv).xyz * 2.0 - vec3<f32>(1.0);
    let flow_tex = textureSample(t_flow_len, s_linear, in.uv);
    let root_ao_tex = textureSample(t_root_ao, s_linear, in.uv).r;

    let mode = u_cat.fur_params.z;
    let raw_n = normalize(in.world_normal);
    let n_base = select(-raw_n, raw_n, is_front);
    let v = normalize(u_frame.camera_pos.xyz - in.world_pos);
    let l = normalize(u_frame.sun_dir.xyz);
    let r_dir = normalize(u_frame.rim_dir.xyz);
    let eyelid_open = clamp(u_cat.eye_and_bio.y, 0.0, 1.0);
    let pupil_dilation = clamp(u_cat.eye_and_bio.x, 0.06, 0.96);

    if (abs(mode - MODE_CORNEA) < 0.5) {
        let ndv = clamp(dot(n_base, v), 0.0, 1.0);
        let f0_lipid = 0.038;
        let fresnel = f0_lipid + (1.0 - f0_lipid) * pow(1.0 - ndv, 5.0);
        let refl_dir = reflect(-v, n_base);
        let env_sharp = sample_room_window_ibl(refl_dir, 0.014);
        let env_soft = sample_room_window_ibl(refl_dir, 0.072) * 0.10;
        let cam_left_raw = cross(v, vec3<f32>(0.0, 1.0, 0.0));
        let cam_left = select(
            vec3<f32>(-1.0, 0.0, 0.0),
            normalize(cam_left_raw),
            dot(cam_left_raw, cam_left_raw) > 1e-4,
        );
        let catch_dir = normalize(v * 0.68 + cam_left * 0.34 + vec3<f32>(0.0, 0.44, 0.0));
        let catch_win = window_rect_mask(refl_dir, catch_dir, vec2<f32>(0.11, 0.14), 0.024, false);
        let catch_col = (vec3<f32>(0.92, 0.95, 1.00) * 0.72 + u_frame.sun_color.rgb * 0.14) * catch_win * 0.85;
        let spec_tight = ggx_spec(n_base, v, l, 0.018) * 0.72;
        let spec_broad = ggx_spec(n_base, v, l, 0.062) * 0.14;
        let direct_spec = u_frame.sun_color.rgb * (spec_tight + spec_broad);
        let lid_up = mix(-0.08, 0.74, eyelid_open);
        let lid_lo = mix(-0.08, -0.76, eyelid_open);
        let uv_y = (0.5 - in.uv.y) * 2.0;
        let lid_clip = smoothstep(lid_up + 0.05, lid_up - 0.08, uv_y)
            * smoothstep(lid_lo - 0.06, lid_lo + 0.08, uv_y);
        let spec_rgb = (direct_spec + env_sharp * (fresnel * 1.15 + 0.020) + env_soft * f0_lipid + catch_col) * lid_clip;
        let mapped = spec_rgb / (vec3<f32>(1.0) + spec_rgb * 0.68);
        return vec4<f32>(mapped, 0.0);
    }

    if (abs(mode - MODE_IRIS) < 0.5) {
        let tbn = build_tangent_frame(n_base, dp1, dp2, duv1, duv2);
        let v_local = normalize(vec3<f32>(dot(v, tbn[0]), dot(v, tbn[1]), max(dot(v, n_base), 0.12)));
        let l_local = normalize(vec3<f32>(dot(l, tbn[0]), dot(l, tbn[1]), dot(l, n_base)));

        let base_uv = (in.uv - vec2<f32>(0.5, 0.5)) * 2.0;
        let dome_xy = base_uv * 0.66;
        let n_dome = normalize(vec3<f32>(dome_xy, sqrt(max(0.08, 1.0 - dot(dome_xy, dome_xy)))));
        let refr_ray = refract(-v_local, n_dome, 1.0 / 1.376);
        let denom = min(refr_ray.z, -0.28);
        let dome_falloff = smoothstep(1.08, 0.70, clamp(length(base_uv), 0.0, 1.0));
        let t_par = (0.34 * dome_falloff) / (-denom);
        let refr_uv = base_uv + refr_ray.xy * t_par;
        let r_iris = length(refr_uv);

        let sdf_res = feline_pupil_sdf(refr_uv, pupil_dilation);
        let sd_p = sdf_res.x;
        let half_w = sdf_res.y;
        let aa = max(fwidth(sd_p), 0.011);
        let pupil_mask = 1.0 - smoothstep(-aa, aa, sd_p);

        let radial_frac = clamp((r_iris - max(half_w, 0.01)) / max(1.0 - max(half_w, 0.01), 0.08), 0.0, 1.0);
        let dir_2d = select(vec2<f32>(1.0, 0.0), refr_uv / max(r_iris, 1e-4), r_iris > 1e-4);
        let stroma_uv = dir_2d * (0.16 + 0.80 * radial_frac) * 0.5 + vec2<f32>(0.5, 0.5);
        let iris_raw = textureSampleGrad(t_albedo, s_clamp, stroma_uv, duv1, duv2).rgb;
        let iris_luma = dot(iris_raw, vec3<f32>(0.2126, 0.7152, 0.0722));
        let iris_rgb = select(iris_raw, mix(vec3<f32>(iris_luma), iris_raw, 0.96), u_cat.breed_optics.w > 0.5);

        let n_caustic = normalize(mix(vec3<f32>(0.0, 0.0, 1.0), vec3<f32>(-dir_2d, 0.55), 0.78));
        let l_refr = refract(-l_local, n_dome, 1.0 / 1.376);
        let caustic_dot = clamp(dot(n_caustic, -l_refr), 0.0, 1.0);
        let collarette = 0.56 + 0.78 * exp(-pow((radial_frac - 0.36) / 0.23, 2.0));
        let caustic_band = pow(caustic_dot, 2.3) * collarette * smoothstep(0.0, 0.20, radial_frac) * 1.24;
        let wrap_diff = clamp((dot(n_caustic, l_local) + 0.44) / 1.44, 0.0, 1.0);

        let lid_upper = mix(-0.08, 0.72, eyelid_open);
        let lid_lower = mix(-0.08, -0.76, eyelid_open);
        let eye_y = -base_uv.y;
        let upper_sh = smoothstep(lid_upper - 0.34, lid_upper + 0.06, eye_y);
        let lower_sh = 1.0 - smoothstep(lid_lower - 0.05, lid_lower + 0.18, eye_y);
        var lid_ao = (1.0 - 0.44 * upper_sh) * (1.0 - 0.14 * lower_sh);
        lid_ao = lid_ao * mix(1.0, 0.80, smoothstep(0.76, 1.08, abs(base_uv.x)));

        let pupil_lip_ao = smoothstep(0.0, 0.070, sd_p);
        let limbus_mask = smoothstep(0.79, 0.95, r_iris) * (1.0 - smoothstep(0.99, 1.06, r_iris));
        let iris_mask = 1.0 - smoothstep(0.97, 1.04, r_iris);

        let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, n_base.y * 0.5 + 0.5) * 0.36;
        let ibl_iris = sample_room_window_ibl(n_base, 0.82) * 0.09;
        let key_sh = mix(0.56, 1.0, sample_shadow_pcf(in.light_clip, max(dot(n_base, l), 0.0), in.clip_pos.xy));
        var iris_lit = iris_rgb * (ambient * 1.02 + ibl_iris + u_frame.sun_color.rgb * key_sh * (wrap_diff * 0.68 + caustic_band * 0.82));
        iris_lit = iris_lit * mix(0.78, 1.0, pupil_lip_ao);
        let limbus_tint = select(vec3<f32>(0.03, 0.025, 0.02), vec3<f32>(0.020, 0.040, 0.082), u_cat.breed_optics.w > 0.5);
        let limbus_col = limbus_tint * (ambient * 0.72 + u_frame.sun_color.rgb * 0.24);
        iris_lit = mix(iris_lit, limbus_col, limbus_mask * 0.86);

        let retro = pow(clamp(dot(v, l), 0.0, 1.0), 22.0);
        let dim_factor = 1.0 - smoothstep(0.22, 0.85, u_frame.sunbeam_size_and_lux.z);
        let tap_radial = smoothstep(0.0, -0.18, sd_p);
        let tap_col = select(vec3<f32>(0.45, 0.95, 0.30), vec3<f32>(0.68, 0.14, 0.10), u_cat.breed_optics.w > 0.5);
        let tap_glow = tap_col * u_frame.sun_color.rgb * retro * dim_factor * pow(pupil_dilation, 1.8) * tap_radial * 0.95;
        let pupil_col = vec3<f32>(0.002, 0.0025, 0.0035) + tap_glow;

        let sclera_col = vec3<f32>(0.54, 0.51, 0.48) * (ambient + u_frame.sun_color.rgb * key_sh * max(dot(n_base, l), 0.0));
        var eye_col = mix(sclera_col, iris_lit, iris_mask);
        eye_col = mix(eye_col, pupil_col, pupil_mask) * lid_ao;
        return vec4<f32>(agx_tonemap(eye_col, u_frame.exposure_and_sunbeam.x), 1.0);
    }

    if (abs(mode - MODE_EYERIM) < 0.5) {
        let base_col = u_cat.tint_roughness.rgb;
        let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, n_base.y * 0.5 + 0.5) * 0.24;
        let ndl = max(dot(n_base, l), 0.0);
        let ndv = clamp(dot(n_base, v), 0.0, 1.0);
        let fresnel = 0.025 + 0.975 * pow(1.0 - ndv, 5.0);
        let wet_spec = u_frame.sun_color.rgb * ggx_spec(n_base, v, l, 0.20) * 0.45
            + sample_room_window_ibl(reflect(-v, n_base), 0.14) * fresnel * 0.55;
        let lit = base_col * (ambient + u_frame.sun_color.rgb * ndl * 0.85) + wet_spec;
        return vec4<f32>(agx_tonemap(lit, u_frame.exposure_and_sunbeam.x), 1.0);
    }

    if (abs(mode - MODE_EYELID) < 0.5 || abs(mode - MODE_WHISKERS) < 0.5) {
        let is_lid = abs(mode - MODE_EYELID) < 0.5;
        let lash_edge = smoothstep(0.88, 0.99, in.uv.y);
        let lid_col = mix(coat_uv1, vec3<f32>(0.09, 0.06, 0.05), lash_edge * 0.32);
        let base_col = select(u_cat.tint_roughness.rgb, lid_col, is_lid);
        let n_dot_l = max(dot(n_base, l), 0.0);
        let shadow = mix(0.45, 1.0, sample_shadow_pcf(in.light_clip, n_dot_l, in.clip_pos.xy));
        let wrap_l = max((dot(n_base, l) + 0.42) / 1.42, 0.0);
        let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, n_base.y * 0.5 + 0.5) * 0.30;
        let rim = pow(1.0 - clamp(dot(n_base, v), 0.0, 1.0), 2.8) * 0.20 * shadow;
        let lit = base_col * (ambient + u_frame.sun_color.rgb * wrap_l * shadow) + u_frame.rim_color.rgb * rim;
        return vec4<f32>(agx_tonemap(lit, u_frame.exposure_and_sunbeam.x), 1.0);
    }

    let tbn = build_tangent_frame(n_base, dp1, dp2, duv1, duv2);
    let nose_mask = clamp(in.fur_attr.z, 0.0, 1.0);
    let ear_sss = clamp(in.fur_attr.y, 0.0, 1.0);
    let fur_len_solid = clamp(in.fur_attr.x * mix(0.65, 1.0, flow_tex.b), 0.0, 1.0);
    let nrm_strength = mix(0.30, 0.52, smoothstep(0.08, 0.44, fur_len_solid)) * (1.0 - nose_mask * 0.65);
    var n = normalize(n_base + (tbn[0] * n_sample_raw.x + tbn[1] * n_sample_raw.y) * nrm_strength);

    var base_albedo = tex_albedo;
    var nose_clearcoat = vec3<f32>(0.0);

    if (nose_mask > 0.01) {
        let cobble = cobblestone_nose(in.uv);
        let n_pebble = normalize(n_base + (tbn[0] * cobble.x + tbn[1] * cobble.y) * 0.48);
        n = normalize(mix(n, n_pebble, nose_mask));
        let wetness = clamp(u_cat.breed_optics.z, 0.35, 1.0);
        let porosity = mix(1.0, 0.88, wetness * nose_mask);
        base_albedo = base_albedo * porosity * mix(0.82, 1.0, cobble.z);
        let coat_n = normalize(mix(n_base, n_pebble, 0.36));
        let ndv_c = clamp(dot(coat_n, v), 0.0, 1.0);
        let f_nose = 0.032 + 0.968 * pow(1.0 - ndv_c, 5.0);
        let key_ggx = ggx_spec(coat_n, v, l, 0.11) * 0.92 + ggx_spec(coat_n, v, l, 0.24) * 0.24;
        let ibl_nose = sample_room_window_ibl(reflect(-v, coat_n), 0.11) * f_nose * 1.05;
        nose_clearcoat = (u_frame.sun_color.rgb * key_ggx + ibl_nose) * nose_mask * (0.48 + 0.52 * wetness);
    }

    let n_dot_l = max(dot(n, l), 0.0);
    let n_base_dot_l = max(dot(n_base, l), 0.0);
    let shadow_vis = sample_shadow_pcf(in.light_clip, n_base_dot_l, in.clip_pos.xy);
    let shadow = mix(0.45, 1.0, shadow_vis);
    let wrap_l = max((dot(n, l) + 0.46) / 1.46, 0.0);

    let n_amb = normalize(mix(n_base, n, 0.42));
    let hemi_w = n_amb.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.30;
    let fill_dir = normalize(vec3<f32>(v.x * 0.85, -0.22, v.z * 0.85));
    let studio_fill = u_frame.ground_color.rgb * max(dot(n_amb, fill_dir) * 0.65 + 0.35, 0.0) * 0.22;
    let ibl_diff = sample_room_window_ibl(n_amb, 0.90) * 0.16;

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + dot(lamp_vec, lamp_vec) * 1.15);
    let lamp_lit = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, normalize(lamp_vec)), 0.0) * lamp_att;

    let ao_root = clamp(root_ao_tex * mix(0.96, 0.86, in.fur_attr.x), 0.46, 1.0);
    let sat_albedo = pow(max(base_albedo, vec3<f32>(0.002)), vec3<f32>(1.0 + (1.0 - ao_root) * 0.24));

    let flow_ts = flow_tex.rg * 2.0 - vec2<f32>(1.0);
    let flow_w = normalize(tbn[0] * flow_ts.x + tbn[1] * flow_ts.y + n * 0.35);
    let h_vec = normalize(l + v);
    let coat_gloss = clamp(u_cat.tint_roughness.w, 0.1, 1.0);
    let agouti = clamp(u_cat.breed_optics.x, 0.0, 1.0);
    let sheen_kk = kajiya_kay_lobe(flow_w, h_vec, mix(22.0, 44.0, coat_gloss))
        * (0.018 + 0.028 * agouti) * shadow_vis * smoothstep(0.0, 0.28, n_dot_l) * (1.0 - nose_mask);

    let rim = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0)
        * max(dot(n, r_dir) * 0.5 + 0.5, 0.0) * mix(0.32, 1.0, shadow_vis);

    let ear_mel = clamp(u_cat.breed_optics.y, 0.18, 1.0);
    let sss_key = eval_feline_thin_sss(n, v, l, u_frame.sun_color.rgb, shadow_vis, ear_sss, ear_mel) * 0.50;
    let sss_rim = eval_feline_thin_sss(n, v, r_dir, u_frame.rim_color.rgb, 1.0, ear_sss, ear_mel) * 0.16;
    let sss_total = min(sss_key + sss_rim, vec3<f32>(0.18, 0.11, 0.09));

    let color = sat_albedo * ((ambient + studio_fill + ibl_diff) * ao_root + u_frame.sun_color.rgb * wrap_l * shadow + lamp_lit)
              + sat_albedo * u_frame.rim_color.rgb * rim * 0.28
              + sat_albedo * u_frame.sun_color.rgb * sheen_kk
              + nose_clearcoat
              + sss_total;

    return vec4<f32>(agx_tonemap(color, u_frame.exposure_and_sunbeam.x), 1.0);
}

fn eval_flow_strand_layer(
    rel_uv: vec2<f32>,
    f_dir: vec2<f32>,
    p_dir: vec2<f32>,
    phase: vec2<f32>,
    shell_h: f32,
    clump_h: f32,
    clump_macro: f32,
) -> vec2<f32> {
    let along_freq = 175.0;
    let across_freq = 620.0;
    let flow_uv = vec2<f32>(
        dot(rel_uv, f_dir) * along_freq,
        dot(rel_uv, p_dir) * across_freq,
    ) + phase;

    let cell_id = floor(flow_uv);
    let local = fract(flow_uv) - vec2<f32>(0.5, 0.5);
    let rnd_h = hash21(cell_id);
    let rnd_id = hash21(cell_id + vec2<f32>(7.3, 15.9));
    let jitter = vec2<f32>(
        (hash21(cell_id + vec2<f32>(13.7, 4.1)) - 0.5) * 0.24,
        (hash21(cell_id + vec2<f32>(2.9, 19.3)) - 0.5) * 0.34,
    );
    let delta = local - jitter;

    let w_along = mix(0.49, 0.34, shell_h);
    let w_across = mix(0.46, 0.14, pow(shell_h, 1.05));
    let d_aniso = length(vec2<f32>(delta.x / w_along, delta.y / w_across));

    let max_h = mix(0.26, 1.0, rnd_h * 0.48 + clump_h * 0.28 + clump_macro * 0.24);
    let inside_tip = 1.0 - smoothstep(max_h - 0.14, max_h + 0.05, shell_h);
    let radial = 1.0 - smoothstep(0.32, 1.0, d_aniso);
    return vec2<f32>(radial * inside_tip, rnd_id);
}

fn fur_strand_density_aa(
    combed_uv: vec2<f32>,
    flow_ts: vec2<f32>,
    shell_h: f32,
    clump_h: f32,
    duv_x: vec2<f32>,
    duv_y: vec2<f32>,
) -> vec2<f32> {
    let f_len = length(flow_ts);
    let f_dir = select(vec2<f32>(0.0, 1.0), flow_ts / max(f_len, 1e-4), f_len > 1e-4);
    let p_dir = vec2<f32>(-f_dir.y, f_dir.x);

    let along_freq = 175.0;
    let across_freq = 620.0;
    let dfx = vec2<f32>(dot(duv_x, f_dir) * along_freq, dot(duv_x, p_dir) * across_freq);
    let dfy = vec2<f32>(dot(duv_y, f_dir) * along_freq, dot(duv_y, p_dir) * across_freq);
    let fw_uv = max(length(dfx), length(dfy));
    let alias_fade = smoothstep(0.55, 1.85, fw_uv);

    let tile_freq = 28.0;
    let tile_pos = combed_uv * tile_freq;
    let base_cell = floor(tile_pos);
    let f = fract(tile_pos);
    let s = f * f * (vec2<f32>(3.0, 3.0) - 2.0 * f);

    let c00 = base_cell;
    let c10 = base_cell + vec2<f32>(1.0, 0.0);
    let c01 = base_cell + vec2<f32>(0.0, 1.0);
    let c11 = base_cell + vec2<f32>(1.0, 1.0);

    let w00 = (1.0 - s.x) * (1.0 - s.y);
    let w10 = s.x * (1.0 - s.y);
    let w01 = (1.0 - s.x) * s.y;
    let w11 = s.x * s.y;

    let clump_macro = hash21(floor(combed_uv * 96.0));
    let l00 = eval_flow_strand_layer(combed_uv - c00 / tile_freq, f_dir, p_dir, hash22(c00) * 37.0, shell_h, clump_h, clump_macro);
    let l10 = eval_flow_strand_layer(combed_uv - c10 / tile_freq, f_dir, p_dir, hash22(c10) * 37.0, shell_h, clump_h, clump_macro);
    let l01 = eval_flow_strand_layer(combed_uv - c01 / tile_freq, f_dir, p_dir, hash22(c01) * 37.0, shell_h, clump_h, clump_macro);
    let l11 = eval_flow_strand_layer(combed_uv - c11 / tile_freq, f_dir, p_dir, hash22(c11) * 37.0, shell_h, clump_h, clump_macro);

    let avg_raw = l00.x * w00 + l10.x * w10 + l01.x * w01 + l11.x * w11;
    let w_norm = sqrt(max(w00 * w00 + w10 * w10 + w01 * w01 + w11 * w11, 0.25));
    let mean_est = mix(0.36, 0.08, shell_h);
    let raw_strand = clamp(mean_est + (avg_raw - mean_est) / w_norm, 0.0, 1.0);
    let rnd_id = l00.y * w00 + l10.y * w10 + l01.y * w01 + l11.y * w11;
    let avg_cov = clamp(
        mix(0.46, 0.09, shell_h) * (0.48 + 0.52 * clump_h) * (0.70 + 0.30 * clump_macro),
        0.0,
        1.0,
    );
    return vec2<f32>(mix(raw_strand, avg_cov, alias_fade), rnd_id);
}

@fragment
fn fs_cat_fur(in: CatVertexOut, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    let dp1 = dpdx(in.world_pos);
    let dp2 = dpdy(in.world_pos);
    let duv1 = dpdx(in.uv);
    let duv2 = dpdy(in.uv);

    let flow_tex = textureSample(t_flow_len, s_linear, in.uv);
    let flow_smooth_rg = textureSampleBias(t_flow_len, s_linear, in.uv, 2.5).rg;
    let root_ao_tex = textureSample(t_root_ao, s_linear, in.uv).r;
    let shell_h = u_cat.fur_params.x;
    let fur_len = clamp(in.fur_attr.x * mix(0.65, 1.0, flow_tex.b), 0.0, 1.0);
    let ear_velvet = smoothstep(0.02, 0.16, clamp(in.fur_attr.y, 0.0, 1.0));
    let nose_mask = clamp(in.fur_attr.z, 0.0, 1.0);

    let flow_ts = flow_tex.rg * 2.0 - vec2<f32>(1.0);
    let flow_basis = flow_smooth_rg * 2.0 - vec2<f32>(1.0);
    let combed_uv = in.uv - flow_ts * (pow(shell_h, 1.45) * 0.0046 * fur_len);
    let tex_rgb = textureSampleGrad(t_albedo, s_linear, combed_uv, duv1, duv2).rgb;

    let strand_pair = fur_strand_density_aa(combed_uv, flow_basis, shell_h, flow_tex.a, duv1, duv2);
    let face_taper = smoothstep(0.24, 0.55, fur_len) * (1.0 - smoothstep(0.02, 0.15, nose_mask)) * (1.0 - ear_velvet);
    let strand = strand_pair.x * face_taper;
    let rnd_id = strand_pair.y;
    if (fur_len < 0.24 || strand < 0.035) {
        discard;
    }

    let raw_n = normalize(in.world_normal);
    let n = select(-raw_n, raw_n, is_front);
    let tbn = build_tangent_frame(n, dp1, dp2, duv1, duv2);
    let comb_w = normalize(tbn[0] * flow_ts.x + tbn[1] * flow_ts.y + vec3<f32>(1e-5, 0.0, 0.0));
    let fiber_t = normalize(n + comb_w * (1.15 * pow(shell_h, 0.78)) + u_cat.fur_motion_world.xyz * (shell_h * 1.3));

    let v = normalize(u_frame.camera_pos.xyz - in.world_pos);
    let l = normalize(u_frame.sun_dir.xyz);
    let r_dir = normalize(u_frame.rim_dir.xyz);
    let h_vec = normalize(l + v);

    let n_dot_l = max(dot(n, l), 0.0);
    let shadow_vis = sample_shadow_pcf(in.light_clip, n_dot_l, in.clip_pos.xy);
    let shadow = mix(0.45, 1.0, shadow_vis);
    let wrap_l = max((dot(n, l) + 0.52) / 1.52, 0.0);
    let kk_diff = sqrt(max(1.0 - dot(fiber_t, l) * dot(fiber_t, l), 0.0));
    let diff_term = mix(kk_diff, wrap_l, 0.65);

    let hemi_w = n.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.30;
    let fill_dir = normalize(vec3<f32>(v.x * 0.85, -0.22, v.z * 0.85));
    let studio_fill = u_frame.ground_color.rgb * max(dot(n, fill_dir) * 0.65 + 0.35, 0.0) * 0.22;
    let ibl_diff = sample_room_window_ibl(n, 0.88) * 0.16;

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + dot(lamp_vec, lamp_vec) * 1.15);
    let lamp_lit = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, normalize(lamp_vec)), 0.0) * lamp_att;

    let ao_total = clamp(mix(0.72, 1.0, root_ao_tex) * mix(0.78, 1.06, pow(shell_h, 0.72)), 0.58, 1.06);
    let a_multi = pow(max(tex_rgb, vec3<f32>(0.002)), vec3<f32>(1.0 + (1.0 - clamp(ao_total, 0.0, 1.0)) * 0.22));

    let shift_noise = (rnd_id - 0.5) * 0.20;
    let t_r = normalize(fiber_t + n * (shift_noise - 0.075));
    let t_trt = normalize(fiber_t + n * (shift_noise + 0.115));
    let coat_gloss = clamp(u_cat.tint_roughness.w, 0.1, 1.0);
    let agouti = clamp(u_cat.breed_optics.x, 0.0, 1.0);
    let spec_mask = smoothstep(-0.08, 0.32, dot(n, l)) * shadow_vis * mix(0.45, 1.0, clamp(ao_total, 0.0, 1.0));
    let spec_r = kajiya_kay_lobe(t_r, h_vec, mix(26.0, 52.0, coat_gloss)) * 0.020 * (0.65 + 0.50 * agouti);
    let c_trt = mix(tex_rgb, pow(max(tex_rgb, vec3<f32>(0.002)), vec3<f32>(1.40)), 0.60);
    let spec_trt = c_trt * kajiya_kay_lobe(t_trt, h_vec, mix(10.0, 20.0, coat_gloss)) * (0.048 + 0.056 * rnd_id);

    let rim_mask = pow(1.0 - clamp(abs(dot(n, v)), 0.0, 1.0), 1.9);
    let tt_back = pow(clamp(dot(v, normalize(-l + n * 0.35)), 0.0, 1.0), 3.0) * rim_mask * (0.28 + 0.72 * shell_h) * shadow_vis;
    let c_tt = mix(tex_rgb, vec3<f32>(1.0), 0.30);

    let rim_fill = rim_mask * max(dot(n, r_dir) * 0.5 + 0.5, 0.0) * (0.28 + 0.72 * shell_h) * 0.34;

    let color = a_multi * ao_total * (ambient + studio_fill + ibl_diff + u_frame.sun_color.rgb * diff_term * shadow + lamp_lit)
              + u_frame.sun_color.rgb * (vec3<f32>(spec_r) + spec_trt) * spec_mask
              + u_frame.sun_color.rgb * c_tt * tt_back * 0.42
              + (a_multi * 0.64 + vec3<f32>(0.36)) * u_frame.rim_color.rgb * rim_fill;

    let view_fade = smoothstep(0.16, 0.48, abs(dot(n, v)));
    let alpha = clamp(strand * mix(0.42, 0.13, shell_h) * view_fade, 0.0, 1.0);
    return vec4<f32>(agx_tonemap(color, u_frame.exposure_and_sunbeam.x), alpha);
}

@fragment
fn fs_cat_furcards(in: CatVertexOut, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    let dp1 = dpdx(in.world_pos);
    let dp2 = dpdy(in.world_pos);
    let duv1 = dpdx(in.uv);
    let duv2 = dpdy(in.uv);
    let fur_scale = u_cat.fur_params.y;
    let plush = clamp((fur_scale - 0.80) / 0.35, 0.0, 1.0);
    let raw_zone_len = in.card_zone.x * mix(0.38, 1.00, plush)
                     + in.card_zone.y * mix(0.34, 1.00, plush)
                     + in.card_zone.z * mix(0.42, 1.00, plush);
    let zone_sum = in.card_zone.x + in.card_zone.y + in.card_zone.z;
    let zone_len = select(raw_zone_len, 1.0, fur_scale >= 1.15 && zone_sum > 0.05);
    let tip = clamp(1.0 - in.uv.y, 0.0, 1.0);
    let safe_zlen = max(zone_len, 0.08);
    let u_tip = clamp(tip / safe_zlen, 0.0, 0.995);
    let sample_uv = vec2<f32>(in.uv.x, 1.0 - u_tip);

    let card_tex = textureSample(t_fur_cards, s_clamp, sample_uv);
    let coat_rgb = textureSample(t_albedo, s_linear, in.uv1).rgb;
    let root_ao_tex = textureSample(t_root_ao, s_linear, in.uv1).r;

    let raw_n = normalize(in.world_normal);
    let n = select(-raw_n, raw_n, is_front);
    let v = normalize(u_frame.camera_pos.xyz - in.world_pos);
    let l = normalize(u_frame.sun_dir.xyz);
    let r_dir = normalize(u_frame.rim_dir.xyz);

    let geo_cross = cross(dp1, dp2);
    let geo_len = length(geo_cross);
    let geo_n = select(n, geo_cross / max(geo_len, 1e-6), geo_len > 1e-7);
    let edge_soft = smoothstep(0.02, 0.18, abs(dot(geo_n, v)));
    let tail_w = clamp(in.card_zone.z, 0.0, 1.0);
    let zone_fade = smoothstep(0.08, 0.28, zone_len);
    let root_feather = smoothstep(0.0, 0.05, u_tip);
    let tip_feather = 1.0 - smoothstep(0.92, 0.996, u_tip);
    let alpha_cov = pow(clamp(card_tex.a * 1.70, 0.0, 1.0), 0.54);
    let alpha_w = mix(mix(0.72, 0.98, edge_soft), mix(0.84, 0.98, edge_soft), tail_w);
    let card_alpha = clamp(alpha_cov * zone_fade * alpha_w * root_feather * tip_feather, 0.0, 1.0);
    if (zone_len < 0.08 || tip > safe_zlen || card_alpha < 0.03) {
        discard;
    }

    let card_luma = clamp(dot(card_tex.rgb, vec3<f32>(0.30, 0.59, 0.11)), 0.55, 1.0);
    let ear_wisp = clamp(in.card_zone.x, 0.0, 1.0);
    let coat_luma = dot(coat_rgb, vec3<f32>(0.30, 0.59, 0.11));
    let inner_ear_bright = smoothstep(0.07, 0.26, coat_luma);
    let snowy_ear = vec3<f32>(0.94, 0.92, 0.89);
    let base_col = mix(coat_rgb, snowy_ear, ear_wisp * 0.58 * inner_ear_bright)
        * mix(0.92, 1.06, card_luma);
    let root_shade = clamp(
        mix(0.86, 1.05, pow(u_tip, 0.72)) * mix(0.84, 1.0, root_ao_tex),
        0.76,
        1.05,
    );

    let n_dot_l = max(dot(n, l), 0.0);
    let shadow_vis = sample_shadow_pcf(in.light_clip, n_dot_l, in.clip_pos.xy);
    let shadow = mix(0.45, 1.0, shadow_vis);
    let wrap_l = max((dot(n, l) + 0.52) / 1.52, 0.0);
    let hemi_w = n.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.30;
    let fill_dir = normalize(vec3<f32>(v.x * 0.85, -0.22, v.z * 0.85));
    let studio_fill = u_frame.ground_color.rgb * max(dot(n, fill_dir) * 0.65 + 0.35, 0.0) * 0.22;
    let ibl_diff = sample_room_window_ibl(n, 0.88) * 0.16;

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + dot(lamp_vec, lamp_vec) * 1.15);
    let lamp_lit = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, normalize(lamp_vec)), 0.0) * lamp_att;

    let tbn_card = build_tangent_frame(n, dp1, dp2, duv1, duv2);
    let card_flow = normalize(-tbn_card[1] + n * 0.16);
    let h_vec = normalize(l + v);
    let coat_gloss = clamp(u_cat.tint_roughness.w, 0.1, 1.0);
    let agouti = clamp(u_cat.breed_optics.x, 0.0, 1.0);
    let t_r_card = normalize(card_flow - n * 0.06);
    let t_trt_card = normalize(card_flow + n * 0.10);
    let kk_mask = smoothstep(-0.08, 0.30, dot(n, l)) * shadow_vis * mix(0.45, 1.0, u_tip);
    let spec_r_card = kajiya_kay_lobe(t_r_card, h_vec, mix(24.0, 48.0, coat_gloss))
        * 0.022 * (0.70 + 0.45 * agouti);
    let c_trt_card = mix(base_col, pow(max(base_col, vec3<f32>(0.002)), vec3<f32>(1.35)), 0.55);
    let spec_trt_card = c_trt_card * kajiya_kay_lobe(t_trt_card, h_vec, mix(10.0, 20.0, coat_gloss)) * 0.058;

    let sil_r = pow(1.0 - clamp(abs(dot(n, v)), 0.0, 1.0), 2.0);
    let back_t = pow(clamp(dot(v, normalize(-l + n * 0.35)), 0.0, 1.0), 3.0) * sil_r * shadow_vis;
    let rim = sil_r * max(dot(n, r_dir) * 0.5 + 0.5, 0.0) * shadow;
    let color = base_col * root_shade * (ambient + studio_fill + ibl_diff + u_frame.sun_color.rgb * wrap_l * shadow + lamp_lit)
              + u_frame.sun_color.rgb * (vec3<f32>(spec_r_card) + spec_trt_card) * kk_mask
              + mix(base_col, vec3<f32>(1.0), 0.25) * u_frame.sun_color.rgb * back_t * 0.44
              + mix(base_col, vec3<f32>(1.0), 0.22) * u_frame.rim_color.rgb * rim * 0.34;

    return vec4<f32>(agx_tonemap(color, u_frame.exposure_and_sunbeam.x), card_alpha);
}
