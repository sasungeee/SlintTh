//! Appearance values shared by every SlintTh backend.
use std::{collections::HashMap, fs, path::PathBuf, sync::OnceLock};
use toml::{Table, Value};

#[derive(Default)]
struct Theme {
    layers: HashMap<String, HashMap<String, f32>>,
    families: HashMap<String, std::ffi::CString>,
    dark: bool,
    reduced: bool,
}

fn finite(value: &Value, min: f64, max: f64) -> Option<f32> {
    let n = value
        .as_float()
        .or_else(|| value.as_integer().map(|i| i as f64))?;
    (min..=max).contains(&n).then_some(n as f32)
}

fn color(value: &Value) -> Option<(u32, u32)> {
    let hex = value.as_str()?.strip_prefix('#')?;
    if !matches!(hex.len(), 6 | 8) || !hex.bytes().all(|b| b.is_ascii_hexdigit()) {
        return None;
    }
    Some((
        u32::from_str_radix(&hex[..6], 16).ok()?,
        if hex.len() == 8 {
            u32::from_str_radix(&hex[6..], 16).ok()?
        } else {
            255
        },
    ))
}

impl Theme {
    fn layer(&mut self, name: &str, table: &Table) {
        if let Some(family) = table
            .get("font-family")
            .and_then(Value::as_str)
            .filter(|s| s.len() <= 256)
        {
            if let Ok(family) = std::ffi::CString::new(family) {
                self.families.insert(name.to_owned(), family);
            }
        }
        let target = self.layers.entry(name.to_owned()).or_default();
        for (key, value) in table {
            let scalar = match key.as_str() {
                "radius" | "selected-radius" | "inactive-radius" => finite(value, 0., 256.),
                "tab-detached" => value.as_bool().map(|b| b as u8 as f32),
                "tab-inset-x" | "tab-inset-y" => finite(value, 0., 8.),
                "selected-border-width" | "inactive-border-width" | "tab-divider-width"
                | "tab-baseline-width" | "border-width" => finite(value, 0., 8.),
                "thumb-size" => finite(value, 6., 16.),
                "thumb-press-width" | "thumb-press-height" => finite(value, -6., 6.),
                "font-size" => finite(value, 6., 64.),
                "font-weight" => finite(value, 100., 1000.),
                "letter-spacing" => finite(value, -1., 8.),
                "font-italic" => value.as_bool().map(|b| b as u8 as f32),
                "cursor-width" => finite(value, 1., 6.),
                key if key.starts_with("state-") && key.ends_with("opacity") => {
                    finite(value, 0., 1.)
                }
                key if key.starts_with("state-")
                    && ["width", "size", "height"].iter().any(|s| key.ends_with(s)) =>
                {
                    finite(value, 0., 24.)
                }
                "thumb-hover-growth" => finite(value, 0., 4.),
                "duration" => finite(value, 0., 10000.),
                "speed" => finite(value, 0.05, 20.),
                "slider-track-thickness" => finite(value, 1., 12.),
                "switch-thumb-inset" => finite(value, 0., 8.),
                "spinner-stroke-width" => finite(value, 1., 8.),
                "switch-slide" | "animations" | "state-feedback" => value.as_bool().map(|b| b as u8 as f32),
                "curve" => {
                    if let Some(points) = value.as_array().filter(|a| a.len() == 4) {
                        let bounds = [(0., 1.), (-4., 4.), (0., 1.), (-4., 4.)];
                        let curve: Option<Vec<_>> = points
                            .iter()
                            .zip(bounds)
                            .map(|(p, (lo, hi))| finite(p, lo, hi))
                            .collect();
                        if let Some(curve) = curve {
                            for (i, n) in curve.into_iter().enumerate() {
                                target.insert(format!("curve-{i}"), n);
                            }
                            target.insert("has-curve".into(), 1.);
                        }
                    }
                    None
                }
                _ => {
                    if let Some((rgb, a)) = color(value) {
                        target.insert(format!("{key}-rgb"), rgb as f32);
                        target.insert(format!("{key}-alpha"), a as f32);
                    }
                    None
                }
            };
            if let Some(n) = scalar {
                target.insert(key.clone(), n);
            }
        }
    }

    fn from_table(config: &Table, system_dark: bool, reduced: bool) -> Self {
        let dark = match config.get("mode").and_then(Value::as_str) {
            Some("light") => false,
            Some("dark") => true,
            _ => system_dark,
        };
        let mut theme = Self {
            dark,
            reduced,
            ..Self::default()
        };
        for section in [
            Some(config),
            config
                .get(if dark { "dark" } else { "light" })
                .and_then(Value::as_table),
        ]
        .into_iter()
        .flatten()
        {
            if let Some(table) = section.get("global").and_then(Value::as_table) {
                theme.layer("global", table);
            }
            for category in ["widgets", "instances"] {
                let Some(widgets) = section.get(category).and_then(Value::as_table) else {
                    continue;
                };
                for (name, widget) in widgets {
                    if let Some(table) = widget.as_table() {
                        let name = if category == "instances" {
                            format!("#{name}")
                        } else {
                            name.to_owned()
                        };
                        theme.layer(&name, table);
                        for (state, settings) in table {
                            if let Some(settings) = settings.as_table() {
                                theme.layer(&format!("{name}.{state}"), settings);
                            }
                        }
                    }
                }
            }
        }
        theme
    }

