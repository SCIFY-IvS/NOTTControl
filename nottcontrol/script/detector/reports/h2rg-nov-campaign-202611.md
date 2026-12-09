# H2RG campaign knowledge — Nov 2026

Resume note for the Teledyne / up-the-ramp work that predates the 7–9 Dec reports in [README.md](README.md). Those later reports supersede the “does the NDR see the beam?” question: **NDR does not integrate; photons appear on `_R` only under specific bias.**

Figures and PDFs live under `media/`. Layout previews, FITS cubes, and `.npz` caches were left in `msac_ramp/out_*`.

## How to reduce

- **Data:** `/Volumes/T7 Data/Data/bench_data/H2RG_ASIC/UpTheRamp/` and `labo@nott-server:/data/bench_data/H2RG_ASIC/UpTheRamp/`. Session folder = `YYYYMMDDHHMMSS` (CET).
- **Log:** [NOTT log](https://docs.google.com/spreadsheets/d/1eX4ZtOr9IoqwAbDmvjxKbZjtb_nMhbsiufgB8uppWkU/edit?usp=sharing). Pair open/closed from the cold-wheel column, not `ACQTYPE` (always Dark).
- **CDS** = NDR[k] − NDR[0]. First NDR is the bias reference. Do **not** subtract destructive `_R` frames from the science ramp.
- **Units in the Teledyne PDFs:** ADU only. Cryostat window open. Detector ~37–41 K.
- **Full frame:** `subtract_channel_reference_pixels` in `msac_ramp/detector_qa.py` (also the default in `plot_uptheramp.py`, disable with `--no-ref-correct`). 4-pixel HxRG border, 32 vertical SIDECAR stripes, mean of the reference pixels in each stripe subtracted from that stripe, **before** CDS. This is a constant per channel per frame. It does not remove a spatial temperature gradient.
- **WinMode 128×128:** no reference border. Raw only.
- **Jarron’s C (`macie_lib.c`)** does not use reference-pixel values. It only keeps the top/bottom 4 reference rows inside a burst-stripe window. UTR FITS are raw (coadd average only if `ncoadds > 1`). Live preview CDS is last−first with no reference subtraction.
- **ROIs:** photonic box used in the Nov reports is X=1010–1030, Y=950–970. The 27 Nov beam window is centered at (960, 1087) with lower-left near (900, 1027): full-frame box X=896–1024, Y=1023–1151; time series used a 21×21 core at (960, 1087).

## What each bundle is

| Bundle | What |
|--------|------|
| [media/h2rg-teledyne-20261106](media/h2rg-teledyne-20261106/Teledyne_H2RG_report.pdf) | 5-page Teledyne A4 (`Teledyne_H2RG_report.pdf`; notes in `Teledyne_H2RG_report_A4.md`). Persistence `20261106153557` (~496 ADU reset drop at the beam, source off ~R031). Science `152800` ON NDR 1–12 / OFF 21–40, source off ~file 22. Science `152833` ON 1–8 / OFF 16–40. Controlled-T pedestal and T-drift pages. Reference-pixel CDS ~0 after ch-ref on the illuminated ramp. |
| [media/h2rg-msac-20261110](media/h2rg-msac-20261110) | 10 Nov quicklooks (ramps, beam search, source on vs off). |
| [media/h2rg-utr-20261124](media/h2rg-utr-20261124/Teledyne_H2RG_report_A4_20261124.pdf) | T-stable set **≥ `20261124141117` only**. Science and reset separated; full-frame and WinMode separated. Full-frame science CDS is flat or negative. WinMode is sawtooth / banding, not a linear ramp. The only clear rising UTR in the wider 23–24 Nov set was **`20261123093201`**, which is **before** this cutoff (10-brightest ~0→175 ADU, ROI median +34 ADU, r²≈0.77). |
| [media/h2rg-utr-20261127](media/h2rg-utr-20261127/Teledyne_H2RG_report_A4_20261127.pdf) | 7-page 27 Nov report. Full-frame pages show raw and ch-ref. |
| [media/h2rg-persistence-20261127](media/h2rg-persistence-20261127) | Same six sessions as time series + last−first, beam core, **without** ch-ref. |

## 27 Nov persistence (sheet gid=1590869871)

SIDECAR-temp branch until the last file; `153159` is h2rg-debug, taken to check the checkerboard.

| Session | What | Beam-core end | Frame CDS median |
|---------|------|---------------|------------------|
| 151633 | full science, shutter closed for days, 100 NDR | −176 ADU | −481 ADU |
| 151930 | full resets, 100 | −105 ADU | −80 ADU |
| 152212 | full science, shutter ~50 / ~105 / ~150, 200 NDR | −63 ADU | −384 ADU |
| 152723 | window on beam, closed ~370, 500 NDR | −36 ADU | −41 ADU |
| 152932 | window, shutter closed, 500 NDR | +31 ADU | +13 ADU |
| 153159 | full science, h2rg-debug, 500 NDR | +32 ADU | −258 ADU |

Shutter marks do not make a clean step in the 21×21 median. Last−first of 151633, 152212, and 153159 all show vertical channel bands plus a compact feature at the beam, so that pattern is **not** unique to the sidecar branch. The reset map is mostly horizontal banding.

## Sidecar temperature vs h2rg-debug

`feature/sidecar-asic-temperature` is h2rg-debug plus HS_TEMP only (`ASIC_GetHSTemp`, ZMQ `getasictemp`, Redis `asic_hs_temp_k` under `[H2RG DETECTOR]`). Bias `.cfg` / `.mcd` are the same. `getAsicTemp` writes `h6903` (`Temp_En0`, ~2 µA) and briefly remuxes `h6192`. The factor 0.366 is mV/DN, not K: ADC 3677 → ~1.35 V, which the code had labelled as ~1346 K. Wire R–T is Fig. 3-8 of the SIDECAR manual; R = V/I at the `SetTempCurrent` step. That conversion was not finished.
