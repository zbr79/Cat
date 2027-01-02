use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;

use bytemuck::{Pod, Zeroable};
use cat_core::types::FoodKind;
use glam::{Mat4, Vec3};
use wgpu::util::DeviceExt;
use winit::window::Window;

use crate::assets::{
    BREED_SPECS, CatPartKind, CatRigAsset, CatVertex, LoadedImageRgba, MAX_BONES,
    load_iris_texture_in_dir, load_optional_v4_aux_maps, load_rgba_image, load_texture_in_dir,
};
use crate::game::{GameWorld, SceneMode};
use crate::num::{
    linear_to_srgb_u8, srgb_rgb_to_linear, srgb_u8_to_linear, u16_count_to_f32, u32_dim_to_f32,
    u32_to_usize_sat, unit_f32_to_u8, usize_to_u32_sat,
};
use crate::room_3d::{
    FOOD_BOWL_WORLD_POS, RoomMeshPart, RoomTextureKind, RoomVertex, WATER_BOWL_BESIDE_FOOD_POS,
    WATER_BOWL_SEPARATED_POS, build_living_room_scene, build_photo_studio_scene,
    generate_room_texture,
};

const SHADOW_SIZE: u32 = 2048;
const SHADOW_ORTHO_HALF: f32 = 1.72;
const MSAA_SAMPLES: u32 = 4;
const FUR_SHELL_COUNT: usize = 16;

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
struct FrameUniform {
    view_proj: [[f32; 4]; 4],
    light_view_proj: [[f32; 4]; 4],
    camera_pos: [f32; 4],
    sun_dir: [f32; 4],
    sun_color: [f32; 4],
    sky_color: [f32; 4],
    ground_color: [f32; 4],
    rim_dir: [f32; 4],
    rim_color: [f32; 4],
    lamp_pos_intensity: [f32; 4],
    exposure_and_sunbeam: [f32; 4],
    sunbeam_size_and_lux: [f32; 4],
    contact_paws: [[f32; 4]; 5],
}

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
struct ShadowUniform {
    light_view_proj: [[f32; 4]; 4],
    model: [[f32; 4]; 4],
}

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
struct RoomModelUniform {
    model: [[f32; 4]; 4],
    tint_roughness: [f32; 4],
    uv_scale_emissive: [f32; 4],
}

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
struct CatModelUniform {
    model: [[f32; 4]; 4],
    tint_roughness: [f32; 4],
    fur_params: [f32; 4],
    fur_motion_world: [f32; 4],
    eye_and_bio: [f32; 4],
    breed_optics: [f32; 4],
}

#[repr(C)]
#[derive(Debug, Clone, Copy, Pod, Zeroable)]
struct BoneUniform {
    mats: [[[f32; 4]; 4]; MAX_BONES],
}

struct GpuRoomPart {
    name: &'static str,
    vertex_buf: wgpu::Buffer,
    index_buf: wgpu::Buffer,
    index_count: u32,
    uniform_buf: wgpu::Buffer,
    bind_group: wgpu::BindGroup,
    shadow_uniform_buf: wgpu::Buffer,
    shadow_bind_group: wgpu::BindGroup,
    tint: [f32; 3],
    roughness: f32,
    uv_scale: [f32; 2],
    emissive: f32,
    base_model: Mat4,
    casts_shadow: bool,
}

struct GpuCatPart {
    submesh_index: usize,
    kind: CatPartKind,
    vertex_buf: wgpu::Buffer,
    index_buf: wgpu::Buffer,
    index_count: u32,
    uniform_buf: wgpu::Buffer,
    bind_group: wgpu::BindGroup,
}

struct FurShellDraw {
    uniform_buf: wgpu::Buffer,
    bind_group: wgpu::BindGroup,
    shell_h: f32,
}

struct CatSharedViews {
    normal: wgpu::TextureView,
    flow_len: wgpu::TextureView,
    root_ao: wgpu::TextureView,
    fur_card: wgpu::TextureView,
}

pub struct CatRenderer3d {
    device: wgpu::Device,
    queue: wgpu::Queue,
    surface: Option<wgpu::Surface<'static>>,
    surface_config: Option<wgpu::SurfaceConfiguration>,
    color_format: wgpu::TextureFormat,
    width: u32,
    height: u32,
    minimized: bool,
    msaa_view: wgpu::TextureView,
    depth_view: wgpu::TextureView,
    shadow_view: wgpu::TextureView,
    frame_uniform_buf: wgpu::Buffer,
    frame_bind_group: wgpu::BindGroup,
    bones_uniform_buf: wgpu::Buffer,
    bones_bind_group: wgpu::BindGroup,
    cat_shadow_uniform_buf: wgpu::Buffer,
    cat_shadow_bind_group: wgpu::BindGroup,
    shadow_static_pipeline: wgpu::RenderPipeline,
    shadow_skinned_pipeline: wgpu::RenderPipeline,
    room_pipeline: wgpu::RenderPipeline,
    cat_solid_pipeline: wgpu::RenderPipeline,
    cat_furcards_pipeline: wgpu::RenderPipeline,
    cat_cornea_pipeline: wgpu::RenderPipeline,
    cat_fur_pipeline: wgpu::RenderPipeline,
    cat_mat_layout: wgpu::BindGroupLayout,
    linear_sampler: wgpu::Sampler,
    clamp_sampler: wgpu::Sampler,
    shared_views: CatSharedViews,
    coat_views: BTreeMap<usize, wgpu::TextureView>,
    iris_views: BTreeMap<String, wgpu::TextureView>,
    room_parts: Vec<GpuRoomPart>,
    studio_parts: Vec<GpuRoomPart>,
    cat_parts: Vec<GpuCatPart>,
    fur_shells: Vec<FurShellDraw>,
    morph_scratch: Vec<CatVertex>,
    loaded_breed_idx: usize,
    pub rig: CatRigAsset,
}

impl std::fmt::Debug for CatRenderer3d {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CatRenderer3d")
            .field("width", &self.width)
            .field("height", &self.height)
            .field("cat_parts", &self.cat_parts.len())
            .field("room_parts", &self.room_parts.len())
            .field("studio_parts", &self.studio_parts.len())
            .field("fur_shells", &self.fur_shells.len())
            .finish_non_exhaustive()
    }
}

impl CatRenderer3d {
    pub fn new_headless(
        width: u32,
        height: u32,
        rig: CatRigAsset,
        tex_dir: &Path,
        normal_path: &Path,
    ) -> Result<Self, String> {
        Self::new_headless_internal(width, height, rig, tex_dir, normal_path, None)
    }

    pub fn new_headless_for_breed(
        width: u32,
        height: u32,
        rig: CatRigAsset,
        tex_dir: &Path,
        normal_path: &Path,
        breed_idx: usize,
    ) -> Result<Self, String> {
        let clamped = breed_idx.min(BREED_SPECS.len().saturating_sub(1));
        Self::new_headless_internal(width, height, rig, tex_dir, normal_path, Some(clamped))
    }

    fn new_headless_internal(
        width: u32,
        height: u32,
        rig: CatRigAsset,
        tex_dir: &Path,
        normal_path: &Path,
        breed_filter: Option<usize>,
    ) -> Result<Self, String> {
        let clamped_w = width.max(1);
        let clamped_h = height.max(1);
        let instance = wgpu::Instance::new(&wgpu::InstanceDescriptor {
            backends: wgpu::Backends::all(),
            ..Default::default()
        });
        let adapter = request_best_adapter(&instance, None)
            .ok_or_else(|| "no compatible Vulkan/DX12/Metal 3D GPU adapter found".to_owned())?;

        Self::init_with_adapter(InitTarget {
            adapter: &adapter,
            surface_bundle: None,
            color_format: wgpu::TextureFormat::Rgba8UnormSrgb,
            width: clamped_w,
            height: clamped_h,
            rig,
            tex_dir,
            normal_path,
            breed_filter,
        })
    }

    pub fn new_windowed(
        window: Arc<Window>,
        rig: CatRigAsset,
        tex_dir: &Path,
        normal_path: &Path,
    ) -> Result<Self, String> {
        let size = window.inner_size();
        let width = size.width.max(1);
        let height = size.height.max(1);
        let instance = wgpu::Instance::new(&wgpu::InstanceDescriptor {
            backends: wgpu::Backends::all(),
            ..Default::default()
        });
        let surface = instance
            .create_surface(window)
            .map_err(|err| format!("failed to create wgpu window surface: {err}"))?;
        let adapter = request_best_adapter(&instance, Some(&surface))
            .ok_or_else(|| "no compatible 3D GPU adapter for desktop window".to_owned())?;

        let caps = surface.get_capabilities(&adapter);
        let format = caps
            .formats
            .iter()
            .copied()
            .find(wgpu::TextureFormat::is_srgb)
            .or_else(|| caps.formats.first().copied())
            .unwrap_or(wgpu::TextureFormat::Bgra8UnormSrgb);

        Self::init_with_adapter(InitTarget {
            adapter: &adapter,
            surface_bundle: Some((surface, caps)),
            color_format: format,
            width,
            height,
            rig,
            tex_dir,
            normal_path,
            breed_filter: None,
        })
    }

