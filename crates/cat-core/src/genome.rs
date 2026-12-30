use crate::types::{
    BreedArchetypeId, BreedBehaviorProfile, CatVisualGenome, CoatPattern, QuirkTag, Rng64,
};

const JITTER_RADIUS: f32 = 0.06;
const TRAIT_MIN: f32 = 0.12;
const TRAIT_MAX: f32 = 0.94;

const RAGDOLL_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::Ragdoll,
    name: "Ragdoll",
    short_tagline: "Plush blue-eyed cloud that melts gently into your lap",
    quirks: [
        QuirkTag::LapMelter,
        QuirkTag::VelcroShadow,
        QuirkTag::BiscuitMaker,
    ],
    neuroticism: 0.18,
    extraversion: 0.30,
    dominance: 0.24,
    impulsiveness: 0.22,
    agreeableness: 0.94,
    vocal_chattiness: 0.44,
    thermal_sunbeam: 0.72,
    water_curiosity: 0.48,
    perch_elevation: 0.22,
    gait_speed_mul: 0.84,
    voice_pitch_mul: 1.00,
    voice_breathiness: 0.72,
    purr_hz: 24.5,
    init_trust: 0.42,
    trust_gain_mul: 1.25,
    belly_trust_gate: 0.48,
    overstim_rate_mul: 0.52,
    lap_flop_tendency: 0.94,
    personal_space: 0.10,
    grooming_freq_mul: 1.45,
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
    neuroticism: 0.26,
    extraversion: 0.20,
    dominance: 0.46,
    impulsiveness: 0.18,
    agreeableness: 0.56,
    vocal_chattiness: 0.20,
    thermal_sunbeam: 0.54,
    water_curiosity: 0.46,
    perch_elevation: 0.28,
    gait_speed_mul: 0.80,
    voice_pitch_mul: 0.82,
    voice_breathiness: 0.38,
    purr_hz: 25.0,
    init_trust: 0.26,
    trust_gain_mul: 0.85,
    belly_trust_gate: 0.90,
    overstim_rate_mul: 1.05,
    lap_flop_tendency: 0.30,
    personal_space: 0.46,
    grooming_freq_mul: 0.90,
};

const BRITISH_LONGHAIR_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::BritishLonghair,
    name: "British Longhair",
    short_tagline: "Velvet champagne cushion with a slow, steady purr",
    quirks: [
        QuirkTag::QuietCompanion,
        QuirkTag::BiscuitMaker,
        QuirkTag::SunbeamChaser,
    ],
    neuroticism: 0.28,
    extraversion: 0.26,
    dominance: 0.36,
    impulsiveness: 0.20,
    agreeableness: 0.68,
    vocal_chattiness: 0.28,
    thermal_sunbeam: 0.66,
    water_curiosity: 0.45,
    perch_elevation: 0.26,
    gait_speed_mul: 0.82,
    voice_pitch_mul: 0.88,
    voice_breathiness: 0.55,
    purr_hz: 25.5,
    init_trust: 0.30,
    trust_gain_mul: 0.95,
    belly_trust_gate: 0.80,
    overstim_rate_mul: 0.88,
    lap_flop_tendency: 0.68,
    personal_space: 0.36,
    grooming_freq_mul: 1.50,
};

const ORANGE_MACKEREL_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::OrangeMackerelTabby,
    name: "Orange Mackerel Tabby",
    short_tagline: "Sunny, bold food-lover with one playful shared brain cell",
    quirks: [
        QuirkTag::FoodClock,
        QuirkTag::SunbeamChaser,
        QuirkTag::ChattyGreeter,
    ],
    neuroticism: 0.16,
    extraversion: 0.74,
    dominance: 0.56,
    impulsiveness: 0.80,
    agreeableness: 0.84,
    vocal_chattiness: 0.66,
    thermal_sunbeam: 0.76,
    water_curiosity: 0.52,
    perch_elevation: 0.52,
    gait_speed_mul: 1.36,
    voice_pitch_mul: 1.08,
    voice_breathiness: 0.30,
    purr_hz: 27.5,
    init_trust: 0.46,
    trust_gain_mul: 1.30,
    belly_trust_gate: 0.55,
    overstim_rate_mul: 0.82,
    lap_flop_tendency: 0.76,
    personal_space: 0.14,
    grooming_freq_mul: 0.85,
};

