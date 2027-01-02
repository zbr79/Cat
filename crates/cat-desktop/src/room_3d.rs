use bytemuck::{Pod, Zeroable};
use glam::{Mat4, Vec3};

use crate::assets::LoadedImageRgba;
use crate::num::{u16_count_to_f32, unit_f32_to_u8, usize_to_u32_sat};

pub const FOOD_BOWL_WORLD_POS: Vec3 = Vec3::new(-0.62, 0.0, 0.38);
pub const WATER_BOWL_SEPARATED_POS: Vec3 = Vec3::new(0.66, 0.0, 0.38);
pub const WATER_BOWL_BESIDE_FOOD_POS: Vec3 = Vec3::new(-0.30, 0.0, 0.38);
pub const CARDBOARD_BOX_WORLD_POS: Vec3 = Vec3::new(1.52, 0.0, -0.50);
pub const LITTER_TRAY_WORLD_POS: Vec3 = Vec3::new(1.62, 0.0, -1.18);

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
pub struct RoomVertex {
    pub position: [f32; 3],
    pub normal: [f32; 3],
    pub uv: [f32; 2],
    pub color: [f32; 3],
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RoomTextureKind {
    OakFloor,
    WovenRug,
    PlasterWall,
    FabricSage,
    SisalRope,
    WhiteCeramic,
    SkyGlow,
}

#[derive(Debug, Clone)]
pub struct RoomMeshPart {
    pub name: &'static str,
    pub vertices: Vec<RoomVertex>,
    pub indices: Vec<u32>,
    pub texture: RoomTextureKind,
    pub tint: [f32; 3],
    pub roughness: f32,
    pub uv_scale: [f32; 2],
    pub emissive: f32,
    pub model: Mat4,
    pub casts_shadow: bool,
}

fn push_quad(
    verts: &mut Vec<RoomVertex>,
    idxs: &mut Vec<u32>,
    corners: [Vec3; 4],
    normal: Vec3,
    color: [f32; 3],
) {
    let base = usize_to_u32_sat(verts.len());
    let n = normal.normalize().to_array();
    let [p0, p1, p2, p3] = corners;
    verts.push(RoomVertex {
        position: p0.to_array(),
        normal: n,
        uv: [0.0, 0.0],
        color,
    });
    verts.push(RoomVertex {
        position: p1.to_array(),
        normal: n,
        uv: [1.0, 0.0],
        color,
    });
    verts.push(RoomVertex {
        position: p2.to_array(),
        normal: n,
        uv: [1.0, 1.0],
        color,
    });
    verts.push(RoomVertex {
        position: p3.to_array(),
        normal: n,
        uv: [0.0, 1.0],
        color,
    });
    idxs.extend_from_slice(&[base, base + 1, base + 2, base, base + 2, base + 3]);
}

fn build_box(center: Vec3, half: Vec3, color: [f32; 3]) -> (Vec<RoomVertex>, Vec<u32>) {
    let mut v = Vec::with_capacity(24);
    let mut idx = Vec::with_capacity(36);
    let (cx, cy, cz) = (center.x, center.y, center.z);
    let (hx, hy, hz) = (half.x, half.y, half.z);
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(cx - hx, cy + hy, cz + hz),
            Vec3::new(cx + hx, cy + hy, cz + hz),
            Vec3::new(cx + hx, cy + hy, cz - hz),
            Vec3::new(cx - hx, cy + hy, cz - hz),
        ],
        Vec3::Y,
        color,
    );
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(cx - hx, cy - hy, cz - hz),
            Vec3::new(cx + hx, cy - hy, cz - hz),
            Vec3::new(cx + hx, cy - hy, cz + hz),
            Vec3::new(cx - hx, cy - hy, cz + hz),
        ],
        -Vec3::Y,
        color,
    );
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(cx - hx, cy - hy, cz + hz),
            Vec3::new(cx + hx, cy - hy, cz + hz),
            Vec3::new(cx + hx, cy + hy, cz + hz),
            Vec3::new(cx - hx, cy + hy, cz + hz),
        ],
        Vec3::Z,
        color,
    );
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(cx + hx, cy - hy, cz - hz),
            Vec3::new(cx - hx, cy - hy, cz - hz),
            Vec3::new(cx - hx, cy + hy, cz - hz),
            Vec3::new(cx + hx, cy + hy, cz - hz),
        ],
        -Vec3::Z,
        color,
    );
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(cx + hx, cy - hy, cz + hz),
            Vec3::new(cx + hx, cy - hy, cz - hz),
            Vec3::new(cx + hx, cy + hy, cz - hz),
            Vec3::new(cx + hx, cy + hy, cz + hz),
        ],
        Vec3::X,
        color,
    );
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(cx - hx, cy - hy, cz - hz),
            Vec3::new(cx - hx, cy - hy, cz + hz),
            Vec3::new(cx - hx, cy + hy, cz + hz),
            Vec3::new(cx - hx, cy + hy, cz - hz),
        ],
        -Vec3::X,
        color,
    );
    (v, idx)
}

