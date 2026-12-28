"""Replay a controlled target / distractor / target sequence with public images."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/ref/storefront_dev_1226"
OUTPUT = ROOT / "results/showcase"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speak", action="store_true", help="Enable local speech output")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as folder:
        for i in range(30):
            image = "T01_front_91.jpg" if 10 <= i < 20 else "T06_side1_106.jpg"
            shutil.copyfile(DATA / image, Path(folder) / f"{i:02}.jpg")
        command = [
            sys.executable, ROOT / "tools/demo.py",
            "--reference", DATA / "T06_front_105.jpg",
            "--source", "dir", "--input", folder, "--fps", "4",
            "--name", "replay", "--out-dir", OUTPUT,
            "--events", OUTPUT / "replay.csv", "--hud-mode", "clean",
        ]
        if args.speak:
            command.append("--speak")
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