    fn init_with_adapter(target: InitTarget<'_>) -> Result<Self, String> {
        let (device, queue) = pollster::block_on(target.adapter.request_device(
            &wgpu::DeviceDescriptor {
                label: Some("cat_desktop_3d_device"),
                required_features: wgpu::Features::empty(),
                required_limits: wgpu::Limits::default(),
                memory_hints: wgpu::MemoryHints::Performance,
            },
            None,
        ))
        .map_err(|err| format!("failed to request wgpu device: {err}"))?;

        let (surface, surface_config) = configure_surface(
            &device,
            target.surface_bundle,
            target.color_format,
            target.width,
            target.height,
        );
        let (msaa_view, depth_view) =
            create_screen_targets(&device, target.color_format, target.width, target.height);
        let samplers = create_shadow_and_samplers(&device);
        let layouts = create_bind_layouts(&device);
        let shared = create_shared_uniforms(
            &device,
            &layouts,
            &samplers.shadow_view,
            &samplers.shadow_sampler,
        );
        let pipes = create_render_pipelines(&device, &layouts, target.color_format);
        let textures = upload_all_textures(
            &device,
            &queue,
            target.tex_dir,
            target.normal_path,
            target.breed_filter,
        )?;
        let room_parts = upload_room_parts_from(
            build_living_room_scene(),
            &device,
            &layouts,
            &textures.room_tex_map,
            &samplers.linear_sampler,
        )?;
        let studio_parts = upload_room_parts_from(
            build_photo_studio_scene(),
            &device,
            &layouts,
            &textures.room_tex_map,
            &samplers.linear_sampler,
        )?;
        let (cat_parts, fur_shells) = upload_cat_and_fur(
            &device,
            &target.rig,
            &layouts.cat_mat,
            &textures,
            &samplers.linear_sampler,
            &samplers.clamp_sampler,
        )?;

        Ok(Self {
            device,
            queue,
            surface,
            surface_config,
            color_format: target.color_format,
            width: target.width,
            height: target.height,
            minimized: false,
            msaa_view,
            depth_view,
            shadow_view: samplers.shadow_view,
            frame_uniform_buf: shared.frame_uniform_buf,
            frame_bind_group: shared.frame_bind_group,
            bones_uniform_buf: shared.bones_uniform_buf,
            bones_bind_group: shared.bones_bind_group,
            cat_shadow_uniform_buf: shared.cat_shadow_uniform_buf,
            cat_shadow_bind_group: shared.cat_shadow_bind_group,
            shadow_static_pipeline: pipes.shadow_static,
            shadow_skinned_pipeline: pipes.shadow_skinned,
            room_pipeline: pipes.room,
            cat_solid_pipeline: pipes.cat_solid,
            cat_furcards_pipeline: pipes.cat_furcards,
            cat_cornea_pipeline: pipes.cat_cornea,
            cat_fur_pipeline: pipes.cat_fur,
            cat_mat_layout: layouts.cat_mat,
            linear_sampler: samplers.linear_sampler,
            clamp_sampler: samplers.clamp_sampler,
            shared_views: textures.shared_views,
            coat_views: textures.coat_views,
            iris_views: textures.iris_views,
            room_parts,
            studio_parts,
            cat_parts,
            fur_shells,
            morph_scratch: Vec::new(),
            loaded_breed_idx: usize::MAX,
            rig: target.rig,
        })
    }

    pub fn resize(&mut self, new_width: u32, new_height: u32) {
        if new_width == 0 || new_height == 0 {
            self.minimized = true;
            return;
        }
        self.minimized = false;
        self.width = new_width;
        self.height = new_height;
        if let (Some(surf), Some(cfg)) = (self.surface.as_ref(), self.surface_config.as_mut()) {
            cfg.width = new_width;
            cfg.height = new_height;
            surf.configure(&self.device, cfg);
        }
        let (mv, dv) =
            create_screen_targets(&self.device, self.color_format, new_width, new_height);
        self.msaa_view = mv;
        self.depth_view = dv;
    }

    #[must_use]
    pub fn is_minimized(&self) -> bool {
        self.minimized
    }

    #[must_use]
    pub fn aspect(&self) -> f32 {
        u32_dim_to_f32(self.width) / u32_dim_to_f32(self.height).max(1.0)
    }

    fn sync_breed_state(&mut self, breed_idx: usize) {
        if self.loaded_breed_idx == breed_idx {
            return;
        }
        let spec = BREED_SPECS.get(breed_idx).unwrap_or(&BREED_SPECS[0]);
        let Some(coat_v) = self
            .coat_views
            .get(&breed_idx)
            .or_else(|| self.coat_views.values().next())
        else {
            return;
        };
        let iris_l = self.iris_views.get(spec.iris_left).unwrap_or(coat_v);
        let iris_r = self.iris_views.get(spec.iris_right).unwrap_or(coat_v);

        for part in &mut self.cat_parts {
            if let Some(sub) = self.rig.submeshes.get(part.submesh_index)
                && !sub.morph_targets.is_empty()
            {
                sub.apply_morph_weights(spec.morph_weights, &mut self.morph_scratch);
                self.queue.write_buffer(
                    &part.vertex_buf,
                    0,
                    bytemuck::cast_slice(&self.morph_scratch),
                );
            }
            let tv = match part.kind {
                CatPartKind::IrisLeft => iris_l,
                CatPartKind::IrisRight => iris_r,
                _ => coat_v,
            };
            part.bind_group = make_cat_mat_bg(
                &self.device,
                &self.cat_mat_layout,
                &part.uniform_buf,
                tv,
                &self.shared_views,
                &self.linear_sampler,
                &self.clamp_sampler,
            );
        }
        for sh in &mut self.fur_shells {
            sh.bind_group = make_cat_mat_bg(
                &self.device,
                &self.cat_mat_layout,
                &sh.uniform_buf,
                coat_v,
                &self.shared_views,
                &self.linear_sampler,
                &self.clamp_sampler,
            );
        }
        self.loaded_breed_idx = breed_idx;
    }

    fn update_gpu_uniforms(&mut self, world: &mut GameWorld) {
        self.sync_breed_state(world.breed_index);
        let cat_model = world.cat_model_matrix();
        let overlay = world.pose_overlay();
        let bone_mats =
            world
                .skeleton
                .evaluate_full_pose(&self.rig, &overlay, cat_model, 1.0 / 60.0);
        let bones_u = BoneUniform { mats: bone_mats };
        self.queue
            .write_buffer(&self.bones_uniform_buf, 0, bytemuck::bytes_of(&bones_u));

        let lit = world.lighting();
        let aspect = self.aspect();
        let view_proj = world.view_proj(aspect);
        let light_vp = compute_snapped_shadow_vp(world.cat_pos, lit.sun_dir);

        let paws = world.skeleton.last_contact_points();
        let contact_paws = [
            [paws[0].x, paws[0].y, paws[0].z, 0.028],
            [paws[1].x, paws[1].y, paws[1].z, 0.028],
            [paws[2].x, paws[2].y, paws[2].z, 0.028],
            [paws[3].x, paws[3].y, paws[3].z, 0.028],
            [paws[4].x, paws[4].y, paws[4].z, 0.105],
        ];
        let beam = world.visual.sunbeam_world_rect;
        let floor_y = world.ground_y(world.cat_pos.x, world.cat_pos.z);

        let cam_pos = world.camera_position_for_aspect(aspect);
        let frame_u = FrameUniform {
            view_proj: view_proj.to_cols_array_2d(),
            light_view_proj: light_vp.to_cols_array_2d(),
            camera_pos: [cam_pos.x, cam_pos.y, cam_pos.z, 1.0],
            sun_dir: [lit.sun_dir.x, lit.sun_dir.y, lit.sun_dir.z, 0.0],
            sun_color: [lit.sun_color.x, lit.sun_color.y, lit.sun_color.z, 1.0],
            sky_color: [lit.sky_color.x, lit.sky_color.y, lit.sky_color.z, 1.0],
            ground_color: [
                lit.ground_color.x,
                lit.ground_color.y,
                lit.ground_color.z,
                1.0,
            ],
            rim_dir: [lit.rim_dir.x, lit.rim_dir.y, lit.rim_dir.z, 0.0],
            rim_color: [lit.rim_color.x, lit.rim_color.y, lit.rim_color.z, 1.0],
            lamp_pos_intensity: [
                lit.lamp_pos.x,
                lit.lamp_pos.y,
                lit.lamp_pos.z,
                lit.lamp_intensity,
            ],
            exposure_and_sunbeam: [lit.exposure, beam[0], beam[1], lit.sunbeam_strength],
            sunbeam_size_and_lux: [beam[2], beam[3], world.visual.ambient_lux, floor_y],
            contact_paws,
        };
        self.queue
            .write_buffer(&self.frame_uniform_buf, 0, bytemuck::bytes_of(&frame_u));

        let cat_shadow_u = ShadowUniform {
            light_view_proj: light_vp.to_cols_array_2d(),
            model: cat_model.to_cols_array_2d(),
        };
        self.queue.write_buffer(
            &self.cat_shadow_uniform_buf,
            0,
            bytemuck::bytes_of(&cat_shadow_u),
        );

        self.update_room_uniforms(world, light_vp);
        self.update_cat_uniforms(world, cat_model);
    }

    fn active_scene_parts(&self, scene_mode: SceneMode) -> &[GpuRoomPart] {
        match scene_mode {
            SceneMode::LivingRoom => &self.room_parts,
            SceneMode::PhotoStudio => &self.studio_parts,
        }
    }

