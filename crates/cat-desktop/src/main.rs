#![forbid(unsafe_code)]

use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Instant;

use image::{RgbaImage, imageops};
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{ElementState, MouseButton, MouseScrollDelta, WindowEvent};
use winit::event_loop::{ActiveEventLoop, EventLoop};
use winit::keyboard::{KeyCode, PhysicalKey};
use winit::window::{Window, WindowId};

use cat_desktop::assets::{load_cat_glb, resolve_glb_path, resolve_normal_path};
use cat_desktop::game::{CameraPreset, GameWorld, TimeOfDay};
use cat_desktop::num::{f64_to_f32_clamped, u32_dim_to_f32};
use cat_desktop::renderer::CatRenderer3d;

struct CliArgs {
    render_proof: Option<PathBuf>,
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

    let mut world = GameWorld::new(0);
    world.select_breed(0);
    world.set_time_of_day(TimeOfDay::Morning);
    world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
    world.tick(0.25);
    let p1 = renderer.render_to_rgba(&world)?;

    world.apply_camera_preset(CameraPreset::FaceCloseUp);
    world.tick(0.10);
    let p2 = renderer.render_to_rgba(&world)?;

    world.select_breed(3);
    world.set_time_of_day(TimeOfDay::Morning);
    world.serve_food();
    for _ in 0..22 {
        world.tick(1.0 / 30.0);
    }
    world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
    world.cam_yaw = 0.85;
    world.cam_distance = 1.15;
    let p3 = renderer.render_to_rgba(&world)?;

    world.select_breed(4);
    world.set_time_of_day(TimeOfDay::GoldenSunset);
    world.walking_override = false;
    world.cat_pos = glam::Vec3::new(0.0, 0.011, 0.04);
    world.cat_yaw = 0.28;
    world.skeleton.transition_to("Idle_Breathe", 0.02);
    world.tick(0.15);
    world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
    let p4 = renderer.render_to_rgba(&world)?;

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
        "Saved 4-panel native Rust wgpu 3D proof ({}x{}) to {}",
        panel_w * 2,
        panel_h * 2,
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
    last_title: String,
    dragging: bool,
    press_pos: Option<(f64, f64)>,
    last_cursor: Option<(f64, f64)>,
    cursor_pos: (f64, f64),
}

impl DesktopApp {
    fn new(args: CliArgs) -> Self {
        let world = GameWorld::new(args.breed_index);
        let last_title = world.window_title();
        Self {
            args,
            window: None,
            renderer: None,
            world,
            last_frame: Instant::now(),
            last_title,
            dragging: false,
            press_pos: None,
            last_cursor: None,
            cursor_pos: (0.0, 0.0),
        }
    }

    fn try_pet_at_cursor(&mut self) {
        let (Some(win), Some(ren)) = (self.window.as_ref(), self.renderer.as_ref()) else {
            return;
        };
        let sz = win.inner_size();
        if sz.width == 0 || sz.height == 0 {
            return;
        }
        let wf = f64::from(u32_dim_to_f32(sz.width));
        let hf = f64::from(u32_dim_to_f32(sz.height));
        let ndc_x = ((self.cursor_pos.0 / wf) * 2.0 - 1.0).clamp(-1.0, 1.0);
        let ndc_y = (1.0 - (self.cursor_pos.1 / hf) * 2.0).clamp(-1.0, 1.0);
        let nx = f64_to_f32_clamped(ndc_x, 1.0);
        let ny = f64_to_f32_clamped(ndc_y, 1.0);
        if self.world.hit_test_cat(nx, ny, ren.aspect()) {
            self.world.pet_cat();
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
            } => {
                self.dragging = state == ElementState::Pressed;
                if state == ElementState::Pressed {
                    self.press_pos = Some(self.cursor_pos);
                    self.last_cursor = Some(self.cursor_pos);
                } else {
                    if let Some((px, py)) = self.press_pos.take() {
                        let travel = (self.cursor_pos.0 - px).hypot(self.cursor_pos.1 - py);
                        if travel < 6.0 {
                            self.try_pet_at_cursor();
                        }
                    }
                    self.last_cursor = None;
                }
            }
            WindowEvent::CursorMoved { position, .. } => {
                self.cursor_pos = (position.x, position.y);
                if self.dragging
                    && let Some((lx, ly)) = self.last_cursor
                {
                    let dx = f64_to_f32_clamped((position.x - lx) * 0.008, 1.5);
                    let dy = f64_to_f32_clamped((position.y - ly) * 0.006, 1.5);
                    self.world.orbit_camera(-dx, dy);
                    self.last_cursor = Some((position.x, position.y));
                }
            }
            WindowEvent::MouseWheel { delta, .. } => {
                let scroll = match delta {
                    MouseScrollDelta::LineDelta(_, y) => y * 0.12,
                    MouseScrollDelta::PixelDelta(p) => f64_to_f32_clamped(p.y * 0.002, 2.0),
                };
                self.world.zoom_camera(scroll);
            }
            WindowEvent::KeyboardInput { event: key_ev, .. } => {
                if key_ev.state == ElementState::Pressed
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
                    && let Err(err) = ren.render_to_window(&self.world)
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
            KeyCode::KeyW => self.world.refresh_water(),
            KeyCode::KeyP => self.world.pet_cat(),
            KeyCode::KeyS => self.world.toggle_sit_or_nap(),
            KeyCode::KeyT => self.world.cycle_time_of_day(),
            KeyCode::KeyL => self.world.toggle_lamp(),
            KeyCode::KeyC => self.world.cycle_camera_preset(),
            KeyCode::Escape => event_loop.exit(),
            _ => {}
        }
    }
}

fn main() -> std::process::ExitCode {
    let args = parse_args();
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
