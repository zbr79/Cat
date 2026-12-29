//! Drop into your single thin `*-ffi` crate (ensure `panic = "unwind"` in Cargo.toml!).
//! Never let a Rust panic unwind across `extern "C"` into the JVM — it is instant UB / JVM crash.

#![deny(unsafe_op_in_unsafe_fn)]
#![deny(clippy::undocumented_unsafe_blocks)]
#![deny(clippy::multiple_unsafe_ops_per_block)]

#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FfiStatus {
    Ok = 0,
    InvalidArg = 1,
    InternalError = 2,
    Panicked = 3,
}

#[macro_export]
macro_rules! ffi_guard {
    ($body:expr) => {{
        match ::std::panic::catch_unwind(::std::panic::AssertUnwindSafe(|| $body)) {
            Ok(status) => status,
            Err(_) => $crate::FfiStatus::Panicked,
        }
    }};
}

#[no_mangle]
pub extern "C" fn ffi_health_check() -> FfiStatus {
    ffi_guard!(FfiStatus::Ok)
}