fn build_cylinder(
    center: Vec3,
    radius_bottom: f32,
    radius_top: f32,
    height: f32,
    segments: usize,
    color: [f32; 3],
) -> (Vec<RoomVertex>, Vec<u32>) {
    let segs = segments.max(8);
    let mut v = Vec::new();
    let mut idx = Vec::new();
    let y0 = center.y;
    let y1 = center.y + height;
    let segs_f = u16_count_to_f32(segs);

    for i in 0..segs {
        let a0 = std::f32::consts::TAU * u16_count_to_f32(i) / segs_f;
        let a1 = std::f32::consts::TAU * u16_count_to_f32(i + 1) / segs_f;
        let (c0, s0) = (a0.cos(), a0.sin());
        let (c1, s1) = (a1.cos(), a1.sin());
        let p0 = Vec3::new(
            center.x + radius_bottom * c0,
            y0,
            center.z + radius_bottom * s0,
        );
        let p1 = Vec3::new(
            center.x + radius_bottom * c1,
            y0,
            center.z + radius_bottom * s1,
        );
        let p2 = Vec3::new(center.x + radius_top * c1, y1, center.z + radius_top * s1);
        let p3 = Vec3::new(center.x + radius_top * c0, y1, center.z + radius_top * s0);
        let nm = Vec3::new(f32::midpoint(c0, c1), 0.0, f32::midpoint(s0, s1));
        push_quad(&mut v, &mut idx, [p1, p0, p3, p2], nm, color);
    }

    let top_center = usize_to_u32_sat(v.len());
    v.push(RoomVertex {
        position: [center.x, y1, center.z],
        normal: [0.0, 1.0, 0.0],
        uv: [0.5, 0.5],
        color,
    });
    for i in 0..=segs {
        let a = std::f32::consts::TAU * u16_count_to_f32(i) / segs_f;
        let (ca, sa) = (a.cos(), a.sin());
        v.push(RoomVertex {
            position: [center.x + radius_top * ca, y1, center.z + radius_top * sa],
            normal: [0.0, 1.0, 0.0],
            uv: [0.5 + 0.5 * ca, 0.5 + 0.5 * sa],
            color,
        });
    }
    for i in 0..segs {
        let iu = usize_to_u32_sat(i);
        idx.extend_from_slice(&[top_center, top_center + 1 + iu + 1, top_center + 1 + iu]);
    }
    (v, idx)
}

fn append_mesh(
    dst_v: &mut Vec<RoomVertex>,
    dst_i: &mut Vec<u32>,
    src_v: Vec<RoomVertex>,
    src_i: Vec<u32>,
) {
    let offset = usize_to_u32_sat(dst_v.len());
    dst_v.extend(src_v);
    for i in src_i {
        dst_i.push(i + offset);
    }
}

