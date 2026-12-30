"""Copy evidence into a report folder. Nothing that is already there is overwritten.

    python add_evidence.py REPORT_DIR screenshots shots/*.png            # -> evidence/screenshots/2030-01-31/14h05_name.png
    python add_evidence.py REPORT_DIR screenshots login.png --taken "2030-01-31 14:05" --name login-refused
    python add_evidence.py REPORT_DIR logs run.log                       # also: automated, samples
"""
import argparse
import glob
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from report_data import utf8_output


def slug(text):
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60].strip("-") or "file"


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report")
    parser.add_argument("kind", choices=("screenshots", "logs", "automated", "samples"))
    parser.add_argument("files", nargs="+")
    parser.add_argument("--taken", help="when it was taken, if the time of the file is not right")
    parser.add_argument("--name", help="new name without extension, for one file")
    args = parser.parse_args()
    files = [Path(p) for f in args.files for p in (sorted(glob.glob(f)) or [f])]
    if args.name and len(files) > 1:
        parser.error("--name is for one file")
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        parser.error("not a file: " + ", ".join(missing))
    base = Path(args.report) / "evidence" / args.kind
    for source in files:
        name = slug(args.name or source.stem)
        folder = base
        if args.kind == "screenshots":
            when = datetime.fromisoformat(args.taken) if args.taken else datetime.fromtimestamp(source.stat().st_mtime)
            folder, name = base / f"{when:%Y-%m-%d}", f"{when:%Hh%M}_{name}"
        folder.mkdir(parents=True, exist_ok=True)
        target, n = folder / (name + source.suffix.lower()), 1
        while target.exists() and target.read_bytes() != source.read_bytes():
            n += 1
            target = folder / f"{name}-{n}{source.suffix.lower()}"
        if not target.exists():
            shutil.copyfile(source, target)
        print(target.relative_to(args.report).as_posix())


if __name__ == "__main__":
    main()
