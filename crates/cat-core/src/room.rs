use std::f32::consts::PI;

use crate::types::{FoodKind, LampMode, RoomAnchorId, RoomSnapshot};

const SUNRISE_HOUR: f32 = 6.0;
const SUNSET_HOUR: f32 = 19.5;
const DAYLIGHT_SPAN_HOURS: f32 = SUNSET_HOUR - SUNRISE_HOUR;
const SOLAR_NOON_HOUR: f32 = 12.75;
const SOLAR_PEAK_DEG: f32 = 58.0;
const TWILIGHT_HORIZON_DEG: f32 = 6.0;
const SUNBEAM_WARMTH_ANCHOR_THRESHOLD: f32 = 0.25;
const AUTO_LAMP_DAWN_HOUR: f32 = 6.5;
const AUTO_LAMP_DUSK_HOUR: f32 = 18.5;
const WET_FRESHNESS_DECAY_SECS: f32 = 12_600.0;
const TREAT_FRESHNESS_DECAY_SECS: f32 = 14_400.0;
const DRY_FRESHNESS_DECAY_SECS: f32 = 172_800.0;
const WATER_EVAP_PER_SEC: f32 = 0.18 / 86_400.0;
const TRAY_DECAY_PER_SEC: f32 = 0.24 / 86_400.0;
const EMPTY_BOWL_THRESHOLD: f32 = 0.01;
const EDIBLE_FOOD_FILL_MIN: f32 = 0.02;
const WET_STALE_FRESHNESS_THRESHOLD: f32 = 0.15;

/// Analytic solar projection, sunbeam rectangle, and room illumination state.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SolarState {
    pub sun_elevation_deg: f32,
    pub sunbeam_x: f32,
    pub sunbeam_y: f32,
    pub sunbeam_w: f32,
    pub sunbeam_h: f32,
    pub sunbeam_warmth: f32,
    pub ambient_lux: f32,
    pub lamp_on: bool,
}

/// Mutable room environment state for food, water, lamp, and litter tray.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct RoomState {
    pub food_kind: FoodKind,
    pub food_fill: f32,
    pub food_freshness: f32,
    pub bowl_shallow: bool,
    pub water_fill: f32,
    pub water_separated: bool,
    pub fountain_active: bool,
    pub lamp_mode: LampMode,
    pub tray_tidy: f32,
}

impl Default for RoomState {
    fn default() -> Self {
        Self::new_default()
    }
}

impl RoomState {
    /// Creates the default welcoming room setup with fresh wet food and separated fountain water.
    #[must_use]
    pub const fn new_default() -> Self {
        Self {
            food_kind: FoodKind::Wet,
            food_fill: 0.75,
            food_freshness: 1.0,
            bowl_shallow: true,
            water_fill: 0.90,
            water_separated: true,
            fountain_active: true,
            lamp_mode: LampMode::Auto,
            tray_tidy: 0.92,
        }
    }

    /// Returns the normalized `(0..1, 0..1)` room coordinates for `id`, tracking live sunbeams and water placement.
    #[must_use]
    pub fn anchor_pos(&self, id: RoomAnchorId, solar: &SolarState) -> (f32, f32) {
        match id {
            RoomAnchorId::WindowPerch => (0.21, 0.39),
            RoomAnchorId::Armchair => (0.14, 0.65),
            RoomAnchorId::SunbeamRug => {
                if solar.sunbeam_warmth > SUNBEAM_WARMTH_ANCHOR_THRESHOLD {
                    (solar.sunbeam_x, solar.sunbeam_y)
                } else {
                    (0.48, 0.70)
                }
            }
            RoomAnchorId::RoomCenter => (0.50, 0.68),
            RoomAnchorId::FoodMat => (0.34, 0.85),
            RoomAnchorId::WaterStation => {
                if self.water_separated {
                    (0.63, 0.85)
                } else {
                    (0.41, 0.86)
                }
            }
            RoomAnchorId::ScratchPost => (0.74, 0.57),
            RoomAnchorId::CardboardBox => (0.84, 0.70),
            RoomAnchorId::TidyCorner => (0.88, 0.56),
        }
    }

