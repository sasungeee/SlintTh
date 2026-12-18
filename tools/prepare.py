"""Assemble a pinned, project-local SlintTh SDK from verified upstream releases."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tarfile
import tempfile
import urllib.request

from sdk_edits import apply_edits
from widgets import generate

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.18.1"
HASHES = {
    "i-slint-compiler": "f55d48ebef05e2bf09ba5a1fc67bcb11033b9e12a2a50ed3105c7d25e2b539d0",
    "slint": "15e477d5ff6fec20909100ff8f7062432ebfbda7a62a0f37d0252aa126f38c83",
    "slint-interpreter": "645cf39fcf871b5b49f7319973e8dee7af03ee51c5a2c8e1e7466d72acc8b217",
}


def unpack(name, cache, dest):
    filename = f"{name}-{VERSION}.crate"
    archive = next(cache.glob(f"*/{filename}"), None)
    if archive is None:
        archive = dest / filename
        with urllib.request.urlopen(f"https://static.crates.io/crates/{name}/{filename}", timeout=60) as response:
            archive.write_bytes(response.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != HASHES[name]:
        raise ValueError(f"Checksum mismatch for {filename}")
    with tarfile.open(archive) as tar:
        tar.extractall(dest, filter="data")
    (dest / f"{name}-{VERSION}").rename(dest / name)
    if archive.parent == dest:
        archive.unlink()


def copy_notices(dest):
    shutil.copy2(ROOT / "LICENSE", dest / "LICENSE-SlintTh")
    shutil.copy2(ROOT / "LICENSE-BSD-3-Clause", dest / "LICENSE-BSD-3-Clause-SlintTh")
    shutil.copy2(ROOT / "NOTICE", dest / "NOTICE-SlintTh")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/sdk")
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        parser.error(f"{output} already exists. Choose an empty destination.")
    cache = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")) / "registry/cache"
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        sdk = Path(temp) / "sdk"
        sdk.mkdir()
        for name in HASHES:
            unpack(name, cache, sdk)
        shutil.copytree(ROOT / "runtime", sdk / "runtime", ignore=shutil.ignore_patterns("target"))
        apply_edits(sdk)
        generate(sdk / "i-slint-compiler/widgets")
        copy_notices(sdk)
        sdk.rename(output)
    print(output)


if __name__ == "__main__":
    main()