    fn get(&self, key: &str, fallback: f32) -> f32 {
        if key == "dark" {
            return self.dark as u8 as f32;
        }
        let Some((scope, token)) = key.rsplit_once('/') else {
            return fallback;
        };
        if self.reduced && token == "animations" {
            return 0.;
        }
        if let Some(local) = scope.strip_prefix("local:") {
            return self
                .layers
                .get(local)
                .and_then(|layer| layer.get(token))
                .copied()
                .unwrap_or(fallback);
        }
        let (base, state) = scope.split_once('.').unwrap_or((scope, ""));
        let (widget, instance) = base.split_once('#').unwrap_or((base, ""));
        let find = |layer: &str| self.layers.get(layer).and_then(|m| m.get(token)).copied();
        if !instance.is_empty() {
            if let Some(value) =
                find(&format!("#{instance}.{state}")).or_else(|| find(&format!("#{instance}")))
            {
                return value;
            }
            if let Some(value) = find(&format!("{widget}.{state}")) {
                return value;
            }
        }
        for layer in [scope, widget, "global"] {
            if let Some(value) = self.layers.get(layer).and_then(|m| m.get(token)) {
                return *value;
            }
        }
        fallback
    }
}

fn config_path() -> Option<PathBuf> {
    std::env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .or_else(|| std::env::var_os("HOME").map(|p| PathBuf::from(p).join(".config")))
        .map(|p| p.join("SlintTh/config.toml"))
}

#[cfg(target_os = "linux")]
fn system_preferences() -> (bool, bool) {
    fn read(key: &str) -> Option<String> {
        let result = std::process::Command::new("gsettings")
            .args(["get", "org.gnome.desktop.interface", key])
            .output()
            .ok()?;
        result
            .status
            .success()
            .then(|| String::from_utf8_lossy(&result.stdout).trim().to_owned())
    }
    (
        read("color-scheme").as_deref() == Some("'prefer-dark'"),
        read("enable-animations").as_deref() == Some("false"),
    )
}

#[cfg(not(target_os = "linux"))]
fn system_preferences() -> (bool, bool) {
    (false, false)
}

fn snapshot() -> &'static Theme {
    static THEME: OnceLock<Theme> = OnceLock::new();
    THEME.get_or_init(|| {
        let config = config_path()
            .and_then(|p| fs::read_to_string(p).ok())
            .and_then(|s| s.parse::<Table>().ok())
            .unwrap_or_default();
        let (dark, reduced) = system_preferences();
        Theme::from_table(&config, dark, reduced)
    })
}

pub fn number(key: &str, fallback: f32) -> f32 {
    snapshot().get(key, fallback)
}

fn family(scope: &str) -> &'static std::ffi::CStr {
    snapshot()
        .families
        .get(scope)
        .map(|v| v.as_c_str())
        .unwrap_or(c"")
}

pub fn font_family(scope: &str) -> &'static str {
    family(scope).to_str().unwrap_or_default()
}

/// The UTF-8 result remains valid for the lifetime of this process.
///
/// # Safety
/// `ptr` must address `len` readable bytes for the duration of the call.
#[no_mangle]
pub unsafe extern "C" fn slintth_font_family(
    ptr: *const u8,
    len: usize,
) -> *const std::ffi::c_char {
    if ptr.is_null() {
        return c"".as_ptr();
    }
    std::str::from_utf8(std::slice::from_raw_parts(ptr, len))
        .map_or(c"".as_ptr(), |scope| family(scope).as_ptr())
}

/// C entry point for generated Slint C++.
///
/// # Safety
/// `ptr` must address `len` readable bytes for the duration of the call.
#[no_mangle]
pub unsafe extern "C" fn slintth_number(ptr: *const u8, len: usize, fallback: f32) -> f32 {
    if ptr.is_null() {
        return fallback;
    }
    std::str::from_utf8(std::slice::from_raw_parts(ptr, len))
        .map_or(fallback, |key| number(key, fallback))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn automatic_appearance_and_invalid_widget_values_fall_back() {
        let config: Table = r##"
mode = "auto"
[global]
speed = 2
curve = [0, 0, 1, 1]
[light.global]
background = "#123456"
[dark.global]
background = "#abcdef"
[widgets.Switch]
speed = 0
curve = [-1, 0, 2, 1]
background = "#oops"
[widgets.Switch.animate-width]
duration = 70
"##
        .parse()
        .unwrap();
        for (system_dark, rgb) in [(false, 0x123456), (true, 0xabcdef)] {
            let theme = Theme::from_table(&config, system_dark, false);
            assert_eq!(theme.get("Switch/background-rgb", -1.), rgb as f32);
            assert_eq!(theme.get("Switch.animate-width/speed", -1.), 2.);
            assert_eq!(theme.get("Switch.animate-width/duration", -1.), 70.);
            assert_eq!(theme.get("Switch/curve-0", -1.), 0.);
            assert_eq!(theme.get("Switch/unknown", 42.), 42.);
        }
    }

    #[test]
    fn cascade_preserves_valid_values_and_honors_reduced_motion() {
        let config = r##"
mode = "dark"
[global]
radius = 10
accent = "#abcdef80"
curve = [0.2, -0.2, 0.75, 1.2]
[widgets.Button]
radius = 50
[dark.global]
radius = 12
[dark.widgets.Button]
radius = -1
[dark.widgets.Button.hover]
accent = "#123456"
"##
        .parse()
        .unwrap();
        let theme = Theme::from_table(&config, false, true);
        for (key, expected) in [
            ("Button.hover/radius", 50.),
            ("Slider/radius", 12.),
            ("Button.hover/accent-rgb", 0x123456 as f32),
            ("Slider/accent-alpha", 128.),
            ("Button/animations", 0.),
            ("dark", 1.),
            ("Slider/curve-1", -0.2),
        ] {
            assert_eq!(theme.get(key, -1.), expected, "{key}");
        }
    }
}

pub fn curve(scope: &str) -> [f32; 4] {
    std::array::from_fn(|i| number(&format!("{scope}/curve-{i}"), if i < 2 { 0. } else { 1. }))
}
