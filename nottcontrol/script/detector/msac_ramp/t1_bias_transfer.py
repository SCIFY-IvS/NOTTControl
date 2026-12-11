#!/usr/bin/env python3
"""T1 bias-transfer: NDR1 / _R vs VReset and DSub on 10 Dec 2026 H2RG UTR.

Does **not** apply HxRG channel-reference correction. Physical ADU after
BZERO only. Reuses loaders and high-pass from ``t0_pixel_read_check.py``.
Cache loaded frames as ``.npz``.

CLI::

    python t1_bias_transfer.py \\
        --data-root /path/UpTheRamp \\
        --date 20261210 \\
        --log-csv t1_log_20261210.csv \\
        --output-dir reports/media/h2rg-t1-bias-transfer-20261210 \\
        --cache-dir /tmp/h2rg_t1_npz
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits

LSB_V = 1.953e-3  # 10-bit DAC, as given
HDR_KEYS = [
    "FRMMODE",
    "AMPRESET",
    "GLBRESET",
    "CLOCKING",
    "NRESETS",
    "ASICGAIN",
    "ACQTIME",
    "ACQTYPE",
    "EXPTIME",
    "NOUTPUTS",
    "WARM",
    "SERIALN",
]
# Planned protocol (log is source of truth for bias).
PLANNED_VR = [0.15, 0.20, 0.25, 0.30, 0.25]
PLANNED_DS = [0.50, 0.55, 0.60]


def load_t0():
    p = Path(__file__).resolve().parent / "t0_pixel_read_check.py"
    spec = importlib.util.spec_from_file_location("t0_pixel_read_check", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


t0 = load_t0()


def hex_to_v(h: str) -> float:
    s = str(h).strip().lower().replace("0x", "").replace("h", "")
    n = int(s, 16)
    return (n & 0x3FF) * LSB_V


def parse_log(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="") as f:
        r = csv.DictReader(line for line in f if not line.startswith("#"))
        for row in r:
            sid = row["session"].strip()
            rec = dict(row)
            rec["session"] = sid
            rec["vreset_v"] = hex_to_v(row["vreset_hex"])
            rec["dsub_v"] = hex_to_v(row["dsub_hex"])
            rec["vrefmain_v"] = hex_to_v(row["vrefmain_hex"])
            rec["log_reads"] = int(row["log_reads"])
            rec["log_reset"] = int(row["log_reset"])
            rec["telemetry_vreset"] = None
            rec["telemetry_dsub"] = None
            rows.append(rec)
    return rows


def discover_sessions(roots: list[Path], date: str) -> list[str]:
    found = []
    for root in roots:
        if not root.is_dir():
            continue
        for p in sorted(root.iterdir()):
            if p.is_dir() and p.name.startswith(date):
                found.append(p.name)
    # unique, preserve order
    out, seen = [], set()
    for s in found:
        if s not in seen:
            out.append(s)
            seen.add(s)
    return out


def header_cards(path: Path) -> dict:
    with fits.open(path, memmap=False) as hdul:
        hdr = hdul[0].header
        return {k: hdr.get(k) for k in HDR_KEYS}


def region_stats(pix: np.ndarray) -> dict:
    pix = np.asarray(pix, dtype=np.float64).ravel()
    n = int(pix.size)
    if n == 0:
        return dict(n=0, med=float("nan"), p01=float("nan"), p99=float("nan"),
                    frac0=float("nan"), frac65535=float("nan"), clipped=False, flag="empty")
    f0 = float(np.mean(pix == 0.0))
    fsat = float(np.mean(pix == 65535.0))
    p01, p50, p99 = np.percentile(pix, [1, 50, 99])
    clipped = (f0 > t0.CLIP_FRAC) or (fsat > t0.CLIP_FRAC)
    return dict(
        n=n,
        med=float(p50),
        p01=float(p01),
        p99=float(p99),
        frac0=f0,
        frac65535=fsat,
        clipped=bool(clipped),
        flag="CLIPPED" if clipped else "ok",
    )


def active_mask(shape) -> np.ndarray:
    m = np.zeros(shape, dtype=bool)
    ys, xs = t0.active_slice(shape)
    m[ys, xs] = True
    return m


def block_mean(img: np.ndarray, k: int = 8) -> np.ndarray:
    h, w = img.shape
    h2, w2 = h // k, w // k
    return img[: h2 * k, : w2 * k].reshape(h2, k, w2, k).mean(axis=(1, 3))


def slope_map(stack: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Per-pixel linear slope. stack (n, h, w), x (n,)."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(stack, dtype=np.float64)
    dx = x - x.mean()
    ybar = y.mean(axis=0)
    num = np.tensordot(dx, y - ybar, axes=(0, 0))
    den = float((dx ** 2).sum())
    if den == 0:
        return np.full(y.shape[1:], np.nan, dtype=np.float64)
    return num / den


def fmt_slope(s: dict) -> str:
    if s is None or not np.isfinite(s.get("slope", np.nan)):
        return "N/A"
    return f"{s['slope']:.1f} ± {s['stderr']:.1f}"


def jsonable(obj):
    return t0.jsonable(obj)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-root", action="append", required=True,
                   help="UpTheRamp parent directory. Repeatable.")
    p.add_argument("--session", action="append", default=None,
                   help="Session folder YYYYMMDDHHMMSS. Repeatable.")
    p.add_argument("--date", default=None,
                   help="YYYYMMDD; take all matching folders under data-root.")
    p.add_argument("--log-csv", required=True, help="Decoded lab log (tab Dec 10).")
    p.add_argument("--output-dir", required=True)
    p.add_argument("--cache-dir", default=None, help="npz cache (default: output-dir/cache)")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    roots = [Path(r) for r in args.data_root]
    log_rows = parse_log(Path(args.log_csv))
    log_by = {r["session"]: r for r in log_rows}

    if args.session:
        sessions = list(args.session)
    elif args.date:
        sessions = discover_sessions(roots, args.date)
    else:
        sessions = [r["session"] for r in log_rows]
        date_guess = sessions[0][:8] if sessions else "20261211"
        extra = discover_sessions(roots, date_guess)
        for s in extra:
            if s not in sessions:
                sessions.append(s)

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    cache_dir = Path(args.cache_dir) if args.cache_dir else out / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    session_table = []
    census_rows = []
    loaded = {}  # sid -> frames / levels

    for sid in sessions:
        folder = t0.find_session(roots, sid)
        log = log_by.get(sid)
        if folder is None:
            print(f"SKIP missing {sid}", flush=True)
            session_table.append(dict(session=sid, missing=True, log=log))
            continue
        sci, rst = t0.list_sci_rst(folder)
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

        n1_path = sorted(sci_by[ramps[0]])[0][1]
        cards = header_cards(n1_path)
        n_sci = len(sci)
        n_rst = len(rst)
        ndr_per = {r: len(sci_by[r]) for r in ramps}
        mismatches = []
        if log:
            if log["log_reads"] != n_sci and log["log_reads"] != ndr_per.get(1, n_sci):
                mismatches.append(f"log Reads={log['log_reads']} vs disk NDR={n_sci}")
            if log["log_reset"] >= 1 and n_rst == 0:
                mismatches.append("log Reset=1 but no Frame_*_R*.fits")
            clk_log = (log.get("clocking_log") or "").lower()
            clk_fits = cards.get("CLOCKING")
            if "normal" in clk_log and clk_fits not in (0, "0", None):
                mismatches.append(f"log Normal vs FITS CLOCKING={clk_fits}")
            if "enhanced" in clk_log and clk_fits not in (1, "1"):
                mismatches.append(f"log Enhanced vs FITS CLOCKING={clk_fits}")
        if cards.get("EXPTIME") in (0, 0.0):
            mismatches.append("FITS EXPTIME=0 (log DIT 1,48)")
        print(f"{sid} ramps={ramps} n_sci={n_sci} n_rst={n_rst} mm={mismatches}", flush=True)

        rec = dict(
            session=sid,
            folder=str(folder),
            n_ramps=len(ramps),
            n_sci=n_sci,
            n_rst=n_rst,
            ndr_per_ramp=ndr_per,
            cards=cards,
            mismatches=mismatches,
            missing=False,
        )
        if log:
            rec.update(
                log_frame=log["log_frame"],
                log_row=log["log_frame"],
                vreset_hex=log["vreset_hex"],
                dsub_hex=log["dsub_hex"],
                vrefmain_hex=log["vrefmain_hex"],
                vreset_v=log["vreset_v"],
                dsub_v=log["dsub_v"],
                vrefmain_v=log["vrefmain_v"],
                telemetry_vreset=log["telemetry_vreset"],
                telemetry_dsub=log["telemetry_dsub"],
                cold_wheel=log["cold_wheel"],
                idle_mode=log["idle_mode"],
                log_reads=log["log_reads"],
                log_reset=log["log_reset"],
                role=log["role"],
                pair=log["pair"],
                notes=log.get("notes", ""),
                clocking_log=log.get("clocking_log", ""),
            )
        session_table.append(rec)

        # Census every ramp: _R, NDR1, NDR_last — ref and active separately.
        rmask = None
        amask = None
        pack = dict(ramps={}, n1=None, nlast=None, nmean=None, rst=None, chans=None)
        for ramp in ramps:
            items = sorted(sci_by[ramp])
            n1 = t0.load_cached(items[0][1], cache_dir)
            nlast = t0.load_cached(items[-1][1], cache_dir)
            if rmask is None:
                rmask = t0.ref_mask(n1.shape)
                amask = active_mask(n1.shape)
            later = []
            for _, pth in items[1:]:
                later.append(t0.load_cached(pth, cache_dir))
            nmean = np.mean(np.stack(later, axis=0), axis=0) if later else n1 * np.nan

            rst_list = sorted(rst_by.get(ramp, []))
            rst_img = t0.load_cached(rst_list[0][1], cache_dir) if rst_list else None

            planes = [("NDR1", n1, items[0][1].name), ("NDR_last", nlast, items[-1][1].name)]
            if rst_img is not None:
                planes.append(("_R", rst_img, rst_list[0][1].name))
            else:
                census_rows.append(dict(
                    session=sid, ramp=ramp, plane="_R", region="missing",
                    file="", n=0, med=None, p01=None, p99=None,
                    frac0=None, frac65535=None, clipped=True, flag="MISSING",
                ))
            for plane, img, fname in planes:
                for region, sel in (("ref", rmask), ("active", amask)):
                    st = region_stats(img[sel])
                    census_rows.append(dict(
                        session=sid, ramp=ramp, plane=plane, region=region,
                        file=fname, **st,
                    ))

            # Per-channel on NDR1 (second / only ramp kept below)
            st_n1 = t0.strips(n1)
            st_last = t0.strips(nlast)
            st_mean = t0.strips(nmean) if later else None
            st_rst = t0.strips(rst_img) if rst_img is not None else None
            pack["ramps"][ramp] = dict(
                n1=n1, nlast=nlast, nmean=nmean, rst=rst_img,
                n1_ref=float(np.median(n1[rmask])),
                n1_act=float(np.median(n1[amask])),
                last_ref=float(np.median(nlast[rmask])),
                last_act=float(np.median(nlast[amask])),
                mean_ref=float(np.median(nmean[rmask])) if later else float("nan"),
                mean_act=float(np.median(nmean[amask])) if later else float("nan"),
                rst_ref=float(np.median(rst_img[rmask])) if rst_img is not None else float("nan"),
                rst_act=float(np.median(rst_img[amask])) if rst_img is not None else float("nan"),
                cds_ref=float(np.median(nlast[rmask] - n1[rmask])),
                cds_act=float(np.median(nlast[amask] - n1[amask])),
                chans_n1=st_n1["channels"],
                chans_last=st_last["channels"],
                chans_mean=st_mean["channels"] if st_mean else None,
                chans_rst=st_rst["channels"] if st_rst else None,
            )
            if pack["n1"] is None:
                pack["n1"] = n1
                pack["nlast"] = nlast
                pack["nmean"] = nmean
                pack["rst"] = rst_img
                pack["chans"] = st_n1["channels"]

        loaded[sid] = pack

    # Levels from the *second* (use) ramp when two sequential 1-ramp sessions
    # form a pair; otherwise the only ramp.
    levels = []
    for rec in session_table:
        sid = rec.get("session")
        if sid not in loaded:
            continue
        ramps = sorted(loaded[sid]["ramps"])
        use_ramp = ramps[-1]
        rp = loaded[sid]["ramps"][use_ramp]
        levels.append(dict(
            session=sid,
            role=rec.get("role"),
            pair=rec.get("pair"),
            vreset_v=rec.get("vreset_v"),
            dsub_v=rec.get("dsub_v"),
            vreset_hex=rec.get("vreset_hex"),
            dsub_hex=rec.get("dsub_hex"),
            ramp=use_ramp,
            **{k: rp[k] for k in (
                "n1_ref", "n1_act", "last_ref", "last_act",
                "mean_ref", "mean_act", "rst_ref", "rst_act",
                "cds_ref", "cds_act",
            )},
            chans_n1=rp["chans_n1"],
            n_rst=rec.get("n_rst"),
        ))

    def clipped_drop(sid, plane, region):
        hits = [c for c in census_rows
                if c["session"] == sid and c["plane"] == plane and c["region"] == region
                and c.get("clipped")]
        return bool(hits)

    # Transfer fits: second (use) sessions only.
    use_rows = [lv for lv in levels if lv.get("role") == "use"]
    vr_use = [lv for lv in use_rows
              if lv.get("pair", "").startswith("VR") and abs(lv["dsub_v"] - 0.50) < 0.02]
    ds_use = []
    for lv in use_rows:
        pair = lv.get("pair") or ""
        if abs(lv["vreset_v"] - 0.25) > 0.02:
            continue
        if pair.startswith("DS") or pair.startswith("VR0.25_DS0.50"):
            ds_use.append(lv)
        # do not mix hysteresis into the DSub slope

    dropped = []

    def fit_series(rows, xkey, ykey, plane, region):
        xs, ys, used, skip = [], [], [], []
        for r in rows:
            if r.get(ykey) is None or not np.isfinite(r.get(ykey, np.nan)):
                skip.append(r["session"])
                continue
            if plane == "_R" and (r.get("n_rst") in (0, None) or not np.isfinite(r.get("rst_ref", np.nan))):
                skip.append(r["session"])
                continue
            if clipped_drop(r["session"], plane, region):
                skip.append(r["session"])
                continue
            xs.append(r[xkey])
            ys.append(r[ykey])
            used.append(r["session"])
        fit = t0.lin_slope(xs, ys)
        if skip:
            dropped.append(dict(plane=plane, region=region, x=xkey, skipped=skip, used=used))
        fit.update(n=len(xs), x=list(xs), y=list(ys), used=used, skipped=skip)
        return fit

    slopes = {
        "vreset": {
            "_R_ref": fit_series(vr_use, "vreset_v", "rst_ref", "_R", "ref"),
            "_R_act": fit_series(vr_use, "vreset_v", "rst_act", "_R", "active"),
            "NDR1_ref": fit_series(vr_use, "vreset_v", "n1_ref", "NDR1", "ref"),
            "NDR1_act": fit_series(vr_use, "vreset_v", "n1_act", "NDR1", "active"),
            "mean_ref": fit_series(vr_use, "vreset_v", "mean_ref", "NDR_last", "ref"),
            "mean_act": fit_series(vr_use, "vreset_v", "mean_act", "NDR_last", "active"),
        },
        "dsub": {
            "_R_ref": fit_series(ds_use, "dsub_v", "rst_ref", "_R", "ref"),
            "_R_act": fit_series(ds_use, "dsub_v", "rst_act", "_R", "active"),
            "NDR1_ref": fit_series(ds_use, "dsub_v", "n1_ref", "NDR1", "ref"),
            "NDR1_act": fit_series(ds_use, "dsub_v", "n1_act", "NDR1", "active"),
            "mean_ref": fit_series(ds_use, "dsub_v", "mean_ref", "NDR_last", "ref"),
            "mean_act": fit_series(ds_use, "dsub_v", "mean_act", "NDR_last", "active"),
        },
    }

    def ratio(a, b):
        sa, sb = a.get("slope", np.nan), b.get("slope", np.nan)
        if not np.isfinite(sa) or not np.isfinite(sb) or sb == 0:
            return float("nan")
        return float(sa / sb)

    ratios = dict(
        vreset_ref=ratio(slopes["vreset"]["NDR1_ref"], slopes["vreset"]["_R_ref"]),
        vreset_act=ratio(slopes["vreset"]["NDR1_act"], slopes["vreset"]["_R_act"]),
        dsub_ref=ratio(slopes["dsub"]["NDR1_ref"], slopes["dsub"]["_R_ref"]),
        dsub_act=ratio(slopes["dsub"]["NDR1_act"], slopes["dsub"]["_R_act"]),
    )

    # Hysteresis / settling
    by_pair = {}
    for rec in session_table:
        if rec.get("pair"):
            by_pair.setdefault(rec["pair"], []).append(rec["session"])
    settling = []
    for pair, sids in by_pair.items():
        if len(sids) < 2:
            continue
        a, b = sids[0], sids[-1]
        if a not in loaded or b not in loaded:
            continue
        ra, rb = loaded[a]["ramps"], loaded[b]["ramps"]
        ka, kb = sorted(ra)[-1], sorted(rb)[-1]
        settling.append(dict(
            pair=pair, first=a, second=b,
            dn1_ref=rb[kb]["n1_ref"] - ra[ka]["n1_ref"],
            dn1_act=rb[kb]["n1_act"] - ra[ka]["n1_act"],
            dmean_ref=rb[kb]["mean_ref"] - ra[ka]["mean_ref"],
            dmean_act=rb[kb]["mean_act"] - ra[ka]["mean_act"],
            drst_ref=rb[kb]["rst_ref"] - ra[ka]["rst_ref"],
            drst_act=rb[kb]["rst_act"] - ra[ka]["rst_act"],
            n1_first_ref=ra[ka]["n1_ref"], n1_second_ref=rb[kb]["n1_ref"],
            n1_first_act=ra[ka]["n1_act"], n1_second_act=rb[kb]["n1_act"],
        ))

    nom0 = next((lv["session"] for lv in use_rows if lv.get("pair") == "VR0.25_DS0.50"), None)
    nom1 = next((lv["session"] for lv in use_rows if str(lv.get("pair") or "").startswith("HYST")), None)
    hysteresis = None
    if nom0 in loaded and nom1 in loaded:
        a = loaded[nom0]["ramps"][sorted(loaded[nom0]["ramps"])[-1]]
        b = loaded[nom1]["ramps"][sorted(loaded[nom1]["ramps"])[-1]]
        hysteresis = dict(
            first=nom0, final=nom1,
            dn1_ref=b["n1_ref"] - a["n1_ref"],
            dn1_act=b["n1_act"] - a["n1_act"],
            dmean_ref=b["mean_ref"] - a["mean_ref"],
            dmean_act=b["mean_act"] - a["mean_act"],
            drst_ref=b["rst_ref"] - a["rst_ref"],
            drst_act=b["rst_act"] - a["rst_act"],
            n1_first_ref=a["n1_ref"], n1_final_ref=b["n1_ref"],
            n1_first_act=a["n1_act"], n1_final_act=b["n1_act"],
        )

    # Pixel-scale at nominal (second ramp of first 0.25/0.50 pair)
    hp_corr = None
    if nom0 in loaded:
        n1 = loaded[nom0]["ramps"][sorted(loaded[nom0]["ramps"])[-1]]["n1"]
        rst = loaded[nom0]["ramps"][sorted(loaded[nom0]["ramps"])[-1]]["rst"]
        nlast = loaded[nom0]["ramps"][sorted(loaded[nom0]["ramps"])[-1]]["nlast"]
        n2_items = None
        folder = t0.find_session(roots, nom0)
        sci, _ = t0.list_sci_rst(folder)
        sci_by = {}
        for ramp, n, p in sci:
            sci_by.setdefault(ramp, []).append((n, p))
        items = sorted(sci_by[sorted(sci_by)[-1]])
        n2 = t0.load_cached(items[1][1], cache_dir) if len(items) > 1 else None
        if rst is not None:
            c_rst = t0.corr_pair(n1, rst)
            rst_shift = np.roll(rst, t0.SHIFT_PX, axis=1)
            c_shift = t0.corr_pair(n1, rst_shift)
            hp_corr = dict(kind="NDR1_vs_R", **{k: c_rst[k] for k in
                           ("n", "pearson", "spearman", "jaccard", "jaccard_chance", "n_hot", "n_overlap")},
                           shift50_pearson=c_shift["pearson"], shift50_jaccard=c_shift["jaccard"])
        elif n2 is not None:
            c12 = t0.corr_pair(n1, n2)
            n2_shift = np.roll(n2, t0.SHIFT_PX, axis=1)
            c_shift = t0.corr_pair(n1, n2_shift)
            hp_corr = dict(kind="NDR1_vs_NDR2_no_R", **{k: c12[k] for k in
                           ("n", "pearson", "spearman", "jaccard", "jaccard_chance", "n_hot", "n_overlap")},
                           shift50_pearson=c_shift["pearson"], shift50_jaccard=c_shift["jaccard"])

    # Per-pixel slope maps from *use* NDR1 stacks
    def stack_use(rows, plane_key):
        imgs, xs, sids = [], [], []
        for r in rows:
            sid = r["session"]
            rp = loaded[sid]["ramps"][sorted(loaded[sid]["ramps"])[-1]]
            img = rp[plane_key]
            if img is None:
                continue
            imgs.append(img)
            xs.append(r["vreset_v"] if plane_key else r["vreset_v"])
            sids.append(sid)
        if not imgs:
            return None, None, []
        return np.stack(imgs, axis=0), np.asarray(xs, dtype=np.float64), sids

    vr_stack, vr_x, vr_sids = [], [], []
    for r in vr_use:
        sid = r["session"]
        rp = loaded[sid]["ramps"][sorted(loaded[sid]["ramps"])[-1]]
        vr_stack.append(rp["n1"])
        vr_x.append(r["vreset_v"])
        vr_sids.append(sid)
    vr_stack = np.stack(vr_stack, axis=0) if vr_stack else None
    vr_x = np.asarray(vr_x, dtype=np.float64)

    ds_stack, ds_x, ds_sids = [], [], []
    for r in ds_use:
        sid = r["session"]
        rp = loaded[sid]["ramps"][sorted(loaded[sid]["ramps"])[-1]]
        ds_stack.append(rp["n1"])
        ds_x.append(r["dsub_v"])
        ds_sids.append(sid)
    ds_stack = np.stack(ds_stack, axis=0) if ds_stack else None
    ds_x = np.asarray(ds_x, dtype=np.float64)

    maps = {}
    if vr_stack is not None:
        maps["dNDR1_dVReset"] = slope_map(vr_stack, vr_x)
    if ds_stack is not None:
        maps["dNDR1_dDSub"] = slope_map(ds_stack, ds_x)

    # _R maps if any reset exists
    vr_rst, vr_rst_x = [], []
    for r in vr_use:
        rp = loaded[r["session"]]["ramps"][sorted(loaded[r["session"]]["ramps"])[-1]]
        if rp["rst"] is not None:
            vr_rst.append(rp["rst"])
            vr_rst_x.append(r["vreset_v"])
    if vr_rst:
        maps["d_R_dVReset"] = slope_map(np.stack(vr_rst), np.asarray(vr_rst_x))
    ds_rst, ds_rst_x = [], []
    for r in ds_use:
        rp = loaded[r["session"]]["ramps"][sorted(loaded[r["session"]]["ramps"])[-1]]
        if rp["rst"] is not None:
            ds_rst.append(rp["rst"])
            ds_rst_x.append(r["dsub_v"])
    if ds_rst:
        maps["d_R_dDSub"] = slope_map(np.stack(ds_rst), np.asarray(ds_rst_x))

    # Histograms of per-pixel slopes
    hist = {}
    if "dNDR1_dVReset" in maps:
        sl = maps["dNDR1_dVReset"]
        rmask = t0.ref_mask(sl.shape)
        amask = active_mask(sl.shape)
        hist["vreset_ref"] = sl[rmask]
        hist["vreset_act"] = sl[amask]
        hist["vreset_ref_med"] = float(np.median(sl[rmask]))
        hist["vreset_act_med"] = float(np.median(sl[amask]))
        hist["vreset_ref_p16"] = float(np.percentile(sl[rmask], 16))
        hist["vreset_ref_p84"] = float(np.percentile(sl[rmask], 84))
        hist["vreset_act_p16"] = float(np.percentile(sl[amask], 16))
        hist["vreset_act_p84"] = float(np.percentile(sl[amask], 84))
    if "dNDR1_dDSub" in maps:
        sl = maps["dNDR1_dDSub"]
        rmask = t0.ref_mask(sl.shape)
        amask = active_mask(sl.shape)
        hist["dsub_ref"] = sl[rmask]
        hist["dsub_act"] = sl[amask]
        hist["dsub_ref_med"] = float(np.median(sl[rmask]))
        hist["dsub_act_med"] = float(np.median(sl[amask]))
        hist["dsub_ref_p16"] = float(np.percentile(sl[rmask], 16))
        hist["dsub_ref_p84"] = float(np.percentile(sl[rmask], 84))
        hist["dsub_act_p16"] = float(np.percentile(sl[amask], 16))
        hist["dsub_act_p84"] = float(np.percentile(sl[amask], 84))

    # ON ramp? all Closed
    on_off = dict(present=False, note="All 14 log rows Cold wheel=Closed; no ON ramp.")

    # ---------- figures ----------
    def savefig(fig, name):
        fig.savefig(out / name)
        plt.close(fig)

    # fig01 VReset sweep
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    series = [
        ("NDR1 ref", "n1_ref", "C0", "o"),
        ("NDR1 active", "n1_act", "C1", "s"),
        ("_R ref", "rst_ref", "C2", "^"),
        ("_R active", "rst_act", "C3", "v"),
    ]
    for lab, key, c, m in series:
        xs = [r["vreset_v"] for r in vr_use]
        ys = [r[key] for r in vr_use]
        if not any(np.isfinite(y) for y in ys):
            continue
        ax.plot(xs, ys, m + "-", color=c, label=lab, ms=7)
    ax.set_xlabel("VReset (V), register-derived")
    ax.set_ylabel("median ADU")
    ax.set_title("VReset sweep at DSub 0.50 V (second ramp of each pair)")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    savefig(fig, "fig01_vreset_sweep.png")

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for lab, key, c, m in series:
        xs = [r["dsub_v"] for r in ds_use]
        ys = [r[key] for r in ds_use]
        if not any(np.isfinite(y) for y in ys):
            continue
        ax.plot(xs, ys, m + "-", color=c, label=lab, ms=7)
    ax.set_xlabel("DSub (V), register-derived")
    ax.set_ylabel("median ADU")
    ax.set_title("DSub sweep at VReset 0.25 V (second ramp; no hysteresis point)")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    savefig(fig, "fig02_dsub_sweep.png")

    # fig03 levels vs session order
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    use_all = [lv for lv in levels if lv.get("role") in ("use", "settle")]
    order = [r["session"] for r in session_table if r["session"] in loaded]
    n1r = [loaded[s]["ramps"][sorted(loaded[s]["ramps"])[-1]]["n1_ref"] for s in order]
    n1a = [loaded[s]["ramps"][sorted(loaded[s]["ramps"])[-1]]["n1_act"] for s in order]
    xx = np.arange(len(order))
    ax.plot(xx, n1r, "o-", label="NDR1 ref")
    ax.plot(xx, n1a, "s-", label="NDR1 active")
    ax.set_xticks(xx)
    ax.set_xticklabels([s[-6:] for s in order], rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("median ADU")
    ax.set_title("NDR1 median vs session (CET folder time)")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    savefig(fig, "fig03_levels_vs_session.png")

    # fig04 per-channel at the four VReset use points
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    for r in vr_use:
        ch = r["chans_n1"]
        ax.plot([c["ch"] for c in ch], [c["act_med"] for c in ch], "-o", ms=3,
                label=f"VR {r['vreset_v']:.3f} V")
    ax.set_xlabel("channel (64-col stripe)")
    ax.set_ylabel("NDR1 active median ADU")
    ax.set_title("Per-channel NDR1, VReset sweep")
    ax.legend(fontsize=7)
    ax.grid(True, alpha=0.3)
    savefig(fig, "fig04_per_channel_vreset.png")

    def plot_map_and_crops(sl, tag, unit, fig_ds, fig_crop):
        ds8 = block_mean(sl, 8)
        fig, ax = plt.subplots(figsize=(6.2, 5.4))
        t0.imshow(ax, ds8, f"{tag} ×8 downsample ({unit})", cmap="coolwarm")
        ax.set_xlabel("x / 8")
        ax.set_ylabel("y / 8")
        savefig(fig, fig_ds)
        fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.3))
        crops = [
            (t0.crop64(sl, 1024, 1024), "centre 64×64"),
            (sl[:64, :64], "corner (0,0) incl. ref"),
            (t0.crop64(sl, t0.BEAM_XY[0], t0.BEAM_XY[1]), "beam (1004, 948)"),
        ]
        vmax = np.nanpercentile(np.abs(sl), 98)
        for ax, (im, tit) in zip(axes, crops):
            t0.imshow(ax, im, tit, cmap="coolwarm", vmin=-vmax, vmax=vmax)
        fig.suptitle(f"{tag} full-res crops", fontsize=10)
        fig.tight_layout()
        savefig(fig, fig_crop)

    if "dNDR1_dVReset" in maps:
        plot_map_and_crops(maps["dNDR1_dVReset"], "dNDR1/dVReset", "ADU/V",
                           "fig05_dNDR1_dVReset_ds8.png", "fig06_dNDR1_dVReset_crops.png")
    if "dNDR1_dDSub" in maps:
        plot_map_and_crops(maps["dNDR1_dDSub"], "dNDR1/dDSub", "ADU/V",
                           "fig07_dNDR1_dDSub_ds8.png", "fig08_dNDR1_dDSub_crops.png")
    if "d_R_dVReset" in maps:
        plot_map_and_crops(maps["d_R_dVReset"], "d_R/dVReset", "ADU/V",
                           "fig_dR_dVReset_ds8.png", "fig_dR_dVReset_crops.png")
    if "d_R_dDSub" in maps:
        plot_map_and_crops(maps["d_R_dDSub"], "d_R/dDSub", "ADU/V",
                           "fig_dR_dDSub_ds8.png", "fig_dR_dDSub_crops.png")

    # histograms — separate panels: ref is 32k pixels vs 4.16e6 active
    if "vreset_ref" in hist:
        fig, axes = plt.subplots(2, 2, figsize=(8.6, 5.6))
        panels = [
            (axes[0, 0], hist["vreset_ref"], "C0", "dNDR1/dVReset  ref", "ADU/V"),
            (axes[0, 1], hist["vreset_act"], "C1", "dNDR1/dVReset  active", "ADU/V"),
            (axes[1, 0], hist["dsub_ref"], "C0", "dNDR1/dDSub  ref", "ADU/V"),
            (axes[1, 1], hist["dsub_act"], "C1", "dNDR1/dDSub  active", "ADU/V"),
        ]
        for ax, arr, col, tit, xlab in panels:
            ax.hist(arr, bins=80, color=col, alpha=0.9)
            ax.axvline(float(np.median(arr)), color="k", lw=0.8, ls="--")
            ax.set_title(tit)
            ax.set_xlabel(xlab)
            ax.set_ylabel("pixels")
        fig.tight_layout()
        savefig(fig, "fig09_slope_hist.png")

    # settling / hysteresis
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    labels = [s["pair"] for s in settling]
    xx = np.arange(len(settling))
    ax.bar(xx - 0.15, [s["dn1_ref"] for s in settling], 0.3, label="Δ NDR1 ref")
    ax.bar(xx + 0.15, [s["dn1_act"] for s in settling], 0.3, label="Δ NDR1 active")
    ax.set_xticks(xx)
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=7)
    ax.set_ylabel("second − first ramp (ADU)")
    ax.set_title("Settling: first vs second session of each bias pair")
    ax.legend(fontsize=8)
    ax.axhline(0, color="k", lw=0.6)
    savefig(fig, "fig10_settling.png")

    # CDS vs bias
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.6))
    axes[0].plot([r["vreset_v"] for r in vr_use], [r["cds_ref"] for r in vr_use], "o-", label="ref")
    axes[0].plot([r["vreset_v"] for r in vr_use], [r["cds_act"] for r in vr_use], "s-", label="active")
    axes[0].set_xlabel("VReset (V)")
    axes[0].set_ylabel("CDS median ADU")
    axes[0].set_title("CDS = NDR_last − NDR1, VReset sweep")
    axes[0].legend(fontsize=8)
    axes[0].grid(True, alpha=0.3)
    axes[1].plot([r["dsub_v"] for r in ds_use], [r["cds_ref"] for r in ds_use], "o-", label="ref")
    axes[1].plot([r["dsub_v"] for r in ds_use], [r["cds_act"] for r in ds_use], "s-", label="active")
    axes[1].set_xlabel("DSub (V)")
    axes[1].set_title("CDS, DSub sweep")
    axes[1].legend(fontsize=8)
    axes[1].grid(True, alpha=0.3)
    fig.tight_layout()
    savefig(fig, "fig11_cds.png")

    # HP figure: NDR1 vs _R when a reset exists, else NDR1 vs NDR2
    if nom0 and nom0 in loaded:
        folder = t0.find_session(roots, nom0)
        sci, rst_files = t0.list_sci_rst(folder)
        sci_by = {}
        for ramp, n, p in sci:
            sci_by.setdefault(ramp, []).append((n, p))
        items = sorted(sci_by[sorted(sci_by)[-1]])
        n1 = t0.load_cached(items[0][1], cache_dir)
        rp = loaded[nom0]["ramps"][sorted(loaded[nom0]["ramps"])[-1]]
        rst_img = rp["rst"]
        n2 = t0.load_cached(items[1][1], cache_dir) if len(items) > 1 else None
        peer, ylab, figname = (None, None, None)
        if rst_img is not None:
            peer, ylab, figname = rst_img, "HP _R (ADU)", "fig12_hp_ndr1_R.png"
        elif n2 is not None:
            peer, ylab, figname = n2, "HP NDR2 (ADU)", "fig12_hp_ndr1_ndr2.png"
        if peer is not None:
            c = t0.corr_pair(n1, peer)
            fig, ax = plt.subplots(figsize=(4.8, 4.8))
            mask = c["mask"]
            ha, hb = c["hp_a"][~mask], c["hp_b"][~mask]
            rng = np.random.default_rng(0)
            if ha.size > 40000:
                idx = rng.choice(ha.size, 40000, replace=False)
                ha, hb = ha[idx], hb[idx]
            ax.plot(ha, hb, ".", ms=1, alpha=0.25)
            ax.set_xlabel("HP NDR1 (ADU)")
            ax.set_ylabel(ylab)
            ax.set_title(f"Nominal {nom0[-6:]}  r={c['pearson']:.3f}")
            ax.set_aspect("equal", adjustable="box")
            savefig(fig, figname)

    # Write tables
    census_path = out / "census.csv"
    with census_path.open("w", newline="") as f:
        if census_rows:
            w = csv.DictWriter(f, fieldnames=list(census_rows[0].keys()))
            w.writeheader()
            w.writerows(census_rows)

    levels_path = out / "levels.csv"
    lv_write = []
    for lv in levels:
        row = {k: v for k, v in lv.items() if k != "chans_n1"}
        lv_write.append(row)
    with levels_path.open("w", newline="") as f:
        if lv_write:
            w = csv.DictWriter(f, fieldnames=list(lv_write[0].keys()))
            w.writeheader()
            w.writerows(lv_write)

    # session table csv
    sess_write = []
    for rec in session_table:
        cards = rec.get("cards") or {}
        sess_write.append(dict(
            session=rec.get("session"),
            log_frame=rec.get("log_frame"),
            role=rec.get("role"),
            pair=rec.get("pair"),
            vreset_hex=rec.get("vreset_hex"),
            vreset_v=rec.get("vreset_v"),
            dsub_hex=rec.get("dsub_hex"),
            dsub_v=rec.get("dsub_v"),
            vrefmain_hex=rec.get("vrefmain_hex"),
            telemetry_vreset=rec.get("telemetry_vreset"),
            telemetry_dsub=rec.get("telemetry_dsub"),
            cold_wheel=rec.get("cold_wheel"),
            idle_mode=rec.get("idle_mode"),
            n_ramps=rec.get("n_ramps"),
            n_sci=rec.get("n_sci"),
            n_rst=rec.get("n_rst"),
            FRMMODE=cards.get("FRMMODE"),
            AMPRESET=cards.get("AMPRESET"),
            GLBRESET=cards.get("GLBRESET"),
            CLOCKING=cards.get("CLOCKING"),
            NRESETS=cards.get("NRESETS"),
            ASICGAIN=cards.get("ASICGAIN"),
            ACQTIME=cards.get("ACQTIME"),
            EXPTIME=cards.get("EXPTIME"),
            mismatches="; ".join(rec.get("mismatches") or []),
            notes=rec.get("notes"),
        ))
    with (out / "session_table.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sess_write[0].keys()))
        w.writeheader()
        w.writerows(sess_write)

    summary = dict(
        n_sessions=len(sessions),
        n_loaded=len(loaded),
        n_rst_total=sum(r.get("n_rst") or 0 for r in session_table),
        slopes=slopes,
        ratios=ratios,
        settling=settling,
        hysteresis=hysteresis,
        hp_corr=hp_corr,
        on_off=on_off,
        dropped=dropped,
        vr_use=[r["session"] for r in vr_use],
        ds_use=[r["session"] for r in ds_use],
        hist_summary={k: v for k, v in hist.items() if not isinstance(v, np.ndarray)},
        planned=dict(vreset=PLANNED_VR, dsub=PLANNED_DS,
                     notes="VReset order on disk is 0.25, 0.15, 0.20, 0.30; no dedicated VR 0.25 return before DSub sweep."),
    )
    with (out / "metrics.json").open("w") as f:
        json.dump(jsonable(summary), f, indent=2)

    print("=== SLOPES vs VReset @ DSub 0.50 ===", flush=True)
    for k, v in slopes["vreset"].items():
        print(f"  {k:10s}  {fmt_slope(v)}  n={v.get('n')}  used={v.get('used')}", flush=True)
    print("=== SLOPES vs DSub @ VReset 0.25 ===", flush=True)
    for k, v in slopes["dsub"].items():
        print(f"  {k:10s}  {fmt_slope(v)}  n={v.get('n')}  used={v.get('used')}", flush=True)
    print("ratios NDR1/_R", ratios, flush=True)
    print("hysteresis", hysteresis, flush=True)
    print("hp_corr", {k: hp_corr[k] for k in hp_corr if k not in ("hp_a", "hp_b", "mask")} if hp_corr else None, flush=True)
    print("wrote", out, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