const DOLL_PERSIAN_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::DollPersian,
    name: "Doll Persian",
    short_tagline: "Serene odd-eyed snow cloud with tiny bell-like chirps",
    quirks: [
        QuirkTag::QuietCompanion,
        QuirkTag::LapMelter,
        QuirkTag::VisualOrient,
    ],
    neuroticism: 0.32,
    extraversion: 0.22,
    dominance: 0.22,
    impulsiveness: 0.15,
    agreeableness: 0.76,
    vocal_chattiness: 0.30,
    thermal_sunbeam: 0.80,
    water_curiosity: 0.42,
    perch_elevation: 0.18,
    gait_speed_mul: 0.72,
    voice_pitch_mul: 1.22,
    voice_breathiness: 0.74,
    purr_hz: 28.5,
    init_trust: 0.28,
    trust_gain_mul: 0.95,
    belly_trust_gate: 0.78,
    overstim_rate_mul: 0.70,
    lap_flop_tendency: 0.80,
    personal_space: 0.24,
    grooming_freq_mul: 1.75,
};

const GOLDEN_CHINCHILLA_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::GoldenChinchilla,
    name: "Golden Chinchilla",
    short_tagline: "Honey-tipped sweetheart with musical coos and polite poise",
    quirks: [
        QuirkTag::SunbeamChaser,
        QuirkTag::BiscuitMaker,
        QuirkTag::GentleBoundary,
    ],
    neuroticism: 0.34,
    extraversion: 0.42,
    dominance: 0.34,
    impulsiveness: 0.30,
    agreeableness: 0.74,
    vocal_chattiness: 0.42,
    thermal_sunbeam: 0.78,
    water_curiosity: 0.50,
    perch_elevation: 0.42,
    gait_speed_mul: 0.96,
    voice_pitch_mul: 1.06,
    voice_breathiness: 0.52,
    purr_hz: 26.8,
    init_trust: 0.32,
    trust_gain_mul: 1.00,
    belly_trust_gate: 0.76,
    overstim_rate_mul: 1.12,
    lap_flop_tendency: 0.58,
    personal_space: 0.28,
    grooming_freq_mul: 1.55,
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
    neuroticism: 0.24,
    extraversion: 0.76,
    dominance: 0.62,
    impulsiveness: 0.64,
    agreeableness: 0.68,
    vocal_chattiness: 0.72,
    thermal_sunbeam: 0.60,
    water_curiosity: 0.60,
    perch_elevation: 0.68,
    gait_speed_mul: 1.30,
    voice_pitch_mul: 1.04,
    voice_breathiness: 0.28,
    purr_hz: 26.2,
    init_trust: 0.38,
    trust_gain_mul: 1.10,
    belly_trust_gate: 0.74,
    overstim_rate_mul: 1.08,
    lap_flop_tendency: 0.46,
    personal_space: 0.20,
    grooming_freq_mul: 1.35,
};

const SILVER_CHINCHILLA_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::SilverChinchilla,
    name: "Silver Chinchilla",
    short_tagline: "Dainty silver aristocrat whose quiet devotion is carefully earned",
    quirks: [
        QuirkTag::FountainSnob,
        QuirkTag::GentleBoundary,
        QuirkTag::PhantomBurier,
    ],
    neuroticism: 0.58,
    extraversion: 0.32,
    dominance: 0.38,
    impulsiveness: 0.24,
    agreeableness: 0.62,
    vocal_chattiness: 0.34,
    thermal_sunbeam: 0.70,
    water_curiosity: 0.72,
    perch_elevation: 0.56,
    gait_speed_mul: 0.88,
    voice_pitch_mul: 1.30,
    voice_breathiness: 0.62,
    purr_hz: 29.2,
    init_trust: 0.18,
    trust_gain_mul: 0.68,
    belly_trust_gate: 0.92,
    overstim_rate_mul: 1.28,
    lap_flop_tendency: 0.24,
    personal_space: 0.54,
    grooming_freq_mul: 1.70,
};

