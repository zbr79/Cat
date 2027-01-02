#![forbid(unsafe_code)]

pub mod assets;
pub mod game;
pub mod num;
pub mod pose;
pub mod renderer;
pub mod room_3d;

#[cfg(test)]
mod tests {
    use std::path::Path;

    use glam::Vec3;

    use crate::assets::{
        BREED_SPECS, CatPartKind, CatSubmesh, CatVertex, MorphTargetDelta, MorphWeights,
        classify_part, load_optional_v4_maps, load_rgba_image, resolve_glb_path,
        resolve_normal_path,
    };
    use crate::game::{
        CameraPreset, DesktopPetZone, GameWorld, TimeOfDay, room_norm_to_world, world_to_room_norm,
    };
    use crate::num::{dt_secs_to_ms, f64_to_f32_clamped, unit_f32_to_u8};
    use crate::pose::sample_ground_y;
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

        world.cam_target = world.cat_pos + Vec3::new(0.0, 0.22, -4.0);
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

    #[test]
    fn v4_part_classification_and_breed_iris_parity() {
        assert_eq!(classify_part("Cat_FurCards"), CatPartKind::FurCards);
        assert!(!CatPartKind::FurCards.casts_opaque_shadow());
        assert_eq!(classify_part("Cat_EyeRim_L"), CatPartKind::EyeRim);
        assert_eq!(classify_part("Cat_EyeRim_R"), CatPartKind::EyeRim);
        assert_eq!(
            classify_part("Cat_Eyelid_Up_L"),
            CatPartKind::EyelidUpperLeft
        );
        assert_eq!(
            classify_part("Cat_Eyelid_Up_R"),
            CatPartKind::EyelidUpperRight
        );
        assert_eq!(
            classify_part("Cat_Eyelid_Lo_L"),
            CatPartKind::EyelidLowerLeft
        );
        assert_eq!(
            classify_part("Cat_Eyelid_Lo_R"),
            CatPartKind::EyelidLowerRight
        );
        assert!(CatPartKind::EyelidUpperLeft.is_eyelid());
        assert!(CatPartKind::Body.casts_opaque_shadow());

        assert_eq!(BREED_SPECS.len(), 9);
        for (idx, spec) in BREED_SPECS.iter().enumerate() {
            assert_eq!(usize::from(spec.core_breed_idx), idx);
        }
        let persian = &BREED_SPECS[4];
        assert_eq!(persian.id, "persian_oddeye");
        assert_eq!(persian.iris_left, "iris_blue.png");
        assert_eq!(persian.iris_right, "iris_gold.png");

        let maps = load_optional_v4_maps(Path::new("/nonexistent_v4_maps_dir"), None);
        assert_eq!(
            maps.presence.flow_len,
            crate::assets::MapSource::DefaultFallback
        );
        assert!(maps.flow_len.width > 0 && !maps.flow_len.rgba.is_empty());
        assert!(maps.root_ao.width > 0 && !maps.root_ao.rgba.is_empty());
        assert!(maps.clump_nrm.width > 0 && !maps.clump_nrm.rgba.is_empty());
        assert!(maps.fur_card_atlas.width > 0 && !maps.fur_card_atlas.rgba.is_empty());
    }

