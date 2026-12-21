# /// script
# requires-python = ">=3.10"
# dependencies = ["Pillow>=12.2,<14"]
# ///
"""Local checks for folders of single-image Facebook and Instagram ads."""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

from PIL import Image, ImageOps

LIMIT = 30_000_000
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}
PLACEMENTS = ("facebook-feed", "facebook-stories", "facebook-reels",
              "instagram-feed", "instagram-stories", "instagram-reels")
COLUMNS = ("file", "placement", "check", "width", "height", "bytes", "format",
           "technical_issues", "recommended_canvas", "matches_canvas",
           "file_note", "same_bytes_as", "sha256")


def technical(placement, w, h, size):
    """Awareness, single-image requirements observed 2026-09-30."""
    issues = []
    if size > LIMIT:
        issues.append("over 30 MB")
    minimum = 600 if placement in ("facebook-feed", "facebook-reels") else 500
    if w < minimum:
        issues.append(f"width below {minimum} px")
    if placement == "facebook-reels" and h < 600:
        issues.append("height below 600 px")
    ratio = Fraction(w, h)
    if placement == "facebook-feed" and ratio == Fraction(4, 5) and h < 750:
        issues.append("height below 750 px at 4:5")
    if placement == "instagram-feed" and not Fraction(4, 5) <= ratio <= Fraction(191, 100):
        issues.append("ratio outside 4:5 to 191:100")
    return issues


def inspect(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        return {"bytes": path.stat().st_size, "check": "FAIL",
                "technical_issues": "over 30 MB", "file_note": "decode skipped"}
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as image:
            if image.width * image.height > 40_000_000:
                raise ValueError("local safety limit of 40 megapixels")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("animated or multi-frame image")
            image.verify()
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as image:
            image.load()
            fmt = image.format
            w, h = ImageOps.exif_transpose(image).size
    note = "" if FORMATS.get(path.suffix.lower()) == fmt else "extension differs from image format"
    return {"width": w, "height": h, "bytes": len(data), "format": fmt,
            "file_note": note, "sha256": hashlib.sha256(data).hexdigest()}


def audit(files, placements):
    seen = {}
    for file in files:
        try:
            info = inspect(file)
        except ValueError as exc:
            info = {"check": "REVIEW", "file_note": str(exc)}
        except (OSError, SyntaxError, EOFError, Image.DecompressionBombError,
                Image.DecompressionBombWarning):
            info = {"check": "REVIEW", "file_note": "could not safely decode a single JPEG or PNG"}
        if info.get("sha256"):
            first = seen.setdefault(info["sha256"], file.name)
            if first != file.name:
                info["same_bytes_as"] = first
        for placement in placements:
            canvas = (1440, 1800) if placement.endswith("-feed") else (1440, 2560)
            row = dict(info, file=file.name, placement=placement,
                       recommended_canvas="%dx%d" % canvas)
            if "width" in info:
                w, h = info["width"], info["height"]
                issues = technical(placement, w, h, info["bytes"])
                row.update(technical_issues=" / ".join(issues),
                           matches_canvas=(w, h) == canvas,
                           check="FAIL" if issues else "REVIEW" if info["file_note"] else "PASS")
            yield {k: row.get(k, "") for k in COLUMNS}


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Flat folder of exported images")
    parser.add_argument("-p", "--placement", choices=PLACEMENTS, action="append",
                        help="Repeat to select multiple placements. Defaults to all six.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of CSV")
    args = parser.parse_args(argv)
    try:
        files = sorted(p for p in args.folder.iterdir() if p.suffix.lower() in FORMATS)
    except OSError:
        parser.error("Cannot read the folder")
    if not files:
        parser.error("No JPG, JPEG or PNG filenames found")
    rows = list(audit(files, dict.fromkeys(args.placement or PLACEMENTS)))
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        writer = csv.writer(sys.stdout, lineterminator="\r\n", quoting=csv.QUOTE_ALL)
        writer.writerow(COLUMNS)
        writer.writerows([safe(r[k]) for k in COLUMNS] for r in rows)
    for state in ("PASS", "FAIL", "REVIEW"):
        print(state, sum(r["check"] == state for r in rows), file=sys.stderr)
    return int(any(r["check"] != "PASS" for r in rows))


if __name__ == "__main__":
    sys.exit(main())