const SEAL_HIMALAYAN_BEHAVIOR: BreedBehaviorProfile = BreedBehaviorProfile {
    id: BreedArchetypeId::SealHimalayan,
    name: "Seal Himalayan",
    short_tagline: "Warm sapphire-eyed heat-seeker with velvet conversational meows",
    quirks: [
        QuirkTag::ChattyGreeter,
        QuirkTag::VelcroShadow,
        QuirkTag::SunbeamChaser,
    ],
    neuroticism: 0.30,
    extraversion: 0.44,
    dominance: 0.44,
    impulsiveness: 0.28,
    agreeableness: 0.86,
    vocal_chattiness: 0.82,
    thermal_sunbeam: 0.92,
    water_curiosity: 0.54,
    perch_elevation: 0.38,
    gait_speed_mul: 0.92,
    voice_pitch_mul: 0.96,
    voice_breathiness: 0.58,
    purr_hz: 26.0,
    init_trust: 0.36,
    trust_gain_mul: 1.15,
    belly_trust_gate: 0.62,
    overstim_rate_mul: 0.78,
    lap_flop_tendency: 0.84,
    personal_space: 0.09,
    grooming_freq_mul: 1.60,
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
    gait_speed_mul: 1.08,
    voice_pitch_mul: 1.00,
    voice_breathiness: 0.35,
    purr_hz: 26.5,
    init_trust: 0.34,
    trust_gain_mul: 1.00,
    belly_trust_gate: 0.82,
    overstim_rate_mul: 0.95,
    lap_flop_tendency: 0.50,
    personal_space: 0.28,
    grooming_freq_mul: 1.00,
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
    gait_speed_mul: 1.12,
    voice_pitch_mul: 1.10,
    voice_breathiness: 0.32,
    purr_hz: 27.0,
    init_trust: 0.24,
    trust_gain_mul: 0.90,
    belly_trust_gate: 0.88,
    overstim_rate_mul: 1.20,
    lap_flop_tendency: 0.38,
    personal_space: 0.34,
    grooming_freq_mul: 1.05,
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
    gait_speed_mul: 1.05,
    voice_pitch_mul: 0.94,
    voice_breathiness: 0.44,
    purr_hz: 25.8,
    init_trust: 0.34,
    trust_gain_mul: 1.05,
    belly_trust_gate: 0.76,
    overstim_rate_mul: 0.86,
    lap_flop_tendency: 0.66,
    personal_space: 0.18,
    grooming_freq_mul: 1.00,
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
    gait_speed_mul: 1.04,
    voice_pitch_mul: 1.14,
    voice_breathiness: 0.48,
    purr_hz: 27.2,
    init_trust: 0.18,
    trust_gain_mul: 0.75,
    belly_trust_gate: 0.92,
    overstim_rate_mul: 1.18,
    lap_flop_tendency: 0.32,
    personal_space: 0.48,
    grooming_freq_mul: 1.15,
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
    gait_speed_mul: 1.28,
    voice_pitch_mul: 1.12,
    voice_breathiness: 0.26,
    purr_hz: 26.8,
    init_trust: 0.38,
    trust_gain_mul: 1.18,
    belly_trust_gate: 0.72,
    overstim_rate_mul: 0.92,
    lap_flop_tendency: 0.72,
    personal_space: 0.12,
    grooming_freq_mul: 0.95,
};

const RAGDOLL_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::BicolorColorpoint,
    primary_rgb: [220, 210, 194],
    secondary_rgb: [76, 56, 44],
    belly_rgb: [232, 224, 212],
    eye_rgb: [64, 148, 224],
    eye_rgb_right: [64, 148, 224],
    nose_rgb: [216, 162, 166],
    white_spotting: 0.38,
    colorpoint: 0.78,
    agouti_sheen: 0.26,
    head_roundness: 0.64,
    ear_scale: 0.96,
    body_stockiness: 0.68,
    fur_plushness: 0.92,
};

const BRITISH_SHORTHAIR_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::SolidPlush,
    primary_rgb: [108, 118, 132],
    secondary_rgb: [85, 95, 109],
    belly_rgb: [218, 214, 206],
    eye_rgb: [198, 92, 20],
    eye_rgb_right: [198, 92, 20],
    nose_rgb: [132, 114, 122],
    white_spotting: 0.26,
    colorpoint: 0.0,
    agouti_sheen: 0.28,
    head_roundness: 0.92,
    ear_scale: 0.82,
    body_stockiness: 0.90,
    fur_plushness: 0.92,
};