    /// Computes analytic solar elevation, drifting rug sunbeam geometry, lamp state, and room lux for `local_hour`.
    #[must_use]
    pub fn compute_solar(&self, local_hour: f32) -> SolarState {
        let hour = normalize_hour(local_hour);
        let hour_angle = (hour - SOLAR_NOON_HOUR) * (PI / 12.0);
        let sunrise_cos = (0.5 * DAYLIGHT_SPAN_HOURS * (PI / 12.0)).cos();
        let peak_sin = SOLAR_PEAK_DEG.to_radians().sin();
        let amplitude = peak_sin / (1.0 - sunrise_cos);
        let offset = -amplitude * sunrise_cos;
        let sin_elev = (offset + amplitude * hour_angle.cos()).clamp(-1.0, 1.0);
        let sun_elevation_deg = sin_elev.asin().to_degrees();

        let day_progress = ((hour - SUNRISE_HOUR) / DAYLIGHT_SPAN_HOURS).clamp(0.0, 1.0);
        let elev_norm = (sun_elevation_deg.max(0.0) / SOLAR_PEAK_DEG).clamp(0.0, 1.0);

        let sunbeam_x = (0.36 + 0.22 * day_progress).clamp(0.36, 0.58);
        let sunbeam_y = (0.72 - 0.06 * elev_norm).clamp(0.66, 0.72);
        let sunbeam_w = (0.28 - 0.06 * elev_norm).clamp(0.22, 0.28);
        let sunbeam_h = (0.14 + 0.04 * elev_norm).clamp(0.14, 0.18);

        let sunbeam_warmth = if sun_elevation_deg > 0.0 {
            let base_warmth = elev_norm.powf(0.65);
            let afternoon_delta = (hour - 15.0) / 2.8;
            let afternoon_boost = 0.22 * (-0.5 * afternoon_delta * afternoon_delta).exp();
            (base_warmth * (0.85 + afternoon_boost)).clamp(0.0, 1.0)
        } else {
            0.0
        };

        let lamp_on = match self.lamp_mode {
            LampMode::ForceOn => true,
            LampMode::ForceOff => false,
            LampMode::Auto => !(AUTO_LAMP_DAWN_HOUR..AUTO_LAMP_DUSK_HOUR).contains(&hour),
        };

        let twilight =
            ((sun_elevation_deg + TWILIGHT_HORIZON_DEG) / TWILIGHT_HORIZON_DEG).clamp(0.0, 1.0);
        let daylight = if sun_elevation_deg > 0.0 {
            0.10 + 0.77 * elev_norm.powf(0.75)
        } else {
            0.10 * twilight * twilight
        };
        let lamp_bounce = if lamp_on {
            0.20 * (1.0 - 0.85 * elev_norm)
        } else {
            0.0
        };
        let ambient_lux = (0.08 + daylight + lamp_bounce).clamp(0.08, 0.95);

        SolarState {
            sun_elevation_deg,
            sunbeam_x,
            sunbeam_y,
            sunbeam_w,
            sunbeam_h,
            sunbeam_warmth,
            ambient_lux,
            lamp_on,
        }
    }

    /// Advances food freshness decay, gentle water evaporation, and ambient litter tray usage by `dt_secs`.
    pub fn step(&mut self, dt_secs: f32) {
        if !dt_secs.is_finite() || dt_secs <= 0.0 {
            return;
        }

        if self.food_fill <= 0.0 {
            self.food_kind = FoodKind::None;
            self.food_fill = 0.0;
            self.food_freshness = 0.0;
        } else {
            let decay_secs = match self.food_kind {
                FoodKind::None => {
                    self.food_fill = 0.0;
                    self.food_freshness = 0.0;
                    None
                }
                FoodKind::Wet => Some(WET_FRESHNESS_DECAY_SECS),
                FoodKind::Treat => Some(TREAT_FRESHNESS_DECAY_SECS),
                FoodKind::DryKibble => Some(DRY_FRESHNESS_DECAY_SECS),
            };
            if let Some(span_secs) = decay_secs {
                self.food_freshness = (self.food_freshness - dt_secs / span_secs).clamp(0.0, 1.0);
            }
        }

        self.water_fill = (self.water_fill - WATER_EVAP_PER_SEC * dt_secs).clamp(0.0, 1.0);
        if self.water_fill <= EMPTY_BOWL_THRESHOLD {
            self.water_fill = 0.0;
            self.fountain_active = false;
        }

        self.tray_tidy = (self.tray_tidy - TRAY_DECAY_PER_SEC * dt_secs).clamp(0.0, 1.0);
    }

    /// Serves a fresh full bowl of `kind`, or clears the bowl when `FoodKind::None` is passed.
    pub fn serve_food(&mut self, kind: FoodKind) {
        self.food_kind = kind;
        if kind == FoodKind::None {
            self.food_fill = 0.0;
            self.food_freshness = 0.0;
        } else {
            self.food_fill = 1.0;
            self.food_freshness = 1.0;
        }
    }

