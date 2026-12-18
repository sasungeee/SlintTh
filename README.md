# SlintTh

SlintTh is a configurable Linux theme for Slint 1.18.1 standard widgets. Application developers opt in from their Slint markup. Users can then customize colors, typography, tab shapes, and motion in a TOML file shared by participating applications.

## Download the theme

Clone this repository to get the theme, its configuration loader, and the SDK preparation tools. The separate [SlintTh Gallery](https://github.com/sasungeee/SlintTh-Gallery) previews settings in a Rust application.

```sh
git clone https://github.com/sasungeee/SlintTh.git
cd SlintTh
python3 tools/prepare.py
```

Preparation requires Python 3.12+ and GNU patch. It verifies three pinned Slint crate archives against SHA-256 hashes, then assembles the themed SDK in `build/sdk/`. A populated Cargo cache or access to crates.io is required. Run this step once per fresh checkout.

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

## Development and license

After preparing the SDK, run the following checks:

```sh
cargo test --locked --manifest-path runtime/Cargo.toml
cargo test --locked --manifest-path tests/sdk/Cargo.toml
python3 tools/config_reference.py --check
```

## Licensing and distribution

SlintTh uses [GPL-3.0-only](LICENSE), including Slint 1.18.1 under its GPL option. See [NOTICE](NOTICE) for modifications and [the earlier BSD terms](LICENSE-BSD-3-Clause) for retained notices. The standalone loader depends on TOML. The patched Slint API and interpreter link that loader into applications.

- Private builds do not require public source publication. When distributing a combined application, license the whole work under GPLv3 and keep all applicable copyright, license and warranty notices. Slint’s royalty-free badge option does not waive SlintTh’s GPL obligations.
- Mark changes and their dates prominently. Preserve upstream notices and include the GPL, the retained BSD terms, and applicable third-party notices. Keep appropriate legal notices in interactive interfaces where required by GPL section 5(d).
- For downloadable binaries, offer the complete corresponding source at no extra charge alongside each binary. Include the exact application and theme revisions, upstream sources, patches, generators, required dependency sources, lockfiles, and build and installation scripts. A Git archive that omits submodules or a script that only downloads dependencies is insufficient by itself.
- Check [GPL sections 4–6](https://opensource.org/license/gpl-3-0) for other distribution methods and installation information for user products. Obtain separate permissions before distributing a proprietary combined build.
