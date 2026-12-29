use std::collections::BTreeSet;

use cat_core::CatSimulation;
use cat_core::save::{SAVE_MAGIC, SaveError};
use cat_core::types::{
    BreedArchetypeId, FoodKind, FrameSnapshot, IntentionKind, PetZone, RoomAnchorId, SleepStage,
};

const BASE_UTC_MS: u64 = 1_767_000_000_000;
const SECS_PER_HOUR: u64 = 3_600;
const SECS_PER_DAY: u64 = 86_400;
const MS_PER_SEC: u64 = 1_000;

fn assert_snapshot_sane(snap: &FrameSnapshot, context: &str) {
    let d = snap.drives;
    let unit_drives = [
        ("hunger", d.hunger),
        ("thirst", d.thirst),
        ("sleep_pressure", d.sleep_pressure),
        ("predatory_energy", d.predatory_energy),
        ("social_need", d.social_need),
        ("grooming_need", d.grooming_need),
        ("stimulation_load", d.stimulation_load),
        ("arousal", d.arousal),
        ("trust", d.trust),
        ("affection", d.affection),
    ];
    for (name, val) in unit_drives {
        assert!(
            val.is_finite() && (0.0..=1.0).contains(&val),
            "{context}: drive {name} out of [0, 1]: {val}"
        );
    }
    assert!(
        d.valence.is_finite() && (-1.0..=1.0).contains(&d.valence),
        "{context}: valence out of [-1, 1]: {}",
        d.valence
    );

    let c = &snap.cat;
    assert!(
        c.x.is_finite() && (0.0..=1.0).contains(&c.x),
        "{context}: cat.x out of bounds: {}",
        c.x
    );
    assert!(
        c.y.is_finite() && (0.0..=1.0).contains(&c.y),
        "{context}: cat.y out of bounds: {}",
        c.y
    );
    assert!(
        c.vx.is_finite() && c.vy.is_finite(),
        "{context}: non-finite velocity"
    );
    assert!(
        c.pupil_dilation.is_finite() && (0.0..=1.0).contains(&c.pupil_dilation),
        "{context}: invalid pupil_dilation {}",
        c.pupil_dilation
    );
    assert!(
        c.eyelid_open.is_finite() && (0.0..=1.0).contains(&c.eyelid_open),
        "{context}: invalid eyelid_open {}",
        c.eyelid_open
    );
    assert!(
        c.breathing_bpm.is_finite() && (12.0..=52.0).contains(&c.breathing_bpm),
        "{context}: invalid breathing_bpm {}",
        c.breathing_bpm
    );
    assert!(
        c.coat_gloss.is_finite() && (0.0..=1.0).contains(&c.coat_gloss),
        "{context}: invalid coat_gloss {}",
        c.coat_gloss
    );
    assert!(
        c.body_tension.is_finite() && (0.0..=1.0).contains(&c.body_tension),
        "{context}: invalid body_tension {}",
        c.body_tension
    );

    let t = snap.time;
    assert!(
        t.local_hour.is_finite() && (0.0..24.0).contains(&t.local_hour),
        "{context}: invalid local_hour {}",
        t.local_hour
    );
    assert!(
        t.sunbeam_warmth.is_finite() && (0.0..=1.0).contains(&t.sunbeam_warmth),
        "{context}: invalid sunbeam_warmth {}",
        t.sunbeam_warmth
    );
    assert!(
        t.ambient_lux.is_finite() && (0.0..=1.0).contains(&t.ambient_lux),
        "{context}: invalid ambient_lux {}",
        t.ambient_lux
    );

    let a = snap.audio;
    assert!(
        a.purr_intensity.is_finite() && (0.0..=1.0).contains(&a.purr_intensity),
        "{context}: invalid purr_intensity {}",
        a.purr_intensity
    );
    assert!(
        a.solicitation_weight.is_finite() && (0.0..=1.0).contains(&a.solicitation_weight),
        "{context}: invalid solicitation_weight {}",
        a.solicitation_weight
    );
    assert!(
        a.breathing_phase.is_finite() && (0.0..=1.0).contains(&a.breathing_phase),
        "{context}: invalid breathing_phase {}",
        a.breathing_phase
    );
}