    fn update_room_uniforms(&self, world: &GameWorld, light_vp: Mat4) {
        for part in self.active_scene_parts(world.scene_mode) {
            let (model, tint, emissive, uv_scroll) = resolve_room_part_state(part, world);
            let lin_tint = srgb_rgb_to_linear(tint);
            let ru = RoomModelUniform {
                model: model.to_cols_array_2d(),
                tint_roughness: [lin_tint[0], lin_tint[1], lin_tint[2], part.roughness],
                uv_scale_emissive: [part.uv_scale[0], part.uv_scale[1], emissive, uv_scroll],
            };
            self.queue
                .write_buffer(&part.uniform_buf, 0, bytemuck::bytes_of(&ru));
            let su = ShadowUniform {
                light_view_proj: light_vp.to_cols_array_2d(),
                model: model.to_cols_array_2d(),
            };
            self.queue
                .write_buffer(&part.shadow_uniform_buf, 0, bytemuck::bytes_of(&su));
        }
    }

    fn update_cat_uniforms(&self, world: &GameWorld, cat_model: Mat4) {
        let breed = world.current_breed();
        let vis = &world.visual;
        let inertia = vis.fur_inertia_world;
        let p_raw = vis.pupil_dilation.clamp(0.06, 0.96);
        let indoor_pupil = if p_raw < 0.64 {
            0.50 + (p_raw / 0.64) * 0.14
        } else {
            p_raw
        };
        let eye_bio = [
            indoor_pupil,
            vis.eyelid_open,
            vis.back_skin_ripple,
            vis.whisker_spread,
        ];
        let fur_motion = [inertia.x, inertia.y, inertia.z, vis.tail_puff];
        let blue_tap_base = if breed.is_blue_eye_tapetum { 1.0 } else { 0.0 };

        for part in &self.cat_parts {
            let (mode, srgb_tint, tap_flag) = match part.kind {
                CatPartKind::Body => (0.0_f32, [1.0, 1.0, 1.0], blue_tap_base),
                CatPartKind::IrisLeft => {
                    let is_blue = if breed.iris_left.contains("blue") {
                        1.0
                    } else {
                        0.0
                    };
                    (1.0, [1.0, 1.0, 1.0], is_blue)
                }
                CatPartKind::IrisRight => {
                    let is_blue = if breed.iris_right.contains("blue") {
                        1.0
                    } else {
                        0.0
                    };
                    (1.0, [1.0, 1.0, 1.0], is_blue)
                }
                CatPartKind::Cornea => (2.0, [1.0, 1.0, 1.0], blue_tap_base),
                CatPartKind::EyeRim => (4.0, breed.eye_rim_rgb, blue_tap_base),
                CatPartKind::Whiskers => (5.0, [0.95, 0.93, 0.89], blue_tap_base),
                CatPartKind::FurCards => (6.0, [1.0, 1.0, 1.0], blue_tap_base),
                k if k.is_eyelid() => (3.0, breed.eyelid_rgb, blue_tap_base),
                _ => (0.0, [1.0, 1.0, 1.0], blue_tap_base),
            };
            let lin_tint = srgb_rgb_to_linear(srgb_tint);
            let cu = CatModelUniform {
                model: cat_model.to_cols_array_2d(),
                tint_roughness: [lin_tint[0], lin_tint[1], lin_tint[2], vis.coat_gloss],
                fur_params: [0.0, breed.fur_scale, mode, world.elapsed_secs],
                fur_motion_world: fur_motion,
                eye_and_bio: eye_bio,
                breed_optics: [
                    breed.agouti_sheen,
                    breed.ear_sss_melanin,
                    vis.nose_wetness,
                    tap_flag,
                ],
            };
            self.queue
                .write_buffer(&part.uniform_buf, 0, bytemuck::bytes_of(&cu));
        }

        let breed_optics = [
            breed.agouti_sheen,
            breed.ear_sss_melanin,
            vis.nose_wetness,
            blue_tap_base,
        ];
        for sh in &self.fur_shells {
            let cu = CatModelUniform {
                model: cat_model.to_cols_array_2d(),
                tint_roughness: [1.0, 1.0, 1.0, vis.coat_gloss],
                fur_params: [sh.shell_h, breed.fur_scale, 0.0, world.elapsed_secs],
                fur_motion_world: fur_motion,
                eye_and_bio: eye_bio,
                breed_optics,
            };
            self.queue
                .write_buffer(&sh.uniform_buf, 0, bytemuck::bytes_of(&cu));
        }
    }

    fn encode_shadow_pass(&self, encoder: &mut wgpu::CommandEncoder, scene_mode: SceneMode) {
        let mut spass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("shadow_pass"),
            color_attachments: &[],
            depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment {
                view: &self.shadow_view,
                depth_ops: Some(wgpu::Operations {
                    load: wgpu::LoadOp::Clear(1.0),
                    store: wgpu::StoreOp::Store,
                }),
                stencil_ops: None,
            }),
            timestamp_writes: None,
            occlusion_query_set: None,
        });
        spass.set_pipeline(&self.shadow_static_pipeline);
        for part in self.active_scene_parts(scene_mode) {
            if !part.casts_shadow {
                continue;
            }
            spass.set_bind_group(0, &part.shadow_bind_group, &[]);
            spass.set_vertex_buffer(0, part.vertex_buf.slice(..));
            spass.set_index_buffer(part.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            spass.draw_indexed(0..part.index_count, 0, 0..1);
        }
        spass.set_pipeline(&self.shadow_skinned_pipeline);
        spass.set_bind_group(0, &self.cat_shadow_bind_group, &[]);
        spass.set_bind_group(1, &self.bones_bind_group, &[]);
        for part in &self.cat_parts {
            if !part.kind.casts_opaque_shadow() {
                continue;
            }
            spass.set_vertex_buffer(0, part.vertex_buf.slice(..));
            spass.set_index_buffer(part.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            spass.draw_indexed(0..part.index_count, 0, 0..1);
        }
    }

    fn encode_main_pass(
        &self,
        encoder: &mut wgpu::CommandEncoder,
        resolve_target: &wgpu::TextureView,
        clear_rgba: [f64; 4],
        scene_mode: SceneMode,
    ) {
        let mut rpass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("main_3d_pass"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &self.msaa_view,
                resolve_target: Some(resolve_target),
                ops: wgpu::Operations {
                    load: wgpu::LoadOp::Clear(wgpu::Color {
                        r: clear_rgba[0],
                        g: clear_rgba[1],
                        b: clear_rgba[2],
                        a: clear_rgba[3],
                    }),
                    store: wgpu::StoreOp::Discard,
                },
            })],
            depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment {
                view: &self.depth_view,
                depth_ops: Some(wgpu::Operations {
                    load: wgpu::LoadOp::Clear(1.0),
                    store: wgpu::StoreOp::Store,
                }),
                stencil_ops: None,
            }),
            timestamp_writes: None,
            occlusion_query_set: None,
        });

        rpass.set_pipeline(&self.room_pipeline);
        rpass.set_bind_group(0, &self.frame_bind_group, &[]);
        for part in self.active_scene_parts(scene_mode) {
            rpass.set_bind_group(1, &part.bind_group, &[]);
            rpass.set_vertex_buffer(0, part.vertex_buf.slice(..));
            rpass.set_index_buffer(part.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            rpass.draw_indexed(0..part.index_count, 0, 0..1);
        }

        rpass.set_pipeline(&self.cat_solid_pipeline);
        rpass.set_bind_group(0, &self.frame_bind_group, &[]);
        rpass.set_bind_group(1, &self.bones_bind_group, &[]);
        for part in &self.cat_parts {
            if matches!(part.kind, CatPartKind::Cornea | CatPartKind::FurCards) {
                continue;
            }
            rpass.set_bind_group(2, &part.bind_group, &[]);
            rpass.set_vertex_buffer(0, part.vertex_buf.slice(..));
            rpass.set_index_buffer(part.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            rpass.draw_indexed(0..part.index_count, 0, 0..1);
        }

        rpass.set_pipeline(&self.cat_furcards_pipeline);
        rpass.set_bind_group(0, &self.frame_bind_group, &[]);
        rpass.set_bind_group(1, &self.bones_bind_group, &[]);
        for part in &self.cat_parts {
            if part.kind != CatPartKind::FurCards {
                continue;
            }
            rpass.set_bind_group(2, &part.bind_group, &[]);
            rpass.set_vertex_buffer(0, part.vertex_buf.slice(..));
            rpass.set_index_buffer(part.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            rpass.draw_indexed(0..part.index_count, 0, 0..1);
        }

        rpass.set_pipeline(&self.cat_cornea_pipeline);
        rpass.set_bind_group(0, &self.frame_bind_group, &[]);
        rpass.set_bind_group(1, &self.bones_bind_group, &[]);
        for part in &self.cat_parts {
            if part.kind != CatPartKind::Cornea {
                continue;
            }
            rpass.set_bind_group(2, &part.bind_group, &[]);
            rpass.set_vertex_buffer(0, part.vertex_buf.slice(..));
            rpass.set_index_buffer(part.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            rpass.draw_indexed(0..part.index_count, 0, 0..1);
        }

        rpass.set_pipeline(&self.cat_fur_pipeline);
        rpass.set_bind_group(0, &self.frame_bind_group, &[]);
        rpass.set_bind_group(1, &self.bones_bind_group, &[]);
        for body in self
            .cat_parts
            .iter()
            .filter(|p| p.kind == CatPartKind::Body)
        {
            rpass.set_vertex_buffer(0, body.vertex_buf.slice(..));
            rpass.set_index_buffer(body.index_buf.slice(..), wgpu::IndexFormat::Uint32);
            for sh in &self.fur_shells {
                rpass.set_bind_group(2, &sh.bind_group, &[]);
                rpass.draw_indexed(0..body.index_count, 0, 0..1);
            }
        }
    }

    fn encode_scene_passes(
        &self,
        encoder: &mut wgpu::CommandEncoder,
        resolve_target: &wgpu::TextureView,
        clear_rgba: [f64; 4],
        scene_mode: SceneMode,
    ) {
        self.encode_shadow_pass(encoder, scene_mode);
        self.encode_main_pass(encoder, resolve_target, clear_rgba, scene_mode);
    }

    pub fn render_to_window(&mut self, world: &mut GameWorld) -> Result<(), String> {
        if self.minimized || self.width == 0 || self.height == 0 {
            return Ok(());
        }
        self.update_gpu_uniforms(world);
        let Some(surf) = self.surface.as_ref() else {
            return Err("renderer is headless; no window surface".to_owned());
        };
        let frame = match surf.get_current_texture() {
            Ok(frame) => frame,
            Err(wgpu::SurfaceError::Lost | wgpu::SurfaceError::Outdated) => {
                if let Some(cfg) = self.surface_config.as_ref() {
                    surf.configure(&self.device, cfg);
                }
                return Ok(());
            }
            Err(wgpu::SurfaceError::Timeout) => return Ok(()),
            Err(err) => return Err(format!("failed to acquire swapchain texture: {err}")),
        };
        let view = frame
            .texture
            .create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder = self
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                label: Some("window_encoder"),
            });
        let clear = world.lighting().clear_color;
        self.encode_scene_passes(&mut encoder, &view, clear, world.scene_mode);
        self.queue.submit(std::iter::once(encoder.finish()));
        frame.present();
        Ok(())
    }

    pub fn render_to_rgba(&mut self, world: &mut GameWorld) -> Result<LoadedImageRgba, String> {
        self.update_gpu_uniforms(world);
        let target_tex = self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("headless_resolve"),
            size: wgpu::Extent3d {
                width: self.width,
                height: self.height,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: self.color_format,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });
        let target_view = target_tex.create_view(&wgpu::TextureViewDescriptor::default());

        let bytes_per_pixel = 4_u32;
        let unpadded_bpr = self.width * bytes_per_pixel;
        let align = wgpu::COPY_BYTES_PER_ROW_ALIGNMENT;
        let padded_bpr = unpadded_bpr.div_ceil(align) * align;
        let readback_buf = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("headless_readback"),
            size: u64::from(padded_bpr) * u64::from(self.height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });

        let mut encoder = self
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                label: Some("headless_encoder"),
            });
        let clear = world.lighting().clear_color;
        self.encode_scene_passes(&mut encoder, &target_view, clear, world.scene_mode);
        encoder.copy_texture_to_buffer(
            wgpu::TexelCopyTextureInfo {
                texture: &target_tex,
                mip_level: 0,
                origin: wgpu::Origin3d::ZERO,
                aspect: wgpu::TextureAspect::All,
            },
            wgpu::TexelCopyBufferInfo {
                buffer: &readback_buf,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded_bpr),
                    rows_per_image: Some(self.height),
                },
            },
            wgpu::Extent3d {
                width: self.width,
                height: self.height,
                depth_or_array_layers: 1,
            },
        );
        self.queue.submit(std::iter::once(encoder.finish()));

        let slice = readback_buf.slice(..);
        let (tx, rx) = std::sync::mpsc::channel();
        slice.map_async(wgpu::MapMode::Read, move |res| {
            drop(tx.send(res));
        });
        self.device.poll(wgpu::Maintain::Wait);
        rx.recv()
            .map_err(|err| format!("readback channel error: {err}"))?
            .map_err(|err| format!("failed to map readback buffer: {err}"))?;

        let mapped = slice.get_mapped_range();
        let row_bytes = u32_to_usize_sat(unpadded_bpr);
        let stride = u32_to_usize_sat(padded_bpr);
        let h_usize = u32_to_usize_sat(self.height);
        let mut rgba = Vec::with_capacity(row_bytes * h_usize);
        for y in 0..h_usize {
            let start = y * stride;
            if let Some(row) = mapped.get(start..start + row_bytes) {
                rgba.extend_from_slice(row);
            }
        }
        drop(mapped);
        readback_buf.unmap();

        Ok(LoadedImageRgba {
            width: self.width,
            height: self.height,
            rgba,
        })
    }
}

