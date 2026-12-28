"""Third-party assets: fetch, derive, verify (owner's rules, 2026-12-02 and 2026-12-05; see
docs/superpowers/specs/2026-12-02-realistic-materials-design.md and the design document's Revisions).

Allowed licences (LICENCES): CC0, CC BY, CC BY-SA, CC BY-NC and CC BY-NC-SA (3.0 or 4.0), and public
domain (NC since 2026-12-14: the game is non-commercial, and must stay so while it holds an NC asset). Public domain
covers faithful photos of two-dimensional public-domain artworks (EU DSM Directive Art. 14; Wikimedia
Commons "PD-Art"), and needs `pd_basis` saying why. Photos of three-dimensional objects (statues,
reliefs) are the photographer's work: they need a licence of their own. No ND, nothing without
a named licence. Every CC BY variant needs `authors` and `page`, and a credit in the game before
they are published: a `title` (the name shown) and `used_by` (ids of the periods whose church or
surroundings use the asset). `credits` writes src/world/credits.json from them (period -> credits; the
lectern panel shows it, src/ui/panel.js); `verify --publish` fails when a title or `used_by` is missing
or the committed file differs. The folder is still called assets/cc0 (historical name).

Each asset is recorded in assets/cc0/LOCK.json: where it came from (page, licence, authors, download
date, physical size) and, per map, the original download (url, bytes, sha256) and the derivative the
build reads (file, sha256). Originals are kept in .cache/cc0/ (git-ignored); derivatives, cut to the
build's resolution, are committed under assets/cc0/<asset>/.

Two kinds of asset: material scans (`kind` absent: Poly Haven, five maps, used by textures.py
recipes; their lock_hash is a build input of every church) and flat images (`kind: "image"`: one
colour map, e.g. a museum photo of a stained-glass panel, from Wikimedia Commons; the church that
uses one records its derivative's sha256 in its own manifest, so only that church goes stale).

  python3 -I tools/cc0.py fetch <asset> [<asset> ...]   Poly Haven: download the originals, then derive
                                                        (a model: only its MODEL_MAP png, as an image)
  python3 -I tools/cc0.py fetch-commons <asset> "File:<title>" [x0,y0,x1,y1] [pd_basis]
                                                        an image from Wikimedia Commons, cropped to the
                                                        given fractions of the original (default whole)
  python3 -I tools/cc0.py fetch-nasa <asset> <file url> <page url>
                                                        an image by NASA (not copyrighted: public domain),
                                                        e.g. the CGI Moon Kit's colour map (the night sky's moon)
  python3 -I tools/cc0.py derive [<asset> ...]          remake derivatives from the cached originals
  python3 -I tools/cc0.py verify [--publish]            check every derivative and licence against the lock
  python3 -I tools/cc0.py credits                       write src/world/credits.json (the game's asset credits)

`fetch` and `derive` need Pillow (tooling only, never the page or the Blender build). `verify` and
`credits` and the functions the build and tests import (`load_lock`, `verify`, `asset_files`,
`lock_hash`) are stdlib only.

Derivatives (DERIVE_VERSION 1): every map resized (Lanczos) to DERIVE_PX square; colour, normal
(OpenGL, +y up), roughness and ambient occlusion as lossless WebP (8-bit); height as a 16-bit
greyscale PNG (the original's full range, not renormalised). Images (IMAGE_DERIVE_VERSION 1): the
crop, resized (Lanczos) so the longer side is at most IMAGE_PX (or the asset's `max_px`), as lossless
RGB WebP (or lossy at the asset's `webp_quality`: large paintings that only feed an atlas).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets", "cc0")
CACHE = os.path.join(ROOT, ".cache", "cc0")
LOCK = os.path.join(ASSETS, "LOCK.json")
CREDITS = os.path.join(ROOT, "src", "world", "credits.json")
PERIODS = os.path.join(ROOT, "src", "world", "periods.json")

API = "https://api.polyhaven.com"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
IMAGE_PX = 1024
IMAGE_WHITE = 237  # what an image's `white_point` is scaled to
IMAGE_DERIVE_VERSION = 1
# Commons LicenseShortName -> our licence id
COMMONS_LICENCES = {"CC0": "CC0-1.0", "Public domain": "public-domain", "CC BY 3.0": "CC-BY-3.0",
                    "CC BY 4.0": "CC-BY-4.0", "CC BY-SA 3.0": "CC-BY-SA-3.0", "CC BY-SA 4.0": "CC-BY-SA-4.0",
                    "CC BY-NC 3.0": "CC-BY-NC-3.0", "CC BY-NC 4.0": "CC-BY-NC-4.0",
                    "CC BY-NC-SA 3.0": "CC-BY-NC-SA-3.0", "CC BY-NC-SA 4.0": "CC-BY-NC-SA-4.0"}
USER_AGENT = "cathedrals-asset-fetch/1.0"  # Poly Haven API terms 2.4: a UA naming the software
RES = "2k"
MODEL_MAP = "leaves_diff"  # what `fetch` takes from a Poly Haven model (type 2)
MODEL_RES = "1k"
DERIVE_PX = 1024
DERIVE_VERSION = 1
# derivative map -> (Poly Haven map names in order of preference, original format, derivative file)
MAPS = {
    "color": (("Diffuse", "diff_png"), "jpg", "color.webp"),
    "normal": (("nor_gl",), "jpg", "normal.webp"),
    "rough": (("Rough",), "jpg", "rough.webp"),
    "ao": (("AO",), "jpg", "ao.webp"),
    "height": (("Displacement",), "png", "height.png"),
}


# licence id -> (needs attribution, licence page)
LICENCES = {
    "CC0-1.0": (False, "https://creativecommons.org/publicdomain/zero/1.0/"),
    "public-domain": (False, "https://creativecommons.org/publicdomain/mark/1.0/"),
    "CC-BY-3.0": (True, "https://creativecommons.org/licenses/by/3.0/"),
    "CC-BY-4.0": (True, "https://creativecommons.org/licenses/by/4.0/"),
    "CC-BY-SA-3.0": (True, "https://creativecommons.org/licenses/by-sa/3.0/"),
    "CC-BY-SA-4.0": (True, "https://creativecommons.org/licenses/by-sa/4.0/"),
    # non-commercial (owner, 2026-12-14): allowed while the game earns nothing
    "CC-BY-NC-3.0": (True, "https://creativecommons.org/licenses/by-nc/3.0/"),
    "CC-BY-NC-4.0": (True, "https://creativecommons.org/licenses/by-nc/4.0/"),
    "CC-BY-NC-SA-3.0": (True, "https://creativecommons.org/licenses/by-nc-sa/3.0/"),
    "CC-BY-NC-SA-4.0": (True, "https://creativecommons.org/licenses/by-nc-sa/4.0/"),
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_lock(path=LOCK):
    if not os.path.exists(path):
        return {"assets": {}}
    with open(path) as fh:
        return json.load(fh)


def save_lock(lock, path=LOCK):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(lock, fh, indent=2, sort_keys=True)
        fh.write("\n")


def asset_files(name, lock=None):
    """{map: absolute path of the derivative} for a locked asset."""
    lock = lock or load_lock()
    a = lock["assets"][name]
    return {m: os.path.join(ASSETS, name, d["file"]) for m, d in a["derivatives"].items()}


def licence_errors(name, a):
    """Errors (list of str) in one asset's licence record."""
    lic = a.get("licence")
    if lic not in LICENCES:
        return [f"{name}: licence {lic!r} is not one of {', '.join(sorted(LICENCES))}"]
    errs = []
    if not a.get("page"):
        errs.append(f"{name}: no source page")
    if LICENCES[lic][0] and not a.get("authors"):
        errs.append(f"{name}: {lic} needs the authors for its credit")
    if lic == "public-domain" and not a.get("pd_basis"):
        errs.append(f"{name}: public domain needs pd_basis (why the work and the photo are free)")
    return errs


