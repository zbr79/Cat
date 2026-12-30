/// Identifier for the nine canonical studio/desktop breed archetypes (`0..=8`) plus five legacy save archetypes (`9..=13`).
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum BreedArchetypeId {
    #[default]
    Ragdoll = 0,
    BritishShorthair = 1,
    BritishLonghair = 2,
    OrangeMackerelTabby = 3,
    DollPersian = 4,
    GoldenChinchilla = 5,
    Tuxedo = 6,
    SilverChinchilla = 7,
    SealHimalayan = 8,
    ClassicBrownTabby = 9,
    Calico = 10,
    SolidBlack = 11,
    RussianBlue = 12,
    Siamese = 13,
}

impl BreedArchetypeId {
    /// The nine canonical studio/desktop breed archetypes (`0..=8`).
    pub const CANONICAL: [Self; 9] = [
        Self::Ragdoll,
        Self::BritishShorthair,
        Self::BritishLonghair,
        Self::OrangeMackerelTabby,
        Self::DollPersian,
        Self::GoldenChinchilla,
        Self::Tuxedo,
        Self::SilverChinchilla,
        Self::SealHimalayan,
    ];

    /// All breed archetypes in canonical + legacy wire-ID order (`0..=13`).
    pub const ALL: [Self; 14] = [
        Self::Ragdoll,
        Self::BritishShorthair,
        Self::BritishLonghair,
        Self::OrangeMackerelTabby,
        Self::DollPersian,
        Self::GoldenChinchilla,
        Self::Tuxedo,
        Self::SilverChinchilla,
        Self::SealHimalayan,
        Self::ClassicBrownTabby,
        Self::Calico,
        Self::SolidBlack,
        Self::RussianBlue,
        Self::Siamese,
    ];

    /// Decodes a breed archetype from its FFI/wire `u32` identifier (`0..=8` canonical, `9..=13` legacy).
    #[must_use]
    pub const fn from_u32(v: u32) -> Option<Self> {
        match v {
            0 => Some(Self::Ragdoll),
            1 => Some(Self::BritishShorthair),
            2 => Some(Self::BritishLonghair),
            3 => Some(Self::OrangeMackerelTabby),
            4 => Some(Self::DollPersian),
            5 => Some(Self::GoldenChinchilla),
            6 => Some(Self::Tuxedo),
            7 => Some(Self::SilverChinchilla),
            8 => Some(Self::SealHimalayan),
            9 => Some(Self::ClassicBrownTabby),
            10 => Some(Self::Calico),
            11 => Some(Self::SolidBlack),
            12 => Some(Self::RussianBlue),
            13 => Some(Self::Siamese),
            _ => None,
        }
    }

    /// Decodes a breed archetype from its `u8` wire identifier (`0..=13`).
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::Ragdoll),
            1 => Some(Self::BritishShorthair),
            2 => Some(Self::BritishLonghair),
            3 => Some(Self::OrangeMackerelTabby),
            4 => Some(Self::DollPersian),
            5 => Some(Self::GoldenChinchilla),
            6 => Some(Self::Tuxedo),
            7 => Some(Self::SilverChinchilla),
            8 => Some(Self::SealHimalayan),
            9 => Some(Self::ClassicBrownTabby),
            10 => Some(Self::Calico),
            11 => Some(Self::SolidBlack),
            12 => Some(Self::RussianBlue),
            13 => Some(Self::Siamese),
            _ => None,
        }
    }

    /// Decodes a legacy `CAT0` v1 `u8` breed identifier (`0..=7`) to its matching variant.
    #[must_use]
    pub const fn from_legacy_v1_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::OrangeMackerelTabby),
            1 => Some(Self::ClassicBrownTabby),
            2 => Some(Self::Tuxedo),
            3 => Some(Self::Calico),
            4 => Some(Self::SolidBlack),
            5 => Some(Self::RussianBlue),
            6 => Some(Self::Siamese),
            7 => Some(Self::BritishShorthair),
            _ => None,
        }
    }

    /// Returns the canonical `u8` wire identifier (`0..=13`).
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::Ragdoll => 0,
            Self::BritishShorthair => 1,
            Self::BritishLonghair => 2,
            Self::OrangeMackerelTabby => 3,
            Self::DollPersian => 4,
            Self::GoldenChinchilla => 5,
            Self::Tuxedo => 6,
            Self::SilverChinchilla => 7,
            Self::SealHimalayan => 8,
            Self::ClassicBrownTabby => 9,
            Self::Calico => 10,
            Self::SolidBlack => 11,
            Self::RussianBlue => 12,
            Self::Siamese => 13,
        }
    }
}

/// Procedural coat pattern family rendered by the visual layer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum CoatPattern {
    BicolorColorpoint,
    SolidPlush,
    CreamPlush,
    MackerelTabby,
    SolidWhite,
    GoldenShaded,
    Tuxedo,
    SilverChinchilla,
    SealPoint,
    ClassicTabby,
    Calico,
    SolidBlack,
    RussianBlue,
    Colorpoint,
}

impl CoatPattern {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::BicolorColorpoint => "BicolorColorpoint",
            Self::SolidPlush => "SolidPlush",
            Self::CreamPlush => "CreamPlush",
            Self::MackerelTabby => "MackerelTabby",
            Self::SolidWhite => "SolidWhite",
            Self::GoldenShaded => "GoldenShaded",
            Self::Tuxedo => "Tuxedo",
            Self::SilverChinchilla => "SilverChinchilla",
            Self::SealPoint => "SealPoint",
            Self::ClassicTabby => "ClassicTabby",
            Self::Calico => "Calico",
            Self::SolidBlack => "SolidBlack",
            Self::RussianBlue => "RussianBlue",
            Self::Colorpoint => "Colorpoint",
        }
    }
}

