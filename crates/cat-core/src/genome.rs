use crate::types::{
    BreedArchetypeId, BreedBehaviorProfile, CatVisualGenome, CoatPattern, QuirkTag, Rng64,
};

const JITTER_RADIUS: f32 = 0.06;
const TRAIT_MIN: f32 = 0.12;
const TRAIT_MAX: f32 = 0.94;

const ORANGE_MACKEREL_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::OrangeMackerelTabby,
    name: "Orange Mackerel Tabby",
    short_tagline: "Sunny, bold food-lover with one playful shared brain cell",
    quirks: [
        QuirkTag::FoodClock,
        QuirkTag::SunbeamChaser,
        QuirkTag::ChattyGreeter,
    ],
    neuroticism: 0.18,
    extraversion: 0.72,
    dominance: 0.55,
    impulsiveness: 0.78,
    agreeableness: 0.82,
    vocal_chattiness: 0.62,
    thermal_sunbeam: 0.74,
    water_curiosity: 0.50,
    perch_elevation: 0.48,
};

const CLASSIC_BROWN_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::ClassicBrownTabby,
    name: "Classic Brown Tabby",
    short_tagline: "Resourceful, observant wild-type hunter with steady warmth",
    quirks: [
        QuirkTag::BirdChatterer,
        QuirkTag::BoxObsessive,
        QuirkTag::SunbeamChaser,
    ],
    neuroticism: 0.35,
    extraversion: 0.60,
    dominance: 0.48,
    impulsiveness: 0.50,
    agreeableness: 0.65,
    vocal_chattiness: 0.50,
    thermal_sunbeam: 0.66,
    water_curiosity: 0.50,
    perch_elevation: 0.62,
};

const TUXEDO_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::Tuxedo,
    name: "Tuxedo",
    short_tagline: "Clever, inquisitive box-auditor in a crisp formal coat",
    quirks: [
        QuirkTag::BoxObsessive,
        QuirkTag::ChattyGreeter,
        QuirkTag::BirdChatterer,
    ],
    neuroticism: 0.25,
    extraversion: 0.74,
    dominance: 0.58,
    impulsiveness: 0.64,
    agreeableness: 0.70,
    vocal_chattiness: 0.68,
    thermal_sunbeam: 0.60,
    water_curiosity: 0.58,
    perch_elevation: 0.64,
};

const CALICO_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::Calico,
    name: "Calico",
    short_tagline: "Spirited tricolor soul with crisp boundaries and deep loyalty",
    quirks: [
        QuirkTag::GentleBoundary,
        QuirkTag::PerchKing,
        QuirkTag::ChattyGreeter,
    ],
    neuroticism: 0.42,
    extraversion: 0.58,
    dominance: 0.76,
    impulsiveness: 0.56,
    agreeableness: 0.46,
    vocal_chattiness: 0.60,
    thermal_sunbeam: 0.68,
    water_curiosity: 0.52,
    perch_elevation: 0.72,
};

const SOLID_BLACK_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::SolidBlack,
    name: "Solid Black",
    short_tagline: "Velvet-quiet shadow companion with luminous amber eyes",
    quirks: [
        QuirkTag::VelcroShadow,
        QuirkTag::SunbeamChaser,
        QuirkTag::QuietCompanion,
    ],
    neuroticism: 0.30,
    extraversion: 0.55,
    dominance: 0.42,
    impulsiveness: 0.44,
    agreeableness: 0.78,
    vocal_chattiness: 0.44,
    thermal_sunbeam: 0.78,
    water_curiosity: 0.48,
    perch_elevation: 0.56,
};

const RUSSIAN_BLUE_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::RussianBlue,
    name: "Russian Blue",
    short_tagline: "Routine-loving silver introvert whose earned trust runs deep",
    quirks: [
        QuirkTag::PerchKing,
        QuirkTag::FountainSnob,
        QuirkTag::QuietCompanion,
    ],
    neuroticism: 0.74,
    extraversion: 0.54,
    dominance: 0.46,
    impulsiveness: 0.22,
    agreeableness: 0.58,
    vocal_chattiness: 0.36,
    thermal_sunbeam: 0.66,
    water_curiosity: 0.72,
    perch_elevation: 0.80,
};

