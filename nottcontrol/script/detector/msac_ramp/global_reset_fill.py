#!/usr/bin/env python3
"""NDR1 fill after a global reset, read down a tall window.

Raw ADU after BZERO=32768. No channel reference. Rows are read in order
after GLBRESET, so on NDR1 the row number is time since the reset, plus
an unknown offset inside the reference rows.

The frame time is the log DIT when that DIT is within a factor of two of
``n_pixels * 10 µs``. Otherwise the pixel estimate is used, and the
choice is recorded. Row time is the frame time divided by the number of
window rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits

CACHE_VERSION = 1
PIXEL_TIME_S = 10e-6
REF_ROWS = 4
NODE_GAIN_ADU_PER_V = 62_000.0
ELECTRON_C = 1.602176634e-19
N_PIXELS_FULL = 2048 * 2048
CET = timezone(timedelta(hours=1))
NDR_RE = re.compile(r"^Frame_R(\d+)_M(\d+)_N(\d+)\.fits$")


def parse_dit(text: str | None) -> float | None:
    if text is None:
        return None
    raw = str(text).strip().replace(",", ".")
    if raw == "" or raw.lower() == "na":
        return None
    return float(raw)


def frame_time_s(log_dit: float | None, n_pixels: int) -> tuple[float, str, float]:
    """Return (frame time, source, pixel estimate).

    ``source`` is ``log DIT`` when the logged value is positive and within
    a factor of two of the 10 µs/pixel estimate. Otherwise the estimate is
    used and marked assumed.
    """
    estimate = float(n_pixels) * PIXEL_TIME_S
    if log_dit is not None and log_dit > 0 and estimate > 0:
        ratio = log_dit / estimate
        if 0.5 <= ratio <= 2.0:
            return float(log_dit), "log DIT", estimate
    return estimate, "pixels x 10 us", estimate


def row_time_s(frame_s: float, n_rows: int) -> float:
    if n_rows <= 0:
        raise ValueError("n_rows must be positive")
    return frame_s / float(n_rows)


def electrons_per_adu(capacitance_fF: float) -> float:
    """e−/ADU from C dV, with dV = 1/62000 V per ADU."""
    farad = capacitance_fF * 1e-15
    return farad / NODE_GAIN_ADU_PER_V / ELECTRON_C


def fill_fraction(ndr1: np.ndarray, reset: float, ceiling: float) -> np.ndarray:
    span = ceiling - reset
    if span == 0:
        return np.full_like(ndr1, np.nan, dtype=np.float64)
    return (np.asarray(ndr1, dtype=np.float64) - reset) / span


def trimmed_mean(values: np.ndarray, fraction: float = 0.1) -> float:
    """Mean after dropping 0/65535 and the outer ``fraction`` at each end."""
    kept = np.asarray(values, dtype=np.float64)
    kept = kept[(kept > 0.0) & (kept < 65535.0)]
    if kept.size == 0:
        return float("nan")
    kept.sort()
    cut = int(np.floor(fraction * kept.size))
    if kept.size - 2 * cut < 1:
        return float(np.median(kept))
    return float(np.mean(kept[cut : kept.size - cut]))


def piecewise_linear(time_s: np.ndarray, t1: float, t2: float) -> np.ndarray:
    """0 before t1, a straight rise to 1 at t2, then 1."""
    if t2 <= t1:
        raise ValueError("t2 must be after t1")
    out = np.zeros(time_s.shape, dtype=np.float64)
    rising = (time_s >= t1) & (time_s < t2)
    out[rising] = (time_s[rising] - t1) / (t2 - t1)
    out[time_s >= t2] = 1.0
    return out


def delayed_exponential(time_s: np.ndarray, t0: float, tau: float) -> np.ndarray:
    if tau <= 0:
        raise ValueError("tau must be positive")
    return 1.0 - np.exp(-np.maximum(time_s - t0, 0.0) / tau)


def _rms(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.sqrt(np.mean((a - b) ** 2)))


def fit_piecewise(time_s: np.ndarray, fraction: np.ndarray) -> dict:
    """Grid search of a delayed straight rise. Times are seconds."""
    t_max = float(time_s[-1])
    best = None
    n = 80
    for t1 in np.linspace(0.0, t_max * 0.95, n):
        for t2 in np.linspace(t1 + t_max / n, t_max, n // 2):
            model = piecewise_linear(time_s, float(t1), float(t2))
            score = _rms(fraction, model)
            if best is None or score < best["rms"]:
                best = {"t1": float(t1), "t2": float(t2), "rms": score}
    assert best is not None
    best["t90"] = best["t1"] + 0.9 * (best["t2"] - best["t1"])
    return best


def fit_exponential(time_s: np.ndarray, fraction: np.ndarray) -> dict:
    t_max = float(max(time_s[-1], 1e-6))
    best = None
    for t0 in np.linspace(-0.05 * t_max, 0.8 * t_max, 60):
        for tau in np.geomspace(max(t_max, 1e-6) / 200.0, max(t_max, 1e-6) * 2.0, 60):
            model = delayed_exponential(time_s, float(t0), float(tau))
            score = _rms(fraction, model)
            if best is None or score < best["rms"]:
                best = {"t0": float(t0), "tau": float(tau), "rms": score}
    assert best is not None
    # time from t=0 at the first active row until the model reaches 0.9
    # 1-exp(-(t-t0)/tau) = 0.9 => t = t0 + tau*ln(10)
    best["t90"] = best["t0"] + best["tau"] * np.log(10.0)
    return best


def first_crossing(time_s: np.ndarray, fraction: np.ndarray, level: float) -> float | None:
    hits = np.where(fraction >= level)[0]
    if hits.size == 0:
        return None
    return float(time_s[int(hits[0])])


def load_log(path: Path) -> dict[str, dict]:
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    out = {}
    for raw in rows:
        rec = {(k or "").strip(): (v or "").strip() for k, v in raw.items()}
        frame = rec.get("Frame", "").split(".", 1)[0]
        if not frame.isdigit():
            continue
        frame = frame.zfill(6)
        notes = rec.get("Notes", "")
        out[frame] = {
            "dit_s": parse_dit(rec.get("DIT")),
            "drops": parse_dit(rec.get("Drops")) or 0.0,
            "reads": int(float(rec["Reads"])) if rec.get("Reads") else None,
            "wheel": rec.get("Cold wheel", ""),
            "notes": notes,
            "ln2": "ln2" in notes.lower() or "cup" in notes.lower(),
        }
    return out


def _read(path: Path) -> np.ndarray:
    with fits.open(path, memmap=False) as hdul:
        header = hdul[0].header
        image = np.asarray(hdul[0].data, dtype=np.float64)
    if int(header.get("BZERO", 0)) != 32768:
        raise ValueError(f"{path} BZERO={header.get('BZERO')}")
    return image


def _header(path: Path) -> fits.Header:
    with fits.open(path, memmap=False) as hdul:
        return hdul[0].header


def _row_stats(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    med = np.median(image, axis=1)
    trim = np.array([trimmed_mean(image[row]) for row in range(image.shape[0])])
    return med.astype(np.float64), trim


def select_folders(root: Path, date: str | None, names: list[str]) -> list[Path]:
    found: list[Path] = []
    if names:
        for name in names:
            path = Path(name)
            found.append(path if path.is_dir() else root / name)
    elif date:
        for path in sorted(root.glob(f"{date}*")):
            if not path.is_dir():
                continue
            sample = next(iter(path.glob("Frame_R0001_M0001_N0001.fits")), None)
            if sample is None:
                continue
            header = _header(sample)
            x0 = header.get("XSTART")
            y0 = header.get("YSTART")
            glb = header.get("GLBRESET")
            tall = x0 == 1096 and y0 == 0
            full = int(header.get("NAXIS1", 0)) >= 2048 and glb == 1
            if glb == 1 or tall or full:
                found.append(path)
    return found


def measure_folder(folder: Path, log: dict, cache_dir: Path) -> dict:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = cache_dir / f"{folder.name}.npz"
    ndr_paths = sorted(
        (p for p in folder.glob("Frame_R0001_M0001_N*.fits") if NDR_RE.match(p.name)),
        key=lambda p: int(NDR_RE.match(p.name).group(3)),
    )
    reset_path = folder / "Frame_R0001_R0001.fits"
    header = _header(ndr_paths[0])
    ny, nx = int(header["NAXIS2"]), int(header["NAXIS1"])
    full = nx >= 2048 and ny >= 2048
    x0 = 0 if full else int(header.get("XSTART", 0))
    y0 = 0 if full else int(header.get("YSTART", 0))
    x1 = nx - 1 if full else int(header.get("XSTOP", x0 + nx - 1))
    y1 = ny - 1 if full else int(header.get("YSTOP", y0 + ny - 1))
    if cache.is_file():
        with np.load(cache, allow_pickle=False) as cached:
            if int(cached["version"]) == CACHE_VERSION and int(cached["n_ndr"]) == len(ndr_paths):
                stored = {key: cached[key] for key in cached.files}
            else:
                stored = None
    else:
        stored = None
    if stored is None:
        reset = _read(reset_path) if reset_path.is_file() else None
        ndr1 = _read(ndr_paths[0])
        ndr2 = _read(ndr_paths[1])
        last = _read(ndr_paths[-1])
        r_med, r_trim = _row_stats(reset) if reset is not None else (np.full(ny, np.nan), np.full(ny, np.nan))
        n1_med, n1_trim = _row_stats(ndr1)
        n2_med, n2_trim = _row_stats(ndr2)
        last_med, last_trim = _row_stats(last)
        np.savez_compressed(
            cache,
            version=np.int32(CACHE_VERSION),
            n_ndr=np.int32(len(ndr_paths)),
            r_med=r_med,
            r_trim=r_trim,
            n1_med=n1_med,
            n1_trim=n1_trim,
            n2_med=n2_med,
            n2_trim=n2_trim,
            last_med=last_med,
            last_trim=last_trim,
            ndr1_image=ndr1[:64].astype(np.float32),
        )
        stored = {
            "r_med": r_med, "r_trim": r_trim, "n1_med": n1_med, "n1_trim": n1_trim,
            "n2_med": n2_med, "n2_trim": n2_trim, "last_med": last_med, "last_trim": last_trim,
            "ndr1_image": ndr1[:64].astype(np.float32), "n_ndr": len(ndr_paths),
        }
    frame = folder.name[-6:]
    rec = log.get(frame, {})
    n_pixels = nx * ny
    frame_s, time_source, estimate = frame_time_s(rec.get("dit_s"), n_pixels)
    if rec.get("dit_s") is not None and rec.get("drops"):
        frame_s = rec["dit_s"] * (1.0 + rec["drops"])
    row_s = row_time_s(frame_s, ny)
    r_med = np.asarray(stored["r_med"], dtype=np.float64)
    n1 = np.asarray(stored["n1_med"], dtype=np.float64)
    n2 = np.asarray(stored["n2_med"], dtype=np.float64)
    active = np.arange(ny) >= REF_ROWS
    reset_level = float(np.median(r_med[active]))
    ceiling = float(np.median(n2[active]))
    ref_reset = float(np.median(r_med[:REF_ROWS]))
    ref_ndr1 = float(np.median(n1[:REF_ROWS]))
    fraction = fill_fraction(n1, reset_level, ceiling)
    rows = np.arange(ny)
    active_rows = rows[active]
    time_s = (active_rows - REF_ROWS) * row_s
    frac = fraction[active]
    already = bool(frac[0] >= 0.9)
    t90_data = None if already else first_crossing(time_s, frac, 0.9)
    piece = fit_piecewise(time_s, np.clip(frac, 0.0, 1.5))
    expo = fit_exponential(time_s, np.clip(frac, 0.0, 1.5))
    slope_adu_s = (ceiling - reset_level) / (piece["t2"] - piece["t1"])
    better = "piecewise" if piece["rms"] <= expo["rms"] else "exponential"
    acq = str(header.get("ACQTIME") or "")
    local = ""
    if acq.endswith("Z"):
        moment = datetime.strptime(acq[:-1], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        local = moment.astimezone(CET).strftime("%H:%M:%S CET")
    return {
        "folder": folder.name,
        "local_time": local,
        "nx": nx, "ny": ny, "x0": x0, "y0": y0, "x1": x1, "y1": y1,
        "full": full,
        "glbreset": header.get("GLBRESET"),
        "ampreset": header.get("AMPRESET"),
        "nresets": header.get("NRESETS"),
        "clocking": header.get("CLOCKING"),
        "n_ndr": len(ndr_paths),
        "ndr_indices": [int(NDR_RE.match(p.name).group(3)) for p in ndr_paths],
        "has_reset": reset_path.is_file(),
        "wheel": rec.get("wheel", ""),
        "ln2": bool(rec.get("ln2")),
        "notes": rec.get("notes", ""),
        "log_reads": rec.get("reads"),
        "log_dit_s": rec.get("dit_s"),
        "frame_s": frame_s,
        "time_source": time_source,
        "pixel_estimate_s": estimate,
        "row_s": row_s,
        "reset_level": reset_level,
        "ceiling": ceiling,
        "ref_reset": ref_reset,
        "ref_ndr1": ref_ndr1,
        "row0_ndr1": float(n1[0]),
        "row0_reset": float(r_med[0]),
        "rows_1_to_3_ndr1": [float(v) for v in n1[1:4]],
        "first_active_ndr1": float(n1[REF_ROWS]),
        "first_active_ndr2": float(n2[REF_ROWS]),
        "already_full": already,
        "t90_data_s": t90_data,
        "t90_row": None if t90_data is None else int(REF_ROWS + round(t90_data / row_s)),
        "piecewise": piece,
        "exponential": expo,
        "better": better,
        "slope_adu_per_s": slope_adu_s,
        "slope_adu_per_ms": slope_adu_s / 1000.0,
        "e_per_s_40fF": slope_adu_s * electrons_per_adu(40.0),
        "e_per_s_30fF": slope_adu_s * electrons_per_adu(30.0),
        "e_per_s_50fF": slope_adu_s * electrons_per_adu(50.0),
        "_series": {
            "rows": rows,
            "time_s": time_s,
            "r_med": r_med,
            "n1": n1,
            "n2": n2,
            "last": np.asarray(stored["last_med"], dtype=np.float64),
            "n1_trim": np.asarray(stored["n1_trim"], dtype=np.float64),
            "fraction": frac,
            "image": np.asarray(stored["ndr1_image"]),
        },
    }


def _jsonable(value):
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items() if k != "_series"}
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    return value


def fig_profiles(records: list[dict], path: Path) -> None:
    fig, axes = plt.subplots(len(records), 2, figsize=(10.2, 3.3 * len(records)), squeeze=False, constrained_layout=True)
    for axis_row, rec in zip(axes, records):
        rows = rec["_series"]["rows"]
        show = rows < 100
        for series, color, label in (
            (rec["_series"]["r_med"], "#1f4e79", "_R"),
            (rec["_series"]["n1"], "#b00020", "NDR1"),
            (rec["_series"]["n2"], "#e07a3d", "NDR2"),
            (rec["_series"]["last"], "#2a7a4f", "last"),
        ):
            axis_row[0].plot(rows[show], series[show], color=color, label=label)
            axis_row[1].plot(rec["_series"]["time_s"] * 1e3, series[4:], color=color, label=label)
        axis_row[0].axhline(rec["ceiling"], color="0.5", lw=0.6, ls="--")
        axis_row[0].set_xlabel("detector Y, first 100 rows")
        axis_row[0].set_ylabel("median ADU")
        axis_row[1].set_xlabel("ms after Y=4 (t0 inside Y=0–3 unknown)")
        axis_row[1].set_ylabel("median ADU")
        title = (
            f"{rec['folder']}  {rec['nx']} col  {rec['wheel'] or 'wheel not logged'}  "
            f"{rec['frame_s']*1e3:.0f} ms/frame ({rec['time_source']})"
        )
        axis_row[0].set_title(title)
        axis_row[0].legend(fontsize=7)
        axis_row[1].legend(fontsize=7)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fig_fill(records: list[dict], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 4.4), constrained_layout=True)
    styles = {32: "-", 16: "--", 18: "-."}
    for rec in records:
        style = styles.get(rec["nx"], ":")
        t = rec["_series"]["time_s"] * 1e3
        frac = rec["_series"]["fraction"]
        label = f"{rec['nx']} col, {rec['wheel'] or 'unlogged'}"
        ax.plot(t, frac, ls=style, color="#1f4e79" if rec["wheel"].lower() == "closed" else "#e07a3d", label=label)
        model_t = rec["_series"]["time_s"]
        piece = piecewise_linear(model_t, rec["piecewise"]["t1"], rec["piecewise"]["t2"])
        ax.plot(t, piece, color="#b00020", lw=0.8, alpha=0.8)
    ax.set_xlabel("ms after the first active row (Y=4)")
    ax.set_ylabel("fill fraction")
    ax.set_ylim(-0.15, 1.25)
    ax.axhline(0.9, color="0.6", lw=0.6, ls=":")
    ax.legend(fontsize=8)
    ax.set_title("NDR1 fill. Red is the piecewise fit. Both runs are Closed.")
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fig_images(records: list[dict], path: Path) -> None:
    shown = records[:2]
    if not shown:
        return
    lo, hi = np.percentile(np.concatenate([rec["_series"]["image"].ravel() for rec in shown]), [2, 98])
    fig, axes = plt.subplots(1, len(shown), figsize=(4.2 * len(shown), 5.2), squeeze=False, constrained_layout=True)
    for axis, rec in zip(axes[0], shown):
        image = rec["_series"]["image"]
        extent = (rec["x0"] - 0.5, rec["x1"] + 0.5, rec["y0"] + image.shape[0] - 0.5, rec["y0"] - 0.5)
        axis.imshow(image, origin="upper", cmap="gray", vmin=lo, vmax=hi, extent=extent, aspect="auto")
        axis.set_title(f"{rec['folder']}\n{rec['nx']} col, {rec['wheel'] or 'unlogged'}")
        axis.set_xlabel("detector X")
        axis.set_ylabel("detector Y")
    fig.suptitle(f"NDR1, first 64 rows, shared stretch {lo:.0f}–{hi:.0f} ADU")
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fig_bars(records: list[dict], path: Path) -> None:
    labels = [f"{rec['nx']} col\n{rec['wheel'] or '?'}" for rec in records]
    t90 = [None if rec["t90_data_s"] is None else rec["t90_data_s"] * 1e3 for rec in records]
    tau = [rec["exponential"]["tau"] * 1e3 for rec in records]
    x = np.arange(len(records))
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6), constrained_layout=True)
    axes[0].bar(x, [0 if v is None else v for v in t90], color="#1f4e79")
    axes[0].set_ylabel("ms after Y=4")
    axes[0].set_title("Time to 90% of the NDR2 ceiling")
    axes[1].bar(x, tau, color="#e07a3d")
    axes[1].set_ylabel("ms")
    axes[1].set_title("Exponential τ")
    for axis in axes:
        axis.set_xticks(x, labels)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def run(root: Path, date: str | None, names: list[str], log_path: Path, out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    log = load_log(log_path)
    records = [measure_folder(folder, log, out_dir / "cache") for folder in select_folders(root, date, names)]
    (out_dir / "metrics.json").write_text(json.dumps(_jsonable(records), indent=2))
    if records:
        fig_profiles(records, out_dir / "fig1_profiles.png")
        fig_fill(records, out_dir / "fig2_fill_fraction.png")
        fig_images(records, out_dir / "fig3_ndr1_first64.png")
        fig_bars(records, out_dir / "fig4_time_and_tau.png")
    for rec in records:
        print(
            f"{rec['folder']} {rec['nx']}x{rec['ny']} wheel={rec['wheel']} "
            f"frame={rec['frame_s']:.4f}s ({rec['time_source']}) row={rec['row_s']*1e6:.1f}us "
            f"reset={rec['reset_level']:.0f} ceil={rec['ceiling']:.0f} "
            f"t90={None if rec['t90_data_s'] is None else round(rec['t90_data_s']*1e3, 1)}ms "
            f"row90={rec['t90_row']} slope={rec['slope_adu_per_ms']:.1f} ADU/ms "
            f"better={rec['better']} piece_rms={rec['piecewise']['rms']:.3f} "
            f"exp_rms={rec['exponential']['rms']:.3f} tau={rec['exponential']['tau']*1e3:.1f}ms "
            f"e/s={rec['e_per_s_40fF']:.3g}"
        )
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--date", default=None)
    parser.add_argument("--folders", nargs="*", default=[])
    parser.add_argument("--log-csv", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    run(args.data_root, args.date, args.folders, args.log_csv, args.out_dir)


if __name__ == "__main__":
    main()