    /// Refills the water station to full capacity and activates the flowing fountain.
    pub fn refresh_water(&mut self) {
        self.water_fill = 1.0;
        self.fountain_active = true;
    }

    /// Moves the water station between separated across the room and beside the food mat.
    pub fn toggle_water_placement(&mut self) {
        self.water_separated = !self.water_separated;
    }

    /// Toggles the food dish between whisker-friendly shallow and deep bowl styles.
    pub fn toggle_bowl_style(&mut self) {
        self.bowl_shallow = !self.bowl_shallow;
    }

    /// Cycles the table lamp mode through `Auto -> ForceOn -> ForceOff -> Auto`.
    pub fn toggle_lamp(&mut self) {
        self.lamp_mode = self.lamp_mode.next();
    }

    /// Restores the litter tray cleanliness to full (`1.0`).
    pub fn tidy_tray(&mut self) {
        self.tray_tidy = 1.0;
    }

    /// Drains up to `requested` food from the bowl, clearing `food_kind` to `FoodKind::None` at `<= 0.01`.
    pub fn consume_food(&mut self, requested: f32) -> (FoodKind, f32) {
        if self.food_kind == FoodKind::None
            || !requested.is_finite()
            || requested <= 0.0
            || self.food_fill <= 0.0
        {
            return (FoodKind::None, 0.0);
        }

        let kind = self.food_kind;
        let consumed = requested.min(self.food_fill);
        self.food_fill = (self.food_fill - consumed).max(0.0);
        if self.food_fill <= EMPTY_BOWL_THRESHOLD {
            self.food_fill = 0.0;
            self.food_freshness = 0.0;
            self.food_kind = FoodKind::None;
        }
        (kind, consumed)
    }

    /// Drains up to `requested` water from the water station and returns the amount consumed.
    pub fn consume_water(&mut self, requested: f32) -> f32 {
        if !requested.is_finite() || requested <= 0.0 || self.water_fill <= 0.0 {
            return 0.0;
        }

        let consumed = requested.min(self.water_fill);
        self.water_fill = (self.water_fill - consumed).max(0.0);
        if self.water_fill <= EMPTY_BOWL_THRESHOLD {
            self.water_fill = 0.0;
            self.fountain_active = false;
        }
        consumed
    }

    /// Returns `true` when the bowl holds edible food (non-empty, above `0.02`, and moist food not stale).
    #[must_use]
    pub fn has_edible_food(&self) -> bool {
        if self.food_fill <= EDIBLE_FOOD_FILL_MIN {
            return false;
        }
        match self.food_kind {
            FoodKind::None => false,
            FoodKind::Wet | FoodKind::Treat => self.food_freshness > WET_STALE_FRESHNESS_THRESHOLD,
            FoodKind::DryKibble => true,
        }
    }

    /// Builds a wire `RoomSnapshot` combining room station states with the live toy coordinates.
    #[must_use]
    pub fn to_snapshot(&self, toy_active: bool, toy_x: f32, toy_y: f32) -> RoomSnapshot {
        RoomSnapshot {
            food_kind: self.food_kind,
            food_fill: self.food_fill,
            food_freshness: self.food_freshness,
            bowl_shallow: self.bowl_shallow,
            water_fill: self.water_fill,
            water_separated: self.water_separated,
            fountain_active: self.fountain_active,
            toy_active,
            toy_x: toy_x.clamp(0.0, 1.0),
            toy_y: toy_y.clamp(0.0, 1.0),
            tray_tidy: self.tray_tidy,
        }
    }
}

fn normalize_hour(local_hour: f32) -> f32 {
    if !local_hour.is_finite() {
        return 12.0;
    }
    let wrapped = local_hour.rem_euclid(24.0);
    if wrapped >= 24.0 {
        return 0.0;
    }
    wrapped
}

#[cfg(test)]
mod tests {
    use super::*;

    fn approx_eq(a: f32, b: f32, eps: f32) -> bool {
        (a - b).abs() <= eps
    }

    #[test]
    fn default_room_state_matches_initial_setup() {
        let room = RoomState::new_default();
        assert_eq!(room, RoomState::default());
        assert_eq!(room.food_kind, FoodKind::Wet);
        assert!(approx_eq(room.food_fill, 0.75, 1e-6));
        assert!(approx_eq(room.food_freshness, 1.0, 1e-6));
        assert!(room.bowl_shallow);
        assert!(approx_eq(room.water_fill, 0.90, 1e-6));
        assert!(room.water_separated);
        assert!(room.fountain_active);
        assert_eq!(room.lamp_mode, LampMode::Auto);
        assert!(approx_eq(room.tray_tidy, 0.92, 1e-6));
        assert!(room.has_edible_food());
    }

