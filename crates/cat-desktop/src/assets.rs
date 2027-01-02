use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use bytemuck::{Pod, Zeroable};
use glam::{Mat4, Quat, Vec3};
use gltf::accessor::{DataType, Dimensions};
use gltf::animation::Interpolation as GltfInterpolation;
use gltf::animation::util::ReadOutputs;

use crate::num::{u16_count_to_f32, unit_f32_to_u8, usize_to_u32_sat};

pub const MAX_BONES: usize = 64;

pub const CANONICAL_V4_BONES: [&str; 45] = [
    "Root",
    "Pelvis",
    "Spine1",
    "Spine2",
    "Spine3",
    "Chest",
    "Neck1",
    "Neck2",
    "Head",
    "Jaw",
    "Eye_L",
    "Eye_R",
    "Eyelid_Up_L",
    "Eyelid_Up_R",
    "Eyelid_Lo_L",
    "Eyelid_Lo_R",
    "Ear_L",
    "Ear_R",
    "Scapula_L",
    "Scapula_R",
    "UpperArm_L",
    "UpperArm_R",
    "Forearm_L",
    "Forearm_R",
    "Carpus_L",
    "Carpus_R",
    "ForeDigits_L",
    "ForeDigits_R",
    "Hip_L",
    "Hip_R",
    "Thigh_L",
    "Thigh_R",
    "Hock_L",
    "Hock_R",
    "HindDigits_L",
    "HindDigits_R",
    "Tail1",
    "Tail2",
    "Tail3",
    "Tail4",
    "Tail5",
    "Tail6",
    "Tail7",
    "Belly_Pouch",
    "Ribcage_Breath",
];

const DEFAULT_MORPH_NAMES: [&str; 4] = [
    "Morph_CobbyBSH",
    "Morph_DollPersian",
    "Morph_RegalRagdoll",
    "Morph_SleekTabby",
];

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
pub struct CatVertex {
    pub position: [f32; 3],
    pub normal: [f32; 3],
    pub uv: [f32; 2],
    pub uv1: [f32; 2],
    pub fur_attr: [f32; 3],
    pub card_zone: [f32; 3],
    pub joints: [u32; 4],
    pub weights: [f32; 4],
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CatPartKind {
    Body,
    IrisLeft,
    IrisRight,
    Cornea,
    EyeRim,
    EyelidUpperLeft,
    EyelidUpperRight,
    EyelidLowerLeft,
    EyelidLowerRight,
    Eyelid,
    FurCards,
    Whiskers,
}

impl CatPartKind {
    #[must_use]
    pub const fn is_eyelid(self) -> bool {
        matches!(
            self,
            Self::EyelidUpperLeft
                | Self::EyelidUpperRight
                | Self::EyelidLowerLeft
                | Self::EyelidLowerRight
                | Self::Eyelid
        )
    }