/// Behavioral quirk tags attached to breed archetypes.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum QuirkTag {
    SunbeamChaser,
    FountainSnob,
    BoxObsessive,
    BirdChatterer,
    ChattyGreeter,
    PerchKing,
    FoodClock,
    VelcroShadow,
    GentleBoundary,
    QuietCompanion,
    LapMelter,
    BiscuitMaker,
    PhantomBurier,
    VisualOrient,
}

impl QuirkTag {
    /// Returns the wire string name of this quirk tag.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::SunbeamChaser => "SunbeamChaser",
            Self::FountainSnob => "FountainSnob",
            Self::BoxObsessive => "BoxObsessive",
            Self::BirdChatterer => "BirdChatterer",
            Self::ChattyGreeter => "ChattyGreeter",
            Self::PerchKing => "PerchKing",
            Self::FoodClock => "FoodClock",
            Self::VelcroShadow => "VelcroShadow",
            Self::GentleBoundary => "GentleBoundary",
            Self::QuietCompanion => "QuietCompanion",
            Self::LapMelter => "LapMelter",
            Self::BiscuitMaker => "BiscuitMaker",
            Self::PhantomBurier => "PhantomBurier",
            Self::VisualOrient => "VisualOrient",
        }
    }
}

/// Visual morphology and coat palette parameters for a cat archetype.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CatVisualGenome {
    pub coat_pattern: CoatPattern,
    pub primary_rgb: [u8; 3],
    pub secondary_rgb: [u8; 3],
    pub belly_rgb: [u8; 3],
    pub eye_rgb: [u8; 3],
    pub eye_rgb_right: [u8; 3],
    pub nose_rgb: [u8; 3],
    pub white_spotting: f32,
    pub colorpoint: f32,
    pub agouti_sheen: f32,
    pub head_roundness: f32,
    pub ear_scale: f32,
    pub body_stockiness: f32,
    pub fur_plushness: f32,
}

/// Temperament, locomotion, voice, bond, and ethological bias profile for a cat archetype.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BreedBehaviorProfile {
    pub id: BreedArchetypeId,
    pub name: &'static str,
    pub short_tagline: &'static str,
    pub quirks: [QuirkTag; 3],
    pub neuroticism: f32,
    pub extraversion: f32,
    pub dominance: f32,
    pub impulsiveness: f32,
    pub agreeableness: f32,
    pub vocal_chattiness: f32,
    pub thermal_sunbeam: f32,
    pub water_curiosity: f32,
    pub perch_elevation: f32,
    pub gait_speed_mul: f32,
    pub voice_pitch_mul: f32,
    pub voice_breathiness: f32,
    pub purr_hz: f32,
    pub init_trust: f32,
    pub trust_gain_mul: f32,
    pub belly_trust_gate: f32,
    pub overstim_rate_mul: f32,
    pub lap_flop_tendency: f32,
    pub personal_space: f32,
    pub grooming_freq_mul: f32,
}

/// Named spatial anchor spots within the room corner.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum RoomAnchorId {
    SunbeamRug = 0,
    WindowPerch = 1,
    Armchair = 2,
    FoodMat = 3,
    WaterStation = 4,
    ScratchPost = 5,
    CardboardBox = 6,
    RoomCenter = 7,
    TidyCorner = 8,
}

impl RoomAnchorId {
    /// All room anchors in canonical wire order.
    pub const ALL: [Self; 9] = [
        Self::SunbeamRug,
        Self::WindowPerch,
        Self::Armchair,
        Self::FoodMat,
        Self::WaterStation,
        Self::ScratchPost,
        Self::CardboardBox,
        Self::RoomCenter,
        Self::TidyCorner,
    ];

    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::SunbeamRug => "SunbeamRug",
            Self::WindowPerch => "WindowPerch",
            Self::Armchair => "Armchair",
            Self::FoodMat => "FoodMat",
            Self::WaterStation => "WaterStation",
            Self::ScratchPost => "ScratchPost",
            Self::CardboardBox => "CardboardBox",
            Self::RoomCenter => "RoomCenter",
            Self::TidyCorner => "TidyCorner",
        }
    }

    /// Returns the compact `u8` identifier for persistence.
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::SunbeamRug => 0,
            Self::WindowPerch => 1,
            Self::Armchair => 2,
            Self::FoodMat => 3,
            Self::WaterStation => 4,
            Self::ScratchPost => 5,
            Self::CardboardBox => 6,
            Self::RoomCenter => 7,
            Self::TidyCorner => 8,
        }
    }

    /// Decodes a room anchor from its `u8` identifier.
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::SunbeamRug),
            1 => Some(Self::WindowPerch),
            2 => Some(Self::Armchair),
            3 => Some(Self::FoodMat),
            4 => Some(Self::WaterStation),
            5 => Some(Self::ScratchPost),
            6 => Some(Self::CardboardBox),
            7 => Some(Self::RoomCenter),
            8 => Some(Self::TidyCorner),
            _ => None,
        }
    }
}

/// Primary anatomical body posture of the cat.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum PostureState {
    #[default]
    Stand = 0,
    Sit = 1,
    Loaf = 2,
    CurledBall = 3,
    SideSprawl = 4,
    BellyUp = 5,
    CrouchEat = 6,
    CrouchStalk = 7,
    StretchBow = 8,
    ScratchUpright = 9,
}