    #[test]
    fn morph_target_blending_updates_positions_and_renormalizes_normals() {
        let base_v = CatVertex {
            position: [0.0, 0.0, 0.0],
            normal: [0.0, 1.0, 0.0],
            uv: [0.5, 0.5],
            uv1: [0.5, 0.5],
            fur_attr: [0.7, 0.0, 0.0],
            card_zone: [0.0, 0.0, 0.0],
            joints: [0, 0, 0, 0],
            weights: [1.0, 0.0, 0.0, 0.0],
        };
        let sub = CatSubmesh {
            name: "Cat_Body".to_owned(),
            kind: CatPartKind::Body,
            vertices: vec![base_v],
            indices: vec![0],
            morph_targets: vec![
                MorphTargetDelta {
                    name: "Morph_CobbyBSH".to_owned(),
                    position_deltas: vec![[0.10, 0.0, 0.0]],
                    normal_deltas: vec![[0.5, 0.0, 0.0]],
                },
                MorphTargetDelta {
                    name: "Morph_DollPersian".to_owned(),
                    position_deltas: vec![[0.0, 0.20, 0.0]],
                    normal_deltas: vec![[0.0, 0.0, 0.0]],
                },
            ],
        };
        let mut out = Vec::new();
        sub.apply_morph_weights(
            MorphWeights {
                cobby_bsh: 0.6,
                doll_persian: 0.4,
                regal_ragdoll: 0.0,
                sleek_tabby: 0.0,
            },
            &mut out,
        );
        let v = out.first().copied().unwrap_or(base_v);
        assert!((v.position[0] - 0.06).abs() < 1e-5);
        assert!((v.position[1] - 0.08).abs() < 1e-5);
        let n_len = Vec3::from_array(v.normal).length();
        assert!((n_len - 1.0).abs() < 1e-5);
    }

    #[test]
    fn room_coords_camera_clamping_floor_call_and_pet_zones_work() {
        let scene = build_living_room_scene();
        let food_x = scene
            .iter()
            .find(|p| p.name == "FoodBowl")
            .map_or(0.0, |p| p.model.w_axis.x);
        let water_x = scene
            .iter()
            .find(|p| p.name == "WaterBowl")
            .map_or(0.0, |p| p.model.w_axis.x);
        assert!(
            food_x < 0.0,
            "FoodBowl must sit on left side matching cat-core room.rs"
        );
        assert!(
            water_x > 0.0,
            "Separated WaterBowl must sit on right side matching cat-core room.rs"
        );
        let w = room_norm_to_world(0.34, 0.85);
        let (nx, ny) = world_to_room_norm(w);
        assert!((nx - 0.34).abs() < 1e-3 && (ny - 0.85).abs() < 1e-3);

        let mut world = GameWorld::new(1);
        world.cam_yaw = std::f32::consts::PI;
        world.cam_distance = 2.85;
        let eye = world.camera_position();
        assert!(
            eye.z >= -1.421 && eye.x >= -1.721 && eye.x <= 2.021 && eye.y >= 0.079,
            "orbit camera must stay clamped inside room walls (got {eye:?})"
        );

        world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
        world.call_cat_to(Vec3::new(1.05, 0.0, 0.10));
        for _ in 0..320 {
            world.tick(1.0 / 30.0);
        }
        assert!(
            (world.cat_pos.y - sample_ground_y(world.cat_pos.x, world.cat_pos.z)).abs() < 1e-5,
            "cat_pos.y must track sample_ground_y with zero off-rug floating"
        );
        assert!(
            world.cat_pos.y < 1e-4,
            "cat walking off rug must stand on oak floor y=0.0, got {}",
            world.cat_pos.y
        );

        world.select_breed(0);
        world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
        world.update_cursor_hover(0.35, -0.10, 16.0 / 9.0, 0.4);
        world.tick(1.0 / 30.0);
        assert!(world.visual.pupil_dilation > 0.05);
        let zone = world.pick_pet_zone(0.0, 0.0, 16.0 / 9.0);
        assert_ne!(zone, DesktopPetZone::None);
    }