fn resolve_room_part_state(part: &GpuRoomPart, world: &GameWorld) -> (Mat4, [f32; 3], f32, f32) {
    let vis = &world.visual;
    let room = &vis.room;
    let water_pos = if room.water_separated {
        WATER_BOWL_SEPARATED_POS
    } else {
        WATER_BOWL_BESIDE_FOOD_POS
    };
    let hidden = Mat4::from_translation(Vec3::new(0.0, -5.0, 0.0)) * Mat4::from_scale(Vec3::ZERO);
    let mut model = part.base_model;
    let mut emissive = part.emissive;
    let mut tint = part.tint;
    let mut uv_scroll = 0.0_f32;
    match part.name {
        "FoodBowl" => {
            let sy = if room.bowl_shallow { 0.80 } else { 1.18 };
            model = Mat4::from_translation(FOOD_BOWL_WORLD_POS)
                * Mat4::from_scale(Vec3::new(1.0, sy, 1.0));
        }
        "FoodMound" => {
            if room.food_fill <= 0.01 || room.food_kind == FoodKind::None {
                model = hidden;
            } else {
                let base_tint = match room.food_kind {
                    FoodKind::Wet => [0.84, 0.48, 0.35],
                    FoodKind::DryKibble => [0.56, 0.38, 0.24],
                    FoodKind::Treat => [0.90, 0.72, 0.42],
                    FoodKind::None => [0.0, 0.0, 0.0],
                };
                let fresh = 0.55 + 0.45 * room.food_freshness.clamp(0.0, 1.0);
                tint = [
                    base_tint[0] * fresh,
                    base_tint[1] * fresh,
                    base_tint[2] * fresh,
                ];
                let fy = room.food_fill.clamp(0.05, 1.0);
                model = Mat4::from_translation(FOOD_BOWL_WORLD_POS)
                    * Mat4::from_scale(Vec3::new(1.0, fy, 1.0));
            }
        }
        "WaterBowl" => model = Mat4::from_translation(water_pos),
        "WaterSurface" => {
            if room.water_fill <= 0.01 {
                model = hidden;
            } else {
                let drop = (1.0 - room.water_fill.clamp(0.0, 1.0)) * 0.026;
                model = Mat4::from_translation(water_pos - Vec3::new(0.0, drop, 0.0));
                if room.fountain_active {
                    uv_scroll = (world.elapsed_secs * 0.35).fract();
                    emissive = 0.14;
                }
            }
        }
        "ToyBall" => {
            model = if room.toy_active {
                Mat4::from_translation(vis.toy_world_pos)
            } else {
                hidden
            };
        }
        "LitterTray" => {
            let tidy = 0.65 + 0.35 * room.tray_tidy.clamp(0.0, 1.0);
            tint = [
                part.tint[0] * tidy,
                part.tint[1] * tidy,
                part.tint[2] * tidy,
            ];
        }
        "LampShade" => emissive = if world.lamp_on { 0.85 } else { 0.0 },
        "WindowSky" => match world.time_of_day {
            crate::game::TimeOfDay::Morning => {
                tint = [0.88, 0.95, 1.0];
                emissive = 0.92;
            }
            crate::game::TimeOfDay::GoldenSunset => {
                tint = [1.0, 0.66, 0.38];
                emissive = 0.96;
            }
            crate::game::TimeOfDay::CozyNight => {
                tint = [0.14, 0.20, 0.40];
                emissive = 0.28;
            }
        },
        _ => {}
    }
    (model, tint, emissive, uv_scroll)
}

fn compute_snapped_shadow_vp(cat_pos: Vec3, sun_dir: Vec3) -> Mat4 {
    let dir = sun_dir.normalize_or_zero();
    let up_ref = if dir.y.abs() > 0.96 { Vec3::Z } else { Vec3::Y };
    let right = up_ref.cross(dir).normalize_or_zero();
    let up = dir.cross(right).normalize_or_zero();

    let center = cat_pos + Vec3::new(0.0, 0.18, 0.0);
    let texel_w = (2.0 * SHADOW_ORTHO_HALF) / u32_dim_to_f32(SHADOW_SIZE);
    let snap_x = (center.dot(right) / texel_w).round() * texel_w;
    let snap_y = (center.dot(up) / texel_w).round() * texel_w;
    let depth_z = center.dot(dir);
    let snapped_target = right * snap_x + up * snap_y + dir * depth_z;

    let light_pos = snapped_target + dir * 2.6;
    let light_view = Mat4::look_at_rh(light_pos, snapped_target, up);
    let light_proj = Mat4::orthographic_rh(
        -SHADOW_ORTHO_HALF,
        SHADOW_ORTHO_HALF,
        -SHADOW_ORTHO_HALF,
        SHADOW_ORTHO_HALF,
        0.6,
        4.8,
    );
    light_proj * light_view
}

