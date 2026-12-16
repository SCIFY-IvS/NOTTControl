#!/usr/bin/env python3
"""Survey of detector row 948 versus the first rows read, 16 Dec 2026.

Raw ADU after BZERO=32768. No channel-reference correction. The cold-wheel
column of the lab log is the shutter: Open (step 40) is beam ON, Closed is
beam OFF. ACQTYPE is not used.

The cache stores per-NDR row medians, not the pixel cube. Two medians are
kept: every column, and the same row with detector columns X=1022–1026
removed when those columns fall inside the window.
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

EDGE_X = (1022, 1026)  # inclusive
DARK_ADU = 2000.0
STEP_JUMP = 2000.0
STEP_FLAT = 200.0
RAMP_R2 = 0.5
RAMP_FACTOR = 5.0
MIN_RAMP_POINTS = 4  # samples in N≥2; two points have r² = 1 by construction
BULK_FROM_R = 8
FLAG_R = (0, 1, 2, 3)
FLAG_Y = tuple(range(946, 953))
HEAT_Y = tuple(range(940, 981))
CACHE_VERSION = 1
ASSUMED_DIT_S = 0.01  # only when the folder is absent from the log


def parse_dit(text: str) -> float:
    """Log DIT uses a decimal comma (``0,01``, ``1,48``)."""
    return float(str(text).strip().replace(",", "."))


def fits_time_unusable(frmtime: float, exptime: float) -> bool:
    """FRMTIME 0 or 1 with EXPTIME 0 is not a measured cadence.

    FRMTIME=1 on the full frames is the same card as the morning frames whose
    log DIT is 1.48 s, so the value 1 is not 1.0 s.
    """
    return float(exptime) == 0.0 and float(frmtime) in (0.0, 1.0)


def frame_time(frmtime: float, exptime: float, log_dit: float | None, drops: int) -> tuple[float | None, str]:
    """Return (spacing in seconds, source). Spacing is (1 + drops) × the chosen time."""
    if fits_time_unusable(frmtime, exptime):
        if log_dit is None:
            spacing = (1 + drops) * ASSUMED_DIT_S
            return spacing, (
                f"assumed {ASSUMED_DIT_S:.2f} s (not in the log; FRMTIME={frmtime:g}, EXPTIME={exptime:g})"
            )
        spacing = (1 + int(drops)) * float(log_dit)
        return spacing, f"log DIT {log_dit:g} s (FRMTIME={frmtime:g}, EXPTIME={exptime:g}, drops={drops})"
    return float(frmtime) * (1 + int(drops)), f"FITS FRMTIME={frmtime:g} s"


def keep_columns(x0: int, nx: int) -> np.ndarray | None:
    """Boolean mask of columns to keep. None when X=1022–1026 is outside the window."""
    cols = np.arange(int(x0), int(x0) + int(nx))
    drop = (cols >= EDGE_X[0]) & (cols <= EDGE_X[1])
    if not np.any(drop):
        return None
    keep = ~drop
    if not np.any(keep):
        return None
    return keep


def row_medians(image: np.ndarray, keep: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    data = np.asarray(image, dtype=np.float64)
    full = np.median(data, axis=1)
    if keep is None:
        return full, full.copy()
    return full, np.median(data[:, keep], axis=1)


def bulk_value(ndr1: np.ndarray) -> float:
    """Median of NDR1 row medians at window-relative rows r ≥ 8."""
    if ndr1.shape[0] <= BULK_FROM_R:
        return float("nan")
    return float(np.median(ndr1[BULK_FROM_R:]))


def repeat_noise(series: np.ndarray) -> float:
    """Robust per-read noise from consecutive differences, MAD / sqrt(2)."""
    values = np.asarray(series, dtype=np.float64)
    if values.size < 3:
        return float("nan")
    diff = np.diff(values)
    mad = np.median(np.abs(diff - np.median(diff)))
    return float(1.4826 * mad / np.sqrt(2.0))


def linear_fit(time_s: np.ndarray, values: np.ndarray) -> tuple[float, float, float, float]:
    """Slope [ADU/s], intercept, r², residual rms. A constant series has r² = 0."""
    t = np.asarray(time_s, dtype=np.float64)
    y = np.asarray(values, dtype=np.float64)
    if y.size < 2 or np.allclose(y, y[0]):
        return 0.0, float(y[0]) if y.size else float("nan"), 0.0, 0.0
    slope, intercept = np.polyfit(t, y, 1)
    pred = slope * t + intercept
    resid = y - pred
    ss_res = float(np.sum(resid**2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return float(slope), float(intercept), float(r2), float(np.sqrt(np.mean(resid**2)))


def classify(ndr1: float, ndr2: float, last: float, r2: float, noise: float, bulk: float, n_fit: int) -> list[str]:
    """DARK, STEP, and RAMP are independent. Empty means none."""
    flags: list[str] = []
    if np.isfinite(bulk) and ndr1 < bulk - DARK_ADU:
        flags.append("DARK")
    if np.isfinite(ndr2) and (ndr2 - ndr1) > STEP_JUMP and abs(last - ndr2) < STEP_FLAT:
        flags.append("STEP")
    if (
        n_fit >= MIN_RAMP_POINTS
        and np.isfinite(r2)
        and np.isfinite(noise)
        and r2 > RAMP_R2
        and (last - ndr2) > RAMP_FACTOR * noise
    ):
        flags.append("RAMP")
    return flags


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


def wheel_state(text: str) -> str:
    name = text.strip().lower()
    if name == "open":
        return "ON"
    if name == "closed":
        return "OFF"
    return "ambiguous"


def _ndr_paths(folder: Path) -> list[Path]:
    paths = [p for p in folder.glob("Frame_*_M*_N*.fits")]
    return sorted(paths, key=lambda p: int(p.stem.split("_N")[-1]))


def _read(path: Path) -> tuple[np.ndarray, fits.Header]:
    with fits.open(path, memmap=False) as hdul:
        return np.asarray(hdul[0].data, dtype=np.float64), hdul[0].header


def load_folder(folder: Path, cache: Path) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    npz_path = cache / f"{folder.name}.npz"
    if npz_path.is_file():
        with np.load(npz_path, allow_pickle=False) as cached:
            if int(cached["version"]) == CACHE_VERSION:
                return {key: cached[key] for key in cached.files}

    paths = _ndr_paths(folder)
    reset_path = folder / "Frame_R0001_R0001.fits"
    header_path = paths[0] if paths else reset_path
    if not header_path.is_file():
        raise FileNotFoundError(folder)
    _, header = _read(header_path)
    if int(header.get("BZERO", 0)) != 32768:
        raise ValueError(f"{folder.name} BZERO={header.get('BZERO')}")
    ny, nx = int(header["NAXIS2"]), int(header["NAXIS1"])
    full = nx >= 2048 and ny >= 2048
    if full or header.get("XSTART") in (None, ""):
        x0, y0 = 0, 0
        x1, y1 = nx - 1, ny - 1
    else:
        x0, y0 = int(header["XSTART"]), int(header["YSTART"])
        x1 = int(header.get("XSTOP", x0 + nx - 1))
        y1 = int(header.get("YSTOP", y0 + ny - 1))
    keep = keep_columns(x0, nx)
    med = np.empty((len(paths), ny), dtype=np.float32)
    med_nox = np.empty((len(paths), ny), dtype=np.float32)
    for index, path in enumerate(paths):
        image, _ = _read(path)
        full_row, nox = row_medians(image, keep)
        med[index] = full_row
        med_nox[index] = nox
    reset = np.full(ny, np.nan, dtype=np.float32)
    reset_nox = np.full(ny, np.nan, dtype=np.float32)
    has_reset = reset_path.is_file()
    if has_reset:
        image, _ = _read(reset_path)
        reset[:], reset_nox[:] = row_medians(image, keep)
    payload = {
        "version": np.int32(CACHE_VERSION),
        "med": med,
        "med_nox": med_nox,
        "reset": reset,
        "reset_nox": reset_nox,
        "x0": np.int32(x0),
        "x1": np.int32(x1),
        "y0": np.int32(y0),
        "y1": np.int32(y1),
        "nx": np.int32(nx),
        "ny": np.int32(ny),
        "full": np.int32(full),
        "excluded_edge": np.int32(keep is not None),
        "clocking": np.int32(header.get("CLOCKING", -1)),
        "ampreset": np.int32(header.get("AMPRESET", -1)),
        "glbreset": np.int32(header.get("GLBRESET", -1)),
        "nresets": np.int32(header.get("NRESETS", -1)),
        "frmtime": np.float64(header.get("FRMTIME") or 0),
        "exptime": np.float64(header.get("EXPTIME") or 0),
        "frmmode": np.int32(header.get("FRMMODE", -1)),
        "asicgain": np.int32(header.get("ASICGAIN", -1)),
        "has_reset": np.int32(has_reset),
    }
    np.savez_compressed(npz_path, **payload)
    with np.load(npz_path, allow_pickle=False) as cached:
        return {key: cached[key] for key in cached.files}


def _i(value) -> int:
    return int(np.asarray(value).reshape(-1)[0])


def _f(value) -> float:
    return float(np.asarray(value).reshape(-1)[0])


def _series(loaded: dict) -> np.ndarray:
    """Primary row medians: edge columns removed when they are in the window."""
    if _i(loaded["excluded_edge"]):
        return np.asarray(loaded["med_nox"], dtype=np.float64)
    return np.asarray(loaded["med"], dtype=np.float64)


def _reset(loaded: dict) -> np.ndarray:
    if _i(loaded["excluded_edge"]):
        return np.asarray(loaded["reset_nox"], dtype=np.float64)
    return np.asarray(loaded["reset"], dtype=np.float64)


def row_metrics(series: np.ndarray, reset_row: float, r: int, y: int, bulk: float, spacing: float) -> dict:
    n = int(series.shape[0]) if series.ndim == 2 else 0
    if n == 0:
        return {"r": r, "y": y, "n": 0, "flags": [], "label": "no NDR"}
    ndr1 = float(series[0, r])
    ndr2 = float(series[1, r]) if n >= 2 else float("nan")
    last = float(series[-1, r])
    fit = series[1:, r] if n >= 2 else np.array([])
    if spacing and fit.size >= 2:
        time_s = spacing * np.arange(1, fit.size + 1)
        slope, intercept, r2, rms = linear_fit(time_s, fit)
    else:
        slope = intercept = r2 = rms = float("nan")
    noise = repeat_noise(fit)
    flags = classify(ndr1, ndr2, last, r2, noise, bulk, int(fit.size))
    step = ndr2 - ndr1 if n >= 2 else float("nan")
    after = last - ndr2 if n >= 2 else float("nan")
    return {
        "r": r,
        "y": y,
        "n": n,
        "ndr1": ndr1,
        "ndr2": ndr2,
        "last": last,
        "step": step,
        "after": after,
        "slope": slope,
        "r2": r2,
        "rms": rms,
        "noise": noise,
        "reset": None if not np.isfinite(reset_row) else float(reset_row),
        "flags": flags,
        "label": "+".join(flags) if flags else "none",
        "deficit": (bulk - ndr1) if np.isfinite(bulk) else float("nan"),
    }


def summarise(name: str, loaded: dict, log: dict[str, dict]) -> dict:
    frame = name[-6:]
    rec = log.get(frame)
    state = wheel_state(rec.get("Cold wheel", "")) if rec else "not in log"
    log_dit = parse_dit(rec["DIT"]) if rec and rec.get("DIT") else None
    drops = int(rec["Drops"]) if rec and str(rec.get("Drops", "")).isdigit() else 0
    reads = rec.get("Reads", "") if rec else ""
    spacing, time_source = frame_time(_f(loaded["frmtime"]), _f(loaded["exptime"]), log_dit, drops)
    if rec is None:
        time_source = time_source  # already says assumed
    series = _series(loaded)
    raw = np.asarray(loaded["med"], dtype=np.float64)
    y0 = _i(loaded["y0"])
    ny = _i(loaded["ny"])
    bulk = bulk_value(series[0]) if series.shape[0] else float("nan")
    bulk_raw = bulk_value(raw[0]) if raw.shape[0] else float("nan")
    reset = _reset(loaded)
    rows = []
    wanted = set(FLAG_R)
    for y in FLAG_Y:
        r = y - y0
        if 0 <= r < ny:
            wanted.add(r)
    for r in sorted(wanted):
        y = y0 + r
        reset_row = float(reset[r]) if reset.shape[0] == ny else float("nan")
        metrics = row_metrics(series, reset_row, r, y, bulk, spacing)
        raw_m = row_metrics(raw, float("nan"), r, y, bulk_raw, spacing)
        metrics["label_all_columns"] = raw_m["label"]
        metrics["ndr1_all_columns"] = raw_m.get("ndr1")
        rows.append(metrics)
    contains_948 = _i(loaded["y0"]) <= 948 <= _i(loaded["y1"])
    return {
        "folder": name,
        "frame": frame,
        "time": f"{frame[0:2]}:{frame[2:4]}:{frame[4:6]}",
        "wheel": state,
        "note": (rec or {}).get("Notes", ""),
        "reads_log": reads,
        "bias": (rec or {}).get("BS", "not in log"),
        "dit_log": log_dit,
        "drops": drops,
        "spacing_s": spacing,
        "time_source": time_source,
        "assumed_time": rec is None,
        "x0": _i(loaded["x0"]),
        "x1": _i(loaded["x1"]),
        "y0": y0,
        "y1": _i(loaded["y1"]),
        "nx": _i(loaded["nx"]),
        "ny": ny,
        "full": bool(_i(loaded["full"])),
        "clocking": _i(loaded["clocking"]),
        "ampreset": _i(loaded["ampreset"]),
        "glbreset": _i(loaded["glbreset"]),
        "nresets": _i(loaded["nresets"]),
        "frmmode": _i(loaded["frmmode"]),
        "asicgain": _i(loaded["asicgain"]),
        "frmtime": _f(loaded["frmtime"]),
        "exptime": _f(loaded["exptime"]),
        "n_ndr": int(series.shape[0]),
        "has_reset": bool(_i(loaded["has_reset"])),
        "excluded_edge": bool(_i(loaded["excluded_edge"])),
        "bulk": bulk,
        "contains_948": contains_948,
        "ystart_is_948": y0 == 948 and not bool(_i(loaded["full"])),
        "rows": rows,
        "ndr1": series[0] if series.shape[0] else np.array([]),
        "series": series,
    }


def include(row: dict) -> bool:
    """Windows that contain Y=948, windows that do not start at 948, and full frames."""
    if row["full"]:
        return True
    if row["contains_948"]:
        return True
    if row["y0"] != 948:
        return True
    return False


def group_name(row: dict) -> str:
    if row["full"]:
        return "full frame"
    if row["y0"] == 916:
        return "CLK 0, starts at Y=916"
    if row["y0"] == 948 and row["clocking"] == 0 and row["has_reset"]:
        return "CLK 0, starts at Y=948, reset saved"
    if row["y0"] == 948 and row["clocking"] == 1 and row["has_reset"]:
        return "CLK 1, starts at Y=948, reset saved"
    if row["y0"] == 948 and row["clocking"] == 1 and not row["has_reset"]:
        if row["nx"] <= 16:
            return "CLK 1, starts at Y=948, width ≤16, no reset"
        return "CLK 1, starts at Y=948, width ≥18, no reset"
    if row["y0"] != 948:
        return "CLK 0, starts after the reference, Y=948 inside"
    return "other"


def _jsonable(value, drop_arrays: bool = False):
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if drop_arrays and isinstance(item, np.ndarray):
                continue
            out[key] = _jsonable(item, drop_arrays=drop_arrays)
        return out
    if isinstance(value, list):
        return [_jsonable(item, drop_arrays=drop_arrays) for item in value]
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return None if not np.isfinite(number) else number
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    return value


def _at(row: dict, r: int | None = None, y: int | None = None) -> dict | None:
    for item in row["rows"]:
        if r is not None and item["r"] == r:
            return item
        if y is not None and item["y"] == y:
            return item
    return None


def fig_heatmaps(rows: list[dict], out: Path) -> None:
    windows = [row for row in rows if not row["full"] and row["n_ndr"] > 0 and row["ny"] >= 9]
    windows.sort(key=lambda row: (row["y0"], row["frame"]))
    n_show = 32
    grid = np.full((n_show, len(windows)), np.nan)
    for col, row in enumerate(windows):
        values = row["ndr1"][:n_show] - row["bulk"]
        grid[: values.size, col] = values
    fig, ax = plt.subplots(figsize=(14, 5.2))
    image = ax.imshow(grid, aspect="auto", origin="upper", cmap="coolwarm", vmin=-25000, vmax=5000, interpolation="nearest")
    ax.set_yticks(range(0, n_show, 2))
    ax.set_ylabel("Window-relative row r (0 is the first row read)")
    ax.set_xticks(range(len(windows)))
    ax.set_xticklabels(
        [f"{row['frame']}\nY{row['y0']}\nC{row['clocking']}" for row in windows],
        fontsize=5,
        rotation=90,
    )
    ax.set_title("NDR1 − bulk [ADU], first 32 rows read")
    fig.colorbar(image, ax=ax, fraction=0.02, pad=0.01, label="ADU")
    fig.tight_layout()
    fig.savefig(out / "fig1_heatmap_relative_row.png", dpi=140)
    plt.close(fig)

    det = [row for row in rows if row["n_ndr"] > 0]
    det.sort(key=lambda row: (row["y0"], row["frame"]))
    grid_y = np.full((len(HEAT_Y), len(det)), np.nan)
    for col, row in enumerate(det):
        for i, y in enumerate(HEAT_Y):
            r = y - row["y0"]
            if 0 <= r < row["ndr1"].size:
                grid_y[i, col] = row["ndr1"][r] - row["bulk"]
    fig, ax = plt.subplots(figsize=(14, 5.2))
    image = ax.imshow(
        grid_y,
        aspect="auto",
        origin="lower",
        cmap="coolwarm",
        vmin=-25000,
        vmax=5000,
        interpolation="nearest",
        extent=(-0.5, len(det) - 0.5, HEAT_Y[0] - 0.5, HEAT_Y[-1] + 0.5),
    )
    ax.axhline(948, color="k", lw=0.6, ls="--")
    ax.set_ylabel("Detector Y")
    ax.set_xticks(range(len(det)))
    ax.set_xticklabels(
        [f"{row['frame']}\n{'FF' if row['full'] else 'Y'+str(row['y0'])}" for row in det],
        fontsize=5,
        rotation=90,
    )
    ax.set_title("NDR1 − bulk [ADU] at detector Y 940–980. Dashed line is Y=948.")
    fig.colorbar(image, ax=ax, fraction=0.02, pad=0.01, label="ADU")
    fig.tight_layout()
    fig.savefig(out / "fig2_heatmap_detector_y.png", dpi=140)
    plt.close(fig)


def fig_profiles(rows: list[dict], out: Path) -> None:
    groups: dict[str, list[dict]] = {}
    for row in rows:
        if row["n_ndr"] == 0:
            continue
        groups.setdefault(group_name(row), []).append(row)
    names = list(groups)
    fig, axes = plt.subplots(3, 3, figsize=(12, 9), sharey=True)
    for ax, name in zip(axes.ravel(), names):
        for row in groups[name]:
            r = np.arange(min(16, row["ndr1"].size))
            style = "-" if row["wheel"] == "ON" else "--" if row["wheel"] == "OFF" else ":"
            ax.plot(r, row["ndr1"][: r.size], style, color="C0" if row["clocking"] == 0 else "C3", lw=0.9, alpha=0.8)
        ax.set_title(name, fontsize=8)
        ax.set_xlabel("r")
        ax.grid(True, alpha=0.3)
    for ax in axes.ravel()[len(names) :]:
        ax.axis("off")
    for ax in axes[:, 0]:
        ax.set_ylabel("NDR1 median [ADU]")
    fig.suptitle("First 16 rows read. Solid = ON, dashed = OFF, dotted = wheel not in the log. Blue = CLK 0, red = CLK 1.")
    fig.tight_layout()
    fig.savefig(out / "fig3_row_profiles.png", dpi=140)
    plt.close(fig)


def fig_timeseries(rows: list[dict], out: Path) -> None:
    chosen = []
    for row in rows:
        r0 = _at(row, r=0)
        if r0 and any(flag in r0["flags"] for flag in ("DARK", "STEP", "RAMP")) and row["n_ndr"] >= 2:
            if "RAMP" in r0["flags"] and "DARK" not in r0["flags"] and "STEP" not in r0["flags"]:
                if not np.isfinite(r0["after"]) or r0["after"] < STEP_FLAT:
                    continue
            chosen.append(row)
    if not chosen:
        return
    ncol = 6
    nrow = int(np.ceil(len(chosen) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(14, 2.1 * nrow), sharey=True, squeeze=False)
    for ax, row in zip(axes.ravel(), chosen):
        n = min(40, row["series"].shape[0])
        index = np.arange(1, n + 1)
        for r, color in ((0, "C3"), (1, "C1"), (2, "C0")):
            if r < row["series"].shape[1]:
                ax.plot(index, row["series"][:n, r], color=color, lw=0.9, label=f"r{r}" if ax is axes.ravel()[0] else None)
        if row["ny"] > BULK_FROM_R:
            ax.plot(index, row["series"][:n, BULK_FROM_R], color="0.4", lw=0.7, ls="--")
        ax.set_title(f"{row['frame']} {row['wheel']} {row['nx']}×{row['ny']}", fontsize=7)
        ax.grid(True, alpha=0.3)
    for ax in axes.ravel()[len(chosen) :]:
        ax.axis("off")
    axes.ravel()[0].legend(fontsize=6, loc="best")
    fig.suptitle("Flagged folders, first 40 NDR. Red r=0, orange r=1, blue r=2, dashed r=8.")
    fig.tight_layout()
    fig.savefig(out / "fig4_timeseries_flagged.png", dpi=130)
    plt.close(fig)


def fig_amplitude(rows: list[dict], out: Path) -> None:
    usable = [row for row in rows if row["n_ndr"] >= 1 and np.isfinite(row["bulk"])]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    for row in usable:
        r0 = _at(row, r=0)
        y948 = _at(row, y=948)
        color = "C3" if row["clocking"] == 1 else "C0"
        marker = "o" if row["wheel"] == "ON" else "s" if row["wheel"] == "OFF" else "x"
        if r0:
            axes[0].scatter(row["y0"], r0["deficit"], c=color, marker=marker, s=28)
        if y948:
            axes[1].scatter(row["spacing_s"], y948["deficit"], c=color, marker=marker, s=28)
    axes[0].axhline(DARK_ADU, color="0.4", ls="--", lw=0.7)
    axes[1].axhline(DARK_ADU, color="0.4", ls="--", lw=0.7)
    axes[0].set_xlabel("YSTART (0 for a full frame)")
    axes[1].set_xlabel("Frame time used [s]")
    axes[0].set_ylabel("Bulk − NDR1 at r=0 [ADU]")
    axes[1].set_ylabel("Bulk − NDR1 at detector Y=948 [ADU]")
    axes[0].set_title("First row read")
    axes[1].set_title("Detector row 948")
    for ax in axes:
        ax.grid(True, alpha=0.3)
    fig.suptitle("Blue = CLOCKING 0, red = CLOCKING 1. Circle = ON, square = OFF, cross = wheel not in the log. Dashed = 2 kADU.")
    fig.tight_layout()
    fig.savefig(out / "fig5_amplitude_vs_config.png", dpi=140)
    plt.close(fig)


def exp_fit(time_s: np.ndarray, values: np.ndarray) -> dict:
    """Ceiling plus exponential, y = c + A exp(-(t-t0)/tau)."""
    from scipy.optimize import curve_fit

    t = np.asarray(time_s, dtype=np.float64)
    y = np.asarray(values, dtype=np.float64)
    t0 = float(t[0])

    def model(tt, c, amp, tau):
        return c + amp * np.exp(-(tt - t0) / tau)

    try:
        p0 = [float(y[-1]), float(y[0] - y[-1]), max(float(t[-1] - t[0]) / 3.0, 1e-3)]
        coeff, _ = curve_fit(
            model,
            t,
            y,
            p0=p0,
            bounds=([-1e5, -1e5, 1e-4], [1e5, 1e5, 1e5]),
            maxfev=5000,
        )
    except Exception as exc:  # noqa: BLE001 — a failed fit is a result, not a crash
        return {"ok": False, "error": str(exc)}
    pred = model(t, *coeff)
    rms = float(np.sqrt(np.mean((y - pred) ** 2)))
    return {"ok": True, "c": float(coeff[0]), "A": float(coeff[1]), "tau_s": float(coeff[2]), "rms": rms}


def fit_interesting(rows: list[dict]) -> list[dict]:
    """Linear and exponential fits on N≥2 for STEP/RAMP rows at r=0 and at Y=948."""
    found = []
    for row in rows:
        if row["n_ndr"] < 5 or not row["spacing_s"]:
            continue
        for item in row["rows"]:
            if item["r"] not in (0, 1) and item["y"] != 948:
                continue
            if not any(flag in item["flags"] for flag in ("STEP", "RAMP")):
                continue
            if "RAMP" in item["flags"] and item.get("after", 0) < STEP_FLAT and "STEP" not in item["flags"] and "DARK" not in item["flags"]:
                continue
            series = row["series"][1:, item["r"]]
            time_s = row["spacing_s"] * np.arange(1, series.size + 1)
            slope, intercept, r2, rms = linear_fit(time_s, series)
            exponential = exp_fit(time_s, series)
            found.append(
                {
                    "frame": row["frame"],
                    "wheel": row["wheel"],
                    "r": item["r"],
                    "y": item["y"],
                    "label": item["label"],
                    "step": item["step"],
                    "after": item["after"],
                    "slope_adu_s": slope,
                    "r2": r2,
                    "rms_lin": rms,
                    "exp": exponential,
                    "assumed_time": row["assumed_time"],
                }
            )
    return found


def pairs(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        if row["wheel"] not in ("ON", "OFF") or row["n_ndr"] < 2:
            continue
        key = (
            row["clocking"],
            row["ampreset"],
            row["glbreset"],
            row["nresets"],
            row["x0"],
            row["x1"],
            row["y0"],
            row["y1"],
            None if row["dit_log"] is None else round(row["dit_log"], 3),
            row["has_reset"],
        )
        groups.setdefault(key, []).append(row)
    out = []
    for key, group in groups.items():
        ons = [row for row in group if row["wheel"] == "ON"]
        offs = [row for row in group if row["wheel"] == "OFF"]
        if not ons or not offs:
            continue

        def mean_field(members: list[dict], r: int, field: str) -> float:
            vals = []
            for row in members:
                item = _at(row, r=r)
                if item and field in item and item[field] is not None and np.isfinite(item[field]):
                    vals.append(item[field])
            return float(np.mean(vals)) if vals else float("nan")

        out.append(
            {
                "window": f"{key[4]}–{key[5]} × {key[6]}–{key[7]}",
                "clocking": key[0],
                "dit": key[8],
                "reset": key[9],
                "n_on": len(ons),
                "n_off": len(offs),
                "r0_deficit_on": mean_field(ons, 0, "deficit"),
                "r0_deficit_off": mean_field(offs, 0, "deficit"),
                "r0_step_on": mean_field(ons, 0, "step"),
                "r0_step_off": mean_field(offs, 0, "step"),
                "r0_label_on": _at(ons[0], r=0)["label"] if _at(ons[0], r=0) else "",
                "r0_label_off": _at(offs[0], r=0)["label"] if _at(offs[0], r=0) else "",
            }
        )
    return out


def run(data_root: Path, date: str, log_csv: Path, out_dir: Path, cache: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    log = load_log(log_csv)
    folders = sorted(p for p in data_root.iterdir() if p.is_dir() and p.name.startswith(date))
    loaded = [(folder.name, load_folder(folder, cache)) for folder in folders]
    rows = [summarise(name, data, log) for name, data in loaded]
    rows = [row for row in rows if include(row)]
    print(
        f"{'frame':8} {'wheel':10} {'win':14} {'Y0':5} {'CLK':3} {'R':1} {'n':7} {'bulk':7} "
        f"{'r0 N1':7} {'r0 step':7} {'r0':12} {'Y948':12} time"
    )
    for row in rows:
        r0 = _at(row, r=0) or {}
        y948 = _at(row, y=948) or {}
        win = "full" if row["full"] else f"{row['nx']}×{row['ny']}"
        print(
            f"{row['frame']:8} {row['wheel']:10} {win:14} {row['y0']:5} {row['clocking']:3} "
            f"{int(row['has_reset'])} {row['n_ndr']:3}/{str(row['reads_log'] or '-'):3} "
            f"{row['bulk']:7.0f} {r0.get('ndr1', float('nan')):7.0f} {r0.get('step', float('nan')):7.0f} "
            f"{r0.get('label', ''):12} {y948.get('label', 'outside'):12} {row['time_source']}"
        )
    print("--- pairs ---")
    paired = pairs(rows)
    for item in paired:
        print(
            f"CLK{item['clocking']} {item['window']} dit={item['dit']} R={int(item['reset'])} "
            f"ON/OFF {item['n_on']}/{item['n_off']} "
            f"deficit {item['r0_deficit_on']:.0f}/{item['r0_deficit_off']:.0f} "
            f"step {item['r0_step_on']:.0f}/{item['r0_step_off']:.0f} "
            f"{item['r0_label_on']} / {item['r0_label_off']}"
        )
    fits_out = fit_interesting(rows)
    print("--- fits", len(fits_out))
    fig_heatmaps(rows, out_dir)
    fig_profiles(rows, out_dir)
    fig_timeseries(rows, out_dir)
    fig_amplitude(rows, out_dir)
    payload = {
        "frame_time": "log DIT when FRMTIME is 0 or 1 and EXPTIME is 0; unlogged folders use an assumed 0.01 s",
        "primary_median": "X=1022-1026 excluded when those columns are inside the window",
        "repeat_noise": "1.4826 * MAD(consecutive differences of N≥2) / sqrt(2)",
        "ramp_rule": f"r²>{RAMP_R2} and last-NDR2 > {RAMP_FACTOR}× noise, with at least {MIN_RAMP_POINTS} samples in N≥2",
        "folders": _jsonable(rows, drop_arrays=True),
        "pairs": _jsonable(paired),
        "fits": _jsonable(fits_out),
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, indent=1))
    print("wrote", out_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--date", required=True, help="Folder prefix, YYYYMMDD")
    parser.add_argument("--log-csv", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, default=None)
    args = parser.parse_args()
    cache = args.cache_dir or (args.out_dir / "cache")
    run(args.data_root, args.date, args.log_csv, args.out_dir, cache)


if __name__ == "__main__":
    main()
