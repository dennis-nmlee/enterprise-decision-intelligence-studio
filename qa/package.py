"""Make the portable static release. No dependency installation or server."""

import argparse
from pathlib import Path
from shutil import copyfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
out = parser.parse_args().directory
out.mkdir(exist_ok=True, parents=True)
for name in ("index.html", "studio.css", "mark.svg", "app.js", "engine.js", "sw.js"):
    copyfile(root / "public" / name, out / name)
for name in ("edis-90s.mp4", "captions.srt", "watch.html"):
    copyfile(root / "media" / name, out / name)
copyfile(root / "LICENSE", out / "LICENSE.txt")