fn run_30_day_schedule(
    breed: BreedArchetypeId,
    seed: u64,
) -> (
    CatSimulation,
    BTreeSet<IntentionKind>,
    BTreeSet<RoomAnchorId>,
) {
    let mut sim = CatSimulation::new(breed, BASE_UTC_MS, -480, seed);
    let mut now_ms = BASE_UTC_MS;
    let mut seen_intentions = BTreeSet::new();
    let mut seen_anchors = BTreeSet::new();

    for day in 0_u64..30 {
        let meal = if day % 2 == 0 {
            FoodKind::Wet
        } else {
            FoodKind::DryKibble
        };
        sim.serve_food(meal);
        if day % 2 == 0 {
            sim.refresh_water();
            sim.tidy_tray();
        }
        if day % 3 == 0 {
            sim.slow_blink();
        }
        if day % 5 == 0 {
            sim.brush_stroke();
        }

        for step in 0_u64..40 {
            now_ms = now_ms.saturating_add(200);
            if step < 15 {
                let cx = sim.snapshot().cat.x;
                let cy = sim.snapshot().cat.y;
                sim.set_pointer(cx, cy, 0.25, true, PetZone::Chin);
            } else {
                sim.set_pointer(0.5, 0.5, 0.0, false, PetZone::None);
            }
            sim.tick(0.2, now_ms);
            seen_intentions.insert(sim.snapshot().cat.intention);
            seen_anchors.insert(sim.snapshot().cat.anchor);
        }

        assert_snapshot_sane(sim.snapshot(), "post-live-burst");

        sim.advance_offline_secs(SECS_PER_DAY);
        now_ms = now_ms.saturating_add(SECS_PER_DAY * MS_PER_SEC);
        assert_snapshot_sane(sim.snapshot(), "post-24h-offline");
        seen_intentions.insert(sim.snapshot().cat.intention);
        seen_anchors.insert(sim.snapshot().cat.anchor);
    }

    (sim, seen_intentions, seen_anchors)
}

#[test]
fn soak_30_days_bounded_deterministic_and_free_of_lockups() {
    let configs = [
        (BreedArchetypeId::OrangeMackerelTabby, 101_u64),
        (BreedArchetypeId::Siamese, 202_u64),
        (BreedArchetypeId::BritishShorthair, 303_u64),
    ];

    for (breed, seed) in configs {
        let (sim, intentions, anchors) = run_30_day_schedule(breed, seed);
        assert!(
            sim.snapshot().time.days_together >= 31,
            "30-day soak for {breed:?} must reach >= 31 days together, got {}",
            sim.snapshot().time.days_together
        );
        assert!(
            intentions.len() >= 3,
            "cat {breed:?} locked up into too few intentions over 30 days: {intentions:?}"
        );
        assert!(
            anchors.len() >= 2,
            "cat {breed:?} locked up into too few anchors over 30 days: {anchors:?}"
        );
        assert!(
            !sim.snapshot().recap.offline_summary.is_empty(),
            "30-day soak must leave a non-empty offline summary"
        );
    }

    let (run_a, _, _) = run_30_day_schedule(BreedArchetypeId::ClassicBrownTabby, 777);
    let (run_b, _, _) = run_30_day_schedule(BreedArchetypeId::ClassicBrownTabby, 777);
    assert_eq!(
        run_a.snapshot_json(),
        run_b.snapshot_json(),
        "30-day soak must be strictly deterministic for identical seeds"
    );
    assert_eq!(
        run_a.export_save_bytes(),
        run_b.export_save_bytes(),
        "30-day soak binary save output must be bit-identical for identical seeds"
    );
}

