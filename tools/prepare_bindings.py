"""Prepare a separate Slint source tree for building interpreter-based bindings."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from prepare import ROOT, copy_notices

# Recorded in .cargo_vcs_info.json in all three verified crates.
REVISION = "372cf0ee5577c3dfec309a45e7b778ba4e81b734"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="https://github.com/slint-ui/slint.git",
                        help="upstream Git URL or local Slint clone")
    parser.add_argument("--sdk", type=Path, default=ROOT / "build/sdk")
    parser.add_argument("--output", type=Path, default=ROOT / "build/slint-source")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error(f"{output} already exists")
    if not (args.sdk / "i-slint-compiler/widgets/SlintTh").is_dir():
        parser.error("run python3 tools/prepare.py first")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tree = Path(temp) / "slint"
        subprocess.run(["git", "clone", "--depth", "1", "--branch", "v1.18.1",
                        "--recurse-submodules", args.source, str(tree)], check=True)
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tree, text=True).strip()
        if rev != REVISION:
            raise ValueError("Unexpected upstream revision")
        roots = {"i-slint-compiler": "internal/compiler", "slint-interpreter": "internal/interpreter",
                 "slint": "api/rs/slint"}
        for line in (ROOT / "tools/sdk.patch").read_text().splitlines():
            if not line.startswith("+++ b/"):
                continue
            crate, name = line[6:].split("/", 1)
            if name != "Cargo.toml":
                shutil.copyfile(args.sdk / crate / name, tree / roots[crate] / name)
        shutil.copytree(args.sdk / "i-slint-compiler/widgets/SlintTh",
                        tree / "internal/compiler/widgets/SlintTh")
        runtime = tree / "internal/slintth-runtime"
        shutil.copytree(args.sdk / "runtime", runtime, ignore=shutil.ignore_patterns("target"))
        for crate in ("slint", "slint-interpreter"):
            base = tree / roots[crate]
            with (base / "Cargo.toml").open("a") as manifest:
                manifest.write(f'\n[dependencies.slintth-runtime]\npath = "{os.path.relpath(runtime, base)}"\n')
        copy_notices(runtime)
        shutil.copy2(ROOT / "NOTICE", tree / "NOTICE-SlintTh")
        tree.rename(output)
    print(output)


if __name__ == "__main__":
    main()
