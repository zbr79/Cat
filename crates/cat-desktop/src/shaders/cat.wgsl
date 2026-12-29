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
};

struct CatModelUniform {
    model: mat4x4<f32>,
    tint_roughness: vec4<f32>,
    fur_params: vec4<f32>, // x = shell_h (0..1), y = fur_scale, z = material_mode (0=body, 1=iris, 2=cornea, 3=solid), w = time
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
@group(2) @binding(3) var s_linear: sampler;

struct CatVertexIn {
    @location(0) position: vec3<f32>,
    @location(1) normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) fur_attr: vec3<f32>,
    @location(4) joints: vec4<u32>,
    @location(5) weights: vec4<f32>,
};

struct CatVertexOut {
    @builtin(position) clip_pos: vec4<f32>,
    @location(0) world_pos: vec3<f32>,
    @location(1) world_normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) fur_len: f32,
    @location(4) light_clip: vec4<f32>,
};

fn compute_skin(v: CatVertexIn) -> mat4x4<f32> {
    let w = v.weights;
    return u_bones.mats[v.joints.x] * w.x
         + u_bones.mats[v.joints.y] * w.y
         + u_bones.mats[v.joints.z] * w.z
         + u_bones.mats[v.joints.w] * w.w;
}

const MODE_IRIS: f32 = 1.0;
const MODE_CORNEA: f32 = 2.0;
const MODE_SOLID: f32 = 3.0;

@vertex
fn vs_cat(v: CatVertexIn) -> CatVertexOut {
    var out: CatVertexOut;
    let skin = compute_skin(v);
    let skinned_pos = (skin * vec4<f32>(v.position, 1.0)).xyz;
    let skinned_nrm = normalize((skin * vec4<f32>(v.normal, 0.0)).xyz);

    let shell_h = u_cat.fur_params.x;
    let fur_scale = u_cat.fur_params.y;
    let fur_len = clamp(v.fur_attr.x, 0.0, 1.0);

    var wp = (u_cat.model * vec4<f32>(skinned_pos, 1.0)).xyz;
    let wn = normalize((u_cat.model * vec4<f32>(skinned_nrm, 0.0)).xyz);

    if (shell_h > 0.001) {
        let max_h = 0.0088 * fur_scale;
        let extrude = wn * (shell_h * fur_len * max_h);
        let droop = vec3<f32>(0.0, -0.0022 * shell_h * shell_h * fur_len * fur_scale, 0.0);
        wp = wp + extrude + droop;
    }

    out.world_pos = wp;
    out.world_normal = wn;
    out.uv = v.uv;
    out.fur_len = fur_len;
    out.clip_pos = u_frame.view_proj * vec4<f32>(wp, 1.0);
    out.light_clip = u_frame.light_view_proj * vec4<f32>(wp, 1.0);
    return out;
}

fn sample_shadow_pcf(light_clip: vec4<f32>, n_dot_l: f32) -> f32 {
    let proj = light_clip.xyz / max(light_clip.w, 0.0001);
    let uv = vec2<f32>(proj.x * 0.5 + 0.5, 0.5 - proj.y * 0.5);
    let in_bounds = uv.x >= 0.01 && uv.x <= 0.99 && uv.y >= 0.01 && uv.y <= 0.99
        && proj.z >= 0.0 && proj.z <= 1.0;
    let bias = max(0.0025 * (1.0 - n_dot_l), 0.0008);
    let depth = clamp(proj.z - bias, 0.0, 1.0);
    let texel = 1.0 / 1024.0;
    var acc = 0.0;
    for (var y = -1; y <= 1; y = y + 1) {
        for (var x = -1; x <= 1; x = x + 1) {
            let off = vec2<f32>(f32(x) * texel * 1.2, f32(y) * texel * 1.2);
            let sample_uv = clamp(uv + off, vec2<f32>(0.0), vec2<f32>(1.0));
            acc = acc + textureSampleCompareLevel(t_shadow, s_shadow, sample_uv, depth);
        }
    }
    return select(1.0, acc / 9.0, in_bounds);
}