#[test]
fn soak_30_days_sleep_hours_stay_within_feline_ethology_range() {
    let cases = [
        (BreedArchetypeId::OrangeMackerelTabby, 11_u64),
        (BreedArchetypeId::ClassicBrownTabby, 22_u64),
        (BreedArchetypeId::Siamese, 33_u64),
        (BreedArchetypeId::BritishShorthair, 44_u64),
    ];

    let mut total_avg_sleep = 0.0_f64;

    for (breed, seed) in cases {
        let mut sim = CatSimulation::new(breed, BASE_UTC_MS, 0, seed);
        let mut sleep_hours = 0_u32;
        let mut seen_intentions = BTreeSet::new();
        let total_days = 30_u32;
        let total_hours = total_days * 24;

        for hour_idx in 0..total_hours {
            let hour_of_day = hour_idx % 24;
            if hour_of_day == 7 || hour_of_day == 19 {
                sim.serve_food(FoodKind::DryKibble);
            }
            if hour_of_day == 8 {
                sim.refresh_water();
                sim.tidy_tray();
            }

            sim.advance_offline_secs(SECS_PER_HOUR);
            let snap = sim.snapshot();
            assert_snapshot_sane(snap, "30-day-hourly-sleep-soak");
            seen_intentions.insert(snap.cat.intention);

            let resting = matches!(
                snap.cat.intention,
                IntentionKind::Sleep | IntentionKind::SunbeamNap
            ) || matches!(
                snap.cat.sleep_stage,
                SleepStage::LightNrem | SleepStage::DeepRem
            );
            if resting {
                sleep_hours += 1;
            }
        }

        let avg_sleep_hours = f64::from(sleep_hours) / f64::from(total_days);
        let max_breed_sleep = if breed == BreedArchetypeId::BritishShorthair {
            18.0
        } else {
            17.0
        };
        assert!(
            (10.0..=max_breed_sleep).contains(&avg_sleep_hours),
            "breed {breed:?} averaged {avg_sleep_hours:.2}h sleep/day over 30 days, expected realistic feline range"
        );
        assert!(
            seen_intentions.len() >= 4,
            "breed {breed:?} exhibited too few intentions over 30 days: {seen_intentions:?}"
        );
        total_avg_sleep += avg_sleep_hours;
    }

    let fleet_avg_sleep = total_avg_sleep / 4.0;
    assert!(
        (11.0..=16.5).contains(&fleet_avg_sleep),
        "multi-breed average sleep {fleet_avg_sleep:.2}h/day fell outside 11.0..=16.5h/day"
    );
}