fn add_floor_and_walls(parts: &mut Vec<RoomMeshPart>) {
    let (fv, fi) = build_box(
        Vec3::new(0.0, -0.04, 0.0),
        Vec3::new(4.2, 0.04, 4.2),
        [1.0, 1.0, 1.0],
    );
    parts.push(RoomMeshPart {
        name: "OakFloor",
        vertices: fv,
        indices: fi,
        texture: RoomTextureKind::OakFloor,
        tint: [0.94, 0.87, 0.78],
        roughness: 0.62,
        uv_scale: [8.0, 8.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    });

    let (rv, ri) = build_cylinder(
        Vec3::new(0.0, 0.0, 0.04),
        0.76,
        0.74,
        0.011,
        48,
        [1.0, 1.0, 1.0],
    );
    parts.push(RoomMeshPart {
        name: "WovenRug",
        vertices: rv,
        indices: ri,
        texture: RoomTextureKind::WovenRug,
        tint: [0.88, 0.84, 0.78],
        roughness: 0.94,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    });

    let mut wall_v = Vec::new();
    let mut wall_i = Vec::new();
    for (c, h, col) in [
        (
            Vec3::new(0.0, 1.55, -2.55),
            Vec3::new(4.2, 1.55, 0.06),
            [1.0, 1.0, 1.0],
        ),
        (
            Vec3::new(-2.65, 1.55, 0.0),
            Vec3::new(0.06, 1.55, 4.2),
            [0.97, 0.96, 0.94],
        ),
        (
            Vec3::new(2.65, 1.55, 0.0),
            Vec3::new(0.06, 1.55, 4.2),
            [0.96, 0.94, 0.92],
        ),
    ] {
        let (wv, wi) = build_box(c, h, col);
        append_mesh(&mut wall_v, &mut wall_i, wv, wi);
    }
    parts.push(RoomMeshPart {
        name: "Walls",
        vertices: wall_v,
        indices: wall_i,
        texture: RoomTextureKind::PlasterWall,
        tint: [0.91, 0.88, 0.84],
        roughness: 0.90,
        uv_scale: [4.0, 2.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    });
}

fn add_window_assembly(parts: &mut Vec<RoomMeshPart>) {
    let mut trim_v = Vec::new();
    let mut trim_i = Vec::new();
    for (c, h) in [
        (Vec3::new(0.0, 0.055, -2.48), Vec3::new(4.15, 0.055, 0.018)),
        (Vec3::new(-2.58, 0.055, 0.0), Vec3::new(0.018, 0.055, 4.15)),
        (Vec3::new(2.58, 0.055, 0.0), Vec3::new(0.018, 0.055, 4.15)),
        (Vec3::new(-0.30, 0.44, -2.45), Vec3::new(0.86, 0.032, 0.065)),
        (Vec3::new(-0.30, 1.72, -2.46), Vec3::new(0.84, 0.032, 0.04)),
        (Vec3::new(-1.12, 1.08, -2.46), Vec3::new(0.032, 0.66, 0.04)),
        (Vec3::new(0.52, 1.08, -2.46), Vec3::new(0.032, 0.66, 0.04)),
        (Vec3::new(-0.30, 1.08, -2.46), Vec3::new(0.016, 0.62, 0.03)),
        (Vec3::new(-0.30, 1.10, -2.46), Vec3::new(0.80, 0.016, 0.03)),
    ] {
        let (tv, ti) = build_box(c, h, [0.95, 0.93, 0.89]);
        append_mesh(&mut trim_v, &mut trim_i, tv, ti);
    }
    parts.push(RoomMeshPart {
        name: "WindowTrim",
        vertices: trim_v,
        indices: trim_i,
        texture: RoomTextureKind::WhiteCeramic,
        tint: [0.94, 0.91, 0.88],
        roughness: 0.48,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    });

    let (skv, ski) = build_box(
        Vec3::new(-0.30, 1.08, -2.49),
        Vec3::new(0.80, 0.62, 0.008),
        [1.0, 1.0, 1.0],
    );
    parts.push(RoomMeshPart {
        name: "WindowSky",
        vertices: skv,
        indices: ski,
        texture: RoomTextureKind::SkyGlow,
        tint: [0.94, 0.97, 1.0],
        roughness: 0.15,
        uv_scale: [1.0, 1.0],
        emissive: 0.82,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    });
}

fn add_armchair(parts: &mut Vec<RoomMeshPart>) {
    let mut chair_v = Vec::new();
    let mut chair_i = Vec::new();
    for (c, h) in [
        (Vec3::new(-2.25, 0.22, 1.35), Vec3::new(0.34, 0.11, 0.36)),
        (Vec3::new(-2.23, 0.33, 1.35), Vec3::new(0.30, 0.055, 0.32)),
        (Vec3::new(-2.50, 0.56, 1.35), Vec3::new(0.09, 0.25, 0.34)),
        (Vec3::new(-2.25, 0.36, 1.02), Vec3::new(0.33, 0.14, 0.065)),
        (Vec3::new(-2.25, 0.36, 1.68), Vec3::new(0.33, 0.14, 0.065)),
    ] {
        let (cv, ci) = build_box(c, h, [1.0, 1.0, 1.0]);
        append_mesh(&mut chair_v, &mut chair_i, cv, ci);
    }
    parts.push(RoomMeshPart {
        name: "Armchair",
        vertices: chair_v,
        indices: chair_i,
        texture: RoomTextureKind::FabricSage,
        tint: [0.56, 0.62, 0.56],
        roughness: 0.92,
        uv_scale: [4.0, 4.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: true,
    });

    let mut legs_v = Vec::new();
    let mut legs_i = Vec::new();
    for (lx, lz) in [(-1.97, 1.05), (-1.97, 1.65), (-2.51, 1.05), (-2.51, 1.65)] {
        let (lv, li) = build_cylinder(
            Vec3::new(lx, 0.0, lz),
            0.018,
            0.028,
            0.12,
            12,
            [0.45, 0.30, 0.18],
        );
        append_mesh(&mut legs_v, &mut legs_i, lv, li);
    }
    parts.push(RoomMeshPart {
        name: "ChairLegs",
        vertices: legs_v,
        indices: legs_i,
        texture: RoomTextureKind::OakFloor,
        tint: [0.50, 0.34, 0.20],
        roughness: 0.45,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: true,
    });

    let (pil_v, pil_i) = build_box(
        Vec3::new(-2.37, 0.48, 1.37),
        Vec3::new(0.055, 0.14, 0.16),
        [0.94, 0.89, 0.83],
    );
    parts.push(RoomMeshPart {
        name: "ThrowPillow",
        vertices: pil_v,
        indices: pil_i,
        texture: RoomTextureKind::WovenRug,
        tint: [0.90, 0.84, 0.76],
        roughness: 0.92,
        uv_scale: [1.5, 1.5],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: true,
    });
}

fn add_cat_tree(parts: &mut Vec<RoomMeshPart>) {
    let mut tree_sisal_v = Vec::new();
    let mut tree_sisal_i = Vec::new();
    let (p1v, p1i) = build_cylinder(
        Vec3::new(1.96, 0.04, -2.06),
        0.055,
        0.055,
        0.86,
        20,
        [1.0, 1.0, 1.0],
    );
    let (p2v, p2i) = build_cylinder(
        Vec3::new(2.18, 0.04, -1.96),
        0.045,
        0.045,
        0.46,
        20,
        [1.0, 1.0, 1.0],
    );
    append_mesh(&mut tree_sisal_v, &mut tree_sisal_i, p1v, p1i);
    append_mesh(&mut tree_sisal_v, &mut tree_sisal_i, p2v, p2i);
    parts.push(RoomMeshPart {
        name: "CatTreePosts",
        vertices: tree_sisal_v,
        indices: tree_sisal_i,
        texture: RoomTextureKind::SisalRope,
        tint: [0.82, 0.69, 0.52],
        roughness: 0.92,
        uv_scale: [2.0, 6.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: true,
    });

    let mut tree_plush_v = Vec::new();
    let mut tree_plush_i = Vec::new();
    for (c, h) in [
        (Vec3::new(2.05, 0.025, -2.02), Vec3::new(0.32, 0.025, 0.26)),
        (Vec3::new(2.18, 0.50, -1.96), Vec3::new(0.20, 0.025, 0.18)),
        (Vec3::new(1.96, 0.90, -2.06), Vec3::new(0.24, 0.028, 0.22)),
    ] {
        let (tv, ti) = build_box(c, h, [0.92, 0.88, 0.82]);
        append_mesh(&mut tree_plush_v, &mut tree_plush_i, tv, ti);
    }
    parts.push(RoomMeshPart {
        name: "CatTreePlush",
        vertices: tree_plush_v,
        indices: tree_plush_i,
        texture: RoomTextureKind::WovenRug,
        tint: [0.89, 0.84, 0.77],
        roughness: 0.94,
        uv_scale: [1.5, 1.5],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: true,
    });
}

fn add_bowls(parts: &mut Vec<RoomMeshPart>) {
    let (fbv, fbi) = build_cylinder(Vec3::ZERO, 0.105, 0.095, 0.042, 28, [0.94, 0.92, 0.88]);
    parts.push(RoomMeshPart {
        name: "FoodBowl",
        vertices: fbv,
        indices: fbi,
        texture: RoomTextureKind::WhiteCeramic,
        tint: [0.94, 0.90, 0.86],
        roughness: 0.24,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::from_translation(FOOD_BOWL_WORLD_POS),
        casts_shadow: true,
    });

    let (fmv, fmi) = build_cylinder(
        Vec3::new(0.0, 0.026, 0.0),
        0.078,
        0.064,
        0.022,
        24,
        [0.76, 0.45, 0.32],
    );
    parts.push(RoomMeshPart {
        name: "FoodMound",
        vertices: fmv,
        indices: fmi,
        texture: RoomTextureKind::SisalRope,
        tint: [0.84, 0.48, 0.35],
        roughness: 0.72,
        uv_scale: [2.0, 2.0],
        emissive: 0.0,
        model: Mat4::from_translation(FOOD_BOWL_WORLD_POS),
        casts_shadow: false,
    });

    let (wbv, wbi) = build_cylinder(Vec3::ZERO, 0.11, 0.10, 0.052, 28, [0.86, 0.91, 0.94]);
    parts.push(RoomMeshPart {
        name: "WaterBowl",
        vertices: wbv,
        indices: wbi,
        texture: RoomTextureKind::WhiteCeramic,
        tint: [0.84, 0.90, 0.94],
        roughness: 0.18,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::from_translation(WATER_BOWL_SEPARATED_POS),
        casts_shadow: true,
    });

    let (wsv, wsi) = build_cylinder(
        Vec3::new(0.0, 0.042, 0.0),
        0.086,
        0.086,
        0.010,
        24,
        [0.42, 0.76, 0.92],
    );
    parts.push(RoomMeshPart {
        name: "WaterSurface",
        vertices: wsv,
        indices: wsi,
        texture: RoomTextureKind::SkyGlow,
        tint: [0.52, 0.82, 0.94],
        roughness: 0.10,
        uv_scale: [1.0, 1.0],
        emissive: 0.10,
        model: Mat4::from_translation(WATER_BOWL_SEPARATED_POS),
        casts_shadow: false,
    });
}

fn add_room_props(parts: &mut Vec<RoomMeshPart>) {
    let mut box_v = Vec::new();
    let mut box_i = Vec::new();
    for (c, h) in [
        (Vec3::new(0.0, 0.008, 0.0), Vec3::new(0.22, 0.008, 0.18)),
        (Vec3::new(-0.21, 0.075, 0.0), Vec3::new(0.01, 0.075, 0.18)),
        (Vec3::new(0.21, 0.075, 0.0), Vec3::new(0.01, 0.075, 0.18)),
        (Vec3::new(0.0, 0.075, -0.17), Vec3::new(0.22, 0.075, 0.01)),
        (Vec3::new(0.0, 0.055, 0.17), Vec3::new(0.22, 0.055, 0.01)),
    ] {
        let (bv, bi) = build_box(c, h, [0.76, 0.60, 0.42]);
        append_mesh(&mut box_v, &mut box_i, bv, bi);
    }
    parts.push(RoomMeshPart {
        name: "CardboardBox",
        vertices: box_v,
        indices: box_i,
        texture: RoomTextureKind::SisalRope,
        tint: [0.74, 0.58, 0.40],
        roughness: 0.92,
        uv_scale: [1.5, 1.5],
        emissive: 0.0,
        model: Mat4::from_translation(CARDBOARD_BOX_WORLD_POS),
        casts_shadow: true,
    });

    let mut tray_v = Vec::new();
    let mut tray_i = Vec::new();
    for (c, h, col) in [
        (
            Vec3::new(0.0, 0.025, 0.0),
            Vec3::new(0.20, 0.025, 0.16),
            [0.84, 0.82, 0.78],
        ),
        (
            Vec3::new(0.0, 0.055, 0.0),
            Vec3::new(0.18, 0.008, 0.14),
            [0.78, 0.74, 0.66],
        ),
    ] {
        let (tv, ti) = build_box(c, h, col);
        append_mesh(&mut tray_v, &mut tray_i, tv, ti);
    }
    parts.push(RoomMeshPart {
        name: "LitterTray",
        vertices: tray_v,
        indices: tray_i,
        texture: RoomTextureKind::WhiteCeramic,
        tint: [0.85, 0.84, 0.82],
        roughness: 0.55,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::from_translation(LITTER_TRAY_WORLD_POS),
        casts_shadow: true,
    });

    let (tyv, tyi) = build_cylinder(Vec3::ZERO, 0.032, 0.028, 0.044, 18, [0.92, 0.36, 0.32]);
    parts.push(RoomMeshPart {
        name: "ToyBall",
        vertices: tyv,
        indices: tyi,
        texture: RoomTextureKind::WovenRug,
        tint: [0.92, 0.36, 0.32],
        roughness: 0.82,
        uv_scale: [2.0, 2.0],
        emissive: 0.05,
        model: Mat4::from_translation(Vec3::new(0.0, -2.0, 0.0)),
        casts_shadow: false,
    });
}

fn add_floor_lamp(parts: &mut Vec<RoomMeshPart>) {
    let (lpv, lpi) = build_cylinder(
        Vec3::new(2.32, 0.0, -2.18),
        0.022,
        0.016,
        1.24,
        16,
        [0.36, 0.25, 0.16],
    );
    parts.push(RoomMeshPart {
        name: "LampPole",
        vertices: lpv,
        indices: lpi,
        texture: RoomTextureKind::OakFloor,
        tint: [0.55, 0.40, 0.26],
        roughness: 0.48,
        uv_scale: [1.0, 3.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: true,
    });
    let (lsv, lsi) = build_cylinder(
        Vec3::new(2.32, 1.18, -2.18),
        0.17,
        0.11,
        0.24,
        24,
        [1.0, 0.94, 0.82],
    );
    parts.push(RoomMeshPart {
        name: "LampShade",
        vertices: lsv,
        indices: lsi,
        texture: RoomTextureKind::WovenRug,
        tint: [0.96, 0.88, 0.74],
        roughness: 0.82,
        uv_scale: [1.0, 1.0],
        emissive: 0.45,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    });
}

#[must_use]
pub fn build_living_room_scene() -> Vec<RoomMeshPart> {
    let mut parts = Vec::new();
    add_floor_and_walls(&mut parts);
    add_window_assembly(&mut parts);
    add_armchair(&mut parts);
    add_cat_tree(&mut parts);
    add_bowls(&mut parts);
    add_room_props(&mut parts);
    add_floor_lamp(&mut parts);
    parts
}

#[must_use]
pub fn build_photo_studio_scene() -> Vec<RoomMeshPart> {
    let mut v = Vec::with_capacity(4);
    let mut idx = Vec::with_capacity(6);
    push_quad(
        &mut v,
        &mut idx,
        [
            Vec3::new(-9.0, 0.0, 9.0),
            Vec3::new(9.0, 0.0, 9.0),
            Vec3::new(9.0, 0.0, -9.0),
            Vec3::new(-9.0, 0.0, -9.0),
        ],
        Vec3::Y,
        [1.0, 1.0, 1.0],
    );
    vec![RoomMeshPart {
        name: "studio_cyclorama_floor",
        vertices: v,
        indices: idx,
        texture: RoomTextureKind::WhiteCeramic,
        tint: [0.745, 0.728, 0.708],
        roughness: 0.96,
        uv_scale: [1.0, 1.0],
        emissive: 0.0,
        model: Mat4::IDENTITY,
        casts_shadow: false,
    }]
}

#[must_use]
pub fn generate_room_texture(kind: RoomTextureKind) -> LoadedImageRgba {
    let size = 256_usize;
    let size_u32 = usize_to_u32_sat(size);
    let size_f = u16_count_to_f32(size);
    let mut rgba = Vec::with_capacity(size * size * 4);

    for row in 0..size {
        let tex_v = u16_count_to_f32(row) / size_f;
        for col in 0..size {
            let tex_u = u16_count_to_f32(col) / size_f;
            let [red, green, blue] = match kind {
                RoomTextureKind::OakFloor => {
                    let plank_idx = ((tex_v * 6.0).floor()).rem_euclid(6.0);
                    let plank_seam = if (tex_v * 6.0).fract() < 0.025 {
                        0.70
                    } else {
                        1.0
                    };
                    let stagger = (tex_u + plank_idx * 0.37).fract();
                    let end_seam = if stagger < 0.012 { 0.76 } else { 1.0 };
                    let grain = ((tex_u * 26.0 + (tex_v * 42.0).sin() * 0.4).sin() * 0.5 + 0.5)
                        * 0.14
                        + ((tex_v * 110.0 + plank_idx * 3.1).sin() * 0.5 + 0.5) * 0.05;
                    let plank_var = ((plank_idx * 1.73).sin() * 0.5 + 0.5) * 0.10;
                    let shade = (0.82 + grain - plank_var) * plank_seam * end_seam;
                    [0.72 * shade, 0.52 * shade, 0.35 * shade]
                }
                RoomTextureKind::WovenRug => {
                    let dx = tex_u - 0.5;
                    let dy = tex_v - 0.5;
                    let rad = dx.hypot(dy);
                    let warp = ((tex_u * 140.0).sin() * 0.5 + 0.5) * 0.035;
                    let weft = ((tex_v * 140.0).sin() * 0.5 + 0.5) * 0.035;
                    let slub = ((tex_u * 37.0 + tex_v * 29.0).sin() * 0.5 + 0.5) * 0.025;
                    let rim = if rad > 0.42 { -0.05 } else { 0.0 };
                    let shade = 0.84 + warp + weft + slub + rim;
                    [0.84 * shade, 0.78 * shade, 0.70 * shade]
                }
                RoomTextureKind::PlasterWall => {
                    let n = ((tex_u * 19.0).sin() * (tex_v * 23.0).cos() * 0.5 + 0.5) * 0.04;
                    [0.90 + n, 0.87 + n, 0.82 + n]
                }
                RoomTextureKind::FabricSage => {
                    let weave = (((tex_u * 90.0).sin() * 0.5 + 0.5)
                        + ((tex_v * 90.0).sin() * 0.5 + 0.5))
                        * 0.06;
                    [0.86 + weave, 0.90 + weave, 0.86 + weave]
                }
                RoomTextureKind::SisalRope => {
                    let rope = (tex_v * 96.0 + (tex_u * 12.0).sin() * 0.8).sin() * 0.5 + 0.5;
                    let shade = 0.76 + rope * 0.22;
                    [0.90 * shade, 0.80 * shade, 0.65 * shade]
                }
                RoomTextureKind::WhiteCeramic => [0.94, 0.93, 0.91],
                RoomTextureKind::SkyGlow => {
                    let sky = 1.0 - tex_v * 0.35;
                    [0.74 * sky + 0.22, 0.86 * sky + 0.12, 0.98]
                }
            };
            rgba.push(unit_f32_to_u8(red));
            rgba.push(unit_f32_to_u8(green));
            rgba.push(unit_f32_to_u8(blue));
            rgba.push(255);
        }
    }

    LoadedImageRgba {
        width: size_u32,
        height: size_u32,
        rgba,
    }
}
