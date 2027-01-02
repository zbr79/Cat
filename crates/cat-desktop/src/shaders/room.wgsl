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

struct RoomModelUniform {
    model: mat4x4<f32>,
    tint_roughness: vec4<f32>,
    uv_scale_emissive: vec4<f32>,
};

@group(0) @binding(0) var<uniform> u_frame: FrameUniform;
@group(0) @binding(1) var t_shadow: texture_depth_2d;
@group(0) @binding(2) var s_shadow: sampler_comparison;
@group(1) @binding(0) var<uniform> u_model: RoomModelUniform;
@group(1) @binding(1) var t_albedo: texture_2d<f32>;
@group(1) @binding(2) var s_linear: sampler;

struct RoomVertexIn {
    @location(0) position: vec3<f32>,
    @location(1) normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) color: vec3<f32>,
};

struct RoomVertexOut {
    @builtin(position) clip_pos: vec4<f32>,
    @location(0) world_pos: vec3<f32>,
    @location(1) world_normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) vert_color: vec3<f32>,
    @location(4) light_clip: vec4<f32>,
};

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

@vertex
fn vs_room(v: RoomVertexIn) -> RoomVertexOut {
    var out: RoomVertexOut;
    let wp = u_model.model * vec4<f32>(v.position, 1.0);
    out.world_pos = wp.xyz;
    out.world_normal = normalize((u_model.model * vec4<f32>(v.normal, 0.0)).xyz);
    out.uv = v.uv * u_model.uv_scale_emissive.xy + vec2<f32>(u_model.uv_scale_emissive.w, 0.0);
    out.vert_color = v.color;
    out.clip_pos = u_frame.view_proj * wp;
    out.light_clip = u_frame.light_view_proj * wp;
    return out;
}

fn sample_shadow_pcf(light_clip: vec4<f32>, n_dot_l: f32, frag_xy: vec2<f32>) -> f32 {
    let proj = light_clip.xyz / max(light_clip.w, 0.0001);
    let uv = vec2<f32>(proj.x * 0.5 + 0.5, 0.5 - proj.y * 0.5);
    let border = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
    let in_bounds = border > 0.005 && proj.z >= 0.0 && proj.z <= 1.0;
    let edge_fade = smoothstep(0.005, 0.055, border);
    let bias = max(0.00055 * (1.0 - n_dot_l), 0.00015);
    let depth = clamp(proj.z - bias, 0.0, 1.0);
    let texel = 1.65 / 2048.0;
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

fn sphere_contact_ao(p_floor: vec3<f32>, center: vec3<f32>, radius: f32, height_soft: f32) -> f32 {
    let d = p_floor.xz - center.xz;
    let h = max(center.y - p_floor.y, 0.002);
    let denom = 2.0 * radius * radius + h * h * 1.4;
    let fall = exp(-dot(d, d) / max(denom, 1e-5));
    let contact = 1.0 - smoothstep(0.0, height_soft, h);
    return fall * contact;
}

fn eval_cat_contact_ao(world_pos: vec3<f32>, n: vec3<f32>) -> f32 {
    let floor_mask = smoothstep(0.55, 0.92, n.y) * smoothstep(0.09, 0.0, abs(world_pos.y));
    if (floor_mask <= 0.001) {
        return 1.0;
    }
    var paw_occ = 0.0;
    for (var i = 0; i < 4; i = i + 1) {
        let paw = u_frame.contact_paws[i];
        paw_occ = max(paw_occ, sphere_contact_ao(world_pos, paw.xyz, paw.w, 0.075));
    }
    let belly = u_frame.contact_paws[4];
    let belly_occ = sphere_contact_ao(world_pos, belly.xyz, belly.w, 0.22);
    let occ = clamp(paw_occ * 0.60 + belly_occ * 0.34, 0.0, 0.64);
    return 1.0 - occ * floor_mask;
}

@fragment
fn fs_room(in: RoomVertexOut) -> @location(0) vec4<f32> {
    let tex = textureSample(t_albedo, s_linear, in.uv).rgb;
    let albedo = tex * in.vert_color * u_model.tint_roughness.rgb;
    let rough = clamp(u_model.tint_roughness.w, 0.08, 0.98);
    let emissive_strength = u_model.uv_scale_emissive.z;

    let n = normalize(in.world_normal);
    let v = normalize(u_frame.camera_pos.xyz - in.world_pos);
    let l = normalize(u_frame.sun_dir.xyz);
    let n_dot_l = max(dot(n, l), 0.0);
    let shadow_vis = sample_shadow_pcf(in.light_clip, n_dot_l, in.clip_pos.xy);
    let shadow = mix(0.40, 1.0, shadow_vis);
    let contact_ao = eval_cat_contact_ao(in.world_pos, n);

    let beam_center = vec2<f32>(u_frame.exposure_and_sunbeam.y, u_frame.exposure_and_sunbeam.z);
    let beam_half = max(u_frame.sunbeam_size_and_lux.xy, vec2<f32>(0.25, 0.20));
    let beam_rel = (in.world_pos.xz - beam_center) / beam_half;
    let beam_dist = length(beam_rel);
    let floor_mask = smoothstep(0.5, 0.95, n.y) * smoothstep(0.08, 0.0, abs(in.world_pos.y));
    let sunbeam = (1.0 - smoothstep(0.55, 1.05, beam_dist)) * floor_mask * u_frame.exposure_and_sunbeam.w;

    let hemi_w = n.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.34;

    let h = normalize(l + v);
    let spec_pow = mix(96.0, 8.0, rough);
    let spec = pow(max(dot(n, h), 0.0), spec_pow) * (1.0 - rough) * 0.22 * shadow_vis * contact_ao;
    let direct = (u_frame.sun_color.rgb * n_dot_l * shadow) * (1.0 + sunbeam * 0.45);

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_dist2 = max(dot(lamp_vec, lamp_vec), 0.15);
    let lamp_l = normalize(lamp_vec);
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + lamp_dist2 * 1.15);
    let lamp_col = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, lamp_l), 0.0) * lamp_att;

    let room_ao = mix(0.80, 1.0, smoothstep(3.2, 0.6, length(in.world_pos.xz))) * contact_ao;

    var color = albedo * (ambient * room_ao + direct * mix(0.64, 1.0, contact_ao) + lamp_col * contact_ao)
              + u_frame.sun_color.rgb * spec;
    color = color + albedo * emissive_strength;

    let mapped = agx_tonemap(color, u_frame.exposure_and_sunbeam.x);
    return vec4<f32>(mapped, 1.0);
}
