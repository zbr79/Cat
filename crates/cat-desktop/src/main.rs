#![forbid(unsafe_code)]

use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Instant;

use cat_core::types::FoodKind;
use image::{RgbaImage, imageops};
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{ElementState, MouseButton, MouseScrollDelta, WindowEvent};
use winit::event_loop::{ActiveEventLoop, EventLoop};
use winit::keyboard::{KeyCode, PhysicalKey};
use winit::window::{Window, WindowId};

use cat_desktop::assets::{BREED_SPECS, load_cat_glb, resolve_glb_path, resolve_normal_path};
use cat_desktop::game::{CameraPreset, DesktopPetZone, DragPetInput, GameWorld, TimeOfDay};
use cat_desktop::num::{f64_to_f32_clamped, u32_dim_to_f32};
use cat_desktop::renderer::CatRenderer3d;

struct CliArgs {
    render_proof: Option<PathBuf>,
    render_4k_hero: Option<PathBuf>,
    assets_dir: PathBuf,
    normal_path: Option<PathBuf>,
    breed_index: usize,
}

fn default_assets_dir() -> PathBuf {
    let cwd_assets = PathBuf::from("assets");
    if cwd_assets.is_dir() {
        return cwd_assets;
    }
    if let Ok(exe) = std::env::current_exe()
        && let Some(parent) = exe.parent()
    {
        let sibling = parent.join("assets");
        if sibling.is_dir() {
            return sibling;
        }
    }
    cwd_assets
}

fn parse_args() -> CliArgs {
    let mut render_proof = None;
    let mut render_4k_hero = None;
    let mut assets_dir = default_assets_dir();
    let mut normal_path = None;
    let mut breed_index = 0_usize;

    let mut iter = std::env::args().skip(1);
    while let Some(arg) = iter.next() {
        match arg.as_str() {
            "--render-proof" => {
                if let Some(p) = iter.next() {
                    render_proof = Some(PathBuf::from(p));
                }
            }
            "--render-4k-hero" => {
                if let Some(p) = iter.next() {
                    render_4k_hero = Some(PathBuf::from(p));
                }
            }
            "--assets" => {
                if let Some(p) = iter.next() {
                    assets_dir = PathBuf::from(p);
                }
            }
            "--normal" => {
                if let Some(p) = iter.next() {
                    normal_path = Some(PathBuf::from(p));
                }
            }
            "--breed" => {
                if let Some(v) = iter.next()
                    && let Ok(n) = v.parse::<usize>()
                {
                    breed_index = n;
                }
            }
            _ => {}
        }
    }

    CliArgs {
        render_proof,
        render_4k_hero,
        assets_dir,
        normal_path,
        breed_index,
    }
}

fn run_headless_proof(args: &CliArgs, out_path: &Path) -> Result<(), String> {
    let glb_path = resolve_glb_path(&args.assets_dir)?;
    let rig = load_cat_glb(&glb_path)?;
    let tex_dir = args.assets_dir.join("textures");
    let normal_path = resolve_normal_path(&args.assets_dir, args.normal_path.as_deref())?;

    let panel_w = 960_u32;
    let panel_h = 540_u32;
    let mut renderer = CatRenderer3d::new_headless(panel_w, panel_h, rig, &tex_dir, &normal_path)?;

    let primary = args.breed_index.min(BREED_SPECS.len() - 1);
    let walk_breed = (primary + 3) % BREED_SPECS.len();
    let sunset_breed = (primary + 4) % BREED_SPECS.len();

    let mut world = GameWorld::new(primary);
    world.select_breed(primary);
    world.set_time_of_day(TimeOfDay::Morning);
    world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
    world.tick(0.25);
    let p1 = renderer.render_to_rgba(&mut world)?;

    world.apply_camera_preset(CameraPreset::FaceCloseUp);
    world.tick(0.04);
    let p2 = renderer.render_to_rgba(&mut world)?;

    world.select_breed(walk_breed);
    world.set_time_of_day(TimeOfDay::Morning);
    world.serve_food();
    for _ in 0..22 {
        world.tick(1.0 / 30.0);
    }
    world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
    world.cam_yaw = 0.85;
    world.cam_distance = 1.15;
    let p3 = renderer.render_to_rgba(&mut world)?;

    world.select_breed(sunset_breed);
    world.set_time_of_day(TimeOfDay::GoldenSunset);
    world.cat_yaw = 0.25;
    world.tick(0.15);
    world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
    let p4 = renderer.render_to_rgba(&mut world)?;

    let mut sheet = RgbaImage::new(panel_w * 2, panel_h * 2);
    let panels = [
        (p1, 0_i64, 0_i64),
        (p2, i64::from(panel_w), 0_i64),
        (p3, 0_i64, i64::from(panel_h)),
        (p4, i64::from(panel_w), i64::from(panel_h)),
    ];
    for (img_data, ox, oy) in panels {
        let sub = RgbaImage::from_raw(img_data.width, img_data.height, img_data.rgba)
            .ok_or_else(|| "failed to assemble panel RGBA image".to_owned())?;
        imageops::overlay(&mut sheet, &sub, ox, oy);
    }

    sheet
        .save(out_path)
        .map_err(|err| format!("failed to save 3D proof PNG {}: {err}", out_path.display()))?;
    println!(
        "Saved 4-panel native Rust wgpu 3D proof ({}x{}, primary breed {}) to {}",
        panel_w * 2,
        panel_h * 2,
        primary,
        out_path.display()
    );
    Ok(())
}