fn aces_filmic(x: vec3<f32>) -> vec3<f32> {
    let a = 2.51;
    let b = 0.03;
    let c = 2.43;
    let d = 0.59;
    let e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), vec3<f32>(0.0), vec3<f32>(1.0));
}

fn hash21(p: vec2<f32>) -> f32 {
    var p3 = fract(vec3<f32>(p.x, p.y, p.x) * 0.1031);
    p3 = p3 + dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

fn fur_strand_density(uv: vec2<f32>, shell_h: f32) -> f32 {
    let cell_uv = uv * vec2<f32>(260.0, 260.0);
    let cell_id = floor(cell_uv);
    let local = fract(cell_uv) - vec2<f32>(0.5, 0.5);

    let rnd_h = hash21(cell_id);
    let rnd_clump = hash21(floor(uv * 54.0));
    let jitter = vec2<f32>(hash21(cell_id + vec2<f32>(13.7, 4.1)) - 0.5, hash21(cell_id + vec2<f32>(2.9, 19.3)) - 0.5) * 0.36;
    let d = length(local - jitter);

    let max_h = mix(0.28, 1.0, rnd_h * 0.72 + rnd_clump * 0.28);
    let thickness = mix(0.56, 0.14, shell_h);
    let inside_tip = step(shell_h, max_h);
    let radial = 1.0 - smoothstep(thickness * 0.45, thickness, d);
    return radial * inside_tip;
}

@fragment
fn fs_cat_solid(in: CatVertexOut) -> @location(0) vec4<f32> {
    let mode = u_cat.fur_params.z;
    let n_base = normalize(in.world_normal);
    let v = normalize(u_frame.camera_pos.xyz - in.world_pos);
    let l = normalize(u_frame.sun_dir.xyz);
    let r_dir = normalize(u_frame.rim_dir.xyz);

    if (abs(mode - MODE_CORNEA) < 0.5) {
        let fresnel = pow(1.0 - max(dot(n_base, v), 0.0), 4.0);
        let h1 = normalize(l + v);
        let catch1 = pow(max(dot(n_base, h1), 0.0), 260.0) * 2.4;
        let fill_l = normalize(vec3<f32>(-0.45, 0.85, 0.95));
        let h2 = normalize(fill_l + v);
        let catch2 = pow(max(dot(n_base, h2), 0.0), 140.0) * 0.95;
        let spec_rgb = u_frame.sun_color.rgb * catch1 + u_frame.sky_color.rgb * catch2 + vec3<f32>(0.9, 0.95, 1.0) * fresnel * 0.35;
        let alpha = clamp(0.06 + fresnel * 0.22 + (catch1 + catch2) * 0.45, 0.0, 0.92);
        return vec4<f32>(aces_filmic(spec_rgb * u_frame.exposure_and_sunbeam.x), alpha);
    }

    let tex_rgb = textureSampleLevel(t_albedo, s_linear, in.uv, 0.0).rgb;

    if (abs(mode - MODE_IRIS) < 0.5) {
        let n_dot_l = max(dot(n_base, l), 0.0);
        let lit = tex_rgb * (0.48 + 0.65 * n_dot_l * u_frame.sun_color.rgb);
        return vec4<f32>(aces_filmic(lit * u_frame.exposure_and_sunbeam.x), 1.0);
    }

    if (abs(mode - MODE_SOLID) < 0.5) {
        let base_col = u_cat.tint_roughness.rgb;
        let n_dot_l = max(dot(n_base, l), 0.0);
        let rim = pow(1.0 - max(dot(n_base, v), 0.0), 2.5) * 0.35;
        let lit = base_col * (0.45 + 0.72 * n_dot_l * u_frame.sun_color.rgb) + u_frame.rim_color.rgb * rim;
        return vec4<f32>(aces_filmic(lit * u_frame.exposure_and_sunbeam.x), 1.0);
    }

    let n_sample = textureSampleLevel(t_normal, s_linear, in.uv, 0.0).xyz * 2.0 - vec3<f32>(1.0);
    let dp1 = dpdx(in.world_pos);
    let dp2 = dpdy(in.world_pos);
    let duv1 = dpdx(in.uv);
    let duv2 = dpdy(in.uv);
    let dp2perp = cross(dp2, n_base);
    let dp1perp = cross(n_base, dp1);
    let t_vec = dp2perp * duv1.x + dp1perp * duv2.x;
    let b_vec = dp2perp * duv1.y + dp1perp * duv2.y;
    let inv_max = inverseSqrt(max(dot(t_vec, t_vec), dot(b_vec, b_vec)) + 1e-6);
    let n = normalize(n_base + (t_vec * (n_sample.x * 0.35) + b_vec * (n_sample.y * 0.35)) * inv_max);

    let n_dot_l = max(dot(n, l), 0.0);
    let shadow = mix(0.32, 1.0, sample_shadow_pcf(in.light_clip, n_dot_l));
    // Soft wrap diffuse mimics subcutaneous scattering through dense cat undercoat
    let wrap_l = max((dot(n, l) + 0.32) / 1.32, 0.0);
    let hemi_w = n.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.62;

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + dot(lamp_vec, lamp_vec) * 1.15);
    let lamp_lit = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, normalize(lamp_vec)), 0.0) * lamp_att;

    let rim = pow(1.0 - max(dot(n, v), 0.0), 3.0) * max(dot(n, r_dir) * 0.5 + 0.5, 0.0);
    // Slightly deepen base skin under furry zones so volumetric shells pop with 3D plush depth
    let root_ao = mix(0.96, 0.74, in.fur_len);
    let color = tex_rgb * root_ao * (ambient + u_frame.sun_color.rgb * wrap_l * shadow + lamp_lit)
              + tex_rgb * u_frame.rim_color.rgb * rim * 0.36;

    return vec4<f32>(aces_filmic(color * u_frame.exposure_and_sunbeam.x), 1.0);
}

