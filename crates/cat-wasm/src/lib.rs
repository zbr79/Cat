#![deny(unsafe_code)]
#![deny(unsafe_op_in_unsafe_fn)]
#![deny(clippy::undocumented_unsafe_blocks)]
#![deny(clippy::multiple_unsafe_ops_per_block)]

pub use cat_core;

use std::alloc::{self, Layout};
use std::ptr;
use std::slice;
use std::sync::Mutex;

use cat_core::CatSimulation;
use cat_core::save::SaveError;
use cat_core::types::{BreedArchetypeId, FoodKind, PetZone};

/// Status codes returned by the WASM C-ABI entrypoints (`0` indicates success).
#[repr(i32)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FfiStatus {
    Ok = 0,
    InvalidArg = 1,
    InternalError = 2,
    Panicked = 3,
    NotInitialized = 4,
    SaveTooShort = 10,
    SaveBadMagic = 11,
    SaveUnsupportedVersion = 12,
    SaveChecksumMismatch = 13,
    SaveInvalidField = 14,
}

impl FfiStatus {
    /// Returns the numeric C-ABI status code for this status variant.
    #[must_use]
    pub const fn as_i32(self) -> i32 {
        match self {
            Self::Ok => 0,
            Self::InvalidArg => 1,
            Self::InternalError => 2,
            Self::Panicked => 3,
            Self::NotInitialized => 4,
            Self::SaveTooShort => 10,
            Self::SaveBadMagic => 11,
            Self::SaveUnsupportedVersion => 12,
            Self::SaveChecksumMismatch => 13,
            Self::SaveInvalidField => 14,
        }
    }
}

#[derive(Debug)]
struct WasmState {
    sim: Option<CatSimulation>,
    snapshot_json: Vec<u8>,
    save_bytes: Vec<u8>,
}

impl WasmState {
    const fn new() -> Self {
        Self {
            sim: None,
            snapshot_json: Vec::new(),
            save_bytes: Vec::new(),
        }
    }

    fn refresh_snapshot(&mut self) {
        if let Some(sim) = self.sim.as_ref() {
            self.snapshot_json = sim.snapshot_json().into_bytes();
        } else {
            self.snapshot_json.clear();
        }
    }
}

static STATE: Mutex<WasmState> = Mutex::new(WasmState::new());

macro_rules! ffi_guard {
    ($body:expr) => {{
        match ::std::panic::catch_unwind(::std::panic::AssertUnwindSafe(|| $body)) {
            Ok(status) => status,
            Err(_) => FfiStatus::Panicked.as_i32(),
        }
    }};
    ($fallback:expr, $body:expr) => {{
        match ::std::panic::catch_unwind(::std::panic::AssertUnwindSafe(|| $body)) {
            Ok(val) => val,
            Err(_) => $fallback,
        }
    }};
}

fn combine_u64_ms(lo: u32, hi: u32) -> u64 {
    (u64::from(hi) << 32) | u64::from(lo)
}

const fn status_from_save_error(err: SaveError) -> FfiStatus {
    match err {
        SaveError::TooShort => FfiStatus::SaveTooShort,
        SaveError::BadMagic => FfiStatus::SaveBadMagic,
        SaveError::UnsupportedVersion => FfiStatus::SaveUnsupportedVersion,
        SaveError::ChecksumMismatch => FfiStatus::SaveChecksumMismatch,
        SaveError::InvalidField => FfiStatus::SaveInvalidField,
    }
}

fn with_sim_mut(refresh_snapshot: bool, f: impl FnOnce(&mut CatSimulation)) -> i32 {
    let Ok(mut state) = STATE.lock() else {
        return FfiStatus::InternalError.as_i32();
    };
    let Some(sim) = state.sim.as_mut() else {
        return FfiStatus::NotInitialized.as_i32();
    };
    f(sim);
    if refresh_snapshot {
        state.refresh_snapshot();
    }
    FfiStatus::Ok.as_i32()
}

/// Allocates `len` byte-aligned bytes in linear memory, returning null when `len == 0` or allocation fails.
#[must_use]
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_alloc(len: usize) -> *mut u8 {
    ffi_guard!(ptr::null_mut(), {
        if len == 0 {
            return ptr::null_mut();
        }
        let Ok(layout) = Layout::from_size_align(len, 1) else {
            return ptr::null_mut();
        };
        // SAFETY: `layout` has non-zero size and alignment 1.
        unsafe { alloc::alloc(layout) }
    })
}