    #[test]
    fn solar_angles_and_lux_follow_dawn_noon_dusk_night_cycle() {
        let mut room = RoomState::new_default();

        let midnight_auto = room.compute_solar(0.0);
        assert!(
            midnight_auto.sun_elevation_deg < -25.0,
            "midnight elevation should be deep below horizon: {}",
            midnight_auto.sun_elevation_deg
        );
        assert!(
            approx_eq(midnight_auto.sunbeam_warmth, 0.0, 1e-6),
            "night sunbeam warmth must be zero: {}",
            midnight_auto.sunbeam_warmth
        );
        assert!(midnight_auto.lamp_on);
        assert!(
            approx_eq(midnight_auto.ambient_lux, 0.28, 0.02),
            "night lamp lux should be ~0.28: {}",
            midnight_auto.ambient_lux
        );

        room.lamp_mode = LampMode::ForceOff;
        let midnight_moonlight = room.compute_solar(0.0);
        assert!(!midnight_moonlight.lamp_on);
        assert!(
            approx_eq(midnight_moonlight.ambient_lux, 0.08, 0.01),
            "moonlight alone lux should be ~0.08: {}",
            midnight_moonlight.ambient_lux
        );

        room.lamp_mode = LampMode::Auto;
        let sunrise = room.compute_solar(6.0);
        let morning = room.compute_solar(9.0);
        let noon = room.compute_solar(13.0);
        let sunset = room.compute_solar(19.5);
        let dusk = room.compute_solar(18.5);
        let night = room.compute_solar(22.0);

        assert!(
            approx_eq(sunrise.sun_elevation_deg, 0.0, 0.2),
            "sunrise elevation should cross horizon near 06:00: {}",
            sunrise.sun_elevation_deg
        );
        assert!(
            morning.sun_elevation_deg > 25.0 && morning.sun_elevation_deg < 45.0,
            "morning elevation should be mid-climb: {}",
            morning.sun_elevation_deg
        );
        assert!(
            approx_eq(noon.sun_elevation_deg, 58.0, 0.5),
            "peak solar elevation near 13:00 should be ~58 deg: {}",
            noon.sun_elevation_deg
        );
        assert!(
            approx_eq(noon.ambient_lux, 0.95, 0.02),
            "midday ambient lux should peak near 0.95: {}",
            noon.ambient_lux
        );
        assert!(
            dusk.sun_elevation_deg > 5.0 && dusk.sun_elevation_deg < 20.0,
            "dusk golden hour elevation should be low positive: {}",
            dusk.sun_elevation_deg
        );
        assert!(
            approx_eq(sunset.sun_elevation_deg, 0.0, 0.2),
            "sunset elevation should cross horizon near 19:30: {}",
            sunset.sun_elevation_deg
        );
        assert!(
            night.sun_elevation_deg < -15.0,
            "late night elevation should be well below horizon: {}",
            night.sun_elevation_deg
        );
        assert!(approx_eq(night.sunbeam_warmth, 0.0, 1e-6));

        let wrapped_neg = room.compute_solar(-2.0);
        assert!(approx_eq(
            wrapped_neg.sun_elevation_deg,
            night.sun_elevation_deg,
            1e-4
        ));
        let wrapped_over = room.compute_solar(37.0);
        assert!(approx_eq(
            wrapped_over.sun_elevation_deg,
            noon.sun_elevation_deg,
            1e-4
        ));
    }