impl PostureState {
    /// All postures in canonical wire order.
    pub const ALL: [Self; 10] = [
        Self::Stand,
        Self::Sit,
        Self::Loaf,
        Self::CurledBall,
        Self::SideSprawl,
        Self::BellyUp,
        Self::CrouchEat,
        Self::CrouchStalk,
        Self::StretchBow,
        Self::ScratchUpright,
    ];

    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Stand => "Stand",
            Self::Sit => "Sit",
            Self::Loaf => "Loaf",
            Self::CurledBall => "CurledBall",
            Self::SideSprawl => "SideSprawl",
            Self::BellyUp => "BellyUp",
            Self::CrouchEat => "CrouchEat",
            Self::CrouchStalk => "CrouchStalk",
            Self::StretchBow => "StretchBow",
            Self::ScratchUpright => "ScratchUpright",
        }
    }

    /// Returns the compact `u8` identifier for persistence.
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::Stand => 0,
            Self::Sit => 1,
            Self::Loaf => 2,
            Self::CurledBall => 3,
            Self::SideSprawl => 4,
            Self::BellyUp => 5,
            Self::CrouchEat => 6,
            Self::CrouchStalk => 7,
            Self::StretchBow => 8,
            Self::ScratchUpright => 9,
        }
    }

    /// Decodes a posture from its `u8` identifier.
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::Stand),
            1 => Some(Self::Sit),
            2 => Some(Self::Loaf),
            3 => Some(Self::CurledBall),
            4 => Some(Self::SideSprawl),
            5 => Some(Self::BellyUp),
            6 => Some(Self::CrouchEat),
            7 => Some(Self::CrouchStalk),
            8 => Some(Self::StretchBow),
            9 => Some(Self::ScratchUpright),
            _ => None,
        }
    }
}

/// Feline sleep-cycle stage.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum SleepStage {
    #[default]
    Awake = 0,
    Drowsy = 1,
    LightNrem = 2,
    DeepRem = 3,
}

impl SleepStage {
    /// All sleep stages in canonical wire order.
    pub const ALL: [Self; 4] = [Self::Awake, Self::Drowsy, Self::LightNrem, Self::DeepRem];

    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Awake => "Awake",
            Self::Drowsy => "Drowsy",
            Self::LightNrem => "LightNrem",
            Self::DeepRem => "DeepRem",
        }
    }

    /// Returns the compact `u8` identifier for persistence.
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::Awake => 0,
            Self::Drowsy => 1,
            Self::LightNrem => 2,
            Self::DeepRem => 3,
        }
    }

    /// Decodes a sleep stage from its `u8` identifier.
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::Awake),
            1 => Some(Self::Drowsy),
            2 => Some(Self::LightNrem),
            3 => Some(Self::DeepRem),
            _ => None,
        }
    }
}

/// Short behavioral animation clip layered over the current posture.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum ActionClip {
    #[default]
    None,
    Sniff,
    ChewDry,
    LickWet,
    LapWater,
    PawTapWater,
    PawBury,
    GroomFace,
    Knead,
    HeadBunt,
    StretchWake,
    BatToy,
    GentlePawPush,
    CuriosityFreeze,
    OrientLook,
}

impl ActionClip {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::None => "None",
            Self::Sniff => "Sniff",
            Self::ChewDry => "ChewDry",
            Self::LickWet => "LickWet",
            Self::LapWater => "LapWater",
            Self::PawTapWater => "PawTapWater",
            Self::PawBury => "PawBury",
            Self::GroomFace => "GroomFace",
            Self::Knead => "Knead",
            Self::HeadBunt => "HeadBunt",
            Self::StretchWake => "StretchWake",
            Self::BatToy => "BatToy",
            Self::GentlePawPush => "GentlePawPush",
            Self::CuriosityFreeze => "CuriosityFreeze",
            Self::OrientLook => "OrientLook",
        }
    }
}

/// High-level autonomous behavioral intention chosen by the planner.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum IntentionKind {
    Sleep = 0,
    SunbeamNap = 1,
    Eat = 2,
    Drink = 3,
    Groom = 4,
    Patrol = 5,
    WindowWatch = 6,
    PlayStalk = 7,
    Zoomies = 8,
    SeekPlayer = 9,
    BegAtBowl = 10,
    ScratchPost = 11,
    Retreat = 12,
}

impl IntentionKind {
    /// All behavioral intentions in canonical wire order.
    pub const ALL: [Self; 13] = [
        Self::Sleep,
        Self::SunbeamNap,
        Self::Eat,
        Self::Drink,
        Self::Groom,
        Self::Patrol,
        Self::WindowWatch,
        Self::PlayStalk,
        Self::Zoomies,
        Self::SeekPlayer,
        Self::BegAtBowl,
        Self::ScratchPost,
        Self::Retreat,
    ];

    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Sleep => "Sleep",
            Self::SunbeamNap => "SunbeamNap",
            Self::Eat => "Eat",
            Self::Drink => "Drink",
            Self::Groom => "Groom",
            Self::Patrol => "Patrol",
            Self::WindowWatch => "WindowWatch",
            Self::PlayStalk => "PlayStalk",
            Self::Zoomies => "Zoomies",
            Self::SeekPlayer => "SeekPlayer",
            Self::BegAtBowl => "BegAtBowl",
            Self::ScratchPost => "ScratchPost",
            Self::Retreat => "Retreat",
        }
    }

    /// Returns the compact `u8` identifier for persistence.
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::Sleep => 0,
            Self::SunbeamNap => 1,
            Self::Eat => 2,
            Self::Drink => 3,
            Self::Groom => 4,
            Self::Patrol => 5,
            Self::WindowWatch => 6,
            Self::PlayStalk => 7,
            Self::Zoomies => 8,
            Self::SeekPlayer => 9,
            Self::BegAtBowl => 10,
            Self::ScratchPost => 11,
            Self::Retreat => 12,
        }
    }

    /// Decodes an intention from its `u8` identifier.
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::Sleep),
            1 => Some(Self::SunbeamNap),
            2 => Some(Self::Eat),
            3 => Some(Self::Drink),
            4 => Some(Self::Groom),
            5 => Some(Self::Patrol),
            6 => Some(Self::WindowWatch),
            7 => Some(Self::PlayStalk),
            8 => Some(Self::Zoomies),
            9 => Some(Self::SeekPlayer),
            10 => Some(Self::BegAtBowl),
            11 => Some(Self::ScratchPost),
            12 => Some(Self::Retreat),
            _ => None,
        }
    }
}