struct HeroShotSpec {
    time_of_day: TimeOfDay,
    cat_yaw: f32,
    cam_yaw: f32,
    cam_pitch: f32,
    cam_distance: f32,
    target_fwd_offset: f32,
    target_y_offset: f32,
    target_z_offset: f32,
    head_yaw: f32,
    eye_yaw: f32,
    tail_elevation: f32,
    tail_curl: f32,
    tail_sway: f32,
    tail_puff: f32,
}

fn render_hero_shot(
    renderer: &mut CatRenderer3d,
    world: &mut GameWorld,
    shot: &HeroShotSpec,
) -> Result<cat_desktop::assets::LoadedImageRgba, String> {
    world.set_time_of_day(shot.time_of_day);
    world.cat_yaw = shot.cat_yaw;
    world.visual.head_yaw = shot.head_yaw;
    world.visual.head_pitch = 0.0;
    world.visual.head_roll = 0.0;
    world.visual.eye_yaw = shot.eye_yaw;
    world.visual.eye_pitch = 0.0;
    world.visual.eyelid_open = 0.99;
    world.visual.eyelid_up_l = -0.01;
    world.visual.eyelid_up_r = -0.01;
    world.visual.eyelid_lo_l = 0.02;
    world.visual.eyelid_lo_r = 0.02;
    world.visual.pupil_dilation = 0.38;
    world.visual.ear_flatten = 0.0;
    world.visual.ear_left_yaw = 0.0;
    world.visual.ear_right_yaw = 0.0;
    world.visual.ear_left_pitch = 0.0;
    world.visual.ear_right_pitch = 0.0;
    world.visual.tail_elevation = shot.tail_elevation;
    world.visual.tail_hook = shot.tail_curl;
    world.visual.tail_curl = shot.tail_curl;
    world.visual.tail_sway = shot.tail_sway;
    world.visual.tail_tip_flick = 0.0;
    world.visual.tail_tuck = 0.0;
    world.visual.tail_puff = shot.tail_puff;
    world.visual.nose_wetness = 0.80;
    world.visual.coat_gloss = 0.62;
    world.visual.fur_inertia_world = glam::Vec3::ZERO;
    world.visual.spine_curve_yaw = 0.0;
    world.visual.spine_bank_roll = 0.0;
    world.visual.spine_arch_pitch = 0.0;

    let fwd = glam::Vec3::new(shot.cat_yaw.sin(), 0.0, shot.cat_yaw.cos());
    world.cam_yaw = shot.cam_yaw;
    world.cam_pitch = shot.cam_pitch;
    world.cam_distance = shot.cam_distance;
    world.cam_target = world.cat_pos
        + fwd * shot.target_fwd_offset
        + glam::Vec3::new(0.0, shot.target_y_offset, shot.target_z_offset);
    renderer.render_to_rgba(world)
}

fn save_2x2_sheet(
    panels: [cat_desktop::assets::LoadedImageRgba; 4],
    panel_w: u32,
    panel_h: u32,
    out_path: &Path,
) -> Result<(), String> {
    let [p1, p2, p3, p4] = panels;
    let mut sheet = RgbaImage::new(panel_w * 2, panel_h * 2);
    let placements = [
        (p1, 0_i64, 0_i64),
        (p2, i64::from(panel_w), 0_i64),
        (p3, 0_i64, i64::from(panel_h)),
        (p4, i64::from(panel_w), i64::from(panel_h)),
    ];
    for (img_data, ox, oy) in placements {
        let sub = RgbaImage::from_raw(img_data.width, img_data.height, img_data.rgba)
            .ok_or_else(|| "failed to assemble 4K hero panel RGBA image".to_owned())?;
        imageops::overlay(&mut sheet, &sub, ox, oy);
    }
    if let Some(parent) = out_path.parent()
        && !parent.as_os_str().is_empty()
    {
        std::fs::create_dir_all(parent).map_err(|err| {
            format!(
                "failed to create output directory {}: {err}",
                parent.display()
            )
        })?;
    }
    sheet
        .save(out_path)
        .map_err(|err| format!("failed to save 4K hero PNG {}: {err}", out_path.display()))
}

