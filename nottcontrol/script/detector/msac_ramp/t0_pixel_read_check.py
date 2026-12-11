#!/usr/bin/env python3
"""Pixel-read vs photodiode check on existing NOTT H2RG UTR frames.

Does **not** apply HxRG channel-reference correction. Physical ADU after
BZERO only. Cache loaded frames as ``.npz``.

CLI::

    python t0_pixel_read_check.py \\
        --data-root /path/UpTheRamp --data-root /other/UpTheRamp \\
        --session 20261207134040 --session 20261207135938 \\
        --output-dir reports/media/h2rg-t0-pixel-read-check-20261210 \\
        --cache-dir /tmp/h2rg_t0_npz
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
from scipy import stats
from scipy.ndimage import median_filter

SCI_RE = re.compile(r"Frame_R(\d+)_M(\d+)_N(\d+)\.fits$", re.I)
RST_RE = re.compile(r"Frame_R(\d+)_R(\d+)\.fits$", re.I)

REF_W = 4
CHAN_W = 64
FULL = 2048
BEAM_XY = (1004, 948)  # detector X, Y
CLIP_FRAC = 0.01
HOT_FRAC = 0.001
HP_K = 7
SHIFT_PX = 50
MAD_K = 1.4826

DEFAULT_SESSIONS = [
    # 7 Dec full-frame bias sweep
    "20261207134040",
    "20261207135938",
    "20261207140553",
    "20261207140845",
    "20261207141220",
    "20261207141521",
    "20261207141928",
    "20261207142403",
    "20261207142755",
    "20261207143049",
    # 8 Dec Idle=Do nothing
    "20261208143202",
    "20261208143458",
    "20261208143746",
    "20261208144035",
    "20261208144420",
    "20261208144754",
    "20261208145033",
    "20261208145316",
    "20261208165743",
    "20261208165953",
    # 9 Dec WinMode
    "20261209091512",
    "20261209091848",
    "20261209092052",
    "20261209092740",
    "20261209093035",
    "20261209093356",
    "20261209093536",
    "20261209093922",
    "20261209094119",
    "20261209094445",
    "20261209100413",
    "20261209102501",
    "20261209102642",
    "20261209102727",
    "20261209103844",
    "20261209104200",
    "20261209105515",
    "20261209105912",
    "20261209111933",
    "20261209112240",
    # Nov
    "20261123093201",
    "20261124141701",
]

# Bias for 7 Dec transfer (hex 10-bit, 1.953 mV/LSB as given).
BIAS = {
    "20261207134040": dict(dsub=0.500, vreset=0.250, beam="ON"),
    "20261207135938": dict(dsub=0.500, vreset=0.250, beam="OFF"),
    "20261207140553": dict(dsub=0.594, vreset=0.250, beam="ON"),
    "20261207140845": dict(dsub=0.594, vreset=0.250, beam="OFF"),
    "20261207141220": dict(dsub=0.688, vreset=0.250, beam="ON"),
    "20261207141521": dict(dsub=0.688, vreset=0.250, beam="OFF"),
    "20261207141928": dict(dsub=0.500, vreset=0.1875, beam="ON"),
    "20261207142403": dict(dsub=0.500, vreset=0.1875, beam="OFF"),
    "20261207142755": dict(dsub=0.500, vreset=0.125, beam="ON"),
    "20261207143049": dict(dsub=0.500, vreset=0.125, beam="OFF"),
}

PAIRS = [
    ("20261207134040", "20261207135938"),
    ("20261207140553", "20261207140845"),
    ("20261207141220", "20261207141521"),
    ("20261207141928", "20261207142403"),
    ("20261207142755", "20261207143049"),
    ("20261208143202", "20261208143458"),
    ("20261208143746", "20261208144035"),
    ("20261208144420", "20261208144754"),
    ("20261208145033", "20261208145316"),
    ("20261208165743", "20261208165953"),
    ("20261209091512", "20261209091848"),
    ("20261209094119", "20261209094445"),
    ("20261209102501", "20261209102642"),
    ("20261209103844", "20261209104200"),
    ("20261209105515", "20261209105912"),
]

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "figure.dpi": 130,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    }
)


def find_session(roots: list[Path], sid: str) -> Path | None:
    for root in roots:
        p = root / sid
        if p.is_dir():
            return p
    return None


def list_sci_rst(session: Path):
    sci, rst = [], []
    for p in session.iterdir():
        m = SCI_RE.match(p.name)
        if m:
            sci.append((int(m.group(1)), int(m.group(3)), p))
            continue
        m = RST_RE.match(p.name)
        if m:
            rst.append((int(m.group(1)), int(m.group(2)), p))
    sci.sort()
    rst.sort()
    return sci, rst


def load_fits(path: Path) -> np.ndarray:
    with fits.open(path, memmap=False) as hdul:
        return np.asarray(hdul[0].data, dtype=np.float32)


def cache_path(cache_dir: Path, sid: str, name: str) -> Path:
    return cache_dir / sid / (name.replace(".fits", "") + ".npz")


def load_cached(path: Path, cache_dir: Path | None) -> np.ndarray:
    if cache_dir is None:
        return load_fits(path)
    dest = cache_path(cache_dir, path.parent.name, path.name)
    if dest.exists():
        return np.load(dest)["arr"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    arr = load_fits(path)
    np.savez_compressed(dest, arr=arr)
    return arr


def is_full(img: np.ndarray) -> bool:
    return img.shape[0] >= FULL and img.shape[1] >= FULL


def ref_mask(shape) -> np.ndarray:
    h, w = shape
    m = np.zeros(shape, dtype=bool)
    if h < 2 * REF_W or w < 2 * REF_W:
        return m
    m[:REF_W, :] = True
    m[-REF_W:, :] = True
    m[:, :REF_W] = True
    m[:, -REF_W:] = True
    return m


def active_slice(shape):
    h, w = shape
    if h < 2 * REF_W or w < 2 * REF_W:
        return slice(0, h), slice(0, w)
    return slice(REF_W, h - REF_W), slice(REF_W, w - REF_W)


def beam_box(shape, half=10):
    h, w = shape
    x, y = BEAM_XY
    if h < FULL or w < FULL:
        # 9 Dec window 960–1087 × 900–1027
        x = x - 960
        y = y - 900
    r0, r1 = max(0, y - half), min(h, y + half + 1)
    c0, c1 = max(0, x - half), min(w, x + half + 1)
    return r0, r1, c0, c1


def clip_flags(img: np.ndarray) -> dict:
    n = img.size
    f0 = float(np.mean(img == 0.0))
    fsat = float(np.mean(img == 65535.0))
    fnz = float(np.mean(img != 0.0))
    p01, p50, p99 = np.percentile(img, [1, 50, 99])
    clipped = (f0 > CLIP_FRAC) or (fsat > CLIP_FRAC)
    out = dict(
        n=int(n),
        med=float(p50),
        p01=float(p01),
        p99=float(p99),
        frac0=f0,
        frac65535=fsat,
        frac_nz=fnz,
        clipped=bool(clipped),
        flag="CLIPPED" if clipped else "ok",
    )
    if is_full(img):
        r0, r1, c0, c1 = beam_box(img.shape)
        patch = img[r0:r1, c0:c1]
        out["beam21_frac0"] = float(np.mean(patch == 0.0))
        out["beam21_med"] = float(np.median(patch))
    else:
        out["beam21_frac0"] = None
        out["beam21_med"] = None
    return out


def robust_std(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=np.float64).ravel()
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan")
    med = np.median(x)
    return float(MAD_K * np.median(np.abs(x - med)))


def highpass(img: np.ndarray) -> np.ndarray:
    hp = img.astype(np.float32, copy=True)
    hp -= median_filter(hp, size=HP_K, mode="nearest")
    h, w = hp.shape
    for c0 in range(0, w, CHAN_W):
        c1 = min(w, c0 + CHAN_W)
        stripe = hp[:, c0:c1]
        row_med = np.median(stripe, axis=1, keepdims=True)
        hp[:, c0:c1] = stripe - row_med
    return hp


def corr_pair(a: np.ndarray, b: np.ndarray, extra_mask: np.ndarray | None = None) -> dict:
    mask = (a == 0) | (a == 65535) | (b == 0) | (b == 65535)
    if is_full(a):
        mask |= ref_mask(a.shape)
    if extra_mask is not None:
        mask |= extra_mask
    ha, hb = highpass(a), highpass(b)
    good = ~mask & np.isfinite(ha) & np.isfinite(hb)
    xa, xb = ha[good].astype(np.float64), hb[good].astype(np.float64)
    n = int(xa.size)
    if n < 50:
        return dict(n=n, pearson=float("nan"), spearman=float("nan"),
                    jaccard=float("nan"), jaccard_chance=float("nan"),
                    n_hot=0, n_overlap=0)
    pr, _ = stats.pearsonr(xa, xb)
    sr, _ = stats.spearmanr(xa, xb)
    k = max(1, int(round(HOT_FRAC * n)))
    ia = np.argpartition(xa, -k)[-k:]
    ib = np.argpartition(xb, -k)[-k:]
    # map back to linear indices of the *good* vector
    sa, sb = set(ia.tolist()), set(ib.tolist())
    overlap = len(sa & sb)
    jacc = overlap / float(len(sa | sb)) if (sa | sb) else float("nan")
    exp_inter = (k * k) / float(n)
    exp_jacc = exp_inter / (2 * k - exp_inter) if (2 * k - exp_inter) else float("nan")
    return dict(
        n=n,
        pearson=float(pr),
        spearman=float(sr),
        jaccard=float(jacc),
        jaccard_chance=float(exp_jacc),
        n_hot=k,
        n_overlap=int(overlap),
        hp_a=ha,
        hp_b=hb,
        mask=mask,
    )


def strips(img: np.ndarray) -> dict:
    h, w = img.shape
    top = img[:REF_W, :]
    bot = img[-REF_W:, :]
    left = img[REF_W : h - REF_W, :REF_W]
    right = img[REF_W : h - REF_W, -REF_W:]
    ys, xs = active_slice(img.shape)
    act = img[ys, xs]
    def pack(x, name):
        return dict(name=name, med=float(np.median(x)), rstd=robust_std(x), n=int(x.size))
    chans = []
    for ch in range(w // CHAN_W):
        c0, c1 = ch * CHAN_W, (ch + 1) * CHAN_W
        cref = np.concatenate([img[:REF_W, c0:c1].ravel(), img[-REF_W:, c0:c1].ravel()])
        cact = img[REF_W : h - REF_W, c0:c1]
        if ch == 0:
            cact = img[REF_W : h - REF_W, REF_W:c1]
        if ch == (w // CHAN_W) - 1:
            cact = img[REF_W : h - REF_W, c0 : w - REF_W]
        chans.append(dict(ch=ch, ref_med=float(np.median(cref)), act_med=float(np.median(cact)),
                          ref_rstd=robust_std(cref), act_rstd=robust_std(cact)))
    return dict(
        top=pack(top, "top"),
        bottom=pack(bot, "bottom"),
        left=pack(left, "left"),
        right=pack(right, "right"),
        active=pack(act, "active"),
        channels=chans,
    )


def imshow(ax, img, title, cmap="gray", vmin=None, vmax=None, origin="lower"):
    if vmin is None or vmax is None:
        lo, hi = np.nanpercentile(img, [2, 98])
        vmin = lo if vmin is None else vmin
        vmax = hi if vmax is None else vmax
        if not np.isfinite(vmin) or not np.isfinite(vmax) or vmax <= vmin:
            vmin, vmax = -1.0, 1.0
    im = ax.imshow(img, origin=origin, cmap=cmap, vmin=vmin, vmax=vmax)
    ax.set_title(title, fontsize=8.5, pad=2)
    ax.tick_params(labelsize=6)
    cb = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.ax.tick_params(labelsize=6)
    return im


def crop64(img, cx, cy):
    h, w = img.shape
    r0, r1 = max(0, cy - 32), min(h, cy + 32)
    c0, c1 = max(0, cx - 32), min(w, cx + 32)
    return img[r0:r1, c0:c1]


def crop32_corners(img):
    h, w = img.shape
    return {
        "tl": img[:32, :32],
        "tr": img[:32, w - 32 :],
        "bl": img[h - 32 :, :32],
        "br": img[h - 32 :, w - 32 :],
    }


def lin_slope(x, y):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if x.size < 2:
        return dict(slope=float("nan"), intercept=float("nan"), stderr=float("nan"), r=float("nan"))
    sl, inter, r, _, se = stats.linregress(x, y)
    return dict(slope=float(sl), intercept=float(inter), stderr=float(se), r=float(r))


def jsonable(obj):
    if isinstance(obj, dict):
        return {k: jsonable(v) for k, v in obj.items() if k not in ("hp_a", "hp_b", "mask")}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        return v if np.isfinite(v) else None
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if obj is None:
        return None
    return obj


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-root", action="append", required=True,
                   help="UpTheRamp parent directory. Repeatable.")
    p.add_argument("--session", action="append", default=None,
                   help="Session folder YYYYMMDDHHMMSS. Repeatable. Default: 7–9 Dec + two Nov.")
    p.add_argument("--output-dir", required=True)
    p.add_argument("--cache-dir", default=None, help="npz cache (default: output-dir/cache)")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    roots = [Path(r) for r in args.data_root]
    sessions = args.session or list(DEFAULT_SESSIONS)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    cache_dir = Path(args.cache_dir) if args.cache_dir else out / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    census_rows = []
    loaded = {}  # sid -> dict of ramp-1 frames

    for sid in sessions:
        folder = find_session(roots, sid)
        if folder is None:
            print(f"SKIP missing {sid}", flush=True)
            continue
        sci, rst = list_sci_rst(folder)
        if not sci:
            print(f"SKIP no science {sid}", flush=True)
            continue
        ramps = sorted({r for r, _, _ in sci})
        sci_by = {}
        for ramp, n, p in sci:
            sci_by.setdefault(ramp, []).append((n, p))
        rst_by = {}
        for ramp, n, p in rst:
            rst_by.setdefault(ramp, []).append((n, p))
        print(f"{sid} ramps={ramps} n_sci={len(sci)} n_rst={len(rst)}", flush=True)
        for ramp in ramps:
            items = sorted(sci_by[ramp])
            n1_p = items[0][1]
            nlast_p = items[-1][1]
            n1 = load_cached(n1_p, cache_dir)
            nlast = load_cached(nlast_p, cache_dir)
            rstats_n1 = clip_flags(n1)
            rstats_last = clip_flags(nlast)
            census_rows.append(dict(session=sid, ramp=ramp, plane="NDR1", file=n1_p.name, **rstats_n1))
            census_rows.append(dict(session=sid, ramp=ramp, plane="NDR_last", file=nlast_p.name, **rstats_last))
            rst_list = sorted(rst_by.get(ramp, []))
            rst_imgs = []
            for rn, rp in rst_list:
                img = load_cached(rp, cache_dir)
                rst_imgs.append((rn, img, rp))
                rs = clip_flags(img)
                census_rows.append(dict(session=sid, ramp=ramp, plane=f"_R{rn:04d}", file=rp.name, **rs))
            if ramp == ramps[0]:
                n2 = load_cached(items[1][1], cache_dir) if len(items) > 1 else None
                rst_use = rst_imgs[-1][1] if rst_imgs else None
                loaded[sid] = dict(
                    folder=str(folder),
                    shape=list(n1.shape),
                    full=bool(is_full(n1)),
                    n1=n1,
                    n2=n2,
                    nlast=nlast,
                    rst=rst_use,
                    n_rst=len(rst_imgs),
                    header_shape=n1.shape,
                )

    # write census CSV
    csv_path = out / "census.csv"
    if census_rows:
        keys = list(census_rows[0].keys())
        with csv_path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for row in census_rows:
                w.writerow(row)

    # (a) correlations on unclipped _R, ramp 1
    corr = {}
    for sid, rec in loaded.items():
        if rec["rst"] is None:
            continue
        rst_flag = clip_flags(rec["rst"])
        # Empty planes (median ~0, mostly zeros) are not a detector image.
        # Low-pedestal valid _R can still exceed 1% at ADC 0 (FLOOR_CLIP).
        empty = (rst_flag["med"] < 10.0) or (rst_flag["frac0"] > 0.5)
        rst_flag["empty"] = bool(empty)
        rst_flag["floor_clip"] = bool(rst_flag["clipped"] and not empty)
        if empty:
            corr[sid] = dict(skipped="EMPTY_R", **{k: rst_flag[k] for k in ("med", "frac0", "flag", "empty", "floor_clip")})
            continue
        print(f"  corr {sid}", flush=True)
        c_nr = corr_pair(rec["n1"], rec["rst"])
        c_n12 = corr_pair(rec["n1"], rec["n2"]) if rec["n2"] is not None else None
        shifted = np.roll(rec["rst"], SHIFT_PX, axis=1)
        c_shift = corr_pair(rec["n1"], shifted)
        rec["hp_n1"] = c_nr.get("hp_a")
        rec["hp_rst"] = c_nr.get("hp_b")
        corr[sid] = dict(
            n1_vs_R=jsonable(c_nr),
            n1_vs_n2=jsonable(c_n12) if c_n12 else None,
            n1_vs_R_shift50=jsonable(c_shift),
            rst_med=rst_flag["med"],
        )

    for a, b in PAIRS:
        if a in corr and b in corr and "n1_vs_R" in corr[a] and "n1_vs_R" in corr[b]:
            print(f"  pair {a} vs {b}", flush=True)
            c_n1 = corr_pair(loaded[a]["n1"], loaded[b]["n1"])
            c_r = corr_pair(loaded[a]["rst"], loaded[b]["rst"])
            corr[a]["n1_A_vs_B"] = jsonable(c_n1)
            corr[a]["R_A_vs_B"] = jsonable(c_r)
            corr[b]["n1_A_vs_B"] = jsonable(c_n1)
            corr[b]["R_A_vs_B"] = jsonable(c_r)

    # (b) ref vs active
    refact = {}
    for sid, rec in loaded.items():
        if not rec["full"]:
            continue
        print(f"  ref/active {sid}", flush=True)
        s1 = strips(rec["n1"])
        sl = strips(rec["nlast"])
        sr = strips(rec["rst"]) if rec["rst"] is not None else None
        cds = rec["nlast"] - rec["n1"]
        sc = strips(cds)
        refact[sid] = dict(
            NDR1=jsonable(s1),
            NDR_last=jsonable(sl),
            R=jsonable(sr) if sr else None,
            CDS=jsonable(sc),
            cds_ref_med=float(np.median(np.concatenate([
                cds[:REF_W, :].ravel(), cds[-REF_W:, :].ravel(),
                cds[REF_W:-REF_W, :REF_W].ravel(), cds[REF_W:-REF_W, -REF_W:].ravel(),
            ]))),
            cds_act_med=float(np.median(cds[REF_W:-REF_W, REF_W:-REF_W])),
        )

    # (d) bias transfer
    def collect_bias(beam: str, vary: str):
        rows = []
        for sid, meta in BIAS.items():
            if meta["beam"] != beam or sid not in loaded:
                continue
            rec = loaded[sid]
            if not rec["full"]:
                continue
            s1 = strips(rec["n1"])
            rst_clip = clip_flags(rec["rst"]) if rec["rst"] is not None else dict(clipped=True, med=0.0, frac0=1.0)
            empty = bool(rst_clip.get("med", 0) < 10.0 or rst_clip.get("frac0", 1) > 0.5)
            row = dict(
                session=sid,
                dsub=meta["dsub"],
                vreset=meta["vreset"],
                n1_ref=float(np.mean([s1["top"]["med"], s1["bottom"]["med"], s1["left"]["med"], s1["right"]["med"]])),
                n1_act=s1["active"]["med"],
                r_clipped=bool(rst_clip["clipped"]),
                r_empty=empty,
            )
            if rec["rst"] is not None and not empty:
                sr = strips(rec["rst"])
                row["r_ref"] = float(np.mean([sr["top"]["med"], sr["bottom"]["med"], sr["left"]["med"], sr["right"]["med"]]))
                row["r_act"] = sr["active"]["med"]
            else:
                row["r_ref"] = None
                row["r_act"] = None
            rows.append(row)
        return rows

    bias = {}
    for beam in ("ON", "OFF"):
        vr = [r for r in collect_bias(beam, "vreset") if abs(r["dsub"] - 0.500) < 1e-6]
        ds = [r for r in collect_bias(beam, "dsub") if abs(r["vreset"] - 0.250) < 1e-6]
        vr.sort(key=lambda r: r["vreset"])
        ds.sort(key=lambda r: r["dsub"])
        def slopes(rows, xkey, ykey):
            pts = [(r[xkey], r[ykey]) for r in rows if r.get(ykey) is not None]
            if len(pts) < 2:
                return None
            x, y = zip(*pts)
            return lin_slope(x, y)
        bias[beam] = dict(
            vs_vreset=vr,
            vs_dsub=ds,
            slope_vreset_n1_ref=slopes(vr, "vreset", "n1_ref"),
            slope_vreset_n1_act=slopes(vr, "vreset", "n1_act"),
            slope_vreset_r_ref=slopes(vr, "vreset", "r_ref"),
            slope_vreset_r_act=slopes(vr, "vreset", "r_act"),
            slope_dsub_n1_ref=slopes(ds, "dsub", "n1_ref"),
            slope_dsub_n1_act=slopes(ds, "dsub", "n1_act"),
            slope_dsub_r_ref=slopes(ds, "dsub", "r_ref"),
            slope_dsub_r_act=slopes(ds, "dsub", "r_act"),
            dropped_R=[r["session"] for r in vr + ds if r.get("r_empty")],
        )

    metrics = dict(
        census=jsonable(census_rows),
        corr=jsonable(corr),
        refact=jsonable(refact),
        bias=jsonable(bias),
        n_sessions=len(loaded),
    )
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))

    # ---------- figures ----------
    valid_corr = [s for s, c in corr.items() if "n1_vs_R" in c]
    # fig01: Pearson bar
    if valid_corr:
        fig, ax = plt.subplots(figsize=(11.0, 4.8))
        xs = np.arange(len(valid_corr))
        pr = [corr[s]["n1_vs_R"]["pearson"] for s in valid_corr]
        pr12 = [corr[s]["n1_vs_n2"]["pearson"] if corr[s].get("n1_vs_n2") else np.nan for s in valid_corr]
        prs = [corr[s]["n1_vs_R_shift50"]["pearson"] for s in valid_corr]
        ax.bar(xs - 0.25, pr, 0.25, label="HP(NDR1) vs HP(_R)", color="#1f4e79")
        ax.bar(xs, pr12, 0.25, label="HP(NDR1) vs HP(NDR2)", color="#117a65")
        ax.bar(xs + 0.25, prs, 0.25, label="HP(NDR1) vs HP(_R) shift 50 px", color="#bdc3c7")
        ax.axhline(0, color="#999", lw=0.6)
        ax.set_xticks(xs)
        ax.set_xticklabels([s[-6:] for s in valid_corr], rotation=75, ha="right", fontsize=7)
        ax.set_ylabel("Pearson r")
        ax.set_title("Pixel-scale high-pass correlation  ·  unclipped _R only")
        ax.legend(fontsize=8)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(out / "fig01_pearson.png")
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(11.0, 4.2))
        jac = [corr[s]["n1_vs_R"]["jaccard"] for s in valid_corr]
        ch = [corr[s]["n1_vs_R"]["jaccard_chance"] for s in valid_corr]
        ax.bar(xs - 0.15, jac, 0.3, label="hot-pixel Jaccard (top 0.1%)", color="#c0392b")
        ax.bar(xs + 0.15, ch, 0.3, label="chance", color="#f5b7b1")
        ax.set_xticks(xs)
        ax.set_xticklabels([s[-6:] for s in valid_corr], rotation=75, ha="right", fontsize=7)
        ax.set_ylabel("Jaccard")
        ax.set_title("Hot-pixel overlap HP(NDR1) ∩ HP(_R)")
        ax.legend(fontsize=8)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(out / "fig02_jaccard.png")
        plt.close(fig)

    def crop_panel(sid, fname, cx_cy_list, titles):
        rec = loaded.get(sid)
        if rec is None or rec.get("hp_n1") is None:
            return
        fig, axes = plt.subplots(len(cx_cy_list), 2, figsize=(8.4, 3.6 * len(cx_cy_list)))
        if len(cx_cy_list) == 1:
            axes = np.array([axes])
        for i, ((cx, cy), ttl) in enumerate(zip(cx_cy_list, titles)):
            a = crop64(rec["hp_n1"], cx, cy)
            b = crop64(rec["hp_rst"], cx, cy)
            lim = float(np.nanpercentile(np.abs(np.concatenate([a.ravel(), b.ravel()])), 98)) or 1.0
            imshow(axes[i, 0], a, f"{sid[-6:]} HP(NDR1)  {ttl}", cmap="coolwarm", vmin=-lim, vmax=lim)
            imshow(axes[i, 1], b, f"{sid[-6:]} HP(_R)  {ttl}", cmap="coolwarm", vmin=-lim, vmax=lim)
        fig.suptitle("64×64 high-pass crops  ·  same stretch", fontsize=11, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out / fname)
        plt.close(fig)

    crop_panel("20261207134040", "fig03_crop_134040.png",
               [(1024, 1024), BEAM_XY], ["array centre", "beam (1004,948)"])
    crop_panel("20261208143746", "fig04_crop_143746.png",
               [(1024, 1024), BEAM_XY], ["array centre", "beam (1004,948)"])
    if "20261209102501" in loaded and loaded["20261209102501"].get("hp_n1") is not None:
        rec = loaded["20261209102501"]
        h, w = rec["n1"].shape
        crop_panel("20261209102501", "fig05_crop_102501.png",
                   [(w // 2, h // 2), (1004 - 960, 948 - 900)],
                   ["window centre", "beam in window"])
    crop_panel("20261123093201", "fig06_crop_nov23.png",
               [(1024, 1024), BEAM_XY], ["array centre", "beam (1004,948)"])
    crop_panel("20261124141701", "fig07_crop_nov24.png",
               [(1024, 1024), BEAM_XY], ["array centre", "beam (1004,948)"])

    # corner 32×32
    def corner_fig(sids, fname):
        labels = ["tl", "tr", "bl", "br"]
        fig, axes = plt.subplots(len(sids) * 2, 4, figsize=(11.2, 2.6 * len(sids) * 2))
        row = 0
        for sid in sids:
            rec = loaded.get(sid)
            if rec is None:
                continue
            for plane, img in (("NDR1", rec["n1"]), ("_R", rec["rst"])):
                cr = crop32_corners(img)
                for j, lab in enumerate(labels):
                    imshow(axes[row, j], cr[lab], f"{sid[-6:]} {plane} {lab}")
                row += 1
        fig.suptitle("Full-res 32×32 corners  ·  NDR1 and _R", fontsize=11, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out / fname)
        plt.close(fig)

    corner_fig(["20261207134040", "20261208143746"], "fig08_corners.png")

    # ref vs active medians
    full_sids = [s for s in loaded if loaded[s]["full"] and s in refact]
    if full_sids:
        fig, ax = plt.subplots(figsize=(11.0, 4.6))
        xs = np.arange(len(full_sids))
        n1r = [np.mean([refact[s]["NDR1"][k]["med"] for k in ("top", "bottom", "left", "right")]) for s in full_sids]
        n1a = [refact[s]["NDR1"]["active"]["med"] for s in full_sids]
        rr = []
        ra = []
        for s in full_sids:
            rf = clip_flags(loaded[s]["rst"]) if loaded[s]["rst"] is not None else dict(med=0, frac0=1)
            if refact[s]["R"] is None or rf["med"] < 10 or rf["frac0"] > 0.5:
                rr.append(np.nan)
                ra.append(np.nan)
            else:
                rr.append(np.mean([refact[s]["R"][k]["med"] for k in ("top", "bottom", "left", "right")]))
                ra.append(refact[s]["R"]["active"]["med"])
        ax.plot(xs, n1r, "o-", color="#1f4e79", label="NDR1 ref (mean of 4 strips)")
        ax.plot(xs, n1a, "s-", color="#5dade2", label="NDR1 active")
        ax.plot(xs, rr, "o--", color="#922b21", label="_R ref")
        ax.plot(xs, ra, "s--", color="#e74c3c", label="_R active")
        ax.set_xticks(xs)
        ax.set_xticklabels([s[-6:] for s in full_sids], rotation=75, ha="right", fontsize=7)
        ax.set_ylabel("median [ADU]")
        ax.set_title("Reference-border vs active  ·  raw")
        ax.legend(fontsize=8, ncol=2)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(out / "fig09_ref_vs_active.png")
        plt.close(fig)

    # bias transfer
    fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.6))
    for col, beam in enumerate(("ON", "OFF")):
        vr = bias[beam]["vs_vreset"]
        ds = bias[beam]["vs_dsub"]
        ax = axes[0, col]
        ax.plot([r["vreset"] for r in vr], [r["n1_ref"] for r in vr], "o-", color="#1f4e79", label="NDR1 ref")
        ax.plot([r["vreset"] for r in vr], [r["n1_act"] for r in vr], "s-", color="#5dade2", label="NDR1 active")
        ax.plot([r["vreset"] for r in vr if r["r_ref"] is not None],
                [r["r_ref"] for r in vr if r["r_ref"] is not None], "o--", color="#922b21", label="_R ref")
        ax.plot([r["vreset"] for r in vr if r["r_act"] is not None],
                [r["r_act"] for r in vr if r["r_act"] is not None], "s--", color="#e74c3c", label="_R active")
        ax.set_xlabel("VReset [V]  (DSub = 0.500 V)")
        ax.set_ylabel("median [ADU]")
        ax.set_title(f"{beam}  ·  vs VReset")
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)
        ax = axes[1, col]
        ax.plot([r["dsub"] for r in ds], [r["n1_ref"] for r in ds], "o-", color="#1f4e79", label="NDR1 ref")
        ax.plot([r["dsub"] for r in ds], [r["n1_act"] for r in ds], "s-", color="#5dade2", label="NDR1 active")
        ax.plot([r["dsub"] for r in ds if r["r_ref"] is not None],
                [r["r_ref"] for r in ds if r["r_ref"] is not None], "o--", color="#922b21", label="_R ref")
        ax.plot([r["dsub"] for r in ds if r["r_act"] is not None],
                [r["r_act"] for r in ds if r["r_act"] is not None], "s--", color="#e74c3c", label="_R active")
        ax.set_xlabel("DSub [V]  (VReset = 0.250 V)")
        ax.set_ylabel("median [ADU]")
        ax.set_title(f"{beam}  ·  vs DSub")
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)
    fig.suptitle("7 Dec bias transfer  ·  raw medians  ·  clipped _R omitted", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "fig10_bias_transfer.png")
    plt.close(fig)

    print("wrote", out)
    for p in sorted(out.iterdir()):
        if p.is_file():
            print(" ", p.name, p.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
