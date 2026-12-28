"""Scanned sculpture (third-party 3D models): fetch, derive, verify.

Each figure is a 3D scan under one of tools/cc0.py's licences (`licence_errors`), recorded in
assets/sculpture/LOCK.json in the entry format of assets/cc0/LOCK.json (page, licence, authors,
pd_basis, downloaded, originals with url, bytes and sha256, derivatives with file and sha256) plus
`object` (the holder's inventory number), `work` (what the original is, where and when, as the
holder's record gives it: check it against research/ before it becomes player-facing text) and
`pose` (how the scan is turned and sized, and its triangle budget).

Originals are kept in .cache/sculpture/ (git-ignored); the derivative the church build reads is
committed as assets/sculpture/<name>.mesh (format and frame: tools/blender/statuary.py). A church
that uses a figure records the derivative's sha256 in its manifest (`sculpture`), so only that
church goes stale when a figure changes.

  python3 -I tools/sculpture.py fetch-smk <name> <object number> <up> <front> <height m|w<width m>> <tris>
        a scan from SMK Open (Statens Museum for Kunst, api.smk.dk): records it, downloads the
        decimated scan SMK offers ("_small.stl", else the smallest file) and derives it;
        <up> and <front> are axes of the scan ("+y", "-x", ...)
  python3 -I tools/sculpture.py fetch-zenodo <name> <record> <file suffix> <up> <front> <height m|w<width m>> <tris> <period> <title> <date>
        a scan from Zenodo (zenodo.org): the record's glb whose name ends in <file suffix>, under the record's
        licence (one of tools/cc0.py's); a licence that asks for a credit gets it from <title> and the record's
        authors, in the period that uses the figure (`cc0.py credits` afterwards)
  python3 -I tools/sculpture.py derive [<name> ...]   remake derivatives from the cached originals
                                                      (Blender, through tools/cpu-run: no render, no bake)
  python3 -I tools/sculpture.py stone                 remake assets/sculpture/stone.webp, the figures' colour
                                                      map (ours, procedural: pale limestone without joints;
                                                      a church names it in Church.artwork; needs numpy, Pillow)
  python3 -I tools/sculpture.py verify                licences and derivatives against the lock

`verify` is stdlib only (a publish gate and CI step).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import cc0  # noqa: E402

ASSETS = os.path.join(ROOT, "assets", "sculpture")
LOCK = os.path.join(ASSETS, "LOCK.json")
CACHE = os.path.join(ROOT, ".cache", "sculpture")
SMK_API = "https://api.smk.dk/api/v1/art/"
USER_AGENT = "cathedrals-asset-fetch/1.0"
DERIVE_VERSION = 1
DERIVE = (f"tools/blender/derive_sculpture.py v{DERIVE_VERSION}: welded, turned to +z up facing -x, scaled, "
          "loose pieces under 1% dropped, holes (a cast's open back) filled, 3 mm voxel remesh, edge-collapse decimation to the "
          "pose's triangle budget, cleaned to a closed shell")
SMK_PD = ("The original is a medieval sculpture (its sculptor died centuries ago) and the scanned object is a "
          "19th or early 20th century plaster cast of it; SMK publishes the record and its 3D scan as free of "
          "known copyright (Public Domain Mark 1.0 in the API record's `rights`, `public_domain: true`).")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_lock(path=LOCK):
    if not os.path.exists(path):
        return {"assets": {}}
    with open(path) as fh:
        return json.load(fh)


def save_lock(lock, path=LOCK):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(lock, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def _get(url):
    return cc0._get(url)  # curl: the system's certificate store


def fetch_smk(name, number, up, front, size, tris, lock):
    rec = json.loads(_get(SMK_API + "?object_number=" + urllib.parse.quote(number, safe="") + "&lang=en"))["items"][0]
    if not rec.get("public_domain"):
        raise SystemExit(f"{number}: SMK does not mark it public domain")
    files = rec.get("files_3D") or []
    if not files:
        raise SystemExit(f"{number}: no 3D file")
    small = [f for f in files if "_small" in f["url"]] or sorted(files, key=lambda f: f.get("file_size", 1 << 62))
    url = small[0]["url"]
    data = _get(url)
    os.makedirs(CACHE, exist_ok=True)
    file = name + ".stl"
    with open(os.path.join(CACHE, file), "wb") as fh:
        fh.write(data)
    orig = (rec.get("original") or [{}])[0]
    pose = {"up": up, "front": front, "tris": int(tris)}
    pose["widthM" if size.startswith("w") else "heightM"] = float(size.lstrip("w"))
    lock["assets"][name] = {
        "source": "SMK Open (Statens Museum for Kunst, Copenhagen), Royal Cast Collection",
        "page": rec.get("frontend_url") or f"https://open.smk.dk/artwork/image/{number}",
        "licence": "public-domain",
        "pd_basis": SMK_PD,
        "rights": rec.get("rights"),
        "authors": [],
        "object": number,
        "downloaded": datetime.date.today().isoformat(),
        "work": {
            "title": (rec.get("titles") or [{}])[0].get("title", ""),
            "cast": "plaster cast; " + "; ".join(p.get("notes", "") for p in rec.get("production", []) if p.get("notes")),
            "original": "; ".join(orig.get("object_history_note", [])),
            "date": "; ".join(orig.get("production_date_notes", [])),
            "material": "; ".join(orig.get("technique", [])),
            "note": "as SMK's record gives it; check against research/ before citing in player-facing text",
        },
        "originals": {"scan": {"url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "file": file}},
        "pose": pose,
    }
    save_lock(lock)
    derive([name], lock)


def fetch_zenodo(name, record, suffix, up, front, size, tris, period, title, date, lock):
    rec = json.loads(_get(f"https://zenodo.org/api/records/{int(record)}"))
    meta = rec["metadata"]
    lic = (meta.get("license") or {}).get("id", "").upper()
    if lic not in cc0.LICENCES:
        raise SystemExit(f"{record}: licence {lic!r} is not one we take")
    files = [f for f in rec["files"] if f["key"].endswith(suffix)]
    if len(files) != 1:
        raise SystemExit(f"{record}: {len(files)} files end in {suffix}")
    url = files[0]["links"]["self"]
    data = _get(url)
    os.makedirs(CACHE, exist_ok=True)
    file = name + ".glb"
    with open(os.path.join(CACHE, file), "wb") as fh:
        fh.write(data)
    pose = {"up": up, "front": front, "tris": int(tris)}
    pose["widthM" if size.startswith("w") else "heightM"] = float(size.lstrip("w"))
    lock["assets"][name] = {
        "source": "Zenodo (3DBigDataSpace), Scan the World",
        "page": f"https://zenodo.org/records/{int(record)}",
        "licence": lic,
        "rights": cc0.LICENCES[lic][1],
        "authors": [c["name"].replace("-", " ") for c in meta["creators"]],
        "object": str(record),
        "title": title,
        "work_date": date,
        "used_by": [period],
        "downloaded": datetime.date.today().isoformat(),
        "work": {"title": meta["title"], "note": "title of the scan's record; the sculptor, date and place are in research/topics/added-furnishings.md"},
        "originals": {"scan": {"url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "file": file}},
        "pose": pose,
    }
    save_lock(lock)
    derive([name], lock)


def derive(names, lock):
    for name in names or sorted(lock["assets"]):
        a = lock["assets"][name]
        o = a["originals"]["scan"]
        src = os.path.join(CACHE, o["file"])
        if not os.path.exists(src) or sha256_file(src) != o["sha256"]:
            data = _get(o["url"])
            if hashlib.sha256(data).hexdigest() != o["sha256"]:
                raise SystemExit(f"{name}: the download differs from the lock")
            os.makedirs(CACHE, exist_ok=True)
            with open(src, "wb") as fh:
                fh.write(data)
        dst = os.path.join(ASSETS, name + ".mesh")
        os.makedirs(ASSETS, exist_ok=True)
        subprocess.run([os.path.join(HERE, "cpu-run"), f"cathedrals:sculpture {name}", "blender", "-b", "--factory-startup",
                        "--python-exit-code", "1", "--python", os.path.join(HERE, "blender", "derive_sculpture.py"),
                        "--", src, dst, json.dumps(a["pose"])], check=True, cwd=ROOT)
        a["derive"] = DERIVE
        a["derivatives"] = {"mesh": {"file": name + ".mesh", "sha256": sha256_file(dst), "bytes": os.path.getsize(dst)}}
        save_lock(lock)


def stone(px=256, seed=41, tone=(206, 198, 180)):
    """A tileable pale limestone: soft mottling and fine grain round `tone`, no joints."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(px)
    r = np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)

    def band(sigma):  # periodic noise, low-passed at `sigma` cycles per pixel, scaled to unit deviation
        n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((px, px))) * np.exp(-(r / sigma) ** 2)).real
        return n / n.std()

    shade = 1.0 + 0.035 * band(0.02) + 0.02 * band(0.12) + 0.012 * rng.standard_normal((px, px))
    warm = 0.012 * band(0.03)
    rgb = np.stack([tone[0] * shade * (1 + warm), tone[1] * shade, tone[2] * shade * (1 - warm)], axis=2)
    Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(ASSETS, "stone.webp"), lossless=True)


