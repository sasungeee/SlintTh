# SlintTh

SlintTh is a configurable Linux theme for Slint 1.18.1 standard widgets. Application developers opt in from their Slint markup. Users can then customize colors, typography, tab shapes, and motion in a TOML file shared by participating applications.

## Download the theme

Clone this repository to get the theme, its configuration loader, and the SDK preparation tools. The separate [SlintTh Gallery](https://github.com/sasungeee/SlintTh-Gallery) previews settings in a Rust application.

```sh
git clone https://github.com/sasungeee/SlintTh.git
cd SlintTh
python3 tools/prepare.py
```

Preparation requires Python 3.12+. It verifies three pinned Slint crate archives against SHA-256 hashes, then assembles the themed SDK in `build/sdk/`. A populated Cargo cache or access to crates.io is required. Run this step once per fresh checkout.

## Use the theme in an application

Add the directive on the first line of the root UI file and import standard widgets as usual. All three host examples compile or load [the same UI](examples/hello.slint).

```slint
// slintth: use SlintTh
import { Button } from "std-widgets.slint";

export component Hello inherits Window {
    Button { text: "Hello from SlintTh"; }
}
```

**Rust.** Install Rust 1.92+ and Linux windowing dependencies for Slint's winit backend. From the theme checkout, run the example:

```sh
cargo run --locked --manifest-path examples/rust/Cargo.toml
```

In your own application, pin both `slint` and `slint-build` to `=1.18.1`. Put the following overrides in the workspace root manifest, adjusting the paths to your prepared theme checkout. Compile your root UI with `slint_build::compile` in `build.rs`. [Example manifest](examples/rust/Cargo.toml)

```toml
[patch.crates-io]
slint = { path = "../SlintTh/build/sdk/slint" }
i-slint-compiler = { path = "../SlintTh/build/sdk/i-slint-compiler" }
```

**C++.** Install the official Slint 1.18.1 C++ SDK, CMake 3.21+, a C++ compiler and Cargo. The example generates its header with the themed compiler and links the configuration runtime. Distribute that runtime with your executable. [CMake example](examples/cpp/CMakeLists.txt)

```sh
cmake -S examples/cpp -B build/cpp -DCMAKE_PREFIX_PATH=/path/to/slint-1.18.1
cmake --build build/cpp
./build/cpp/hello
```

**Python.** Build the Python binding against the themed interpreter. The preparation script checks out the pinned upstream Slint sources and submodules. Then install the binding in a virtual environment:

```sh
python3 tools/prepare_bindings.py
python3 -m venv .venv
.venv/bin/pip install ./build/slint-source/api/python
.venv/bin/python examples/python/main.py
```

An explicit compiler style takes precedence over the directive. Interpreted applications can compile another view when switching themes. Ahead-of-time Rust and C++ applications can compile one view per supported style.

## Configure an installed application

Choose either annotated example. Both contain identical settings and have only global overrides enabled. [English config](examples/config.toml) · [Русский конфиг](examples/config.ru.toml)

```sh
config_dir="${XDG_CONFIG_HOME:-$HOME/.config}/SlintTh"
mkdir -p "$config_dir"
cp -i examples/config.toml "$config_dir/config.toml"
```

Edit the installed file and restart the application. With `mode = "auto"`, Linux reads the GNOME color-scheme preference via GSettings and falls back to light. The system's reduced-motion setting takes precedence. An invalid value falls back to the next applicable setting.

```toml
mode = "auto"

[global]
radius = 10

[widgets.TabWidget]
tab-detached = true
selected-radius = 16
inactive-radius = 4

[dark.widgets.TabWidget]
inactive-background = "#334155"

[widgets.Button.animate-background]
duration = 180
curve = [0.25, 0.1, 0.25, 1.0]
```

Uncomment the section header as well as its keys when editing an example. Instance state, instance, widget state, widget and global settings apply in descending priority. A light or dark override takes precedence within its section. For per-button rules, declare `theme-scope: "Button#save";` and configure `[instances.save]`.

## Development

After preparing the SDK, run the following checks:

```sh
cargo test --locked --manifest-path runtime/Cargo.toml
cargo test --locked --manifest-path tests/sdk/Cargo.toml
python3 tools/config_reference.py --check
```

## Licensing and distribution

The [BSD-3-Clause license](LICENSE) covers original SlintTh code. You can use that code in open or closed applications. Keep the copyright notice, conditions and disclaimer in source distributions and reproduce them in documentation or other materials shipped with binaries. Do not imply endorsement by the contributors.

Slint has separate terms. Run `python3 tools/prepare.py` locally or in CI. The script verifies the three pinned archives before applying [SlintTh edits](tools/sdk_edits.py) and generating widgets. Keep `build/sdk/` and `build/slint-source/` out of source releases and public build artifacts. See [NOTICE](NOTICE) for changes. Preserve upstream license notices and check the licenses of other dependencies.

For an eligible closed-source desktop application using [Slint Royalty-Free 2.0](https://slint.dev/legal/royalty-free/):

1. Ship Slint only as an integrated part of the application. Do not expose Slint APIs or distribute the SDK, bindings or compiler separately under these terms. Embedded systems are excluded.
2. Include the standard `AboutSlint` widget on an About screen accessible from the top-level menu, as in [SlintTh Gallery](https://github.com/sasungeee/SlintTh-Gallery). Section 2 also permits a splash screen when there is no About screen, or a clearly visible official badge on a public webpage.
3. Include the SlintTh BSD license and applicable third-party notices with the application. The theme does not insert attribution automatically.

Local preparation does not grant additional rights. For other uses, check the [Slint license options](https://slint.dev/get-started). Choosing Slint’s GPLv3 option requires distributing the combined work under GPLv3 and complying with its source requirements.