fn run_headless_4k_hero(args: &CliArgs, out_path: &Path) -> Result<(), String> {
    let glb_path = resolve_glb_path(&args.assets_dir)?;
    let rig = load_cat_glb(&glb_path)?;
    let tex_dir = args.assets_dir.join("textures");
    let normal_path = resolve_normal_path(&args.assets_dir, args.normal_path.as_deref())?;

    let panel_w = 1280_u32;
    let panel_h = 720_u32;
    let primary = args.breed_index.min(BREED_SPECS.len() - 1);
    let mut renderer = CatRenderer3d::new_headless_for_breed(
        panel_w,
        panel_h,
        rig,
        &tex_dir,
        &normal_path,
        primary,
    )?;

    let mut world = GameWorld::new(primary);
    world.select_breed(primary);
    world.set_time_of_day(TimeOfDay::Morning);
    world.tick(0.05);

    let [s1, s2, s3, s4] = [
        HeroShotSpec {
            time_of_day: TimeOfDay::Morning,
            cat_yaw: 0.72,
            cam_yaw: 0.72,
            cam_pitch: 0.015,
            cam_distance: 0.42,
            target_fwd_offset: 0.21,
            target_y_offset: 0.322,
            target_z_offset: 0.0,
            head_yaw: 0.0,
            eye_yaw: 0.0,
            tail_elevation: 0.52,
            tail_curl: 0.26,
            tail_sway: 0.0,
            tail_puff: 0.32,
        },
        HeroShotSpec {
            time_of_day: TimeOfDay::Morning,
            cat_yaw: 0.36,
            cam_yaw: 0.92,
            cam_pitch: 0.15,
            cam_distance: 0.94,
            target_fwd_offset: -0.01,
            target_y_offset: 0.238,
            target_z_offset: 0.0,
            head_yaw: 0.16,
            eye_yaw: 0.14,
            tail_elevation: 0.62,
            tail_curl: 0.32,
            tail_sway: 0.06,
            tail_puff: 0.36,
        },
        HeroShotSpec {
            time_of_day: TimeOfDay::Morning,
            cat_yaw: 0.60 + std::f32::consts::FRAC_PI_2,
            cam_yaw: 0.60,
            cam_pitch: 0.05,
            cam_distance: 1.06,
            target_fwd_offset: -0.03,
            target_y_offset: 0.228,
            target_z_offset: 0.0,
            head_yaw: 0.0,
            eye_yaw: 0.0,
            tail_elevation: 0.48,
            tail_curl: 0.24,
            tail_sway: 0.0,
            tail_puff: 0.38,
        },
        HeroShotSpec {
            time_of_day: TimeOfDay::GoldenSunset,
            cat_yaw: 0.65 - 2.35,
            cam_yaw: 0.65,
            cam_pitch: 0.18,
            cam_distance: 1.00,
            target_fwd_offset: -0.03,
            target_y_offset: 0.220,
            target_z_offset: 0.0,
            head_yaw: 0.34,
            eye_yaw: 0.20,
            tail_elevation: 0.62,
            tail_curl: 0.26,
            tail_sway: -0.14,
            tail_puff: 0.45,
        },
    ];
    let p1 = render_hero_shot(&mut renderer, &mut world, &s1)?;
    let p2 = render_hero_shot(&mut renderer, &mut world, &s2)?;
    let p3 = render_hero_shot(&mut renderer, &mut world, &s3)?;
    let p4 = render_hero_shot(&mut renderer, &mut world, &s4)?;

    save_2x2_sheet([p1, p2, p3, p4], panel_w, panel_h, out_path)?;
    println!(
        "Saved 4-panel native Rust wgpu 4K hero showcase ({}x{}, breed {}) to {}",
        panel_w * 2,
        panel_h * 2,
        primary,
        out_path.display()
    );
    Ok(())
}