    #[test]
    fn sunbeam_migrates_across_rug_and_anchor_follows_warmth() {
        let room = RoomState::new_default();
        let morning = room.compute_solar(8.0);
        let midday = room.compute_solar(13.0);
        let afternoon = room.compute_solar(17.5);
        let night = room.compute_solar(23.0);

        for solar in [morning, midday, afternoon, night] {
            assert!(
                (0.36..=0.58).contains(&solar.sunbeam_x),
                "sunbeam_x out of rug span: {}",
                solar.sunbeam_x
            );
            assert!(
                (0.66..=0.72).contains(&solar.sunbeam_y),
                "sunbeam_y out of rug span: {}",
                solar.sunbeam_y
            );
            assert!(
                (0.22..=0.28).contains(&solar.sunbeam_w),
                "sunbeam_w out of expected bounds: {}",
                solar.sunbeam_w
            );
            assert!(
                (0.14..=0.18).contains(&solar.sunbeam_h),
                "sunbeam_h out of expected bounds: {}",
                solar.sunbeam_h
            );
        }

        assert!(
            morning.sunbeam_x < midday.sunbeam_x && midday.sunbeam_x < afternoon.sunbeam_x,
            "sunbeam must drift left-to-right across the rug: {} -> {} -> {}",
            morning.sunbeam_x,
            midday.sunbeam_x,
            afternoon.sunbeam_x
        );
        assert!(
            morning.sunbeam_x < 0.41 && afternoon.sunbeam_x > 0.53,
            "sunbeam should sweep from ~0.36 in morning to ~0.58 in late afternoon: {} .. {}",
            morning.sunbeam_x,
            afternoon.sunbeam_x
        );
        assert!(
            midday.sunbeam_warmth > 0.90 && afternoon.sunbeam_warmth > 0.45,
            "midday and golden-hour sunbeam should be warm: {} / {}",
            midday.sunbeam_warmth,
            afternoon.sunbeam_warmth
        );
        assert!(approx_eq(night.sunbeam_warmth, 0.0, 1e-6));

        let warm_anchor = room.anchor_pos(RoomAnchorId::SunbeamRug, &afternoon);
        assert!(approx_eq(warm_anchor.0, afternoon.sunbeam_x, 1e-6));
        assert!(approx_eq(warm_anchor.1, afternoon.sunbeam_y, 1e-6));

        let night_anchor = room.anchor_pos(RoomAnchorId::SunbeamRug, &night);
        assert!(approx_eq(night_anchor.0, 0.48, 1e-6));
        assert!(approx_eq(night_anchor.1, 0.70, 1e-6));
    }

    #[test]
    fn lamp_auto_toggle_and_manual_modes_work_across_boundaries() {
        let mut room = RoomState::new_default();
        assert_eq!(room.lamp_mode, LampMode::Auto);

        assert!(room.compute_solar(0.0).lamp_on);
        assert!(room.compute_solar(6.49).lamp_on);
        assert!(!room.compute_solar(6.5).lamp_on);
        assert!(!room.compute_solar(12.0).lamp_on);
        assert!(!room.compute_solar(18.49).lamp_on);
        assert!(room.compute_solar(18.5).lamp_on);
        assert!(room.compute_solar(23.9).lamp_on);

        room.toggle_lamp();
        assert_eq!(room.lamp_mode, LampMode::ForceOn);
        assert!(room.compute_solar(12.0).lamp_on);
        assert!(room.compute_solar(0.0).lamp_on);

        room.toggle_lamp();
        assert_eq!(room.lamp_mode, LampMode::ForceOff);
        assert!(!room.compute_solar(0.0).lamp_on);
        assert!(!room.compute_solar(21.0).lamp_on);

        room.toggle_lamp();
        assert_eq!(room.lamp_mode, LampMode::Auto);
    }

    #[test]
    fn anchor_coordinates_match_renderer_contract() {
        let mut room = RoomState::new_default();
        let night = room.compute_solar(23.0);

        let expected_static = [
            (RoomAnchorId::WindowPerch, (0.21, 0.39)),
            (RoomAnchorId::Armchair, (0.14, 0.65)),
            (RoomAnchorId::SunbeamRug, (0.48, 0.70)),
            (RoomAnchorId::RoomCenter, (0.50, 0.68)),
            (RoomAnchorId::FoodMat, (0.34, 0.85)),
            (RoomAnchorId::WaterStation, (0.63, 0.85)),
            (RoomAnchorId::ScratchPost, (0.74, 0.57)),
            (RoomAnchorId::CardboardBox, (0.84, 0.70)),
            (RoomAnchorId::TidyCorner, (0.88, 0.56)),
        ];

        for (anchor, expected) in expected_static {
            let actual = room.anchor_pos(anchor, &night);
            assert!(
                approx_eq(actual.0, expected.0, 1e-6) && approx_eq(actual.1, expected.1, 1e-6),
                "anchor {anchor:?} mismatch: got {actual:?}, expected {expected:?}"
            );
        }

        room.toggle_water_placement();
        assert!(!room.water_separated);
        let adjacent_water = room.anchor_pos(RoomAnchorId::WaterStation, &night);
        assert!(
            approx_eq(adjacent_water.0, 0.41, 1e-6) && approx_eq(adjacent_water.1, 0.86, 1e-6),
            "adjacent water station mismatch: got {adjacent_water:?}"
        );
    }

