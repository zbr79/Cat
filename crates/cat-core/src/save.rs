use std::error::Error;
use std::fmt::{self, Write as _};

use crate::types::{
    AudioEvent, AudioSnapshot, BreedArchetypeId, BreedSnapshot, CatVisualSnapshot, DrivesSnapshot,
    FoodKind, FrameSnapshot, FurStroke, IntentionKind, LampMode, PostureState, RecapSnapshot,
    RoomAnchorId, RoomSnapshot, SleepStage, TimeSnapshot,
};

/// Four-byte file signature for binary `CAT0` save records.
pub const SAVE_MAGIC: [u8; 4] = *b"CAT0";

/// Supported binary format version emitted for new `CAT0` save records (`v1` legacy saves still decode).
pub const SAVE_VERSION: u16 = 2;

/// Maximum offline duration replayed in full simulation (24 hours in seconds).
pub const MAX_OFFLINE_CATCHUP_SECS: u64 = 86_400;

const SAVE_VERSION_V1: u16 = 1;
const ZERO_GUILT_THRESHOLD_SECS: u64 = 64_800;
const HEADER_LEN: usize = 12;
const ROUTINE_BIN_COUNT: usize = 48;
const BODY_LEN_V1: usize = 300;
const BODY_LEN: usize = 320;
const IEEE_CRC32_POLY: u32 = 0xEDB8_8320;

/// Validation and framing errors returned when decoding a `CAT0` save record.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SaveError {
    TooShort,
    BadMagic,
    UnsupportedVersion,
    ChecksumMismatch,
    InvalidField,
}

impl fmt::Display for SaveError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let msg = match self {
            Self::TooShort => "save buffer is shorter than required",
            Self::BadMagic => "save buffer does not start with CAT0 magic",
            Self::UnsupportedVersion => "save buffer version is not supported",
            Self::ChecksumMismatch => "save buffer CRC32 checksum mismatch",
            Self::InvalidField => "save buffer contains an invalid field value",
        };
        f.write_str(msg)
    }
}

impl Error for SaveError {}

/// Serializable persistent state for a cat companion and room session.
#[derive(Debug, Clone, PartialEq)]
pub struct SavePayload {
    pub breed_id: BreedArchetypeId,
    pub adoption_seed: u64,
    pub rng_seed: u64,
    pub last_utc_ms: u64,
    pub tz_offset_min: i16,
    pub total_sim_secs: u64,
    pub days_together: u32,
    pub drives: DrivesSnapshot,
    pub sleep_stage: SleepStage,
    pub posture: PostureState,
    pub anchor: RoomAnchorId,
    pub intention: IntentionKind,
    pub cat_x: f32,
    pub cat_y: f32,
    pub food_kind: FoodKind,
    pub food_fill: f32,
    pub food_freshness: f32,
    pub bowl_shallow: bool,
    pub water_fill: f32,
    pub water_separated: bool,
    pub fountain_active: bool,
    pub lamp_mode: LampMode,
    pub tray_tidy: f32,
    pub routine_bins: [f32; 48],
    pub gut_buffer_kcal: f32,
    pub wariness: f32,
    pub sulk_timer_s: f32,
}

/// Computes the standard IEEE 802.3 CRC32 checksum over `bytes`.
#[must_use]
pub fn crc32_ieee(bytes: &[u8]) -> u32 {
    let mut crc = 0xFFFF_FFFF_u32;
    for &byte in bytes {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            let mask = 0_u32.wrapping_sub(crc & 1);
            crc = (crc >> 1) ^ (IEEE_CRC32_POLY & mask);
        }
    }
    !crc
}

/// Encodes a [`SavePayload`] into the little-endian `CAT0` v2 binary format with CRC32 integrity.
#[must_use]
pub fn encode_cat0(payload: &SavePayload) -> Vec<u8> {
    let SavePayload {
        breed_id,
        adoption_seed,
        rng_seed,
        last_utc_ms,
        tz_offset_min,
        total_sim_secs,
        days_together,
        ref drives,
        sleep_stage,
        posture,
        anchor,
        intention,
        cat_x,
        cat_y,
        food_kind,
        food_fill,
        food_freshness,
        bowl_shallow,
        water_fill,
        water_separated,
        fountain_active,
        lamp_mode,
        tray_tidy,
        ref routine_bins,
        gut_buffer_kcal,
        wariness,
        sulk_timer_s,
    } = *payload;

    let mut body = Vec::with_capacity(BODY_LEN);
    body.push(breed_id.as_u8());
    body.extend_from_slice(&rng_seed.to_le_bytes());
    body.extend_from_slice(&last_utc_ms.to_le_bytes());
    body.extend_from_slice(&tz_offset_min.to_le_bytes());
    body.extend_from_slice(&total_sim_secs.to_le_bytes());
    body.extend_from_slice(&days_together.to_le_bytes());
    write_drives(&mut body, drives);
    body.push(sleep_stage.as_u8());
    body.push(posture.as_u8());
    body.push(anchor.as_u8());
    body.push(intention.as_u8());
    body.extend_from_slice(&cat_x.to_le_bytes());
    body.extend_from_slice(&cat_y.to_le_bytes());
    body.push(food_kind.as_u8());
    body.extend_from_slice(&food_fill.to_le_bytes());
    body.extend_from_slice(&food_freshness.to_le_bytes());
    body.push(u8::from(bowl_shallow));
    body.extend_from_slice(&water_fill.to_le_bytes());
    body.push(u8::from(water_separated));
    body.push(u8::from(fountain_active));
    body.push(lamp_mode.as_u8());
    body.extend_from_slice(&tray_tidy.to_le_bytes());
    for &bin in routine_bins {
        body.extend_from_slice(&bin.to_le_bytes());
    }
    body.extend_from_slice(&adoption_seed.to_le_bytes());
    body.extend_from_slice(&gut_buffer_kcal.to_le_bytes());
    body.extend_from_slice(&wariness.to_le_bytes());
    body.extend_from_slice(&sulk_timer_s.to_le_bytes());

    let checksum = crc32_ieee(&body);
    let mut out = Vec::with_capacity(HEADER_LEN + body.len());
    out.extend_from_slice(&SAVE_MAGIC);
    out.extend_from_slice(&SAVE_VERSION.to_le_bytes());
    out.extend_from_slice(&0_u16.to_le_bytes());
    out.extend_from_slice(&checksum.to_le_bytes());
    out.extend_from_slice(&body);
    out
}

/// Decodes and strictly validates a `CAT0` binary save buffer (`v1` legacy or `v2` current).
pub fn decode_cat0(bytes: &[u8]) -> Result<SavePayload, SaveError> {
    let Some((header, body)) = bytes.split_at_checked(HEADER_LEN) else {
        return Err(SaveError::TooShort);
    };

    let mut hdr = ByteReader::new(header);
    let magic = hdr.read_array::<4>()?;
    if magic != SAVE_MAGIC {
        return Err(SaveError::BadMagic);
    }
    let version = hdr.read_u16()?;
    let expected_body_len = match version {
        SAVE_VERSION_V1 => BODY_LEN_V1,
        SAVE_VERSION => BODY_LEN,
        _ => return Err(SaveError::UnsupportedVersion),
    };
    let flags = hdr.read_u16()?;
    let stored_crc = hdr.read_u32()?;

    if body.len() < expected_body_len {
        return Err(SaveError::TooShort);
    }
    if body.len() > expected_body_len {
        return Err(SaveError::InvalidField);
    }
    if crc32_ieee(body) != stored_crc {
        return Err(SaveError::ChecksumMismatch);
    }
    if flags != 0 {
        return Err(SaveError::InvalidField);
    }

    decode_body(body, version)
}

/// Computes `(clamped_secs, triggered_zero_guilt)` between `last_utc_ms` and `now_utc_ms`.
///
/// Backward clock jumps clamp to `0`, full catch-up caps at [`MAX_OFFLINE_CATCHUP_SECS`],
/// and absences of at least 18 hours (`64_800` seconds) engage the Zero-Guilt floor.
#[must_use]
pub const fn safe_offline_delta_secs(last_utc_ms: u64, now_utc_ms: u64) -> (u64, bool) {
    let raw_delta_secs = now_utc_ms.saturating_sub(last_utc_ms) / 1_000;
    let clamped_secs = if raw_delta_secs > MAX_OFFLINE_CATCHUP_SECS {
        MAX_OFFLINE_CATCHUP_SECS
    } else {
        raw_delta_secs
    };
    let triggered_zero_guilt = raw_delta_secs >= ZERO_GUILT_THRESHOLD_SECS;
    (clamped_secs, triggered_zero_guilt)
}

