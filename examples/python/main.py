"""Run inside a virtual environment containing the SlintTh build of Slint."""
from pathlib import Path

import slint

ui = slint.load_file(str(Path(__file__).resolve().parents[1] / "hello.slint"))
ui.Hello().run()