#[test]
fn zero_guilt_five_day_absence_engages_safety_floor_and_warm_summary() {
    let five_days_secs = 5 * SECS_PER_DAY;

    let mut direct_sim = CatSimulation::new(BreedArchetypeId::RussianBlue, BASE_UTC_MS, -480, 505);
    direct_sim.serve_food(FoodKind::None);
    direct_sim.advance_offline_secs(five_days_secs);

    let direct_snap = direct_sim.snapshot();
    assert_snapshot_sane(direct_snap, "direct-5day-zero-guilt");
    assert!(
        direct_snap.drives.hunger <= 0.72,
        "hunger must respect zero-guilt cap <= 0.72, got {}",
        direct_snap.drives.hunger
    );
    assert!(
        direct_snap.drives.thirst <= 0.65,
        "thirst must respect zero-guilt cap <= 0.65, got {}",
        direct_snap.drives.thirst
    );
    assert!(
        direct_snap.drives.trust >= 0.15,
        "trust must respect zero-guilt floor >= 0.15, got {}",
        direct_snap.drives.trust
    );
    assert!(
        direct_snap.drives.valence >= -0.20,
        "valence must respect zero-guilt floor >= -0.20, got {}",
        direct_snap.drives.valence
    );
    assert!(
        direct_snap.time.days_together >= 6,
        "5 days away should advance days_together to >= 6, got {}",
        direct_snap.time.days_together
    );
    assert!(
        direct_snap.recap.offline_summary.contains("Welcome back"),
        "5-day absence must show warm welcome-back line, got: {}",
        direct_snap.recap.offline_summary
    );

    let mut saved_sim = CatSimulation::new(BreedArchetypeId::Calico, BASE_UTC_MS, -480, 606);
    saved_sim.serve_food(FoodKind::None);
    let save_bytes = saved_sim.export_save_bytes();
    let five_days_later_ms = BASE_UTC_MS + five_days_secs * MS_PER_SEC;
    let restored = CatSimulation::import_save_bytes(&save_bytes, five_days_later_ms)
        .expect("5-day offline save restore must succeed");

    let restored_snap = restored.snapshot();
    assert_snapshot_sane(restored_snap, "restored-5day-zero-guilt");
    assert!(
        restored_snap.drives.hunger <= 0.72,
        "restored hunger exceeded zero-guilt cap: {}",
        restored_snap.drives.hunger
    );
    assert!(
        restored_snap.drives.thirst <= 0.65,
        "restored thirst exceeded zero-guilt cap: {}",
        restored_snap.drives.thirst
    );
    assert!(
        restored_snap.drives.trust >= 0.15,
        "restored trust fell below zero-guilt floor: {}",
        restored_snap.drives.trust
    );
    assert!(
        restored_snap.recap.offline_summary.contains("Welcome back"),
        "restored 5-day save must show warm welcome-back line, got: {}",
        restored_snap.recap.offline_summary
    );
}

#[derive(Debug, Default)]
struct BreedMetrics {
    vocalizations: u32,
    live_active_ticks: u32,
    circadian_active_hours: u32,
    circadian_sleep_hours: u32,
}

fn measure_breed_schedule(breed: BreedArchetypeId, seed: u64) -> BreedMetrics {
    let mut sim = CatSimulation::new(breed, BASE_UTC_MS, 0, seed);
    let mut now_ms = BASE_UTC_MS;
    let mut metrics = BreedMetrics::default();

    for hour_idx in 0_u32..120 {
        let hour_of_day = hour_idx % 24;
        if hour_of_day == 7 || hour_of_day == 19 {
            sim.serve_food(FoodKind::DryKibble);
        }
        if hour_of_day == 8 {
            sim.refresh_water();
            sim.tidy_tray();
        }
        sim.advance_offline_secs(SECS_PER_HOUR);
        let snap = sim.snapshot();
        if matches!(
            snap.cat.intention,
            IntentionKind::Sleep | IntentionKind::SunbeamNap
        ) {
            metrics.circadian_sleep_hours += 1;
        } else {
            metrics.circadian_active_hours += 1;
        }
    }

    let windows = [
        (7.5_f32, FoodKind::None, true),
        (11.0_f32, FoodKind::Wet, false),
        (19.0_f32, FoodKind::None, true),
    ];

    for (hour, food, beg_window) in windows {
        sim.set_clock_hour(hour);
        sim.serve_food(food);
        if beg_window {
            sim.advance_offline_secs(3 * SECS_PER_HOUR);
            sim.set_clock_hour(hour);
            sim.serve_food(FoodKind::None);
        }

        for step in 0_u64..450 {
            now_ms = now_ms.saturating_add(200);
            if step % 90 == 10 {
                sim.slow_blink();
            }
            if step % 150 == 40 {
                sim.set_pointer(0.45, 0.65, 0.12, false, PetZone::None);
            }
            sim.tick(0.2, now_ms);
            if !matches!(
                sim.snapshot().cat.intention,
                IntentionKind::Sleep | IntentionKind::SunbeamNap
            ) {
                metrics.live_active_ticks += 1;
            }
        }
    }

    metrics.vocalizations = sim.snapshot().audio.vocal_seq;
    metrics
}

