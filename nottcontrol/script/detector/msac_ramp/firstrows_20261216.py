#!/usr/bin/env python3
"""First-row profiles for the 16 Dec 2026 H2RG windows.

Raw ADU after BZERO=32768. No channel-reference correction.

Shutter labels are the 16 Dec lab log, not FITS ``ACQTYPE``.
``FRMTIME`` and ``EXPTIME`` are 0 in these headers. The frame time used
for the time axis and the row-time estimate is the log DIT (default
0.01 s), and that assumption is recorded in the metrics. ``ACQTIME`` is
read from NDR1; later NDRs in this set do not carry it.

Row index 0 of each array is detector ``YSTART``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits

# Log DIT for these windows. Not a FITS measurement.
DEFAULT_DIT_S = 0.01
N_ROWS = 32
CEILING_ADU = 40_000.0
BLOB_X = (1010, 1022)
BLOB_Y = (955, 977)
FIRST_ROWS = (948, 949, 950)
BODY_Y = (951, 979)

# Shutter and role are the Dec 16 log. Geometry is checked against FITS.
CATALOG: dict[str, dict] = {
    "20261216111508": dict(kind="18×32", shutter="Open", role="settle", x0=1006, x1=1023, y0=948, y1=979, clocking=1),
    "20261216111529": dict(kind="18×32", shutter="Open", role="use", x0=1006, x1=1023, y0=948, y1=979, clocking=1),
    "20261216111605": dict(kind="18×32", shutter="Closed", role="settle", x0=1006, x1=1023, y0=948, y1=979, clocking=1),
    "20261216111619": dict(kind="18×32", shutter="Closed", role="use", x0=1006, x1=1023, y0=948, y1=979, clocking=1),
    "20261216102323": dict(kind="32×32", shutter="Open", role="use", x0=1008, x1=1039, y0=948, y1=979, clocking=0),
    "20261216102604": dict(kind="32×32", shutter="Closed", role="use", x0=1008, x1=1039, y0=948, y1=979, clocking=0),
    "20261216112553": dict(kind="14×32", shutter="Closed", role="saved", x0=1010, x1=1023, y0=948, y1=979, clocking=1),
    "20261216112826": dict(kind="14×32", shutter="Open", role="saved", x0=1010, x1=1023, y0=948, y1=979, clocking=1),
}

KIND_COLOR = {"18×32": "#1f4e79", "32×32": "#c47b2b", "14×32": "#2a7a4f"}
READ_COLOR = {"NDR1": "#b00020", "NDR2": "#e07a3d", "NDR3": "#2a7a4f", "last": "#1f4e79"}
ROW_COLOR = {948: "#b00020", 949: "#e07a3d", 950: "#c4a000", 955: "#2a7a4f", "median": "#222222"}


def detector_y(y_start: int, n_rows: int) -> np.ndarray:
    """Detector Y of each array row. Array row 0 is ``y_start``."""
    return int(y_start) + np.arange(int(n_rows), dtype=int)


def detector_x(x_start: int, n_cols: int) -> np.ndarray:
    return int(x_start) + np.arange(int(n_cols), dtype=int)


def row_median(image: np.ndarray) -> np.ndarray:
    """Median over X for each array row. ``image`` is (ny, nx)."""
    return np.median(np.asarray(image, dtype=np.float64), axis=1)


def region_median(image: np.ndarray, x0: int, y0: int, x_lo: int, x_hi: int, y_lo: int, y_hi: int) -> float:
    """Median of pixels with detector X in [x_lo, x_hi] and Y in [y_lo, y_hi], inclusive."""
    ys = detector_y(y0, image.shape[0])
    xs = detector_x(x0, image.shape[1])
    y_m = (ys >= y_lo) & (ys <= y_hi)
    x_m = (xs >= x_lo) & (xs <= x_hi)
    block = np.asarray(image, dtype=np.float64)[np.ix_(y_m, x_m)]
    if block.size == 0:
        return float("nan")
    return float(np.median(block))


def blob_metrics(ndr1: np.ndarray, ndr2: np.ndarray, x0: int, y0: int) -> dict:
    """Closed-state box X 1010–1022, Y 955–977.

    Deficit is the NDR1 median of rows outside that Y range, minus the NDR1
    median inside the box. A positive deficit means the box is fainter than
    those outside rows. The jump is the NDR2 median minus the NDR1 median
    inside the box.
    """
    ys = detector_y(y0, ndr1.shape[0])
    xs = detector_x(x0, ndr1.shape[1])
    y_in = (ys >= BLOB_Y[0]) & (ys <= BLOB_Y[1])
    x_in = (xs >= BLOB_X[0]) & (xs <= BLOB_X[1])
    inside = np.asarray(ndr1, dtype=np.float64)[np.ix_(y_in, x_in)]
    inside2 = np.asarray(ndr2, dtype=np.float64)[np.ix_(y_in, x_in)]
    outside = np.asarray(ndr1, dtype=np.float64)[~y_in, :]
    if inside.size == 0 or outside.size == 0:
        return {"n_inside": int(inside.size), "n_outside": int(outside.size),
                "ndr1_inside": float("nan"), "ndr1_outside": float("nan"),
                "deficit": float("nan"), "jump": float("nan")}
    m1 = float(np.median(inside))
    m2 = float(np.median(inside2))
    mout = float(np.median(outside))
    return {
        "n_inside": int(inside.size),
        "n_outside": int(outside.size),
        "ndr1_inside": m1,
        "ndr2_inside": m2,
        "ndr1_outside": mout,
        "deficit": mout - m1,
        "jump": m2 - m1,
    }


def _ndr_paths(folder: Path) -> list[Path]:
    paths = list(folder.glob("Frame_R0001_M0001_N*.fits"))
    if not paths:
        raise FileNotFoundError(f"no NDR FITS in {folder}")
    return sorted(paths, key=lambda p: int(p.stem.split("_N")[-1]))


def load_ramp(folder: Path) -> dict:
    """Load one ramp. Astropy applies BZERO. No reference-pixel subtraction."""
    paths = _ndr_paths(folder)
    header = fits.getheader(paths[0])
    bzero = int(header["BZERO"])
    if bzero != 32768:
        raise ValueError(f"{folder.name} BZERO={bzero}, expected 32768")
    planes = [np.asarray(fits.getdata(p, memmap=False), dtype=np.float64) for p in paths]
    cube = np.stack(planes, axis=0)
    later = fits.getheader(paths[1]) if len(paths) > 1 else fits.Header()
    last_h = fits.getheader(paths[-1])
    reset_path = folder / "Frame_R0001_R0001.fits"
    reset = None
    reset_header_acq = None
    if reset_path.is_file():
        reset = np.asarray(fits.getdata(reset_path, memmap=False), dtype=np.float64)
        reset_header_acq = fits.getheader(reset_path).get("ACQTIME")
    return {
        "cube": cube,
        "reset": reset,
        "header": header,
        "n": int(cube.shape[0]),
        "timing": {
            "acqtime_ndr1": header.get("ACQTIME"),
            "acqtime_ndr2": later.get("ACQTIME"),
            "acqtime_last": last_h.get("ACQTIME"),
            "acqtime_reset": reset_header_acq,
            "frmtime": header.get("FRMTIME"),
            "exptime": float(header.get("EXPTIME", 0) or 0),
            "nresets": int(header.get("NRESETS", -1)),
            "clocking": int(header["CLOCKING"]),
            "ndr2_has_window_cards": "XSTART" in later,
        },
    }


def _expect(meta: dict, header, shape) -> None:
    ny, nx = shape
    got = (int(header["XSTART"]), int(header["XSTOP"]), int(header["YSTART"]), int(header["YSTOP"]), int(header["CLOCKING"]))
    exp = (meta["x0"], meta["x1"], meta["y0"], meta["y1"], meta["clocking"])
    if got != exp or nx != meta["x1"] - meta["x0"] + 1 or ny != meta["y1"] - meta["y0"] + 1:
        raise ValueError(f"geometry {got} shape {(nx, ny)} != catalog {exp}")
    if ny != N_ROWS:
        raise ValueError(f"expected {N_ROWS} rows, got {ny}")


def _rint(value: float) -> int | None:
    if value is None or not np.isfinite(value):
        return None
    return int(np.rint(value))


def summarise(name: str, loaded: dict, dit_s: float) -> dict:
    meta = CATALOG[name]
    cube = loaded["cube"]
    header = loaded["header"]
    _expect(meta, header, cube.shape[1:])
    y0 = int(header["YSTART"])
    x0 = int(header["XSTART"])
    ys = detector_y(y0, cube.shape[1])

    def plane_rows(plane: np.ndarray) -> dict:
        med = row_median(plane)
        by_y = {int(y): float(med[i]) for i, y in enumerate(ys)}
        body = region_median(plane, x0, y0, int(header["XSTART"]), int(header["XSTOP"]), BODY_Y[0], BODY_Y[1])
        return {"by_y": by_y, "body": body, "window": float(np.median(plane))}

    reads = {
        "NDR1": plane_rows(cube[0]),
        "NDR2": plane_rows(cube[1]),
        "NDR3": plane_rows(cube[2]),
        "last": plane_rows(cube[-1]),
    }
    rows = {}
    for y in FIRST_ROWS:
        n1 = reads["NDR1"]["by_y"][y]
        n2 = reads["NDR2"]["by_y"][y]
        rows[str(y)] = {"ndr1": n1, "ndr2": n2, "jump": n2 - n1}
    body = {
        "ndr1": reads["NDR1"]["body"],
        "ndr2": reads["NDR2"]["body"],
        "jump": reads["NDR2"]["body"] - reads["NDR1"]["body"],
    }
    blob = blob_metrics(cube[0], cube[1], x0, y0)
    reset_rows = None
    if loaded["reset"] is not None:
        rmed = row_median(loaded["reset"])
        reset_rows = {str(int(y)): float(rmed[i]) for i, y in enumerate(ys) if int(y) in FIRST_ROWS or int(y) == 955}
        reset_rows["body_951_979"] = region_median(
            loaded["reset"], x0, y0, x0, int(header["XSTOP"]), BODY_Y[0], BODY_Y[1]
        )
    # Level vs assumed time since one reset. k = 1 for the first window row.
    row_time_s = dit_s / N_ROWS
    fill = []
    for k, y in enumerate(FIRST_ROWS, start=1):
        fill.append({
            "y": y,
            "k": k,
            "t_row_s": k * row_time_s,
            "t_ndr2_s": dit_s + k * row_time_s,
            "ndr1": reads["NDR1"]["by_y"][y],
            "ndr2": reads["NDR2"]["by_y"][y],
            "assumption": "k starts at 1 for Y=YSTART; row time = DIT/32; one reset before NDR1",
        })
    return {
        "folder": name,
        "kind": meta["kind"],
        "shutter": meta["shutter"],
        "role": meta["role"],
        "n_ndr": loaded["n"],
        "has_reset": loaded["reset"] is not None,
        "x0": x0,
        "x1": int(header["XSTOP"]),
        "y0": y0,
        "y1": int(header["YSTOP"]),
        "timing": loaded["timing"],
        "dit_s_assumed": dit_s,
        "row_time_s_assumed": row_time_s,
        "frame_time_source": "log DIT; FITS FRMTIME and EXPTIME are 0",
        "rows": rows,
        "body_951_979": body,
        "blob": blob,
        "reset_rows": reset_rows,
        "fill": fill,
        "profiles": {
            key: [reads[key]["by_y"][int(y)] for y in ys] for key in ("NDR1", "NDR2", "NDR3", "last")
        },
        "ys": [int(y) for y in ys],
    }


def _series(cube: np.ndarray, ys: np.ndarray) -> dict[str, list[float]]:
    out = {"median": [float(np.median(cube[i])) for i in range(cube.shape[0])]}
    for y in (948, 949, 950, 955):
        iy = int(np.where(ys == y)[0][0])
        out[str(y)] = [float(np.median(cube[i, iy])) for i in range(cube.shape[0])]
    return out


def _style(shutter: str) -> str:
    return "-" if shutter == "Open" else "--"


def fig_a(ramps: dict[str, dict], out: Path) -> None:
    order = ["20261216111508", "20261216111529", "20261216111605", "20261216111619"]
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.4), sharex=True, sharey=True, constrained_layout=True)
    for ax, name in zip(axes.ravel(), order):
        s = ramps[name]
        ys = s["ys"]
        for key in ("NDR1", "NDR2", "NDR3", "last"):
            ax.plot(ys, s["profiles"][key], color=READ_COLOR[key], lw=1.4, label=key)
        ax.axhline(CEILING_ADU, color="0.45", ls=":", lw=0.8)
        n1 = s["rows"]
        ax.scatter([948, 949], [n1["948"]["ndr1"], n1["949"]["ndr1"]], color=READ_COLOR["NDR1"], s=18, zorder=3)
        ax.text(950.2, n1["948"]["ndr1"], f"948 {n1['948']['ndr1']:.0f}", fontsize=7, color=READ_COLOR["NDR1"], va="center")
        ax.text(950.2, n1["949"]["ndr1"] + 800, f"949 {n1['949']['ndr1']:.0f}", fontsize=7, color=READ_COLOR["NDR1"], va="bottom")
        ax.set_title(f"{name[-6:]}  {s['shutter']} {s['role']}", fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.set_xlim(947.5, 979.5)
    axes[0, 0].set_ylim(8_000, 52_000)
    axes[0, 0].legend(fontsize=8, frameon=False, loc="lower right")
    axes[0, 0].text(960, CEILING_ADU + 600, "~40 kADU", fontsize=8, color="0.35")
    for ax in axes[:, 0]:
        ax.set_ylabel("Median over X [ADU]")
    for ax in axes[1, :]:
        ax.set_xlabel("Detector Y")
    fig.suptitle("18×32 at X 1006–1023. Median of each row. Same ADU scale.", fontsize=11)
    fig.savefig(out / "figA_row_profiles.png", dpi=140)
    plt.close(fig)


def fig_b(ramps: dict[str, dict], out: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 4.6), constrained_layout=True)
    for name, s in ramps.items():
        ax.plot(
            s["ys"], s["profiles"]["NDR1"],
            color=KIND_COLOR[s["kind"]], ls=_style(s["shutter"]), lw=1.5,
            label=f"{s['kind']} {s['shutter']} {name[-6:]}",
        )
    ax.axhline(CEILING_ADU, color="0.45", ls=":", lw=0.8)
    ax.text(960, CEILING_ADU + 700, "~40 kADU", fontsize=8, color="0.35")
    ax.set_xlim(947.5, 979.5)
    ax.set_ylim(8_000, 48_000)
    ax.set_xlabel("Detector Y")
    ax.set_ylabel("NDR1 median over X [ADU]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.5, frameon=False, ncol=2, loc="lower right")
    ax.set_title("NDR1 only. Solid Open, dashed Closed. Colour is the window.")
    fig.savefig(out / "figB_ndr1_with_controls.png", dpi=140)
    plt.close(fig)


def fig_c(ramps: dict[str, dict], out: Path, dit_s: float) -> None:
    names = ["20261216111529", "20261216111619"]
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.2), sharey=True, constrained_layout=True)
    spans = (20, None)
    titles = ("First 20 NDR", "Full ramp")
    for ax, nshow, title in zip(axes, spans, titles):
        for name in names:
            s = ramps[name]
            n = s["n_ndr"] if nshow is None else min(nshow, s["n_ndr"])
            idx = np.arange(1, n + 1)
            ls = _style(s["shutter"])
            for key, color in (("948", ROW_COLOR[948]), ("949", ROW_COLOR[949]), ("950", ROW_COLOR[950]), ("955", ROW_COLOR[955]), ("median", ROW_COLOR["median"])):
                ax.plot(idx, s["series"][key][:n], color=color, ls=ls, lw=1.3,
                        label=f"{s['shutter']} Y={key}" if key != "median" else f"{s['shutter']} window median")
        ax.set_xlabel("NDR index")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        sec = ax.secondary_xaxis("top", functions=(lambda n: (n - 1) * dit_s, lambda t: t / dit_s + 1))
        sec.set_xlabel("Assumed time [s], (N−1)×log DIT")
    axes[0].set_ylabel("Median [ADU]")
    axes[0].legend(fontsize=6.5, frameon=False, ncol=2)
    fig.suptitle("Use ramps 111529 Open and 111619 Closed. Solid Open, dashed Closed.", fontsize=11)
    fig.savefig(out / "figC_row_time.png", dpi=140)
    plt.close(fig)


def fig_d(loaded: dict[str, dict], out: Path) -> None:
    """First 6 rows. Difference scale includes the +23 kADU jump."""
    names = ["20261216111529", "20261216111619"]
    zooms = []
    diffs = []
    for name in names:
        cube = loaded[name]["cube"]
        h = loaded[name]["header"]
        z1, z2 = cube[0, :6], cube[1, :6]
        zooms.append((z1, z2))
        diffs.append(z2 - z1)
    dmax = max(float(np.max(d)) for d in diffs)
    vmax = max(30_000.0, dmax)
    extent = (
        int(loaded[names[0]]["header"]["XSTART"]) - 0.5,
        int(loaded[names[0]]["header"]["XSTOP"]) + 0.5,
        948 + 6 - 0.5,
        948 - 0.5,
    )
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 6.4), constrained_layout=True)
    ndr_kw = dict(origin="upper", extent=extent, cmap="gray", vmin=12_000, vmax=48_000, interpolation="nearest")
    for row, name, (z1, z2), diff in zip(axes, names, zooms, diffs):
        meta = CATALOG[name]
        row[0].imshow(z1, **ndr_kw)
        row[1].imshow(z2, **ndr_kw)
        imd = row[2].imshow(diff, origin="upper", extent=extent, cmap="coolwarm",
                            vmin=-2_000, vmax=vmax, interpolation="nearest")
        row[0].set_ylabel(f"{name[-6:]} {meta['shutter']}\nY")
        for ax in row:
            ax.set_xlabel("X")
        row[0].set_title("NDR1" if row is axes[0] else "")
        row[1].set_title("NDR2" if row is axes[0] else "")
        row[2].set_title("NDR2 − NDR1" if row is axes[0] else "")
        for ax in row:
            ax.set_yticks([948, 950, 953])
    fig.colorbar(axes[0, 1].images[0], ax=axes[:, :2], fraction=0.03, pad=0.02).set_label("ADU")
    c2 = fig.colorbar(imd, ax=axes[:, 2], fraction=0.08, pad=0.04)
    c2.set_label("ADU")
    fig.suptitle(f"First 6 rows (Y=948 at the top). Difference scale to {vmax:.0f} ADU, so +23 kADU is inside it.", fontsize=10)
    fig.savefig(out / "figD_first6_images.png", dpi=140)
    plt.close(fig)


def fig_e(ramps: dict[str, dict], out: Path) -> None:
    opn = ramps["20261216111529"]
    clo = ramps["20261216111619"]
    ys = opn["ys"]
    fig, ax = plt.subplots(figsize=(8.2, 4.2), constrained_layout=True)
    for key, color in (("NDR1", READ_COLOR["NDR1"]), ("NDR2", READ_COLOR["NDR2"])):
        delta = np.asarray(opn["profiles"][key]) - np.asarray(clo["profiles"][key])
        ax.plot(ys, delta, color=color, lw=1.6, label=f"{key} Open − Closed")
    ax.axhline(0, color="0.5", lw=0.8)
    ax.axvline(948, color="0.7", ls=":", lw=0.8)
    d948 = opn["profiles"]["NDR1"][0] - clo["profiles"]["NDR1"][0]
    ax.annotate(f"Y=948 NDR1  {d948:+.0f} ADU", xy=(948, d948), xytext=(952, d948 + 400),
                fontsize=8, arrowprops=dict(arrowstyle="-", color="0.4"))
    ax.set_xlim(947.5, 979.5)
    ax.set_xlabel("Detector Y")
    ax.set_ylabel("Open − Closed row median [ADU]")
    ax.grid(True, alpha=0.3)
    ax.legend(frameon=False)
    ax.set_title("Use ramps 111529 − 111619. Row median over X.")
    fig.savefig(out / "figE_open_closed_rows.png", dpi=140)
    plt.close(fig)


def _public(summary: dict) -> dict:
    """JSON without the long per-NDR series duplicated beside profiles."""
    keep = dict(summary)
    keep.pop("series", None)
    return keep


def run(data_root: Path, folders: list[str], out_dir: Path, dit_s: float) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    loaded: dict[str, dict] = {}
    ramps: dict[str, dict] = {}
    for name in folders:
        if name not in CATALOG:
            raise SystemExit(f"unknown folder {name}; this script's catalog is the 16 Dec set")
        path = data_root / name
        raw = load_ramp(path)
        loaded[name] = raw
        summary = summarise(name, raw, dit_s)
        ys = np.asarray(summary["ys"])
        summary["series"] = _series(raw["cube"], ys)
        ramps[name] = summary
    fig_a(ramps, out_dir)
    fig_b(ramps, out_dir)
    fig_c(ramps, out_dir, dit_s)
    fig_d(loaded, out_dir)
    fig_e(ramps, out_dir)
    payload = {
        "dit_s_assumed": dit_s,
        "row_time_s_assumed": dit_s / N_ROWS,
        "frame_time_source": "log DIT; FITS FRMTIME=0 and EXPTIME=0; ACQTIME is on NDR1 only in this set",
        "units": "ADU after BZERO=32768; no channel-reference correction",
        "blob": {"x": list(BLOB_X), "y": list(BLOB_Y),
                 "deficit": "NDR1 median of rows outside Y 955–977, minus NDR1 median inside the box"},
        "folders": [_public(ramps[n]) for n in folders],
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, indent=2) + "\n")
    _print_table(ramps, folders)
    return payload


def _print_table(ramps: dict[str, dict], folders: list[str]) -> None:
    print(f"{'folder':<16} {'shut':<7} {'n':>4} {'R':>2}  "
          f"{'948 N1':>8} {'948 N2':>8} {'948 d':>8}  "
          f"{'949 N1':>8} {'949 d':>8}  {'950 N1':>8} {'950 d':>8}  "
          f"{'body N1':>8} {'body d':>8}  {'blob def':>8} {'blob d':>8}")
    for name in folders:
        s = ramps[name]
        b = s["blob"]
        print(f"{name:<16} {s['shutter']:<7} {s['n_ndr']:4d} {int(s['has_reset']):2d}  "
              f"{s['rows']['948']['ndr1']:8.0f} {s['rows']['948']['ndr2']:8.0f} {s['rows']['948']['jump']:+8.0f}  "
              f"{s['rows']['949']['ndr1']:8.0f} {s['rows']['949']['jump']:+8.0f}  "
              f"{s['rows']['950']['ndr1']:8.0f} {s['rows']['950']['jump']:+8.0f}  "
              f"{s['body_951_979']['ndr1']:8.0f} {s['body_951_979']['jump']:+8.0f}  "
              f"{b['deficit']:+8.0f} {b['jump']:+8.0f}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="16 Dec 2026 H2RG first-row profiles. Raw ADU, no channel reference.")
    parser.add_argument("--data-root", type=Path, required=True, help="Directory that contains the ramp folders")
    parser.add_argument("--folders", nargs="+", default=list(CATALOG), help="Folder names under the data root")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--dit", type=float, default=DEFAULT_DIT_S,
                        help="Log DIT in seconds, used only as the assumed frame time (default 0.01)")
    args = parser.parse_args(argv)
    run(args.data_root, args.folders, args.out_dir, args.dit)


if __name__ == "__main__":
    main()