def needs_credit(lock=None):
    """Names of the assets whose licence asks for attribution."""
    lock = lock or load_lock()
    return sorted(n for n, a in lock["assets"].items() if LICENCES.get(a.get("licence"), (False,))[0])


# licence id -> the name shown in the game's credits
LICENCE_NAMES = {"CC0-1.0": "CC0", "public-domain": "public domain",
                 "CC-BY-3.0": "CC BY 3.0", "CC-BY-4.0": "CC BY 4.0",
                 "CC-BY-SA-3.0": "CC BY-SA 3.0", "CC-BY-SA-4.0": "CC BY-SA 4.0",
                 "CC-BY-NC-3.0": "CC BY-NC 3.0", "CC-BY-NC-4.0": "CC BY-NC 4.0",
                 "CC-BY-NC-SA-3.0": "CC BY-NC-SA 3.0", "CC-BY-NC-SA-4.0": "CC BY-NC-SA 4.0"}


def credited(lock=None):
    """Names of the assets the game's credits list: those whose licence asks for it, and any other that
    was given a `title` (an artwork shown in a church is named there, whatever its licence)."""
    lock = lock or load_lock()
    return sorted(set(needs_credit(lock)) | {n for n, a in lock["assets"].items() if a.get("title")})


def period_ids(path=PERIODS):
    with open(path) as fh:
        return [p["id"] for p in json.load(fh)["periods"]]