/// Serializes a complete [`FrameSnapshot`] into a UTF-8 JSON object matching the WASM contract.
#[must_use]
pub fn snapshot_to_json(snap: &FrameSnapshot) -> String {
    let FrameSnapshot {
        ref time,
        ref breed,
        ref cat,
        ref drives,
        ref room,
        ref audio,
        ref recap,
    } = *snap;

    let mut writer = JsonWriter::with_capacity(3072);
    writer.buf.push('{');
    writer.buf.push_str("\"time\":");
    write_time_snapshot(&mut writer, time);
    writer.buf.push_str(",\"breed\":");
    write_breed_snapshot(&mut writer, breed);
    writer.buf.push_str(",\"cat\":");
    write_cat_snapshot(&mut writer, cat);
    writer.buf.push_str(",\"drives\":");
    write_drives_snapshot(&mut writer, drives);
    writer.buf.push_str(",\"room\":");
    write_room_snapshot(&mut writer, room);
    writer.buf.push_str(",\"audio\":");
    write_audio_snapshot(&mut writer, audio);
    writer.buf.push_str(",\"recap\":");
    write_recap_snapshot(&mut writer, recap);
    writer.buf.push('}');
    writer.buf
}

fn write_drives(out: &mut Vec<u8>, drives: &DrivesSnapshot) {
    let DrivesSnapshot {
        hunger,
        thirst,
        sleep_pressure,
        predatory_energy,
        social_need,
        grooming_need,
        stimulation_load,
        valence,
        arousal,
        trust,
        affection,
    } = *drives;

    for val in [
        hunger,
        thirst,
        sleep_pressure,
        predatory_energy,
        social_need,
        grooming_need,
        stimulation_load,
        valence,
        arousal,
        trust,
        affection,
    ] {
        out.extend_from_slice(&val.to_le_bytes());
    }
}

fn read_drives(reader: &mut ByteReader<'_>) -> Result<DrivesSnapshot, SaveError> {
    Ok(DrivesSnapshot {
        hunger: reader.read_finite_f32()?,
        thirst: reader.read_finite_f32()?,
        sleep_pressure: reader.read_finite_f32()?,
        predatory_energy: reader.read_finite_f32()?,
        social_need: reader.read_finite_f32()?,
        grooming_need: reader.read_finite_f32()?,
        stimulation_load: reader.read_finite_f32()?,
        valence: reader.read_finite_f32()?,
        arousal: reader.read_finite_f32()?,
        trust: reader.read_finite_f32()?,
        affection: reader.read_finite_f32()?,
    })
}

fn decode_body(body: &[u8], version: u16) -> Result<SavePayload, SaveError> {
    let mut reader = ByteReader::new(body);
    let raw_breed = reader.read_u8()?;
    let breed_id = if version == SAVE_VERSION_V1 {
        BreedArchetypeId::from_legacy_v1_u8(raw_breed)
    } else {
        BreedArchetypeId::from_u8(raw_breed)
    }
    .ok_or(SaveError::InvalidField)?;
    let rng_seed = reader.read_u64()?;
    let last_utc_ms = reader.read_u64()?;
    let tz_offset_min = reader.read_i16()?;
    let total_sim_secs = reader.read_u64()?;
    let days_together = reader.read_u32()?;
    let drives = read_drives(&mut reader)?;
    let sleep_stage = SleepStage::from_u8(reader.read_u8()?).ok_or(SaveError::InvalidField)?;
    let posture = PostureState::from_u8(reader.read_u8()?).ok_or(SaveError::InvalidField)?;
    let anchor = RoomAnchorId::from_u8(reader.read_u8()?).ok_or(SaveError::InvalidField)?;
    let intention = IntentionKind::from_u8(reader.read_u8()?).ok_or(SaveError::InvalidField)?;
    let cat_x = reader.read_finite_f32()?;
    let cat_y = reader.read_finite_f32()?;
    let food_kind = FoodKind::from_u8(reader.read_u8()?).ok_or(SaveError::InvalidField)?;
    let food_fill = reader.read_finite_f32()?;
    let food_freshness = reader.read_finite_f32()?;
    let bowl_shallow = reader.read_bool()?;
    let water_fill = reader.read_finite_f32()?;
    let water_separated = reader.read_bool()?;
    let fountain_active = reader.read_bool()?;
    let lamp_mode = LampMode::from_u8(reader.read_u8()?).ok_or(SaveError::InvalidField)?;
    let tray_tidy = reader.read_finite_f32()?;

    let mut routine_bins = [0.0_f32; ROUTINE_BIN_COUNT];
    for slot in &mut routine_bins {
        *slot = reader.read_finite_f32()?;
    }

    let (adoption_seed, gut_buffer_kcal, wariness, sulk_timer_s) = if version == SAVE_VERSION_V1 {
        (rng_seed, 0.0, 0.0, 0.0)
    } else {
        (
            reader.read_u64()?,
            reader.read_finite_f32()?,
            reader.read_finite_f32()?,
            reader.read_finite_f32()?,
        )
    };

    if !reader.is_empty() {
        return Err(SaveError::InvalidField);
    }

    Ok(SavePayload {
        breed_id,
        adoption_seed,
        rng_seed,
        last_utc_ms,
        tz_offset_min,
        total_sim_secs,
        days_together,
        drives,
        sleep_stage,
        posture,
        anchor,
        intention,
        cat_x,
        cat_y,
        food_kind,
        food_fill,
        food_freshness,
        bowl_shallow,
        water_fill,
        water_separated,
        fountain_active,
        lamp_mode,
        tray_tidy,
        routine_bins,
        gut_buffer_kcal,
        wariness,
        sulk_timer_s,
    })
}

struct ByteReader<'a> {
    remaining: &'a [u8],
}

impl<'a> ByteReader<'a> {
    const fn new(bytes: &'a [u8]) -> Self {
        Self { remaining: bytes }
    }

    const fn is_empty(&self) -> bool {
        self.remaining.is_empty()
    }

    fn read_array<const N: usize>(&mut self) -> Result<[u8; N], SaveError> {
        let Some((head, tail)) = self.remaining.split_at_checked(N) else {
            return Err(SaveError::TooShort);
        };
        self.remaining = tail;
        head.try_into().map_err(|_| SaveError::TooShort)
    }

    fn read_u8(&mut self) -> Result<u8, SaveError> {
        let [byte] = self.read_array::<1>()?;
        Ok(byte)
    }

    fn read_bool(&mut self) -> Result<bool, SaveError> {
        match self.read_u8()? {
            0 => Ok(false),
            1 => Ok(true),
            _ => Err(SaveError::InvalidField),
        }
    }

    fn read_u16(&mut self) -> Result<u16, SaveError> {
        Ok(u16::from_le_bytes(self.read_array::<2>()?))
    }

    fn read_i16(&mut self) -> Result<i16, SaveError> {
        Ok(i16::from_le_bytes(self.read_array::<2>()?))
    }

    fn read_u32(&mut self) -> Result<u32, SaveError> {
        Ok(u32::from_le_bytes(self.read_array::<4>()?))
    }

    fn read_u64(&mut self) -> Result<u64, SaveError> {
        Ok(u64::from_le_bytes(self.read_array::<8>()?))
    }

    fn read_finite_f32(&mut self) -> Result<f32, SaveError> {
        let val = f32::from_le_bytes(self.read_array::<4>()?);
        if val.is_finite() {
            Ok(val)
        } else {
            Err(SaveError::InvalidField)
        }
    }
}

struct JsonWriter {
    buf: String,
}

impl JsonWriter {
    fn with_capacity(cap: usize) -> Self {
        Self {
            buf: String::with_capacity(cap),
        }
    }

    fn push_str(&mut self, s: &str) {
        self.buf.push('"');
        for ch in s.chars() {
            match ch {
                '"' => self.buf.push_str("\\\""),
                '\\' => self.buf.push_str("\\\\"),
                '\u{0008}' => self.buf.push_str("\\b"),
                '\u{000C}' => self.buf.push_str("\\f"),
                '\n' => self.buf.push_str("\\n"),
                '\r' => self.buf.push_str("\\r"),
                '\t' => self.buf.push_str("\\t"),
                c if u32::from(c) < 0x20 => {
                    let code = u32::from(c);
                    self.buf.push_str("\\u00");
                    self.buf.push(hex_nibble((code >> 4) & 0x0F));
                    self.buf.push(hex_nibble(code & 0x0F));
                }
                c => self.buf.push(c),
            }
        }
        self.buf.push('"');
    }

    fn push_bool(&mut self, value: bool) {
        self.buf.push_str(if value { "true" } else { "false" });
    }

    fn push_u8(&mut self, value: u8) {
        self.push_u32(u32::from(value));
    }

    fn push_u32(&mut self, value: u32) {
        if write!(self.buf, "{value}").is_ok() {}
    }

    fn push_f32(&mut self, value: f32) {
        let clean = sanitize_f32(value);
        if write!(self.buf, "{clean}").is_ok() {}
    }