#[must_use]
pub const fn mip_level_count_for(width: u32, height: u32) -> u32 {
    let max_dim = if width >= height { width } else { height };
    let clamped = if max_dim == 0 { 1 } else { max_dim };
    clamped.ilog2() + 1
}

fn build_srgb_to_linear_lut() -> [f32; 256] {
    let mut lut = [0.0_f32; 256];
    for (idx, slot) in lut.iter_mut().enumerate() {
        let byte = u8::try_from(idx).unwrap_or(u8::MAX);
        *slot = srgb_u8_to_linear(byte);
    }
    lut
}

fn downsample_rgba_2x(
    src_w: u32,
    src_h: u32,
    src_data: &[u8],
    srgb: bool,
    srgb_lut: &[f32; 256],
) -> (u32, u32, Vec<u8>) {
    let next_w = (src_w / 2).max(1);
    let next_h = (src_h / 2).max(1);
    let dst_width = u32_to_usize_sat(next_w);
    let dst_height = u32_to_usize_sat(next_h);
    let src_width = u32_to_usize_sat(src_w.max(1));
    let src_height = u32_to_usize_sat(src_h.max(1));
    let mut next_data = Vec::with_capacity(dst_width * dst_height * 4);
    for y in 0..dst_height {
        let sy0 = (y * 2).min(src_height - 1);
        let sy1 = (sy0 + 1).min(src_height - 1);
        let row0 = sy0 * src_width;
        let row1 = sy1 * src_width;
        for x in 0..dst_width {
            let sx0 = (x * 2).min(src_width - 1);
            let sx1 = (sx0 + 1).min(src_width - 1);
            let bases = [
                (row0 + sx0) * 4,
                (row0 + sx1) * 4,
                (row1 + sx0) * 4,
                (row1 + sx1) * 4,
            ];
            let mut acc = [0.0_f32; 4];
            for base in bases {
                let r = src_data.get(base).copied().unwrap_or(0);
                let g = src_data.get(base + 1).copied().unwrap_or(0);
                let b = src_data.get(base + 2).copied().unwrap_or(0);
                let a = src_data.get(base + 3).copied().unwrap_or(255);
                if srgb {
                    acc[0] += srgb_lut.get(usize::from(r)).copied().unwrap_or(0.0);
                    acc[1] += srgb_lut.get(usize::from(g)).copied().unwrap_or(0.0);
                    acc[2] += srgb_lut.get(usize::from(b)).copied().unwrap_or(0.0);
                } else {
                    acc[0] += f32::from(r) / 255.0;
                    acc[1] += f32::from(g) / 255.0;
                    acc[2] += f32::from(b) / 255.0;
                }
                acc[3] += f32::from(a) / 255.0;
            }
            if srgb {
                next_data.push(linear_to_srgb_u8(acc[0] * 0.25));
                next_data.push(linear_to_srgb_u8(acc[1] * 0.25));
                next_data.push(linear_to_srgb_u8(acc[2] * 0.25));
            } else {
                next_data.push(unit_f32_to_u8(acc[0] * 0.25));
                next_data.push(unit_f32_to_u8(acc[1] * 0.25));
                next_data.push(unit_f32_to_u8(acc[2] * 0.25));
            }
            next_data.push(unit_f32_to_u8(acc[3] * 0.25));
        }
    }
    (next_w, next_h, next_data)
}

fn usize_to_u64(v: usize) -> u64 {
    u64::try_from(v).unwrap_or(u64::MAX)
}

fn room_tex_key(kind: RoomTextureKind) -> u8 {
    match kind {
        RoomTextureKind::OakFloor => 0,
        RoomTextureKind::WovenRug => 1,
        RoomTextureKind::PlasterWall => 2,
        RoomTextureKind::FabricSage => 3,
        RoomTextureKind::SisalRope => 4,
        RoomTextureKind::WhiteCeramic => 5,
        RoomTextureKind::SkyGlow => 6,
    }
}

fn uniform_entry(binding: u32, visibility: wgpu::ShaderStages) -> wgpu::BindGroupLayoutEntry {
    wgpu::BindGroupLayoutEntry {
        binding,
        visibility,
        ty: wgpu::BindingType::Buffer {
            ty: wgpu::BufferBindingType::Uniform,
            has_dynamic_offset: false,
            min_binding_size: None,
        },
        count: None,
    }
}

fn tex2d_entry(binding: u32) -> wgpu::BindGroupLayoutEntry {
    wgpu::BindGroupLayoutEntry {
        binding,
        visibility: wgpu::ShaderStages::FRAGMENT,
        ty: wgpu::BindingType::Texture {
            sample_type: wgpu::TextureSampleType::Float { filterable: true },
            view_dimension: wgpu::TextureViewDimension::D2,
            multisampled: false,
        },
        count: None,
    }
}

fn sampler_entry(binding: u32) -> wgpu::BindGroupLayoutEntry {
    wgpu::BindGroupLayoutEntry {
        binding,
        visibility: wgpu::ShaderStages::FRAGMENT,
        ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
        count: None,
    }
}

fn make_cat_mat_bg(
    device: &wgpu::Device,
    layout: &wgpu::BindGroupLayout,
    uniform_buf: &wgpu::Buffer,
    albedo: &wgpu::TextureView,
    shared: &CatSharedViews,
    linear_sampler: &wgpu::Sampler,
    clamp_sampler: &wgpu::Sampler,
) -> wgpu::BindGroup {
    device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("cat_mat_bg"),
        layout,
        entries: &[
            wgpu::BindGroupEntry {
                binding: 0,
                resource: uniform_buf.as_entire_binding(),
            },
            wgpu::BindGroupEntry {
                binding: 1,
                resource: wgpu::BindingResource::TextureView(albedo),
            },
            wgpu::BindGroupEntry {
                binding: 2,
                resource: wgpu::BindingResource::TextureView(&shared.normal),
            },
            wgpu::BindGroupEntry {
                binding: 3,
                resource: wgpu::BindingResource::TextureView(&shared.flow_len),
            },
            wgpu::BindGroupEntry {
                binding: 4,
                resource: wgpu::BindingResource::TextureView(&shared.root_ao),
            },
            wgpu::BindGroupEntry {
                binding: 5,
                resource: wgpu::BindingResource::TextureView(&shared.fur_card),
            },
            wgpu::BindGroupEntry {
                binding: 6,
                resource: wgpu::BindingResource::Sampler(linear_sampler),
            },
            wgpu::BindGroupEntry {
                binding: 7,
                resource: wgpu::BindingResource::Sampler(clamp_sampler),
            },
        ],
    })
}

fn upload_rgba_texture(
    device: &wgpu::Device,
    queue: &wgpu::Queue,
    label: &str,
    img: &LoadedImageRgba,
    srgb: bool,
) -> Result<wgpu::TextureView, String> {
    let width = img.width.max(1);
    let height = img.height.max(1);
    let max_dim = device.limits().max_texture_dimension_2d;
    if width > max_dim || height > max_dim {
        return Err(format!(
            "texture {label} ({width}x{height}) exceeds GPU max_texture_dimension_2d ({max_dim})"
        ));
    }
    let format = if srgb {
        wgpu::TextureFormat::Rgba8UnormSrgb
    } else {
        wgpu::TextureFormat::Rgba8Unorm
    };
    let mip_level_count = mip_level_count_for(width, height);
    let size = wgpu::Extent3d {
        width,
        height,
        depth_or_array_layers: 1,
    };
    let tex = device.create_texture(&wgpu::TextureDescriptor {
        label: Some(label),
        size,
        mip_level_count,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    });

    let write_level = |level: u32, mw: u32, mh: u32, data: &[u8]| {
        queue.write_texture(
            wgpu::TexelCopyTextureInfo {
                texture: &tex,
                mip_level: level,
                origin: wgpu::Origin3d::ZERO,
                aspect: wgpu::TextureAspect::All,
            },
            data,
            wgpu::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(mw * 4),
                rows_per_image: Some(mh),
            },
            wgpu::Extent3d {
                width: mw,
                height: mh,
                depth_or_array_layers: 1,
            },
        );
    };

    write_level(0, width, height, &img.rgba);
    let srgb_lut = build_srgb_to_linear_lut();
    let mut cur_w = width;
    let mut cur_h = height;
    let mut owned_prev: Option<Vec<u8>> = None;
    for level in 1..mip_level_count {
        let src_slice = owned_prev.as_deref().unwrap_or(img.rgba.as_slice());
        let (next_w, next_h, next_data) =
            downsample_rgba_2x(cur_w, cur_h, src_slice, srgb, &srgb_lut);
        write_level(level, next_w, next_h, &next_data);
        cur_w = next_w;
        cur_h = next_h;
        owned_prev = Some(next_data);
    }
    Ok(tex.create_view(&wgpu::TextureViewDescriptor::default()))
}