def credit_errors(lock=None, periods=None):
    """Errors (list of str) in the credit records of the assets that need one: a title to show, and
    used_by, the periods whose church or surroundings use the asset."""
    lock = lock or load_lock()
    periods = period_ids() if periods is None else periods
    errs = []
    for n in credited(lock):
        a = lock["assets"][n]
        if not a.get("title"):
            errs.append(f"{n}: needs a title for its credit in the game")
        used = a.get("used_by")
        if not used:
            errs.append(f"{n}: needs used_by (the periods that use it) for its credit in the game")
        errs += [f"{n}: used_by names an unknown period {p!r}" for p in used or [] if p not in periods]
        if "\u2014" in a.get("title", "") + "".join(a.get("authors") or []):
            errs.append(f"{n}: em dash in a player-visible credit")
    return errs


def credits(lock=None, sculpture=None):
    """The game's asset credits (the content of src/world/credits.json): period id -> the assets with an
    attribution licence that its church or surroundings use, and the artworks shown in it, by title. shareAlike marks CC BY-SA and BY-NC-SA: what is
    made from the asset is shared under the same licence, and the panel says so."""
    lock = lock or load_lock()
    sculpture = sculpture if sculpture is not None else load_lock(SCULPTURE_LOCK)
    out = {}
    for a in [lk["assets"][n] for lk in (lock, sculpture) for n in credited(lk)]:
        lic = a["licence"]
        entry = {"title": a.get("title", ""), "authors": list(a.get("authors") or []),
                 "licence": LICENCE_NAMES[lic], "licenceUrl": LICENCES[lic][1], "source": a.get("page", ""),
                 "shareAlike": "-SA-" in lic}
        for p in a.get("used_by") or []:
            out.setdefault(p, []).append(entry)
    for p in out:
        out[p].sort(key=lambda e: (e["title"], e["source"]))
    return {"note": "Written by tools/cc0.py credits from assets/cc0/LOCK.json and the icon, sculpture and "
                    "people locks; do not edit by hand.",
            "periods": dict(sorted(out.items())), "works": works(lock, sculpture=sculpture)}


ICONS_LOCK = os.path.join(ROOT, "assets", "icons", "LOCK.json")
SCULPTURE_LOCK = os.path.join(ROOT, "assets", "sculpture", "LOCK.json")
PEOPLE_LOCK = os.path.join(ROOT, "assets", "people", "LOCK.json")


# the clerics' inputs by the names their makers use (the people lock is a build input of the clerics)
PEOPLE_TITLES = {"makehuman_system_assets": "MakeHuman system assets", "mpfb": "MPFB (MakeHuman for Blender)"}