/// Frees a buffer previously allocated by `cat_alloc` with identical `len`.
///
/// # Safety
///
/// If `ptr` is non-null and `len > 0`, `ptr` must have been returned by `cat_alloc(len)` and not
/// previously freed.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cat_dealloc(ptr: *mut u8, len: usize) {
    ffi_guard!((), {
        if ptr.is_null() || len == 0 {
            return;
        }
        let Ok(layout) = Layout::from_size_align(len, 1) else {
            return;
        };
        // SAFETY: caller guarantees `ptr` was allocated by `cat_alloc(len)` with alignment 1.
        unsafe { alloc::dealloc(ptr, layout) };
    });
}

/// Initializes or replaces the active simulation for `breed_id` (`0..=7`), wall-clock timestamp, timezone offset, and deterministic `seed`.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_init(
    breed_id: u32,
    now_utc_ms_lo: u32,
    now_utc_ms_hi: u32,
    tz_offset_min: i32,
    seed: u32,
) -> i32 {
    ffi_guard!({
        let Some(breed) = BreedArchetypeId::from_u32(breed_id) else {
            return FfiStatus::InvalidArg.as_i32();
        };
        let Ok(tz) = i16::try_from(tz_offset_min) else {
            return FfiStatus::InvalidArg.as_i32();
        };
        let now_utc_ms = combine_u64_ms(now_utc_ms_lo, now_utc_ms_hi);
        let sim = CatSimulation::new(breed, now_utc_ms, tz, u64::from(seed));
        let snapshot_json = sim.snapshot_json().into_bytes();

        let Ok(mut state) = STATE.lock() else {
            return FfiStatus::InternalError.as_i32();
        };
        state.sim = Some(sim);
        state.snapshot_json = snapshot_json;
        state.save_bytes.clear();
        FfiStatus::Ok.as_i32()
    })
}

/// Advances the live simulation by `dt_secs` at `now_utc_ms` and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_tick(dt_secs: f32, now_utc_ms_lo: u32, now_utc_ms_hi: u32) -> i32 {
    ffi_guard!({
        if !dt_secs.is_finite() || dt_secs < 0.0 {
            return FfiStatus::InvalidArg.as_i32();
        }
        let now_utc_ms = combine_u64_ms(now_utc_ms_lo, now_utc_ms_hi);
        with_sim_mut(true, |sim| sim.tick(dt_secs, now_utc_ms))
    })
}

/// Switches the active cat companion to `breed_id` (`0..=7`) and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_set_breed(breed_id: u32) -> i32 {
    ffi_guard!({
        let Some(breed) = BreedArchetypeId::from_u32(breed_id) else {
            return FfiStatus::InvalidArg.as_i32();
        };
        with_sim_mut(true, |sim| sim.set_breed(breed))
    })
}

/// Fast-forwards deterministic offline simulation by `elapsed_secs` and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_advance_offline_secs(elapsed_secs: u32) -> i32 {
    ffi_guard!({
        with_sim_mut(true, |sim| {
            sim.advance_offline_secs(u64::from(elapsed_secs));
        })
    })
}

/// Overrides the circadian hour when `hour_0_to_24 >= 0.0`, or resumes live wall-clock time when `< 0.0`.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_set_clock_hour(hour_0_to_24: f32) -> i32 {
    ffi_guard!({
        if !hour_0_to_24.is_finite() {
            return FfiStatus::InvalidArg.as_i32();
        }
        with_sim_mut(true, |sim| sim.set_clock_hour(hour_0_to_24))
    })
}

/// Serves food (`0=Wet`, `1=DryKibble`, `2=Treat`) and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_serve_food(food_kind: u32) -> i32 {
    ffi_guard!({
        let Some(kind) = FoodKind::from_serve_u32(food_kind) else {
            return FfiStatus::InvalidArg.as_i32();
        };
        with_sim_mut(true, |sim| sim.serve_food(kind))
    })
}

/// Refills the water station to full capacity and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_refresh_water() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::refresh_water) })
}

/// Refills the water station to full capacity (v4 canonical alias for `cat_refresh_water`).
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_refill_water() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::refresh_water) })
}

/// Advances the live simulation by `dt_secs` using the internal monotonic clock and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_step(dt_secs: f32) -> i32 {
    ffi_guard!({
        if !dt_secs.is_finite() || dt_secs < 0.0 {
            return FfiStatus::InvalidArg.as_i32();
        }
        with_sim_mut(true, |sim| sim.step(dt_secs))
    })
}

/// Toggles water placement between separated and near-food and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_toggle_water_placement() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::toggle_water_placement) })
}

/// Toggles the food bowl between shallow and deep styles and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_toggle_bowl_style() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::toggle_bowl_style) })
}

