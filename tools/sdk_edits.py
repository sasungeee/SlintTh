"""Apply SlintTh additions to the SHA-256 verified Slint 1.18.1 crates.

Each edit gives a zero-based line offset, the number of lines replaced and
the SlintTh code to insert. Offsets refer to the unmodified archive.
"""

EDITS = {
    "i-slint-compiler/expression_tree.rs": [
        (119, 0, r'''    ThemeFontFamily,
    ThemeNumber,
    ThemeCurve,
'''),
        (314, 0, r'''    ThemeFontFamily: (Type::String) -> Type::String,
    ThemeNumber: (Type::String, Type::Float32) -> Type::Float32,
    ThemeCurve: (Type::String) -> Type::Easing,
'''),
        (373, 0, r'''            BuiltinFunction::ThemeFontFamily | BuiltinFunction::ThemeNumber | BuiltinFunction::ThemeCurve => false,
'''),
        (480, 0, r'''            BuiltinFunction::ThemeFontFamily | BuiltinFunction::ThemeNumber | BuiltinFunction::ThemeCurve => true,
'''),
    ],
    "i-slint-compiler/lookup.rs": [
        (1036, 0, r'''        .or_else(|| f("theme-font-family", b(BuiltinFunction::ThemeFontFamily)))
        .or_else(|| f("theme-number", b(BuiltinFunction::ThemeNumber)))
        .or_else(|| f("theme-curve", b(BuiltinFunction::ThemeCurve)))
'''),
    ],
    "i-slint-compiler/llr/optim_passes/inline_expressions.rs": [
        (169, 0, r'''        BuiltinFunction::ThemeFontFamily | BuiltinFunction::ThemeNumber | BuiltinFunction::ThemeCurve => isize::MAX,
'''),
    ],
    "i-slint-compiler/generator/rust.rs": [
        (5296, 0, r'''        }
        BuiltinFunction::ThemeFontFamily => {
            let scope = a.next().unwrap();
            quote!(sp::SharedString::from(sp::slintth_runtime::font_family((#scope).as_str())))
        }
        BuiltinFunction::ThemeNumber => {
            let (key, fallback) = (a.next().unwrap(), a.next().unwrap());
            quote!(sp::slintth_runtime::number((#key).as_str(), (#fallback) as f32))
        }
        BuiltinFunction::ThemeCurve => {
            let key = a.next().unwrap();
            quote!(sp::EasingCurve::CubicBezier(sp::slintth_runtime::curve((#key).as_str())))
'''),
    ],
    "i-slint-compiler/generator/cpp.rs": [
        (225, 0, r'''            }
            if !self.is_cpp_file {
                writeln!(f, "#include <cstddef>\n#include <string>\n#include <string_view>")?;
                writeln!(f, "extern \"C\" const char *slintth_font_family(const char *, std::size_t);")?;
                writeln!(f, "extern \"C\" float slintth_number(const char *, std::size_t, float);")?;
'''),
        (5314, 0, r'''        BuiltinFunction::ThemeFontFamily => format!("[](std::string_view key) {{ return slint::SharedString(std::string_view(slintth_font_family(key.data(), key.size()))); }}({})", a.next().unwrap()),
        BuiltinFunction::ThemeNumber => {
            format!("[](std::string_view key, float fallback) {{ return slintth_number(key.data(), key.size(), fallback); }}({}, {})", a.next().unwrap(), a.next().unwrap())
        }
        BuiltinFunction::ThemeCurve => {
            let key = a.next().unwrap();
            format!("[](std::string_view scope) {{ auto point = [scope](int i) {{ auto key = std::string(scope) + \"/curve-\" + std::to_string(i); return slintth_number(key.data(), key.size(), i < 2 ? 0.f : 1.f); }}; using Curve = slint::cbindgen_private::EasingCurve; return Curve(Curve::Tag::CubicBezier, point(0), point(1), point(2), point(3)); }}({key})")
        }
'''),
    ],
    "slint-interpreter/eval.rs": [
        (2617, 0, r'''        BuiltinFunction::ThemeFontFamily => Value::String(slintth_runtime::font_family(&to_string(ctx, &arguments[0])).into()),
        BuiltinFunction::ThemeNumber => {
            let key = to_string(ctx, &arguments[0]);
            let fallback: f32 = eval_expression(ctx, &arguments[1]).try_into().unwrap_or_default();
            Value::Number(slintth_runtime::number(&key, fallback) as f64)
        }
        BuiltinFunction::ThemeCurve => {
            let key = to_string(ctx, &arguments[0]);
            Value::EasingCurve(i_slint_core::animations::EasingCurve::CubicBezier(slintth_runtime::curve(&key)))
        }
'''),
    ],
    "slint/private_unstable_api.rs": [
        (175, 0, r'''    pub use slintth_runtime;
'''),
    ],
    "slint/Cargo.toml": [
        (58, 0, r'''[dependencies.slintth-runtime]
path = "../runtime"

'''),
    ],
    "slint-interpreter/Cargo.toml": [
        (50, 0, r'''[dependencies.slintth-runtime]
path = "../runtime"

'''),
    ],
    "i-slint-compiler/lib.rs": [
        (337, 0, r'''    source: &str,
'''),
        (347, 0, r'''    if compiler_config.style.is_none()
        && source.lines().next().is_some_and(|line| line.trim() == "// slintth: use SlintTh")
    {
        compiler_config.style = Some("SlintTh".into());
    }

'''),
        (361, 1, r'''    let mut loader = prepare_for_compile(doc_node.source_file.source().unwrap_or_default(), &mut diagnostics, compiler_config);
'''),
        (402, 1, r'''    let mut loader = prepare_for_compile(&source_code, &mut diagnostics, compiler_config);
'''),
        (428, 1, r'''    let mut loader = prepare_for_compile(&source_code, &mut diagnostics, compiler_config);
'''),
    ],
    "i-slint-compiler/passes/apply_default_properties_from_style.rs": [
        (33, 2, r'''            let builtin_name = builtin.name.clone();
            if matches!(builtin_name.as_str(), "Text" | "TextInput") {
                for (prop, metric) in [("font-italic", "slintth-font-italic"), ("letter-spacing", "slintth-letter-spacing")] {
                    if style_metrics.root_element.borrow().property_declarations.contains_key(metric) {
                        elem.set_binding_if_not_set(prop.into(), || Expression::PropertyReference(
                            NamedReference::new(&style_metrics.root_element, SmolStr::new_static(metric))
                        ));
                    }
                }
            }
            match builtin_name.as_str() {
'''),
        (122, 0, r'''                    bind_style_property_if_exists("default-font-size", Type::LogicalLength);
                    bind_style_property_if_exists("default-font-weight", Type::Int32);
'''),
    ],
}


def apply_edits(sdk):
    for name, edits in EDITS.items():
        path = sdk / name
        lines = path.read_text().splitlines(keepends=True)
        for start, count, replacement in reversed(edits):
            lines[start:start + count] = [replacement]
        path.write_text("".join(lines))
