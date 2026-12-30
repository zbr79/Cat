//! Lossless and bounds-checked numeric helpers obeying `clippy::as_conversions = "deny"`.

#[must_use]
pub fn unit_f32_to_u8(value: f32) -> u8 {
    let clamped = value.clamp(0.0, 1.0) * 255.0;
    let mut out = 0_u8;
    for bit in (0_u8..8_u8).rev() {
        let candidate = out | (1_u8 << bit);
        if f32::from(candidate) <= clamped + 0.5 {
            out = candidate;
        }
    }
    out
}

#[must_use]
pub fn srgb_to_linear_f32(channel: f32) -> f32 {
    let c = channel.clamp(0.0, 1.0);
    if c <= 0.04045 {
        c / 12.92
    } else {
        ((c + 0.055) / 1.055).powf(2.4)
    }
}

#[must_use]
pub fn linear_to_srgb_f32(channel: f32) -> f32 {
    let c = channel.clamp(0.0, 1.0);
    if c <= 0.003_130_8 {
        c * 12.92
    } else {
        1.055 * c.powf(1.0 / 2.4) - 0.055
    }
}

#[must_use]
pub fn srgb_rgb_to_linear(rgb: [f32; 3]) -> [f32; 3] {
    [
        srgb_to_linear_f32(rgb[0]),
        srgb_to_linear_f32(rgb[1]),
        srgb_to_linear_f32(rgb[2]),
    ]
}

#[must_use]
pub fn srgb_u8_to_linear(v: u8) -> f32 {
    srgb_to_linear_f32(f32::from(v) / 255.0)
}

#[must_use]
pub fn linear_to_srgb_u8(v: f32) -> u8 {
    unit_f32_to_u8(linear_to_srgb_f32(v))
}

#[must_use]
pub fn u16_count_to_f32(value: usize) -> f32 {
    let capped = value.min(usize::from(u16::MAX));
    let narrow = u16::try_from(capped).unwrap_or(u16::MAX);
    f32::from(narrow)
}

#[must_use]
pub fn u32_dim_to_f32(value: u32) -> f32 {
    let capped = value.min(u32::from(u16::MAX));
    let narrow = u16::try_from(capped).unwrap_or(u16::MAX);
    f32::from(narrow)
}

#[must_use]
pub fn usize_to_u32_sat(value: usize) -> u32 {
    u32::try_from(value).unwrap_or(u32::MAX)
}

#[must_use]
pub fn u32_to_usize_sat(value: u32) -> usize {
    usize::try_from(value).unwrap_or(usize::MAX)
}

#[must_use]
pub fn u64_to_u32_lo(value: u64) -> u32 {
    let masked = value & u64::from(u32::MAX);
    u32::try_from(masked).unwrap_or(0)
}

#[must_use]
pub fn f64_to_f32_clamped(value: f64, limit: f64) -> f32 {
    if !value.is_finite() {
        return 0.0;
    }
    let clamped = value.clamp(-limit.abs(), limit.abs());
    let bits = clamped.to_bits();
    let sign = u32::try_from((bits >> 63) & 1).unwrap_or(0);
    let exp64 = u32::try_from((bits >> 52) & 0x7ff).unwrap_or(0);
    let mant64 = bits & 0x000f_ffff_ffff_ffff;
    if exp64 == 0 {
        return f32::from_bits(sign << 31);
    }
    let exp32_signed = i32::try_from(exp64).unwrap_or(0) - 1023 + 127;
    if exp32_signed <= 0 {
        return f32::from_bits(sign << 31);
    }
    if exp32_signed >= 255 {
        return f32::from_bits((sign << 31) | (0xfe_u32 << 23) | 0x007f_ffff);
    }
    let exp32 = u32::try_from(exp32_signed).unwrap_or(0);
    let mant32 = u32::try_from(mant64 >> 29).unwrap_or(0);
    f32::from_bits((sign << 31) | (exp32 << 23) | mant32)
}

#[must_use]
pub fn dt_secs_to_ms(dt_secs: f32) -> u64 {
    if !dt_secs.is_finite() || dt_secs <= 0.0 {
        return 0;
    }
    let target = (dt_secs * 1000.0).min(10_000.0);
    let mut out = 0_u16;
    for bit in (0_u8..14_u8).rev() {
        let candidate = out | (1_u16 << bit);
        if f32::from(candidate) <= target + 0.5 {
            out = candidate;
        }
    }
    u64::from(out)
}