fn create_screen_targets(
    device: &wgpu::Device,
    color_format: wgpu::TextureFormat,
    width: u32,
    height: u32,
) -> (wgpu::TextureView, wgpu::TextureView) {
    let size = wgpu::Extent3d {
        width: width.max(1),
        height: height.max(1),
        depth_or_array_layers: 1,
    };
    let msaa = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("msaa_color"),
        size,
        mip_level_count: 1,
        sample_count: MSAA_SAMPLES,
        dimension: wgpu::TextureDimension::D2,
        format: color_format,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT,
        view_formats: &[],
    });
    let depth = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("msaa_depth"),
        size,
        mip_level_count: 1,
        sample_count: MSAA_SAMPLES,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Depth32Float,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT,
        view_formats: &[],
    });
    (
        msaa.create_view(&wgpu::TextureViewDescriptor::default()),
        depth.create_view(&wgpu::TextureViewDescriptor::default()),
    )
}

fn shadow_depth_state() -> wgpu::DepthStencilState {
    wgpu::DepthStencilState {
        format: wgpu::TextureFormat::Depth32Float,
        depth_write_enabled: true,
        depth_compare: wgpu::CompareFunction::Less,
        stencil: wgpu::StencilState::default(),
        bias: wgpu::DepthBiasState {
            constant: 1,
            slope_scale: 1.0,
            clamp: 0.01,
        },
    }
}

fn main_depth_state(write: bool) -> wgpu::DepthStencilState {
    wgpu::DepthStencilState {
        format: wgpu::TextureFormat::Depth32Float,
        depth_write_enabled: write,
        depth_compare: wgpu::CompareFunction::LessEqual,
        stencil: wgpu::StencilState::default(),
        bias: wgpu::DepthBiasState::default(),
    }
}

fn room_vertex_layout() -> wgpu::VertexBufferLayout<'static> {
    const ATTRS: [wgpu::VertexAttribute; 4] = wgpu::vertex_attr_array![
        0 => Float32x3,
        1 => Float32x3,
        2 => Float32x2,
        3 => Float32x3,
    ];
    wgpu::VertexBufferLayout {
        array_stride: usize_to_u64(std::mem::size_of::<RoomVertex>()),
        step_mode: wgpu::VertexStepMode::Vertex,
        attributes: &ATTRS,
    }
}

fn cat_vertex_layout() -> wgpu::VertexBufferLayout<'static> {
    const ATTRS: [wgpu::VertexAttribute; 8] = wgpu::vertex_attr_array![
        0 => Float32x3,
        1 => Float32x3,
        2 => Float32x2,
        3 => Float32x2,
        4 => Float32x3,
        5 => Float32x3,
        6 => Uint32x4,
        7 => Float32x4,
    ];
    wgpu::VertexBufferLayout {
        array_stride: usize_to_u64(std::mem::size_of::<CatVertex>()),
        step_mode: wgpu::VertexStepMode::Vertex,
        attributes: &ATTRS,
    }
}

struct InitTarget<'a> {
    adapter: &'a wgpu::Adapter,
    surface_bundle: Option<(wgpu::Surface<'static>, wgpu::SurfaceCapabilities)>,
    color_format: wgpu::TextureFormat,
    width: u32,
    height: u32,
    rig: CatRigAsset,
    tex_dir: &'a Path,
    normal_path: &'a Path,
    breed_filter: Option<usize>,
}

struct SamplersAndShadow {
    shadow_view: wgpu::TextureView,
    shadow_sampler: wgpu::Sampler,
    linear_sampler: wgpu::Sampler,
    clamp_sampler: wgpu::Sampler,
}

struct BindLayouts {
    frame: wgpu::BindGroupLayout,
    bones: wgpu::BindGroupLayout,
    shadow_obj: wgpu::BindGroupLayout,
    room_mat: wgpu::BindGroupLayout,
    cat_mat: wgpu::BindGroupLayout,
}

struct SharedUniforms {
    frame_uniform_buf: wgpu::Buffer,
    frame_bind_group: wgpu::BindGroup,
    bones_uniform_buf: wgpu::Buffer,
    bones_bind_group: wgpu::BindGroup,
    cat_shadow_uniform_buf: wgpu::Buffer,
    cat_shadow_bind_group: wgpu::BindGroup,
}

struct RenderPipelines {
    shadow_static: wgpu::RenderPipeline,
    shadow_skinned: wgpu::RenderPipeline,
    room: wgpu::RenderPipeline,
    cat_solid: wgpu::RenderPipeline,
    cat_furcards: wgpu::RenderPipeline,
    cat_cornea: wgpu::RenderPipeline,
    cat_fur: wgpu::RenderPipeline,
}

struct UploadedTextures {
    shared_views: CatSharedViews,
    coat_views: BTreeMap<usize, wgpu::TextureView>,
    iris_views: BTreeMap<String, wgpu::TextureView>,
    room_tex_map: BTreeMap<u8, wgpu::TextureView>,
}

fn configure_surface(
    device: &wgpu::Device,
    surface_bundle: Option<(wgpu::Surface<'static>, wgpu::SurfaceCapabilities)>,
    color_format: wgpu::TextureFormat,
    width: u32,
    height: u32,
) -> (
    Option<wgpu::Surface<'static>>,
    Option<wgpu::SurfaceConfiguration>,
) {
    let Some((surf, caps)) = surface_bundle else {
        return (None, None);
    };
    let alpha_mode = caps
        .alpha_modes
        .first()
        .copied()
        .unwrap_or(wgpu::CompositeAlphaMode::Auto);
    let cfg = wgpu::SurfaceConfiguration {
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT,
        format: color_format,
        width,
        height,
        present_mode: wgpu::PresentMode::Fifo,
        alpha_mode,
        view_formats: Vec::new(),
        desired_maximum_frame_latency: 2,
    };
    surf.configure(device, &cfg);
    (Some(surf), Some(cfg))
}

fn create_shadow_and_samplers(device: &wgpu::Device) -> SamplersAndShadow {
    let shadow_tex = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("shadow_map_2048"),
        size: wgpu::Extent3d {
            width: SHADOW_SIZE,
            height: SHADOW_SIZE,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Depth32Float,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
    });
    let shadow_view = shadow_tex.create_view(&wgpu::TextureViewDescriptor::default());
    let shadow_sampler = device.create_sampler(&wgpu::SamplerDescriptor {
        label: Some("shadow_cmp_sampler"),
        address_mode_u: wgpu::AddressMode::ClampToEdge,
        address_mode_v: wgpu::AddressMode::ClampToEdge,
        mag_filter: wgpu::FilterMode::Linear,
        min_filter: wgpu::FilterMode::Linear,
        compare: Some(wgpu::CompareFunction::LessEqual),
        ..Default::default()
    });
    let linear_sampler = device.create_sampler(&wgpu::SamplerDescriptor {
        label: Some("linear_aniso_wrap_sampler"),
        address_mode_u: wgpu::AddressMode::Repeat,
        address_mode_v: wgpu::AddressMode::Repeat,
        mag_filter: wgpu::FilterMode::Linear,
        min_filter: wgpu::FilterMode::Linear,
        mipmap_filter: wgpu::FilterMode::Linear,
        anisotropy_clamp: 16,
        ..Default::default()
    });
    let clamp_sampler = device.create_sampler(&wgpu::SamplerDescriptor {
        label: Some("linear_aniso_clamp_sampler"),
        address_mode_u: wgpu::AddressMode::ClampToEdge,
        address_mode_v: wgpu::AddressMode::ClampToEdge,
        mag_filter: wgpu::FilterMode::Linear,
        min_filter: wgpu::FilterMode::Linear,
        mipmap_filter: wgpu::FilterMode::Linear,
        anisotropy_clamp: 16,
        ..Default::default()
    });
    SamplersAndShadow {
        shadow_view,
        shadow_sampler,
        linear_sampler,
        clamp_sampler,
    }
}

fn create_bind_layouts(device: &wgpu::Device) -> BindLayouts {
    let frame = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
        label: Some("frame_layout"),
        entries: &[
            uniform_entry(0, wgpu::ShaderStages::VERTEX_FRAGMENT),
            wgpu::BindGroupLayoutEntry {
                binding: 1,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Depth,
                    view_dimension: wgpu::TextureViewDimension::D2,
                    multisampled: false,
                },
                count: None,
            },
            wgpu::BindGroupLayoutEntry {
                binding: 2,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Comparison),
                count: None,
            },
        ],
    });
    let bones = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
        label: Some("bones_layout"),
        entries: &[uniform_entry(0, wgpu::ShaderStages::VERTEX)],
    });
    let shadow_obj = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
        label: Some("shadow_obj_layout"),
        entries: &[uniform_entry(0, wgpu::ShaderStages::VERTEX)],
    });
    let room_mat = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
        label: Some("room_mat_layout"),
        entries: &[
            uniform_entry(0, wgpu::ShaderStages::VERTEX_FRAGMENT),
            tex2d_entry(1),
            sampler_entry(2),
        ],
    });
    let cat_mat = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
        label: Some("cat_mat_layout"),
        entries: &[
            uniform_entry(0, wgpu::ShaderStages::VERTEX_FRAGMENT),
            tex2d_entry(1),
            tex2d_entry(2),
            tex2d_entry(3),
            tex2d_entry(4),
            tex2d_entry(5),
            sampler_entry(6),
            sampler_entry(7),
        ],
    });
    BindLayouts {
        frame,
        bones,
        shadow_obj,
        room_mat,
        cat_mat,
    }
}