    #[test]
    fn wet_food_decays_in_hours_while_dry_kibble_stays_fresh_past_day() {
        let mut wet_room = RoomState::new_default();
        wet_room.serve_food(FoodKind::Wet);
        let mut dry_room = RoomState::new_default();
        dry_room.serve_food(FoodKind::DryKibble);

        for _ in 0..210 {
            wet_room.step(60.0);
            dry_room.step(60.0);
        }

        assert!(
            wet_room.food_freshness <= 0.15,
            "wet food should be stale after 3.5h: {}",
            wet_room.food_freshness
        );
        assert!(!wet_room.has_edible_food());
        assert!(
            dry_room.food_freshness > 0.90,
            "dry kibble should remain very fresh after 3.5h: {}",
            dry_room.food_freshness
        );
        assert!(dry_room.has_edible_food());

        dry_room.step(86_400.0);
        assert!(
            dry_room.food_freshness > 0.40,
            "dry kibble should remain fresh past 24h: {}",
            dry_room.food_freshness
        );
        assert!(dry_room.has_edible_food());
        assert!(
            dry_room.water_fill < 0.90 && dry_room.water_fill > 0.60,
            "water should evaporate slightly over a day: {}",
            dry_room.water_fill
        );
        assert!(
            dry_room.tray_tidy < 0.92 && dry_room.tray_tidy > 0.55,
            "tray tidy should decay gently over a day: {}",
            dry_room.tray_tidy
        );

        let before = dry_room;
        dry_room.step(0.0);
        dry_room.step(-10.0);
        dry_room.step(f32::NAN);
        assert_eq!(dry_room, before);

        dry_room.tidy_tray();
        dry_room.refresh_water();
        assert!(approx_eq(dry_room.tray_tidy, 1.0, 1e-6));
        assert!(approx_eq(dry_room.water_fill, 1.0, 1e-6));
        assert!(dry_room.fountain_active);
    }

    #[test]
    fn consumption_toggles_and_snapshot_mapping_preserve_invariants() {
        let mut room = RoomState::new_default();
        room.serve_food(FoodKind::Treat);
        assert_eq!(room.food_kind, FoodKind::Treat);
        assert!(approx_eq(room.food_fill, 1.0, 1e-6));
        assert!(approx_eq(room.food_freshness, 1.0, 1e-6));

        let (kind1, ate1) = room.consume_food(0.40);
        assert_eq!(kind1, FoodKind::Treat);
        assert!(approx_eq(ate1, 0.40, 1e-6));
        assert!(approx_eq(room.food_fill, 0.60, 1e-6));
        assert!(room.has_edible_food());

        let (kind2, ate2) = room.consume_food(0.595);
        assert_eq!(kind2, FoodKind::Treat);
        assert!(approx_eq(ate2, 0.595, 1e-6));
        assert_eq!(room.food_kind, FoodKind::None);
        assert!(approx_eq(room.food_fill, 0.0, 1e-6));
        assert!(!room.has_edible_food());

        let (kind3, ate3) = room.consume_food(0.20);
        assert_eq!(kind3, FoodKind::None);
        assert!(approx_eq(ate3, 0.0, 1e-6));

        let drank1 = room.consume_water(0.30);
        assert!(approx_eq(drank1, 0.30, 1e-6));
        assert!(approx_eq(room.water_fill, 0.60, 1e-6));
        assert!(room.fountain_active);

        let drank2 = room.consume_water(0.90);
        assert!(approx_eq(drank2, 0.60, 1e-6));
        assert!(approx_eq(room.water_fill, 0.0, 1e-6));
        assert!(!room.fountain_active);

        room.refresh_water();
        room.toggle_bowl_style();
        room.toggle_water_placement();
        let snap = room.to_snapshot(true, 0.42, 0.63);
        assert_eq!(snap.food_kind, FoodKind::None);
        assert!(approx_eq(snap.food_fill, 0.0, 1e-6));
        assert!(!snap.bowl_shallow);
        assert!(approx_eq(snap.water_fill, 1.0, 1e-6));
        assert!(!snap.water_separated);
        assert!(snap.fountain_active);
        assert!(snap.toy_active);
        assert!(approx_eq(snap.toy_x, 0.42, 1e-6));
        assert!(approx_eq(snap.toy_y, 0.63, 1e-6));
        assert!(approx_eq(snap.tray_tidy, 0.92, 1e-6));
    }
}
