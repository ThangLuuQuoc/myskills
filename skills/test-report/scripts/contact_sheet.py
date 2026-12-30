"""Put many screenshots on a few numbered sheets, to choose them and to spot what must not be shared.

    python contact_sheet.py OUT_DIR shots/ more/*.png       # writes sheet-01.jpg ... and index.txt
"""
import argparse
import glob
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw

from report_data import utf8_output

COLUMNS, ROWS, WIDTH, HEIGHT = 4, 4, 480, 320
TYPES = {".png", ".jpg", ".jpeg", ".webp"}


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out")
    parser.add_argument("sources", nargs="+")
    args = parser.parse_args()
    files = []
    for source in args.sources:
        found = Path(source).rglob("*") if Path(source).is_dir() else map(Path, glob.glob(source))
        files += [f for f in found if f.suffix.lower() in TYPES]
    files = sorted(set(files), key=lambda f: (f.stat().st_mtime, str(f)))
    if not files:
        parser.error("no picture found")
    out, per_sheet = Path(args.out), COLUMNS * ROWS
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    for start in range(0, len(files), per_sheet):
        sheet = Image.new("RGB", (COLUMNS * WIDTH, ROWS * HEIGHT), "white")
        draw = ImageDraw.Draw(sheet)
        for place, path in enumerate(files[start:start + per_sheet]):
            number = start + place + 1
            x, y = place % COLUMNS * WIDTH, place // COLUMNS * HEIGHT
            with Image.open(path) as picture:
                size = picture.size
                small = picture.convert("RGB")
            small.thumbnail((WIDTH - 8, HEIGHT - 22))
            sheet.paste(small, (x + 4, y + 18))
            when = f"{datetime.fromtimestamp(path.stat().st_mtime):%Y-%m-%d %H:%M}"
            draw.text((x + 4, y + 3), f"#{number}  {when}", fill="red")
            lines.append(f"{number}\t{when}\t{size[0]}x{size[1]}\t{path.as_posix()}")
        sheet.save(out / f"sheet-{start // per_sheet + 1:02d}.jpg", quality=85)
    (out / "index.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(files)} pictures on {(len(files) - 1) // per_sheet + 1} sheets in {out}")


if __name__ == "__main__":
    main()