const SIAMESE_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::Siamese,
    name: "Siamese",
    short_tagline: "Chatty, sapphire-eyed conversationalist devoted to your side",
    quirks: [
        QuirkTag::ChattyGreeter,
        QuirkTag::VelcroShadow,
        QuirkTag::BirdChatterer,
    ],
    neuroticism: 0.32,
    extraversion: 0.86,
    dominance: 0.70,
    impulsiveness: 0.62,
    agreeableness: 0.84,
    vocal_chattiness: 0.92,
    thermal_sunbeam: 0.82,
    water_curiosity: 0.56,
    perch_elevation: 0.74,
};

const BRITISH_SHORTHAIR_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::BritishShorthair,
    name: "British Shorthair",
    short_tagline: "Dignified plush teddy bear content to loaf serenely beside you",
    quirks: [
        QuirkTag::QuietCompanion,
        QuirkTag::BoxObsessive,
        QuirkTag::FoodClock,
    ],
    neuroticism: 0.28,
    extraversion: 0.26,
    dominance: 0.45,
    impulsiveness: 0.20,
    agreeableness: 0.52,
    vocal_chattiness: 0.24,
    thermal_sunbeam: 0.54,
    water_curiosity: 0.46,
    perch_elevation: 0.28,
};

const ORANGE_MACKEREL_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::MackerelTabby,
    primary_rgb: [230, 159, 84],
    secondary_rgb: [186, 85, 24],
    belly_rgb: [245, 212, 166],
    eye_rgb: [212, 138, 34],
    nose_rgb: [216, 139, 140],
    white_spotting: 0.14,
    colorpoint: 0.0,
    agouti_sheen: 0.38,
    head_roundness: 0.52,
    ear_scale: 1.00,
    body_stockiness: 0.54,
    fur_plushness: 0.52,
};

const CLASSIC_BROWN_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::ClassicTabby,
    primary_rgb: [156, 131, 101],
    secondary_rgb: [34, 27, 21],
    belly_rgb: [214, 194, 165],
    eye_rgb: [138, 168, 76],
    nose_rgb: [162, 77, 70],
    white_spotting: 0.06,
    colorpoint: 0.0,
    agouti_sheen: 0.45,
    head_roundness: 0.50,
    ear_scale: 1.00,
    body_stockiness: 0.50,
    fur_plushness: 0.50,
};

const TUXEDO_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::Tuxedo,
    primary_rgb: [24, 22, 25],
    secondary_rgb: [42, 38, 44],
    belly_rgb: [242, 239, 233],
    eye_rgb: [216, 176, 48],
    nose_rgb: [42, 37, 40],
    white_spotting: 0.36,
    colorpoint: 0.0,
    agouti_sheen: 0.18,
    head_roundness: 0.48,
    ear_scale: 1.04,
    body_stockiness: 0.48,
    fur_plushness: 0.44,
};

const CALICO_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::Calico,
    primary_rgb: [218, 118, 40],
    secondary_rgb: [30, 25, 22],
    belly_rgb: [240, 236, 229],
    eye_rgb: [201, 154, 46],
    nose_rgb: [224, 152, 154],
    white_spotting: 0.54,
    colorpoint: 0.0,
    agouti_sheen: 0.20,
    head_roundness: 0.50,
    ear_scale: 1.00,
    body_stockiness: 0.46,
    fur_plushness: 0.52,
};

const SOLID_BLACK_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::SolidBlack,
    primary_rgb: [22, 18, 17],
    secondary_rgb: [38, 30, 26],
    belly_rgb: [29, 24, 22],
    eye_rgb: [204, 108, 24],
    nose_rgb: [34, 31, 32],
    white_spotting: 0.0,
    colorpoint: 0.0,
    agouti_sheen: 0.28,
    head_roundness: 0.56,
    ear_scale: 0.95,
    body_stockiness: 0.54,
    fur_plushness: 0.38,
};

const RUSSIAN_BLUE_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::RussianBlue,
    primary_rgb: [96, 110, 126],
    secondary_rgb: [174, 188, 204],
    belly_rgb: [124, 138, 154],
    eye_rgb: [36, 172, 78],
    nose_rgb: [75, 82, 92],
    white_spotting: 0.0,
    colorpoint: 0.0,
    agouti_sheen: 0.78,
    head_roundness: 0.40,
    ear_scale: 1.14,
    body_stockiness: 0.38,
    fur_plushness: 0.78,
};

const SIAMESE_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::Colorpoint,
    primary_rgb: [234, 224, 202],
    secondary_rgb: [42, 31, 24],
    belly_rgb: [242, 235, 220],
    eye_rgb: [52, 140, 224],
    nose_rgb: [46, 35, 29],
    white_spotting: 0.0,
    colorpoint: 0.94,
    agouti_sheen: 0.14,
    head_roundness: 0.20,
    ear_scale: 1.26,
    body_stockiness: 0.24,
    fur_plushness: 0.22,
};