/// Cycles the table lamp mode (`Auto -> ForceOn -> ForceOff`) and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_toggle_lamp() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::toggle_lamp) })
}

/// Sends an affiliative caregiver slow-blink cue and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_slow_blink() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::slow_blink) })
}

/// Applies a coat-brushing stroke and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_brush_stroke() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::brush_stroke) })
}

/// Cleans the litter tray back to full tidiness and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_tidy_tray() -> i32 {
    ffi_guard!({ with_sim_mut(true, CatSimulation::tidy_tray) })
}

/// Updates feather-wand toy state and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_set_toy(active: u32, x_norm: f32, y_norm: f32, speed: f32) -> i32 {
    ffi_guard!({
        if !x_norm.is_finite() || !y_norm.is_finite() || !speed.is_finite() || speed < 0.0 {
            return FfiStatus::InvalidArg.as_i32();
        }
        with_sim_mut(true, |sim| sim.set_toy(active != 0, x_norm, y_norm, speed))
    })
}

/// Updates pointer coordinates, speed, petting flag, and anatomical petting `zone_id` (`0..=10`).
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_set_pointer(
    x_norm: f32,
    y_norm: f32,
    speed: f32,
    petting: u32,
    zone_id: u32,
) -> i32 {
    ffi_guard!({
        if !x_norm.is_finite()
            || !y_norm.is_finite()
            || !speed.is_finite()
            || speed < 0.0
            || zone_id > 10
        {
            return FfiStatus::InvalidArg.as_i32();
        }
        let zone = PetZone::from_u32(zone_id);
        with_sim_mut(false, |sim| {
            sim.set_pointer(x_norm, y_norm, speed, petting != 0, zone);
        })
    })
}

/// Updates 3D drag-petting zone (`0..=10`), stroke speed, fur-grain direction dot (`-1..=1`), and active flag.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_set_pet_zone(zone_id: u32, speed: f32, dir_dot: f32, active: u32) -> i32 {
    ffi_guard!({
        if !speed.is_finite() || speed < 0.0 || !dir_dot.is_finite() || zone_id > 10 {
            return FfiStatus::InvalidArg.as_i32();
        }
        let zone = PetZone::from_u32(zone_id);
        with_sim_mut(false, |sim| {
            sim.set_pet_zone(zone, speed, dir_dot, active != 0);
        })
    })
}

/// Calls the cat toward normalized room coordinates `(x_norm, y_norm)` with pre-move telegraphing.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_call_to(x_norm: f32, y_norm: f32) -> i32 {
    ffi_guard!({
        if !x_norm.is_finite() || !y_norm.is_finite() {
            return FfiStatus::InvalidArg.as_i32();
        }
        with_sim_mut(true, |sim| sim.call_to(x_norm, y_norm))
    })
}

/// Updates 3D world-space cursor gaze coordinates `(x, y, z)` and visibility flag (`0` or non-zero).
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_set_pointer_3d(x: f32, y: f32, z: f32, visible: u32) -> i32 {
    ffi_guard!({
        if !x.is_finite() || !y.is_finite() || !z.is_finite() {
            return FfiStatus::InvalidArg.as_i32();
        }
        with_sim_mut(false, |sim| sim.set_pointer_3d(x, y, z, visible != 0))
    })
}

/// Triggers a high-level companion action code (`0..=9`) and refreshes the JSON snapshot buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_trigger_action(code: u32) -> i32 {
    ffi_guard!({
        let Ok(mut state) = STATE.lock() else {
            return FfiStatus::InternalError.as_i32();
        };
        let Some(sim) = state.sim.as_mut() else {
            return FfiStatus::NotInitialized.as_i32();
        };
        if !sim.trigger_action(code) {
            return FfiStatus::InvalidArg.as_i32();
        }
        state.snapshot_json = sim.snapshot_json().into_bytes();
        FfiStatus::Ok.as_i32()
    })
}

/// Returns a pointer to the cached UTF-8 JSON `FrameSnapshot` bytes, or null when empty.
#[must_use]
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_snapshot_ptr() -> *const u8 {
    ffi_guard!(ptr::null(), {
        let Ok(state) = STATE.lock() else {
            return ptr::null();
        };
        if state.snapshot_json.is_empty() {
            ptr::null()
        } else {
            state.snapshot_json.as_ptr()
        }
    })
}

/// Returns the byte length of the cached UTF-8 JSON `FrameSnapshot` buffer.
#[must_use]
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_snapshot_len() -> usize {
    ffi_guard!(0, {
        let Ok(state) = STATE.lock() else {
            return 0;
        };
        state.snapshot_json.len()
    })
}