    fn push_rgb(&mut self, rgb: [u8; 3]) {
        let [r, g, b] = rgb;
        self.buf.push('[');
        self.push_u8(r);
        self.buf.push(',');
        self.push_u8(g);
        self.buf.push(',');
        self.push_u8(b);
        self.buf.push(']');
    }
}

struct ObjectWriter<'a> {
    out: &'a mut JsonWriter,
    has_fields: bool,
}

impl<'a> ObjectWriter<'a> {
    fn open(out: &'a mut JsonWriter) -> Self {
        out.buf.push('{');
        Self {
            out,
            has_fields: false,
        }
    }

    fn key(&mut self, name: &str) {
        if self.has_fields {
            self.out.buf.push(',');
        }
        self.has_fields = true;
        self.out.buf.push('"');
        self.out.buf.push_str(name);
        self.out.buf.push_str("\":");
    }

    fn f32(&mut self, name: &str, value: f32) {
        self.key(name);
        self.out.push_f32(value);
    }

    fn u8(&mut self, name: &str, value: u8) {
        self.key(name);
        self.out.push_u8(value);
    }

    fn u32(&mut self, name: &str, value: u32) {
        self.key(name);
        self.out.push_u32(value);
    }

    fn bool(&mut self, name: &str, value: bool) {
        self.key(name);
        self.out.push_bool(value);
    }

    fn str(&mut self, name: &str, value: &str) {
        self.key(name);
        self.out.push_str(value);
    }

    fn rgb(&mut self, name: &str, value: [u8; 3]) {
        self.key(name);
        self.out.push_rgb(value);
    }

    fn close(self) {
        self.out.buf.push('}');
    }
}

const fn sanitize_f32(value: f32) -> f32 {
    if !value.is_finite() || value.to_bits() == (-0.0_f32).to_bits() {
        0.0
    } else {
        value
    }
}

const fn hex_nibble(nibble: u32) -> char {
    match nibble {
        0 => '0',
        1 => '1',
        2 => '2',
        3 => '3',
        4 => '4',
        5 => '5',
        6 => '6',
        7 => '7',
        8 => '8',
        9 => '9',
        10 => 'a',
        11 => 'b',
        12 => 'c',
        13 => 'd',
        14 => 'e',
        _ => 'f',
    }
}

fn write_time_snapshot(writer: &mut JsonWriter, time: &TimeSnapshot) {
    let TimeSnapshot {
        local_hour,
        sun_elevation_deg,
        sunbeam_x,
        sunbeam_y,
        sunbeam_w,
        sunbeam_h,
        sunbeam_warmth,
        ambient_lux,
        lamp_on,
        target_fps,
        days_together,
    } = *time;

    let mut obj = ObjectWriter::open(writer);
    obj.f32("local_hour", local_hour);
    obj.f32("sun_elevation_deg", sun_elevation_deg);
    obj.f32("sunbeam_x", sunbeam_x);
    obj.f32("sunbeam_y", sunbeam_y);
    obj.f32("sunbeam_w", sunbeam_w);
    obj.f32("sunbeam_h", sunbeam_h);
    obj.f32("sunbeam_warmth", sunbeam_warmth);
    obj.f32("ambient_lux", ambient_lux);
    obj.bool("lamp_on", lamp_on);
    obj.u32("target_fps", target_fps);
    obj.u32("days_together", days_together);
    obj.close();
}

fn write_breed_snapshot(writer: &mut JsonWriter, breed: &BreedSnapshot) {
    let BreedSnapshot {
        id,
        name,
        short_tagline,
        coat_pattern,
        primary_rgb,
        secondary_rgb,
        belly_rgb,
        eye_rgb,
        eye_rgb_right,
        nose_rgb,
        white_spotting,
        colorpoint,
        agouti_sheen,
        head_roundness,
        ear_scale,
        body_stockiness,
        fur_plushness,
        gait_speed_mul,
        voice_pitch_mul,
        voice_breathiness,
        purr_hz,
        lap_flop_tendency,
        personal_space,
        grooming_freq_mul,
    } = *breed;

    let mut obj = ObjectWriter::open(writer);
    obj.u8("id", id.as_u8());
    obj.str("name", name);
    obj.str("short_tagline", short_tagline);
    obj.str("coat_pattern", coat_pattern.as_str());
    obj.rgb("primary_rgb", primary_rgb);
    obj.rgb("secondary_rgb", secondary_rgb);
    obj.rgb("belly_rgb", belly_rgb);
    obj.rgb("eye_rgb", eye_rgb);
    obj.rgb("eye_rgb_right", eye_rgb_right);
    obj.rgb("nose_rgb", nose_rgb);
    obj.f32("white_spotting", white_spotting);
    obj.f32("colorpoint", colorpoint);
    obj.f32("agouti_sheen", agouti_sheen);
    obj.f32("head_roundness", head_roundness);
    obj.f32("ear_scale", ear_scale);
    obj.f32("body_stockiness", body_stockiness);
    obj.f32("fur_plushness", fur_plushness);
    obj.f32("gait_speed_mul", gait_speed_mul);
    obj.f32("voice_pitch_mul", voice_pitch_mul);
    obj.f32("voice_breathiness", voice_breathiness);
    obj.f32("purr_hz", purr_hz);
    obj.f32("lap_flop_tendency", lap_flop_tendency);
    obj.f32("personal_space", personal_space);
    obj.f32("grooming_freq_mul", grooming_freq_mul);
    obj.close();
}

fn write_cat_snapshot(writer: &mut JsonWriter, cat: &CatVisualSnapshot) {
    let CatVisualSnapshot {
        x,
        y,
        facing_right,
        vx,
        vy,
        anchor,
        posture,
        sleep_stage,
        action,
        intention,
        pupil_dilation,
        eyelid_open,
        blink_mode,
        gaze_x,
        gaze_y,
        ear_left_angle,
        ear_right_angle,
        ear_flatten,
        whisker_spread,
        tail_elevation,
        tail_sway,
        tail_curl,
        tail_puff,
        breathing_phase,
        breathing_bpm,
        rem_twitch,
        back_skin_ripple,
        coat_gloss,
        body_tension,
        overstim_stage,
        ref fur_strokes,
        ..
    } = *cat;

    let mut obj = ObjectWriter::open(writer);
    obj.f32("x", x);
    obj.f32("y", y);
    obj.bool("facing_right", facing_right);
    obj.f32("vx", vx);
    obj.f32("vy", vy);
    obj.str("anchor", anchor.as_str());
    obj.str("posture", posture.as_str());
    obj.str("sleep_stage", sleep_stage.as_str());
    obj.str("action", action.as_str());
    obj.str("intention", intention.as_str());
    obj.f32("pupil_dilation", pupil_dilation);
    obj.f32("eyelid_open", eyelid_open);
    obj.str("blink_mode", blink_mode.as_str());
    obj.f32("gaze_x", gaze_x);
    obj.f32("gaze_y", gaze_y);
    obj.f32("ear_left_angle", ear_left_angle);
    obj.f32("ear_right_angle", ear_right_angle);
    obj.f32("ear_flatten", ear_flatten);
    obj.f32("whisker_spread", whisker_spread);
    obj.f32("tail_elevation", tail_elevation);
    obj.f32("tail_sway", tail_sway);
    obj.f32("tail_curl", tail_curl);
    obj.f32("tail_puff", tail_puff);
    obj.f32("breathing_phase", breathing_phase);
    obj.f32("breathing_bpm", breathing_bpm);
    obj.f32("rem_twitch", rem_twitch);
    obj.f32("back_skin_ripple", back_skin_ripple);
    obj.f32("coat_gloss", coat_gloss);
    obj.f32("body_tension", body_tension);
    obj.u8("overstim_stage", overstim_stage);
    obj.key("fur_strokes");
    obj.out.buf.push('[');
    for (idx, stroke) in fur_strokes.iter().enumerate() {
        if idx > 0 {
            obj.out.buf.push(',');
        }
        write_fur_stroke(obj.out, stroke);
    }
    obj.out.buf.push(']');
    write_cat_v4_fields(&mut obj, cat);
    obj.close();
}