const BRITISH_LONGHAIR_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::CreamPlush,
    primary_rgb: [218, 196, 164],
    secondary_rgb: [192, 166, 132],
    belly_rgb: [228, 220, 208],
    eye_rgb: [204, 118, 32],
    eye_rgb_right: [204, 118, 32],
    nose_rgb: [218, 164, 166],
    white_spotting: 0.28,
    colorpoint: 0.0,
    agouti_sheen: 0.30,
    head_roundness: 0.90,
    ear_scale: 0.84,
    body_stockiness: 0.88,
    fur_plushness: 0.96,
};

const ORANGE_MACKEREL_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::MackerelTabby,
    primary_rgb: [230, 159, 84],
    secondary_rgb: [186, 85, 24],
    belly_rgb: [242, 212, 170],
    eye_rgb: [212, 138, 34],
    eye_rgb_right: [212, 138, 34],
    nose_rgb: [216, 139, 140],
    white_spotting: 0.14,
    colorpoint: 0.0,
    agouti_sheen: 0.38,
    head_roundness: 0.52,
    ear_scale: 1.00,
    body_stockiness: 0.54,
    fur_plushness: 0.52,
};

const DOLL_PERSIAN_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::SolidWhite,
    primary_rgb: [222, 220, 216],
    secondary_rgb: [204, 200, 196],
    belly_rgb: [226, 224, 220],
    eye_rgb: [72, 162, 232],
    eye_rgb_right: [218, 164, 48],
    nose_rgb: [222, 166, 172],
    white_spotting: 1.0,
    colorpoint: 0.0,
    agouti_sheen: 0.22,
    head_roundness: 0.94,
    ear_scale: 0.78,
    body_stockiness: 0.84,
    fur_plushness: 0.98,
};

const GOLDEN_CHINCHILLA_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::GoldenShaded,
    primary_rgb: [214, 168, 96],
    secondary_rgb: [94, 68, 42],
    belly_rgb: [232, 208, 164],
    eye_rgb: [64, 168, 108],
    eye_rgb_right: [64, 168, 108],
    nose_rgb: [192, 112, 102],
    white_spotting: 0.04,
    colorpoint: 0.0,
    agouti_sheen: 0.68,
    head_roundness: 0.78,
    ear_scale: 0.88,
    body_stockiness: 0.72,
    fur_plushness: 0.88,
};

const TUXEDO_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::Tuxedo,
    primary_rgb: [24, 22, 25],
    secondary_rgb: [42, 38, 44],
    belly_rgb: [226, 224, 218],
    eye_rgb: [216, 176, 48],
    eye_rgb_right: [216, 176, 48],
    nose_rgb: [42, 37, 40],
    white_spotting: 0.36,
    colorpoint: 0.0,
    agouti_sheen: 0.18,
    head_roundness: 0.48,
    ear_scale: 1.04,
    body_stockiness: 0.48,
    fur_plushness: 0.72,
};

const SILVER_CHINCHILLA_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::SilverChinchilla,
    primary_rgb: [214, 216, 220],
    secondary_rgb: [98, 102, 110],
    belly_rgb: [224, 226, 228],
    eye_rgb: [52, 178, 118],
    eye_rgb_right: [52, 178, 118],
    nose_rgb: [174, 88, 82],
    white_spotting: 0.12,
    colorpoint: 0.0,
    agouti_sheen: 0.82,
    head_roundness: 0.82,
    ear_scale: 0.86,
    body_stockiness: 0.74,
    fur_plushness: 0.94,
};

const SEAL_HIMALAYAN_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::SealPoint,
    primary_rgb: [222, 212, 194],
    secondary_rgb: [46, 34, 26],
    belly_rgb: [228, 220, 206],
    eye_rgb: [56, 142, 226],
    eye_rgb_right: [56, 142, 226],
    nose_rgb: [46, 34, 28],
    white_spotting: 0.0,
    colorpoint: 0.92,
    agouti_sheen: 0.24,
    head_roundness: 0.86,
    ear_scale: 0.84,
    body_stockiness: 0.80,
    fur_plushness: 0.95,
};

