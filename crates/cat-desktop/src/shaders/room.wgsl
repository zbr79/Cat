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

@vertex
fn vs_room(v: RoomVertexIn) -> RoomVertexOut {
    var out: RoomVertexOut;
    let wp = u_model.model * vec4<f32>(v.position, 1.0);
    out.world_pos = wp.xyz;
    out.world_normal = normalize((u_model.model * vec4<f32>(v.normal, 0.0)).xyz);
    out.uv = v.uv * u_model.uv_scale_emissive.xy;
    out.vert_color = v.color;
    out.clip_pos = u_frame.view_proj * wp;
    out.light_clip = u_frame.light_view_proj * wp;
    return out;
}

fn sample_shadow_pcf(light_clip: vec4<f32>, n_dot_l: f32) -> f32 {
    let proj = light_clip.xyz / max(light_clip.w, 0.0001);
    let uv = vec2<f32>(proj.x * 0.5 + 0.5, 0.5 - proj.y * 0.5);
    let in_bounds = uv.x >= 0.01 && uv.x <= 0.99 && uv.y >= 0.01 && uv.y <= 0.99
        && proj.z >= 0.0 && proj.z <= 1.0;
    let bias = max(0.0022 * (1.0 - n_dot_l), 0.0007);
    let depth = clamp(proj.z - bias, 0.0, 1.0);
    let texel = 1.0 / 1024.0;
    var acc = 0.0;
    for (var y = -1; y <= 1; y = y + 1) {
        for (var x = -1; x <= 1; x = x + 1) {
            let off = vec2<f32>(f32(x) * texel * 1.4, f32(y) * texel * 1.4);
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
    let shadow = sample_shadow_pcf(in.light_clip, n_dot_l);

    let beam_center = vec2<f32>(u_frame.exposure_and_sunbeam.y, u_frame.exposure_and_sunbeam.z);
    let beam_dist = length((in.world_pos.xz - beam_center) * vec2<f32>(0.85, 1.15));
    let floor_mask = smoothstep(0.5, 0.95, n.y) * smoothstep(0.08, 0.0, abs(in.world_pos.y));
    let sunbeam = (1.0 - smoothstep(0.35, 0.95, beam_dist)) * floor_mask * u_frame.exposure_and_sunbeam.w;

    let hemi_w = n.y * 0.5 + 0.5;
    let ambient = mix(u_frame.ground_color.rgb, u_frame.sky_color.rgb, hemi_w) * 0.58;

    let h = normalize(l + v);
    let spec_pow = mix(96.0, 6.0, rough);
    let spec = pow(max(dot(n, h), 0.0), spec_pow) * (1.0 - rough) * 0.35 * shadow;
    let direct = (u_frame.sun_color.rgb * n_dot_l * shadow) * (1.0 + sunbeam * 0.55);

    let lamp_vec = u_frame.lamp_pos_intensity.xyz - in.world_pos;
    let lamp_dist2 = max(dot(lamp_vec, lamp_vec), 0.15);
    let lamp_l = normalize(lamp_vec);
    let lamp_att = u_frame.lamp_pos_intensity.w / (1.0 + lamp_dist2 * 1.15);
    let lamp_col = vec3<f32>(1.0, 0.78, 0.48) * max(dot(n, lamp_l), 0.0) * lamp_att;

    let room_ao = mix(0.76, 1.0, smoothstep(2.6, 0.6, length(in.world_pos.xz)));

    var color = albedo * (ambient * room_ao + direct + lamp_col) + u_frame.sun_color.rgb * spec;
    color = color + albedo * emissive_strength;

    let mapped = aces_filmic(color * u_frame.exposure_and_sunbeam.x);
    return vec4<f32>(mapped, 1.0);
}