    #[test]
    fn phase2_wires_all_9_canonical_breeds_10_pet_zones_and_v4_snapshot_signals() {
        use cat_core::types::{ActionClip, BreedArchetypeId, PetZone, PostureState};

        use crate::game::{DragPetInput, breed_from_index, clip_for_posture_and_action};

        let expected_breeds = [
            BreedArchetypeId::Ragdoll,
            BreedArchetypeId::BritishShorthair,
            BreedArchetypeId::BritishLonghair,
            BreedArchetypeId::OrangeMackerelTabby,
            BreedArchetypeId::DollPersian,
            BreedArchetypeId::GoldenChinchilla,
            BreedArchetypeId::Tuxedo,
            BreedArchetypeId::SilverChinchilla,
            BreedArchetypeId::SealHimalayan,
        ];
        let mut world = GameWorld::new(0);
        for (idx, expected) in expected_breeds.iter().enumerate() {
            assert_eq!(breed_from_index(idx), *expected);
            world.select_breed(idx);
            assert_eq!(world.sim.snapshot().breed.id, *expected);
        }

        let zone_pairs = [
            (DesktopPetZone::None, PetZone::None),
            (DesktopPetZone::Chin, PetZone::Chin),
            (DesktopPetZone::Cheek, PetZone::Cheek),
            (DesktopPetZone::Forehead, PetZone::Forehead),
            (DesktopPetZone::Back, PetZone::Back),
            (DesktopPetZone::TailBase, PetZone::TailBase),
            (DesktopPetZone::Belly, PetZone::Belly),
            (DesktopPetZone::Paws, PetZone::Paws),
            (DesktopPetZone::Ears, PetZone::Ears),
            (DesktopPetZone::NeckChest, PetZone::NeckChest),
            (DesktopPetZone::TailShaft, PetZone::TailShaft),
        ];
        for (desktop_z, core_z) in zone_pairs {
            assert_eq!(desktop_z.to_core_zone(), core_z);
        }

        world.select_breed(4);
        world.pet_zone_drag(DragPetInput {
            zone: DesktopPetZone::NeckChest,
            ndc_x: 0.0,
            ndc_y: 0.0,
            aspect: 16.0 / 9.0,
            speed: 0.45,
            dir_dot: 0.85,
        });
        world.tick(1.0 / 30.0);
        let snap_cat = &world.sim.snapshot().cat;
        assert!((world.visual.pupil_dilation - snap_cat.pupil_dilation).abs() < 1e-4);
        assert!((world.visual.breath_expand - snap_cat.breath_expand).abs() < 1e-4);
        assert!((world.visual.tail_hook - snap_cat.tail_hook).abs() < 1e-4);
        assert!((world.visual.tail_tip_flick - snap_cat.tail_tip_flick).abs() < 1e-4);
        assert!((world.visual.tail_tuck - snap_cat.tail_tuck).abs() < 1e-4);
        assert!((world.visual.target_x - snap_cat.target_x).abs() < 1e-4);
        assert!((world.visual.target_y - snap_cat.target_y).abs() < 1e-4);
        assert!((world.visual.look_target_x - snap_cat.look_target_x).abs() < 1e-4);
        assert!((world.visual.look_target_y - snap_cat.look_target_y).abs() < 1e-4);
        assert!((world.visual.telegraph_s - snap_cat.telegraph_s).abs() < 1e-4);
        assert!((world.visual.sulk_timer_s - snap_cat.sulk_timer_s).abs() < 1e-4);
        assert_eq!(
            world.visual.welcome_home_active,
            snap_cat.welcome_home_active
        );

        let overlay = world.pose_overlay();
        assert!((overlay.breath_expand - snap_cat.breath_expand).abs() < 1e-4);
        assert!((overlay.tail_tip_flick - snap_cat.tail_tip_flick).abs() < 1e-4);
        assert!((overlay.head_yaw - snap_cat.head_yaw).abs() < 1e-4);
        assert!((overlay.head_pitch + snap_cat.head_pitch).abs() < 1e-4);

        world.call_cat_to(Vec3::new(0.85, 0.0, 0.25));
        world.tick(1.0 / 30.0);
        assert!(world.visual.telegraph_s >= 0.0);

        assert_eq!(
            clip_for_posture_and_action(PostureState::Stand, ActionClip::GroomFace).0,
            "Groom_Face"
        );
        assert_eq!(
            clip_for_posture_and_action(PostureState::Stand, ActionClip::StretchWake).0,
            "Wake_Stretch"
        );
        assert_eq!(
            clip_for_posture_and_action(PostureState::Stand, ActionClip::CuriosityFreeze).0,
            "Idle_Stand"
        );
        assert_eq!(
            clip_for_posture_and_action(PostureState::Stand, ActionClip::OrientLook).0,
            "Idle_Stand"
        );
        assert_eq!(
            clip_for_posture_and_action(PostureState::Loaf, ActionClip::None).0,
            "Loaf_Rest"
        );
        assert_eq!(
            clip_for_posture_and_action(PostureState::CurledBall, ActionClip::None).0,
            "Sleep_Curl"
        );
    }