struct DesktopApp {
    args: CliArgs,
    window: Option<Arc<Window>>,
    renderer: Option<CatRenderer3d>,
    world: GameWorld,
    last_frame: Instant,
    last_cursor_time: Instant,
    last_title: String,
    orbit_dragging: bool,
    pet_dragging: bool,
    press_pos: Option<(f64, f64)>,
    last_cursor: Option<(f64, f64)>,
    cursor_pos: (f64, f64),
}

impl DesktopApp {
    fn new(args: CliArgs) -> Self {
        let world = GameWorld::new(args.breed_index);
        let last_title = world.window_title();
        let now = Instant::now();
        Self {
            args,
            window: None,
            renderer: None,
            world,
            last_frame: now,
            last_cursor_time: now,
            last_title,
            orbit_dragging: false,
            pet_dragging: false,
            press_pos: None,
            last_cursor: None,
            cursor_pos: (0.0, 0.0),
        }
    }

    fn cursor_ndc_and_aspect(&self) -> Option<(f32, f32, f32)> {
        let (win, ren) = (self.window.as_ref()?, self.renderer.as_ref()?);
        let sz = win.inner_size();
        if sz.width == 0 || sz.height == 0 {
            return None;
        }
        let wf = f64::from(u32_dim_to_f32(sz.width));
        let hf = f64::from(u32_dim_to_f32(sz.height));
        let ndc_x = ((self.cursor_pos.0 / wf) * 2.0 - 1.0).clamp(-1.0, 1.0);
        let ndc_y = (1.0 - (self.cursor_pos.1 / hf) * 2.0).clamp(-1.0, 1.0);
        Some((
            f64_to_f32_clamped(ndc_x, 1.0),
            f64_to_f32_clamped(ndc_y, 1.0),
            ren.aspect(),
        ))
    }

    fn compute_pet_dir_dot(&self, prev_px: (f64, f64), cur_px: (f64, f64), aspect: f32) -> f32 {
        let dx = f64_to_f32_clamped(cur_px.0 - prev_px.0, 200.0);
        let dy = f64_to_f32_clamped(prev_px.1 - cur_px.1, 200.0);
        let drag_len = dx.hypot(dy);
        if drag_len < 1.5 {
            return 1.0;
        }
        let drag_dir = glam::Vec2::new(dx / drag_len, dy / drag_len);
        let vp = self.world.view_proj(aspect);
        let head_w = self
            .world
            .cat_model_matrix()
            .transform_point3(glam::Vec3::new(0.0, 0.28, 0.16));
        let tail_w = self
            .world
            .cat_model_matrix()
            .transform_point3(glam::Vec3::new(0.0, 0.22, -0.18));
        let head_ndc = vp.project_point3(head_w);
        let tail_ndc = vp.project_point3(tail_w);
        let grain = glam::Vec2::new(tail_ndc.x - head_ndc.x, tail_ndc.y - head_ndc.y);
        if grain.length_squared() < 1e-5 {
            return 1.0;
        }
        drag_dir.dot(grain.normalize()).clamp(-1.0, 1.0)
    }

    fn handle_left_mouse_button(&mut self, state: ElementState) {
        if state == ElementState::Pressed {
            self.press_pos = Some(self.cursor_pos);
            self.last_cursor = Some(self.cursor_pos);
            if let Some((nx, ny, aspect)) = self.cursor_ndc_and_aspect() {
                let zone = self.world.pick_pet_zone(nx, ny, aspect);
                if zone != DesktopPetZone::None {
                    self.pet_dragging = true;
                    self.orbit_dragging = false;
                    self.world.pet_zone_drag(DragPetInput {
                        zone,
                        ndc_x: nx,
                        ndc_y: ny,
                        aspect,
                        speed: 0.25,
                        dir_dot: 1.0,
                    });
                    return;
                }
            }
            self.orbit_dragging = true;
            self.pet_dragging = false;
        } else {
            if self.pet_dragging {
                self.pet_dragging = false;
                self.world.stop_petting_pointer();
            } else if let Some((px, py)) = self.press_pos.take() {
                let travel = (self.cursor_pos.0 - px).hypot(self.cursor_pos.1 - py);
                if travel < 6.0
                    && let Some((nx, ny, aspect)) = self.cursor_ndc_and_aspect()
                {
                    let zone = self.world.pick_pet_zone(nx, ny, aspect);
                    if zone != DesktopPetZone::None {
                        self.world.pet_zone_click(zone);
                    } else if let Some(floor_pt) = self.world.raycast_floor(nx, ny, aspect) {
                        self.world.call_cat_to(floor_pt);
                    }
                }
            }
            self.orbit_dragging = false;
            self.press_pos = None;
            self.last_cursor = None;
        }
    }