fn create_shared_uniforms(
    device: &wgpu::Device,
    layouts: &BindLayouts,
    shadow_view: &wgpu::TextureView,
    shadow_sampler: &wgpu::Sampler,
) -> SharedUniforms {
    let frame_uniform_buf = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("frame_uniform"),
        size: usize_to_u64(std::mem::size_of::<FrameUniform>()),
        usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let frame_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("frame_bg"),
        layout: &layouts.frame,
        entries: &[
            wgpu::BindGroupEntry {
                binding: 0,
                resource: frame_uniform_buf.as_entire_binding(),
            },
            wgpu::BindGroupEntry {
                binding: 1,
                resource: wgpu::BindingResource::TextureView(shadow_view),
            },
            wgpu::BindGroupEntry {
                binding: 2,
                resource: wgpu::BindingResource::Sampler(shadow_sampler),
            },
        ],
    });

    let init_bones = BoneUniform {
        mats: [Mat4::IDENTITY.to_cols_array_2d(); MAX_BONES],
    };
    let bones_uniform_buf = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
        label: Some("bones_uniform"),
        contents: bytemuck::bytes_of(&init_bones),
        usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
    });
    let bones_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("bones_bg"),
        layout: &layouts.bones,
        entries: &[wgpu::BindGroupEntry {
            binding: 0,
            resource: bones_uniform_buf.as_entire_binding(),
        }],
    });

    let cat_shadow_uniform_buf = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("cat_shadow_uniform"),
        size: usize_to_u64(std::mem::size_of::<ShadowUniform>()),
        usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let cat_shadow_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("cat_shadow_bg"),
        layout: &layouts.shadow_obj,
        entries: &[wgpu::BindGroupEntry {
            binding: 0,
            resource: cat_shadow_uniform_buf.as_entire_binding(),
        }],
    });

    SharedUniforms {
        frame_uniform_buf,
        frame_bind_group,
        bones_uniform_buf,
        bones_bind_group,
        cat_shadow_uniform_buf,
        cat_shadow_bind_group,
    }
}

fn create_render_pipelines(
    device: &wgpu::Device,
    layouts: &BindLayouts,
    color_format: wgpu::TextureFormat,
) -> RenderPipelines {
    let (shadow_static, shadow_skinned, room) =
        create_shadow_and_room_pipelines(device, layouts, color_format);
    let (cat_solid, cat_furcards, cat_cornea, cat_fur) =
        create_cat_pipelines(device, layouts, color_format);
    RenderPipelines {
        shadow_static,
        shadow_skinned,
        room,
        cat_solid,
        cat_furcards,
        cat_cornea,
        cat_fur,
    }
}

fn create_shadow_and_room_pipelines(
    device: &wgpu::Device,
    layouts: &BindLayouts,
    color_format: wgpu::TextureFormat,
) -> (
    wgpu::RenderPipeline,
    wgpu::RenderPipeline,
    wgpu::RenderPipeline,
) {
    let shadow_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
        label: Some("shadow_wgsl"),
        source: wgpu::ShaderSource::Wgsl(include_str!("shaders/shadow.wgsl").into()),
    });
    let room_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
        label: Some("room_wgsl"),
        source: wgpu::ShaderSource::Wgsl(include_str!("shaders/room.wgsl").into()),
    });
    let shadow_static_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
        label: Some("shadow_static_pl"),
        bind_group_layouts: &[&layouts.shadow_obj],
        push_constant_ranges: &[],
    });
    let shadow_skinned_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
        label: Some("shadow_skinned_pl"),
        bind_group_layouts: &[&layouts.shadow_obj, &layouts.bones],
        push_constant_ranges: &[],
    });
    let room_pl = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
        label: Some("room_pl"),
        bind_group_layouts: &[&layouts.frame, &layouts.room_mat],
        push_constant_ranges: &[],
    });

    let shadow_static = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some("shadow_static_pipe"),
        layout: Some(&shadow_static_layout),
        vertex: wgpu::VertexState {
            module: &shadow_shader,
            entry_point: Some("vs_static"),
            buffers: &[room_vertex_layout()],
            compilation_options: wgpu::PipelineCompilationOptions::default(),
        },
        fragment: None,
        primitive: wgpu::PrimitiveState {
            cull_mode: Some(wgpu::Face::Back),
            ..Default::default()
        },
        depth_stencil: Some(shadow_depth_state()),
        multisample: wgpu::MultisampleState::default(),
        multiview: None,
        cache: None,
    });
    let shadow_skinned = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some("shadow_skinned_pipe"),
        layout: Some(&shadow_skinned_layout),
        vertex: wgpu::VertexState {
            module: &shadow_shader,
            entry_point: Some("vs_skinned"),
            buffers: &[cat_vertex_layout()],
            compilation_options: wgpu::PipelineCompilationOptions::default(),
        },
        fragment: None,
        primitive: wgpu::PrimitiveState {
            cull_mode: None,
            ..Default::default()
        },
        depth_stencil: Some(shadow_depth_state()),
        multisample: wgpu::MultisampleState::default(),
        multiview: None,
        cache: None,
    });
    let room = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some("room_pipe"),
        layout: Some(&room_pl),
        vertex: wgpu::VertexState {
            module: &room_shader,
            entry_point: Some("vs_room"),
            buffers: &[room_vertex_layout()],
            compilation_options: wgpu::PipelineCompilationOptions::default(),
        },
        fragment: Some(wgpu::FragmentState {
            module: &room_shader,
            entry_point: Some("fs_room"),
            targets: &[Some(wgpu::ColorTargetState {
                format: color_format,
                blend: Some(wgpu::BlendState::REPLACE),
                write_mask: wgpu::ColorWrites::ALL,
            })],
            compilation_options: wgpu::PipelineCompilationOptions::default(),
        }),
        primitive: wgpu::PrimitiveState {
            cull_mode: Some(wgpu::Face::Back),
            ..Default::default()
        },
        depth_stencil: Some(main_depth_state(true)),
        multisample: wgpu::MultisampleState {
            count: MSAA_SAMPLES,
            mask: !0,
            alpha_to_coverage_enabled: false,
        },
        multiview: None,
        cache: None,
    });
    (shadow_static, shadow_skinned, room)
}

struct CatPipelineSpec<'a> {
    label: &'a str,
    frag_entry: &'a str,
    blend: wgpu::BlendState,
    cull_mode: Option<wgpu::Face>,
    depth_write: bool,
    alpha_to_coverage: bool,
}

fn build_cat_pipeline(
    device: &wgpu::Device,
    layout: &wgpu::PipelineLayout,
    shader: &wgpu::ShaderModule,
    color_format: wgpu::TextureFormat,
    spec: &CatPipelineSpec<'_>,
) -> wgpu::RenderPipeline {
    device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some(spec.label),
        layout: Some(layout),
        vertex: wgpu::VertexState {
            module: shader,
            entry_point: Some("vs_cat"),
            buffers: &[cat_vertex_layout()],
            compilation_options: wgpu::PipelineCompilationOptions::default(),
        },
        fragment: Some(wgpu::FragmentState {
            module: shader,
            entry_point: Some(spec.frag_entry),
            targets: &[Some(wgpu::ColorTargetState {
                format: color_format,
                blend: Some(spec.blend),
                write_mask: wgpu::ColorWrites::ALL,
            })],
            compilation_options: wgpu::PipelineCompilationOptions::default(),
        }),
        primitive: wgpu::PrimitiveState {
            cull_mode: spec.cull_mode,
            ..Default::default()
        },
        depth_stencil: Some(main_depth_state(spec.depth_write)),
        multisample: wgpu::MultisampleState {
            count: MSAA_SAMPLES,
            mask: !0,
            alpha_to_coverage_enabled: spec.alpha_to_coverage,
        },
        multiview: None,
        cache: None,
    })
}

fn create_cat_pipelines(
    device: &wgpu::Device,
    layouts: &BindLayouts,
    color_format: wgpu::TextureFormat,
) -> (
    wgpu::RenderPipeline,
    wgpu::RenderPipeline,
    wgpu::RenderPipeline,
    wgpu::RenderPipeline,
) {
    let cat_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
        label: Some("cat_wgsl"),
        source: wgpu::ShaderSource::Wgsl(include_str!("shaders/cat.wgsl").into()),
    });
    let cat_pl = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
        label: Some("cat_pl"),
        bind_group_layouts: &[&layouts.frame, &layouts.bones, &layouts.cat_mat],
        push_constant_ranges: &[],
    });

    let cat_solid = build_cat_pipeline(
        device,
        &cat_pl,
        &cat_shader,
        color_format,
        &CatPipelineSpec {
            label: "cat_solid_pipe",
            frag_entry: "fs_cat_solid",
            blend: wgpu::BlendState::REPLACE,
            cull_mode: None,
            depth_write: true,
            alpha_to_coverage: false,
        },
    );
    let cat_furcards = build_cat_pipeline(
        device,
        &cat_pl,
        &cat_shader,
        color_format,
        &CatPipelineSpec {
            label: "cat_furcards_pipe",
            frag_entry: "fs_cat_furcards",
            blend: wgpu::BlendState::ALPHA_BLENDING,
            cull_mode: None,
            depth_write: false,
            alpha_to_coverage: false,
        },
    );
    let cornea_blend = wgpu::BlendState {
        color: wgpu::BlendComponent {
            src_factor: wgpu::BlendFactor::One,
            dst_factor: wgpu::BlendFactor::One,
            operation: wgpu::BlendOperation::Add,
        },
        alpha: wgpu::BlendComponent::OVER,
    };
    let cat_cornea = build_cat_pipeline(
        device,
        &cat_pl,
        &cat_shader,
        color_format,
        &CatPipelineSpec {
            label: "cat_cornea_pipe",
            frag_entry: "fs_cat_solid",
            blend: cornea_blend,
            cull_mode: Some(wgpu::Face::Back),
            depth_write: false,
            alpha_to_coverage: false,
        },
    );
    let cat_fur = build_cat_pipeline(
        device,
        &cat_pl,
        &cat_shader,
        color_format,
        &CatPipelineSpec {
            label: "cat_fur_pipe",
            frag_entry: "fs_cat_fur",
            blend: wgpu::BlendState::ALPHA_BLENDING,
            cull_mode: Some(wgpu::Face::Back),
            depth_write: false,
            alpha_to_coverage: false,
        },
    );
    (cat_solid, cat_furcards, cat_cornea, cat_fur)
}