def _licence_shown(lic):
    """(name shown, licence page or "") for a licence id, or the lock's own words for another licence."""
    if lic in LICENCE_NAMES:
        return LICENCE_NAMES[lic], LICENCES[lic][1]
    return lic or "", ""


def _slug_title(name):
    return " ".join(w if w.isdigit() else w.capitalize() for w in name.split("_"))


def _work(title, authors, lic, page, provider, date=""):
    shown, url = _licence_shown(lic)
    return {"title": title, "authors": list(authors or []), "date": date, "licence": shown,
            "licenceUrl": url, "source": page, "provider": provider}


def works(lock=None, icons=None, sculpture=None, people=None):
    """Every third-party work the game uses, whatever its licence, for the credits page (src/ui/credits.js):
    {artworks, sculpture, materials, people}, each a list of {title, authors, date, licence, licenceUrl,
    source, provider}. Artworks: flat images in this lock (`title`, the work's `date`) and the icons;
    sculpture: the scanned casts (`title`, else the museum's title); materials: the scans in this lock and
    the maps taken from Poly Haven models (`title`, else the Poly Haven name from the slug); people: the
    clerics' inputs."""
    lock = lock or load_lock()
    icons = icons if icons is not None else load_lock(ICONS_LOCK)
    sculpture = sculpture if sculpture is not None else load_lock(SCULPTURE_LOCK)
    if people is None:
        people = load_lock(PEOPLE_LOCK) if os.path.exists(PEOPLE_LOCK) else {}
    out = {"artworks": [], "sculpture": [], "materials": [], "people": []}
    for n, a in sorted(lock["assets"].items()):
        if a.get("kind") == "image" and not a.get("model_map"):
            out["artworks"].append(_work(a.get("title") or a.get("object") or _slug_title(n), a.get("authors"),
                                         a.get("licence"), a.get("page", ""), a.get("source", ""),
                                         a.get("work_date") or a.get("date", "")))
        else:
            out["materials"].append(_work(a.get("title") or _slug_title(n), a.get("authors"), a.get("licence"),
                                          a.get("page", ""), a.get("source", "")))
    for n, a in sorted(icons.get("assets", {}).items()):
        w = a.get("work", {})
        out["artworks"].append(_work(a.get("title") or w.get("subject") or _slug_title(n), a.get("authors"),
                                     a.get("licence"), a.get("page", ""), a.get("source", ""), w.get("date", "")))
    for n, a in sorted(sculpture.get("assets", {}).items()):
        w = a.get("work", {})
        out["sculpture"].append(_work(a.get("title") or w.get("title") or _slug_title(n), a.get("authors"),
                                      a.get("licence"), a.get("page", ""), a.get("source", ""),
                                      a.get("work_date", "")))
    for n, a in sorted(people.get("inputs", {}).items()):
        authors = a.get("authors")
        out["people"].append(_work(a.get("title") or PEOPLE_TITLES.get(n) or _slug_title(n),
                                   [authors] if isinstance(authors, str) else authors,
                                   a.get("licence"), a.get("page", ""), a.get("use", "")))
    for k in ("artworks", "sculpture", "materials"):
        out[k].sort(key=lambda e: (e["title"], e["source"]))
    return out


def load_credits(path=CREDITS):
    if not os.path.exists(path):
        return None
    with open(path) as fh:
        return json.load(fh)