/// Eyelid blink animation style.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum BlinkMode {
    #[default]
    Normal,
    SlowBlink,
    RemFlutter,
}

impl BlinkMode {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Normal => "Normal",
            Self::SlowBlink => "SlowBlink",
            Self::RemFlutter => "RemFlutter",
        }
    }
}

/// Contents of the food bowl.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum FoodKind {
    #[default]
    None = 0,
    Wet = 1,
    DryKibble = 2,
    Treat = 3,
}

impl FoodKind {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::None => "None",
            Self::Wet => "Wet",
            Self::DryKibble => "DryKibble",
            Self::Treat => "Treat",
        }
    }

    /// Returns the compact `u8` identifier for persistence (`0=None, 1=Wet, 2=DryKibble, 3=Treat`).
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::None => 0,
            Self::Wet => 1,
            Self::DryKibble => 2,
            Self::Treat => 3,
        }
    }

    /// Decodes a food kind from its `u8` persistence identifier.
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::None),
            1 => Some(Self::Wet),
            2 => Some(Self::DryKibble),
            3 => Some(Self::Treat),
            _ => None,
        }
    }

    /// Decodes the `cat_serve_food` FFI code (`0=Wet, 1=DryKibble, 2=Treat`).
    #[must_use]
    pub const fn from_serve_u32(v: u32) -> Option<Self> {
        match v {
            0 => Some(Self::Wet),
            1 => Some(Self::DryKibble),
            2 => Some(Self::Treat),
            _ => None,
        }
    }
}

/// Room table lamp operating mode.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum LampMode {
    #[default]
    Auto = 0,
    ForceOn = 1,
    ForceOff = 2,
}

impl LampMode {
    /// Cycles through `Auto -> ForceOn -> ForceOff -> Auto`.
    #[must_use]
    pub const fn next(self) -> Self {
        match self {
            Self::Auto => Self::ForceOn,
            Self::ForceOn => Self::ForceOff,
            Self::ForceOff => Self::Auto,
        }
    }

    /// Returns the compact `u8` identifier for persistence.
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::Auto => 0,
            Self::ForceOn => 1,
            Self::ForceOff => 2,
        }
    }

    /// Decodes a lamp mode from its `u8` identifier.
    #[must_use]
    pub const fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::Auto),
            1 => Some(Self::ForceOn),
            2 => Some(Self::ForceOff),
            _ => None,
        }
    }
}

/// Anatomical petting target zone hit-tested by the pointer (`0=None`, `1..=10` anatomical zones).
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum PetZone {
    #[default]
    None = 0,
    Chin = 1,
    Cheek = 2,
    Forehead = 3,
    Back = 4,
    TailBase = 5,
    Belly = 6,
    Paws = 7,
    Ears = 8,
    NeckChest = 9,
    TailShaft = 10,
}

impl PetZone {
    /// All ten anatomical petting zones (excluding `None`).
    pub const ANATOMICAL: [Self; 10] = [
        Self::Chin,
        Self::Cheek,
        Self::Forehead,
        Self::Back,
        Self::TailBase,
        Self::Belly,
        Self::Paws,
        Self::Ears,
        Self::NeckChest,
        Self::TailShaft,
    ];

    /// Decodes a petting zone from its FFI `u32` code (`0..=10`), mapping unknown codes to `Self::None`.
    #[must_use]
    pub const fn from_u32(v: u32) -> Self {
        match v {
            1 => Self::Chin,
            2 => Self::Cheek,
            3 => Self::Forehead,
            4 => Self::Back,
            5 => Self::TailBase,
            6 => Self::Belly,
            7 => Self::Paws,
            8 => Self::Ears,
            9 => Self::NeckChest,
            10 => Self::TailShaft,
            _ => Self::None,
        }
    }

    /// Returns the canonical `u8` zone identifier (`0..=10`).
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        match self {
            Self::None => 0,
            Self::Chin => 1,
            Self::Cheek => 2,
            Self::Forehead => 3,
            Self::Back => 4,
            Self::TailBase => 5,
            Self::Belly => 6,
            Self::Paws => 7,
            Self::Ears => 8,
            Self::NeckChest => 9,
            Self::TailShaft => 10,
        }
    }
}

/// One-shot vocalization event emitted to the audio synthesizer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum VocalKind {
    #[default]
    None,
    TrillGreet,
    MeowSoft,
    MeowDemand,
    BirdChatter,
    YawnSqueak,
    HissSoft,
}

impl VocalKind {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::None => "None",
            Self::TrillGreet => "TrillGreet",
            Self::MeowSoft => "MeowSoft",
            Self::MeowDemand => "MeowDemand",
            Self::BirdChatter => "BirdChatter",
            Self::YawnSqueak => "YawnSqueak",
            Self::HissSoft => "HissSoft",
        }
    }
}

/// One-shot foley sound event emitted to the audio synthesizer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum FoleyKind {
    #[default]
    None,
    KibbleCrunch,
    WetLick,
    WaterLap,
    GroomLick,
    ScratchSisal,
    PawStep,
}

impl FoleyKind {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::None => "None",
            Self::KibbleCrunch => "KibbleCrunch",
            Self::WetLick => "WetLick",
            Self::WaterLap => "WaterLap",
            Self::GroomLick => "GroomLick",
            Self::ScratchSisal => "ScratchSisal",
            Self::PawStep => "PawStep",
        }
    }
}

/// Acoustic room surface tag paired with foley and paw-step audio events.
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub enum SurfaceKind {
    #[default]
    Wood = 0,
    WovenRug = 1,
    Ceramic = 2,
    Sisal = 3,
    Cardboard = 4,
    Cloth = 5,
}

impl SurfaceKind {
    /// Returns the wire string name for JSON snapshots.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Wood => "Wood",
            Self::WovenRug => "WovenRug",
            Self::Ceramic => "Ceramic",
            Self::Sisal => "Sisal",
            Self::Cardboard => "Cardboard",
            Self::Cloth => "Cloth",
        }
    }
}