    fn handle_cursor_moved(&mut self, pos_x: f64, pos_y: f64) {
        let now = Instant::now();
        let dt_cursor = now
            .duration_since(self.last_cursor_time)
            .as_secs_f32()
            .clamp(0.004, 0.25);
        self.last_cursor_time = now;

        let prev = self.last_cursor.unwrap_or(self.cursor_pos);
        let travel_px = (pos_x - prev.0).hypot(pos_y - prev.1);
        let speed = f64_to_f32_clamped(travel_px / 400.0, 5.0) / dt_cursor;
        self.cursor_pos = (pos_x, pos_y);

        if self.pet_dragging {
            if let Some((nx, ny, aspect)) = self.cursor_ndc_and_aspect() {
                let dir_dot = self.compute_pet_dir_dot(prev, (pos_x, pos_y), aspect);
                self.world.pet_zone_drag(DragPetInput {
                    zone: DesktopPetZone::None,
                    ndc_x: nx,
                    ndc_y: ny,
                    aspect,
                    speed: speed.max(0.15),
                    dir_dot,
                });
            }
            self.last_cursor = Some((pos_x, pos_y));
        } else if self.orbit_dragging
            && let Some((lx, ly)) = self.last_cursor
        {
            let dx = f64_to_f32_clamped((pos_x - lx) * 0.008, 1.5);
            let dy = f64_to_f32_clamped((pos_y - ly) * 0.006, 1.5);
            self.world.orbit_camera(-dx, dy);
            self.last_cursor = Some((pos_x, pos_y));
        } else {
            if let Some((nx, ny, aspect)) = self.cursor_ndc_and_aspect() {
                self.world.update_cursor_hover(nx, ny, aspect, speed);
            }
            self.last_cursor = Some((pos_x, pos_y));
        }
    }
}

impl ApplicationHandler for DesktopApp {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let attrs = Window::default_attributes()
            .with_title(self.last_title.clone())
            .with_inner_size(LogicalSize::new(1280.0_f64, 720.0_f64));
        let Ok(win) = event_loop.create_window(attrs) else {
            event_loop.exit();
            return;
        };
        let win_arc = Arc::new(win);
        let glb_path = match resolve_glb_path(&self.args.assets_dir) {
            Ok(p) => p,
            Err(err) => {
                eprintln!("{err}");
                event_loop.exit();
                return;
            }
        };
        let rig = match load_cat_glb(&glb_path) {
            Ok(r) => r,
            Err(err) => {
                eprintln!("Failed to load 3D cat GLB at {}: {err}", glb_path.display());
                event_loop.exit();
                return;
            }
        };
        let tex_dir = self.args.assets_dir.join("textures");
        let normal_path =
            match resolve_normal_path(&self.args.assets_dir, self.args.normal_path.as_deref()) {
                Ok(p) => p,
                Err(err) => {
                    eprintln!("{err}");
                    event_loop.exit();
                    return;
                }
            };
        match CatRenderer3d::new_windowed(Arc::clone(&win_arc), rig, &tex_dir, &normal_path) {
            Ok(ren) => {
                win_arc.request_redraw();
                self.renderer = Some(ren);
                self.window = Some(win_arc);
                self.last_frame = Instant::now();
            }
            Err(err) => {
                eprintln!("3D renderer init failed: {err}");
                event_loop.exit();
            }
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => event_loop.exit(),
            WindowEvent::Focused(false) => {
                self.orbit_dragging = false;
                self.pet_dragging = false;
                self.press_pos = None;
                self.last_cursor = None;
                self.world.stop_petting_pointer();
                self.world.clear_cursor_hover();
            }
            WindowEvent::CursorLeft { .. } => {
                self.world.clear_cursor_hover();
            }
            WindowEvent::Resized(new_size) => {
                if let Some(ren) = self.renderer.as_mut() {
                    ren.resize(new_size.width, new_size.height);
                }
                if new_size.width > 0
                    && new_size.height > 0
                    && let Some(win) = self.window.as_ref()
                {
                    win.request_redraw();
                }
            }
            WindowEvent::MouseInput {
                state,
                button: MouseButton::Left,
                ..
            } => self.handle_left_mouse_button(state),
            WindowEvent::CursorMoved { position, .. } => {
                self.handle_cursor_moved(position.x, position.y);
            }
            WindowEvent::MouseWheel { delta, .. } => {
                let scroll = match delta {
                    MouseScrollDelta::LineDelta(_, y) => y * 0.12,
                    MouseScrollDelta::PixelDelta(p) => f64_to_f32_clamped(p.y * 0.002, 2.0),
                };
                self.world.zoom_camera(scroll);
            }
            WindowEvent::KeyboardInput { event: key_ev, .. } => {
                if !key_ev.repeat
                    && key_ev.state == ElementState::Pressed
                    && let PhysicalKey::Code(code) = key_ev.physical_key
                {
                    self.handle_key_press(event_loop, code);
                }
            }
            WindowEvent::RedrawRequested => {
                let minimized = self
                    .renderer
                    .as_ref()
                    .is_some_and(CatRenderer3d::is_minimized);
                if minimized {
                    return;
                }
                let now = Instant::now();
                let dt = now.duration_since(self.last_frame).as_secs_f32();
                self.last_frame = now;
                self.world.tick(dt);
                if let Some(ren) = self.renderer.as_mut()
                    && let Err(err) = ren.render_to_window(&mut self.world)
                {
                    eprintln!("Render error: {err}");
                }
                if let Some(win) = self.window.as_ref() {
                    let next_title = self.world.window_title();
                    if next_title != self.last_title {
                        win.set_title(&next_title);
                        self.last_title = next_title;
                    }
                    win.request_redraw();
                }
            }
            _ => {}
        }
    }
}

