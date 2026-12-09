# H2RG / SIDECAR laboratory report for Teledyne

**Instrument:** NOTT (KU Leuven)  
**Detector:** Teledyne H2RG + SIDECAR ASIC (MSAC / MACIE)  
**Report date:** 2026-11-12  
**Data date:** 2026-11-06  
**Detector temperature:** vote sensor **DETTEMP ≈ 35.7–36.9 K** (closest cold dataset to ~37 K; Nov 10 is ≈34 K)  
**Base plate:** **BPTEMP ≈ 94 K**  
**Science NDR pedestal:** ≈ **37.4–38.1 kADU** · **Destructive reset:** ≈ **7.6–7.7 kADU**

## 1. Purpose

1. Compare **shutters closed** vs **open with external source off** (~37 K class)  
2. Show **external source on a destructive reset frame**  
3. Show a **long reset series** when the source is switched off  
4. Brief **science UTR** diagnostic with source toggle  
5. Parameter table for all datasets  

## 2. Executive summary

| Observation | Result |
|-------------|--------|
| NDR science level | ~**37.5 kADU** (closed and source-off) |
| Destructive reset level | ~**7.65 kADU** |
| Closed vs open (source off) science | Pedestals match; little open−closed photometric signal |
| Source visible on reset frames | **Yes** (Fig. 2) |
| Source turn-off reset series `20261106153557` | Beam ROI early−late Δ ≈ **496 ADU** (off @ ~R30) |
| Science UTR | Remains flat near pedestal (Fig. 4) |
| NOTT CDS open−closed | Small; does not grow with DIT (Fig. 5) |

Photons reach the array (reset-frame differences / turn-off transient). NDR samples sit on a high ~37.5 kADU pedestal and do **not** show a rising MULTIACCUM ramp. Destructive `_R` must **not** be used as the CDS pedestal reference.

## 3. Parameter table

| ID | Session / files | Mode | N reset | N science | Size | DIT (log) | Warm shutter | Source | DETTEMP (K) | BPTEMP (K) | Sci med (ADU) | Rst med (ADU) | Notes |
|----|-----------------|------|---------|-----------|------|-----------|--------------|--------|-------------|------------|---------------|---------------|-------|
| A | `20261106154112` | MSAC reset series | 50 | 1 | 201×201 | 0.04 s | **Closed** | blocked | ≈36 | ≈94 | 37460 | 7642 | Log: shutters closed, light still there |
| B | `20261106153825` | MSAC reset series | 50 | 1 | 201×201 | 0.04 s | Open | **OFF** | ≈36 | ≈94 | 37453 | 7645 | Source off series |
| C | `20261106153557` | MSAC reset series | 50 | 1 | 201×201 | 0.04 s | Open | **ON→OFF @~R30** | ≈36 | ≈94 | 37460 | 7652→7667 | Persistence / turn-off |
| D | `20261106152800` | MSAC UTR | 1 | 40 | 201×201 | 0.04 s | Open | off ~file 25 | ≈36 | ≈94 | 37489 | 7678 | Science UTR toggle |
| E | NOTT 473 / 474 | GUI 2-group | — | 2 planes | 256×256 | 1.352 s | Closed / Open | — | 35.71 / 35.72 | 94.12 / 94.13 | 38110 / 38101 | — | CDS open−closed -30.0 |
| F | NOTT 475 / 476 | GUI 2-group | — | 2 | 256×256 | 2.028 s | Closed / Open | — | 35.71 / 35.73 | 94.12 / 94.13 | 38113 / 38097 | — | CDS Δ -22.0 |
| G | NOTT 477 / 478 | GUI 2-group | — | 2 | 256×256 | 4.055 s | Closed / Open | — | 35.73 / 35.72 | 94.1 / 94.12 | 38116 / 38104 | — | CDS Δ -13.0 |

**MSAC common (Nov 6 log):** clock-reset frame; reset-per-frame for reset series; MCD/MRF from NOTTControl.  
**Beam ROI in figures:** x∈[90,111), y∈[39,60) (peak of reset early−late map).

## 4. Closed vs open (source off)

- Science closed (A): **37460 ADU**
- Science open, source off (B): **37453 ADU**
- B−A full median: **-7.0 ADU**; beam: **-8.0 ADU**
- Reset beam means: closed **8388**, source-off **8394** ADU

## 5. Reset frame with source

Session C: R0005 (source on) − mean(R41–50) shows localized beam (Fig. 2).  
Beam ROI (mean R1–5 − mean R40–50): **496.0 ADU**.

## 6. Long series — source off

Fig. 3: reset index series for C with vertical marker at R30; comparison to A and B.

## 7. Science UTR (light diagnostic)

Session D: absolute level stays ~37.5 kADU across 40 samples (Fig. 4); no clear integrating ramp of the source.

## 8. NOTT GUI closed vs open

| DIT (s) | CDS open−closed median (ADU) | Abs last closed / open (ADU) |
|---------|------------------------------|------------------------------|
| 1.352 | -30.0 | 38110 / 38101 |
| 2.028 | -22.0 | 38113 / 38097 |
| 4.055 | -13.0 | 38116 / 38104 |

## 9. Deliverables

Directory: `nottcontrol/script/detector/msac_ramp/out_teledyne_37K/`

| File | Description |
|------|-------------|
| `Teledyne_H2RG_report_approx37K.pdf` | Multi-page figure set |
| `Teledyne_H2RG_report_~37K.md` | This report |
| `fig1_…png` … `fig5_…png` | Individual figures |
| `reset_with_source_R0005.fits` | Reset frame with source |
| `reset_source_minus_dark.fits` | R0005 − mean dark resets |
| `science_openOff_minus_closed.fits` | Science open(off) − closed |

## 10. Questions for Teledyne

1. Expected NDR pedestal (~37–38 kADU) vs destructive reset (~7.6 kADU) with Teledyne cold biases / `VRefMain=0x8400`?  
2. Recommended MULTIACCUM / IdleMode / reset settings so external flux integrates on NDR ramps?  
3. Guidance on SIDECAR/FOH thermal loading with BPTEMP≈94 K and DETTEMP≈36 K?  
4. Residual reset-frame signal after source-off — persistence vs incomplete reset?

---
*Sources: lab log “NOTT log summer 2026” (Nov. 6); FITS under `…/UpTheRamp/20261106*` and `…/nott/20261106/`. Temperatures from `DETTEMP` / `BPTEMP`.*