/// Tagged audio event kind stored inside the 8-slot audio event ring buffer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum AudioEventKind {
    Vocal(VocalKind),
    Foley(FoleyKind),
}

impl Default for AudioEventKind {
    fn default() -> Self {
        Self::Vocal(VocalKind::None)
    }
}

impl AudioEventKind {
    /// Returns the wire string name for this vocal or foley event.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Vocal(v) => v.as_str(),
            Self::Foley(f) => f.as_str(),
        }
    }

    /// Returns `"vocal"` or `"foley"` for audio router dispatch.
    #[must_use]
    pub const fn category_str(self) -> &'static str {
        match self {
            Self::Vocal(_) => "vocal",
            Self::Foley(_) => "foley",
        }
    }
}

/// Maximum number of sequenced audio events retained in the rolling `AudioSnapshot` ring buffer.
pub const MAX_AUDIO_EVENTS: usize = 8;

/// Single sequenced vocal or foley audio event emitted without loss.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct AudioEvent {
    pub seq: u32,
    pub kind: AudioEventKind,
    pub surface: SurfaceKind,
    pub intensity: f32,
    pub pitch_mul: f32,
}

impl Default for AudioEvent {
    fn default() -> Self {
        Self {
            seq: 0,
            kind: AudioEventKind::default(),
            surface: SurfaceKind::Wood,
            intensity: 0.0,
            pitch_mul: 1.0,
        }
    }
}

/// Maximum number of active decaying fur-deflection strokes kept per frame.
pub const MAX_FUR_STROKES: usize = 16;

/// Active tactile fur-deflection impulse produced by petting or brushing.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct FurStroke {
    pub zone: u8,
    pub dx: f32,
    pub dy: f32,
    pub strength: f32,
    pub age_secs: f32,
}

/// Per-frame pointer, 3D gaze target, petting direction, and toy stimuli supplied from the frontend.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SensoryInput {
    pub pointer_x: f32,
    pub pointer_y: f32,
    pub pointer_speed: f32,
    pub pointer_valid: bool,
    pub pointer_3d: Option<[f32; 3]>,
    pub petting: bool,
    pub pet_zone: PetZone,
    pub pet_dir_dot: f32,
    pub toy_active: bool,
    pub toy_x: f32,
    pub toy_y: f32,
    pub toy_speed: f32,
}

impl Default for SensoryInput {
    fn default() -> Self {
        Self {
            pointer_x: 0.0,
            pointer_y: 0.0,
            pointer_speed: 0.0,
            pointer_valid: false,
            pointer_3d: None,
            petting: false,
            pet_zone: PetZone::None,
            pet_dir_dot: 1.0,
            toy_active: false,
            toy_x: 0.0,
            toy_y: 0.0,
            toy_speed: 0.0,
        }
    }
}

/// Circadian clock, solar sunbeam geometry, and lighting snapshot.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct TimeSnapshot {
    pub local_hour: f32,
    pub sun_elevation_deg: f32,
    pub sunbeam_x: f32,
    pub sunbeam_y: f32,
    pub sunbeam_w: f32,
    pub sunbeam_h: f32,
    pub sunbeam_warmth: f32,
    pub ambient_lux: f32,
    pub lamp_on: bool,
    pub target_fps: u32,
    pub days_together: u32,
}

/// Wire snapshot describing the active breed's identity, coat, morphology, and voice/gait traits.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BreedSnapshot {
    pub id: BreedArchetypeId,
    pub name: &'static str,
    pub short_tagline: &'static str,
    pub coat_pattern: CoatPattern,
    pub primary_rgb: [u8; 3],
    pub secondary_rgb: [u8; 3],
    pub belly_rgb: [u8; 3],
    pub eye_rgb: [u8; 3],
    pub eye_rgb_right: [u8; 3],
    pub nose_rgb: [u8; 3],
    pub white_spotting: f32,
    pub colorpoint: f32,
    pub agouti_sheen: f32,
    pub head_roundness: f32,
    pub ear_scale: f32,
    pub body_stockiness: f32,
    pub fur_plushness: f32,
    pub gait_speed_mul: f32,
    pub voice_pitch_mul: f32,
    pub voice_breathiness: f32,
    pub purr_hz: f32,
    pub lap_flop_tendency: f32,
    pub personal_space: f32,
    pub grooming_freq_mul: f32,
}

impl BreedSnapshot {
    /// Builds a breed wire snapshot from a behavior profile and visual genome.
    #[must_use]
    pub const fn from_profile_and_genome(
        profile: &BreedBehaviorProfile,
        genome: &CatVisualGenome,
    ) -> Self {
        Self {
            id: profile.id,
            name: profile.name,
            short_tagline: profile.short_tagline,
            coat_pattern: genome.coat_pattern,
            primary_rgb: genome.primary_rgb,
            secondary_rgb: genome.secondary_rgb,
            belly_rgb: genome.belly_rgb,
            eye_rgb: genome.eye_rgb,
            eye_rgb_right: genome.eye_rgb_right,
            nose_rgb: genome.nose_rgb,
            white_spotting: genome.white_spotting,
            colorpoint: genome.colorpoint,
            agouti_sheen: genome.agouti_sheen,
            head_roundness: genome.head_roundness,
            ear_scale: genome.ear_scale,
            body_stockiness: genome.body_stockiness,
            fur_plushness: genome.fur_plushness,
            gait_speed_mul: profile.gait_speed_mul,
            voice_pitch_mul: profile.voice_pitch_mul,
            voice_breathiness: profile.voice_breathiness,
            purr_hz: profile.purr_hz,
            lap_flop_tendency: profile.lap_flop_tendency,
            personal_space: profile.personal_space,
            grooming_freq_mul: profile.grooming_freq_mul,
        }
    }
}

