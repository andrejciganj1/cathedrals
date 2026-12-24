"""Compare two full-light builds' lightmaps texel by texel in decoded irradiance.

usage: python3 -I tools/blender/compare_lightmaps.py <ref_dir> <test_dir>  (two build output dirs with manifest.json)
Decodes E = intensity * 2^((byte/255 - 1) * stops) per channel (manifest lightmapEncoding), on texels
covered in both maps (alpha > 0 when present, else E > floor in either). Reports, per map and overall
(texel-weighted): bias (mean log2 ratio), median and 99th-percentile |log2 ratio|, and the share of
texels whose difference exceeds one 8-bit code step of the reference map (stops / 255 in log2).
"""
import json
import os
import sys

import numpy as np
from PIL import Image


def load(d):
    m = json.load(open(os.path.join(d, "manifest.json")))
    return m["lightmaps"]


def decode(d, e):
    im = Image.open(os.path.join(d, e["file"]))
    a = np.asarray(im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB"), np.float32) / 255.0
    rgb = a[..., :3]
    alpha = a[..., 3] if a.shape[-1] == 4 else None
    E = e["intensity"] * np.exp2((rgb - 1.0) * e["stops"])
    lum = E @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return lum, alpha, e["stops"]


def main(ref_dir, test_dir):
    ref, test = load(ref_dir), load(test_dir)
    tot_n, all_d, over = 0, [], 0
    print(f"{'map':40s} {'texels':>9s} {'bias%':>7s} {'med%':>6s} {'p99%':>6s} {'>1code':>7s}")
    for name in sorted(ref):
        if name not in test:
            print(f"{name}: missing in test")
            continue
        lr, ar, stops = decode(ref_dir, ref[name])
        lt, at, _ = decode(test_dir, test[name])
        if lr.shape != lt.shape:
            print(f"{name}: size differs {lr.shape} vs {lt.shape}")
            continue
        floor_r = ref[name]["intensity"] * 2.0 ** -stops
        cov = (ar > 0) & (at > 0) if ar is not None and at is not None else (lr > floor_r * 1.01) | (lt > floor_r * 1.01)
        d = np.log2(np.maximum(lt[cov], 1e-12) / np.maximum(lr[cov], 1e-12))
        step = stops / 255.0
        n = d.size
        if n == 0:
            continue
        o = int((np.abs(d) > step).sum())
        tot_n += n
        over += o
        all_d.append(d)
        print(f"{name:40s} {n:9d} {100 * (2 ** d.mean() - 1):7.2f} {100 * (2 ** np.median(np.abs(d)) - 1):6.2f} "
              f"{100 * (2 ** np.percentile(np.abs(d), 99) - 1):6.2f} {100 * o / n:6.1f}%")
    d = np.concatenate(all_d)
    print(f"{'ALL':40s} {tot_n:9d} {100 * (2 ** d.mean() - 1):7.2f} {100 * (2 ** np.median(np.abs(d)) - 1):6.2f} "
          f"{100 * (2 ** np.percentile(np.abs(d), 99) - 1):6.2f} {100 * over / tot_n:6.1f}%")
    print("columns: bias = mean ratio test/ref; med, p99 = |ratio| percentiles; >1code = texels off by more "
          "than one 8-bit code of the reference map")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