/// Serializes the active simulation into the cached `CAT0` binary save buffer.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_export_save() -> i32 {
    ffi_guard!({
        let Ok(mut state) = STATE.lock() else {
            return FfiStatus::InternalError.as_i32();
        };
        let Some(sim) = state.sim.as_ref() else {
            return FfiStatus::NotInitialized.as_i32();
        };
        state.save_bytes = sim.export_save_bytes();
        FfiStatus::Ok.as_i32()
    })
}

/// Returns a pointer to the cached `CAT0` binary save bytes, or null when empty.
#[must_use]
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_save_ptr() -> *const u8 {
    ffi_guard!(ptr::null(), {
        let Ok(state) = STATE.lock() else {
            return ptr::null();
        };
        if state.save_bytes.is_empty() {
            ptr::null()
        } else {
            state.save_bytes.as_ptr()
        }
    })
}

/// Returns the byte length of the cached `CAT0` binary save buffer.
#[must_use]
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn cat_save_len() -> usize {
    ffi_guard!(0, {
        let Ok(state) = STATE.lock() else {
            return 0;
        };
        state.save_bytes.len()
    })
}

/// Imports a `CAT0` binary save from `ptr..ptr+len`, runs offline catch-up to `now_utc_ms`, and refreshes the JSON snapshot buffer.
///
/// # Safety
///
/// When `ptr` is non-null and `len > 0`, `ptr` must point to `len` readable initialized bytes for
/// the duration of this call.
// ALLOW-GATE: thin WASM FFI boundary
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cat_import_save(
    ptr: *const u8,
    len: usize,
    now_utc_ms_lo: u32,
    now_utc_ms_hi: u32,
) -> i32 {
    ffi_guard!({
        if ptr.is_null() || len == 0 || isize::try_from(len).is_err() {
            return FfiStatus::InvalidArg.as_i32();
        }
        // SAFETY: `ptr` is non-null, `len` is non-zero and fits in `isize`, and caller guarantees `ptr..ptr+len` is readable.
        let bytes = unsafe { slice::from_raw_parts(ptr, len) };
        let now_utc_ms = combine_u64_ms(now_utc_ms_lo, now_utc_ms_hi);
        let sim = match CatSimulation::import_save_bytes(bytes, now_utc_ms) {
            Ok(sim) => sim,
            Err(err) => return status_from_save_error(err).as_i32(),
        };
        let snapshot_json = sim.snapshot_json().into_bytes();

        let Ok(mut state) = STATE.lock() else {
            return FfiStatus::InternalError.as_i32();
        };
        state.sim = Some(sim);
        state.snapshot_json = snapshot_json;
        state.save_bytes.clear();
        FfiStatus::Ok.as_i32()
    })
}

#[cfg(test)]
#[allow(unsafe_code)]
mod tests {
    use super::*;
    use std::sync::MutexGuard;

    static TEST_LOCK: Mutex<()> = Mutex::new(());

    const BASE_UTC_MS: u64 = 1_766_990_400_000;