/// Full visual pose, facial expression, pre-move telegraphing, and micro-motion state of the cat.
#[derive(Debug, Clone, PartialEq)]
pub struct CatVisualSnapshot {
    pub x: f32,
    pub y: f32,
    pub facing_right: bool,
    pub vx: f32,
    pub vy: f32,
    pub anchor: RoomAnchorId,
    pub posture: PostureState,
    pub sleep_stage: SleepStage,
    pub action: ActionClip,
    pub intention: IntentionKind,
    pub pupil_dilation: f32,
    pub eyelid_open: f32,
    pub blink_mode: BlinkMode,
    pub gaze_x: f32,
    pub gaze_y: f32,
    pub ear_left_angle: f32,
    pub ear_right_angle: f32,
    pub ear_flatten: f32,
    pub whisker_spread: f32,
    pub tail_elevation: f32,
    pub tail_sway: f32,
    pub tail_curl: f32,
    pub tail_puff: f32,
    pub breathing_phase: f32,
    pub breathing_bpm: f32,
    pub rem_twitch: f32,
    pub back_skin_ripple: f32,
    pub coat_gloss: f32,
    pub body_tension: f32,
    pub overstim_stage: u8,
    pub fur_strokes: Vec<FurStroke>,
    pub eye_yaw: f32,
    pub eye_pitch: f32,
    pub head_yaw: f32,
    pub head_pitch: f32,
    pub head_roll: f32,
    pub ear_l_yaw: f32,
    pub ear_l_pitch: f32,
    pub ear_r_yaw: f32,
    pub ear_r_pitch: f32,
    pub eyelid_up_l: f32,
    pub eyelid_up_r: f32,
    pub eyelid_lo_l: f32,
    pub eyelid_lo_r: f32,
    pub tail_hook: f32,
    pub tail_tip_flick: f32,
    pub tail_tuck: f32,
    pub breath_expand: f32,
    pub jaw_open: f32,
    pub skin_ripple: f32,
    pub target_x: f32,
    pub target_y: f32,
    pub look_target_x: f32,
    pub look_target_y: f32,
    pub telegraph_s: f32,
    pub move_speed: f32,
    pub action_phase: f32,
    pub sulk_timer_s: f32,
    pub welcome_home_active: bool,
}

/// Internal homeostatic drives, affective valence/arousal, and bond state.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct DrivesSnapshot {
    pub hunger: f32,
    pub thirst: f32,
    pub sleep_pressure: f32,
    pub predatory_energy: f32,
    pub social_need: f32,
    pub grooming_need: f32,
    pub stimulation_load: f32,
    pub valence: f32,
    pub arousal: f32,
    pub trust: f32,
    pub affection: f32,
}

/// Room stations, bowl states, fountain activity, and toy position.
// ALLOW-GATE: RoomSnapshot mirrors the four boolean wire fields in the JSON snapshot contract.
#[allow(clippy::struct_excessive_bools)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct RoomSnapshot {
    pub food_kind: FoodKind,
    pub food_fill: f32,
    pub food_freshness: f32,
    pub bowl_shallow: bool,
    pub water_fill: f32,
    pub water_separated: bool,
    pub fountain_active: bool,
    pub toy_active: bool,
    pub toy_x: f32,
    pub toy_y: f32,
    pub tray_tidy: f32,
}

/// Continuous purr/breathing parameters, legacy scalar slots, and 8-slot rolling `AudioEvent` ring buffer.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct AudioSnapshot {
    pub purr_intensity: f32,
    pub solicitation_weight: f32,
    pub breathing_phase: f32,
    pub vocal_event: VocalKind,
    pub vocal_seq: u32,
    pub foley_event: FoleyKind,
    pub foley_seq: u32,
    pub audio_events: [AudioEvent; MAX_AUDIO_EVENTS],
    pub audio_event_count: u8,
}

impl AudioSnapshot {
    /// Returns the active slice of buffered audio events in ascending monotonic `seq` order.
    #[must_use]
    pub fn active_audio_events(&self) -> &[AudioEvent] {
        let len = usize::from(self.audio_event_count).min(MAX_AUDIO_EVENTS);
        self.audio_events.get(..len).unwrap_or(&[])
    }
}

/// Human-readable status, offline recap, and overstimulation warning cues.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct RecapSnapshot {
    pub status_line: String,
    pub offline_summary: String,
    pub warning_cue: String,
}

/// Complete per-frame simulation snapshot serialized across the WASM boundary.
#[derive(Debug, Clone, PartialEq)]
pub struct FrameSnapshot {
    pub time: TimeSnapshot,
    pub breed: BreedSnapshot,
    pub cat: CatVisualSnapshot,
    pub drives: DrivesSnapshot,
    pub room: RoomSnapshot,
    pub audio: AudioSnapshot,
    pub recap: RecapSnapshot,
}

/// Deterministic `SplitMix64` pseudorandom number generator shared across `cat-core`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Rng64 {
    state: u64,
}

impl Rng64 {
    /// Creates a new generator initialized with `seed`.
    #[must_use]
    pub const fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    /// Returns the internal 64-bit state for deterministic save/restore.
    #[must_use]
    pub const fn state(self) -> u64 {
        self.state
    }