def save_credits(lock=None, path=CREDITS):
    with open(path, "w") as fh:
        json.dump(credits(lock), fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def verify(lock=None, publish=False, shown=None, periods=None):
    """Errors (list of str) for derivatives that are missing or differ from the lock, and for licence
    records that break the rules; empty = OK. With publish, also for assets that need a credit in the
    game: an incomplete credit record, or credits that differ from the ones the game shows (shown: the
    content of src/world/credits.json, read from the file when None)."""
    lock = lock or load_lock()
    errs = []
    if publish:
        errs += credit_errors(lock, periods)
        if (load_credits() if shown is None else shown) != credits(lock):
            errs.append("src/world/credits.json differs from the lock: run `python3 -I tools/cc0.py credits`")
    for name, a in sorted(lock["assets"].items()):
        errs += licence_errors(name, a)
        for m, d in sorted(a["derivatives"].items()):
            p = os.path.join(ASSETS, name, d["file"])
            if not os.path.exists(p):
                errs.append(f"{name}/{d['file']}: missing")
            elif sha256_file(p) != d["sha256"]:
                errs.append(f"{name}/{d['file']}: sha256 differs from assets/cc0/LOCK.json")
    return errs


def image_sha(name, lock=None):
    """sha256 of an image asset's derivative (a church that uses it puts this in its manifest)."""
    lock = lock or load_lock()
    a = lock["assets"][name]
    if a.get("kind") != "image":
        raise KeyError(f"{name!r} is not an image asset")
    return a["derivatives"]["color"]["sha256"]


def lock_hash(lock=None):
    """sha256 over the material scans' derivative hashes (a build input of every church; images are
    left out, see the module docstring)."""
    lock = lock or load_lock()
    parts = []
    for name, a in sorted(lock["assets"].items()):
        if a.get("kind") == "image":
            continue
        for m, d in sorted(a["derivatives"].items()):
            parts.append(f"{name}/{m}:{d['sha256']}")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


# --- fetching (network) ---

def _get(url):
    # curl, not urllib: it uses the system's certificate store (python.org builds ship none)
    r = subprocess.run(["curl", "-sSfL", "--max-time", "300", "-A", USER_AGENT, url], capture_output=True)
    if r.returncode:
        raise SystemExit(f"{url}: curl failed: {r.stderr.decode().strip()}")
    return r.stdout


def _get_json(path):
    return json.loads(_get(API + path))


def fetch(name, lock):
    info = _get_json(f"/info/{name}")
    files = _get_json(f"/files/{name}")
    if info.get("type") == 2:
        return fetch_model_map(name, info, files, lock)
    if info.get("type") != 1:
        raise SystemExit(f"{name}: not a Poly Haven texture or model")
    previous = lock["assets"].get(name, {}).get("originals", {})
    originals = {}
    os.makedirs(os.path.join(CACHE, name), exist_ok=True)
    for m, (keys, fmt, _) in MAPS.items():
        entry = None
        for k in keys:
            res = files.get(k, {}).get(RES, {})
            entry = res.get(fmt) or res.get("png") or res.get("jpg")
            if entry:
                break
        if not entry:
            raise SystemExit(f"{name}: no {RES} {keys} map")
        url = entry["url"]
        dest = os.path.join(CACHE, name, os.path.basename(url))
        if not (os.path.exists(dest) and sha256_file(dest) == previous.get(m, {}).get("sha256")):
            data = _get(url)
            with open(dest, "wb") as fh:
                fh.write(data)
        originals[m] = {"url": url, "bytes": os.path.getsize(dest), "sha256": sha256_file(dest),
                        "file": os.path.basename(url)}
        if "md5" in entry:
            with open(dest, "rb") as fh:
                if hashlib.md5(fh.read()).hexdigest() != entry["md5"]:
                    raise SystemExit(f"{name}: {url} does not match the API's md5")
    w, h = info.get("dimensions", [0, 0])
    lock["assets"][name] = {
        "source": "Poly Haven",
        "page": f"https://polyhaven.com/a/{name}",
        "licence": "CC0-1.0",  # https://polyhaven.com/license: every asset on the site is CC0
        "authors": sorted(info.get("authors", {})),
        "downloaded": datetime.date.today().isoformat(),
        "sizeM": [round(w / 1000.0, 4), round(h / 1000.0, 4)],
        "originals": originals,
        "derivatives": lock["assets"].get(name, {}).get("derivatives", {}),
    }


def fetch_model_map(name, info, files, lock):
    """A Poly Haven model: only its MODEL_MAP colour map (e.g. island_tree_01's photographed leaves on
    black, which tools/blender/trees.py stretches onto its leaf shapes), kept as an image asset (one colour
    map, left out of lock_hash, so no church goes stale)."""
    entry = files.get(MODEL_MAP, {}).get(MODEL_RES, {}).get("png")
    if not entry:
        raise SystemExit(f"{name}: no {MODEL_RES} {MODEL_MAP} png")
    url = entry["url"]
    os.makedirs(os.path.join(CACHE, name), exist_ok=True)
    dest = os.path.join(CACHE, name, os.path.basename(url))
    if not os.path.exists(dest) or hashlib.md5(open(dest, "rb").read()).hexdigest() != entry.get("md5"):
        with open(dest, "wb") as fh:
            fh.write(_get(url))
    if "md5" in entry and hashlib.md5(open(dest, "rb").read()).hexdigest() != entry["md5"]:
        raise SystemExit(f"{name}: {url} does not match the API's md5")
    old = lock["assets"].get(name, {})
    lock["assets"][name] = {
        "kind": "image",
        "source": "Poly Haven",
        "page": f"https://polyhaven.com/a/{name}",
        "licence": "CC0-1.0",  # https://polyhaven.com/license: every asset on the site is CC0
        "authors": sorted(info.get("authors", {})),
        "object": f"{info.get('name', name)} (3D model): {MODEL_MAP} map",
        "model_map": MODEL_MAP,   # a texture, not an artwork: credited under materials
        "downloaded": datetime.date.today().isoformat(),
        "crop": [0.0, 0.0, 1.0, 1.0],
        "originals": {"color": {"url": url, "bytes": os.path.getsize(dest), "sha256": sha256_file(dest),
                                "file": os.path.basename(url)}},
        "derivatives": old.get("derivatives", {}),
    }
    for keep in ("title", "used_by"):
        if keep in old:
            lock["assets"][name][keep] = old[keep]


def _strip_html(v):
    import html
    import re
    return html.unescape(re.sub(r"<[^>]+>", "", v or "")).strip()


def fetch_commons(name, title, crop, pd_basis, lock):
    import urllib.parse
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": "2", "titles": title, "prop": "imageinfo",
        "iiprop": "url|size|sha1|extmetadata",
        "iiextmetadatafilter": "LicenseShortName|Artist|ObjectName|DateTimeOriginal|Credit"})
    pages = json.loads(_get(f"{COMMONS_API}?{q}"))["query"]["pages"]
    if not pages or "imageinfo" not in pages[0]:
        raise SystemExit(f"{title}: not found on Commons")
    ii = pages[0]["imageinfo"][0]
    ii["url"] = ii["url"].split("?")[0]  # Commons appends tracking parameters (utm_...) to the file's url
    meta = {k: _strip_html(v.get("value")) for k, v in ii.get("extmetadata", {}).items()}
    lic = COMMONS_LICENCES.get(meta.get("LicenseShortName"))
    if not lic:
        raise SystemExit(f"{title}: licence {meta.get('LicenseShortName')!r} is not allowed")
    os.makedirs(os.path.join(CACHE, name), exist_ok=True)
    fname = os.path.basename(urllib.parse.unquote(ii["url"]))
    dest = os.path.join(CACHE, name, fname)
    if not (os.path.exists(dest) and hashlib.sha1(open(dest, "rb").read()).hexdigest() == ii["sha1"]):
        with open(dest, "wb") as fh:
            fh.write(_get(ii["url"]))
    with open(dest, "rb") as fh:
        if hashlib.sha1(fh.read()).hexdigest() != ii["sha1"]:
            raise SystemExit(f"{title}: download does not match Commons' sha1")
    entry = {
        "kind": "image",
        "source": "Wikimedia Commons",
        "page": ii["descriptionurl"],
        "licence": lic,
        "authors": [meta["Artist"]] if meta.get("Artist") else [],
        "object": meta.get("ObjectName", ""),
        "date": meta.get("DateTimeOriginal", "").split("date QS")[0].strip(),
        "credit": meta.get("Credit", ""),
        "downloaded": datetime.date.today().isoformat(),
        "crop": list(crop),
        "originals": {"color": {"url": ii["url"], "bytes": os.path.getsize(dest), "sha256": sha256_file(dest),
                                "file": fname}},
        "derivatives": lock["assets"].get(name, {}).get("derivatives", {}),
    }
    if pd_basis:
        entry["pd_basis"] = pd_basis
    for keep in ("white_point", "exif_upright", "title", "used_by"):  # set by hand in the lock; a new fetch keeps them
        if keep in lock["assets"].get(name, {}):
            entry[keep] = lock["assets"][name][keep]
    lock["assets"][name] = entry


