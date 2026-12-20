"""Download the official anki Linux wheel and relabel it manylinux_2_34.

Why: anki's Linux wheels are tagged manylinux_2_35 (built on Ubuntu 22.04), but
Vercel's Python runtime is Amazon Linux 2023 with glibc 2.34, so pip/uv refuse
to install them. The compiled library (_rsbridge.so) only references symbols up
to GLIBC_2.34, which this script checks before relabelling. Nothing else in the
wheel changes.

Usage: python scripts/vendor_anki.py [version]
"""
import base64
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

VERSION = sys.argv[1] if len(sys.argv) > 1 else "26.11"
OUT_DIR = Path(__file__).resolve().parent.parent / "vendor"
MAX_GLIBC = (2, 34)

meta = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/anki/{VERSION}/json"))
src = next(u for u in meta["urls"] if re.search(r"manylinux_2_\d+_x86_64\.whl$", u["filename"]))
data = urllib.request.urlopen(src["url"]).read()
assert hashlib.sha256(data).hexdigest() == src["digests"]["sha256"], "PyPI hash mismatch"
print("downloaded", src["filename"], "sha256 ok")

zin = zipfile.ZipFile(io.BytesIO(data))
so = zin.read("anki/_rsbridge.so")
needed = max(tuple(map(int, v.split(b"."))) for v in re.findall(rb"GLIBC_(2\.\d+)", so))
assert needed <= MAX_GLIBC, f"wheel needs GLIBC {needed}, Vercel has {MAX_GLIBC}"
print("max GLIBC symbol needed:", ".".join(map(str, needed)))

old_tag = re.search(r"(manylinux_2_\d+_x86_64)", src["filename"]).group(1)
new_tag = "manylinux_2_34_x86_64"
dist_info = next(n.split("/")[0] for n in zin.namelist() if n.endswith(".dist-info/WHEEL"))
wheel_path, record_path = f"{dist_info}/WHEEL", f"{dist_info}/RECORD"
wheel_txt = zin.read(wheel_path).decode().replace(old_tag, new_tag)


def record_hash(b: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b"=").decode()


OUT_DIR.mkdir(exist_ok=True)
for old in OUT_DIR.glob("anki-*.whl"):
    old.unlink()
out = OUT_DIR / src["filename"].replace(old_tag, new_tag)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        if item.filename == wheel_path:
            zout.writestr(item, wheel_txt)
        elif item.filename == record_path:
            lines = []
            for line in zin.read(record_path).decode().splitlines():
                if line.startswith(wheel_path + ","):
                    line = f"{wheel_path},{record_hash(wheel_txt.encode())},{len(wheel_txt.encode())}"
                lines.append(line)
            zout.writestr(item, "\n".join(lines) + "\n")
        else:
            zout.writestr(item, zin.read(item.filename))
print("wrote", out.relative_to(OUT_DIR.parent))