    fn lock_ffi_tests() -> MutexGuard<'static, ()> {
        let guard = TEST_LOCK
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        reset_wasm_state();
        guard
    }

    fn reset_wasm_state() {
        let mut state = STATE
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        state.sim = None;
        state.snapshot_json.clear();
        state.save_bytes.clear();
    }

    fn split_u64_ms(ms: u64) -> (u32, u32) {
        let lo = u32::try_from(ms & u64::from(u32::MAX)).expect("masked low u32 fits in u32");
        let hi = u32::try_from(ms >> 32).expect("upper 32 bits fit in u32");
        (lo, hi)
    }

    fn read_snapshot_string() -> String {
        let ptr = cat_snapshot_ptr();
        let len = cat_snapshot_len();
        assert!(!ptr.is_null(), "snapshot pointer must be non-null");
        assert!(len > 0, "snapshot length must be non-zero");
        // SAFETY: `TEST_LOCK` serializes all mutations to `STATE`, so `ptr..ptr+len` stays live and readable.
        let bytes = unsafe { slice::from_raw_parts(ptr, len) };
        String::from_utf8(bytes.to_vec()).expect("snapshot JSON must be valid UTF-8")
    }

    fn read_save_vec() -> Vec<u8> {
        let ptr = cat_save_ptr();
        let len = cat_save_len();
        assert!(!ptr.is_null(), "save pointer must be non-null");
        assert!(len > 0, "save length must be non-zero");
        // SAFETY: `TEST_LOCK` serializes all mutations to `STATE`, so `ptr..ptr+len` stays live and readable.
        let bytes = unsafe { slice::from_raw_parts(ptr, len) };
        bytes.to_vec()
    }

    fn init_default(breed_id: u32) {
        let (lo, hi) = split_u64_ms(BASE_UTC_MS);
        let status = cat_init(breed_id, lo, hi, -480, 42);
        assert_eq!(status, FfiStatus::Ok.as_i32(), "cat_init must succeed");
    }

    #[test]
    fn uninitialized_calls_return_not_initialized_and_empty_buffers() {
        let _guard = lock_ffi_tests();
        let (lo, hi) = split_u64_ms(BASE_UTC_MS);

        assert!(cat_snapshot_ptr().is_null());
        assert_eq!(cat_snapshot_len(), 0);
        assert!(cat_save_ptr().is_null());
        assert_eq!(cat_save_len(), 0);
        assert_eq!(cat_tick(0.016, lo, hi), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_set_breed(1), FfiStatus::NotInitialized.as_i32());
        assert_eq!(
            cat_advance_offline_secs(60),
            FfiStatus::NotInitialized.as_i32()
        );
        assert_eq!(cat_set_clock_hour(10.0), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_serve_food(0), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_refresh_water(), FfiStatus::NotInitialized.as_i32());
        assert_eq!(
            cat_toggle_water_placement(),
            FfiStatus::NotInitialized.as_i32()
        );
        assert_eq!(cat_toggle_bowl_style(), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_toggle_lamp(), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_slow_blink(), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_brush_stroke(), FfiStatus::NotInitialized.as_i32());
        assert_eq!(cat_tidy_tray(), FfiStatus::NotInitialized.as_i32());
        assert_eq!(
            cat_set_toy(1, 0.5, 0.5, 0.2),
            FfiStatus::NotInitialized.as_i32()
        );
        assert_eq!(
            cat_set_pointer(0.5, 0.5, 0.1, 1, 1),
            FfiStatus::NotInitialized.as_i32()
        );
        assert_eq!(cat_export_save(), FfiStatus::NotInitialized.as_i32());
    }

    #[test]
    fn alloc_and_dealloc_handle_valid_and_zero_lengths() {
        let _guard = lock_ffi_tests();

        assert!(cat_alloc(0).is_null());
        // SAFETY: null pointer with zero or non-zero length is a defined no-op.
        unsafe { cat_dealloc(ptr::null_mut(), 0) };
        // SAFETY: null pointer with non-zero length is a defined no-op.
        unsafe { cat_dealloc(ptr::null_mut(), 32) };

        let len = 64;
        let ptr = cat_alloc(len);
        assert!(!ptr.is_null(), "cat_alloc(64) must return a valid pointer");
        // SAFETY: `ptr` was allocated for `len` bytes by `cat_alloc`.
        let buf = unsafe { slice::from_raw_parts_mut(ptr, len) };
        for (idx, slot) in buf.iter_mut().enumerate() {
            *slot = u8::try_from(idx).expect("0..64 fits in u8");
        }
        assert_eq!(buf[0], 0);
        assert_eq!(buf[63], 63);
        // SAFETY: `ptr` was allocated by `cat_alloc(len)` and is no longer aliased.
        unsafe { cat_dealloc(ptr, len) };
    }

    #[test]
    fn init_and_tick_produce_valid_snapshot_json() {
        let _guard = lock_ffi_tests();
        init_default(0);

        let initial_json = read_snapshot_string();
        for key in [
            "\"time\":{",
            "\"breed\":{",
            "\"cat\":{",
            "\"drives\":{",
            "\"room\":{",
            "\"audio\":{",
            "\"recap\":{",
            "\"Ragdoll\"",
        ] {
            assert!(
                initial_json.contains(key),
                "initial snapshot missing expected key/value {key}"
            );
        }

        let mut now_ms = BASE_UTC_MS;
        for _ in 0..60 {
            now_ms += 16;
            let (lo, hi) = split_u64_ms(now_ms);
            assert_eq!(
                cat_tick(0.016, lo, hi),
                FfiStatus::Ok.as_i32(),
                "cat_tick must succeed"
            );
        }

        let ticked_json = read_snapshot_string();
        assert!(ticked_json.starts_with('{') && ticked_json.ends_with('}'));
        assert!(ticked_json.contains("\"days_together\":1"));
        assert_ne!(
            initial_json, ticked_json,
            "60 ticks should advance biomechanical/physiological snapshot state"
        );
    }

    #[test]
    fn breed_switch_and_clock_override_update_snapshot() {
        let _guard = lock_ffi_tests();
        init_default(0);

        let expected_names = [
            "Ragdoll",
            "British Shorthair",
            "British Longhair",
            "Orange Mackerel Tabby",
            "Doll Persian",
            "Golden Chinchilla",
            "Tuxedo",
            "Silver Chinchilla",
            "Seal Himalayan",
            "Classic Brown Tabby",
            "Calico",
            "Solid Black",
            "Russian Blue",
            "Siamese",
        ];

        for (id, expected_name) in expected_names.iter().enumerate() {
            let id_u32 = u32::try_from(id).expect("0..14 fits in u32");
            assert_eq!(cat_set_breed(id_u32), FfiStatus::Ok.as_i32());
            let snap = read_snapshot_string();
            assert!(
                snap.contains(&format!("\"id\":{id_u32}")),
                "snapshot must contain breed id {id_u32}"
            );
            assert!(
                snap.contains(&format!("\"name\":\"{expected_name}\"")),
                "snapshot must contain breed name {expected_name}"
            );
        }

        assert_eq!(cat_set_clock_hour(2.5), FfiStatus::Ok.as_i32());
        let night_snap = read_snapshot_string();
        assert!(night_snap.contains("\"local_hour\":2.5"));
        assert!(night_snap.contains("\"lamp_on\":true"));

        assert_eq!(cat_set_clock_hour(13.0), FfiStatus::Ok.as_i32());
        let noon_snap = read_snapshot_string();
        assert!(noon_snap.contains("\"local_hour\":13"));
        assert!(noon_snap.contains("\"lamp_on\":false"));

        assert_eq!(cat_set_clock_hour(-1.0), FfiStatus::Ok.as_i32());
        let live_snap = read_snapshot_string();
        assert_ne!(
            live_snap, noon_snap,
            "negative hour must restore live wall clock"
        );
    }

    #[test]
    fn care_room_toy_and_pointer_actions_update_state() {
        let _guard = lock_ffi_tests();
        init_default(6);

        assert_eq!(cat_serve_food(0), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"food_kind\":\"Wet\""));

        assert_eq!(cat_serve_food(1), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"food_kind\":\"DryKibble\""));

        assert_eq!(cat_serve_food(2), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"food_kind\":\"Treat\""));

        let before_water = read_snapshot_string();
        let started_separated = before_water.contains("\"water_separated\":true");
        assert_eq!(cat_toggle_water_placement(), FfiStatus::Ok.as_i32());
        assert_eq!(
            read_snapshot_string().contains("\"water_separated\":true"),
            !started_separated
        );

        let before_bowl = read_snapshot_string();
        let started_shallow = before_bowl.contains("\"bowl_shallow\":true");
        assert_eq!(cat_toggle_bowl_style(), FfiStatus::Ok.as_i32());
        assert_eq!(
            read_snapshot_string().contains("\"bowl_shallow\":true"),
            !started_shallow
        );

        assert_eq!(cat_refresh_water(), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"water_fill\":1"));

        assert_eq!(cat_set_clock_hour(13.0), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"lamp_on\":false"));
        assert_eq!(cat_toggle_lamp(), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"lamp_on\":true"));
        assert_eq!(cat_toggle_lamp(), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"lamp_on\":false"));
        assert_eq!(cat_toggle_lamp(), FfiStatus::Ok.as_i32());

        assert_eq!(cat_slow_blink(), FfiStatus::Ok.as_i32());
        assert_eq!(cat_brush_stroke(), FfiStatus::Ok.as_i32());
        assert_eq!(cat_tidy_tray(), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"tray_tidy\":1"));

        assert_eq!(cat_set_toy(1, 0.42, 0.58, 1.5), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"toy_active\":true"));
        assert_eq!(cat_set_toy(0, 0.42, 0.58, 0.0), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"toy_active\":false"));

        let mut now_ms = BASE_UTC_MS;
        for zone_id in 0..=10_u32 {
            let petting = u32::from(zone_id != 0);
            assert_eq!(
                cat_set_pointer(0.5, 0.65, 0.4, petting, zone_id),
                FfiStatus::Ok.as_i32()
            );
            now_ms += 50;
            let (lo, hi) = split_u64_ms(now_ms);
            assert_eq!(cat_tick(0.05, lo, hi), FfiStatus::Ok.as_i32());
        }
        let after_pet = read_snapshot_string();
        assert!(
            after_pet.contains("\"fur_strokes\":[{"),
            "petting ticks should emit decaying fur_strokes in snapshot"
        );
    }

    #[test]
    fn offline_catchup_populates_summary_and_days() {
        let _guard = lock_ffi_tests();
        init_default(0);

        assert_eq!(cat_advance_offline_secs(8 * 3_600), FfiStatus::Ok.as_i32());
        let after_eight_hours = read_snapshot_string();
        assert!(
            !after_eight_hours.contains("\"offline_summary\":\"\""),
            "8h offline advance must populate offline_summary"
        );

        assert_eq!(cat_advance_offline_secs(3 * 86_400), FfiStatus::Ok.as_i32());
        let after_three_days = read_snapshot_string();
        assert!(
            after_three_days.contains("\"days_together\":4"),
            "3d + 8h offline advance must reach day 4"
        );
    }

    #[test]
    fn save_export_and_import_roundtrip_via_wasm_allocator() {
        let _guard = lock_ffi_tests();
        init_default(12);

        assert_eq!(cat_serve_food(2), FfiStatus::Ok.as_i32());
        assert_eq!(cat_toggle_water_placement(), FfiStatus::Ok.as_i32());
        assert_eq!(cat_toggle_bowl_style(), FfiStatus::Ok.as_i32());

        let (lo_tick, hi_tick) = split_u64_ms(BASE_UTC_MS + 1_000);
        assert_eq!(cat_tick(0.1, lo_tick, hi_tick), FfiStatus::Ok.as_i32());

        let before_snap = read_snapshot_string();
        let expected_water_sep = before_snap.contains("\"water_separated\":true");
        let expected_bowl_shallow = before_snap.contains("\"bowl_shallow\":true");

        assert_eq!(cat_export_save(), FfiStatus::Ok.as_i32());
        let saved = read_save_vec();
        assert_eq!(saved.len(), 332, "CAT0 v2 save payload must be 332 bytes");
        assert_eq!(&saved[0..4], b"CAT0");

        init_default(3);
        assert!(read_snapshot_string().contains("\"Orange Mackerel Tabby\""));
        assert!(
            cat_save_ptr().is_null() && cat_save_len() == 0,
            "cat_init must clear prior save buffer"
        );

        let raw_buf = cat_alloc(saved.len());
        assert!(!raw_buf.is_null());
        // SAFETY: `raw_buf` was allocated by `cat_alloc(saved.len())`.
        let dst = unsafe { slice::from_raw_parts_mut(raw_buf, saved.len()) };
        dst.copy_from_slice(&saved);

        let (lo_later, hi_later) = split_u64_ms(BASE_UTC_MS + 7_201_000);
        // SAFETY: `raw_buf..raw_buf+saved.len()` contains valid initialized bytes.
        let import_status = unsafe { cat_import_save(raw_buf, saved.len(), lo_later, hi_later) };
        // SAFETY: `raw_buf` was allocated by `cat_alloc(saved.len())` and is no longer borrowed.
        unsafe { cat_dealloc(raw_buf, saved.len()) };

        assert_eq!(import_status, FfiStatus::Ok.as_i32());
        let restored_snap = read_snapshot_string();
        assert!(restored_snap.contains("\"Russian Blue\""));
        assert_eq!(
            restored_snap.contains("\"water_separated\":true"),
            expected_water_sep
        );
        assert_eq!(
            restored_snap.contains("\"bowl_shallow\":true"),
            expected_bowl_shallow
        );
        assert!(
            !restored_snap.contains("\"offline_summary\":\"\""),
            "importing a save 2h later must generate an offline_summary"
        );
    }

    #[test]
    fn invalid_args_and_corrupt_saves_return_errors_without_clobbering_state() {
        let _guard = lock_ffi_tests();
        let (lo, hi) = split_u64_ms(BASE_UTC_MS);

        assert_eq!(cat_init(14, lo, hi, 0, 1), FfiStatus::InvalidArg.as_i32());
        assert_eq!(
            cat_init(0, lo, hi, 100_000, 1),
            FfiStatus::InvalidArg.as_i32()
        );
        assert!(cat_snapshot_ptr().is_null());

        init_default(10);
        let good_snap = read_snapshot_string();
        assert!(good_snap.contains("\"Calico\""));

        assert_eq!(cat_set_breed(99), FfiStatus::InvalidArg.as_i32());
        assert_eq!(cat_serve_food(3), FfiStatus::InvalidArg.as_i32());
        assert_eq!(cat_tick(-0.01, lo, hi), FfiStatus::InvalidArg.as_i32());
        assert_eq!(cat_tick(f32::NAN, lo, hi), FfiStatus::InvalidArg.as_i32());
        assert_eq!(
            cat_tick(f32::INFINITY, lo, hi),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(cat_step(-0.1), FfiStatus::InvalidArg.as_i32());
        assert_eq!(cat_set_clock_hour(f32::NAN), FfiStatus::InvalidArg.as_i32());
        assert_eq!(
            cat_set_toy(1, f32::NAN, 0.5, 0.0),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(
            cat_set_toy(1, 0.5, 0.5, -1.0),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(
            cat_set_pointer(0.5, 0.5, 0.2, 1, 11),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(
            cat_set_pointer(f32::NAN, 0.5, 0.2, 1, 1),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(
            cat_set_pointer(0.5, 0.5, -0.5, 1, 1),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(
            cat_set_pet_zone(11, 0.2, 1.0, 1),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(cat_call_to(f32::NAN, 0.5), FfiStatus::InvalidArg.as_i32());
        assert_eq!(
            cat_set_pointer_3d(f32::INFINITY, 0.0, 0.0, 1),
            FfiStatus::InvalidArg.as_i32()
        );
        assert_eq!(cat_trigger_action(99), FfiStatus::InvalidArg.as_i32());

        // SAFETY: null pointer with non-zero length is rejected before dereferencing.
        let null_status = unsafe { cat_import_save(ptr::null(), 16, lo, hi) };
        assert_eq!(null_status, FfiStatus::InvalidArg.as_i32());

        let short = [0_u8; 4];
        // SAFETY: `short` is a valid initialized slice for this call.
        let short_status = unsafe { cat_import_save(short.as_ptr(), short.len(), lo, hi) };
        assert_eq!(short_status, FfiStatus::SaveTooShort.as_i32());

        assert_eq!(cat_export_save(), FfiStatus::Ok.as_i32());
        let valid_save = read_save_vec();

        let mut bad_magic = valid_save.clone();
        bad_magic[0] = b'X';
        // SAFETY: `bad_magic` is a valid initialized slice for this call.
        let bad_magic_status =
            unsafe { cat_import_save(bad_magic.as_ptr(), bad_magic.len(), lo, hi) };
        assert_eq!(bad_magic_status, FfiStatus::SaveBadMagic.as_i32());

        let mut bad_version = valid_save.clone();
        bad_version[4] = 99;
        // SAFETY: `bad_version` is a valid initialized slice for this call.
        let bad_version_status =
            unsafe { cat_import_save(bad_version.as_ptr(), bad_version.len(), lo, hi) };
        assert_eq!(
            bad_version_status,
            FfiStatus::SaveUnsupportedVersion.as_i32()
        );

        let mut bad_crc = valid_save;
        bad_crc[20] ^= 0xFF;
        // SAFETY: `bad_crc` is a valid initialized slice for this call.
        let bad_crc_status = unsafe { cat_import_save(bad_crc.as_ptr(), bad_crc.len(), lo, hi) };
        assert_eq!(bad_crc_status, FfiStatus::SaveChecksumMismatch.as_i32());

        assert_eq!(
            read_snapshot_string(),
            good_snap,
            "failed calls and corrupt imports must not clobber active simulation state"
        );
    }

    #[test]
    fn v4_exports_step_pet_zone_call_to_pointer_3d_trigger_action_and_refill_water() {
        let _guard = lock_ffi_tests();
        init_default(4);

        assert_eq!(cat_refill_water(), FfiStatus::Ok.as_i32());
        assert!(read_snapshot_string().contains("\"Doll Persian\""));

        assert_eq!(
            cat_set_pointer_3d(0.30, 0.35, 0.90, 1),
            FfiStatus::Ok.as_i32()
        );
        assert_eq!(cat_set_pet_zone(1, 0.25, 1.0, 1), FfiStatus::Ok.as_i32());
        for _ in 0..30 {
            assert_eq!(cat_step(0.05), FfiStatus::Ok.as_i32());
        }
        let after_chin = read_snapshot_string();
        assert!(after_chin.contains("\"audio_events\":["));
        assert!(after_chin.contains("\"eye_yaw\":"));
        assert!(after_chin.contains("\"eyelid_up_l\":"));
        assert!(after_chin.contains("\"tail_hook\":"));

        assert_eq!(cat_set_pet_zone(0, 0.0, 1.0, 0), FfiStatus::Ok.as_i32());
        assert_eq!(cat_call_to(0.80, 0.72), FfiStatus::Ok.as_i32());
        assert_eq!(cat_step(0.05), FfiStatus::Ok.as_i32());
        let after_call = read_snapshot_string();
        assert!(after_call.contains("\"target_x\":0.8"));

        assert_eq!(cat_trigger_action(6), FfiStatus::Ok.as_i32());
        assert_eq!(cat_step(0.05), FfiStatus::Ok.as_i32());
    }
}