NASA_HOSTS = ("https://svs.gsfc.nasa.gov/", "https://images-assets.nasa.gov/", "https://www.nasa.gov/")
NASA_PD = ("NASA material is not protected by copyright in the United States (17 U.S.C. 105; NASA Media Usage "
           "Guidelines) and is released for any use; it shows no person and no NASA insignia")


def fetch_nasa(name, url, page, lock):
    """An image made by NASA (public domain), from one of NASA's own hosts."""
    if not url.startswith(NASA_HOSTS) or not page.startswith(NASA_HOSTS):
        raise SystemExit(f"{url}: not on a NASA host ({', '.join(NASA_HOSTS)})")
    os.makedirs(os.path.join(CACHE, name), exist_ok=True)
    fname = os.path.basename(url)
    dest = os.path.join(CACHE, name, fname)
    if not os.path.exists(dest):
        with open(dest, "wb") as fh:
            fh.write(_get(url))
    old = lock["assets"].get(name, {})
    entry = {
        "kind": "image",
        "source": "NASA",
        "page": page,
        "licence": "public-domain",
        "pd_basis": NASA_PD,
        "authors": ["NASA's Scientific Visualization Studio"] if "svs.gsfc.nasa.gov" in page else ["NASA"],
        "downloaded": datetime.date.today().isoformat(),
        "crop": [0.0, 0.0, 1.0, 1.0],
        "originals": {"color": {"url": url, "bytes": os.path.getsize(dest), "sha256": sha256_file(dest), "file": fname}},
        "derivatives": old.get("derivatives", {}),
    }
    for keep in ("title", "used_by", "max_px"):
        if keep in old:
            entry[keep] = old[keep]
    lock["assets"][name] = entry