#[test]
fn breed_behavioral_divergence_siamese_exceeds_british_shorthair() {
    let mut siamese_vocals = 0_u32;
    let mut british_vocals = 0_u32;
    let mut siamese_live_active = 0_u32;
    let mut british_live_active = 0_u32;
    let mut siamese_day_active = 0_u32;
    let mut british_day_active = 0_u32;
    let mut siamese_day_sleep = 0_u32;
    let mut british_day_sleep = 0_u32;

    for seed in [42_u64, 1337_u64, 9001_u64] {
        let s = measure_breed_schedule(BreedArchetypeId::Siamese, seed);
        let b = measure_breed_schedule(BreedArchetypeId::BritishShorthair, seed);
        siamese_vocals += s.vocalizations;
        british_vocals += b.vocalizations;
        siamese_live_active += s.live_active_ticks;
        british_live_active += b.live_active_ticks;
        siamese_day_active += s.circadian_active_hours;
        british_day_active += b.circadian_active_hours;
        siamese_day_sleep += s.circadian_sleep_hours;
        british_day_sleep += b.circadian_sleep_hours;
    }

    assert!(
        siamese_vocals > british_vocals,
        "Siamese must vocalize more than British Shorthair: {siamese_vocals} vs {british_vocals}"
    );
    assert!(
        siamese_day_active > british_day_active,
        "Siamese must spend more hours active than British Shorthair: {siamese_day_active}h vs {british_day_active}h"
    );
    assert!(
        british_day_sleep > siamese_day_sleep,
        "British Shorthair must nap more hours than Siamese: {british_day_sleep}h vs {siamese_day_sleep}h"
    );
    assert!(
        siamese_live_active > british_live_active,
        "Siamese must stay awake and active more during live play/care windows: {siamese_live_active} vs {british_live_active}"
    );
}

#[derive(Debug, PartialEq)]
enum JsonToken {
    Object(Vec<(String, JsonToken)>),
    Array(Vec<JsonToken>),
    Str(String),
    Number(f64),
    Bool(bool),
    Null,
}

impl JsonToken {
    fn as_object(&self) -> Option<&[(String, JsonToken)]> {
        match self {
            Self::Object(entries) => Some(entries),
            _ => None,
        }
    }

    fn get(&self, key: &str) -> Option<&JsonToken> {
        self.as_object()?
            .iter()
            .find(|(k, _)| k == key)
            .map(|(_, v)| v)
    }
}

