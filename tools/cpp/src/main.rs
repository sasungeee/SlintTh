//! Generate a header usable with Slint's matching, unmodified C++ runtime.
use i_slint_compiler::{diagnostics::BuildDiagnostics, generator, parser, CompilerConfiguration};
use std::{error::Error, path::PathBuf};

fn main() -> Result<(), Box<dyn Error>> {
    let paths: Vec<PathBuf> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    let [input, output] = paths.as_slice() else {
        return Err("usage: slintth-cpp INPUT.slint OUTPUT.h".into());
    };
    let format = generator::OutputFormat::Cpp(Default::default());
    let config = CompilerConfiguration::new(format.clone());
    let mut diagnostics = BuildDiagnostics::default();
    let syntax = parser::parse(
        std::fs::read_to_string(input)?,
        Some(input),
        &mut diagnostics,
    );
    let (doc, diagnostics, loader) = spin_on::spin_on(i_slint_compiler::compile_syntax_node(
        syntax,
        diagnostics,
        config,
    ));
    let errors = diagnostics.has_errors();
    diagnostics.print();
    if errors {
        return Err("Slint compilation failed".into());
    }
    let mut header = Vec::new();
    generator::generate(
        format,
        &mut header,
        Some(output),
        &doc,
        &loader.compiler_config,
    )?;
    std::fs::write(output, header)?;
    Ok(())
}
