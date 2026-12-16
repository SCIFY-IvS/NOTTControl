#!/usr/bin/env python3
"""Was the H2RG reset before every ramp of a multi-ramp folder?

Raw ADU after BZERO=32768. No channel-reference correction.

A ramp is RESET_OK when its reset file exists, fewer than 1% of the
pixels in the reset region are 0 or 65535, and the reset median sits
more than 15000 ADU below the NDR1 bulk. On a window the reset region
is the whole frame. On a full frame it is the active area, inside the
4 px reference border.

A window is FIRSTROW_OK when array row 0 at NDR1 is more than 2000 ADU
below the NDR1 bulk and that row jumps by more than 2000 ADU at NDR2.
Full frames are not scored that way: the first rows there are the
reference border.

The NDR bulk is the median of the active area on a full frame, and the
median of every window row from r=4 onward. Frame time is the log DIT
times (1 + drops). It is not taken from EXPTIME.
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
RESET_DEPTH_ADU = 15_000.0
CLIP_LIMIT = 0.01
FIRSTROW_DARK_ADU = 2_000.0
FIRSTROW_STEP_ADU = 2_000.0
REF_BORDER = 4
CET = timezone(timedelta(hours=1))

NDR_RE = re.compile(r"^Frame_R(\d+)_M(\d+)_N(\d+)\.fits$")
RST_RE = re.compile(r"^Frame_R(\d+)_R(\d+)\.fits$")
IDLE_RE = re.compile(r"Idle\s*Mode\s*=\s*\"?([A-Za-z]+)", re.IGNORECASE)
RAMP_RE = re.compile(r"(\d+)\s+ramps", re.IGNORECASE)


def parse_dit(text: str | None) -> float | None:
    if text is None:
        return None
    raw = str(text).strip().replace(",", ".")
    if raw == "" or raw.lower() == "na":
        return None
    return float(raw)


def wheel_state(text: str | None) -> str:
    """Open is cold-wheel step 40. A cell that says both is mixed."""
    raw = "" if text is None else str(text).strip()
    letters = "".join(raw.lower().split())
    if letters in {"open", "40"}:
        return "Open"
    if letters == "closed":
        return "Closed"
    has_open = "open" in letters
    has_closed = "clos" in letters or "clso" in letters
    if has_open and has_closed:
        return "mixed"
    if letters in {"", "na"}:
        return "unlogged"
    return "other"


def note_idle(notes: str) -> str | None:
    match = IDLE_RE.search(notes or "")
    return match.group(1) if match else None


def note_ramp_count(notes: str) -> int | None:
    match = RAMP_RE.search(notes or "")
    return int(match.group(1)) if match else None


def load_log(path: Path) -> dict[str, dict]:
    """Frame id -> log row. A note that starts with 'Same' inherits."""
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        rows = []
        for raw in reader:
            rows.append({(k or "").strip(): (v or "").strip() for k, v in raw.items()})
    carried_idle = ""
    carried_ramps: int | None = None
    out: dict[str, dict] = {}
    for rec in rows:
        frame = rec.get("Frame", "").split(".", 1)[0]
        if not frame or not frame.replace(" ", "").isdigit():
            continue
        frame = frame.zfill(6)
        notes = rec.get("Notes", "")
        same = notes.lower().startswith("same")
        idle = note_idle(notes)
        idle_source = "notes"
        if idle is None and same and carried_idle:
            idle = carried_idle
            idle_source = "inherited"
        elif idle is None:
            idle = rec.get("Banner") or rec.get("IdleMode") or ""
            idle_source = "banner" if rec.get("Banner") else ("column" if idle else "")
        n_ramps = note_ramp_count(notes)
        if n_ramps is None and same:
            n_ramps = carried_ramps
        dit = parse_dit(rec.get("DIT"))
        drops_text = rec.get("Drops", "")
        drops = 0.0 if drops_text == "" else parse_dit(drops_text)
        if dit is None:
            spacing, time_source = None, "not in the log"
        else:
            spacing = dit * (1.0 + (drops or 0.0))
            time_source = "log DIT"
        reads_text = rec.get("Reads", "")
        reads = int(float(reads_text)) if reads_text not in {"", "NA"} else None
        if idle:
            carried_idle = idle
        if n_ramps is not None:
            carried_ramps = n_ramps
        out[frame] = {
            "frame": frame,
            "reads": reads,
            "drops": drops,
            "dit_s": dit,
            "spacing_s": spacing,
            "time_source": time_source,
            "wheel": wheel_state(rec.get("Cold wheel")),
            "wheel_cell": rec.get("Cold wheel", ""),
            "notes": notes,
            "idle": idle,
            "idle_source": idle_source,
            "n_ramps_log": n_ramps,
            "groups": rec.get("Groups", ""),
        }
    return out


def is_multiramp(folder: Path) -> bool:
    for path in folder.glob("Frame_R*.fits"):
        match = NDR_RE.match(path.name) or RST_RE.match(path.name)
        if match and int(match.group(1)) >= 2:
            return True
    return False


def folders_for(root: Path, date: str | None, names: list[str]) -> list[Path]:
    found: list[Path] = []
    if date:
        for path in sorted(root.glob(f"{date}*")):
            if path.is_dir() and is_multiramp(path):
                found.append(path)
    for name in names:
        path = Path(name)
        if not path.is_dir():
            path = root / name
        if path.is_dir():
            found.append(path)
    unique = []
    seen = set()
    for path in found:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def index_ramps(folder: Path) -> dict[int, dict]:
    ramps: dict[int, dict] = {}
    for path in folder.iterdir():
        ndr = NDR_RE.match(path.name)
        if ndr:
            ramp = ramps.setdefault(int(ndr.group(1)), {"ndr": [], "reset": None})
            ramp["ndr"].append((int(ndr.group(3)), path))
            continue
        reset = RST_RE.match(path.name)
        if reset and int(reset.group(2)) == 1:
            ramp = ramps.setdefault(int(reset.group(1)), {"ndr": [], "reset": None})
            ramp["reset"] = path
    for ramp in ramps.values():
        ramp["ndr"].sort()
    return dict(sorted(ramps.items()))


def read_image(path: Path) -> tuple[np.ndarray, fits.Header]:
    with fits.open(path, memmap=False) as hdul:
        header = hdul[0].header
        image = np.asarray(hdul[0].data, dtype=np.float64)
    if int(header.get("BZERO", 0)) != 32768:
        raise ValueError(f"{path} BZERO={header.get('BZERO')}")
    return image, header


def geometry(header: fits.Header) -> dict:
    ny, nx = int(header["NAXIS2"]), int(header["NAXIS1"])
    full = nx >= 2048 and ny >= 2048
    if full or header.get("XSTART") in (None, ""):
        x0, y0 = 0, 0
        x1, y1 = nx - 1, ny - 1
    else:
        x0, y0 = int(header["XSTART"]), int(header["YSTART"])
        x1 = int(header.get("XSTOP", x0 + nx - 1))
        y1 = int(header.get("YSTOP", y0 + ny - 1))
    return {
        "nx": nx,
        "ny": ny,
        "full": full,
        "x0": x0,
        "y0": y0,
        "x1": x1,
        "y1": y1,
        "clocking": header.get("CLOCKING"),
        "ampreset": header.get("AMPRESET"),
        "glbreset": header.get("GLBRESET"),
        "nresets": header.get("NRESETS"),
        "exptime": header.get("EXPTIME"),
        "frmtime": header.get("FRMTIME"),
        "acqtime": header.get("ACQTIME"),
    }


def split_regions(image: np.ndarray, full: bool) -> tuple[np.ndarray, np.ndarray | None]:
    """Return (bulk pixels, reference-border pixels or None)."""
    if full:
        border = REF_BORDER
        active = image[border:-border, border:-border]
        mask = np.ones(image.shape, dtype=bool)
        mask[border:-border, border:-border] = False
        return active, image[mask]
    if image.shape[0] > REF_BORDER:
        return image[REF_BORDER:], None
    return image, None


def clip_fraction(pixels: np.ndarray) -> float:
    if pixels.size == 0:
        return float("nan")
    return float(np.mean((pixels <= 0.0) | (pixels >= 65535.0)))


def reset_ok(has_reset: bool, clip: float, reset_med: float, ndr1_bulk: float) -> bool:
    if not has_reset:
        return False
    if not np.isfinite(clip) or clip >= CLIP_LIMIT:
        return False
    if not np.isfinite(reset_med) or not np.isfinite(ndr1_bulk):
        return False
    return (ndr1_bulk - reset_med) > RESET_DEPTH_ADU


def firstrow_ok(full: bool, r0_ndr1: float, r0_ndr2: float, ndr1_bulk: float) -> bool | None:
    """None on a full frame. The first rows there are the reference border."""
    if full:
        return None
    if not np.isfinite(r0_ndr1) or not np.isfinite(r0_ndr2) or not np.isfinite(ndr1_bulk):
        return False
    dark = r0_ndr1 < ndr1_bulk - FIRSTROW_DARK_ADU
    step = (r0_ndr2 - r0_ndr1) > FIRSTROW_STEP_ADU
    return bool(dark and step)


def ndr_gaps(indices: list[int]) -> list[int]:
    if not indices:
        return []
    missing = [i for i in range(1, indices[-1] + 1) if i not in set(indices)]
    return missing


def missing_ramps(present: list[int], expected: int | None) -> list[int]:
    if not present:
        return list(range(1, (expected or 0) + 1))
    last = max(present) if expected is None else max(max(present), expected)
    return [k for k in range(1, last + 1) if k not in set(present)]


def _cet(acqtime: str | None) -> str:
    if not acqtime:
        return ""
    text = str(acqtime).rstrip("Z")
    try:
        moment = datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return str(acqtime)
    return moment.astimezone(CET).strftime("%H:%M:%S CET")


def _measure_image(image: np.ndarray, full: bool) -> dict:
    row = np.median(image, axis=1).astype(np.float32)
    bulk_px, ref_px = split_regions(image, full)
    return {
        "row": row,
        "bulk": float(np.median(bulk_px)),
        "ref": float(np.median(ref_px)) if ref_px is not None else float("nan"),
        "clip": clip_fraction(bulk_px if full else image),
        "whole": float(np.median(image)),
    }


def load_folder(folder: Path, cache_dir: Path) -> dict:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"{folder.name}.npz"
    if cache_path.is_file():
        with np.load(cache_path, allow_pickle=False) as cached:
            if int(cached["version"]) == CACHE_VERSION:
                return {key: cached[key] for key in cached.files}
    ramps = index_ramps(folder)
    if not ramps:
        raise FileNotFoundError(folder)
    first_ramp = next(iter(ramps.values()))
    header_path = first_ramp["ndr"][0][1] if first_ramp["ndr"] else first_ramp["reset"]
    _, header = read_image(header_path)
    geo = geometry(header)
    keys = sorted(ramps)
    max_ndr = max((len(ramps[k]["ndr"]) for k in keys), default=0)
    ny = geo["ny"]
    row_med = np.full((len(keys), max_ndr, ny), np.nan, dtype=np.float32)
    bulk = np.full((len(keys), max_ndr), np.nan, dtype=np.float32)
    reset_row = np.full((len(keys), ny), np.nan, dtype=np.float32)
    reset_med = np.full(len(keys), np.nan, dtype=np.float64)
    reset_ref = np.full(len(keys), np.nan, dtype=np.float64)
    reset_clip = np.full(len(keys), np.nan, dtype=np.float64)
    has_reset = np.zeros(len(keys), dtype=np.int32)
    n_ndr = np.zeros(len(keys), dtype=np.int32)
    gap_count = np.zeros(len(keys), dtype=np.int32)
    for index, key in enumerate(keys):
        ramp = ramps[key]
        indices = [n for n, _ in ramp["ndr"]]
        gap_count[index] = len(ndr_gaps(indices))
        n_ndr[index] = len(indices)
        for sample, (_, path) in enumerate(ramp["ndr"]):
            image, _ = read_image(path)
            measured = _measure_image(image, geo["full"])
            row_med[index, sample, :] = measured["row"]
            bulk[index, sample] = measured["bulk"]
        if ramp["reset"] is not None:
            image, _ = read_image(ramp["reset"])
            measured = _measure_image(image, geo["full"])
            reset_row[index] = measured["row"]
            reset_med[index] = measured["whole"] if not geo["full"] else measured["bulk"]
            reset_ref[index] = measured["ref"]
            reset_clip[index] = measured["clip"]
            has_reset[index] = 1
    payload = {
        "version": np.int32(CACHE_VERSION),
        "ramp": np.asarray(keys, dtype=np.int32),
        "n_ndr": n_ndr,
        "gap_count": gap_count,
        "row_med": row_med,
        "bulk": bulk,
        "reset_row": reset_row,
        "reset_med": reset_med,
        "reset_ref": reset_ref,
        "reset_clip": reset_clip,
        "has_reset": has_reset,
        "nx": np.int32(geo["nx"]),
        "ny": np.int32(geo["ny"]),
        "full": np.int32(geo["full"]),
        "x0": np.int32(geo["x0"]),
        "y0": np.int32(geo["y0"]),
        "x1": np.int32(geo["x1"]),
        "y1": np.int32(geo["y1"]),
        "clocking": np.int32(-1 if geo["clocking"] is None else geo["clocking"]),
        "ampreset": np.int32(-1 if geo["ampreset"] is None else geo["ampreset"]),
        "glbreset": np.int32(-1 if geo["glbreset"] is None else geo["glbreset"]),
        "nresets": np.int32(-1 if geo["nresets"] is None else geo["nresets"]),
        "exptime": np.float64(geo["exptime"] or 0.0),
        "acqtime": np.asarray(geo["acqtime"] or ""),
    }
    np.savez_compressed(cache_path, **payload)
    with np.load(cache_path, allow_pickle=False) as cached:
        return {key: cached[key] for key in cached.files}


def _scalar(value):
    if isinstance(value, np.ndarray):
        if value.shape == ():
            item = value.item()
            return item.decode() if isinstance(item, bytes) else item
        return value
    return value


def summarise_folder(folder: Path, loaded: dict, log: dict[str, dict]) -> dict:
    frame = folder.name[-6:]
    rec = log.get(frame, {})
    ramps = [int(k) for k in np.asarray(loaded["ramp"]).tolist()]
    full = bool(int(_scalar(loaded["full"])))
    expected = rec.get("n_ramps_log")
    absent = missing_ramps(ramps, expected)
    reads = rec.get("reads")
    per_ramp = []
    for index, ramp in enumerate(ramps):
        n = int(loaded["n_ndr"][index])
        row = np.asarray(loaded["row_med"][index], dtype=np.float64)
        bulk = np.asarray(loaded["bulk"][index], dtype=np.float64)
        has = bool(int(loaded["has_reset"][index]))
        reset_med = float(loaded["reset_med"][index]) if has else float("nan")
        ndr1_bulk = float(bulk[0]) if n else float("nan")
        ndr2_bulk = float(bulk[1]) if n > 1 else float("nan")
        last_bulk = float(bulk[n - 1]) if n else float("nan")
        def row_at(read: int, r: int) -> float:
            if n <= read or row.shape[1] <= r:
                return float("nan")
            return float(row[read, r])
        r0_ndr1, r0_ndr2 = row_at(0, 0), row_at(1, 0)
        clip = float(loaded["reset_clip"][index]) if has else float("nan")
        ok_reset = reset_ok(has, clip, reset_med, ndr1_bulk)
        ok_row = firstrow_ok(full, r0_ndr1, r0_ndr2, ndr1_bulk)
        flags = []
        if ok_reset:
            flags.append("RESET_OK")
        else:
            flags.append("RESET_FAIL")
        if ok_row is True:
            flags.append("FIRSTROW_OK")
        elif ok_row is False:
            flags.append("FIRSTROW_FAIL")
        if reads is not None and n != reads:
            flags.append("SHORT" if n < reads else "LONG")
        if int(loaded["gap_count"][index]):
            flags.append("GAP")
        if not has:
            flags.append("NO_RESET_FILE")
        per_ramp.append({
            "k": ramp,
            "n_ndr": n,
            "gaps": int(loaded["gap_count"][index]),
            "has_reset": has,
            "reset_med": reset_med,
            "reset_ref": float(loaded["reset_ref"][index]) if has else float("nan"),
            "reset_clip": clip,
            "ndr1_bulk": ndr1_bulk,
            "ndr2_bulk": ndr2_bulk,
            "last_bulk": last_bulk,
            "depth": ndr1_bulk - reset_med if has else float("nan"),
            "r0_ndr1": r0_ndr1,
            "r0_step": r0_ndr2 - r0_ndr1 if n > 1 else float("nan"),
            "r1_ndr1": row_at(0, 1),
            "r1_step": row_at(1, 1) - row_at(0, 1) if n > 1 else float("nan"),
            "r2_ndr1": row_at(0, 2),
            "r2_step": row_at(1, 2) - row_at(0, 2) if n > 1 else float("nan"),
            "r3_ndr1": row_at(0, 3),
            "r3_step": row_at(1, 3) - row_at(0, 3) if n > 1 else float("nan"),
            "reset_ok": ok_reset,
            "firstrow_ok": ok_row,
            "flags": flags,
        })
    later = [item for item in per_ramp if item["k"] >= 2 and item["reset_ok"] is not None]
    first = next((item for item in per_ramp if item["k"] == 1), None)
    return {
        "folder": folder.name,
        "frame": frame,
        "local_time": _cet(str(_scalar(loaded["acqtime"]))),
        "shape": [int(_scalar(loaded["ny"])), int(_scalar(loaded["nx"]))],
        "origin": [int(_scalar(loaded["x0"])), int(_scalar(loaded["y0"]))],
        "stop": [int(_scalar(loaded["x1"])), int(_scalar(loaded["y1"]))],
        "full": full,
        "clocking": int(_scalar(loaded["clocking"])),
        "ampreset": int(_scalar(loaded["ampreset"])),
        "glbreset": int(_scalar(loaded["glbreset"])),
        "nresets": int(_scalar(loaded["nresets"])),
        "exptime": float(_scalar(loaded["exptime"])),
        "log": rec,
        "ramps_on_disk": ramps,
        "missing_ramps": absent,
        "ramps": per_ramp,
        "ramp1": first,
        "later_reset_med": _median_of(later, "reset_med"),
        "later_depth": _median_of(later, "depth"),
        "later_r0_step": _median_of(later, "r0_step"),
    }


def _median_of(rows: list[dict], key: str) -> float | None:
    values = [row[key] for row in rows if np.isfinite(row[key])]
    if not values:
        return None
    return float(np.median(values))


def _jsonable(value):
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def fig_levels(records: list[dict], path: Path) -> None:
    fig, axes = plt.subplots(len(records), 1, figsize=(8.2, 2.5 * len(records)), squeeze=False, constrained_layout=True)
    for axis, rec in zip(axes[:, 0], records):
        k = [row["k"] for row in rec["ramps"]]
        axis.plot(k, [row["reset_med"] for row in rec["ramps"]], "o-", color="#1f4e79", label="_R median")
        axis.plot(k, [row["ndr1_bulk"] for row in rec["ramps"]], "o-", color="#e4572e", label="NDR1 bulk")
        axis.plot(k, [row["last_bulk"] for row in rec["ramps"]], "o-", color="#2a7a4f", label="last NDR bulk")
        axis.set_ylabel("ADU")
        axis.set_xlabel("ramp k")
        axis.set_title(_title(rec))
        axis.legend(fontsize=7, loc="best")
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fig_rows(records: list[dict], path: Path) -> None:
    windows = [rec for rec in records if not rec["full"]]
    fig, axes = plt.subplots(len(windows), 1, figsize=(8.2, 2.5 * max(len(windows), 1)), squeeze=False, constrained_layout=True)
    colors = {0: "#b00020", 1: "#e07a3d", 2: "#c4a000", 3: "#2a7a4f"}
    for axis, rec in zip(axes[:, 0], windows):
        k = [row["k"] for row in rec["ramps"]]
        for r, color in colors.items():
            axis.plot(k, [row[f"r{r}_ndr1"] for row in rec["ramps"]], "o-", color=color, label=f"r={r} NDR1")
        axis.plot(k, [row["ndr1_bulk"] for row in rec["ramps"]], "o-", color="black", label="bulk r≥4")
        axis.set_ylabel("ADU")
        axis.set_xlabel("ramp k")
        axis.set_title(_title(rec))
        axis.legend(fontsize=7, ncol=3, loc="best")
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fig_concat(records: list[dict], loaded_by_folder: dict[str, dict], path: Path) -> None:
    fig, axes = plt.subplots(len(records), 1, figsize=(8.6, 2.5 * len(records)), squeeze=False, constrained_layout=True)
    for axis, rec in zip(axes[:, 0], records):
        loaded = loaded_by_folder[rec["folder"]]
        xs_bulk, ys_bulk, xs_row, ys_row = [], [], [], []
        cursor = 0
        boundaries = []
        for index, ramp in enumerate(rec["ramps"]):
            n = min(10, ramp["n_ndr"])
            bulk = np.asarray(loaded["bulk"][index, :n], dtype=np.float64)
            row0 = np.asarray(loaded["row_med"][index, :n, 0], dtype=np.float64)
            x = np.arange(cursor, cursor + n)
            xs_bulk.append(x)
            ys_bulk.append(bulk)
            xs_row.append(x)
            ys_row.append(row0)
            boundaries.append(cursor)
            cursor += n
        axis.plot(np.concatenate(xs_bulk), np.concatenate(ys_bulk), color="#1f4e79", label="bulk")
        axis.plot(np.concatenate(xs_row), np.concatenate(ys_row), color="#b00020", label="r=0")
        for edge, ramp in zip(boundaries, rec["ramps"]):
            axis.axvline(edge, color="0.75", lw=0.6)
            axis.text(edge + 0.2, 0.02, str(ramp["k"]), transform=axis.get_xaxis_transform(), fontsize=7, color="0.35")
        axis.set_ylabel("ADU")
        axis.set_xlabel("first 10 NDR of each ramp, concatenated")
        axis.set_title(_title(rec))
        axis.legend(fontsize=7)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _title(rec: dict) -> str:
    log = rec.get("log") or {}
    wheel = log.get("wheel_cell") or log.get("wheel") or "wheel not in the log"
    dit = log.get("spacing_s")
    dit_s = "DIT not in the log" if dit is None else f"DIT {dit:g} s ({log.get('time_source')})"
    ny, nx = rec["shape"]
    return (
        f"{rec['folder']}  {rec['local_time']}  {nx}×{ny}  "
        f"X {rec['origin'][0]}–{rec['stop'][0]} Y {rec['origin'][1]}–{rec['stop'][1]}  "
        f"{wheel}  {dit_s}"
    )


def run(root: Path, date: str | None, names: list[str], log_path: Path, out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    log = load_log(log_path)
    records = []
    loaded_by_folder = {}
    for folder in folders_for(root, date, names):
        loaded = load_folder(folder, out_dir / "cache")
        loaded_by_folder[folder.name] = loaded
        records.append(summarise_folder(folder, loaded, log))
    (out_dir / "metrics.json").write_text(json.dumps(_jsonable(records), indent=2))
    if records:
        fig_levels(records, out_dir / "fig1_level_vs_ramp.png")
        fig_rows(records, out_dir / "fig2_first_rows_vs_ramp.png")
        fig_concat(records, loaded_by_folder, out_dir / "fig3_concat_first10.png")
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--date", default=None, help="YYYYMMDD prefix; keeps folders with ramp ≥ 2")
    parser.add_argument("--folders", nargs="*", default=[])
    parser.add_argument("--log-csv", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    records = run(args.data_root, args.date, args.folders, args.log_csv, args.out_dir)
    for rec in records:
        n_ok = sum(1 for row in rec["ramps"] if row["reset_ok"])
        n_row = sum(1 for row in rec["ramps"] if row["firstrow_ok"] is True)
        print(
            f"{rec['folder']} ramps={rec['ramps_on_disk']} missing={rec['missing_ramps']} "
            f"RESET_OK {n_ok}/{len(rec['ramps'])} FIRSTROW_OK {n_row}/{len(rec['ramps'])}"
        )
        for row in rec["ramps"]:
            print(
                f"  k={row['k']} _R={row['reset_med']:.1f} bulk={row['ndr1_bulk']:.1f} "
                f"depth={row['depth']:.1f} r0={row['r0_ndr1']:.1f} step={row['r0_step']:.1f} "
                f"r1={row['r1_ndr1']:.1f} {' '.join(row['flags'])}"
            )


if __name__ == "__main__":
    main()