struct MiniJsonParser<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> MiniJsonParser<'a> {
    fn new(src: &'a str) -> Self {
        Self {
            bytes: src.as_bytes(),
            pos: 0,
        }
    }

    fn parse_all(mut self) -> Result<JsonToken, String> {
        let val = self.parse_value()?;
        self.skip_ws();
        if self.pos != self.bytes.len() {
            return Err(format!("trailing bytes at offset {}", self.pos));
        }
        Ok(val)
    }

    fn peek(&self) -> Option<u8> {
        self.bytes.get(self.pos).copied()
    }

    fn skip_ws(&mut self) {
        while let Some(b) = self.peek() {
            if matches!(b, b' ' | b'\n' | b'\r' | b'\t') {
                self.pos += 1;
            } else {
                break;
            }
        }
    }

    fn parse_value(&mut self) -> Result<JsonToken, String> {
        self.skip_ws();
        match self.peek() {
            Some(b'{') => self.parse_object(),
            Some(b'[') => self.parse_array(),
            Some(b'"') => self.parse_string().map(JsonToken::Str),
            Some(b't') => self.expect_lit(b"true", JsonToken::Bool(true)),
            Some(b'f') => self.expect_lit(b"false", JsonToken::Bool(false)),
            Some(b'n') => self.expect_lit(b"null", JsonToken::Null),
            Some(b'-' | b'0'..=b'9') => self.parse_number(),
            other => Err(format!("unexpected token {other:?} at {}", self.pos)),
        }
    }

    fn expect_lit(&mut self, lit: &[u8], token: JsonToken) -> Result<JsonToken, String> {
        let end = self.pos + lit.len();
        if self.bytes.get(self.pos..end) == Some(lit) {
            self.pos = end;
            Ok(token)
        } else {
            Err(format!("expected literal at {}", self.pos))
        }
    }

    fn parse_object(&mut self) -> Result<JsonToken, String> {
        self.pos += 1;
        self.skip_ws();
        let mut entries = Vec::new();
        if self.peek() == Some(b'}') {
            self.pos += 1;
            return Ok(JsonToken::Object(entries));
        }
        loop {
            self.skip_ws();
            let key = self.parse_string()?;
            self.skip_ws();
            if self.peek() != Some(b':') {
                return Err(format!("expected ':' at {}", self.pos));
            }
            self.pos += 1;
            let value = self.parse_value()?;
            entries.push((key, value));
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b'}') => {
                    self.pos += 1;
                    return Ok(JsonToken::Object(entries));
                }
                other => return Err(format!("expected ',' or '}}' got {other:?}")),
            }
        }
    }

    fn parse_array(&mut self) -> Result<JsonToken, String> {
        self.pos += 1;
        self.skip_ws();
        let mut items = Vec::new();
        if self.peek() == Some(b']') {
            self.pos += 1;
            return Ok(JsonToken::Array(items));
        }
        loop {
            items.push(self.parse_value()?);
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b']') => {
                    self.pos += 1;
                    return Ok(JsonToken::Array(items));
                }
                other => return Err(format!("expected ',' or ']' got {other:?}")),
            }
        }
    }

    fn parse_string(&mut self) -> Result<String, String> {
        if self.peek() != Some(b'"') {
            return Err(format!("expected '\"' at {}", self.pos));
        }
        self.pos += 1;
        let mut out = String::new();
        while let Some(b) = self.peek() {
            self.pos += 1;
            match b {
                b'"' => return Ok(out),
                b'\\' => {
                    let esc = self
                        .peek()
                        .ok_or_else(|| "unterminated escape".to_owned())?;
                    self.pos += 1;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\u{0008}'),
                        b'f' => out.push('\u{000C}'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            let hex_bytes = self
                                .bytes
                                .get(self.pos..self.pos + 4)
                                .ok_or_else(|| "short unicode escape".to_owned())?;
                            let hex_str = std::str::from_utf8(hex_bytes)
                                .map_err(|_| "invalid utf8 in escape".to_owned())?;
                            let code = u32::from_str_radix(hex_str, 16)
                                .map_err(|_| "invalid hex escape".to_owned())?;
                            let ch = char::from_u32(code)
                                .ok_or_else(|| "invalid unicode scalar".to_owned())?;
                            out.push(ch);
                            self.pos += 4;
                        }
                        _ => return Err(format!("invalid escape byte {esc}")),
                    }
                }
                byte => {
                    if byte < 0x80 {
                        out.push(char::from(byte));
                    } else {
                        let start = self.pos - 1;
                        while let Some(next) = self.peek() {
                            if (next & 0xC0) == 0x80 {
                                self.pos += 1;
                            } else {
                                break;
                            }
                        }
                        let utf8_slice = self
                            .bytes
                            .get(start..self.pos)
                            .ok_or_else(|| "invalid utf8 slice".to_owned())?;
                        let s = std::str::from_utf8(utf8_slice)
                            .map_err(|_| "invalid utf8 sequence".to_owned())?;
                        out.push_str(s);
                    }
                }
            }
        }
        Err("unterminated string".to_owned())
    }

    fn parse_number(&mut self) -> Result<JsonToken, String> {
        let start = self.pos;
        while let Some(b) = self.peek() {
            if matches!(b, b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9') {
                self.pos += 1;
            } else {
                break;
            }
        }
        let slice = self
            .bytes
            .get(start..self.pos)
            .ok_or_else(|| "invalid number slice".to_owned())?;
        let text = std::str::from_utf8(slice).map_err(|_| "non-utf8 number".to_owned())?;
        let num = text
            .parse::<f64>()
            .map_err(|err| format!("bad number {text}: {err}"))?;
        if !num.is_finite() {
            return Err(format!("non-finite number {text}"));
        }
        Ok(JsonToken::Number(num))
    }
}

