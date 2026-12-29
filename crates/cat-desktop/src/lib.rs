#![forbid(unsafe_code)]

pub mod assets;
pub mod game;
pub mod num;
pub mod renderer;
pub mod room_3d;
pub mod skeleton;

#[cfg(test)]
mod tests {
    use std::path::Path;

    use crate::assets::{BREED_SPECS, load_rgba_image, resolve_glb_path, resolve_normal_path};
    use crate::game::{CameraPreset, GameWorld, TimeOfDay};
    use crate::num::{dt_secs_to_ms, f64_to_f32_clamped, unit_f32_to_u8};
    use crate::room_3d::{RoomTextureKind, build_living_room_scene, generate_room_texture};

    #[test]
    fn numeric_helpers_clamp_and_handle_non_finite_values() {
        assert_eq!(unit_f32_to_u8(-0.4), 0);
        assert_eq!(unit_f32_to_u8(0.0), 0);
        assert_eq!(unit_f32_to_u8(0.5), 128);
        assert_eq!(unit_f32_to_u8(1.0), 255);
        assert_eq!(unit_f32_to_u8(2.5), 255);

        assert_eq!(f64_to_f32_clamped(f64::NAN, 10.0), 0.0);
        assert_eq!(f64_to_f32_clamped(f64::INFINITY, 10.0), 0.0);
        assert!((f64_to_f32_clamped(-0.75, 1.0) + 0.75).abs() < 1e-6);
        assert!((f64_to_f32_clamped(99.0, 2.5) - 2.5).abs() < 1e-6);
        assert_eq!(dt_secs_to_ms(0.016), 16);
        assert_eq!(dt_secs_to_ms(f32::NAN), 0);
    }

    #[test]
    fn living_room_3d_geometry_and_textures_are_valid() {
        let parts = build_living_room_scene();
        assert!(
            parts.len() >= 10,
            "expected full 3D living room furniture parts"
        );
        for part in &parts {
            assert!(!part.vertices.is_empty(), "empty vertices on {}", part.name);
            assert!(!part.indices.is_empty(), "empty indices on {}", part.name);
            assert_eq!(
                part.indices.len() % 3,
                0,
                "non-triangle indices on {}",
                part.name
            );
        }
        let oak = generate_room_texture(RoomTextureKind::OakFloor);
        assert_eq!(oak.width, 256);
        assert_eq!(oak.height, 256);
        assert_eq!(oak.rgba.len(), 256 * 256 * 4);
    }

    #[test]
    fn game_world_feeding_petting_and_breed_switching_update_state() {
        let mut world = GameWorld::new(0);
        assert_eq!(world.current_breed().id, BREED_SPECS[0].id);

        world.serve_food();
        assert!((world.food_fill - 1.0).abs() < 1e-4);
        assert_eq!(world.skeleton.active_clip(), "Walk");
        let start_pos = world.cat_pos;
        for _ in 0..30 {
            world.tick(1.0 / 60.0);
        }
        assert!(
            world.cat_pos.distance(start_pos) > 0.05,
            "cat should walk toward food bowl in 3D"
        );

        world.pet_cat();
        assert!(world.is_petting_active());
        assert_eq!(world.skeleton.active_clip(), "Happy_Purr");

        world.serve_food();
        assert!(
            !world.is_petting_active(),
            "interrupting petting must clear cat-core pointer state"
        );

        world.select_breed(4);
        assert_eq!(world.current_breed().id, "persian_oddeye");

        world.set_time_of_day(TimeOfDay::GoldenSunset);
        assert_eq!(world.time_of_day, TimeOfDay::GoldenSunset);

        world.apply_camera_preset(CameraPreset::FaceCloseUp);
        assert!(world.cam_distance < 0.5);
    }

    #[test]
    fn hit_test_cat_hits_in_front_and_rejects_behind_camera() {
        let mut world = GameWorld::new(0);
        world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
        assert!(world.hit_test_cat(0.0, 0.0, 16.0 / 9.0));

        world.cam_target = world.cat_pos + glam::Vec3::new(0.0, 0.22, -4.0);
        assert!(!world.hit_test_cat(0.0, 0.0, 16.0 / 9.0));
    }

    #[test]
    fn missing_assets_return_explicit_errors_without_silent_fallback() {
        let nonexistent = Path::new("/nonexistent_cat_assets_dir_test");
        assert!(resolve_glb_path(nonexistent).is_err());
        assert!(resolve_normal_path(nonexistent, None).is_err());
        assert!(load_rgba_image(&nonexistent.join("01_ragdoll.png")).is_err());
    }

    #[test]
    fn serving_food_arrives_at_bowl_and_enters_eat_drink() {
        let mut world = GameWorld::new(0);
        world.serve_food();
        for _ in 0..240 {
            world.tick(1.0 / 30.0);
        }
        assert_eq!(world.skeleton.active_clip(), "Eat_Drink");
    }
}