const CLASSIC_BROWN_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::ClassicTabby,
    primary_rgb: [156, 131, 101],
    secondary_rgb: [34, 27, 21],
    belly_rgb: [214, 194, 165],
    eye_rgb: [138, 168, 76],
    eye_rgb_right: [138, 168, 76],
    nose_rgb: [162, 77, 70],
    white_spotting: 0.06,
    colorpoint: 0.0,
    agouti_sheen: 0.45,
    head_roundness: 0.50,
    ear_scale: 1.00,
    body_stockiness: 0.50,
    fur_plushness: 0.50,
};

const CALICO_VISUAL: CatVisualGenome = CatVisualGenome {
    coat_pattern: CoatPattern::Calico,
    primary_rgb: [218, 118, 40],
    secondary_rgb: [30, 25, 22],
    belly_rgb: [232, 228, 220],
    eye_rgb: [201, 154, 46],
    eye_rgb_right: [201, 154, 46],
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
    eye_rgb_right: [204, 108, 24],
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
    eye_rgb_right: [36, 172, 78],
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
    belly_rgb: [236, 228, 214],
    eye_rgb: [52, 140, 224],
    eye_rgb_right: [52, 140, 224],
    nose_rgb: [46, 35, 29],
    white_spotting: 0.0,
    colorpoint: 0.94,
    agouti_sheen: 0.14,
    head_roundness: 0.20,
    ear_scale: 1.26,
    body_stockiness: 0.24,
    fur_plushness: 0.22,
};

/// Returns the research-backed baseline behavioral profile for the given breed archetype.
#[must_use]
pub fn breed_behavior(id: BreedArchetypeId) -> BreedBehaviorProfile {
    match id {
        BreedArchetypeId::Ragdoll => RAGDOLL_BEHAVIOR,
        BreedArchetypeId::BritishShorthair => BRITISH_SHORTHAIR_BEHAVIOR,
        BreedArchetypeId::BritishLonghair => BRITISH_LONGHAIR_BEHAVIOR,
        BreedArchetypeId::OrangeMackerelTabby => ORANGE_MACKEREL_BEHAVIOR,
        BreedArchetypeId::DollPersian => DOLL_PERSIAN_BEHAVIOR,
        BreedArchetypeId::GoldenChinchilla => GOLDEN_CHINCHILLA_BEHAVIOR,
        BreedArchetypeId::Tuxedo => TUXEDO_BEHAVIOR,
        BreedArchetypeId::SilverChinchilla => SILVER_CHINCHILLA_BEHAVIOR,
        BreedArchetypeId::SealHimalayan => SEAL_HIMALAYAN_BEHAVIOR,
        BreedArchetypeId::ClassicBrownTabby => CLASSIC_BROWN_BEHAVIOR,
        BreedArchetypeId::Calico => CALICO_BEHAVIOR,
        BreedArchetypeId::SolidBlack => SOLID_BLACK_BEHAVIOR,
        BreedArchetypeId::RussianBlue => RUSSIAN_BLUE_BEHAVIOR,
        BreedArchetypeId::Siamese => SIAMESE_BEHAVIOR,
    }
}