const SCHEMA_SECTIONS: [(&str, &[&str]); 7] = [
    (
        "time",
        &[
            "local_hour",
            "sun_elevation_deg",
            "sunbeam_x",
            "sunbeam_y",
            "sunbeam_w",
            "sunbeam_h",
            "sunbeam_warmth",
            "ambient_lux",
            "lamp_on",
            "target_fps",
            "days_together",
        ],
    ),
    (
        "breed",
        &[
            "id",
            "name",
            "short_tagline",
            "coat_pattern",
            "primary_rgb",
            "secondary_rgb",
            "belly_rgb",
            "eye_rgb",
            "nose_rgb",
            "white_spotting",
            "colorpoint",
            "agouti_sheen",
            "head_roundness",
            "ear_scale",
            "body_stockiness",
            "fur_plushness",
        ],
    ),
    (
        "cat",
        &[
            "x",
            "y",
            "facing_right",
            "vx",
            "vy",
            "anchor",
            "posture",
            "sleep_stage",
            "action",
            "intention",
            "pupil_dilation",
            "eyelid_open",
            "blink_mode",
            "gaze_x",
            "gaze_y",
            "ear_left_angle",
            "ear_right_angle",
            "ear_flatten",
            "whisker_spread",
            "tail_elevation",
            "tail_sway",
            "tail_curl",
            "tail_puff",
            "breathing_phase",
            "breathing_bpm",
            "rem_twitch",
            "back_skin_ripple",
            "coat_gloss",
            "body_tension",
            "overstim_stage",
            "fur_strokes",
        ],
    ),
    (
        "drives",
        &[
            "hunger",
            "thirst",
            "sleep_pressure",
            "predatory_energy",
            "social_need",
            "grooming_need",
            "stimulation_load",
            "valence",
            "arousal",
            "trust",
            "affection",
        ],
    ),
    (
        "room",
        &[
            "food_kind",
            "food_fill",
            "food_freshness",
            "bowl_shallow",
            "water_fill",
            "water_separated",
            "fountain_active",
            "toy_active",
            "toy_x",
            "toy_y",
            "tray_tidy",
        ],
    ),
    (
        "audio",
        &[
            "purr_intensity",
            "solicitation_weight",
            "breathing_phase",
            "vocal_event",
            "vocal_seq",
            "foley_event",
            "foley_seq",
        ],
    ),
    ("recap", &["status_line", "offline_summary", "warning_cue"]),
];

fn validate_snapshot_json_schema(
    json_str: &str,
    breed: BreedArchetypeId,
    expected_name: &str,
) -> Result<(), String> {
    if json_str.contains("NaN") || json_str.contains("Infinity") {
        return Err(format!(
            "snapshot JSON for {breed:?} contained non-finite numbers"
        ));
    }
    let parsed = MiniJsonParser::new(json_str).parse_all()?;

    for (section_name, keys) in SCHEMA_SECTIONS {
        let Some(section_obj) = parsed.get(section_name) else {
            return Err(format!(
                "missing top-level JSON section '{section_name}' for {breed:?}"
            ));
        };
        for key in keys {
            if section_obj.get(key).is_none() {
                return Err(format!(
                    "missing key '{section_name}.{key}' in JSON for {breed:?}"
                ));
            }
        }
    }

    let Some(breed_obj) = parsed.get("breed") else {
        return Err(format!("missing breed section for {breed:?}"));
    };
    if breed_obj.get("id") != Some(&JsonToken::Number(f64::from(breed.as_u8()))) {
        return Err(format!("breed.id mismatch for {breed:?}"));
    }
    if breed_obj.get("name") != Some(&JsonToken::Str(expected_name.to_owned())) {
        return Err(format!("breed.name mismatch for {breed:?}"));
    }
    Ok(())
}