    /// Advances the generator and returns the next 64-bit pseudorandom value.
    pub const fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    /// Advances the generator and returns a uniform `f32` in `[0.0, 1.0)`.
    pub fn next_f32(&mut self) -> f32 {
        let [b0, b1, b2, ..] = (self.next_u64() >> 41).to_le_bytes();
        let mantissa = u32::from_le_bytes([b0, b1, b2, 0]);
        f32::from_bits(0x3f80_0000 | mantissa) - 1.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn breed_archetype_round_trips_all_eight_variants() {
        assert_eq!(BreedArchetypeId::CANONICAL.len(), 9);
        assert_eq!(BreedArchetypeId::ALL.len(), 14);
        for (idx, breed) in BreedArchetypeId::ALL.into_iter().enumerate() {
            let expected_u8 = u8::try_from(idx).expect("14 breeds fit in u8");
            let expected_u32 = u32::from(expected_u8);
            assert_eq!(breed.as_u8(), expected_u8);
            assert_eq!(BreedArchetypeId::from_u8(expected_u8), Some(breed));
            assert_eq!(BreedArchetypeId::from_u32(expected_u32), Some(breed));
        }
        assert_eq!(
            BreedArchetypeId::from_legacy_v1_u8(0),
            Some(BreedArchetypeId::OrangeMackerelTabby)
        );
        assert_eq!(
            BreedArchetypeId::from_legacy_v1_u8(7),
            Some(BreedArchetypeId::BritishShorthair)
        );
        assert_eq!(BreedArchetypeId::from_legacy_v1_u8(8), None);
        assert_eq!(BreedArchetypeId::from_u8(14), None);
        assert_eq!(BreedArchetypeId::from_u32(14), None);
        assert_eq!(BreedArchetypeId::from_u32(u32::MAX), None);
    }

    #[test]
    fn wire_u8_enums_round_trip_and_reject_out_of_range() {
        let anchor_names = [
            "SunbeamRug",
            "WindowPerch",
            "Armchair",
            "FoodMat",
            "WaterStation",
            "ScratchPost",
            "CardboardBox",
            "RoomCenter",
            "TidyCorner",
        ];
        for (idx, (anchor, expected_name)) in
            RoomAnchorId::ALL.into_iter().zip(anchor_names).enumerate()
        {
            let id = u8::try_from(idx).expect("anchor count fits in u8");
            assert_eq!(anchor.as_u8(), id);
            assert_eq!(RoomAnchorId::from_u8(id), Some(anchor));
            assert_eq!(anchor.as_str(), expected_name);
        }
        assert_eq!(RoomAnchorId::from_u8(9), None);

        let posture_names = [
            "Stand",
            "Sit",
            "Loaf",
            "CurledBall",
            "SideSprawl",
            "BellyUp",
            "CrouchEat",
            "CrouchStalk",
            "StretchBow",
            "ScratchUpright",
        ];
        for (idx, (posture, expected_name)) in
            PostureState::ALL.into_iter().zip(posture_names).enumerate()
        {
            let id = u8::try_from(idx).expect("posture count fits in u8");
            assert_eq!(posture.as_u8(), id);
            assert_eq!(PostureState::from_u8(id), Some(posture));
            assert_eq!(posture.as_str(), expected_name);
        }
        assert_eq!(PostureState::from_u8(10), None);

        let stage_names = ["Awake", "Drowsy", "LightNrem", "DeepRem"];
        for (idx, (stage, expected_name)) in
            SleepStage::ALL.into_iter().zip(stage_names).enumerate()
        {
            let id = u8::try_from(idx).expect("sleep stage count fits in u8");
            assert_eq!(stage.as_u8(), id);
            assert_eq!(SleepStage::from_u8(id), Some(stage));
            assert_eq!(stage.as_str(), expected_name);
        }
        assert_eq!(SleepStage::from_u8(4), None);

        let intention_names = [
            "Sleep",
            "SunbeamNap",
            "Eat",
            "Drink",
            "Groom",
            "Patrol",
            "WindowWatch",
            "PlayStalk",
            "Zoomies",
            "SeekPlayer",
            "BegAtBowl",
            "ScratchPost",
            "Retreat",
        ];
        for (idx, (intention, expected_name)) in IntentionKind::ALL
            .into_iter()
            .zip(intention_names)
            .enumerate()
        {
            let id = u8::try_from(idx).expect("intention count fits in u8");
            assert_eq!(intention.as_u8(), id);
            assert_eq!(IntentionKind::from_u8(id), Some(intention));
            assert_eq!(intention.as_str(), expected_name);
        }
        assert_eq!(IntentionKind::from_u8(13), None);
    }

    #[test]
    fn food_kind_lamp_mode_and_pet_zone_match_wire_contract() {
        assert_eq!(FoodKind::from_u8(0), Some(FoodKind::None));
        assert_eq!(FoodKind::from_u8(1), Some(FoodKind::Wet));
        assert_eq!(FoodKind::from_u8(2), Some(FoodKind::DryKibble));
        assert_eq!(FoodKind::from_u8(3), Some(FoodKind::Treat));
        assert_eq!(FoodKind::from_u8(4), None);
        assert_eq!(FoodKind::from_serve_u32(0), Some(FoodKind::Wet));
        assert_eq!(FoodKind::from_serve_u32(1), Some(FoodKind::DryKibble));
        assert_eq!(FoodKind::from_serve_u32(2), Some(FoodKind::Treat));
        assert_eq!(FoodKind::from_serve_u32(3), None);
        assert_eq!(FoodKind::Treat.as_str(), "Treat");

        assert_eq!(LampMode::Auto.next(), LampMode::ForceOn);
        assert_eq!(LampMode::ForceOn.next(), LampMode::ForceOff);
        assert_eq!(LampMode::ForceOff.next(), LampMode::Auto);
        for mode in [LampMode::Auto, LampMode::ForceOn, LampMode::ForceOff] {
            assert_eq!(LampMode::from_u8(mode.as_u8()), Some(mode));
        }
        assert_eq!(LampMode::from_u8(3), None);

        let expected_zones = [
            PetZone::None,
            PetZone::Chin,
            PetZone::Cheek,
            PetZone::Forehead,
            PetZone::Back,
            PetZone::TailBase,
            PetZone::Belly,
            PetZone::Paws,
            PetZone::Ears,
            PetZone::NeckChest,
            PetZone::TailShaft,
        ];
        for (idx, zone) in expected_zones.into_iter().enumerate() {
            let code = u8::try_from(idx).expect("11 pet zones fit in u8");
            assert_eq!(zone.as_u8(), code);
            assert_eq!(PetZone::from_u32(u32::from(code)), zone);
        }
        assert_eq!(PetZone::from_u32(11), PetZone::None);
        assert_eq!(PetZone::from_u32(999), PetZone::None);
    }

    #[test]
    fn string_wire_enums_match_schema_names() {
        assert_eq!(CoatPattern::MackerelTabby.as_str(), "MackerelTabby");
        assert_eq!(CoatPattern::Colorpoint.as_str(), "Colorpoint");
        assert_eq!(CoatPattern::SolidPlush.as_str(), "SolidPlush");
        assert_eq!(CoatPattern::BicolorColorpoint.as_str(), "BicolorColorpoint");
        assert_eq!(QuirkTag::SunbeamChaser.as_str(), "SunbeamChaser");
        assert_eq!(QuirkTag::QuietCompanion.as_str(), "QuietCompanion");
        assert_eq!(QuirkTag::LapMelter.as_str(), "LapMelter");
        assert_eq!(ActionClip::None.as_str(), "None");
        assert_eq!(ActionClip::GentlePawPush.as_str(), "GentlePawPush");
        assert_eq!(ActionClip::CuriosityFreeze.as_str(), "CuriosityFreeze");
        assert_eq!(ActionClip::OrientLook.as_str(), "OrientLook");
        assert_eq!(BlinkMode::Normal.as_str(), "Normal");
        assert_eq!(BlinkMode::SlowBlink.as_str(), "SlowBlink");
        assert_eq!(BlinkMode::RemFlutter.as_str(), "RemFlutter");
        assert_eq!(VocalKind::TrillGreet.as_str(), "TrillGreet");
        assert_eq!(VocalKind::HissSoft.as_str(), "HissSoft");
        assert_eq!(FoleyKind::KibbleCrunch.as_str(), "KibbleCrunch");
        assert_eq!(FoleyKind::PawStep.as_str(), "PawStep");
        assert_eq!(SurfaceKind::WovenRug.as_str(), "WovenRug");
        assert_eq!(
            AudioEventKind::Vocal(VocalKind::TrillGreet).category_str(),
            "vocal"
        );
        assert_eq!(
            AudioEventKind::Foley(FoleyKind::PawStep).category_str(),
            "foley"
        );
        assert_eq!(MAX_FUR_STROKES, 16);
        assert_eq!(MAX_AUDIO_EVENTS, 8);
    }

    #[test]
    fn rng64_is_deterministic_resumable_and_stays_in_unit_interval() {
        let mut a = Rng64::new(42);
        let mut b = Rng64::new(42);
        let mut min_val = 1.0_f32;
        let mut max_val = 0.0_f32;

        for _ in 0..4096 {
            let va = a.next_u64();
            let vb = b.next_u64();
            assert_eq!(va, vb);

            let fa = a.next_f32();
            let fb = b.next_f32();
            assert_eq!(fa.to_bits(), fb.to_bits());
            assert!((0.0..1.0).contains(&fa), "out of [0, 1): {fa}");
            min_val = min_val.min(fa);
            max_val = max_val.max(fa);
        }

        assert!(min_val < 0.01, "rng min unexpectedly high: {min_val}");
        assert!(max_val > 0.99, "rng max unexpectedly low: {max_val}");

        let saved_state = a.state();
        let mut restored = Rng64::new(saved_state);
        for _ in 0..64 {
            assert_eq!(a.next_u64(), restored.next_u64());
        }
    }

    #[test]
    fn breed_snapshot_copies_profile_and_genome_fields() {
        let profile = BreedBehaviorProfile {
            id: BreedArchetypeId::Siamese,
            name: "Siamese",
            short_tagline: "Vocal shadow with cerulean eyes",
            quirks: [
                QuirkTag::ChattyGreeter,
                QuirkTag::VelcroShadow,
                QuirkTag::PerchKing,
            ],
            neuroticism: 0.45,
            extraversion: 0.90,
            dominance: 0.60,
            impulsiveness: 0.65,
            agreeableness: 0.80,
            vocal_chattiness: 0.95,
            thermal_sunbeam: 0.85,
            water_curiosity: 0.50,
            perch_elevation: 0.85,
            gait_speed_mul: 1.25,
            voice_pitch_mul: 1.12,
            voice_breathiness: 0.25,
            purr_hz: 26.8,
            init_trust: 0.36,
            trust_gain_mul: 1.15,
            belly_trust_gate: 0.72,
            overstim_rate_mul: 0.92,
            lap_flop_tendency: 0.75,
            personal_space: 0.12,
            grooming_freq_mul: 0.95,
        };
        let genome = CatVisualGenome {
            coat_pattern: CoatPattern::Colorpoint,
            primary_rgb: [232, 222, 205],
            secondary_rgb: [66, 52, 44],
            belly_rgb: [244, 238, 226],
            eye_rgb: [76, 152, 228],
            eye_rgb_right: [76, 152, 228],
            nose_rgb: [72, 56, 50],
            white_spotting: 0.0,
            colorpoint: 0.95,
            agouti_sheen: 0.25,
            head_roundness: 0.22,
            ear_scale: 1.25,
            body_stockiness: 0.30,
            fur_plushness: 0.28,
        };
        let snap = BreedSnapshot::from_profile_and_genome(&profile, &genome);
        assert_eq!(snap.id, BreedArchetypeId::Siamese);
        assert_eq!(snap.name, "Siamese");
        assert_eq!(snap.coat_pattern, CoatPattern::Colorpoint);
        assert_eq!(snap.eye_rgb, [76, 152, 228]);
        assert_eq!(snap.eye_rgb_right, [76, 152, 228]);
        assert!((snap.ear_scale - 1.25).abs() < f32::EPSILON);
        assert!((snap.gait_speed_mul - 1.25).abs() < f32::EPSILON);
    }
}
