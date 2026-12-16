#!/usr/bin/env python3
"""Beam ON−OFF versus frame time for the 16 Dec 2026 centred windows.

Raw ADU after BZERO=32768. No channel-reference correction.
The cold-wheel column of the lab log is the shutter: Open (step 40) is
beam ON, Closed is beam OFF. ``ACQTYPE`` is not used.

``FRMTIME`` / ``EXPTIME`` in this set are 0, or ``FRMTIME=1`` on the full
frames (the same flag as the morning 1.48 s frames, not a measured
cadence). The frame time used for the plots is the log DIT. A pixel-time
estimate is recorded beside it. Drops are in the log; spacing is
(1 + drops) × DIT.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits

CX, CY = 985, 945
HALF = 10  # 21×21 centred on the beam
ANNULUS = (60.0, 100.0)
CHANNEL_EDGES = (896, 960, 1024, 1088)
FULL_FRAME_ESTIMATE_S = 1.48
WINDOW_PIXEL_TIME_S = 0.010  # 32×32
ACTIVE = (4, 2044)

# Log geometry the centred-window notes claim, checked against FITS.
EXPECTED = {
    "32": (969, 1000, 929, 960),
    "64": (953, 1016, 913, 976),
    "128": (921, 1048, 881, 1008),
    "256": (857, 1112, 817, 1072),
}
ALT_256 = (832, 1087, 817, 1072)


def parse_dit(text: str) -> float:
    """Log DIT uses a decimal comma (``0,01``, ``1,4``)."""
    return float(str(text).strip().replace(",", "."))


def pixel_time_estimate_s(nx: int, ny: int, full: bool) -> float:
    """Window time scales from 32×32 ≈ 10 ms. Full frame is the separate 1.48 s estimate."""
    if full:
        return FULL_FRAME_ESTIMATE_S
    return WINDOW_PIXEL_TIME_S * (int(nx) * int(ny)) / (32 * 32)


def spot_slices(x0: int, y0: int) -> tuple[slice, slice]:
    """Array slices of the 21×21 box. Inclusive detector limits, so the slice end is +1."""
    return (
        slice(CY - HALF - int(y0), CY + HALF + 1 - int(y0)),
        slice(CX - HALF - int(x0), CX + HALF + 1 - int(x0)),
    )


def box_median(image: np.ndarray, x0: int, y0: int) -> float:
    ys, xs = spot_slices(x0, y0)
    block = np.asarray(image, dtype=np.float64)[ys, xs]
    if block.shape != (2 * HALF + 1, 2 * HALF + 1):
        raise ValueError(f"spot box is {block.shape}, expected 21×21 (origin {x0},{y0}, image {image.shape})")
    return float(np.median(block))


def channel_in_spot() -> list[int]:
    lo, hi = CX - HALF, CX + HALF
    return [e for e in CHANNEL_EDGES if lo <= e <= hi]


def annulus_mask(ny: int, nx: int, x0: int, y0: int, full: bool) -> np.ndarray:
    """Pixels with radius in [60, 100] of the beam. Full frames stay in the active area.

    Channel columns (the edge and one pixel either side) are left out of the
    annulus so a column step is not the background.
    """
    yy, xx = np.mgrid[0:ny, 0:nx]
    x = xx + int(x0)
    y = yy + int(y0)
    r = np.hypot(x - CX, y - CY)
    mask = (r >= ANNULUS[0]) & (r <= ANNULUS[1])
    if full:
        mask &= (x >= ACTIVE[0]) & (x < ACTIVE[1]) & (y >= ACTIVE[0]) & (y < ACTIVE[1])
    for edge in CHANNEL_EDGES:
        mask &= np.abs(x - edge) > 1
    return mask


def clip_fraction(image: np.ndarray) -> dict:
    data = np.asarray(image)
    n = int(data.size)
    if n == 0:
        return {"n": 0, "frac0": float("nan"), "frac65535": float("nan")}
    return {
        "n": n,
        "frac0": float(np.mean(data <= 0)),
        "frac65535": float(np.mean(data >= 65535)),
    }


def load_log(path: Path) -> dict[str, dict]:
    with path.open(newline="") as handle:
        rows = list(csv.reader(handle))
    header = [cell.strip() for cell in rows[0]]
    out: dict[str, dict] = {}
    for row in rows[1:]:
        rec = {header[i]: (row[i].strip() if i < len(row) else "") for i in range(len(header))}
        frame = rec.get("Frame", "")
        if frame.isdigit():
            out[frame.zfill(6)] = rec
    return out


def wheel_state(cold: str) -> str:
    text = cold.strip().lower()
    if text.startswith("open"):
        return "ON"
    if text.startswith("clos"):
        return "OFF"
    return "ambiguous"


def _ndr_paths(folder: Path) -> list[Path]:
    paths = list(folder.glob("Frame_R0001_M0001_N*.fits"))
    if not paths:
        raise FileNotFoundError(f"no NDR FITS in {folder}")
    return sorted(paths, key=lambda p: int(p.stem.split("_N")[-1]))


def _read(path: Path) -> np.ndarray:
    header = fits.getheader(path)
    if int(header.get("BZERO", 0)) != 32768:
        raise ValueError(f"{path.name} BZERO={header.get('BZERO')}, expected 32768")
    return np.asarray(fits.getdata(path, memmap=False), dtype=np.float64)


def _crop(image: np.ndarray, x0: int, y0: int, radius: int = 120) -> np.ndarray:
    y_lo = max(0, CY - radius - y0)
    x_lo = max(0, CX - radius - x0)
    y_hi = min(image.shape[0], CY + radius + 1 - y0)
    x_hi = min(image.shape[1], CX + radius + 1 - x0)
    return np.asarray(image[y_lo:y_hi, x_lo:x_hi], dtype=np.float32)


def load_folder(folder: Path, cache: Path) -> dict:
    """Read one ramp, or reload the npz cache. Full frames keep a ±120 px crop, not the cube."""
    cache.mkdir(parents=True, exist_ok=True)
    npz_path = cache / f"{folder.name}.npz"
    if npz_path.is_file():
        with np.load(npz_path, allow_pickle=False) as cached:
            return {key: cached[key] for key in cached.files}

    paths = _ndr_paths(folder)
    header = fits.getheader(paths[0])
    if int(header.get("BZERO", 0)) != 32768:
        raise ValueError(f"{folder.name} BZERO={header.get('BZERO')}")
    ny, nx = int(header["NAXIS2"]), int(header["NAXIS1"])
    full = nx >= 2048 and ny >= 2048
    x0 = 0 if header.get("XSTART") in (None, "") else int(header["XSTART"])
    y0 = 0 if header.get("YSTART") in (None, "") else int(header["YSTART"])
    if full:
        x0, y0 = 0, 0
    later = fits.getheader(paths[1]) if len(paths) > 1 else fits.Header()
    reset_path = folder / "Frame_R0001_R0001.fits"
    amask = annulus_mask(ny, nx, x0, y0, full)

    spot = np.empty(len(paths), dtype=np.float64)
    back = np.full(len(paths), np.nan, dtype=np.float64)
    planes = [] if not full else None
    crops = {}
    clips = {}
    for index, path in enumerate(paths):
        image = _read(path)
        spot[index] = box_median(image, x0, y0)
        if int(amask.sum()) >= 200:
            back[index] = float(np.median(image[amask]))
        if not full:
            planes.append(image.astype(np.float32))
        if index in (0, 1, len(paths) - 1):
            label = {0: "ndr1", 1: "ndr2", len(paths) - 1: "last"}[index]
            clips[label] = clip_fraction(image)
            crops[label] = _crop(image, x0, y0) if full else image.astype(np.float32)
    reset = None
    reset_spot = np.nan
    reset_back = np.nan
    if reset_path.is_file():
        reset = _read(reset_path)
        clips["reset"] = clip_fraction(reset)
        reset_spot = box_median(reset, x0, y0)
        if int(amask.sum()) >= 200:
            reset_back = float(np.median(reset[amask]))
        crops["reset"] = _crop(reset, x0, y0) if full else reset.astype(np.float32)

    payload = {
        "spot": spot,
        "back": back,
        "x0": np.int32(x0),
        "y0": np.int32(y0),
        "nx": np.int32(nx),
        "ny": np.int32(ny),
        "full": np.int32(full),
        "n_annulus": np.int32(amask.sum()),
        "clocking": np.int32(header.get("CLOCKING", -1)),
        "ampreset": np.int32(header.get("AMPRESET", -1)),
        "glbreset": np.int32(header.get("GLBRESET", -1)),
        "nresets": np.int32(header.get("NRESETS", -1)),
        "frmtime": np.float64(header.get("FRMTIME") or 0),
        "exptime": np.float64(header.get("EXPTIME") or 0),
        "acqtime": np.array(str(header.get("ACQTIME") or "")),
        "acqtime_ndr2": np.array(str(later.get("ACQTIME") or "")),
        "has_reset": np.int32(reset is not None),
        "reset_spot": np.float64(reset_spot),
        "reset_back": np.float64(reset_back),
        "clip_json": np.array(json.dumps(clips)),
    }
    for label, crop in crops.items():
        payload[f"crop_{label}"] = crop
    if planes is not None:
        payload["cube"] = np.stack(planes, axis=0)
    np.savez_compressed(npz_path, **payload)
    with np.load(npz_path, allow_pickle=False) as cached:
        return {key: cached[key] for key in cached.files}


def _as_int(value) -> int:
    return int(np.asarray(value).reshape(-1)[0])


def _as_float(value) -> float:
    return float(np.asarray(value).reshape(-1)[0])


def _as_str(value) -> str:
    return str(np.asarray(value).reshape(-1)[0])


def geometry_note(nx: int, ny: int, x0: int, y0: int, x1: int, y1: int) -> str:
    if nx >= 2048:
        return "full frame, no XSTART/YSTART"
    if x0 == 969:
        exp = EXPECTED["32"]
    elif x0 == 953:
        exp = EXPECTED["64"]
    elif x0 == 921:
        exp = EXPECTED["128"]
    elif x0 in (857, 832):
        exp = EXPECTED["256"]
    else:
        return f"window {nx}×{ny} at ({x0}–{x1}, {y0}–{y1}) matches none of the expected origins"
    got = (x0, x1, y0, y1)
    notes = []
    if got != exp:
        notes.append(f"FITS ({x0}–{x1}, {y0}–{y1}) != expected ({exp[0]}–{exp[1]}, {exp[2]}–{exp[3]})")
    if x0 == 857 and got != ALT_256:
        notes.append("matches 857–1112, not the alternate 832–1087")
    if not notes:
        return "matches FITS expectation"
    return "; ".join(notes)


def summarise_folder(name: str, loaded: dict, log: dict) -> dict:
    frame = name[-6:]
    rec = log.get(frame)
    cold = rec.get("Cold wheel", "") if rec else ""
    state = wheel_state(cold) if rec else "ambiguous"
    dit = parse_dit(rec["DIT"]) if rec and rec.get("DIT") else float("nan")
    drops = int(rec["Drops"]) if rec and rec.get("Drops", "").isdigit() else 0
    nx, ny = _as_int(loaded["nx"]), _as_int(loaded["ny"])
    x0, y0 = _as_int(loaded["x0"]), _as_int(loaded["y0"])
    full = bool(_as_int(loaded["full"]))
    x1 = x0 + nx - 1
    y1 = y0 + ny - 1
    spot = np.asarray(loaded["spot"], dtype=np.float64)
    back = np.asarray(loaded["back"], dtype=np.float64)
    return {
        "folder": name,
        "frame": frame,
        "log": state,
        "cold": cold,
        "note": (rec or {}).get("Notes", ""),
        "dit_s": dit,
        "drops": drops,
        "spacing_s": dit * (1 + drops),
        "pixel_time_s": pixel_time_estimate_s(nx, ny, full),
        "nx": nx,
        "ny": ny,
        "x0": x0,
        "x1": x1,
        "y0": y0,
        "y1": y1,
        "full": full,
        "geometry": geometry_note(nx, ny, x0, y0, x1, y1),
        "clocking": _as_int(loaded["clocking"]),
        "ampreset": _as_int(loaded["ampreset"]),
        "glbreset": _as_int(loaded["glbreset"]),
        "nresets": _as_int(loaded["nresets"]),
        "frmtime": _as_float(loaded["frmtime"]),
        "exptime": _as_float(loaded["exptime"]),
        "acqtime": _as_str(loaded["acqtime"]),
        "acqtime_ndr2": _as_str(loaded["acqtime_ndr2"]),
        "n_ndr": int(spot.size),
        "has_reset": bool(_as_int(loaded["has_reset"])),
        "n_annulus": _as_int(loaded["n_annulus"]),
        "spot": spot,
        "back": back,
        "reset_spot": _as_float(loaded["reset_spot"]),
        "reset_back": _as_float(loaded["reset_back"]),
        "clip": json.loads(_as_str(loaded["clip_json"])),
        "channels_in_spot": channel_in_spot(),
    }


def size_key(row: dict) -> str:
    if row["full"]:
        return "2048×2048"
    return f"{row['nx']}×{row['ny']}"


def _mean_image(rows: list[dict], label: str) -> np.ndarray:
    return np.mean([np.asarray(row["_crops"][label], dtype=np.float64) for row in rows], axis=0)


def attach_crops(rows: list[dict], loaded_by_name: dict) -> None:
    for row in rows:
        loaded = loaded_by_name[row["folder"]]
        row["_crops"] = {
            label: loaded[key]
            for key, label in (
                ("crop_ndr1", "ndr1"),
                ("crop_ndr2", "ndr2"),
                ("crop_last", "last"),
                ("crop_reset", "reset"),
            )
            if key in loaded
        }


def radial_profile(image: np.ndarray, x0: int, y0: int, r_max: int = 80) -> tuple[np.ndarray, np.ndarray]:
    ny, nx = image.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    r = np.hypot((xx + x0) - CX, (yy + y0) - CY)
    centres = []
    values = []
    for radius in range(0, r_max + 1):
        mask = (r >= radius) & (r < radius + 1)
        if int(mask.sum()) < 8:
            continue
        centres.append(radius + 0.5)
        values.append(float(np.median(image[mask])))
    return np.asarray(centres), np.asarray(values)


def repeat_floor(rows: list[dict], key: str) -> float | None:
    """Largest absolute difference of the spot (or background) median between same-wheel frames."""
    if len(rows) < 2:
        return None
    values = [float(row[key][0]) if key != "reset_spot" else float(row["reset_spot"]) for row in rows]
    if key == "reset_spot":
        values = [float(row["reset_spot"]) for row in rows]
    else:
        values = [float(np.asarray(row[key])[0]) for row in rows]
    return float(max(values) - min(values))


def size_record(rows: list[dict]) -> dict:
    ons = [row for row in rows if row["log"] == "ON"]
    offs = [row for row in rows if row["log"] == "OFF"]
    if not ons or not offs:
        raise ValueError(f"{size_key(rows[0])} is missing ON or OFF")
    dit = rows[0]["dit_s"]

    def series_mean(group: list[dict], key: str) -> np.ndarray:
        return np.mean([np.asarray(row[key], dtype=np.float64) for row in group], axis=0)

    on_spot = series_mean(ons, "spot")
    off_spot = series_mean(offs, "spot")
    on_back = series_mean(ons, "back")
    off_back = series_mean(offs, "back")
    diff_spot = on_spot - off_spot
    diff_back = on_back - off_back
    sample = ons[0]
    on_img = _mean_image(ons, "ndr1")
    off_img = _mean_image(offs, "ndr1")
    # Crops of full frames are centred on the beam; window crops are the whole window.
    if sample["full"]:
        crop_x0 = CX - (on_img.shape[1] // 2)
        crop_y0 = CY - (on_img.shape[0] // 2)
    else:
        crop_x0, crop_y0 = sample["x0"], sample["y0"]

    def difference(label: str) -> np.ndarray:
        return _mean_image(ons, label) - _mean_image(offs, label)

    diff_img = difference("ndr1")
    diff_ndr2 = difference("ndr2")
    diff_last = difference("last")
    diff_reset = difference("reset") if sample["has_reset"] else None
    cds2_img = diff_ndr2 - diff_img
    cds_last_img = diff_last - diff_img
    radius, profile = radial_profile(diff_img, crop_x0, crop_y0, r_max=min(100, max(diff_img.shape) // 2))
    def annulus_value(image: np.ndarray) -> float | None:
        mask = annulus_mask(image.shape[0], image.shape[1], crop_x0, crop_y0, sample["full"])
        if int(mask.sum()) < 200:
            return None
        return float(np.median(image[mask]))

    ndr1_back = annulus_value(diff_img)
    have_back = ndr1_back is not None
    return {
        "size": size_key(sample),
        "dit_s": dit,
        "spacing_s": sample["spacing_s"],
        "pixel_time_s": sample["pixel_time_s"],
        "drops": sample["drops"],
        "n_on": len(ons),
        "n_off": len(offs),
        "on": [row["frame"] for row in ons],
        "off": [row["frame"] for row in offs],
        "geometry": sample["geometry"],
        "window": None if sample["full"] else [sample["x0"], sample["x1"], sample["y0"], sample["y1"]],
        "clocking": sample["clocking"],
        "n_annulus": sample["n_annulus"],
        "have_background": bool(have_back),
        "channels_in_spot": sample["channels_in_spot"],
        "ndr1_spot": box_median(diff_img, crop_x0, crop_y0),
        "cds2_spot": box_median(cds2_img, crop_x0, crop_y0),
        "cds_last_spot": box_median(cds_last_img, crop_x0, crop_y0),
        "reset_spot": box_median(diff_reset, crop_x0, crop_y0) if diff_reset is not None else float("nan"),
        "ndr1_back": ndr1_back,
        "cds2_back": annulus_value(cds2_img) if have_back else None,
        "cds_last_back": annulus_value(cds_last_img) if have_back else None,
        "reset_back": annulus_value(diff_reset) if have_back and diff_reset is not None else None,
        "repeat_on": repeat_floor(ons, "spot"),
        "repeat_off": repeat_floor(offs, "spot"),
        "diff_spot": diff_spot,
        "diff_back": diff_back,
        "on_spot": on_spot,
        "off_spot": off_spot,
        "on_back": on_back,
        "off_back": off_back,
        "diff_img": diff_img.astype(np.float32),
        "crop_x0": int(crop_x0),
        "crop_y0": int(crop_y0),
        "radial_r": radius,
        "radial": profile,
        "clip": {row["frame"]: row["clip"] for row in rows},
        "order": [row["frame"] + " " + row["log"] for row in rows],
    }


def _anchor_curves(times: np.ndarray, y0: float) -> tuple[np.ndarray, np.ndarray]:
    t0 = float(np.min(times))
    constant = np.full_like(times, y0, dtype=np.float64)
    proportional = y0 * (times / t0)
    return constant, proportional


def fig_vs_time(records: list[dict], out: Path) -> None:
    records = sorted(records, key=lambda row: row["dit_s"])
    times = np.array([row["dit_s"] for row in records], dtype=np.float64)
    y = np.array([row["ndr1_spot"] for row in records])
    y_err = np.array([
        max(row["repeat_on"] or 0.0, row["repeat_off"] or 0.0) for row in records
    ])
    grid = np.logspace(np.log10(times.min()) - 0.05, np.log10(times.max()) + 0.05, 40)
    constant, proportional = _anchor_curves(grid, float(y[0]))
    fig, ax = plt.subplots(figsize=(7.2, 4.4), constrained_layout=True)
    ax.plot(grid, constant, color="0.45", ls="--", lw=1.0, label=f"constant, anchored at {times[0]:.2f} s")
    ax.plot(grid, proportional, color="0.45", ls=":", lw=1.2, label="∝ DIT, same anchor")
    ax.errorbar(times, y, yerr=y_err, fmt="o", color="#1f4e79", ms=6, lw=1.0, capsize=3, label="ON−OFF NDR1, 21×21")
    for row, t, value in zip(records, times, y):
        ax.annotate(row["size"], (t, value), textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("Log DIT [s]")
    ax.set_ylabel("ON − OFF at (985, 945) [ADU]")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("NDR1 spot. Error bar is the larger same-wheel repeat.")
    fig.savefig(out / "fig1_ndr1_vs_dit.png", dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.4), constrained_layout=True)
    series = (
        ("cds2_spot", "#b00020", "ON−OFF of NDR2−NDR1"),
        ("cds_last_spot", "#1f4e79", "ON−OFF of last−first"),
    )
    for key, color, label in series:
        values = np.array([row[key] for row in records])
        const, prop = _anchor_curves(grid, float(values[0]))
        ax.plot(grid, const, color=color, ls="--", lw=0.9, alpha=0.8)
        ax.plot(grid, prop, color=color, ls=":", lw=1.0, alpha=0.8)
        ax.plot(times, values, "o", color=color, ms=6, label=label)
        for row, t, value in zip(records, times, values):
            ax.annotate(row["size"], (t, value), textcoords="offset points", xytext=(6, 4), fontsize=7, color=color)
    ax.set_xscale("log")
    ax.set_xlabel("Log DIT [s]")
    ax.set_ylabel("ON − OFF of CDS at the spot [ADU]")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("Dashed = constant, dotted = ∝ DIT, each anchored at the shortest DIT.")
    fig.savefig(out / "fig2_cds_vs_dit.png", dpi=140)
    plt.close(fig)


def fig_images(records: list[dict], out: Path) -> None:
    records = sorted(records, key=lambda row: row["dit_s"])
    fig = plt.figure(figsize=(10.2, 7.2), constrained_layout=True)
    grid = fig.add_gridspec(2, 3)
    for index, row in enumerate(records):
        ax = fig.add_subplot(grid[index // 3, index % 3])
        image = row["diff_img"]
        x0, y0 = row["crop_x0"], row["crop_y0"]
        extent = (x0 - 0.5, x0 + image.shape[1] - 0.5, y0 + image.shape[0] - 0.5, y0 - 0.5)
        finite = image[np.isfinite(image)]
        span = float(np.percentile(np.abs(finite), 98)) if finite.size else 1.0
        span = max(span, 200.0)
        ax.imshow(image, origin="upper", extent=extent, cmap="coolwarm", vmin=-span, vmax=span, interpolation="nearest")
        box = plt.Rectangle((CX - HALF - 0.5, CY - HALF - 0.5), 21, 21, fill=False, ec="k", lw=0.8)
        ax.add_patch(box)
        ax.plot(CX, CY, "+", color="k", ms=6, mew=0.8)
        ax.set_title(f"{row['size']}  {row['dit_s']:.2f} s\nspot {row['ndr1_spot']:+.0f} ADU", fontsize=9)
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
    ax = fig.add_subplot(grid[1, 2])
    for row in records:
        ax.plot(row["radial_r"], row["radial"], lw=1.4, label=f"{row['size']} {row['dit_s']:.2f}s")
    ax.axvline(10.5, color="0.5", ls=":", lw=0.8)
    ax.set_xlabel("Radius from (985, 945) [px]")
    ax.set_ylabel("ON−OFF NDR1 median [ADU]")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7, frameon=False)
    ax.set_title("Radial profile")
    fig.savefig(out / "fig3_onoff_images_radial.png", dpi=140)
    plt.close(fig)


def fig_series(records: list[dict], out: Path) -> None:
    records = sorted(records, key=lambda row: row["dit_s"])
    fig, axes = plt.subplots(1, len(records), figsize=(2.4 * len(records) + 1.4, 3.8), sharey=False, constrained_layout=True)
    if len(records) == 1:
        axes = [axes]
    for ax, row in zip(axes, records):
        n = min(20, row["on_spot"].size)
        idx = np.arange(1, n + 1)
        ax.plot(idx, row["on_spot"][:n], color="#8c4a12", lw=1.4, label="ON spot")
        ax.plot(idx, row["off_spot"][:n], color="#1d4e6e", lw=1.4, label="OFF spot")
        if row["have_background"]:
            ax.plot(idx, row["on_back"][:n], color="#8c4a12", lw=1.0, ls="--", label="ON annulus")
            ax.plot(idx, row["off_back"][:n], color="#1d4e6e", lw=1.0, ls="--", label="OFF annulus")
        ax.set_title(f"{row['size']}\n{row['dit_s']:.2f} s", fontsize=9)
        ax.set_xlabel("NDR")
        ax.grid(True, alpha=0.3)
    axes[0].set_ylabel("Median [ADU]")
    axes[-1].legend(fontsize=7, frameon=False, loc="best")
    fig.suptitle("First 20 NDR. Mean of the ON frames and of the OFF frames. Dashed = 60–100 px annulus.", fontsize=10)
    fig.savefig(out / "fig4_spot_time.png", dpi=140)
    plt.close(fig)


def _public(row: dict) -> dict:
    skip = {"spot", "back", "_crops", "diff_img", "diff_spot", "diff_back", "on_spot", "off_spot", "on_back", "off_back", "radial_r", "radial"}
    out = {}
    for key, value in row.items():
        if key in skip:
            continue
        if isinstance(value, np.ndarray):
            continue
        out[key] = value
    return out


def run(data_root: Path, folders: list[str], log_path: Path, out_dir: Path, cache: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    log = load_log(log_path)
    loaded = {name: load_folder(data_root / name, cache) for name in folders}
    rows = [summarise_folder(name, loaded[name], log) for name in folders]
    attach_crops(rows, loaded)
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(size_key(row), []).append(row)
    records = [size_record(group) for _, group in groups.items()]
    records.sort(key=lambda row: row["dit_s"])
    fig_vs_time(records, out_dir)
    fig_images(records, out_dir)
    fig_series(records, out_dir)
    payload = {
        "units": "ADU after BZERO=32768; no channel-reference correction",
        "frame_time": "log DIT. FITS FRMTIME is 0 on windows and 1 on full frames; EXPTIME is 0. ACQTIME is on NDR1 only.",
        "pixel_time": "32×32 = 10 ms scaled by npix, except full frame = 1.48 s",
        "beam": [CX, CY],
        "spot": "21×21",
        "channels_in_spot": channel_in_spot(),
        "folders": [_public(row) | {"spot_ndr1": float(row["spot"][0]), "spot_ndr2": float(row["spot"][1]), "spot_last": float(row["spot"][-1])} for row in rows],
        "sizes": [_public(row) for row in records],
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, indent=2) + "\n")
    _print(rows, records)
    return payload


def _print(rows: list[dict], records: list[dict]) -> None:
    print(f"{'frame':<8} {'wheel':<10} {'size':<10} {'dit':>6} {'est':>6} {'clk':>3} {'R':>2} {'n':>4} {'spot1':>8} geom")
    for row in rows:
        print(f"{row['frame']:<8} {row['log']:<10} {size_key(row):<10} {row['dit_s']:6.3f} {row['pixel_time_s']:6.3f} "
              f"{row['clocking']:3d} {int(row['has_reset']):2d} {row['n_ndr']:4d} {row['spot'][0]:8.1f}  {row['geometry']}")
    print("---")
    print(f"{'size':<12} {'dit':>6} {'N1':>8} {'CDS2':>8} {'CDSlast':>8} {'Rst':>8} {'N1bg':>8} {'repON':>7} {'repOFF':>7}")
    for row in records:
        bg = row["ndr1_back"]
        print(f"{row['size']:<12} {row['dit_s']:6.3f} {row['ndr1_spot']:8.1f} {row['cds2_spot']:8.1f} {row['cds_last_spot']:8.1f} "
              f"{row['reset_spot']:8.1f} {bg if bg is not None else float('nan'):8.1f} "
              f"{row['repeat_on'] if row['repeat_on'] is not None else float('nan'):7.1f} "
              f"{row['repeat_off'] if row['repeat_off'] is not None else float('nan'):7.1f}  {row['order']}")


def folders_after(data_root: Path, start: str) -> list[str]:
    names = sorted(path.name for path in data_root.iterdir() if path.is_dir() and path.name.startswith("20261216"))
    return [name for name in names if name > start]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="16 Dec beam ON−OFF versus DIT. Raw ADU, no channel reference.")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--folders", nargs="*", default=None, help="Folder names. Default: everything after --start-folder.")
    parser.add_argument("--start-folder", default="20261216112826")
    parser.add_argument("--log-csv", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, default=None, help="npz cache. Default: <out-dir>/cache")
    args = parser.parse_args(argv)
    chosen = args.folders or folders_after(args.data_root, args.start_folder)
    cache = args.cache_dir or (args.out_dir / "cache")
    run(args.data_root, chosen, args.log_csv, args.out_dir, cache)


if __name__ == "__main__":
    main()