impl DesktopApp {
    fn handle_key_press(&mut self, event_loop: &ActiveEventLoop, code: KeyCode) {
        match code {
            KeyCode::Digit1 => self.world.select_breed(0),
            KeyCode::Digit2 => self.world.select_breed(1),
            KeyCode::Digit3 => self.world.select_breed(2),
            KeyCode::Digit4 => self.world.select_breed(3),
            KeyCode::Digit5 => self.world.select_breed(4),
            KeyCode::Digit6 => self.world.select_breed(5),
            KeyCode::Digit7 => self.world.select_breed(6),
            KeyCode::Digit8 => self.world.select_breed(7),
            KeyCode::Digit9 => self.world.select_breed(8),
            KeyCode::KeyF => self.world.serve_food(),
            KeyCode::KeyK => self.world.serve_food_kind(FoodKind::DryKibble),
            KeyCode::KeyE => self.world.serve_food_kind(FoodKind::Treat),
            KeyCode::KeyW => self.world.refresh_water(),
            KeyCode::KeyP => self.world.pet_cat(),
            KeyCode::KeyB => self.world.brush_coat(),
            KeyCode::KeyG => self.world.send_slow_blink(),
            KeyCode::KeyY => self.world.toggle_toy(),
            KeyCode::KeyV => self.world.toggle_bowl_style(),
            KeyCode::KeyJ => self.world.toggle_water_placement(),
            KeyCode::KeyN => self.world.tidy_tray(),
            KeyCode::KeyS => self.world.toggle_sit_or_nap(),
            KeyCode::KeyT => self.world.cycle_time_of_day(),
            KeyCode::KeyL => self.world.toggle_lamp(),
            KeyCode::KeyC => self.world.cycle_camera_preset(),
            KeyCode::KeyO | KeyCode::F2 => self.world.toggle_scene_mode(),
            KeyCode::Escape => event_loop.exit(),
            _ => {}
        }
    }
}

fn main() -> std::process::ExitCode {
    let args = parse_args();
    if let Some(hero_path) = args.render_4k_hero.clone() {
        if let Err(err) = run_headless_4k_hero(&args, &hero_path) {
            eprintln!("Headless 4K hero render failed: {err}");
            return std::process::ExitCode::FAILURE;
        }
        return std::process::ExitCode::SUCCESS;
    }
    if let Some(proof_path) = args.render_proof.clone() {
        if let Err(err) = run_headless_proof(&args, &proof_path) {
            eprintln!("Headless 3D proof failed: {err}");
            return std::process::ExitCode::FAILURE;
        }
        return std::process::ExitCode::SUCCESS;
    }

    let Ok(event_loop) = EventLoop::new() else {
        eprintln!("Failed to start desktop event loop");
        return std::process::ExitCode::FAILURE;
    };
    let mut app = DesktopApp::new(args);
    if let Err(err) = event_loop.run_app(&mut app) {
        eprintln!("Desktop app exited with error: {err}");
        return std::process::ExitCode::FAILURE;
    }
    std::process::ExitCode::SUCCESS
}