@fragment
fn fs_cat_fur(in: CatVertexOut) -> @location(0) vec4<f32> {
    let shell_h = u_cat.fur_params.x;
    let allowed_shell = smoothstep(0.10, 0.62, in.fur_len);
    if (in.fur_len < 0.10 || shell_h > allowed_shell) {
        discard;
    }
    let norm_h = shell_h / max(allowed_shell, 0.05);
    let strand = fur_strand_density(in.uv, norm_h);
    if (strand < 0.08) {
        discard;
    }

    let tex_rgb = textureSampleLevel(t_albedo, s_linear, in.uv, 0.0).rgb;
    let n = normalize(in.world_normal);
    let v = normalize(u_frame.camera_pos.xyz - in.world_pos);
    let l = normalize(u_frame.sun_dir.xyz);
    let r_dir = normalize(u_frame.rim_dir.xyz);

    let n_dot_l = max(dot(n, l), 0.0);
    let shadow = mix(0.38, 1.0, sample_shadow_pcf(in.light_clip, n_dot_l));
    let wrap_l = max((dot(n, l) + 0.42) / 1.42, 0.0);
    let hemi_w = n.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.65;

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + dot(lamp_vec, lamp_vec) * 1.15);
    let lamp_lit = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, normalize(lamp_vec)), 0.0) * lamp_att;

    let tip_ao = mix(0.50, 1.08, pow(shell_h, 0.72));
    let rim = pow(1.0 - max(dot(n, v), 0.0), 2.4) * (0.35 + 0.65 * shell_h) * max(dot(n, r_dir) * 0.5 + 0.5, 0.0);
    let h_vec = normalize(l + v);
    let sheen = pow(max(dot(n, h_vec), 0.0), 18.0) * 0.14 * shell_h * shadow;

    let color = tex_rgb * tip_ao * (ambient + u_frame.sun_color.rgb * wrap_l * shadow + lamp_lit)
              + (tex_rgb * 0.5 + vec3<f32>(0.5)) * u_frame.rim_color.rgb * rim * 0.55
              + u_frame.sun_color.rgb * sheen;

    let alpha = clamp(strand * mix(0.95, 0.55, shell_h), 0.0, 1.0);
    return vec4<f32>(aces_filmic(color * u_frame.exposure_and_sunbeam.x), alpha);
}