fn write_cat_v4_fields(obj: &mut ObjectWriter<'_>, cat: &CatVisualSnapshot) {
    obj.f32("eye_yaw", cat.eye_yaw);
    obj.f32("eye_pitch", cat.eye_pitch);
    obj.f32("head_yaw", cat.head_yaw);
    obj.f32("head_pitch", cat.head_pitch);
    obj.f32("head_roll", cat.head_roll);
    obj.f32("ear_l_yaw", cat.ear_l_yaw);
    obj.f32("ear_l_pitch", cat.ear_l_pitch);
    obj.f32("ear_r_yaw", cat.ear_r_yaw);
    obj.f32("ear_r_pitch", cat.ear_r_pitch);
    obj.f32("eyelid_up_l", cat.eyelid_up_l);
    obj.f32("eyelid_up_r", cat.eyelid_up_r);
    obj.f32("eyelid_lo_l", cat.eyelid_lo_l);
    obj.f32("eyelid_lo_r", cat.eyelid_lo_r);
    obj.f32("tail_hook", cat.tail_hook);
    obj.f32("tail_tip_flick", cat.tail_tip_flick);
    obj.f32("tail_tuck", cat.tail_tuck);
    obj.f32("breath_expand", cat.breath_expand);
    obj.f32("jaw_open", cat.jaw_open);
    obj.f32("skin_ripple", cat.skin_ripple);
    obj.f32("target_x", cat.target_x);
    obj.f32("target_y", cat.target_y);
    obj.f32("look_target_x", cat.look_target_x);
    obj.f32("look_target_y", cat.look_target_y);
    obj.f32("telegraph_s", cat.telegraph_s);
    obj.f32("move_speed", cat.move_speed);
    obj.f32("action_phase", cat.action_phase);
    obj.f32("sulk_timer_s", cat.sulk_timer_s);
    obj.bool("welcome_home_active", cat.welcome_home_active);
}

fn write_fur_stroke(writer: &mut JsonWriter, stroke: &FurStroke) {
    let FurStroke {
        zone,
        dx,
        dy,
        strength,
        age_secs: _,
    } = *stroke;

    let mut obj = ObjectWriter::open(writer);
    obj.u8("zone", zone);
    obj.f32("dx", dx);
    obj.f32("dy", dy);
    obj.f32("strength", strength);
    obj.close();
}

fn write_drives_snapshot(writer: &mut JsonWriter, drives: &DrivesSnapshot) {
    let DrivesSnapshot {
        hunger,
        thirst,
        sleep_pressure,
        predatory_energy,
        social_need,
        grooming_need,
        stimulation_load,
        valence,
        arousal,
        trust,
        affection,
    } = *drives;

    let mut obj = ObjectWriter::open(writer);
    obj.f32("hunger", hunger);
    obj.f32("thirst", thirst);
    obj.f32("sleep_pressure", sleep_pressure);
    obj.f32("predatory_energy", predatory_energy);
    obj.f32("social_need", social_need);
    obj.f32("grooming_need", grooming_need);
    obj.f32("stimulation_load", stimulation_load);
    obj.f32("valence", valence);
    obj.f32("arousal", arousal);
    obj.f32("trust", trust);
    obj.f32("affection", affection);
    obj.close();
}

fn write_room_snapshot(writer: &mut JsonWriter, room: &RoomSnapshot) {
    let RoomSnapshot {
        food_kind,
        food_fill,
        food_freshness,
        bowl_shallow,
        water_fill,
        water_separated,
        fountain_active,
        toy_active,
        toy_x,
        toy_y,
        tray_tidy,
    } = *room;

    let mut obj = ObjectWriter::open(writer);
    obj.str("food_kind", food_kind.as_str());
    obj.f32("food_fill", food_fill);
    obj.f32("food_freshness", food_freshness);
    obj.bool("bowl_shallow", bowl_shallow);
    obj.f32("water_fill", water_fill);
    obj.bool("water_separated", water_separated);
    obj.bool("fountain_active", fountain_active);
    obj.bool("toy_active", toy_active);
    obj.f32("toy_x", toy_x);
    obj.f32("toy_y", toy_y);
    obj.f32("tray_tidy", tray_tidy);
    obj.close();
}

fn write_audio_snapshot(writer: &mut JsonWriter, audio: &AudioSnapshot) {
    let AudioSnapshot {
        purr_intensity,
        solicitation_weight,
        breathing_phase,
        vocal_event,
        vocal_seq,
        foley_event,
        foley_seq,
        audio_events: _,
        audio_event_count: _,
    } = *audio;

    let mut obj = ObjectWriter::open(writer);
    obj.f32("purr_intensity", purr_intensity);
    obj.f32("solicitation_weight", solicitation_weight);
    obj.f32("breathing_phase", breathing_phase);
    obj.str("vocal_event", vocal_event.as_str());
    obj.u32("vocal_seq", vocal_seq);
    obj.str("foley_event", foley_event.as_str());
    obj.u32("foley_seq", foley_seq);
    obj.key("audio_events");
    obj.out.buf.push('[');
    for (idx, ev) in audio.active_audio_events().iter().enumerate() {
        if idx > 0 {
            obj.out.buf.push(',');
        }
        write_audio_event(obj.out, ev);
    }
    obj.out.buf.push(']');
    obj.close();
}

fn write_audio_event(writer: &mut JsonWriter, ev: &AudioEvent) {
    let AudioEvent {
        seq,
        kind,
        surface,
        intensity,
        pitch_mul,
    } = *ev;

    let mut obj = ObjectWriter::open(writer);
    obj.u32("seq", seq);
    obj.str("category", kind.category_str());
    obj.str("kind", kind.as_str());
    obj.str("surface", surface.as_str());
    obj.f32("intensity", intensity);
    obj.f32("pitch_mul", pitch_mul);
    obj.close();
}