fn request_best_adapter(
    instance: &wgpu::Instance,
    compatible_surface: Option<&wgpu::Surface<'_>>,
) -> Option<wgpu::Adapter> {
    let hw = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
        power_preference: wgpu::PowerPreference::HighPerformance,
        compatible_surface,
        force_fallback_adapter: false,
    }));
    if hw.is_some() {
        return hw;
    }
    pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
        power_preference: wgpu::PowerPreference::LowPower,
        compatible_surface,
        force_fallback_adapter: true,
    }))
}

fn upload_all_textures(
    device: &wgpu::Device,
    queue: &wgpu::Queue,
    tex_dir: &Path,
    normal_path: &Path,
    breed_filter: Option<usize>,
) -> Result<UploadedTextures, String> {
    let normal_img = load_rgba_image(normal_path)?;
    let aux_maps = load_optional_v4_aux_maps(tex_dir);
    let shared_views = CatSharedViews {
        normal: upload_rgba_texture(device, queue, "cat_clump_nrm", &normal_img, false)?,
        flow_len: upload_rgba_texture(device, queue, "cat_flow_len", &aux_maps.flow_len, false)?,
        root_ao: upload_rgba_texture(device, queue, "cat_root_ao", &aux_maps.root_ao, false)?,
        fur_card: upload_rgba_texture(
            device,
            queue,
            "fur_card_atlas",
            &aux_maps.fur_card_atlas,
            false,
        )?,
    };

    let mut coat_views = BTreeMap::new();
    let mut iris_names = Vec::new();
    if let Some(target_idx) = breed_filter {
        let clamped = target_idx.min(BREED_SPECS.len().saturating_sub(1));
        if let Some(spec) = BREED_SPECS.get(clamped) {
            let img = load_texture_in_dir(tex_dir, spec.coat_file)?;
            coat_views.insert(
                clamped,
                upload_rgba_texture(device, queue, spec.id, &img, true)?,
            );
            iris_names.push(spec.iris_left);
            if spec.iris_right != spec.iris_left {
                iris_names.push(spec.iris_right);
            }
        }
    } else {
        for (idx, spec) in BREED_SPECS.iter().enumerate() {
            match load_texture_in_dir(tex_dir, spec.coat_file) {
                Ok(img) => {
                    coat_views.insert(
                        idx,
                        upload_rgba_texture(device, queue, spec.id, &img, true)?,
                    );
                }
                Err(err) if idx == 0 => return Err(err),
                Err(_) => {}
            }
        }
        iris_names.extend_from_slice(&[
            "iris_blue.png",
            "iris_copper.png",
            "iris_gold.png",
            "iris_emerald.png",
        ]);
    }

    let mut iris_views = BTreeMap::new();
    for fname in iris_names {
        let img = load_iris_texture_in_dir(tex_dir, fname)?;
        iris_views.insert(
            fname.to_owned(),
            upload_rgba_texture(device, queue, fname, &img, true)?,
        );
    }

    let mut room_tex_map = BTreeMap::new();
    for (id, kind) in [
        (0_u8, RoomTextureKind::OakFloor),
        (1, RoomTextureKind::WovenRug),
        (2, RoomTextureKind::PlasterWall),
        (3, RoomTextureKind::FabricSage),
        (4, RoomTextureKind::SisalRope),
        (5, RoomTextureKind::WhiteCeramic),
        (6, RoomTextureKind::SkyGlow),
    ] {
        let img = generate_room_texture(kind);
        room_tex_map.insert(
            id,
            upload_rgba_texture(device, queue, "room_tex", &img, true)?,
        );
    }

    Ok(UploadedTextures {
        shared_views,
        coat_views,
        iris_views,
        room_tex_map,
    })
}

fn upload_room_parts_from(
    parts: Vec<RoomMeshPart>,
    device: &wgpu::Device,
    layouts: &BindLayouts,
    room_tex_map: &BTreeMap<u8, wgpu::TextureView>,
    linear_sampler: &wgpu::Sampler,
) -> Result<Vec<GpuRoomPart>, String> {
    let mut room_parts = Vec::new();
    for part in parts {
        let vertex_buf = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some(part.name),
            contents: bytemuck::cast_slice(&part.vertices),
            usage: wgpu::BufferUsages::VERTEX,
        });
        let index_buf = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some(part.name),
            contents: bytemuck::cast_slice(&part.indices),
            usage: wgpu::BufferUsages::INDEX,
        });
        let uniform_buf = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some(part.name),
            size: usize_to_u64(std::mem::size_of::<RoomModelUniform>()),
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        let shadow_uniform_buf = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some(part.name),
            size: usize_to_u64(std::mem::size_of::<ShadowUniform>()),
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        let shadow_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("room_shadow_bg"),
            layout: &layouts.shadow_obj,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: shadow_uniform_buf.as_entire_binding(),
            }],
        });
        let tex_key = room_tex_key(part.texture);
        let tv = room_tex_map
            .get(&tex_key)
            .ok_or_else(|| "missing procedural room texture".to_owned())?;
        let bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some(part.name),
            layout: &layouts.room_mat,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: uniform_buf.as_entire_binding(),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: wgpu::BindingResource::TextureView(tv),
                },
                wgpu::BindGroupEntry {
                    binding: 2,
                    resource: wgpu::BindingResource::Sampler(linear_sampler),
                },
            ],
        });
        room_parts.push(GpuRoomPart {
            name: part.name,
            vertex_buf,
            index_buf,
            index_count: usize_to_u32_sat(part.indices.len()),
            uniform_buf,
            bind_group,
            shadow_uniform_buf,
            shadow_bind_group,
            tint: part.tint,
            roughness: part.roughness,
            uv_scale: part.uv_scale,
            emissive: part.emissive,
            base_model: part.model,
            casts_shadow: part.casts_shadow,
        });
    }
    Ok(room_parts)
}

fn upload_cat_and_fur(
    device: &wgpu::Device,
    rig: &CatRigAsset,
    cat_mat_layout: &wgpu::BindGroupLayout,
    textures: &UploadedTextures,
    linear_sampler: &wgpu::Sampler,
    clamp_sampler: &wgpu::Sampler,
) -> Result<(Vec<GpuCatPart>, Vec<FurShellDraw>), String> {
    let default_coat = textures
        .coat_views
        .values()
        .next()
        .ok_or_else(|| "missing default breed coat texture".to_owned())?;
    let default_iris = textures
        .iris_views
        .get("iris_blue.png")
        .or_else(|| textures.iris_views.values().next())
        .ok_or_else(|| "missing default iris texture".to_owned())?;

    let mut cat_parts = Vec::new();
    for (sub_idx, sub) in rig.submeshes.iter().enumerate() {
        let vertex_buf = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some(&sub.name),
            contents: bytemuck::cast_slice(&sub.vertices),
            usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
        });
        let index_buf = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some(&sub.name),
            contents: bytemuck::cast_slice(&sub.indices),
            usage: wgpu::BufferUsages::INDEX,
        });
        let uniform_buf = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some(&sub.name),
            size: usize_to_u64(std::mem::size_of::<CatModelUniform>()),
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        let tex_v = match sub.kind {
            CatPartKind::IrisLeft | CatPartKind::IrisRight => default_iris,
            _ => default_coat,
        };
        let bind_group = make_cat_mat_bg(
            device,
            cat_mat_layout,
            &uniform_buf,
            tex_v,
            &textures.shared_views,
            linear_sampler,
            clamp_sampler,
        );
        cat_parts.push(GpuCatPart {
            submesh_index: sub_idx,
            kind: sub.kind,
            vertex_buf,
            index_buf,
            index_count: usize_to_u32_sat(sub.indices.len()),
            uniform_buf,
            bind_group,
        });
    }

    let mut fur_shells = Vec::with_capacity(FUR_SHELL_COUNT);
    let shell_denom = u16_count_to_f32(FUR_SHELL_COUNT);
    for i in 1..=FUR_SHELL_COUNT {
        let t = u16_count_to_f32(i) / shell_denom;
        let shell_h = t.powf(1.25);
        let uniform_buf = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("fur_shell_uniform"),
            size: usize_to_u64(std::mem::size_of::<CatModelUniform>()),
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        let bind_group = make_cat_mat_bg(
            device,
            cat_mat_layout,
            &uniform_buf,
            default_coat,
            &textures.shared_views,
            linear_sampler,
            clamp_sampler,
        );
        fur_shells.push(FurShellDraw {
            uniform_buf,
            bind_group,
            shell_h,
        });
    }

    Ok((cat_parts, fur_shells))
}
