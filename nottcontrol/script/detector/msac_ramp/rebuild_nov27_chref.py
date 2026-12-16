#!/usr/bin/env python3
"""Rebuild Nov27 Teledyne report with raw + ch-ref UTR on full-frame pages."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from detector_qa import subtract_channel_reference_pixels

ROOT = Path("/Volumes/T7 Data/Data/bench_data/H2RG_ASIC/UpTheRamp")
OUT = Path(__file__).resolve().parent / "out_20261127_utr"
OUT.mkdir(parents=True, exist_ok=True)
PDF = OUT / "Teledyne_H2RG_report_A4_20261127.pdf"

W, H = 8.27, 11.69
BOX_L, BOX_R = 0.065, 0.935
AX_L, AX_R = 0.125, 0.900
C_TEXT, C_MUTED, C_ACCENT = "#1a1a1a", "#555555", "#1b4f72"
SCI_RE = re.compile(r"Frame_R(\d+)_M(\d+)_N(\d+)\.fits$", re.I)
RST_RE = re.compile(r"Frame_R(\d+)_R(\d+)\.fits$", re.I)
BOX_PH = (950, 970, 1010, 1030)

SESSIONS = [
    dict(
        id="20261127151633",
        frame="151633",
        kind="sci",
        title="Persistence test (FF)",
        note="Cold wheel closed a few days; SIDECAR-temp branch; T≈41 K; heater off",
        size="Full",
        events=[],
    ),
    dict(
        id="20261127151930",
        frame="151930",
        kind="rst",
        title="Reset stack (FF)",
        note="100 resets × 1 read; cold wheel closed/open noted",
        size="Full",
        events=[],
    ),
    dict(
        id="20261127152212",
        frame="152212",
        kind="sci",
        title="Shutter toggles (FF)",
        note="Open cold shutter ~N50; close ~N105; close again ~N150",
        size="Full",
        events=[(50, "open ~50"), (105, "close ~105"), (150, "close ~150")],
    ),
    dict(
        id="20261127152723",
        frame="152723",
        kind="sci",
        title="WinMode on beam",
        note="Window on beam (960–1087, 900–1027); closed ~N370; T≈41 K",
        size="Window",
        events=[(370, "closed ~370")],
    ),
    dict(
        id="20261127152932",
        frame="152932",
        kind="sci",
        title="WinMode closed",
        note="Cold wheel closed; 500 NDR; T≈41 K",
        size="Window",
        events=[],
    ),
    dict(
        id="20261127153159",
        frame="153159",
        kind="sci",
        title="Checkerboard check (FF)",
        note="Switched to h2rg-debug; full-frame 500 NDR; cold closed",
        size="Full",
        events=[],
    ),
]

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.titlesize": 8.5,
        "axes.labelsize": 7.5,
        "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5,
        "figure.dpi": 120,
    }
)


def list_files(d: Path, kind: str):
    rx = SCI_RE if kind == "sci" else RST_RE
    files = []
    for p in d.iterdir():
        m = rx.match(p.name)
        if not m:
            continue
        idx = int(m.group(3) if kind == "sci" else m.group(2))
        files.append((idx, p))
    files.sort()
    return [p for _, p in files]


def choose_box(shape):
    if shape == (2048, 2048):
        return BOX_PH, "photonic ROI"
    ny, nx = shape
    return (ny // 2 - 2, ny // 2 + 3, nx // 2 - 2, nx // 2 + 3), "center 5×5"


def clamp_box(box, shape):
    r0, r1, c0, c1 = box
    ny, nx = shape
    return max(0, r0), min(ny, r1), max(0, c0), min(nx, c1)


def brightest_idx(patch, n=10):
    flat = patch.ravel()
    sel = np.argsort(flat)[::-1][:n]
    return np.unravel_index(sel, patch.shape)


def sample_indices(n: int, max_points: int) -> np.ndarray:
    if n <= max_points:
        return np.arange(n, dtype=int)
    return np.unique(np.linspace(0, n - 1, max_points, dtype=int))


def load_frame(path: Path) -> np.ndarray:
    with fits.open(path, memmap=False) as h:
        return np.asarray(h[0].data, dtype=np.float32)


def pack_series(x, meds, bri, n, first, last_cds, box):
    meds = np.asarray(meds, dtype=np.float64)
    bri = np.asarray(bri, dtype=np.float64)
    x = np.asarray(x, dtype=np.float64)
    if len(meds) > 2:
        slope, _, r, _, _ = stats.linregress(x[1:], meds[1:])
        r2, slope = float(r**2), float(slope)
    else:
        r2 = slope = float("nan")
    return dict(
        x=x,
        meds=meds,
        bri=bri,
        n=n,
        slope=slope,
        r2=r2,
        dAdU=float(meds[-1] - meds[0]),
        dBri=float(bri[-1] - bri[0]),
        first=first,
        last_cds=last_cds,
        box=box,
    )


def series_raw_and_chref(files, box, *, do_chref: bool, max_points: int = 80):
    """Single pass: raw always; ch-ref optional (full-frame only)."""
    n = len(files)
    idx = sample_indices(n, max_points)

    first_raw = load_frame(files[0])
    last_raw = load_frame(files[int(idx[-1])])
    box = clamp_box(box, first_raw.shape)
    r0, r1, c0, c1 = box

    first_cr = last_cr = None
    if do_chref:
        first_cr, ok0 = subtract_channel_reference_pixels(first_raw)
        last_cr, ok1 = subtract_channel_reference_pixels(last_raw)
        if not (ok0 and ok1):
            raise RuntimeError(f"ch-ref failed on {files[0].parent.name}")

    ys, xs = brightest_idx((last_raw - first_raw)[r0:r1, c0:c1], 10)
    if do_chref:
        ys_cr, xs_cr = brightest_idx((last_cr - first_cr)[r0:r1, c0:c1], 10)
    else:
        ys_cr = xs_cr = None

    meds_r, bri_r = [], []
    meds_c, bri_c = [], []

    for k, i in enumerate(idx):
        if i == 0:
            img = first_raw
            img_cr = first_cr
        elif i == idx[-1]:
            img = last_raw
            img_cr = last_cr
        else:
            img = load_frame(files[int(i)])
            img_cr = None
            if do_chref:
                img_cr, ok = subtract_channel_reference_pixels(img)
                if not ok:
                    raise RuntimeError(f"ch-ref failed at index {i}")

        cds = img - first_raw
        meds_r.append(float(np.nanmedian(cds[r0:r1, c0:c1])))
        bri_r.append(
            float(np.nanmedian([cds[r0 + y, c0 + x] for y, x in zip(ys, xs)]))
        )
        if do_chref:
            cds_c = img_cr - first_cr
            meds_c.append(float(np.nanmedian(cds_c[r0:r1, c0:c1])))
            bri_c.append(
                float(
                    np.nanmedian(
                        [cds_c[r0 + y, c0 + x] for y, x in zip(ys_cr, xs_cr)]
                    )
                )
            )
        if (k + 1) % 20 == 0 or k + 1 == len(idx):
            print(f"    sample {k + 1}/{len(idx)}", flush=True)

    raw = pack_series(
        idx, meds_r, bri_r, n, first_raw, last_raw - first_raw, box
    )
    chref = None
    if do_chref:
        chref = pack_series(
            idx, meds_c, bri_c, n, first_cr, last_cr - first_cr, box
        )
    return raw, chref


def checker_metrics(img, border=8):
    x = img[border:-border, border:-border]
    even_c, odd_c = x[:, 0::2], x[:, 1::2]
    n = min(even_c.shape[1], odd_c.shape[1])
    return dict(
        col_oe=float(np.nanmedian(odd_c[:, :n]) - np.nanmedian(even_c[:, :n])),
        std=float(np.nanstd(x)),
        med=float(np.nanmedian(x)),
    )


def header(fig, page, n_pages, main, sub):
    fig.add_artist(
        plt.Line2D(
            [BOX_L, BOX_R],
            [0.972, 0.972],
            transform=fig.transFigure,
            color=C_ACCENT,
            lw=1.15,
        )
    )
    fig.text(
        BOX_L,
        0.978,
        "NOTT  ·  H2RG report for Teledyne",
        fontsize=7,
        color=C_MUTED,
        ha="left",
        va="bottom",
    )
    fig.text(
        BOX_R,
        0.978,
        f"{page} / {n_pages}",
        fontsize=7,
        color=C_MUTED,
        ha="right",
        va="bottom",
    )
    fig.text(
        BOX_L,
        0.958,
        main,
        fontsize=11.8,
        fontweight="bold",
        color=C_TEXT,
        ha="left",
        va="top",
    )
    fig.text(
        BOX_L,
        0.938,
        sub,
        fontsize=8.4,
        fontweight="bold",
        color=C_ACCENT,
        ha="left",
        va="top",
    )


def footer(fig):
    fig.add_artist(
        plt.Line2D(
            [BOX_L, BOX_R],
            [0.028, 0.028],
            transform=fig.transFigure,
            color="#d0d0d0",
            lw=0.55,
        )
    )
    fig.text(
        BOX_L,
        0.014,
        "Bench data: 2026-11-27  ·  All quantities in ADU",
        fontsize=6.5,
        color=C_MUTED,
        ha="left",
        va="bottom",
    )
    fig.text(
        BOX_R,
        0.014,
        "Cryostat window open · T≈41 K",
        fontsize=6.5,
        color=C_MUTED,
        ha="right",
        va="bottom",
    )


def key_and_data_boxes(fig, key_lines, data_text):
    axk = fig.add_axes([BOX_L, 0.855, BOX_R - BOX_L, 0.068])
    axk.set_xlim(0, 1)
    axk.set_ylim(0, 1)
    axk.axis("off")
    axk.add_patch(
        Rectangle(
            (0, 0), 1, 1, transform=axk.transAxes, fill=False, ec=C_ACCENT, lw=1.0
        )
    )
    axk.text(
        0.012,
        0.88,
        "KEY FINDINGS",
        transform=axk.transAxes,
        fontsize=7.3,
        fontweight="bold",
        color=C_ACCENT,
        va="top",
    )
    y = 0.62
    for line in key_lines:
        axk.text(
            0.012,
            y,
            line,
            transform=axk.transAxes,
            fontsize=6.7,
            color=C_TEXT,
            va="top",
        )
        y -= 0.26
    axd = fig.add_axes([BOX_L, 0.818, BOX_R - BOX_L, 0.030])
    axd.set_xlim(0, 1)
    axd.set_ylim(0, 1)
    axd.axis("off")
    axd.add_patch(
        Rectangle(
            (0, 0), 1, 1, transform=axd.transAxes, fill=False, ec="#888", lw=0.8
        )
    )
    axd.text(
        0.012,
        0.55,
        "DATA",
        transform=axd.transAxes,
        fontsize=7.0,
        fontweight="bold",
        color=C_MUTED,
        va="center",
    )
    axd.text(
        0.085,
        0.55,
        data_text,
        transform=axd.transAxes,
        fontsize=6.2,
        color=C_TEXT,
        va="center",
    )


def imshow_map(ax, img, title, cmap="gray", vmin=None, vmax=None):
    if vmin is None or vmax is None:
        lo, hi = np.nanpercentile(img, [2, 98])
        vmin = lo if vmin is None else vmin
        vmax = hi if vmax is None else vmax
    im = ax.imshow(
        img, origin="lower", cmap=cmap, vmin=vmin, vmax=vmax, aspect="equal"
    )
    ax.set_title(title, fontsize=7.6, pad=2)
    ax.tick_params(labelsize=5.5)
    return im


def add_box(ax, box, color="lime", lw=0.9):
    r0, r1, c0, c1 = box
    ax.add_patch(
        Rectangle((c0, r0), c1 - c0, r1 - r0, fill=False, ec=color, lw=lw)
    )


def main():
    print("Loading...", flush=True)
    data = {}
    for s in SESSIONS:
        files = list_files(ROOT / s["id"], s["kind"])
        is_ff = s["size"] == "Full"
        print(f"  {s['id']} n={len(files)} FF={is_ff}", flush=True)
        with fits.open(files[0], memmap=False) as h:
            shape = tuple(h[0].data.shape)
        box, box_label = choose_box(shape)
        max_pts = 60 if len(files) > 200 else (80 if len(files) > 100 else len(files))
        raw, chref = series_raw_and_chref(
            files, box, do_chref=is_ff, max_points=max_pts
        )
        chk = checker_metrics(raw["last_cds"])
        chk_cr = checker_metrics(chref["last_cds"]) if chref else None
        data[s["id"]] = dict(
            raw=raw,
            chref=chref,
            box_label=box_label,
            chk=chk,
            chk_cr=chk_cr,
            meta=s,
            shape=shape,
        )

    n_pages = 1 + len(SESSIONS)
    print("Building PDF...", flush=True)

    with PdfPages(PDF) as pdf:
        fig = plt.figure(figsize=(W, H))
        header(
            fig,
            1,
            n_pages,
            "UTR campaign — 27 Nov 2026",
            "Full-frame pages include raw + ch-ref–corrected UTR",
        )
        key_and_data_boxes(
            fig,
            [
                "Six sheet sessions (151633→153159); WinMode unchanged (no ref border).",
                "Full-frame UTR now shown raw and with per-channel HxRG ref-pixel subtraction.",
                "ch-ref = subtract each SIDECAR channel’s ref-pixel mean from that stripe.",
            ],
            "Sheet gid=1590869871 · ADU · cryostat window open · T≈41 K",
        )

        ax = fig.add_axes([AX_L, 0.50, AX_R - AX_L, 0.28])
        ax.axis("off")
        ax.set_title(
            "Scores — raw vs ch-ref (FF only)", fontsize=8.3, loc="left", pad=3
        )
        rows = [
            [
                "Frame",
                "Kind",
                "Size",
                "N",
                "Δ raw",
                "Δ ch-ref",
                "r² raw",
                "colOE raw",
                "colOE chref",
            ]
        ]
        for s in SESSIONS:
            d = data[s["id"]]
            raw = d["raw"]
            cr = d["chref"]
            rows.append(
                [
                    s["frame"],
                    s["kind"],
                    s["size"][:3],
                    raw["n"],
                    f"{raw['dAdU']:+.1f}",
                    f"{cr['dAdU']:+.1f}" if cr else "—",
                    f"{raw['r2']:.3f}",
                    f"{d['chk']['col_oe']:+.1f}",
                    f"{d['chk_cr']['col_oe']:+.1f}" if d["chk_cr"] else "—",
                ]
            )
        table = ax.table(
            cellText=rows[1:],
            colLabels=rows[0],
            loc="upper center",
            cellLoc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(5.9)
        table.scale(1.0, 1.15)
        for (r, c), cell in table.get_celld().items():
            cell.set_edgecolor("#ccc")
            if r == 0:
                cell.set_facecolor("#e8eef3")
                cell.set_text_props(fontweight="bold", color=C_ACCENT)

        colors = [
            "#1f4e79",
            "#c0392b",
            "#1e8449",
            "#8e44ad",
            "#d68910",
            "#16a085",
        ]
        ax1 = fig.add_axes([AX_L, 0.08, 0.40, 0.36])
        for i, s in enumerate(SESSIONS):
            if s["size"] != "Full":
                continue
            raw = data[s["id"]]["raw"]
            cr = data[s["id"]]["chref"]
            ax1.plot(
                raw["x"],
                raw["meds"],
                "-",
                lw=0.9,
                color=colors[i],
                alpha=0.55,
                label=f"{s['frame']} raw",
            )
            ax1.plot(
                cr["x"],
                cr["meds"],
                "-",
                lw=1.15,
                color=colors[i],
                label=f"{s['frame']} ch-ref",
            )
        ax1.axhline(0, color="#999", lw=0.5)
        ax1.set_title("Full-frame ROI median · raw vs ch-ref", fontsize=8)
        ax1.set_xlabel("File index")
        ax1.set_ylabel("(frame−first) [ADU]")
        ax1.legend(fontsize=5.0, ncol=2, loc="best")
        ax1.grid(True, alpha=0.25)

        ax2 = fig.add_axes([0.55, 0.08, 0.35, 0.36])
        for i, s in enumerate(SESSIONS):
            if s["size"] != "Window":
                continue
            raw = data[s["id"]]["raw"]
            ax2.plot(
                raw["x"],
                raw["meds"],
                "-o",
                ms=1.3,
                lw=0.9,
                color=colors[i],
                label=s["frame"],
            )
        ax2.axvline(370, color="#c0392b", ls=":", lw=0.8)
        ax2.axhline(0, color="#999", lw=0.5)
        ax2.set_title("WinMode (no ch-ref; no ref border)", fontsize=8)
        ax2.set_xlabel("File index N")
        ax2.set_ylabel("(frame−first) [ADU]")
        ax2.legend(fontsize=5.5, loc="best")
        ax2.grid(True, alpha=0.25)
        footer(fig)
        pdf.savefig(fig)
        plt.close(fig)

        for page_i, s in enumerate(SESSIONS, start=2):
            d = data[s["id"]]
            raw = d["raw"]
            cr = d["chref"]
            box = raw["box"]
            is_ff = s["size"] == "Full"
            fig = plt.figure(figsize=(W, H))
            kind_lbl = "RESET" if s["kind"] == "rst" else "SCIENCE"
            sub = f"{kind_lbl} · {s['size']} · UTR + CDS (last−first)"
            if is_ff:
                sub += " · raw & ch-ref"
            header(fig, page_i, n_pages, f"{s['frame']} — {s['title']}", sub)

            if is_ff and cr is not None:
                keys = [
                    f"Raw ROI ΔADU={raw['dAdU']:+.1f} (r²={raw['r2']:.3f}); "
                    f"ch-ref ROI Δ={cr['dAdU']:+.1f} (r²={cr['r2']:.3f}).",
                    f"10-bri raw Δ={raw['dBri']:+.1f}; ch-ref Δ={cr['dBri']:+.1f}.",
                    f"colOE raw={d['chk']['col_oe']:+.1f} → "
                    f"ch-ref={d['chk_cr']['col_oe']:+.1f} ADU.",
                ]
            else:
                keys = [
                    f"ROI/center ΔADU={raw['dAdU']:+.1f} "
                    f"(slope={raw['slope']:.3f}, r²={raw['r2']:.3f}).",
                    f"10-brightest ΔADU={raw['dBri']:+.1f}.",
                    f"last−first: med={d['chk']['med']:.0f}, "
                    f"σ={d['chk']['std']:.0f}, colOE={d['chk']['col_oe']:+.1f}.",
                ]
            key_and_data_boxes(
                fig,
                keys,
                f"{s['id']} · {raw['n']} frames · {d['shape'][0]}×{d['shape'][1]} · "
                f"{d['box_label']} · {s['note'][:65]}",
            )

            if is_ff and cr is not None:
                ax = fig.add_axes([AX_L, 0.54, 0.36, 0.24])
                im = imshow_map(ax, raw["last_cds"], "CDS last−first (raw)")
                add_box(ax, box)
                plt.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
                ax = fig.add_axes([0.52, 0.54, 0.36, 0.24])
                im = imshow_map(ax, cr["last_cds"], "CDS last−first (ch-ref)")
                add_box(ax, box)
                plt.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
            else:
                ax = fig.add_axes([AX_L, 0.54, 0.40, 0.24])
                im = imshow_map(ax, raw["last_cds"], "CDS last−first")
                add_box(ax, box, "yellow")
                plt.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
                ax = fig.add_axes([0.56, 0.54, 0.32, 0.24])
                im = imshow_map(
                    ax, raw["last_cds"], "Full window last−first", cmap="RdBu_r"
                )
                plt.colorbar(im, ax=ax, fraction=0.046, pad=0.02)

            ax = fig.add_axes([AX_L, 0.10, AX_R - AX_L, 0.40])
            ax.plot(
                raw["x"],
                raw["bri"],
                "-",
                lw=1.0,
                color="#1f4e79",
                alpha=0.55,
                label="10-bri raw",
            )
            ax.plot(
                raw["x"],
                raw["meds"],
                "--",
                lw=1.0,
                color="#5dade2",
                alpha=0.7,
                label=f"{d['box_label']} raw",
            )
            if is_ff and cr is not None:
                ax.plot(
                    cr["x"],
                    cr["bri"],
                    "-o",
                    ms=2.0,
                    lw=1.15,
                    color="#1f4e79",
                    label="10-bri ch-ref",
                )
                ax.plot(
                    cr["x"],
                    cr["meds"],
                    "-s",
                    ms=1.8,
                    lw=1.1,
                    color="#117a65",
                    label=f"{d['box_label']} ch-ref",
                )
            for ev, lab in s.get("events", []):
                ax.axvline(ev, color="#c0392b", ls="--", lw=0.9, alpha=0.85)
            _, ymax = ax.get_ylim()
            for ev, lab in s.get("events", []):
                ax.text(
                    ev,
                    ymax,
                    lab,
                    fontsize=6,
                    color="#c0392b",
                    rotation=90,
                    va="top",
                    ha="right",
                )
            ax.axhline(0, color="#999", lw=0.5)
            ax.set_xlabel(
                "File index (N)" if s["kind"] == "sci" else "Reset index (R)"
            )
            ax.set_ylabel("(frame − first) [ADU]")
            title = f"{s['id']} — UTR CDS vs index"
            if is_ff:
                title += " (raw vs ch-ref)"
            ax.set_title(title, fontsize=8.5)
            ax.legend(fontsize=6.0, ncol=2, loc="best")
            ax.grid(True, alpha=0.25)
            footer(fig)
            pdf.savefig(fig)
            plt.close(fig)

    print("wrote", PDF, flush=True)
    (OUT / "Teledyne_H2RG_report_A4_20261127.md").write_text(
        """# H2RG report for Teledyne (A4) — 27 Nov 2026 UTR

**File:** `Teledyne_H2RG_report_A4_20261127.pdf` (7 pages)

Full-frame sessions show **raw** and **ch-ref** UTR (per-channel HxRG reference-pixel mean subtracted from each SIDECAR stripe before CDS). WinMode has no ref border — raw only.

Source sheet gid=1590869871. ADU only. T≈41 K.
""",
        encoding="utf-8",
    )
    for s in SESSIONS:
        d = data[s["id"]]
        raw = d["raw"]
        cr = d["chref"]
        extra = (
            f" chrefΔ={cr['dAdU']:+.1f} colOE {d['chk']['col_oe']:+.1f}→{d['chk_cr']['col_oe']:+.1f}"
            if cr
            else ""
        )
        print(
            f"{s['frame']}: rawΔ={raw['dAdU']:+.1f} bri={raw['dBri']:+.1f}{extra}",
            flush=True,
        )


if __name__ == "__main__":
    main()