#[test]
fn cat0_binary_save_restore_and_json_schema_across_all_eight_breeds() {
    for breed in BreedArchetypeId::ALL {
        let seed = 10_000_u64 + u64::from(breed.as_u8()) * 97;
        let mut sim = CatSimulation::new(breed, BASE_UTC_MS, -300, seed);
        sim.serve_food(FoodKind::DryKibble);
        sim.slow_blink();
        sim.brush_stroke();
        sim.toggle_lamp();

        let mut now_ms = BASE_UTC_MS;
        for step in 1_u64..=30 {
            now_ms = BASE_UTC_MS + step * 100;
            sim.tick(0.1, now_ms);
        }

        let bytes = sim.export_save_bytes();
        assert_eq!(
            bytes.get(0..4),
            Some(SAVE_MAGIC.as_slice()),
            "save bytes for {breed:?} must start with CAT0 magic"
        );

        let restored = CatSimulation::import_save_bytes(&bytes, now_ms)
            .expect("CAT0 roundtrip decode must succeed");

        let orig = sim.snapshot();
        let rest = restored.snapshot();
        assert_eq!(rest.breed.id, breed);
        assert_eq!(rest.breed.name, orig.breed.name);
        assert_eq!(rest.breed.coat_pattern, orig.breed.coat_pattern);
        assert_eq!(rest.drives.hunger.to_bits(), orig.drives.hunger.to_bits());
        assert_eq!(rest.drives.thirst.to_bits(), orig.drives.thirst.to_bits());
        assert_eq!(rest.drives.trust.to_bits(), orig.drives.trust.to_bits());
        assert_eq!(
            rest.drives.affection.to_bits(),
            orig.drives.affection.to_bits()
        );
        assert_eq!(rest.room.food_kind, orig.room.food_kind);
        assert_eq!(rest.room.bowl_shallow, orig.room.bowl_shallow);
        assert_eq!(rest.room.water_separated, orig.room.water_separated);
        assert_eq!(rest.cat.anchor, orig.cat.anchor);
        assert_eq!(rest.cat.posture, orig.cat.posture);
        assert_eq!(rest.cat.sleep_stage, orig.cat.sleep_stage);
        assert_eq!(rest.cat.intention, orig.cat.intention);
        assert_eq!(rest.cat.x.to_bits(), orig.cat.x.to_bits());
        assert_eq!(rest.cat.y.to_bits(), orig.cat.y.to_bits());
        assert_eq!(rest.time.days_together, orig.time.days_together);

        let json_str = restored.snapshot_json();
        validate_snapshot_json_schema(&json_str, breed, orig.breed.name)
            .expect("snapshot JSON must conform to contract schema");
    }

    let sample = CatSimulation::new(BreedArchetypeId::Tuxedo, BASE_UTC_MS, 0, 1);
    let mut corrupted = sample.export_save_bytes();
    assert_eq!(
        CatSimulation::import_save_bytes(&corrupted[..8], BASE_UTC_MS).err(),
        Some(SaveError::TooShort)
    );
    if let Some(last) = corrupted.last_mut() {
        *last ^= 0xFF;
    }
    assert_eq!(
        CatSimulation::import_save_bytes(&corrupted, BASE_UTC_MS).err(),
        Some(SaveError::ChecksumMismatch)
    );
    let mut bad_magic = sample.export_save_bytes();
    if let Some(first) = bad_magic.first_mut() {
        *first = b'X';
    }
    assert_eq!(
        CatSimulation::import_save_bytes(&bad_magic, BASE_UTC_MS).err(),
        Some(SaveError::BadMagic)
    );
}