const BRITISH_SHORTHAIR_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::SolidPlush,
    primary_rgb: [108, 118, 132],
    secondary_rgb: [85, 95, 109],
    belly_rgb: [130, 140, 154],
    eye_rgb: [198, 92, 20],
    nose_rgb: [78, 84, 94],
    white_spotting: 0.0,
    colorpoint: 0.0,
    agouti_sheen: 0.28,
    head_roundness: 0.92,
    ear_scale: 0.82,
    body_stockiness: 0.90,
    fur_plushness: 0.92,
};

/// Returns the research-backed baseline behavioral profile for the given breed archetype.
#[must_use]
pub fn breed_behavior(id: BreedArchetypeId) -> BreedBehaviorProfile {
    match id {
        BreedArchetypeId::OrangeMackerelTabby => ORANGE_MACKEREL_BEHAVIOR,
        BreedArchetypeId::ClassicBrownTabby => CLASSIC_BROWN_BEHAVIOR,
        BreedArchetypeId::Tuxedo => TUXEDO_BEHAVIOR,
        BreedArchetypeId::Calico => CALICO_BEHAVIOR,
        BreedArchetypeId::SolidBlack => SOLID_BLACK_BEHAVIOR,
        BreedArchetypeId::RussianBlue => RUSSIAN_BLUE_BEHAVIOR,
        BreedArchetypeId::Siamese => SIAMESE_BEHAVIOR,
        BreedArchetypeId::BritishShorthair => BRITISH_SHORTHAIR_BEHAVIOR,
    }
}

/// Returns the photorealistic coat palette and morphology genome for the given breed archetype.
#[must_use]
pub fn breed_visual(id: BreedArchetypeId) -> CatVisualGenome {
    match id {
        BreedArchetypeId::OrangeMackerelTabby => ORANGE_MACKEREL_VISUAL,
        BreedArchetypeId::ClassicBrownTabby => CLASSIC_BROWN_VISUAL,
        BreedArchetypeId::Tuxedo => TUXEDO_VISUAL,
        BreedArchetypeId::Calico => CALICO_VISUAL,
        BreedArchetypeId::SolidBlack => SOLID_BLACK_VISUAL,
        BreedArchetypeId::RussianBlue => RUSSIAN_BLUE_VISUAL,
        BreedArchetypeId::Siamese => SIAMESE_VISUAL,
        BreedArchetypeId::BritishShorthair => BRITISH_SHORTHAIR_VISUAL,
    }
}

fn jitter_trait(base: f32, rng: &mut Rng64) -> f32 {
    let delta = (rng.next_f32() - rng.next_f32()) * JITTER_RADIUS;
    (base + delta).clamp(TRAIT_MIN, TRAIT_MAX)
}

/// Generates an individualized behavioral profile by applying deterministic bounded jitter to the breed baseline.
#[must_use]
pub fn adopt_profile(id: BreedArchetypeId, rng: &mut Rng64) -> BreedBehaviorProfile {
    let base = breed_behavior(id);
    BreedBehaviorProfile {
        id: base.id,
        name: base.name,
        short_tagline: base.short_tagline,
        quirks: base.quirks,
        neuroticism: jitter_trait(base.neuroticism, rng),
        extraversion: jitter_trait(base.extraversion, rng),
        dominance: jitter_trait(base.dominance, rng),
        impulsiveness: jitter_trait(base.impulsiveness, rng),
        agreeableness: jitter_trait(base.agreeableness, rng),
        vocal_chattiness: jitter_trait(base.vocal_chattiness, rng),
        thermal_sunbeam: jitter_trait(base.thermal_sunbeam, rng),
        water_curiosity: jitter_trait(base.water_curiosity, rng),
        perch_elevation: jitter_trait(base.perch_elevation, rng),
    }
}

