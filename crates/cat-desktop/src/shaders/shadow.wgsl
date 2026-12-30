struct LightUniform {
    light_view_proj: mat4x4<f32>,
    model: mat4x4<f32>,
};

struct BoneMatrices {
    mats: array<mat4x4<f32>, 64>,
};

@group(0) @binding(0) var<uniform> u_light: LightUniform;
@group(1) @binding(0) var<uniform> u_bones: BoneMatrices;

struct StaticVertexIn {
    @location(0) position: vec3<f32>,
};

struct SkinnedVertexIn {
    @location(0) position: vec3<f32>,
    @location(1) normal: vec3<f32>,
    @location(2) uv: vec2<f32>,
    @location(3) uv1: vec2<f32>,
    @location(4) fur_attr: vec3<f32>,
    @location(5) card_zone: vec3<f32>,
    @location(6) joints: vec4<u32>,
    @location(7) weights: vec4<f32>,
};

@vertex
fn vs_static(v: StaticVertexIn) -> @builtin(position) vec4<f32> {
    return u_light.light_view_proj * u_light.model * vec4<f32>(v.position, 1.0);
}

@vertex
fn vs_skinned(v: SkinnedVertexIn) -> @builtin(position) vec4<f32> {
    let w = v.weights;
    let skin = u_bones.mats[v.joints.x] * w.x
             + u_bones.mats[v.joints.y] * w.y
             + u_bones.mats[v.joints.z] * w.z
             + u_bones.mats[v.joints.w] * w.w;
    let local_pos = skin * vec4<f32>(v.position, 1.0);
    return u_light.light_view_proj * u_light.model * local_pos;
}