def derive_image(name, lock):
    from PIL import Image, ImageOps  # tooling only

    a = lock["assets"][name]
    src = os.path.join(CACHE, name, a["originals"]["color"]["file"])
    if sha256_file(src) != a["originals"]["color"]["sha256"]:
        raise SystemExit(f"{name}: cached {src} differs from the lock; fetch it again")
    im = Image.open(src)
    if a.get("exif_upright"):  # a photo stored on its side, with the camera's turn in its EXIF tag
        im = ImageOps.exif_transpose(im)
    im = im.convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = a.get("crop", [0, 0, 1, 1])
    im = im.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    max_px = a.get("max_px", IMAGE_PX)
    s = min(1.0, max_px / max(im.size))
    im = im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), Image.LANCZOS)
    white = a.get("white_point")  # the sRGB of something white in the photograph (museum lamps are warm)
    if white:
        im = Image.merge("RGB", [band.point(lambda v, g=IMAGE_WHITE / ref: min(255, round(v * g)))
                                 for band, ref in zip(im.split(), white)])
    out_dir = os.path.join(ASSETS, name)
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "color.webp")
    quality = a.get("webp_quality")  # lossy: large paintings that only feed an atlas (the Baroque altarpieces)
    if quality:
        im.save(dst, format="WEBP", quality=quality, method=6)
    else:
        im.save(dst, format="WEBP", lossless=True, quality=100, method=6, exact=True)
    a["derivatives"] = {"color": {"file": "color.webp", "sha256": sha256_file(dst), "px": list(im.size)}}
    a["derive"] = (f"tools/cc0.py derive image v{IMAGE_DERIVE_VERSION}: crop {a.get('crop')}, Lanczos to at "
                   f"most {max_px} px, " + (f"RGB WebP quality {quality}" if quality else "lossless RGB WebP"))
    if white:
        a["derive"] += f", channels scaled so that sRGB {white} becomes {IMAGE_WHITE} grey"