/// Returns whether `profile` includes the specified behavioral `quirk`.
#[must_use]
pub fn has_quirk(profile: &BreedBehaviorProfile, quirk: QuirkTag) -> bool {
    profile.quirks.contains(&quirk)
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeSet;

    use super::{
        JITTER_RADIUS, TRAIT_MAX, TRAIT_MIN, adopt_profile, breed_behavior, breed_visual, has_quirk,
    };
    use crate::types::{BreedArchetypeId, BreedBehaviorProfile, QuirkTag, Rng64};

    fn behavior_traits(profile: &BreedBehaviorProfile) -> [f32; 9] {
        [
            profile.neuroticism,
            profile.extraversion,
            profile.dominance,
            profile.impulsiveness,
            profile.agreeableness,
            profile.vocal_chattiness,
            profile.thermal_sunbeam,
            profile.water_curiosity,
            profile.perch_elevation,
        ]
    }

    #[test]
    fn all_eight_breeds_have_distinct_identities_patterns_and_quirks() {
        let mut names = BTreeSet::new();
        let mut taglines = BTreeSet::new();
        let mut patterns = BTreeSet::new();

        for id in BreedArchetypeId::ALL {
            let profile = breed_behavior(id);
            let visual = breed_visual(id);

            assert_eq!(profile.id, id);
            assert!(
                !profile.name.is_empty(),
                "breed {id:?} name must not be empty"
            );
            assert!(
                !profile.short_tagline.is_empty(),
                "breed {id:?} tagline must not be empty"
            );
            assert!(
                names.insert(profile.name),
                "duplicate breed name: {}",
                profile.name
            );
            assert!(
                taglines.insert(profile.short_tagline),
                "duplicate breed tagline: {}",
                profile.short_tagline
            );
            assert!(
                patterns.insert(visual.coat_pattern),
                "duplicate coat pattern for {id:?}: {:?}",
                visual.coat_pattern
            );

            let quirk_set = BTreeSet::from(profile.quirks);
            assert_eq!(
                quirk_set.len(),
                3,
                "breed {id:?} must carry three distinct quirks"
            );
        }

        assert_eq!(names.len(), 8);
        assert_eq!(taglines.len(), 8);
        assert_eq!(patterns.len(), 8);
    }

    #[test]
    fn all_behavior_and_visual_parameters_stay_within_valid_ranges() {
        for id in BreedArchetypeId::ALL {
            let profile = breed_behavior(id);
            for value in behavior_traits(&profile) {
                assert!(value.is_finite(), "non-finite behavior trait for {id:?}");
                assert!(
                    (0.0..=1.0).contains(&value),
                    "trait {value} out of [0.0, 1.0] for {id:?}"
                );
            }

            let visual = breed_visual(id);
            let normalized_visual = [
                visual.white_spotting,
                visual.colorpoint,
                visual.agouti_sheen,
                visual.head_roundness,
                visual.body_stockiness,
                visual.fur_plushness,
            ];
            for value in normalized_visual {
                assert!(value.is_finite(), "non-finite visual trait for {id:?}");
                assert!(
                    (0.0..=1.0).contains(&value),
                    "visual trait {value} out of [0.0, 1.0] for {id:?}"
                );
            }
            assert!(
                visual.ear_scale.is_finite() && (0.75..=1.35).contains(&visual.ear_scale),
                "ear_scale {} out of [0.75, 1.35] for {id:?}",
                visual.ear_scale
            );
            assert_ne!(
                visual.primary_rgb,
                [0, 0, 0],
                "primary_rgb must avoid flat void black for {id:?}"
            );
            assert_ne!(
                visual.belly_rgb,
                [255, 255, 255],
                "belly_rgb must avoid clipped pure white for {id:?}"
            );
        }
    }

    #[test]
    fn research_backed_breed_signatures_and_quirks_hold() {
        let siamese = breed_behavior(BreedArchetypeId::Siamese);
        let british = breed_behavior(BreedArchetypeId::BritishShorthair);
        let russian = breed_behavior(BreedArchetypeId::RussianBlue);
        let calico = breed_behavior(BreedArchetypeId::Calico);
        let orange = breed_behavior(BreedArchetypeId::OrangeMackerelTabby);

        assert!(
            siamese.vocal_chattiness > british.vocal_chattiness + 0.50,
            "Siamese ({}) must strongly exceed British Shorthair ({}) in vocal_chattiness",
            siamese.vocal_chattiness,
            british.vocal_chattiness
        );
        assert!(
            siamese.extraversion > british.extraversion + 0.45,
            "Siamese ({}) must strongly exceed British Shorthair ({}) in extraversion",
            siamese.extraversion,
            british.extraversion
        );
        assert!(
            orange.neuroticism < 0.25 && has_quirk(&orange, QuirkTag::FoodClock),
            "Orange Tabby must be bold and food-motivated"
        );
        assert!(
            has_quirk(&calico, QuirkTag::GentleBoundary),
            "Calico must carry GentleBoundary quirk"
        );
        assert!(
            !has_quirk(&british, QuirkTag::GentleBoundary),
            "British Shorthair must not carry GentleBoundary"
        );
        assert!(
            russian.impulsiveness < 0.30 && has_quirk(&russian, QuirkTag::FountainSnob),
            "Russian Blue must be low-impulsiveness routine-loyal and FountainSnob"
        );

        for id in BreedArchetypeId::ALL {
            let other = breed_behavior(id);
            if id != BreedArchetypeId::Siamese {
                assert!(siamese.vocal_chattiness > other.vocal_chattiness);
                assert!(siamese.extraversion > other.extraversion);
            }
            if id != BreedArchetypeId::RussianBlue {
                assert!(russian.neuroticism > other.neuroticism);
            }
            if id != BreedArchetypeId::Calico {
                assert!(calico.dominance > other.dominance);
            }
            if id != BreedArchetypeId::BritishShorthair {
                assert!(british.extraversion < other.extraversion);
                assert!(british.vocal_chattiness < other.vocal_chattiness);
            }
            for quirk in other.quirks {
                assert!(has_quirk(&other, quirk));
            }
        }

        let siamese_vis = breed_visual(BreedArchetypeId::Siamese);
        let british_vis = breed_visual(BreedArchetypeId::BritishShorthair);
        let russian_vis = breed_visual(BreedArchetypeId::RussianBlue);
        let calico_vis = breed_visual(BreedArchetypeId::Calico);
        let tuxedo_vis = breed_visual(BreedArchetypeId::Tuxedo);

        assert!(siamese_vis.colorpoint > 0.85);
        assert!(siamese_vis.ear_scale > british_vis.ear_scale);
        assert!(british_vis.head_roundness > siamese_vis.head_roundness + 0.50);
        assert!(british_vis.body_stockiness > siamese_vis.body_stockiness + 0.50);
        assert!(british_vis.fur_plushness > siamese_vis.fur_plushness + 0.50);
        assert!(russian_vis.agouti_sheen > 0.70);
        assert!(calico_vis.white_spotting > tuxedo_vis.white_spotting);
        assert!(tuxedo_vis.white_spotting > 0.25);
    }

    #[test]
    fn adopt_profile_is_deterministic_bounded_and_preserves_breed_identity() {
        let mut saw_variation = false;

        for id in BreedArchetypeId::ALL {
            let base = breed_behavior(id);
            let base_traits = behavior_traits(&base);

            let first = adopt_profile(id, &mut Rng64::new(0x5eed_cafe));
            let second = adopt_profile(id, &mut Rng64::new(0x5eed_cafe));
            assert_eq!(first.id, second.id);
            assert_eq!(first.name, second.name);
            assert_eq!(first.short_tagline, second.short_tagline);
            assert_eq!(first.quirks, second.quirks);
            for (lhs, rhs) in behavior_traits(&first)
                .into_iter()
                .zip(behavior_traits(&second))
            {
                assert_eq!(lhs.to_bits(), rhs.to_bits());
            }

            for seed in 1_u64..=128 {
                let adopted = adopt_profile(id, &mut Rng64::new(seed));
                assert_eq!(adopted.id, base.id);
                assert_eq!(adopted.name, base.name);
                assert_eq!(adopted.short_tagline, base.short_tagline);
                assert_eq!(adopted.quirks, base.quirks);

                for (trait_val, base_val) in behavior_traits(&adopted).into_iter().zip(base_traits)
                {
                    assert!(trait_val.is_finite());
                    assert!(
                        (TRAIT_MIN..=TRAIT_MAX).contains(&trait_val),
                        "adopted trait {trait_val} escaped [{TRAIT_MIN}, {TRAIT_MAX}] for {id:?}"
                    );
                    assert!(
                        (trait_val - base_val).abs() <= JITTER_RADIUS + 1.0e-6,
                        "jitter exceeded radius for {id:?}: {trait_val} vs {base_val}"
                    );
                    if (trait_val - base_val).abs() > 1.0e-4 {
                        saw_variation = true;
                    }
                }
            }
        }

        assert!(
            saw_variation,
            "adopt_profile must introduce individual variation"
        );

        for seed in 1_u64..=128 {
            let siamese = adopt_profile(BreedArchetypeId::Siamese, &mut Rng64::new(seed));
            let british = adopt_profile(
                BreedArchetypeId::BritishShorthair,
                &mut Rng64::new(seed.wrapping_add(1000)),
            );
            assert!(
                siamese.vocal_chattiness > british.vocal_chattiness,
                "adopted Siamese must remain chattier than adopted British Shorthair"
            );
        }
    }
}
