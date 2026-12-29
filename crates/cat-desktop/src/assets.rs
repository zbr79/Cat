use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use bytemuck::{Pod, Zeroable};
use glam::{Mat4, Quat, Vec3};
use gltf::animation::util::ReadOutputs;

use crate::num::usize_to_u32_sat;

pub const MAX_BONES: usize = 64;

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
pub struct CatVertex {
    pub position: [f32; 3],
    pub normal: [f32; 3],
    pub uv: [f32; 2],
    pub fur_attr: [f32; 3],
    pub joints: [u32; 4],
    pub weights: [f32; 4],
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CatPartKind {
    Body,
    IrisLeft,
    IrisRight,
    Cornea,
    Eyelid,
    Whiskers,
}

#[derive(Debug, Clone)]
pub struct CatSubmesh {
    pub name: String,
    pub kind: CatPartKind,
    pub vertices: Vec<CatVertex>,
    pub indices: Vec<u32>,
}

#[derive(Debug, Clone)]
pub struct NodeRest {
    pub parent: Option<usize>,
    pub translation: Vec3,
    pub rotation: Quat,
    pub scale: Vec3,
}

#[derive(Debug, Clone)]
pub enum AnimValues {
    Translations(Vec<Vec3>),
    Rotations(Vec<Quat>),
    Scales(Vec<Vec3>),
}

#[derive(Debug, Clone)]
pub struct AnimChannel {
    pub node_index: usize,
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
    pub joint_nodes: Vec<usize>,
    pub inverse_bind_mats: Vec<Mat4>,
    pub clips: BTreeMap<String, AnimClip>,
}

#[derive(Debug, Clone)]
pub struct BreedSpec {
    pub id: &'static str,
    pub display_name: &'static str,
    pub coat_file: &'static str,
    pub iris_left: &'static str,
    pub iris_right: &'static str,
    pub fur_scale: f32,
    pub eyelid_rgb: [f32; 3],
    pub core_breed_idx: u8,
}

pub const BREED_SPECS: [BreedSpec; 9] = [
    BreedSpec {
        id: "ragdoll",
        display_name: "Ragdoll (Seal Bicolor)",
        coat_file: "01_ragdoll.png",
        iris_left: "iris_blue.png",
        iris_right: "iris_blue.png",
        fur_scale: 1.25,
        eyelid_rgb: [0.16, 0.10, 0.07],
        core_breed_idx: 0,
    },
    BreedSpec {
        id: "bsh_blue_white",
        display_name: "Blue-White British Shorthair",
        coat_file: "02_bsh_blue_white.png",
        iris_left: "iris_copper.png",
        iris_right: "iris_copper.png",
        fur_scale: 0.78,
        eyelid_rgb: [0.20, 0.24, 0.30],
        core_breed_idx: 2,
    },
    BreedSpec {
        id: "blh_cream_white",
        display_name: "Cream-White British Longhair",
        coat_file: "03_blh_cream_white.png",
        iris_left: "iris_copper.png",
        iris_right: "iris_copper.png",
        fur_scale: 1.20,
        eyelid_rgb: [0.72, 0.56, 0.34],
        core_breed_idx: 2,
    },
    BreedSpec {
        id: "ginger_tabby",
        display_name: "Ginger Tabby",
        coat_file: "04_ginger_tabby.png",
        iris_left: "iris_amber.png",
        iris_right: "iris_amber.png",
        fur_scale: 0.90,
        eyelid_rgb: [0.60, 0.30, 0.12],
        core_breed_idx: 1,
    },
    BreedSpec {
        id: "persian_oddeye",
        display_name: "Odd-Eye White Persian (Qiuqiu)",
        coat_file: "05_persian_oddeye.png",
        iris_left: "iris_blue.png",
        iris_right: "iris_amber.png",
        fur_scale: 1.32,
        eyelid_rgb: [0.85, 0.82, 0.78],
        core_breed_idx: 0,
    },
    BreedSpec {
        id: "golden_tabby",
        display_name: "Golden Tabby Persian (Huahua)",
        coat_file: "06_golden_tabby.png",
        iris_left: "iris_bluegrey.png",
        iris_right: "iris_bluegrey.png",
        fur_scale: 1.22,
        eyelid_rgb: [0.46, 0.32, 0.20],
        core_breed_idx: 1,
    },
    BreedSpec {
        id: "tuxedo_longhair",
        display_name: "Tuxedo Longhair (Feifei)",
        coat_file: "07_tuxedo_longhair.png",
        iris_left: "iris_amber.png",
        iris_right: "iris_amber.png",
        fur_scale: 1.18,
        eyelid_rgb: [0.10, 0.10, 0.12],
        core_breed_idx: 0,
    },
    BreedSpec {
        id: "silver_chinchilla",
        display_name: "Silver Chinchilla (Tangtang)",
        coat_file: "08_silver_chinchilla.png",
        iris_left: "iris_violet.png",
        iris_right: "iris_violet.png",
        fur_scale: 1.30,
        eyelid_rgb: [0.65, 0.67, 0.72],
        core_breed_idx: 0,
    },
    BreedSpec {
        id: "seal_himalayan",
        display_name: "Seal Point Himalayan (Taotao)",
        coat_file: "09_seal_himalayan.png",
        iris_left: "iris_blue.png",
        iris_right: "iris_blue.png",
        fur_scale: 1.25,
        eyelid_rgb: [0.14, 0.09, 0.06],
        core_breed_idx: 0,
    },
];

#[derive(Debug, Clone)]
pub struct LoadedImageRgba {
    pub width: u32,
    pub height: u32,
    pub rgba: Vec<u8>,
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

pub fn resolve_glb_path(asset_dir: &Path) -> Result<PathBuf, String> {
    let candidates = [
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
        asset_dir.join("textures/cat_normal_1k.jpg"),
        asset_dir.join("textures/cat_normal_1k.png"),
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

fn classify_part(name: &str) -> CatPartKind {
    let lower = name.to_ascii_lowercase();
    if lower.contains("iris_l") {
        CatPartKind::IrisLeft
    } else if lower.contains("iris_r") {
        CatPartKind::IrisRight
    } else if lower.contains("cornea") {
        CatPartKind::Cornea
    } else if lower.contains("eyelid") {
        CatPartKind::Eyelid
    } else if lower.contains("whisker") {
        CatPartKind::Whiskers
    } else {
        CatPartKind::Body
    }
}

fn read_vec3_accessor(
    accessor: &gltf::Accessor<'_>,
    buffers: &[gltf::buffer::Data],
) -> Vec<[f32; 3]> {
    let Some(view) = accessor.view() else {
        return Vec::new();
    };
    let Some(buf) = buffers.get(view.buffer().index()) else {
        return Vec::new();
    };
    let stride = view.stride().unwrap_or(12);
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
    out
}

fn parse_nodes_and_skin(
    doc: &gltf::Document,
    buffers: &[gltf::buffer::Data],
) -> (Vec<NodeRest>, Vec<usize>, Vec<Mat4>) {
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
    for node in doc.nodes() {
        let (t, [rx, ry, rz, rw], s) = node.transform().decomposed();
        nodes.push(NodeRest {
            parent: parents.get(node.index()).copied().flatten(),
            translation: Vec3::from_array(t),
            rotation: Quat::from_xyzw(rx, ry, rz, rw).normalize(),
            scale: Vec3::from_array(s),
        });
    }

    let mut joint_nodes = Vec::new();
    let mut inverse_bind_mats = Vec::new();
    if let Some(skin) = doc.skins().next() {
        for j in skin.joints() {
            joint_nodes.push(j.index());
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
    (nodes, joint_nodes, inverse_bind_mats)
}

fn parse_submeshes(doc: &gltf::Document, buffers: &[gltf::buffer::Data]) -> Vec<CatSubmesh> {
    let mut submeshes = Vec::new();
    for node in doc.nodes() {
        let Some(mesh) = node.mesh() else {
            continue;
        };
        let node_name = node.name().unwrap_or(mesh.name().unwrap_or("cat"));
        let kind = classify_part(node_name);

        for prim in mesh.primitives() {
            let reader = prim.reader(|b| buffers.get(b.index()).map(|d| d.0.as_slice()));
            let Some(pos_iter) = reader.read_positions() else {
                continue;
            };
            let positions: Vec<[f32; 3]> = pos_iter.collect();
            let vcount = positions.len();
            let normals: Vec<[f32; 3]> = reader
                .read_normals()
                .map_or_else(|| vec![[0.0, 1.0, 0.0]; vcount], Iterator::collect);
            let uvs: Vec<[f32; 2]> = reader
                .read_tex_coords(0)
                .map_or_else(|| vec![[0.0, 0.0]; vcount], |tc| tc.into_f32().collect());
            let joints_raw: Vec<[u16; 4]> = reader
                .read_joints(0)
                .map_or_else(|| vec![[0, 0, 0, 0]; vcount], |j| j.into_u16().collect());
            let weights_raw: Vec<[f32; 4]> = reader.read_weights(0).map_or_else(
                || vec![[1.0, 0.0, 0.0, 0.0]; vcount],
                |w| w.into_f32().collect(),
            );

            let fur_attrs: Vec<[f32; 3]> = prim
                .attributes()
                .find(|(sem, _)| {
                    matches!(sem, gltf::Semantic::Extras(name) if name.eq_ignore_ascii_case("_FURATTR"))
                })
                .map_or_else(
                    || vec![[0.72, 0.0, 0.0]; vcount],
                    |(_, acc)| read_vec3_accessor(&acc, buffers),
                );

            let mut vertices = Vec::with_capacity(vcount);
            for i in 0..vcount {
                let pos = positions.get(i).copied().unwrap_or([0.0, 0.0, 0.0]);
                let nrm = normals.get(i).copied().unwrap_or([0.0, 1.0, 0.0]);
                let uv = uvs.get(i).copied().unwrap_or([0.0, 0.0]);
                let fur = fur_attrs.get(i).copied().unwrap_or([0.72, 0.0, 0.0]);
                let [j0, j1, j2, j3] = joints_raw.get(i).copied().unwrap_or([0, 0, 0, 0]);
                let [w0, w1, w2, w3] = weights_raw.get(i).copied().unwrap_or([1.0, 0.0, 0.0, 0.0]);
                let wsum = w0 + w1 + w2 + w3;
                let w = if wsum > 1e-5 {
                    [w0 / wsum, w1 / wsum, w2 / wsum, w3 / wsum]
                } else {
                    [1.0, 0.0, 0.0, 0.0]
                };
                let clamp_j = |jv: u16| u32::from(jv).min(usize_to_u32_sat(MAX_BONES - 1));
                vertices.push(CatVertex {
                    position: pos,
                    normal: nrm,
                    uv,
                    fur_attr: fur,
                    joints: [clamp_j(j0), clamp_j(j1), clamp_j(j2), clamp_j(j3)],
                    weights: w,
                });
            }

            let indices: Vec<u32> = reader.read_indices().map_or_else(
                || (0..usize_to_u32_sat(vcount)).collect(),
                |ri| ri.into_u32().collect(),
            );
            submeshes.push(CatSubmesh {
                name: node_name.to_owned(),
                kind,
                vertices,
                indices,
            });
        }
    }
    submeshes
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
            let reader = ch.reader(|b| buffers.get(b.index()).map(|d| d.0.as_slice()));
            let Some(inputs) = reader.read_inputs() else {
                continue;
            };
            let times: Vec<f32> = inputs.collect();
            if let Some(&last_t) = times.last() {
                duration = duration.max(last_t);
            }
            let Some(outputs) = reader.read_outputs() else {
                continue;
            };
            let values = match outputs {
                ReadOutputs::Translations(it) => {
                    AnimValues::Translations(it.map(Vec3::from_array).collect())
                }
                ReadOutputs::Rotations(it) => AnimValues::Rotations(
                    it.into_f32()
                        .map(|[qx, qy, qz, qw]| Quat::from_xyzw(qx, qy, qz, qw).normalize())
                        .collect(),
                ),
                ReadOutputs::Scales(it) => AnimValues::Scales(it.map(Vec3::from_array).collect()),
                ReadOutputs::MorphTargetWeights(_) => continue,
            };
            channels.push(AnimChannel {
                node_index: ch.target().node().index(),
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
    let (nodes, joint_nodes, inverse_bind_mats) = parse_nodes_and_skin(&doc, &buffers);
    let submeshes = parse_submeshes(&doc, &buffers);
    let clips = parse_animations(&doc, &buffers);
    Ok(CatRigAsset {
        submeshes,
        nodes,
        joint_nodes,
        inverse_bind_mats,
        clips,
    })
}