fn write_recap_snapshot(writer: &mut JsonWriter, recap: &RecapSnapshot) {
    let RecapSnapshot {
        ref status_line,
        ref offline_summary,
        ref warning_cue,
    } = *recap;

    let mut obj = ObjectWriter::open(writer);
    obj.str("status_line", status_line);
    obj.str("offline_summary", offline_summary);
    obj.str("warning_cue", warning_cue);
    obj.close();
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use crate::types::{
        ActionClip, AudioEventKind, BlinkMode, CoatPattern, FoleyKind, MAX_AUDIO_EVENTS,
        SurfaceKind, VocalKind,
    };

    use super::*;

    fn sample_payload() -> SavePayload {
        let mut routine_bins = [0.0_f32; 48];
        for (idx, slot) in routine_bins.iter_mut().enumerate() {
            let scaled = u16::try_from(idx).expect("48 bins fit in u16");
            *slot = f32::from(scaled) / 48.0;
        }
        SavePayload {
            breed_id: BreedArchetypeId::Siamese,
            adoption_seed: 0x0123_4567_89AB_CDEF,
            rng_seed: 0xDEAD_BEEF_CAFE_BABE,
            last_utc_ms: 1_735_441_234_567,
            tz_offset_min: -480,
            total_sim_secs: 123_456_789,
            days_together: 42,
            drives: DrivesSnapshot {
                hunger: 0.3125,
                thirst: 0.25,
                sleep_pressure: 0.625,
                predatory_energy: 0.4375,
                social_need: 0.1875,
                grooming_need: 0.5,
                stimulation_load: 0.125,
                valence: -0.375,
                arousal: 0.75,
                trust: 0.875,
                affection: 0.9375,
            },
            sleep_stage: SleepStage::DeepRem,
            posture: PostureState::CurledBall,
            anchor: RoomAnchorId::SunbeamRug,
            intention: IntentionKind::SunbeamNap,
            cat_x: 0.42,
            cat_y: 0.68,
            food_kind: FoodKind::Wet,
            food_fill: 0.85,
            food_freshness: 0.92,
            bowl_shallow: true,
            water_fill: 0.74,
            water_separated: true,
            fountain_active: false,
            lamp_mode: LampMode::ForceOn,
            tray_tidy: 0.95,
            routine_bins,
            gut_buffer_kcal: 42.5,
            wariness: 0.125,
            sulk_timer_s: 15.0,
        }
    }

    fn recompute_crc(buf: &mut [u8]) {
        let crc = crc32_ieee(&buf[HEADER_LEN..]);
        buf[8..12].copy_from_slice(&crc.to_le_bytes());
    }

    fn assert_payload_bit_exact(actual: &SavePayload, expected: &SavePayload) {
        assert_eq!(actual.breed_id, expected.breed_id);
        assert_eq!(actual.adoption_seed, expected.adoption_seed);
        assert_eq!(actual.rng_seed, expected.rng_seed);
        assert_eq!(actual.last_utc_ms, expected.last_utc_ms);
        assert_eq!(actual.tz_offset_min, expected.tz_offset_min);
        assert_eq!(actual.total_sim_secs, expected.total_sim_secs);
        assert_eq!(actual.days_together, expected.days_together);
        assert_eq!(
            actual.drives.hunger.to_bits(),
            expected.drives.hunger.to_bits()
        );
        assert_eq!(
            actual.drives.thirst.to_bits(),
            expected.drives.thirst.to_bits()
        );
        assert_eq!(
            actual.drives.sleep_pressure.to_bits(),
            expected.drives.sleep_pressure.to_bits()
        );
        assert_eq!(
            actual.drives.predatory_energy.to_bits(),
            expected.drives.predatory_energy.to_bits()
        );
        assert_eq!(
            actual.drives.social_need.to_bits(),
            expected.drives.social_need.to_bits()
        );
        assert_eq!(
            actual.drives.grooming_need.to_bits(),
            expected.drives.grooming_need.to_bits()
        );
        assert_eq!(
            actual.drives.stimulation_load.to_bits(),
            expected.drives.stimulation_load.to_bits()
        );
        assert_eq!(
            actual.drives.valence.to_bits(),
            expected.drives.valence.to_bits()
        );
        assert_eq!(
            actual.drives.arousal.to_bits(),
            expected.drives.arousal.to_bits()
        );
        assert_eq!(
            actual.drives.trust.to_bits(),
            expected.drives.trust.to_bits()
        );
        assert_eq!(
            actual.drives.affection.to_bits(),
            expected.drives.affection.to_bits()
        );
        assert_eq!(actual.sleep_stage, expected.sleep_stage);
        assert_eq!(actual.posture, expected.posture);
        assert_eq!(actual.anchor, expected.anchor);
        assert_eq!(actual.intention, expected.intention);
        assert_eq!(actual.cat_x.to_bits(), expected.cat_x.to_bits());
        assert_eq!(actual.cat_y.to_bits(), expected.cat_y.to_bits());
        assert_eq!(actual.food_kind, expected.food_kind);
        assert_eq!(actual.food_fill.to_bits(), expected.food_fill.to_bits());
        assert_eq!(
            actual.food_freshness.to_bits(),
            expected.food_freshness.to_bits()
        );
        assert_eq!(actual.bowl_shallow, expected.bowl_shallow);
        assert_eq!(actual.water_fill.to_bits(), expected.water_fill.to_bits());
        assert_eq!(actual.water_separated, expected.water_separated);
        assert_eq!(actual.fountain_active, expected.fountain_active);
        assert_eq!(actual.lamp_mode, expected.lamp_mode);
        assert_eq!(actual.tray_tidy.to_bits(), expected.tray_tidy.to_bits());
        for (a, e) in actual.routine_bins.iter().zip(expected.routine_bins.iter()) {
            assert_eq!(a.to_bits(), e.to_bits());
        }
        assert_eq!(
            actual.gut_buffer_kcal.to_bits(),
            expected.gut_buffer_kcal.to_bits()
        );
        assert_eq!(actual.wariness.to_bits(), expected.wariness.to_bits());
        assert_eq!(
            actual.sulk_timer_s.to_bits(),
            expected.sulk_timer_s.to_bits()
        );
    }

    fn sample_cat_visual() -> CatVisualSnapshot {
        CatVisualSnapshot {
            x: 0.52,
            y: 0.64,
            facing_right: true,
            vx: 0.02,
            vy: -0.01,
            anchor: RoomAnchorId::SunbeamRug,
            posture: PostureState::Loaf,
            sleep_stage: SleepStage::Drowsy,
            action: ActionClip::HeadBunt,
            intention: IntentionKind::SunbeamNap,
            pupil_dilation: 0.34,
            eyelid_open: 0.62,
            blink_mode: BlinkMode::SlowBlink,
            gaze_x: 0.15,
            gaze_y: -0.05,
            ear_left_angle: 0.12,
            ear_right_angle: -0.08,
            ear_flatten: 0.05,
            whisker_spread: 0.78,
            tail_elevation: 0.42,
            tail_sway: -0.18,
            tail_curl: 0.55,
            tail_puff: 0.04,
            breathing_phase: 1.25,
            breathing_bpm: 22.5,
            rem_twitch: 0.0,
            back_skin_ripple: 0.1,
            coat_gloss: 0.88,
            body_tension: 0.14,
            overstim_stage: 2,
            fur_strokes: vec![
                FurStroke {
                    zone: 1,
                    dx: 0.25,
                    dy: -0.125,
                    strength: 0.8,
                    age_secs: 0.35,
                },
                FurStroke {
                    zone: 3,
                    dx: -0.1,
                    dy: 0.05,
                    strength: 0.4,
                    age_secs: 0.9,
                },
            ],
            eye_yaw: 0.05,
            eye_pitch: -0.04,
            head_yaw: 0.12,
            head_pitch: -0.06,
            head_roll: 0.03,
            ear_l_yaw: 0.20,
            ear_l_pitch: 0.08,
            ear_r_yaw: 0.18,
            ear_r_pitch: 0.06,
            eyelid_up_l: 0.63,
            eyelid_up_r: 0.61,
            eyelid_lo_l: 0.24,
            eyelid_lo_r: 0.24,
            tail_hook: 0.52,
            tail_tip_flick: 0.12,
            tail_tuck: 0.0,
            breath_expand: 0.44,
            jaw_open: 0.0,
            skin_ripple: 0.1,
            target_x: 0.52,
            target_y: 0.64,
            look_target_x: 0.60,
            look_target_y: 0.60,
            telegraph_s: 0.0,
            move_speed: 0.022,
            action_phase: 0.35,
            sulk_timer_s: 0.0,
            welcome_home_active: false,
        }
    }

    fn sample_frame_snapshot() -> FrameSnapshot {
        let mut events = [AudioEvent::default(); MAX_AUDIO_EVENTS];
        events[0] = AudioEvent {
            seq: 1,
            kind: AudioEventKind::Vocal(VocalKind::TrillGreet),
            surface: SurfaceKind::WovenRug,
            intensity: 0.78,
            pitch_mul: 1.04,
        };
        FrameSnapshot {
            time: TimeSnapshot {
                local_hour: 15.75,
                sun_elevation_deg: 24.5,
                sunbeam_x: 0.48,
                sunbeam_y: 0.62,
                sunbeam_w: 0.28,
                sunbeam_h: 0.22,
                sunbeam_warmth: 0.84,
                ambient_lux: 0.72,
                lamp_on: false,
                target_fps: 60,
                days_together: 14,
            },
            breed: BreedSnapshot {
                id: BreedArchetypeId::RussianBlue,
                name: "Russian Blue",
                short_tagline: "Velvet shadow with \"silver\" tips",
                coat_pattern: CoatPattern::RussianBlue,
                primary_rgb: [108, 122, 138],
                secondary_rgb: [82, 96, 112],
                belly_rgb: [142, 154, 166],
                eye_rgb: [94, 178, 116],
                eye_rgb_right: [94, 178, 116],
                nose_rgb: [76, 86, 98],
                white_spotting: 0.0,
                colorpoint: 0.0,
                agouti_sheen: 0.92,
                head_roundness: 0.46,
                ear_scale: 1.08,
                body_stockiness: 0.44,
                fur_plushness: 0.86,
                gait_speed_mul: 1.04,
                voice_pitch_mul: 1.14,
                voice_breathiness: 0.48,
                purr_hz: 27.2,
                lap_flop_tendency: 0.32,
                personal_space: 0.48,
                grooming_freq_mul: 1.15,
            },
            cat: sample_cat_visual(),
            drives: DrivesSnapshot {
                hunger: 0.28,
                thirst: 0.19,
                sleep_pressure: 0.64,
                predatory_energy: 0.32,
                social_need: 0.45,
                grooming_need: 0.22,
                stimulation_load: 0.3,
                valence: 0.68,
                arousal: 0.24,
                trust: 0.81,
                affection: 0.77,
            },
            room: RoomSnapshot {
                food_kind: FoodKind::DryKibble,
                food_fill: 0.65,
                food_freshness: 0.88,
                bowl_shallow: true,
                water_fill: 0.9,
                water_separated: true,
                fountain_active: true,
                toy_active: false,
                toy_x: 0.3,
                toy_y: 0.7,
                tray_tidy: 0.96,
            },
            audio: AudioSnapshot {
                purr_intensity: 0.74,
                solicitation_weight: 0.12,
                breathing_phase: 1.25,
                vocal_event: VocalKind::TrillGreet,
                vocal_seq: 7,
                foley_event: FoleyKind::PawStep,
                foley_seq: 19,
                audio_events: events,
                audio_event_count: 1,
            },
            recap: RecapSnapshot {
                status_line: "Basking in \"golden\" light\\rug".to_owned(),
                offline_summary: "Napped by the window\nThen stretched\tquietly\u{0001}".to_owned(),
                warning_cue: "Ears angled slightly".to_owned(),
            },
        }
    }

    #[derive(Debug, PartialEq)]
    enum JsonVal {
        Object(BTreeMap<String, JsonVal>),
        Array(Vec<JsonVal>),
        String(String),
        Number(f64),
        Bool(bool),
    }

    struct JsonParser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> JsonParser<'a> {
        fn parse_all(input: &'a str) -> Result<JsonVal, String> {
            let mut parser = Self {
                bytes: input.as_bytes(),
                pos: 0,
            };
            let val = parser.parse_value()?;
            parser.skip_ws();
            if parser.pos != parser.bytes.len() {
                return Err(format!("trailing bytes at {}", parser.pos));
            }
            Ok(val)
        }

        fn skip_ws(&mut self) {
            while let Some(&b) = self.bytes.get(self.pos) {
                if matches!(b, b' ' | b'\n' | b'\r' | b'\t') {
                    self.pos += 1;
                } else {
                    break;
                }
            }
        }

        fn parse_value(&mut self) -> Result<JsonVal, String> {
            self.skip_ws();
            let &b = self
                .bytes
                .get(self.pos)
                .ok_or_else(|| "unexpected end of json".to_owned())?;
            match b {
                b'{' => self.parse_object(),
                b'[' => self.parse_array(),
                b'"' => self.parse_string().map(JsonVal::String),
                b't' => self.expect_bytes(b"true").map(|()| JsonVal::Bool(true)),
                b'f' => self.expect_bytes(b"false").map(|()| JsonVal::Bool(false)),
                b'-' | b'0'..=b'9' => self.parse_number(),
                other => Err(format!("unexpected byte {other} at {}", self.pos)),
            }
        }

        fn expect_bytes(&mut self, expected: &[u8]) -> Result<(), String> {
            let end = self.pos + expected.len();
            let slice = self
                .bytes
                .get(self.pos..end)
                .ok_or_else(|| "truncated literal".to_owned())?;
            if slice == expected {
                self.pos = end;
                Ok(())
            } else {
                Err(format!("literal mismatch at {}", self.pos))
            }
        }

        fn parse_object(&mut self) -> Result<JsonVal, String> {
            self.pos += 1;
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.bytes.get(self.pos) == Some(&b'}') {
                self.pos += 1;
                return Ok(JsonVal::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.bytes.get(self.pos) != Some(&b':') {
                    return Err(format!("expected ':' at {}", self.pos));
                }
                self.pos += 1;
                let value = self.parse_value()?;
                if map.insert(key.clone(), value).is_some() {
                    return Err(format!("duplicate key {key}"));
                }
                self.skip_ws();
                match self.bytes.get(self.pos) {
                    Some(&b',') => self.pos += 1,
                    Some(&b'}') => {
                        self.pos += 1;
                        return Ok(JsonVal::Object(map));
                    }
                    _ => return Err(format!("expected ',' or '}}' at {}", self.pos)),
                }
            }
        }

        fn parse_array(&mut self) -> Result<JsonVal, String> {
            self.pos += 1;
            let mut items = Vec::new();
            self.skip_ws();
            if self.bytes.get(self.pos) == Some(&b']') {
                self.pos += 1;
                return Ok(JsonVal::Array(items));
            }
            loop {
                items.push(self.parse_value()?);
                self.skip_ws();
                match self.bytes.get(self.pos) {
                    Some(&b',') => self.pos += 1,
                    Some(&b']') => {
                        self.pos += 1;
                        return Ok(JsonVal::Array(items));
                    }
                    _ => return Err(format!("expected ',' or ']' at {}", self.pos)),
                }
            }
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.bytes.get(self.pos) != Some(&b'"') {
                return Err(format!("expected '\"' at {}", self.pos));
            }
            self.pos += 1;
            let mut out = String::new();
            while let Some(&b) = self.bytes.get(self.pos) {
                match b {
                    b'"' => {
                        self.pos += 1;
                        return Ok(out);
                    }
                    b'\\' => {
                        self.pos += 1;
                        let &esc = self
                            .bytes
                            .get(self.pos)
                            .ok_or_else(|| "truncated escape".to_owned())?;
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
                                let hex_slice = self
                                    .bytes
                                    .get(self.pos..self.pos + 4)
                                    .ok_or_else(|| "truncated \\u escape".to_owned())?;
                                let hex_str = std::str::from_utf8(hex_slice)
                                    .map_err(|_| "invalid utf8 in \\u escape".to_owned())?;
                                let code = u32::from_str_radix(hex_str, 16)
                                    .map_err(|_| format!("invalid hex {hex_str}"))?;
                                let ch = char::from_u32(code)
                                    .ok_or_else(|| format!("invalid scalar {code}"))?;
                                out.push(ch);
                                self.pos += 4;
                            }
                            other => return Err(format!("invalid escape byte {other}")),
                        }
                    }
                    0x00..=0x1F => {
                        return Err(format!("unescaped control byte {b} at {}", self.pos));
                    }
                    _ => {
                        let tail = std::str::from_utf8(&self.bytes[self.pos..])
                            .map_err(|_| "invalid utf8".to_owned())?;
                        let ch = tail
                            .chars()
                            .next()
                            .ok_or_else(|| "unexpected eof".to_owned())?;
                        out.push(ch);
                        self.pos += ch.len_utf8();
                    }
                }
            }
            Err("unterminated string".to_owned())
        }

        fn parse_number(&mut self) -> Result<JsonVal, String> {
            let start = self.pos;
            while let Some(&b) = self.bytes.get(self.pos) {
                if matches!(b, b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9') {
                    self.pos += 1;
                } else {
                    break;
                }
            }
            let raw = std::str::from_utf8(&self.bytes[start..self.pos])
                .map_err(|_| "invalid utf8 number".to_owned())?;
            let num: f64 = raw
                .parse()
                .map_err(|_| format!("invalid json number '{raw}'"))?;
            if !num.is_finite() {
                return Err(format!("non-finite json number '{raw}'"));
            }
            Ok(JsonVal::Number(num))
        }
    }

    fn as_object(val: &JsonVal) -> &BTreeMap<String, JsonVal> {
        match val {
            JsonVal::Object(map) => Some(map),
            _ => None,
        }
        .expect("expected JSON object")
    }

    fn as_array(val: &JsonVal) -> &[JsonVal] {
        match val {
            JsonVal::Array(items) => Some(items.as_slice()),
            _ => None,
        }
        .expect("expected JSON array")
    }

    fn keys_of(map: &BTreeMap<String, JsonVal>) -> Vec<&str> {
        map.keys().map(String::as_str).collect()
    }

    #[test]
    fn crc32_ieee_matches_standard_vectors() {
        assert_eq!(crc32_ieee(b""), 0x0000_0000);
        assert_eq!(crc32_ieee(b"123456789"), 0xCBF4_3926);
        assert_ne!(crc32_ieee(b"123456789"), crc32_ieee(b"123456788"));
    }

    #[test]
    fn encode_decode_cat0_roundtrips_bit_for_bit() {
        let payload = sample_payload();
        let encoded = encode_cat0(&payload);

        assert_eq!(encoded.len(), HEADER_LEN + BODY_LEN);
        assert_eq!(&encoded[0..4], &SAVE_MAGIC);
        assert_eq!(&encoded[4..6], &SAVE_VERSION.to_le_bytes());
        assert_eq!(&encoded[6..8], &0_u16.to_le_bytes());
        assert_eq!(
            &encoded[8..12],
            &crc32_ieee(&encoded[HEADER_LEN..]).to_le_bytes()
        );

        let decoded = decode_cat0(&encoded).expect("valid CAT0 payload must decode");
        assert_payload_bit_exact(&decoded, &payload);
    }

    #[test]
    fn encode_decode_cat0_covers_all_enum_variants() {
        let mut payload = sample_payload();
        for breed in BreedArchetypeId::ALL {
            payload.breed_id = breed;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("breed roundtrip");
            assert_eq!(decoded.breed_id, breed);
        }
        for stage in SleepStage::ALL {
            payload.sleep_stage = stage;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("sleep stage roundtrip");
            assert_eq!(decoded.sleep_stage, stage);
        }
        for posture in PostureState::ALL {
            payload.posture = posture;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("posture roundtrip");
            assert_eq!(decoded.posture, posture);
        }
        for anchor in RoomAnchorId::ALL {
            payload.anchor = anchor;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("anchor roundtrip");
            assert_eq!(decoded.anchor, anchor);
        }
        for intention in IntentionKind::ALL {
            payload.intention = intention;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("intention roundtrip");
            assert_eq!(decoded.intention, intention);
        }
        for food in [
            FoodKind::None,
            FoodKind::Wet,
            FoodKind::DryKibble,
            FoodKind::Treat,
        ] {
            payload.food_kind = food;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("food roundtrip");
            assert_eq!(decoded.food_kind, food);
        }
        for lamp in [LampMode::Auto, LampMode::ForceOn, LampMode::ForceOff] {
            payload.lamp_mode = lamp;
            let decoded = decode_cat0(&encode_cat0(&payload)).expect("lamp roundtrip");
            assert_eq!(decoded.lamp_mode, lamp);
        }
    }

    #[test]
    fn decode_cat0_rejects_corrupted_byte_with_checksum_mismatch() {
        let mut encoded = encode_cat0(&sample_payload());
        encoded[HEADER_LEN + 17] ^= 0x01;
        assert_eq!(decode_cat0(&encoded), Err(SaveError::ChecksumMismatch));

        let mut bad_crc = encode_cat0(&sample_payload());
        bad_crc[9] ^= 0x80;
        assert_eq!(decode_cat0(&bad_crc), Err(SaveError::ChecksumMismatch));
    }

    #[test]
    fn decode_cat0_rejects_bad_magic_and_version_and_truncation() {
        let encoded = encode_cat0(&sample_payload());

        assert_eq!(decode_cat0(&[]), Err(SaveError::TooShort));
        assert_eq!(decode_cat0(&encoded[..3]), Err(SaveError::TooShort));
        assert_eq!(
            decode_cat0(&encoded[..HEADER_LEN]),
            Err(SaveError::TooShort)
        );
        assert_eq!(
            decode_cat0(&encoded[..encoded.len() - 1]),
            Err(SaveError::TooShort)
        );

        let mut bad_magic = encoded.clone();
        bad_magic[3] = b'9';
        assert_eq!(decode_cat0(&bad_magic), Err(SaveError::BadMagic));

        let mut bad_version = encoded.clone();
        bad_version[4..6].copy_from_slice(&99_u16.to_le_bytes());
        assert_eq!(
            decode_cat0(&bad_version),
            Err(SaveError::UnsupportedVersion)
        );

        let mut zero_version = encoded;
        zero_version[4..6].copy_from_slice(&0_u16.to_le_bytes());
        assert_eq!(
            decode_cat0(&zero_version),
            Err(SaveError::UnsupportedVersion)
        );
    }

    #[test]
    fn decode_cat0_rejects_invalid_fields_and_non_finite_floats() {
        let mut with_extra = encode_cat0(&sample_payload());
        with_extra.push(0);
        recompute_crc(&mut with_extra);
        assert_eq!(decode_cat0(&with_extra), Err(SaveError::InvalidField));

        let mut bad_flags = encode_cat0(&sample_payload());
        bad_flags[6..8].copy_from_slice(&1_u16.to_le_bytes());
        assert_eq!(decode_cat0(&bad_flags), Err(SaveError::InvalidField));

        let mut bad_breed = encode_cat0(&sample_payload());
        bad_breed[HEADER_LEN] = 99;
        recompute_crc(&mut bad_breed);
        assert_eq!(decode_cat0(&bad_breed), Err(SaveError::InvalidField));

        let mut bad_bool = encode_cat0(&sample_payload());
        bad_bool[HEADER_LEN + 96] = 2;
        recompute_crc(&mut bad_bool);
        assert_eq!(decode_cat0(&bad_bool), Err(SaveError::InvalidField));

        let mut nan_payload = sample_payload();
        nan_payload.drives.hunger = f32::NAN;
        assert_eq!(
            decode_cat0(&encode_cat0(&nan_payload)),
            Err(SaveError::InvalidField)
        );

        let mut inf_payload = sample_payload();
        inf_payload.routine_bins[47] = f32::INFINITY;
        assert_eq!(
            decode_cat0(&encode_cat0(&inf_payload)),
            Err(SaveError::InvalidField)
        );

        let mut neg_inf_payload = sample_payload();
        neg_inf_payload.cat_y = f32::NEG_INFINITY;
        assert_eq!(
            decode_cat0(&encode_cat0(&neg_inf_payload)),
            Err(SaveError::InvalidField)
        );
    }

    #[test]
    fn safe_offline_delta_secs_clamps_rollback_cap_and_zero_guilt() {
        let base_ms = 1_700_000_000_000_u64;
        assert_eq!(
            safe_offline_delta_secs(base_ms, base_ms - 50_000),
            (0, false)
        );
        assert_eq!(safe_offline_delta_secs(base_ms, base_ms), (0, false));
        assert_eq!(safe_offline_delta_secs(base_ms, base_ms + 999), (0, false));
        assert_eq!(
            safe_offline_delta_secs(base_ms, base_ms + 64_799_000),
            (64_799, false)
        );
        assert_eq!(
            safe_offline_delta_secs(base_ms, base_ms + 64_800_000),
            (64_800, true)
        );
        assert_eq!(
            safe_offline_delta_secs(base_ms, base_ms + 86_400_000),
            (86_400, true)
        );
        assert_eq!(
            safe_offline_delta_secs(base_ms, base_ms + 72 * 3_600_000),
            (MAX_OFFLINE_CATCHUP_SECS, true)
        );
        assert_eq!(
            safe_offline_delta_secs(0, u64::MAX),
            (MAX_OFFLINE_CATCHUP_SECS, true)
        );
    }

    const EXPECTED_TIME_KEYS: &[&str] = &[
        "ambient_lux",
        "days_together",
        "lamp_on",
        "local_hour",
        "sun_elevation_deg",
        "sunbeam_h",
        "sunbeam_w",
        "sunbeam_warmth",
        "sunbeam_x",
        "sunbeam_y",
        "target_fps",
    ];
    const EXPECTED_BREED_KEYS: &[&str] = &[
        "agouti_sheen",
        "belly_rgb",
        "body_stockiness",
        "coat_pattern",
        "colorpoint",
        "ear_scale",
        "eye_rgb",
        "eye_rgb_right",
        "fur_plushness",
        "gait_speed_mul",
        "grooming_freq_mul",
        "head_roundness",
        "id",
        "lap_flop_tendency",
        "name",
        "nose_rgb",
        "personal_space",
        "primary_rgb",
        "purr_hz",
        "secondary_rgb",
        "short_tagline",
        "voice_breathiness",
        "voice_pitch_mul",
        "white_spotting",
    ];
    const EXPECTED_CAT_KEYS: &[&str] = &[
        "action",
        "action_phase",
        "anchor",
        "back_skin_ripple",
        "blink_mode",
        "body_tension",
        "breath_expand",
        "breathing_bpm",
        "breathing_phase",
        "coat_gloss",
        "ear_flatten",
        "ear_l_pitch",
        "ear_l_yaw",
        "ear_left_angle",
        "ear_r_pitch",
        "ear_r_yaw",
        "ear_right_angle",
        "eye_pitch",
        "eye_yaw",
        "eyelid_lo_l",
        "eyelid_lo_r",
        "eyelid_open",
        "eyelid_up_l",
        "eyelid_up_r",
        "facing_right",
        "fur_strokes",
        "gaze_x",
        "gaze_y",
        "head_pitch",
        "head_roll",
        "head_yaw",
        "intention",
        "jaw_open",
        "look_target_x",
        "look_target_y",
        "move_speed",
        "overstim_stage",
        "posture",
        "pupil_dilation",
        "rem_twitch",
        "skin_ripple",
        "sleep_stage",
        "sulk_timer_s",
        "tail_curl",
        "tail_elevation",
        "tail_hook",
        "tail_puff",
        "tail_sway",
        "tail_tip_flick",
        "tail_tuck",
        "target_x",
        "target_y",
        "telegraph_s",
        "vx",
        "vy",
        "welcome_home_active",
        "whisker_spread",
        "x",
        "y",
    ];
    const EXPECTED_DRIVES_KEYS: &[&str] = &[
        "affection",
        "arousal",
        "grooming_need",
        "hunger",
        "predatory_energy",
        "sleep_pressure",
        "social_need",
        "stimulation_load",
        "thirst",
        "trust",
        "valence",
    ];
    const EXPECTED_ROOM_KEYS: &[&str] = &[
        "bowl_shallow",
        "food_fill",
        "food_freshness",
        "food_kind",
        "fountain_active",
        "toy_active",
        "toy_x",
        "toy_y",
        "tray_tidy",
        "water_fill",
        "water_separated",
    ];
    const EXPECTED_AUDIO_KEYS: &[&str] = &[
        "audio_events",
        "breathing_phase",
        "foley_event",
        "foley_seq",
        "purr_intensity",
        "solicitation_weight",
        "vocal_event",
        "vocal_seq",
    ];
    const EXPECTED_RECAP_KEYS: &[&str] = &["offline_summary", "status_line", "warning_cue"];

    #[test]
    fn snapshot_to_json_emits_exact_contract_keys() {
        let json = snapshot_to_json(&sample_frame_snapshot());
        let parsed = JsonParser::parse_all(&json).expect("snapshot_to_json must emit valid JSON");
        let root = as_object(&parsed);

        assert_eq!(
            keys_of(root),
            vec!["audio", "breed", "cat", "drives", "recap", "room", "time"]
        );
        assert_eq!(
            keys_of(as_object(root.get("time").expect("time key"))),
            EXPECTED_TIME_KEYS
        );
        assert_eq!(
            keys_of(as_object(root.get("breed").expect("breed key"))),
            EXPECTED_BREED_KEYS
        );
        assert_eq!(
            keys_of(as_object(root.get("cat").expect("cat key"))),
            EXPECTED_CAT_KEYS
        );
        assert_eq!(
            keys_of(as_object(root.get("drives").expect("drives key"))),
            EXPECTED_DRIVES_KEYS
        );
        assert_eq!(
            keys_of(as_object(root.get("room").expect("room key"))),
            EXPECTED_ROOM_KEYS
        );
        assert_eq!(
            keys_of(as_object(root.get("audio").expect("audio key"))),
            EXPECTED_AUDIO_KEYS
        );
        assert_eq!(
            keys_of(as_object(root.get("recap").expect("recap key"))),
            EXPECTED_RECAP_KEYS
        );
    }

    #[test]
    fn snapshot_to_json_encodes_values_enums_arrays_and_escapes() {
        let json = snapshot_to_json(&sample_frame_snapshot());
        let parsed = JsonParser::parse_all(&json).expect("snapshot_to_json must emit valid JSON");
        let root = as_object(&parsed);

        let time_obj = as_object(root.get("time").expect("time key"));
        assert_eq!(time_obj.get("lamp_on"), Some(&JsonVal::Bool(false)));
        assert_eq!(time_obj.get("target_fps"), Some(&JsonVal::Number(60.0)));
        assert_eq!(time_obj.get("days_together"), Some(&JsonVal::Number(14.0)));

        let breed_obj = as_object(root.get("breed").expect("breed key"));
        assert_eq!(
            breed_obj.get("id"),
            Some(&JsonVal::Number(f64::from(
                BreedArchetypeId::RussianBlue.as_u8()
            )))
        );
        assert_eq!(
            breed_obj.get("coat_pattern"),
            Some(&JsonVal::String("RussianBlue".to_owned()))
        );
        assert_eq!(
            breed_obj.get("short_tagline"),
            Some(&JsonVal::String(
                "Velvet shadow with \"silver\" tips".to_owned()
            ))
        );
        assert_eq!(
            breed_obj.get("primary_rgb"),
            Some(&JsonVal::Array(vec![
                JsonVal::Number(108.0),
                JsonVal::Number(122.0),
                JsonVal::Number(138.0),
            ]))
        );

        let cat_obj = as_object(root.get("cat").expect("cat key"));
        assert_eq!(
            cat_obj.get("anchor"),
            Some(&JsonVal::String("SunbeamRug".to_owned()))
        );
        assert_eq!(
            cat_obj.get("posture"),
            Some(&JsonVal::String("Loaf".to_owned()))
        );
        assert_eq!(
            cat_obj.get("sleep_stage"),
            Some(&JsonVal::String("Drowsy".to_owned()))
        );
        assert_eq!(
            cat_obj.get("action"),
            Some(&JsonVal::String("HeadBunt".to_owned()))
        );
        assert_eq!(
            cat_obj.get("intention"),
            Some(&JsonVal::String("SunbeamNap".to_owned()))
        );
        assert_eq!(
            cat_obj.get("blink_mode"),
            Some(&JsonVal::String("SlowBlink".to_owned()))
        );
        assert_eq!(cat_obj.get("overstim_stage"), Some(&JsonVal::Number(2.0)));

        let strokes = as_array(cat_obj.get("fur_strokes").expect("fur_strokes key"));
        assert_eq!(strokes.len(), 2);
        let first_stroke = as_object(&strokes[0]);
        assert_eq!(keys_of(first_stroke), vec!["dx", "dy", "strength", "zone"]);
        assert_eq!(first_stroke.get("zone"), Some(&JsonVal::Number(1.0)));

        let room_obj = as_object(root.get("room").expect("room key"));
        assert_eq!(
            room_obj.get("food_kind"),
            Some(&JsonVal::String("DryKibble".to_owned()))
        );
        assert_eq!(room_obj.get("bowl_shallow"), Some(&JsonVal::Bool(true)));
        assert_eq!(room_obj.get("water_separated"), Some(&JsonVal::Bool(true)));
        assert_eq!(room_obj.get("fountain_active"), Some(&JsonVal::Bool(true)));
        assert_eq!(room_obj.get("toy_active"), Some(&JsonVal::Bool(false)));

        let audio_obj = as_object(root.get("audio").expect("audio key"));
        let recap_obj = as_object(root.get("recap").expect("recap key"));
        assert_audio_and_recap_json(audio_obj, recap_obj, &json);
    }

    fn assert_audio_and_recap_json(
        audio_obj: &BTreeMap<String, JsonVal>,
        recap_obj: &BTreeMap<String, JsonVal>,
        json: &str,
    ) {
        assert_eq!(
            audio_obj.get("vocal_event"),
            Some(&JsonVal::String("TrillGreet".to_owned()))
        );
        assert_eq!(audio_obj.get("vocal_seq"), Some(&JsonVal::Number(7.0)));
        assert_eq!(
            audio_obj.get("foley_event"),
            Some(&JsonVal::String("PawStep".to_owned()))
        );
        assert_eq!(audio_obj.get("foley_seq"), Some(&JsonVal::Number(19.0)));
        let audio_events = as_array(audio_obj.get("audio_events").expect("audio_events key"));
        assert_eq!(audio_events.len(), 1);
        let ev0 = as_object(&audio_events[0]);
        assert_eq!(
            keys_of(ev0),
            vec![
                "category",
                "intensity",
                "kind",
                "pitch_mul",
                "seq",
                "surface"
            ]
        );

        assert_eq!(
            recap_obj.get("status_line"),
            Some(&JsonVal::String(
                "Basking in \"golden\" light\\rug".to_owned()
            ))
        );
        assert_eq!(
            recap_obj.get("offline_summary"),
            Some(&JsonVal::String(
                "Napped by the window\nThen stretched\tquietly\u{0001}".to_owned()
            ))
        );
        assert!(json.contains("\\\"golden\\\""));
        assert!(json.contains("\\\\rug"));
        assert!(json.contains("\\u0001"));
    }

    #[test]
    fn snapshot_to_json_sanitizes_non_finite_and_negative_zero_floats() {
        let mut snap = sample_frame_snapshot();
        snap.cat.x = f32::NAN;
        snap.cat.y = f32::INFINITY;
        snap.cat.vx = f32::NEG_INFINITY;
        snap.cat.vy = -0.0;
        snap.cat.fur_strokes.clear();

        let json = snapshot_to_json(&snap);
        assert!(!json.contains("NaN"));
        assert!(!json.contains("inf"));
        assert!(!json.contains("-0,"));
        assert!(json.contains("\"fur_strokes\":[]"));

        let parsed = JsonParser::parse_all(&json).expect("sanitized snapshot must be valid JSON");
        let root = as_object(&parsed);
        let cat_obj = as_object(root.get("cat").expect("cat key"));
        assert_eq!(cat_obj.get("x"), Some(&JsonVal::Number(0.0)));
        assert_eq!(cat_obj.get("y"), Some(&JsonVal::Number(0.0)));
        assert_eq!(cat_obj.get("vx"), Some(&JsonVal::Number(0.0)));
        assert_eq!(cat_obj.get("vy"), Some(&JsonVal::Number(0.0)));
    }

    #[test]
    fn decode_cat0_migrates_legacy_v1_saves_with_legacy_breed_ids() {
        let v2 = encode_cat0(&sample_payload());
        let mut v1 = Vec::with_capacity(HEADER_LEN + BODY_LEN_V1);
        v1.extend_from_slice(&SAVE_MAGIC);
        v1.extend_from_slice(&1_u16.to_le_bytes());
        v1.extend_from_slice(&0_u16.to_le_bytes());
        v1.extend_from_slice(&0_u32.to_le_bytes());
        v1.extend_from_slice(&v2[HEADER_LEN..HEADER_LEN + BODY_LEN_V1]);
        let legacy_siamese = 6_u8;
        let legacy_orange_tabby = 0_u8;

        v1[HEADER_LEN] = legacy_siamese;
        recompute_crc(&mut v1);

        let decoded = decode_cat0(&v1).expect("legacy CAT0 v1 must decode");
        assert_eq!(decoded.breed_id, BreedArchetypeId::Siamese);
        assert_eq!(decoded.adoption_seed, decoded.rng_seed);
        assert_eq!(decoded.gut_buffer_kcal.to_bits(), 0.0_f32.to_bits());
        assert_eq!(decoded.sulk_timer_s.to_bits(), 0.0_f32.to_bits());

        v1[HEADER_LEN] = legacy_orange_tabby;
        recompute_crc(&mut v1);
        let decoded_orange = decode_cat0(&v1).expect("legacy v1 code 0 must decode");
        assert_eq!(
            decoded_orange.breed_id,
            BreedArchetypeId::OrangeMackerelTabby
        );
    }
}
