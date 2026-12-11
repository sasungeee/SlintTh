#[cfg(test)]
mod tests {
    use slint_interpreter::{Compiler, Value};
    use std::fs;

    #[test]
    fn switching_between_stock_and_themed_views_preserves_explicit_values() {
        i_slint_backend_testing::init_no_event_loop();
        let dir = tempfile::tempdir().unwrap();
        let config = dir.path().join("SlintTh/config.toml");
        fs::create_dir(config.parent().unwrap()).unwrap();
        std::env::set_var("XDG_CONFIG_HOME", dir.path());
        let compile = |source: &str, style: Option<&str>| {
            let mut compiler = Compiler::default();
            if let Some(style) = style {
                compiler.set_style(style.into());
            }
            let result =
                spin_on::spin_on(compiler.build_from_source(source.into(), "probe.slint".into()));
            assert!(
                !result.has_errors(),
                "{:?}",
                result.diagnostics().collect::<Vec<_>>()
            );
            result.component("Probe").unwrap().create().unwrap()
        };
        let stock = compile(
            r#"// slintth: use SlintTh
            import { Palette, Button } from "std-widgets.slint";
            export component Probe inherits Window {
                out property <brush> paint: Palette.background;
                Button { }
            }"#,
            Some("fluent"),
        );
        let stock_paint = stock.get_property("paint").unwrap();

        // Loading the stock view must not initialize SlintTh's process-wide snapshot.
        fs::write(
            config,
            r##"
mode = "dark"
[global]
radius = 10
[dark.global]
font-size = 19
font-family = "DejaVu Sans"
font-weight = 550
background = "#123456"
[widgets.LineEdit]
font-family = "DejaVu Serif"
font-size = 22
[widgets.Button]
radius = 50
[instances.save]
radius = 24
[widgets.Button.disabled]
control-disabled = "#abcdef"
"##,
        )
        .unwrap();
        let ui = compile(include_str!("../../coverage.slint"), None);
        for (key, expected) in [
            ("editor-size", 22.),
            ("fixed-editor-size", 26.),
            ("body-size", 19.),
            ("body-weight", 550.),
            ("radius", 50.),
            ("instance-radius", 24.),
            ("explicit-radius", 3.),
        ] {
            assert_eq!(ui.get_property(key).unwrap(), Value::Number(expected));
        }
        assert_eq!(
            ui.get_property("family").unwrap(),
            Value::String("DejaVu Sans".into())
        );
        assert_eq!(
            ui.get_property("editor-font").unwrap(),
            Value::String("DejaVu Serif".into())
        );
        let rgb = |key| match ui.get_property(key).unwrap() {
            Value::Brush(b) => b.color().as_argb_encoded(),
            _ => panic!("expected brush"),
        };
        assert_eq!(rgb("paint"), 0xff123456);
        assert_eq!(rgb("disabled-face"), 0xffabcdef);
        assert_eq!(rgb("explicit-face"), 0xff010203);
        assert_ne!(stock_paint, ui.get_property("paint").unwrap());
        assert_eq!(stock.get_property("paint").unwrap(), stock_paint);
    }
}