    #[test]
    fn four_k_texture_mip_counts_and_aux_maps_are_valid() {
        use crate::assets::load_optional_v4_aux_maps;
        use crate::renderer::mip_level_count_for;

        assert_eq!(mip_level_count_for(4096, 4096), 13);
        assert_eq!(mip_level_count_for(2048, 2048), 12);
        assert_eq!(mip_level_count_for(1024, 1024), 11);
        assert_eq!(mip_level_count_for(1, 1), 1);
        assert_eq!(mip_level_count_for(0, 0), 1);

        let aux = load_optional_v4_aux_maps(Path::new("/nonexistent_v5_aux_maps_dir"));
        assert!(aux.flow_len.width > 0 && !aux.flow_len.rgba.is_empty());
        assert!(aux.root_ao.width > 0 && !aux.root_ao.rgba.is_empty());
        assert!(aux.fur_card_atlas.width > 0 && !aux.fur_card_atlas.rgba.is_empty());
    }

    #[test]
    fn photo_studio_scene_toggle_and_aspect_fit_camera_prevent_clipping() {
        use crate::game::SceneMode;
        use crate::room_3d::build_photo_studio_scene;

        let studio = build_photo_studio_scene();
        assert!(!studio.is_empty(), "expected studio cyclorama floor mesh");
        for part in &studio {
            assert!(!part.vertices.is_empty());
            assert_eq!(part.indices.len() % 3, 0);
        }

        let mut world = GameWorld::new(0);
        assert_eq!(world.scene_mode, SceneMode::LivingRoom);
        assert!((world.cat_pos.y - 0.011).abs() < 1e-4);
        world.set_time_of_day(TimeOfDay::CozyNight);
        world.toggle_scene_mode();
        assert_eq!(world.scene_mode, SceneMode::PhotoStudio);
        assert!(
            world.cat_pos.y.abs() < 1e-5,
            "Photo Studio cat must sit flush on y=0"
        );
        assert!(world.pose_overlay().floor_y.abs() < 1e-5);
        let studio_lit = world.lighting();
        assert!(studio_lit.sunbeam_strength < 1e-4);
        assert!(
            studio_lit.lamp_intensity < 1e-4,
            "Photo Studio must disable phantom room lamp at night"
        );
        assert!(world.window_title().contains("Photo Studio"));
        world.toggle_scene_mode();
        assert_eq!(world.scene_mode, SceneMode::LivingRoom);
        assert!((world.cat_pos.y - 0.011).abs() < 1e-4);

        world.apply_camera_preset(CameraPreset::HeroThreeQuarter);
        world.zoom_camera(0.50);
        assert!(
            (world.fit_distance_for_aspect(16.0 / 9.0) - world.cam_distance).abs() < 1e-5,
            "widescreen interactive zoom-in must remain responsive with zero floor dead-zone"
        );

        world.apply_camera_preset(CameraPreset::SideProfile);
        let wide_dist = world.fit_distance_for_aspect(16.0 / 9.0);
        let portrait_dist = world.fit_distance_for_aspect(420.0 / 740.0);
        assert!(
            portrait_dist > wide_dist * 1.4,
            "narrow portrait viewport must pull camera back to avoid clipping (wide={wide_dist}, portrait={portrait_dist})"
        );
        let wide_eye = world.camera_position_for_aspect(16.0 / 9.0);
        let portrait_eye = world.camera_position_for_aspect(420.0 / 740.0);
        assert!(
            portrait_eye.distance(world.cam_target) > wide_eye.distance(world.cam_target),
            "portrait camera eye must be farther from target than widescreen eye"
        );
    }
}
