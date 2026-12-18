# Repository Guidelines

## Project Structure

The Rust configuration loader and Linux appearance adapter live in `runtime/`. Scripts in `tools/` assemble the pinned Slint SDK, bind visual properties in upstream widgets, and generate C++ headers. Rust, Python, and C++ examples share `examples/hello.slint`. Edit generator sources or `tools/sdk_edits.py` and regenerate `build/sdk` in a fresh directory.

## Development and Testing

Run `python3 tools/prepare.py` from the repository root, then `cargo run --locked --manifest-path examples/rust/Cargo.toml`. README.md describes native binding prerequisites. Run `cargo test --locked --manifest-path <crate>/Cargo.toml` for `runtime` and `tests/sdk`.

Cover precedence, invalid values, stock-style isolation, and actual rendered output. Include every standard widget in `tests/coverage.slint` when updating Slint. Document the precise versions and host paths verified.

## Coding Style

Use four spaces in Rust and Python, format Rust with `cargo fmt`, and follow Slint’s kebab-case property names. Keep platform detection separate from configuration resolution. Keep credentials and personal configuration outside the repository.

## Product Requirements

- Activate SlintTh only when a developer includes and selects it. Keep the same UI markup usable across Slint hosts, including Rust, Python, and C++.
- Cover standard widgets before adding new components. Preserve keyboard interaction, accessibility, application layout, and explicitly assigned properties.
- Load `~/.config/SlintTh/config.toml` at startup or activation. Support global, widget, state, and opt-in instance overrides with validated fallbacks.
- Provide independently configurable light and dark appearances. On Linux, detect automatic appearance and reduced motion through GSettings. Keep future platform adapters replaceable.
- Expose animation enablement, speed, duration, and cubic Bézier easing, including per-transition settings where supported. Document limits on spring-like motion.
- Pin the SDK and retain upstream license notices. SlintTh uses GPL-3.0-only. Preserve the copyright notices, conditions and disclaimers in NOTICE. Prepare Slint locally and keep generated SDK sources out of releases.

## Commits and Pull Requests

Use concise imperative subjects. Explain observable behavior and verification, link related issues, and include screenshots for visible changes. Update the configuration example and integration instructions when their contracts change.

Regenerate both annotated TOML examples with `python3 tools/config_reference.py` after preparing the SDK. Use `--check` to validate the reference. Keep widget and instance overrides commented in the distributed example.