/// Returns the photorealistic coat palette and morphology genome for the given breed archetype.
#[must_use]
pub fn breed_visual(id: BreedArchetypeId) -> CatVisualGenome {
    match id {
        BreedArchetypeId::Ragdoll => RAGDOLL_VISUAL,
        BreedArchetypeId::BritishShorthair => BRITISH_SHORTHAIR_VISUAL,
        BreedArchetypeId::BritishLonghair => BRITISH_LONGHAIR_VISUAL,
        BreedArchetypeId::OrangeMackerelTabby => ORANGE_MACKEREL_VISUAL,
        BreedArchetypeId::DollPersian => DOLL_PERSIAN_VISUAL,
        BreedArchetypeId::GoldenChinchilla => GOLDEN_CHINCHILLA_VISUAL,
        BreedArchetypeId::Tuxedo => TUXEDO_VISUAL,
        BreedArchetypeId::SilverChinchilla => SILVER_CHINCHILLA_VISUAL,
        BreedArchetypeId::SealHimalayan => SEAL_HIMALAYAN_VISUAL,
        BreedArchetypeId::ClassicBrownTabby => CLASSIC_BROWN_VISUAL,
        BreedArchetypeId::Calico => CALICO_VISUAL,
        BreedArchetypeId::SolidBlack => SOLID_BLACK_VISUAL,
        BreedArchetypeId::RussianBlue => RUSSIAN_BLUE_VISUAL,
        BreedArchetypeId::Siamese => SIAMESE_VISUAL,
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
        gait_speed_mul: base.gait_speed_mul,
        voice_pitch_mul: base.voice_pitch_mul,
        voice_breathiness: base.voice_breathiness,
        purr_hz: base.purr_hz,
        init_trust: base.init_trust,
        trust_gain_mul: base.trust_gain_mul,
        belly_trust_gate: base.belly_trust_gate,
        overstim_rate_mul: base.overstim_rate_mul,
        lap_flop_tendency: base.lap_flop_tendency,
        personal_space: base.personal_space,
        grooming_freq_mul: base.grooming_freq_mul,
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

        assert_eq!(names.len(), 14);
        assert_eq!(taglines.len(), 14);
        assert_eq!(patterns.len(), 14);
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
            assert!((0.65..=1.50).contains(&profile.gait_speed_mul));
            assert!((0.75..=1.40).contains(&profile.voice_pitch_mul));
            assert!((0.0..=1.0).contains(&profile.voice_breathiness));
            assert!((24.0..=30.0).contains(&profile.purr_hz));
            assert!((0.15..=0.60).contains(&profile.init_trust));
            assert!((0.60..=1.40).contains(&profile.trust_gain_mul));
            assert!((0.40..=0.95).contains(&profile.belly_trust_gate));
            assert!((0.45..=1.40).contains(&profile.overstim_rate_mul));
            assert!((0.0..=1.0).contains(&profile.lap_flop_tendency));
            assert!((0.05..=0.70).contains(&profile.personal_space));
            assert!((0.75..=2.00).contains(&profile.grooming_freq_mul));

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

        let persian_vis = breed_visual(BreedArchetypeId::DollPersian);
        assert_ne!(
            persian_vis.eye_rgb, persian_vis.eye_rgb_right,
            "DollPersian must preserve odd-eye heterochromia"
        );
    }

    #[test]
    fn research_backed_breed_signatures_and_quirks_hold() {
        let siamese = breed_behavior(BreedArchetypeId::Siamese);
        let british = breed_behavior(BreedArchetypeId::BritishShorthair);
        let russian = breed_behavior(BreedArchetypeId::RussianBlue);
        let calico = breed_behavior(BreedArchetypeId::Calico);
        let orange = breed_behavior(BreedArchetypeId::OrangeMackerelTabby);
        let ragdoll = breed_behavior(BreedArchetypeId::Ragdoll);
        let persian = breed_behavior(BreedArchetypeId::DollPersian);
        let silver = breed_behavior(BreedArchetypeId::SilverChinchilla);
        let himalayan = breed_behavior(BreedArchetypeId::SealHimalayan);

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
        assert!(ragdoll.lap_flop_tendency > british.lap_flop_tendency + 0.50);
        assert!(ragdoll.overstim_rate_mul < silver.overstim_rate_mul * 0.5);
        assert!(orange.gait_speed_mul > persian.gait_speed_mul * 1.7);
        assert!(silver.voice_pitch_mul > british.voice_pitch_mul * 1.4);
        assert!(silver.personal_space > himalayan.personal_space * 4.0);
        assert!(persian.grooming_freq_mul > orange.grooming_freq_mul * 1.9);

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

    #[test]
    fn nine_canonical_studio_breeds_have_distinct_temperament_and_voice_signatures() {
        let mut gait_vals = BTreeSet::new();
        let mut pitch_vals = BTreeSet::new();
        let mut space_vals = BTreeSet::new();
        for (idx, breed) in BreedArchetypeId::CANONICAL.into_iter().enumerate() {
            let idx_u8 = u8::try_from(idx).expect("9 breeds fit in u8");
            assert_eq!(breed.as_u8(), idx_u8);
            let prof = breed_behavior(breed);
            gait_vals.insert(prof.gait_speed_mul.to_bits());
            pitch_vals.insert(prof.voice_pitch_mul.to_bits());
            space_vals.insert(prof.personal_space.to_bits());
        }
        assert_eq!(gait_vals.len(), 9);
        assert_eq!(pitch_vals.len(), 9);
        assert_eq!(space_vals.len(), 9);
    }
}