    #[must_use]
    pub const fn casts_opaque_shadow(self) -> bool {
        matches!(self, Self::Body)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct MorphWeights {
    pub cobby_bsh: f32,
    pub doll_persian: f32,
    pub regal_ragdoll: f32,
    pub sleek_tabby: f32,
}

impl MorphWeights {
    #[must_use]
    pub fn weight_for_name(self, name: &str) -> f32 {
        let lower = name.to_ascii_lowercase();
        if lower.contains("cobby") || lower.contains("bsh") {
            self.cobby_bsh
        } else if lower.contains("persian") {
            self.doll_persian
        } else if lower.contains("ragdoll") {
            self.regal_ragdoll
        } else if lower.contains("tabby") || lower.contains("sleek") {
            self.sleek_tabby
        } else {
            0.0
        }
    }

    #[must_use]
    pub fn normalized(self) -> Self {
        let sum = self.cobby_bsh.max(0.0)
            + self.doll_persian.max(0.0)
            + self.regal_ragdoll.max(0.0)
            + self.sleek_tabby.max(0.0);
        if sum <= 1.0 {
            return Self {
                cobby_bsh: self.cobby_bsh.max(0.0),
                doll_persian: self.doll_persian.max(0.0),
                regal_ragdoll: self.regal_ragdoll.max(0.0),
                sleek_tabby: self.sleek_tabby.max(0.0),
            };
        }
        Self {
            cobby_bsh: self.cobby_bsh.max(0.0) / sum,
            doll_persian: self.doll_persian.max(0.0) / sum,
            regal_ragdoll: self.regal_ragdoll.max(0.0) / sum,
            sleek_tabby: self.sleek_tabby.max(0.0) / sum,
        }
    }
}

#[derive(Debug, Clone)]
pub struct MorphTargetDelta {
    pub name: String,
    pub position_deltas: Vec<[f32; 3]>,
    pub normal_deltas: Vec<[f32; 3]>,
}

#[derive(Debug, Clone)]
pub struct CatSubmesh {
    pub name: String,
    pub kind: CatPartKind,
    pub vertices: Vec<CatVertex>,
    pub indices: Vec<u32>,
    pub morph_targets: Vec<MorphTargetDelta>,
}

impl CatSubmesh {
    pub fn apply_morph_weights(&self, weights: MorphWeights, out: &mut Vec<CatVertex>) {
        out.clear();
        out.extend_from_slice(&self.vertices);
        if self.morph_targets.is_empty() {
            return;
        }
        let norm_w = weights.normalized();
        for target in &self.morph_targets {
            let w = norm_w.weight_for_name(&target.name);
            if w.abs() < 1e-5 {
                continue;
            }
            for (idx, vert) in out.iter_mut().enumerate() {
                if let Some(dp) = target.position_deltas.get(idx) {
                    vert.position[0] += dp[0] * w;
                    vert.position[1] += dp[1] * w;
                    vert.position[2] += dp[2] * w;
                }
                if let Some(dn) = target.normal_deltas.get(idx) {
                    vert.normal[0] += dn[0] * w;
                    vert.normal[1] += dn[1] * w;
                    vert.normal[2] += dn[2] * w;
                }
            }
        }
        for vert in out.iter_mut() {
            let n = Vec3::from_array(vert.normal).normalize_or_zero();
            if n.length_squared() > 1e-6 {
                vert.normal = n.to_array();
            }
        }
    }
}

#[derive(Debug, Clone)]
pub struct NodeRest {
    pub name: String,
    pub parent: Option<usize>,
    pub translation: Vec3,
    pub rotation: Quat,
    pub scale: Vec3,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AnimInterpolation {
    Linear,
    Step,
    CubicSpline,
}

#[derive(Debug, Clone)]
pub enum AnimValues {
    Translations(Vec<Vec3>),
    Rotations(Vec<Quat>),
    Scales(Vec<Vec3>),
    MorphWeights(Vec<f32>),
}

#[derive(Debug, Clone)]
pub struct AnimChannel {
    pub node_index: usize,
    pub interpolation: AnimInterpolation,
    pub times: Vec<f32>,
    pub values: AnimValues,
}

#[derive(Debug, Clone)]
pub struct AnimClip {
    pub name: String,
    pub duration: f32,
    pub channels: Vec<AnimChannel>,
}

#[derive(Debug, Clone)]
pub struct CatRigAsset {
    pub submeshes: Vec<CatSubmesh>,
    pub nodes: Vec<NodeRest>,
    pub bone_map: BTreeMap<String, usize>,
    pub topo_order: Vec<usize>,
    pub joint_nodes: Vec<usize>,
    pub inverse_bind_mats: Vec<Mat4>,
    pub clips: BTreeMap<String, AnimClip>,
}

impl CatRigAsset {
    #[must_use]
    pub fn bone_node(&self, name: &str) -> Option<usize> {
        self.bone_map.get(name).copied()
    }

    #[must_use]
    pub fn first_bone_node(&self, candidates: &[&str]) -> Option<usize> {
        for &name in candidates {
            if let Some(&idx) = self.bone_map.get(name) {
                return Some(idx);
            }
        }
        None
    }
}

#[derive(Debug, Clone, Copy)]
pub struct BreedSpec {
    pub id: &'static str,
    pub display_name: &'static str,
    pub coat_file: &'static str,
    pub iris_left: &'static str,
    pub iris_right: &'static str,
    pub fur_scale: f32,
    pub eyelid_rgb: [f32; 3],
    pub eye_rim_rgb: [f32; 3],
    pub core_breed_idx: u8,
    pub morph_weights: MorphWeights,
    pub walk_clip: &'static str,
    pub walk_speed: f32,
    pub agouti_sheen: f32,
    pub ear_sss_melanin: f32,
    pub is_blue_eye_tapetum: bool,
}

pub const BREED_SPECS: [BreedSpec; 9] = [
    BreedSpec {
        id: "ragdoll",
        display_name: "Ragdoll (Seal Bicolor)",
        coat_file: "01_ragdoll.png",
        iris_left: "iris_blue.png",
        iris_right: "iris_blue.png",
        fur_scale: 1.28,
        eyelid_rgb: [0.18, 0.12, 0.09],
        eye_rim_rgb: [0.14, 0.09, 0.07],
        core_breed_idx: 0,
        morph_weights: MorphWeights {
            cobby_bsh: 0.0,
            doll_persian: 0.0,
            regal_ragdoll: 1.0,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Plush",
        walk_speed: 0.1534,
        agouti_sheen: 0.24,
        ear_sss_melanin: 0.45,
        is_blue_eye_tapetum: true,
    },
    BreedSpec {
        id: "bsh_blue_white",
        display_name: "Blue-White British Shorthair",
        coat_file: "02_bsh_blue_white.png",
        iris_left: "iris_copper.png",
        iris_right: "iris_copper.png",
        fur_scale: 0.82,
        eyelid_rgb: [0.22, 0.26, 0.32],
        eye_rim_rgb: [0.16, 0.18, 0.22],
        core_breed_idx: 1,
        morph_weights: MorphWeights {
            cobby_bsh: 1.0,
            doll_persian: 0.0,
            regal_ragdoll: 0.0,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Cobby",
        walk_speed: 0.1370,
        agouti_sheen: 0.34,
        ear_sss_melanin: 0.38,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "blh_cream_white",
        display_name: "Cream-White British Longhair",
        coat_file: "03_blh_cream_white.png",
        iris_left: "iris_copper.png",
        iris_right: "iris_copper.png",
        fur_scale: 1.22,
        eyelid_rgb: [0.74, 0.62, 0.48],
        eye_rim_rgb: [0.58, 0.42, 0.36],
        core_breed_idx: 2,
        morph_weights: MorphWeights {
            cobby_bsh: 0.82,
            doll_persian: 0.18,
            regal_ragdoll: 0.0,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Plush",
        walk_speed: 0.1480,
        agouti_sheen: 0.28,
        ear_sss_melanin: 0.90,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "ginger_tabby",
        display_name: "Ginger Tabby",
        coat_file: "04_ginger_tabby.png",
        iris_left: "iris_gold.png",
        iris_right: "iris_gold.png",
        fur_scale: 0.92,
        eyelid_rgb: [0.58, 0.32, 0.16],
        eye_rim_rgb: [0.36, 0.20, 0.12],
        core_breed_idx: 3,
        morph_weights: MorphWeights {
            cobby_bsh: 0.0,
            doll_persian: 0.0,
            regal_ragdoll: 0.0,
            sleek_tabby: 1.0,
        },
        walk_clip: "Walk_Brisk",
        walk_speed: 0.2516,
        agouti_sheen: 0.56,
        ear_sss_melanin: 0.82,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "persian_oddeye",
        display_name: "Odd-Eye White Persian (Qiuqiu)",
        coat_file: "05_persian_oddeye.png",
        iris_left: "iris_blue.png",
        iris_right: "iris_gold.png",
        fur_scale: 1.38,
        eyelid_rgb: [0.84, 0.74, 0.72],
        eye_rim_rgb: [0.76, 0.56, 0.58],
        core_breed_idx: 4,
        morph_weights: MorphWeights {
            cobby_bsh: 0.0,
            doll_persian: 1.0,
            regal_ragdoll: 0.0,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Plush",
        walk_speed: 0.1420,
        agouti_sheen: 0.20,
        ear_sss_melanin: 1.00,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "golden_tabby",
        display_name: "Golden Tabby Persian (Huahua)",
        coat_file: "06_golden_tabby.png",
        iris_left: "iris_emerald.png",
        iris_right: "iris_emerald.png",
        fur_scale: 1.24,
        eyelid_rgb: [0.46, 0.34, 0.22],
        eye_rim_rgb: [0.09, 0.08, 0.08],
        core_breed_idx: 5,
        morph_weights: MorphWeights {
            cobby_bsh: 0.45,
            doll_persian: 0.55,
            regal_ragdoll: 0.0,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Plush",
        walk_speed: 0.1534,
        agouti_sheen: 0.62,
        ear_sss_melanin: 0.78,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "tuxedo_longhair",
        display_name: "Tuxedo Longhair (Feifei)",
        coat_file: "07_tuxedo_longhair.png",
        iris_left: "iris_gold.png",
        iris_right: "iris_gold.png",
        fur_scale: 1.18,
        eyelid_rgb: [0.12, 0.12, 0.14],
        eye_rim_rgb: [0.08, 0.08, 0.09],
        core_breed_idx: 6,
        morph_weights: MorphWeights {
            cobby_bsh: 0.0,
            doll_persian: 0.0,
            regal_ragdoll: 0.45,
            sleek_tabby: 0.55,
        },
        walk_clip: "Walk_Brisk",
        walk_speed: 0.2200,
        agouti_sheen: 0.46,
        ear_sss_melanin: 0.26,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "silver_chinchilla",
        display_name: "Silver Chinchilla (Tangtang)",
        coat_file: "08_silver_chinchilla.png",
        iris_left: "iris_emerald.png",
        iris_right: "iris_emerald.png",
        fur_scale: 1.30,
        eyelid_rgb: [0.62, 0.64, 0.68],
        eye_rim_rgb: [0.08, 0.08, 0.09],
        core_breed_idx: 7,
        morph_weights: MorphWeights {
            cobby_bsh: 0.35,
            doll_persian: 0.65,
            regal_ragdoll: 0.0,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Plush",
        walk_speed: 0.1534,
        agouti_sheen: 0.74,
        ear_sss_melanin: 0.72,
        is_blue_eye_tapetum: false,
    },
    BreedSpec {
        id: "seal_himalayan",
        display_name: "Seal Point Himalayan (Taotao)",
        coat_file: "09_seal_himalayan.png",
        iris_left: "iris_blue.png",
        iris_right: "iris_blue.png",
        fur_scale: 1.26,
        eyelid_rgb: [0.15, 0.10, 0.08],
        eye_rim_rgb: [0.10, 0.07, 0.06],
        core_breed_idx: 8,
        morph_weights: MorphWeights {
            cobby_bsh: 0.0,
            doll_persian: 0.75,
            regal_ragdoll: 0.25,
            sleek_tabby: 0.0,
        },
        walk_clip: "Walk_Plush",
        walk_speed: 0.1480,
        agouti_sheen: 0.24,
        ear_sss_melanin: 0.22,
        is_blue_eye_tapetum: true,
    },
];

#[derive(Debug, Clone)]
pub struct LoadedImageRgba {
    pub width: u32,
    pub height: u32,
    pub rgba: Vec<u8>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MapSource {
    Disk,
    DefaultFallback,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct V4MapPresence {
    pub flow_len: MapSource,
    pub root_ao: MapSource,
    pub clump_nrm: MapSource,
    pub fur_card_atlas: MapSource,
}

#[derive(Debug, Clone)]
pub struct OptionalV4Maps {
    pub flow_len: LoadedImageRgba,
    pub root_ao: LoadedImageRgba,
    pub clump_nrm: LoadedImageRgba,
    pub fur_card_atlas: LoadedImageRgba,
    pub presence: V4MapPresence,
}

pub fn load_rgba_image(path: &Path) -> Result<LoadedImageRgba, String> {
    let img = image::open(path)
        .map_err(|err| format!("failed to open texture {}: {err}", path.display()))?
        .to_rgba8();
    let (width, height) = img.dimensions();
    Ok(LoadedImageRgba {
        width,
        height,
        rgba: img.into_raw(),
    })
}

pub fn load_texture_in_dir(tex_dir: &Path, filename: &str) -> Result<LoadedImageRgba, String> {
    let primary = tex_dir.join(filename);
    if primary.is_file() {
        return load_rgba_image(&primary);
    }
    let alt = primary.with_extension("jpg");
    if alt != primary && alt.is_file() {
        return load_rgba_image(&alt);
    }
    Err(format!(
        "missing texture; tried {} and {}",
        primary.display(),
        alt.display()
    ))
}

pub fn load_iris_texture_in_dir(tex_dir: &Path, filename: &str) -> Result<LoadedImageRgba, String> {
    if let Ok(img) = load_texture_in_dir(tex_dir, filename) {
        return Ok(img);
    }
    let fallbacks: &[&str] = match filename {
        "iris_gold.png" => &["iris_amber.png", "iris_copper.png"],
        "iris_emerald.png" => &["iris_bluegrey.png", "iris_violet.png", "iris_amber.png"],
        "iris_amber.png" => &["iris_gold.png", "iris_copper.png"],
        "iris_bluegrey.png" | "iris_violet.png" => &["iris_emerald.png", "iris_blue.png"],
        _ => &[],
    };
    for &fallback in fallbacks {
        if let Ok(img) = load_texture_in_dir(tex_dir, fallback) {
            return Ok(img);
        }
    }
    load_texture_in_dir(tex_dir, filename)
}

#[must_use]
pub fn load_optional_v4_maps(
    tex_dir: &Path,
    fallback_normal: Option<&LoadedImageRgba>,
) -> OptionalV4Maps {
    let (flow_len, flow_src) = match load_texture_in_dir(tex_dir, "cat_flow_len_1k.png") {
        Ok(img) => (img, MapSource::Disk),
        Err(_) => (default_flow_len_map(), MapSource::DefaultFallback),
    };
    let (root_ao, ao_src) = match load_texture_in_dir(tex_dir, "cat_root_ao_1k.png") {
        Ok(img) => (img, MapSource::Disk),
        Err(_) => (default_root_ao_map(), MapSource::DefaultFallback),
    };
    let (clump_nrm, nrm_src) = match load_texture_in_dir(tex_dir, "cat_clump_nrm_1k.png") {
        Ok(img) => (img, MapSource::Disk),
        Err(_) => (
            fallback_normal.cloned().unwrap_or_else(default_flat_normal),
            MapSource::DefaultFallback,
        ),
    };
    let (fur_card_atlas, card_src) = match load_texture_in_dir(tex_dir, "fur_card_atlas.png") {
        Ok(img) => (img, MapSource::Disk),
        Err(_) => match load_texture_in_dir(tex_dir, "fur_card_sheet.png") {
            Ok(img) => (img, MapSource::Disk),
            Err(_) => (default_fur_card_atlas(), MapSource::DefaultFallback),
        },
    };
    OptionalV4Maps {
        flow_len,
        root_ao,
        clump_nrm,
        fur_card_atlas,
        presence: V4MapPresence {
            flow_len: flow_src,
            root_ao: ao_src,
            clump_nrm: nrm_src,
            fur_card_atlas: card_src,
        },
    }
}

#[must_use]
pub fn default_flow_len_map() -> LoadedImageRgba {
    let size = 64_usize;
    let size_f = u16_count_to_f32(size);
    let mut rgba = Vec::with_capacity(size * size * 4);
    for y in 0..size {
        let v = u16_count_to_f32(y) / size_f;
        for x in 0..size {
            let u = u16_count_to_f32(x) / size_f;
            let wave = ((u * 18.0 + v * 7.0).sin() * 0.5 + 0.5) * 0.14;
            let clump = ((u * 32.0).sin() * (v * 32.0).cos() * 0.5 + 0.5) * 0.25 + 0.65;
            rgba.push(unit_f32_to_u8(0.50 + (wave - 0.07) * 0.35));
            rgba.push(unit_f32_to_u8(0.76));
            rgba.push(unit_f32_to_u8(0.78));
            rgba.push(unit_f32_to_u8(clump));
        }
    }
    LoadedImageRgba {
        width: usize_to_u32_sat(size),
        height: usize_to_u32_sat(size),
        rgba,
    }
}

#[must_use]
pub fn default_root_ao_map() -> LoadedImageRgba {
    let size = 32_usize;
    let mut rgba = Vec::with_capacity(size * size * 4);
    for _ in 0..(size * size) {
        rgba.extend_from_slice(&[232, 230, 228, 255]);
    }
    LoadedImageRgba {
        width: usize_to_u32_sat(size),
        height: usize_to_u32_sat(size),
        rgba,
    }
}

#[must_use]
pub fn default_flat_normal() -> LoadedImageRgba {
    LoadedImageRgba {
        width: 4,
        height: 4,
        rgba: [128, 128, 255, 255].repeat(16),
    }
}

#[must_use]
pub fn default_fur_card_atlas() -> LoadedImageRgba {
    let size = 128_usize;
    let size_f = u16_count_to_f32(size);
    let mut rgba = Vec::with_capacity(size * size * 4);
    for y in 0..size {
        let v = u16_count_to_f32(y) / size_f;
        let tip = 1.0 - v;
        for x in 0..size {
            let u = u16_count_to_f32(x) / size_f;
            let cell_u = (u * 4.0).fract();
            let dx = (cell_u - 0.5).abs() * 2.0;
            let half_w = (1.0 - tip.powf(1.35)).clamp(0.06, 1.0);
            let strands = ((cell_u * 48.0 + tip * 5.0).sin() * 0.5 + 0.5) * 0.35 + 0.65;
            let root_fade = (tip * 6.0).clamp(0.0, 1.0);
            let tip_fade = ((1.0 - tip) * 3.5).clamp(0.0, 1.0);
            let width_mask = (1.0 - (dx / half_w).clamp(0.0, 1.0)).powf(0.65);
            let alpha = (width_mask * strands * root_fade * tip_fade).clamp(0.0, 1.0);
            let shade = (0.62 + 0.38 * tip) * (0.85 + 0.15 * strands);
            rgba.push(unit_f32_to_u8(shade));
            rgba.push(unit_f32_to_u8(tip));
            rgba.push(unit_f32_to_u8(0.75));
            rgba.push(unit_f32_to_u8(alpha));
        }
    }
    LoadedImageRgba {
        width: usize_to_u32_sat(size),
        height: usize_to_u32_sat(size),
        rgba,
    }
}

#[derive(Debug, Clone)]
pub struct OptionalV4AuxMaps {
    pub flow_len: LoadedImageRgba,
    pub root_ao: LoadedImageRgba,
    pub fur_card_atlas: LoadedImageRgba,
}

#[must_use]
pub fn load_optional_v4_aux_maps(tex_dir: &Path) -> OptionalV4AuxMaps {
    let flow_len = load_texture_in_dir(tex_dir, "cat_flow_len_1k.png")
        .unwrap_or_else(|_| default_flow_len_map());
    let root_ao = load_texture_in_dir(tex_dir, "cat_root_ao_1k.png")
        .unwrap_or_else(|_| default_root_ao_map());
    let fur_card_atlas = load_texture_in_dir(tex_dir, "fur_card_atlas.png")
        .or_else(|_| load_texture_in_dir(tex_dir, "fur_card_sheet.png"))
        .unwrap_or_else(|_| default_fur_card_atlas());
    OptionalV4AuxMaps {
        flow_len,
        root_ao,
        fur_card_atlas,
    }
}

pub fn resolve_glb_path(asset_dir: &Path) -> Result<PathBuf, String> {
    let candidates = [
        asset_dir.join("cat_v5_desktop.glb"),
        asset_dir.join("cat_v5_hero.glb"),
        asset_dir.join("cat_v5.glb"),
        asset_dir.join("cat_v4_desktop.glb"),
        asset_dir.join("cat_v4_living.glb"),
        asset_dir.join("cat_v4.glb"),
        asset_dir.join("cat_v3_studio.glb"),
        asset_dir.join("cat_v3_studio_web.glb"),
        asset_dir.join("cat_v2_desktop.glb"),
        asset_dir.join("dollface_cat_32k_desktop.glb"),
        asset_dir.join("dollface_cat_mobile.glb"),
        asset_dir.join("dollface_cat_11k.glb"),
    ];
    for candidate in &candidates {
        if candidate.is_file() {
            return Ok(candidate.clone());
        }
    }
    let tried: Vec<String> = candidates.iter().map(|p| p.display().to_string()).collect();
    Err(format!(
        "missing 3D cat GLB asset; tried: {}",
        tried.join(", ")
    ))
}

pub fn resolve_normal_path(asset_dir: &Path, explicit: Option<&Path>) -> Result<PathBuf, String> {
    if let Some(path) = explicit {
        if path.is_file() {
            return Ok(path.to_path_buf());
        }
        return Err(format!("explicit normal map not found: {}", path.display()));
    }
    let candidates = [
        asset_dir.join("textures/cat_clump_nrm_1k.png"),
        asset_dir.join("textures/cat_normal_1k.png"),
        asset_dir.join("textures/cat_normal_1k.jpg"),
        asset_dir.join("cat_clump_nrm_1k.png"),
        asset_dir.join("cat_normal_1k.png"),
        asset_dir.join("cat_normal_1k.jpg"),
    ];
    for candidate in &candidates {
        if candidate.is_file() {
            return Ok(candidate.clone());
        }
    }
    let tried: Vec<String> = candidates.iter().map(|p| p.display().to_string()).collect();
    Err(format!(
        "missing cat normal map; tried: {}",
        tried.join(", ")
    ))
}

#[must_use]
pub fn classify_part(name: &str) -> CatPartKind {
    let lower = name.to_ascii_lowercase();
    if lower.contains("furcard") || lower.contains("fur_card") {
        CatPartKind::FurCards
    } else if lower.contains("eyerim") || lower.contains("eye_rim") || lower.contains("socketrim") {
        CatPartKind::EyeRim
    } else if lower.contains("eyelid_up_l") || lower.contains("eyelid_upper_l") {
        CatPartKind::EyelidUpperLeft
    } else if lower.contains("eyelid_up_r") || lower.contains("eyelid_upper_r") {
        CatPartKind::EyelidUpperRight
    } else if lower.contains("eyelid_lo_l") || lower.contains("eyelid_lower_l") {
        CatPartKind::EyelidLowerLeft
    } else if lower.contains("eyelid_lo_r") || lower.contains("eyelid_lower_r") {
        CatPartKind::EyelidLowerRight
    } else if lower.contains("eyelid") {
        CatPartKind::Eyelid
    } else if lower.contains("iris_l") {
        CatPartKind::IrisLeft
    } else if lower.contains("iris_r") {
        CatPartKind::IrisRight
    } else if lower.contains("cornea") {
        CatPartKind::Cornea
    } else if lower.contains("whisker") {
        CatPartKind::Whiskers
    } else {
        CatPartKind::Body
    }
}

fn read_vec3_accessor(
    accessor: &gltf::Accessor<'_>,
    buffers: &[gltf::buffer::Data],
    attr_name: &str,
) -> Result<Vec<[f32; 3]>, String> {
    if accessor.data_type() != DataType::F32
        || accessor.dimensions() != Dimensions::Vec3
        || accessor.normalized()
    {
        return Err(format!(
            "invalid accessor for {attr_name}: expected unnormalized F32 Vec3"
        ));
    }
    let Some(view) = accessor.view() else {
        return Ok(Vec::new());
    };
    let Some(buf) = buffers.get(view.buffer().index()) else {
        return Err(format!("missing buffer for {attr_name}"));
    };
    let stride = view.stride().unwrap_or(12);
    if stride < 12 {
        return Err(format!("invalid stride {stride} for {attr_name}"));
    }
    let base = view.offset() + accessor.offset();
    let count = accessor.count();
    let mut out = Vec::with_capacity(count);
    for idx in 0..count {
        let off = base + idx * stride;
        let Some(slice) = buf.0.get(off..off + 12) else {
            break;
        };
        let Ok(raw): Result<[u8; 12], _> = slice.try_into() else {
            break;
        };
        let [b0, b1, b2, b3, b4, b5, b6, b7, b8, b9, b10, b11] = raw;
        let x = f32::from_le_bytes([b0, b1, b2, b3]);
        let y = f32::from_le_bytes([b4, b5, b6, b7]);
        let z = f32::from_le_bytes([b8, b9, b10, b11]);
        out.push([x, y, z]);
    }
    Ok(out)
}

fn parse_target_names_json(raw: &str) -> Vec<String> {
    let Some(key_pos) = raw.find("\"targetNames\"") else {
        return Vec::new();
    };
    let Some(rest) = raw.get(key_pos..) else {
        return Vec::new();
    };
    let Some(open) = rest.find('[') else {
        return Vec::new();
    };
    let Some(close) = rest.get(open..).and_then(|s| s.find(']')) else {
        return Vec::new();
    };
    let Some(inner) = rest.get(open + 1..open + close) else {
        return Vec::new();
    };
    let mut names = Vec::new();
    let mut in_str = false;
    let mut cur = String::new();
    let mut escaped = false;
    for ch in inner.chars() {
        if in_str {
            if escaped {
                cur.push(ch);
                escaped = false;
            } else if ch == '\\' {
                escaped = true;
            } else if ch == '"' {
                names.push(std::mem::take(&mut cur));
                in_str = false;
            } else {
                cur.push(ch);
            }
        } else if ch == '"' {
            in_str = true;
        }
    }
    names
}

#[must_use]
pub fn compute_topo_order(nodes: &[NodeRest]) -> Vec<usize> {
    let n = nodes.len();
    let mut visited = vec![0_u8; n];
    let mut order = Vec::with_capacity(n);
    for idx in 0..n {
        topo_visit(idx, nodes, &mut visited, &mut order);
    }
    order
}

fn topo_visit(idx: usize, nodes: &[NodeRest], visited: &mut [u8], order: &mut Vec<usize>) {
    if visited.get(idx).copied().unwrap_or(2) != 0 {
        return;
    }
    if let Some(slot) = visited.get_mut(idx) {
        *slot = 1;
    }
    if let Some(parent) = nodes.get(idx).and_then(|n| n.parent)
        && parent != idx
    {
        topo_visit(parent, nodes, visited, order);
    }
    if let Some(slot) = visited.get_mut(idx) {
        *slot = 2;
    }
    order.push(idx);
}

struct ParsedNodes {
    nodes: Vec<NodeRest>,
    bone_map: BTreeMap<String, usize>,
    topo_order: Vec<usize>,
    joint_nodes: Vec<usize>,
    inverse_bind_mats: Vec<Mat4>,
}

fn norm_quat(q: Quat) -> Quat {
    let len_sq = q.length_squared();
    if len_sq > 1e-10 && len_sq.is_finite() {
        q * len_sq.sqrt().recip()
    } else {
        Quat::IDENTITY
    }
}

fn parse_nodes_and_skin(
    doc: &gltf::Document,
    buffers: &[gltf::buffer::Data],
) -> Result<ParsedNodes, String> {
    let node_count = doc.nodes().len();
    let mut parents: Vec<Option<usize>> = vec![None; node_count];
    for node in doc.nodes() {
        let pidx = node.index();
        for child in node.children() {
            if let Some(slot) = parents.get_mut(child.index()) {
                *slot = Some(pidx);
            }
        }
    }

    let mut nodes = Vec::with_capacity(node_count);
    let mut bone_map = BTreeMap::new();
    for node in doc.nodes() {
        let idx = node.index();
        let name = node
            .name()
            .map_or_else(|| format!("Node_{idx}"), ToOwned::to_owned);
        let (t, [rx, ry, rz, rw], s) = node.transform().decomposed();
        let rot = norm_quat(Quat::from_xyzw(rx, ry, rz, rw));
        bone_map.insert(name.clone(), idx);
        nodes.push(NodeRest {
            name,
            parent: parents.get(idx).copied().flatten(),
            translation: Vec3::from_array(t),
            rotation: rot,
            scale: Vec3::from_array(s),
        });
    }

    let mut joint_nodes = Vec::new();
    let mut inverse_bind_mats = Vec::new();
    if let Some(skin) = doc.skins().next() {
        for j in skin.joints() {
            joint_nodes.push(j.index());
        }
        if joint_nodes.len() > MAX_BONES {
            return Err(format!(
                "GLB skin has {} joints, exceeding MAX_BONES ({MAX_BONES})",
                joint_nodes.len()
            ));
        }
        let reader = skin.reader(|b| buffers.get(b.index()).map(|d| d.0.as_slice()));
        if let Some(ibms) = reader.read_inverse_bind_matrices() {
            for m in ibms {
                inverse_bind_mats.push(Mat4::from_cols_array_2d(&m));
            }
        }
    }
    while inverse_bind_mats.len() < joint_nodes.len() {
        inverse_bind_mats.push(Mat4::IDENTITY);
    }
    let topo_order = compute_topo_order(&nodes);
    Ok(ParsedNodes {
        nodes,
        bone_map,
        topo_order,
        joint_nodes,
        inverse_bind_mats,
    })
}

fn read_morph_targets(
    mesh: &gltf::Mesh<'_>,
    prim: &gltf::Primitive<'_>,
    buffers: &[gltf::buffer::Data],
    vcount: usize,
) -> Result<Vec<MorphTargetDelta>, String> {
    let target_names = mesh
        .extras()
        .as_ref()
        .map_or_else(Vec::new, |raw| parse_target_names_json(raw.get()));
    let mut out = Vec::new();
    for (ti, mt) in prim.morph_targets().enumerate() {
        let name = target_names
            .get(ti)
            .cloned()
            .or_else(|| DEFAULT_MORPH_NAMES.get(ti).map(|s| (*s).to_owned()))
            .unwrap_or_else(|| format!("Morph_{ti}"));
        let position_deltas = match mt.positions() {
            Some(acc) => read_vec3_accessor(&acc, buffers, "morph.POSITION")?,
            None => vec![[0.0, 0.0, 0.0]; vcount],
        };
        let normal_deltas = match mt.normals() {
            Some(acc) => read_vec3_accessor(&acc, buffers, "morph.NORMAL")?,
            None => vec![[0.0, 0.0, 0.0]; vcount],
        };
        out.push(MorphTargetDelta {
            name,
            position_deltas,
            normal_deltas,
        });
    }
    Ok(out)
}

fn parse_submeshes(
    doc: &gltf::Document,
    buffers: &[gltf::buffer::Data],
) -> Result<Vec<CatSubmesh>, String> {
    let mut submeshes = Vec::new();
    for node in doc.nodes() {
        let Some(mesh) = node.mesh() else {
            continue;
        };
        let node_name = node.name().unwrap_or(mesh.name().unwrap_or("cat"));
        let kind = classify_part(node_name);
        for prim in mesh.primitives() {
            if let Some(sub) = parse_single_primitive(&mesh, &prim, node_name, kind, buffers)? {
                submeshes.push(sub);
            }
        }
    }
    Ok(submeshes)
}

fn parse_single_primitive(
    mesh: &gltf::Mesh<'_>,
    prim: &gltf::Primitive<'_>,
    node_name: &str,
    kind: CatPartKind,
    buffers: &[gltf::buffer::Data],
) -> Result<Option<CatSubmesh>, String> {
    let reader = prim.reader(|b| buffers.get(b.index()).map(|d| d.0.as_slice()));
    let Some(pos_iter) = reader.read_positions() else {
        return Ok(None);
    };
    let positions: Vec<[f32; 3]> = pos_iter.collect();
    let vcount = positions.len();
    let normals: Vec<[f32; 3]> = reader
        .read_normals()
        .map_or_else(|| vec![[0.0, 1.0, 0.0]; vcount], Iterator::collect);
    let uvs: Vec<[f32; 2]> = reader
        .read_tex_coords(0)
        .map_or_else(|| vec![[0.0, 0.0]; vcount], |tc| tc.into_f32().collect());
    let coat_uvs: Vec<[f32; 2]> = reader
        .read_tex_coords(1)
        .map_or_else(|| uvs.clone(), |tc| tc.into_f32().collect());
    let joints_raw: Vec<[u16; 4]> = reader
        .read_joints(0)
        .map_or_else(|| vec![[0, 0, 0, 0]; vcount], |j| j.into_u16().collect());
    let weights_raw: Vec<[f32; 4]> = reader.read_weights(0).map_or_else(
        || vec![[1.0, 0.0, 0.0, 0.0]; vcount],
        |w| w.into_f32().collect(),
    );

    let fur_attrs = read_optional_extra_vec3(prim, buffers, "_FURATTR", [0.72, 0.0, 0.0], vcount)?;
    let card_zones = read_optional_extra_vec3(prim, buffers, "_CARDZONE", [0.0, 0.0, 0.0], vcount)?;
    let morph_targets = read_morph_targets(mesh, prim, buffers, vcount)?;

    let max_joint = usize_to_u32_sat(MAX_BONES - 1);
    let mut vertices = Vec::with_capacity(vcount);
    for i in 0..vcount {
        let pos = positions.get(i).copied().unwrap_or([0.0, 0.0, 0.0]);
        let nrm = normals.get(i).copied().unwrap_or([0.0, 1.0, 0.0]);
        let uv = uvs.get(i).copied().unwrap_or([0.0, 0.0]);
        let uv1 = coat_uvs.get(i).copied().unwrap_or(uv);
        let fur = fur_attrs.get(i).copied().unwrap_or([0.72, 0.0, 0.0]);
        let card_zone = card_zones.get(i).copied().unwrap_or([0.0, 0.0, 0.0]);
        let [j0, j1, j2, j3] = joints_raw.get(i).copied().unwrap_or([0, 0, 0, 0]);
        let [w0, w1, w2, w3] = weights_raw.get(i).copied().unwrap_or([1.0, 0.0, 0.0, 0.0]);
        let wsum = w0 + w1 + w2 + w3;
        let w = if wsum > 1e-5 {
            [w0 / wsum, w1 / wsum, w2 / wsum, w3 / wsum]
        } else {
            [1.0, 0.0, 0.0, 0.0]
        };
        vertices.push(CatVertex {
            position: pos,
            normal: nrm,
            uv,
            uv1,
            fur_attr: fur,
            card_zone,
            joints: [
                u32::from(j0).min(max_joint),
                u32::from(j1).min(max_joint),
                u32::from(j2).min(max_joint),
                u32::from(j3).min(max_joint),
            ],
            weights: w,
        });
    }

    let indices: Vec<u32> = reader.read_indices().map_or_else(
        || (0..usize_to_u32_sat(vcount)).collect(),
        |ri| ri.into_u32().collect(),
    );
    Ok(Some(CatSubmesh {
        name: node_name.to_owned(),
        kind,
        vertices,
        indices,
        morph_targets,
    }))
}

fn read_optional_extra_vec3(
    prim: &gltf::Primitive<'_>,
    buffers: &[gltf::buffer::Data],
    attr_name: &str,
    default_val: [f32; 3],
    vcount: usize,
) -> Result<Vec<[f32; 3]>, String> {
    let trimmed = attr_name.trim_start_matches('_');
    let found = prim.attributes().find(|(sem, _)| {
        matches!(
            sem,
            gltf::Semantic::Extras(n) if n.trim_start_matches('_').eq_ignore_ascii_case(trimmed)
        )
    });
    match found {
        Some((_, acc)) => read_vec3_accessor(&acc, buffers, attr_name),
        None => Ok(vec![default_val; vcount]),
    }
}

fn unpack_cubic_center<T: Copy>(raw: &[T], key_count: usize) -> Vec<T> {
    if raw.len() == key_count * 3 {
        let mut out = Vec::with_capacity(key_count);
        for k in 0..key_count {
            if let Some(&v) = raw.get(k * 3 + 1) {
                out.push(v);
            }
        }
        out
    } else {
        raw.to_vec()
    }
}

fn parse_animations(
    doc: &gltf::Document,
    buffers: &[gltf::buffer::Data],
) -> BTreeMap<String, AnimClip> {
    let mut clips = BTreeMap::new();
    for anim in doc.animations() {
        let name = anim.name().unwrap_or("Anim").to_owned();
        let mut channels = Vec::new();
        let mut duration: f32 = 0.0;
        for ch in anim.channels() {
            let interpolation = match ch.sampler().interpolation() {
                GltfInterpolation::Step => AnimInterpolation::Step,
                GltfInterpolation::Linear => AnimInterpolation::Linear,
                GltfInterpolation::CubicSpline => AnimInterpolation::CubicSpline,
            };
            let reader = ch.reader(|b| buffers.get(b.index()).map(|d| d.0.as_slice()));
            let Some(inputs) = reader.read_inputs() else {
                continue;
            };
            let times: Vec<f32> = inputs.collect();
            let key_count = times.len();
            if let Some(&last_t) = times.last() {
                duration = duration.max(last_t);
            }
            let Some(outputs) = reader.read_outputs() else {
                continue;
            };
            let is_cubic = interpolation == AnimInterpolation::CubicSpline;
            let values = match outputs {
                ReadOutputs::Translations(it) => {
                    let raw: Vec<Vec3> = it.map(Vec3::from_array).collect();
                    AnimValues::Translations(if is_cubic {
                        unpack_cubic_center(&raw, key_count)
                    } else {
                        raw
                    })
                }
                ReadOutputs::Rotations(it) => {
                    let raw: Vec<Quat> = it
                        .into_f32()
                        .map(|[qx, qy, qz, qw]| norm_quat(Quat::from_xyzw(qx, qy, qz, qw)))
                        .collect();
                    AnimValues::Rotations(if is_cubic {
                        unpack_cubic_center(&raw, key_count)
                    } else {
                        raw
                    })
                }
                ReadOutputs::Scales(it) => {
                    let raw: Vec<Vec3> = it.map(Vec3::from_array).collect();
                    AnimValues::Scales(if is_cubic {
                        unpack_cubic_center(&raw, key_count)
                    } else {
                        raw
                    })
                }
                ReadOutputs::MorphTargetWeights(it) => {
                    AnimValues::MorphWeights(it.into_f32().collect())
                }
            };
            channels.push(AnimChannel {
                node_index: ch.target().node().index(),
                interpolation,
                times,
                values,
            });
        }
        clips.insert(
            name.clone(),
            AnimClip {
                name,
                duration: duration.max(0.1),
                channels,
            },
        );
    }
    clips
}

pub fn load_cat_glb(path: &Path) -> Result<CatRigAsset, String> {
    let (doc, buffers, _images) = gltf::import(path)
        .map_err(|err| format!("failed to import glb {}: {err}", path.display()))?;
    let parsed = parse_nodes_and_skin(&doc, &buffers)?;
    let submeshes = parse_submeshes(&doc, &buffers)?;
    let clips = parse_animations(&doc, &buffers);
    Ok(CatRigAsset {
        submeshes,
        nodes: parsed.nodes,
        bone_map: parsed.bone_map,
        topo_order: parsed.topo_order,
        joint_nodes: parsed.joint_nodes,
        inverse_bind_mats: parsed.inverse_bind_mats,
        clips,
    })
}
