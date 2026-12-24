# python3 -I to_astc.py <lightmaps dir> <out dir> [--flip]: each WebP -> KTX1 (ASTC 4x4, full mip chain), encoded by sips
import sys, os, glob, struct, subprocess, tempfile
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
flip = "--flip" in sys.argv
os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp(dir=os.environ.get("SCRATCH"))
total = 0
for f in sorted(glob.glob(os.path.join(src, "*.webp"))):
    im = Image.open(f).convert("RGB")
    if flip: im = im.transpose(Image.FLIP_TOP_BOTTOM)
    w, h = im.size
    levels = []
    lw, lh, cur = w, h, im
    while True:
        p = os.path.join(tmp, "l.png"); a = os.path.join(tmp, "l.astc")
        cur.save(p)
        subprocess.run(["sips", "-s", "format", "astc", p, "--out", a], check=True, capture_output=True)
        d = open(a, "rb").read()
        assert d[:4] == bytes.fromhex("13aba15c") and d[4] == 4 and d[5] == 4, d[:16].hex()
        body = d[16:]
        assert len(body) == -(-lw // 4) * -(-lh // 4) * 16, (lw, lh, len(body))
        levels.append(body)
        if lw == 1 and lh == 1: break
        lw, lh = max(1, lw // 2), max(1, lh // 2)
        cur = im.resize((lw, lh), Image.BOX)
    hdr = b"\xabKTX 11\xbb\r\n\x1a\n" + struct.pack("<13I", 0x04030201, 0, 1, 0, 0x93B0, 0x1908, w, h, 0, 0, 1, len(levels), 0)
    name = os.path.join(out, os.path.basename(f)[:-5] + ".ktx")
    with open(name, "wb") as o:
        o.write(hdr)
        for b in levels:
            o.write(struct.pack("<I", len(b))); o.write(b)
    total += os.path.getsize(name)
    print(os.path.basename(name), w, h, len(levels), os.path.getsize(name))
print("total MB", total / 1048576)