# --- derivatives (Pillow) ---

def derive(name, lock):
    from PIL import Image  # tooling only

    a = lock["assets"][name]
    if a.get("kind") == "image":
        return derive_image(name, lock)
    out_dir = os.path.join(ASSETS, name)
    os.makedirs(out_dir, exist_ok=True)
    der = {}
    for m, (_, _, fname) in MAPS.items():
        src = os.path.join(CACHE, name, a["originals"][m]["file"])
        if sha256_file(src) != a["originals"][m]["sha256"]:
            raise SystemExit(f"{name}: cached {src} differs from the lock; fetch it again")
        im = Image.open(src)
        dst = os.path.join(out_dir, fname)
        if m == "height":
            import numpy as np  # tooling only
            src_arr = np.asarray(im, dtype=np.float64)
            if src_arr.ndim == 3:
                src_arr = src_arr[..., 0]
            scale = 1.0 if src_arr.max() > 255 else 257.0  # 8-bit originals to the 16-bit range
            f = Image.fromarray((src_arr * scale).astype(np.float32))
            f = f.resize((DERIVE_PX, DERIVE_PX), Image.LANCZOS)
            arr = np.clip(np.rint(np.asarray(f)), 0, 65535).astype(np.uint16)
            Image.fromarray(arr).save(dst, format="PNG", optimize=True)
        else:
            im = im.convert("RGB") if m in ("color", "normal") else im.convert("L")
            im = im.resize((DERIVE_PX, DERIVE_PX), Image.LANCZOS)
            im.save(dst, format="WEBP", lossless=True, quality=100, method=6, exact=True)
        der[m] = {"file": fname, "sha256": sha256_file(dst), "px": DERIVE_PX}
    a["derivatives"] = der
    a["derive"] = (f"tools/cc0.py derive v{DERIVE_VERSION}: Lanczos to {DERIVE_PX} px; colour, normal "
                   f"(OpenGL), roughness, AO lossless WebP; height 16-bit PNG")


def main(argv):
    if not argv or argv[0] not in ("fetch", "fetch-commons", "fetch-nasa", "derive", "verify", "credits"):
        print(__doc__)
        return 2
    cmd, names = argv[0], argv[1:]
    lock = load_lock()
    if cmd == "verify":
        errs = verify(lock, publish="--publish" in names)
        print("\n".join(errs) if errs else "OK")
        return 1 if errs else 0
    if cmd == "credits":
        errs = credit_errors(lock)
        if not errs:
            save_credits(lock)
        print("\n".join(errs) if errs else "OK")
        return 1 if errs else 0
    if cmd == "fetch-commons":
        if len(names) < 2:
            print(__doc__)
            return 2
        crop = [float(v) for v in names[2].split(",")] if len(names) > 2 else [0.0, 0.0, 1.0, 1.0]
        print(f"fetch-commons {names[0]}")
        fetch_commons(names[0], names[1], crop, names[3] if len(names) > 3 else "", lock)
        derive(names[0], lock)
        save_lock(lock)
    elif cmd == "fetch-nasa":
        if len(names) != 3:
            print(__doc__)
            return 2
        print(f"fetch-nasa {names[0]}")
        fetch_nasa(names[0], names[1], names[2], lock)
        derive(names[0], lock)
        save_lock(lock)
    elif cmd == "fetch":
        for n in names:
            print(f"fetch {n}")
            fetch(n, lock)
            derive(n, lock)
            save_lock(lock)
    else:
        for n in names or sorted(lock["assets"]):
            print(f"derive {n}")
            derive(n, lock)
        save_lock(lock)
    errs = verify(lock)
    print("\n".join(errs) if errs else "OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