def verify(lock=None):
    """Errors (list of str): licences, and derivatives missing or different from the lock."""
    lock = lock or load_lock()
    errs = cc0.credit_errors({"assets": {n: lock["assets"][n] for n in cc0.needs_credit(lock)}}) + ([] if cc0.load_credits() == cc0.credits(sculpture=lock) else
                                      ["src/world/credits.json differs from the lock: run `python3 -I tools/cc0.py credits`"])
    for name, a in sorted(lock["assets"].items()):
        errs.extend(cc0.licence_errors(name, a))
        d = (a.get("derivatives") or {}).get("mesh")
        if not d:
            errs.append(f"{name}: no derivative")
            continue
        path = os.path.join(ASSETS, d["file"])
        if not os.path.exists(path):
            errs.append(f"{name}: {d['file']} is missing")
        elif sha256_file(path) != d["sha256"]:
            errs.append(f"{name}: {d['file']} differs from the lock")
        if a.get("derive") != DERIVE:
            errs.append(f"{name}: derived by an older recipe; run tools/sculpture.py derive {name}")
    return errs


def main(argv):
    if len(argv) >= 1 and argv[0] == "verify":
        errs = verify()
        print("\n".join(errs) if errs else "OK")
        return 1 if errs else 0
    if len(argv) == 7 and argv[0] == "fetch-smk":
        fetch_smk(*argv[1:], load_lock())
        return 0
    if len(argv) == 11 and argv[0] == "fetch-zenodo":
        fetch_zenodo(*argv[1:], load_lock())
        return 0
    if argv == ["stone"]:
        stone()
        return 0
    if len(argv) >= 1 and argv[0] == "derive":
        derive(argv[1:], load_lock())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
